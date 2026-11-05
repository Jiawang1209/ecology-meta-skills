"""Closed search-ris-capture/1 contract and bounded canonical serialization."""
import json

from search_contract import (CAPTURE_MAX_BYTES, ContractError, exact_keys, fail,
                             integer, selected_query, text, utc, validate_pin)
from ris_parser import parse_ris

RECORDS_MAX_BYTES = 256 * 1024 * 1024
PAYLOAD_PATHS = ('protocol.json', 'raw/export.ris', 'records.json')
LIMITATIONS = [
    'Manual RIS export completeness, database coverage and search time are unknown unless separately declared.',
    'This bounded RIS recipe is not an exhaustive RIS dialect specification; raw bytes remain authoritative.',
    'Occurrences are not deduplicated, screened, scientifically corrected, or joined into reports or studies.',
    'Date and language declarations are preserved metadata, not automatically applied search restrictions.',
    'Protocol freezing and import are not researcher approval, human review, fulltext access, or analysis readiness.',
    'Pins detect changes only against an externally retained receipt; self-hashes do not authenticate data.',
]
CAPTURE_KEYS = {'schema_version', 'kind', 'protocol', 'source', 'records', 'query_id',
                'imported_at', 'searched_at', 'reported_hits', 'occurrence_count',
                'coverage', 'human_reviewed', 'analysis_ready', 'limitations', 'files'}


def bounded_json(value, maximum=None):
    """Count UTF8 bytes incrementally before allocating the serialized payload.

    Encoder chunks are bounded by existing source/field limits. The first pass
    retains no encoded payload; the second allocates only a proven bounded size.
    This avoids constructing a potentially over-budget json.dumps result.
    """
    if maximum is None:
        maximum = RECORDS_MAX_BYTES
    integer(maximum, 'JSON byte limit', minimum=1)
    encoder = json.JSONEncoder(ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
    count = 1  # final newline
    try:
        for chunk in encoder.iterencode(value):
            count += len(chunk.encode('utf-8'))
            if count > maximum:
                fail('RIS JSON exceeds byte limit %d' % maximum)
        output = bytearray()
        for chunk in encoder.iterencode(value):
            output.extend(chunk.encode('utf-8'))
        output.extend(b'\n')
        return bytes(output)
    except (ValueError, RecursionError, UnicodeError) as error:
        if isinstance(error, ContractError):
            raise
        fail('RIS JSON serialization failed: ' + str(error)[:240])


def derive_records(raw, protocol, query_id):
    selected_query(protocol, query_id)
    policy = protocol['resource_policy']
    result = parse_ris(raw, limits={key: policy[key] for key in
                                   ('max_import_bytes', 'max_import_records', 'max_field_chars')})
    result['query_id'] = query_id
    return result


def validate_capture(value):
    exact_keys(value, CAPTURE_KEYS, 'RIS capture')
    if value['schema_version'] != 'search-ris-capture/1':
        fail('unsupported RIS capture schema_version')
    if value['kind'] != 'manual_export' or value['coverage'] != 'manual_export_unknown':
        fail('RIS capture kind/coverage must be manual_export/manual_export_unknown')
    if value['human_reviewed'] is not False or value['analysis_ready'] is not False:
        fail('human_reviewed and analysis_ready must be false')
    utc(value['imported_at'], 'imported_at')
    exact_keys(value['searched_at'], {'status', 'value'}, 'searched_at')
    searched = value['searched_at']
    if searched['status'] == 'unknown':
        if searched['value'] is not None:
            fail('unknown searched_at must have null value')
    elif searched['status'] == 'known':
        utc(searched['value'], 'searched_at.value')
    else:
        fail('searched_at.status must be known or unknown')
    if value['reported_hits'] is not None:
        integer(value['reported_hits'], 'reported_hits')
    integer(value['occurrence_count'], 'occurrence_count', minimum=1, maximum=10000)
    text(value['query_id'], 'query_id')
    if value['limitations'] != LIMITATIONS:
        fail('limitations must preserve the current RIS limitations')
    for key, name in zip(('protocol', 'source', 'records'), PAYLOAD_PATHS):
        validate_pin(value[key], name)
    files = value['files']
    if type(files) is not list or len(files) != 3:
        fail('RIS inventory must list exactly three fixed ordered payload files')
    for pin, key, name in zip(files, ('protocol', 'source', 'records'), PAYLOAD_PATHS):
        validate_pin(pin, name)
        if pin != value[key]:
            fail('inventory pin differs from ' + key + ' pin')
    return value
