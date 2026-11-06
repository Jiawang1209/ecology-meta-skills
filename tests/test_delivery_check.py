"""Opt-in delivery contracts preserve declared gaps and never certify science."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_extraction import ROOT, reported, missing
from test_v11 import v11_dataset

SCRIPTS = ROOT / 'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
try:
    import delivery_check as delivery
except ImportError:
    delivery = None


def target(obs, outcome='Researcher target label'):
    return {key: obs[key] for key in ('observation_id', 'study_id', 'group_id', 'timepoint_id')} | {'target_outcome': outcome}


class DeliveryCheckTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(delivery, 'The opt-in delivery checker is not implemented')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'extraction.json'
        self.data = v11_dataset()
        self.data['observations'][0]['fields'].update(mean=reported(0), error_type=missing('unclear'))
        self.data['protocol']['coverage'] = [target(self.data['observations'][0])]
        self.write()

    def write(self):
        self.path.write_text(json.dumps(self.data), encoding='utf-8')

    def check(self):
        self.write()
        return delivery.check_delivery(self.path)

    def cli(self, path=None, out=None):
        return subprocess.run([sys.executable, '-S', str(SCRIPTS / 'delivery_check.py'),
                               str(path or self.path), '--out', str(out or self.root / 'cli')],
                              cwd=self.root, capture_output=True, text=True)

    def codes(self, result):
        return {finding['code'] for finding in result['findings']}

    def test_zero_and_unknown_error_pass_without_semantic_target_matching(self):
        result = self.check()
        self.assertTrue(result['contract_pass'])
        self.assertFalse(result['analysis_ready'])
        self.assertFalse(result['human_reviewed'])
        self.assertEqual(result['input_receipt']['sha256'], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(result['input_receipt']['bytes'], len(self.path.read_bytes()))
        self.assertEqual(result['counts']['author_numeric_targets'], 1)
        row = result['coverage'][0]
        self.assertEqual(row['central_value'], 0)
        self.assertNotEqual(row['target_outcome'], row['actual_outcome'])
        self.assertEqual(row['error_type_status'], 'unclear')

    def test_unknown_central_role_is_preserved_without_inference(self):
        fields = self.data['observations'][0]['fields']
        fields.update(mean=missing('unclear'), central_statistic=reported(20),
                      central_statistic_type=reported('unknown'), error_type=reported('unknown'))
        result = self.check()
        self.assertTrue(result['contract_pass'])
        self.assertEqual(result['coverage'][0]['central_field'], 'central_statistic')
        self.assertEqual(result['coverage'][0]['central_role'], 'unknown')
        self.assertIsNone(fields['mean']['value'])
        fields.pop('central_statistic_type')
        self.assertIn('missing_central_statistic_type', self.codes(self.check()))

    def test_alias_drift_and_missing_error_type_have_explicit_paths(self):
        fields = self.data['observations'][0]['fields']
        fields.pop('error_type')
        fields.update(dispersion_type=reported('unknown'), central=reported(20), central_type=reported('unknown'))
        result = self.check()
        self.assertFalse(result['contract_pass'])
        self.assertIn('missing_error_type', self.codes(result))
        aliases = [f for f in result['findings'] if f['code'] == 'noncanonical_alias']
        self.assertEqual(len(aliases), 3)
        self.assertTrue(all(f['path'].startswith('observations[0].fields.') for f in aliases))
        self.assertIn('central', json.loads(self.path.read_text())['observations'][0]['fields'])

    def test_present_all_null_central_is_distinct_from_absent_target(self):
        self.data['observations'][0]['fields'].update(mean=missing('not_accessible'), se=missing())
        self.data['protocol']['coverage'].append(dict(self.data['protocol']['coverage'][0], observation_id='O8', group_id='missing-group'))
        result = self.check()
        self.assertFalse(result['contract_pass'])
        self.assertEqual(result['counts']['declared_targets'], 2)
        self.assertEqual(result['counts']['present_targets'], 1)
        self.assertEqual(result['counts']['unrepresented_targets'], 1)
        self.assertEqual(result['counts']['present_without_author_central'], 1)
        rows = result['coverage']
        self.assertEqual([r['presence'] for r in rows], ['present', 'absent'])
        self.assertEqual(rows[0]['central_status'], 'not_accessible')
        self.assertEqual(rows[0]['missing_reason'], 'Not supplied.')
        self.assertEqual(rows[1]['observation_id'], 'O8')
        out = self.root / 'report'
        delivery.write_check(self.path, out)
        with (out / 'coverage.csv').open(newline='') as stream:
            self.assertEqual(len(list(csv.DictReader(stream))), 2)

    def test_missing_row_stays_in_canonical_export_and_existing_summary(self):
        import extraction
        import review_summary
        obs = copy.deepcopy(self.data['observations'][0])
        obs.update(observation_id='O8', group_id='missing-group')
        obs['fields'].update(mean=missing(), se=missing())
        self.data['observations'].append(obs)
        self.data['protocol']['coverage'].append(target(obs))
        result = self.check()
        self.assertTrue(result['contract_pass'])
        self.assertEqual(result['counts']['present_without_author_central'], 1)
        extraction.export(self.path, self.root / 'export')
        self.assertEqual(len(json.loads((self.root / 'export/extraction.json').read_text())['observations']), 2)
        self.assertEqual(review_summary.build_summary(self.path)['counts']['coverage_without_central_value'], 1)

    def test_one_row_per_target_preserves_additional_central_fields(self):
        self.data['observations'][0]['fields'].update(median=reported(9), central_statistic=reported(20),
                                                     central_statistic_type=missing('unclear'))
        result = self.check()
        self.assertEqual(len(result['coverage']), 1)
        self.assertEqual(result['counts']['author_numeric_targets'], 1)
        self.assertEqual(result['coverage'][0]['central_field'], 'mean')
        extra = json.loads(result['coverage'][0]['additional_central_fields'])
        self.assertEqual(extra['central_statistic']['value'], 20)

    def test_coverage_contract_rejects_missing_duplicate_scope_and_undeclared(self):
        baseline = copy.deepcopy(self.data)
        cases = []
        for value in (None, [], {}, ['bad']):
            data = copy.deepcopy(baseline)
            data['protocol']['coverage'] = value
            cases.append(data)
        data = copy.deepcopy(baseline)
        data['protocol'].pop('coverage')
        cases.append(data)
        for change in ({}, {'observation_id': 'O2'}, {'group_id': 'wrong'}, {'extra': 'bad'}, {'target_outcome': 3}):
            data = copy.deepcopy(baseline)
            duplicate = dict(data['protocol']['coverage'][0], **change)
            data['protocol']['coverage'].append(duplicate)
            cases.append(data)
        data = copy.deepcopy(baseline)
        obs = copy.deepcopy(data['observations'][0])
        obs.update(observation_id='UNDECLARED', group_id='another')
        data['observations'].append(obs)
        cases.append(data)
        for data in cases:
            self.data = data
            with self.subTest(coverage=data['protocol'].get('coverage')):
                result = self.check()
                self.assertFalse(result['contract_pass'])
                self.assertTrue(all('path' in f for f in result['findings']))
        self.data = baseline
        self.data['protocol']['coverage'][0]['group_id'] = 'wrong'
        self.assertIn('scope_mismatch', self.codes(self.check()))

    def test_new_delivery_requires_v11_but_custom_ecology_field_is_preserved(self):
        self.data['observations'][0]['fields']['soil_depth'] = reported('0-10 cm')
        before = copy.deepcopy(self.data)
        self.assertTrue(self.check()['contract_pass'])
        self.assertEqual(json.loads(self.path.read_text()), before)
        self.data['schema_version'] = '1.0'
        self.assertIn('schema_version', self.codes(self.check()))

    def test_source_hash_invalid_json_and_duplicate_keys_are_invalid_input(self):
        self.data['sources'][0]['sha256'] = '0' * 64
        self.write()
        with self.assertRaises(ValueError):
            delivery.check_delivery(self.path)
        for raw in ('{}', '{"x":1,"x":2}', '{"x":NaN}', '[]', 'not-json'):
            self.path.write_text(raw)
            out = self.root / 'invalid'
            result = self.cli(out=out)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse(out.exists())
            self.assertNotIn('Traceback', result.stderr)

    def test_tampered_source_and_missing_input_fail_without_output(self):
        source = self.root / 'source.txt'
        source.write_text('Synthetic original paper')
        self.data['sources'][0].update(path='source.txt', sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        self.write()
        self.assertTrue(delivery.check_delivery(self.path)['contract_pass'])
        source.write_text('Changed source bytes')
        out = self.root / 'tampered'
        self.assertEqual(self.cli(out=out).returncode, 2)
        self.assertFalse(out.exists())
        self.assertEqual(self.cli(path=self.root / 'absent.json', out=out).returncode, 2)
        self.assertFalse(out.exists())

    def test_malformed_nested_structure_has_clean_invalid_input_exit(self):
        self.data['observations'][0]['fields']['mean']['status'] = []
        self.write()
        result = self.cli()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        self.assertFalse((self.root / 'cli').exists())

    def test_writes_findings_exit_one_receipt_and_refuses_existing_or_symlink(self):
        self.data['observations'][0]['fields'].pop('error_type')
        self.write()
        before = self.path.read_bytes()
        out = self.root / 'cli'
        result = self.cli(out=out)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads((out / 'delivery-check.json').read_text())
        self.assertFalse(report['contract_pass'])
        payloads = {p.name: p.read_bytes() for p in out.iterdir()}
        with self.assertRaises(FileExistsError):
            delivery.write_check(self.path, out)
        link = self.root / 'broken-link'
        link.symlink_to(self.root / 'not-created')
        with self.assertRaises(FileExistsError):
            delivery.write_check(self.path, link)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(payloads, {p.name: p.read_bytes() for p in out.iterdir()})

    def test_cli_contract_pass_is_zero_and_quotes_do_not_certify_roles(self):
        # Deliberately nonsense quote is not a mechanical semantic-role test.
        self.data['observations'][0]['fields']['mean']['evidence'][0]['quote'] = 'SE median unknown unrelated'
        self.write()
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.root / 'cli/delivery-check.json').read_text())
        self.assertFalse(report['analysis_ready'])
        self.assertFalse(report['human_reviewed'])


if __name__ == '__main__':
    unittest.main()
