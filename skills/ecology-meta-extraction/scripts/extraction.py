#!/usr/bin/env python3
"""Manage traceable extraction records; never infer or extract scientific facts."""

import argparse
from collections import Counter
import copy
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys


COUNT_FIELDS = {'design_n', 'sampled_n', 'analysed_n'}
NUMERIC = {'mean', 'sd', 'se', 'n', 'median', 'q1', 'q3', 'ci_lower', 'ci_upper', 'error_value'} | COUNT_FIELDS
REQUIRED_FIELDS = {'outcome', 'group', 'unit', 'mean', 'sd', 'se', 'n', 'experimental_unit', 'timepoint'}
FIELD_STATUSES = {'reported', 'not_reported', 'not_accessible', 'unclear', 'conflicting'}
REVIEW_STATUSES = {'unreviewed', 'source_checked', 'human_reviewed'}
# Bounded protection for primary values and scientific/record identities. Custom
# descriptions still require a reader to establish their semantic scope.
SHARED_PROTECTED_FIELDS = NUMERIC | REQUIRED_FIELDS | {
    'outcomes', 'outcome_name', 'outcome_id', 'target_outcome', 'assay',
    'measurement_method', 'measurement', 'denominator', 'group_name',
    'treatment', 'treatment_dose', 'stratum', 'sampling_depth', 'depth',
    'central', 'central_type', 'central_statistic', 'central_statistic_type',
    'plus_minus', 'error_type', 'dispersion_type', 'ci_level', 'mean_value',
    'analysis_n', 'sample_count', 'count', 'count_unit', 'scope', 'statistics',
    'statistic', 'observation_id', 'study_id', 'comparison_id', 'group_id',
    'timepoint_id', 'experiment_id', 'shared_control', 'shared_control_id',
    'source', 'sources', 'source_id', 'source_ids', 'sha256', 'path',
    'coverage', 'review', 'review_status', 'reviewer', 'protocol',
    'fields', 'evidence', 'eligibility', 'eligibility_reason',
}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def finite_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def reject_constant(value):
    raise ValueError('Non-finite JSON number: ' + value)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def load(path):
    with path.open(encoding='utf-8') as stream:
        return json.load(stream, parse_constant=reject_constant, object_pairs_hook=unique_keys)


def save_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def source_reference(target, base, path_module=os.path):
    try:
        return path_module.relpath(target, base)
    except ValueError:
        # Windows cannot express a relative path between different drives.
        return path_module.abspath(target)


def validate(data, base, check_files=False):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ['Root must be an object'], warnings
    if data.get('schema_version') not in {'1.0', '1.1'}:
        errors.append('schema_version must be 1.0 or 1.1')
    is_v11 = data.get('schema_version') == '1.1'
    protocol = data.get('protocol')
    if not isinstance(protocol, dict) or not nonempty(protocol.get('question')):
        errors.append('protocol.question must be nonempty')
    if isinstance(protocol, dict):
        for key in ('inclusion_criteria', 'exclusion_criteria', 'outcomes', 'decisions_pending'):
            value = protocol.get(key)
            if not isinstance(value, list) or not all(nonempty(v) for v in value):
                errors.append('protocol.' + key + ' must be a list of nonempty strings')
        if protocol.get('decisions_pending'):
            warnings.append('Protocol decisions remain pending')

    collections = {}
    for key, id_key in (('sources', 'source_id'), ('studies', 'study_id'),
                        ('observations', 'observation_id'), ('issues', 'issue_id')):
        rows = data.get(key)
        indexed = {}
        if not isinstance(rows, list):
            errors.append(key + ' must be a list')
            rows = []
        for i, row in enumerate(rows):
            if not isinstance(row, dict) or not nonempty(row.get(id_key)):
                errors.append(f'{key}[{i}] requires {id_key}')
                continue
            identifier = row[id_key]
            if identifier in indexed:
                errors.append(f'Duplicate {id_key}: {identifier}')
            indexed[identifier] = row
        collections[key] = indexed
    sources, studies, observations, issues = (collections[k] for k in ('sources', 'studies', 'observations', 'issues'))

    for sid, source in sources.items():
        if not nonempty(source.get('path')):
            errors.append(sid + ': source path required')
        if not isinstance(source.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', source['sha256']):
            errors.append(sid + ': invalid sha256')
        if source.get('access') not in {'full_text', 'partial', 'abstract_only'}:
            errors.append(sid + ': invalid access scope')
        if source.get('access') != 'full_text':
            warnings.append(sid + ': only ' + str(source.get('access')) + ' available')
        if check_files and nonempty(source.get('path')):
            try:
                actual = digest((base / source['path']).resolve())
                if actual != source.get('sha256'):
                    errors.append(sid + ': source SHA-256 mismatch')
            except OSError as exc:
                errors.append(sid + ': cannot read source: ' + str(exc))

    def fields(record_id, fields_value, allowed_sources):
        if not isinstance(fields_value, dict):
            errors.append(record_id + ': fields must be an object')
            return
        for key, field in fields_value.items():
            label = record_id + '.' + key
            if not isinstance(field, dict) or 'value' not in field:
                errors.append(label + ': field requires value')
                continue
            status, value = field.get('status'), field['value']
            evidence = field.get('evidence')
            if status not in FIELD_STATUSES:
                errors.append(label + ': invalid field status')
            if status == 'reported':
                if value is None or not isinstance(value, (str, int, float)) or isinstance(value, bool) or (isinstance(value, str) and not nonempty(value)):
                    errors.append(label + ': reported value must be a nonempty string or finite number')
                if not isinstance(evidence, list) or not evidence:
                    errors.append(label + ': reported value requires evidence')
            elif value is not None or not nonempty(field.get('reason')):
                errors.append(label + ': nonreported field needs null value and reason')
            if not isinstance(evidence, list):
                errors.append(label + ': evidence must be a list')
                continue
            if status == 'conflicting' and len(evidence) < 2:
                errors.append(label + ': conflicting field requires at least two evidence entries')
            for ev in evidence:
                if not isinstance(ev, dict):
                    errors.append(label + ': evidence must be an object')
                    continue
                if ev.get('source_id') not in allowed_sources:
                    errors.append(label + ': evidence source is not registered for this study')
                if not nonempty(ev.get('locator')) or not nonempty(ev.get('quote')):
                    errors.append(label + ': evidence requires locator and quote')
                if 'page' in ev and (type(ev['page']) is not int or ev['page'] <= 0):
                    errors.append(label + ': evidence page must be a positive integer')
                if 'ref' in ev:
                    ref = ev['ref']
                    keys = None
                    if isinstance(ref, dict):
                        if ref.get('kind') == 'docx_cell':
                            keys = {'kind', 'table', 'row', 'physical_cell'}
                        elif ref.get('kind') == 'docx_block':
                            keys = {'kind', 'body_child_index'}
                    if (keys is None or set(ref) != keys or
                            any(type(ref[k]) is not int or ref[k] <= 0 for k in keys - {'kind'})):
                        errors.append(label + ': evidence ref must be an exact docx_cell or docx_block object with positive integer indices')
            numeric_fields = NUMERIC if is_v11 else NUMERIC - COUNT_FIELDS
            if key in numeric_fields and value is not None:
                if not finite_number(value):
                    errors.append(label + ': expected finite number')
                elif key in COUNT_FIELDS | {'n'} and (value <= 0 or int(value) != value):
                    errors.append(label + ': sample count must be a positive integer')
                elif key in {'sd', 'se', 'error_value'} and value < 0:
                    errors.append(label + ': dispersion must be nonnegative')
            elif isinstance(value, float) and not math.isfinite(value):
                errors.append(label + ': expected finite number')
            if is_v11 and key in COUNT_FIELDS and value is not None:
                for attribute in ('count_unit', 'scope'):
                    if not nonempty(field.get(attribute)):
                        errors.append(label + ': ' + attribute + ' required for a populated count')
            if status != 'reported':
                warnings.append(label + ': ' + str(status))
        for lo, hi in (('ci_lower', 'ci_upper'), ('q1', 'q3')):
            a, b = fields_value.get(lo, {}), fields_value.get(hi, {})
            if isinstance(a, dict) and isinstance(b, dict):
                a, b = a.get('value'), b.get('value')
                if type(a) in (int, float) and type(b) in (int, float) and a > b:
                    errors.append(record_id + ': ' + lo + ' exceeds ' + hi)

    for sid, study in studies.items():
        refs = study.get('source_ids')
        if not isinstance(refs, list) or not refs or not all(isinstance(s, str) and s in sources for s in refs):
            errors.append(sid + ': source_ids must reference registered sources')
            refs = []
        if study.get('eligibility') not in {'include', 'exclude', 'uncertain'} or not nonempty(study.get('eligibility_reason')):
            errors.append(sid + ': eligibility and eligibility_reason required')
        fields(sid, study.get('fields'), refs)
        if not isinstance(study.get('fields'), dict) or not {'design', 'experimental_unit'} <= set(study['fields']):
            errors.append(sid + ': design and experimental_unit fields required')

    for oid, obs in observations.items():
        study = studies.get(obs.get('study_id')) if isinstance(obs.get('study_id'), str) else None
        if study is None:
            errors.append(oid + ': unknown study_id')
        elif study.get('eligibility') == 'exclude':
            errors.append(oid + ': excluded study must not supply observations')
        for key in ('comparison_id', 'group_id', 'timepoint_id'):
            if not nonempty(obs.get(key)):
                errors.append(oid + ': ' + key + ' required')
        obs_fields = obs.get('fields')
        refs = study.get('source_ids', []) if study else []
        fields(oid, obs_fields, refs if isinstance(refs, list) else [])
        if not isinstance(obs_fields, dict) or not REQUIRED_FIELDS <= set(obs_fields):
            errors.append(oid + ': required observation fields missing: ' + ', '.join(sorted(REQUIRED_FIELDS - set(obs_fields or {}) if isinstance(obs_fields, dict) else REQUIRED_FIELDS)))
        if is_v11 and isinstance(obs_fields, dict):
            for name in sorted(COUNT_FIELDS - set(obs_fields)):
                errors.append(oid + ': required sample-count field missing: ' + name)
            legacy, analysed = obs_fields.get('n'), obs_fields.get('analysed_n')
            if isinstance(legacy, dict) and isinstance(analysed, dict):
                if any(legacy.get(k) != analysed.get(k) for k in ('value', 'status')):
                    errors.append(oid + ': n must match analysed_n value and status; never substitute design_n or sampled_n')
            sampled = obs_fields.get('sampled_n')
            if isinstance(analysed, dict) and isinstance(sampled, dict):
                if (all(finite_number(f.get('value')) for f in (analysed, sampled))
                        and all(nonempty(analysed.get(k)) and analysed.get(k) == sampled.get(k) for k in ('count_unit', 'scope'))
                        and analysed['value'] > sampled['value']):
                    warnings.append(oid + ': analysed_n exceeds sampled_n for the same count_unit and scope; review evidence')
        review = obs.get('review')
        if not isinstance(review, dict) or review.get('status') not in REVIEW_STATUSES:
            errors.append(oid + ': invalid review status')
        elif review['status'] != 'unreviewed' and not nonempty(review.get('reviewer')):
            errors.append(oid + ': checked or reviewed status requires reviewer')
        if isinstance(review, dict) and review.get('status') != 'human_reviewed':
            warnings.append(oid + ': ' + str(review.get('status')) + '; not human-reviewed')

    for iid, issue in issues.items():
        if issue.get('status') not in {'open', 'resolved'} or issue.get('severity') not in {'info', 'warning', 'blocking'} or not nonempty(issue.get('message')):
            errors.append(iid + ': invalid issue status, severity or message')
        for key, records in (('study_id', studies), ('observation_id', observations)):
            if issue.get(key) is not None and (not isinstance(issue[key], str) or issue[key] not in records):
                errors.append(iid + ': unknown ' + key)
        if issue.get('status') == 'resolved' and not nonempty(issue.get('resolution')):
            errors.append(iid + ': resolved issue requires resolution')
        if issue.get('status') == 'open':
            warnings.append(iid + ': open ' + str(issue.get('severity')) + ': ' + str(issue.get('message')))
    if not observations:
        warnings.append('No observations; this is an empty draft, not a completed extraction')
    return errors, warnings


def checked(path, check_files=False):
    data = load(path)
    errors, warnings = validate(data, path.parent, check_files)
    for warning in warnings:
        print('WARNING: ' + warning)
    if errors:
        raise ValueError('\n'.join(errors))
    print('VALID structure; this does not certify scientific correctness or analysis readiness.')
    return data, warnings


def apply_shared(path, assignments_path, out):
    """Fill explicitly selected descriptions in a new V1 file, without review approval."""
    original_hash = digest(path)
    data, _ = checked(path, check_files=True)
    payload = load(assignments_path)
    if not isinstance(payload, dict) or set(payload) != {'actor', 'assignments'}:
        raise ValueError('Shared assignments require exactly actor and assignments')
    if not nonempty(payload['actor']):
        raise ValueError('Shared assignments actor must be nonempty')
    assignments = payload['assignments']
    if not isinstance(assignments, list) or not assignments:
        raise ValueError('assignments must be a nonempty list')
    # Do not resolve the final component: even a dangling symlink is existing output.
    out = out.absolute()
    if os.path.lexists(out):
        raise ValueError('Output already exists: ' + str(out))
    snapshot = copy.deepcopy(data)
    observations = {o['observation_id']: o for o in snapshot['observations']}
    selector_keys = {'observation_id', 'study_id', 'group_id', 'timepoint_id'}
    seen_pairs = set()
    for assignment in assignments:
        if not isinstance(assignment, dict) or set(assignment) != {'field', 'field_value', 'reason', 'targets'}:
            raise ValueError('Each assignment requires exactly field, field_value, reason and targets')
        key, incoming = assignment['field'], assignment['field_value']
        if not nonempty(key):
            raise ValueError('Shared field name must be nonempty')
        normalized = re.sub(r'[\s-]+', '_', key.strip().casefold())
        if normalized in SHARED_PROTECTED_FIELDS:
            raise ValueError('Protected field cannot be assigned as a shared description: ' + key)
        if not nonempty(assignment['reason']):
            raise ValueError('Shared assignment reason must be nonempty')
        if not isinstance(incoming, dict) or incoming.get('status') != 'reported':
            raise ValueError('Shared field_value must be a reported V1 field with evidence')
        targets = assignment['targets']
        if not isinstance(targets, list) or not targets:
            raise ValueError('Shared assignment targets must be a nonempty list')
        selected = []
        for target in targets:
            if (not isinstance(target, dict) or set(target) != selector_keys
                    or not all(nonempty(target[k]) for k in selector_keys)):
                raise ValueError('Each target requires exactly four nonempty observation/study/group/timepoint IDs')
            obs = observations.get(target['observation_id'])
            if obs is None or any(obs[k] != target[k] for k in selector_keys):
                raise ValueError('Shared assignment target does not match an existing observation')
            pair = (target['observation_id'], key)
            if pair in seen_pairs:
                raise ValueError('Duplicate shared assignment target/field: ' + str(pair))
            seen_pairs.add(pair)
            selected.append(obs)
        if len({o['study_id'] for o in selected}) != 1:
            raise ValueError('Each shared assignment must stay within one study')
        # Validate incoming evidence even when every destination is a same-value
        # no-op and retains its original Field object. Use the existing V1 checks.
        probe = copy.deepcopy(snapshot)
        selected_ids = {o['observation_id'] for o in selected}
        for obs in probe['observations']:
            if obs['observation_id'] in selected_ids:
                obs['fields'][key] = copy.deepcopy(incoming)
        errors, _ = validate(probe, path.parent)
        if errors:
            raise ValueError('Invalid shared field_value:\n' + '\n'.join(errors))
        for obs in selected:
            existing = obs['fields'].get(key)
            if existing is not None:
                if (existing['status'] == 'reported'
                        and type(existing['value']) is type(incoming['value'])
                        and existing['value'] == incoming['value']):
                    continue
                if existing['status'] != 'not_reported' or existing['value'] is not None:
                    raise ValueError('Shared field conflict requires explicit resolution: ' + obs['observation_id'] + '.' + key)
            obs['fields'][key] = copy.deepcopy(incoming)
            obs['review'] = {'status': 'unreviewed', 'reviewer': None,
                             'notes': 'Shared description changed; review required.'}
    lineage = snapshot['protocol'].setdefault('shared_assignments', [])
    if not isinstance(lineage, list):
        raise ValueError('protocol.shared_assignments must be a list')
    lineage.append(copy.deepcopy(payload))
    for source in snapshot['sources']:
        source['path'] = source_reference((path.parent / source['path']).resolve(), out.parent.resolve())
    errors, _ = validate(snapshot, out.parent.resolve(), check_files=True)
    if errors:
        raise ValueError('\n'.join(errors))
    if digest(path) != original_hash:
        raise ValueError('Input changed during shared assignment; no output written')
    save_new(out, snapshot)
    print('Created ' + str(out) + '; explicit assignment does not certify semantic support or authenticate a human actor.')


def csv_cell(value):
    if isinstance(value, str) and value and (value[0] in '=+-@\t\r\n' or (value.lstrip() and value.lstrip()[0] in '=+-@')):
        return "'" + value
    return value


def write_csv(path, columns, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({key: csv_cell(value) for key, value in row.items()})


def review_sections(data):
    """Summarize repeated gaps; per-field detail remains in JSON and evidence CSV."""
    report = ['## Source access', '']
    report.extend('- ' + s['source_id'] + ': ' + s['access'] for s in data['sources'])
    report.extend(['', '## Review status', ''])
    counts = Counter(o['review']['status'] for o in data['observations'])
    report.extend(f'- {status}: {number} observations' for status, number in sorted(counts.items()))
    report.extend(['', '## Sample-count coverage', '',
                   'n aliases analysed_n in schema 1.1. Counts at other tiers are never promoted automatically.'])
    for key in sorted(COUNT_FIELDS):
        fields = [o['fields'].get(key) if data['schema_version'] == '1.1' else None for o in data['observations']]
        populated = sum(isinstance(f, dict) and f.get('value') is not None for f in fields)
        absent = sum(f is None for f in fields)
        report.append(f'- {key}: {populated} populated; {len(fields) - populated - absent} explicit missing; {absent} legacy/not collected')
    report.extend(['', '## Missing or uncertain fields (grouped)', ''])
    gaps = Counter((key, field['status']) for kind in ('studies', 'observations') for record in data[kind]
                   for key, field in record['fields'].items() if field['status'] != 'reported')
    report.extend(f'- {key}: {status} — {count} fields; see evidence.csv for each record and reason.'
                  for (key, status), count in sorted(gaps.items()))
    report.extend(['', '## Open issues', ''])
    report.extend('- ' + i['issue_id'] + ' [' + i['severity'] + ']: ' + i['message']
                  for i in data['issues'] if i['status'] == 'open')
    return report


def export(path, out):
    data, warnings = checked(path)
    # Refuse replacement of prior exports; paths in snapshots must remain resolvable.
    out.mkdir(parents=True, exist_ok=False)
    snapshot = copy.deepcopy(data)
    for source in snapshot['sources']:
        source['path'] = source_reference((path.parent / source['path']).resolve(), out.resolve())
    save_new(out / 'extraction.json', snapshot)
    keys = sorted({key for obs in data['observations'] for key in obs['fields']})
    ids = ['observation_id', 'study_id', 'comparison_id', 'group_id', 'timepoint_id']
    # A separate namespace prevents custom fields from replacing record identities.
    count_keys = [key for key in keys if key in COUNT_FIELDS]
    columns = ids + ['review_status'] + ['value.' + key for key in keys]
    columns += [attribute + '.' + key for key in count_keys for attribute in ('count_unit', 'scope')]
    rows, evidence_rows = [], []
    for obs in data['observations']:
        row = {key: obs[key] for key in ids}
        row['review_status'] = obs['review']['status']
        row.update({'value.' + key: field['value'] for key, field in obs['fields'].items()})
        row.update({attribute + '.' + key: obs['fields'].get(key, {}).get(attribute, '')
                    for key in count_keys for attribute in ('count_unit', 'scope')})
        rows.append(row)
    for kind in ('studies', 'observations'):
        for record in data[kind]:
            rid = record['study_id'] if kind == 'studies' else record['observation_id']
            for key, field in record['fields'].items():
                for ev in field['evidence'] or [{}]:
                    evidence_rows.append({'record_type': kind, 'record_id': rid, 'field': key,
                                          'value': field['value'], 'status': field['status'],
                                          'reason': field.get('reason', ''), 'source_id': ev.get('source_id', ''),
                                          'locator': ev.get('locator', ''), 'quote': ev.get('quote', ''),
                                          'page': ev.get('page', ''), 'count_unit': field.get('count_unit', ''),
                                          'scope': field.get('scope', '')})
    write_csv(out / 'observations.csv', columns, rows)
    write_csv(out / 'evidence.csv', ['record_type', 'record_id', 'field', 'value', 'status', 'reason', 'source_id', 'locator', 'quote', 'page', 'count_unit', 'scope'], evidence_rows)
    report = ['# Extraction review', '', data['protocol']['question'], '',
              f"Sources: {len(data['sources'])}; studies: {len(data['studies'])}; observations: {len(rows)}.", '',
              'Structure validation passed. Scientific correctness and human review are not certified.',
              'Source file integrity was NOT checked by export; use validate --check-files.',
              'Original files are referenced, not copied into this export.', '',
              '## Pending protocol decisions', '']
    report.extend('- ' + value for value in data['protocol']['decisions_pending'])
    report.extend([''] + review_sections(data))
    # Numeric inconsistencies require attention even when fields are populated.
    report.extend('- ' + warning for warning in warnings if 'analysed_n exceeds' in warning)
    (out / 'review.md').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print('Exported to ' + str(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init', help='Create a draft without overwriting an existing file')
    init.add_argument('output', type=Path)
    init.add_argument('--question', required=True)
    register = sub.add_parser('register-source', help='Register a local source file; does not read its scientific content')
    register.add_argument('input', type=Path)
    register.add_argument('source', type=Path)
    register.add_argument('--id', required=True)
    register.add_argument('--access', choices=['full_text', 'partial', 'abstract_only'], default='partial')
    validate_cli = sub.add_parser('validate', help='Check structure and optionally source file integrity')
    validate_cli.add_argument('input', type=Path)
    validate_cli.add_argument('--check-files', action='store_true')
    export_cli = sub.add_parser('export', help='Create JSON, CSV and a review report in a new directory')
    export_cli.add_argument('input', type=Path)
    export_cli.add_argument('--out', type=Path, required=True)
    shared_cli = sub.add_parser('apply-shared', help='Fill explicitly scoped descriptions into a new V1 file')
    shared_cli.add_argument('input', type=Path)
    shared_cli.add_argument('assignments', type=Path)
    shared_cli.add_argument('--out', type=Path, required=True)
    audit_cli = sub.add_parser('audit-evidence', help='Check quoted text and page claims; produce an audit without changing records')
    audit_cli.add_argument('input', type=Path)
    audit_cli.add_argument('--out', type=Path, required=True)
    audit_cli.add_argument('--strict', action='store_true', help='Exit 1 when any evidence group remains unresolved')
    args = parser.parse_args()
    try:
        if hasattr(args, 'input'):
            # Resolve once so relative source paths and atomic writes use one base.
            args.input = args.input.resolve()
        if args.command == 'init':
            if not args.question.strip():
                raise ValueError('Research question must be nonempty')
            save_new(args.output, {'schema_version': '1.1', 'protocol': {
                'question': args.question, 'inclusion_criteria': [], 'exclusion_criteria': [],
                'outcomes': [], 'decisions_pending': ['Confirm eligibility criteria and target outcomes with the researcher.']},
                'sources': [], 'studies': [], 'observations': [], 'issues': []})
            print('Created draft ' + str(args.output))
        elif args.command == 'register-source':
            data, _ = checked(args.input)
            if not nonempty(args.id) or any(s['source_id'] == args.id for s in data['sources']):
                raise ValueError('Source id must be nonempty and unique')
            data['sources'].append({'source_id': args.id,
                'path': source_reference(args.source.resolve(), args.input.parent),
                'sha256': digest(args.source), 'access': args.access, 'notes': ''})
            # A temporary sibling plus replace prevents a failed write truncating the input.
            import tempfile
            temp_name = None
            try:
                with tempfile.NamedTemporaryFile('w', dir=args.input.parent, encoding='utf-8', delete=False) as stream:
                    temp_name = stream.name
                    json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
                    stream.write('\n')
                os.replace(temp_name, args.input)
            finally:
                if temp_name and os.path.exists(temp_name):
                    os.unlink(temp_name)
            print('Registered ' + args.id)
        elif args.command == 'validate':
            checked(args.input, args.check_files)
        elif args.command == 'export':
            export(args.input, args.out)
        elif args.command == 'apply-shared':
            apply_shared(args.input, args.assignments, args.out)
        elif args.command == 'audit-evidence':
            import evidence_audit
            data, _ = checked(args.input, check_files=True)
            report = evidence_audit.audit(data, args.input.parent)
            evidence_audit.write_report(report, args.out, write_csv)
            print('AUDIT report generated; unresolved groups: ' + str(report['summary']['unresolved_groups'])
                  + '. Text matches do not certify semantic support or human review.')
            if args.strict and report['summary']['unresolved_groups']:
                return 1
    except (OSError, ValueError, TypeError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
