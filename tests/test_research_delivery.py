"""Synthetic engineering delivery fixtures, never independent scientific evidence."""
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import unittest
from unittest import mock
import test_review_methods as mf

ROOT = Path(__file__).resolve().parents[1]
PRESENT = (ROOT/'research_pipeline/research_delivery.py').exists()

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def tree(path): return {p.relative_to(path).as_posix():p.read_bytes() for p in path.rglob('*') if p.is_file()}

class AvailabilityTests(unittest.TestCase):
    def test_delivery_available(self):
        self.assertTrue(PRESENT, 'derived research delivery implementation absent')

@unittest.skipUnless(PRESENT, 'first RED: implementation absent')
class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.d=importlib.import_module('research_pipeline.research_delivery')
        self.f=mf.MethodsTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.root

    def methods(self, screening=False, pool=False):
        if pool:self.f.qualified_pool()
        if screening:
            self.f.screening(count=3,origin='actual_supplied',excluded_last=True)
            self.f.value['decision_reasons']=[dict(decision_id='title_abstract2',kind='eligibility',rationale='Outside scope')]
        self.f.assess();self.manifest=self.root/'methods/manifest.json'
        return self.manifest

    def build(self, **kw):
        return self.d.build(self.manifest,self.root/'delivery',expected_sha256=digest(self.manifest),**kw)

    def test_missing_screening_unknown_and_native_claims_not_promoted(self):
        self.methods();before=tree(self.manifest.parent);m=self.build();r=self.d.validate(m)
        self.assertEqual(before,tree(self.manifest.parent))
        self.assertIsNone(r['counts']['screening_reports'])
        self.assertIsNone(r['counts']['occurrences'])
        self.assertIsNone(r['counts']['excluded_reports'])
        self.assertEqual(r['deviations']['status'],'unknown')
        self.assertEqual([c['supported'] for c in r['native_methods']['claims']],[True,False,False])
        self.assertEqual(r['counts']['source_files'],1)
        self.assertFalse(r['scientific_approval_assessed'])
        self.assertIn('unknown',(m.parent/'exclusions.csv').read_text())

    def test_native_partition_exclusions_and_views_preserved(self):
        self.methods(screening=True);r=self.d.validate(self.build())
        self.assertEqual(r['counts']['screening_reports'],3)
        self.assertEqual(r['counts']['occurrences'],3)
        self.assertEqual(r['counts']['excluded_reports'],1)
        self.assertEqual(r['screening']['selected_view']['origin'],'actual_supplied')
        self.assertEqual(len(r['exclusions']),1)
        self.assertEqual(r['exclusions'][0]['decision_id'],'title_abstract2')
        self.assertEqual(r['exclusions'][0]['kind'],'eligibility')

    def test_effects_models_scenarios_studies_distinct_and_actual_metadata(self):
        self.f.f.package();p=self.root/'results.json';v=json.loads(p.read_text())
        v.update(effect_definition='Synthetic MD definition',warnings=['Synthetic fit warning'],versions={'R':'synthetic'},leave_one_study=[{'scenario_id':'main','omitted_study':'A'}])
        v['models'][0].update(test='knha',df=1,variance_method='Synthetic declared variance')
        v['models'].append(dict(v['models'][0],method='FE',test='z',df=None))
        p.write_text(json.dumps(v));self.f.f.evidence['analyses'][0]['results']=mf.pin(p)
        self.f.f.evaluate('models-run');self.f.run=self.root/'models-run';self.f.value['run_manifest_sha256']=digest(self.f.run/'manifest.json')
        self.f.assess();self.manifest=self.root/'methods/manifest.json';r=self.d.validate(self.build())
        self.assertEqual(r['counts']['effects'],2);self.assertEqual(r['counts']['models'],2)
        self.assertEqual(r['counts']['declared_study_ids'],2)
        self.assertEqual(r['analyses'][0]['scenarios'][0]['declared_study_count'],2)
        self.assertEqual(r['analyses'][0]['models'][0]['test'],'knha')
        self.assertEqual(r['analyses'][0]['leave_one_study'],v['leave_one_study'])
        self.assertEqual(r['analyses'][0]['effect_definition'],'Synthetic MD definition')
        self.assertIsNone(r['analyses'][0]['effect_method'])

    def test_notes_exact_binding_fenced_evidence_and_missing_vs_declared_empty(self):
        self.methods()
        # Use a guaranteed retained regular file, not an external original.
        source=self.manifest.parent/'run/protocol/protocol.json'
        notes=dict(schema_version='research-delivery-notes/1',methods_manifest_sha256=digest(self.manifest),actor=dict(id='synthetic-analyst',kind='ai'),deviations=[dict(statement='Synthetic attributed deviation',evidence=[dict(path=source.relative_to(self.manifest.parent).as_posix(),sha256=digest(source),locator='question',quote='Does grazing affect enzyme activity?')])])
        p=self.root/'notes.json';p.write_text(json.dumps(notes));r=self.d.validate(self.build(notes_path=p))
        self.assertEqual(r['deviations']['status'],'attributed_declaration')
        shutil.rmtree(self.root/'delivery');notes['methods_manifest_sha256']='0'*64;p.write_text(json.dumps(notes))
        with self.assertRaisesRegex(ValueError,'methods.*SHA|methods.*pin'):self.build(notes_path=p)
        self.assertFalse((self.root/'delivery').exists())
        notes['methods_manifest_sha256']=digest(self.manifest);notes['deviations'][0]['evidence'][0]['path']='../outside';p.write_text(json.dumps(notes))
        with self.assertRaisesRegex(ValueError,'relative|fenced|path'):self.build(notes_path=p)

    def test_assets_exact_results_data_only_and_tamper(self):
        self.methods(pool=True);a=json.loads((self.manifest.parent/'run/evidence.json').read_text())['analyses'][0]
        assets=self.root/'assets';assets.mkdir();shutil.copyfile(self.manifest.parent/'run'/a['results']['path'],assets/'results.json')
        (assets/'analysis-executed.R').write_text('stop("must never run retained code")')
        r=self.d.validate(self.build(execution_assets={a['id']:assets}));self.assertEqual(len(r['execution_assets']),1)
        self.assertFalse(r['execution_assets'][0]['executed_by_delivery'])
        shutil.rmtree(self.root/'delivery');(assets/'results.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'result.*SHA|result.*pin'):self.build(execution_assets={a['id']:assets})

    def test_repin_generated_semantics_and_extra_file_rejected(self):
        self.methods();m=self.build();p=m.parent/'summary.json';v=json.loads(p.read_text());v['counts']['source_files']=99;p.write_text(json.dumps(v))
        value=json.loads(m.read_text());value['files']['summary.json']=digest(p);m.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'replay'):self.d.validate(m)

    def test_no_overwrite_overlap_pin_symlink_limits(self):
        self.methods();before=tree(self.manifest.parent)
        with self.assertRaisesRegex(ValueError,'SHA'):self.d.build(self.manifest,self.root/'delivery',expected_sha256='0'*64)
        with self.assertRaisesRegex(ValueError,'overlap'):self.d.build(self.manifest,self.manifest.parent/'nested',expected_sha256=digest(self.manifest))
        with mock.patch.object(self.d,'MAX_TOTAL',1),self.assertRaisesRegex(ValueError,'byte limit'):self.build()
        self.assertFalse((self.root/'delivery').exists());self.assertEqual(tree(self.manifest.parent),before)
        self.build();old=tree(self.root/'delivery')
        with self.assertRaisesRegex(ValueError,'exists'):self.build()
        self.assertEqual(old,tree(self.root/'delivery'))
        shutil.rmtree(self.root/'delivery');(self.manifest.parent/'bad').symlink_to(self.root/'methods-input.json')
        with self.assertRaisesRegex(ValueError,'symlink'):self.build()

    def test_relocation_and_project_initial_question_stays_null(self):
        from research_pipeline import review_project as p
        self.methods();m=self.build();anchor=digest(m);before=self.d.validate(m)
        moved=self.root/'moved';m.parent.rename(moved);shutil.rmtree(self.manifest.parent)
        self.assertEqual(before,self.d.validate(moved/'manifest.json',anchor))
        project=p.init_project(self.root/'project',question='Different initial question')
        linked=p.link(project,'research_delivery',moved,self.root/'project/linked.json');r=p.status(linked)
        self.assertEqual(r['delivery']['state'],'validated_research_delivery')
        self.assertEqual(r['delivery']['project_binding'],'not_assessed')
        self.assertIsNone(r['requested_inference_fulfilled']);self.assertIsNone(r['workflow_complete'])

    def test_conflicting_native_exclusions_are_not_settled_exclusions(self):
        self.f.screening(origin='actual_supplied')
        p=self.root/'screening-input.json';value=json.loads(p.read_text())
        first=value['decisions'][0];first.update(outcome='exclude',criterion_ids=['ct'])
        other=dict(first,decision_id='disagree',outcome='include',criterion_ids=[],actor_id='second')
        value['decisions'].append(other);value['views'][0]['actor_ids'].append('second')
        p.write_text(json.dumps(value));shutil.rmtree(self.root/'screening')
        sp=importlib.import_module('screening_decisions').build_screening(p,self.root/'screening')
        self.f.value['screening']['receipt_sha256']=sp['sha256']
        self.f.value['decision_reasons']=[dict(decision_id='title_abstract',kind='eligibility',rationale='Synthetic conflicting exclusion')]
        self.f.assess();self.manifest=self.root/'methods/manifest.json';r=self.d.validate(self.build())
        self.assertEqual(r['counts']['excluded_reports'],0);self.assertEqual(r['exclusions'],[])
        self.assertIn('r1',r['screening']['selected_view']['stages']['title_abstract']['search_derived']['conflicted'])

    def test_smd_metadata_is_retained_without_inventing_missing_execution_fields(self):
        self.f.f.package();data=json.loads((self.root/'prepared/input.json').read_text());data['question']['measure']='SMD'
        p=self.root/'smd-input.json';p.write_text(json.dumps(data));shutil.rmtree(self.root/'prepared');mf.run_fixture.PREP.prepare(p,self.root/'prepared')
        result=json.loads((self.root/'results.json').read_text());result.update(question=data['question'],effect_definition='Synthetic Hedges g exact gamma correction',effect_method={'bias_correction':'exact_gamma','variance':'LS'})
        result['models'][0].update(effect_measure="Hedges' g",variance_method='LS',bias_correction='exact_gamma')
        p=self.root/'results.json';p.write_text(json.dumps(result));self.f.f.evidence['analyses'][0]['results']=mf.pin(p)
        self.f.f.evaluate('smd-run');self.f.run=self.root/'smd-run';self.f.value['run_manifest_sha256']=digest(self.f.run/'manifest.json')
        self.f.assess();self.manifest=self.root/'methods/manifest.json';r=self.d.validate(self.build())
        a=r['analyses'][0];self.assertEqual(a['question']['measure'],'SMD')
        self.assertEqual(a['effect_method'],result['effect_method']);self.assertEqual(a['models'][0]['variance_method'],'LS')
        self.assertIsNone(a['versions']);self.assertIsNone(a['leave_one_study'])

    def test_every_generated_file_rederived_even_after_outer_repin(self):
        self.methods();m=self.build();original=tree(m.parent)
        for name in ('report.md','counts.csv','sources.csv','screening-flow.csv','exclusions.csv','methods.csv','results.csv','limitations.csv','reproduce.md'):
            with self.subTest(name=name):
                (m.parent/name).write_bytes(original[name]+b'changed')
                value=json.loads(original['manifest.json']);value['files'][name]=digest(m.parent/name);m.write_text(json.dumps(value))
                with self.assertRaisesRegex(ValueError,'replay'):self.d.validate(m)
                (m.parent/name).write_bytes(original[name]);m.write_bytes(original['manifest.json'])

    def test_json_and_file_limits_and_invalid_notes_preserve_source(self):
        self.methods();before=tree(self.manifest.parent)
        with mock.patch.object(self.d,'MAX_JSON',8),self.assertRaisesRegex(ValueError,'byte limit'):self.build()
        self.assertFalse((self.root/'delivery').exists());self.assertEqual(before,tree(self.manifest.parent))
        p=self.root/'duplicate.json';p.write_text('{"a":1,"a":2}')
        with self.assertRaisesRegex(ValueError,'duplicate'):self.build(notes_path=p)
        assets=self.root/'assets';assets.mkdir();(assets/'results.json').write_text('{}');(assets/'bad').symlink_to(self.manifest)
        with self.assertRaisesRegex(ValueError,'unknown|symlink'):self.build(execution_assets={'unknown':assets})

    def test_absolute_script_cold_start_build_validate_outside_checkout_no_site(self):
        import subprocess
        import sys
        self.methods();script=ROOT/'research_pipeline/research_delivery.py';out=self.root/'cold'
        result=subprocess.run([sys.executable,'-B','-S',str(script),'build',str(self.manifest),'--expected-sha256',digest(self.manifest),'--out',str(out)],cwd='/',capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)
        value=json.loads(result.stdout)
        replay=subprocess.run([sys.executable,'-B','-S',str(script),'validate',value['manifest'],'--expected-sha256',value['sha256']],cwd='/',capture_output=True,text=True,timeout=60)
        self.assertEqual(replay.returncode,0,replay.stderr)
        self.assertIsNone(json.loads(replay.stdout)['counts']['screening_reports'])

    def test_exponent_overflow_json_rejected_and_serialized_output_bounded(self):
        self.methods();path=self.root/'overflow.json';path.write_text('{"number":1e999}')
        with self.assertRaisesRegex(ValueError,'nonfinite'):self.d._load(path)
        with mock.patch.object(self.d,'MAX_JSON',16),self.assertRaisesRegex(ValueError,'JSON.*limit'):self.d._bytes({'long':'x'*100})

    def test_unselected_comparisons_and_repeated_scenarios_do_not_inflate_unique_effects(self):
        self.f.f.package();p=self.root/'prepared/input.json';data=json.loads(p.read_text())
        data['comparisons'].append(dict(id='not_selected',study_id='unselected_study',design='unsupported',exclude_reason='Retained not selected'))
        data['scenarios'].append(dict(data['scenarios'][0],id='alternative',kind='sensitivity'))
        shutil.rmtree(self.root/'prepared');p=self.root/'extra-input.json';p.write_text(json.dumps(data));mf.run_fixture.PREP.prepare(p,self.root/'prepared')
        p=self.root/'results.json';result=json.loads(p.read_text());result['models'].append(dict(result['models'][0],scenario_id='alternative'));p.write_text(json.dumps(result))
        self.f.f.evidence['analyses'][0]['results']=mf.pin(p)
        self.f.f.evaluate('extra-run');self.f.run=self.root/'extra-run';self.f.value['run_manifest_sha256']=digest(self.f.run/'manifest.json')
        self.f.assess();self.manifest=self.root/'methods/manifest.json';r=self.d.validate(self.build())
        self.assertEqual(r['counts']['effects'],2)
        self.assertEqual(r['counts']['effect_rows'],4)
        self.assertEqual(r['counts']['prepared_comparisons'],3)
        self.assertEqual(r['counts']['declared_study_ids'],2)
        self.assertEqual([s['declared_study_count'] for s in r['analyses'][0]['scenarios']],[2,2])

    def test_negative_numeric_result_csv_roundtrip_and_formula_label_escape(self):
        import csv
        self.f.f.package();p=self.root/'results.json';v=json.loads(p.read_text());v['models'][0].update(estimate=-2.0,ci_lower=-3.0,ci_upper=-1.0)
        p.write_text(json.dumps(v));self.f.f.evidence['analyses'][0]['results']=mf.pin(p)
        self.f.f.evaluate('negative-run');self.f.run=self.root/'negative-run';self.f.value['run_manifest_sha256']=digest(self.f.run/'manifest.json')
        self.f.assess();self.manifest=self.root/'methods/manifest.json';m=self.build()
        with (m.parent/'results.csv').open(encoding='utf-8-sig') as stream:row=next(csv.DictReader(stream))
        self.assertEqual(float(row['estimate']),-2.0);self.assertEqual(float(row['ci_lower']),-3.0)
        raw=self.d._csv(('label',),[dict(label='=unsafe()')]).decode('utf-8-sig');self.assertIn("'=unsafe()",raw)

    def test_nonempty_deviation_requires_retained_citation_empty_list_remains_attributed(self):
        self.methods();value=dict(schema_version='research-delivery-notes/1',methods_manifest_sha256=digest(self.manifest),actor=dict(id='synthetic',kind='ai'),deviations=[dict(statement='Uncited declaration',evidence=[])])
        path=self.root/'notes.json';path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'evidence|citation'):self.build(notes_path=path)
        value['deviations']=[];path.write_text(json.dumps(value));r=self.d.validate(self.build(notes_path=path))
        self.assertEqual(r['deviations']['status'],'attributed_declaration');self.assertEqual(r['deviations']['deviations'],[])

    def test_native_partition_flow_is_readable_and_replayable(self):
        import csv
        self.methods(screening=True);m=self.build();path=m.parent/'screening-flow.csv'
        self.assertTrue(path.is_file(),'native partition CSV missing')
        with path.open(encoding='utf-8-sig') as stream:rows=list(csv.DictReader(stream))
        row=next(r for r in rows if r['stage']=='title_abstract' and r['group']=='search_derived' and r['partition']=='exclude')
        self.assertEqual(int(row['count']),1);self.assertEqual(json.loads(row['report_ids']),['r3'])
        self.assertIn('search_derived',(m.parent/'report.md').read_text())

    def test_retained_evidence_paths_reject_windows_separators(self):
        self.methods()
        with self.assertRaisesRegex(ValueError,'relative|path'):self.d._relative(self.manifest.parent,'..\\outside')

    def test_complete_portable_bundle_and_closed_delivery_relocate_without_site(self):
        import os
        import subprocess
        import sys
        from tools import build_skill_bundle
        self.methods();m=self.build();anchor=digest(m)
        bundle=build_skill_bundle.build_bundle(self.root/'bundle')
        moved=self.root/'moved-bundle';bundle.rename(moved)
        delivery=self.root/'closed-delivery';m.parent.rename(delivery);shutil.rmtree(self.manifest.parent)
        env=dict(os.environ);env.pop('PYTHONPATH',None)
        result=subprocess.run([sys.executable,'-B','-S',str(moved/'research_pipeline/research_delivery.py'),'validate',str(delivery/'manifest.json'),'--expected-sha256',anchor],cwd='/',env=env,capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(json.loads(result.stdout)['scientific_approval_assessed'])

    def test_readable_prepared_design_and_attributed_report_source_mapping(self):
        import csv
        self.methods(pool=True);m=self.build();text=(m.parent/'report.md').read_text()
        self.assertIn('Prepared supported design:',text)
        self.assertIn('Prepared variance method:',text)
        self.assertTrue((m.parent/'sources.csv').is_file(),'attributed sources table missing')
        with (m.parent/'sources.csv').open(encoding='utf-8-sig') as stream:rows=list(csv.DictReader(stream))
        row=next(r for r in rows if r['report_id']=='r1')
        self.assertEqual(row['title'],'Synthetic report');self.assertEqual(row['doi_status'],'unknown')
        self.assertEqual(row['source_id'],'paper');self.assertEqual(len(json.loads(row['study_links'])),2)

    def test_file_growth_after_initial_stat_hits_active_read_limit(self):
        path=self.root/'growing.bin';path.write_bytes(b'12345678');original=self.d.os.fdopen
        class GrowingStream:
            def __init__(self,stream):self.stream=stream;self.first=True
            def __enter__(self):return self
            def __exit__(self,*args):self.stream.close()
            def fileno(self):return self.stream.fileno()
            def read(self,count):
                value=self.stream.read(count)
                if self.first:
                    self.first=False
                    with path.open('ab') as output:output.write(b'x'*100)
                return value
        with mock.patch.object(self.d.os,'fdopen',side_effect=lambda *args,**kwargs:GrowingStream(original(*args,**kwargs))):
            with self.assertRaisesRegex(ValueError,'during read'):self.d._raw(path,8)

    def test_leave_one_study_missing_effect_denominator_stays_unknown(self):
        import csv
        self.f.f.package();path=self.root/'results.json';value=json.loads(path.read_text())
        value['leave_one_study']=[dict(scenario_id='main',omitted_study='A'),dict(scenario_id='main',omitted_study='B',n_effects=None)]
        path.write_text(json.dumps(value));self.f.f.evidence['analyses'][0]['results']=mf.pin(path)
        self.f.f.evaluate('loo-run');self.f.run=self.root/'loo-run';self.f.value['run_manifest_sha256']=digest(self.f.run/'manifest.json')
        self.f.assess();self.manifest=self.root/'methods/manifest.json';m=self.build();r=self.d.validate(m)
        with (m.parent/'results.csv').open(encoding='utf-8-sig') as stream:rows=[r for r in csv.DictReader(stream) if r['record_kind']=='leave_one_study']
        self.assertEqual([r['n_effects'] for r in rows],['',''])
        self.assertNotIn('n_effects',r['analyses'][0]['leave_one_study'][0]);self.assertIsNone(r['analyses'][0]['leave_one_study'][1]['n_effects'])
