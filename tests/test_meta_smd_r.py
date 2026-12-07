"""Actual R/metafor integration for the finite v1 Hedges g extension."""
import csv
import json
import math
import os
import shlex
import shutil
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

import test_meta_analysis_r as runtime


@unittest.skipUnless(runtime.available(), 'R/metafor/jsonlite unavailable; set ECOLOGY_META_R_LIBRARY explicitly')
class SMDRTests(unittest.TestCase):
    def assert_sensitivity_footer_gap(self, path):
        if not shutil.which('pdftotext'): return
        xml=subprocess.check_output(['pdftotext','-bbox',str(path),'-'],text=True)
        words=[w for w in ET.fromstring(xml).iter() if w.tag.endswith('word')]
        axis=next(w for w in words if w.text=="Hedges'")
        axis_bottom=float(axis.attrib['yMax'])
        footer=[w for w in words if w.text in ('Individual:','Pooled') and float(w.attrib['yMin'])>float(axis.attrib['yMin'])]
        self.assertTrue(footer,'Method footer must remain inside the PDF page')
        self.assertGreaterEqual(min(float(w.attrib['yMin']) for w in footer)-axis_bottom,6,
                                'Sensitivity effect title and method footer overlap or have insufficient separation')

    def setUp(self):
        self.fixture=runtime.RAnalysisTests();self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.data['question']['measure']='SMD'
        for c in self.fixture.data['comparisons']: c['source_class']='synthetic'

    def test_cold_moved_complete_bundle_actual_r_with_no_site_validation(self):
        base=self.fixture.base
        env=os.environ.copy();env.pop('PYTHONPATH',None)
        built=base/'bundle'
        command=[sys.executable,'-B','-S',str(runtime.ROOT/'tools/build_skill_bundle.py'),'--out',str(built)]
        result=subprocess.run(command,cwd=base,env=env,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        moved=base/'moved-bundle';shutil.move(built,moved)
        scripts=moved/'skills/ecology-meta-analysis/scripts'
        prepared=base/'prepared'
        command=[sys.executable,'-B','-S',str(scripts/'prepare.py'),str(moved/'examples/meta-analysis/smd-input.json'),'--out',str(prepared)]
        result=subprocess.run(command,cwd=base,env=env,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        before={str(p.relative_to(prepared)):p.read_bytes() for p in prepared.rglob('*') if p.is_file()}
        shutil.rmtree(moved/'examples')
        relocated=base/'relocated-prepared';shutil.move(prepared,relocated)
        python=base/'python-no-site'
        python.write_text('#!/bin/sh\nexec '+shlex.quote(sys.executable)+' -B -S "$@"\n')
        python.chmod(0o700)
        for version in ('first','replay'):
            command=[runtime.RSCRIPT,'--vanilla',str(scripts/'analyze.R'),str(relocated),str(base/version),'--python',str(python)]
            if runtime.LIBRARY:command+=['--library',runtime.LIBRARY]
            result=subprocess.run(command,cwd=base,env=env,text=True,capture_output=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(json.loads((base/'first/results.json').read_text()),json.loads((base/'replay/results.json').read_text()))
        self.assertEqual(before,{str(p.relative_to(relocated)):p.read_bytes() for p in relocated.rglob('*') if p.is_file()})

    def test_actual_escalc_models_labels_and_relocated_source_replay(self):
        prepared=self.fixture.prepare()
        moved=self.fixture.base/'moved';shutil.move(prepared,moved)
        (self.fixture.base/'synthetic.txt').unlink()
        self.fixture.run_r(moved)
        out=self.fixture.base/'models';result=json.loads((out/'results.json').read_text())
        self.assertLess(result['effect_check_max_abs_difference'],1e-12)
        self.assertEqual(result['effect_method']['name'],"Hedges' g")
        self.assertEqual(result['effect_method']['correction'],'exact_gamma')
        self.assertIn('Hedges',result['effect_definition'])
        j=8/(3*math.sqrt(3*math.pi));ys=[j,1.5*j,j]
        vs=[.5+y*y/16 for y in ys]
        fe=next(x for x in result['models'] if x['method']=='FE' and x['scenario_id']=='primary')
        self.assertAlmostEqual(fe['estimate'],sum(y/v for y,v in zip(ys,vs))/sum(1/v for v in vs),places=12)
        for model in result['models']+result['leave_one_study']:
            self.assertEqual(model['effect_measure'],"Hedges' g")
            self.assertEqual(model['effect_unit'],'dimensionless SD units')
        report=(out/'report.md').read_text();self.assertIn('Hedges',report)
        self.assertIn('native unit: g/kg',report)
        self.assertIn('homoscedastic',report)
        with (out/'models.csv').open() as f:
            self.assertEqual(next(csv.DictReader(f))['effect_measure'],"Hedges' g")
        self.assertEqual((out/'analysis-executed.R').read_bytes(),(runtime.SCRIPTS/'analyze.R').read_bytes())
        self.assertIn('metafor', (out/'sessionInfo.txt').read_text())
        self.assertTrue(result['versions']['metafor'])
        self.assert_sensitivity_footer_gap(out/'sensitivity.pdf')
        if shutil.which('pdftotext'):
            for plot in ['forest','sensitivity']:
                text=subprocess.check_output(['pdftotext',str(out/(plot+'.pdf')),'-'],text=True)
                self.assertIn('Hedges',text)
                self.assertIn('SD units',text)
                self.assertNotIn('Mean difference',text)

    def test_one_study_zero_effect_one_zero_sd_remains_descriptive(self):
        data=self.fixture.data
        data['scenarios']=[dict(id='zero',kind='sensitivity',comparison_ids=['c1'],rationale='Synthetic zero contrast')]
        c=data['comparisons'][0];c['treatment']['mean']['value']=10
        c['treatment']['error']['value']=0
        self.fixture.run_r()
        out=self.fixture.base/'models';result=json.loads((out/'results.json').read_text())
        self.assertEqual(len(result['models']),1)
        row=result['models'][0]
        self.assertEqual(row['status'],'single_study_descriptive')
        self.assertEqual(row['estimate'],0)
        self.assertEqual(result['effect_method']['correction'],'exact_gamma')
        self.assertIsNone(row['p_value'])
        self.assertFalse(result['leave_one_study'])
        index=json.loads((out/'forest-pages.json').read_text())
        self.assertEqual(index['pooled_scope'],'none')
        self.assertIn('No primary scenario',(out/'report.md').read_text())
        self.assert_sensitivity_footer_gap(out/'sensitivity.pdf')

    def test_finite_larger_n_uses_recorded_gamma_evaluation_allowance(self):
        data=self.fixture.data
        data['scenarios']=[]
        for c,n in zip(data['comparisons'][:3],(2000,4000,5000)):
            for role,mean in [('treatment',1),('control',0)]:
                c[role]['mean']['value']=mean
                c[role]['error'].update(value=1,type='SD')
                c[role]['n'].update(report_n=n,biological_n=n)
            data['scenarios'].append(dict(id='n'+str(n),kind='sensitivity',comparison_ids=[c['id']],rationale='Finite gamma-evaluation regression'))
        self.fixture.run_r()
        result=json.loads((self.fixture.base/'models/results.json').read_text())
        check=result['effect_check_numerics']
        self.assertGreater(check['max_yi_tolerance'],1e-12)
        self.assertLess(check['max_yi_tolerance'],1e-8)
        self.assertIn('gamma',check['method'])
        self.assertTrue(all(m['status']=='single_study_descriptive' for m in result['models']))

    def test_disagreement_beyond_declared_allowance_still_rejects_before_output(self):
        for c in self.fixture.data['comparisons']:
            for role in ('treatment','control'):
                c[role]['n'].update(report_n=2000,biological_n=2000)
        prepared=self.fixture.prepare()
        # Perturb the independent library result only after intact source
        # validation. A rehashed CSV tamper would be rejected even earlier.
        code=(runtime.SCRIPTS/'analyze.R').read_text()
        needle='    difference <- max('
        self.assertEqual(code.count(needle),1)
        runner=self.fixture.base/'analyze.R'
        runner.write_text(code.replace(needle,'    if (smd_mode) library_effects$yi <- library_effects$yi + 1e-5\n'+needle,1))
        shutil.copy2(runtime.SCRIPTS/'prepare.py',runner.parent/'prepare.py')
        output=self.fixture.base/'rejected'
        command=[runtime.RSCRIPT,'--vanilla',str(runner),str(prepared),str(output),'--python',sys.executable]
        if runtime.LIBRARY: command+=['--library',runtime.LIBRARY]
        result=subprocess.run(command,text=True,capture_output=True,timeout=90)
        self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('Effect sizes disagree with metafor',result.stderr)
        self.assertFalse(output.exists())


if __name__=='__main__':unittest.main()
