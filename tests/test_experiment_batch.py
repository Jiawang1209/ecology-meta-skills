"""Synthetic report linkage checks; source matching is not scientific truth."""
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
import io
import tarfile
import unittest

RSCRIPT = os.environ.get('ECOLOGY_META_RSCRIPT', '/usr/local/bin/Rscript')
RLIBRARY = os.environ.get('ECOLOGY_META_R_LIBRARY', '')

import test_raw_units as fixtures
import test_raw_unit_tables as tables
from test_xlsx_reader import workbook, worksheet, relationship
try:
    from research_pipeline import experiment_batch as batch
except ImportError:
    batch = None


class ExperimentBatchTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.RawUnitTests();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root
        self.registry=dict(schema_version='experiment-registry@1',decision=dict(actor_type='AI',actor='synthetic test analyst',date='2026-11-27',version='1'),reports=[],experiments=[],relations=[])
        self.spec=dict(schema_version='experiment-batch-spec@1',question='Synthetic common vessel outcome',measure='ROM',kind='primary',rationale='Explicit complete arms only',selections=[])

    def add(self,rid,eid,recipe=None,name=None):
        recipe=copy.deepcopy(recipe or self.fixture.recipe)
        p=self.fixture.summarize(recipe,name or rid)
        ev=dict(report_id=rid,**copy.deepcopy(recipe['adoption']['evidence'][0]))
        self.registry['reports'].append(dict(id=rid,summary=str(p),experiment_id=eid,status='linked',rationale='Source context interpreted as this canonical experiment',evidence=[ev]))
        if eid not in [e['id'] for e in self.registry['experiments']]:
            self.registry['experiments'].append(dict(id=eid,rationale='Explicit analyst experiment identity from source context',evidence=[ev]))
        self.spec['selections'].append(dict(report_id=rid,outcome_id='total',control_group_id='c',control_arm_id='control',treatments=[dict(group_id=g,arm_id=g,comparison_id=g) for g in ['t','z']]))
        return p

    def second(self):
        rows=copy.deepcopy(self.fixture.rows)
        for row in rows[1:]:row[1]+=2
        data=fixtures.docx(rows);path=self.root/'input/second.docx';path.write_bytes(data)
        recipe=copy.deepcopy(self.fixture.recipe);recipe['sources'][0].update(path=path.name,sha256=hashlib.sha256(data).hexdigest())
        return recipe

    def independent(self,a='E1',b='E2'):
        self.registry['relations'].append(dict(experiment_ids=[a,b],status='independent',rationale='Separate biological allocations explicitly interpreted from source methods; synthetic declaration',evidence=[copy.deepcopy(r['evidence'][0]) for r in self.registry['reports'] if r['experiment_id'] in [a,b]]))

    def assemble(self,name='batch'):
        self.assertIsNotNone(batch,'experiment batch assembly is missing')
        registry=self.root/'registry.json';registry.write_text(json.dumps(self.registry))
        spec=self.root/'spec.json';spec.write_text(json.dumps(self.spec))
        return batch.assemble(registry,spec,self.root/name)

    def test_two_experiments_namespace_ids_and_all_covariance_cells(self):
        self.add('R1','E1');self.add('R2','E2',self.second());self.independent()
        p=self.assemble();result=batch.validate(p)
        self.assertEqual(result['independent_experiment_count'],2)
        self.assertEqual(result['analysis_status'],'eligible_few_experiments')
        data=json.loads((p.parent/'input.json').read_text());self.assertEqual(data['schema_version'],2)
        comparisons=data['comparisons'];self.assertEqual(len(comparisons),4)
        self.assertEqual(len({c['id'] for c in comparisons}),4)
        self.assertEqual(len({c['control']['cohort']['id'] for c in comparisons}),2)
        self.assertEqual(len({s['id'] for s in data['sources']}),2)
        with (p.parent/'prepared/covariance.csv').open() as stream:matrix=list(csv.DictReader(stream))
        self.assertEqual(len(matrix),16)
        byid={c['id']:c for c in comparisons}
        for row in matrix:
            a,b=byid[row['row_id']],byid[row['col_id']]
            def variance(arm):return (arm['error']['value']/arm['mean']['value'])**2/arm['n']['biological_n']
            expected=variance(a['control'])+(variance(a['treatment']) if a['id']==b['id'] else 0) if a['study_id']==b['study_id'] else 0
            self.assertAlmostEqual(float(row['covariance']),expected)
        mapping=json.loads((p.parent/'mapping.json').read_text())
        self.assertEqual({r['report_id'] for r in mapping['reports']},{'R1','R2'})
        self.assertTrue(all(m['physical_locator'] and m['component_bindings'] for r in mapping['reports'] for m in r['members']))

    def test_md_all_covariance_cells_keep_unequal_biological_counts(self):
        self.add('R1','E1');self.add('R2','E2',self.second());self.independent();self.spec['measure']='MD'
        p=self.assemble();data=json.loads((p.parent/'input.json').read_text())
        byid={c['id']:c for c in data['comparisons']}
        self.assertEqual(sorted(c['treatment']['n']['biological_n'] for c in byid.values()),[2,2,3,3])
        with (p.parent/'prepared/covariance.csv').open() as stream:matrix=list(csv.DictReader(stream))
        self.assertEqual(len(matrix),16)
        for row in matrix:
            a,b=byid[row['row_id']],byid[row['col_id']]
            def variance(arm):return arm['error']['value']**2/arm['n']['biological_n']
            expected=variance(a['control'])+(variance(a['treatment']) if a['id']==b['id'] else 0) if a['study_id']==b['study_id'] else 0
            self.assertAlmostEqual(float(row['covariance']),expected)

    def test_multiple_relabelled_reports_same_experiment_deduplicate_once(self):
        self.add('R1','E1')
        recipe=copy.deepcopy(self.fixture.recipe)
        for g in recipe['groups']:g['group_id']='alias_'+g['group_id']
        for m in recipe['members']:m['group_id']='alias_'+m['group_id'];m['unit_id']='alias_'+m['unit_id']
        self.add('R2','E1',recipe)
        selection=self.spec['selections'][-1];selection['control_group_id']='alias_c'
        for t in selection['treatments']:t['group_id']='alias_'+t['group_id']
        p=self.assemble();result=batch.validate(p)
        self.assertEqual(result['independent_experiment_count'],1)
        self.assertEqual(result['analysis_status'],'descriptive_single_experiment')
        self.assertEqual(len(json.loads((p.parent/'input.json').read_text())['comparisons']),2)
        dispositions=json.loads((p.parent/'dispositions.json').read_text())
        self.assertEqual(sum(x['status']=='duplicate' for x in dispositions['comparisons']),2)

    def test_explicit_subset_is_supported_without_default_dose(self):
        self.add('R1','E1');self.spec['selections'][0]['treatments']=self.spec['selections'][0]['treatments'][:1]
        p=self.assemble();self.assertEqual(len(json.loads((p.parent/'input.json').read_text())['comparisons']),1)
        d=json.loads((p.parent/'dispositions.json').read_text())
        self.assertTrue(any(x['group_id']=='z' and x['status']=='not_selected' for x in d['groups']))

    def test_unknown_identity_and_independence_do_not_enter_primary(self):
        self.add('R1','E1');self.add('R2','E2',self.second())
        for mode in ['missing','pending','empty_evidence','unknown_report']:
            original=copy.deepcopy(self.registry)
            if mode!='missing':self.independent()
            if mode=='pending':self.registry['relations'][0]['status']='pending'
            if mode=='empty_evidence':self.registry['relations'][0]['evidence']=[]
            if mode=='unknown_report':self.registry['reports'][1].update(status='pending',experiment_id=None)
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.assemble('bad-'+mode)
            self.registry=original

    def test_duplicate_physical_members_cannot_be_claimed_independent(self):
        self.add('R1','E1');self.add('R2','E2');self.independent()
        with self.assertRaisesRegex(ValueError,'physical|overlap'):self.assemble()

    def test_same_experiment_conflicting_or_unclear_membership_rejects(self):
        self.add('R1','E1');self.add('R2','E1',self.second())
        with self.assertRaisesRegex(ValueError,'membership|overlap|conflict'):self.assemble('conflict')
        self.registry['reports'].pop();self.spec['selections'].pop();self.add('R3','E1')
        s=self.spec['selections'][-1];s['control_arm_id']='other_control'
        with self.assertRaisesRegex(ValueError,'physical|overlap|conflict'):self.assemble('relabel')

    def test_comparison_aliases_of_identical_physical_observations_deduplicate(self):
        self.add('R1','E1');self.add('R2','E1')
        for treatment in self.spec['selections'][1]['treatments']:
            treatment['comparison_id']='alias_'+treatment['comparison_id']
        p=self.assemble();self.assertEqual(len(json.loads((p.parent/'input.json').read_text())['comparisons']),2)
        d=json.loads((p.parent/'dispositions.json').read_text())
        self.assertEqual(sum(r['status']=='duplicate' for r in d['comparisons']),2)
        self.assertEqual(len({r['batch_comparison_id'] for r in d['comparisons']}),2)

    def test_long_original_ids_stay_bounded_and_replay_stable(self):
        rid='R'*80;eid='E'*80;self.add(rid,eid)
        selection=self.spec['selections'][0];selection['control_arm_id']='C'*80
        for index,treatment in enumerate(selection['treatments']):
            treatment['arm_id']=str(index)+'A'*79;treatment['comparison_id']=str(index)+'B'*79
        p=self.assemble();q=self.assemble('again')
        self.assertEqual((p.parent/'input.json').read_bytes(),(q.parent/'input.json').read_bytes())
        data=json.loads((p.parent/'input.json').read_text())
        self.assertTrue(all(len(c['id'])<80 and len(c['study_id'])<80 for c in data['comparisons']))

    def test_raw_tamper_rehashed_outer_inventory_still_replays_source(self):
        self.add('R1','E1');p=self.assemble()
        target=p.parent/'packages/r0001/derived.json';value=json.loads(target.read_text())
        value['summaries'][0]['mean']='999';target.write_text(json.dumps(value))
        summary=p.parent/'packages/r0001/summary.json';m=json.loads(summary.read_text())
        m['artifacts']['derived.json']=fixtures.raw.io.pin(summary.parent,'derived.json');summary.write_text(json.dumps(m))
        manifest=json.loads(p.read_text());manifest['files']={n:fixtures.raw.io.pin(p.parent,n) for n in manifest['files']};p.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'replay'):batch.validate(p)

    def test_native_context_and_measurement_mismatch_rejects(self):
        self.add('R1','E1')
        for key,value in [('label','Different outcome'),('unit','g'),('normalization','per plant'),('time','later'),('depth','other')]:
            recipe=self.second()
            if key in ['time','depth']:recipe['experiment'][key]=value
            elif key=='normalization':
                recipe['experiment'][key]=value
                for c in recipe['table']['components']:c[key]=value
                for o in recipe['outcomes']:o[key]=value
            elif key=='unit':
                for c in recipe['table']['components']:c[key]=value
                for o in recipe['outcomes']:o[key]=value
            else:recipe['outcomes'][1][key]=value
            self.add('R2','E2',recipe,'mismatch-'+key);self.independent()
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'compatib'):self.assemble('bad-'+key)
            self.registry['reports'].pop();self.registry['experiments'].pop();self.registry['relations'].clear();self.spec['selections'].pop()

    def test_registry_decisions_are_attributed_and_not_truth_certificates(self):
        self.add('R1','E1');p=self.assemble()
        mapping=json.loads((p.parent/'mapping.json').read_text())
        self.assertEqual(mapping['decision'],self.registry['decision'])
        self.assertIn('not scientific truth',mapping['interpretation'])
        del self.registry['decision']
        with self.assertRaises(ValueError):self.assemble('unattributed')

    def test_pending_and_excluded_unselected_reports_are_retained(self):
        self.add('R1','E1');self.add('R2','E2',self.second());self.independent()
        self.add('R3','E1');self.add('R4','E1');self.spec['selections']=self.spec['selections'][:2]
        self.registry['reports'][2].update(status='pending',experiment_id=None)
        self.registry['reports'][3].update(status='excluded',experiment_id=None)
        p=self.assemble();self.assertEqual(batch.validate(p)['independent_experiment_count'],2)
        d=json.loads((p.parent/'dispositions.json').read_text())
        self.assertEqual({r['report_id']:r['status'] for r in d['reports']},dict(R1='selected',R2='selected',R3='pending',R4='excluded'))

    def test_same_experiment_reports_can_add_explicit_disjoint_arms(self):
        self.add('R1','E1');self.add('R2','E1')
        self.spec['selections'][0]['treatments']=self.spec['selections'][0]['treatments'][:1]
        self.spec['selections'][1]['treatments']=self.spec['selections'][1]['treatments'][1:]
        p=self.assemble();self.assertEqual(len(json.loads((p.parent/'input.json').read_text())['comparisons']),2)
        self.assertEqual(batch.validate(p)['independent_experiment_count'],1)

    def test_same_native_sheet_analyst_table_alias_is_not_new_members(self):
        helper=tables.RawUnitTableTests();helper.setUp();self.addCleanup(helper.doCleanups)
        recipe=helper.tabular('xlsx')
        shutil.copy(helper.root/'input/values.xlsx',self.root/'input/values.xlsx')
        self.add('R1','E1',recipe);recipe=copy.deepcopy(recipe);recipe['table']['table_id']='alias'
        self.add('R2','E1',recipe)
        p=self.assemble();self.assertEqual(len(json.loads((p.parent/'input.json').read_text())['comparisons']),2)

    def test_evidence_must_match_physical_source(self):
        self.add('R1','E1');self.registry['reports'][0]['evidence'][0]['quote']='Invented source words'
        with self.assertRaises(ValueError):self.assemble()

    def test_two_native_sheets_one_file_are_distinct_experiments(self):
        helper=tables.RawUnitTableTests();helper.setUp();self.addCleanup(helper.doCleanups)
        rows=tables.xlsx_rows(helper.rows);other=copy.deepcopy(helper.rows)
        for row in other[1:]:row[1]+=3
        body=workbook(rows,sheets='<sheet name="raw plots" sheetId="42" r:id="rActual"/><sheet name="other experiment" sheetId="9" r:id="rOther"/>',workbook_rels=relationship('rActual','worksheets/unusual7.xml')+relationship('rOther','worksheets/other.xml'),extra=[('xl/worksheets/other.xml',worksheet(tables.xlsx_rows(other)))])
        recipe=helper.tabular('xlsx',body=body)
        # Copy raw input into this fixture's input root, preserving recipe references.
        shutil.copy(helper.root/'input/values.xlsx',self.root/'input/values.xlsx')
        self.add('R1','E1',recipe)
        recipe=copy.deepcopy(recipe);recipe['table'].update(sheet_id='9',sheet_name='other experiment',table_id='analyst_other')
        self.add('R2','E2',recipe);self.independent()
        p=self.assemble();self.assertEqual(batch.validate(p)['independent_experiment_count'],2)

    def test_rehashed_artifacts_fail_semantic_replay_and_extra_directories_reject(self):
        self.add('R1','E1');p=self.assemble()
        for name in ['input.json','mapping.json','dispositions.json','prepared/input.json']:
            target=self.root/('tamper-'+name.replace('/','-'));shutil.copytree(p.parent,target)
            (target/name).write_bytes((target/name).read_bytes()+b' ')
            m=json.loads((target/'manifest.json').read_text())
            m['files']={n:fixtures.raw.io.pin(target,n) for n in m['files']}
            (target/'manifest.json').write_text(json.dumps(m))
            with self.subTest(name=name),self.assertRaises(ValueError):batch.validate(target/'manifest.json')
        (p.parent/'empty').mkdir()
        with self.assertRaises(ValueError):batch.validate(p)

    def test_relocated_no_site_cli_and_md(self):
        self.add('R1','E1');self.add('R2','E2',self.second());self.independent();self.spec['measure']='MD'
        p=self.assemble();moved=self.root/'moved';shutil.move(str(p.parent),moved)
        for r in self.registry['reports']:shutil.rmtree(Path(r['summary']).parent)
        shutil.rmtree(self.root/'input')
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.experiment_batch','validate',str(moved/'manifest.json')],cwd=fixtures.ROOT,capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertTrue(batch.validate(moved/'manifest.json')['validated'])

    def test_original_v1_creator_byte_compatibility(self):
        self.add('R1','E1');self.add('R2','E2',self.second());self.independent();current=self.assemble()
        baseline=self.root/'parent-runtime';baseline.mkdir()
        archive=subprocess.run(['git','archive','a2f5d801b608b779147876690c5424b17cebc813','research_pipeline','skills/ecology-meta-extraction','skills/ecology-meta-analysis'],cwd=fixtures.ROOT,capture_output=True,check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as reader:reader.extractall(baseline)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.experiment_batch','assemble',str(self.root/'registry.json'),str(self.root/'spec.json'),'--out',str(self.root/'original-v1')],cwd=baseline,capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        def payload(root):return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
        self.assertEqual(payload(current.parent),payload(self.root/'original-v1'))
        self.assertTrue(batch.validate(self.root/'original-v1/manifest.json')['validated'])

    @unittest.skipUnless(Path(RSCRIPT).exists() and bool(RLIBRARY) and Path(RLIBRARY).is_dir(),'Actual project R library not configured')
    def test_actual_r_keeps_two_experiments_and_four_effects(self):
        self.add('R1','E1');self.add('R2','E2',self.second());self.independent();p=self.assemble()
        script=fixtures.ROOT/'skills/ecology-meta-analysis/scripts/analyze.R'
        run=subprocess.run([RSCRIPT,'--vanilla',str(script),str(p.parent/'prepared'),str(self.root/'models'),'--python',sys.executable,'--library',RLIBRARY],capture_output=True,text=True,timeout=90)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        result=json.loads((self.root/'models/results.json').read_text())
        self.assertTrue(all(r['k']==2 and r['n_effects']==4 for r in result['models']))

if __name__=='__main__':unittest.main()
