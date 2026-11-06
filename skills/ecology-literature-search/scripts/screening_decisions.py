#!/usr/bin/env python3
"""Explicit, portable screening checkpoints; supplied decisions are not scientific validation."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

import screening_registry

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_CLOSURE_BYTES = 256 * 1024 * 1024
MAX_DERIVED_BYTES = 256 * 1024 * 1024
MAX_FILES = 10000
MAX_REPORTS = 10000
MAX_DECISIONS = 100000
MAX_EDGES = 100000
MAX_VIEWS = 100
MAX_REPORT_VIEW_STAGES = 1000000
MAX_JSON_DEPTH = 32
MAX_JSON_NODES = 1000000
MAX_STRING_BYTES = 1024 * 1024
STAGES = ('title_abstract', 'fulltext')
LAYERS = ('ai_draft', 'human_supplied')
ORIGINS = ('synthetic', 'actual_supplied')
REPORT_ORIGINS = ('search_derived', 'local_only')
OUTCOMES = ('include', 'exclude', 'pending', 'unassessed', 'conflicted')
PENDING = ('uncertain', 'missing_fulltext', 'paywall', 'unread', 'parse_failed',
           'missing_material', 'reassessment_required')
DERIVED_FILES = ('input.json', 'reports.json', 'decisions.json', 'counts.json')
LIMITATIONS = [
    'Report mappings, protocol approval, actors, decisions, and reading evidence are supplied declarations, not authenticated human review or scientific truth.',
    'Report counts are not independent study counts; local-only reports are separate from search-derived reports.',
    'AI and human layers, and synthetic and actual supplied origins, never substitute for each other.',
    'Local source references do not establish possession, access, or reading of a full text.',
    'Parent is a supplied history reference only; ancestry and freshness are not checked.',
    'An external receipt anchors bytes, not authenticity; observed rechecks do not guarantee race immunity or crash recovery.',
]


class ScreeningError(ValueError):
    pass


def _fail(message):
    raise ScreeningError(message)


def _exact(value, keys, name):
    if type(value) is not dict or set(value) != set(keys):
        _fail('closed object shape: ' + name)


def _text(value, name):
    if type(value) is not str or not value.strip() or len(value.encode('utf-8')) > MAX_STRING_BYTES:
        _fail('nonempty bounded string required: ' + name)
    return value


def _integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        _fail('integer required: ' + name)
    return value


def _digest(value):
    if type(value) is not str or re.fullmatch('[0-9a-f]{64}', value) is None:
        _fail('sha256 must be 64 lowercase hex characters')
    return value


def _array(value, name, maximum):
    if type(value) is not list or len(value) > maximum:
        _fail('array limit or type: ' + name)
    return value


def _choice(value, choices, name):
    if type(value) is not str or value not in choices:
        _fail('invalid ' + name)


def _safe_path(value):
    path = Path(os.path.abspath(os.fspath(value)))
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        try:
            if stat.S_ISLNK(current.lstat().st_mode):
                _fail('symlink path is not permitted')
        except FileNotFoundError:
            pass
    return path


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read_file(path, maximum):
    path = _safe_path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
        _fail('nonregular file or byte limit')
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as handle:
        opened = os.fstat(handle.fileno())
        if not stat.S_ISREG(opened.st_mode) or _identity(opened) != _identity(before):
            _fail('nonregular file or file changed before read')
        data = handle.read(maximum + 1)
        after = os.fstat(handle.fileno())
    if len(data) > maximum or len(data) != before.st_size or _identity(after) != _identity(before) or _identity(path.lstat()) != _identity(before):
        _fail('file changed during read or byte limit')
    return data, _identity(before)


def _json(raw, name, input_bounds=False):
    # Scan nesting and token counts BEFORE json.loads allocates the object graph.
    depth = nodes = index = 0
    limit = MAX_JSON_NODES if input_bounds else 4 * MAX_JSON_NODES
    while index < len(raw):
        char = raw[index]
        if char in (123, 91):
            depth += 1; nodes += 1
            if depth > MAX_JSON_DEPTH: _fail('JSON depth limit: ' + name)
        elif char in (125, 93):
            depth -= 1
        elif char == 34:
            nodes += 1; start = index; index += 1
            while index < len(raw):
                if raw[index] == 92: index += 2; continue
                if raw[index] == 34: break
                index += 1
            if input_bounds and index - start > 6 * MAX_STRING_BYTES + 2:
                _fail('JSON string limit: ' + name)
        elif char not in b' \r\n\t,:':
            nodes += 1; start = index
            while index + 1 < len(raw) and raw[index + 1] not in b' \r\n\t,]}:{[':
                index += 1
                if index - start >= 128: _fail('JSON number token limit: ' + name)
        if nodes > limit: _fail('JSON node limit: ' + name)
        index += 1
    def pairs(items):
        value = {}
        for key, child in items:
            if key in value: _fail('duplicate JSON key: ' + name)
            value[key] = child
        return value
    def constant(value):
        _fail('nonfinite JSON number: ' + name)
    try:
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise ScreeningError('invalid bounded JSON: ' + name) from error
    pending = [(value, 0)]; seen = 0
    while pending:
        child, level = pending.pop(); seen += 1
        if seen > limit: _fail('JSON node limit: ' + name)
        if type(child) is str:
            if len(child.encode('utf-8')) > MAX_STRING_BYTES: _fail('JSON string limit: ' + name)
        elif type(child) is float and not math.isfinite(child):
            _fail('nonfinite JSON number: ' + name)
        elif type(child) in (dict, list):
            if level >= MAX_JSON_DEPTH: _fail('JSON depth limit: ' + name)
            if type(child) is dict:
                pending.extend((key, level + 1) for key in child)
                pending.extend((item, level + 1) for item in child.values())
            else: pending.extend((item, level + 1) for item in child)
    return value


def _canonical(value):
    # iterencode avoids constructing an oversized intermediate string.
    parts = []; size = 1
    encoder = json.JSONEncoder(ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
    for part in encoder.iterencode(value):
        data = part.encode('utf-8'); size += len(data)
        if size > MAX_DERIVED_BYTES: _fail('derived byte limit')
        parts.append(data)
    return b''.join(parts) + b'\n'


def _pin(name, raw):
    return {'path': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def _pin_list(value):
    _array(value, 'file inventory', MAX_FILES - 1)
    result = {}
    for pin in value:
        _exact(pin, ('path', 'sha256', 'bytes'), 'file pin')
        name = _text(pin['path'], 'pin path')
        path = PurePosixPath(name)
        if len(name.encode('utf-8')) > 4096 or len(path.parts) > 16 or path.is_absolute() or path.as_posix() != name or any(p in ('', '.', '..') for p in path.parts) or '\\' in name:
            _fail('escaping or noncanonical inventory path')
        _digest(pin['sha256']); _integer(pin['bytes'], 'pin bytes')
        if name in result: _fail('duplicate inventory path')
        result[name] = pin
    return result


def _layout(root, files):
    """Inspect only directories implied by a closed file list, with bounded entries."""
    tree = defaultdict(dict)
    for name in files:
        path = PurePosixPath(name)
        for index, part in enumerate(path.parts):
            parent = '/'.join(path.parts[:index])
            kind = 'file' if index == len(path.parts) - 1 else 'directory'
            if part in tree[parent] and tree[parent][part] != kind: _fail('inventory file/directory collision')
            tree[parent][part] = kind
    _safe_path(root)
    if not stat.S_ISDIR(root.lstat().st_mode): _fail('closure root must be a directory')
    for parent, expected in tree.items():
        found = set()
        with os.scandir(root / parent) as entries:
            for entry in entries:
                if entry.name not in expected or len(found) >= len(expected): _fail('unexpected closure entry')
                mode = entry.stat(follow_symlinks=False).st_mode
                if not (stat.S_ISREG(mode) if expected[entry.name] == 'file' else stat.S_ISDIR(mode)):
                    _fail('symlink or nonregular closure entry')
                found.add(entry.name)
        if found != set(expected): _fail('missing closure entry')


def _read_closure(root, pins, maximum):
    _layout(root, pins)
    if len(pins) > MAX_FILES or sum(p['bytes'] for p in pins.values()) > maximum:
        _fail('closure file or byte limit')
    data = {}; identities = {}; total = 0
    for name, pin in sorted(pins.items()):
        raw, identity = _read_file(root / name, min(pin['bytes'], maximum - total))
        if _pin(name, raw) != pin: _fail('closure pin mismatch')
        total += len(raw); data[name] = raw; identities[name] = identity
    return data, identities


def _registry_source(root, expected_sha256):
    raw, identity = _read_file(root / 'receipt.json', MAX_CLOSURE_BYTES)
    pin = _pin('receipt.json', raw)
    if pin['sha256'] != expected_sha256: _fail('registry external receipt mismatch')
    receipt = _json(raw, 'registry receipt')
    pins = _pin_list(receipt['files'])
    if 'receipt.json' in pins: _fail('registry receipt cannot pin itself')
    pins['receipt.json'] = pin
    data, identities = _read_closure(root, pins, MAX_CLOSURE_BYTES)
    if identities['receipt.json'] != identity: _fail('registry receipt changed')
    # Public validator retains its own existing bounds, replay isolation and timeout.
    screening_registry.validate(root, expected_sha256)
    _recheck(root, data, identities)
    return data, identities


def _recheck(root, data, identities):
    _layout(root, data)
    for name, original in data.items():
        raw, identity = _read_file(root / name, len(original))
        if identity != identities[name] or hashlib.sha256(raw).digest() != hashlib.sha256(original).digest():
            _fail('source changed before publication')


def _ref(value):
    _exact(value, ('capture_sha256', 'occurrence_id'), 'member reference')
    return _digest(value['capture_sha256']), _text(value['occurrence_id'], 'occurrence id')


def _checked_input(value, registry):
    _exact(value, ('schema_version', 'registry', 'parent', 'protocol', 'reports', 'decisions', 'views'), 'input')
    if value['schema_version'] != 'screening-input/1': _fail('input schema version')
    _exact(value['registry'], ('directory', 'receipt_sha256'), 'registry reference')
    _text(value['registry']['directory'], 'registry directory'); _digest(value['registry']['receipt_sha256'])
    if value['parent'] is not None:
        _exact(value['parent'], ('receipt_sha256', 'reason'), 'parent')
        _digest(value['parent']['receipt_sha256']); _text(value['parent']['reason'], 'parent reason')
    protocol = value['protocol']
    _exact(protocol, ('protocol_id', 'version', 'criteria', 'approval_status'), 'protocol')
    _text(protocol['protocol_id'], 'protocol id'); _integer(protocol['version'], 'protocol version', 1)
    _choice(protocol['approval_status'], ('not_supplied', 'supplied_declared'), 'approval declaration')
    criteria = {}; priorities = set()
    for criterion in _array(protocol['criteria'], 'criteria', MAX_EDGES):
        _exact(criterion, ('criterion_id', 'stage', 'description', 'priority'), 'criterion')
        name = _text(criterion['criterion_id'], 'criterion id')
        _choice(criterion['stage'], STAGES, 'criterion stage'); _text(criterion['description'], 'criterion description')
        _integer(criterion['priority'], 'criterion priority', 1)
        priority = (criterion['stage'], criterion['priority'])
        if name in criteria or priority in priorities: _fail('duplicate criterion id or stage priority')
        criteria[name] = criterion; priorities.add(priority)
    known_refs = {_ref(row['ref']) for row in registry['occurrences']}
    reports = {}; report_sources = {}; membership = defaultdict(set); member_count = local_count = 0
    for report in _array(value['reports'], 'reports', MAX_REPORTS):
        _exact(report, ('report_id', 'members', 'local_sources', 'reason'), 'report')
        name = _text(report['report_id'], 'report id'); _text(report['reason'], 'report reason')
        if name in reports: _fail('duplicate report id')
        members = _array(report['members'], 'members', MAX_EDGES)
        sources = _array(report['local_sources'], 'local sources', MAX_EDGES)
        member_count += len(members); local_count += len(sources)
        if member_count > MAX_EDGES or local_count > MAX_EDGES: _fail('member or local source edge limit')
        if not members and not sources: _fail('zero-member report requires local sources')
        refs = set()
        for member in members:
            key = _ref(member)
            if key not in known_refs or key in refs: _fail('unknown or duplicate member reference')
            refs.add(key); membership[key].add(name)
        member_ids = Counter(r[1] for r in refs)
        source_ids = set()
        for source in sources:
            _exact(source, ('source_id', 'sha256', 'bytes'), 'local source')
            source_id = _text(source['source_id'], 'local source id')
            _digest(source['sha256']); _integer(source['bytes'], 'local source bytes')
            if source_id in source_ids or source_id in member_ids: _fail('local source id is not unique within report')
            source_ids.add(source_id)
        reports[name] = report
        report_sources[name] = member_ids + Counter(source_ids)
    decisions = {}; evidence_count = criterion_count = 0
    for decision in _array(value['decisions'], 'decisions', MAX_DECISIONS):
        _exact(decision, ('decision_id', 'report_id', 'stage', 'actor_id', 'layer', 'origin', 'outcome', 'criterion_ids', 'pending_reason', 'reason', 'evidence'), 'decision')
        name = _text(decision['decision_id'], 'decision id')
        if name in decisions: _fail('duplicate decision id')
        report_id = _text(decision['report_id'], 'decision report id')
        if report_id not in reports: _fail('unknown decision report')
        _choice(decision['stage'], STAGES, 'decision stage'); _choice(decision['layer'], LAYERS, 'decision layer')
        _choice(decision['origin'], ORIGINS, 'decision origin'); _choice(decision['outcome'], OUTCOMES[:3], 'decision outcome')
        _text(decision['actor_id'], 'actor id'); _text(decision['reason'], 'decision reason')
        reasons = _array(decision['criterion_ids'], 'criterion ids', MAX_EDGES)
        criterion_count += len(reasons)
        if criterion_count > MAX_EDGES: _fail('criterion edge limit')
        seen_reasons = set()
        for reason in reasons:
            _text(reason, 'decision criterion id')
            if reason not in criteria or criteria[reason]['stage'] != decision['stage'] or reason in seen_reasons:
                _fail('unknown, repeated or wrong-stage criterion')
            seen_reasons.add(reason)
        evidence = _array(decision['evidence'], 'evidence', MAX_EDGES); evidence_count += len(evidence)
        if evidence_count > MAX_EDGES: _fail('evidence edge limit')
        sources = report_sources[report_id]
        read = False
        for item in evidence:
            _exact(item, ('source_id', 'locator', 'read_scope'), 'evidence')
            source_id = _text(item['source_id'], 'evidence source id'); _text(item['locator'], 'evidence locator')
            _choice(item['read_scope'], ('metadata', 'title_abstract', 'fulltext', 'not_read'), 'read scope')
            if sources[source_id] != 1: _fail('unknown or ambiguous evidence source id')
            if item['read_scope'] in (('title_abstract', 'fulltext') if decision['stage'] == 'title_abstract' else ('fulltext',)):
                read = True
        if decision['outcome'] == 'pending':
            if reasons: _fail('pending cannot have exclusion criteria')
            _choice(decision['pending_reason'], PENDING, 'pending reason')
        else:
            if decision['pending_reason'] is not None or not read: _fail('include/exclude requires appropriate supplied reading evidence and null pending reason')
            if (decision['outcome'] == 'exclude') != bool(reasons): _fail('only exclude requires nonempty criteria')
        decisions[name] = decision
    views = {}; actor_edges = 0
    for view in _array(value['views'], 'views', MAX_VIEWS):
        _exact(view, ('view_id', 'layer', 'origin', 'actor_ids'), 'view')
        name = _text(view['view_id'], 'view id')
        if name in views: _fail('duplicate view id')
        _choice(view['layer'], LAYERS, 'view layer'); _choice(view['origin'], ORIGINS, 'view origin')
        actors = _array(view['actor_ids'], 'view actors', MAX_EDGES); actor_edges += len(actors)
        for actor in actors: _text(actor, 'view actor')
        if not actors or len(set(actors)) != len(actors) or actor_edges > MAX_EDGES: _fail('empty, duplicate or excessive view actors')
        views[name] = view
    if len(reports) * len(views) * 2 > MAX_REPORT_VIEW_STAGES: _fail('report x view x stage limit')
    return criteria, reports, membership, decisions, views


def _derive(value, registry):
    criteria, reports, membership, decisions, views = _checked_input(value, registry)
    conflicted = set().union(*(owners for owners in membership.values() if len(owners) > 1)) if membership else set()
    report_rows = [{**reports[name], 'report_origin': 'search_derived' if reports[name]['members'] else 'local_only',
                    'membership_status': 'membership_conflicted' if name in conflicted else 'resolved'} for name in sorted(reports)]
    report_doc = {'schema_version': 'screening-reports/1', 'reports': report_rows,
                  'membership_conflicted': sorted(conflicted),
                  'unassigned_occurrences': sorted((row['ref'] for row in registry['occurrences'] if _ref(row['ref']) not in membership), key=_ref),
                  'limitations': LIMITATIONS}
    index = defaultdict(lambda: defaultdict(list))
    for decision in decisions.values():
        index[(decision['layer'], decision['origin'], decision['stage'], decision['report_id'])][decision['actor_id']].append(decision)
    counts = []
    for name in sorted(views):
        view = views[name]; stages = {}; eligible = {}
        actors = set(view['actor_ids'])
        for stage in STAGES:
            by_origin = {}
            for origin in REPORT_ORIGINS:
                denominator = [r['report_id'] for r in report_rows if r['membership_status'] == 'resolved' and r['report_origin'] == origin]
                if stage == 'fulltext': denominator = eligible[origin]
                result = {'denominator': denominator, **{outcome: [] for outcome in OUTCOMES},
                          'exclusion_buckets': {}, 'pending_annotations': {}}
                for report_id in denominator:
                    supplied = index.get((view['layer'], view['origin'], stage, report_id), {})
                    present = [items for actor, items in supplied.items() if actor in actors]
                    records = [d for items in present for d in items]
                    outcomes = {d['outcome'] for d in records}
                    duplicate = any(len(items) > 1 for items in present)
                    if not records: outcome = 'unassessed'
                    elif duplicate or {'include', 'exclude'} <= outcomes: outcome = 'conflicted'
                    elif 'pending' in outcomes or len(present) < len(actors): outcome = 'pending'
                    else: outcome = next(iter(outcomes))
                    result[outcome].append(report_id)
                    if outcome == 'exclude':
                        primary = min((reason for d in records for reason in d['criterion_ids']), key=lambda r: criteria[r]['priority'])
                        result['exclusion_buckets'].setdefault(primary, []).append(report_id)
                    if outcome == 'pending':
                        for reason in sorted({d['pending_reason'] for d in records if d['outcome'] == 'pending'}):
                            result['pending_annotations'].setdefault(reason, []).append(report_id)
                result['counts'] = {key: len(result[key]) for key in ('denominator',) + OUTCOMES}
                by_origin[origin] = result
                if stage == 'title_abstract': eligible[origin] = result['include']
            stages[stage] = by_origin
        fulltext_eligible = set(eligible['search_derived'] + eligible['local_only'])
        inapplicable = sorted(d['decision_id'] for d in decisions.values() if d['stage'] == 'fulltext'
                              and d['layer'] == view['layer'] and d['origin'] == view['origin']
                              and d['actor_id'] in actors and d['report_id'] not in fulltext_eligible)
        counts.append({**view, 'stages': stages, 'inapplicable_fulltext_decision_ids': inapplicable})
    return {'reports.json': report_doc,
            'decisions.json': {'schema_version': 'screening-decisions/1', 'decisions': [decisions[k] for k in sorted(decisions)], 'limitations': LIMITATIONS},
            'counts.json': {'schema_version': 'screening-counts/1', 'views': counts, 'limitations': LIMITATIONS}}


def _receipt(value, files):
    return {'schema_version': 'screening-receipt/1', 'files': sorted(files, key=lambda p: p['path']),
            'registry_receipt_sha256': value['registry']['receipt_sha256'], 'parent': value['parent'],
            'parent_check': 'absent' if value['parent'] is None else 'supplied_not_checked', 'limitations': LIMITATIONS}


def _write_file(root, name, data, owned):
    _safe_path(root)
    if not owned or _identity(root.lstat())[:3] != owned[0][1]: _fail('owned output root changed')
    path = root / name
    parent = root
    for part in PurePosixPath(name).parts[:-1]:
        parent = parent / part
        if not parent.exists():
            parent.mkdir(); owned.append((parent, _identity(parent.lstat())[:3], True))
        if not stat.S_ISDIR(parent.lstat().st_mode): _fail('output parent changed')
    with path.open('xb') as handle:
        owned.append((path, _identity(os.fstat(handle.fileno()))[:3], False))
        if handle.write(data) != len(data): _fail('short output write')
    written, _ = _read_file(path, len(data))
    if written != data: _fail('output write verification failed')


def _cleanup(owned):
    errors = []
    for path, identity, directory in reversed(owned):
        try:
            if _identity(path.lstat())[:3] != identity: _fail('owned output identity changed')
            path.rmdir() if directory else path.unlink()
        except FileNotFoundError: pass
        except (OSError, ScreeningError) as error: errors.append(str(error)[:200])
    if errors: _fail('cleanup failed; residual output: ' + '; '.join(errors)[:600])


def _build(input_definition, out):
    input_path = _safe_path(input_definition); out = _safe_path(out)
    raw, input_identity = _read_file(input_path, MAX_INPUT_BYTES)
    value = _json(raw, 'input', True)
    _exact(value, ('schema_version', 'registry', 'parent', 'protocol', 'reports', 'decisions', 'views'), 'input')
    _exact(value['registry'], ('directory', 'receipt_sha256'), 'registry reference')
    source = _safe_path(input_path.parent / _text(value['registry']['directory'], 'registry directory'))
    _digest(value['registry']['receipt_sha256'])
    if out == input_path or out in input_path.parents or out == source or out in source.parents or source in out.parents:
        _fail('output overlaps input or registry')
    if out.exists(): _fail('output directory must be new')
    source_data, source_identities = _registry_source(source, value['registry']['receipt_sha256'])
    registry = _json(source_data['registry.json'], 'registry')
    documents = _derive(value, registry)
    value['registry']['directory'] = 'registry/'
    documents['input.json'] = value
    payloads = {name: _canonical(documents[name]) for name in DERIVED_FILES}
    if len(payloads['input.json']) > MAX_INPUT_BYTES: _fail('normalized input byte limit')
    if len(source_data) + len(payloads) + 1 > MAX_FILES or sum(map(len, payloads.values())) > MAX_DERIVED_BYTES:
        _fail('output file or derived byte limit')
    pins = [_pin('registry/' + name, data) for name, data in source_data.items()] + [_pin(name, data) for name, data in payloads.items()]
    receipt = _canonical(_receipt(value, pins))
    if sum(map(len, payloads.values())) + len(receipt) > MAX_DERIVED_BYTES: _fail('derived byte limit')
    owned = []
    try:
        out.mkdir(); owned.append((out, _identity(out.lstat())[:3], True))
        for name, data in sorted(source_data.items()): _write_file(out, 'registry/' + name, data, owned)
        screening_registry.validate(out / 'registry', value['registry']['receipt_sha256'])
        for name in DERIVED_FILES: _write_file(out, name, payloads[name], owned)
        _layout(out, {p['path'] for p in pins})
        _recheck(source, source_data, source_identities)
        check, identity = _read_file(input_path, MAX_INPUT_BYTES)
        if check != raw or identity != input_identity: _fail('input changed before publication')
        _write_file(out, 'receipt.json', receipt, owned)
        return _pin('receipt.json', receipt)
    except BaseException as error:
        try: _cleanup(owned)
        except ScreeningError as cleanup: raise ScreeningError(str(error)[:400] + '; ' + str(cleanup)) from error
        raise


def build_screening(input_definition, out):
    try:
        return _build(input_definition, out)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        raise ScreeningError('screening build failed: ' + str(error)[:1000]) from error


def _validate(directory, expected_sha256):
    root = _safe_path(directory)
    if expected_sha256 is not None: _digest(expected_sha256)
    raw, receipt_identity = _read_file(root / 'receipt.json', MAX_DERIVED_BYTES)
    receipt_pin = _pin('receipt.json', raw)
    if expected_sha256 is not None and receipt_pin['sha256'] != expected_sha256: _fail('external receipt mismatch')
    receipt = _json(raw, 'receipt')
    _exact(receipt, ('schema_version', 'files', 'registry_receipt_sha256', 'parent', 'parent_check', 'limitations'), 'receipt')
    pins = _pin_list(receipt['files'])
    own = {name: pin for name, pin in pins.items() if name in DERIVED_FILES}
    nested = {name: pin for name, pin in pins.items() if name.startswith('registry/')}
    if set(own) != set(DERIVED_FILES) or len(own) + len(nested) != len(pins): _fail('unexpected or missing pinned output')
    if own['input.json']['bytes'] > MAX_INPUT_BYTES: _fail('input byte limit')
    _layout(root, set(pins) | {'receipt.json'})
    if sum(p['bytes'] for p in own.values()) + len(raw) > MAX_DERIVED_BYTES or sum(p['bytes'] for p in nested.values()) > MAX_CLOSURE_BYTES:
        _fail('derived or registry closure byte limit')
    data = {}; identities = {'receipt.json': receipt_identity}
    for name, pin in sorted(pins.items()):
        maximum = min(pin['bytes'], MAX_INPUT_BYTES) if name == 'input.json' else pin['bytes']
        content, identity = _read_file(root / name, maximum)
        if _pin(name, content) != pin: _fail('output pin mismatch')
        data[name] = content; identities[name] = identity
    value = _json(data['input.json'], 'input', True)
    _exact(value, ('schema_version', 'registry', 'parent', 'protocol', 'reports', 'decisions', 'views'), 'input')
    _exact(value['registry'], ('directory', 'receipt_sha256'), 'registry reference')
    if value['registry']['directory'] != 'registry/': _fail('noncanonical nested registry directory')
    screening_registry.validate(root / 'registry', value['registry']['receipt_sha256'])
    registry = _json(data['registry/registry.json'], 'registry')
    documents = _derive(value, registry); documents['input.json'] = value
    for name in DERIVED_FILES:
        if _canonical(documents[name]) != data[name]: _fail('derived semantic replay mismatch: ' + name)
    if _canonical(_receipt(value, [_pin(n, d) for n, d in data.items()])) != raw: _fail('receipt semantic replay mismatch')
    data['receipt.json'] = raw
    _recheck(root, data, identities)
    return {'valid': True, 'receipt': receipt_pin, 'report_count': len(value['reports']), 'parent_check': receipt['parent_check']}


def validate(directory, expected_sha256=None):
    try:
        return _validate(directory, expected_sha256)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        raise ScreeningError('screening validation failed: ' + str(error)[:1000]) from error


def main(argv=None):
    class Parser(argparse.ArgumentParser):
        def error(self, message): raise ScreeningError(message[:400])
    try:
        parser = Parser(description=__doc__)
        commands = parser.add_subparsers(dest='command', required=True)
        build = commands.add_parser('build'); build.add_argument('--input', required=True); build.add_argument('--out', required=True)
        check = commands.add_parser('validate'); check.add_argument('directory'); check.add_argument('--expected-sha256')
        args = parser.parse_args(argv)
        result = build_screening(args.input, args.out) if args.command == 'build' else validate(args.directory, args.expected_sha256)
        sys.stdout.write(_canonical(result).decode('utf-8'))
        return 0
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        text = ('screening decisions: ' + str(error).replace('\n', ' ')).encode('utf-8', errors='replace')[:2047]
        sys.stderr.write(text.decode('utf-8', errors='ignore') + '\n')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
