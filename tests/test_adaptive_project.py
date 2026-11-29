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

    def test_recover_unknown_launch_is_counted_and_never_freed_by_timeout(self):
        p=self.project();a=self.api().reserve(p,'P1:E',dict(CAP,host_limit=1))
        self.api().recover(p,a['attempt_id'],dict(STOP,state='unknown',source='host lost launch response'),'launch response lost')
        self.assertEqual(self.api().status(p)['active_count'],1)
        self.assertRaises(ValueError,self.api().reserve,p,'P2:E',dict(CAP,host_limit=1))
        self.api().bind(p,a['attempt_id'],'/root/P1:E')
        self.api().recover(p,a['attempt_id'],STOP,'host confirmed stopped')
        self.api().submit(p,a['attempt_id'],self.result(a))
        self.assertEqual(self.api().status(p)['agent_calls_observed'],1)

    def test_never_launched_refunds_call_but_finite_dispatch_attempts_bound_loop(self):
        self.spec['policy']=dict(max_agent_calls=1,max_dispatch_attempts_per_stage=3)
        p=self.project();ids=[]
        for number in range(3):
            a=self.api().reserve(p,'P1:E',CAP);ids.append(a['attempt_id'])
            self.api().recover(p,a['attempt_id'],dict(STOP,state='not_launched',source='host rejected before creating process'),
                               'native host did not launch')
            self.assertEqual(self.api().status(p)['agent_calls_reserved'],0)
        self.assertEqual(len(set(ids)),3)
        self.assertRaises(ValueError,self.api().reserve,p,'P1:E',CAP)
        self.assertEqual(self.api().status(p)['active_count'],0)

    def test_finite_transient_retry_preserves_outputs_and_fences_old_return(self):
        self.spec['policy']=dict(max_attempts_per_stage=2)
        p=self.project();a=self.start(p);self.result(a)
        self.assertRaises(ValueError,self.api().fail,p,a['attempt_id'],'transient_tool','tool crashed')
        self.api().observe(p,a['attempt_id'],STOP)
        self.api().fail(p,a['attempt_id'],'transient_tool','renderer process failed')
        self.api().retry(p,'P1:E','transient_tool','rerun after stopped renderer failure')
        b=self.start(p,handle='/root/new-reader')
        self.assertNotEqual(a['attempt_id'],b['attempt_id'])
        self.assertTrue((Path(a['output_dir'])/'v1.json').is_file())
        self.assertRaises(ValueError,self.api().submit,p,a['attempt_id'],Path(a['output_dir'])/'submission.json')
        self.api().observe(p,b['attempt_id'],STOP)
        self.api().fail(p,b['attempt_id'],'transient_tool','second renderer failure')
        self.assertRaises(ValueError,self.api().retry,p,'P1:E','transient_tool','attempt budget exhausted')

    def test_material_and_unsupported_failure_finish_technically_without_scientific_retry(self):
        p=self.project();a=self.start(p);self.api().observe(p,a['attempt_id'],STOP)
        self.api().fail(p,a['attempt_id'],'needs_materials','attachment is unavailable')
        s=self.api().status(p,deep=True)
        paper=s['papers'][0];self.assertEqual(paper['status'],'needs_materials')
        self.assertTrue(paper['has_material_gaps']);self.assertIsNotNone(paper['technical_failure'])
        self.assertNotIn('P1:R',s['ready_actions'])
        self.assertIn('P2:E',s['ready_actions'])
        self.assertRaises(ValueError,self.api().retry,p,'P1:E','needs_materials','do not blindly reread')

    def test_orphan_never_launched_reconciles_after_other_reservation_changed_global_count(self):
        p=self.project();original=self.api()._append
        def crash(root,state,kind,changes):
            if kind=='reserve':raise RuntimeError('crash before reservation event')
            return original(root,state,kind,changes)
        with patch.object(self.api(),'_append',side_effect=crash):
            self.assertRaises(RuntimeError,self.api().reserve,p,'P1:E',CAP)
        other=self.api().reserve(p,'P2:E',CAP)
        self.api().recover(p,'P1-E-0001',dict(STOP,state='not_launched',source='host confirms no invocation'),
                           'orphan reservation never reached native host')
        state=self.api().status(p,deep=True)
        self.assertEqual(state['agent_calls_reserved'],1)
        self.assertEqual(state['active_count'],1)
        self.assertEqual(next(a for a in state['attempts'] if a['attempt_id']==other['attempt_id'])['status'],'reserved')

    def test_orphan_cancellation_needs_no_new_slot_or_call_budget(self):
        self.spec['policy']=dict(max_agent_calls=1)
        p=self.project();original=self.api()._append
        def crash(root,state,kind,changes):
            if kind=='reserve':raise RuntimeError('crash before event')
            return original(root,state,kind,changes)
        with patch.object(self.api(),'_append',side_effect=crash):
            self.assertRaises(RuntimeError,self.api().reserve,p,'P1:E',dict(CAP,host_limit=1))
        self.api().reserve(p,'P2:E',dict(CAP,host_limit=1))
        self.api().recover(p,'P1-E-0001',dict(STOP,state='not_launched',source='host confirms orphan never invoked'),
                           'canceled orphan consumes no new capacity')
        state=self.api().status(p,deep=True)
        self.assertEqual(state['agent_calls_reserved'],1)
        self.assertEqual(state['active_count'],1)

    def test_retry_preserves_dispatch_exhausted_peer_failure(self):
        self.spec['policy']=dict(max_attempts_per_stage=2,max_dispatch_attempts_per_stage=3)
        p=self.project();left=self.start(p)
        # A running peer remains live while the other stage exhausts its finite
        # dispatch budget. Retrying that peer later must retain this failure.
        for index in range(3):
            right=self.api().reserve(p,'P1:R',CAP)
            self.api().recover(p,right['attempt_id'],dict(STOP,state='not_launched',source='native host rejected invocation'),
                               'host quota refused before launch')
        self.api().observe(p,left['attempt_id'],STOP)
        self.api().fail(p,left['attempt_id'],'transient_tool','temporary tool failure')
        self.api().retry(p,'P1:E','transient_tool','tool repaired')
        state=self.api().status(p,deep=True)
        self.assertEqual(state['papers'][0]['technical_failure']['attempt_id'],right['attempt_id'])
        self.assertRaises(ValueError,self.api().reserve,p,'P1:E',CAP)

    def test_direct_reservation_cannot_bypass_authoritative_paper_failure(self):
        p=self.project();a=self.start(p);self.api().observe(p,a['attempt_id'],STOP)
        self.api().fail(p,a['attempt_id'],'needs_materials','supplement missing')
        self.assertRaises(ValueError,self.api().reserve,p,'P1:R',CAP)
        self.assertEqual(self.api().status(p)['active_count'],0)
        self.assertFalse((p.parent/'attempts/P1-R-0001').exists())

    def test_retry_of_one_stage_preserves_other_stage_material_failure(self):
        self.spec['policy']=dict(max_attempts_per_stage=2)
        p=self.project();left=self.start(p);right=self.start(p,'P1:R')
        self.api().observe(p,right['attempt_id'],STOP)
        self.api().fail(p,right['attempt_id'],'needs_materials','required supplement unavailable')
        self.api().observe(p,left['attempt_id'],STOP)
        self.api().fail(p,left['attempt_id'],'transient_tool','temporary renderer failure')
        self.assertEqual(self.api().status(p)['papers'][0]['status'],'needs_materials')
        self.api().retry(p,'P1:E','transient_tool','renderer repaired')
        state=self.api().status(p,deep=True);paper=state['papers'][0]
        self.assertEqual(paper['status'],'needs_materials')
        self.assertEqual(paper['technical_failure']['attempt_id'],right['attempt_id'])
        self.assertNotIn('P1:E',state['ready_actions'])
        self.assertRaises(ValueError,self.api().reserve,p,'P1:E',CAP)
        self.assertEqual(sum(a['status']=='failed' for a in state['attempts']),2)

    def test_published_seal_before_event_reconciles_exact_return(self):
        p=self.project();a=self.start(p);self.api().observe(p,a['attempt_id'],STOP);path=self.result(a)
        original=self.api()._append
        def crash(root,state,kind,changes):
            if kind=='submit':raise RuntimeError('injected controller crash after artifact publication')
            return original(root,state,kind,changes)
        with patch.object(self.api(),'_append',side_effect=crash):
            self.assertRaises(RuntimeError,self.api().submit,p,a['attempt_id'],path)
        receipt=self.api().submit(p,a['attempt_id'],path)
        self.assertEqual(dual.validate(receipt)['actor'],'/root/P1:E')
        self.assertEqual(self.api().status(p)['tasks'][0]['status'],'sealed')

    def test_published_comparison_and_selection_before_event_reconcile(self):
        p=self.project();self.complete(p,'P1:E');self.complete(p,'P1:R')
        original=self.api()._append
        def crash(root,state,kind,changes):
            if kind=='advance':raise RuntimeError('injected crash after selection publication')
            return original(root,state,kind,changes)
        with patch.object(self.api(),'_append',side_effect=crash):
            self.assertRaises(RuntimeError,self.api().advance,p,'P1')
        self.api().advance(p,'P1');self.api().status(p,deep=True)
        self.assertEqual(self.api().status(p)['papers'][0]['status'],'completed_with_unresolved')

    def test_attempt_directory_before_reserve_event_can_be_reconciled_never_launched(self):
        p=self.project();original=self.api()._append
        def crash(root,state,kind,changes):
            if kind=='reserve':raise RuntimeError('injected crash before reservation event')
            return original(root,state,kind,changes)
        with patch.object(self.api(),'_append',side_effect=crash):
            self.assertRaises(RuntimeError,self.api().reserve,p,'P1:E',CAP)
        self.api().recover(p,'P1-E-0001',dict(STOP,state='not_launched',source='host confirms no invocation'),
                           'controller died before reserve returned')
        self.assertEqual(self.api().status(p)['active_count'],0)
        self.assertEqual(self.api().reserve(p,'P1:E',CAP)['attempt_id'],'P1-E-0002')

    def test_restart_releases_writer_lock_and_replays_event_before_checkpoint(self):
        p=self.project()
        script="from research_pipeline import adaptive_project as a; import sys,time; r=a._root(sys.argv[1]); lock=a._writer(r); lock.__enter__(); print('locked',flush=True); time.sleep(60)"
        proc=subprocess.Popen([sys.executable,'-c',script,str(p)],stdout=subprocess.PIPE,text=True)
        try:
            self.assertEqual(proc.stdout.readline().strip(),'locked')
            proc.kill();proc.wait(timeout=10)
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            proc.stdout.close()
        self.api().reserve(p,'P1:E',CAP)
        script="from research_pipeline import adaptive_project as a; import sys,json; print(json.dumps(a.status(sys.argv[1],deep=True)))"
        result=subprocess.run([sys.executable,'-c',script,str(p)],capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('P1-E-0001',result.stdout)

    def test_selected_supported_side_owns_scientific_unknowns_after_adjudication(self):
        p=self.project();right=copy.deepcopy(self.data)
        right['observations'][0]['fields']['n']=right['observations'][0]['fields']['analysed_n']=count(3)
        self.complete(p,'P1:E');self.complete(p,'P1:R',right);self.api().advance(p,'P1')
        a=self.start(p,'P1:A');comparison=dual.validate(a['comparison_manifest'])
        decisions=[dict(record_id=r['record_id'],choice='reviewer',reason='source checked analysis n',
                        evidence=[dict(source_id='S1',locator='Table 1',quote='n = 3')]) for r in comparison['records']]
        path=self.write(Path(a['output_dir'])/'decisions.json',dict(comparison_id=comparison['comparison_id'],
                   actor='/root/P1:A',decisions=decisions))
        self.api().observe(p,a['attempt_id'],STOP);self.api().submit(p,a['attempt_id'],path);self.api().advance(p,'P1')
        paper=self.api().status(p,deep=True)['papers'][0]
        self.assertFalse(paper['scientific_unresolved'])
        self.assertEqual(paper['status'],'completed')

    @unittest.skipUnless(Image is not None,'Pillow needed for geometry')
    def test_geometry_mean_and_no_error_endpoints_do_not_invent_author_mean_deficit(self):
        from research_pipeline import figure_geometry_io as geometry
        original=_figure(self.root/'graph');config=io.load(original.parent/'geometry.json')
        for key in ('source','page_image','panel_image'):
            config[key]['path']=str(original.parent/config[key]['path'])
        config['target'].update(outcome=TARGET['target_outcome'],unit='mg C kg-1 dry soil')
        config['centre_statistic']=dict(type='mean',note='Synthetic caption explicitly states means',
            evidence=[dict(locator='Figure 1 caption',quote='Bars show means')])
        config['error']=dict(type='none',evidence=[],confidence_level=None,confidence_level_unit=None)
        point=config['points'][0];point.update(group_id='control',group_label='Control',observation_id='O1')
        for mark in ('lower','upper'):
            point[mark]=dict(pixel=None,basis=None,status='not_applicable',note='No error bars declared')
        config['points']=[point]
        figure=geometry.convert(self.write(self.root/'recipe/geometry.json',config),self.root/'mean-figure')
        self.plan.update(sources=[dict(source_id='S1',path=config['source']['path'])],
                         figure_panels=[dict(panel_id='A',source_id='S1',group_ids=['control'])])
        self.write(self.root/'plan.json',self.plan)
        self.data['sources'][0]['sha256']=config['source']['sha256']
        fields=self.data['observations'][0]['fields'];fields['mean']=missing()
        fields['n']=fields['analysed_n']=count(3)
        self.write(self.root/'figure-only-plan.json',dict(self.plan,coverage=[]))
        self.spec['papers'][1]['plan_path']='figure-only-plan.json'
        p=self.project()
        for task in ('P1:E','P1:R'):
            a=self.start(p,task);path=self.result(a);out=Path(a['output_dir'])
            shutil.copytree(figure.parent,out/'figure');sub=io.load(path);sub['figures']={'A':'figure/manifest.json'};self.write(path,sub)
            self.api().observe(p,a['attempt_id'],STOP);self.api().submit(p,a['attempt_id'],path)
        self.api().advance(p,'P1');paper=self.api().status(p,deep=True)['papers'][0]
        self.assertEqual(paper['status'],'completed')
        self.assertFalse(paper['scientific_unresolved'])
        for task in ('P2:E','P2:R'):
            a=self.start(p,task);out=Path(a['output_dir']);shutil.copytree(figure.parent,out/'figure')
            path=self.write(out/'submission.json',dict(role=a['role'],actor='/root/'+task,source_only=True,
                            extraction_path=None,figures={'A':'figure/manifest.json'}))
            self.api().observe(p,a['attempt_id'],STOP);self.api().submit(p,a['attempt_id'],path)
        self.api().advance(p,'P2')
        paper=next(x for x in self.api().status(p,deep=True)['papers'] if x['paper_id']=='P2')
        self.assertTrue(paper['scientific_unresolved'])

    def test_unchanged_verified_load_copies_state_once_without_replacing_cache(self):
        api=self.api();p=self.project();self.start(p);api.status(p)
        cached=api._VERIFIED[str(api._root(p))];original=copy.deepcopy;state_copies=[]
        def deepcopy(value,memo=None):
            # Recursive dict/list copies are not whole-state copies.
            if isinstance(value,dict) and {'event_seq','papers','tasks','attempts'} <= value.keys():
                state_copies.append(value)
            return original(value,memo)
        with patch.object(copy,'deepcopy',deepcopy):
            state=api.status(p)
        self.assertEqual(len(state_copies),1)
        self.assertIs(api._VERIFIED[str(api._root(p))],cached)
        self.assertEqual(state['active_count'],1)

    def test_returned_status_nested_mutations_cannot_change_verified_cache(self):
        api=self.api();p=self.project();self.start(p);expected=api.status(p)
        returned=api.status(p)
        returned['policy']['max_agent_calls']=999
        returned['papers'][0]['session_pin']['sha256']='0'*64
        returned['tasks'][0]['attempt_ids'].append('forged-attempt')
        returned['attempts'][0]['capacity']['host_limit']=999
        self.assertEqual(api.status(p),expected)
        self.assertEqual(api.status(p,deep=True),expected)

    def test_verified_metadata_cache_rechecks_actual_event_bytes_and_never_trusts_mtime(self):
        import os
        p=self.project();self.start(p);self.api().status(p)
        event=sorted((p.parent/'events').glob('*.json'))[-1];metadata=event.stat()
        previous=io.load(event)['previous_hash'].encode()
        event.write_bytes(event.read_bytes().replace(previous,b'0'*64,1))
        self.assertEqual(event.stat().st_size,metadata.st_size)
        os.utime(event,ns=(metadata.st_atime_ns,metadata.st_mtime_ns))
        self.assertEqual(event.stat().st_mtime_ns,metadata.st_mtime_ns)
        self.assertRaises(ValueError,self.api().status,p)

    def test_cli_status_and_help_emit_reliable_json(self):
        p=self.project()
        result=subprocess.run([sys.executable,'-m','research_pipeline.adaptive_project','status',str(p),'--deep'],
                              capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(__import__('json').loads(result.stdout)['project_id'],'synthetic')
        result=subprocess.run([sys.executable,'-m','research_pipeline.adaptive_project','--help'],capture_output=True,text=True)
        self.assertIn('recover',result.stdout)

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
