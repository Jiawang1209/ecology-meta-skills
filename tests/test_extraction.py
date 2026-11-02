import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'skills/ecology-meta-extraction/scripts/extraction.py'
FIXTURE = ROOT / 'tests/fixtures/synthetic-paper.txt'


def reported(value, quote='Control | 210 | 12 | mg C kg-1 dry soil | 3'):
    return {'value': value, 'status': 'reported', 'evidence': [
        {'source_id': 'S1', 'locator': 'PDF page 2, Table 1, Control row', 'quote': quote}
    ]}


def missing(status='not_reported'):
    return {'value': None, 'status': status, 'evidence': [], 'reason': 'Not supplied.'}


def dataset():
    return {
        'schema_version': '1.0',
        'protocol': {'question': 'How does nitrogen addition affect soil microbial biomass?',
                     'inclusion_criteria': ['Field nitrogen-addition experiments'],
                     'exclusion_criteria': [], 'outcomes': ['Microbial biomass carbon'],
                     'decisions_pending': []},
        'sources': [{'source_id': 'S1', 'path': str(FIXTURE),
                     'sha256': hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
                     'access': 'full_text', 'notes': 'Synthetic fixture, not research.'}],
        'studies': [{'study_id': 'E1', 'source_ids': ['S1'],
                     'eligibility': 'include', 'eligibility_reason': 'Matches the question.',
                     'fields': {'design': reported('Randomized block field experiment', 'Three randomized blocks each contained one control plot'),
                                'experimental_unit': reported('plot', 'replicates are plots: n = 3 per treatment')}}],
        'observations': [{'observation_id': 'O1', 'study_id': 'E1', 'comparison_id': 'C1',
                          'group_id': 'control', 'timepoint_id': 'final',
                          'fields': {'outcome': reported('Microbial biomass carbon'),
                                     'group': reported('Control'), 'unit': reported('mg C kg-1 dry soil'),
                                     'mean': reported(210), 'sd': missing(), 'se': reported(12),
                                     'n': reported(3), 'experimental_unit': reported('plot', 'independent experimental replicates are plots'),
                                     'timepoint': reported('after two years', 'after two years')},
                          'review': {'status': 'unreviewed', 'reviewer': None, 'notes': ''}}],
        'issues': []}


class ExtractionCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'extraction.json'

    def run_cli(self, *args):
        result = subprocess.run([sys.executable, str(CLI), *map(str, args)],
                                capture_output=True, text=True)
        self.assertNotIn("can't open file", result.stderr)
        return result

    def write(self, data):
        self.path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def validate(self, data, *args):
        self.write(data)
        return self.run_cli('validate', self.path, *args)

    def test_init_draft_is_valid_but_not_complete_and_refuses_overwrite(self):
        result = self.run_cli('init', self.path, '--question', 'Nitrogen effects?')
        self.assertEqual(result.returncode, 0, result.stderr)
        original = self.path.read_bytes()
        result = self.run_cli('validate', self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('No observations', result.stdout)
        self.assertNotEqual(self.run_cli('init', self.path, '--question', 'Another?').returncode, 0)
        self.assertEqual(self.path.read_bytes(), original)

    def test_register_source_records_hash_and_rejects_duplicate_id(self):
        self.run_cli('init', self.path, '--question', 'Nitrogen effects?')
        result = self.run_cli('register-source', self.path, FIXTURE, '--id', 'S1', '--access', 'full_text')
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.path.read_text())
        self.assertEqual(data['sources'][0]['sha256'], hashlib.sha256(FIXTURE.read_bytes()).hexdigest())
        self.assertEqual(self.run_cli('validate', self.path, '--check-files').returncode, 0)
        self.assertNotEqual(self.run_cli('register-source', self.path, FIXTURE, '--id', 'S1').returncode, 0)

    def test_register_source_preserves_symlink_and_resolves_against_target(self):
        self.run_cli('init', self.path, '--question', 'Nitrogen effects?')
        link_dir = Path(self.tmp.name) / 'links'
        link_dir.mkdir()
        linked = link_dir / 'extraction.json'
        linked.symlink_to(self.path)
        result = self.run_cli('register-source', linked, FIXTURE, '--id', 'S1', '--access', 'full_text')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(linked.is_symlink())
        self.assertEqual(len(json.loads(self.path.read_text())['sources']), 1)
        result = self.run_cli('validate', linked, '--check-files')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cross_drive_source_paths_remain_usable_absolute_references(self):
        import ntpath
        spec = importlib.util.spec_from_file_location('extraction_cli', CLI)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.source_reference(r'D:\data\paper.pdf', r'C:\review', ntpath),
                         r'D:\data\paper.pdf')
        self.assertEqual(module.source_reference(r'C:\review\paper.pdf', r'C:\review', ntpath),
                         'paper.pdf')

    def test_supported_statistics_and_missing_sd_pass_without_auto_review(self):
        result = self.validate(dataset(), '--check-files')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.path.read_text())['observations'][0]['review']['status'], 'unreviewed')
        self.assertIn('unreviewed', result.stdout)

    def test_numeric_value_without_evidence_fails(self):
        data = dataset()
        data['observations'][0]['fields']['mean']['evidence'] = []
        self.assertNotEqual(self.validate(data).returncode, 0)

    def test_whitespace_is_not_a_reported_value(self):
        data = dataset()
        data['observations'][0]['fields']['unit'] = reported('   ')
        self.assertNotEqual(self.validate(data).returncode, 0)

    def test_conflicts_require_two_sources_of_evidence(self):
        data = dataset()
        field = data['observations'][0]['fields']['mean']
        field.update(value=None, status='conflicting', reason='Disagreement between table and text.')
        self.assertNotEqual(self.validate(data).returncode, 0)
        field['evidence'].append({'source_id': 'S1', 'locator': 'text page 2, Results', 'quote': 'Conflicting value'})
        self.assertEqual(self.validate(data).returncode, 0)

    def test_unknown_source_and_study_references_fail(self):
        for mutate in ('source', 'study'):
            with self.subTest(mutate=mutate):
                data = dataset()
                if mutate == 'source':
                    data['observations'][0]['fields']['mean']['evidence'][0]['source_id'] = 'ABSENT'
                else:
                    data['observations'][0]['study_id'] = 'ABSENT'
                self.assertNotEqual(self.validate(data).returncode, 0)

    def test_bad_numeric_values_fail(self):
        for field, value in [('n', 1.5), ('n', True), ('n', 0), ('sd', -1),
                             ('mean', '210'), ('mean', float('inf')), ('se', float('nan')),
                             ('mean', 10 ** 400)]:
            with self.subTest(field=field, value=value):
                data = dataset()
                data['observations'][0]['fields'][field] = reported(value)
                result = self.validate(data)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Traceback', result.stderr)

    def test_null_requires_reason_and_nonreported_cannot_contain_value(self):
        data = dataset()
        data['observations'][0]['fields']['sd'].pop('reason')
        self.assertNotEqual(self.validate(data).returncode, 0)
        data = dataset()
        data['observations'][0]['fields']['sd'] = missing()
        data['observations'][0]['fields']['sd']['value'] = 20
        self.assertNotEqual(self.validate(data).returncode, 0)

    def test_missing_experimental_unit_is_preserved_with_warning(self):
        data = dataset()
        data['observations'][0]['fields']['experimental_unit'] = missing('unclear')
        result = self.validate(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('experimental_unit', result.stdout)

    def test_issue_resolution_and_human_reviewer_are_required(self):
        data = dataset()
        data['issues'] = [{'issue_id': 'I1', 'study_id': 'E1', 'observation_id': 'O1',
                           'field': 'sd', 'severity': 'warning', 'status': 'resolved',
                           'message': 'SD not supplied', 'resolution': None}]
        self.assertNotEqual(self.validate(data).returncode, 0)
        data = dataset()
        data['observations'][0]['review']['status'] = 'human_reviewed'
        self.assertNotEqual(self.validate(data).returncode, 0)

    def test_corrupted_source_file_fails_integrity_check(self):
        data = dataset()
        source = Path(self.tmp.name) / 'paper.txt'
        source.write_text('Original', encoding='utf-8')
        data['sources'][0].update(path='paper.txt', sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        source.write_text('Changed', encoding='utf-8')
        self.assertNotEqual(self.validate(data, '--check-files').returncode, 0)

    def test_invalid_structure_does_not_crash(self):
        for data in [[], {'schema_version': '1.0'}, dict(dataset(), observations=[None])]:
            with self.subTest(data=data):
                result = self.validate(data)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Traceback', result.stderr)

    def test_export_preserves_json_missing_values_and_escapes_formula_strings(self):
        data = dataset()
        data['observations'][0]['fields']['group'] = reported('=HYPERLINK("example")')
        self.write(data)
        out = Path(self.tmp.name) / 'export'
        result = self.run_cli('export', self.path, '--out', out)
        self.assertEqual(result.returncode, 0, result.stderr)
        import csv
        self.assertNotIn(b'\r\n', (out / 'observations.csv').read_bytes())
        self.assertNotIn(b'\r\n', (out / 'evidence.csv').read_bytes())
        with (out / 'observations.csv').open(encoding='utf-8', newline='') as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual(row['value.sd'], '')
        self.assertTrue(row['value.group'].startswith("'="))
        snapshot = json.loads((out / 'extraction.json').read_text())
        self.assertEqual(snapshot['observations'][0]['fields']['group']['value'], '=HYPERLINK("example")')
        self.assertIsNone(snapshot['observations'][0]['fields']['sd']['value'])
        self.assertEqual(self.run_cli('validate', out / 'extraction.json', '--check-files').returncode, 0)
        self.assertTrue((out / 'evidence.csv').is_file())
        with (out / 'evidence.csv').open(encoding='utf-8', newline='') as stream:
            evidence = list(csv.DictReader(stream))
        sd = next(item for item in evidence if item['record_id'] == 'O1' and item['field'] == 'sd')
        self.assertEqual(sd['source_id'], '')
        self.assertEqual(sd['quote'], '')
        self.assertTrue((out / 'review.md').is_file())
        self.assertNotEqual(self.run_cli('export', self.path, '--out', out).returncode, 0)

    def test_export_custom_fields_do_not_collide_with_identity_columns(self):
        import csv
        data = dataset()
        data['observations'][0]['fields']['study_id'] = reported('reported label')
        data['observations'][0]['fields']['value.study_id'] = reported('another label')
        self.write(data)
        out = Path(self.tmp.name) / 'custom-export'
        result = self.run_cli('export', self.path, '--out', out)
        self.assertEqual(result.returncode, 0, result.stderr)
        with (out / 'observations.csv').open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            row = next(reader)
            self.assertEqual(len(reader.fieldnames), len(set(reader.fieldnames)))
        self.assertIn('reported label', row.values())
        self.assertIn('another label', row.values())

    def test_duplicate_json_keys_are_rejected(self):
        self.path.write_text('{"schema_version": "1.0", "schema_version": "1.0"}')
        result = self.run_cli('validate', self.path)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Duplicate JSON key', result.stderr)


if __name__ == '__main__':
    unittest.main()
