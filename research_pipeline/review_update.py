"""Immutable incremental screening updates over canonical registry/checkpoint contracts.

No search, reading, identity merge or scientific decision runs here. Current local
source bytes are observed; prior native local_sources remain supplied declarations.
"""
import argparse
import copy
import hashlib
import os
from pathlib import Path
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
_SCRIPT_ROOT = Path(__file__).resolve().parents[1] / 'skills/ecology-literature-search/scripts'
if str(_SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_ROOT))
import screening_decisions as native
import screening_registry as registry_tool

SCHEMA = 'screening-update/1'
MAX_SOURCE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
MAX_FILES = 10000
MAX_SOURCES = 1000
LIMITATIONS = [
    'Report mappings, actors, decisions and reading evidence remain supplied declarations, not authenticated review or scientific truth.',
    'Current source bytes were bounded-read and retained. Prior native local_sources were declarations; matching pins do not authenticate prior possession or reading.',
    'The wrapper checks its explicit previous closure relation. Native parent_check remains supplied_not_checked; no broader ancestry or freshness claim is made.',
    'New and invalidated decisions are absent from the successor and remain natively unassessed where applicable; no access-gap exclusion is inferred.',
    'Report identities are explicitly supplied; no DOI, title, study or scientific independence merge is performed.',
    'Byte receipts do not authenticate authorship and observed rechecks do not guarantee race immunity or crash recovery.',
]


def _fail(message):
    raise ValueError(message)


def _require(condition, message):
    if not condition:
        _fail(message)


def _load(path, maximum=native.MAX_INPUT_BYTES):
    data, identity = native._read_file(path, maximum)
    return native._json(data, str(path), True), data, identity


def _reference(value, name):
    native._exact(value, ('directory', 'receipt_sha256'), name)
    native._text(value['directory'], name + ' directory')
    native._digest(value['receipt_sha256'])


def _request(value):
    native._exact(value, ('schema_version', 'previous', 'registry', 'reports', 'sources', 'protocol', 'reason'), 'update input')
    _require(value['schema_version'] == 'screening-update-input/1', 'Unsupported update input schema')
    _reference(value['previous'], 'previous screening')
    _reference(value['registry'], 'new registry')
    native._text(value['reason'], 'update reason')
    native._array(value['reports'], 'reports', native.MAX_REPORTS)
    native._array(value['sources'], 'sources', MAX_SOURCES)
    seen = set()
    for source in value['sources']:
        native._exact(source, ('report_id', 'source_id', 'path', 'sha256', 'bytes'), 'actual local source')
        for key in ('report_id', 'source_id', 'path'):
            native._text(source[key], key)
        native._digest(source['sha256']); native._integer(source['bytes'], 'source bytes')
        _require(source['bytes'] <= MAX_SOURCE_BYTES, 'local source byte limit')
        key = (source['report_id'], source['source_id'])
        _require(key not in seen, 'Duplicate actual local source')
        seen.add(key)
    _require(sum(s['bytes'] for s in value['sources']) <= MAX_TOTAL_BYTES, 'source total byte limit')


def _snapshot(root, expected, kind):
    """Bound before native replay and retain an exact closed snapshot."""
    raw, receipt_identity = native._read_file(root / 'receipt.json', native.MAX_INPUT_BYTES)
    native._digest(expected)
    _require(hashlib.sha256(raw).hexdigest() == expected, kind + ' external receipt mismatch')
    receipt = native._json(raw, kind + ' receipt')
    pins = native._pin_list(receipt['files'])
    _require('receipt.json' not in pins, 'Receipt cannot pin itself')
    pins['receipt.json'] = native._pin('receipt.json', raw)
    _require(len(pins) <= MAX_FILES and sum(p['bytes'] for p in pins.values()) <= MAX_TOTAL_BYTES,
             'checkpoint closure file or byte limit')
    data, identities = native._read_closure(root, pins, MAX_TOTAL_BYTES)
    _require(identities['receipt.json'] == receipt_identity, 'Receipt changed during snapshot')
    if kind == 'screening':
        native.validate(root, expected)
    else:
        registry_tool.validate(root, expected)
    native._recheck(root, data, identities)
    return data, identities


def _ref(member):
    return member['capture_sha256'], member['occurrence_id']


def _source_pins(report):
    return sorted(report['local_sources'], key=lambda item: item['source_id'])


def _derive(value, previous, old_registry, new_registry):
    """Deterministic reuse policy; never creates include/exclude decisions."""
    _request(value)
    protocol = copy.deepcopy(previous['protocol'] if value['protocol'] is None else value['protocol'])
    successor = dict(schema_version='screening-input/1', registry=dict(directory='registry/', receipt_sha256=value['registry']['receipt_sha256']),
                     parent=dict(receipt_sha256=value['previous']['receipt_sha256'], reason=value['reason']),
                     protocol=protocol, reports=copy.deepcopy(value['reports']), decisions=[], views=copy.deepcopy(previous['views']))
    native._checked_input(successor, new_registry)
    old_reports = {r['report_id']: r for r in previous['reports']}
    new_reports = {r['report_id']: r for r in successor['reports']}
    _require(set(old_reports) <= set(new_reports), 'Every previous report must be explicitly retained')
    old_captures = {r['capture_sha256']: r for r in old_registry['captures']}
    new_captures = {r['capture_sha256']: r for r in new_registry['captures']}
    _require(set(old_captures) <= set(new_captures), 'Every previous capture must be retained in the new registry')
    for anchor, row in old_captures.items():
        # Registry sorting can relocate capture directories without changing bytes.
        _require({k: v for k, v in row.items() if k != 'directory'} ==
                 {k: v for k, v in new_captures[anchor].items() if k != 'directory'}, 'Retained capture changed')
    declared = {(r['report_id'], p['source_id']): p for r in successor['reports'] for p in r['local_sources']}
    actual = {(s['report_id'], s['source_id']): s for s in value['sources']}
    _require(set(actual) == set(declared), 'Actual sources must exactly cover current report local_sources')
    for key, source in actual.items():
        _require({k: source[k] for k in ('source_id', 'sha256', 'bytes')} == declared[key], 'Source pin differs from report declaration')
    old_rows = {_ref(r['ref']): r for r in old_registry['occurrences']}
    new_rows = {_ref(r['ref']): r for r in new_registry['occurrences']}
    def owners(reports):
        result = {}
        for report in reports.values():
            for member in report['members']:
                result.setdefault(_ref(member), set()).add(report['report_id'])
        return result
    old_owners, new_owners = owners(old_reports), owners(new_reports)
    protocol_changed = protocol != previous['protocol']
    changes = {}
    for name, old in old_reports.items():
        new = new_reports[name]; reasons = []
        old_members = sorted(map(_ref, old['members'])); new_members = sorted(map(_ref, new['members']))
        if old_members != new_members or any(old_rows[key] != new_rows.get(key) for key in old_members):
            reasons.append('metadata_or_members_changed')
        elif any(old_owners[key] != new_owners.get(key) for key in old_members):
            reasons.append('membership_ownership_changed')
        if protocol_changed:
            reasons.append('protocol_changed')
        if _source_pins(old) != _source_pins(new):
            reasons.append('local_sources_changed')
        changes[name] = reasons
    carried = []; invalidated = []
    for decision in previous['decisions']:
        reasons = list(changes[decision['report_id']])
        if decision['stage'] == 'title_abstract' and 'local_sources_changed' in reasons:
            # TA reading can itself cite a local source. Such evidence must be reread.
            old_local = {s['source_id'] for s in old_reports[decision['report_id']]['local_sources']}
            if not any(e['source_id'] in old_local for e in decision['evidence']):
                reasons.remove('local_sources_changed')
        if reasons:
            invalidated.append(dict(decision_id=decision['decision_id'], report_id=decision['report_id'], reasons=reasons))
        else:
            successor['decisions'].append(copy.deepcopy(decision)); carried.append(decision['decision_id'])
    delta = dict(schema_version='screening-update-delta/1', ancestor_check='explicit_previous_closure_checked',
                 previous_receipt_sha256=value['previous']['receipt_sha256'], registry_receipt_sha256=value['registry']['receipt_sha256'],
                 carried_decision_ids=sorted(carried), invalidated_decisions=sorted(invalidated, key=lambda d: d['decision_id']),
                 new_report_ids=sorted(set(new_reports) - set(old_reports)),
                 report_changes=[dict(report_id=name, reasons=changes[name]) for name in sorted(changes) if changes[name]],
                 prior_source_evidence='declared_pins_only', current_source_evidence='bounded_bytes_retained', limitations=LIMITATIONS)
    native._checked_input(successor, new_registry)
    return successor, delta


def _native_documents(successor, registry_data):
    documents = native._derive(successor, native._json(registry_data['registry.json'], 'new registry'))
    documents['input.json'] = successor
    result = {'registry/' + name: data for name, data in registry_data.items()}
    result.update({name: native._canonical(documents[name]) for name in native.DERIVED_FILES})
    _require(len(result['input.json']) <= native.MAX_INPUT_BYTES, 'Successor input byte limit')
    receipt = native._receipt(successor, [native._pin(name, data) for name, data in result.items()])
    result['receipt.json'] = native._canonical(receipt)
    return result


def _receipt(value, files):
    return dict(schema_version=SCHEMA, files=sorted(files, key=lambda p: p['path']),
                previous_receipt_sha256=value['previous']['receipt_sha256'],
                registry_receipt_sha256=value['registry']['receipt_sha256'],
                ancestor_check='explicit_previous_closure_checked', limitations=LIMITATIONS)


def _overlap(out, path):
    _require(out != path and out not in path.parents and path not in out.parents, 'Output overlaps input/source/checkpoint')


def _build_update(input_definition, out):
    """Agent supplies a full update definition; writes one new, portable closure."""
    input_path = native._safe_path(input_definition); out = native._safe_path(out)
    value, raw, input_identity = _load(input_path); _request(value)
    _require(not os.path.lexists(out), 'Output directory must be new')
    _require(out.parent.is_dir(), 'Output parent must exist')
    _overlap(out, input_path)
    previous_root = native._safe_path(input_path.parent / value['previous']['directory'])
    registry_root = native._safe_path(input_path.parent / value['registry']['directory'])
    _overlap(out, previous_root); _overlap(out, registry_root)
    previous_data, previous_ids = _snapshot(previous_root, value['previous']['receipt_sha256'], 'screening')
    registry_data, registry_ids = _snapshot(registry_root, value['registry']['receipt_sha256'], 'registry')
    previous = native._json(previous_data['input.json'], 'previous screening input', True)
    old_registry = native._json(previous_data['registry/registry.json'], 'previous registry')
    new_registry = native._json(registry_data['registry.json'], 'new registry')
    successor, delta = _derive(value, previous, old_registry, new_registry)
    normalized = copy.deepcopy(value)
    normalized['previous']['directory'] = 'previous/'
    normalized['registry']['directory'] = 'new_registry/'
    data = {'previous/' + name: content for name, content in previous_data.items()}
    data.update({'new_registry/' + name: content for name, content in registry_data.items()})
    observations = []
    for index, source in enumerate(value['sources'], 1):
        path = native._safe_path(input_path.parent / source['path']); _overlap(out, path)
        content, identity = native._read_file(path, min(source['bytes'], MAX_SOURCE_BYTES))
        _require(native._pin('', content)['sha256'] == source['sha256'] and len(content) == source['bytes'], 'Actual local source pin mismatch')
        name = 'sources/%04d.bin' % index
        data[name] = content; normalized['sources'][index - 1]['path'] = name
        observations.append((path, content, identity))
    data.update({'successor/' + name: content for name, content in _native_documents(successor, registry_data).items()})
    data['input.json'] = native._canonical(normalized); data['delta.json'] = native._canonical(delta)
    _require(len(data['input.json']) <= native.MAX_INPUT_BYTES, 'Normalized update input byte limit')
    receipt = native._canonical(_receipt(normalized, [native._pin(name, content) for name, content in data.items()]))
    _require(len(data) + 1 <= MAX_FILES and sum(map(len, data.values())) + len(receipt) <= MAX_TOTAL_BYTES, 'Update total file or byte limit')
    owned = []
    try:
        out.mkdir(); owned.append((out, native._identity(out.lstat())[:3], True))
        for name, content in sorted(data.items()): native._write_file(out, name, content, owned)
        native.validate(out / 'previous', normalized['previous']['receipt_sha256'])
        registry_tool.validate(out / 'new_registry', normalized['registry']['receipt_sha256'])
        native.validate(out / 'successor', hashlib.sha256(data['successor/receipt.json']).hexdigest())
        native._recheck(previous_root, previous_data, previous_ids); native._recheck(registry_root, registry_data, registry_ids)
        for path, content, identity in observations:
            observed, current = native._read_file(path, min(len(content), MAX_SOURCE_BYTES))
            _require(current == identity and observed == content, 'Actual source changed before publication')
        checked, identity = native._read_file(input_path, native.MAX_INPUT_BYTES)
        _require(checked == raw and identity == input_identity, 'Update input changed before publication')
        native._layout(out, data)
        native._write_file(out, 'receipt.json', receipt, owned)
        return native._pin('receipt.json', receipt)
    except BaseException:
        native._cleanup(owned)
        raise


def _validate(directory, expected_sha256=None):
    """Replay retained native validators, source pins, ancestor, delta and successor."""
    root = native._safe_path(directory)
    raw, receipt_identity = native._read_file(root / 'receipt.json', native.MAX_INPUT_BYTES)
    actual_pin = native._pin('receipt.json', raw)
    if expected_sha256 is not None:
        native._digest(expected_sha256)
        _require(actual_pin['sha256'] == expected_sha256, 'Update external receipt mismatch')
    receipt = native._json(raw, 'update receipt')
    native._exact(receipt, ('schema_version', 'files', 'previous_receipt_sha256', 'registry_receipt_sha256', 'ancestor_check', 'limitations'), 'update receipt')
    _require(receipt['schema_version'] == SCHEMA, 'Unsupported update schema')
    pins = native._pin_list(receipt['files'])
    _require('receipt.json' not in pins and {'input.json', 'delta.json'} <= set(pins), 'Missing or unexpected update inventory')
    _require(len(pins) + 1 <= MAX_FILES and sum(p['bytes'] for p in pins.values()) + len(raw) <= MAX_TOTAL_BYTES, 'Update total file or byte limit')
    _require(pins['input.json']['bytes'] <= native.MAX_INPUT_BYTES, 'Update input byte limit')
    closure_pins = dict(pins); closure_pins['receipt.json'] = actual_pin
    data, identities = native._read_closure(root, closure_pins, MAX_TOTAL_BYTES)
    _require(identities['receipt.json'] == receipt_identity, 'Update receipt changed')
    value = native._json(data['input.json'], 'update input', True); _request(value)
    _require(value['previous']['directory'] == 'previous/' and value['registry']['directory'] == 'new_registry/', 'Noncanonical retained checkpoint paths')
    previous_data, _ = _snapshot(root / 'previous', value['previous']['receipt_sha256'], 'screening')
    registry_data, _ = _snapshot(root / 'new_registry', value['registry']['receipt_sha256'], 'registry')
    successor_data, _ = _snapshot(root / 'successor', native._pin('', data['successor/receipt.json'])['sha256'], 'screening')
    previous = native._json(previous_data['input.json'], 'previous input', True)
    successor, delta = _derive(value, previous, native._json(previous_data['registry/registry.json'], 'previous registry'), native._json(registry_data['registry.json'], 'new registry'))
    expected = {'previous/' + name: content for name, content in previous_data.items()}
    expected.update({'new_registry/' + name: content for name, content in registry_data.items()})
    for index, source in enumerate(value['sources'], 1):
        name = 'sources/%04d.bin' % index
        _require(source['path'] == name, 'Noncanonical source path')
        content = data[name]
        _require(len(content) <= MAX_SOURCE_BYTES and len(content) == source['bytes'] and hashlib.sha256(content).hexdigest() == source['sha256'], 'Actual retained source pin mismatch')
        expected[name] = content
    derived_native = _native_documents(successor, registry_data)
    _require(derived_native == successor_data, 'Successor semantic replay mismatch')
    expected.update({'successor/' + name: content for name, content in derived_native.items()})
    expected.update({'input.json': native._canonical(value), 'delta.json': native._canonical(delta)})
    _require(set(expected) == set(pins), 'Unexpected or missing update closure file')
    for name, content in expected.items():
        _require(content == data[name], 'Update semantic replay mismatch: ' + name)
    _require(native._canonical(_receipt(value, [native._pin(name, content) for name, content in expected.items()])) == raw, 'Update receipt semantic replay mismatch')
    native._recheck(root, data, identities)
    return dict(valid=True, receipt=actual_pin, ancestor_check=delta['ancestor_check'], native_parent_check='supplied_not_checked',
                carried_decision_ids=delta['carried_decision_ids'], invalidated_decisions=delta['invalidated_decisions'],
                new_report_ids=delta['new_report_ids'], current_source_evidence='bounded_bytes_retained', prior_source_evidence='declared_pins_only')



def build_update(input_definition, out):
    """Build a new immutable update; malformed inputs fail with bounded ValueError."""
    try:
        return _build_update(input_definition, out)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        raise ValueError('screening update build failed: ' + str(error)[:1000]) from error


def validate(directory, expected_sha256=None):
    """Validate the closed wrapper and replay its canonical native checkpoints."""
    try:
        return _validate(directory, expected_sha256)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        raise ValueError('screening update validation failed: ' + str(error)[:1000]) from error


def main(argv=None):
    class Parser(argparse.ArgumentParser):
        def error(self, message): raise ValueError(message[:400])
    try:
        parser = Parser(description=__doc__)
        commands = parser.add_subparsers(dest='command', required=True)
        build = commands.add_parser('build'); build.add_argument('--input', required=True); build.add_argument('--out', required=True)
        check = commands.add_parser('validate'); check.add_argument('directory'); check.add_argument('--expected-sha256')
        args = parser.parse_args(argv)
        result = build_update(args.input, args.out) if args.command == 'build' else validate(args.directory, args.expected_sha256)
        sys.stdout.write(native._canonical(result).decode('utf-8'))
        return 0
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        message = ('screening update: ' + str(error).replace('\n', ' ')).encode('utf-8', errors='replace')[:2047]
        sys.stderr.write(message.decode('utf-8', errors='ignore') + '\n')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
