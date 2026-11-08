"""Real R integration checks; optional packages are explicit test dependencies."""
import copy
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-meta-analysis/scripts'
RSCRIPT = os.environ.get('ECOLOGY_META_RSCRIPT', '/usr/local/bin/Rscript')
LIBRARY = os.environ.get('ECOLOGY_META_R_LIBRARY', '')


def available():
    if not Path(RSCRIPT).is_file():
        return False
    env = os.environ.copy()
    env['R_LIBS_USER'] = LIBRARY
    r = subprocess.run([RSCRIPT, '--vanilla', '-e',
                        'quit(status=if(requireNamespace("metafor",quietly=TRUE)&&requireNamespace("jsonlite",quietly=TRUE))0 else 1)'],
                       env=env, capture_output=True, timeout=30)
    return r.returncode == 0


@unittest.skipUnless(available(), 'R/metafor/jsonlite unavailable; set ECOLOGY_META_R_LIBRARY explicitly')
class RAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        source = self.base / 'synthetic.txt'
        source.write_text('SYNTHETIC: independent plots, SOC g/kg, group SD=2, biological n=4.\n')
        ev = dict(source_id='s', locator='line 1', quote=source.read_text().strip())

        def arm(label, mean):
            return dict(label=label, cohort=dict(id=label, statement='Same independent plots for mean, SD and n'),
                        mean=dict(value=mean, evidence=ev), error=dict(value=2, type='SD', evidence=ev),
                        n=dict(status='reported', report_n=4, biological_n=4, adopted_n=None, evidence=ev))

        comparisons = [dict(id='c'+str(i), study_id='study'+str(i), design='independent_groups',
                            outcome='SOC', unit='g/kg', unit_evidence=ev,
                            treatment=arm('N', t), control=arm('control', c))
                       for i, (t, c) in enumerate([(12, 10), (13, 10), (11, 9)], 1)]
        alternative = copy.deepcopy(comparisons[0])
        alternative['id'] = 'early1'
        alternative['treatment']['mean']['value'] = 11
        comparisons.append(alternative)
        self.data = dict(schema_version=1,
                         question=dict(text='Synthetic SOC example', outcome='SOC', unit='g/kg', measure='ROM'),
                         sources=[dict(id='s', path=source.name, sha256=hashlib.sha256(source.read_bytes()).hexdigest())],
                         comparisons=comparisons,
                         scenarios=[dict(id='primary', kind='primary', comparison_ids=['c1', 'c2', 'c3'], rationale='Latest occasion'),
                                    dict(id='early', kind='sensitivity', comparison_ids=['early1', 'c2', 'c3'], rationale='Earlier occasion')])

    def prepare(self):
        source = self.base / 'input.json'
        source.write_text(json.dumps(self.data))
        r = subprocess.run([sys.executable, str(SCRIPTS / 'prepare.py'), str(source), '--out', str(self.base / 'prepared')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return self.base / 'prepared'

    def run_r(self, prepared=None, name='models', ok=True):
        prepared = prepared or self.prepare()
        command = [RSCRIPT, '--vanilla', str(SCRIPTS / 'analyze.R'), str(prepared), str(self.base / name),
                   '--python', sys.executable]
        if LIBRARY:
            command += ['--library', LIBRARY]
        r = subprocess.run(command, capture_output=True, text=True, timeout=90)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        else:
            self.assertNotEqual(r.returncode, 0)
        return r

    def test_actual_effect_check_models_and_code_generated_figures(self):
        self.run_r()
        out = self.base / 'models'
        result = json.loads((out / 'results.json').read_text())
        main = next(x for x in result['models'] if x['scenario_id'] == 'primary' and x['method'] == 'REML')
        self.assertEqual(main['status'], 'pooled')
        self.assertEqual(main['k'], 3)
        self.assertEqual(main['test'], 'knha')
        self.assertEqual(main['df'], 2)
        self.assertEqual(main['comparison_ids'], ['c1', 'c2', 'c3'])
        self.assertGreater(main['ci_upper'], main['ci_lower'])
        self.assertLess(result['effect_check_max_abs_difference'], 1e-12)
        for name in ['forest.png', 'forest.pdf', 'sensitivity.png', 'sensitivity.pdf', 'models.csv', 'leave-one-study.csv', 'sessionInfo.txt', 'analysis-executed.R']:
            self.assertGreater((out / name).stat().st_size, 20, name)
        self.assertEqual((out / 'forest.png').read_bytes()[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual((out / 'forest.pdf').read_bytes()[:5], b'%PDF-')
        self.assertFalse((out / 'funnel.png').exists())

    def test_common_effect_matches_independent_weighted_calculation(self):
        self.run_r()
        result = json.loads((self.base / 'models/results.json').read_text())
        model = next(x for x in result['models'] if x['scenario_id'] == 'primary' and x['method'] == 'FE')
        ys = [math.log(12/10), math.log(13/10), math.log(11/9)]
        vs = [1/144+1/100, 1/169+1/100, 1/121+1/81]
        estimate = sum(y/v for y, v in zip(ys, vs))/sum(1/v for v in vs)
        self.assertAlmostEqual(model['estimate'], estimate, places=12)
        self.assertAlmostEqual(model['se'], math.sqrt(1/sum(1/v for v in vs)), places=12)

    def test_two_study_leave_out_is_individual_not_pooled(self):
        self.data['scenarios'] = [dict(id='primary', kind='primary', comparison_ids=['c1', 'c2'], rationale='Two independent studies')]
        self.run_r()
        result = json.loads((self.base / 'models/results.json').read_text())
        self.assertTrue(any('two' in x.lower() or 'small' in x.lower() for x in result['warnings']))
        self.assertEqual(len(result['leave_one_study']), 2)
        for row in result['leave_one_study']:
            self.assertEqual(row['status'], 'single_study_descriptive')
            self.assertEqual(row['k'], 1)
            self.assertIsNone(row['p_value'])

    def test_single_study_has_no_pooled_label_and_empty_leave_out_has_reason(self):
        self.data['scenarios'] = [dict(id='primary', kind='primary', comparison_ids=['c1'], rationale='Single-study presentation')]
        self.run_r()
        result = json.loads((self.base / 'models/results.json').read_text())
        self.assertEqual(len(result['models']), 1)
        self.assertEqual(result['models'][0]['method'], 'none')
        self.assertIsNone(result['models'][0]['df'])
        self.assertEqual(result['leave_one_study'][0]['status'], 'not_estimable')
        self.assertTrue(result['leave_one_study'][0]['reason'])
        if shutil.which('pdftotext'):
            text = subprocess.check_output(['pdftotext', str(self.base / 'models/sensitivity.pdf'), '-'], text=True)
            self.assertIn('Individual', text)
            self.assertNotIn('/ REML', text)

    def test_numeric_looking_and_na_identifiers_remain_exact_strings(self):
        self.data['comparisons'][0].update(id='001', study_id='001')
        self.data['comparisons'][1].update(id='002', study_id='002')
        self.data['scenarios'] = [dict(id='001', kind='primary', comparison_ids=['001', '002'], rationale='Leading zeros are identifiers'),
                                  dict(id='NA', kind='sensitivity', comparison_ids=['001', '002'], rationale='Literal NA is a valid scenario id')]
        self.run_r()
        result = json.loads((self.base / 'models/results.json').read_text())
        for row in result['models']:
            self.assertEqual(row['k'], 2)
            self.assertEqual(row['status'], 'pooled')
            self.assertIn(row['scenario_id'], ['001', 'NA'])
            self.assertEqual(row['comparison_ids'], ['001', '002'])
            self.assertEqual(row['study_ids'], ['001', '002'])

    def test_declared_analysis_assumptions_follow_results(self):
        self.data['comparisons'][0]['assumptions'] = ['Same source soil-mass basis within this contrast']
        self.data['comparisons'][0]['risks'] = ['SOC dry/fresh basis remains unknown']
        for comparison in self.data['comparisons']:
            comparison['source_class'] = 'synthetic'
        self.run_r()
        result = json.loads((self.base / 'models/results.json').read_text())
        context = next(row for row in result['analyst_context'] if row['comparison_id'] == 'c1')
        self.assertEqual(context['assumptions'], ['Same source soil-mass basis within this contrast'])
        self.assertIn('SOC dry/fresh basis remains unknown', (self.base / 'models/report.md').read_text())
        self.assertTrue(result['synthetic_demonstration'])
        if shutil.which('pdftotext'):
            text = subprocess.check_output(['pdftotext', str(self.base / 'models/forest.pdf'), '-'], text=True)
            self.assertIn('SYNTHETIC DEMONSTRATION', text)

    def test_corruption_rejected_without_creating_model_output(self):
        prepared = self.prepare()
        with (prepared / 'effects.csv').open('a') as f:
            f.write('bad row\n')
        r = self.run_r(prepared, ok=False)
        self.assertIn('valid', (r.stdout + r.stderr).lower())
        self.assertFalse((self.base / 'models').exists())

    def test_relocated_package_and_overwrite_refusal(self):
        prepared = self.prepare()
        moved = self.base / 'moved'
        shutil.move(prepared, moved)
        (self.base / 'synthetic.txt').unlink()
        self.run_r(moved)
        before = (self.base / 'models/results.json').read_bytes()
        self.run_r(moved, ok=False)
        self.assertEqual(before, (self.base / 'models/results.json').read_bytes())

    def test_competing_empty_output_directory_is_not_replaced(self):
        prepared = self.prepare()
        code = (SCRIPTS / 'analyze.R').read_text()
        # Inject a competing creator precisely after the final existence result.
        instrument = '''
original_dir_exists <- base::dir.exists
output_checks <- 0L
dir.exists <- function(...) {
  paths <- list(...)
  exists <- original_dir_exists(...)
  if (length(paths) == 1L && identical(paths[[1]], commandArgs(TRUE)[2])) {
    output_checks <<- output_checks + 1L
    if (output_checks == 2L && !exists) {
      dir.create(paths[[1]])
      writeLines("created", paste0(paths[[1]], "-race-created.txt"))
      return(FALSE)
    }
  }
  exists
}
'''
        runner = self.base / 'analyze.R'
        runner.write_text(instrument + code)
        shutil.copy2(SCRIPTS / 'prepare.py', self.base / 'prepare.py')
        output = self.base / 'raced'
        command = [RSCRIPT, '--vanilla', str(runner), str(prepared), str(output), '--python', sys.executable]
        if LIBRARY:
            command += ['--library', LIBRARY]
        result = subprocess.run(command, capture_output=True, text=True, timeout=90)
        self.assertTrue((self.base / 'raced-race-created.txt').is_file())
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(output.is_dir())
        self.assertEqual(list(output.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
