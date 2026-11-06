#!/usr/bin/env python3
"""Seal explicit screening/job declarations, then separately initialize trusted B1."""
import argparse
import hashlib
import os
from pathlib import Path, PurePosixPath
import selectors
import signal
import stat
import subprocess
import sys
import time

import screening_decisions as screening

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_MANIFEST_BYTES = 16 * 1024 * 1024
MAX_CLOSURE_BYTES = 512 * 1024 * 1024
MAX_FILES = 100000
MAX_JOBS = 10000
MAX_SOURCES = 100000
B1_TIMEOUT_SECONDS = 300
MAX_B1_OUTPUT_BYTES = 1024 * 1024
PAYLOADS = ('input.json', 'manifest.json', 'handoff.json')
LIMITATIONS = [
    'Mappings, supplied decisions, actors, reading evidence and source declarations are not authenticated human review or scientific truth.',
    'The handoff seals screening and prepared manifest bytes, not actual source availability, reader availability or the remaining B1 dependencies.',
    'Actual sources and protocol/split/runtime dependencies require separate successful current trusted B1 init and validate.',
    'Report and paper identities are explicitly mapped, not inferred; report counts are not independent study counts.',
    'Optional audit_map and runtime are separate caller-supplied B1 inputs, not authenticated by this receipt.',
    'Handoff publication and B1 initialization are separate operations; a failed init preserves the handoff.',
    'External hashes anchor bytes, not authenticity; observed rechecks do not guarantee race immunity or crash recovery.',
]


class BridgeError(ValueError):
    pass


def _fail(message):
    raise BridgeError(message)


# Reuse the accepted S2b bounded, symlink-rejecting I/O, JSON and owned cleanup.
_exact = screening._exact
_digest = screening._digest
_integer = screening._integer
_safe_path = screening._safe_path
_read_file = screening._read_file
_json = screening._json
_canonical = screening._canonical
_pin = screening._pin
_layout = screening._layout
_recheck = screening._recheck
_write_file = screening._write_file
_cleanup = screening._cleanup


def _text(value, name):
    screening._text(value, name)
    if len(value.encode('utf-8')) > 4096: _fail('string exceeds 4 KiB: ' + name)
    return value


def _array(value, name, maximum):
    return screening._array(value, name, maximum)


def _relative(value, name):
    text = _text(value, name)
    path = PurePosixPath(text)
    if path.is_absolute() or path.as_posix() != text or len(path.parts) > 32 or any(p in ('', '.', '..') for p in path.parts) or '\\' in text:
        _fail('relative canonical path required: ' + name)
    return text


def _overlap(left, right):
    return left == right or left in right.parents or right in left.parents


def _pins(value):
    result = {}
    for pin in _array(value, 'file inventory', MAX_FILES - 1):
        _exact(pin, ('path', 'sha256', 'bytes'), 'file pin')
        name = _relative(pin['path'], 'inventory path')
        _digest(pin['sha256']); _integer(pin['bytes'], 'pin bytes')
        if name in result: _fail('duplicate inventory path')
        result[name] = pin
    return result


def _read_inventory(root, pins):
    if len(pins) > MAX_FILES or sum(p['bytes'] for p in pins.values()) > MAX_CLOSURE_BYTES:
        _fail('handoff closure file or byte limit')
    _layout(root, pins)
    data = {}; identities = {}; total = 0
    for name, pin in sorted(pins.items()):
        raw, identity = _read_file(root / name, min(pin['bytes'], MAX_CLOSURE_BYTES - total))
        if _pin(name, raw) != pin: _fail('closure pin mismatch: ' + name)
        total += len(raw); data[name] = raw; identities[name] = identity
    return data, identities


def _screening_source(root, expected):
    _digest(expected)
    raw, identity = _read_file(root / 'receipt.json', MAX_INPUT_BYTES)
    receipt_pin = _pin('receipt.json', raw)
    if receipt_pin['sha256'] != expected: _fail('screening external receipt mismatch')
    receipt = _json(raw, 'screening receipt', True)
    pins = _pins(receipt['files'])
    if 'receipt.json' in pins: _fail('screening receipt cannot pin itself')
    pins['receipt.json'] = receipt_pin
    data, identities = _read_inventory(root, pins)
    if identities['receipt.json'] != identity: _fail('screening receipt changed')
    screening.validate(root, expected)
    _recheck(root, data, identities)
    return data, identities


def _checked_input(value):
    _exact(value, ('schema_version', 'screening', 'manifest', 'view_id', 'bindings'), 'handoff input')
    if value['schema_version'] != 'screening-handoff-input/1': _fail('handoff input schema version')
    _exact(value['screening'], ('directory', 'receipt_sha256'), 'screening reference')
    # Intake may refer to existing absolute or definition-relative sources.
    _text(value['screening']['directory'], 'screening directory'); _digest(value['screening']['receipt_sha256'])
    _exact(value['manifest'], ('path', 'sha256', 'bytes'), 'manifest reference')
    _text(value['manifest']['path'], 'manifest path'); _digest(value['manifest']['sha256'])
    _integer(value['manifest']['bytes'], 'manifest bytes')
    if value['manifest']['bytes'] > MAX_MANIFEST_BYTES: _fail('manifest byte limit')
    _text(value['view_id'], 'view id')
    _array(value['bindings'], 'job bindings', MAX_JOBS)


def _derive(value, manifest_raw, source_data):
    _checked_input(value)
    if _pin(value['manifest']['path'], manifest_raw) != value['manifest']: _fail('manifest pin mismatch')
    manifest = _json(manifest_raw, 'prepared manifest', True)
    if type(manifest) is not dict or manifest.get('schema_version') != 'batch-manifest/1': _fail('prepared manifest schema version')
    jobs = {}
    edge_count = 0
    for job in _array(manifest.get('jobs'), 'manifest jobs', MAX_JOBS):
        if type(job) is not dict: _fail('manifest job must be object')
        job_id = _text(job.get('job_id'), 'job id')
        _text(job.get('paper_id'), 'paper id')
        if job_id in jobs: _fail('duplicate manifest job id')
        pins = {}
        for pin in _array(job.get('source_pins'), 'job source pins', MAX_SOURCES):
            if type(pin) is not dict or not {'path', 'sha256', 'bytes'} <= set(pin): _fail('job source pin shape')
            name = _relative(pin['path'], 'job source path'); _digest(pin['sha256']); _integer(pin['bytes'], 'source bytes')
            if name in pins: _fail('duplicate job source path')
            pins[name] = pin
            edge_count += 1
            if edge_count > MAX_SOURCES: _fail('source edge limit')
        jobs[job_id] = (job, pins)
    if not jobs: _fail('nonempty prepared jobs required')
    reports_doc = _json(source_data['reports.json'], 'screening reports', True)
    reports = {r['report_id']: r for r in reports_doc['reports']}
    counts = _json(source_data['counts.json'], 'screening counts', True)
    views = [v for v in counts['views'] if v['view_id'] == value['view_id']]
    if len(views) != 1: _fail('unknown or duplicate screening view')
    view = views[0]
    included = set().union(*(set(view['stages']['fulltext'][origin]['include']) for origin in ('search_derived', 'local_only')))
    seen_jobs = set(); seen_reports = set(); rows = []; binding_edges = 0
    for binding in value['bindings']:
        _exact(binding, ('job_id', 'report_id', 'sources'), 'job binding')
        job_id = _text(binding['job_id'], 'binding job id'); report_id = _text(binding['report_id'], 'binding report id')
        if job_id in seen_jobs or job_id not in jobs: _fail('unknown or duplicate bound job')
        if report_id in seen_reports or report_id not in reports: _fail('unknown or duplicate bound report')
        report = reports[report_id]
        if report['membership_status'] != 'resolved' or report_id not in included: _fail('bound report requires resolved membership and selected fulltext include')
        seen_jobs.add(job_id); seen_reports.add(report_id)
        job, job_pins = jobs[job_id]
        local = {source['source_id']: source for source in report['local_sources']}
        seen_paths = set(); seen_sources = set(); sources = []
        for binding_source in _array(binding['sources'], 'source bindings', MAX_SOURCES):
            _exact(binding_source, ('path', 'source_id'), 'source binding')
            path = _relative(binding_source['path'], 'bound source path'); source_id = _text(binding_source['source_id'], 'source id')
            if path in seen_paths or path not in job_pins: _fail('unknown or duplicate bound source path')
            if source_id in seen_sources or source_id not in local: _fail('unknown or duplicate bound local source')
            pin = job_pins[path]; source = local[source_id]
            if any(pin[k] != source[k] for k in ('sha256', 'bytes')): _fail('bound local source pin mismatch')
            seen_paths.add(path); seen_sources.add(source_id); binding_edges += 1
            if binding_edges > MAX_SOURCES: _fail('source binding edge limit')
            sources.append({'path': path, 'source_id': source_id, 'sha256': pin['sha256'], 'bytes': pin['bytes']})
        if seen_paths != set(job_pins): _fail('exact job source path set required')
        rows.append({'job_id': job_id, 'paper_id': job['paper_id'], 'report_id': report_id,
                     'sources': sorted(sources, key=lambda row: row['path'])})
    if seen_jobs != set(jobs): _fail('exact manifest job set required')
    return {'schema_version': 'screening-handoff/1', 'screening_receipt_sha256': value['screening']['receipt_sha256'],
            'manifest': {'sha256': hashlib.sha256(manifest_raw).hexdigest(), 'bytes': len(manifest_raw)},
            'view': {key: view[key] for key in ('view_id', 'layer', 'origin', 'actor_ids')},
            'jobs': sorted(rows, key=lambda row: row['job_id']), 'source_verification': 'requires_b1_init', 'limitations': LIMITATIONS}


def _receipt(value, data):
    return {'schema_version': 'screening-handoff-receipt/1', 'screening_receipt_sha256': value['screening']['receipt_sha256'],
            'files': sorted((_pin(name, raw) for name, raw in data.items()), key=lambda pin: pin['path']), 'limitations': LIMITATIONS}


def _build(input_definition, out):
    input_path = _safe_path(input_definition); out = _safe_path(out)
    raw, input_identity = _read_file(input_path, MAX_INPUT_BYTES)
    value = _json(raw, 'handoff input', True); _checked_input(value)
    source = _safe_path(input_path.parent / value['screening']['directory'])
    manifest_path = _safe_path(input_path.parent / value['manifest']['path'])
    if _overlap(out, source) or out == input_path or out in input_path.parents or out == manifest_path or out in manifest_path.parents:
        _fail('output overlaps screening or input')
    if out.exists(): _fail('output directory must be new')
    manifest_raw, manifest_identity = _read_file(manifest_path, MAX_MANIFEST_BYTES)
    source_data, source_identities = _screening_source(source, value['screening']['receipt_sha256'])
    handoff = _derive(value, manifest_raw, source_data)
    value['screening']['directory'] = 'screening/'; value['manifest']['path'] = 'manifest.json'
    data = {'screening/' + name: content for name, content in source_data.items()}
    data.update({'input.json': _canonical(value), 'manifest.json': manifest_raw, 'handoff.json': _canonical(handoff)})
    if len(data['input.json']) > MAX_INPUT_BYTES: _fail('normalized input byte limit')
    receipt = _canonical(_receipt(value, data))
    if len(data) + 1 > MAX_FILES or sum(map(len, data.values())) + len(receipt) > MAX_CLOSURE_BYTES: _fail('handoff closure file or byte limit')
    owned = []
    try:
        out.mkdir(); owned.append((out, screening._identity(out.lstat())[:3], True))
        for name, content in sorted(source_data.items()): _write_file(out, 'screening/' + name, content, owned)
        screening.validate(out / 'screening', value['screening']['receipt_sha256'])
        for name in PAYLOADS: _write_file(out, name, data[name], owned)
        _layout(out, data)
        _recheck(source, source_data, source_identities)
        for path, original, identity, limit in ((input_path, raw, input_identity, MAX_INPUT_BYTES), (manifest_path, manifest_raw, manifest_identity, MAX_MANIFEST_BYTES)):
            check, current = _read_file(path, limit)
            if check != original or current != identity: _fail('input or manifest changed before publication')
        _write_file(out, 'receipt.json', receipt, owned)
        return _pin('receipt.json', receipt)
    except BaseException as error:
        try: _cleanup(owned)
        except ValueError as cleanup: raise BridgeError(str(error)[:400] + '; ' + str(cleanup)) from error
        raise


def build_handoff(input_definition, out):
    try: return _build(input_definition, out)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        raise BridgeError('handoff build failed: ' + str(error)[:1000]) from error


def _validate(directory, expected_sha256):
    root = _safe_path(directory)
    if expected_sha256 is not None: _digest(expected_sha256)
    raw, receipt_identity = _read_file(root / 'receipt.json', MAX_INPUT_BYTES)
    receipt_pin = _pin('receipt.json', raw)
    if expected_sha256 is not None and receipt_pin['sha256'] != expected_sha256: _fail('external receipt mismatch')
    receipt = _json(raw, 'handoff receipt', True)
    _exact(receipt, ('schema_version', 'screening_receipt_sha256', 'files', 'limitations'), 'handoff receipt')
    pins = _pins(receipt['files'])
    if set(name for name in pins if not name.startswith('screening/')) != set(PAYLOADS): _fail('unexpected or missing handoff payload')
    if pins['input.json']['bytes'] > MAX_INPUT_BYTES or pins['manifest.json']['bytes'] > MAX_MANIFEST_BYTES: _fail('input or manifest byte limit')
    if 'receipt.json' in pins: _fail('receipt cannot pin itself')
    pins['receipt.json'] = receipt_pin
    data, identities = _read_inventory(root, pins)
    if identities['receipt.json'] != receipt_identity: _fail('receipt changed')
    value = _json(data['input.json'], 'sealed input', True); _checked_input(value)
    if value['screening']['directory'] != 'screening/' or value['manifest']['path'] != 'manifest.json': _fail('noncanonical sealed paths')
    screening.validate(root / 'screening', value['screening']['receipt_sha256'])
    source_data = {name[len('screening/'):]: content for name, content in data.items() if name.startswith('screening/')}
    document = _derive(value, data['manifest.json'], source_data)
    if _canonical(document) != data['handoff.json'] or _canonical(value) != data['input.json']: _fail('handoff semantic replay mismatch')
    if _canonical(_receipt(value, {name: content for name, content in data.items() if name != 'receipt.json'})) != raw: _fail('receipt semantic replay mismatch')
    _recheck(root, data, identities)
    return {'valid': True, 'receipt': receipt_pin, 'job_count': len(document['jobs']), 'source_verification': 'requires_b1_init'}


def validate(directory, expected_sha256=None):
    try: return _validate(directory, expected_sha256)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        raise BridgeError('handoff validation failed: ' + str(error)[:1000]) from error


def _run_b1(arguments, stage):
    # Only the current sibling code is executed. Nothing in an artifact is code.
    trusted = Path(__file__).resolve().parents[2] / 'ecology-meta-extraction/scripts/batch_jobs.py'
    command = [sys.executable, '-B', '-S', str(trusted), *map(str, arguments)]
    output = {'stdout': bytearray(), 'stderr': bytearray()}
    started = time.monotonic()
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    failure = None; cleanup_errors = []
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ, 'stdout')
            selector.register(process.stderr, selectors.EVENT_READ, 'stderr')
            while selector.get_map():
                remaining = B1_TIMEOUT_SECONDS - (time.monotonic() - started)
                if remaining <= 0: _fail('B1 ' + stage + ' timeout; handoff preserved; inspect any run output')
                for key, _ in selector.select(min(remaining, 0.1)):
                    chunk = os.read(key.fileobj.fileno(), 65536)
                    if not chunk: selector.unregister(key.fileobj); continue
                    output[key.data].extend(chunk)
                    if sum(map(len, output.values())) > MAX_B1_OUTPUT_BYTES: _fail('B1 ' + stage + ' output limit; handoff preserved; inspect any run output')
            try: process.wait(timeout=max(0.001, B1_TIMEOUT_SECONDS - (time.monotonic() - started)))
            except subprocess.TimeoutExpired as error:
                raise BridgeError('B1 ' + stage + ' timeout; handoff preserved; inspect any run output') from error
        if process.returncode:
            detail = bytes(output['stderr'] + output['stdout']).decode('utf-8', 'replace')[:1600]
            _fail('B1 ' + stage + ' failed; handoff preserved; inspect any run output: ' + detail)
        return _json(bytes(output['stdout']), 'B1 ' + stage + ' output', True)
    except BaseException as error:
        failure = error
        # The leader may have exited while descendants still hold its pipes.
        try: os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        except OSError as cleanup: cleanup_errors.append(str(cleanup)[:200])
        try: process.wait(timeout=1)
        except (subprocess.TimeoutExpired, OSError) as cleanup: cleanup_errors.append('bounded reap: ' + str(cleanup)[:200])
        raise
    finally:
        for stream in (process.stdout, process.stderr):
            try: stream.close()
            except OSError as cleanup: cleanup_errors.append('stream close: ' + str(cleanup)[:200])
        if cleanup_errors:
            raise BridgeError(str(failure or 'B1 process cleanup failed')[:1800] + '; cleanup failed: ' + '; '.join(cleanup_errors)) from failure


def init_run(handoff, expected_sha256, run_out, *, input_root, audit_map=None, runtime=None):
    """Separate B1 operation; failure never removes a published handoff or run."""
    try:
        _digest(expected_sha256)  # Mandatory externally held anchor, including API calls.
        root = _safe_path(handoff); source = _safe_path(input_root); out = _safe_path(run_out)
        if not stat.S_ISDIR(source.lstat().st_mode): _fail('input_root must be directory')
        if _overlap(out, root) or _overlap(out, source): _fail('B1 output overlaps handoff or input_root')
        if out.exists(): _fail('B1 output directory must be new')
        sealed = validate(root, expected_sha256)
        # Capture the expected preparation under the mandatory external anchor.
        receipt_raw, _ = _read_file(root / 'receipt.json', MAX_INPUT_BYTES)
        if hashlib.sha256(receipt_raw).hexdigest() != expected_sha256: _fail('external receipt changed before B1 init')
        manifest_pin = _pins(_json(receipt_raw, 'anchored receipt', True)['files'])['manifest.json']
        manifest_raw, _ = _read_file(root / 'manifest.json', MAX_MANIFEST_BYTES)
        if _pin('manifest.json', manifest_raw) != manifest_pin: _fail('sealed manifest changed before B1 init')
        expected_manifest = _json(manifest_raw, 'sealed manifest', True)
        arguments = ['init', root / 'manifest.json', '--input-root', source, '--out', out]
        for flag, path in (('--audit-map', audit_map), ('--runtime', runtime)):
            if path is not None: arguments.extend((flag, _safe_path(path)))
        _run_b1(arguments, 'init')
        actual = _run_b1(['validate', out], 'validate')
        frozen_raw, _ = _read_file(out / 'preparation-manifest.json', MAX_MANIFEST_BYTES)
        if _canonical(_json(frozen_raw, 'B1 frozen preparation', True)) != _canonical(expected_manifest):
            _fail('B1 frozen preparation differs from sealed manifest; initialized run preserved for inspection')
        if type(actual) is not dict or actual.get('validated') is not True: _fail('B1 validate failed; initialized run preserved for inspection')
        # Re-anchor provenance after the separate B1 operations, with no atomicity claim.
        validate(root, expected_sha256)
        return {'handoff_receipt': sealed['receipt'], 'run_directory': str(out), 'b1_validation': actual,
                'scientific_status': 'pending_human', 'analysis_ready': False}
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError) as error:
        raise BridgeError('handoff init failed: ' + str(error)[:2200]) from error


def main(argv=None):
    class Parser(argparse.ArgumentParser):
        def error(self, message): raise BridgeError(message[:400])
    parser = Parser(description=__doc__); sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('build'); p.add_argument('--input', required=True); p.add_argument('--out', required=True)
    p = sub.add_parser('validate'); p.add_argument('directory'); p.add_argument('--expected-sha256')
    p = sub.add_parser('init'); p.add_argument('directory'); p.add_argument('--expected-sha256', required=True)
    p.add_argument('--input-root', required=True); p.add_argument('--out', required=True); p.add_argument('--audit-map'); p.add_argument('--runtime')
    try:
        args = parser.parse_args(argv)
        if args.command == 'build': result = build_handoff(args.input, args.out)
        elif args.command == 'validate': result = validate(args.directory, args.expected_sha256)
        else: result = init_run(args.directory, args.expected_sha256, args.out, input_root=args.input_root, audit_map=args.audit_map, runtime=args.runtime)
        sys.stdout.buffer.write(_canonical(result))
        return 0
    except (OSError, ValueError) as error:
        print(str(error)[:2400], file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
