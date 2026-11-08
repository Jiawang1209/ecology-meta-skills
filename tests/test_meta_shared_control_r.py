"""Actual shared-control GLS/multilevel checks with whole-study omissions."""
import copy
import json
import math
from pathlib import Path
import unittest

import test_meta_analysis_r as base


@unittest.skipUnless(base.available(), 'Actual R/metafor library not configured')
class SharedControlRTests(unittest.TestCase):
    def setUp(self):
        self.fixture = base.RAnalysisTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.data = self.fixture.data
        self.data['schema_version'] = 2
        for c in self.data['comparisons']:
            c.update(time='last' if c['id'] != 'early1' else 'early', depth='0-10 cm', source_class='synthetic')
            for arm in ['treatment', 'control']:
                c[arm].update(unit='g/kg', unit_evidence=c['unit_evidence'])
                c[arm]['cohort']['id'] = c['id']+'_'+arm
        high = copy.deepcopy(self.data['comparisons'][0])
        high['id'] = 'high1'
        high['treatment']['cohort']['id'] = 'high1_treatment'
        high['treatment']['mean']['value'] = 14
        self.data['comparisons'].append(high)
        self.data['scenarios'][0]['comparison_ids'] = ['c1', 'high1', 'c2', 'c3']
        self.data['scenarios'][0]['dependence'] = dict(type='shared_control', rationale='Two N doses share same control plots', evidence=high['unit_evidence'])

    def run_model(self):
        self.fixture.run_r()
        return json.loads((self.fixture.base/'models/results.json').read_text())

    def test_gls_common_effect_matches_manual_inverse_covariance(self):
        result = self.run_model()
        row = next(r for r in result['models'] if r['scenario_id']=='primary' and r['method']=='FE')
        a, b, d = 1/144+1/100, 1/100, 1/196+1/100
        determinant = a*d-b*b
        weights = [(d-b)/determinant, (a-b)/determinant, 1/(1/169+1/100), 1/(1/121+1/81)]
        ys = [math.log(12/10), math.log(14/10), math.log(13/10), math.log(11/9)]
        self.assertAlmostEqual(row['estimate'], sum(w*y for w,y in zip(weights,ys))/sum(weights), places=12)
        self.assertAlmostEqual(row['se'], math.sqrt(1/sum(weights)), places=12)
        self.assertEqual(row['k'], 3)
        self.assertEqual(row['n_effects'], 4)
        self.assertEqual(row['engine'], 'rma.mv')
        import shutil, subprocess
        if shutil.which('pdftotext'):
            text = subprocess.check_output(['pdftotext',str(self.fixture.base/'models/forest.pdf'),'-'],text=True)
            self.assertIn('high1',text)

    def test_multilevel_model_df_and_whole_study_omission(self):
        result = self.run_model()
        row = next(r for r in result['models'] if r['scenario_id']=='primary' and r['method']=='REML')
        self.assertEqual(row['k'], 3)
        self.assertEqual(row['n_effects'], 4)
        self.assertEqual(row['df'], 2)
        self.assertNotEqual(row['test'], 'knha')
        omitted = next(r for r in result['leave_one_study'] if r['omitted_study']=='study1')
        self.assertEqual(omitted['k'], 2)
        self.assertEqual(omitted['n_effects'], 2)
        self.assertEqual(omitted['comparison_ids'], ['c2','c3'])

    def test_one_study_multiple_doses_keeps_individual_effects_without_pool(self):
        self.data['scenarios'] = [self.data['scenarios'][0]]
        self.data['scenarios'][0]['comparison_ids'] = ['c1','high1']
        result = self.run_model()
        self.assertEqual(len(result['models']),1)
        self.assertEqual(result['models'][0]['k'],1)
        self.assertEqual(result['models'][0]['n_effects'],2)
        self.assertEqual(result['models'][0]['status'],'single_study_correlated_effects')
        self.assertIsNone(result['models'][0]['p_value'])
        self.assertIsNone(result['models'][0]['estimate'])

    def test_reordering_effects_preserves_gls_result_and_id_alignment(self):
        first = self.run_model()
        baseline = next(r for r in first['models'] if r['scenario_id']=='primary' and r['method']=='FE')
        self.data['scenarios'][0]['comparison_ids'] = ['c3','high1','c2','c1']
        prepared = self.fixture.base/'prepared'
        # A second version, never overwrite the first prepared/model package.
        import subprocess, sys
        source = self.fixture.base/'reordered.json';source.write_text(json.dumps(self.data))
        q = subprocess.run([sys.executable,str(base.SCRIPTS/'prepare.py'),str(source),'--out',str(self.fixture.base/'reordered')], capture_output=True,text=True)
        self.assertEqual(q.returncode,0,q.stderr)
        self.fixture.run_r(self.fixture.base/'reordered',name='reordered-model')
        second = json.loads((self.fixture.base/'reordered-model/results.json').read_text())
        after = next(r for r in second['models'] if r['scenario_id']=='primary' and r['method']=='FE')
        self.assertAlmostEqual(after['estimate'],baseline['estimate'],places=12)
        self.assertEqual(after['comparison_ids'],['c3','high1','c2','c1'])


if __name__ == '__main__':
    unittest.main()
