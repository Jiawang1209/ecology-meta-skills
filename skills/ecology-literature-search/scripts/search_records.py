#!/usr/bin/env python3
"""Freeze a protocol, import a canonical CSV, and replay an offline S0 capture.

Canonical CSV columns are record_id,title,doi,year,authors,journal,abstract,url.
This is not an arbitrary provider-export converter or a scientific screening tool.
"""

import argparse
import csv
import datetime
import io
import os
from pathlib import Path
import re
import shutil
import stat
import sys

from search_contract import (CAPTURE_MAX_BYTES, CSV_COLUMNS, LIMITATIONS, PAYLOAD_PATHS,
                             PROTOCOL_MAX_BYTES, RECORDS_MAX_BYTES, MAX_FIELD_CHARS, ContractError, fail,
                             integer, json_bytes, load_json, make_pin, selected_query,
                             sha256, utc, validate_capture, validate_protocol)


def safe_path(value):
    """Check every selected lexical component before normalizing '..'."""
    path = Path(value)
    if not path.is_absolute():
        path = Path.cwd() / path
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        if current.is_symlink():
            fail('symlink is not permitted in selected path: ' + str(current))
    return Path(os.path.abspath(str(path)))


def read_bounded(path, maximum, label):
    path = safe_path(path)
    if not stat.S_ISREG(path.stat().st_mode):
        fail(label + ' must be a regular file')
    with path.open('rb') as handle:
        data = handle.read(maximum + 1)
    if len(data) > maximum:
        fail('%s exceeds %d byte limit' % (label, maximum))
    return data


def load_protocol(path):
    data = read_bounded(path, PROTOCOL_MAX_BYTES, 'protocol JSON')
    return data, validate_protocol(load_json(data, 'protocol'))


def reserve_output(value):
    path = safe_path(value)
    if os.path.lexists(str(path)):
        fail('output already exists; refusing to overwrite: ' + str(path))
    # The caller owns only this newly created directory, never ancestors.
    path.mkdir()
    return path


def write_new_output(out, files):
    root = reserve_output(out)
    try:
        for name, data in files.items():
            destination = root / name
            destination.parent.mkdir(exist_ok=True)
            with destination.open('xb') as handle:
                handle.write(data)
    except BaseException:
        shutil.rmtree(root)
        raise
    return root


def freeze_protocol(definition, out):
    original, _ = load_protocol(definition)
    write_new_output(out, {'protocol.json': original})
    return make_pin('protocol.json', original)


def normalize_doi(raw):
    """A finite lexical key, preserving punctuation and all unresolved input."""
    candidate = raw.strip()
    if not candidate:
        return {'raw': raw, 'normalized': None, 'issues': ['missing']}
    candidate = re.sub(r'^(?:doi\s*:\s*|https?://(?:dx\.)?doi\.org/)', '', candidate,
                       count=1, flags=re.IGNORECASE)
    # Even a no-whitespace sequence with a second DOI is ambiguous. Never pick one.
    if len(re.findall(r'10\.\d{4,9}/', candidate, flags=re.IGNORECASE)) > 1:
        return {'raw': raw, 'normalized': None, 'issues': ['multiple_identifiers']}
    if not re.fullmatch(r'10\.\d{4,9}/[^\s]+', candidate):
        return {'raw': raw, 'normalized': None, 'issues': ['invalid']}
    return {'raw': raw, 'normalized': candidate.casefold(), 'issues': []}


def derive_records(raw, protocol, query_id):
    selected_query(protocol, query_id)
    policy = protocol['resource_policy']
    if len(raw) > policy['max_import_bytes']:
        fail('CSV exceeds %d byte limit' % policy['max_import_bytes'])
    try:
        source = raw.decode('utf-8-sig')
    except UnicodeError as error:
        fail('CSV must be UTF-8: ' + str(error))
    # The raw byte budget remains the stronger whole-file allocation bound.
    previous_limit = csv.field_size_limit(MAX_FIELD_CHARS)
    reader = csv.reader(io.StringIO(source, newline=''), strict=True)
    try:
        header = next(reader, None)
        if header is None or len(header) != len(CSV_COLUMNS) or set(header) != set(CSV_COLUMNS):
            fail('CSV header must contain exactly the eight unique canonical columns: ' + ','.join(CSV_COLUMNS))
        csv.field_size_limit(policy['max_field_chars'])
        raw_sha = sha256(raw)
        occurrences = []
        previous_end = reader.line_num
        for ordinal, row in enumerate(reader, 1):
            start, end = previous_end + 1, reader.line_num
            previous_end = end
            if ordinal > policy['max_import_records']:
                fail('CSV exceeds %d record limit' % policy['max_import_records'])
            location = 'CSV record %d, physical lines %d-%d' % (ordinal, start, end)
            if len(row) != len(header):
                fail(location + ': row width must be exactly 8 columns')
            if all(not value.strip() for value in row):
                fail(location + ': blank record is not permitted')
            if any(len(value) > policy['max_field_chars'] for value in row):
                fail(location + ': field exceeds %d character limit' % policy['max_field_chars'])
            original = dict(zip(header, row))
            occurrence_id = 'occ-' + sha256((raw_sha + ':' + str(ordinal)).encode('ascii'))
            occurrences.append({'occurrence_id': occurrence_id, 'csv_record_number': ordinal,
                                'physical_start_line': start, 'physical_end_line': end,
                                'raw': original, 'doi': normalize_doi(original['doi'])})
    except csv.Error as error:
        fail('CSV parsing error near physical line %d (field limit %d characters): %s' %
             (reader.line_num, policy['max_field_chars'], error))
    finally:
        csv.field_size_limit(previous_limit)
    return {'schema_version': 'search-records/1', 'query_id': query_id,
            'source_sha256': raw_sha, 'occurrences': occurrences}


def import_csv(protocol_path, query_id, source, out, searched_at=None, reported_hits=None):
    protocol_raw, protocol = load_protocol(protocol_path)
    selected_query(protocol, query_id)
    if searched_at is not None:
        utc(searched_at, 'searched_at')
    if reported_hits is not None:
        integer(reported_hits, 'reported_hits')
    raw = read_bounded(source, protocol['resource_policy']['max_import_bytes'], 'CSV')
    records = derive_records(raw, protocol, query_id)
    records_raw = json_bytes(records)
    payload = {'protocol.json': protocol_raw, 'raw/export.csv': raw, 'records.json': records_raw}
    pins = [make_pin(name, payload[name]) for name in PAYLOAD_PATHS]
    capture = {'schema_version': 'search-capture/1', 'kind': 'manual_export',
               'protocol': pins[0], 'source': pins[1], 'records': pins[2], 'query_id': query_id,
               'captured_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'searched_at': {'status': 'known' if searched_at is not None else 'unknown',
                               'value': searched_at},
               'reported_hits': reported_hits, 'occurrence_count': len(records['occurrences']),
               'coverage': 'manual_export_unknown', 'human_reviewed': False,
               'analysis_ready': False, 'limitations': list(LIMITATIONS), 'files': pins}
    capture_raw = json_bytes(capture)
    payload['capture.json'] = capture_raw
    write_new_output(out, payload)
    return make_pin('capture.json', capture_raw)


def inspect_package(directory):
    root = safe_path(directory)
    if not root.is_dir():
        fail('capture must be a directory')
    actual_files, actual_dirs = set(), set()
    for parent, dirs, files in os.walk(str(root), followlinks=False):
        for name in dirs + files:
            path = Path(parent) / name
            if path.is_symlink():
                fail('symlink is not permitted in capture: ' + str(path.relative_to(root)))
            relative = path.relative_to(root).as_posix()
            if path.is_dir():
                actual_dirs.add(relative)
            elif stat.S_ISREG(path.stat().st_mode):
                actual_files.add(relative)
            else:
                fail('capture contains a non-regular entry: ' + relative)
    if actual_files != set(PAYLOAD_PATHS) | {'capture.json'} or actual_dirs != {'raw'}:
        fail('capture must contain exactly protocol.json, raw/export.csv, records.json, capture.json and raw directory')
    return root


def validate(directory, expected_sha256=None):
    root = inspect_package(directory)
    capture_raw = read_bounded(root / 'capture.json', CAPTURE_MAX_BYTES, 'capture JSON')
    receipt = make_pin('capture.json', capture_raw)
    if expected_sha256 is not None:
        if not re.fullmatch(r'[0-9a-f]{64}', expected_sha256) or receipt['sha256'] != expected_sha256:
            fail('capture SHA256 differs from expected-sha256 external receipt')
    capture = validate_capture(load_json(capture_raw, 'capture'))
    protocol_raw, protocol = load_protocol(root / 'protocol.json')
    raw = read_bounded(root / 'raw/export.csv', protocol['resource_policy']['max_import_bytes'], 'CSV')
    records_raw = read_bounded(root / 'records.json', RECORDS_MAX_BYTES, 'records JSON')
    for key, name, data in [('protocol', 'protocol.json', protocol_raw),
                            ('source', 'raw/export.csv', raw),
                            ('records', 'records.json', records_raw)]:
        if capture[key] != make_pin(name, data):
            fail(key + ' pin mismatch (SHA256/bytes)')
    expected_records = derive_records(raw, protocol, capture['query_id'])
    records = load_json(records_raw, 'records')
    # Byte-level canonical comparison also rejects bool-vs-int and extra-key forgeries.
    if json_bytes(records) != json_bytes(expected_records):
        fail('records fail semantic replay from copied raw CSV and protocol')
    if capture['occurrence_count'] != len(expected_records['occurrences']):
        fail('occurrence_count differs from raw CSV replay')
    return {'valid': True, 'capture': receipt, 'occurrence_count': capture['occurrence_count']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    freeze = commands.add_parser('freeze-protocol', help='freeze original protocol bytes; pending researcher approval')
    freeze.add_argument('definition')
    freeze.add_argument('--out', required=True)
    capture = commands.add_parser('import-csv', help='import the fixed eight-column canonical CSV offline')
    capture.add_argument('--protocol', required=True)
    capture.add_argument('--query-id', required=True)
    capture.add_argument('--source', required=True)
    capture.add_argument('--out', required=True)
    capture.add_argument('--searched-at')
    capture.add_argument('--reported-hits', type=int)
    check = commands.add_parser('validate', help='replay copied sources with current validators')
    check.add_argument('capture_directory')
    check.add_argument('--expected-sha256')
    args = parser.parse_args(argv)
    try:
        if args.command == 'freeze-protocol':
            result = freeze_protocol(args.definition, args.out)
        elif args.command == 'import-csv':
            result = import_csv(args.protocol, args.query_id, args.source, args.out,
                                args.searched_at, args.reported_hits)
        else:
            result = validate(args.capture_directory, args.expected_sha256)
        sys.stdout.write(json_bytes(result).decode('utf-8'))
        return 0
    except (ContractError, OSError, UnicodeError, RecursionError) as error:
        sys.stderr.write('error: %s\n' % error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
