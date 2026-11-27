"""Synthetic qualification checks; scientific meanings remain attributed decisions."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest import mock

import test_meta_shared_control as fixture
import test_meta_design_variance as designs
import test_meta_analysis_r as real_r
from research_pipeline import scientific_readiness as gate


def decisions_for(data, design='independent_groups'):
    """Explicit synthetic source facts, never a paper-specific default."""
    def fact(value, ev):
        return dict(status='known', value=value, evidence=[dict(ev, locator={'kind':'text_lines','first_line':1,'last_line':1}, verification='physical')])
    rows=[]
    for c in data['comparisons']:
        if 'exclude_reason' in c:
            continue
        ev=c['unit_evidence']
        kinds={arm:c[arm]['error']['type'] for arm in ('control','treatment')}
        count={arm:c[arm]['n']['biological_n'] or c[arm]['n']['adopted_n'] for arm in ('control','treatment')}
        rows.append(dict(comparison_id=c['id'],source_facts=dict(
            statistic_identity=fact(dict(centre='mean',error_types=kinds,level='biological_unit'),ev),
            outcome_definition=fact(dict(native_label=c['outcome'],construct='soil carbon',material='soil',basis='dry soil mass'),ev),
            measurement_unit=fact(c['unit'],ev),denominator=fact('mass of dry soil',ev),
            biological_unit=fact(dict(kind='biological',description='independent plot'),ev),
            biological_count=fact(count,ev),same_cohort=fact({arm:c[arm]['cohort']['id'] for arm in ('control','treatment')},ev),
            source_design=fact(design,ev),author_analysed_n=dict(status='unknown',value=None,evidence=[])),
            interpretation=dict(compatibility='compatible',selection=dict(scope=dict(outcome=c['outcome'],time=c.get('time'),depth=c.get('depth'),background=c.get('background'),cohorts={arm:c[arm]['cohort']['id'] for arm in ('control','treatment')}),rationale='Prespecified scientific scope'),
                requested_role='primary',rationale='Synthetic source-backed adoption; semantic applicability remains interpretation',
                assumptions=['Treatments comparable at this sampling'],risks=['Synthetic only'])) )
    return dict(schema_version='scientific-readiness-decisions/1',actor=dict(id='synthetic-analyst',kind='ai'),comparisons=rows,study_independence=[],
        requests=[dict(scenario_id=s['id'],purpose=s['kind'],inference='estimation') for s in data['scenarios']])


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.SharedControlTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.root;self.data=self.f.data

    def assess(self, decisions=None, name='qualified'):
        if not (self.root/'prepared').exists():self.f.prepare(self.data)
        p=self.root/'decisions.json';p.write_text(json.dumps(decisions or decisions_for(self.data)))
        gate.assess(self.root/'prepared',p,self.root/name)
        return gate.validate(self.root/name/'manifest.json')

    def test_report_binds_validated_conversion_audit_per_comparison_scenario_arm(self):
        for c in self.data['comparisons']:
            c['transformations']=[dict(field='upstream interpretation',operation='Attributed input note; not a physical-unit reconstruction')]
            for arm in ('control','treatment'):
                g=c[arm];g['mean']['value']/=10;g['error']['value']/=10;g['unit']='%'
                g['normalization']=dict(source_basis='dry soil',target_basis='dry soil',rationale='Explicit same-basis percent to g/kg conversion')
        alternative=copy.deepcopy(self.data['scenarios'][0]);alternative.update(id='alternative',kind='sensitivity');self.data['scenarios'].append(alternative)
        report=self.assess();audit=json.loads((self.root/'prepared/conversions.json').read_text())['records']
        self.assertTrue(all(r['ready'] for r in report['requests']))
        for record in report['comparisons']:
            c=next(c for c in self.data['comparisons'] if c['id']==record['comparison_id']);context=record['binding_context']
            expected=[r for r in audit if r['comparison_id']==c['id']]
            self.assertEqual(context['prepared_transformations'],expected)
            self.assertEqual({(r['scenario_id'],r['arm']) for r in context['prepared_transformations']},
                {('primary','control'),('primary','treatment'),('alternative','control'),('alternative','treatment')})
            self.assertEqual(context['input_transformation_notes'],c['transformations'])
            self.assertEqual(context['native_units'],dict(control='%',treatment='%'))
            self.assertEqual(context['unit_binding_origin'],'prepared_input_not_reconstructed_physical_source')
            for r in expected:
                normalization=r['normalization'];g=c[r['arm']]
                self.assertEqual(normalization['factor'],10)
                self.assertEqual(normalization['original_mean'],g['mean'])
                self.assertEqual(normalization['original_error'],g['error'])
                self.assertEqual(normalization['target_mean']['value'],g['mean']['value']*10)
                self.assertEqual(normalization['target_error']['value'],g['error']['value']*10)
                self.assertEqual(normalization['normalization'],g['normalization'])

    def test_unknown_author_model_n_does_not_block_otherwise_ready(self):
        r=self.assess();self.assertTrue(r['requests'][0]['ready']);self.assertTrue(r['requests'][0]['run_allowed'])
        self.assertEqual(r['comparisons'][0]['source_facts']['author_analysed_n']['status'],'unknown')
        self.assertEqual(r['actor']['kind'],'ai');self.assertIn('not_scientific_truth',r['limits'])

    def test_raw_ready_independent_v_cannot_override_known_blocked_source_design(self):
        d=decisions_for(self.data,'blocked_groups');r=self.assess(d)
        self.assertFalse(r['requests'][0]['ready']);self.assertEqual(r['comparisons'][0]['stages']['design_variance']['status'],'blocked')
        self.assertTrue(r['requests'][0]['descriptive_available'])

    def test_every_selected_comparison_checked_no_approved_shortcut(self):
        d=decisions_for(self.data);d['comparisons'][1]['source_facts']['source_design']['value']='blocked_groups'
        self.assertFalse(self.assess(d)['requests'][0]['ready'])
        d['approved']=True
        with self.assertRaises(ValueError):self.assess(d,'bad-flag')

    def test_required_unknowns_each_prevent_estimation(self):
        for i,key in enumerate(('outcome_definition','statistic_identity','measurement_unit','denominator','biological_unit','biological_count','same_cohort')):
            d=decisions_for(self.data);d['comparisons'][1]['source_facts'][key]=dict(status='unknown',value=None,evidence=[])
            with self.subTest(key=key):self.assertFalse(self.assess(d,'unknown'+str(i))['requests'][0]['ready'])

    def test_known_mismatched_statistic_unit_count_cohort_rejected_as_not_ready(self):
        changes={'measurement_unit':'%', 'biological_count':dict(control=4,treatment=7),'same_cohort':dict(control='wrong',treatment='N'),
            'statistic_identity':dict(centre='mean',error_types=dict(control='SE',treatment='SD'),level='biological_unit')}
        for i,(key,value) in enumerate(changes.items()):
            d=decisions_for(self.data);d['comparisons'][0]['source_facts'][key]['value']=value
            with self.subTest(key=key):self.assertFalse(self.assess(d,'mismatch'+str(i))['requests'][0]['ready'])

    def test_measurement_unit_is_not_biological_unit_and_technical_n_not_rescued(self):
        d=decisions_for(self.data);d['comparisons'][0]['source_facts']['biological_unit']['value']=dict(kind='technical',description='lab repeated assay')
        r=self.assess(d);self.assertFalse(r['requests'][0]['ready'])
        self.assertEqual(r['comparisons'][0]['stages']['source_definition']['status'],'ready')
        self.assertEqual(r['comparisons'][0]['stages']['biological_unit']['status'],'blocked')

    def test_unknown_clustered_repeated_design_stays_descriptive(self):
        for i,kind in enumerate(('clustered','repeated_measures',None)):
            d=decisions_for(self.data)
            for c in d['comparisons']:
                c['source_facts']['source_design'].update(status='known' if kind else 'unknown',value=kind)
            r=self.assess(d,'unsupported'+str(i));self.assertFalse(r['requests'][0]['ready']);self.assertTrue(r['requests'][0]['descriptive_available'])

    def test_no_keyword_design_classification(self):
        d=decisions_for(self.data);d['comparisons'][0]['source_facts']['source_design']['value']='Random blocked plots'
        with self.assertRaises(ValueError):self.assess(d)

    def test_known_fact_requires_source_evidence_and_false_physical_quote_fails(self):
        d=decisions_for(self.data);d['comparisons'][0]['source_facts']['denominator']['evidence']=[]
        with self.assertRaises(ValueError):self.assess(d)
        d=decisions_for(self.data);d['comparisons'][0]['source_facts']['denominator']['evidence'][0]['quote']='This quote does not occur'
        with self.assertRaises(ValueError):self.assess(d)
        self.assertFalse((self.root/'qualified').exists())

    def test_native_docx_physical_reader_checks_locator_and_quote(self):
        from test_docx_audit import word_document, paragraph
        quote=self.data['comparisons'][0]['unit_evidence']['quote'];source=self.root/'synthetic.docx'
        source.write_bytes(word_document(paragraph(quote)))
        self.data['sources'][0].update(path=source.name,sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        d=decisions_for(self.data)
        for row in d['comparisons']:
            for fact in row['source_facts'].values():
                for ev in fact['evidence']:ev['locator']=dict(kind='docx_block',body_child_index=1)
        self.assertTrue(self.assess(d)['requests'][0]['ready'])
        d['comparisons'][0]['source_facts']['denominator']['evidence'][0]['locator']['body_child_index']=2
        with self.assertRaises(ValueError):self.assess(d,'wrong-docx-locator')

    def test_self_attestation_disclosed_and_unknown_cannot_keep_known_value(self):
        d=decisions_for(self.data);ev=d['comparisons'][0]['source_facts']['denominator']['evidence'][0]
        ev.update(verification='self_attested',locator='Methods unavailable as physical text')
        r=self.assess(d);self.assertIn('self_attested',r['comparisons'][0]['evidence_verification'])
        d['comparisons'][0]['source_facts']['denominator']['status']='unknown'
        with self.assertRaises(ValueError):self.assess(d,'bad-unknown')

    def test_request_cannot_change_prepared_kind_and_selection_scope_preserved(self):
        d=decisions_for(self.data);scope=d['comparisons'][0]['interpretation']['selection']
        r=self.assess(d);self.assertEqual(r['comparisons'][0]['interpretation']['selection'],scope)
        d['requests'][0]['purpose']='sensitivity'
        with self.assertRaises(ValueError):self.assess(d,'bad-kind')

    def test_missing_selected_or_duplicate_decisions_rejected(self):
        for mutate in (lambda d:d['comparisons'].pop(),lambda d:d['comparisons'].append(copy.deepcopy(d['comparisons'][0])),lambda d:d['requests'].clear()):
            d=decisions_for(self.data);mutate(d)
            with self.assertRaises(ValueError):self.assess(d)

    def test_incompatible_selection_and_excluded_role_cannot_be_adopted(self):
        for i,change in enumerate((dict(compatibility='unknown'),dict(compatibility='incompatible'),dict(requested_role='exclude'),dict(requested_role='descriptive'))):
            d=decisions_for(self.data);d['comparisons'][1]['interpretation'].update(change)
            self.assertFalse(self.assess(d,'role'+str(i))['requests'][0]['ready'])

    def test_multiple_studies_estimation_does_not_silently_request_pooled_r(self):
        c=copy.deepcopy(self.data['comparisons'][0]);c.update(id='other',study_id='other-study')
        for arm in ('control','treatment'):c[arm]['cohort']['id']='other-'+arm
        self.data['comparisons'].append(c);self.data['scenarios'][0]['comparison_ids'].append('other')
        d=decisions_for(self.data);d['study_independence']=[dict(study_ids=['s1','other-study'],status='supported_independent',rationale='Synthetic separate experiment identities',evidence=copy.deepcopy(d['comparisons'][0]['source_facts']['source_design']['evidence']))];r=self.assess(d)
        self.assertTrue(r['requests'][0]['ready']);self.assertFalse(r['requests'][0]['run_allowed'])
        with mock.patch.object(gate.subprocess,'run') as call:
            with self.assertRaises(ValueError):gate.run(self.root/'qualified/manifest.json',self.root/'models',library=self.root,rscript='Rscript')
            call.assert_not_called()
        d['requests'][0]['inference']='pooled';d['study_independence']=[dict(study_ids=['s1','other-study'],status='supported_independent',rationale='Synthetic separate experiment identities',evidence=copy.deepcopy(d['comparisons'][0]['source_facts']['source_design']['evidence']))];r=self.assess(d,'explicit-pooled')
        self.assertTrue(r['requests'][0]['ready']);self.assertTrue(r['requests'][0]['run_allowed'])

    def test_two_renamed_study_ids_without_pairwise_independence_never_pooled(self):
        c=copy.deepcopy(self.data['comparisons'][0]);c.update(id='renamed',study_id='renamed-study')
        for arm in ('control','treatment'):c[arm]['cohort']['id']='renamed-'+arm
        self.data['comparisons'].append(c);self.data['scenarios'][0]['comparison_ids'].append('renamed')
        d=decisions_for(self.data);d['requests'][0]['inference']='pooled'
        r=self.assess(d);self.assertFalse(r['requests'][0]['ready']);self.assertFalse(r['requests'][0]['run_allowed'])
        self.assertIsNone(r['requests'][0]['independent_studies'])
        for i,status in enumerate(('unknown','same_experiment','supported_independent')):
            d['study_independence']=[dict(study_ids=['renamed-study','s1'],status=status,rationale='Source-based pairwise decision',evidence=copy.deepcopy(d['comparisons'][0]['source_facts']['source_design']['evidence']))]
            r=self.assess(d,'pair'+str(i));self.assertEqual(r['requests'][0]['ready'],status=='supported_independent')
            self.assertEqual(r['requests'][0]['run_allowed'],status=='supported_independent')
        d['study_independence'][0]['evidence']=[]
        with self.assertRaises(ValueError):self.assess(d,'unsupported-positive')

    def test_requested_pooled_requires_two_independent_studies(self):
        d=decisions_for(self.data);d['requests'][0]['inference']='pooled'
        r=self.assess(d);self.assertFalse(r['requests'][0]['ready']);self.assertEqual(r['requests'][0]['independent_studies'],1)

    def test_guarded_run_uses_vanilla_explicit_library_and_refuses_blocked(self):
        self.assess();out=self.root/'models'
        with mock.patch.object(gate.subprocess,'run') as call:
            call.return_value=mock.Mock(returncode=0)
            gate.run(self.root/'qualified/manifest.json',out,library=self.root,rscript='/usr/local/bin/Rscript')
            args=call.call_args.args[0];self.assertEqual(args[:2],['/usr/local/bin/Rscript','--vanilla'])
            self.assertIn('--library',args);self.assertIn(str(self.root.resolve()),args)
        self.assess(decisions_for(self.data,'blocked_groups'),'blocked')
        with mock.patch.object(gate.subprocess,'run') as call:
            with self.assertRaises(ValueError):gate.run(self.root/'blocked/manifest.json',out,library=self.root,rscript='/usr/local/bin/Rscript')
            call.assert_not_called()
        self.assertFalse(out.exists())

    def test_descriptive_request_saved_but_never_runs_wrong_v(self):
        d=decisions_for(self.data,'blocked_groups');d['requests'][0].update(purpose='descriptive',inference='estimation')
        r=self.assess(d);self.assertTrue(r['requests'][0]['ready']);self.assertFalse(r['requests'][0]['run_allowed'])
        with mock.patch.object(gate.subprocess,'run') as call:
            with self.assertRaises(ValueError):gate.run(self.root/'qualified/manifest.json',self.root/'models',library=self.root,rscript='Rscript')
            call.assert_not_called()

    def test_closed_move_replay_rehashed_report_and_prepared_tamper_rejected(self):
        expected=self.assess();moved=self.root/'moved';shutil.move(self.root/'qualified',moved)
        shutil.rmtree(self.root/'prepared');(self.root/'synthetic.txt').unlink()
        self.assertEqual(gate.validate(moved/'manifest.json'),expected)
        path=moved/'report.json';report=json.loads(path.read_text());report['requests'][0]['ready']=False;path.write_text(json.dumps(report))
        manifest=json.loads((moved/'manifest.json').read_text());manifest['files']['report.json']=hashlib.sha256(path.read_bytes()).hexdigest();(moved/'manifest.json').write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'recomputed'):gate.validate(moved/'manifest.json')

    def test_existing_output_never_overwritten_and_extra_files_rejected(self):
        self.assess();before=(self.root/'qualified/manifest.json').read_bytes()
        with self.assertRaises(ValueError):gate.assess(self.root/'prepared',self.root/'decisions.json',self.root/'qualified')
        self.assertEqual(before,(self.root/'qualified/manifest.json').read_bytes())
        (self.root/'qualified/junk').write_text('unexpected')
        with self.assertRaises(ValueError):gate.validate(self.root/'qualified/manifest.json')


    def test_conditional_n_unknown_count_remains_assumption_sensitivity_only(self):
        c=self.data['comparisons'][0]
        c['treatment']['n'].update(status='conditional',biological_n=None,adopted_n=4,basis='Source allocation incomplete',assumptions=['Four biological plots assumed'],risks=['Count not established'])
        self.data['scenarios'][0]['kind']='sensitivity'
        d=decisions_for(self.data)
        d['comparisons'][0]['source_facts']['biological_count']=dict(status='unknown',value=None,evidence=[])
        for row in d['comparisons']:row['interpretation']['requested_role']='sensitivity'
        r=self.assess(d);self.assertTrue(r['requests'][0]['ready'])
        self.assertEqual(r['comparisons'][0]['source_facts']['biological_count']['status'],'unknown')

    def test_outcome_definition_and_denominator_differences_cannot_be_overridden(self):
        for i,key in enumerate(('construct','material','basis')):
            d=decisions_for(self.data);d['comparisons'][1]['source_facts']['outcome_definition']['value'][key]='different source-defined '+key
            self.assertFalse(self.assess(d,'different'+str(i))['requests'][0]['ready'])
        d=decisions_for(self.data);d['comparisons'][1]['source_facts']['denominator']['value']='fresh mass'
        self.assertFalse(self.assess(d,'differentdenom')['requests'][0]['ready'])

    def test_missing_descriptors_and_wrong_selection_binding_rejected(self):
        for i,value in enumerate(('unknown','not_reported','N/A','?')):
            d=decisions_for(self.data);d['comparisons'][0]['source_facts']['measurement_unit']['value']=value
            with self.assertRaises(ValueError):self.assess(d,'missingunit'+str(i))
        d=decisions_for(self.data);d['comparisons'][0]['interpretation']['selection']['scope']['time']='wrong time'
        with self.assertRaises(ValueError):self.assess(d,'wrongtime')

    def test_known_technical_and_statistic_level_not_rescued_by_sensitivity(self):
        self.data['scenarios'][0]['kind']='sensitivity';d=decisions_for(self.data)
        for row in d['comparisons']:row['interpretation']['requested_role']='sensitivity'
        d['comparisons'][0]['source_facts']['biological_unit']['value']['kind']='technical'
        self.assertFalse(self.assess(d,'technical-sensitivity')['requests'][0]['ready'])
        d=decisions_for(self.data);d['comparisons'][0]['source_facts']['statistic_identity']['value']['level']='technical_measurement'
        self.assertFalse(self.assess(d,'wrong-level')['requests'][0]['ready'])

    def test_rehashed_prepared_artifact_and_extra_root_artifact_fail(self):
        self.assess();base=self.root/'qualified';p=base/'prepared/effects.csv';p.write_bytes(p.read_bytes()+b'\n')
        self.assertNotEqual(hashlib.sha256(p.read_bytes()).hexdigest(),json.loads((base/'prepared/manifest.json').read_text())['files']['effects.csv'])
        for folder,name in ((base/'prepared','effects.csv'),(base,'prepared/effects.csv'),(base,'prepared/manifest.json')):
            manifest=json.loads((folder/'manifest.json').read_text());manifest['files'][name]=hashlib.sha256((folder/name).read_bytes()).hexdigest();(folder/'manifest.json').write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):gate.validate(base/'manifest.json')
        self.assess(name='extra-root');base=self.root/'extra-root';(base/'junk.txt').write_text('extra')
        manifest=json.loads((base/'manifest.json').read_text());manifest['files']['junk.txt']=hashlib.sha256(b'extra').hexdigest();(base/'manifest.json').write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):gate.validate(base/'manifest.json')


class BlockQualificationTests(unittest.TestCase):
    assess = ReadinessTests.assess
    def setUp(self):
        d=designs.DesignVarianceTests();d.setUp();self.addCleanup(d.doCleanups)
        self.fixture=d;self.f=d.f;self.root=d.root;self.data=d.data

    def test_one_comparison_multiple_scenario_methods_preserved(self):
        self.fixture.design();second=copy.deepcopy(self.data['scenarios'][0]);second.update(id='assumed',kind='sensitivity')
        design=second['sampling_designs'][0];design['type']='assumed_block_correlation';design['rho']=0;del design['blocks'];del design['unit']
        self.data['scenarios'].append(second);r=self.assess(decisions_for(self.data,'blocked_groups'))
        self.assertTrue(all(x['ready'] for x in r['requests']))
        self.assertEqual(r['comparisons'][0]['actual_sampling_method'],'scenario_specific')
        self.assertEqual(r['requests'][0]['design_checks'][0]['actual_sampling_method'],'matched_blocks')
        self.assertEqual(r['requests'][1]['design_checks'][0]['actual_sampling_method'],'assumed_block_correlation')

    def test_complete_matched_blocks_forward_existing_backend(self):
        self.fixture.design();r=self.assess(decisions_for(self.data,'blocked_groups'))
        self.assertTrue(r['requests'][0]['ready']);self.assertEqual(r['comparisons'][0]['actual_sampling_method'],'matched_blocks')

    def test_rho_zero_and_nonzero_remain_sensitivity_only(self):
        for i,rho in enumerate((0,.5)):
            design=self.fixture.design('assumed_block_correlation');design['rho']=rho
            if (self.root/'prepared').exists():shutil.rmtree(self.root/'prepared')
            d=decisions_for(self.data,'blocked_groups')
            for c in d['comparisons']:c['interpretation']['requested_role']='sensitivity'
            r=self.assess(d,'rho'+str(i));self.assertTrue(r['requests'][0]['ready']);self.assertEqual(r['requests'][0]['purpose'],'sensitivity')
            d['requests'][0]['purpose']='primary'
            with self.assertRaises(ValueError):self.assess(d,'promote'+str(i))


@unittest.skipUnless(real_r.available(),'Actual R/metafor library not configured')
class ReadinessRTests(unittest.TestCase):
    setUp = ReadinessTests.setUp
    assess = ReadinessTests.assess
    def test_actual_matched_and_rho_zero_gate_runs_existing_engine(self):
        for i,method in enumerate(('matched_blocks','assumed_block_correlation')):
            d=designs.DesignVarianceTests();d.setUp();self.addCleanup(d.doCleanups);d.design(method)
            if method=='assumed_block_correlation':d.data['scenarios'][0]['sampling_designs'][0]['rho']=0
            d.prepare();decisions=decisions_for(d.data,'blocked_groups')
            if method=='assumed_block_correlation':
                for row in decisions['comparisons']:row['interpretation']['requested_role']='sensitivity'
            path=d.root/'decisions.json';path.write_text(json.dumps(decisions));gate.assess(d.root/'prepared',path,d.root/'qualification')
            gate.run(d.root/'qualification/manifest.json',d.root/'models',library=Path(real_r.LIBRARY),rscript=real_r.RSCRIPT)
            result=json.loads((d.root/'models/results.json').read_text());self.assertIn('sampling_design_audit',result)

    def test_actual_source_supported_pair_can_run_pooled_existing_r(self):
        c=copy.deepcopy(self.data['comparisons'][0]);c.update(id='other',study_id='other-study')
        for arm in ('control','treatment'):c[arm]['cohort']['id']='other-'+arm
        self.data['comparisons'].append(c);self.data['scenarios'][0]['comparison_ids'].append('other')
        source=self.root/'synthetic.txt';quote='SYNTHETIC ONLY: s1 and other-study are separately randomized independent biological experiments.'
        source.write_text(source.read_text()+quote+'\n');self.data['sources'][0]['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
        d=decisions_for(self.data);d['requests'][0]['inference']='pooled'
        d['study_independence']=[dict(study_ids=['s1','other-study'],status='supported_independent',rationale='Distinct synthetic randomized experimental allocations',
            evidence=[dict(source_id='synthetic',quote=quote,locator=dict(kind='text_lines',first_line=2,last_line=2),verification='physical')])]
        r=self.assess(d);self.assertEqual(r['requests'][0]['independent_studies'],2)
        gate.run(self.root/'qualified/manifest.json',self.root/'pooled-models',library=Path(real_r.LIBRARY),rscript=real_r.RSCRIPT)
        results=json.loads((self.root/'pooled-models/results.json').read_text());self.assertEqual(results['models'][0]['status'],'pooled');self.assertEqual(results['models'][0]['k'],2)

    def test_allowed_real_r_and_refused_blocked_real_runner(self):
        self.assess();out=self.root/'actual-models'
        gate.run(self.root/'qualified/manifest.json',out,library=Path(real_r.LIBRARY),rscript=real_r.RSCRIPT)
        results=json.loads((out/'results.json').read_text());self.assertEqual(results['models'][0]['status'],'single_study_correlated_effects')
        self.assess(decisions_for(self.data,'blocked_groups'),'blocked')
        with self.assertRaises(ValueError):gate.run(self.root/'blocked/manifest.json',self.root/'must-not-run',library=Path(real_r.LIBRARY),rscript=real_r.RSCRIPT)
        self.assertFalse((self.root/'must-not-run').exists())

if __name__=='__main__':unittest.main()
