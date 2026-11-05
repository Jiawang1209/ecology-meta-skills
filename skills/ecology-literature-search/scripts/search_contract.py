"""Current, stdlib-only S0 data contracts. No capture-provided code is executed."""

import datetime
import hashlib
import json
import math
import re

MIB = 1024 * 1024
PROTOCOL_MAX_BYTES = MIB
CSV_MAX_BYTES = 16 * MIB
MAX_RECORDS = 10000
MAX_FIELD_CHARS = MIB
CAPTURE_MAX_BYTES = MIB
RECORDS_MAX_BYTES = 256 * MIB
CSV_COLUMNS = ('record_id', 'title', 'doi', 'year', 'authors', 'journal', 'abstract', 'url')
PAYLOAD_PATHS = ('protocol.json', 'raw/export.csv', 'records.json')
LIMITATIONS = [
    'Manual export completeness and database coverage are unknown.',
    'Protocol freezing is not researcher approval; records are not screened or deduplicated.',
    'Date fields and coverage bounds are declared metadata, not automatically applied filters.',
    'Provider record IDs identify source occurrences, not global papers or studies.',
    'Pins detect changes only against an externally retained receipt; self-hashes do not authenticate data.',
]
API_CAPS = {'page_size': 1000, 'max_pages': 1000, 'max_records': 100000,
            'max_response_bytes': 16 * MIB, 'total_byte_budget': 64 * MIB,
            'max_attempts': 3, 'request_timeout_seconds': 120,
            'total_deadline_seconds': 3600, 'min_interval_seconds': 60}
PROTOCOL_KEYS = {'schema_version', 'project_id', 'version', 'created_at', 'research_question',
                 'concepts', 'eligibility', 'outcomes', 'queries', 'supplementary_search_plan',
                 'human_approval_status', 'resource_policy'}
QUERY_KEYS = {'query_id', 'provider', 'database', 'platform', 'strategy', 'limits',
              'coverage_start', 'coverage_end', 'date_field'}
CAPTURE_KEYS = {'schema_version', 'kind', 'protocol', 'source', 'records', 'query_id',
                'captured_at', 'searched_at', 'reported_hits', 'occurrence_count',
                'coverage', 'human_reviewed', 'analysis_ready', 'limitations', 'files'}


class ContractError(ValueError):
    """A user-supplied file or option violates the S0 data contract."""


def fail(message):
    raise ContractError(message)


def exact_keys(value, keys, label):
    if type(value) is not dict or set(value) != set(keys):
        fail('%s must contain exactly: %s' % (label, ', '.join(sorted(keys))))


def text(value, label):
    if type(value) is not str or not value.strip():
        fail('%s must be nonempty text' % label)


def texts(value, label, nonempty=False):
    if type(value) is not list or (nonempty and not value):
        fail('%s must be %sa list of texts' % (label, 'a nonempty ' if nonempty else ''))
    for entry in value:
        text(entry, label + ' item')


def integer(value, label, minimum=0, maximum=None):
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
        fail('%s must be an integer in [%d, %s]' %
             (label, minimum, str(maximum) if maximum is not None else 'unbounded'))


def utc(value, label):
    text(value, label)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)', value):
        fail('%s must be a UTC timestamp with Z or +00:00' % label)
    try:
        datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        fail('%s must be a real UTC calendar timestamp' % label)


def calendar_date(value, label):
    if value is None:
        return
    if type(value) is not str or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        fail('%s must be null or YYYY-MM-DD' % label)
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        fail('%s must be a real calendar date' % label)


def load_json(data, label):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                fail('%s has duplicate JSON key: %s' % (label, key))
            result[key] = value
        return result

    def constant(value):
        fail('%s has nonfinite JSON number: %s' % (label, value))

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            fail('%s has nonfinite JSON number: %s' % (label, value))
        return number

    try:
        return json.loads(data.decode('utf-8'), object_pairs_hook=pairs,
                          parse_constant=constant, parse_float=finite_float)
    except ContractError:
        raise
    except (UnicodeError, ValueError, RecursionError) as error:
        fail('%s is not valid UTF-8 JSON: %s' % (label, error))


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + '\n').encode('utf-8')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def make_pin(name, data):
    return {'path': name, 'sha256': sha256(data), 'bytes': len(data)}


def validate_protocol(value):
    exact_keys(value, PROTOCOL_KEYS, 'protocol')
    if value['schema_version'] != 'search-protocol/1':
        fail('unsupported protocol schema_version')
    for name in ('project_id', 'version', 'research_question', 'supplementary_search_plan'):
        text(value[name], name)
    utc(value['created_at'], 'created_at')
    if value['human_approval_status'] != 'pending_researcher':
        fail('human_approval_status must be pending_researcher; freezing is not approval')
    concepts = value['concepts']
    if type(concepts) is not list or not concepts:
        fail('concepts must be a nonempty list')
    for concept in concepts:
        exact_keys(concept, {'concept', 'terms'}, 'concept')
        text(concept['concept'], 'concept')
        texts(concept['terms'], 'concept terms', nonempty=True)
    exact_keys(value['eligibility'], {'include', 'exclude'}, 'eligibility')
    texts(value['eligibility']['include'], 'eligibility.include', nonempty=True)
    texts(value['eligibility']['exclude'], 'eligibility.exclude')
    texts(value['outcomes'], 'outcomes')
    policy = value['resource_policy']
    exact_keys(policy, {'max_import_bytes', 'max_import_records', 'max_field_chars', 'api'},
               'resource_policy')
    for key, cap in [('max_import_bytes', CSV_MAX_BYTES), ('max_import_records', MAX_RECORDS),
                     ('max_field_chars', MAX_FIELD_CHARS)]:
        integer(policy[key], 'resource_policy.' + key, minimum=1, maximum=cap)
    exact_keys(policy['api'], API_CAPS, 'resource_policy.api')
    for key, cap in API_CAPS.items():
        integer(policy['api'][key], 'resource_policy.api.' + key,
                minimum=0 if key == 'min_interval_seconds' else 1, maximum=cap)
    if policy['api']['max_response_bytes'] > policy['api']['total_byte_budget']:
        fail('max_response_bytes cannot exceed total_byte_budget')
    if policy['api']['request_timeout_seconds'] > policy['api']['total_deadline_seconds']:
        fail('request_timeout_seconds cannot exceed total_deadline_seconds')
    queries = value['queries']
    if type(queries) is not list or not queries:
        fail('queries must be a nonempty list')
    seen = set()
    for query in queries:
        exact_keys(query, QUERY_KEYS, 'query')
        for name in ('query_id', 'database', 'platform', 'strategy'):
            text(query[name], 'query.' + name)
        if query['query_id'] in seen:
            fail('duplicate query_id: ' + query['query_id'])
        seen.add(query['query_id'])
        if query['provider'] not in ('manual_export', 'europe_pmc'):
            fail('unsupported query.provider; S0 permits manual_export and europe_pmc declarations only')
        limits = query['limits']
        if type(limits) is not list:
            fail('query.limits must be a list')
        for limit in limits:
            exact_keys(limit, {'expression', 'reason'}, 'query limit')
            text(limit['expression'], 'limit expression')
            text(limit['reason'], 'limit reason')
        start, end = query['coverage_start'], query['coverage_end']
        calendar_date(start, 'coverage_start')
        calendar_date(end, 'coverage_end')
        if start is not None and end is not None and start > end:
            fail('coverage_start cannot be later than coverage_end')
        if query['date_field'] is not None:
            text(query['date_field'], 'date_field')
        if (start is not None or end is not None) and query['date_field'] is None:
            fail('date_field is required when a coverage bound is provided')
    return value


def selected_query(protocol, query_id):
    text(query_id, 'query_id')
    for query in protocol['queries']:
        if query['query_id'] == query_id:
            return query
    fail('query_id is absent from protocol: ' + query_id)


def validate_pin(value, expected_path):
    exact_keys(value, {'path', 'sha256', 'bytes'}, 'file pin')
    if value['path'] != expected_path:
        fail('file pin path must be the fixed relative path ' + expected_path)
    if type(value['sha256']) is not str or not re.fullmatch(r'[0-9a-f]{64}', value['sha256']):
        fail('file pin sha256 must be 64 lowercase hexadecimal characters')
    integer(value['bytes'], 'file pin bytes')


def validate_capture(value):
    exact_keys(value, CAPTURE_KEYS, 'capture')
    if value['schema_version'] != 'search-capture/1':
        fail('unsupported capture schema_version')
    if value['kind'] != 'manual_export' or value['coverage'] != 'manual_export_unknown':
        fail('S0 capture kind/coverage must be manual_export/manual_export_unknown')
    if value['human_reviewed'] is not False or value['analysis_ready'] is not False:
        fail('human_reviewed and analysis_ready must be false')
    utc(value['captured_at'], 'captured_at')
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
    integer(value['occurrence_count'], 'occurrence_count', maximum=MAX_RECORDS)
    text(value['query_id'], 'query_id')
    if value['limitations'] != LIMITATIONS:
        fail('limitations must preserve the current S0 limitations')
    for key, name in zip(('protocol', 'source', 'records'), PAYLOAD_PATHS):
        validate_pin(value[key], name)
    files = value['files']
    if type(files) is not list or len(files) != len(PAYLOAD_PATHS):
        fail('inventory must list exactly the three fixed payload files')
    # Fixed ordering also avoids duplicate paths and alternate-path interpretation.
    for entry, key, name in zip(files, ('protocol', 'source', 'records'), PAYLOAD_PATHS):
        validate_pin(entry, name)
        if entry != value[key]:
            fail('inventory pin differs from ' + key + ' pin')
    return value
