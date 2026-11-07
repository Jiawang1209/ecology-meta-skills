"""Actual dual/V1 and geometry lifecycle; host reports only describe process state."""
import copy
import importlib
import importlib.util
from pathlib import Path
import shutil
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_dual_agent_review import TARGET
from test_extraction import FIXTURE, missing, reported
from test_v11 import v11_dataset, count
from test_figure_pick_review import _figure, Image
from research_pipeline import review_support as io
from research_pipeline import dual_agent_review as dual

CAP = dict(host_limit=4, external_active=0, configured_limit=None,
           resource_limit=None, source='actual test host child slots', observed_at='2026-11-07T00:00:00Z')
STOP = dict(state='stopped', source='host observed process exited', observed_at='2026-11-07T00:01:00Z')


class AdaptiveProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/'source.txt'; shutil.copyfile(FIXTURE, self.source)
        self.data = v11_dataset(); self.data['sources'][0]['path'] = str(self.source)
        self.data['protocol']['coverage'] = [TARGET]
        self.plan = dict(schema_version=dual.PLAN, question='MBC?',
                         sources=[dict(source_id='S1',path=str(self.source))],
                         coverage=[TARGET],figure_panels=[])
        self.write(self.root/'plan.json',self.plan)
        self.spec = dict(schema_version='adaptive-dual-project@1',project_id='synthetic',
                         papers=[dict(paper_id=p,plan_path='plan.json',material_gaps=[]) for p in ('P1','P2')],policy={})

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.adaptive_project'),
                             'adaptive coordinator is absent')
        return importlib.import_module('research_pipeline.adaptive_project')

    def write(self,path,value):
        io.write_json(path,value); return path

    def project(self):
        return self.api().init_project(self.write(self.root/'spec.json',self.spec),self.root/'project')

    def start(self, project, task='P1:E', handle=None):
        payload=self.api().reserve(project,task,CAP)
        self.api().bind(project,payload['attempt_id'],handle or '/root/'+task)
        return payload

    def result(self,payload,data=None,actor=None):
        out=Path(payload['output_dir'])
        draft=copy.deepcopy(self.data if data is None else data)
        # Only own source input is reachable through the worker's payload.
        draft['sources'][0]['path']=str(Path(payload['session_manifest']).parent/'sources/0000.source')
        self.write(out/'v1.json',draft)
        return self.write(out/'submission.json',dict(role=payload['role'],actor=actor or '/root/'+payload['task_id'],
                         source_only=True,extraction_path='v1.json',figures={}))

    def complete(self,project,task,data=None):
        payload=self.start(project,task)
        self.api().observe(project,payload['attempt_id'],STOP)
        self.api().submit(project,payload['attempt_id'],self.result(payload,data))
        return payload

    def test_execution_mode_is_explicit_and_propagates_without_claiming_real_models(self):
        self.spec['execution_mode']='simulation'
        p=self.project()
        self.assertEqual(self.api().status(p)['execution_mode'],'simulation')
        self.assertEqual(self.api().reserve(p,'P1:E',CAP)['execution_mode'],'simulation')

    def test_two_papers_have_independent_sessions_and_source_only_attempt_inputs(self):
        p=self.project(); status=self.api().status(p)
        self.assertEqual(set(status['ready_actions']),{'P1:E','P1:R','P2:E','P2:R'})
        self.assertEqual(status['active_count'],0)
        a=self.api().reserve(p,'P1:E',CAP); b=self.api().reserve(p,'P1:R',CAP)
        self.assertNotEqual(a['session_manifest'],b['session_manifest'])
        self.assertNotEqual(a['output_dir'],b['output_dir'])
        self.assertEqual(a['session_id'],b['session_id'])
        self.assertTrue(a['source_only']); self.assertNotIn('comparison_manifest',a)
        self.assertTrue(a['trusted_instructions']); self.assertTrue(a['trusted_tools'])
        self.assertFalse(any('peer' in k or 'project' in k for k in a))
        self.assertEqual(self.api().status(p)['active_count'],2)
        self.assertRaises(ValueError,self.project)

    def test_stopped_actor_and_own_path_fences_before_real_seal(self):
        p=self.project(); payload=self.start(p); path=self.result(payload)
        self.assertRaises(ValueError,self.api().submit,p,payload['attempt_id'],path)
        self.assertRaises(ValueError,self.api().observe,p,payload['attempt_id'],dict(STOP,source=''))
        self.api().observe(p,payload['attempt_id'],STOP)
        wrong=self.result(payload,actor='/root/not-the-bound-reader')
        self.assertRaises(ValueError,self.api().submit,p,payload['attempt_id'],wrong)
        path=self.result(payload); outside=self.root/'stolen.json';shutil.copyfile(path,outside)
        self.assertRaises(ValueError,self.api().submit,p,payload['attempt_id'],outside)
        sub=io.load(path);sub['extraction_path']=str(self.root/'plan.json');self.write(path,sub)
        self.assertRaises(ValueError,self.api().submit,p,payload['attempt_id'],path)
        path=self.result(payload); receipt=self.api().submit(p,payload['attempt_id'],path)
        self.assertEqual(dual.validate(receipt)['actor'],'/root/P1:E')
        self.assertFalse(dual.validate(receipt)['analysis_ready'])

    def test_capacity_is_global_shrink_unknown_and_strict(self):
        p=self.project();self.api().reserve(p,'P1:E',dict(CAP,host_limit=1))
        self.assertRaises(ValueError,self.api().reserve,p,'P2:E',dict(CAP,host_limit=1))
        self.assertRaises(ValueError,self.api().reserve,p,'P1:R',dict(CAP,host_limit=0))
        self.assertRaises(ValueError,self.api().reserve,p,'P1:R',dict(CAP,host_limit=None))
        for key in ('host_limit','external_active','configured_limit','resource_limit'):
            self.assertRaises(ValueError,self.api().reserve,p,'P1:R',dict(CAP,**{key:True}))
        self.assertEqual(self.api().status(p)['active_count'],1)

    def test_budget_and_configured_capacity_guard(self):
        self.spec['policy']=dict(max_in_flight=1,max_agent_calls=1)
        p=self.project();a=self.start(p)
        self.assertRaises(ValueError,self.api().reserve,p,'P2:R',CAP)
        self.api().observe(p,a['attempt_id'],STOP)
        self.api().submit(p,a['attempt_id'],self.result(a))
        self.assertRaises(ValueError,self.api().reserve,p,'P2:R',CAP)
        self.assertEqual(self.api().status(p)['agent_calls_observed'],1)

    def test_agreed_unknown_finishes_without_adjudication_and_preserves_flags(self):
        self.spec['papers'][0]['material_gaps']=['supplement unavailable']
        p=self.project();self.complete(p,'P1:E');self.complete(p,'P1:R')
        self.api().advance(p,'P1');s=self.api().status(p,deep=True)
        paper=next(x for x in s['papers'] if x['paper_id']=='P1')
        self.assertEqual(paper['status'],'completed_with_unresolved')
        self.assertTrue(paper['has_material_gaps']);self.assertTrue(paper['scientific_unresolved'])
        self.assertNotIn('P1:A',s['ready_actions'])
        self.assertTrue(paper['selection'])
        self.assertFalse(s['analysis_ready']);self.assertFalse(s['human_reviewed'])

    def test_actual_disagreement_creates_one_adjudication_bound_to_comparison(self):
        p=self.project();b=copy.deepcopy(self.data);b['observations'][0]['fields']['mean']['value']=211
        self.complete(p,'P1:E');self.complete(p,'P1:R',b);self.api().advance(p,'P1')
        self.assertIn('P1:A',self.api().status(p)['ready_actions'])
        a=self.start(p,'P1:A');comparison=dual.validate(a['comparison_manifest'])
        self.assertFalse(a['source_only']);self.assertEqual(a['role'],'adjudicator')
        decisions=dict(comparison_id=comparison['comparison_id'],actor='/root/P1:A',decisions=[])
        path=self.write(Path(a['output_dir'])/'decisions.json',decisions)
        self.api().observe(p,a['attempt_id'],STOP);self.api().submit(p,a['attempt_id'],path)
        self.api().advance(p,'P1');s=self.api().status(p,deep=True)
        self.assertEqual(next(x for x in s['papers'] if x['paper_id']=='P1')['status'],'completed_with_unresolved')
        self.assertNotIn('P1:A',s['ready_actions'])

    def test_optional_sd_absence_with_known_se_does_not_create_scientific_gap(self):
        fields=self.data['observations'][0]['fields']
        fields['n']=fields['analysed_n']=count(3)
        fields['se']=reported(2);fields['sd']=missing()
        fields['central_statistic_type']=reported('mean')
        fields['error_type']=reported('SE')
        p=self.project();self.complete(p,'P1:E');self.complete(p,'P1:R');self.api().advance(p,'P1')
        paper=self.api().status(p)['papers'][0]
        self.assertFalse(paper['scientific_unresolved'])
        self.assertEqual(paper['status'],'completed')

    def test_fast_status_does_not_rehash_sources_deep_status_checks_closure(self):
        p=self.project();source=p.parent/'papers/P1/session/sources/0000.source'
        source.write_text('changed')
        self.assertEqual(self.api().status(p)['active_count'],0)
        self.assertRaises(ValueError,self.api().status,p,True)
        self.assertRaises(ValueError,self.api().reserve,p,'P1:E',CAP)

    def test_strict_schema_and_source_revision_are_not_silently_rewritten(self):
        for policy in ({'max_in_flight':True},{'max_agent_calls':False},{'max_adjudications_per_paper':2}):
            self.spec['policy']=policy
            self.assertRaises(ValueError,self.project)
        self.spec['policy']={};p=self.project()
        self.source.write_text('source changed after freeze')
        # Original path no longer matters: immutable frozen bytes are authoritative.
        a=self.api().reserve(p,'P1:E',CAP);self.assertTrue(Path(a['session_manifest']).is_file())
        manifest=io.load(p);manifest['policy']['max_agent_calls']=999;self.write(p,manifest)
        self.assertRaises(ValueError,self.api().status,p)

    def test_concurrent_process_admission_reserves_only_one_global_slot(self):
        p=self.project()
        script="from research_pipeline import adaptive_project as a; import json,sys; a.reserve(sys.argv[1],sys.argv[2],json.loads(sys.argv[3]))"
        processes=[subprocess.Popen([sys.executable,'-c',script,str(p),task,io.canonical(dict(CAP,host_limit=1))],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE) for task in ('P1:E','P2:E')]
        codes=[]
        for process in processes:
            process.communicate(timeout=20);codes.append(process.returncode)
        self.assertEqual(sorted(codes),[0,1])
        self.assertEqual(self.api().status(p)['active_count'],1)

    def test_exact_return_is_idempotent_changed_return_and_peer_source_reject(self):
        p=self.project();a=self.start(p);b=self.start(p,'P1:R')
        path=self.result(a);draft=io.load(Path(a['output_dir'])/'v1.json')
        draft['sources'][0]['path']=str(Path(b['session_manifest']).parent/'sources/0000.source')
        self.write(Path(a['output_dir'])/'v1.json',draft)
        self.api().observe(p,a['attempt_id'],STOP)
        self.assertRaises(ValueError,self.api().submit,p,a['attempt_id'],path)
        path=self.result(a);receipt=self.api().submit(p,a['attempt_id'],path)
        seq=self.api().status(p)['event_seq']
        self.assertEqual(self.api().submit(p,a['attempt_id'],path),receipt)
        self.assertEqual(self.api().status(p)['event_seq'],seq)
        data=io.load(path);data['figures']={'A':'invented'};self.write(path,data)
        self.assertRaises(ValueError,self.api().submit,p,a['attempt_id'],path)

    def append_event(self,p,kind,changes):
        state=self.api().status(p)
        event=dict(seq=state['event_seq']+1,previous_hash=state['event_hash'],kind=kind,
                   at='2026-11-07T00:00:00Z',patch=changes)
        event['hash']=io.fingerprint(event)
        return self.write(p.parent/'events'/f"{event['seq']:08d}.json",event)

    def test_rehashed_advance_cannot_complete_running_paper_without_typed_evidence(self):
        p=self.project();self.start(p)
        paper=copy.deepcopy(self.api().status(p)['papers'][0])
        paper.update(status='completed',scientific_unresolved=False,has_material_gaps=False)
        self.append_event(p,'advance',dict(papers={'P1':paper}))
        self.assertRaises(ValueError,self.api().status,p)
        self.assertRaises(ValueError,self.api().status,p,True)

    def test_deep_recomputes_terminal_scientific_flags_from_actual_typed_artifacts(self):
        p=self.project();self.complete(p,'P1:E');self.complete(p,'P1:R');self.api().advance(p,'P1')
        event_path=sorted((p.parent/'events').glob('*.json'))[-1]
        event=io.load(event_path);paper=event['patch']['papers']['P1']
        paper.update(status='completed',scientific_unresolved=False,has_material_gaps=False)
        event['hash']=io.fingerprint({k:v for k,v in event.items() if k!='hash'})
        self.write(event_path,event)
        self.assertRaises(ValueError,self.api().status,p,True)

    def test_replay_rejects_unknown_event_keys_unsupported_kinds_and_counter_changes(self):
        p=self.project();self.start(p)
        for kind,changes in (('recover',{}),('retry',{}),('advance',dict(agent_calls_observed=99)),
                             ('advance',dict(papers={'P1':dict(self.api().status(p)['papers'][0],extra=True)}))):
            event=self.append_event(p,kind,changes)
            self.assertRaises(ValueError,self.api().status,p)
            event.unlink()

    def test_runtime_closure_fences_real_geometry_dependency_and_dispatcher_drift(self):
        api=self.api();base=Path(api.BASE);copied=self.root/'runtime-copy'
        shutil.copytree(base/'research_pipeline',copied/'research_pipeline')
        shutil.copytree(base/'skills/ecology-meta-extraction',copied/'skills/ecology-meta-extraction')
        instructions=[copied/path.relative_to(base) for path in api.INSTRUCTIONS]
        tools=[copied/path.relative_to(base) for path in api.TOOLS]
        with patch.object(api,'BASE',copied),patch.object(api,'INSTRUCTIONS',instructions),patch.object(api,'TOOLS',tools):
            p=self.project();payload=self.api().reserve(p,'P1:E',CAP)
            runtime=io.load(p)['runtime'];names={item['path'] for item in runtime}
            self.assertIn('research_pipeline/figure_geometry.py',names)
            self.assertIn('research_pipeline/adaptive_dispatch.py',names)
            dependency=copied/'research_pipeline/figure_geometry.py'
            dependency.write_text(dependency.read_text()+'\n# synthetic tool revision\n')
            self.assertNotEqual(runtime,self.api()._runtime())
            self.assertRaises(ValueError,self.api().reserve,p,'P1:R',CAP)
            self.api().bind(p,payload['attempt_id'],'/root/P1:E')
            self.api().observe(p,payload['attempt_id'],STOP)
            self.assertRaises(ValueError,self.api().submit,p,payload['attempt_id'],self.result(payload))
            # Offline validation is independent of original installed runtime paths.
            self.api().status(p,deep=True)

    def test_rehashed_illegal_transition_still_rejects_during_replay(self):
        p=self.project();self.start(p)
        events=sorted((p.parent/'events').glob('*.json'))
        event=io.load(events[-1]);event['kind']='submit'
        event['hash']=io.fingerprint({k:v for k,v in event.items() if k!='hash'})
        self.write(events[-1],event)
        self.assertRaises(ValueError,self.api().status,p)

    def test_event_chain_and_checkpoint_are_derived_and_portable(self):
        p=self.project();self.complete(p,'P1:E');self.complete(p,'P1:R');self.api().advance(p,'P1')
        self.api().checkpoint(p)
        self.write(p.parent/'checkpoint.json',{'invented':'state'})
        self.assertEqual(self.api().status(p)['papers'][0]['status'],'completed_with_unresolved')
        moved=self.root/'moved';shutil.copytree(p.parent,moved);shutil.rmtree(p.parent)
        self.assertEqual(self.api().status(moved,deep=True)['papers'][0]['status'],'completed_with_unresolved')
        event=sorted((moved/'events').glob('*.json'))[0];data=io.load(event);data['previous_hash']='tampered';self.write(event,data)
        self.assertRaises(ValueError,self.api().status,moved)

    @unittest.skipUnless(Image is not None,'Pillow needed for geometry')
    def test_real_geometry_submission_validates_and_is_not_an_extraction_alias(self):
        fig=_figure(self.root/'geometry');cfg=io.load(fig.parent/'geometry.json')
        self.plan.update(sources=[dict(source_id='S1',path=str(fig.parent/'source/source.png'))],coverage=[],
                         figure_panels=[dict(panel_id='A',source_id='S1',group_ids=['001'])])
        # The geometry helper embeds its original PNG under its exact source closure.
        source=fig.parent/cfg['source']['path'];self.plan['sources'][0]['path']=str(source)
        self.write(self.root/'plan.json',self.plan);p=self.project()
        for task in ('P1:E','P1:R'):
            a=self.start(p,task);out=Path(a['output_dir']);shutil.copytree(fig.parent,out/'figure')
            path=self.write(out/'submission.json',dict(role=a['role'],actor='/root/'+task,source_only=True,
                            extraction_path=None,figures={'A':'figure/manifest.json'}))
            self.api().observe(p,a['attempt_id'],STOP);receipt=self.api().submit(p,a['attempt_id'],path)
            self.assertEqual(dual.validate(receipt)['figure_panels'],['A'])
        self.api().advance(p,'P1');self.api().status(p,deep=True)


if __name__=='__main__':
    unittest.main()
