"""Invented Europe PMC responses; transport fixtures never access the network."""
import copy
import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
CLI = SCRIPTS / 'epmc_search.py'
sys.path.insert(0, str(SCRIPTS))
from test_search_records import definition, encoded


class Clock:
    def __init__(self):
        self.value = 0.0
        self.sleeps = []
    def __call__(self):
        return self.value
    def utcnow(self):
        return datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(seconds=self.value)
    def sleep(self, delay):
        self.sleeps.append(delay)
        self.value += delay


class Response:
    def __init__(self, body, status=200, headers=None, on_read=None):
        self.status = status
        self.headers = headers or {'Content-Type': 'application/json'}
        self.stream = io.BytesIO(body)
        self.on_read = on_read
        self.closed = False
    def read(self, size):
        if self.on_read:
            self.on_read()
        return self.stream.read(size)
    def close(self):
        self.closed = True


def page(ids=(), hit=None, cursor='*', next_cursor=None, page_size=2, **changes):
    data = {'hitCount': len(ids) if hit is None else hit,
            'request': {'queryString': 'EXACT SYNTHETIC QUERY', 'cursorMark': cursor,
                        'pageSize': page_size, 'resultType': 'core', 'synonym': False},
            'resultList': {'result': [{'source': 'MED', 'id': value, 'title': 'Invented'} for value in ids]}}
    if next_cursor is not None:
        data['nextCursorMark'] = next_cursor
    data.update(changes)
    return data


class EpmcSearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.protocol = definition()
        self.protocol['queries'][0]['provider'] = 'europe_pmc'
        self.protocol['resource_policy']['api'].update(page_size=2, max_records=10, max_pages=10)
        self.path = self.base / 'protocol.json'
        self.clock = Clock()
        self.calls = []
        self.n = 0
        self.assertTrue(CLI.exists(), 'S1a epmc_search.py implementation is missing')
        self.mod = __import__('epmc_search')
    def run_search(self, responses, policy=None, transport=None):
        if policy:
            self.protocol['resource_policy']['api'].update(policy)
        self.path.write_bytes(encoded(self.protocol))
        self.n += 1
        out = self.base / ('run-%d' % self.n)
        items = iter(responses)
        def send(url, timeout):
            self.calls.append((url, timeout, self.clock.value))
            value = next(items)
            if isinstance(value, BaseException):
                raise value
            return value if isinstance(value, Response) else Response(encoded(value))
        receipt = self.mod.search(self.path, 'q1', out, transport=transport or send,
                                  clock=self.clock, sleeper=self.clock.sleep)
        run = json.loads((out / 'search-run.json').read_bytes())
        records = json.loads((out / 'records.json').read_bytes())
        self.assertEqual(receipt['status'], run['status'])
        self.assertTrue(self.mod.validate(out)['valid'])
        return out, run, records
    def test_zero_terminal_and_missing_optional_metadata(self):
        _, run, records = self.run_search([page()])
        self.assertEqual(run['status'], 'exhausted')
        self.assertEqual(records['occurrences'], [])
        out, run, records = self.run_search([page(['1'])])
        self.assertEqual(run['status'], 'exhausted')
        self.assertEqual(records['occurrences'][0]['raw']['id'], '1')
        self.assertIsNone(records['occurrences'][0]['doi']['normalized'])
        self.assertEqual((out / 'protocol.json').read_bytes(), self.path.read_bytes())
    def test_two_pages_opaque_cursor_and_exact_wire_query(self):
        self.protocol['queries'][0]['strategy'] = '  TITLE:"a + b" AND x/y=1  '
        first, second = page(['1'], hit=2, next_cursor='abc+/='), page(['2'], hit=2, cursor='abc+/=')
        for value in (first, second):
            value['request']['queryString'] = self.protocol['queries'][0]['strategy']
            value['request']['sort'] = 'irrelevant preserved echo'
            value['nextPageUrl'] = 'https://evil.invalid/ignored'
        _, run, records = self.run_search([first, second])
        self.assertEqual(run['status'], 'exhausted')
        self.assertEqual(len(records['occurrences']), 2)
        params = parse_qs(urlsplit(self.calls[-1][0]).query)
        self.assertEqual(params['cursorMark'], ['abc+/='])
        self.assertEqual(params['query'], [self.protocol['queries'][0]['strategy']])
        self.assertEqual(params['synonym'], ['false'])
        self.assertEqual(params['format'], ['json'])
        self.assertEqual(run['transport_mode'], 'injected_test')
        self.assertEqual(run['timing_mode'], 'injected_test')
    def test_semantic_anomalies_preserve_raw_without_retry(self):
        variants = []
        for key, value in [('pageSize', True), ('pageSize', '2'), ('synonym', 'false'),
                           ('queryString', 'changed'), ('resultType', 'lite'), ('cursorMark', 'bad')]:
            data = page(['1']); data['request'][key] = value; variants.append(data)
        for data in [page(['1'], hit=True), page(['1'], hit=-1), page(['1'], hit=2),
                     page(['1', '1']), page(['1', '2', '3']),
                     page([], hit=1, next_cursor='next'), page(['1'], next_cursor='*'),
                     page(['1'], nextCursorMark=''), page(['1'], nextCursorMark=None),
                     {'error': 'invented'}, {'hitCount': 0}]:
            variants.append(data)
        data = page(['1']); data['resultList']['result'][0].pop('source'); variants.append(data)
        data = page(['1']); data['resultList']['result'] = {}; variants.append(data)
        variants.extend([Response(b'<html>bad</html>'), Response(b'{bad')])
        for value in variants:
            with self.subTest(value=value):
                before = len(self.calls)
                out, run, _ = self.run_search([value])
                self.assertEqual(run['status'], 'anomalous')
                self.assertEqual(len(self.calls) - before, 1)
                self.assertTrue((out / 'raw/attempt-000001.bin').read_bytes())
    def test_cross_page_duplicate_count_drift_and_cursor_cycle(self):
        variants = [page(['1'], hit=2, cursor='next'),
                    page(['2'], hit=3, cursor='next'),
                    page(['2'], hit=2, cursor='next', next_cursor='*')]
        for second in variants:
            with self.subTest(second=second):
                _, run, _ = self.run_search([page(['1'], hit=2, next_cursor='next'), second])
                self.assertEqual(run['status'], 'anomalous')
    def test_record_page_and_byte_limits(self):
        _, run, records = self.run_search([page(['1'], hit=2, next_cursor='next', page_size=1)],
                                           {'max_records': 1})
        self.assertEqual(run['status'], 'bounded')
        self.assertEqual(len(records['occurrences']), 1)
        self.protocol['resource_policy']['api']['max_records'] = 10
        _, run, _ = self.run_search([page(['1'], hit=2, next_cursor='next')], {'max_pages': 1})
        self.assertEqual(run['status'], 'bounded')
        self.protocol['resource_policy']['api']['max_pages'] = 10
        for policy in ({'max_response_bytes': 20, 'total_byte_budget': 100},
                       {'max_response_bytes': 20, 'total_byte_budget': 20}):
            out, run, records = self.run_search([Response(b'x' * 200)], policy)
            self.assertEqual(run['status'], 'bounded')
            self.assertEqual(run['observed_bytes'], 21)
            self.assertEqual(len((out / 'raw/attempt-000001.bin').read_bytes()), 21)
            self.assertEqual(records['occurrences'], [])
            self.assertIsNone(run['source_record_count'])
    def test_total_bytes_count_error_bodies_and_no_second_sentinel(self):
        out, run, _ = self.run_search([Response(b'1234567890', 429), Response(b'x' * 200)],
                                      {'max_response_bytes': 20, 'total_byte_budget': 20})
        self.assertEqual(run['status'], 'bounded')
        self.assertEqual(run['observed_bytes'], 21)
        self.assertEqual(len((out / 'raw/attempt-000002.bin').read_bytes()), 11)
        self.assertEqual(len(self.calls), 2)
    def test_retry_after_intervals_transients_and_headers_allowlist(self):
        for retry in ('3', 'Thu, 01 Jan 2026 00:00:03 GMT', 'invalid'):
            with self.subTest(retry=retry):
                self.clock = Clock(); self.calls = []
                out, run, _ = self.run_search([Response(b'busy', 429, {'Retry-After': retry,
                    'Authorization': 'NEVER SAVE', 'Set-Cookie': 'NEVER SAVE'}), page(['1'])],
                    {'min_interval_seconds': 2})
                self.assertEqual(run['status'], 'exhausted')
                self.assertGreaterEqual(self.calls[1][2], 2)
                self.assertNotIn('NEVER SAVE', (out / 'attempts.json').read_text())
                if retry == 'invalid':
                    self.assertIn('invalid_retry_after', run['diagnostics'])
        self.clock = Clock(); self.calls = []
        _, run, _ = self.run_search([TimeoutError('invented'), page(['1'])])
        self.assertEqual(run['status'], 'exhausted')
    def test_retry_deferred_and_attempts_exhaustion(self):
        for responses, policy, expected in [
            ([Response(b'busy', 429, {'Retry-After': '301'})], {}, 'bounded'),
            ([Response(b'busy', 503)] * 3, {}, 'failed'),
            ([Response(b'forbidden', 403)], {}, 'failed'),
            ([Response(b'redirect', 302, {'Location': 'https://evil.invalid'})], {}, 'failed'),
            ([ValueError('permanent')], {}, 'failed'),
            ([Response(b'busy', 503)], {'max_attempts': 1, 'total_byte_budget': 4,
                                       'max_response_bytes': 4}, 'bounded')]:
            with self.subTest(expected=expected, responses=responses):
                self.clock = Clock(); self.calls = []
                _, run, _ = self.run_search(responses, policy)
                self.assertEqual(run['status'], expected)
                self.protocol['resource_policy']['api'].update(max_attempts=3,
                    total_byte_budget=67108864, max_response_bytes=16777216)
    def test_deadline_before_request_during_body_and_on_terminal(self):
        class InitiallyExpired(Clock):
            def __call__(self):
                self.value += 301
                return self.value
        self.clock = InitiallyExpired()
        _, run, _ = self.run_search([])
        self.assertEqual(run['status'], 'bounded')
        self.assertEqual(self.calls, [])
        self.clock = Clock()
        def slow(): self.clock.value += 301
        _, run, _ = self.run_search([Response(encoded(page(['1'])), on_read=slow)])
        self.assertEqual(run['status'], 'bounded')
        # A response can finish on deadline; consume the terminal page before bounding.
        self.clock = Clock()
        class Terminal(Response):
            def close(inner):
                self.clock.value = 300
                super().close()
        _, run, records = self.run_search([Terminal(encoded(page(['1'])))])
        self.assertEqual(run['status'], 'bounded')
        self.assertTrue(run['terminal_seen'])
        self.assertEqual(len(records['occurrences']), 1)
    def test_failure_and_anomaly_priority_over_simultaneous_budget(self):
        for response, expected in [(Response(b'x' * 100, 403), 'failed'),
                                   (Response(encoded(page(['1'], hit=True))), 'anomalous')]:
            self.clock = Clock()
            if expected == 'failed':
                policy = {'max_response_bytes': 20, 'total_byte_budget': 20}
            else:
                policy = {'max_response_bytes': 16777216, 'total_byte_budget': 67108864}
                response.close = lambda: setattr(self.clock, 'value', 300)
            _, run, _ = self.run_search([response], policy)
            self.assertEqual(run['status'], expected)
    def test_partial_read_bytes_preserved(self):
        import http.client
        class Partial(Response):
            def read(inner, size):
                raise http.client.IncompleteRead(b'partial invented bytes')
        out, run, _ = self.run_search([Partial(b'')])
        self.assertEqual((out / 'raw/attempt-000001.bin').read_bytes(), b'partial invented bytes')
        self.assertIn(run['status'], ('failed', 'bounded'))
    def test_bad_protocol_existing_out_and_interrupt_do_not_erase_evidence(self):
        self.path.write_bytes(b'{}')
        out = self.base / 'bad'
        with self.assertRaises(ValueError):
            self.mod.search(self.path, 'q1', out, transport=lambda *a: self.fail('network'))
        self.assertFalse(out.exists())
        self.path.write_bytes(encoded(self.protocol)); out.mkdir()
        (out / 'preserve').write_bytes(b'existing')
        with self.assertRaises(ValueError):
            self.mod.search(self.path, 'q1', out, transport=lambda *a: self.fail('network'))
        self.assertEqual((out / 'preserve').read_bytes(), b'existing')
        class Interrupted(Response):
            def read(inner, size):
                if inner.stream.tell(): raise KeyboardInterrupt()
                return inner.stream.read(min(size, 5))
        with self.assertRaises(KeyboardInterrupt):
            self.run_search([Interrupted(b'invented partial interrupted')])
        partial = self.base / ('run-%d' % self.n)
        self.assertEqual((partial / 'raw/attempt-000001.bin').read_bytes(), b'inven')
        self.assertFalse((partial / 'search-run.json').exists())
        with self.assertRaises(ValueError): self.mod.validate(partial)
    def repin_all(self, out):
        run = json.loads((out / 'search-run.json').read_bytes())
        for name in ('protocol', 'attempts', 'records'):
            filename = name + '.json'
            data = (out / filename).read_bytes()
            run[name] = {'path': filename, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        run['files'] = []
        for path in sorted(out.rglob('*')):
            if path.is_file() and path.name != 'search-run.json':
                data = path.read_bytes(); run['files'].append({'path': path.relative_to(out).as_posix(),
                    'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
        (out / 'search-run.json').write_bytes(encoded(run))
    def test_replay_rejects_repinned_derived_forgeries_and_extra_paths(self):
        out, _, _ = self.run_search([page(['1'], hit=2, next_cursor='next'), page(['2'], hit=2, cursor='next')])
        alterations = [('records.json', lambda d: d['occurrences'][0]['raw'].update(title='forged')),
                       ('attempts.json', lambda d: d[1].update(page=1)),
                       ('attempts.json', lambda d: d[0]['parameters'].update(query='forged')),
                       ('search-run.json', lambda d: d.update(unique_provider_count=99)),
                       ('search-run.json', lambda d: d.update(status='bounded'))]
        for filename, alter in alterations:
            with self.subTest(filename=filename):
                self.n += 1; target = self.base / ('forged-%d' % self.n); shutil.copytree(out, target)
                data = json.loads((target / filename).read_bytes()); alter(data)
                (target / filename).write_bytes(encoded(data)); self.repin_all(target)
                with self.assertRaises(ValueError): self.mod.validate(target)
        (out / 'extra.py').write_text('raise RuntimeError("must never run")')
        self.repin_all(out)
        with self.assertRaises(ValueError): self.mod.validate(out)
    def test_moved_package_stdlib_cli_external_sha_and_failed_status(self):
        out, run, _ = self.run_search([Response(b'forbidden', 403)])
        moved = self.base / 'moved'; shutil.move(str(out), moved)
        sha = hashlib.sha256((moved / 'search-run.json').read_bytes()).hexdigest()
        env = dict(os.environ); env.pop('PYTHONPATH', None)
        result = subprocess.run([sys.executable, '-E', '-s', '-S', '-B', str(CLI), 'validate',
                                 str(moved), '--expected-sha256', sha], capture_output=True, text=True,
                                cwd=self.base, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'failed')
        with self.assertRaises(ValueError): self.mod.validate(moved, '0' * 64)
    def test_urllib_redirect_handler_rejects_without_followup(self):
        # Inspect actual installed handler behavior without opening a socket.
        self.assertIsNone(self.mod.NoRedirect().redirect_request(None, None, 302, 'redirect', {}, 'https://evil.invalid'))
    def test_extreme_retry_after_is_deferred_not_crashed(self):
        _, run, _ = self.run_search([Response(b'busy', 429, {'Retry-After': '9' * 400})])
        self.assertEqual(run['status'], 'bounded')
        self.assertIn('retry_deferred', run['diagnostics'])
    def test_partial_success_body_counts_are_unknown(self):
        import http.client
        class Partial(Response):
            def read(inner, size):
                raise http.client.IncompleteRead(b'{"resultList":{"result":[')
        out, run, _ = self.run_search([Partial(b''), ValueError('permanent fixture')])
        self.assertIsNone(run['source_record_count'])
        self.assertTrue(run['unconsumed'])
    def test_reported_count_drift_preserves_both_observations(self):
        _, run, _ = self.run_search([page(['1'], hit=2, next_cursor='next'),
                                    page(['2'], hit=3, cursor='next')])
        self.assertEqual(run['reported_hit_counts'], [2, 3])
    def test_strict_pin_types_rejected_after_inventory_repin(self):
        out, _, _ = self.run_search([Response(b'x', 403)])
        attempts = json.loads((out / 'attempts.json').read_bytes())
        attempts[0]['body']['bytes'] = True
        (out / 'attempts.json').write_bytes(encoded(attempts)); self.repin_all(out)
        with self.assertRaises(ValueError): self.mod.validate(out)
    def test_cli_valid_search_exit_status_and_invalid_input(self):
        for status, expected in [(200, 0), (403, 1)]:
            self.path.write_bytes(encoded(self.protocol)); self.n += 1
            out = self.base / ('cli-%d' % self.n)
            response = Response(encoded(page(['1'])) if status == 200 else b'forbidden', status)
            stdout, stderr = io.StringIO(), io.StringIO()
            with mock.patch.object(self.mod, 'urllib_transport', return_value=response), \
                 mock.patch.object(sys, 'stdout', stdout), mock.patch.object(sys, 'stderr', stderr):
                code = self.mod.main(['search', '--protocol', str(self.path), '--query-id', 'q1', '--out', str(out)])
            self.assertEqual(code, expected, stderr.getvalue())
            self.assertIn(json.loads(stdout.getvalue())['status'], ('exhausted', 'failed'))
            self.assertEqual(stderr.getvalue(), '')
        self.path.write_bytes(b'{}')
        with mock.patch.object(self.mod, 'urllib_transport', side_effect=AssertionError('network')), \
             mock.patch.object(sys, 'stdout', io.StringIO()) as stdout, \
             mock.patch.object(sys, 'stderr', io.StringIO()) as stderr:
            code = self.mod.main(['search', '--protocol', str(self.path), '--query-id', 'q1', '--out', str(self.base / 'bad-cli')])
        self.assertEqual(code, 2); self.assertEqual(stdout.getvalue(), ''); self.assertTrue(stderr.getvalue())
    def test_symlinks_inventory_and_raw_repin_forgeries(self):
        out, _, _ = self.run_search([page(['1'])])
        cases = [('raw/attempt-000001.bin', lambda d: d['request'].update(cursorMark='forged')),
                 ('raw/attempt-000001.bin', lambda d: d['resultList']['result'][0].update(id='forged'))]
        for filename, alter in cases:
            self.n += 1; target = self.base / ('raw-forged-%d' % self.n); shutil.copytree(out, target)
            data = json.loads((target / filename).read_bytes()); alter(data)
            (target / filename).write_bytes(encoded(data))
            attempts = json.loads((target / 'attempts.json').read_bytes())
            raw = (target / filename).read_bytes()
            attempts[0]['body'] = {'path': filename, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
            (target / 'attempts.json').write_bytes(encoded(attempts)); self.repin_all(target)
            with self.assertRaises(ValueError): self.mod.validate(target)
        (out / 'records.json').unlink(); (out / 'records.json').symlink_to(self.path)
        with self.assertRaises(ValueError): self.mod.validate(out)
    def test_transient_errno_retried_but_generic_oserror_not_retried(self):
        import errno
        for error, retries in [(OSError(errno.ETIMEDOUT, 'synthetic timeout'), True),
                               (OSError(errno.EACCES, 'synthetic access'), False)]:
            self.clock = Clock(); self.calls = []
            _, run, _ = self.run_search([error, page(['1'])])
            self.assertEqual(len(self.calls), 2 if retries else 1)
            self.assertEqual(run['status'], 'exhausted' if retries else 'failed')
    def test_permanent_read_error_preserves_unknown_source_count(self):
        class Broken(Response):
            def read(inner, size):
                raise ValueError('invented permanent reader error')
        _, run, _ = self.run_search([Broken(b'')])
        self.assertEqual(run['status'], 'failed')
        self.assertIsNone(run['source_record_count'])
        self.assertEqual(run['unconsumed'][0]['count'], None)
    def test_exact_total_byte_limit_is_secondary_on_permanent_http_failure(self):
        _, run, _ = self.run_search([Response(b'exact', 403)],
                                    {'max_response_bytes': 5, 'total_byte_budget': 5})
        self.assertEqual(run['status'], 'failed')
        self.assertIn('total_bytes', run['diagnostics'])
    def test_parse_processing_deadline_is_recorded_and_replayed(self):
        original = self.mod.load_json
        def slow_parse(data, label):
            value = original(data, label)
            if label == 'API response': self.clock.value = 301
            return value
        with mock.patch.object(self.mod, 'load_json', side_effect=slow_parse):
            out, run, records = self.run_search([page(['1'])])
        self.assertEqual(run['status'], 'bounded')
        self.assertEqual(run['termination_reason'], 'deadline')
        self.assertTrue(run['terminal_seen'])
        self.assertEqual(len(records['occurrences']), 1)
        attempt = json.loads((out / 'attempts.json').read_bytes())[0]
        self.assertEqual(attempt['processed_elapsed'], 301)
        self.assertEqual(attempt['end_elapsed'], 0)
        self.assertEqual(self.mod.validate(out)['status'], 'bounded')
    def test_complete_eof_at_deadline_consumes_terminal_but_contradiction_wins(self):
        for data, expected in [(page(['1']), 'bounded'), (page(['1'], hit=True), 'anomalous')]:
            with self.subTest(expected=expected):
                self.clock = Clock()
                class EOFAtDeadline(Response):
                    def read(inner, size):
                        chunk = super().read(size)
                        if not chunk: self.clock.value = 300
                        return chunk
                out, run, records = self.run_search([EOFAtDeadline(encoded(data))])
                self.assertEqual(run['status'], expected)
                attempt = json.loads((out / 'attempts.json').read_bytes())[0]
                self.assertTrue(attempt['body_complete'])
                self.assertFalse(attempt['read_deadline'])
                if expected == 'bounded':
                    self.assertTrue(run['terminal_seen'])
                    self.assertEqual(len(records['occurrences']), 1)
                    self.assertEqual(run['reported_hit_counts'], [1])
    def test_nonterminal_cumulative_count_contradiction_precedes_budget(self):
        cases = [([page(['1', '2'], hit=1, next_cursor='next')], {'max_pages': 1}, 0, 2),
                 ([page(['1'], hit=2, next_cursor='next'),
                   page(['2', '3'], hit=2, cursor='next', next_cursor='later')],
                  {'max_pages': 2}, 1, 2)]
        for responses, policy, consumed, unconsumed in cases:
            with self.subTest(consumed=consumed):
                _, run, records = self.run_search(responses, policy)
                self.assertEqual(run['status'], 'anomalous')
                self.assertEqual(len(records['occurrences']), consumed)
                self.assertEqual(run['unconsumed'][-1]['count'], unconsumed)
    def test_all_pins_require_integer_byte_counts(self):
        out, _, _ = self.run_search([page(['1'])])
        for field in ('protocol', 'attempts', 'records'):
            for conversion in (float, bool):
                with self.subTest(field=field, conversion=conversion):
                    self.n += 1; target = self.base / ('pin-types-%d' % self.n); shutil.copytree(out, target)
                    run = json.loads((target / 'search-run.json').read_bytes())
                    run[field]['bytes'] = conversion(run[field]['bytes'])
                    (target / 'search-run.json').write_bytes(encoded(run))
                    with self.assertRaises(ValueError): self.mod.validate(target)
    def test_final_deadline_diagnostic_keeps_failed_primary_status(self):
        original = self.mod.Reducer.finish_attempt
        def late_observation(state, attempt):
            original(state, attempt)
            self.clock.value = 301
        with mock.patch.object(self.mod.Reducer, 'finish_attempt', late_observation):
            out, run, _ = self.run_search([Response(b'forbidden', 403)])
        self.assertEqual(run['status'], 'failed')
        self.assertEqual(run['termination_reason'], 'http_403')
        self.assertIn('deadline', run['diagnostics'])
        self.assertEqual(self.mod.validate(out)['status'], 'failed')
    def test_final_deadline_diagnostic_keeps_anomalous_primary_status(self):
        original = self.mod.Reducer.finish_attempt
        def late_observation(state, attempt):
            original(state, attempt)
            self.clock.value = 301
        with mock.patch.object(self.mod.Reducer, 'finish_attempt', late_observation):
            out, run, _ = self.run_search([page(['1'], hit=True)])
        self.assertEqual(run['status'], 'anomalous')
        self.assertIn('hitCount', run['termination_reason'])
        self.assertIn('deadline', run['diagnostics'])
        self.assertEqual(self.mod.validate(out)['status'], 'anomalous')
    def test_large_query_run_stops_before_unreplayable_attempt_metadata(self):
        strategy = 'x' * (960 * 1024)
        self.protocol['queries'][0]['strategy'] = strategy
        responses = []
        for index in range(18):
            data = page([str(index)], hit=18, cursor='*' if index == 0 else 'c%d' % index,
                        next_cursor='c%d' % (index + 1) if index < 17 else None, page_size=1)
            data['request']['queryString'] = strategy
            responses.append(data)
        out, run, records = self.run_search(responses,
            {'page_size': 1, 'max_pages': 18, 'max_records': 18})
        self.assertEqual(run['status'], 'bounded')
        self.assertEqual(run['termination_reason'], 'attempt_metadata_budget')
        self.assertLess(len(self.calls), 18)
        self.assertEqual(len(records['occurrences']), len(self.calls))
        self.assertLessEqual((out / 'attempts.json').stat().st_size, 32 * 1024 * 1024)
    def test_large_cursor_is_preserved_but_not_requested_past_metadata_budget(self):
        cursor = 'x' * (16 * 1024 * 1024 - 8192)
        _, run, records = self.run_search([page(['1'], hit=2, next_cursor=cursor)])
        self.assertEqual(run['status'], 'bounded')
        self.assertEqual(run['termination_reason'], 'attempt_metadata_budget')
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(records['occurrences']), 1)
    def test_oversized_allowed_headers_are_explicit_bounded_prefixes(self):
        for status, expected in [(200, 'bounded'), (403, 'failed'), (429, 'bounded')]:
            with self.subTest(status=status):
                self.clock = Clock(); self.calls = []
                body = encoded(page(['1'])) if status == 200 else b'error body'
                out, run, _ = self.run_search([Response(body, status, {'Retry-After': '9' * 1000000,
                    'Content-Type': 'application/json', 'Set-Cookie': 'must never save'})])
                self.assertEqual(run['status'], expected)
                self.assertIn('header_metadata_budget', run['diagnostics'])
                attempts = json.loads((out / 'attempts.json').read_bytes())
                self.assertTrue(attempts[0]['headers_truncated'])
                self.assertLessEqual(len(attempts[0]['headers']['retry-after']), 4096)
                self.assertEqual((out / 'raw/attempt-000001.bin').read_bytes(), body)
                self.assertEqual(len(self.calls), 1)
    def test_header_prefix_markers_and_metadata_statistics_cannot_be_repinned(self):
        out, _, _ = self.run_search([Response(encoded(page(['1'])), headers={'Content-Type': 'x' * 5000})])
        for marker in (False, 'prefix', None):
            with self.subTest(marker=marker):
                self.n += 1; target = self.base / ('header-forged-%d' % self.n); shutil.copytree(out, target)
                attempts = json.loads((target / 'attempts.json').read_bytes())
                if marker is None: attempts[0].pop('headers_truncated', None)
                else: attempts[0]['headers_truncated'] = marker
                (target / 'attempts.json').write_bytes(encoded(attempts)); self.repin_all(target)
                with self.assertRaises(ValueError): self.mod.validate(target)
        attempts = json.loads((out / 'attempts.json').read_bytes())
        attempts[0]['headers'] = {'content-type': 'short'}
        (out / 'attempts.json').write_bytes(encoded(attempts)); self.repin_all(out)
        with self.assertRaises(ValueError): self.mod.validate(out)
    def test_duplicate_allowed_headers_keep_explicit_prefix_boundary(self):
        class DuplicateHeaders:
            def items(inner):
                return [('Content-Type', 'x' * 5000), ('content-type', 'short')]
        out, run, records = self.run_search([Response(encoded(page(['1'])), headers=DuplicateHeaders())])
        self.assertEqual(run['status'], 'bounded')
        self.assertEqual(len(records['occurrences']), 1)
        attempt = json.loads((out / 'attempts.json').read_bytes())[0]
        self.assertTrue(attempt['headers_truncated'])
        self.assertEqual(len(attempt['headers']['content-type']), 4096)
    def test_streaming_json_limit_keeps_partial_bytes_without_whole_value_encoding(self):
        self.assertTrue(hasattr(self.mod, 'write_json_bounded'), 'bounded streaming writer is missing')
        target = self.base / 'stream-prefix.json'
        value = {'deep': {'values': list(range(100))}, 'text': 'invented unicode α'}
        with mock.patch.object(self.mod, 'json_bytes', side_effect=AssertionError('whole-value encoding forbidden')):
            with self.assertRaises(ValueError):
                self.mod.write_json_bounded(target, value, 73)
        self.assertEqual(target.stat().st_size, 73)
        self.assertEqual(target.read_bytes(), self.mod.json_bytes(value)[:73])
    def test_streaming_json_preserves_canonical_format_exactly(self):
        self.assertTrue(hasattr(self.mod, 'write_json_bounded'), 'bounded streaming writer is missing')
        value = {'z': ['α', '\n', True, None, {'inner': 1.25}], 'a': 'invented'}
        target = self.base / 'canonical.json'
        self.mod.write_json_bounded(target, value, 4096)
        self.assertEqual(target.read_bytes(), self.mod.json_bytes(value))
        target = self.base / 'exact-canonical.json'
        self.mod.write_json_bounded(target, value, len(self.mod.json_bytes(value)))
        self.assertEqual(target.read_bytes(), self.mod.json_bytes(value))
    def test_injected_small_records_cap_leaves_explicit_incomplete_evidence(self):
        self.assertTrue(hasattr(self.mod, 'RECORDS_MAX_BYTES'), 'writer/replay record cap is missing')
        # Engineering-cap injection tests serialization behavior, not big-data performance.
        with mock.patch.object(self.mod, 'RECORDS_MAX_BYTES', 80):
            with self.assertRaises(ValueError): self.run_search([page(['1'])])
        out = self.base / ('run-%d' % self.n)
        self.assertEqual((out / 'records.json').stat().st_size, 80)
        self.assertTrue((out / 'raw/attempt-000001.bin').is_file())
        self.assertTrue((out / 'attempts.json').is_file())
        self.assertFalse((out / 'search-run.json').exists())
        diagnostic = json.loads((out / 'incomplete.json').read_bytes())
        self.assertEqual(diagnostic['output_limit']['path'], 'records.json')
        self.assertEqual(diagnostic['output_limit']['limit_bytes'], 80)
        self.assertEqual(diagnostic['output_limit']['written_bytes'], 80)
        with self.assertRaises(ValueError): self.mod.validate(out)
    def test_injected_small_run_cap_never_claims_success_or_valid_seal(self):
        self.assertTrue(hasattr(self.mod, 'SEARCH_RUN_MAX_BYTES'), 'writer/replay run cap is missing')
        self.path.write_bytes(encoded(self.protocol)); out = self.base / 'tiny-run-cap'
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(self.mod, 'SEARCH_RUN_MAX_BYTES', 160), \
             mock.patch.object(self.mod, 'urllib_transport', return_value=Response(encoded(page(['1'])))), \
             mock.patch.object(sys, 'stdout', stdout), mock.patch.object(sys, 'stderr', stderr):
            code = self.mod.main(['search', '--protocol', str(self.path), '--query-id', 'q1', '--out', str(out)])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), '')
        self.assertIn('limit', stderr.getvalue())
        self.assertEqual((out / 'search-run.json').stat().st_size, 160)
        diagnostic = json.loads((out / 'incomplete.json').read_bytes())
        self.assertEqual(diagnostic['output_limit']['path'], 'search-run.json')
        self.assertEqual(diagnostic['output_limit']['body_scope'], 'prefix')
        with self.assertRaises(ValueError): self.mod.validate(out)
