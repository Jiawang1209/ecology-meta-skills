#!/usr/bin/env python3
"""Read-only, stdlib replay of a pinned parallel-reading packet; no accuracy claim."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys

DEFAULT_RECEIPT = Path(__file__).with_name('fresh-statistics-20261209')/'source-manifest.json'
PHASES = ('reference', 'extractor', 'reviewer', 'adjudication')
FIELDS = ('central_value', 'error_value', 'central_statistic_type', 'error_type', 'n')
LABELS = ('group', 'time', 'outcome', 'unit', 'n_counting_unit', 'n_scope')
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def basename(name):
    require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', name)
            and name not in ('.', '..'), 'unsafe input basename')
    return name


def parse(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result

    def number(value):
        result = float(value)
        require(math.isfinite(result), 'nonfinite JSON number')
        return result

    try:
        return json.loads(data, object_pairs_hook=pairs, parse_float=number,
                          parse_constant=lambda _: require(False, 'nonfinite JSON constant'))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('invalid JSON input') from exc


def read_regular(directory, name, size=None):
    """Open only a bounded regular child; never follow a child symlink or block on FIFO."""
    basename(name)
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_size <= MAX_FILE, 'unsafe/oversized file')
            require(size is None or info.st_size == size, 'input size differs from receipt')
            data = stream.read(MAX_FILE + 1)
            require(len(data) == info.st_size and len(data) <= MAX_FILE, 'input changed/oversized')
            return data
    except OSError as exc:
        raise ValueError('missing or unsafe input: '+name) from exc


def inputs(packet, receipt):
    require(receipt.get('schema_version') == 'fresh-statistics-receipt/1', 'invalid receipt schema')
    pins = receipt.get('files')
    require(isinstance(pins, list) and 1 <= len(pins) <= 64, 'invalid receipt files')
    data, total = {}, 0
    try:
        directory = os.open(packet, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as exc:
        raise ValueError('unsafe/missing packet directory') from exc
    try:
        for pin in pins:
            name = basename(pin['path'])
            size = pin['bytes']
            require(name not in data and type(size) is int and 0 <= size <= MAX_FILE, 'duplicate/invalid pin')
            require(isinstance(pin['sha256'], str) and re.fullmatch('[0-9a-f]{64}', pin['sha256']), 'invalid SHA256')
            total += size
            require(total <= MAX_TOTAL, 'packet too large')
            raw = read_regular(directory, name, size)
            require(sha(raw) == pin['sha256'], 'input SHA256 differs: '+name)
            data[name] = (raw, parse(raw) if name.endswith('.json') else raw.decode('utf-8'))
    finally:
        os.close(directory)
    return data


def source_set(pins, sources):
    require(isinstance(pins, list) and len(pins) == len(sources), 'source pin coverage differs')
    found = set()
    for pin in pins:
        sid = pin['source_id']
        require(sid in sources and sid not in found, 'duplicate/unknown source pin')
        original = sources[sid]
        require(pin['sha256'] == original['sha256'] and
                pin.get('capture_sha256', pin.get('protocol_capture_sha256')) == original['capture_sha256'],
                'source pin differs')
        found.add(sid)


def rows_by_physical(phase, reading, mapping, sources, columns, data):
    expected_key = 'final_rows' if phase == 'adjudication' else 'rows'
    require(mapping['file'] == phase+'.json' and mapping['rows_key'] == expected_key,
            'crosswalk phase file/rows key differs')
    require(mapping['sha256'] == sha(data[phase+'.json'][0]), 'crosswalk reading pin differs')
    cases, rows = set(), {}
    for case in reading['cases']:
        sid = case['source_id']
        require(sid in sources and sid not in cases, 'duplicate/unknown case source')
        cases.add(sid)
        require(isinstance(case[expected_key], list), 'rows must be a list')
        for index, row in enumerate(case[expected_key]):
            require(row.get('source_id') == sid, 'row source differs')
            require(all(field in row for field in FIELDS + LABELS), 'missing row field')
            for field in ('central_value', 'error_value', 'n'):
                value = row[field]
                require(value is None or (type(value) in (int, float) and math.isfinite(value)), 'invalid numeric row field')
            require(row['central_value'] is not None, 'missing reported central value')
            for field in ('central_statistic_type', 'error_type') + LABELS:
                require(row[field] is None or isinstance(row[field], str), 'invalid row label')
            rows[(sid, index)] = row
    require(cases == set(sources), 'missing source case (retain zero-target cases)')
    result, used = {}, set()
    for entry in mapping['mappings']:
        sid, index, physical = entry['source_id'], entry['row_index'], entry['physical_id']
        require(type(index) is int and index >= 0 and (sid, index) in rows, 'invalid row index')
        require((sid, index) not in used and physical not in result, 'duplicate mapping index/physical key')
        row = rows[(sid, index)]
        require(entry['locator'] == row['locator'], 'mapping locator differs from sealed row')
        match = re.fullmatch(re.escape(sid)+r':L([0-9]+):value-column-([1-9][0-9]*)', physical)
        require(match is not None, 'invalid physical identity')
        line, column = match.groups()
        require('L'+line in re.findall(r'\bL[0-9]+\b', row['locator']), 'physical line absent from locator')
        require(line in columns[sid] and 1 <= int(column) <= columns[sid][line], 'invalid native value column')
        text = data[sid+'.capture.txt'][1]
        require(re.search(r'^L'+line+r':.*\|', text, re.M) is not None, 'physical line absent from source table')
        used.add((sid, index))
        result[physical] = row
    require(used == set(rows), 'crosswalk must map every sealed row exactly once')
    return result


def compare(reference, reading, exclusions):
    shared = sorted(reference.keys() & reading.keys())
    missing = sorted(reference.keys() - reading.keys())
    extra = sorted(reading.keys() - reference.keys())
    fields, differences = {}, []
    for field in FIELDS:
        counts = dict.fromkeys(('known_reference_total', 'comparable_known', 'agree', 'differ',
                               'missing_known', 'unknown_reference_total', 'matched_unknown',
                               'unknown_assertions', 'missing_unknown'), 0)
        for key, row in sorted(reference.items()):
            known = row[field] is not None
            counts['known_reference_total' if known else 'unknown_reference_total'] += 1
            if key not in reading:
                counts['missing_known' if known else 'missing_unknown'] += 1
            elif known:
                counts['comparable_known'] += 1
                equal = row[field] == reading[key][field]
                counts['agree' if equal else 'differ'] += 1
                if not equal:
                    differences.append({'physical_id':key, 'field':field, 'kind':'known_reference_difference'})
            else:
                counts['matched_unknown'] += 1
                if reading[key][field] is not None:
                    counts['unknown_assertions'] += 1
                    differences.append({'physical_id':key, 'field':field, 'kind':'assertion_against_unknown_reference'})
        fields[field] = counts
    return {'reference_targets':len(reference), 'reading_targets':len(reading), 'matched_targets':len(shared),
            'missing_targets':missing, 'extra_targets':extra, 'fields':fields, 'field_differences':differences,
            'raw_reference_relative_error_count':len(missing)+len(extra)+len(differences),
            'scope_exclusions_among_missing':{key:exclusions[key] for key in missing if key in exclusions},
            'label_differences':{field:sum(reference[key][field] != reading[key][field] for key in shared)
                                 for field in LABELS},
            'label_diagnostic_meaning':'Literal label differences are not classified as scientific errors.'}


def replay(packet, *, receipt=None):
    """Replay packet against a trusted receipt; callers supplying receipt own its trust anchor."""
    if receipt is None:
        receipt = parse(DEFAULT_RECEIPT.read_bytes())
    try:
        data = inputs(packet, receipt)
        required = {'reading-protocol.json', 'crosswalk.json', 'access-failures.json', 'acquisition.json'}
        required.update(phase+'.json' for phase in PHASES)
        protocol = data['reading-protocol.json'][1]
        require(protocol['schema_version'] == 'fresh-source-reading/1', 'invalid protocol schema')
        sources, columns = {}, {}
        for source in protocol['sources']:
            sid = source['source_id']
            require(isinstance(sid, str) and re.fullmatch('[A-Za-z0-9_-]+', sid) and sid not in sources, 'invalid source ID')
            sources[sid] = source
            required.update(sid+suffix for suffix in ('.capture.txt', '.capture.json', '.web.json'))
            require(source['sha256'] == sha(data[sid+'.capture.txt'][0]) and
                    source['capture_sha256'] == sha(data[sid+'.capture.json'][0]), 'protocol source hash differs')
        for source in receipt['sources']:
            sid = source['source_id']
            require(sid in sources and sid not in columns, 'receipt sources differ')
            columns[sid] = source['value_columns']
            require(all(re.fullmatch('[0-9]+', line) and type(width) is int and width > 0
                        for line, width in columns[sid].items()), 'invalid native columns')
        require(set(columns) == set(sources) and set(data) == required, 'receipt input set differs')
        crosswalk = data['crosswalk.json'][1]
        require(crosswalk['schema_version'] == 'fresh-statistics-crosswalk/1' and
                set(crosswalk['phases']) == set(PHASES), 'invalid crosswalk schema/phases')
        mapped, actors = {}, set()
        for phase in PHASES:
            reading = data[phase+'.json'][1]
            schema = ('fresh-source-reference/1' if phase == 'reference' else
                      'fresh-source-adjudication/1' if phase == 'adjudication' else 'fresh-source-reading/1')
            actor = 'fresh-adjudicator' if phase == 'adjudication' else 'fresh-'+phase
            require(reading['schema_version'] == schema and reading['actor_id'] == actor and actor not in actors,
                    'invalid reading role/schema')
            actors.add(actor)
            require(reading['adopted'] is False and reading['protocol_sha256'] == sha(data['reading-protocol.json'][0]),
                    'adoption/protocol pin differs')
            source_set(reading.get('source_pins', reading.get('sources')), sources)
            if phase == 'adjudication':
                for pin in reading.get('input_pins', []):
                    # Absolute historical paths are metadata only, never opened.
                    name = basename(pin['path'].rsplit('/', 1)[-1])
                    require(name in data and pin['sha256'] == sha(data[name][0]), 'adjudication input pin differs')
            mapped[phase] = rows_by_physical(phase, reading, crosswalk['phases'][phase], sources, columns, data)
        pairs = [('reference', phase) for phase in PHASES[1:]] + [
                 ('extractor', 'reviewer'), ('extractor', 'adjudication'), ('reviewer', 'adjudication')]
        return {'schema_version':'fresh-statistics-results/1', 'interpretation':'Literal reading agreement only; no scientific accuracy claim.',
                'receipt_sha256':sha(json.dumps(receipt, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()),
                'packet_files_rehashed':len(data), 'source_count':len(sources),
                'rows_by_phase':{phase:len(rows) for phase, rows in mapped.items()},
                'defined_mean_with_SE_or_SD_by_phase':{phase:sum(row['central_statistic_type'] == 'mean' and
                    row['error_type'] in ('SE', 'SD') for row in rows.values()) for phase, rows in mapped.items()},
                'comparisons':{a+'_to_'+b:compare(mapped[a], mapped[b], receipt.get('scope_exclusions', {})) for a, b in pairs},
                'chronology':receipt['chronology'], 'limitations':receipt['limitations']}
    except (KeyError, TypeError, AttributeError, IndexError, OverflowError, UnicodeError) as exc:
        raise ValueError('malformed replay packet/receipt') from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', type=Path, required=True, help='directory with unchanged retained private inputs')
    args = parser.parse_args(argv)
    try:
        result = replay(args.packet)
    except ValueError as exc:
        parser.exit(2, 'replay rejected: '+str(exc)+'\n')
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
