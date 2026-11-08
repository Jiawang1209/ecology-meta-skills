"""Explicit, source-bound target table projection; no conversions or inference."""
import argparse
import copy
import csv
import io
from pathlib import Path
import re
import shutil
import sys

from .review_support import (canonical, check_pin, csv_safe, ex,
                             inventory, load, pin, publish, require, text, write_json)

VERSION = 'target-table/1'
# Match review_support.load's JSON limit, including pretty-print expansion.
MAX_PACKAGE_FILE_BYTES = 32 * 1024 * 1024
STATISTICS = {'mean', 'sd', 'se', 'median', 'central_statistic', 'analysed_n'}
IDENTITIES = ('study_id', 'comparison_id', 'group_id', 'timepoint_id')
RAW_FIELDS = ('outcome', 'unit', 'group_summary_level', 'mean', 'sd', 'se', 'median',
              'central_statistic', 'central_statistic_type', 'analysed_n', 'n', 'design_n', 'sampled_n')
GAP_COLUMNS = ('row_id', 'column_id', 'observation_id', 'reason', 'raw_candidate_json', 'source_links_json', 'evidence_json')


def _object(value, keys, label, nullable=()):
    require(isinstance(value, dict) and set(value) == set(keys), label + ': exact keys required')
    for key, item in value.items():
        if key in nullable and item is None:
            continue
        text(item, label + '.' + key)
        require(len(item) <= 4000, label + '.' + key + ': text exceeds 4000 characters')


def _plan(plan, data):
    require(isinstance(plan, dict) and set(plan) == {'rows', 'columns', 'mappings'}, 'Plan requires rows, columns, mappings only')
    for key, limit in [('rows', 2000), ('columns', 100), ('mappings', 10000)]:
        require(isinstance(plan[key], list) and len(plan[key]) <= limit, key + ': invalid list or count limit exceeded')
    require(len(plan['rows']) * len(plan['columns']) <= 10000, 'Target table exceeds 10000 cells')
    indexes = {}
    for collection, identifier, keys in [
        ('rows', 'row_id', ('row_id', 'label') + IDENTITIES + ('summary_level',)),
        ('columns', 'column_id', ('column_id', 'label', 'outcome', 'statistic', 'unit'))]:
        indexed = {}
        for item in plan[collection]:
            if collection == 'columns':
                require(isinstance(item, dict), 'Column must be an object')
                _object({k: v for k, v in item.items() if k != 'unit_aliases'}, keys, collection, nullable=('unit',))
                aliases = item.get('unit_aliases', [])
                require(isinstance(aliases, list) and len(aliases) <= 100, 'Invalid unit_aliases')
                seen_aliases = set()
                for alias in aliases:
                    _object(alias, ('source_unit', 'reason'), 'unit alias')
                    require(alias['source_unit'] not in seen_aliases, 'Duplicate unit alias')
                    seen_aliases.add(alias['source_unit'])
            else:
                _object(item, keys, collection)
            require(item[identifier] not in indexed, 'Duplicate ' + identifier)
            indexed[item[identifier]] = item
            if collection == 'columns':
                require(item['column_id'] not in {'row_id', 'label'}, 'Reserved column_id')
                require(item['statistic'] in STATISTICS, 'Unsupported statistic; no aliases')
                if item['statistic'] == 'analysed_n':
                    require(item['unit'] in (None, 'n') and not item.get('unit_aliases'), 'analysed_n requires display unit n and no unit aliases')
        indexes[collection] = indexed
    observations = {o['observation_id']: o for o in data['observations']}
    mapped = {}
    for item in plan['mappings']:
        _object(item, ('row_id', 'column_id', 'observation_id'), 'mapping')
        require(item['row_id'] in indexes['rows'] and item['column_id'] in indexes['columns'], 'Unknown target ID')
        require(item['observation_id'] in observations, 'Unknown observation_id')
        key = (item['row_id'], item['column_id'])
        require(key not in mapped, 'Duplicate cell mapping')
        mapped[key] = observations[item['observation_id']]
    return mapped


def _bounded(data):
    """V1 stays extensible; bound the collections and retained projection fields."""
    require(isinstance(data, dict), 'Dataset must be an object')
    for key in ('sources', 'studies', 'observations', 'issues'):
        require(isinstance(data.get(key), list) and len(data[key]) <= 10000, key + ': invalid list or count limit exceeded')
        require(all(isinstance(row, dict) for row in data[key]), key + ': objects required')
    for obs in data['observations']:
        fields = obs.get('fields')
        require(isinstance(fields, dict), 'Observation fields must be an object')
        for key in RAW_FIELDS:
            if key in fields:
                require(len(canonical(fields[key])) <= 16384, key + ': field exceeds projection limit')


def _read_dataset(path):
    path = inventory._input(path)
    data = load(path)
    _bounded(data)
    # The established validator returns (errors, warnings), not an exception.
    errors, warnings = ex.validate(data, path.parent, check_files=True)
    require(not errors, '; '.join(errors))
    for source in data['sources']:
        require((path.parent / source['path']).resolve().is_file(), 'Source must be a regular file')
    return path, data, warnings


def _reported(fields, key, reasons):
    field = fields.get(key)
    if not isinstance(field, dict):
        reasons.append(key + ': absent')
        return None
    if field.get('status') != 'reported' or field.get('value') is None:
        reasons.append(key + ': ' + str(field.get('status', 'unknown')))
        return None
    if not isinstance(field.get('evidence'), list) or not field['evidence']:
        reasons.append(key + ': evidence missing')
        return None
    return field['value']


def project(data, plan, warnings):
    """Keep eligible statistics in one observation; its ID alone cannot certify a shared cohort."""
    mapped = _plan(plan, data)
    sources = {s['source_id']: s for s in data['sources']}
    cells, values = [], []
    for row in plan['rows']:
        row_values = []
        row_start = len(cells)
        for col in plan['columns']:
            obs = mapped.get((row['row_id'], col['column_id']))
            reasons, evidence, links = [], [], []
            if col['unit'] is None:
                reasons.append('target_unit_unknown: target column unit is unresolved')
            raw = None
            value = None
            source_unit, alias_reason, count_scope = None, None, None
            if obs is None:
                reasons.append('missing_mapping: no observation selected')
            else:
                fields = obs['fields']
                raw = dict(observation_id=obs['observation_id'], **{k: obs[k] for k in IDENTITIES},
                           fields={k: copy.deepcopy(fields[k]) for k in RAW_FIELDS if k in fields})
                for key in IDENTITIES:
                    if obs[key] != row[key]: reasons.append(key + ': identity mismatch')
                checks = [('group_summary_level', row['summary_level']), ('outcome', col['outcome'])]
                if col['statistic'] != 'analysed_n': checks.append(('unit', col['unit']))
                for key, expected in checks:
                    actual = _reported(fields, key, reasons)
                    if key == 'unit': source_unit = actual
                    if actual is not None and expected is not None and actual != expected:
                        aliases = {a['source_unit']: a['reason'] for a in col.get('unit_aliases', [])} if key == 'unit' else {}
                        if actual in aliases:
                            alias_reason = aliases[actual]
                        else:
                            reasons.append(key + ': exact value mismatch')
                statistic = col['statistic']
                candidate = _reported(fields, statistic, reasons)
                if candidate is not None and not ex.finite_number(candidate):
                    reasons.append(statistic + ': finite numeric value required')
                if statistic in {'sd', 'se'} and ex.finite_number(candidate) and candidate < 0:
                    reasons.append(statistic + ': nonnegative dispersion required')
                if statistic == 'analysed_n' and candidate is not None:
                    field = fields[statistic]
                    source_unit, count_scope = field.get('count_unit'), field.get('scope')
                    if not ex.finite_number(candidate) or candidate <= 0 or int(candidate) != candidate:
                        reasons.append('analysed_n: positive integer required')
                    if not all(ex.nonempty(field.get(k)) for k in ('count_unit', 'scope')):
                        reasons.append('analysed_n: explicit count_unit and scope required')
                if statistic == 'central_statistic':
                    identity = _reported(fields, 'central_statistic_type', reasons)
                    if identity not in {'mean', 'median'}:
                        reasons.append('central_statistic_type: known mean or median identity required')
                for name, field in raw['fields'].items():
                    for ev in field.get('evidence', []):
                        source = sources[ev['source_id']]
                        link = 'input/' + source['path']
                        evidence.append(dict(copy.deepcopy(ev), field=name, source_path=link, source_sha256=source['sha256']))
                        if link not in links: links.append(link)
                if not reasons: value = candidate
            cell = dict(row_id=row['row_id'], column_id=col['column_id'], observation_id=obs['observation_id'] if obs else None,
                        value=value, source_unit=source_unit, target_unit=col['unit'], count_scope=count_scope, unit_alias_reason=alias_reason, reason='; '.join(reasons), raw_candidate=raw, source_links=links, evidence=evidence)
            cells.append(cell)
            row_values.append(value)
        statistic_sets = {}
        for i, (col, cell) in enumerate(zip(plan['columns'], cells[row_start:])):
            if cell['value'] is not None:
                statistic_sets.setdefault(col['outcome'], []).append((i, cell))
        for candidates in statistic_sets.values():
            if len({cell['observation_id'] for _, cell in candidates}) > 1:
                for i, cell in candidates:
                    cell['value'] = row_values[i] = None
                    cell['reason'] = 'statistic_set_mismatch: eligible statistics for this row and outcome use multiple observation_id values'
        values.append(row_values)
    populated = sum(cell['value'] is not None for cell in cells)
    return dict(version=VERSION, analysis_ready=False, rows=copy.deepcopy(plan['rows']), columns=copy.deepcopy(plan['columns']),
                values=values, cells=cells, summary=dict(total_cells=len(cells), mapped_cells=len(mapped),
                populated_cells=populated, blank_cells=len(cells)-populated), source_validation_warnings=warnings,
                limitations=['Exact source-backed projection only; no unit conversion or statistic substitution.',
                             'Reported evidence and matching identities do not certify scientific meaning, independence, or analysis readiness.'])


def _csv(rows):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    for row in rows: writer.writerow([csv_safe(v) if isinstance(v, str) else ('' if v is None else v) for v in row])
    return stream.getvalue()


def _outputs(table):
    rows = [['row_id', 'label'] + [c['label'] for c in table['columns']],
            ['unit', ''] + [c['unit'] for c in table['columns']]]
    rows += [[r['row_id'], r['label']] + table['values'][i] for i, r in enumerate(table['rows'])]
    gaps = [list(GAP_COLUMNS)]
    evidence = [['row_id', 'column_id', 'observation_id', 'evidence_json']]
    for c in table['cells']:
        if c['value'] is None:
            gaps.append([c['row_id'], c['column_id'], c['observation_id'], c['reason'], canonical(c['raw_candidate']), canonical(c['source_links']), canonical(c['evidence'])])
        evidence.append([c['row_id'], c['column_id'], c['observation_id'], canonical(c['evidence'])])
    return {'table.csv': _csv(rows), 'gaps.csv': _csv(gaps), 'evidence.csv': _csv(evidence)}


def build(dataset, plan, out):
    dataset_path, data, warnings = _read_dataset(dataset)
    dataset_hash = ex.digest(dataset_path)
    plan_path = inventory._input(plan)
    plan_data = load(plan_path)
    _plan(plan_data, data)
    # Check before staging; publish additionally rejects existing outputs atomically.
    with publish(out) as stage:
        (stage / 'input/sources').mkdir(parents=True)
        portable = copy.deepcopy(data)
        for i, source in enumerate(portable['sources']):
            original = (dataset_path.parent / source['path']).resolve()
            suffix = original.suffix if re.fullmatch(r'\.[A-Za-z0-9]{1,12}', original.suffix) else '.source'
            name = str(i+1) + suffix
            copied = stage / 'input/sources' / name
            shutil.copyfile(original, copied)
            require(ex.digest(copied) == source['sha256'], 'Source changed during copy')
            source['path'] = 'sources/' + name
        write_json(stage / 'input/dataset.json', portable)
        shutil.copyfile(plan_path, stage / 'input/plan.json')
        # Reload copied inputs so no original absolute path participates in output.
        _, copied_data, copied_warnings = _read_dataset(stage / 'input/dataset.json')
        saved_plan = load(stage / 'input/plan.json')
        require(saved_plan == plan_data, 'Plan changed during copy')
        require(ex.digest(dataset_path) == dataset_hash, 'Dataset changed')
        table = project(copied_data, saved_plan, copied_warnings)
        write_json(stage / 'table.json', table)
        for name, contents in _outputs(table).items():
            (stage / name).write_bytes(b'\xef\xbb\xbf' + contents.encode('utf-8'))
        manifest = dict(version=VERSION, analysis_ready=False,
                        files=[pin(stage, p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()])
        write_json(stage / 'manifest.json', manifest)
        # One observation can be repeated across many target cells. Bound the
        # serialized outputs too: input/field limits alone cannot bound that
        # multiplication, and every published JSON must remain replay-readable.
        for name in ('input/dataset.json', 'input/plan.json', 'table.json',
                     'table.csv', 'gaps.csv', 'evidence.csv', 'manifest.json'):
            require((stage / name).stat().st_size <= MAX_PACKAGE_FILE_BYTES,
                    name + ': exceeds package file byte limit (' + str(MAX_PACKAGE_FILE_BYTES) + ')')
    return table['summary']


def validate(directory):
    directory = Path(directory).resolve(strict=True)
    manifest = load(directory / 'manifest.json')
    require(isinstance(manifest, dict) and set(manifest) == {'version', 'analysis_ready', 'files'}, 'Invalid manifest')
    require(manifest['version'] == VERSION and manifest['analysis_ready'] is False, 'Invalid package version or readiness')
    require(isinstance(manifest['files'], list) and len(manifest['files']) <= 10006, 'Invalid pins')
    names = []
    for item in manifest['files']:
        check_pin(directory, item)
        names.append(item['path'])
    require(len(set(names)) == len(names), 'Duplicate pins')
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob('*') if p.is_file()}
    require(actual == set(names) | {'manifest.json'}, 'Package file inventory differs')
    portable = load(directory / 'input/dataset.json')
    _bounded(portable)
    for source in portable['sources']:
        require(not Path(source['path']).is_absolute() and source['path'].startswith('sources/'), 'Source path must be local relative')
        inventory._file(directory / 'input', source['path'])
    _, data, warnings = _read_dataset(directory / 'input/dataset.json')
    table = project(data, load(directory / 'input/plan.json'), warnings)
    require(load(directory / 'table.json') == table, 'Table semantic replay differs')
    for name, contents in _outputs(table).items():
        require((directory / name).read_bytes() == b'\xef\xbb\xbf' + contents.encode('utf-8'), name + ': semantic replay differs')
    return table['summary']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('build', help='Create a new portable target package')
    command.add_argument('--dataset', required=True)
    command.add_argument('--plan', required=True)
    command.add_argument('--out', required=True)
    command = commands.add_parser('validate', help='Read-only source pin and semantic replay check')
    command.add_argument('directory')
    args = parser.parse_args(argv)
    try:
        result = build(args.dataset, args.plan, args.out) if args.command == 'build' else validate(args.directory)
    except (ValueError, OSError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        print('target-table: ' + str(exc), file=sys.stderr)
        return 2
    print(canonical(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
