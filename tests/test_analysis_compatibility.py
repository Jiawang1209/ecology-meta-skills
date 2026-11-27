"""Synthetic compatibility decisions, not independent scientific validation."""
import copy
import csv
import json
import hashlib
import io
import zipfile
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_experiment_batch as batch_fixtures
batch, fixtures, RSCRIPT, RLIBRARY = batch_fixtures.batch, batch_fixtures.fixtures, batch_fixtures.RSCRIPT, batch_fixtures.RLIBRARY
try:
    from research_pipeline import analysis_compatibility as compatibility
except ImportError:
    compatibility = None

DIMENSIONS = ('construct','material','mass_basis','denominator','measurement_level','counting_unit','time','depth','design_scope')


class CompatibilityTests(batch_fixtures.ExperimentBatchTests):
    # Reuse setup/helpers, without rerunning inherited test methods.
    def policy(self):
        dimensions={key:dict(required=True,value=value,rationale='Question explicitly requires this scope') for key,value in zip(DIMENSIONS,['both_parts','both_parts','dry','per_vessel','individual_unit','one_unit','harvest','not applicable','separate_vessels'])}
        candidates=[]
        for report in self.registry['reports']:
            rid=report['id'];recipe=json.loads((Path(report['summary']).parent/'recipe.json').read_text())
            native=batch._compatibility(recipe,'total')
            source_values=dict(construct=native['outcome'],material='both parts',mass_basis='vessel',denominator=native['normalization'],measurement_level=recipe['adoption']['measurement_level'],counting_unit=recipe['adoption']['counting_unit'],time=native['time'],depth=native['depth'],design_scope='Independent biological vessels')
            fields={key:dict(source_value=source_values[key],value=dimensions[key]['value'],rationale='Explicit synthetic source descriptor mapping',evidence=[copy.deepcopy(report['evidence'][0])]) for key in DIMENSIONS}
            candidates.append(dict(report_id=rid,outcome_id='total',fields=fields,rationale='Synthetic compatible candidate, no semantic inference'))
        return dict(schema_version='analysis-compatibility@1',decision=copy.deepcopy(self.registry['decision']),target=dict(pool_id='explicit_pool',unit='mg',dimensions=dimensions),candidates=candidates)

    def setup_policy(self):
        self.add('R1','E1');self.add('R2','E2',self.second());self.independent()
        self.spec['schema_version']='experiment-batch-spec@2';self.spec['compatibility']=self.policy()
        return self.spec['compatibility']

    def assess(self,policy):
        self.assertIsNotNone(compatibility,'scientific compatibility module is missing')
        return compatibility.assess(policy,batch._packages(self.registry,self.root),self.spec['question'])

    def test_compatible_decisions_keep_native_facts_and_attribution(self):
        policy=self.setup_policy();result=self.assess(policy)
        self.assertEqual([c['status'] for c in result['candidates']],['compatible','compatible'])
        self.assertEqual(result['decision'],policy['decision']);self.assertIn('analyst',result['interpretation'])
        native=result['candidates'][0]['native'];self.assertEqual(native['outcome']['label'],'Both parts')
        self.assertEqual(native['adoption']['measurement_level'],'individual vessel')
        self.assertEqual(result['candidates'][0]['projection']['factor'],'1')

    def test_required_contradictions_and_unknown_are_not_poolable(self):
        policy=self.setup_policy()
        for key,value in [('construct','other'),('material','root'),('mass_basis','fresh'),('denominator','per_area'),('measurement_level','group_mean'),('counting_unit','plot'),('time','earlier'),('depth','deep'),('design_scope','field')]:
            changed=copy.deepcopy(policy);changed['candidates'][1]['fields'][key]['value']=value
            with self.subTest(key=key):
                r=self.assess(changed)['candidates'][1];self.assertEqual(r['status'],'incompatible');self.assertEqual(r['fields'][key]['status'],'incompatible')
                self.spec['compatibility']=changed
                with self.assertRaisesRegex(ValueError,'compatib'):self.assemble('refused-'+key)
        changed=copy.deepcopy(policy);changed['candidates'][1]['fields']['measurement_level'].update(source_value=None,value=None,evidence=[])
        self.assertEqual(self.assess(changed)['candidates'][1]['status'],'pending')
        self.spec['compatibility']=changed
        with self.assertRaisesRegex(ValueError,'compatib'):self.assemble('pending')

    def test_nonrequired_context_requires_explicit_rationale_and_keeps_actual_time(self):
        policy=self.setup_policy();recipe=self.second();recipe['experiment']['time']='later'
        self.registry['reports'][1]['summary']=str(self.fixture.summarize(recipe,'later-time'))
        policy['candidates'][1]['fields']['time']['source_value']='later'
        policy['target']['dimensions']['time'].update(required=False,value=None,rationale='Question estimates an explicitly broad harvest response; actual times retained')
        policy['candidates'][1]['fields']['time']['value']='later'
        self.assertEqual(self.assess(policy)['candidates'][1]['status'],'compatible')
        p=self.assemble();data=json.loads((p.parent/'input.json').read_text())
        self.assertEqual({c['time'] for c in data['comparisons']},{'harvest','later'})
        policy['target']['dimensions']['time']['rationale']=''
        with self.assertRaises(ValueError):self.assess(policy)

    def test_nonrequired_time_does_not_hide_same_experiment_duplicate_scope_conflict(self):
        self.add('R1','E1');recipe=copy.deepcopy(self.fixture.recipe);recipe['experiment']['time']='later'
        self.add('R2','E1',recipe)
        self.spec['schema_version']='experiment-batch-spec@2';self.spec['compatibility']=self.policy()
        self.spec['compatibility']['target']['dimensions']['time'].update(required=False,value=None,rationale='Broad harvest question across independent experiments')
        with self.assertRaisesRegex(ValueError,'time|scope|context'):self.assemble()

    def test_native_metadata_binding_and_physical_evidence_are_checked(self):
        policy=self.setup_policy()
        changes=[lambda p:p['candidates'][0]['fields']['measurement_level'].update(source_value='invented level'),lambda p:p['candidates'][0]['fields']['material']['evidence'][0].update(quote='not source words'),lambda p:p['candidates'][0]['fields']['mass_basis'].update(source_value='no such words'),lambda p:p['candidates'][0]['fields']['time']['evidence'][0].update(report_id='R2')]
        for index,change in enumerate(changes):
            changed=copy.deepcopy(policy);change(changed)
            with self.subTest(index=index),self.assertRaises(ValueError):self.assess(changed)

    def test_known_source_text_with_unresolved_interpretation_stays_pending(self):
        policy=self.setup_policy()
        for value in [None,'unknown','unresolved']:
            changed=copy.deepcopy(policy);changed['candidates'][1]['fields']['construct']['value']=value
            with self.subTest(value=value):self.assertEqual(self.assess(changed)['candidates'][1]['status'],'pending')
        policy['target']['dimensions']['construct']['value']='unknown'
        with self.assertRaisesRegex(ValueError,'target'):self.assess(policy)

    def test_required_dimensions_unknown_targets_duplicate_candidates_and_false_claims_refuse(self):
        policy=self.setup_policy()
        changes=[lambda p:p['target']['dimensions'].pop('denominator'),lambda p:p['target']['dimensions']['mass_basis'].update(required=False,value=None),lambda p:p['target']['dimensions']['material'].update(value=None),lambda p:p['candidates'].append(copy.deepcopy(p['candidates'][0])),lambda p:p['candidates'][0]['fields']['material'].update(source_value=None,value='both_parts'),lambda p:p['candidates'][0].update(status='compatible')]
        for index,change in enumerate(changes):
            changed=copy.deepcopy(policy);change(changed)
            with self.subTest(index=index),self.assertRaises(ValueError):self.assess(changed)

    def test_only_explicit_chosen_compatible_candidates_enter_and_others_remain(self):
        policy=self.setup_policy();self.spec['selections']=self.spec['selections'][:1]
        policy['candidates'][1]['fields']['mass_basis']['value']='fresh'
        p=self.assemble();result=json.loads((p.parent/'mapping.json').read_text())['compatibility']
        self.assertEqual([c['status'] for c in result['candidates']],['compatible','incompatible'])
        self.assertEqual(batch.validate(p)['independent_experiment_count'],1)
        self.spec['selections'].append(dict(report_id='R2',outcome_id='a',control_group_id='c',control_arm_id='control',treatments=[dict(group_id='t',arm_id='t',comparison_id='t')]))
        with self.assertRaisesRegex(ValueError,'compatib'):self.assemble('missing-candidate')

    def test_same_unit_different_meaning_and_same_construct_other_unit(self):
        policy=self.setup_policy();policy['candidates'][1]['fields']['construct']['value']='different_construct'
        self.assertEqual(self.assess(policy)['candidates'][1]['status'],'incompatible')
        # kg is numerically supported only after the scientific fields agree.
        policy['candidates'][1]['fields']['construct']['value']='both_parts';policy['target']['unit']='kg'
        self.assertEqual(self.assess(policy)['candidates'][1]['projection']['factor'],'0.000001')
        policy['target']['unit']='cm'
        self.assertEqual(self.assess(policy)['candidates'][1]['status'],'incompatible')

    def test_explicit_basis_categories_cannot_be_laundered_by_canonical_alias(self):
        policy=self.setup_policy()
        for index,(key,source,target) in enumerate([('mass_basis','fresh','dry'),('mass_basis','dry mass','fresh'),('denominator','per plant','per_area')]):
            recipe=self.second();path=self.root/'input/second.docx'
            incoming=zipfile.ZipFile(io.BytesIO(path.read_bytes()));out=io.BytesIO()
            with zipfile.ZipFile(out,'w') as writer:
                for name in incoming.namelist():
                    payload=incoming.read(name)
                    if name=='word/document.xml':payload=payload.replace(b'that vessel.',('that vessel. '+source).encode())
                    writer.writestr(name,payload)
            path.write_bytes(out.getvalue());recipe['sources'][0]['sha256']=hashlib.sha256(out.getvalue()).hexdigest()
            recipe['adoption']['evidence'][0]['quote']='Independent biological vessels; each row measures one vessel, both parts from that vessel.'
            if key=='denominator':
                for c in recipe['table']['components']:c['normalization']=source
                for o in recipe['outcomes']:o['normalization']=source
                recipe['experiment']['normalization']=source
            self.registry['reports'][1]['summary']=str(self.fixture.summarize(recipe,'basis-'+str(index)))
            changed=copy.deepcopy(policy);field=changed['candidates'][1]['fields'][key]
            field.update(source_value=source,value=target)
            field['evidence'][0]['quote']=source
            changed['target']['dimensions'][key]['value']=target
            # The evidence physically matches. Rewording a known category must
            # still refuse the incompatible source-basis -> target-basis alias.
            with self.subTest(key=key,source=source),self.assertRaisesRegex(ValueError,'category|descriptor'):
                self.assess(changed)

    def test_unknown_native_measurement_level_cannot_be_filled_as_individual(self):
        policy=self.setup_policy();recipe=self.second()
        recipe['adoption']['measurement_level']='unknown'
        self.registry['reports'][1]['summary']=str(self.fixture.summarize(recipe,'unknown-level'))
        policy['candidates'][1]['fields']['measurement_level'].update(source_value='unknown',value='individual_unit')
        self.assertEqual(self.assess(policy)['candidates'][1]['status'],'pending')

    def test_exact_mass_projection_rom_invariance_md_scales_all_V_and_retains_n_SD(self):
        policy=self.setup_policy()
        for measure in ['ROM','MD']:
            self.spec['measure']=measure;policy['target']['unit']='mg';native=self.assemble('native-'+measure)
            policy['target']['unit']='g';scaled=self.assemble('scaled-'+measure)
            data=json.loads((scaled.parent/'input.json').read_text());self.assertTrue(all(c['unit']=='g' and c['treatment']['unit']=='g' for c in data['comparisons']))
            a=json.loads((native.parent/'input.json').read_text());b=data
            for ca,cb in zip(a['comparisons'],b['comparisons']):
                for role in ['control','treatment']:
                    self.assertEqual(ca[role]['n'],cb[role]['n']);self.assertAlmostEqual(ca[role]['error']['value']*.001,cb[role]['error']['value'])
            def rows(path,name):
                with (path.parent/'prepared'/name).open() as f:return list(csv.DictReader(f))
            for ra,rb in zip(rows(native,'effects.csv'),rows(scaled,'effects.csv')):
                self.assertAlmostEqual(float(rb['yi']),float(ra['yi'])*(1 if measure=='ROM' else .001))
                self.assertAlmostEqual(float(rb['vi']),float(ra['vi'])*(1 if measure=='ROM' else .000001))
            for ra,rb in zip(rows(native,'covariance.csv'),rows(scaled,'covariance.csv')):
                self.assertAlmostEqual(float(rb['covariance']),float(ra['covariance'])*(1 if measure=='ROM' else .000001))
            mapping=json.loads((scaled.parent/'mapping.json').read_text());self.assertEqual(mapping['compatibility']['candidates'][0]['native']['outcome']['unit'],'mg')

    def test_different_native_mass_scales_and_biological_unit_words_can_map_explicitly(self):
        policy=self.setup_policy();recipe=self.second()
        recipe['adoption']['counting_unit']='one plant in one vessel'
        recipe['adoption']['measurement_level']='individual plant in vessel'
        for c in recipe['table']['components']:c['unit']='g'
        for o in recipe['outcomes']:o['unit']='g'
        self.registry['reports'][1]['summary']=str(self.fixture.summarize(recipe,'different-source-unit'))
        policy['candidates'][1]['fields']['counting_unit']['source_value']='one plant in one vessel'
        policy['candidates'][1]['fields']['measurement_level']['source_value']='individual plant in vessel'
        p=self.assemble();mapping=json.loads((p.parent/'mapping.json').read_text())
        c=mapping['compatibility']['candidates'][1]
        self.assertEqual(c['status'],'compatible');self.assertEqual(c['projection']['factor'],'1000')
        self.assertEqual(c['native']['summaries'][0]['unit'],'g')
        data=json.loads((p.parent/'input.json').read_text());native=c['native']['summaries']
        original=next(s for s in native if s['group_id']=='t')
        comparison=next(x for x in data['comparisons'] if x['study_id']=='e0002')
        self.assertAlmostEqual(comparison['treatment']['mean']['value'],float(original['mean'])*1000)
        self.assertEqual(comparison['treatment']['n']['biological_n'],original['analysis_adopted_n'])

    def test_explicit_missing_units_cannot_form_identity_projection_or_known_target(self):
        policy=self.setup_policy()
        for index,token in enumerate(['unknown','unresolved','not reported','not_reported']):
            recipe=self.second()
            for component in recipe['table']['components']:component['unit']=token
            for outcome in recipe['outcomes']:outcome['unit']=token
            self.registry['reports'][1]['summary']=str(self.fixture.summarize(recipe,'missing-unit-'+str(index)))
            with self.subTest(target_unit=token):
                unknown_target=copy.deepcopy(policy);unknown_target['target']['unit']=token
                with self.assertRaisesRegex(ValueError,'target unit'):self.assess(unknown_target)
            with self.subTest(native_unit=token):
                result=self.assess(policy)['candidates'][1]
                self.assertEqual(result['status'],'pending');self.assertEqual(result['projection']['status'],'pending')
                self.assertIsNone(result['projection']['factor'])
                self.spec['compatibility']=policy
                with self.assertRaisesRegex(ValueError,'compatib'):self.assemble('missing-native-unit-'+str(index))
        # Exact, nonstandard known units remain supported; no unit-name whitelist.
        recipe=self.second()
        for component in recipe['table']['components']:component['unit']='custom_measured_index'
        for outcome in recipe['outcomes']:outcome['unit']='custom_measured_index'
        self.registry['reports'][1]['summary']=str(self.fixture.summarize(recipe,'known-nonstandard-unit'))
        policy['target']['unit']='custom_measured_index'
        result=self.assess(policy)['candidates'][1]
        self.assertEqual(result['status'],'compatible');self.assertEqual(result['projection']['factor'],'1')

    def test_equivalent_same_physical_reports_still_deduplicate_after_projection(self):
        self.add('R1','E1');self.add('R2','E1')
        self.spec['schema_version']='experiment-batch-spec@2';self.spec['compatibility']=self.policy()
        self.spec['compatibility']['target']['unit']='g'
        p=self.assemble();self.assertEqual(batch.validate(p)['independent_experiment_count'],1)
        self.assertEqual(len(json.loads((p.parent/'input.json').read_text())['comparisons']),2)
        dispositions=json.loads((p.parent/'dispositions.json').read_text())
        self.assertEqual(sum(c['status']=='duplicate' for c in dispositions['comparisons']),2)

    def test_conflicting_unit_projection_cannot_be_hidden_as_duplicate_in_either_order(self):
        self.add('R1','E1');recipe=copy.deepcopy(self.fixture.recipe)
        for component in recipe['table']['components']:component['unit']='g'
        for outcome in recipe['outcomes']:outcome['unit']='g'
        self.add('R2','E1',recipe)
        self.spec['schema_version']='experiment-batch-spec@2';self.spec['compatibility']=self.policy()
        for order in ['mg-first','g-first']:
            if order=='g-first':self.spec['selections'].reverse()
            with self.subTest(order=order),self.assertRaisesRegex(ValueError,'Conflicting canonical arm'):
                self.assemble(order)

    def test_rehash_semantic_tamper_and_moved_no_site_replay(self):
        policy=self.setup_policy();policy['target']['unit']='g';p=self.assemble()
        for name in ['mapping.json','analysis-spec.json']:
            target=self.root/('tamper-'+name);shutil.copytree(p.parent,target)
            value=json.loads((target/name).read_text())
            if name=='mapping.json':value['compatibility']['candidates'][0]['projection']['factor']='9'
            else:value['compatibility']['target']['unit']='kg'
            (target/name).write_text(json.dumps(value));manifest=json.loads((target/'manifest.json').read_text());manifest['files']={n:fixtures.raw.io.pin(target,n) for n in manifest['files']};(target/'manifest.json').write_text(json.dumps(manifest))
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'replay'):batch.validate(target/'manifest.json')
        moved=self.root/'moved-v2';shutil.move(str(p.parent),moved)
        shutil.rmtree(self.root/'input')
        for r in self.registry['reports']:shutil.rmtree(Path(r['summary']).parent)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.experiment_batch','validate',str(moved/'manifest.json')],cwd=fixtures.ROOT,capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)

    @unittest.skipUnless(Path(RSCRIPT).exists() and bool(RLIBRARY) and Path(RLIBRARY).is_dir(),'Actual project R library not configured')
    def test_actual_r_normalized_compatible_two_experiment_smoke(self):
        self.setup_policy()['target']['unit']='g';p=self.assemble()
        run=subprocess.run([RSCRIPT,'--vanilla',str(fixtures.ROOT/'skills/ecology-meta-analysis/scripts/analyze.R'),str(p.parent/'prepared'),str(self.root/'normalized-models'),'--python',sys.executable,'--library',RLIBRARY],capture_output=True,text=True,timeout=90)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        result=json.loads((self.root/'normalized-models/results.json').read_text());self.assertTrue(all(r['k']==2 and r['n_effects']==4 for r in result['models']))

# Only the new tests belong to this suite; helper reuse does not multiply v1 coverage.
for _name in list(batch_fixtures.ExperimentBatchTests.__dict__):
    if _name.startswith('test_') and _name not in CompatibilityTests.__dict__:
        setattr(CompatibilityTests,_name,None)

if __name__=='__main__':unittest.main()
