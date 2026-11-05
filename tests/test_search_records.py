"""S0 offline search provenance: invented fixtures, never paper validation."""

import copy
import csv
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
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
CLI = SCRIPTS / 'search_records.py'
HEADERS = ['record_id', 'title', 'doi', 'year', 'authors', 'journal', 'abstract', 'url']


def definition():
    return {'schema_version': 'search-protocol/1', 'project_id': 'synthetic-project',
            'version': 'v1', 'created_at': '2026-11-05T00:00:00+00:00',
            'research_question': 'Synthetic engineering question',
            'concepts': [{'concept': 'Synthetic concept', 'terms': ['synthetic', 'invented']}],
            'resource_policy': {'max_import_bytes': 16777216, 'max_import_records': 10000,
                                'max_field_chars': 1048576,
                                'api': {'page_size': 100, 'max_pages': 100, 'max_records': 10000,
                                        'max_response_bytes': 16777216, 'total_byte_budget': 67108864,
                                        'max_attempts': 3, 'request_timeout_seconds': 30,
                                        'total_deadline_seconds': 300, 'min_interval_seconds': 0}},
            'eligibility': {'include': ['Synthetic field experiments'], 'exclude': []},
            'outcomes': ['Synthetic outcome'],
            'queries': [{'query_id': 'q1', 'provider': 'manual_export',
                         'database': 'synthetic-index', 'platform': 'synthetic-platform',
                         'strategy': 'EXACT SYNTHETIC QUERY', 'date_field': None, 'limits': [],
                         'coverage_start': None, 'coverage_end': None}],
            'supplementary_search_plan': 'Synthetic plan, not performed',
            'human_approval_status': 'pending_researcher'}


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def pin(root, name):
    data = (root / name).read_bytes()
    return {'path': name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


class SearchRecordsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.defpath = self.base / 'definition.json'
        self.defpath.write_bytes(encoded(definition()))
        self.source = self.base / 'source.csv'
        self.write_csv([['id-1', 'Synthetic title', '10.1234/TEST', '2020',
                         'Synthetic A', 'Synthetic journal', '', '']])
        self.serial = 0

    def fresh(self, name='out'):
        self.serial += 1
        return self.base / ('%s-%d' % (name, self.serial))

    def command(self, *args, script=CLI, isolated=False, cwd=None):
        flags = ['-E', '-s', '-S', '-B'] if isolated else ['-B']
        env = dict(os.environ)
        env.pop('PYTHONPATH', None)
        env['PATH'] = str(self.base / 'no-programs')
        return subprocess.run([sys.executable, *flags, str(script), *map(str, args)],
                              capture_output=True, text=True, cwd=str(cwd or self.base), env=env)

    def ok(self, *args, **kw):
        result = self.command(*args, **kw)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr, '')
        return json.loads(result.stdout)

    def bad(self, *args, contains=None, **kw):
        result = self.command(*args, **kw)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertTrue(result.stderr.strip())
        if contains:
            self.assertIn(contains.lower(), result.stderr.lower())
        return result

    def write_csv(self, rows, headers=HEADERS, bom=False):
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, lineterminator='\r\n')
        writer.writerow(headers)
        writer.writerows(rows)
        self.source.write_bytes((b'\xef\xbb\xbf' if bom else b'') + stream.getvalue().encode('utf-8'))

    def freeze(self):
        out = self.fresh('protocol')
        receipt = self.ok('freeze-protocol', self.defpath, '--out', out)
        self.assertEqual(receipt, pin(out, 'protocol.json'))
        return out / 'protocol.json'

    def capture(self, **kw):
        protocol = kw.pop('protocol', None) or self.freeze()
        out = kw.pop('out', None) or self.fresh('capture')
        args = ['import-csv', '--protocol', protocol, '--query-id', 'q1',
                '--source', self.source, '--out', out]
        for key, value in kw.items():
            args.extend(['--' + key.replace('_', '-'), str(value)])
        receipt = self.ok(*args)
        self.assertEqual(receipt, pin(out, 'capture.json'))
        return out

    def read_capture(self, out):
        return json.loads((out / 'capture.json').read_text(encoding='utf-8'))

    def read_records(self, out):
        return json.loads((out / 'records.json').read_text(encoding='utf-8'))

    def repin(self, out, name):
        capture = self.read_capture(out)
        updated = pin(out, name)
        for key in ('protocol', 'source', 'records'):
            if capture[key]['path'] == name:
                capture[key] = updated
        capture['files'] = [updated if entry['path'] == name else entry
                            for entry in capture['files']]
        (out / 'capture.json').write_bytes(encoded(capture))

    def test_freeze_preserves_original_bytes_and_receipt_identity(self):
        original = self.defpath.read_bytes()
        protocol = self.freeze()
        self.assertEqual(protocol.read_bytes(), original)
        self.assertEqual(self.defpath.read_bytes(), original)
        self.assertEqual(set(protocol.parent.iterdir()), {protocol})

    def test_capture_preserves_raw_bytes_and_unknown_search_metadata(self):
        original = self.source.read_bytes()
        out = self.capture()
        self.assertEqual((out / 'raw/export.csv').read_bytes(), original)
        self.assertEqual((out / 'protocol.json').read_bytes(), self.defpath.read_bytes())
        capture = self.read_capture(out)
        self.assertEqual(set(capture), {'schema_version', 'kind', 'protocol', 'source',
                         'records', 'query_id', 'captured_at', 'searched_at', 'reported_hits',
                         'occurrence_count', 'coverage', 'human_reviewed', 'analysis_ready',
                         'limitations', 'files'})
        self.assertEqual(capture['schema_version'], 'search-capture/1')
        self.assertEqual(capture['kind'], 'manual_export')
        self.assertEqual(capture['searched_at'], {'status': 'unknown', 'value': None})
        self.assertIsNone(capture['reported_hits'])
        self.assertEqual(capture['coverage'], 'manual_export_unknown')
        self.assertIs(capture['human_reviewed'], False)
        self.assertIs(capture['analysis_ready'], False)
        self.assertEqual(capture['occurrence_count'], 1)
        self.assertTrue(capture['captured_at'].endswith('+00:00'))
        self.assertTrue(capture['limitations'])
        self.assertEqual(capture['files'], [pin(out, p) for p in
                         ['protocol.json', 'raw/export.csv', 'records.json']])
        serialized = (out / 'capture.json').read_text()
        self.assertNotIn(str(self.base), serialized)
        receipt = pin(out, 'capture.json')
        result = self.ok('validate', out, '--expected-sha256', receipt['sha256'])
        self.assertEqual(result, {'valid': True, 'capture': receipt, 'occurrence_count': 1})

    def test_known_search_time_and_reported_hit_count_are_distinct_from_import(self):
        out = self.capture(searched_at='2020-02-29T12:30:00Z', reported_hits=0)
        capture = self.read_capture(out)
        self.assertEqual(capture['searched_at'], {'status': 'known', 'value': '2020-02-29T12:30:00Z'})
        self.assertEqual(capture['reported_hits'], 0)
        self.assertNotEqual(capture['captured_at'], capture['searched_at']['value'])
        self.ok('validate', out)

    def test_bom_multiline_unicode_duplicate_ids_and_missing_data_remain_occurrences(self):
        rows = [['same', 'Synthetic 树\nsecond line', '', '2020/2021', 'A; B', 'J', '', ''],
                ['same', 'Other synthetic', 'doi:10.1234/AbC(1)', '', '', '', 'α\r\nβ', '']]
        self.write_csv(rows, bom=True)
        out = self.capture()
        data = self.read_records(out)
        self.assertEqual(set(data), {'schema_version', 'query_id', 'source_sha256', 'occurrences'})
        self.assertEqual(data['schema_version'], 'search-records/1')
        occurrences = data['occurrences']
        self.assertEqual(len(occurrences), 2)
        self.assertEqual([r['raw'] for r in occurrences], [dict(zip(HEADERS, r)) for r in rows])
        self.assertEqual([r['csv_record_number'] for r in occurrences], [1, 2])
        self.assertEqual([(r['physical_start_line'], r['physical_end_line']) for r in occurrences], [(2, 3), (4, 5)])
        self.assertEqual(occurrences[0]['doi'], {'raw': '', 'normalized': None, 'issues': ['missing']})
        self.assertEqual(occurrences[1]['doi']['normalized'], '10.1234/abc(1)')
        self.assertNotEqual(occurrences[0]['occurrence_id'], occurrences[1]['occurrence_id'])
        self.ok('validate', out)

    def test_records_are_deterministic_and_occurrence_identity_uses_entire_raw_file(self):
        protocol = self.freeze()
        first = self.capture(protocol=protocol)
        second = self.capture(protocol=protocol)
        self.assertEqual((first / 'records.json').read_bytes(), (second / 'records.json').read_bytes())
        before = self.read_records(first)['occurrences'][0]['occurrence_id']
        self.source.write_bytes(self.source.read_bytes().replace(b'\r\n', b'\n'))
        third = self.capture(protocol=protocol)
        self.assertNotEqual(before, self.read_records(third)['occurrences'][0]['occurrence_id'])

    def test_finite_doi_normalization_preserves_punctuation_and_unresolved_ambiguity(self):
        cases = [(' DOI: 10.1234/AbC(1) ', '10.1234/abc(1)', []),
                 ('https://doi.org/10.12345/XYZ.', '10.12345/xyz.', []),
                 ('http://dx.doi.org/10.1234/SYN(2)', '10.1234/syn(2)', []),
                 ('10.1234/one;10.9876/two', None, ['multiple_identifiers']),
                 ('10.1234/one 10.9876/two', None, ['multiple_identifiers']),
                 ('not a doi', None, ['invalid']), ('10.123/a', None, ['invalid']),
                 ('10.1234/has space', None, ['invalid']), ('', None, ['missing'])]
        self.write_csv([[str(i), 'Synthetic', value, '', '', '', '', '']
                        for i, (value, _, _) in enumerate(cases)])
        out = self.capture()
        for record, (raw, normalized, issues) in zip(self.read_records(out)['occurrences'], cases):
            self.assertEqual(record['doi'], {'raw': raw, 'normalized': normalized, 'issues': issues})
        self.ok('validate', out)

    def test_europe_pmc_declaration_does_not_change_manual_import_kind(self):
        value = definition()
        value['queries'][0]['provider'] = 'europe_pmc'
        self.defpath.write_bytes(encoded(value))
        self.assertEqual(self.read_capture(self.capture())['kind'], 'manual_export')

    def test_strict_protocol_schema_types_dates_unique_queries_and_utc(self):
        changes = [lambda d: d.update(schema_version='search-protocol/2'),
                   lambda d: d.update(extra='unknown'),
                   lambda d: d.update(project_id=' '),
                   lambda d: d.update(version=True),
                   lambda d: d.update(created_at='2026-02-29T00:00:00Z'),
                   lambda d: d.update(created_at='2026-11-05T01:00:00+01:00'),
                   lambda d: d.update(created_at='2026-11-05'),
                   lambda d: d.update(human_approval_status='approved'),
                   lambda d: d.update(outcomes='outcome'),
                   lambda d: d['eligibility'].update(include=[]),
                   lambda d: d['eligibility'].update(exclude=[False]),
                   lambda d: d['eligibility'].update(extra=[]),
                   lambda d: d.update(queries=[]),
                   lambda d: d['queries'].append(copy.deepcopy(d['queries'][0])),
                   lambda d: d['queries'][0].update(provider='scopus'),
                   lambda d: d['queries'][0].update(strategy=''),
                   lambda d: d['queries'][0].update(limits=[0]),
                   lambda d: d['queries'][0].update(coverage_start='2026-02-30'),
                   lambda d: d['queries'][0].update(coverage_start='2020-1-01'),
                   lambda d: d['queries'][0].update(coverage_start='2021-01-01', coverage_end='2020-01-01')]
        for change in changes:
            with self.subTest(change=changes.index(change)):
                value = definition()
                change(value)
                self.defpath.write_bytes(encoded(value))
                out = self.fresh()
                self.bad('freeze-protocol', self.defpath, '--out', out)
                self.assertFalse(out.exists())

    def test_protocol_concepts_date_meaning_reasoned_limits_and_resource_policy(self):
        value = definition()
        value['queries'][0].update(date_field='first publication date', coverage_start='2020-01-01',
                                   limits=[{'expression': 'Synthetic field only', 'reason': 'Synthetic scope'}])
        self.defpath.write_bytes(encoded(value))
        protocol = self.freeze()
        self.assertEqual(json.loads(protocol.read_text()), value)
        changes = [lambda d: d.pop('concepts'), lambda d: d.update(concepts=[]),
                   lambda d: d['concepts'][0].update(terms=[]),
                   lambda d: d['concepts'][0].update(extra='x'),
                   lambda d: d['queries'][0].update(coverage_start='2020-01-01'),
                   lambda d: d['queries'][0].update(date_field=' '),
                   lambda d: d['queries'][0].update(limits=['unexplained']),
                   lambda d: d['queries'][0].update(limits=[{'expression': 'x', 'reason': ''}]),
                   lambda d: d['resource_policy'].update(max_import_bytes=True),
                   lambda d: d['resource_policy'].update(max_import_bytes=16777217),
                   lambda d: d['resource_policy'].update(max_import_records=0),
                   lambda d: d['resource_policy'].update(max_field_chars=1048577),
                   lambda d: d['resource_policy'].update(extra=1),
                   lambda d: d['resource_policy']['api'].update(max_attempts=4),
                   lambda d: d['resource_policy']['api'].update(page_size=True),
                   lambda d: d['resource_policy']['api'].update(min_interval_seconds=-1),
                   lambda d: d['resource_policy']['api'].update(max_response_bytes=500, total_byte_budget=499),
                   lambda d: d['resource_policy']['api'].update(request_timeout_seconds=31, total_deadline_seconds=30)]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                invalid = definition()
                change(invalid)
                self.defpath.write_bytes(encoded(invalid))
                out = self.fresh()
                self.bad('freeze-protocol', self.defpath, '--out', out)
                self.assertFalse(out.exists())

    def test_declared_lower_import_limits_are_enforced(self):
        for key, limit, rows, expected in [
                ('max_import_bytes', 10, [['id', 'Synthetic', '', '', '', '', '', '']], '10'),
                ('max_import_records', 1, [['a', 'Synthetic', '', '', '', '', '', ''],
                                           ['b', 'Synthetic', '', '', '', '', '', '']], '1'),
                ('max_field_chars', 3, [['id', 'Synthetic', '', '', '', '', '', '']], '3')]:
            with self.subTest(key=key):
                value = definition()
                value['resource_policy'][key] = limit
                self.defpath.write_bytes(encoded(value))
                protocol = self.freeze()
                self.write_csv(rows)
                out = self.fresh()
                self.bad('import-csv', '--protocol', protocol, '--query-id', 'q1',
                         '--source', self.source, '--out', out, contains=expected)
                self.assertFalse(out.exists())

    def test_duplicate_json_keys_nonfinite_and_invalid_encoding_reject(self):
        for raw in [b'{"schema_version":"search-protocol/1","schema_version":"search-protocol/1"}',
                    b'{"x":NaN}', b'{"x":Infinity}', b'\xff', b'[]']:
            self.defpath.write_bytes(raw)
            out = self.fresh()
            self.bad('freeze-protocol', self.defpath, '--out', out)
            self.assertFalse(out.exists())

    def test_malformed_csv_headers_width_blanks_and_encoding_reject_without_outputs(self):
        protocol = self.freeze()
        good_header = ','.join(HEADERS).encode() + b'\n'
        cases = [b'', b'\xff', b'title,title\na,b\n', b'title\na\n',
                 good_header.replace(b'url', b'unknown') + b'a,b,c,d,e,f,g,h\n',
                 good_header + b'a,b\n', good_header + b'a,b,c,d,e,f,g,h,i\n',
                 good_header + b'\n', good_header + b',,,,,,,\n',
                 good_header + b'"unclosed,b,c,d,e,f,g,h\n',
                 good_header + b'a,"bad"tail,c,d,e,f,g,h\n']
        for index, raw in enumerate(cases):
            with self.subTest(index=index):
                self.source.write_bytes(raw)
                out = self.fresh()
                self.bad('import-csv', '--protocol', protocol, '--query-id', 'q1',
                         '--source', self.source, '--out', out)
                self.assertFalse(out.exists())
                self.assertEqual(self.source.read_bytes(), raw)

    def test_budgets_are_bounded_and_diagnostics_name_limits(self):
        out = self.fresh()
        self.defpath.write_bytes(b' ' * (1024 * 1024 + 1))
        self.bad('freeze-protocol', self.defpath, '--out', out, contains='1048576')
        self.assertFalse(out.exists())
        self.defpath.write_bytes(encoded(definition()))
        protocol = self.freeze()
        for raw, limit in [(b'x' * (16 * 1024 * 1024 + 1), '16777216'),
                           ((','.join(HEADERS) + '\n' + 'x' * (1024 * 1024 + 1) + ',,,,,,,\n').encode(), '1048576'),
                           ((','.join(HEADERS) + '\n' + 'id,Synthetic,,,,,,\n' * 10001).encode(), '10000')]:
            self.source.write_bytes(raw)
            out = self.fresh()
            self.bad('import-csv', '--protocol', protocol, '--query-id', 'q1',
                     '--source', self.source, '--out', out, contains=limit)
            self.assertFalse(out.exists())

    def test_declared_small_field_budget_applies_to_records_not_fixed_headers(self):
        value = definition()
        value['resource_policy']['max_field_chars'] = 3
        self.defpath.write_bytes(encoded(value))
        self.write_csv([['id', 'Syn', '', '', '', '', '', '']])
        out = self.capture()
        self.ok('validate', out)

    def test_large_valid_records_json_is_not_subject_to_protocol_one_mib_limit(self):
        self.write_csv([['id', 'Synthetic', '', '', '', '', 'α' * 600000, '']])
        out = self.capture()
        self.assertGreater((out / 'records.json').stat().st_size, 1024 * 1024)
        self.ok('validate', out)

    def test_bad_json_exponent_and_extreme_integer_never_emit_tracebacks(self):
        for raw in [b'{"project_id":1e999}', b'{"x":' + b'1' * 5000 + b'}']:
            self.defpath.write_bytes(raw)
            self.bad('freeze-protocol', self.defpath, '--out', self.fresh())
        self.defpath.write_bytes(encoded(definition()))
        out = self.capture()
        data = (out / 'records.json').read_bytes().replace(b'"csv_record_number": 1',
                                                         b'"csv_record_number": 1e999')
        (out / 'records.json').write_bytes(data)
        self.repin(out, 'records.json')
        self.bad('validate', out)

    def test_python_api_rejects_boolean_reported_hits_and_cleans_owned_failed_output(self):
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(lambda: sys.path.remove(str(SCRIPTS)))
        import search_records
        from search_contract import ContractError
        protocol = self.freeze()
        out = self.fresh()
        with self.assertRaises(ContractError):
            search_records.import_csv(protocol, 'q1', self.source, out, reported_hits=True)
        self.assertFalse(out.exists())
        original_open = Path.open
        def fail_second_write(path, mode='r', *args, **kwargs):
            if path.name == 'export.csv' and mode == 'xb':
                raise OSError('synthetic write failure')
            return original_open(path, mode, *args, **kwargs)
        with mock.patch.object(Path, 'open', fail_second_write):
            with self.assertRaisesRegex(OSError, 'synthetic write failure'):
                search_records.import_csv(protocol, 'q1', self.source, out)
        self.assertFalse(out.exists())
        self.assertTrue(self.source.is_file())
        self.assertTrue(protocol.is_file())

    def test_invalid_import_options_reject(self):
        protocol = self.freeze()
        for option, value in [('searched-at', '2020-01-01T01:00:00+01:00'),
                              ('searched-at', '2020-02-30T00:00:00Z'),
                              ('reported-hits', '-1'), ('reported-hits', 'True'),
                              ('reported-hits', '1.5'), ('query-id', 'missing')]:
            out = self.fresh()
            args = ['import-csv', '--protocol', protocol, '--source', self.source,
                    '--out', out, '--query-id', 'q1', '--' + option, value]
            self.bad(*args)
            self.assertFalse(out.exists())

    def test_existing_output_directory_file_and_dangling_link_are_unchanged(self):
        protocol = self.freeze()
        directory = self.fresh()
        directory.mkdir()
        (directory / 'sentinel').write_bytes(b'keep')
        file = self.fresh()
        file.write_bytes(b'keep')
        link = self.fresh()
        link.symlink_to(self.base / 'nonexistent')
        for out in [directory, file, link]:
            self.bad('freeze-protocol', self.defpath, '--out', out)
            self.bad('import-csv', '--protocol', protocol, '--query-id', 'q1',
                     '--source', self.source, '--out', out)
        self.assertEqual((directory / 'sentinel').read_bytes(), b'keep')
        self.assertEqual(file.read_bytes(), b'keep')
        self.assertTrue(link.is_symlink())
        self.assertFalse((self.base / 'nonexistent').exists())

    def test_input_and_selected_parent_symlinks_reject(self):
        link = self.base / 'input-link.json'
        link.symlink_to(self.defpath)
        self.bad('freeze-protocol', link, '--out', self.fresh(), contains='symlink')
        parent = self.base / 'parent'
        parent.symlink_to(self.base, target_is_directory=True)
        self.bad('freeze-protocol', parent / 'definition.json', '--out', self.fresh(), contains='symlink')
        self.bad('freeze-protocol', self.defpath, '--out', parent / 'output', contains='symlink')
        protocol = self.freeze()
        source_link = self.base / 'source-link.csv'
        source_link.symlink_to(self.source)
        self.bad('import-csv', '--protocol', protocol, '--query-id', 'q1',
                 '--source', source_link, '--out', self.fresh(), contains='symlink')
        protocol_link = self.base / 'protocol-link.json'
        protocol_link.symlink_to(protocol)
        self.bad('import-csv', '--protocol', protocol_link, '--query-id', 'q1',
                 '--source', self.source, '--out', self.fresh(), contains='symlink')

    def test_validate_rejects_extra_missing_and_symlinked_entries(self):
        for mode in ['extra-file', 'extra-dir', 'missing', 'file-link', 'dir-link', 'capture-link']:
            with self.subTest(mode=mode):
                out = self.capture()
                if mode == 'extra-file':
                    (out / 'saved-code.py').write_text('raise RuntimeError("must never run")')
                elif mode == 'extra-dir':
                    (out / 'extra').mkdir()
                elif mode == 'missing':
                    (out / 'records.json').unlink()
                elif mode == 'file-link':
                    (out / 'raw/export.csv').unlink()
                    (out / 'raw/export.csv').symlink_to(self.source)
                elif mode == 'dir-link':
                    shutil.rmtree(out / 'raw')
                    (out / 'raw').symlink_to(self.base, target_is_directory=True)
                else:
                    data = self.base / 'capture-original.json'
                    shutil.move(str(out / 'capture.json'), str(data))
                    (out / 'capture.json').symlink_to(data)
                self.bad('validate', out)
        link = self.fresh()
        link.symlink_to(self.capture(), target_is_directory=True)
        self.bad('validate', link, contains='symlink')

    def test_validate_rejects_tampering_even_repinned_derived_records(self):
        for name in ['protocol.json', 'raw/export.csv', 'records.json']:
            with self.subTest(name=name):
                out = self.capture()
                (out / name).write_bytes((out / name).read_bytes() + b' ')
                self.bad('validate', out)
        out = self.capture()
        records = self.read_records(out)
        records['occurrences'][0]['raw']['title'] = 'Fabricated alteration'
        (out / 'records.json').write_bytes(encoded(records))
        self.repin(out, 'records.json')
        self.bad('validate', out, contains='replay')
        out = self.capture()
        records = self.read_records(out)
        records['occurrences'][0]['doi']['normalized'] = '10.1234/forged'
        (out / 'records.json').write_bytes(encoded(records))
        self.repin(out, 'records.json')
        self.bad('validate', out, contains='replay')

    def test_strict_capture_schema_inventory_paths_counts_and_boolean_numeric_types(self):
        mutations = [lambda c: c.update(extra='x'), lambda c: c.update(schema_version='search-capture/2'),
                     lambda c: c.update(kind='api'), lambda c: c.update(query_id='unknown'),
                     lambda c: c.update(occurrence_count=True), lambda c: c.update(occurrence_count=99),
                     lambda c: c.update(reported_hits=True), lambda c: c.update(reported_hits=-1),
                     lambda c: c.update(reported_hits=float('nan')),
                     lambda c: c.update(human_reviewed=True), lambda c: c.update(analysis_ready=True),
                     lambda c: c.update(coverage='complete'), lambda c: c.update(captured_at='not-time'),
                     lambda c: c.update(searched_at={'status': 'unknown', 'value': '2020-01-01T00:00:00Z'}),
                     lambda c: c.update(searched_at={'status': 'known', 'value': None}),
                     lambda c: c.update(limitations=[]), lambda c: c['files'].pop(),
                     lambda c: c['files'].append(copy.deepcopy(c['files'][0])),
                     lambda c: c['source'].update(path='../source.csv'),
                     lambda c: c['source'].update(path=str(self.source)),
                     lambda c: c['source'].update(bytes=True),
                     lambda c: c['protocol'].update(extra='x')]
        protocol = self.freeze()
        original = self.capture(protocol=protocol)
        for index, mutation in enumerate(mutations):
            with self.subTest(index=index):
                out = self.fresh()
                shutil.copytree(original, out)
                capture = self.read_capture(out)
                mutation(capture)
                (out / 'capture.json').write_bytes(encoded(capture))
                self.bad('validate', out)
        self.bad('validate', original, '--expected-sha256', '0' * 64, contains='sha256')

    def test_moved_offline_package_validates_with_standard_library_only(self):
        out = self.capture()
        elsewhere = self.base / 'outside-git'
        elsewhere.mkdir()
        shutil.copytree(out, elsewhere / 'capture')
        for name in ['search_contract.py', 'search_records.py']:
            shutil.copyfile(SCRIPTS / name, elsewhere / name)
        self.ok('validate', elsewhere / 'capture', script=elsewhere / 'search_records.py',
                isolated=True, cwd=elsewhere)


if __name__ == '__main__':
    unittest.main()
