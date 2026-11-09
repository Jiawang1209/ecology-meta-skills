"""Synthetic evidence, adoption decisions and finite blocked-arm covariance."""
import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import unittest

import test_meta_shared_control as fixtures

RAW = {'control': [9, 11, 10, 13, 12], 'N': [11, 14, 12, 14, 15], 'N_high': [14, 16, 15, 16, 17]}
OLD_HASHES = {'effects.csv': '6e6ef5135cbd1dd9567d0af65c3e8661ced8b22c0741ee51f9bbf88d4808f4c8',
'decisions.csv': 'b33dc4187244d5a62d3263e76135f7c88485b490d44b544b9a6097e1ff9e9b46',
'analysis.json': '7fbcde582515924322c1d2d570a0a3ba34e3731023d36a8d5d955cd04347b206',
'covariance.csv': '4d6132a0baec843923c90e81c195664ea455563d43767d6eee8d870c27dae7b7',
'conversions.json': 'b341b3bb5eb59a7a39f2c3c6baea3ff1e49210ec32fe7160a537331340244822'}


def sample_covariance(x,y):
    return sum((a-statistics.mean(x))*(b-statistics.mean(y)) for a,b in zip(x,y))/(len(x)-1)


class DesignVarianceTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.SharedControlTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.data, self.root = self.f.data, self.f.root
        self.ev = copy.deepcopy(self.data['comparisons'][0]['unit_evidence'])

    def prepare(self, ok=True, out='prepared'):
        return self.f.prepare(self.data, ok=ok, out=out)

    def record(self):
        return json.loads((self.root/'prepared/design-audit.json').read_text())['records'][0]

    def adoption(self, role='primary'):
        return dict(role=role,basis='Separate biological N plots are a supported analysis interpretation.',evidence=self.ev,
                    source_design='Random plots, unknown block matching',interpretation='Independent N plots with common C',
                    assumptions=['Independent plots within treatment'],risks=['Matching unknown'],known_invalid_replication=False)

    def design(self, method='matched_blocks'):
        for c in self.data['comparisons']:
            c['design'] = 'blocked_groups'
            for role in ('treatment','control'):
                g = c[role]
                values = RAW[g['cohort']['id']]
                g['mean']['value'] = statistics.mean(values)
                g['error'].update(type='SD',value=statistics.stdev(values))
                g['n'].update(report_n=5,biological_n=5)
        d = dict(type=method,study_id='s1',time='last sampling',depth='0-10 cm',arm_ids=list(RAW),
                 rationale='Synthetic complete independently evidenced matched biological plots',evidence=self.ev)
        if method == 'matched_blocks':
            d.update(unit='g/kg',blocks=[dict(id='b'+str(i+1),values={arm:values[i] for arm,values in RAW.items()},evidence=self.ev) for i in range(5)])
        else:
            d['rho'] = .5
            self.data['scenarios'][0]['kind'] = 'sensitivity'
        self.data['scenarios'][0]['sampling_designs'] = [d]
        return d

    def test_legacy_v2_output_bytes_remain_identical_without_new_records(self):
        self.prepare()
        for name, checksum in OLD_HASHES.items():
            self.assertEqual(hashlib.sha256((self.root/'prepared'/name).read_bytes()).hexdigest(),checksum,name)
        self.assertFalse((self.root/'prepared/design-audit.json').exists())

    def test_supported_primary_adoption_records_unknown_matching_without_author_gate(self):
        for c in self.data['comparisons']:
            c['adoption'] = self.adoption()
        source = copy.deepcopy(self.data)
        self.prepare()
        self.assertEqual(json.loads((self.root/'prepared/input.json').read_text()),source)
        self.assertFalse((self.root/'prepared/design-audit.json').exists())

    def test_adoption_role_known_invalid_and_conditional_n_gate(self):
        for update in ({'role':'sensitivity'},{'role':'exclude'},{'known_invalid_replication':True}):
            self.data['comparisons'][0]['adoption'] = dict(self.adoption(),**update)
            self.prepare(ok=False)
        self.data['comparisons'][0]['adoption'] = self.adoption()
        self.data['scenarios'][0]['kind'] = 'sensitivity'
        self.prepare(out='sensitivity')
        self.data['comparisons'][0]['adoption']['role'] = 'exclude'
        self.prepare(ok=False)

    def test_adoption_schema_requires_evidence_and_typed_complete_records(self):
        original = copy.deepcopy(self.data)
        for field in self.adoption():
            self.data = copy.deepcopy(original)
            a = self.adoption(); del a[field]
            self.data['comparisons'][0]['adoption'] = a
            self.prepare(ok=False)
        for update in ({'known_invalid_replication':1},{'role':'main'},{'risks':'unknown'},{'assumptions':['']},
                       {'evidence':dict(self.ev,source_id='absent')},{'extra':'field'}):
            self.data = copy.deepcopy(original)
            self.data['comparisons'][0]['adoption'] = dict(self.adoption(),**update)
            self.prepare(ok=False)

    def test_matched_md_equals_paired_difference_variance_and_independent_covariance(self):
        self.design()
        self.data['question']['measure']='MD'
        self.prepare()
        cov = self.f.covariance()
        differences = [[t-c for t,c in zip(RAW[a],RAW['control'])] for a in ('N','N_high')]
        for cid,difference in zip(('a','high'),differences):
            self.assertAlmostEqual(cov[cid,cid],statistics.variance(difference)/5,places=13)
        self.assertAlmostEqual(cov['a','high'],sample_covariance(*differences)/5,places=13)
        audit = self.record()
        self.assertEqual(audit['arm_ids'],list(RAW))
        self.assertEqual(audit['comparison_ids'],['a','high'])
        self.assertEqual(audit['jacobian'],[[-1,1,0],[-1,0,1]])
        for i,a in enumerate(RAW):
            for j,b in enumerate(RAW):
                self.assertAlmostEqual(audit['mean_covariance'][i][j],sample_covariance(RAW[a],RAW[b])/5,places=14)
        with (self.root/'prepared/effects.csv').open() as stream:
            rows=list(csv.DictReader(stream))
        self.assertAlmostEqual(float(rows[0]['vi']),statistics.variance(differences[0])/5)
        self.assertAlmostEqual(float(rows[0]['treatment_sd']),statistics.stdev(RAW['N']))
        analysis=json.loads((self.root/'prepared/analysis.json').read_text())
        self.assertEqual(analysis['design_audit_file'],'design-audit.json')
        self.assertEqual(analysis['supported_design'],'independent_arms_with_explicit_shared_control_and_block_design_covariance')

    def test_matched_rom_includes_treatment_control_and_treatment_treatment_terms(self):
        self.design()
        self.prepare()
        a,b,c = (statistics.mean(RAW[k]) for k in ('N','N_high','control'))
        cov=lambda x,y:sample_covariance(RAW[x],RAW[y])/5
        expected=cov('N','N_high')/(a*b)-cov('N','control')/(a*c)-cov('control','N_high')/(c*b)+cov('control','control')/(c*c)
        self.assertAlmostEqual(self.f.covariance()['a','high'],expected,places=14)
        self.assertNotAlmostEqual(expected,cov('control','control')/(c*c),places=8)
        self.assertEqual(self.record()['blocks'],self.data['scenarios'][0]['sampling_designs'][0]['blocks'])

    def test_rho_zero_matches_old_shared_covariance_and_half_changes_diagonal(self):
        d=self.design('assumed_block_correlation'); d['rho']=0
        baseline=copy.deepcopy(self.data)
        for c in baseline['comparisons']:c['design']='independent_groups'
        del baseline['scenarios'][0]['sampling_designs']
        self.f.prepare(baseline,out='old')
        self.prepare()
        with (self.root/'old/effects.csv').open() as stream: old_rows=list(csv.DictReader(stream))
        with (self.root/'prepared/effects.csv').open() as stream: new_rows=list(csv.DictReader(stream))
        for old_row,new_row in zip(old_rows,new_rows):
            self.assertAlmostEqual(float(old_row['vi']),float(new_row['vi']),places=14)
            self.assertEqual(old_row['yi'],new_row['yi'])
        old=self.f.covariance()
        d['rho']=.5
        self.prepare(out='half')
        with (self.root/'half/covariance.csv').open() as stream:
            changed={(r['row_id'],r['col_id']):float(r['covariance']) for r in csv.DictReader(stream)}
        self.assertNotEqual(changed['a','a'],old['a','a'])
        self.assertNotEqual(changed['a','high'],old['a','high'])

    def test_assumed_rho_requires_sensitivity_equal_n_and_strict_positive_definite_bounds(self):
        d=self.design('assumed_block_correlation')
        self.data['scenarios'][0]['kind']='primary'; self.prepare(ok=False)
        self.data['scenarios'][0]['kind']='sensitivity'
        for rho in (-.5,1,True,'0',float('inf'),-.6):
            d['rho']=rho; self.prepare(ok=False)
        d['rho']=.5
        self.data['comparisons'][0]['treatment']['n']['biological_n']=4
        self.prepare(ok=False)

    def test_design_schema_exact_study_arms_context_and_blocked_label(self):
        self.design(); original=copy.deepcopy(self.data)
        for update in ({'study_id':'other'},{'time':'earlier'},{'depth':'10-20 cm'},{'arm_ids':['control','N']},
                       {'arm_ids':['control','N','N_high','extra']},{'arm_ids':['control','N','N']},
                       {'extra':True},{'unit':'%'},{'evidence':dict(self.ev,source_id='absent')}):
            self.data=copy.deepcopy(original); self.data['scenarios'][0]['sampling_designs'][0].update(update)
            self.prepare(ok=False)
        self.data=copy.deepcopy(original)
        self.data['scenarios'][0]['sampling_designs']*=2; self.prepare(ok=False)
        self.data=copy.deepcopy(original); self.data['comparisons'][0]['design']='independent_groups'; self.prepare(ok=False)
        self.data=copy.deepcopy(original); del self.data['scenarios'][0]['sampling_designs']; self.prepare(ok=False)

    def test_blocks_require_exact_complete_finite_pinned_values_and_raw_summary_match(self):
        self.design(); original=copy.deepcopy(self.data)
        cases=[]
        for update in ({'id':'b2'},{'values':{'control':9,'N':11}},{'values':dict(control=9,N=11,N_high=14,extra=1)},
                       {'values':dict(control=9,N=True,N_high=14)},{'evidence':dict(self.ev,source_id='absent')},{'extra':1}):
            d=copy.deepcopy(original); d['scenarios'][0]['sampling_designs'][0]['blocks'][0].update(update); cases.append(d)
        for section,field,value in (('mean','value',13.2001),('error','value',1.7),('n','biological_n',4)):
            d=copy.deepcopy(original);d['comparisons'][0]['treatment'][section][field]=value;cases.append(d)
        d=copy.deepcopy(original);d['scenarios'][0]['sampling_designs'][0]['blocks']=d['scenarios'][0]['sampling_designs'][0]['blocks'][:1];cases.append(d)
        for d in cases:self.data=d;self.prepare(ok=False)

    def test_rank_deficient_effect_covariance_is_rejected_without_jitter(self):
        d=self.design()
        d['blocks']=d['blocks'][:2]
        for c in self.data['comparisons']:
            for role in ('treatment','control'):
                g=c[role]; v=RAW[g['cohort']['id']][:2]
                g['mean']['value']=statistics.mean(v);g['error']['value']=statistics.stdev(v);g['n'].update(report_n=2,biological_n=2)
        self.prepare(ok=False)

    def test_sampling_design_order_tracks_selected_comparison_and_arm_ids(self):
        d=self.design()
        self.data['scenarios'][0]['comparison_ids'].reverse()
        d['arm_ids']=['N_high','control','N']
        self.prepare()
        record=self.record()
        self.assertEqual(record['comparison_ids'],['high','a'])
        self.assertEqual(record['arm_ids'],['N_high','control','N'])
        self.assertEqual(record['jacobian'],[[1/statistics.mean(RAW['N_high']),-1/11,0],
                                             [0,-1/11,1/statistics.mean(RAW['N'])]])
        self.assertAlmostEqual(record['effect_covariance'][0][1],self.f.covariance()['high','a'])

    def test_design_study_is_independent_of_other_study_and_no_extra_study_record(self):
        self.design()
        extra=copy.deepcopy(self.data['comparisons'][0])
        extra.update(id='other',study_id='s2',design='independent_groups')
        for role in ('treatment','control'):extra[role]['cohort']['id']='s2_'+role
        self.data['comparisons'].append(extra)
        self.data['scenarios'][0]['comparison_ids'].append('other')
        self.prepare()
        matrix=self.f.covariance()
        self.assertEqual(matrix['a','other'],0)
        self.assertEqual(matrix['other','high'],0)
        self.assertEqual(len(json.loads((self.root/'prepared/design-audit.json').read_text())['records']),1)

    def test_conditional_n_stays_sensitivity_only_and_known_pseudo_cannot_be_rescued(self):
        g=self.data['comparisons'][0]['treatment']
        g['n'].update(status='conditional',biological_n=None,adopted_n=4,basis='Synthetic conditional n',
                      assumptions=['Conditional biological replication'],risks=['Not established'])
        self.data['comparisons'][0]['adoption']=self.adoption()
        self.prepare(ok=False)
        self.data['scenarios'][0]['kind']='sensitivity'
        self.prepare(out='conditional')
        self.data['comparisons'][0]['adoption']['known_invalid_replication']=True
        self.prepare(ok=False)

    def test_matched_raw_biological_blocks_require_reported_n(self):
        self.design()
        self.data['scenarios'][0]['kind']='sensitivity'
        g=self.data['comparisons'][0]['treatment']
        g['n'].update(status='conditional',biological_n=None,adopted_n=5,basis='Assumed only',
                      assumptions=['Conditional n'],risks=['Not verified biological n'])
        self.prepare(ok=False)

    def single_raw_contrast(self, control, treatment, measure, scale=1):
        design=self.design()
        self.data['question']['measure']=measure
        self.data['comparisons']=self.data['comparisons'][:1]
        self.data['scenarios'][0]['comparison_ids']=['a']
        design['arm_ids']=['control','N']
        raw={'control':[x*scale for x in control],'N':[x*scale for x in treatment]}
        design['blocks']=[dict(id='b'+str(i+1),values={a:v[i] for a,v in raw.items()},evidence=self.ev)
                          for i in range(len(control))]
        for role in ('treatment','control'):
            g=self.data['comparisons'][0][role]; values=raw[g['cohort']['id']]
            g['mean']['value']=statistics.mean(values)
            g['error'].update(type='SD',value=statistics.stdev(values))
            g['n'].update(report_n=len(values),biological_n=len(values))

    def test_actual_cli_rejects_constant_difference_and_ratio_at_every_unit_scale(self):
        original=copy.deepcopy(self.data)
        for measure,control,treatment in (('MD',[1,2,4],[11,12,14]),('ROM',[1,2,5],[3,6,15])):
            for scale in (1,1e-7,1e7):
                with self.subTest(measure=measure,scale=scale):
                    self.data=copy.deepcopy(original)
                    self.single_raw_contrast(control,treatment,measure,scale)
                    result=self.prepare(ok=False,out=measure+str(scale))
                    self.assertIn('numerically unresolved',result.stderr)

    def test_actual_cli_rejects_near_constant_effects_below_cancellation_resolution(self):
        original=copy.deepcopy(self.data)
        for measure,control,treatment in (('MD',[1,2,4],[11,12+1e-9,14]),
                                           ('ROM',[1,2,5],[3,6+1e-9,15])):
            for scale in (1,1e-7,1e7):
                with self.subTest(measure=measure,scale=scale):
                    self.data=copy.deepcopy(original)
                    self.single_raw_contrast(control,treatment,measure,scale)
                    result=self.prepare(ok=False,out=measure+str(scale))
                    self.assertIn('numerically unresolved',result.stderr)

    def test_non_degenerate_single_effect_variance_scales_with_units_without_floor(self):
        original=copy.deepcopy(self.data)
        for measure in ('MD','ROM'):
            results=[]
            for scale in (1,1e-7,1e7):
                self.data=copy.deepcopy(original)
                self.single_raw_contrast([1,2,4],[2,4,5],measure,scale)
                out=measure+str(scale)
                self.prepare(out=out)
                with (self.root/out/'effects.csv').open() as stream: row=next(csv.DictReader(stream))
                results.append(float(row['vi'])/(scale**2 if measure=='MD' else 1))
            for value in results[1:]:self.assertTrue(math.isclose(value,results[0],rel_tol=1e-13,abs_tol=0))

    def test_actual_cli_refuses_subnormal_arm_covariance_before_rom_amplification(self):
        self.single_raw_contrast([1,2,5],[3,6,15],'ROM',1e-160)
        result=self.prepare(ok=False)
        self.assertIn('subnormal arm mean variance',result.stderr)

    def test_exact_zero_arm_variance_remains_supported_with_positive_effect_variance(self):
        self.single_raw_contrast([1,1,1],[2,3,5],'MD')
        self.prepare()
        record=self.record()
        self.assertEqual(record['mean_covariance'][0][0],0)
        self.assertGreater(record['effect_covariance'][0][0],0)

    def test_rehashed_design_audit_tampering_fails_rederive(self):
        self.design(); self.prepare()
        path=self.root/'prepared'; audit=path/'design-audit.json'
        value=json.loads(audit.read_text()); value['records'][0]['mean_covariance'][0][0]+=.01
        audit.write_text(json.dumps(value))
        manifest=json.loads((path/'manifest.json').read_text());manifest['files']['design-audit.json']=hashlib.sha256(audit.read_bytes()).hexdigest()
        (path/'manifest.json').write_text(json.dumps(manifest))
        result=subprocess.run([sys.executable,str(fixtures.fixtures.SCRIPT),'validate',str(path)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('recomputed output mismatch',result.stderr)


if __name__=='__main__': unittest.main()
