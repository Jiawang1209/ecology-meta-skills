"""Actual R checks for evidenced blocks and declared correlation sensitivities."""
import copy
import csv
import hashlib
import io
import json
import math
import statistics
import shutil
import subprocess
import sys
import unittest

import test_meta_analysis_r as base

RAW = {'C': [9, 11, 10, 13, 12], 'T1': [11, 14, 12, 14, 15],
       'T2': [14, 16, 15, 16, 17]}


def sample_cov(x, y):
    return sum((a-statistics.mean(x))*(b-statistics.mean(y)) for a, b in zip(x, y))/(len(x)-1)


@unittest.skipUnless(base.available(), 'Actual R/metafor library not configured')
class DesignVarianceRTests(unittest.TestCase):
    def setUp(self):
        self.f = base.RAnalysisTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        source = self.f.base/'synthetic.txt'
        source.write_text('SYNTHETIC: five independently matched biological blocks; '
                          'C=9,11,10,13,12; T1=11,14,12,14,15; T2=14,16,15,16,17. '
                          'Separate independent trial: C2 mean10 SD2 n4; T3 mean13 SD2 n4.\n')
        self.ev = dict(source_id='s', locator='line 1', quote=source.read_text().strip())
        self.f.data['sources'][0]['sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
        self.configure()

    def configure(self, measure='ROM', method='matched_blocks', rho=.5, two_studies=True):
        def arm(a, values=None):
            return dict(label=a, cohort=dict(id=a, statement='Source matched biological plot means within independent blocks'),
                        mean=dict(value=statistics.mean(values) if values else (13 if a=='T3' else 10), evidence=self.ev),
                        error=dict(type='SD', value=statistics.stdev(values) if values else 2, evidence=self.ev),
                        n=dict(status='reported', report_n=5 if values else 4, biological_n=5 if values else 4,
                               adopted_n=None, evidence=self.ev), unit='g/kg', unit_evidence=self.ev)
        def comparison(cid, study, treatment, control, blocked):
            return dict(id=cid, study_id=study, design='blocked_groups' if blocked else 'independent_groups',
                        outcome='SOC', unit='g/kg', unit_evidence=self.ev, treatment=treatment, control=control,
                        time='last', depth='0-10 cm', source_class='synthetic')
        comparisons = [comparison('a', 'study1', arm('T1', RAW['T1']), arm('C', RAW['C']), True),
                       comparison('high', 'study1', arm('T2', RAW['T2']), arm('C', RAW['C']), True)]
        if two_studies:
            comparisons.append(comparison('other', 'study2', arm('T3'), arm('C2'), False))
        kind = 'primary' if method=='matched_blocks' else 'sensitivity'
        comparisons[0]['adoption'] = dict(role=kind, basis='Source supports the declared biological allocation interpretation',
            source_design='Complete matched blocks' if method=='matched_blocks' else 'Block matching unavailable',
            interpretation='Matched block covariance' if method=='matched_blocks' else 'Assumed correlation, not source covariance',
            evidence=self.ev, assumptions=['Blocks are independent biological units'],
            risks=['Finite source and small independent-study count'], known_invalid_replication=False)
        design = dict(type=method, study_id='study1', time='last', depth='0-10 cm', arm_ids=list(RAW),
                      rationale='Prespecified biological block variance calculation', evidence=self.ev)
        if method=='matched_blocks':
            design.update(unit='g/kg', blocks=[dict(id='b'+str(i+1), values={a:v[i] for a,v in RAW.items()}, evidence=self.ev)
                                              for i in range(5)])
        else:
            design['rho'] = rho
        self.f.data.update(schema_version=2, question=dict(text='Synthetic design-variance check', outcome='SOC',unit='g/kg',measure=measure),
            comparisons=comparisons, scenarios=[dict(id='selected',kind=kind,comparison_ids=[c['id'] for c in comparisons],
            rationale='Declared matched source design or correlation sensitivity',
            dependence=dict(type='shared_control',rationale='One common same-time C',evidence=self.ev),sampling_designs=[design])])
        self.measure, self.method, self.rho = measure, method, rho

    def expected(self):
        arms=list(RAW); means=[statistics.mean(RAW[a]) for a in arms]
        if self.method=='matched_blocks':
            S=[[sample_cov(RAW[a],RAW[b])/5 for b in arms] for a in arms]
        else:
            S=[[statistics.stdev(RAW[a])*statistics.stdev(RAW[b])/5*(1 if a==b else self.rho)
                for b in arms] for a in arms]
        J=[]
        for t in ['T1','T2']:
            row=[0.0]*3;row[0]=-1/means[0] if self.measure=='ROM' else -1
            row[arms.index(t)]=1/means[arms.index(t)] if self.measure=='ROM' else 1;J.append(row)
        return [[sum(J[i][a]*S[a][b]*J[j][b] for a in range(3) for b in range(3)) for j in range(2)] for i in range(2)]

    def run_model(self, name='models', prepared=None):
        self.f.run_r(prepared=prepared,name=name)
        return json.loads((self.f.base/name/'results.json').read_text())

    def covariance(self, prepared='prepared'):
        with (self.f.base/prepared/'covariance.csv').open() as f:
            return {(r['row_id'],r['col_id']):float(r['covariance']) for r in csv.DictReader(f)}

    def scaled_input(self, scale, measure='MD'):
        self.configure(measure=measure,two_studies=False)
        scaled={a:[value*scale for value in values] for a,values in RAW.items()}
        for c in self.f.data['comparisons']:
            for role in ['treatment','control']:
                values=scaled[c[role]['cohort']['id']]
                c[role]['mean']['value']=statistics.mean(values)
                c[role]['error']['value']=statistics.stdev(values)
        for design in self.f.data['scenarios'][0]['sampling_designs']:
            for block in design['blocks']:
                block['values']={a:v*scale for a,v in block['values'].items()}

    def secondary_r_refuses(self, change, scale=1e-7, measure='MD'):
        self.scaled_input(scale,measure);prepared=self.f.prepare()
        # Deliberately isolate the R secondary check. The canonical runner still
        # uses real deterministic Python replay; only this disposable copy stubs it.
        stub=self.f.base/'secondary-check-test-copy';stub.mkdir()
        shutil.copyfile(base.SCRIPTS/'analyze.R',stub/'analyze.R')
        (stub/'prepare.py').write_text('print("TEST ONLY: upstream replay stubbed to isolate R secondary validation")\n')
        audit_path=prepared/'design-audit.json';audit=json.loads(audit_path.read_text());record=audit['records'][0]
        if change=='S':
            record['mean_covariance']=[[value if i==j else 0 for j,value in enumerate(row)]
                                       for i,row in enumerate(record['mean_covariance'])]
        elif change=='J':record['jacobian'][0][0]=0
        elif change=='means':record['means']=[0]*len(record['means'])
        elif change in ('V','vi'):
            files=[('effects.csv','vi')]+([('covariance.csv','covariance')] if change=='V' else [])
            for file,field in files:
                with (prepared/file).open() as f:rows=list(csv.DictReader(f))
                buf=io.StringIO();writer=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader()
                for row in rows:row[field]=str(float(row[field])*100)
                writer.writerows(rows);(prepared/file).write_text(buf.getvalue())
        else:self.fail('Unknown test mutation')
        audit_path.write_text(json.dumps(audit))
        command=[base.RSCRIPT,'--vanilla',str(stub/'analyze.R'),str(prepared),str(self.f.base/'secondary-model'),
                 '--python',sys.executable]
        if base.LIBRARY:command+=['--library',base.LIBRARY]
        q=subprocess.run(command,capture_output=True,text=True,timeout=90)
        self.assertNotEqual(q.returncode,0,q.stdout+q.stderr)
        self.assertIn('Design audit disagrees with R',q.stderr)
        self.assertFalse((self.f.base/'secondary-model').exists())

    def test_legitimate_tiny_unit_scaled_matched_md_passes_real_replay_and_r(self):
        self.scaled_input(1e-7)
        result=self.run_model()
        self.assertEqual(result['models'][0]['status'],'single_study_correlated_effects')
        self.assertLess(result['variance_check_max_abs_difference'],1e-25)

    def test_legitimate_constant_control_keeps_exact_zero_arm_covariance_row(self):
        self.configure(measure='MD',two_studies=False)
        for c in self.f.data['comparisons']:c['control']['error']['value']=0
        for block in self.f.data['scenarios'][0]['sampling_designs'][0]['blocks']:block['values']['C']=11
        result=self.run_model()
        S=result['sampling_design_audit']['records'][0]['mean_covariance']
        self.assertEqual(S[0],[0,0,0])
        self.assertEqual(result['models'][0]['status'],'single_study_correlated_effects')

    def test_secondary_r_rejects_zeroed_tiny_mean_covariance_offdiagonals(self):
        self.secondary_r_refuses('S')

    def test_secondary_r_rejects_tiny_full_v_and_variance_inflated_together(self):
        self.secondary_r_refuses('V')

    def test_secondary_r_rejects_tiny_adjusted_vi_without_changing_full_v(self):
        self.secondary_r_refuses('vi')

    def test_secondary_r_rejects_zeroed_jacobian_after_large_rom_unit_scaling(self):
        self.secondary_r_refuses('J',scale=1e15,measure='ROM')

    def test_secondary_r_rejects_zeroed_nonzero_tiny_arm_means(self):
        self.secondary_r_refuses('means',scale=1e-15)

    def assert_direct_fit(self, result):
        V=self.expected(); a,b,d=V[0][0],V[0][1],V[1][1];det=a*d-b*b
        weights=[(d-b)/det,(a-b)/det,1/(4/4/13**2+4/4/10**2) if self.measure=='ROM' else .5]
        ys=[math.log(13.2/11),math.log(15.6/11),math.log(13/10)] if self.measure=='ROM' else [
            statistics.mean(RAW[t])-statistics.mean(RAW['C']) for t in ['T1','T2']]+[3]
        fe=next(x for x in result['models'] if x['method']=='FE')
        self.assertAlmostEqual(fe['estimate'],sum(w*y for w,y in zip(weights,ys))/sum(weights),places=11)
        self.assertAlmostEqual(fe['se'],math.sqrt(1/sum(weights)),places=11)
        # A direct independent metafor call with the known covariance, not the audit matrix.
        matrix=[[a,b,0],[b,d,0],[0,0,1/169+1/100 if self.measure=='ROM' else 2]]
        lib='.libPaths(c('+json.dumps(base.LIBRARY)+',.libPaths()));' if base.LIBRARY else ''
        code=lib+'suppressPackageStartupMessages(library(metafor));library(jsonlite);'+\
            'd<-data.frame(yi=c('+','.join(map(str,ys))+'),study_id=c("s1","s1","s2"),comparison_id=c("a","high","other"));'+\
            'V<-matrix(c('+','.join(str(x) for r in matrix for x in r)+'),3,3,byrow=TRUE);'+\
            'm<-rma.mv(yi,V,random=~1|study_id/comparison_id,data=d,method="REML",test="t",dfs=1);'+\
            'cat(toJSON(list(estimate=as.numeric(m$b),se=m$se,ci_lower=m$ci.lb,ci_upper=m$ci.ub,p_value=m$pval),auto_unbox=TRUE,digits=NA))'
        q=subprocess.run([base.RSCRIPT,'--vanilla','-e',code],capture_output=True,text=True,timeout=90)
        self.assertEqual(q.returncode,0,q.stderr)
        direct=json.loads(q.stdout);main=next(x for x in result['models'] if x['method']=='REML')
        # REML optimization can magnify last-bit differences in an independently
        # assembled covariance; GLS arithmetic above retains the tighter check.
        for field,value in direct.items():
            self.assertTrue(math.isclose(main[field],value,rel_tol=1e-9,abs_tol=1e-7),
                            '%s: runner=%r; independent R=%r' % (field,main[field],value))
        self.assertEqual((main['k'],main['n_effects'],main['df']),(2,3,1))
        self.assertEqual(main['test'],'t_study_df')
        if self.method=='matched_blocks':
            self.assertEqual(len(result['leave_one_study']),2)
            omitted_first=next(x for x in result['leave_one_study'] if x['omitted_study']=='study1')
            self.assertEqual(omitted_first['comparison_ids'],['other'])
            self.assertEqual(omitted_first['status'],'single_study_descriptive')
            self.assertIsNone(omitted_first['p_value'])
            omitted_second=next(x for x in result['leave_one_study'] if x['omitted_study']=='study2')
            self.assertEqual(omitted_second['comparison_ids'],['a','high'])
            self.assertEqual((omitted_second['k'],omitted_second['n_effects']),(1,2))
            self.assertEqual(omitted_second['status'],'single_study_correlated_effects')
            self.assertIsNone(omitted_second['estimate']);self.assertIsNone(omitted_second['p_value'])

    def test_matched_md_full_covariance_gls_direct_r_and_adoption(self):
        self.configure(measure='MD')
        result=self.run_model();V=self.expected();cov=self.covariance()
        for i,a in enumerate(['a','high']):
            for j,b in enumerate(['a','high']): self.assertAlmostEqual(cov[a,b],V[i][j],places=13)
        self.assert_direct_fit(result)
        self.assertIn('sampling_design_audit',result)
        self.assertLess(result['variance_check_max_abs_difference'],1e-12)
        self.assertIn('design-adjusted',result['effect_definition'])
        self.assertEqual(result['analyst_context'][0]['adoption'],self.f.data['comparisons'][0]['adoption'])
        report=(self.f.base/'models/report.md').read_text()
        self.assertIn('matched_blocks',report);self.assertIn('Complete matched blocks',report)
        self.assertIn('Source supports the declared biological allocation interpretation',report)

    def test_matched_rom_full_covariance_direct_r_and_reordered_ids(self):
        first=self.run_model();self.assert_direct_fit(first)
        self.f.data['scenarios'][0]['comparison_ids']=['other','high','a']
        self.f.data['scenarios'][0]['sampling_designs'][0]['arm_ids']=['T2','C','T1']
        source=self.f.base/'reordered.json';source.write_text(json.dumps(self.f.data))
        q=subprocess.run([sys.executable,str(base.SCRIPTS/'prepare.py'),str(source),'--out',str(self.f.base/'reordered')],capture_output=True,text=True)
        self.assertEqual(q.returncode,0,q.stderr)
        second=self.run_model(name='reordered-model',prepared=self.f.base/'reordered')
        for method in ['REML','FE']:
            before=next(x for x in first['models'] if x['method']==method);after=next(x for x in second['models'] if x['method']==method)
            self.assertAlmostEqual(before['estimate'],after['estimate'],places=10)
            self.assertAlmostEqual(before['se'],after['se'],places=10)
            self.assertEqual(after['comparison_ids'],['other','high','a'])

    def test_assumed_rho_half_adjustment_is_labelled_and_not_primary(self):
        self.configure(method='assumed_block_correlation',rho=.5)
        result=self.run_model();self.assert_direct_fit(result)
        record=result['sampling_design_audit']['records'][0]
        self.assertEqual(record['method'],'assumed_block_correlation');self.assertEqual(record['rho'],.5)
        report=(self.f.base/'models/report.md').read_text()
        self.assertIn('rho=0.5',report);self.assertIn('not source-estimated',report)
        self.assertTrue(any('No primary' in w for w in result['warnings']))

    def test_rho_zero_limit_retains_original_arm_statistics_and_old_v2_fit(self):
        self.configure(method='assumed_block_correlation',rho=0)
        adjusted=self.run_model();original=copy.deepcopy(self.f.data)
        del original['scenarios'][0]['sampling_designs']
        for c in original['comparisons']:
            c['design']='independent_groups';c.pop('adoption',None)
        source=self.f.base/'old.json';source.write_text(json.dumps(original))
        q=subprocess.run([sys.executable,str(base.SCRIPTS/'prepare.py'),str(source),'--out',str(self.f.base/'old')],capture_output=True,text=True)
        self.assertEqual(q.returncode,0,q.stderr)
        old=self.run_model(name='old-model',prepared=self.f.base/'old')
        for a,b in zip(adjusted['models'],old['models']):
            for field in ['estimate','se','ci_lower','ci_upper']:self.assertAlmostEqual(a[field],b[field],places=11)
        with (self.f.base/'prepared/effects.csv').open() as f: changed=list(csv.DictReader(f))
        with (self.f.base/'old/effects.csv').open() as f: baseline=list(csv.DictReader(f))
        for a,b in zip(changed,baseline):
            for field in a:
                if field in ('yi','vi'): self.assertAlmostEqual(float(a[field]),float(b[field]),places=13)
                else: self.assertEqual(a[field],b[field],field)

    def test_one_primary_study_with_correlated_effects_is_not_pooled_and_loo_is_zero(self):
        self.configure(two_studies=False)
        result=self.run_model();self.assertEqual(len(result['models']),1)
        row=result['models'][0];self.assertEqual((row['k'],row['n_effects']),(1,2))
        self.assertIsNone(row['estimate']);self.assertIsNone(row['p_value'])
        loo=result['leave_one_study'][0];self.assertEqual(loo['k'],0)
        self.assertEqual(loo['status'],'not_estimable');self.assertTrue(loo['reason'])

    def test_adoption_only_three_primary_contrasts_keep_legacy_variance_and_one_study(self):
        self.configure(two_studies=False)
        del self.f.data['scenarios'][0]['sampling_designs']
        for c in self.f.data['comparisons']:c['design']='independent_groups'
        third=copy.deepcopy(self.f.data['comparisons'][1]);third['id']='highest'
        third['treatment']['cohort']['id']='T4';third['treatment']['label']='T4'
        third['treatment']['mean']['value']=17
        self.f.data['comparisons'].append(third)
        self.f.data['scenarios'][0]['comparison_ids'].append('highest')
        result=self.run_model();row=result['models'][0]
        self.assertEqual((row['k'],row['n_effects'],row['status']),(1,3,'single_study_correlated_effects'))
        self.assertIsNone(row['estimate']);self.assertNotIn('sampling_design_audit',result)
        self.assertIn('LS independent-group',result['effect_definition'])
        self.assertEqual(result['analyst_context'][0]['adoption']['role'],'primary')
        self.assertEqual(result['leave_one_study'][0]['k'],0)

    def test_rehashed_unsafe_audit_is_rejected_before_output(self):
        prepared=self.f.prepare();p=prepared/'design-audit.json'
        audit=json.loads(p.read_text());audit['records'][0]['jacobian'][0][0]=0
        p.write_text(json.dumps(audit));manifest=json.loads((prepared/'manifest.json').read_text())
        manifest['files']['design-audit.json']=hashlib.sha256(p.read_bytes()).hexdigest()
        (prepared/'manifest.json').write_text(json.dumps(manifest))
        q=self.f.run_r(prepared=prepared,ok=False)
        self.assertIn('recomputed output mismatch',q.stderr)
        self.assertFalse((self.f.base/'models').exists())


if __name__=='__main__': unittest.main()
