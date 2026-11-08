"""Shared controls are an explicit design, never inferred from equal numbers."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

import test_meta_analysis as fixtures


class SharedControlTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.PrepareTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.data = self.fixture.data
        self.data['schema_version'] = 2
        comparison = self.data['comparisons'][0]
        comparison.update(time='last sampling', depth='0-10 cm')
        ev = comparison['unit_evidence']
        for arm in ['treatment', 'control']:
            comparison[arm].update(unit='g/kg', unit_evidence=ev)
        second = copy.deepcopy(comparison)
        second['id'] = 'high'
        second['treatment']['label'] = 'high N'
        second['treatment']['cohort']['id'] = 'N_high'
        second['treatment']['mean']['value'] = 14
        self.data['comparisons'].append(second)
        self.data['scenarios'][0].update(comparison_ids=['a', 'high'],
            dependence=dict(type='shared_control', rationale='Separate independent treatment plots share this same control sample', evidence=ev))

    def prepare(self, data=None, ok=True, out='prepared'):
        return self.fixture.run_prepare(self.data if data is None else data, ok=ok, out=out)

    def covariance(self):
        with (self.root / 'prepared/covariance.csv').open() as f:
            return {(r['row_id'], r['col_id']): float(r['covariance']) for r in csv.DictReader(f)}

    def test_rom_shared_control_covariance_and_diagonals(self):
        self.prepare()
        matrix = self.covariance()
        self.assertAlmostEqual(matrix['a', 'a'], 1/144+1/100, places=14)
        self.assertAlmostEqual(matrix['high', 'high'], 1/196+1/100, places=14)
        self.assertAlmostEqual(matrix['a', 'high'], .01, places=14)
        self.assertEqual(matrix['a', 'high'], matrix['high', 'a'])
        self.assertTrue((self.root / 'prepared/conversions.json').is_file())

    def test_md_covariance_and_effect_identity_order(self):
        self.data['question']['measure'] = 'MD'
        self.data['scenarios'][0]['comparison_ids'].reverse()
        self.prepare()
        matrix = self.covariance()
        self.assertEqual(matrix['a', 'high'], 1)
        self.assertEqual(matrix['a', 'a'], 2)
        with (self.root / 'prepared/effects.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r['comparison_id'] for r in rows], ['high', 'a'])
        self.assertEqual([float(r['yi']) for r in rows], [4, 2])

    def test_explicit_dependency_and_control_identity_required(self):
        data = copy.deepcopy(self.data)
        del data['scenarios'][0]['dependence']
        self.prepare(data, ok=False)
        for update in [dict(type='paired'), dict(evidence={}), dict(rationale='')]:
            data = copy.deepcopy(self.data)
            data['scenarios'][0]['dependence'].update(update)
            self.prepare(data, ok=False)
        data = copy.deepcopy(self.data)
        data['comparisons'][1]['control']['cohort']['id'] = 'other_control'
        self.prepare(data, ok=False)

    def test_cohort_reuse_time_depth_and_control_conflicts_reject(self):
        for key, value in [('time', 'earlier'), ('depth', '10-20 cm')]:
            data = copy.deepcopy(self.data)
            data['comparisons'][1][key] = value
            self.prepare(data, ok=False)
        data = copy.deepcopy(self.data)
        data['comparisons'][1]['treatment']['cohort']['id'] = data['comparisons'][0]['treatment']['cohort']['id']
        self.prepare(data, ok=False)
        for section, field, value in [('mean', 'value', 11), ('error', 'value', 3), ('n', 'biological_n', 5)]:
            data = copy.deepcopy(self.data)
            data['comparisons'][1]['control'][section][field] = value
            self.prepare(data, ok=False)

    def test_cross_study_cohort_collision_rejects(self):
        self.data['comparisons'][1]['study_id'] = 'other_study'
        self.prepare(ok=False)

    def test_se_and_same_basis_unit_conversion_matches_native_ratio(self):
        for comparison in self.data['comparisons']:
            for arm in ['treatment', 'control']:
                group = comparison[arm]
                group['mean']['value'] /= 10
                group['error'].update(value=.1, type='SE')
                group.update(unit='%', normalization=dict(source_basis='original soil mass, unspecified dry/fresh',
                    target_basis='original soil mass, unspecified dry/fresh', rationale='Same source mass fraction, percent times ten to g/kg'))
        self.prepare()
        self.assertAlmostEqual(self.covariance()['a', 'high'], .01)
        with (self.root / 'prepared/effects.csv').open() as f:
            row = next(csv.DictReader(f))
        self.assertEqual(float(row['treatment_mean']), 12)
        self.assertEqual(float(row['treatment_sd']), 2)
        original = json.loads((self.root / 'prepared/input.json').read_text())
        self.assertEqual(original['comparisons'][0]['treatment']['unit'], '%')

    def test_zero_treatment_variance_singular_v_is_rejected(self):
        for comparison in self.data['comparisons']:
            comparison['treatment']['error']['value'] = 0
        self.prepare(ok=False)

    def test_scaled_rank_one_covariance_is_rejected_despite_cholesky_roundoff(self):
        self.data['question']['unit'] = 'g/kg'
        for c in self.data['comparisons']:
            for arm in ['treatment', 'control']:
                c[arm]['mean']['value'] = 2000
                c[arm]['error'].update(type='SE', value=0 if arm=='treatment' else 300)
                c[arm]['n'].update(report_n=9, biological_n=9)
                c[arm].update(unit='mg/kg', normalization=dict(source_basis='same soil mass',target_basis='same soil mass',rationale='mg/kg to g/kg'))
        self.prepare(ok=False)

    def test_one_zero_treatment_variance_can_still_be_positive_definite(self):
        self.data['comparisons'][0]['treatment']['error']['value'] = 0
        self.prepare()
        matrix = self.covariance()
        self.assertGreater(matrix['a','a']*matrix['high','high']-matrix['a','high']**2,0)

    def test_v1_keeps_rejection_and_exact_previous_outputs(self):
        self.data['schema_version'] = 1
        self.prepare(ok=False)

    def test_covariance_rehashed_tampering_fails_recomputation(self):
        self.prepare()
        p = self.root / 'prepared'
        source = p / 'covariance.csv'
        source.write_text(source.read_text().replace('0.01', '0.02'))
        manifest = json.loads((p / 'manifest.json').read_text())
        manifest['files']['covariance.csv'] = hashlib.sha256(source.read_bytes()).hexdigest()
        (p / 'manifest.json').write_text(json.dumps(manifest))
        r = subprocess.run([sys.executable, str(fixtures.SCRIPT), 'validate', str(p)], capture_output=True)
        self.assertNotEqual(r.returncode, 0)

    def test_malformed_n_is_controlled_input_error(self):
        self.data['comparisons'][0]['treatment']['n'] = None
        result = self.prepare(ok=False)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
