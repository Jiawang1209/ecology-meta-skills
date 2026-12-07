#!/usr/bin/env python3
"""Bounded Europe PMC core search and data-only offline search-run/1 replay.

Injected transport(url, timeout) returns status, headers, read(size), close().
A clock is a monotonic callable, optionally supplying utcnow(); sleeper takes seconds.
These injections are explicitly labelled test evidence, never live benchmarks.
"""
import argparse
import datetime
import email.utils
import http.client
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from search_contract import (ContractError, RECORDS_MAX_BYTES, exact_keys, fail, integer, json_bytes,
                             load_json, make_pin, sha256, utc, validate_pin)
from search_records import (load_protocol, normalize_doi, read_bounded,
                            reserve_output, safe_path)

ENDPOINT = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
ADAPTER = 'europe-pmc-core/1'
OPTIONS = {'format': 'json', 'resultType': 'core', 'synonym': False}
TRANSIENT_HTTP = {429, 500, 502, 503, 504}
ATTEMPT_METADATA_MAX_BYTES = 32 * 1024 * 1024
SEARCH_RUN_MAX_BYTES = 4 * 1024 * 1024
INCOMPLETE_MAX_BYTES = 16 * 1024
HEADER_VALUE_MAX_CHARS = 4096
# Eight headers, worst-case six-byte JSON escaping, plus keys/indentation.
HEADER_RESERVATION_BYTES = 256 * 1024
ATTEMPT_OVERHEAD_BYTES = 8192
ATTEMPT_KEYS = {'sequence', 'page', 'page_attempt', 'parameters', 'wire_parameters',
                'started_at', 'ended_at', 'start_elapsed', 'end_elapsed', 'timeout_seconds',
                'http_status', 'headers', 'body', 'body_complete', 'truncated',
                'read_deadline', 'transport_error', 'error_class', 'processed_elapsed'}
SUMMARY_KEYS = {'status', 'termination_reason', 'diagnostics', 'attempt_count', 'successful_pages',
                'observed_bytes', 'reported_hit_counts', 'source_record_count',
                'normalized_occurrence_count', 'unique_provider_count', 'unconsumed', 'terminal_seen'}
RUN_KEYS = SUMMARY_KEYS | {'schema_version', 'query_id', 'adapter', 'endpoint', 'fixed_options',
                           'transport_mode', 'timing_mode', 'started_at', 'ended_at', 'elapsed_seconds',
                           'protocol', 'attempts', 'records', 'files', 'human_reviewed',
                           'analysis_ready', 'coverage_assessment', 'limitations'}
LIMITATIONS = ['Transport exhaustion does not establish scientific search sufficiency.',
               'Index contents and coverage can change; eligibility and declared date limits require human review.',
               'Tool-recorded network origin and timing are not independently authenticated.',
               'Self-pins are editable; an external receipt anchors package identity only.']


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urllib_transport(url, timeout):
    try:
        return urllib.request.build_opener(NoRedirect()).open(url, timeout=timeout)
    except urllib.error.HTTPError as response:
        return response


def _number(value, label):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        fail(label + ' must be finite and nonnegative')


def _headers(headers, truncated=None):
    allowed = {'content-type', 'retry-after', 'ratelimit-limit', 'ratelimit-remaining',
               'ratelimit-reset', 'x-ratelimit-limit', 'x-ratelimit-remaining', 'x-ratelimit-reset'}
    result = {}
    for key, value in headers.items():
        name = str(key).lower()
        if name in allowed:
            value = str(value)
            oversized = len(value) > HEADER_VALUE_MAX_CHARS
            value = value[:HEADER_VALUE_MAX_CHARS]
            if name in result: value = result[name] + ', ' + value
            if (oversized or len(value) > HEADER_VALUE_MAX_CHARS) and truncated is not None:
                truncated.append(True)
            result[name] = value[:HEADER_VALUE_MAX_CHARS]
    return result


def _json_chunks(value):
    encoder = json.JSONEncoder(ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
    for chunk in encoder.iterencode(value):
        yield chunk.encode('utf-8')
    yield b'\n'


class OutputLimitError(ContractError):
    def __init__(self, path, maximum, written):
        self.output_limit = {'path': Path(path).name, 'limit_bytes': maximum,
                             'written_bytes': written, 'body_scope': 'prefix'}
        super().__init__('%s serialization exceeds %d byte limit; output is incomplete' %
                         (Path(path).name, maximum))


def write_json_bounded(path, value, maximum):
    """Write canonical JSON incrementally; retain at most maximum prefix bytes."""
    integer(maximum, 'JSON output byte limit')
    written = 0
    with Path(path).open('wb') as handle:
        for chunk in _json_chunks(value):
            remaining = maximum - written
            if len(chunk) > remaining:
                handle.write(chunk[:remaining])
                raise OutputLimitError(path, maximum, written + remaining)
            handle.write(chunk)
            written += len(chunk)
    return written


def _json_digest(value):
    digest = hashlib.sha256()
    for chunk in _json_chunks(value): digest.update(chunk)
    return digest.hexdigest()


def _entry_bytes(value):
    # Exact increment in canonical JSON-array bytes, including indentation/comma.
    return sum(len(chunk) for chunk in _json_chunks([value])) - 3


def _wire(parameters):
    return {key: ('false' if value is False else str(value)) for key, value in parameters.items()}


def _query(protocol, query_id):
    from search_contract import selected_query
    query = selected_query(protocol, query_id)
    if query['provider'] != 'europe_pmc':
        fail('selected query provider must be europe_pmc')
    return query


class Reducer:
    """One deterministic reducer shared by execution and current-code offline replay."""
    def __init__(self, protocol, query_id):
        self.policy = protocol['resource_policy']['api']
        self.query_id = query_id
        self.query = _query(protocol, query_id)['strategy']
        self.cursor = '*'
        self.cursors = {'*'}
        self.page = 1
        self.page_attempt = 0
        self.last_start = None
        self.last_end = 0
        self.retry_at = 0
        self.retrying = False
        self.records = []
        self.identities = set()
        self.status = None
        self.reason = None
        self.diagnostics = []
        self.attempt_count = 0
        self.pages = 0
        self.bytes = 0
        self.hits = []
        self.source_count = 0
        self.unconsumed = []
        self.terminal_seen = False
        self.metadata_bytes = len(json_bytes([]))

    def diagnostic(self, code):
        if code not in self.diagnostics:
            self.diagnostics.append(code)

    def stop(self, status, reason):
        self.status, self.reason = status, reason
        self.diagnostic(reason)

    def action(self, elapsed):
        _number(elapsed, 'elapsed')
        if elapsed < self.last_end:
            fail('elapsed time goes backwards')
        if self.status:
            if elapsed >= self.policy['total_deadline_seconds']:
                self.diagnostic('deadline')
                if self.status == 'exhausted': self.stop('bounded', 'deadline')
            return 'terminal', None
        p = self.policy
        # Resource exhaustion has priority before even the first request or a retry.
        for exhausted, reason in [(elapsed >= p['total_deadline_seconds'], 'deadline'),
                                  (self.bytes >= p['total_byte_budget'], 'total_bytes'),
                                  (self.page > p['max_pages'], 'max_pages'),
                                  (len(self.records) >= p['max_records'], 'max_records')]:
            if exhausted:
                self.stop('bounded', reason)
                return 'terminal', None
        earliest = self.retry_at
        if self.last_start is not None:
            earliest = max(earliest, self.last_start + p['min_interval_seconds'])
        if earliest >= p['total_deadline_seconds']:
            self.stop('bounded', 'retry_deferred' if self.retrying else 'interval_deferred')
            return 'terminal', None
        if self.retrying and self.page_attempt >= p['max_attempts']:
            self.stop('failed', 'attempts_exhausted')
            return 'terminal', None
        if elapsed < earliest:
            return 'wait', earliest - elapsed
        params = dict(OPTIONS, query=self.query, cursorMark=self.cursor,
                      pageSize=min(p['page_size'], p['max_records'] - len(self.records)))
        reservation = _entry_bytes({'parameters': params, 'wire_parameters': _wire(params)})
        reservation += HEADER_RESERVATION_BYTES + ATTEMPT_OVERHEAD_BYTES
        if self.metadata_bytes + reservation > ATTEMPT_METADATA_MAX_BYTES:
            self.stop('bounded', 'attempt_metadata_budget')
            return 'terminal', None
        return 'request', params

    def apply(self, attempt, raw):
        optional = {'headers_truncated'} if type(attempt) is dict and 'headers_truncated' in attempt else set()
        exact_keys(attempt, ATTEMPT_KEYS | optional, 'attempt')
        header_prefix = bool(optional)
        if header_prefix and attempt['headers_truncated'] is not True:
            fail('headers_truncated, when present, must be true')
        for key in ('start_elapsed', 'end_elapsed', 'timeout_seconds'):
            _number(attempt[key], 'attempt.' + key)
        start, end = attempt['start_elapsed'], attempt['end_elapsed']
        action, parameters = self.action(start)
        if action != 'request':
            fail('attempt violates request order, budget or required wait')
        if end < start:
            fail('attempt ends before it starts')
        if type(attempt['sequence']) is not int or attempt['sequence'] != self.attempt_count + 1:
            fail('attempt sequence differs from replay')
        if type(attempt['page']) is not int or attempt['page'] != self.page:
            fail('attempt page differs from replay')
        if type(attempt['page_attempt']) is not int or attempt['page_attempt'] != self.page_attempt + 1:
            fail('page attempt differs from replay')
        if json_bytes(attempt['parameters']) != json_bytes(parameters):
            fail('attempt parameters differ from protocol/cursor replay')
        if attempt['wire_parameters'] != _wire(parameters):
            fail('wire parameters differ from logical parameters')
        expected_timeout = min(self.policy['request_timeout_seconds'], self.policy['total_deadline_seconds'] - start)
        if attempt['timeout_seconds'] != expected_timeout:
            fail('request timeout differs from remaining deadline')
        utc(attempt['started_at'], 'attempt.started_at'); utc(attempt['ended_at'], 'attempt.ended_at')
        if attempt['ended_at'] < attempt['started_at']:
            fail('attempt UTC timestamps go backwards')
        if type(attempt['headers']) is not dict or _headers(attempt['headers']) != attempt['headers']:
            fail('attempt headers must use the allowlist and lowercase keys')
        if any(type(v) is not str for v in attempt['headers'].values()):
            fail('header values must be text')
        if header_prefix and not any(len(value) == HEADER_VALUE_MAX_CHARS for value in attempt['headers'].values()):
            fail('header prefix marker lacks a captured boundary')
        for name in ('body_complete', 'truncated', 'read_deadline'):
            if type(attempt[name]) is not bool:
                fail('attempt.' + name + ' must be bool')
        status = attempt['http_status']
        if status is not None:
            integer(status, 'http_status', 100, 599)
        if attempt['transport_error'] not in (None, 'transient', 'permanent'):
            fail('unsupported transport error category')
        if attempt['error_class'] is not None and (type(attempt['error_class']) is not str or not attempt['error_class'] or len(attempt['error_class']) > 128):
            fail('error_class must be null or nonempty text')
        if (attempt['transport_error'] is None) != (attempt['error_class'] is None):
            fail('transport error and error_class must agree')
        if status is None and attempt['transport_error'] is None:
            fail('attempt must have HTTP status or transport error')
        limit = min(self.policy['max_response_bytes'], self.policy['total_byte_budget'] - self.bytes)
        if len(raw) > limit + 1 or attempt['truncated'] != (len(raw) > limit):
            fail('body prefix length/truncation contradicts byte budgets')
        if attempt['body_complete'] and (attempt['truncated'] or attempt['read_deadline'] or attempt['transport_error']):
            fail('incomplete response cannot be marked body_complete')
        if not attempt['body_complete'] and not (attempt['truncated'] or attempt['read_deadline'] or attempt['transport_error']):
            fail('incomplete body lacks diagnostic')
        if attempt['read_deadline'] and end < self.policy['total_deadline_seconds']:
            fail('read deadline flag contradicts elapsed time')
        name = 'raw/attempt-%06d.bin' % (self.attempt_count + 1)
        if json_bytes(attempt['body']) != json_bytes(make_pin(name, raw)):
            fail('attempt raw body pin mismatch')
        self.attempt_count += 1; self.page_attempt += 1
        self.last_start, self.last_end = start, end
        self.bytes += len(raw)
        for flag in ('truncated', 'read_deadline'):
            if attempt[flag]: self.diagnostic(flag)
        if header_prefix: self.diagnostic('header_metadata_budget')
        if end >= self.policy['total_deadline_seconds']: self.diagnostic('deadline')
        if self.bytes >= self.policy['total_byte_budget']: self.diagnostic('total_bytes')
        if status == 200 and not attempt['body_complete']:
            self.source_count = None
            self.unconsumed.append({'attempt': self.attempt_count, 'page': self.page,
                                    'count': None, 'reason': 'incomplete_response'})
        permanent = attempt['transport_error'] == 'permanent' or (status is not None and status != 200 and status not in TRANSIENT_HTTP)
        if permanent:
            self.stop('failed', 'permanent_transport' if attempt['transport_error'] == 'permanent' else 'http_%d' % status)
            return
        if attempt['truncated'] or attempt['read_deadline']:
            self.source_count = None
            if status != 200:
                self.unconsumed.append({'attempt': self.attempt_count, 'page': self.page, 'count': None, 'reason': 'incomplete_response'})
            self.stop('bounded', 'response_bytes' if attempt['truncated'] else 'read_deadline')
            return
        if header_prefix and (attempt['transport_error'] or status in TRANSIENT_HTTP):
            self.stop('bounded', 'header_metadata_budget')
            return
        if attempt['transport_error'] or status in TRANSIENT_HTTP:
            self.retrying = True
            self.diagnostic('transient_transport' if attempt['transport_error'] else 'http_%d' % status)
            delay = min(2 ** (self.page_attempt - 1), 30)
            header = attempt['headers'].get('retry-after')
            if header is not None:
                try:
                    if re.fullmatch(r'[0-9]+', header):
                        delay = int(header)
                    else:
                        target = email.utils.parsedate_to_datetime(header)
                        if target.tzinfo is None: raise ValueError('timezone missing')
                        now = datetime.datetime.fromisoformat(attempt['ended_at'].replace('Z', '+00:00'))
                        delay = max(0, (target - now).total_seconds())
                except (ValueError, TypeError, OverflowError):
                    self.diagnostic('invalid_retry_after')
            self.retry_at = end + min(delay, self.policy['total_deadline_seconds'])
            return
        raw_count = None
        try:
            data = load_json(raw, 'API response')
            if type(data) is not dict: fail('response_not_object')
            results = data.get('resultList', {}).get('result') if type(data.get('resultList')) is dict else None
            if type(results) is list: raw_count = len(results)
            integer(data.get('hitCount'), 'hitCount')
            if type(results) is not list: fail('resultList.result must be a list')
            if raw_count > parameters['pageSize']: fail('response_exceeds_requested_page_size')
            echo = data.get('request')
            if type(echo) is not dict: fail('missing_request_echo')
            expected = {'queryString': self.query, 'cursorMark': self.cursor,
                        'pageSize': parameters['pageSize'], 'resultType': 'core', 'synonym': False}
            for key, value in expected.items():
                if key not in echo or type(echo[key]) is not type(value) or echo[key] != value:
                    fail('request_echo_mismatch:' + key)
            self.hits.append(data['hitCount'])
            if data['hitCount'] != self.hits[0]: fail('hit_count_drift')
            next_cursor = data.get('nextCursorMark')
            terminal = 'nextCursorMark' not in data
            if not terminal:
                if type(next_cursor) is not str or not next_cursor or next_cursor in self.cursors:
                    fail('invalid_or_repeated_cursor')
                if not results: fail('empty_page_with_next_cursor')
            self.terminal_seen = terminal
            identities = []
            for record in results:
                if type(record) is not dict or any(type(record.get(k)) is not str or not record[k].strip() for k in ('source', 'id')):
                    fail('missing_provider_identity')
                identity = (record['source'], record['id'])
                if identity in self.identities or identity in identities: fail('duplicate_provider_identity')
                identities.append(identity)
            if len(self.identities) + len(identities) > data['hitCount']:
                fail('cumulative_unique_count_exceeds_hits')
            if terminal and len(self.identities) + len(identities) != data['hitCount']:
                fail('terminal_unique_count_mismatch')
        except ContractError as error:
            if self.source_count is not None:
                self.source_count = None if raw_count is None else self.source_count + raw_count
            self.unconsumed.append({'attempt': self.attempt_count, 'page': self.page, 'count': raw_count, 'reason': str(error)})
            self.stop('anomalous', str(error))
            return
        if self.source_count is not None: self.source_count += raw_count
        body_sha = sha256(raw)
        for index, record in enumerate(results):
            occurrence = 'occ-' + sha256(('%s:%d:%d' % (body_sha, self.page, index)).encode('ascii'))
            doi = record.get('doi', '')
            self.records.append({'occurrence_id': occurrence, 'response_sha256': body_sha,
                                 'page': self.page, 'result_index': index, 'raw': record,
                                 'doi': normalize_doi(doi if type(doi) is str else '')})
        self.identities.update(identities)
        self.pages += 1
        self.page += 1
        self.page_attempt = 0
        self.retrying = False
        if end >= self.policy['total_deadline_seconds']:
            self.stop('bounded', 'deadline')
        elif header_prefix:
            self.stop('bounded', 'header_metadata_budget')
        elif terminal:
            self.stop('exhausted', 'terminal_consistent')
        else:
            self.cursor = next_cursor
            self.cursors.add(next_cursor)
            self.retry_at = end

    def finish_attempt(self, attempt):
        """Replay the recorded processing boundary after parsing/consuming raw bytes."""
        processed = attempt['processed_elapsed']
        _number(processed, 'attempt.processed_elapsed')
        if processed < attempt['end_elapsed']:
            fail('processing boundary precedes response end')
        self.last_end = processed
        self.metadata_bytes += _entry_bytes(attempt)
        if self.metadata_bytes > ATTEMPT_METADATA_MAX_BYTES:
            fail('attempt metadata exceeded reserved hard limit')
        if processed >= self.policy['total_deadline_seconds']:
            self.diagnostic('deadline')
            if self.status in (None, 'exhausted'):
                self.stop('bounded', 'deadline')

    def summary(self):
        if self.status is None: fail('run has not reached a terminal state')
        return {'status': self.status, 'termination_reason': self.reason, 'diagnostics': self.diagnostics,
                'attempt_count': self.attempt_count, 'successful_pages': self.pages,
                'observed_bytes': self.bytes, 'reported_hit_counts': self.hits,
                'source_record_count': self.source_count, 'normalized_occurrence_count': len(self.records),
                'unique_provider_count': len(self.identities), 'unconsumed': self.unconsumed,
                'terminal_seen': self.terminal_seen}

    def record_document(self):
        return {'schema_version': 'epmc-records/1', 'query_id': self.query_id, 'occurrences': self.records}


def _transient(error):
    if isinstance(error, urllib.error.URLError): error = error.reason
    return isinstance(error, (TimeoutError, socket.timeout, ConnectionError, http.client.IncompleteRead,
                              http.client.RemoteDisconnected))


def search(protocol_path, query_id, out, *, transport=None, clock=None, sleeper=None):
    protocol_raw, protocol = load_protocol(protocol_path)
    state = Reducer(protocol, query_id)  # Validate input before reserving output or networking.
    return _execute(protocol_raw, protocol, query_id, out, state,
                    transport=transport, clock=clock, sleeper=sleeper)


def _execute(protocol_raw, protocol, query_id, out, state, *, seed=None,
             transport=None, clock=None, sleeper=None):
    """Shared bounded executor; continuation seeds have already passed canonical replay."""
    root = reserve_output(out)
    (root / 'protocol.json').write_bytes(protocol_raw)
    (root / 'raw').mkdir()
    now = clock or time.monotonic
    sleep = sleeper or time.sleep
    def utcnow():
        value = clock.utcnow() if clock is not None and hasattr(clock, 'utcnow') else datetime.datetime.now(datetime.timezone.utc)
        return value.isoformat()
    started_at = seed['run']['started_at'] if seed else utcnow()
    start = now()
    offset = seed['run']['elapsed_seconds'] if seed else 0.0
    def elapsed(): return offset + max(0.0, now() - start)
    send = transport or urllib_transport
    attempts = list(seed['attempts']) if seed else []
    transport_mode = 'urllib_live' if transport is None else 'injected_test'
    timing_mode = 'actual_monotonic' if clock is None and sleeper is None else 'injected_test'
    if seed:
        if seed['run']['transport_mode'] != 'urllib_live': transport_mode = 'injected_test'
        if seed['run']['timing_mode'] not in ('actual_monotonic', 'actual_segmented_monotonic'):
            timing_mode = 'injected_test'
        elif timing_mode == 'actual_monotonic': timing_mode = 'actual_segmented_monotonic'
    try:
        if seed:
            for attempt in attempts:
                pin = attempt['body']
                raw = read_bounded(seed['directory'] / pin['path'], pin['bytes'], 'seed raw body')
                if make_pin(pin['path'], raw) != pin: fail('seed raw body changed before execution')
                with (root / pin['path']).open('xb') as handle: handle.write(raw)
            write_json_bounded(root / 'attempts.json', attempts, ATTEMPT_METADATA_MAX_BYTES)
        while True:
            moment = elapsed()
            action, params = state.action(moment)
            if action == 'terminal': break
            if action == 'wait':
                sleep(params)
                continue
            name = 'raw/attempt-%06d.bin' % (len(attempts) + 1)
            limit = min(state.policy['max_response_bytes'], state.policy['total_byte_budget'] - state.bytes)
            attempt = {'sequence': len(attempts) + 1, 'page': state.page,
                       'page_attempt': state.page_attempt + 1, 'parameters': params,
                       'wire_parameters': _wire(params), 'started_at': utcnow(),
                       'start_elapsed': moment, 'timeout_seconds': min(state.policy['request_timeout_seconds'],
                           state.policy['total_deadline_seconds'] - moment),
                       'http_status': None, 'headers': {}, 'body_complete': False,
                       'truncated': False, 'read_deadline': False, 'transport_error': None, 'error_class': None}
            response = None
            body = bytearray()
            with (root / name).open('xb') as handle:
                def retain(chunk):
                    if type(chunk) is not bytes: raise TypeError('response.read must return bytes')
                    remaining = limit + 1 - len(body)
                    kept = chunk[:remaining]
                    handle.write(kept); handle.flush(); body.extend(kept)
                    if len(body) > limit: attempt['truncated'] = True
                try:
                    url = ENDPOINT + '?' + urllib.parse.urlencode(attempt['wire_parameters'])
                    response = send(url, attempt['timeout_seconds'])
                    attempt['http_status'] = response.status
                    truncated_headers = []
                    attempt['headers'] = _headers(response.headers, truncated_headers)
                    if truncated_headers: attempt['headers_truncated'] = True
                    while True:
                        if elapsed() >= state.policy['total_deadline_seconds']:
                            attempt['read_deadline'] = True; break
                        chunk = response.read(min(8192, limit + 1 - len(body)))
                        retain(chunk)
                        if attempt['truncated']: break
                        if not chunk:
                            attempt['body_complete'] = True; break
                        if elapsed() >= state.policy['total_deadline_seconds']:
                            attempt['read_deadline'] = True; break
                except Exception as error:
                    partial = getattr(error, 'partial', b'')
                    if type(partial) is bytes: retain(partial)
                    attempt['transport_error'] = 'transient' if _transient(error) else 'permanent'
                    attempt['error_class'] = type(error).__name__[:128]
                finally:
                    if response is not None: response.close()
            attempt['ended_at'] = utcnow(); attempt['end_elapsed'] = elapsed()
            attempt['processed_elapsed'] = attempt['end_elapsed']
            attempt['body'] = make_pin(name, bytes(body))
            attempts.append(attempt)
            # Persist the complete attempt before semantic parsing of its raw body.
            write_json_bounded(root / 'attempts.json', attempts, ATTEMPT_METADATA_MAX_BYTES)
            state.apply(attempt, bytes(body))
            attempt['processed_elapsed'] = elapsed()
            state.finish_attempt(attempt)
            write_json_bounded(root / 'attempts.json', attempts, ATTEMPT_METADATA_MAX_BYTES)
        ended_at = utcnow()
        write_json_bounded(root / 'attempts.json', attempts, ATTEMPT_METADATA_MAX_BYTES)
        if (root / 'attempts.json').stat().st_size > ATTEMPT_METADATA_MAX_BYTES:
            fail('written attempt metadata exceeds replay hard limit')
        if (root / 'attempts.json').stat().st_size != state.metadata_bytes:
            fail('written attempt metadata differs from exact reducer accounting')
        write_json_bounded(root / 'records.json', state.record_document(), RECORDS_MAX_BYTES)
        names = sorted(['protocol.json', 'attempts.json', 'records.json'] + [a['body']['path'] for a in attempts])
        pins = {name: make_pin(name, (root / name).read_bytes()) for name in names}
        run = dict(state.summary(), schema_version='search-run/1', query_id=query_id,
                   adapter=ADAPTER, endpoint=ENDPOINT, fixed_options=OPTIONS,
                   transport_mode=transport_mode, timing_mode=timing_mode,
                   started_at=started_at, ended_at=ended_at, elapsed_seconds=moment,
                   protocol=pins['protocol.json'], attempts=pins['attempts.json'], records=pins['records.json'],
                   files=[pins[name] for name in names], human_reviewed=False, analysis_ready=False,
                   coverage_assessment='pending_human_review', limitations=LIMITATIONS)
        write_json_bounded(root / 'search-run.json', run, SEARCH_RUN_MAX_BYTES)
        raw = read_bounded(root / 'search-run.json', SEARCH_RUN_MAX_BYTES, 'search run')
        return {'search_run': make_pin('search-run.json', raw), 'status': state.status}
    except BaseException as error:
        # Unsealed interrupted output remains diagnostic evidence; never erase it.
        diagnostic = {'schema_version': 'search-incomplete/1',
                      'error_class': type(error).__name__[:128], 'completed_attempts': len(attempts)}
        if isinstance(error, OutputLimitError): diagnostic['output_limit'] = error.output_limit
        write_json_bounded(root / 'incomplete.json', diagnostic, INCOMPLETE_MAX_BYTES)
        raise


def validate(directory, expected_sha256=None):
    root = safe_path(directory)
    if not root.is_dir(): fail('search run must be a directory')
    actual_files, actual_dirs = set(), set()
    for parent, dirs, files in os.walk(str(root), followlinks=False):
        for name in dirs + files:
            path = Path(parent) / name
            if path.is_symlink(): fail('symlinks are forbidden in search run')
            rel = path.relative_to(root).as_posix()
            if path.is_dir(): actual_dirs.add(rel)
            elif path.is_file(): actual_files.add(rel)
            else: fail('nonregular entry in search run')
    if 'search-run.json' not in actual_files or 'incomplete.json' in actual_files:
        fail('incomplete or unsealed search run')
    raw = read_bounded(root / 'search-run.json', SEARCH_RUN_MAX_BYTES, 'search run')
    receipt = make_pin('search-run.json', raw)
    if expected_sha256 is not None:
        if type(expected_sha256) is not str or not re.fullmatch(r'[0-9a-f]{64}', expected_sha256) or receipt['sha256'] != expected_sha256:
            fail('search run differs from expected-sha256 external receipt')
    run = load_json(raw, 'search run'); exact_keys(run, RUN_KEYS, 'search run')
    constants = {'schema_version': 'search-run/1', 'adapter': ADAPTER, 'endpoint': ENDPOINT,
                 'fixed_options': OPTIONS, 'human_reviewed': False, 'analysis_ready': False,
                 'coverage_assessment': 'pending_human_review', 'limitations': LIMITATIONS}
    for key, value in constants.items():
        if json_bytes(run[key]) != json_bytes(value): fail('unsupported search run ' + key)
    if run['transport_mode'] not in ('urllib_live', 'injected_test') or run['timing_mode'] not in ('actual_monotonic', 'actual_segmented_monotonic', 'injected_test'):
        fail('unsupported transport or timing mode')
    utc(run['started_at'], 'started_at'); utc(run['ended_at'], 'ended_at')
    if run['ended_at'] < run['started_at']: fail('run UTC timestamps go backwards')
    _number(run['elapsed_seconds'], 'elapsed_seconds')
    _, protocol = load_protocol(root / 'protocol.json')
    state = Reducer(protocol, run['query_id'])
    attempts_raw = read_bounded(root / 'attempts.json', ATTEMPT_METADATA_MAX_BYTES, 'attempts')
    attempts = load_json(attempts_raw, 'attempts')
    if type(attempts) is not list or len(attempts) > state.policy['max_pages'] * state.policy['max_attempts']:
        fail('attempt list exceeds protocol limit')
    names = sorted(['protocol.json', 'attempts.json', 'records.json'] + ['raw/attempt-%06d.bin' % (i + 1) for i in range(len(attempts))])
    if actual_files != set(names) | {'search-run.json'} or actual_dirs != {'raw'}:
        fail('search run has extra or missing files/directories')
    pins = []
    for name in names:
        maximum = (state.policy['max_response_bytes'] + 1 if name.startswith('raw/') else
                   RECORDS_MAX_BYTES if name == 'records.json' else ATTEMPT_METADATA_MAX_BYTES)
        data = read_bounded(root / name, maximum, name)
        pin = make_pin(name, data); pins.append(pin)
        if name in ('protocol.json', 'attempts.json', 'records.json'):
            validate_pin(run[name[:-5]], name)
            if run[name[:-5]] != pin: fail(name + ' pin mismatch')
    if json_bytes(run['files']) != json_bytes(pins): fail('file inventory mismatch')
    for i, attempt in enumerate(attempts):
        body = read_bounded(root / ('raw/attempt-%06d.bin' % (i + 1)), state.policy['max_response_bytes'] + 1, 'body')
        state.apply(attempt, body)
        state.finish_attempt(attempt)
    action, _ = state.action(run['elapsed_seconds'])
    if action != 'terminal': fail('claimed terminal run still permits requests or waiting')
    if json_bytes({key: run[key] for key in SUMMARY_KEYS}) != json_bytes(state.summary()):
        fail('search run summary fails semantic replay')
    records = load_json(read_bounded(root / 'records.json', RECORDS_MAX_BYTES, 'records'), 'records')
    if _json_digest(records) != _json_digest(state.record_document()):
        fail('records fail semantic replay from protocol/attempts/raw responses')
    return {'valid': True, 'search_run': receipt, 'status': state.status,
            'normalized_occurrence_count': len(state.records)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    execute = commands.add_parser('search')
    execute.add_argument('--protocol', required=True); execute.add_argument('--query-id', required=True)
    execute.add_argument('--out', required=True)
    continuation = commands.add_parser('resume')
    continuation.add_argument('--parent', required=True)
    continuation.add_argument('--expected-parent-sha256', required=True)
    continuation.add_argument('--protocol', required=True)
    continuation.add_argument('--out', required=True)
    check = commands.add_parser('validate'); check.add_argument('directory')
    check.add_argument('--expected-sha256')
    args = parser.parse_args(argv)
    try:
        if args.command == 'resume':
            from epmc_resume import resume
            result = resume(args.parent, args.protocol, args.out,
                            expected_parent_sha256=args.expected_parent_sha256)
        else:
            result = (search(args.protocol, args.query_id, args.out) if args.command == 'search'
                      else validate(args.directory, args.expected_sha256))
        sys.stdout.write(json_bytes(result).decode('utf-8'))
        return 1 if args.command in ('search', 'resume') and result['status'] in ('failed', 'anomalous') else 0
    except (ContractError, OSError, UnicodeError, RecursionError) as error:
        sys.stderr.write('error: %s\n' % error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
