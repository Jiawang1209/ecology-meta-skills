"""Synthetic bounded recovery contract; callback execution is not model/science proof."""
import copy
import importlib
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

from research_pipeline import review_support as io


class EvidenceRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root/'source.txt'
        self.source.write_text('Mean 3; error type unknown.\nTechnical replicates only.\nSD not reported.\nContext defines error statistic as SD.\n')
        self.ev = [dict(source_id='S', locator=dict(kind='txt_line', line=1), quote='error type unknown')]
        self.plan = dict(schema_version='evidence-recovery-plan@1', question='Recover source meaning',
                         policy=dict(max_total_attempts=3, max_attempts_per_item=2),
                         handlers=[dict(handler_id='reader', authorized=True, available=True)],
                         sources=[dict(source_id='S', path=str(self.source))],
                         items=[self.item()])

    def item(self, item_id='gap', **kw):
        return dict(dict(item_id=item_id, status='unread', source_ids=['S'], requested_fields=['error_type'],
                         rationale='Material not read yet', evidence=[], alternatives=[],
                         replication='unknown', membership=dict(status='not_applicable',
                         missing_members=[], missing_components=[])), **kw)

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.evidence_recovery'),
                             'Bounded evidence recovery has not been implemented')
        return importlib.import_module('research_pipeline.evidence_recovery')

    def freeze(self):
        path=self.root/'plan.json';io.write_json(path,self.plan)
        return self.api().freeze(path,self.root/'ledger')

    def result(self, outcome='unknown', **kw):
        return dict(dict(outcome=outcome, reason='Preserve unknown source error type',
                         attribution=dict(actor='local-reader', method='source context review'),
                         readings=[dict(reading_id='whole-1', fields=dict(error_type=dict(status='unknown',value=None)),
                                        evidence=copy.deepcopy(self.ev))]), **kw)

    def attempt(self, ledger, attempt_id='A', handler=None, **kw):
        return self.api().attempt(ledger,'gap',attempt_id,'reader',
                                 {} if handler is None else {'reader':handler},**kw)

    def test_actual_callback_is_reserved_before_call_and_idempotently_replayed(self):
        ledger=self.freeze(); calls=[]
        def reader(context):
            state=self.api().validate(ledger)
            self.assertEqual(state['items'][0]['state'],'uncertain')
            self.assertEqual(state['budget']['used_total'],1)
            self.assertEqual(context['action'],'bounded_read')
            self.assertTrue(Path(context['sources'][0]['path']).is_file())
            calls.append(context);return self.result()
        first=self.attempt(ledger,handler=reader)
        self.assertEqual(first['execution'],'called');self.assertEqual(first['result']['outcome'],'unknown')
        self.assertEqual(self.attempt(ledger,handler=reader),first);self.assertEqual(len(calls),1)
        self.assertEqual(self.api().validate(ledger)['items'][0]['original_status'],'unread')

    def test_gap_routes_preserve_original_and_author_not_reported_never_calls(self):
        cases=[('not_read','bounded_read'),('unreadable','alternative_read'),
               ('unclear_unit','context_review'),('unclear_statistic','context_review'),
               ('conflicting','context_review'),('unknown','context_review')]
        for status,action in cases:
            with self.subTest(status=status):
                self.plan['items']=[self.item(status=status)]
                if status=='unreadable':
                    self.plan['sources']=[dict(source_id='S',status='unavailable',reason='Unavailable original'),
                                          dict(source_id='ALT',path=str(self.source))]
                    self.plan['items'][0]['source_ids']=['S','ALT']
                path=self.root/('plan-'+status+'.json');io.write_json(path,self.plan)
                ledger=self.api().freeze(path,self.root/status)
                self.assertEqual(self.api().validate(ledger)['items'][0]['action'],action)
        self.plan['sources']=[dict(source_id='S',path=str(self.source))]
        self.plan['items']=[self.item(status='not_reported', evidence=[dict(source_id='S',locator=dict(kind='txt_line',line=3),quote='SD not reported')])]
        ledger=self.freeze()
        receipt=self.attempt(ledger,handler=lambda _:self.fail('not_reported cannot fetch forever'))
        self.assertEqual(receipt['execution'],'not_called');self.assertEqual(receipt['disposition'],'documented_gap')

    def test_unavailable_unauthorized_and_simulated_are_never_actual_calls(self):
        ledger=self.freeze()
        self.assertEqual(self.attempt(ledger)['execution'],'unavailable')
        self.assertEqual(self.attempt(ledger,'B',lambda _:self.fail('simulation invoked'),simulate=True)['execution'],'simulated')
        self.assertEqual(self.api().validate(ledger)['budget']['used_total'],2)
        self.plan['handlers'][0]['authorized']=False
        other=self.root/'unauthorized.json';io.write_json(other,self.plan)
        ledger=self.api().freeze(other,self.root/'unauthorized')
        self.assertEqual(self.attempt(ledger,handler=lambda _:self.fail('unauthorized call'))['execution'],'unavailable')

    def test_budget_exhaustion_resume_and_failed_calls_do_not_reset(self):
        ledger=self.freeze();calls=[]
        def broken(_):calls.append(1);raise RuntimeError('backend failed')
        first=self.attempt(ledger,handler=broken)
        self.assertEqual(first['result']['outcome'],'failed')
        self.assertEqual(first['result']['error']['type'],'RuntimeError')
        self.attempt(ledger,'B',broken)
        self.assertEqual(self.attempt(ledger,'C',broken)['disposition'],'exhausted')
        moved=self.root/'moved';shutil.move(str(ledger.parent),moved)
        self.assertEqual(self.attempt(moved/'manifest.json','D',broken)['disposition'],'exhausted')
        self.assertEqual(len(calls),2)
        self.assertEqual(self.api().validate(moved/'manifest.json')['budget']['used_total'],2)

    def test_interruption_consumes_reservation_without_automatic_reexecution(self):
        ledger=self.freeze();calls=[]
        def interrupted(_):calls.append(1);raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):self.attempt(ledger,handler=interrupted)
        state=self.api().validate(ledger);self.assertEqual(state['items'][0]['state'],'uncertain')
        self.assertEqual(self.attempt(ledger,handler=lambda _:self.fail('replay invoked'))['execution'],'uncertain')
        self.assertEqual(self.attempt(ledger,'B',lambda _:self.fail('uncertain item retried'))['disposition'],'uncertain')
        self.assertEqual(len(calls),1)

    def test_uncertain_item_does_not_block_other_gap(self):
        self.plan['items'].append(self.item('other'))
        ledger=self.freeze()
        def interrupted(_):raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):self.attempt(ledger,handler=interrupted)
        receipt=self.api().attempt(ledger,'other','B','reader',{'reader':lambda _:self.result()})
        self.assertEqual(receipt['execution'],'called')

    def test_unknown_not_reported_and_conflicting_whole_readings_are_retained(self):
        self.plan['items'][0]['alternatives']=[dict(reading_id='original',fields=dict(error_type=dict(status='unknown',value=None)),evidence=self.ev)]
        ledger=self.freeze(); result=self.result('conflicting')
        result['readings'].append(dict(reading_id='alternative',fields=dict(error_type=dict(status='not_reported',value=None)),evidence=self.ev))
        self.attempt(ledger,handler=lambda _:result)
        state=self.api().validate(ledger)['items'][0]
        self.assertEqual(state['alternatives'],self.plan['items'][0]['alternatives'])
        self.assertEqual(state['attempts'][0]['result']['readings'],result['readings'])
        self.assertFalse(state['analysis_adopted'])

    def test_resolved_requires_source_evidence_attribution_and_preserves_unknown_nulls(self):
        for patch in (dict(readings=[]),dict(attribution={}),
                      dict(readings=[dict(reading_id='R',fields=dict(sd=dict(status='unknown',value=1)),evidence=self.ev)])):
            with self.subTest(patch=patch):
                path=self.root/('case'+str(len(list(self.root.glob('case*')))))
                plan=path.with_suffix('.json');io.write_json(plan,self.plan)
                ledger=self.api().freeze(plan,path)
                r=self.attempt(ledger,handler=lambda _:self.result('resolved',**patch))
                self.assertEqual(r['result']['outcome'],'failed')
        ledger=self.freeze();r=self.attempt(ledger,handler=lambda _:self.result('resolved'))
        self.assertEqual(r['result']['outcome'],'failed');self.assertFalse(self.api().validate(ledger)['items'][0]['analysis_adopted'])

    def test_resolved_requires_known_fields_and_cannot_hide_unknown_readings(self):
        self.plan['items'][0]['requested_fields']=['mean']
        ledger=self.freeze()
        result=self.result('resolved')
        result['readings'][0]['fields']={'mean':dict(status='reported',value=3)}
        result['readings'][0]['evidence'][0]['quote']='Mean 3'
        self.assertEqual(self.attempt(ledger,handler=lambda _:result)['result']['outcome'],'resolved')
        self.assertFalse(self.api().validate(ledger)['items'][0]['analysis_adopted'])
        result['readings'].append(self.result()['readings'][0])
        result['readings'][1]['reading_id']='unresolved-alternative'
        path=self.write_plan('other');ledger=self.api().freeze(path,self.root/'other')
        self.assertEqual(self.attempt(ledger,handler=lambda _:result)['result']['outcome'],'failed')

    def test_physical_quote_tampering_and_source_change_fail_closed(self):
        ledger=self.freeze();r=self.result('resolved');r['readings'][0]['evidence'][0]['quote']='SD = 1'
        self.assertEqual(self.attempt(ledger,handler=lambda _:r)['result']['outcome'],'failed')
        source=next((ledger.parent/'sources').iterdir());source.write_text('changed')
        with self.assertRaises(ValueError):self.attempt(ledger,'B',lambda _:self.fail('changed source'))
        with self.assertRaises(ValueError):self.api().validate(ledger)

    def test_source_change_during_callback_is_failed_and_never_resolved(self):
        ledger=self.freeze()
        def reader(context):
            Path(context['sources'][0]['path']).write_text('changed')
            return self.result('resolved')
        with self.assertRaises(ValueError):self.attempt(ledger,handler=reader)
        results=list((ledger.parent/'attempts').glob('*/result.json'))
        self.assertEqual(len(results),1)
        self.assertEqual(io.load(results[0])['payload']['result']['outcome'],'failed')

    def test_receipt_corruption_extra_files_and_reused_id_fail_closed(self):
        ledger=self.freeze();self.attempt(ledger,handler=lambda _:self.result())
        with self.assertRaises(ValueError):self.api().attempt(ledger,'gap','A','another',{})
        result=next((ledger.parent/'attempts').glob('*/result.json'))
        data=io.load(result);data['payload']['execution']='simulated';io.write_json(result,data)
        with self.assertRaises(ValueError):self.api().validate(ledger)

    def test_malformed_result_is_failed_not_a_successful_invocation(self):
        ledger=self.freeze();receipt=self.attempt(ledger,handler=lambda _:dict(outcome='resolved'))
        self.assertEqual(receipt['execution'],'called');self.assertEqual(receipt['result']['outcome'],'failed')

    def test_incomplete_membership_and_technical_replicates_remain_ineligible(self):
        self.plan['items'][0].update(membership=dict(status='incomplete',missing_members=['plant-3'],missing_components=['root']),evidence=self.ev)
        ledger=self.freeze();calls=[]
        def reader(_):calls.append(1);return self.result()
        r=self.attempt(ledger,handler=reader)
        self.assertEqual(r['execution'],'called');self.assertEqual(len(calls),1)
        state=self.api().validate(ledger)['items'][0]
        self.assertEqual(state['eligibility_note'],'blocked_membership_requires_existing_raw_unit_validation')
        self.assertFalse(state['analysis_adopted'])
        self.assertEqual(self.api().validate(ledger)['items'][0]['membership']['missing_members'],['plant-3'])
        self.plan['items'][0]=self.item(replication='technical',evidence=[dict(source_id='S',locator=dict(kind='txt_line',line=2),quote='Technical replicates only')])
        p=self.root/'technical.json';io.write_json(p,self.plan);ledger=self.api().freeze(p,self.root/'technical')
        self.assertEqual(self.attempt(ledger,handler=lambda _:self.fail('technical n cannot upgrade'))['disposition'],'ineligible_technical')

    def test_claimed_absence_technical_or_missing_membership_require_available_source_evidence(self):
        for changes in (dict(status='not_reported'),dict(replication='technical'),
                        dict(membership=dict(status='incomplete',missing_members=['m'],missing_components=[]))):
            with self.subTest(changes=changes):
                self.plan['items']=[self.item(**changes)]
                with self.assertRaises(ValueError):self.freeze()

    def test_plan_exact_status_policy_and_incomplete_roster_fail_closed(self):
        for mutate in (lambda p:p['items'][0].update(status='maybe_read'),
                       lambda p:p['policy'].update(max_attempts_per_item=0),
                       lambda p:p['items'][0]['membership'].update(status='complete',missing_members=['missing']),
                       lambda p:p.update(expected_n=5)):
            data=copy.deepcopy(self.plan);mutate(data);path=self.root/'bad.json';io.write_json(path,data)
            with self.assertRaises(ValueError):self.api().freeze(path,self.root/'bad')

    def test_global_budget_is_shared_and_preserved_across_items(self):
        self.plan['policy']['max_total_attempts']=1;self.plan['items'].append(self.item('other'))
        ledger=self.freeze();self.attempt(ledger)
        self.assertEqual(self.api().attempt(ledger,'other','B','reader',{})['disposition'],'exhausted')

    def test_source_inventory_unavailable_cannot_be_inspected_absence(self):
        self.plan['sources']=[dict(source_id='S',status='unavailable',reason='no bytes')]
        ledger=self.freeze();self.assertEqual(self.attempt(ledger)['execution'],'unavailable')
        self.plan['items'][0].update(status='not_reported',evidence=self.ev)
        with self.assertRaises(ValueError):self.api().freeze(self.write_plan('absent'),self.root/'absent')

    def test_other_item_reserved_inside_callback_does_not_corrupt_completed_history(self):
        self.plan['items'].append(self.item('other'))
        ledger=self.freeze()
        def reader(_):
            self.api().attempt(ledger,'other','B','reader',{})
            return self.result()
        self.assertEqual(self.attempt(ledger,handler=reader)['execution'],'called')
        self.assertEqual(self.api().validate(ledger)['budget']['used_total'],2)

    def test_not_reported_result_cannot_claim_inspected_absence_without_evidence(self):
        ledger=self.freeze()
        result=self.result('not_reported',readings=[])
        self.assertEqual(self.attempt(ledger,handler=lambda _:result)['result']['outcome'],'failed')

    def test_unavailable_receipt_records_why_no_handler_was_called(self):
        ledger=self.freeze();receipt=self.attempt(ledger)
        self.assertEqual(receipt['reason'],'No callable supplied for frozen handler')

    def test_native_docx_physical_evidence_reuses_existing_reader(self):
        import zipfile
        source=self.root/'source.docx'
        with zipfile.ZipFile(source,'w') as archive:
            archive.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
            archive.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>SD not reported</w:t></w:r></w:p></w:body></w:document>')
        self.plan['sources'][0]['path']=str(source)
        from research_pipeline import evidence_recovery as recovery
        pin=dict(path='source.docx',sha256=io.ex.digest(source),bytes=source.stat().st_size)
        entry=recovery.file_readings.reader_plan([pin])[0]
        channels=recovery.file_readings._channels(recovery.file_readings.parse_file(source,entry))
        self.assertTrue(channels)
        self.ev=[dict(source_id='S',locator=channels[0][0],quote='SD not reported')]
        ledger=self.freeze()
        self.assertEqual(self.attempt(ledger,handler=lambda _:self.result('not_reported'))['result']['outcome'],'not_reported')

    def test_corrupt_or_extra_receipts_and_stale_lock_are_fail_closed(self):
        for kind in ('truncated','extra','lock','unsupported'):
            with self.subTest(kind=kind):
                plan=self.write_plan(kind);ledger=self.api().freeze(plan,self.root/kind)
                self.attempt(ledger,handler=lambda _:self.result())
                if kind=='truncated':next((ledger.parent/'attempts').glob('*/result.json')).write_text('{')
                elif kind=='extra':(ledger.parent/'untracked.txt').write_text('extra')
                elif kind=='lock':(ledger.parent/'.reservation.lock').write_text('interrupted publication')
                else:
                    result=next((ledger.parent/'attempts').glob('*/result.json'));data=io.load(result)
                    data['payload']['result']['outcome']='guessed';data['sha256']=io.fingerprint(data['payload']);io.write_json(result,data)
                with self.assertRaises(ValueError):self.api().validate(ledger)

    def test_unknown_membership_can_collect_but_never_adopts_or_relabels_n(self):
        self.plan['items'][0]['membership']['status']='unknown'
        self.plan['items'][0]['requested_fields']=['mean']
        ledger=self.freeze()
        r=self.result('resolved');r['readings'][0]['fields']={'mean':dict(status='reported',value=3)}
        r['readings'][0]['evidence'][0]['quote']='Mean 3'
        receipt=self.attempt(ledger,handler=lambda _:r)
        self.assertEqual(receipt['execution'],'called')
        item=self.api().validate(ledger)['items'][0]
        self.assertEqual(item['membership']['status'],'unknown')
        self.assertEqual(item['eligibility_note'],'blocked_membership_requires_existing_raw_unit_validation')
        self.assertFalse(item['analysis_adopted'])

    def test_self_attested_document_locator_cannot_supply_resolved_proof(self):
        ledger=self.freeze();r=self.result('resolved')
        r['readings'][0]['fields']={'mean':dict(status='reported',value=3)}
        r['readings'][0]['evidence'][0]['locator']={'kind':'document','location':'unverified page'}
        self.assertEqual(self.attempt(ledger,handler=lambda _:r)['result']['outcome'],'failed')

    def test_resolved_whole_reading_must_cover_explicit_requested_fields(self):
        self.plan['items'][0]['status']='unclear_statistic'
        ledger=self.freeze();r=self.result('resolved')
        r['readings'][0]['fields']={'mean':dict(status='reported',value=3)}
        r['readings'][0]['evidence'][0]['quote']='Mean 3'
        self.assertEqual(self.attempt(ledger,handler=lambda _:r)['result']['outcome'],'failed')
        r['readings'][0]['fields']={'error_type':dict(status='reported',value='SD')}
        r['readings'][0]['evidence']=[dict(source_id='S',locator=dict(kind='txt_line',line=4),quote='Context defines error statistic as SD')]
        self.assertEqual(self.attempt(ledger,'B',lambda _:r)['result']['outcome'],'resolved')
        item=self.api().validate(ledger)['items'][0]
        self.assertEqual(item['disposition'],'resolved_candidate');self.assertFalse(item['analysis_adopted'])

    def test_each_resolved_whole_reading_requires_physical_support(self):
        self.plan['items'][0]['requested_fields']=['mean']
        ledger=self.freeze();r=self.result('resolved')
        r['readings'][0]['fields']={'mean':dict(status='reported',value=3)}
        r['readings'][0]['evidence'][0]['quote']='Mean 3'
        other=copy.deepcopy(r['readings'][0]);other['reading_id']='unverified'
        other['evidence'][0]['locator']={'kind':'document','location':'declared only'}
        r['readings'].append(other)
        self.assertEqual(self.attempt(ledger,handler=lambda _:r)['result']['outcome'],'failed')

    def test_predispatch_source_failure_never_claims_callback_execution(self):
        from unittest.mock import patch
        for transient in (False, True):
            with self.subTest(transient=transient):
                api=self.api();plan=self.write_plan('preflight-'+str(transient))
                ledger=api.freeze(plan,self.root/('preflight-'+str(transient)))
                source=next((ledger.parent/'sources').iterdir());original=source.read_bytes()
                real_base=api._base;checks=[];calls=[]
                def checked(manifest):
                    checks.append(1)
                    if len(checks)==2:
                        source.write_text('injected source change')
                        try:return real_base(manifest)
                        finally:
                            if transient:source.write_bytes(original)
                    return real_base(manifest)
                def reader(_):calls.append(1);return self.result()
                with patch.object(api,'_base',side_effect=checked):
                    if transient:receipt=self.attempt(ledger,handler=reader)
                    else:
                        with self.assertRaises(ValueError):self.attempt(ledger,handler=reader)
                        receipt=io.load(next((ledger.parent/'attempts').glob('*/result.json')))['payload']
                self.assertEqual(calls,[])
                self.assertEqual(receipt['execution'],'not_called')
                self.assertEqual(receipt['disposition'],'failed')
                self.assertEqual(receipt['reason'],'Pre-dispatch source validation failed; callback not called')
                self.assertEqual(receipt['result']['outcome'],'failed')
                self.assertEqual(receipt['result']['readings'],[])
                source.write_bytes(original)
                self.assertEqual(api.validate(ledger)['budget']['used_total'],1)
                self.assertEqual(self.attempt(ledger,handler=reader),receipt)
                self.assertEqual(calls,[])

    def test_simulation_execution_cannot_override_non_simulated_reservation(self):
        ledger=self.freeze();self.attempt(ledger)
        path=next((ledger.parent/'attempts').glob('*/result.json'));value=io.load(path)
        value['payload']['execution']='simulated';value['sha256']=io.fingerprint(value['payload']);io.write_json(path,value)
        with self.assertRaises(ValueError):self.api().validate(ledger)

    def write_plan(self,name):
        path=self.root/(name+'.json');io.write_json(path,self.plan);return path


if __name__=='__main__':unittest.main()
