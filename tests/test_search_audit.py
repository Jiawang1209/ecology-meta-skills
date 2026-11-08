"""Synthetic audit contracts; assertions do not establish scientific identity."""
import copy
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_search_records import definition, encoded
from test_epmc_search import Clock, Response, page

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
sys.path.insert(0, str(SCRIPTS))
import search_records
import ris_import
import epmc_search
CLI = SCRIPTS / 'search_audit.py'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class SearchAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.protocol = self.base / 'protocol.json'
        self.protocol.write_bytes(encoded(definition()))
        self.seq = 0
        self.assertTrue(CLI.is_file(), 'B1 search_audit.py implementation is missing')

    def fresh(self, label):
        self.seq += 1
        return self.base / ('%s-%d' % (label, self.seq))

    def capture(self, records=None, adapter='csv', bounded=False):
        records = records if records is not None else [('Shared title', '10.1234/A')]
        root = self.fresh('capture')
        source = self.fresh('raw')
        if adapter == 'csv':
            stream = io.StringIO(newline='')
            writer = csv.writer(stream)
            writer.writerow(search_records.CSV_COLUMNS)
            writer.writerows([[str(i), title, doi, '', '', '', '', ''] for i, (title, doi) in enumerate(records)])
            source.write_text(stream.getvalue(), encoding='utf-8')
            receipt = search_records.import_csv(self.protocol, 'q1', source, root)
        elif adapter == 'ris':
            source.write_text(''.join('TY  - JOUR\nTI  - %s\nDO  - %s\nER  - \n' % r for r in records), encoding='utf-8')
            receipt = ris_import.import_ris(self.protocol, 'q1', source, root)
        else:
            value = definition()
            value['queries'][0]['provider'] = 'europe_pmc'
            value['resource_policy']['api'].update(page_size=2, max_pages=1)
            self.protocol.write_bytes(encoded(value))
            body = page(['1'], hit=2 if bounded else 1, next_cursor='next' if bounded else None)
            body['resultList']['result'][0].update(title=records[0][0], doi=records[0][1])
            clock = Clock()
            receipt = epmc_search.search(self.protocol, 'q1', root, transport=lambda u, t: Response(encoded(body)), clock=clock, sleeper=clock.sleep)['search_run']
        return {'adapter': adapter, 'directory': root.name, 'receipt_sha256': receipt['sha256']}

    def known(self, report_id='k1', doi='10.1234/A', title='Shared title'):
        return {'report_id': report_id, 'doi': doi, 'title': title}

    def link(self, study='s1', status='confirmed'):
        source = self.base / 'paper.txt'
        source.write_bytes(b'Synthetic source: methods describe the comparison.\n')
        return {'study_id': study, 'status': status, 'reason': 'Declared from methods',
                'evidence': [{'path': source.name, 'sha256': digest(source.read_bytes()),
                              'locator': 'Methods, page 2', 'quote': 'methods describe the comparison'}]}

    def report(self, report_id='r1', doi='10.1234/A', links=None):
        return {'report_id': report_id, 'doi': doi, 'title': 'Shared title', 'study_links': [] if links is None else links}

    def command(self, mode, value, out=None, raw=None):
        path = self.fresh('input.json')
        path.write_bytes(encoded(value) if raw is None else raw)
        out = self.fresh('out') if out is None else out
        result = subprocess.run([sys.executable, '-E', '-s', '-S', '-B', str(CLI), mode,
                                 '--input', str(path), '--out', str(out)], cwd=self.base,
                                capture_output=True, text=True)
        return result, out, path

    def good(self, mode, value):
        result, out, path = self.command(mode, value)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        return json.loads((out / (mode + '.json')).read_bytes()), out, path

    def bad(self, mode, value, contains=None, out=None, raw=None):
        result, target, _ = self.command(mode, value, out=out, raw=raw)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual(result.stdout, '')
        if contains:
            self.assertIn(contains, result.stderr)
        if out is None:
            self.assertFalse(target.exists(), 'invalid input left an orphan output')

    def test_recall_doi_match_missing_and_duplicate_sources_keep_denominator(self):
        capture = self.capture()
        second = self.capture(adapter='ris')
        data, out, original = self.good('recall', {'captures': [capture, second], 'known_reports': [self.known(), self.known('k2', '10.9999/missing', 'Missing')]})
        self.assertEqual(data['summary']['known_report_count'], 2)
        self.assertEqual(data['summary']['identifier_match_count'], 1)
        self.assertEqual(data['reports'][0]['status'], 'identifier_match')
        self.assertEqual(len(data['reports'][0]['identifier_matches']), 2)
        self.assertEqual(data['reports'][1]['status'], 'not_matched')
        self.assertEqual((out / 'original-input.json').read_bytes(), original.read_bytes())
        self.assertTrue((out / 'recall.csv').is_file())

    def test_title_candidate_does_not_confirm_identifier(self):
        data, _, _ = self.good('recall', {'captures': [self.capture([('  SHARED   TITLE ', '')])], 'known_reports': [self.known()]})
        self.assertEqual(data['reports'][0]['status'], 'title_candidate')
        self.assertEqual(data['summary']['identifier_match_count'], 0)
        self.assertEqual(len(data['reports'][0]['title_candidates']), 1)

    def test_optional_single_terminal_full_stop_only_preserves_raw_and_conflicts(self):
        for captured, doi, status, conflict in [
                ('  SHARED   TITLE. ', '10.1234/A', 'identifier_match', None),
                ('Shared title.', '', 'title_candidate', None),
                ('Shared title.', '10.9999/conflict', 'conflict', 'title_doi_conflict'),
                ('Shared.title.', '10.1234/A', 'identifier_match', 'doi_title_conflict'),
                ('Shared title..', '10.1234/A', 'identifier_match', 'doi_title_conflict')]:
            with self.subTest(captured=captured, doi=doi):
                data, _, _ = self.good('recall', {'captures': [self.capture([(captured, doi)])],
                                                'known_reports': [self.known()]})
                report = data['reports'][0]
                self.assertEqual(report['status'], status)
                self.assertEqual([item['kind'] for item in report['conflicts']],
                                 [conflict] if conflict else [])
                items = report['identifier_matches'] + report['title_candidates'] + report['conflicts']
                self.assertEqual(items[0]['title'], captured)
                self.assertEqual(report['title'], 'Shared title')

    def test_title_doi_conflict_is_separate_from_candidates(self):
        data, _, _ = self.good('recall', {'captures': [self.capture([('Shared title', '10.9999/conflict')])], 'known_reports': [self.known()]})
        report = data['reports'][0]
        self.assertEqual(report['status'], 'conflict')
        self.assertEqual(report['title_candidates'], [])
        self.assertEqual(report['conflicts'][0]['kind'], 'title_doi_conflict')

    def test_same_doi_different_title_warns_but_keeps_identifier_match(self):
        data, _, _ = self.good('recall', {'captures': [self.capture([('Different title', '10.1234/A')])], 'known_reports': [self.known()]})
        self.assertEqual(data['reports'][0]['status'], 'identifier_match')
        self.assertEqual(data['reports'][0]['conflicts'][0]['kind'], 'doi_title_conflict')

    def test_epmc_bounded_status_and_limits_retained(self):
        data, _, _ = self.good('recall', {'captures': [self.capture(adapter='epmc', bounded=True)], 'known_reports': [self.known()]})
        self.assertEqual(data['captures'][0]['status'], 'bounded')
        self.assertEqual(data['captures'][0]['termination_reason'], 'max_pages')
        self.assertTrue(data['captures'][0]['limitations'])
        self.assertEqual(data['summary']['identifier_match_count'], 1)

    def test_bad_receipt_and_corrupt_capture_rejected(self):
        capture = self.capture()
        bad = dict(capture, receipt_sha256='0' * 64)
        self.bad('recall', {'captures': [bad], 'known_reports': [self.known()]}, 'receipt')
        (self.base / capture['directory'] / 'raw/export.csv').write_bytes(b'corrupt')
        self.bad('recall', {'captures': [capture], 'known_reports': [self.known()]})

    def test_incomplete_epmc_rejected(self):
        capture = self.capture(adapter='epmc')
        (self.base / capture['directory'] / 'incomplete.json').write_bytes(b'{}')
        self.bad('recall', {'captures': [capture], 'known_reports': [self.known()]})

    def test_identity_many_to_many_only_explicit_confirmed_links_count(self):
        reports = [self.report('r1', links=[self.link('s1'), self.link('s2')]),
                   self.report('r2', '10.9999/B', [self.link('s1')]),
                   self.report('r3', links=[self.link('s3', 'possible')]), self.report('r4')]
        data, out, _ = self.good('identity', {'reports': reports})
        self.assertEqual(data['summary']['report_count'], 4)
        self.assertEqual(data['summary']['confirmed_study_id_count'], 2)
        self.assertEqual(data['summary']['possible_link_count'], 1)
        self.assertEqual(data['summary']['unresolved_report_count'], 1)
        self.assertEqual(data['reports'][3]['status'], 'unresolved')
        self.assertEqual(len(data['studies']), 2)
        self.assertEqual(data['studies'][0]['report_ids'], ['r1', 'r2'])
        self.assertTrue(data['warnings'])
        self.assertTrue((out / 'identity.csv').is_file())
        self.assertIn('declar', ' '.join(data['limitations']).lower())
        self.assertIn('independen', ' '.join(data['limitations']).lower())

    def test_different_dois_sharing_possible_study_warn_without_grouping(self):
        data, _, _ = self.good('identity', {'reports': [
            self.report('r1', links=[self.link('s1', 'possible')]),
            self.report('r2', '10.9999/B', [self.link('s1', 'possible')])]})
        self.assertEqual(data['studies'], [])
        self.assertEqual(data['summary']['confirmed_study_id_count'], 0)
        self.assertEqual(data['summary']['possible_link_count'], 2)
        self.assertTrue(any(w['kind'] == 'different_dois_shared_declared_study' for w in data['warnings']))

    def test_same_doi_unassigned_reports_do_not_become_one_study(self):
        data, _, _ = self.good('identity', {'reports': [self.report('r1'), self.report('r2')]})
        self.assertEqual(data['summary']['confirmed_study_id_count'], 0)
        self.assertEqual(data['summary']['unresolved_report_count'], 2)
        self.assertEqual(data['studies'], [])
        self.assertTrue(data['warnings'])

    def test_evidence_is_copied_and_saved_original_survives_relocation(self):
        value = {'reports': [self.report(links=[self.link()])]}
        data, out, source = self.good('identity', value)
        before = source.read_bytes()
        moved = self.base / 'moved'
        shutil.move(str(out), moved)
        (self.base / 'paper.txt').unlink()
        portable = json.loads((moved / 'input.json').read_bytes())
        evidence = portable['reports'][0]['study_links'][0]['evidence'][0]
        self.assertEqual(digest((moved / evidence['path']).read_bytes()), evidence['sha256'])
        self.assertEqual((moved / 'original-input.json').read_bytes(), before)
        self.assertEqual(data['reports'][0]['study_links'][0]['evidence'][0]['path'], evidence['path'])
        result = subprocess.run([sys.executable, '-B', str(CLI), 'identity', '--input', str(moved / 'input.json'), '--out', str(self.fresh('replay'))], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_recall_copies_capture_for_portable_replay(self):
        cap = self.capture()
        _, out, original = self.good('recall', {'captures': [cap], 'known_reports': [self.known()]})
        shutil.rmtree(self.base / cap['directory'])
        moved = self.base / 'moved'
        shutil.move(str(out), moved)
        result = subprocess.run([sys.executable, '-B', str(CLI), 'recall', '--input', str(moved / 'input.json'), '--out', str(self.fresh('replay'))], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((moved / 'original-input.json').read_bytes(), original.read_bytes())

    def test_missing_changed_or_empty_evidence_refused(self):
        for change in ('missing', 'sha', 'locator', 'quote', 'empty'):
            value = {'reports': [self.report(links=[self.link()])]}
            link = value['reports'][0]['study_links'][0]
            evidence = link['evidence'][0]
            if change == 'missing': evidence['path'] = 'missing.pdf'
            elif change == 'sha': evidence['sha256'] = '0' * 64
            elif change == 'empty': link['evidence'] = []
            else: evidence[change] = ''
            self.bad('identity', value)

    def test_duplicate_report_ids_and_report_study_links_rejected(self):
        self.bad('identity', {'reports': [self.report(), self.report()]})
        for status in ('confirmed', 'possible'):
            self.bad('identity', {'reports': [self.report(links=[self.link(), self.link(status=status)])]})
        self.bad('recall', {'captures': [self.capture()], 'known_reports': [self.known(), self.known()]})

    def test_unknown_shapes_statuses_adapters_and_invalid_doi_rejected(self):
        invalid = [{'reports': 'bad'}, {'reports': [dict(self.report(), extra=True)]},
                   {'reports': [self.report(links=[dict(self.link(), status=[])])]},
                   {'reports': [self.report(doi='not-a-doi')]}, {'reports': []}]
        for value in invalid:
            self.bad('identity', value)
        cap = self.capture()
        for change in ({'adapter': []}, {'adapter': 'unknown'}, {'receipt_sha256': None}, {'extra': True}):
            self.bad('recall', {'captures': [dict(cap, **change)], 'known_reports': [self.known()]})

    def test_invalid_json_and_oversized_input_clean_errors(self):
        for raw in (b'{', b'{"reports":[],"reports":[]}', b'{"reports":NaN}', b' ' * (4 * 1024 * 1024 + 1)):
            self.bad('identity', None, raw=raw)

    def test_symlink_input_evidence_capture_and_output_rejected(self):
        value = {'reports': [self.report(links=[self.link()])]}
        paper = self.base / 'paper.txt'
        alias = self.base / 'alias.txt'
        alias.symlink_to(paper)
        value['reports'][0]['study_links'][0]['evidence'][0]['path'] = alias.name
        self.bad('identity', value, 'symlink')
        cap = self.capture()
        aliasdir = self.base / 'aliasdir'
        aliasdir.symlink_to(self.base / cap['directory'])
        self.bad('recall', {'captures': [dict(cap, directory=aliasdir.name)], 'known_reports': [self.known()]}, 'symlink')
        source = self.base / 'real-input.json'
        source.write_bytes(encoded({'reports': [self.report()]}))
        syminput = self.base / 'input-symlink.json'
        syminput.symlink_to(source)
        result = subprocess.run([sys.executable, '-B', str(CLI), 'identity', '--input', str(syminput), '--out', str(self.fresh('out'))], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('symlink', result.stderr)
        out = self.base / 'output-link'
        out.symlink_to(self.base / 'nonexistent')
        self.bad('identity', {'reports': [self.report()]}, out=out, contains='symlink')
        self.assertTrue(out.is_symlink())

    def test_existing_output_is_preserved(self):
        out = self.fresh('existing')
        out.mkdir()
        (out / 'keep').write_bytes(b'unchanged')
        self.bad('identity', {'reports': [self.report()]}, out=out, contains='exists')
        self.assertEqual((out / 'keep').read_bytes(), b'unchanged')


if __name__ == '__main__':
    unittest.main()
