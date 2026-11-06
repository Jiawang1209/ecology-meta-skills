"""Handwritten screening-registry/1 contract; first RED precedes production.

Fixtures use ONLY the current public CSV/RIS/EPMC APIs. EPMC is invented,
transport-injected, never a real network/search pilot. Expected identity formulas,
locators, projections and memberships below are independent of registry code.
Missing production is an assertion failure; dependent tests are honestly skipped.
The closed first-RED contract lives in g1-contract-001/contract-v004.json and .md.
"""
import copy
import csv
import datetime
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
NEW = ('screening_contract.py', 'screening_registry.py')
IMPLEMENTED = all((SCRIPTS / name).is_file() for name in NEW)
INPUT_KEYS = {'schema_version', 'captures', 'parent'}
INPUT_CAPTURE_KEYS = {'adapter', 'directory', 'receipt_sha256', 'source_namespace'}
PARENT_KEYS = {'receipt_sha256', 'reason'}
PIN_KEYS = {'path', 'sha256', 'bytes'}
REF_KEYS = {'capture_sha256', 'occurrence_id'}
REGISTRY_KEYS = {'schema_version', 'recipe', 'parent', 'parent_check', 'captures',
                 'occurrences', 'capture_count', 'occurrence_count', 'limitations'}
CAPTURE_KEYS = {'capture_sha256', 'adapter', 'directory', 'receipt', 'protocol',
                'query', 'source_namespace', 'raw_identity', 'raw_identity_sha256',
                'whole_input_complete', 'original_counts', 'original_declaration', 'files'}
OCCURRENCE_KEYS = {'ref', 'adapter', 'source_namespace', 'source_locator', 'title',
                   'title_key', 'doi', 'provider_identity', 'issues', 'original_record'}
PROVIDER_KEYS = {'provider', 'database', 'source_namespace', 'source', 'id'}
CANDIDATE_KEYS = {'schema_version', 'recipe', 'groups', 'group_count', 'limitations'}
GROUP_KEYS = {'rule', 'key', 'members', 'evidence'}
RECEIPT_KEYS = {'schema_version', 'recipe', 'registry', 'candidates', 'files',
                'parent', 'parent_check', 'capture_count', 'occurrence_count', 'limitations'}
VALIDATION_KEYS = {'valid', 'receipt', 'capture_count', 'occurrence_count', 'parent_check'}
HELPER_CONTROL_KEYS = {'schema_version', 'adapter', 'root', 'receipt_sha256', 'files',
                       'identities', 'module_pins', 'io_grant_bytes', 'work_grant_units', 'operation_timeout_seconds', 'limits'}
HELPER_REPLY_KEYS = {'schema_version', 'status', 'result', 'error', 'accounting'}
HELPER_ACCOUNTING_KEYS = {'io_grant_bytes', 'io_reserved_bytes', 'work_grant_units', 'work_reserved_units',
                          'bootstrap_work_prepay', 'prepaid_materialization_units', 'prepaid_comparison_units',
                          'reply_io_reserved_bytes', 'reply_work_reserved_units', 'observed_scope',
                          'read_calls', 'read_requested_bytes', 'write_calls', 'write_proposed_bytes',
                          'hash_calls', 'hash_input_bytes', 'json_decode_calls', 'json_encode_passes',
                          'json_reserved_units', 'inventory_entries', 'resource_nodes', 'last_stage', 'blocked_before'}
IDENTITY_KEYS = {'path', 'dev', 'ino', 'mode', 'size', 'mtime_ns', 'ctime_ns'}
EFFECTIVE_LIMIT_KEYS = {'max_json_depth', 'max_json_nodes', 'max_number_bytes',
                        'short_max_bytes', 'long_max_bytes', 'data_io_max_bytes', 'work_max_units'}
CAPTURE_RULES = {'same_retained_input', 'same_whole_input'}
RULES = CAPTURE_RULES | {'scoped_literal_id', 'doi', 'exact_title', 'title_key/1'}
LIMITATIONS = [
    'Duplicate candidates are non-destructive hints, not report or study identity.',
    'No occurrences are removed, merged, screened, scientifically corrected, or made analysis ready.',
    'Whole input means complete retained input bytes, not a complete export, database, query, or paper set.',
    'Parent is an external declaration only; parent contents and competing heads are not checked.',
    'Pins require an external receipt; self hashes do not authenticate data.',
    'Observed rechecks do not guarantee TOCTOU immunity, crash recovery, or multiwriter safety.',
]
# Independent contract-only lexical vectors, lexical-matrix-001/cases.json; no implementation oracle.
LEXICAL_CASES = [['empty-object', 'utf8', '{}', [1, 1, 0, 0, 0], 'accept_resource'], ['empty-array', 'utf8', '[]', [1, 1, 0, 0, 0], 'accept_resource'], ['scalar-null', 'utf8', 'null', [1, 0, 0, 0, 0], 'accept_resource'], ['mixed', 'utf8', '{"a":[1,true,null,"x"]}', [7, 2, 2, 1, 1], 'accept_resource'], ['key-and-value', 'utf8', '{"k":"v"}', [3, 1, 2, 1, 1], 'accept_resource'], ['escaped-duplicate', 'utf8', '{"a":1,"\\u0061":2}', [5, 1, 2, 1, 0], 'metadata_reject_wire_delegate'], ['quote-slash-controls', 'utf8', '{"x":"\\"\\\\\\b\\f\\n\\r\\t"}', [3, 1, 8, 1, 7], 'accept_resource'], ['literal-multibyte', 'utf8', '{"键":"汉😀"}', [3, 1, 10, 3, 7], 'accept_resource'], ['escaped-multibyte', 'utf8', '{"\\u952e":"\\u6c49\\ud83d\\ude00"}', [3, 1, 10, 3, 7], 'accept_resource'], ['pair-low-bound', 'utf8', '"\\ud800\\udc00"', [1, 0, 4, 0, 4], 'accept_resource'], ['pair-high-bound', 'utf8', '"\\udbff\\udfff"', [1, 0, 4, 0, 4], 'accept_resource'], ['utf8-widths', 'utf8', '"\\u007f\\u0080\\u07ff\\u0800"', [1, 0, 8, 0, 8], 'accept_resource'], ['escaped-key', 'utf8', '{"\\"\\\\\\t":"a"}', [3, 1, 4, 3, 1], 'accept_resource'], ['nested-containers', 'utf8', '[{},[[]]]', [4, 3, 0, 0, 0], 'accept_resource'], ['number-128', 'utf8', '10000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', [1, 0, 0, 0, 0], 'accept_resource'], ['number-129', 'utf8', '100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', [1, 0, 0, 0, 0], 'resource_abort_number128'], ['empty-key', 'utf8', '{"":"é"}', [3, 1, 2, 0, 2], 'accept_resource'], ['non-json', 'utf8', '<html>x</html>', None, 'metadata_reject_wire_delegate'], ['invalid-utf8', 'hex', '7b2261223a22ff227d', None, 'metadata_reject_wire_delegate'], ['trailing-comma', 'utf8', '{"a":1,}', None, 'metadata_reject_wire_delegate'], ['nan', 'utf8', '{"a":NaN}', None, 'metadata_reject_wire_delegate'], ['overflow', 'utf8', '{"a":1e999}', None, 'metadata_reject_wire_delegate'], ['lone-high', 'utf8', '"\\ud800"', None, 'metadata_reject_wire_delegate'], ['lone-low', 'utf8', '"\\udc00"', None, 'metadata_reject_wire_delegate'], ['malformed-tail', 'utf8', 'X [[[[0]]]]', None, 'wire_abort_depth3'], ['broken-sequence', 'hex', '22e28222', None, 'metadata_reject_wire_delegate'], ['opaque403', 'utf8', '100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', None, 'bypass_403'], ['transient503', 'utf8', '100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', None, 'bypass_503'], ['truncated-prefix', 'utf8', '100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', None, 'bypass_truncated200'], ['transport-or-deadline', 'utf8', '100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', None, 'bypass_error200_or_deadline200']]
CSV_RAW = (b'record_id,title,doi,year,authors,journal,abstract,url\n'
           b'shared,A alpha,10.1234/ab,2020,,,,\n'
           b'b,Bridge,10.1234/ab,2021,,,,\n')
RIS_C = (b'TY  - JOUR\nID  - shared\nID  - shared\nTI  - Bridge\n'
         b'DO  - 10.1234/c\nER  - \n')
RIS_D = (b'TY  - JOUR\nID  - \nTI  - First\nT1  - Second\n'
         b'DO  - 10.1234/x\nDO  - 10.1234/y\nER  - \n')
EPMC_RECORDS = [
    {'source': 'MED', 'id': 'shared', 'title': ' bridge\t', 'doi': '10.1234/c'},
    {'source': 'MED', 'id': 'f', 'title': 17, 'doi': None},
]


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + '\n').encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decoded(path):
    return json.loads(path.read_bytes())


def ref_key(value):
    return value['capture_sha256'], value['occurrence_id'] or ''


def fixture_json_stats(value):
    nodes = 1
    text = 0
    if isinstance(value, dict):
        for key, child in value.items():
            nodes += 1
            text += len(key.encode('utf-8'))
            sub = fixture_json_stats(child)
            nodes += sub['nodes']
            text += sub['decoded_utf8_bytes']
    elif isinstance(value, list):
        for child in value:
            sub = fixture_json_stats(child)
            nodes += sub['nodes']
            text += sub['decoded_utf8_bytes']
    elif isinstance(value, str):
        text += len(value.encode('utf-8'))
    return {'nodes': nodes, 'decoded_utf8_bytes': text}


def thousand_fixture_admission(directory, input_definition):
    """Handwritten conservative v004 whole-path arithmetic, no registry imports.

    Logical work units are not RAM/disk/CPU. Scope includes both helper replays,
    all eight FUTURE module files at1MiB each, and both private pipe endpoints.
    """
    directory = Path(directory)
    names = ('capture.json', 'protocol.json', 'raw/export.csv', 'records.json')
    sizes = {name: (directory / name).stat().st_size for name in names}
    documents = {name: decoded(directory / name) for name in names if name.endswith('.json')}
    stats = {name: fixture_json_stats(value) for name, value in documents.items()}
    source = (directory / 'raw/export.csv').read_bytes()
    count = 1000
    source_bytes = sum(sizes.values())
    file_count = 4
    query_id = documents['capture.json']['query_id']
    query_bytes = len(query_id.encode('utf-8'))
    policy_cap = documents['protocol.json']['resource_policy']['max_import_records']
    row_bound = min(policy_cap + 1, source.count(b'\r') + source.count(b'\n') + 1)
    node_bound = 64 * row_bound + 64
    text_bound = 16 * len(source) + 64 * node_bound + query_bytes
    expected_record_bound = 6 * text_bound + 256 * node_bound + 4096
    materialization = (256 * (sum(v['nodes'] for v in stats.values()) + node_bound)
                       + 16 * (sum(v['decoded_utf8_bytes'] for v in stats.values()) + text_bound)
                       + 65536)
    code_bytes_upper = 8 * 1048576
    control_max = 1048576
    reply_max = 65536
    stderr_max = 2048
    child_pipe_io = 2 * (control_max + 1) + 2 * reply_max + 2 * stderr_max
    parent_pipe_io = 2 * control_max + 2 * (reply_max + 1) + 2 * (stderr_max + 1)
    replay_reads = source_bytes + file_count
    child_io = code_bytes_upper + 8 + 2 * (source_bytes + file_count) + replay_reads + child_pipe_io
    bootstrap = 65536 + 8 * code_bytes_upper
    control_work = 512 * control_max + 1024 * 3004
    reply_work = 8 * 1048576
    child_work = bootstrap + materialization + 16 * (source_bytes + expected_record_bound) + child_io + control_work + reply_work
    # For this exact unique-ID/title/DOI fixture:0 candidate groups. Original_record
    # appears once; <=8192 extra canonical bytes/row bounds every fixed wrapper/view,
    # indentation and short synthetic title/DOI duplicates. Metadata terms explicit.
    derived_bytes_upper = (sizes['records.json'] + 8192 * count + 65536 * file_count
                           + 4 * sizes['protocol.json'] + 4 * sizes['capture.json'] + 2 * 65536)
    input_bytes_upper = control_max  # actual tiny input is lower; retain whole cap
    build_own_io = (input_bytes_upper + 1 + code_bytes_upper + 8
                    + 8 * (source_bytes + file_count) + source_bytes
                    + derived_bytes_upper + 2 * (derived_bytes_upper + 3)
                    + 2 * parent_pipe_io + 4096)
    build_io = build_own_io + 2 * child_io
    validate_own_io = code_bytes_upper + 8 + 2 * (source_bytes + derived_bytes_upper + file_count + 3) + parent_pipe_io + 4096
    validate_io = validate_own_io + child_io
    # Loose fixture-specific own-work ceiling:<=16 encoding passes with5B prepay,
    # <=32 bounded walks;64x scoped source/output/input/code text/hash allowance;
    # conservative new row/group-edge terms. This is an admission arithmetic bound,
    # not an observed implementation counter or general k*S CPU claim.
    own_nodes = stats['records.json']['nodes'] + 256 * count + 4096 * (file_count + 8)
    own_text = (stats['records.json']['decoded_utf8_bytes'] + 8192 * count
                + 4 * sizes['protocol.json'] + 4 * sizes['capture.json'])
    own_canonical = 6 * own_text + 256 * own_nodes + 1
    own_work_common = (16 * 5 * own_canonical + 32 * 64 * own_nodes
                       + 128 * (7 * count + 2) + 64 * (source_bytes + derived_bytes_upper + input_bytes_upper + code_bytes_upper))
    build_work = build_own_io + own_work_common + 2 * child_work
    validate_work = validate_own_io + own_work_common + child_work
    return {'synthetic': True, 'metadata_only': True, 'actual_network': False,
            'occurrences': count, 'abstract_utf8_bytes_each': 2048, 'expected_groups': 0,
            'file_sizes': sizes, 'metadata_stats': stats, 'source_bytes_S': source_bytes,
            'file_count_F': file_count, 'inherited_query_utf8_bytes_Q': query_bytes,
            'row_bound_R': row_bound, 'node_bound_U': node_bound, 'text_bound_V': text_bound,
            'expected_record_canonical_bound_D': expected_record_bound, 'materialization_work_P': materialization,
            'future_code_bytes_upper_C': code_bytes_upper, 'child_io_grant_bytes': child_io,
            'child_work_grant_units': child_work, 'derived_bytes_upper_Z': derived_bytes_upper,
            'parent_pipe_io_upper_each': parent_pipe_io, 'parent_own_work_common_upper_units': own_work_common,
            'build_data_io_upper_bytes': build_io, 'validate_data_io_upper_bytes': validate_io,
            'build_work_upper_units': build_work, 'validate_work_upper_units': validate_work,
            'data_io_max_bytes': 1073741824, 'work_max_units': 68719476736,
            'build_io_headroom_bytes': 1073741824 - build_io,
            'build_work_headroom_units': 68719476736 - build_work,
            'actual_new_registry_run': False}


class SyntheticClock:
    """Disclosed only for synthetic fixture creation, never actual-pilot timing."""
    def __init__(self, day=1):
        self.value = 0.0
        self.day = day
    def __call__(self):
        return self.value
    def sleep(self, delay):
        self.value += delay
    def utcnow(self):
        return datetime.datetime(2026, 1, self.day, tzinfo=datetime.timezone.utc) + datetime.timedelta(seconds=self.value)


class SyntheticResponse:
    status = 200
    headers = {'Content-Type': 'application/json'}
    def __init__(self, raw, status=200):
        self.status = status
        self.stream = io.BytesIO(raw)
    def read(self, size):
        return self.stream.read(size)
    def close(self):
        self.stream.close()


class FixtureMixin:
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='screening-contract-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        # Current accepted APIs only; never import old tests as fixture producers.
        if str(SCRIPTS) not in sys.path:
            sys.path.insert(0, str(SCRIPTS))
        self.csv = importlib.import_module('search_records')
        self.ris = importlib.import_module('ris_import')
        self.epmc = importlib.import_module('epmc_search')
        self.Error = importlib.import_module('search_contract').ContractError
        for module in (self.csv, self.ris, self.epmc):
            self.assertEqual(Path(module.__file__).resolve().parent, SCRIPTS.resolve())
        self.protocol_value = decoded(ROOT / 'examples/search-records/protocol.json')
        self.protocol = self.base / 'protocol.json'
        self.protocol.write_bytes(encoded(self.protocol_value))
        self.items = []
        self.labels = {}
        self.out = self.base / 'registry'

    def add(self, label, adapter, directory, receipt, namespace):
        item = {'adapter': adapter, 'directory': str(directory),
                'receipt_sha256': receipt['sha256'], 'source_namespace': namespace}
        self.labels[label] = item
        self.items.append(item)
        return item

    def make_epmc(self, label, *, records=None, anomaly=False, failure=False, partial=False, day=1):
        value = copy.deepcopy(self.protocol_value)
        value['queries'][0]['provider'] = 'europe_pmc'
        value['resource_policy']['api'].update(page_size=2, max_records=10, max_pages=3)
        path = self.base / (label + '-protocol.json')
        path.write_bytes(encoded(value))
        body = encoded({'hitCount': 9 if anomaly else len(records or []),
                        'request': {'queryString': value['queries'][0]['strategy'],
                                    'cursorMark': '*', 'pageSize': 2,
                                    'resultType': 'core', 'synonym': False},
                        'resultList': {'result': records or []}})
        clock = SyntheticClock(day=day)
        calls = []
        def send(url, timeout):
            calls.append((url, timeout))
            if failure:
                error = ValueError('invented permanent transport failure')
                if partial:
                    error.partial = b'prefix'
                raise error
            return SyntheticResponse(body)
        directory = self.base / label
        result = self.epmc.search(path, 'q1', directory, transport=send,
                                  clock=clock, sleeper=clock.sleep)
        self.assertEqual(len(calls), 1)
        self.assertTrue(self.epmc.validate(directory, result['search_run']['sha256'])['valid'])
        self.add(label, 'epmc', directory, result['search_run'], None)
        return directory, body

    def make_thousand(self):
        value = copy.deepcopy(self.protocol_value)
        value['project_id'] = 'synthetic-1000-metadata-admission'
        value['research_question'] = 'Invented metadata capacity unit fixture; no real papers or scientific validation'
        value['resource_policy']['max_import_records'] = 1000
        path = self.base / 'thousand-protocol.json'
        path.write_bytes(encoded(value))
        text = io.StringIO(newline='')
        writer = csv.writer(text, lineterminator='\n')
        writer.writerow(['record_id', 'title', 'doi', 'year', 'authors', 'journal', 'abstract', 'url'])
        for index in range(1000):
            writer.writerow(['synthetic-%04d' % index, 'Synthetic title %04d' % index,
                             '10.1234/synthetic-%04d' % index, '2020', 'Synthetic Author',
                             'Synthetic Journal', 'A' * 2048, 'https://example.invalid/%04d' % index])
        source = self.base / 'thousand.csv'
        source.write_bytes(text.getvalue().encode('utf-8'))
        directory = self.base / 'thousand-capture'
        receipt = self.csv.import_csv(path, 'q1', source, directory)
        self.assertTrue(self.csv.validate(directory, receipt['sha256'])['valid'])
        item = {'adapter': 'csv', 'directory': str(directory),
                'receipt_sha256': receipt['sha256'], 'source_namespace': 'synthetic-capacity'}
        definition = {'schema_version': 'screening-registry-input/1', 'captures': [item], 'parent': None}
        return definition, thousand_fixture_admission(directory, definition)

    def make_eight(self):
        source = self.base / 'source.csv'
        source.write_bytes(CSV_RAW)
        for label, searched in [('A', '2026-01-01T00:00:00Z'), ('A2', '2026-01-02T00:00:00Z')]:
            directory = self.base / label
            receipt = self.csv.import_csv(self.protocol, 'q1', source, directory, searched_at=searched)
            self.add(label, 'csv', directory, receipt, 'catalog')
        for label, raw in [('C', RIS_C), ('D', RIS_D)]:
            source = self.base / (label + '.ris')
            source.write_bytes(raw)
            directory = self.base / label
            receipt = self.ris.import_ris(self.protocol, 'q1', source, directory)
            self.add(label, 'ris', directory, receipt, 'catalog')
        _, epmc_raw = self.make_epmc('E', records=EPMC_RECORDS)
        # Independently handwritten source-recipe identity formulas.
        csv_ids = ['occ-' + digest((digest(CSV_RAW) + ':' + str(i)).encode('ascii')) for i in (1, 2)]
        ris_c = 'ris-occ-' + digest((digest(RIS_C) + ':1').encode('ascii'))
        ris_d = 'ris-occ-' + digest((digest(RIS_D) + ':1').encode('ascii'))
        epmc_ids = ['occ-' + digest(('%s:1:%d' % (digest(epmc_raw), i)).encode('ascii')) for i in (0, 1)]
        self.expected_raw_identities = {
            'A': {'recipe': 'csv-raw/1', 'export': {'sha256': digest(CSV_RAW), 'bytes': len(CSV_RAW)}, 'attempts': None},
            'A2': {'recipe': 'csv-raw/1', 'export': {'sha256': digest(CSV_RAW), 'bytes': len(CSV_RAW)}, 'attempts': None},
            'C': {'recipe': 'ris-raw/1', 'export': {'sha256': digest(RIS_C), 'bytes': len(RIS_C)}, 'attempts': None},
            'D': {'recipe': 'ris-raw/1', 'export': {'sha256': digest(RIS_D), 'bytes': len(RIS_D)}, 'attempts': None},
            'E': {'recipe': 'europe-pmc-core/1', 'export': None,
                  'attempts': [{'sequence': 1, 'body': {'sha256': digest(epmc_raw), 'bytes': len(epmc_raw)},
                                'body_complete': True, 'truncated': False, 'transport_error': None}]},
        }
        self.expected_counts = {
            'A': {'occurrence_count': 2, 'reported_hits': None,
                  'searched_at': {'status': 'known', 'value': '2026-01-01T00:00:00Z'}, 'coverage': 'manual_export_unknown'},
            'A2': {'occurrence_count': 2, 'reported_hits': None,
                   'searched_at': {'status': 'known', 'value': '2026-01-02T00:00:00Z'}, 'coverage': 'manual_export_unknown'},
            'C': {'occurrence_count': 1, 'reported_hits': None,
                  'searched_at': {'status': 'unknown', 'value': None}, 'coverage': 'manual_export_unknown'},
            'D': {'occurrence_count': 1, 'reported_hits': None,
                  'searched_at': {'status': 'unknown', 'value': None}, 'coverage': 'manual_export_unknown'},
            'E': {'status': 'exhausted', 'termination_reason': 'terminal_consistent', 'diagnostics': ['terminal_consistent'],
                  'attempt_count': 1, 'successful_pages': 1, 'observed_bytes': len(epmc_raw),
                  'reported_hit_counts': [2], 'source_record_count': 2, 'normalized_occurrence_count': 2,
                  'unique_provider_count': 2, 'unconsumed': [], 'terminal_seen': True},
        }
        self.refs = {}
        for label, capture, occurrence in [('a', 'A', csv_ids[0]), ('b', 'A', csv_ids[1]),
                                            ('a2', 'A2', csv_ids[0]), ('b2', 'A2', csv_ids[1]),
                                            ('c', 'C', ris_c), ('d', 'D', ris_d),
                                            ('e', 'E', epmc_ids[0]), ('f', 'E', epmc_ids[1])]:
            self.refs[label] = {'capture_sha256': self.labels[capture]['receipt_sha256'], 'occurrence_id': occurrence}
        self.expected_views = {
            'a': ('A alpha', 'a alpha', '10.1234/ab'), 'b': ('Bridge', 'bridge', '10.1234/ab'),
            'a2': ('A alpha', 'a alpha', '10.1234/ab'), 'b2': ('Bridge', 'bridge', '10.1234/ab'),
            'c': ('Bridge', 'bridge', '10.1234/c'), 'd': (None, None, None),
            'e': (' bridge\t', 'bridge', '10.1234/c'), 'f': (None, None, None),
        }
        return {'schema_version': 'screening-registry-input/1', 'captures': copy.deepcopy(self.items), 'parent': None}

    def input_path(self, value):
        path = self.base / 'registry-input.json'
        path.write_bytes(encoded(value))
        return path

    def expected_groups(self):
        sha_a, sha_a2 = [self.labels[n]['receipt_sha256'] for n in ('A', 'A2')]
        raw_identity = {'recipe': 'csv-raw/1', 'export': {'sha256': digest(CSV_RAW), 'bytes': len(CSV_RAW)}, 'attempts': None}
        capture_members = [{'capture_sha256': s, 'occurrence_id': None} for s in sorted([sha_a, sha_a2])]
        groups = []
        for rule in ('same_retained_input', 'same_whole_input'):
            key = {'raw_identity_sha256': digest(encoded(raw_identity))}
            groups.append({'rule': rule, 'key': key, 'members': capture_members,
                           'evidence': [{'capture_sha256': s, 'raw_identity': raw_identity,
                                         'whole_input_complete': True} for s in sorted([sha_a, sha_a2])]})
        provider = {'provider': 'manual_export', 'database': 'synthetic-index',
                    'source_namespace': 'catalog', 'source': None}
        specifications = [
            ('scoped_literal_id', {**provider, 'id': 'shared'}, ['a', 'a2']),
            ('scoped_literal_id', {**provider, 'id': 'b'}, ['b', 'b2']),
            ('doi', {'value': '10.1234/ab'}, ['a', 'b', 'a2', 'b2']),
            ('doi', {'value': '10.1234/c'}, ['c', 'e']),
            ('exact_title', {'value': 'A alpha'}, ['a', 'a2']),
            ('exact_title', {'value': 'Bridge'}, ['b', 'b2', 'c']),
            ('title_key/1', {'value': 'a alpha'}, ['a', 'a2']),
            ('title_key/1', {'value': 'bridge'}, ['b', 'b2', 'c', 'e']),
        ]
        for rule, key, labels in specifications:
            members = sorted([self.refs[n] for n in labels], key=ref_key)
            groups.append({'rule': rule, 'key': key, 'members': members,
                           'evidence': [{'ref': ref, 'value': key if rule == 'scoped_literal_id' else key['value']}
                                        for ref in members]})
        return sorted(groups, key=lambda group: (group['rule'], encoded(group['key'])))


class ContractFixtureTests(FixtureMixin, unittest.TestCase):
    """These run before production exists, proving fixture expectations are valid."""
    def test_handwritten_eight_occurrences_and_existing_adapter_receipts(self):
        definition = self.make_eight()
        self.assertEqual(set(definition), INPUT_KEYS)
        self.assertEqual(len(definition['captures']), 5)
        self.assertEqual(len(set(i['receipt_sha256'] for i in self.items)), 5)
        self.assertEqual(len(self.refs), 8)
        observed = set()
        for item in self.items:
            self.assertEqual(set(item), INPUT_CAPTURE_KEYS)
            directory = Path(item['directory'])
            records = decoded(directory / 'records.json')['occurrences']
            mod = {'csv': self.csv, 'ris': self.ris, 'epmc': self.epmc}[item['adapter']]
            check = mod.validate(directory, item['receipt_sha256'])
            self.assertIs(check['valid'], True)
            observed.update((item['receipt_sha256'], occ['occurrence_id']) for occ in records)
        self.assertEqual(observed, {ref_key(r) for r in self.refs.values()})
        self.assertEqual(self.refs['a']['occurrence_id'], self.refs['a2']['occurrence_id'])
        self.assertNotEqual(self.refs['a']['capture_sha256'], self.refs['a2']['capture_sha256'])
        groups = self.expected_groups()
        self.assertEqual(len(groups), 10)
        self.assertEqual(sum(len(g['members']) for g in groups), 25)
        self.assertEqual({g['rule'] for g in groups}, RULES)

    def test_ris_ambiguity_locators_and_epmc_original_types_are_real(self):
        self.make_eight()
        c = decoded(Path(self.labels['C']['directory']) / 'records.json')['occurrences'][0]
        d = decoded(Path(self.labels['D']['directory']) / 'records.json')['occurrences'][0]
        self.assertEqual(c['derived']['source_id'], {'value': None, 'entry_indexes': [0, 1]})
        self.assertEqual(c['derived']['title'], {'value': 'Bridge', 'entry_indexes': [2]})
        self.assertEqual(c['derived']['doi']['value'], '10.1234/c')
        self.assertEqual(c['derived']['doi']['entry_indexes'], [3])
        self.assertEqual(c['byte_span'], [0, len(RIS_C)])
        self.assertEqual(c['line_span'], [1, 6])
        self.assertEqual(d['derived']['source_id'], {'value': None, 'entry_indexes': [0]})
        self.assertEqual(d['derived']['title'], {'value': None, 'entry_indexes': [1, 2]})
        self.assertEqual(d['derived']['doi']['value'], None)
        self.assertEqual(d['derived']['doi']['entry_indexes'], [3, 4])
        e = decoded(Path(self.labels['E']['directory']) / 'records.json')['occurrences']
        self.assertEqual([o['raw'] for o in e], EPMC_RECORDS)
        self.assertEqual([o['result_index'] for o in e], [0, 1])
        self.assertEqual([o['page'] for o in e], [1, 1])
        self.assertEqual(decoded(Path(self.labels['E']['directory']) / 'search-run.json')['diagnostics'], ['terminal_consistent'])
        self.assertIsNone(e[1]['doi']['normalized'])

    def test_epmc_anomaly_unconsumed_and_sealed_partial_failure_baseline(self):
        anomaly, body = self.make_epmc('anomaly', records=EPMC_RECORDS, anomaly=True)
        run = decoded(anomaly / 'search-run.json')
        self.assertEqual(run['status'], 'anomalous')
        self.assertEqual(run['source_record_count'], 2)
        self.assertEqual(run['normalized_occurrence_count'], 0)
        self.assertEqual(run['unconsumed'], [{'attempt': 1, 'page': 1, 'count': 2, 'reason': 'terminal_unique_count_mismatch'}])
        self.assertEqual((anomaly / 'raw/attempt-000001.bin').read_bytes(), body)
        failed, _ = self.make_epmc('failed', failure=True, partial=True)
        run = decoded(failed / 'search-run.json')
        self.assertEqual(run['status'], 'failed')
        self.assertEqual(run['normalized_occurrence_count'], 0)
        attempt = decoded(failed / 'attempts.json')[0]
        self.assertIs(attempt['body_complete'], False)
        self.assertEqual(attempt['transport_error'], 'permanent')
        self.assertEqual((failed / 'raw/attempt-000001.bin').read_bytes(), b'prefix')

    def test_thousand_synthetic_metadata_default_dual_ledger_admission_arithmetic(self):
        definition, estimate = self.make_thousand()
        directory = Path(definition['captures'][0]['directory'])
        records = decoded(directory / 'records.json')['occurrences']
        self.assertEqual(len(records), 1000)
        self.assertTrue(all(len(o['raw']['abstract'].encode('utf-8')) == 2048 for o in records))
        self.assertEqual(len({o['occurrence_id'] for o in records}), 1000)
        self.assertEqual(len({o['raw']['record_id'] for o in records}), 1000)
        self.assertEqual(estimate['expected_groups'], 0)
        self.assertEqual(estimate['inherited_query_utf8_bytes_Q'], 2)
        self.assertGreaterEqual(estimate['row_bound_R'], 1001)  # old CSV cap+1 allocation
        self.assertLessEqual(estimate['derived_bytes_upper_Z'], 268435456)
        for key in ('build_data_io_upper_bytes', 'validate_data_io_upper_bytes'):
            self.assertLess(estimate[key], estimate['data_io_max_bytes'])
        for key in ('build_work_upper_units', 'validate_work_upper_units'):
            self.assertLess(estimate[key], estimate['work_max_units'])

    def test_inherited_long_query_text_opaque_failure_retains_old_api_and_bound(self):
        value = copy.deepcopy(self.protocol_value)
        query = 'q' * 4097  # deliberately exceeds SHORT; not a new restriction
        value['queries'][0].update(provider='europe_pmc', query_id=query)
        path = self.base / 'long-query-protocol.json'
        path.write_bytes(encoded(value))
        out = self.base / 'long-query-403'
        clock = SyntheticClock()
        receipt = self.epmc.search(path, query, out,
                                   transport=lambda url, timeout: SyntheticResponse(b'opaque403', status=403),
                                   clock=clock, sleeper=clock.sleep)
        self.assertEqual(receipt['status'], 'failed')
        self.assertTrue(self.epmc.validate(out, receipt['search_run']['sha256'])['valid'])
        self.assertEqual(decoded(out / 'records.json'),
                         {'schema_version': 'epmc-records/1', 'query_id': query, 'occurrences': []})
        # Preserve review002's original static witness using the documented recipe.
        old_d = 6 * (64 * 320) + 256 * 320 + 4096
        witness = encoded({'schema_version': 'epmc-records/1', 'query_id': 'q' * 300000, 'occurrences': []})
        self.assertEqual(old_d, 208896)
        self.assertEqual(len(witness), 300080)
        self.assertGreater(len(witness), old_d)
        corrected_v = 64 * 320 + 300000
        corrected_d = 6 * corrected_v + 256 * 320 + 4096
        self.assertGreaterEqual(corrected_d, len(witness))


class MissingFeatureREDTests(unittest.TestCase):
    def test_000_registry_build_and_validate_feature_is_available(self):
        missing = [name for name in NEW if not (SCRIPTS / name).is_file()]
        self.assertEqual(missing, [], 'screening registry build/validate feature absent: ' + ', '.join(missing))


@unittest.skipUnless(IMPLEMENTED, 'not implemented yet; explicit MissingFeatureREDTests assertion supplies RED')
class RegistryBehaviorTests(FixtureMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.mod = importlib.import_module('screening_registry')
        self.contract = importlib.import_module('screening_contract')
        self.Error = self.contract.RegistryError

    def build(self, definition, **kwargs):
        return self.mod.build_registry(self.input_path(definition), self.out, **kwargs)

    def document(self, name='registry.json'):
        return decoded(self.out / name)

    def test_exact_closed_output_eight_independent_projections_and_groups(self):
        value = self.make_eight()
        receipt = self.build(value)
        self.assertEqual(set(receipt), PIN_KEYS)
        self.assertEqual(receipt, {'path': 'receipt.json', 'sha256': digest((self.out / 'receipt.json').read_bytes()),
                                   'bytes': (self.out / 'receipt.json').stat().st_size})
        registry = self.document()
        self.assertEqual(set(registry), REGISTRY_KEYS)
        self.assertEqual(registry['schema_version'], 'screening-registry/1')
        self.assertEqual(registry['recipe'], 'screening-registry-recipe/1')
        self.assertEqual((registry['capture_count'], registry['occurrence_count']), (5, 8))
        self.assertIsNone(registry['parent'])
        self.assertEqual(registry['parent_check'], 'absent')
        self.assertEqual(registry['limitations'], LIMITATIONS)
        self.assertEqual(len(registry['captures']), 5)
        shas = [c['capture_sha256'] for c in registry['captures']]
        self.assertEqual(shas, sorted(i['receipt_sha256'] for i in self.items))
        rows = {ref_key(o['ref']): o for o in registry['occurrences']}
        self.assertEqual(list(rows), sorted(ref_key(r) for r in self.refs.values()))
        for label, expected in self.expected_views.items():
            row = rows[ref_key(self.refs[label])]
            self.assertEqual(set(row), OCCURRENCE_KEYS)
            self.assertEqual((row['title'], row['title_key'], row['doi']), expected)
            self.assertEqual(set(row['provider_identity']), PROVIDER_KEYS)
        self.assertEqual(rows[ref_key(self.refs['f'])]['issues'], ['title_not_string'])
        self.assertIsNone(rows[ref_key(self.refs['c'])]['provider_identity']['id'])
        self.assertEqual(rows[ref_key(self.refs['a'])]['source_locator'],
                         {'csv_record_number': 1, 'physical_start_line': 2, 'physical_end_line': 2})
        self.assertEqual(rows[ref_key(self.refs['c'])]['source_locator'],
                         {'byte_span': [0, len(RIS_C)], 'line_span': [1, 6]})
        epmc_record = decoded(Path(self.labels['E']['directory']) / 'records.json')['occurrences'][0]
        self.assertEqual(rows[ref_key(self.refs['e'])]['source_locator'],
                         {'response_sha256': epmc_record['response_sha256'], 'page': 1, 'result_index': 0})
        candidates = self.document('candidates.json')
        self.assertEqual(set(candidates), CANDIDATE_KEYS)
        self.assertEqual(candidates['schema_version'], 'screening-candidates/1')
        self.assertEqual(candidates['groups'], self.expected_groups())
        self.assertEqual(candidates['group_count'], 10)
        # A/B share DOI; B/C share title; A/C never become a fabricated component.
        self.assertFalse(any(set((ref_key(m) for m in g['members'])) ==
                             set(ref_key(self.refs[n]) for n in ('a', 'b', 'c')) for g in candidates['groups']))
        for group in candidates['groups']:
            self.assertEqual(set(group), GROUP_KEYS)
            for member in group['members']:
                self.assertEqual(set(member), REF_KEYS)
                self.assertEqual(member['occurrence_id'] is None, group['rule'] in CAPTURE_RULES)
                if member['occurrence_id'] is not None:
                    self.assertIn(ref_key(member), rows)
        seal = self.document('receipt.json')
        self.assertEqual(set(seal), RECEIPT_KEYS)
        self.assertEqual(seal['schema_version'], 'screening-registry-receipt/1')
        listed = [p['path'] for p in seal['files']]
        self.assertEqual(listed, sorted(listed))
        self.assertEqual(len(listed), len(set(listed)))
        self.assertNotIn('receipt.json', listed)
        files = {p.relative_to(self.out).as_posix() for p in self.out.rglob('*') if p.is_file()}
        self.assertEqual(files, set(listed) | {'receipt.json'})
        self.assertEqual({p.name for p in self.out.iterdir()}, {'registry.json', 'candidates.json', 'receipt.json', 'captures'})
        for pin in seal['files']:
            self.assertEqual(set(pin), PIN_KEYS)
            raw = (self.out / pin['path']).read_bytes()
            self.assertEqual(pin, {'path': pin['path'], 'sha256': digest(raw), 'bytes': len(raw)})
        for name in ('registry.json', 'candidates.json', 'receipt.json'):
            self.assertEqual((self.out / name).read_bytes(), encoded(self.document(name)))
        for key in ('recipe', 'parent', 'parent_check', 'capture_count', 'occurrence_count', 'limitations'):
            self.assertEqual(seal[key], registry[key])
        self.assertEqual(seal['registry'], next(p for p in seal['files'] if p['path'] == 'registry.json'))
        self.assertEqual(seal['candidates'], next(p for p in seal['files'] if p['path'] == 'candidates.json'))
        for index, capture in enumerate(registry['captures'], 1):
            self.assertEqual(set(capture), CAPTURE_KEYS)
            directory = 'captures/%04d' % index
            self.assertEqual(capture['directory'], directory)
            original = next(Path(i['directory']) for i in self.items if i['receipt_sha256'] == capture['capture_sha256'])
            source_files = {p.relative_to(original).as_posix(): p.read_bytes() for p in original.rglob('*') if p.is_file()}
            copied = self.out / directory
            self.assertEqual({p.relative_to(copied).as_posix(): p.read_bytes() for p in copied.rglob('*') if p.is_file()}, source_files)
            receipt_name = 'search-run.json' if capture['adapter'] == 'epmc' else 'capture.json'
            self.assertEqual(capture['original_declaration'], decoded(original / receipt_name))
            label = next(n for n, i in self.labels.items() if i['receipt_sha256'] == capture['capture_sha256'])
            raw_identity = self.expected_raw_identities[label]
            self.assertEqual(capture['raw_identity'], raw_identity)
            self.assertEqual(capture['raw_identity_sha256'], digest(encoded(raw_identity)))
            self.assertIs(capture['whole_input_complete'], True)
            self.assertEqual(capture['original_counts'], self.expected_counts[label])
            self.assertEqual(capture['source_namespace'], self.labels[label]['source_namespace'])
            self.assertEqual(capture['query'], decoded(original / 'protocol.json')['queries'][0])
            self.assertEqual(capture['files'], [{'path': name, 'sha256': digest(raw), 'bytes': len(raw)}
                                                for name, raw in sorted(source_files.items())])
            self.assertEqual(capture['receipt'], {'path': receipt_name, 'sha256': digest(source_files[receipt_name]),
                                                'bytes': len(source_files[receipt_name])})
        valid = self.mod.validate(self.out, receipt['sha256'])
        self.assertEqual(set(valid), VALIDATION_KEYS)
        self.assertEqual(valid, {'valid': True, 'receipt': receipt, 'capture_count': 5, 'occurrence_count': 8, 'parent_check': 'absent'})
        # Same selected closed inputs, including their times, yield identical output.
        self.out = self.base / 'registry-rerun'
        second = self.build(value)
        self.assertEqual(second, receipt)

    def test_duplicate_receipt_rejects_distinct_receipt_identical_raw_ids_survive(self):
        value = self.make_eight()
        value['captures'].append(copy.deepcopy(value['captures'][0]))
        with self.assertRaisesRegex(self.Error, 'duplicate.*receipt'):
            self.build(value)
        self.assertFalse(self.out.exists())
        value['captures'].pop()
        self.build(value)
        self.assertEqual(self.document()['occurrence_count'], 8)

    def test_null_and_distinct_namespace_disable_or_separate_manual_literal_groups(self):
        value = self.make_eight()
        for namespace in (None, 'another-catalog'):
            value['captures'][1]['source_namespace'] = namespace
            self.out = self.base / ('namespace-null' if namespace is None else 'namespace-other')
            self.build(value)
            self.assertFalse(any(g['rule'] == 'scoped_literal_id' for g in self.document('candidates.json')['groups']))
            row = next(c for c in self.document()['captures'] if c['capture_sha256'] == self.labels['A2']['receipt_sha256'])
            self.assertEqual(row['source_namespace'], namespace)
            self.assertEqual(self.document()['occurrence_count'], 8)

    def test_parent_declaration_is_anchored_external_not_checked_and_no_ancestry_copy(self):
        value = self.make_eight()
        parent = {'receipt_sha256': 'a' * 64, 'reason': 'explicit selected prior snapshot'}
        value['parent'] = parent
        with self.assertRaisesRegex(self.Error, 'parent.*external|expected.parent'):
            self.build(value)
        self.assertFalse(self.out.exists())
        receipt = self.build(value, expected_parent_sha256='a' * 64)
        self.assertEqual(self.document()['parent'], parent)
        self.assertEqual(self.document()['parent_check'], 'external_not_checked')
        self.assertEqual(self.mod.validate(self.out, receipt['sha256'])['parent_check'], 'external_not_checked')
        self.assertFalse((self.out / 'parent').exists())
        self.out = self.base / 'wrong-parent'
        with self.assertRaises(self.Error):
            self.build(value, expected_parent_sha256='b' * 64)
        value['parent'] = None
        with self.assertRaises(self.Error):
            self.build(value, expected_parent_sha256='a' * 64)

    def test_epmc_anomaly_and_sealed_failure_preserve_unknowns_unsealed_rejected(self):
        anomaly, _ = self.make_epmc('anomaly', records=EPMC_RECORDS, anomaly=True)
        failed, _ = self.make_epmc('failed', failure=True, partial=True)
        value = {'schema_version': 'screening-registry-input/1', 'captures': self.items, 'parent': None}
        self.build(value)
        registry = self.document()
        self.assertEqual((registry['capture_count'], registry['occurrence_count']), (2, 0))
        self.assertEqual(registry['occurrences'], [])
        self.assertEqual(self.document('candidates.json')['groups'], [])
        rows = {r['capture_sha256']: r for r in registry['captures']}
        for label, directory in [('anomaly', anomaly), ('failed', failed)]:
            row = rows[self.labels[label]['receipt_sha256']]
            self.assertEqual(row['original_declaration'], decoded(directory / 'search-run.json'))
        self.assertIs(rows[self.labels['failed']['receipt_sha256']]['whole_input_complete'], False)
        (failed / 'incomplete.json').write_bytes(b'{}\n')
        self.out = self.base / 'unsealed-registry'
        with self.assertRaises(self.Error):
            self.build(value)
        self.assertFalse(self.out.exists())

    def test_incomplete_retained_epmc_bytes_never_get_whole_input_hint(self):
        first, _ = self.make_epmc('partial1', failure=True, partial=True)
        second, _ = self.make_epmc('partial2', failure=True, partial=True, day=2)
        # Distinct receipts come from the old public API's disclosed fixture clock.
        self.assertNotEqual(self.items[0]['receipt_sha256'], self.items[1]['receipt_sha256'])
        self.assertTrue(self.epmc.validate(second, self.items[1]['receipt_sha256'])['valid'])
        value = {'schema_version': 'screening-registry-input/1', 'captures': self.items, 'parent': None}
        self.build(value)
        groups = self.document('candidates.json')['groups']
        self.assertEqual([g['rule'] for g in groups], ['same_retained_input'])
        self.assertTrue(all(m['occurrence_id'] is None for m in groups[0]['members']))
        self.assertEqual(self.document()['occurrences'], [])

    def test_output_under_input_is_rejected_before_mkdir_or_copy(self):
        value = self.make_eight()
        source = Path(value['captures'][0]['directory'])
        self.out = source / 'new-registry'
        before = {p: (p.read_bytes(), p.stat().st_ino, p.stat().st_mtime_ns)
                  for p in source.rglob('*') if p.is_file()}
        original_mkdir = Path.mkdir
        def guarded_mkdir(path, *args, **kwargs):
            if path == self.out:
                raise AssertionError('output-under-input reached mkdir')
            return original_mkdir(path, *args, **kwargs)
        with mock.patch.object(Path, 'mkdir', guarded_mkdir):
            with self.assertRaisesRegex(self.Error, 'output.*input|output.*capture'):
                self.build(value)
        self.assertFalse(self.out.exists())
        self.assertEqual({p: (p.read_bytes(), p.stat().st_ino, p.stat().st_mtime_ns) for p in before}, before)

    def test_closed_input_types_extra_keys_and_wrong_external_receipt(self):
        value = self.make_eight()
        variants = []
        extra = copy.deepcopy(value); extra['extra'] = None; variants.append(extra)
        wrong = copy.deepcopy(value); wrong['captures'][0]['receipt_sha256'] = '0' * 64; variants.append(wrong)
        namespace = copy.deepcopy(value); namespace['captures'][0]['source_namespace'] = False; variants.append(namespace)
        adapter = copy.deepcopy(value); adapter['captures'][0]['adapter'] = 'CSV'; variants.append(adapter)
        empty = copy.deepcopy(value); empty['captures'] = []; variants.append(empty)
        for candidate in variants:
            with self.subTest(candidate=candidate), self.assertRaises(self.Error):
                self.build(candidate)
            self.assertFalse(self.out.exists())

    def test_caps_and_depth_guard_precede_untrusted_parse_or_allocation(self):
        value = self.make_eight()
        with mock.patch.object(self.contract, 'MAX_OCCURRENCES', 7):
            with self.assertRaisesRegex(self.Error, 'occurrence.*limit|occurrence.*cap'):
                self.build(value)
        self.assertFalse(self.out.exists())
        path = self.base / 'deep.json'
        path.write_bytes(b'[' * 33 + b'0' + b']' * 33)
        with mock.patch.object(self.contract.json, 'loads', side_effect=AssertionError('depth guard reached json.loads')):
            with self.assertRaisesRegex(self.Error, 'depth'):
                self.mod.build_registry(path, self.out)
        self.assertFalse(self.out.exists())

    def parent_bindings(self):
        names = ('search_contract', 'search_records', 'ris_parser', 'ris_contract', 'ris_import', 'epmc_search')
        old = {name: tuple(sorted((key, id(value)) for key, value in vars(sys.modules[name]).items())) for name in names}
        import hashlib as hash_module
        std = {name: id(value) for name, value in [('os.walk', os.walk), ('os.scandir', os.scandir),
                                                  ('json.loads', json.loads), ('json.dumps', json.dumps),
                                                  ('json.JSONEncoder', json.JSONEncoder), ('hashlib.sha256', hash_module.sha256)]}
        return old, std, tuple(sys.path), {key: id(value) for key, value in sys.modules.items()}

    def test_predecode_limits_include_escaped_nonascii_values_keys_and_many_nodes(self):
        cases = [
            ('LONG_MAX_BYTES', 3, b'{"v":"\\u00e9\\u00e9"}', 'string|text|long|byte'),
            ('LONG_MAX_BYTES', 3, '{"v":"éé"}'.encode('utf-8'), 'string|text|long|byte'),
            ('SHORT_MAX_BYTES', 3, b'{"\\u00e9\\u00e9":0}', 'key|short|byte'),
            ('SHORT_MAX_BYTES', 3, '{"éé":0}'.encode('utf-8'), 'key|short|byte'),
            ('MAX_JSON_NODES', 4, b'[0,0,0,0]', 'node'),
            ('MAX_JSON_DEPTH', 32, b'[' * 33 + b'0' + b']' * 33, 'depth'),
        ]
        for name, limit, data, diagnostic in cases:
            for mode in ('metadata', 'wire'):
                budget = self.contract._Ledgers(1000000, 1000000)
                with self.subTest(name=name, mode=mode), mock.patch.object(self.contract, name, limit), mock.patch.object(
                        self.contract.json, 'loads', side_effect=AssertionError('resource guard reached decoder')):
                    with self.assertRaisesRegex(self.Error, diagnostic):
                        self.contract._load_json(data, 'unit resource input', budget=budget, mode=mode)

    def test_wire_resource_scan_preserves_opaque_and_malformed_old_classifications(self):
        for label, raw, expected, status in [('nonjson', b'<html>invented</html>', 'anomalous', 200),
                                             ('malformed', b'{bad', 'anomalous', 200),
                                             ('utf8', b'\xff', 'anomalous', 200),
                                             ('opaque403', b'opaque non-JSON 403', 'failed', 403)]:
            value = copy.deepcopy(self.protocol_value)
            value['queries'][0]['provider'] = 'europe_pmc'
            path = self.base / (label + '.json')
            path.write_bytes(encoded(value))
            clock = SyntheticClock()
            directory = self.base / label
            result = self.epmc.search(path, 'q1', directory,
                                      transport=lambda url, timeout: SyntheticResponse(raw, status=status),
                                      clock=clock, sleeper=clock.sleep)
            self.assertEqual(result['status'], expected)
            item = {'adapter': 'epmc', 'directory': str(directory),
                    'receipt_sha256': result['search_run']['sha256'], 'source_namespace': None}
            definition = {'schema_version': 'screening-registry-input/1', 'captures': [item], 'parent': None}
            self.out = self.base / (label + '-registry')
            self.build(definition)
            capture = self.document()['captures'][0]
            self.assertEqual(capture['original_counts']['status'], expected)
            self.assertEqual(capture['original_declaration'], decoded(directory / 'search-run.json'))
            self.assertEqual(self.document()['occurrences'], [])
            self.assertEqual((self.out / capture['directory'] / 'raw/attempt-000001.bin').read_bytes(), raw)
        failed, _ = self.make_epmc('opaque-prefix', failure=True, partial=True)
        self.out = self.base / 'opaque-prefix-registry'
        self.build({'schema_version': 'screening-registry-input/1', 'captures': self.items, 'parent': None})
        self.assertEqual(self.document()['captures'][0]['original_counts']['status'], 'failed')
        self.assertEqual((failed / 'raw/attempt-000001.bin').read_bytes(), b'prefix')

    def test_private_inventory_reenumerates_before_each_walk_without_unexpected_descent(self):
        self.make_eight()
        root = Path(self.labels['A']['directory'])
        files = []
        identities = []
        for path in sorted(root.rglob('*')):  # known accepted unit closure only
            if path.is_file():
                raw = path.read_bytes()
                relative = path.relative_to(root).as_posix()
                files.append({'path': relative, 'sha256': digest(raw), 'bytes': len(raw)})
                info = path.stat()
                identities.append({'path': relative, 'dev': info.st_dev, 'ino': info.st_ino,
                                   'mode': info.st_mode, 'size': info.st_size,
                                   'mtime_ns': info.st_mtime_ns, 'ctime_ns': info.st_ctime_ns})
        unexpected = root / 'unexpected-tree'
        scanned = []
        class Native:
            def __getattr__(inner, name):
                return getattr(os, name)
            def scandir(inner, path):
                scanned.append(Path(path))
                if Path(path) == unexpected:
                    raise AssertionError('private inventory descended unexpected tree')
                return os.scandir(path)
            def walk(inner, *args, **kwargs):
                raise AssertionError('private inventory delegated to recursive native walk')
        proxy = self.contract._ClosedOSProxy(Native(), root, 'csv', files, identities,
                                             self.contract._Ledgers(1000000, 1000000))
        self.assertEqual(len(list(proxy.walk(root, followlinks=False))), 2)
        unexpected.mkdir()
        # A mutation between preflight and old walk must be seen by the new walk.
        with self.assertRaisesRegex(self.Error, 'unexpected|inventory|closure'):
            list(proxy.walk(root, followlinks=False))
        self.assertNotIn(unexpected, scanned)
        self.assertEqual({p.name for p in unexpected.iterdir()}, set())

    def test_private_resource_abort_cannot_be_swallowed_as_old_semantic_anomaly(self):
        abort = self.contract._ReplayAbort
        self.assertTrue(issubclass(abort, RuntimeError))
        for swallowed in (ValueError, UnicodeError, RecursionError, self.csv.ContractError):
            self.assertFalse(issubclass(abort, swallowed))
        # The private proxy is a separate facade; no accepted/json binding changes.
        budget = self.contract._Ledgers(0, 0, error=abort)
        proxy = self.contract._JSONProxy(json, budget)
        with self.assertRaises(abort):
            proxy.loads('{"source":"MED","id":"1"}')

    def test_private_hash_and_encoder_reserve_before_original_delegate(self):
        abort = self.contract._ReplayAbort
        calls = []
        class Hash:
            def update(inner, data):
                calls.append(('update', data))
            def hexdigest(inner):
                calls.append(('hexdigest',))
                return '0' * 64
        def sha(data=b''):
            calls.append(('sha256', data))
            return Hash()
        proxy = self.contract._HashlibProxy(types.SimpleNamespace(sha256=sha), self.contract._Ledgers(0, 0, error=abort))
        with self.assertRaises(abort):
            proxy.sha256(b'x')
        self.assertEqual(calls, [])
        state = proxy.sha256()
        calls.clear()
        with self.assertRaises(abort):
            state.update(b'x')
        with self.assertRaises(abort):
            state.hexdigest()
        self.assertEqual(calls, [])
        class Encoder:
            def __init__(inner, *args, **kwargs):
                pass
            def iterencode(inner, value, *args, **kwargs):
                calls.append(('original_iter_advanced',))
                yield '{}'
        delegate = types.SimpleNamespace(JSONEncoder=Encoder,
                                         dumps=lambda *a, **k: calls.append(('dumps',)),
                                         loads=lambda *a, **k: calls.append(('loads',)))
        proxy = self.contract._JSONProxy(delegate, self.contract._Ledgers(0, 0, error=abort))
        with self.assertRaises(abort):
            proxy.dumps({'v': 'text'})
        with self.assertRaises(abort):
            list(proxy.JSONEncoder().iterencode({'v': 'text'}))
        self.assertEqual(calls, [])

    def test_parent_bindings_stable_during_success_failure_nested_and_overlap(self):
        value = self.make_eight()
        path = self.input_path(value)
        baseline = self.parent_bindings()
        original_spawn = self.mod._spawn_helper
        processes = []
        observations = []
        def spawn(*args, **kwargs):
            self.assertEqual(self.parent_bindings(), baseline)
            child = original_spawn(*args, **kwargs)
            processes.append(child)
            observations.append('spawn')
            self.assertEqual(self.parent_bindings(), baseline)
            return child
        monitor_stop = threading.Event()
        monitor_errors = []
        def monitor():
            while not monitor_stop.wait(0.002):
                if self.parent_bindings() != baseline:
                    monitor_errors.append('parent binding/cache changed during replay')
                    return
        monitor_thread = threading.Thread(target=monitor)
        monitor_thread.start()
        try:
            with mock.patch.object(self.mod, '_spawn_helper', side_effect=spawn):
                self.mod.build_registry(path, self.base / 'success')
                original_replay = self.mod._run_adapter_replay
                nested = []
                def replay(*args, **kwargs):
                    if not nested:
                        nested.append(True)
                        self.mod.build_registry(path, self.base / 'nested')
                    return original_replay(*args, **kwargs)
                with mock.patch.object(self.mod, '_run_adapter_replay', side_effect=replay):
                    self.mod.build_registry(path, self.base / 'outer')
                errors = []
                def build_at(name):
                    try:
                        self.mod.build_registry(path, self.base / name)
                    except BaseException as error:
                        errors.append(error)
                threads = [threading.Thread(target=build_at, args=(name,)) for name in ('overlap1', 'overlap2')]
                for thread in threads:
                    thread.start()
                # Old public calls remain usable while private registry children run.
                self.assertTrue(self.csv.validate(value['captures'][0]['directory'], value['captures'][0]['receipt_sha256'])['valid'])
                for thread in threads:
                    thread.join(60)
                    self.assertFalse(thread.is_alive())
                self.assertEqual(errors, [])
                # Repinned synthetic records force a genuine child semantic failure.
                first = Path(value['captures'][0]['directory'])
                records = decoded(first / 'records.json')
                records['occurrences'][0]['raw']['title'] = 'forged projection'
                raw = encoded(records)
                (first / 'records.json').write_bytes(raw)
                capture = decoded(first / 'capture.json')
                pin = {'path': 'records.json', 'sha256': digest(raw), 'bytes': len(raw)}
                capture['records'] = pin
                capture['files'][2] = pin
                (first / 'capture.json').write_bytes(encoded(capture))
                value['captures'][0]['receipt_sha256'] = digest((first / 'capture.json').read_bytes())
                with self.assertRaisesRegex(self.Error, 'semantic|replay'):
                    self.mod.build_registry(self.input_path(value), self.base / 'failure')
        finally:
            monitor_stop.set()
            monitor_thread.join(2)
        self.assertTrue(observations)
        self.assertEqual(monitor_errors, [])
        self.assertEqual(self.parent_bindings(), baseline)
        self.assertTrue(all(child.poll() is not None for child in processes))

    def test_legacy_wrong_origin_preload_is_unused_and_new_origin_canary_is_rejected(self):
        value = self.make_eight()
        path = self.input_path(value)
        marker = self.base / 'canary-executed'
        fake = self.base / 'fake'
        fake.mkdir()
        for name in ('search_records', 'search_contract', 'ris_import', 'epmc_search', 'screening_contract'):
            (fake / (name + '.py')).write_text('from pathlib import Path\nPath(' + repr(str(marker)) +
                                              ').write_text("executed")\nraise RuntimeError("wrong origin executed")\n')
        # Fresh parent import of NEW registry only; unused legacy cache stays untouched.
        driver = ("import sys,types,json; from pathlib import Path; "
                  "sys.path.insert(0," + repr(str(SCRIPTS)) + "); "
                  "import screening_registry as r; "
                  "fake=types.ModuleType('search_records'); fake.__file__=" + repr(str(fake / 'search_records.py')) + "; "
                  "fake.sentinel=object(); sys.modules['search_records']=fake; before=dict(vars(fake)); "
                  "receipt=r.build_registry(" + repr(str(path)) + "," + repr(str(self.base / 'unused-preload')) + "); "
                  "assert sys.modules['search_records'] is fake and dict(vars(fake))==before; print(json.dumps(receipt))")
        env = dict(os.environ, PYTHONPATH=str(fake))
        result = subprocess.run([sys.executable, '-B', '-S', '-c', driver], cwd=fake, env=env, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())
        driver = ("import sys,types; sys.path.insert(0," + repr(str(SCRIPTS)) + "); "
                  "fake=types.ModuleType('screening_contract'); fake.__file__=" + repr(str(fake / 'screening_contract.py')) + "; "
                  "sys.modules['screening_contract']=fake; import screening_registry")
        rejected = subprocess.run([sys.executable, '-B', '-S', '-c', driver], cwd=fake, env=env, capture_output=True, timeout=30)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(marker.exists())

    def test_dual_ledgers_do_not_borrow_refund_or_double_charge_transfers(self):
        ledgers = self.contract._Ledgers(10, 100)
        ledgers.reserve_io(4, 'unit physical read')
        self.assertEqual((ledgers.io_reserved_bytes, ledgers.work_reserved_units), (4, 4))
        ledgers.reserve_work(80, 'unit logical codec work')
        self.assertEqual((ledgers.io_reserved_bytes, ledgers.work_reserved_units), (4, 84))
        with self.assertRaises(self.Error):
            ledgers.reserve_io(7, 'cannot borrow abundant work for IO')
        self.assertEqual((ledgers.io_reserved_bytes, ledgers.work_reserved_units), (4, 84))
        with self.assertRaises(self.Error):
            ledgers.reserve_work(17, 'cannot borrow unused IO for work')
        self.assertEqual((ledgers.io_reserved_bytes, ledgers.work_reserved_units), (4, 84))
        parent = self.contract._Ledgers(100, 1000)
        parent.prepay_child(20, 200)
        self.assertEqual((parent.io_reserved_bytes, parent.work_reserved_units), (20, 200))
        # A missing reply/failed launch cannot credit/refund either grant.
        self.assertFalse(hasattr(parent, 'refund'))
        self.assertFalse(hasattr(self.contract, 'WORK_MAX_BYTES'))
        self.assertEqual(self.contract.DATA_IO_MAX_BYTES, 1073741824)
        self.assertEqual(self.contract.WORK_MAX_UNITS, 68719476736)

    def test_thousand_synthetic_metadata_build_and_validate_under_defaults(self):
        definition, estimate = self.make_thousand()
        receipt = self.build(definition)
        self.assertEqual(self.document()['occurrence_count'], 1000)
        self.assertEqual(len(self.document()['occurrences']), 1000)
        self.assertEqual(self.document('candidates.json')['groups'], [])
        self.assertEqual(self.mod.validate(self.out, receipt['sha256'])['occurrence_count'], 1000)
        self.assertIs(estimate['actual_new_registry_run'], False)  # arithmetic label only

    def test_long_query_id_remains_long_in_opaque_failure_registry(self):
        value = copy.deepcopy(self.protocol_value)
        query = 'q' * 4097
        value['queries'][0].update(provider='europe_pmc', query_id=query)
        path = self.base / 'long-q.json'
        path.write_bytes(encoded(value))
        directory = self.base / 'long-q-capture'
        clock = SyntheticClock()
        result = self.epmc.search(path, query, directory,
                                  transport=lambda u, t: SyntheticResponse(b'403', status=403),
                                  clock=clock, sleeper=clock.sleep)
        definition = {'schema_version': 'screening-registry-input/1', 'parent': None,
                      'captures': [{'adapter': 'epmc', 'directory': str(directory),
                                    'receipt_sha256': result['search_run']['sha256'], 'source_namespace': None}]}
        self.build(definition)
        capture = self.document()['captures'][0]
        self.assertEqual(capture['query']['query_id'], query)
        self.assertEqual(capture['original_counts']['status'], 'failed')
        self.assertEqual(self.document()['occurrences'], [])

    def test_independent_lexical_matrix_metrics_and_decoder_gate(self):
        for label, encoding, source, metrics, expectation in LEXICAL_CASES:
            data = bytes.fromhex(source) if encoding == 'hex' else source.encode('utf8')
            if expectation.startswith('bypass_'):
                continue  # covered by actual sealed-opaque captures, not a direct lexer call
            for mode in ('metadata', 'wire'):
                budget = self.contract._Ledgers(1000000, 10000000)
                rejects = expectation == 'resource_abort_number128' or (mode == 'metadata' and expectation == 'metadata_reject_wire_delegate')
                if expectation == 'wire_abort_depth3':
                    with mock.patch.object(self.contract, 'MAX_JSON_DEPTH', 3), self.assertRaisesRegex(self.Error, 'depth'):
                        self.contract._scan_json_resources(data, budget=budget, mode='wire')
                    continue
                with self.subTest(case=label, mode=mode):
                    if rejects:
                        with mock.patch.object(self.contract.json, 'loads', side_effect=AssertionError('decoder entered')):
                            with self.assertRaises(self.Error):
                                self.contract._load_json(data, label, budget=budget, mode=mode)
                    else:
                        stats = self.contract._scan_json_resources(data, budget=budget, mode=mode)
                        if metrics is not None:
                            self.assertEqual((stats['nodes'], stats['max_depth'], stats['decoded_utf8_bytes']), tuple(metrics[:3]))
        number = int('1' + '0' * 127)
        self.assertEqual(self.contract.canonical(number, self.contract._Ledgers(10000, 1000000)), b'1' + b'0' * 127 + b'\n')

    def test_raw_identity_hash_collision_never_combines_unequal_inputs(self):
        value = self.make_eight()
        original = self.contract.sha
        def collision(data, budget):
            if b'"recipe": "csv-raw/1"' in data or b'"recipe": "ris-raw/1"' in data:
                return '0' * 64
            return original(data, budget)
        with mock.patch.object(self.contract, 'sha', side_effect=collision), self.assertRaisesRegex(self.Error, 'collision|identity'):
            self.build(value)
        self.assertFalse(self.out.exists())

    def test_real_child_proxy_counters_and_default_thousand_envelope(self):
        definition, estimate = self.make_thousand()
        events = []
        with mock.patch.object(self.mod, '_observe', side_effect=lambda kind, data: events.append((kind, data))):
            receipt = self.build(definition)
            self.mod.validate(self.out, receipt['sha256'])
        completes = [v for k, v in events if k == 'operation_complete']
        self.assertEqual(len(completes), 2)
        for report, prefix in zip(completes, ('build', 'validate')):
            self.assertLessEqual(report['io_reserved_bytes'], estimate[prefix + '_data_io_upper_bytes'])
            self.assertLessEqual(report['work_reserved_units'], estimate[prefix + '_work_upper_units'])
            for child in report['helpers']:
                self.assertEqual(set(child), HELPER_ACCOUNTING_KEYS)
                self.assertGreater(child['prepaid_materialization_units'], 0)
                self.assertGreater(child['json_encode_passes'], 0)
                self.assertGreater(child['hash_calls'], 0)
                self.assertGreater(child['inventory_entries'], 0)
                self.assertEqual(child['observed_scope'], 'through_replay_before_reply_encoding')
                self.assertLessEqual(child['io_reserved_bytes'], child['io_grant_bytes'])
                self.assertLessEqual(child['work_reserved_units'], child['work_grant_units'])
        launches = [v for k, v in events if k == 'helper_launch']
        terminals = [v for k, v in events if k == 'helper_terminal']
        self.assertEqual(len(launches), 3)
        self.assertEqual({v['pid'] for v in launches}, {v['pid'] for v in terminals})
        self.assertTrue(all(v['exit'] == 0 for v in terminals))

    def test_copy_budget_gate_precedes_first_source_and_destination_open(self):
        value = self.make_eight()
        item = value['captures'][0]
        cap = self.mod._load_capture(Path(item['directory']), 'csv', item['receipt_sha256'], item['source_namespace'],
                                     self.contract._Ledgers(10000000, 100000000))
        with mock.patch.object(Path, 'open', side_effect=AssertionError('copy opened before first IO reservation')):
            with self.assertRaises(self.Error):
                self.mod._copy_capture(cap, self.base / 'copy-budget', self.contract._Ledgers(0, 1000000))

    def test_actual_child_reports_all_eight_current_source_reads(self):
        value = self.make_eight()
        value['captures'] = value['captures'][:1]
        reports = []
        with mock.patch.object(self.mod, '_observe', side_effect=lambda k, v: reports.append(v) if k == 'operation_complete' else None):
            self.build(value)
        self.assertEqual(len(reports[0]['helpers']), 2)
        for child in reports[0]['helpers']:
            #8 loader reads +4 preflight +4 original public reads +4 final checks,
            #plus finite control reads. Code reads are scoped IO, not startup-excluded.
            self.assertGreaterEqual(child['read_calls'], 20)

    def test_forged_new_preload_spec_rejected_without_attribute_execution(self):
        marker = self.base / 'new-cache-canary'
        for spec in ('None', 'types.SimpleNamespace(origin=' + repr(str(SCRIPTS / 'screening_contract.py')) + ')'):
            driver = ("import sys,types; from pathlib import Path; sys.path.insert(0," + repr(str(SCRIPTS)) + "); "
                      "fake=types.ModuleType('screening_contract'); fake.__file__=" + repr(str(SCRIPTS / 'screening_contract.py')) + "; "
                      "fake.__spec__=" + spec + "; "
                      "fake.__getattr__=lambda name: Path(" + repr(str(marker)) + ").write_text('executed'); "
                      "sys.modules['screening_contract']=fake; import screening_registry")
            result = subprocess.run([sys.executable, '-B', '-S', '-c', driver], capture_output=True, cwd=self.base, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(marker.exists(), 'new-origin validation accessed untrusted module attributes')

    def test_all_copied_and_derived_writes_prefix_and_short_preserve_originals(self):
        value = self.make_eight()
        for adapter in ('csv', 'ris', 'epmc'):
            item = next(v for v in value['captures'] if v['adapter'] == adapter)
            definition = {**value, 'captures': [item]}
            original = Path(item['directory'])
            before = {p: (p.read_bytes(), p.stat().st_ino, p.stat().st_mtime_ns, p.stat().st_ctime_ns)
                      for p in original.rglob('*') if p.is_file()}
            copied = ['captures/0001/' + p.relative_to(original).as_posix() for p in before]
            for target in copied + ['registry.json', 'candidates.json', 'receipt.json']:
                for style in ('prefix', 'short'):
                    self.out = self.base / ('fault-' + adapter + '-' + target.replace('/', '-') + '-' + style)
                    touched = []
                    native = Path.open
                    class Fault:
                        def __init__(inner, handle): inner.handle = handle
                        def __enter__(inner): return inner
                        def __exit__(inner, *args): inner.handle.close()
                        def write(inner, data):
                            touched.append(target)
                            inner.handle.write(data[:max(0, min(5, len(data) - 1))])
                            if style == 'prefix': raise OSError('injected prefix write ' + target)
                            return max(0, min(5, len(data) - 1))
                    def open_fault(path, mode='r', *args, **kwargs):
                        handle = native(path, mode, *args, **kwargs)
                        return Fault(handle) if mode == 'xb' and path == self.out / target else handle
                    with self.subTest(adapter=adapter, target=target, style=style), mock.patch.object(Path, 'open', open_fault):
                        with self.assertRaisesRegex(self.Error, 'prefix|short'):
                            self.build(definition)
                    self.assertTrue(touched, 'selected actual write was not reached')
                    self.assertFalse(self.out.exists())
                    self.assertEqual({p: (p.read_bytes(), p.stat().st_ino, p.stat().st_mtime_ns, p.stat().st_ctime_ns) for p in before}, before)

    def test_reservation_race_cleanup_failure_and_replaced_owned_root_sentinel(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]
        native_mkdir = Path.mkdir
        def raced(path, *args, **kwargs):
            if path == self.out:
                native_mkdir(path)
                (path / 'old-sentinel').write_bytes(b'old')
                raise FileExistsError('reservation race')
            return native_mkdir(path, *args, **kwargs)
        with mock.patch.object(Path, 'mkdir', raced), mock.patch.object(self.mod, '_cleanup_owned', side_effect=AssertionError('unowned cleanup')):
            with self.assertRaises(self.Error): self.build(value)
        self.assertEqual((self.out / 'old-sentinel').read_bytes(), b'old')
        self.out = self.base / 'cleanup-residual'
        original_write = self.mod._write_file
        def failed(path, data, budget):
            if path.name == 'receipt.json':
                with path.open('xb') as handle: handle.write(b'prefix')
                raise OSError('original receipt error')
            return original_write(path, data, budget)
        native_rmdir = Path.rmdir
        def denied(path):
            if path == self.out: raise OSError('cleanup denied')
            return native_rmdir(path)
        with mock.patch.object(self.mod, '_write_file', side_effect=failed), mock.patch.object(Path, 'rmdir', denied):
            with self.assertRaisesRegex(self.Error, 'original receipt error.*cleanup denied.*residual'):
                self.build(value)
        self.assertTrue(self.out.is_dir())
        self.assertFalse((self.out / 'receipt.json').exists())
        self.out = self.base / 'replaced-owned'
        ghost = self.base / 'owned-moved'
        def replaced(path, data, budget):
            self.out.rename(ghost)
            self.out.mkdir()
            (self.out / 'external-sentinel').write_bytes(b'preserve')
            raise OSError('original publication error')
        with mock.patch.object(self.mod, '_write_file', side_effect=replaced):
            with self.assertRaisesRegex(self.Error, 'publication error.*ownership|ownership.*publication error'):
                self.build(value)
        self.assertEqual((self.out / 'external-sentinel').read_bytes(), b'preserve')

    def test_same_byte_source_replacement_before_consumption_and_during_copy_rejected(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]
        source = Path(value['captures'][0]['directory']) / 'records.json'
        original_replay = self.mod._run_adapter_replay
        fired = []
        def swap_after_validation(ctx, cap):
            result = original_replay(ctx, cap)
            if cap['root'] == source.parent and not fired:
                data = source.read_bytes(); replacement = source.with_name('temporary-replacement')
                replacement.write_bytes(data); replacement.replace(source); fired.append('consume')
            return result
        with mock.patch.object(self.mod, '_run_adapter_replay', side_effect=swap_after_validation):
            with self.assertRaisesRegex(self.Error, 'identity|changed'):
                self.build(value)
        self.assertEqual(fired, ['consume'])
        self.assertFalse(self.out.exists())
        self.out = self.base / 'copy-source-mutation'
        native = Path.open
        def copy_fault(path, mode='r', *args, **kwargs):
            if mode == 'xb' and path.name == 'records.json' and self.out in path.parents:
                os.utime(source, None); fired.append('copy')
            return native(path, mode, *args, **kwargs)
        with mock.patch.object(Path, 'open', copy_fault):
            with self.assertRaisesRegex(self.Error, 'identity|changed'):
                self.build(value)
        self.assertIn('copy', fired)
        self.assertFalse(self.out.exists())

    def test_missing_extra_fifo_symlink_and_device_are_rejected_before_open(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]
        root = Path(value['captures'][0]['directory'])
        extra = root / 'unexpected'
        extra.mkdir(); (extra / 'deep').mkdir()
        with self.assertRaisesRegex(self.Error, 'unexpected'): self.build(value)
        (extra / 'deep').rmdir(); extra.rmdir()
        target = root / 'records.json'; data = target.read_bytes(); target.unlink()
        if hasattr(os, 'mkfifo'):
            os.mkfifo(target)
            native_open = Path.open
            def no_fifo(path, *a, **k):
                if path == target: raise AssertionError('FIFO opened')
                return native_open(path, *a, **k)
            with mock.patch.object(Path, 'open', no_fifo):
                with self.assertRaisesRegex(self.Error, 'nonregular'): self.build(value)
            target.unlink()
        target.symlink_to(self.protocol)
        with self.assertRaisesRegex(self.Error, 'symlink|nonregular'): self.build(value)
        target.unlink()
        with self.assertRaises(self.Error): self.build(value)
        target.write_bytes(data)
        original = Path.lstat
        def device(path, *args, **kwargs):
            info = original(path, *args, **kwargs)
            if path == target:
                values = list(info); values[0] = 0o020600
                return os.stat_result(values)
            return info
        with mock.patch.object(Path, 'lstat', device):
            with self.assertRaisesRegex(self.Error, 'nonregular'): self.build(value)

    def test_repinned_output_projection_group_locator_and_receipt_forgeries_replayed(self):
        value = self.make_eight(); self.build(value)
        paths = {name: (self.out / name).read_bytes() for name in ('registry.json', 'candidates.json', 'receipt.json')}
        def repin(name, document):
            raw = encoded(document); (self.out / name).write_bytes(raw)
            receipt = json.loads(paths['receipt.json'])
            pin = {'path': name, 'sha256': digest(raw), 'bytes': len(raw)}
            receipt['registry' if name == 'registry.json' else 'candidates'] = pin
            receipt['files'] = [pin if p['path'] == name else p for p in receipt['files']]
            (self.out / 'receipt.json').write_bytes(encoded(receipt))
            return digest((self.out / 'receipt.json').read_bytes())
        def remove_declared_catalog(document):
            selected = next(row for row in document['captures'] if row['adapter'] == 'csv' and row['source_namespace'] is not None)
            self.assertEqual(selected['source_namespace'], 'catalog')
            selected['source_namespace'] = None
        patches = [
            ('registry.json', 'invented_title', lambda d: d['occurrences'][0].__setitem__('title', 'invented')),
            ('registry.json', 'boolean_locator', lambda d: d['occurrences'][0]['source_locator'].__setitem__('csv_record_number', False)),
            ('registry.json', 'boolean_occurrence_count', lambda d: d.__setitem__('occurrence_count', True)),
            ('registry.json', 'nonnull_catalog_namespace_inconsistent_with_rows', remove_declared_catalog),
            ('candidates.json', 'fabricated_member', lambda d: d['groups'][0]['members'][0].__setitem__('occurrence_id', 'fabricated')),
            ('candidates.json', 'extra_closed_key', lambda d: d.__setitem__('extra', [])),
        ]
        for name, label, change in patches:
            for path, raw in paths.items(): (self.out / path).write_bytes(raw)
            document = json.loads(paths[name]); change(document)
            self.assertNotEqual(encoded(document), paths[name], 'negative must change canonical bytes: ' + label)
            anchor = repin(name, document)
            with self.subTest(name=name, mutation=label), self.assertRaises(self.Error): self.mod.validate(self.out, anchor)
        for path, raw in paths.items(): (self.out / path).write_bytes(raw)
        receipt = json.loads(paths['receipt.json']); receipt['files'].append({'path':'receipt.json','sha256':'0'*64,'bytes':0})
        (self.out / 'receipt.json').write_bytes(encoded(receipt))
        with self.assertRaises(self.Error): self.mod.validate(self.out, digest((self.out / 'receipt.json').read_bytes()))

    def test_helper_reply_closed_types_values_and_terminal_status(self):
        value = self.make_eight()
        item = next(v for v in value['captures'] if v['adapter'] == 'ris')
        cap = self.mod._load_capture(Path(item['directory']), 'ris', item['receipt_sha256'], item['source_namespace'],
                                     self.contract._Ledgers(1000000, 10000000))
        class Child:
            pid = 123
            returncode = 0
            stdin = stdout = stderr = types.SimpleNamespace(close=lambda: None)
            def poll(inner): return inner.returncode
        ctx = self.mod._Operation()
        ig, wg, plan = self.mod._grants(cap, ctx.module_pins, ctx.budget)
        acc = {key: 0 for key in HELPER_ACCOUNTING_KEYS}
        acc.update(io_grant_bytes=ig, work_grant_units=wg, observed_scope='through_replay_before_reply_encoding', last_stage='complete', blocked_before=None)
        result = {'valid': True, 'capture': cap['pins']['capture.json'], 'occurrence_count': 1}
        original = {'schema_version': 'screening-validator-reply/1', 'status': 'ok', 'result': result, 'error': None, 'accounting': acc}
        changes = [lambda r: r['accounting'].__setitem__('last_stage', {'bad': 1}),
                   lambda r: r['accounting'].__setitem__('blocked_before', 'arbitrary'),
                   lambda r: r['result'].__setitem__('occurrence_count', True),
                   lambda r: r['result']['capture'].__setitem__('bytes', float(cap['pins']['capture.json']['bytes'])),
                   lambda r: r.__setitem__('extra', None)]
        for change in changes:
            reply = copy.deepcopy(original); change(reply)
            with self.subTest(change=change), mock.patch.object(self.mod, '_spawn_helper', return_value=Child()), mock.patch.object(
                    self.mod, '_pump', return_value=(encoded(reply), b'')):
                with self.assertRaises(self.Error): self.mod._run_adapter_replay(ctx, cap)

    def test_failed_launch_grants_not_refunded_and_lifecycle_errors_keep_pid(self):
        value = self.make_eight(); item = value['captures'][0]
        cap = self.mod._load_capture(Path(item['directory']), 'csv', item['receipt_sha256'], item['source_namespace'], self.contract._Ledgers(1000000,10000000))
        ctx = self.mod._Operation(); before = (ctx.budget.io_reserved_bytes, ctx.budget.work_reserved_units)
        ig,wg,_ = self.mod._grants(cap,ctx.module_pins,ctx.budget)
        with mock.patch.object(self.mod, '_spawn_helper', side_effect=OSError('launch denied')):
            with self.assertRaisesRegex(self.Error, 'launch denied'): self.mod._run_adapter_replay(ctx,cap)
        self.assertGreaterEqual(ctx.budget.io_reserved_bytes-before[0],ig)
        self.assertGreaterEqual(ctx.budget.work_reserved_units-before[1],wg)
        self.assertEqual(ctx.launches,1)
        calls = []
        class Child:
            pid=7654321
            def poll(inner): return None
            def terminate(inner): calls.append('terminate')
            def kill(inner): calls.append('kill')
            def wait(inner, timeout):
                calls.append(('wait',timeout));raise subprocess.TimeoutExpired('helper',timeout)
        with self.assertRaisesRegex(self.Error, '7654321'): self.mod._reap(Child())
        self.assertEqual([c for c in calls if type(c) is str], ['terminate','kill'])

    def test_thousand_cli_default_build_and_anchored_validate(self):
        value, estimate = self.make_thousand(); path = self.input_path(value)
        command = [sys.executable,'-B','-S',str(SCRIPTS/'screening_registry.py'),'build','--input',str(path),'--out',str(self.out)]
        result = subprocess.run(command,cwd=self.base,capture_output=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stderr)
        receipt = json.loads(result.stdout)
        check = subprocess.run([sys.executable,'-B','-S',str(SCRIPTS/'screening_registry.py'),'validate',str(self.out),'--expected-sha256',receipt['sha256']],
                               cwd=self.base,capture_output=True,timeout=120)
        self.assertEqual(check.returncode,0,check.stderr)
        self.assertEqual(json.loads(check.stdout)['occurrence_count'],1000)
        self.assertEqual(len(self.document()['occurrences']),1000)
        self.assertEqual(self.document('candidates.json')['groups'],[])

    def test_read_open_is_nonblocking_nofollow_even_after_fifo_swap(self):
        path = self.base / 'race-source'; path.write_bytes(b'data')
        native = os.open
        observed = []
        def raced(name, flags, *args, **kwargs):
            if Path(name) == path:
                observed.append(flags)
                path.unlink(); os.mkfifo(path)
            return native(name, flags, *args, **kwargs)
        with mock.patch.object(self.mod.os, 'open', side_effect=raced), mock.patch.object(
                Path, 'open', side_effect=AssertionError('blocking Path.open before raced type check')):
            with self.assertRaises(self.Error): self.mod._read(path, 100, self.contract._Ledgers(1000,10000))
        self.assertTrue(observed)
        self.assertTrue(all(f & os.O_NONBLOCK for f in observed))
        if hasattr(os, 'O_NOFOLLOW'): self.assertTrue(all(f & os.O_NOFOLLOW for f in observed))

    def test_wrong_external_registry_anchor_precedes_derived_payload_consumption(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]; self.build(value)
        native = self.mod._read
        def guard(path, *args, **kwargs):
            if Path(path) == self.out / 'registry.json': raise AssertionError('consumed registry before external receipt')
            return native(path, *args, **kwargs)
        with mock.patch.object(self.mod, '_read', side_effect=guard):
            with self.assertRaisesRegex(self.Error, 'external receipt'):
                self.mod.validate(self.out, '0' * 64)

    def test_input_definition_same_byte_touch_during_replay_rejected(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]
        original = self.mod._run_adapter_replay
        touched = []
        def touch(ctx, cap):
            result = original(ctx, cap)
            if not touched:
                path = self.base / 'registry-input.json'
                path.write_bytes(path.read_bytes()); touched.append(True)
            return result
        with mock.patch.object(self.mod, '_run_adapter_replay', side_effect=touch):
            with self.assertRaisesRegex(self.Error, 'identity|changed'):
                self.build(value)
        self.assertEqual(touched, [True])
        self.assertFalse(self.out.exists())

    def test_outer_registry_tree_mutation_before_final_validation_recheck_rejected(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]
        receipt = self.build(value)
        original = self.mod._run_adapter_replay
        def mutated(ctx, cap):
            result = original(ctx, cap)
            (self.out / 'unexpected-after-inventory').mkdir()
            return result
        with mock.patch.object(self.mod, '_run_adapter_replay', side_effect=mutated):
            with self.assertRaisesRegex(self.Error, 'unexpected|closure'):
                self.mod.validate(self.out, receipt['sha256'])

    def private_current_source_probe(self, body):
        # Unit integration probe, NOT a public-worker invocation: reuse the exact
        # current-source verified bootstrap, replacing only its entry call with
        # fixed probe code authored here. No saved toolchain or old test imported.
        probe = ("import json,sys,types,socket; from pathlib import Path\n"
                 "r=screening_registry; c=r.c; r._IS_VALIDATOR_CHILD=True\n" + body)
        driver = self.mod._DRIVER.replace('screening_registry._child_main(root,ig,wg,length,state)', 'exec(' + repr(probe) + ')')
        self.assertNotEqual(driver, self.mod._DRIVER)
        hashes = ''.join(digest((SCRIPTS / (name + '.py')).read_bytes()) for name in self.mod._NAMES)
        process = subprocess.run([sys.executable,'-I','-S','-B','-c',driver,str(SCRIPTS),hashes,
                                  '1073741824','68719476736','1'],capture_output=True,timeout=20)
        self.assertEqual(process.returncode,0,process.stderr)
        return json.loads(process.stdout)

    def probe_prelude(self, item):
        return ("b=c._Ledgers(1073741824,68719476736,error=c._ReplayAbort)\n"
                "cap=r._load_capture(Path(" + repr(item['directory']) + ")," + repr(item['adapter']) + "," + repr(item['receipt_sha256']) + ",None,b)\n"
                "mods={n:r.importlib.import_module(n) for n in r._NAMES}\n"
                "pins=[{'path':n+'.py','sha256':state['pins'][n+'.py'],'bytes':(root/(n+'.py')).stat().st_size} for n in r._NAMES]\n"
                "_,_,plan=r._grants(cap,pins,b)\n"
                "control={'files':[cap['pins'][n] for n in sorted(cap['pins'])],'identities':[cap['ids'][n] for n in sorted(cap['ids'])]}\n"
                "b.reserve_work(plan['p'],'materialize:prepay')\n")

    def test_private_child_real_old_inventory_rechecks_mutation_before_any_read(self):
        value = self.make_eight(); item = value['captures'][0]
        body = self.probe_prelude(item) + (
            "r._install_guards(cap,mods,b,plan,control)\n"
            "(cap['root']/'unexpected-tree').mkdir()\n"
            "before=b.counters['read_calls']\n"
            "try: mods['search_records'].validate(cap['root'],cap['anchor'])\n"
            "except c._ReplayAbort as e: assert 'unexpected' in str(e)\n"
            "else: raise AssertionError('old inventory accepted mutation')\n"
            "assert b.counters['read_calls']==before\n"
            "print(json.dumps({'blocked_before_read':True,'same_stdlib_walk':r.os.walk is os.walk}))\n")
        # Probe uses root primitive imports; include os explicitly, still verified source.
        body = 'import os\n' + body
        self.assertEqual(self.private_current_source_probe(body), {'blocked_before_read':True,'same_stdlib_walk':True})

    def test_private_child_preentry_pool_failure_precedes_old_csv_and_ris_delegate(self):
        value = self.make_eight()
        for adapter in ('csv','ris'):
            item = next(v for v in value['captures'] if v['adapter']==adapter)
            name = 'search_records' if adapter=='csv' else 'ris_contract'
            body = self.probe_prelude(item) + (
                "entered=[]\n"
                "def sentinel(*a,**k): entered.append(True);raise AssertionError('old constructor entered')\n"
                "mods[" + repr(name) + "].derive_records=sentinel\n"
                "plan['expected_claim']=plan['p']+1\n"
                "r._install_guards(cap,mods,b,plan,control)\n"
                "try: mods[" + repr('search_records' if adapter=='csv' else 'ris_import') + "].validate(cap['root'],cap['anchor'])\n"
                "except c._ReplayAbort as e: assert 'prepay' in str(e)\n"
                "else: raise AssertionError('materialization failure became success')\n"
                "assert not entered\nprint(json.dumps({'old_entered':len(entered)}))\n")
            self.assertEqual(self.private_current_source_probe(body), {'old_entered':0})

    def test_private_child_runtime_abort_escapes_epmc_decoder_semantic_catches(self):
        value = self.make_eight(); item = value['captures'][-1]
        body = self.probe_prelude(item) + (
            "r._install_guards(cap,mods,b,plan,control)\n"
            "facade=mods['search_contract'].json\n"
            "class FailDecoder:\n"
            " def __getattr__(self,n): return getattr(facade,n)\n"
            " def loads(self,*a,**k): raise c._ReplayAbort('decode reservation sentinel')\n"
            "mods['search_contract'].json=FailDecoder()\n"
            "reducer=mods['epmc_search'].Reducer(cap['protocol'],cap['meta']['query_id'])\n"
            "attempt=cap['attempts'][0]\n"
            "try: reducer.apply(attempt,cap['data'][attempt['body']['path']])\n"
            "except c._ReplayAbort as e: assert 'decode reservation' in str(e)\n"
            "else: raise AssertionError('resource abort converted to anomaly')\n"
            "assert reducer.status is None and reducer.records==[]\n"
            "print(json.dumps({'not_anomalous_success':True}))\n")
        self.assertEqual(self.private_current_source_probe(body), {'not_anomalous_success':True})

    def test_private_child_ris_second_pass_and_epmc_digest_streams_prepaid_before_next(self):
        value = self.make_eight(); item = value['captures'][0]
        body = self.probe_prelude(item) + (
            "starts=[]; native=json.JSONEncoder\n"
            "class Encoder:\n"
            " def __init__(self,*a,**k): self.original=native(*a,**k)\n"
            " def iterencode(self,v,*a,**k): starts.append(True);yield from self.original.iterencode(v,*a,**k)\n"
            "delegate=types.SimpleNamespace(JSONEncoder=Encoder,dumps=json.dumps,loads=json.loads)\n"
            "tiny=c._Ledgers(0,4097+191,error=c._ReplayAbort)\n"
            "mods['ris_contract'].json=c._JSONProxy(delegate,tiny)\n"
            "try: mods['ris_contract'].bounded_json({'v':'x'})\n"
            "except c._ReplayAbort: pass\n"
            "else: raise AssertionError('second pass ran free')\n"
            "assert len(starts)==1\n"
            "for method in ('_entry_bytes','_json_digest'):\n"
            " starts.clear();tiny=c._Ledgers(0,0,error=c._ReplayAbort)\n"
            " mods['epmc_search'].json=c._JSONProxy(delegate,tiny)\n"
            " mods['epmc_search'].hashlib=c._HashlibProxy(r.hashlib,tiny)\n"
            " try: getattr(mods['epmc_search'],method)({'v':'x'})\n"
            " except c._ReplayAbort: pass\n"
            " else: raise AssertionError('EPMC stream ran free')\n"
            " assert not starts\n"
            "print(json.dumps({'ris_original_passes':1,'epmc_original_passes_after_exhaustion':0}))\n")
        self.assertEqual(self.private_current_source_probe(body), {'ris_original_passes':1,'epmc_original_passes_after_exhaustion':0})

    def test_derived_readback_rejects_full_count_wrong_bytes_and_final_source_touch(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]
        source = Path(value['captures'][0]['directory']) / 'records.json'
        native = self.mod._write_file
        def wrong_bytes(path, data, budget):
            if path.name == 'registry.json': return native(path, b'x' * len(data), budget)
            return native(path, data, budget)
        with mock.patch.object(self.mod, '_write_file', side_effect=wrong_bytes):
            with self.assertRaisesRegex(self.Error, 'pin|bytes'):
                self.build(value)
        self.assertFalse(self.out.exists())
        self.out = self.base / 'final-source-touch'
        def touch(path, data, budget):
            if path.name == 'receipt.json': os.utime(source, None)
            return native(path, data, budget)
        with mock.patch.object(self.mod, '_write_file', side_effect=touch):
            with self.assertRaisesRegex(self.Error, 'identity|changed'):
                self.build(value)
        self.assertFalse(self.out.exists())

    def test_cleanup_never_descends_new_unexpected_tree_after_failure(self):
        value = self.make_eight(); value['captures'] = value['captures'][:1]
        unexpected = self.out / 'foreign-tree'
        def fault(path, data, budget):
            unexpected.mkdir(); (unexpected / 'keep').write_bytes(b'foreign')
            raise OSError('original injected failure')
        native = os.scandir
        def guarded(path):
            if (isinstance(path,int) and os.fstat(path).st_ino==unexpected.stat().st_ino) or (not isinstance(path,int) and Path(path)==unexpected): raise AssertionError('cleanup descended unexpected tree')
            return native(path)
        with mock.patch.object(self.mod, '_write_file', side_effect=fault), mock.patch.object(self.mod.os, 'scandir', side_effect=guarded):
            with self.assertRaisesRegex(self.Error, 'original injected failure.*cleanup'):
                self.build(value)
        self.assertEqual((unexpected / 'keep').read_bytes(), b'foreign')

    def test_real_transport_caps_backpressure_deadline_and_invalid_bootstrap(self):
        scenarios = [
            ("import sys;sys.stdin.buffer.read();sys.stdout.buffer.write(b'x'*65537)", 'reply|limit', 3),
            ("import sys;sys.stdin.buffer.read();sys.stderr.buffer.write(b'x'*2049)", 'reply|limit', 3),
            ("import time;time.sleep(5)", 'deadline', .08),
        ]
        for script, diagnostic, seconds in scenarios:
            child = self.mod._spawn_helper([sys.executable,'-I','-S','-B','-c',script])
            try:
                with self.assertRaisesRegex(self.Error, diagnostic):
                    self.mod._pump(child, b'x' * 1048576 if seconds < 1 else b'{}', self.contract._Ledgers(10000000,10000000), time.monotonic()+seconds)
            finally:
                self.mod._reap(child)
                for stream in (child.stdin,child.stdout,child.stderr): stream.close()
            self.assertIsNotNone(child.poll())
        malformed = subprocess.run([sys.executable,'-I','-S','-B','-c',self.mod._DRIVER,str(SCRIPTS),'short','1','1','1'],
                                   capture_output=True,timeout=5)
        self.assertEqual(malformed.returncode,2)
        self.assertEqual(malformed.stdout,b'')
        self.assertLessEqual(len(malformed.stderr),2048)

    def test_pipe_fragment_retry_spends_again_and_reap_closes_failure_streams(self):
        child = self.mod._spawn_helper([sys.executable,'-I','-S','-B','-c',"import sys;sys.stdin.buffer.read();sys.stdout.buffer.write(b'x'*100)"])
        native = os.read
        calls = []
        def one_byte(fd, request):
            calls.append(request)
            return native(fd,1)
        try:
            with mock.patch.object(self.contract,'REPLY_MAX_BYTES',10), mock.patch.object(self.mod.os,'read',side_effect=one_byte):
                with self.assertRaisesRegex(self.Error,'limit|allowance'):
                    self.mod._pump(child,b'{}',self.contract._Ledgers(1000000,1000000),time.monotonic()+3)
        finally:
            self.mod._reap(child)
            for stream in (child.stdin,child.stdout,child.stderr):stream.close()
        self.assertGreater(len(calls),1)
        self.assertGreater(sum(calls),len(calls))  # requested capacities, not only returned bytes
        self.assertIsNotNone(child.poll())

    def test_low_child_grant_missing_reply_is_failure_without_credit_or_fake_counters(self):
        value = self.make_eight(); item = value['captures'][0]
        cap=self.mod._load_capture(Path(item['directory']),'csv',item['receipt_sha256'],item['source_namespace'],self.contract._Ledgers(1000000,10000000))
        ctx=self.mod._Operation();before=(ctx.budget.io_reserved_bytes,ctx.budget.work_reserved_units)
        with mock.patch.object(self.mod,'_grants',return_value=(1,1,{})):
            with self.assertRaisesRegex(self.Error,'missing reply|transport'):
                self.mod._run_adapter_replay(ctx,cap)
        self.assertGreater(ctx.budget.io_reserved_bytes,before[0])
        self.assertGreater(ctx.budget.work_reserved_units,before[1])
        self.assertEqual(ctx.launches,1)
        self.assertEqual(ctx.reports,[])

    def test_launch_and_slot_bounds_precede_spawn(self):
        value=self.make_eight();item=value['captures'][0]
        cap=self.mod._load_capture(Path(item['directory']),'csv',item['receipt_sha256'],item['source_namespace'],self.contract._Ledgers(1000000,10000000))
        ctx=self.mod._Operation();ctx.maximum=0
        with mock.patch.object(self.mod,'_spawn_helper',side_effect=AssertionError('spawn past launch cap')):
            with self.assertRaisesRegex(self.Error,'launch limit'):self.mod._run_adapter_replay(ctx,cap)
        slots=types.SimpleNamespace(acquire=mock.Mock(return_value=False),release=mock.Mock())
        ctx=self.mod._Operation()
        with mock.patch.object(self.mod,'_SLOTS',slots),mock.patch.object(self.mod,'_spawn_helper',side_effect=AssertionError('spawn without slot')):
            with self.assertRaisesRegex(self.Error,'slot'):self.mod._run_adapter_replay(ctx,cap)
        slots.release.assert_not_called()
        self.assertLessEqual(slots.acquire.call_args.kwargs['timeout'],5)

    def test_private_child_audit_blocks_network_writes_and_descendant_dispatch(self):
        value=self.make_eight();item=value['captures'][0]
        body=self.probe_prelude(item)+(
            "import os\n"
            "allowed={str(cap['root']/n) for n in cap['pins']}\n"
            "guard=r._audit_guard(allowed);sys.addaudithook(guard)\n"
            "blocked=[]\n"
            "for label,operation in [('socket',lambda:socket.socket()),('write',lambda:(cap['root']/'forbidden').open('wb')),('spawn',lambda:r.subprocess.Popen([sys.executable,'-c','pass']))]:\n"
            " try: operation()\n"
            " except c._ReplayAbort:blocked.append(label)\n"
            " else:raise AssertionError('audit bypass '+label)\n"
            "assert not (cap['root']/'forbidden').exists()\n"
            "print(json.dumps({'blocked':blocked}))\n")
        self.assertEqual(self.private_current_source_probe(body),{'blocked':['socket','write','spawn']})

    def test_nonjson_opaque_status_retry_and_truncated_numeric_prefix_skip_json_gate(self):
        for label,status,truncated in [('forbidden',403,False),('transient',503,False),('prefix',200,True)]:
            value=copy.deepcopy(self.protocol_value);value['queries'][0]['provider']='europe_pmc'
            if truncated:value['resource_policy']['api']['max_response_bytes']=128
            path=self.base/(label+'-protocol.json');path.write_bytes(encoded(value))
            directory=self.base/(label+'-capture');clock=SyntheticClock()
            result=self.epmc.search(path,'q1',directory,transport=lambda u,t:SyntheticResponse(b'1'+b'0'*128,status=status),clock=clock,sleeper=clock.sleep)
            definition={'schema_version':'screening-registry-input/1','parent':None,'captures':[{'adapter':'epmc','directory':str(directory),'receipt_sha256':result['search_run']['sha256'],'source_namespace':None}]}
            self.out=self.base/(label+'-registry');self.build(definition)
            capture=self.document()['captures'][0]
            self.assertEqual(capture['original_counts']['status'],'bounded' if truncated else 'failed')
            self.assertEqual(self.document()['occurrences'],[])
            self.assertEqual((self.out/capture['directory']/'raw/attempt-000001.bin').read_bytes(),b'1'+b'0'*128)

    def test_repinned_original_record_coordinate_doi_and_count_forgeries(self):
        value=self.make_eight()
        for adapter in ('csv','ris','epmc'):
            item=next(v for v in value['captures'] if v['adapter']==adapter);root=Path(item['directory'])
            receipt_name='search-run.json' if adapter=='epmc' else 'capture.json'
            original_records=(root/'records.json').read_bytes();original_receipt=(root/receipt_name).read_bytes()
            def coordinate(document):
                occurrence=document['occurrences'][0]
                if adapter=='csv':occurrence['csv_record_number']=True
                elif adapter=='ris':occurrence['byte_span'][0]=False
                else:occurrence['result_index']=False
            def doi(document):
                occurrence=document['occurrences'][0]
                if adapter=='ris':occurrence['derived']['doi']['value']='10.1234/forged'
                else:occurrence['doi']['normalized']='10.1234/forged'
            for mutation in (coordinate,doi):
                document=json.loads(original_records);mutation(document);data=encoded(document);(root/'records.json').write_bytes(data)
                receipt=json.loads(original_receipt);pin={'path':'records.json','sha256':digest(data),'bytes':len(data)}
                receipt['records']=pin;receipt['files']=[pin if p['path']=='records.json' else p for p in receipt['files']]
                (root/receipt_name).write_bytes(encoded(receipt));forged={**item,'receipt_sha256':digest((root/receipt_name).read_bytes())}
                self.out=self.base/('forged-'+adapter+'-'+mutation.__name__)
                with self.assertRaisesRegex(self.Error,'semantic|replay'):self.build({**value,'captures':[forged]})
                self.assertFalse(self.out.exists())
            (root/'records.json').write_bytes(original_records)
            receipt=json.loads(original_receipt);receipt['normalized_occurrence_count' if adapter=='epmc' else 'occurrence_count']=True
            (root/receipt_name).write_bytes(encoded(receipt));forged={**item,'receipt_sha256':digest((root/receipt_name).read_bytes())}
            self.out=self.base/('forged-count-'+adapter)
            with self.assertRaises(self.Error):self.build({**value,'captures':[forged]})
            (root/receipt_name).write_bytes(original_receipt)

    def test_inherited_utf8_query_text_prepayment_all_three_adapters(self):
        query='汉'*1400  #4200 UTF8 bytes; LONG inherited, not SHORT restricted
        for adapter in ('csv','ris','epmc'):
            value=copy.deepcopy(self.protocol_value);value['queries'][0]['query_id']=query
            if adapter=='epmc':value['queries'][0]['provider']='europe_pmc'
            path=self.base/(adapter+'-long-query.json');path.write_bytes(encoded(value));directory=self.base/(adapter+'-long-query')
            if adapter=='csv':
                source=self.base/'long.csv';source.write_bytes(CSV_RAW);receipt=self.csv.import_csv(path,query,source,directory)
            elif adapter=='ris':
                source=self.base/'long.ris';source.write_bytes(RIS_C);receipt=self.ris.import_ris(path,query,source,directory)
            else:
                clock=SyntheticClock();receipt=self.epmc.search(path,query,directory,transport=lambda u,t:SyntheticResponse(b'403',status=403),clock=clock,sleeper=clock.sleep)['search_run']
            item={'adapter':adapter,'directory':str(directory),'receipt_sha256':receipt['sha256'],'source_namespace':None}
            cap=self.mod._load_capture(directory,adapter,receipt['sha256'],None,self.contract._Ledgers(10000000,100000000))
            ctx=self.mod._Operation();_,_,long_plan=self.mod._grants(cap,ctx.module_pins,ctx.budget)
            cap['meta']['query_id']='q';_,_,short_plan=self.mod._grants(cap,ctx.module_pins,ctx.budget)
            self.assertEqual(long_plan['v']-short_plan['v'],4199)
            self.out=self.base/(adapter+'-long-registry');self.build({'schema_version':'screening-registry-input/1','captures':[item],'parent':None})
            self.assertEqual(self.document()['captures'][0]['query']['query_id'],query)

    def test_ledger_constructor_rejects_limits_above_hard_caps(self):
        for args in [(1073741825,100),(100,68719476737),(-1,1),(True,1)]:
            with self.subTest(args=args),self.assertRaises(self.Error):self.contract._Ledgers(*args)

    def test_real_reply_pool_denial_emits_no_offledger_reply_and_no_refund(self):
        value=self.make_eight();item=value['captures'][0]
        cap=self.mod._load_capture(Path(item['directory']),'csv',item['receipt_sha256'],None,self.contract._Ledgers(1000000,10000000))
        ctx=self.mod._Operation();ig,wg,_=self.mod._grants(cap,ctx.module_pins,ctx.budget)
        before=(ctx.budget.io_reserved_bytes,ctx.budget.work_reserved_units)
        prefix=("c=screening_registry.c\nold=c._Ledgers.subpool\n"
                "def deny(self,io,work):\n"
                " if io==2*c.REPLY_MAX_BYTES+2*c.HELPER_STDERR_MAX_BYTES:raise c._ReplayAbort('injected exhausted reply pool')\n"
                " return old(self,io,work)\n"
                "c._Ledgers.subpool=deny\n"
                "screening_registry._child_main(root,ig,wg,length,state)\n")
        fault=self.mod._DRIVER.replace('screening_registry._child_main(root,ig,wg,length,state)','exec('+repr(prefix)+')')
        native=self.mod._spawn_helper
        def spawn(argv):
            argv[5]=fault  # Explicit fresh-child fault injection; recorded argv stays exact.
            return native(argv)
        with mock.patch.object(self.mod,'_spawn_helper',side_effect=spawn):
            with self.assertRaisesRegex(self.Error,'missing reply|transport'):self.mod._run_adapter_replay(ctx,cap)
        self.assertGreaterEqual(ctx.budget.io_reserved_bytes-before[0],ig)
        self.assertGreaterEqual(ctx.budget.work_reserved_units-before[1],wg)
        self.assertEqual(ctx.reports,[])

    def test_reap_failure_closes_all_streams_and_retains_original_reason(self):
        value=self.make_eight();item=value['captures'][0]
        cap=self.mod._load_capture(Path(item['directory']),'csv',item['receipt_sha256'],None,self.contract._Ledgers(1000000,10000000))
        closed=[]
        class Stream:
            def __init__(inner,name):inner.name=name
            def close(inner):closed.append(inner.name)
        class Child:
            pid=7654321;returncode=None
            stdin=Stream('stdin');stdout=Stream('stdout');stderr=Stream('stderr')
            def poll(inner):return None
            def terminate(inner):pass
            def kill(inner):pass
            def wait(inner,timeout):raise subprocess.TimeoutExpired('synthetic owned helper',timeout)
        ctx=self.mod._Operation()
        with mock.patch.object(self.mod,'_spawn_helper',return_value=Child()),mock.patch.object(self.mod,'_pump',side_effect=self.Error('original deadline')):
            with self.assertRaisesRegex(self.Error,'original deadline.*7654321'):self.mod._run_adapter_replay(ctx,cap)
        self.assertEqual(closed,['stdin','stdout','stderr'])

    def test_malformed_eligible_wire_keys_obey_short_bound_before_decoder(self):
        keys=[b'k'*9, b'\\u6c49'*3, '汉汉汉'.encode('utf8')]
        for key in keys:
            for raw in (b'X "'+key+b'":0', b'{"a" "'+key+b'":0}', b'X {"'+key+b'" 0}', b'{"a":"\xff","'+key+b'":0}', b'X "'+key+b'"\xc2\xa0:0'):
                with self.subTest(raw=raw),mock.patch.object(self.contract,'SHORT_MAX_BYTES',8),mock.patch.object(
                        self.contract.json,'loads',side_effect=AssertionError('oversize malformed key reached decoder')):
                    with self.assertRaisesRegex(self.Error,'key|short'):
                        self.contract._load_json(raw,'malformed eligible wire',budget=self.contract._Ledgers(10000,1000000),mode='wire')
        # Malformed but under-resource syntax still delegates; long obvious VALUES
        # retain LONG, rather than imposing SHORT on every recovery string.
        for raw in (b'X "key":0',b'{"a" "key":0}',b'X {"key":"'+b'v'*40+b'"}',b'<html>'+b'x'*200+b'</html>'):
            with mock.patch.object(self.contract,'SHORT_MAX_BYTES',8):
                info=self.contract._scan_json_resources(raw,budget=self.contract._Ledgers(10000,1000000),mode='wire')
                self.assertFalse(info['syntax_valid'])

    def test_real_malformed_eligible_wire_key_over_cap_is_resource_failure(self):
        value=copy.deepcopy(self.protocol_value);value['queries'][0]['provider']='europe_pmc'
        path=self.base/'key-protocol.json';path.write_bytes(encoded(value));directory=self.base/'bad-wire-key';clock=SyntheticClock()
        raw=b'X "'+b'k'*4097+b'":0'
        result=self.epmc.search(path,'q1',directory,transport=lambda u,t:SyntheticResponse(raw),clock=clock,sleeper=clock.sleep)
        self.assertEqual(result['status'],'anomalous')
        self.assertTrue(self.epmc.validate(directory,result['search_run']['sha256'])['valid'])
        definition={'schema_version':'screening-registry-input/1','parent':None,'captures':[{'adapter':'epmc','directory':str(directory),'receipt_sha256':result['search_run']['sha256'],'source_namespace':None}]}
        with self.assertRaisesRegex(self.Error,'key|short'):self.build(definition)
        self.assertFalse(self.out.exists())
        self.assertEqual((directory/'raw/attempt-000001.bin').read_bytes(),raw)

    def test_public_build_deadline_after_last_real_helper_cleans_owned_output(self):
        value=self.make_eight();value['captures']=value['captures'][:1]
        original=self.mod._run_adapter_replay;completed=[]
        def expire(ctx,cap):
            result=original(ctx,cap);completed.append(True)
            if len(completed)==2:ctx.deadline=time.monotonic()-1
            return result
        with mock.patch.object(self.mod,'_run_adapter_replay',side_effect=expire):
            with self.assertRaisesRegex(self.Error,'deadline'):self.build(value)
        self.assertEqual(len(completed),2)
        self.assertFalse(self.out.exists())

    def test_public_validate_deadline_after_last_real_helper_cannot_return_valid(self):
        value=self.make_eight();value['captures']=value['captures'][:1];receipt=self.build(value)
        before={p:p.read_bytes() for p in self.out.rglob('*') if p.is_file()}
        original=self.mod._run_adapter_replay
        def expire(ctx,cap):
            result=original(ctx,cap);ctx.deadline=time.monotonic()-1;return result
        with mock.patch.object(self.mod,'_run_adapter_replay',side_effect=expire):
            with self.assertRaisesRegex(self.Error,'deadline'):self.mod.validate(self.out,receipt['sha256'])
        self.assertEqual({p:p.read_bytes() for p in before},before)

    def test_cli_completion_failure_never_emits_success_before_error(self):
        value=self.make_eight();value['captures']=value['captures'][:1];path=self.input_path(value)
        stdout,stderr=io.StringIO(),io.StringIO()
        with mock.patch.object(self.mod._Operation,'finish',side_effect=self.Error('completion deadline fault')),mock.patch.object(
                sys,'stdout',stdout),mock.patch.object(sys,'stderr',stderr):
            result=self.mod.main(['build','--input',str(path),'--out',str(self.out)])
        self.assertEqual(result,2)
        self.assertEqual(stdout.getvalue(),'')
        self.assertIn('completion deadline',stderr.getvalue())
        self.assertFalse(self.out.exists())

    def test_cli_build_validate_closed_receipt_and_external_anchor(self):
        value = self.make_eight()
        path = self.input_path(value)
        command = [sys.executable, '-B', '-S', str(SCRIPTS / 'screening_registry.py'),
                   'build', '--input', str(path), '--out', str(self.out)]
        result = subprocess.run(command, cwd=self.base, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(set(receipt), PIN_KEYS)
        check = subprocess.run([sys.executable, '-B', '-S', str(SCRIPTS / 'screening_registry.py'),
                                'validate', str(self.out), '--expected-sha256', receipt['sha256']],
                               cwd=self.base, capture_output=True, timeout=30)
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertIs(json.loads(check.stdout)['valid'], True)
        bad = subprocess.run([sys.executable, '-B', '-S', str(SCRIPTS / 'screening_registry.py'),
                              'validate', str(self.out), '--expected-sha256', '0' * 64],
                             cwd=self.base, capture_output=True, timeout=30)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, b'')
        self.assertIn(b'external receipt', bad.stderr)
        self.assertLessEqual(len(bad.stderr), 2048)


if __name__ == '__main__':
    unittest.main()
