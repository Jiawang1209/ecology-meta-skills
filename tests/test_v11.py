import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_extraction import CLI, dataset, reported, missing


def count(value, unit='plot', scope='per treatment at final sampling'):
    field = reported(value)
    field.update(count_unit=unit, scope=scope)
    return field


def v11_dataset():
    data = dataset()
    data['schema_version'] = '1.1'
    fields = data['observations'][0]['fields']
    fields.update(design_n=count(3), sampled_n=count(3), analysed_n=missing(), n=missing())
    return data


class V11Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'extraction.json'

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)

    def validate(self, data):
        self.path.write_text(json.dumps(data), encoding='utf-8')
        return self.run_cli('validate', self.path)

    def test_init_uses_v11_and_legacy_remains_supported(self):
        self.assertEqual(self.run_cli('init', self.path, '--question', 'N effects?').returncode, 0)
        self.assertEqual(json.loads(self.path.read_text())['schema_version'], '1.1')
        self.assertEqual(self.validate(dataset()).returncode, 0)

    def test_legacy_custom_sampled_n_is_not_reinterpreted(self):
        data = dataset()
        data['observations'][0]['fields']['sampled_n'] = reported('3 plot samples')
        self.assertEqual(self.validate(data).returncode, 0)

    def test_three_count_tiers_preserve_missing_analysis_n(self):
        data = v11_dataset()
        before = copy.deepcopy(data)
        result = self.validate(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.path.read_text()), before)

    def test_v11_requires_all_count_tiers(self):
        for key in ('design_n', 'sampled_n', 'analysed_n'):
            data = v11_dataset()
            data['observations'][0]['fields'].pop(key)
            result = self.validate(data)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(key, result.stderr)

    def test_count_types_unit_and_scope_are_checked(self):
        for key in ('design_n', 'sampled_n', 'analysed_n'):
            for value in (True, 0, -1, 1.5, '3'):
                data = v11_dataset()
                data['observations'][0]['fields'][key] = count(value)
                self.assertNotEqual(self.validate(data).returncode, 0, (key, value))
        for attribute in ('count_unit', 'scope'):
            data = v11_dataset()
            data['observations'][0]['fields']['design_n'].pop(attribute)
            self.assertNotEqual(self.validate(data).returncode, 0)

    def test_legacy_n_cannot_take_design_or_sampled_n(self):
        data = v11_dataset()
        data['observations'][0]['fields']['n'] = count(3)
        self.assertNotEqual(self.validate(data).returncode, 0)
        data['observations'][0]['fields']['analysed_n'] = count(3)
        self.assertEqual(self.validate(data).returncode, 0)

    def test_comparable_analysis_count_larger_than_sample_count_warns(self):
        data = v11_dataset()
        fields = data['observations'][0]['fields']
        fields['n'] = fields['analysed_n'] = count(4)
        result = self.validate(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('analysed_n exceeds sampled_n', result.stdout)
        fields['sampled_n']['scope'] = 'different collection scope'
        result = self.validate(data)
        self.assertNotIn('analysed_n exceeds sampled_n', result.stdout)

    def test_evidence_page_is_positive_integer(self):
        for page in (0, -1, True, '2', 1.2):
            data = dataset()
            data['observations'][0]['fields']['mean']['evidence'][0]['page'] = page
            self.assertNotEqual(self.validate(data).returncode, 0)

    def test_export_count_metadata_and_compact_report(self):
        data = v11_dataset()
        for i in range(1, 11):
            obs = copy.deepcopy(data['observations'][0])
            obs['observation_id'] = 'O' + str(i + 1)
            data['observations'].append(obs)
        self.path.write_text(json.dumps(data))
        out = Path(self.tmp.name) / 'export'
        result = self.run_cli('export', self.path, '--out', out)
        self.assertEqual(result.returncode, 0, result.stderr)
        with (out / 'observations.csv').open(newline='') as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual(row['value.design_n'], '3')
        self.assertEqual(row['count_unit.design_n'], 'plot')
        self.assertEqual(row['scope.sampled_n'], 'per treatment at final sampling')
        self.assertEqual(row['value.analysed_n'], '')
        report = (out / 'review.md').read_text()
        self.assertIn('Sample-count coverage', report)
        self.assertNotIn('O1.sd:', report)
        self.assertIn('sd: not_reported', report)
        self.assertIn('11', report)
        with (out / 'evidence.csv').open(newline='') as stream:
            evidence = list(csv.DictReader(stream))
        field = next(r for r in evidence if r['record_id'] == 'O1' and r['field'] == 'design_n')
        self.assertEqual(field['count_unit'], 'plot')
        self.assertEqual(field['scope'], 'per treatment at final sampling')


if __name__ == '__main__':
    unittest.main()
