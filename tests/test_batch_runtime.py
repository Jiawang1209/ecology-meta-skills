"""Persistent admission accounting; real POSIX subprocess checks, synthetic projects."""
import copy
from datetime import datetime, timedelta, timezone
import importlib
import importlib.util
import json
import os
import select
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import test_adaptive_project as fixtures
from test_adaptive_project import CAP, STOP
from research_pipeline import adaptive_project as project
from research_pipeline import review_support as io

ROOT = Path(__file__).resolve().parents[1]


def future(seconds=120):
    return (datetime.now(timezone.utc)+timedelta(seconds=seconds)).isoformat()


class BatchRuntimeTests(unittest.TestCase):
    setUp = fixtures.AdaptiveProjectTests.setUp
    api = fixtures.AdaptiveProjectTests.api
    write = fixtures.AdaptiveProjectTests.write
    project = fixtures.AdaptiveProjectTests.project
    start = fixtures.AdaptiveProjectTests.start
    result = fixtures.AdaptiveProjectTests.result
    complete = fixtures.AdaptiveProjectTests.complete

    def g(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.batch_runtime'),
                             'persistent batch admission guard is absent')
        return importlib.import_module('research_pipeline.batch_runtime')

    def ready(self,child,label):
        available,_,_=select.select([child.stdout],[],[],10)
        if not available:
            child.kill();out,err=child.communicate(timeout=10)
            self.fail('Timed out waiting for '+label+': '+out+err)
        self.assertEqual(child.stdout.readline().strip(),label)

    def decision(self, **changes):
        return dict(dict(actor='/root/controller', reason='Finite synthetic test batch',
                         deadline_at=future(), max_reserved_calls=4, max_admissions=5,
                         usage_stop=None), **changes)

    def attached(self, **changes):
        g=self.g(); p=self.project(); g.attach(p,self.decision(**changes)); return p

    def telemetry(self,p,payload,**changes):
        receipt=self.root/'host-receipt.txt'; receipt.write_text('Actual test host report; not provider billing.\n')
        a=next(a for a in project.status(p)['attempts'] if a['attempt_id']==payload['attempt_id'])
        return dict(dict(attempt_id=payload['attempt_id'],handle=a['handle'],reported_at=future(),
                         source='test host telemetry',actor='/root/host',locator='receipt line 1',
                         receipt_path=str(receipt),total_tokens=None,cost=None),**changes)

    def test_guard_grant_uses_two_public_status_reads_and_fresh_final_report(self):
        g=self.g();p=self.attached()
        with patch.object(project,'status',wraps=project.status) as status:
            grant=g.reserve_next(p,CAP)
        self.assertIsNotNone(grant['payload'])
        self.assertEqual(status.call_count,2)
        self.assertEqual(grant['admission_report']['active_count'],1)
        self.assertEqual(grant['admission_report']['agent_calls_reserved'],1)
        self.assertEqual(grant['admission_report']['admissions'],1)

    def _assert_stale_guard_selection_rejected(self,case):
        g=self.g()
        if case=='budget':self.spec['policy']={'max_agent_calls':1}
        p=self.attached(max_reserved_calls=1 if case=='budget' else 4)
        capacity=dict(CAP,host_limit=1 if case=='capacity' else 4)
        original=g.dispatch.reserve_next
        def race(path,report,**kwargs):
            project.reserve(path,'P1:E',capacity)
            if case!='ready' and '_snapshot' in kwargs:
                # Even a forged advisory ready list cannot override admission.
                kwargs['_snapshot']['ready_actions']=['P1:R']
            return original(path,report,**kwargs)
        message='Task is not ready' if case=='ready' else 'No global slot or call budget available'
        with patch.object(g.dispatch,'reserve_next',side_effect=race):
            with self.assertRaisesRegex(ValueError,message):g.reserve_next(p,capacity)
        state=project.status(p)
        self.assertEqual(state['active_count'],1)
        self.assertEqual(state['agent_calls_reserved'],1)
        self.assertEqual(len(state['attempts']),1)

    def test_stale_guard_snapshot_cannot_reserve_nonready_task(self):
        self._assert_stale_guard_selection_rejected('ready')

    def test_forged_guard_snapshot_cannot_bypass_current_capacity(self):
        self._assert_stale_guard_selection_rejected('capacity')

    def test_forged_guard_snapshot_cannot_bypass_current_call_budget(self):
        self._assert_stale_guard_selection_rejected('budget')

    def test_late_attach_and_explicit_policy_versions_keep_start_history_and_refund_admissions(self):
        g=self.g()
        with patch.object(project,'_now',return_value='2020-01-01T00:00:00Z'):
            p=self.project()
        a=project.reserve(p,'P1:E',CAP)
        project.recover(p,a['attempt_id'],dict(STOP,state='not_launched'),'Host confirms never launched')
        policy=g.attach(p,self.decision(max_admissions=1))
        self.assertEqual(policy['original_started_at'],'2020-01-01T00:00:00Z')
        self.assertEqual(g.reserve_next(p,CAP)['admission_report']['admissions'],1)
        self.assertIsNone(g.reserve_next(p,CAP)['payload'])
        second=g.attach(p,self.decision(max_admissions=2))
        self.assertEqual(second['version'],2)
        self.assertEqual(second['original_started_at'],policy['original_started_at'])
        self.assertIsNotNone(g.reserve_next(p,CAP)['payload'])
        self.assertIsNone(g.reserve_next(p,CAP)['payload'])
        self.assertEqual(g.status(p)['admissions'],2)
        self.assertEqual(g.status(p)['agent_calls_reserved'],1)

    def test_unknown_launch_and_restart_do_not_free_slot_or_reset_budgets(self):
        g=self.g(); p=self.attached(max_reserved_calls=1)
        grant=g.reserve_next(p,CAP);a=grant['payload']
        self.assertIsNotNone(a)
        self.assertFalse(grant['admission_report']['can_admit'])  # Next grant is blocked, this payload is valid.
        project.recover(p,a['attempt_id'],dict(STOP,state='unknown'),'No actual launch evidence yet')
        self.assertIsNone(g.reserve_next(p,CAP)['payload'])
        command='from research_pipeline import batch_runtime as b; import json,sys; print(json.dumps(b.status(sys.argv[1])))'
        result=subprocess.run([sys.executable,'-B','-S','-c',command,str(p)],cwd=ROOT,capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        state=json.loads(result.stdout)
        self.assertEqual((state['active_count'],state['agent_calls_reserved'],state['admissions']),(1,1,1))
        self.assertIn(a['attempt_id'],state['usage']['unknown_total_tokens'])

    def test_nullable_usage_blocks_then_monotonic_actual_fill_is_idempotent(self):
        g=self.g(); p=self.attached(usage_stop=dict(reported_total_tokens=10,reported_cost=dict(amount='2.00',currency='USD')))
        a=g.reserve_next(p,CAP)['payload']; project.bind(p,a['attempt_id'],'host:actual')
        unknown=self.telemetry(p,a)
        g.record_usage(p,unknown)
        self.assertIsNone(g.reserve_next(p,CAP)['payload'])
        self.assertIsNone(g.status(p)['usage']['complete_total_tokens'])
        zero=dict(unknown,total_tokens=0)
        g.record_usage(p,zero)
        self.assertEqual(g.status(p)['usage']['complete_total_tokens'],0)
        self.assertIsNone(g.reserve_next(p,CAP)['payload'])
        filled=dict(zero,cost=dict(amount='0.10',currency='USD'))
        state=g.record_usage(p,filled)
        self.assertEqual(state['usage']['known_cost_subtotal'],dict(amount='0.10',currency='USD'))
        count=len(list((p.parent/'.batch-runtime/usage').glob('*.json')))
        g.record_usage(p,filled)
        self.assertEqual(len(list((p.parent/'.batch-runtime/usage').glob('*.json'))),count)
        self.assertIsNotNone(g.reserve_next(p,CAP)['payload'])
        self.assertRaises(ValueError,g.record_usage,p,dict(filled,total_tokens=1))
        self.assertRaises(ValueError,g.record_usage,p,dict(filled,cost=dict(amount='0.11',currency='USD')))
        self.assertEqual(len(list((p.parent/'.batch-runtime/receipts').iterdir())),3)

    def test_telemetry_threshold_stops_and_invalid_types_currency_or_receipts_refused(self):
        g=self.g(); p=self.attached(usage_stop=dict(reported_total_tokens=5,reported_cost=None))
        a=g.reserve_next(p,CAP)['payload']; project.bind(p,a['attempt_id'],'host:actual')
        raw=self.telemetry(p,a,total_tokens=5)
        for changed in (dict(total_tokens=True),dict(total_tokens=-1),dict(cost=dict(amount='NaN',currency='USD')),
                        dict(cost=dict(amount='-1',currency='USD')),dict(cost=dict(amount=1,currency='USD')),
                        dict(cost=dict(amount='1',currency='usd')),dict(cost=dict(amount='Infinity',currency='USD'))):
            self.assertRaises(ValueError,g.record_usage,p,dict(raw,**changed))
        link=self.root/'symlink-receipt';link.symlink_to(raw['receipt_path'])
        self.assertRaises(ValueError,g.record_usage,p,dict(raw,receipt_path=str(link)))
        g.record_usage(p,raw)
        self.assertIn('reported_total_tokens_threshold',g.reserve_next(p,CAP)['admission_report']['stop_reasons'])
        # One explicit currency across all attempts, even without a cost threshold.
        g.record_usage(p,dict(raw,cost=dict(amount='0',currency='USD')))
        self.assertRaises(ValueError,g.record_usage,p,dict(raw,cost=dict(amount='0',currency='EUR')))

    def test_deadline_only_stops_new_payloads_and_running_returns_remain_valid(self):
        g=self.g(); p=self.attached(); a=g.reserve_next(p,CAP)['payload']
        project.bind(p,a['attempt_id'],'/root/'+a['task_id'])
        g.attach(p,self.decision(deadline_at='2020-01-01T00:00:00Z'))
        self.assertIsNone(g.reserve_next(p,CAP)['payload'])
        project.observe(p,a['attempt_id'],STOP)
        path=self.result(a);project.submit(p,a['attempt_id'],path)
        project.submit(p,a['attempt_id'],path)
        self.assertEqual(g.status(p,deep=True)['active_count'],0)

    def test_orphan_intent_blocks_until_actual_existing_recovery(self):
        g=self.g();p=self.attached();original=project._append
        with patch.object(project,'_append',side_effect=RuntimeError('controller interrupted before reserve event')):
            self.assertRaises(RuntimeError,g.reserve_next,p,CAP)
        self.assertEqual(project.status(p)['attempts'],[])
        state=g.reserve_next(p,CAP)
        self.assertIsNone(state['payload']);self.assertIn('unreconciled_orphan_attempts',state['admission_report']['stop_reasons'])
        aid=next((p.parent/'attempts').iterdir()).name
        project.recover(p,aid,dict(STOP,state='not_launched'),'Actual host confirms no dispatch')
        self.assertIsNotNone(g.reserve_next(p,CAP)['payload'])
        self.assertEqual(g.status(p)['admissions'],2)

    def test_partial_sidecar_and_policy_ledger_receipt_tamper_refused_snapshot_ignored(self):
        g=self.g();p=self.attached(max_admissions=1)
        side=p.parent/'.batch-runtime'
        self.write(side/'snapshot.json',dict(admissions=0,agent_calls_reserved=0))
        a=g.reserve_next(p,CAP)['payload'];project.bind(p,a['attempt_id'],'host:x')
        raw=self.telemetry(p,a,total_tokens=1);g.record_usage(p,raw)
        receipt=next((side/'receipts').iterdir());content=receipt.read_bytes();receipt.write_bytes(b'changed')
        self.assertRaises(ValueError,g.status,p);receipt.write_bytes(content)
        entry=next((side/'usage').iterdir());content=entry.read_bytes();data=io.load(entry);data['total_tokens']=0;self.write(entry,data)
        self.assertRaises(ValueError,g.status,p);entry.write_bytes(content)
        policy=next((side/'policies').iterdir());content=policy.read_bytes();data=io.load(policy);data['max_admissions']=999;self.write(policy,data)
        self.assertRaises(ValueError,g.status,p);policy.write_bytes(content)
        self.assertEqual(g.status(p)['admissions'],1)
        self.assertIsNone(g.reserve_next(p,CAP)['payload'])
        (side/'policies/00000002.json').write_text('{}')
        self.assertRaises(ValueError,g.attach,p,self.decision())

    def test_partial_first_publication_refuses_reset_and_closed_schema_is_strict(self):
        g=self.g();p=self.project();side=p.parent/'.batch-runtime';side.mkdir();(side/'.guard.lock').touch()
        self.assertRaises(ValueError,g.attach,p,self.decision())
        shutil.rmtree(side)
        for decision in (self.decision(max_reserved_calls=True),self.decision(max_admissions=0),
                         self.decision(max_reserved_calls=999),self.decision(deadline_at='2026-01-01'),
                         dict(self.decision(),resume_reset=True)):
            self.assertRaises(ValueError,g.attach,p,decision)
        g.attach(p,self.decision())
        self.assertEqual(g.status(p)['admissions'],0)

    def test_runtime_and_selected_source_changes_refused_deep_checks_unrelated_sources(self):
        g=self.g();p=self.attached()
        source=p.parent/'papers/P2/session/sources/0000.source';old=source.read_bytes();source.write_text('changed')
        self.assertIn('selected_source_only',g.status(p)['source_validation'])
        self.assertRaises(ValueError,g.status,p,True)
        source.write_bytes(old)
        selected=p.parent/'papers/P1/session/sources/0000.source';selected.write_text('changed')
        self.assertRaises(ValueError,g.reserve_next,p,CAP)
        with patch.object(project,'_runtime',return_value=[]):
            self.assertRaises(ValueError,g.status,p)
        with patch.object(g,'_runtime',return_value=[]):
            self.assertRaises(ValueError,g.status,p)

    def test_two_real_processes_compete_for_one_cumulative_grant(self):
        g=self.g();p=self.attached(max_reserved_calls=1,max_admissions=1)
        script='from research_pipeline import batch_runtime as b; import json,sys; print(json.dumps(b.reserve_next(sys.argv[1],json.loads(sys.argv[2]))))'
        children=[subprocess.Popen([sys.executable,'-B','-S','-c',script,str(p),io.canonical(CAP)],cwd=ROOT,
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
        outputs=[]
        for child in children:
            out,err=child.communicate(timeout=25);self.assertEqual(child.returncode,0,err);outputs.append(json.loads(out))
        self.assertEqual(sum(x['payload'] is not None for x in outputs),1)
        self.process_receipt=dict(kind='two_actual_processes_budget_one',pids=[child.pid for child in children],
                                  grants=sum(x['payload'] is not None for x in outputs),reports=outputs)
        self.assertEqual(g.status(p)['admissions'],1)

    def test_actual_guard_holder_death_releases_same_persistent_inode(self):
        g=self.g();p=self.attached();lock=p.parent/'.batch-runtime/.guard.lock'
        script="from research_pipeline import batch_runtime as b; import sys; from pathlib import Path\nwith b._guard(Path(sys.argv[1])):\n print('locked',flush=True);sys.stdin.read()"
        child=subprocess.Popen([sys.executable,'-B','-S','-c',script,str(p.parent)],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda: child.poll() is None and child.kill())
        self.ready(child,'locked')
        identity=(lock.stat().st_dev,lock.stat().st_ino)
        import fcntl
        with lock.open('a+b') as stream:
            with self.assertRaises(BlockingIOError):fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            child.kill();child.communicate(timeout=10)
            fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual((lock.stat().st_dev,lock.stat().st_ino),identity)
            self.process_receipt=dict(kind='actual_killed_flock_holder',holder_pid=child.pid,returncode=child.returncode,
                                      original_device_inode=list(identity),reacquired_device_inode=[lock.stat().st_dev,lock.stat().st_ino],lock_persisted=lock.exists())
            fcntl.flock(stream.fileno(),fcntl.LOCK_UN)

    def test_real_project_lock_wait_crosses_deadline_without_payload_exposure(self):
        g=self.g();p=self.attached(deadline_at=future(2))
        holder="from research_pipeline import adaptive_project as a;import sys;from pathlib import Path\nwith a._writer(Path(sys.argv[1])):\n print('locked',flush=True);sys.stdin.read()"
        child=subprocess.Popen([sys.executable,'-B','-S','-c',holder,str(p.parent)],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda: child.poll() is None and child.kill())
        self.ready(child,'locked')
        command='from research_pipeline import batch_runtime as b; import sys,json;print(json.dumps(b.reserve_next(sys.argv[1],json.loads(sys.argv[2]))))'
        contender=subprocess.Popen([sys.executable,'-B','-S','-c',command,str(p),io.canonical(CAP)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda: contender.poll() is None and contender.kill())
        time.sleep(2.2);child.communicate(input='',timeout=10)
        out,err=contender.communicate(timeout=20);self.assertEqual(contender.returncode,0,err)
        result=json.loads(out);self.assertIsNone(result['payload'])
        self.assertIn('deadline_crossed_during_reserve',result['admission_report']['stop_reasons'])
        state=g.status(p);self.assertEqual((state['admissions'],state['agent_calls_reserved']),(1,0))
        self.assertEqual(project.status(p)['attempts'][0]['status'],'not_launched')
        self.process_receipt=dict(kind='actual_project_lock_across_deadline',holder_pid=child.pid,contender_pid=contender.pid,
                                  payload_exposed=False,result=result,attempt_status=project.status(p)['attempts'][0]['status'])

    def test_real_controller_interrupt_after_reservation_keeps_uncertain_attempt(self):
        g=self.g();p=self.attached(max_reserved_calls=1)
        script="from research_pipeline import batch_runtime as b, adaptive_dispatch as d;import sys,json\noriginal=d.reserve_next\ndef stop(p,c,**kwargs):\n x=original(p,c,**kwargs);print('reserved',flush=True);sys.stdin.read();return x\nd.reserve_next=stop\nb.reserve_next(sys.argv[1],json.loads(sys.argv[2]))"
        child=subprocess.Popen([sys.executable,'-B','-S','-c',script,str(p),io.canonical(CAP)],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda: child.poll() is None and child.kill())
        self.ready(child,'reserved');child.kill();child.communicate(timeout=10)
        result=g.reserve_next(p,CAP);self.assertIsNone(result['payload'])
        self.assertEqual((result['admission_report']['active_count'],result['admission_report']['agent_calls_reserved']),(1,1))
        self.assertEqual(project.status(p)['attempts'][0]['status'],'reserved')
        self.process_receipt=dict(kind='actual_controller_killed_after_reservation',pid=child.pid,returncode=child.returncode,
                                  remained_status=project.status(p)['attempts'][0]['status'],report=result)

    def test_existing_finite_retry_old_attempt_callback_and_usage_fencing(self):
        g=self.g();self.spec['policy']=dict(max_attempts_per_stage=2)
        p=self.attached();a=g.reserve_next(p,CAP)['payload'];project.bind(p,a['attempt_id'],'/root/'+a['task_id'])
        project.observe(p,a['attempt_id'],STOP)
        project.fail(p,a['attempt_id'],'transient_host','Actual test host failure')
        project.retry(p,a['task_id'],'transient_host','Retry actual transient failure')
        b=project.reserve(p,a['task_id'],CAP)
        self.assertRaises(ValueError,project.submit,p,a['attempt_id'],self.result(a))
        self.assertRaises(ValueError,g.record_usage,p,self.telemetry(p,a,handle='wrong'))
        project.bind(p,b['attempt_id'],'host:retry');project.observe(p,b['attempt_id'],STOP)
        project.fail(p,b['attempt_id'],'transient_host','Second actual failure')
        self.assertRaises(ValueError,project.retry,p,b['task_id'],'transient_host','Cannot exceed finite retry')
        self.assertEqual(g.status(p)['admissions'],2)


    def test_rejected_policy_currency_does_not_publish_poisoned_version(self):
        g=self.g();p=self.attached();a=g.reserve_next(p,CAP)['payload'];project.bind(p,a['attempt_id'],'host:actual')
        g.record_usage(p,self.telemetry(p,a,cost=dict(amount='0.10',currency='USD')))
        decision=self.decision(usage_stop=dict(reported_total_tokens=None,reported_cost=dict(amount='1',currency='EUR')))
        self.assertRaises(ValueError,g.attach,p,decision)
        self.assertEqual(g.status(p)['policy_version'],1)

    def test_decimal_subtotals_preserve_all_reported_digits(self):
        g=self.g();p=self.attached();a=g.reserve_next(p,CAP)['payload'];project.bind(p,a['attempt_id'],'host:a')
        amount='123456789012345678901234567890.12345678901234567890'
        g.record_usage(p,self.telemetry(p,a,cost=dict(amount=amount,currency='USD')))
        self.assertEqual(g.status(p)['usage']['known_cost_subtotal']['amount'],amount)

    def test_actual_controller_interrupt_before_event_leaves_orphan_until_host_recovery(self):
        g=self.g();p=self.attached(usage_stop=dict(reported_total_tokens=100,reported_cost=dict(amount='1',currency='USD')))
        script="from research_pipeline import batch_runtime as b,adaptive_project as a;import json,sys\ndef stop(*args):\n print('orphan',flush=True);sys.stdin.read();raise RuntimeError('interrupted')\na._append=stop\nb.reserve_next(sys.argv[1],json.loads(sys.argv[2]))"
        child=subprocess.Popen([sys.executable,'-B','-S','-c',script,str(p),io.canonical(CAP)],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda: child.poll() is None and child.kill())
        self.ready(child,'orphan');child.kill();child.communicate(timeout=10)
        report=g.reserve_next(p,CAP);self.assertIsNone(report['payload'])
        self.assertEqual(len(report['admission_report']['orphan_attempts']),1)
        self.assertEqual(report['admission_report']['admissions'],0)
        admission=report['admission_report'];aid=admission['orphan_attempts'][0]
        self.assertEqual((admission['active_count'],admission['agent_calls_reserved']),(0,0))
        self.assertEqual(admission['usage']['known_total_tokens_subtotal'],0)
        self.assertEqual(admission['usage']['known_cost_subtotal'],dict(amount='0',currency='USD'))
        self.assertEqual(admission['usage']['unknown_total_tokens'],[aid])
        self.assertEqual(admission['usage']['unknown_cost'],[aid])
        self.assertIsNone(admission['usage']['complete_total_tokens'])
        self.assertIsNone(admission['usage']['complete_cost_total'])
        self.assertTrue(admission['usage']['possible_in_flight_overshoot'])
        self.assertIn('required_total_tokens_unknown',admission['stop_reasons'])
        self.assertIn('required_cost_unknown',admission['stop_reasons'])
        self.process_receipt=dict(kind='actual_controller_killed_before_event_orphan',pid=child.pid,returncode=child.returncode,
                                  before_host_reconciliation=report)
        aid=report['admission_report']['orphan_attempts'][0]
        project.recover(p,aid,dict(STOP,state='not_launched'),'Actual host receipt confirms no launch')
        reconciled=g.status(p)
        self.assertEqual(reconciled['admissions'],1)
        self.assertEqual(reconciled['usage']['unknown_total_tokens'],[])
        self.assertEqual(reconciled['usage']['unknown_cost'],[])
        self.assertEqual(reconciled['usage']['complete_total_tokens'],0)
        self.assertEqual(reconciled['usage']['complete_cost_total'],dict(amount='0',currency='USD'))
        self.assertFalse(reconciled['usage']['possible_in_flight_overshoot'])
        self.assertIsNotNone(g.reserve_next(p,CAP)['payload'])

    def test_guard_driver_reuses_existing_controller_and_labels_unknown_usage(self):
        self.g();path=ROOT/'benchmarks/batch_runtime_stress.py'
        self.assertTrue(path.is_file(),'guarded stress driver is absent')
        spec=importlib.util.spec_from_file_location('batch_runtime_stress_test',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        result=module.run(self.root/'stress-run',papers=2,capacity=4,dispute_every=2)
        self.assertEqual((result['base_reading_tasks'],result['adjudication_tasks'],result['real_model_invocations']),(4,1,0))
        self.assertEqual(result['batch_runtime']['admissions'],5)
        self.assertEqual(len(result['batch_runtime']['usage']['unknown_total_tokens']),5)
        self.assertIsNone(result['batch_runtime']['usage']['complete_total_tokens'])


if __name__=='__main__':unittest.main()
