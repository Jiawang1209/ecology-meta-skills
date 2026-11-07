"""Review pinned figure mark suggestions and export replayable geometry candidates."""

import argparse
from collections.abc import Mapping
import copy
import csv
from pathlib import Path
import re
import shutil
import sys
import tempfile

from . import figure_geometry_io as geometry
from . import figure_pick_assist as assist
from . import review_support as io

# Resolved from the complete delivery by review_support.
from xlsx_reader import read_xlsx

WORKSPACE = 'figure-pick-review-workspace@1'
RESULT = 'figure-pick-review-result@1'
FIXED = ('workspace_id', 'row_id', 'panel', 'source', 'group_id', 'group_label',
         'mark', 'status', 'original_pixel', 'candidate_pixel', 'proposal_reason', 'overlay')
COLUMNS = FIXED + ('action', 'note')
SHEET = '点位复核'
ACTIONS = {'采用': 'adopted', '保留': 'kept', '待定': 'pending', '': 'pending'}
ACTORS = ('human', 'ai', 'test')
FLAGS = dict(human_reviewed=False, analysis_ready=False)
PROPOSAL_FILES = {'suggestions.json', 'suggestions.csv', 'overlay.png'}
PANEL_KEY = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}')
SHA256 = re.compile(r'[0-9a-f]{64}')


def _keys(figures):
    io.require(isinstance(figures, Mapping) and 1 <= len(figures) <= 12,
               'Provide 1 to 12 figure panels')
    io.require(all(isinstance(k, str) and PANEL_KEY.fullmatch(k) for k in figures),
               'Panel keys must be 1 to 32 ASCII letters, digits, hyphens or underscores, starting alphanumeric')
    io.require(len({k.lower() for k in figures}) == len(figures), 'Duplicate panel keys')
    return sorted(figures)


def _outside(out, source):
    io.require(not Path(out).resolve().is_relative_to(source.parent),
               'Output must be outside the input package directory')


def _receipt(path, name, version, fields):
    path = geometry._file(path, geometry.IMAGE_LIMIT)
    data = io.load(path)
    io.require(path.name == name and isinstance(data, dict) and
               set(data) == set(fields) | {'schema_version', *FLAGS} and
               data['schema_version'] == version and all(data[k] is False for k in FLAGS),
               'Invalid or stale ' + name + ' receipt')
    return path, data


def _pin_map(pins):
    io.require(isinstance(pins, list) and 1 <= len(pins) <= 512, 'Invalid review pins')
    result = {}
    for pin in pins:
        io.require(isinstance(pin, dict) and set(pin) == {'path', 'sha256', 'bytes'} and
                   isinstance(pin['path'], str) and isinstance(pin['sha256'], str) and
                   SHA256.fullmatch(pin['sha256']) and type(pin['bytes']) is int and
                   0 < pin['bytes'] <= geometry.SOURCE_LIMIT, 'Invalid review file pin')
        name = io.inventory._relative(pin['path'])
        io.require(name not in result, 'Duplicate review file pin: ' + name)
        result[name] = pin
    return result


def _closure(base, files, optional=()):
    """Check exact file and directory closure without descending into extra paths."""
    children = {'.': set()}
    for file in set(files) | set(optional):
        path = Path(file)
        parent = path.parent
        children.setdefault(parent.as_posix(), set()).add(path.name)
        while parent != Path('.'):
            children.setdefault(parent.parent.as_posix(), set()).add(parent.name)
            parent = parent.parent
    optional = set(optional)
    for name, expected in sorted(children.items()):
        path = base/name
        io.require(not path.is_symlink() and path.is_dir(), 'Missing or unsafe directory: ' + name)
        for child in path.iterdir():
            relative = child.relative_to(base).as_posix()
            io.require(child.name in expected and not child.is_symlink() and
                       (child.is_dir() if relative in children else child.is_file()),
                       'Unexpected or unsafe review path: ' + relative)
        io.require(all((path/child).exists() or (path/child).relative_to(base).as_posix() in optional
                       for child in expected), 'Incomplete review closure: ' + name)


def _check_files(base, pins):
    for name, pin in pins.items():
        limit = geometry.SOURCE_LIMIT if Path(name).name in ('source.pdf', 'source.image') else geometry.IMAGE_LIMIT
        path = io.inventory._file(base, name)
        io.require(path.stat().st_size <= limit, 'Review file exceeds size limit: ' + name)
        io.check_pin(base, pin)


def _copy(base, target, pins):
    for name, pin in pins.items():
        source = io.inventory._file(base, name)
        io.require(source.stat().st_size == pin['bytes'], 'Input changed during snapshot: ' + name)
        destination = target/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        io.check_pin(target, pin)


def _panels(base, keys, radius):
    """Replay the original packages and sidecars to derive reviewable rows."""
    panels, states, rows, names = {}, {}, [], {'template.csv'}
    for key in keys:
        original = f'originals/{key}'
        proposals = f'proposals/{key}'
        manifest = base/original/'manifest.json'
        report = geometry.validate(manifest)
        digest = io.ex.digest(manifest)
        config = io.load(base/original/'geometry.json')
        source = config['source']
        panel_meta = config['panel_image']
        pixels = geometry._rgb(base/original/panel_meta['path'], png=True)
        proposed = assist._suggestions(config, pixels, report, radius)
        proposal = base/proposals/'suggestions.json'
        overlay = base/proposals/'overlay.png'
        table = base/proposals/'suggestions.csv'
        expected = dict(schema_version='figure-pick-suggestions@1', recipe_sha256=io.ex.digest(base/original/'geometry.json'),
                        source_sha256=source['sha256'], panel_sha256=panel_meta['sha256'],
                        orientation=config['value_axis']['orientation'], radius_px=radius,
                        overlay_sha256=io.ex.digest(overlay), csv_sha256=io.ex.digest(table),
                        suggestions=proposed, **FLAGS)
        io.require(io.canonical(io.load(proposal)) == io.canonical(expected),
                   'Pinned proposal disagrees with image replay: ' + key)
        # Check the human-visible CSV also reflects the replayed proposal.
        with table.open(encoding='utf-8-sig', newline='') as stream:
            table_rows = list(csv.reader(stream, strict=True))
        expected_rows = [['group_id', 'mark', 'original_x', 'original_y', 'candidate_x', 'candidate_y',
                          'reason', 'axial_shift_px']]
        for item in proposed:
            cells = [io.csv_safe(item['group_id']), item['mark'], *(item['original_pixel'] or [None, None]),
                     *(item['candidate_pixel'] or [None, None]), item['reason'], item['axial_shift']]
            expected_rows.append(['' if cell is None else str(cell) for cell in cells])
        io.require(table_rows == expected_rows, 'Proposal CSV disagrees with image replay: ' + key)
        image, _, _ = geometry.legacy.pillow()
        try:
            with image.open(overlay) as rendered:
                io.require(rendered.format == 'PNG' and rendered.size == (max(520, pixels.width), pixels.height+26),
                           'Invalid proposal overlay: ' + key)
                io.require(rendered.mode == 'RGB' and 'transparency' not in rendered.info and
                           getattr(rendered, 'n_frames', 1) == 1, 'Expected opaque, static proposal overlay: ' + key)
                # Exclude the footer legend whose font may differ by platform.
                box = (0, 0, rendered.width, pixels.height+6)
                replayed = assist._overlay(pixels, proposed)
                io.require(rendered.crop(box).tobytes() == replayed.crop(box).tobytes(),
                           'Proposal overlay disagrees with image replay: ' + key)
        except (OSError, SyntaxError, image.DecompressionBombError) as exc:
            raise ValueError('Invalid proposal overlay: ' + key) from exc

        source_link = f"{original}/{source['path']}"
        if source['kind'] == 'pdf':
            source_link += f"#page={source['page']}"
        panels[key] = dict(original_manifest=f'{original}/manifest.json', original_manifest_sha256=digest,
                           proposal=f'{proposals}/suggestions.json', source_sha256=source['sha256'],
                           panel_sha256=panel_meta['sha256'], physical_page=source['page'])
        states[key] = (config, report['calibration']['slope_per_pixel'], {})
        groups = {point['group_id']: point for point in config['points']}
        for item in proposed:
            group_id, mark = item['group_id'], item['mark']
            point = groups[group_id]
            row_id = 'mark-' + io.fingerprint([key, digest, group_id, mark])
            states[key][2][row_id] = item
            rows.append(dict(row_id=row_id, panel=key, source=source_link, group_id=group_id,
                             group_label=point['group_label'], mark=mark, status=point[mark]['status'],
                             original_pixel=io.canonical(item['original_pixel']),
                             candidate_pixel=io.canonical(item['candidate_pixel']), proposal_reason=item['reason'],
                             overlay=f'{proposals}/overlay.png', action='', note=''))
        names.update(f'{original}/{n}' for n in geometry.ARTIFACTS | {source['path'], 'manifest.json'})
        names.update(f'{proposals}/{n}' for n in PROPOSAL_FILES)
    io.require(len(rows) == len({r['row_id'] for r in rows}), 'Duplicate figure mark row IDs')
    return panels, states, rows, names


def _workspace_receipt(path):
    return _receipt(path, 'workspace.json', WORKSPACE, ('workspace_id', 'radius_px', 'panels', 'files'))


def _workspace_basis(radius, panels, pins):
    return dict(schema_version=WORKSPACE, radius_px=radius, panels=panels, files=pins, **FLAGS)


def _workspace_rows(rows, workspace_id):
    return [dict(workspace_id=workspace_id, **{k: io.csv_safe(row[k]) for k in row}) for row in rows]


def _read_csv(path):
    try:
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            io.require(next(reader, None) == list(COLUMNS), 'Review CSV header differs from template')
            rows = []
            for row in reader:
                io.require(len(row) == len(COLUMNS), 'Malformed review CSV row width')
                rows.append(dict(zip(COLUMNS, row)))
                io.require(len(rows) <= 36000, 'Too many review rows')
            return rows
    except csv.Error as exc:
        raise ValueError('Malformed review CSV: ' + str(exc)) from exc


def build(figures, out, radius=6):
    """Create an immutable source/proposal snapshot and a separate editable CSV."""
    keys = _keys(figures)
    assist._settings('vertical', radius)
    paths = {k: geometry._file(figures[k], geometry.IMAGE_LIMIT) for k in keys}
    out = Path(out).absolute()
    for path in paths.values():
        _outside(out, path)
    with io.publish(out) as stage:
        for key, path in paths.items():
            pin = io.pin(path.parent, path.name)
            geometry.validate(path)
            pins = _pin_map([pin, *io.load(path)['files']])
            copy_root = stage/'originals'/key
            _copy(path.parent, copy_root, pins)
            assist.suggest(copy_root/'geometry.json', stage/'proposals'/key, radius)
        panels, _, rows, names = _panels(stage, keys, radius)
        pins = [io.pin(stage, n) for n in sorted(names - {'template.csv'})]
        basis = _workspace_basis(radius, panels, pins)
        workspace_id = 'workspace-' + io.fingerprint(basis)
        # _workspace_rows is also the expected in-memory CSV text projection.
        # Write raw cells here so Excel escaping is applied exactly once.
        with (stage/'template.csv').open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(_workspace_rows(rows, workspace_id))
        shutil.copyfile(stage/'template.csv', stage/'review.csv')
        io.write_json(stage/'workspace.json', dict(basis, workspace_id=workspace_id,
                      files=sorted(pins + [io.pin(stage, 'template.csv')], key=lambda p: p['path'])))
        validate_workspace(stage/'workspace.json')
    return out/'workspace.json'


def _workspace(path, *, editable=True):
    path, data = _workspace_receipt(path)
    base = path.parent
    pins = _pin_map(data['files'])
    _closure(base, set(pins) | {'workspace.json'}, ('review.csv',) if editable else ())
    _check_files(base, pins)
    keys = _keys(data['panels'])
    radius = data['radius_px']
    assist._settings('vertical', radius)
    io.require('template.csv' in pins and all(
        f'originals/{k}/manifest.json' in pins and {f'proposals/{k}/{n}' for n in PROPOSAL_FILES} <= pins.keys()
        for k in keys), 'Incomplete workspace pins')
    panels, states, rows, names = _panels(base, keys, radius)
    io.require(set(pins) == names and io.canonical(data['panels']) == io.canonical(panels),
               'Workspace panel or source binding mismatch')
    basis = _workspace_basis(radius, panels, [pins[n] for n in sorted(names - {'template.csv'})])
    workspace_id = 'workspace-' + io.fingerprint(basis)
    io.require(data['workspace_id'] == workspace_id, 'Workspace ID does not match pinned inputs')
    rows = _workspace_rows(rows, workspace_id)
    io.require(_read_csv(base/'template.csv') == rows, 'Workspace template disagrees with source replay')
    return dict(data=data, rows=rows), states


def validate_workspace(workspace_path):
    """Verify the immutable workspace and return its template rows and receipt."""
    return _workspace(workspace_path)[0]


def _read_xlsx(path):
    workbook = read_xlsx(path)
    io.require(workbook['complete'], 'Invalid review XLSX: ' + workbook.get('error', {}).get('message', 'incomplete'))
    selected = [sheet for sheet in workbook['sheets'] if sheet['name'] == SHEET]
    io.require(len(selected) == 1, 'Expected the XLSX worksheet ' + SHEET)
    sheet = selected[0]
    io.require(sheet['state'] == 'visible' and not sheet['merges'],
               'Review sheet must be visible without merged cells')
    # Filters can hide physical rows and the workbook can hide technical IDs.
    # Read those cells too; every immutable field and row ID is still checked.
    rows, header = [], None
    for row in sorted(sheet['rows'], key=lambda item: item['row']):
        values = [''] * len(COLUMNS)
        for cell in row['cells']:
            io.require(cell['formula'] is None, 'Formula cell in review sheet: ' + cell['cell'])
            if not cell['text'] and cell['storage_type'] == 'n':
                continue  # An empty styled cell does not contribute a value.
            col = cell['column']
            io.require(1 <= col <= len(COLUMNS), 'Extra review XLSX column: ' + cell['cell'])
            io.require(cell['storage_type'] in ('s', 'inlineStr', 'str'),
                       'Review XLSX cells must be text: ' + cell['cell'])
            values[col - 1] = cell['text']
        if row['row'] == 1:
            header = values
        elif any(values):
            rows.append(dict(zip(COLUMNS, values)))
    io.require(header == list(COLUMNS), 'Review XLSX header must match the template in row 1')
    return rows


def _actor(reviewer, actor_kind):
    io.text(reviewer, 'Reviewer')
    io.require(actor_kind in ACTORS, 'Actor kind must be human, ai or test')


def _decisions(workspace, states, answers):
    returned = _read_xlsx(answers) if answers.suffix == '.xlsx' else _read_csv(answers)
    indexed = {}
    for row in returned:
        row_id = row['row_id']
        io.require(row_id not in indexed, 'Duplicate answer row: ' + row_id)
        indexed[row_id] = row
    io.require(set(indexed) == {row['row_id'] for row in workspace['rows']},
               'Review contains missing or added rows')

    counts = dict(adopted=0, kept=0, pending=0)
    configs = {k: copy.deepcopy(state[0]) for k, state in states.items()}
    points = {k: {point['group_id']: point for point in cfg['points']} for k, cfg in configs.items()}
    decisions = []
    for expected in workspace['rows']:
        row_id, key = expected['row_id'], expected['panel']
        answer = indexed[row_id]
        io.require(all(answer[k] == expected[k] for k in FIXED), 'Edited or stale fixed cells: ' + row_id)
        action = answer['action']
        io.require(action in ACTIONS, 'Unknown review action: ' + repr(action))
        item = states[key][2][row_id]
        mark = points[key][item['group_id']][item['mark']]
        if action == '采用':
            io.require(mark['status'] == 'visible' and item['candidate_pixel'] is not None,
                       'Cannot adopt without a visible original and pinned proposal: ' + row_id)
            mark['pixel'] = copy.deepcopy(item['candidate_pixel'])
        decision = ACTIONS[action]
        counts[decision] += 1
        decisions.append(dict(row_id=row_id, panel=key, group_id=item['group_id'], mark=item['mark'],
                              action=action, note=answer['note'], decision=decision,
                              original_pixel=item['original_pixel'], final_pixel=mark['pixel']))
    io.require(counts['adopted'] + counts['kept'] > 0, 'Review must adopt or keep at least one mark')
    for key, config in configs.items():
        original, slope, _ = states[key]
        axis = int(config['value_axis']['orientation'] == 'vertical')
        for before, after in zip(original['points'], config['points']):
            ordered = [(before[s]['pixel'][axis], after[s]['pixel'][axis])
                       for s in ('lower', 'centre', 'upper') if before[s]['status'] == 'visible']
            for (p0, q0), (p1, q1) in zip(ordered, ordered[1:]):
                io.require(not (slope > 0 and q1 < q0 or slope < 0 and q1 > q0 or p0 != p1 and q0 == q1),
                           f"Selected subset would reverse or collapse visible marks: {key}/{before['group_id']}")
    return configs, decisions, counts


def _output_files(configs):
    names = {k: f'figures/{k}/manifest.json' for k in configs}
    files = {f'figures/{k}/{n}' for k, cfg in configs.items()
             for n in geometry.ARTIFACTS | {cfg['source']['path'], 'manifest.json'}}
    return names, files


def apply(workspace_path, answers_path, out, reviewer, actor_kind):
    """Apply only explicit per-mark decisions, with no promotion of scientific status."""
    _actor(reviewer, actor_kind)
    path, data = _workspace_receipt(workspace_path)
    out = Path(out).absolute()
    _outside(out, path)
    answers = geometry._file(answers_path, geometry.IMAGE_LIMIT)
    suffix = answers.suffix.lower()
    io.require(suffix in ('.csv', '.xlsx'), 'Review answers must be UTF-8 CSV or XLSX')
    name = 'answers' + suffix
    pins = _pin_map(data['files'])
    io.require('workspace.json' not in pins and 'review.csv' not in pins, 'Invalid workspace file pins')
    _closure(path.parent, set(pins) | {'workspace.json'}, ('review.csv',))
    pins['workspace.json'] = io.pin(path.parent, 'workspace.json')
    _check_files(path.parent, pins)
    answer_pin = io.pin(answers.parent, answers.name)

    with io.publish(out) as stage:
        _copy(path.parent, stage/'workspace', pins)
        shutil.copyfile(answers, stage/name)
        io.check_pin(stage, dict(answer_pin, path=name))
        retained = stage/'workspace/workspace.json'
        workspace, states = _workspace(retained, editable=False)
        configs, decisions, counts = _decisions(workspace, states, stage/name)
        figures, files = _output_files(configs)
        with tempfile.TemporaryDirectory(prefix='.recipes-', dir=stage) as temporary:
            for key, config in configs.items():
                recipe = Path(temporary)/'geometry.json'
                config = copy.deepcopy(config)
                for asset in geometry.ASSETS:
                    config[asset]['path'] = str(stage/'workspace/originals'/key/config[asset]['path'])
                io.write_json(recipe, config)
                geometry.convert(recipe, stage/figures[key].rsplit('/', 1)[0])
        files |= {f'workspace/{n}' for n in pins} | {name}
        io.write_json(stage/'result.json', dict(schema_version=RESULT, workspace_id=workspace['data']['workspace_id'],
                      answers=name, reviewer=reviewer, actor_kind=actor_kind, figures=figures,
                      counts=counts, decisions=decisions, files=[io.pin(stage, n) for n in sorted(files)], **FLAGS))
        validate_result(stage/'result.json')
    return out/'result.json'


def validate_result(result_path):
    """Recompute decisions and candidate geometry from retained source and answers."""
    path, data = _receipt(result_path, 'result.json', RESULT, ('workspace_id', 'answers', 'reviewer', 'actor_kind',
                                                              'figures', 'counts', 'decisions', 'files'))
    base = path.parent
    name = data['answers']
    io.require(name in ('answers.csv', 'answers.xlsx'), 'Invalid retained answers path')
    _actor(data['reviewer'], data['actor_kind'])
    pins = _pin_map(data['files'])
    io.require('workspace/workspace.json' in pins and name in pins, 'Missing workspace or answers pin')
    _closure(base, set(pins) | {'result.json'})
    _check_files(base, pins)
    workspace, states = _workspace(base/'workspace/workspace.json', editable=False)
    configs, decisions, counts = _decisions(workspace, states, base/name)
    figures, files = _output_files(configs)
    files |= {f"workspace/{p['path']}" for p in workspace['data']['files']} | {'workspace/workspace.json', name}
    io.require(set(pins) == files and data['workspace_id'] == workspace['data']['workspace_id'] and
               data['figures'] == figures and io.canonical(data['counts']) == io.canonical(counts) and
               io.canonical(data['decisions']) == io.canonical(decisions), 'Review result disagrees with decision replay')
    for key, config in configs.items():
        manifest = base/figures[key]
        geometry.validate(manifest)
        output = io.load(manifest.parent/'geometry.json')
        io.require(io.canonical(output) == io.canonical(config),
                   'Output geometry disagrees with decision replay: ' + key)
    return dict(data=data, rows=decisions)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('build', help='Prepare review tables and pinned figure inputs')
    create.add_argument('--figure', action='append', required=True, metavar='KEY=MANIFEST')
    create.add_argument('--radius', type=int, default=6)
    create.add_argument('--out', required=True, type=Path)
    export = commands.add_parser('apply', help='Export geometry candidates from returned decisions')
    export.add_argument('workspace', type=Path)
    export.add_argument('--answers', required=True, type=Path)
    export.add_argument('--reviewer', required=True)
    export.add_argument('--actor-kind', required=True, choices=ACTORS)
    export.add_argument('--out', required=True, type=Path)
    check = commands.add_parser('validate', help='Replay a workspace or result receipt')
    check.add_argument('receipt', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'build':
            figures = {}
            for figure in args.figure:
                key, sep, path = figure.partition('=')
                io.require(sep and key and path and key not in figures, 'Expected distinct --figure KEY=MANIFEST')
                figures[key] = path
            print(build(figures, args.out, args.radius))
        elif args.command == 'apply':
            print(apply(args.workspace, args.answers, args.out, args.reviewer, args.actor_kind))
        else:
            if args.receipt.name == 'result.json':
                report = validate_result(args.receipt)
            else:
                report = validate_workspace(args.receipt)
            print(f"Validated {len(report['rows'])} figure marks; scientific acceptance remains pending.")
    except (OSError, ValueError, TypeError, csv.Error) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
