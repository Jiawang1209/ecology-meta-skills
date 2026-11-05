#!/usr/bin/env python3
"""Import a bounded lossless RIS recipe/1 offline and replay retained raw bytes.

Manual export coverage remains unknown. Import does not deduplicate, screen,
fetch papers, approve the research strategy, or establish scientific accuracy.
"""
import argparse
import datetime
import os
from pathlib import Path
import re
import shutil
import stat
import sys

from search_contract import (CAPTURE_MAX_BYTES, ContractError, fail, integer,
                             load_json, make_pin, selected_query, utc)
from search_records import load_protocol, read_bounded, reserve_output, safe_path
import ris_contract as contract


def _bounded_error(error, maximum=400):
    return str(error).replace('\n', ' ')[:maximum]


def _publish(out, payload):
    """Only owns the directory after exclusive reservation succeeds.

    All payloads have already been derived and size-checked. Caught IO faults
    clean this owned directory; no abrupt-crash or fsync durability is claimed.
    """
    root = reserve_output(out)  # Reservation refusal must never invoke cleanup.
    try:
        for name, data in payload.items():
            target = root / name
            target.parent.mkdir(exist_ok=True)
            with target.open('xb') as handle:
                if handle.write(data) != len(data):
                    raise OSError('short payload write: ' + name)
    except OSError as original:
        try:
            shutil.rmtree(root)
        except OSError as cleanup:
            fail('RIS publication failed: %s; cleanup failed: %s; residual output: %s' %
                 (_bounded_error(original), _bounded_error(cleanup), str(root)[:400]))
        fail('RIS publication failed: ' + _bounded_error(original))
    return root


def _read_ris(path, maximum):
    try:
        return read_bounded(path, maximum, 'RIS')
    except ContractError as error:
        if str(error).startswith('RIS exceeds '):
            fail('RIS line 1 byte 0: source exceeds byte limit (no complete source SHA)')
        raise


def import_ris(protocol_path, query_id, source_path, out, *, searched_at=None, reported_hits=None):
    protocol_raw, protocol = load_protocol(protocol_path)
    selected_query(protocol, query_id)
    if searched_at is not None:
        utc(searched_at, 'searched_at')
    if reported_hits is not None:
        integer(reported_hits, 'reported_hits')
    raw = _read_ris(source_path, protocol['resource_policy']['max_import_bytes'])
    records = contract.derive_records(raw, protocol, query_id)
    records_raw = contract.bounded_json(records)
    payload = {'protocol.json': protocol_raw, 'raw/export.ris': raw, 'records.json': records_raw}
    pins = [make_pin(name, payload[name]) for name in contract.PAYLOAD_PATHS]
    capture = {'schema_version': 'search-ris-capture/1', 'kind': 'manual_export',
               'protocol': pins[0], 'source': pins[1], 'records': pins[2], 'query_id': query_id,
               'imported_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'searched_at': {'status': 'known' if searched_at is not None else 'unknown', 'value': searched_at},
               'reported_hits': reported_hits, 'occurrence_count': len(records['occurrences']),
               'coverage': 'manual_export_unknown', 'human_reviewed': False, 'analysis_ready': False,
               'limitations': list(contract.LIMITATIONS), 'files': pins}
    contract.validate_capture(capture)
    capture_raw = contract.bounded_json(capture, CAPTURE_MAX_BYTES)
    payload['capture.json'] = capture_raw
    _publish(out, payload)
    return make_pin('capture.json', capture_raw)


def inspect_package(directory):
    root = safe_path(directory)
    if not root.is_dir():
        fail('RIS capture must be a directory')
    # Inspect only the closed two-level package. Do not recursively traverse an
    # arbitrary unexpected tree before noticing that it is outside the schema.
    expected = {'protocol.json', 'raw', 'records.json', 'capture.json'}
    observed = set()
    with os.scandir(str(root)) as entries:
        for entry in entries:
            if entry.name not in expected:
                fail('RIS capture has an unexpected entry')
            observed.add(entry.name)
            if entry.is_symlink():
                fail('symlink is not permitted in RIS capture: ' + entry.name)
            mode = entry.stat(follow_symlinks=False).st_mode
            if entry.name == 'raw':
                if not stat.S_ISDIR(mode):
                    fail('RIS raw entry must be a directory')
            elif not stat.S_ISREG(mode):
                fail('RIS capture contains a non-regular entry: ' + entry.name)
    if observed != expected:
        fail('RIS capture must contain exactly protocol.json, raw/export.ris, records.json, capture.json and raw directory')
    found_source = False
    with os.scandir(str(root / 'raw')) as entries:
        for entry in entries:
            if entry.name != 'export.ris' or found_source:
                fail('RIS raw directory must contain exactly export.ris')
            found_source = True
            if entry.is_symlink() or not stat.S_ISREG(entry.stat(follow_symlinks=False).st_mode):
                fail('RIS raw/export.ris must be a regular non-symlink file')
    if not found_source:
        fail('RIS raw directory must contain exactly export.ris')
    return root


def validate(directory, expected_sha256=None):
    """Replay using only current trusted modules, never capture-provided code."""
    root = inspect_package(directory)
    capture_raw = read_bounded(root / 'capture.json', CAPTURE_MAX_BYTES, 'RIS capture JSON')
    receipt = make_pin('capture.json', capture_raw)
    if expected_sha256 is not None:
        if (type(expected_sha256) is not str or not re.fullmatch(r'[0-9a-f]{64}', expected_sha256)
                or receipt['sha256'] != expected_sha256):
            fail('RIS capture SHA256 differs from expected-sha256 external receipt')
    capture = contract.validate_capture(load_json(capture_raw, 'RIS capture'))
    protocol_raw, protocol = load_protocol(root / 'protocol.json')
    raw = _read_ris(root / 'raw/export.ris', protocol['resource_policy']['max_import_bytes'])
    expected_records = contract.derive_records(raw, protocol, capture['query_id'])
    expected_raw = contract.bounded_json(expected_records)
    # Only the current trusted replay determines this allocation bound.
    records_raw = read_bounded(root / 'records.json', len(expected_raw), 'canonical semantic replay records JSON')
    for key, name, data in [('protocol', 'protocol.json', protocol_raw),
                            ('source', 'raw/export.ris', raw), ('records', 'records.json', records_raw)]:
        if capture[key] != make_pin(name, data):
            fail('RIS ' + key + ' pin mismatch (SHA256/bytes)')
    # Canonical derived bytes reject typed aliases, extra/missing keys, altered
    # spans/metadata/issues and even semantically equivalent reformatted records.
    # Never parse a capture-supplied records tree into attacker-shaped objects.
    if records_raw != expected_raw:
        fail('RIS records fail canonical semantic replay from retained raw and protocol')
    if capture['occurrence_count'] != len(expected_records['occurrences']):
        fail('occurrence_count differs from raw RIS replay')
    return {'valid': True, 'capture': receipt, 'occurrence_count': capture['occurrence_count']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    intake = commands.add_parser('import', help='import selected UTF8 RIS as manual occurrences offline')
    intake.add_argument('--protocol', required=True)
    intake.add_argument('--query-id', required=True)
    intake.add_argument('--source', required=True)
    intake.add_argument('--out', required=True)
    intake.add_argument('--searched-at')
    intake.add_argument('--reported-hits', type=int)
    check = commands.add_parser('validate', help='recompute from retained bytes using current trusted code')
    check.add_argument('directory')
    check.add_argument('--expected-sha256')
    args = parser.parse_args(argv)
    try:
        if args.command == 'import':
            result = import_ris(args.protocol, args.query_id, args.source, args.out,
                                searched_at=args.searched_at, reported_hits=args.reported_hits)
        else:
            result = validate(args.directory, args.expected_sha256)
        sys.stdout.write(contract.bounded_json(result, CAPTURE_MAX_BYTES).decode('utf-8'))
        return 0
    except (ContractError, OSError, UnicodeError, RecursionError) as error:
        sys.stderr.write('error: ' + _bounded_error(error, 1600) + '\n')
        return 2


if __name__ == '__main__':
    sys.exit(main())
