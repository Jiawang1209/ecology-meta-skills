"""Invented review-method checks distinguish accounting, declarations and inference."""
import copy
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_run_contract as run_fixture

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
sys.path.insert(0, str(SCRIPTS))


def pin(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


class AvailabilityTests(unittest.TestCase):
    def test_review_methods_api_exists(self):
        self.assertTrue((ROOT / 'research_pipeline/review_methods.py').is_file(), 'review methods implementation absent')


@unittest.skipUnless((ROOT / 'research_pipeline/review_methods.py').exists(), 'first RED: implementation absent')
class MethodsTests(unittest.TestCase):
    def setUp(self):
        self.m = importlib.import_module('research_pipeline.review_methods')
        self.f = run_fixture.RunContractTests(); self.f.setUp(); self.addCleanup(self.f.doCleanups)
        self.f.root = self.f.root.resolve(); self.f.source = self.f.source.resolve()
        self.root = self.f.root
        self.f.evaluate()
        self.run = self.root / 'evaluation'
        self.value = dict(schema_version='review-methods-decisions/1', actor=dict(id='synthetic-analyst',kind='ai'),
            run_manifest_sha256=pin(self.run/'manifest.json')['sha256'], screening=None, identity_input=None,
            qualifications=[], query_bindings=[], report_sources=[], decision_reasons=[],
            scope_assessment=dict(status='unknown',rationale='Synthetic bounded fixture',assumptions=[],gaps=['Search adequacy unassessed']),
            domains=[], appraisals=[], requested_claims=[dict(goal_id='enzyme',kind='bounded_accounting_complete'),
                dict(goal_id='enzyme',kind='systematic_methods_supported'),dict(goal_id='enzyme',kind='primary_inference_supported')])

    def assess(self, name='methods'):
        p = self.root / 'methods-input.json'; p.write_text(json.dumps(self.value))
        manifest = self.m.assess(self.run,p,self.root/name)
        return self.m.validate(manifest)

    def identity(self, links=None):
        p=self.root/'identity-input.json'
        p.write_text(json.dumps(dict(reports=[dict(report_id='r1',doi='',title='Synthetic report',study_links=links or [])])))
        self.value['identity_input']=pin(p)
        self.value['report_sources']=[dict(report_id='r1',source_id='paper',sha256=pin(self.f.source)['sha256'])]

    def appraisal(self, state='unread', risk='unknown'):
        self.identity()
        self.value['domains']=[dict(domain_id='allocation',question='Does allocation support the frozen question?',goal_ids=['enzyme'])]
        self.value['appraisals']=[dict(goal_id='enzyme',report_id='r1',domain_id='allocation',
            source=dict(state=state,statement='Source allocation not assessed',evidence=[]),
            judgment=dict(risk=risk,rationale='Uncertainty retained',assumptions=['Assume comparable allocation for conditional use']),
            consequence=dict(role='primary',rationale='Conditional source use, uncertainty retained'))]

    def screening(self, outcome='include', pending_reason=None, count=1, origin='synthetic', excluded_last=False, native_capture=None):
        protocol=json.loads((ROOT/'examples/search-records/protocol.json').read_text())
        protocol['queries'][0]['strategy']=self.f.protocol['scope']['queries'][0]['text']
        p=self.root/'search-protocol.json';p.write_text(json.dumps(protocol))
        csv=self.root/'records.csv';csv.write_text('record_id,title,doi,year,authors,journal,abstract,url\n'+''.join(str(i)+',Invented report,,2020,,,,\n' for i in range(1,count+1)))
        capture=self.root/'capture'
        if native_capture is None:
            adapter='csv';cp=importlib.import_module('search_records').import_csv(p,'q1',csv,capture,reported_hits=count)
        else:adapter,capture,cp=native_capture
        inp=self.root/'registry-input.json';inp.write_text(json.dumps(dict(schema_version='screening-registry-input/1',parent=None,
            captures=[dict(adapter=adapter,directory=str(capture),receipt_sha256=cp['sha256'],source_namespace=origin)])))
        registry=self.root/'registry';rp=importlib.import_module('screening_registry').build_registry(inp,registry)
        refs=[r['ref'] for r in json.loads((registry/'registry.json').read_text())['occurrences']]
        ref=refs[0]
        decisions=[]
        for stage in ('title_abstract','fulltext'):
            selected=outcome if stage=='fulltext' else 'include'
            decisions.append(dict(decision_id=stage,report_id='r1',stage=stage,actor_id='model',layer='ai_draft',origin='synthetic',outcome=selected,
                criterion_ids=['c'] if selected=='exclude' else [],pending_reason=pending_reason if selected=='pending' else None,
                reason='Synthetic declared decision',evidence=[] if selected=='pending' else [dict(source_id=ref['occurrence_id'],locator='Declared section',read_scope=stage)]))
        if count>1:
            first=copy.deepcopy(decisions);decisions=[]
            for i,ref in enumerate(refs):
                for d in first:
                    d=copy.deepcopy(d);d.update(decision_id=d['decision_id']+str(i),report_id='r'+str(i+1),origin=origin)
                    d['evidence']=[dict(source_id=ref['occurrence_id'],locator='Declared section',read_scope=d['stage'])]
                    if excluded_last and i==count-1:
                        if d['stage']=='fulltext':continue
                        d.update(outcome='exclude',criterion_ids=['ct'])
                    decisions.append(d)
        else:
            for d in decisions:d['origin']=origin
        inp=self.root/'screening-input.json';inp.write_text(json.dumps(dict(schema_version='screening-input/1',parent=None,
            registry=dict(directory=str(registry),receipt_sha256=rp['sha256']),
            protocol=dict(protocol_id='synthetic',version=1,approval_status='not_supplied',criteria=[dict(criterion_id='c',stage='fulltext',description='Declared reason',priority=1),dict(criterion_id='ct',stage='title_abstract',description='Outside requested scope',priority=1)]),
            reports=[dict(report_id='r'+str(i+1),members=[ref],local_sources=[],reason='Synthetic mapping') for i,ref in enumerate(refs)],decisions=decisions,
            views=[dict(view_id='ai',layer='ai_draft',origin=origin,actor_ids=['model'])])))
        screen=self.root/'screening';sp=importlib.import_module('screening_decisions').build_screening(inp,screen)
        self.value['screening']=dict(directory=str(screen),receipt_sha256=sp['sha256'],view_id='ai')
        self.value['query_bindings']=[dict(query_id='q1',capture_sha256=cp['sha256'],coverage_declaration=None)]
        return cp

    def test_complete_bounded_accounting_does_not_claim_search_or_inference(self):
        r=self.assess()
        self.assertTrue(r['accounting']['complete'])
        self.assertEqual([x['supported'] for x in r['claims']],[True,False,False])
        self.assertIn('query_without_native_capture:q1',r['method_gaps'])

    def test_equal_manual_rows_never_imply_database_exhaustion(self):
        self.screening();r=self.assess()
        self.assertEqual(r['search_coverage'][0]['native_coverage'],'manual_export_unknown')
        self.assertEqual(r['search_coverage'][0]['original_metadata']['reported_hits'],r['search_coverage'][0]['original_metadata']['occurrence_count'])
        self.assertIsNone(r['search_coverage'][0]['coverage_declaration'])
        self.assertFalse(r['search_coverage'][0]['coverage_supported'])
        self.assertEqual(r['screening']['selected_view']['origin'],'synthetic')

    def test_sourced_manual_complete_export_remains_attributed_assumption(self):
        self.screening()
        self.value['query_bindings'][0]['coverage_declaration']=dict(status='complete_export',rationale='Export operator declares all supplied records',evidence=[dict(**pin(self.f.source),locator='line 1',quote='Synthetic paper')])
        r=self.assess();q=r['search_coverage'][0]
        self.assertTrue(q['coverage_supported']);self.assertEqual(q['coverage_basis'],'attributed_complete_export')
        self.assertEqual(q['native_coverage'],'manual_export_unknown')
        self.assertFalse(r['claims'][1]['supported'])

    def test_access_gap_cannot_be_typed_as_scientific_exclusion(self):
        self.screening('exclude');self.value['decision_reasons']=[dict(decision_id='fulltext',kind='access_gap',rationale='No full text access')]
        with self.assertRaisesRegex(ValueError,'access_gap'):self.assess()

    def test_pending_paywall_is_retained_and_requires_access_annotation(self):
        self.screening('pending','paywall')
        self.value['decision_reasons']=[dict(decision_id='fulltext',kind='eligibility',rationale='Not eligible')]
        with self.assertRaisesRegex(ValueError,'access_gap'):self.assess()
        self.value['decision_reasons'][0]['kind']='access_gap';r=self.assess()
        self.assertFalse(r['screening']['complete']);self.assertIn('r1',r['screening']['selected_view']['stages']['fulltext']['search_derived']['pending'])

    def test_unknown_appraisal_is_not_low_and_reasoned_primary_remains_qualified(self):
        self.appraisal(risk='low')
        with self.assertRaisesRegex(ValueError,'unknown.*low|low.*unknown'):self.assess()
        self.value['appraisals'][0]['judgment']['risk']='unknown';r=self.assess()
        self.assertTrue(r['appraisals'][0]['qualified_primary'])
        self.assertFalse(r['claims'][2]['supported'])

    def test_unrelated_report_or_source_does_not_qualify_run(self):
        self.identity();self.value['report_sources'][0]['sha256']='a'*64
        with self.assertRaisesRegex(ValueError,'source'):self.assess()
        self.value['report_sources'][0].update(sha256=pin(self.f.source)['sha256'],report_id='unrelated')
        with self.assertRaisesRegex(ValueError,'report'):self.assess()

    def test_identity_links_never_become_independent_k(self):
        ev=dict(**pin(self.f.source),locator='line 1',quote='Synthetic paper')
        self.identity([dict(study_id='A',status='possible',reason='Unresolved identity',evidence=[ev])])
        r=self.assess();self.assertEqual(r['identity']['independent_studies'],None);self.assertEqual(r['identity']['unresolved_report_ids'],['r1'])

    def test_closed_replay_move_tamper_repinned_forgery_and_new_output(self):
        original=self.assess();out=self.root/'methods';anchor=pin(out/'manifest.json')['sha256']
        with self.assertRaises(ValueError):self.assess()
        moved=self.root/'moved';out.rename(moved)
        env=dict(os.environ,PYTHONPATH=str(ROOT))
        p=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.review_methods','validate',str(moved/'manifest.json'),'--expected-sha256',anchor],cwd='/',env=env,capture_output=True,text=True,timeout=60)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),original)
        report=moved/'report.json';v=json.loads(report.read_text());v['claims'][1]['supported']=True;report.write_text(json.dumps(v))
        manifest=moved/'manifest.json';v=json.loads(manifest.read_text());v['files']['report.json']=pin(report)['sha256'];manifest.write_text(json.dumps(v))
        with self.assertRaisesRegex(ValueError,'replay'):self.m.validate(manifest)

    def qualified_pool(self, ids=('A','B'), review_type='pilot'):
        from test_scientific_readiness import decisions_for
        from research_pipeline import scientific_readiness as a
        self.f.package()
        prepared=self.root/'prepared';data=json.loads((prepared/'input.json').read_text())
        data['schema_version']=2
        for c in data['comparisons']:
            c.update(time='early',depth='surface')
            for arm in ('control','treatment'):c[arm].update(unit=c['unit'],unit_evidence=c['unit_evidence'])
        shutil.rmtree(prepared)
        p=self.root/'v2-input.json';p.write_text(json.dumps(data))
        sys.path.insert(0,str(ROOT/'skills/ecology-meta-analysis/scripts'))
        try:run_fixture.PREP.prepare(p,prepared)
        finally:sys.path.pop(0)
        decisions=decisions_for(data)
        for row in decisions['comparisons']:
            for fact in row['source_facts'].values():
                for ev in fact['evidence']:ev.update(locator='Synthetic source statement',verification='self_attested')
        decisions['requests'][0]['inference']='pooled'
        decisions['study_independence']=[dict(study_ids=['A','B'],status='supported_independent',rationale='Synthetic distinct experiments',evidence=[dict(source_id='paper',locator='Synthetic statement',quote='Synthetic paper',verification='self_attested')])]
        p=self.root/'a-input.json';p.write_text(json.dumps(decisions));a.assess(prepared,p,self.root/'qualified')
        self.f.protocol['review_type']=review_type
        p=self.root/'pool-protocol.json';p.write_text(json.dumps(self.f.protocol));frozen=run_fixture.RUN.freeze(p,self.root/'pool-frozen')
        self.f.evidence['protocol_sha256']=pin(frozen/'protocol.json')['sha256']
        p=self.root/'pool-evidence.json';p.write_text(json.dumps(self.f.evidence));run_fixture.RUN.evaluate(frozen,p,self.root/'bound-evaluation')
        self.run=self.root/'bound-evaluation';self.value['run_manifest_sha256']=pin(self.run/'manifest.json')['sha256']
        ev=dict(**pin(self.f.source),locator='Synthetic statement',quote='Synthetic paper')
        self.identity([dict(study_id=i,status='confirmed',reason='Synthetic explicit trial identity',evidence=[ev]) for i in ids])
        self.value['domains']=[dict(domain_id='allocation',question='Does allocation support this question?',goal_ids=['enzyme'])]
        self.value['appraisals']=[dict(goal_id='enzyme',report_id='r1',domain_id='allocation',source=dict(state='not_reported',statement='Allocation not reported in retained reading',evidence=[ev]),judgment=dict(risk='unknown',rationale='Unknown, not observed high bias',assumptions=['Assume exchangeable allocation']),consequence=dict(role='primary',rationale='Conditional adoption with stated uncertainty'))]
        self.value['qualifications']=[dict(goal_id='enzyme',manifest=pin(self.root/'qualified/manifest.json'),scenario_id='main')]

    def test_matching_A_and_confirmed_source_identity_qualify_source_inference(self):
        self.qualified_pool();r=self.assess()
        self.assertTrue(r['claims'][2]['supported'])
        self.assertEqual(r['goals'][0]['qualification']['request']['independent_studies'],2)
        self.assertFalse(r['claims'][1]['supported'])

    def test_systematic_primary_requires_methods_as_well_as_A_pool(self):
        self.qualified_pool(review_type='systematic_review');r=self.assess()
        self.assertTrue(r['goals'][0]['source_inference_qualified'])
        self.assertFalse(r['claims'][2]['supported'])

    def test_positive_looking_wrong_identity_pool_does_not_qualify(self):
        self.qualified_pool(ids=('A','unrelated'))
        r=self.assess();self.assertFalse(r['claims'][2]['supported'])
        self.assertIn('selected_study_without_source_bound_confirmed_report:B',r['goals'][0]['binding_gaps'])

    def test_unread_appraisal_cannot_finish_systematic_methods(self):
        self.appraisal()
        r=self.assess()
        self.assertIn('appraisal_unread_or_unavailable',r['goals'][0].get('method_gaps',[]))

    def test_epmc_bounded_failed_or_synthetic_exhaustion_cannot_be_declared_actual_complete(self):
        from test_search_records import definition, encoded
        from test_epmc_search import Clock, Response, page
        import epmc_search
        for index,mode in enumerate(('bounded','failed','exhausted')):
            value=definition();value['queries'][0]['provider']='europe_pmc'
            value['queries'][0]['strategy']=self.f.protocol['scope']['queries'][0]['text']
            value['resource_policy']['api'].update(page_size=2,max_pages=1,max_attempts=1)
            p=self.root/('epmc-protocol'+str(index)+'.json');p.write_bytes(encoded(value));out=self.root/('epmc'+str(index));clock=Clock()
            def transport(url,timeout):
                if mode=='failed':raise OSError('Synthetic transport failure')
                body=page(['1'],hit=2 if mode=='bounded' else 1,next_cursor='next' if mode=='bounded' else None)
                body['request']['queryString']=value['queries'][0]['strategy']
                return Response(encoded(body))
            cp=epmc_search.search(p,'q1',out,transport=transport,clock=clock,sleeper=clock.sleep)['search_run']
            registry_input=self.root/('epmc-registry-input'+str(index)+'.json');registry_input.write_text(json.dumps(dict(schema_version='screening-registry-input/1',parent=None,captures=[dict(adapter='epmc',directory=str(out),receipt_sha256=cp['sha256'],source_namespace='synthetic')])))
            reg=self.root/('epmc-registry'+str(index));importlib.import_module('screening_registry').build_registry(registry_input,reg)
            capture=json.loads((reg/'registry.json').read_text())['captures']
            self.value['query_bindings']=[dict(query_id='q1',capture_sha256=cp['sha256'],coverage_declaration=dict(status='complete_export',rationale='Caller declares complete',evidence=[dict(**pin(self.f.source),locator='line 1',quote='Synthetic paper')]))]
            rows,gaps=self.m._queries(self.value,self.f.protocol,capture,self.root,False)
            self.assertFalse(rows[0]['actual_search'])
            if mode!='exhausted':self.assertFalse(rows[0]['coverage_supported'])
            self.assertIn('synthetic_capture:q1',gaps)

    def test_goal_domains_scope_to_relevant_reports_and_excluded_identity_stays_visible(self):
        self.f.protocol['goals'].append(dict(self.f.protocol['goals'][0],id='other',outcome='other outcome'))
        self.f.protocol['scope']['source_ids'].append('other_source')
        self.f.targets[:]=[self.f.target('t1','A','early','low')]
        self.f.evidence['sources'][0]['inventory']=self.f.inventory()
        other=self.root/'other.txt';other.write_text('Synthetic unrelated outcome B')
        target=self.f.target('t2','B','early','low',outcome='other outcome')
        inv=self.f.write_pin('other-inventory.json',dict(schema_version='autonomous-target-inventory/1',source_id='other_source',complete=True,targets=[target]))
        self.f.evidence['sources'].append(dict(id='other_source',state='checked',reason='Supplied source',**pin(other),inventory=inv))
        self.f.evidence['dispositions']=[self.f.disposition('t1'),self.f.disposition('t2')]
        p=self.root/'multi-protocol.json';p.write_text(json.dumps(self.f.protocol));frozen=run_fixture.RUN.freeze(p,self.root/'multi-frozen')
        self.f.evidence['protocol_sha256']=pin(frozen/'protocol.json')['sha256']
        p=self.root/'multi-evidence.json';p.write_text(json.dumps(self.f.evidence));run_fixture.RUN.evaluate(frozen,p,self.root/'multi-run')
        self.run=self.root/'multi-run';self.value['run_manifest_sha256']=pin(self.run/'manifest.json')['sha256']
        self.screening(count=3,origin='actual_supplied',excluded_last=True)
        ev1=dict(**pin(self.f.source),locator='line 1',quote='Synthetic paper');ev2=dict(**pin(other),locator='line 1',quote='Synthetic unrelated outcome B')
        p=self.root/'identity-multi.json';p.write_text(json.dumps(dict(reports=[dict(report_id='r'+str(i+1),doi='',title='Supplied report',study_links=[] if i==2 else [dict(study_id=('A','B')[i],status='confirmed',reason='Explicit source identity',evidence=[(ev1,ev2)[i]])]) for i in range(3)])))
        identity=json.loads(p.read_text());identity['reports'][0]['study_links'].append(dict(study_id='unselected_possible',status='possible',reason='Unselected unresolved report link',evidence=[ev1]));p.write_text(json.dumps(identity))
        self.value['identity_input']=pin(p)
        self.value['report_sources']=[dict(report_id='r1',source_id='paper',sha256=ev1['sha256']),dict(report_id='r2',source_id='other_source',sha256=ev2['sha256'])]
        self.value['decision_reasons']=[dict(decision_id='title_abstract2',kind='eligibility',rationale='Outside scope')]
        self.value['query_bindings'][0]['coverage_declaration']=dict(status='complete_export',rationale='Explicit supplied full-export statement',evidence=[ev1])
        self.value['scope_assessment'].update(status='supported',gaps=[],assumptions=['Rely on attributed full export'])
        self.value['domains']=[dict(domain_id='d1',question='Question-defined source appraisal',goal_ids=['enzyme']),dict(domain_id='d2',question='Other outcome appraisal',goal_ids=['other'])]
        self.value['appraisals']=[dict(goal_id=g,report_id=r,domain_id=d,source=dict(state='not_reported',statement='Read source does not report allocation',evidence=[ev]),judgment=dict(risk='unknown',rationale='Not observed high bias',assumptions=['Explicit comparability assumption']),consequence=dict(role='primary',rationale='Conditional use')) for g,r,d,ev in [('enzyme','r1','d1',ev1),('other','r2','d2',ev2)]]
        self.value['requested_claims']=[dict(goal_id=g,kind='systematic_methods_supported') for g in ('enzyme','other')]
        r=self.assess()
        self.assertTrue(all(c['supported'] for c in r['claims']),r['claims'])
        self.assertEqual([g['report_ids'] for g in r['goals']],[['r1'],['r2']])
        self.assertEqual(r['identity']['unresolved_report_ids'],['r1','r3'])
        self.assertEqual(r['identity']['adopted_unresolved_report_ids'],[])

    def test_outer_repinned_identity_derivation_and_unreferenced_files_rejected(self):
        self.identity();self.assess();out=self.root/'methods'
        path=out/'identity/identity.json';data=json.loads(path.read_text());data['summary']['confirmed_study_id_count']=99;path.write_text(json.dumps(data))
        manifest=out/'manifest.json';data=json.loads(manifest.read_text());data['files']['identity/identity.json']=pin(path)['sha256'];manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'identity.*replay'):self.m.validate(manifest)
        self.assess('other-methods');out=self.root/'other-methods';extra=out/'sources/unreferenced.txt';extra.parent.mkdir(exist_ok=True);extra.write_text('Unreferenced payload')
        manifest=out/'manifest.json';data=json.loads(manifest.read_text());data['files']['sources/unreferenced.txt']=pin(extra)['sha256'];data['directories']=sorted(set(data['directories']+['sources']));manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'unreferenced|inventory'):self.m.validate(manifest)

    def test_literal_appraisal_source_tamper_rejected(self):
        self.qualified_pool();self.assess();out=self.root/'methods';path=next((out/'sources').iterdir());path.write_bytes(path.read_bytes()+b'changed')
        with self.assertRaises(ValueError):self.m.validate(out/'manifest.json')

    def test_extra_unselected_confirmed_study_in_same_report_is_retained(self):
        self.qualified_pool(ids=('A','B','unselected'))
        r=self.assess();self.assertTrue(r['claims'][2]['supported'])
        self.assertEqual(r['goals'][0]['selected_study_ids'],['A','B'])
        self.assertIn('unselected',[x['study_id'] for x in r['identity']['audit']['studies']])

    def test_query_alias_retains_native_id_and_requires_canonical_key_literal_strategy(self):
        self.screening()
        self.f.protocol['scope']['queries'][0]['id']='scopus_soil'
        p=self.root/'alias-protocol.json';p.write_text(json.dumps(self.f.protocol))
        frozen=run_fixture.RUN.freeze(p,self.root/'alias-frozen')
        self.f.evidence['protocol_sha256']=pin(frozen/'protocol.json')['sha256']
        self.f.evidence['query_runs'][0]['id']='scopus_soil'
        p=self.root/'alias-evidence.json';p.write_text(json.dumps(self.f.evidence))
        self.run=run_fixture.RUN.evaluate(frozen,p,self.root/'alias-run')
        self.value['run_manifest_sha256']=pin(self.run/'manifest.json')['sha256']
        self.value['query_bindings'][0]['query_id']='scopus_soil'
        try:r=self.assess()
        except ValueError as exc:self.fail('legitimate native query alias refused: '+str(exc))
        row=r['search_coverage'][0]
        self.assertEqual(row['query_id'],'scopus_soil')
        self.assertEqual(row['query']['query_id'],'q1')
        self.assertTrue(row['exact_strategy_match'])
        capture=json.loads((self.root/'registry/registry.json').read_text())['captures']
        changed=copy.deepcopy(self.f.protocol);changed['scope']['queries'][0]['text']+=' extra'
        rows,gaps=self.m._queries(self.value,changed,capture,self.root,False)
        self.assertFalse(rows[0]['exact_strategy_match']);self.assertIn('query_strategy_mismatch:scopus_soil',gaps)
        self.value['query_bindings'][0]['query_id']='unknown_canonical'
        with self.assertRaisesRegex(ValueError,'foreign key'):
            self.m._queries(self.value,self.f.protocol,capture,self.root,False)

    def test_limits_refuse_before_publication_and_preserve_existing_output(self):
        from unittest import mock
        with mock.patch.object(self.m,'MAX_TOTAL',1),self.assertRaisesRegex(ValueError,'byte limit'):self.assess()
        self.assertFalse((self.root/'methods').exists())
        self.assess();before={p.relative_to(self.root/'methods').as_posix():p.read_bytes() for p in (self.root/'methods').rglob('*') if p.is_file()}
        with self.assertRaises(ValueError):self.assess()
        self.assertEqual(before,{p.relative_to(self.root/'methods').as_posix():p.read_bytes() for p in (self.root/'methods').rglob('*') if p.is_file()})

    def test_matching_A_pool_with_bounded_native_capture_refuses_systematic_primary(self):
        from test_search_records import definition, encoded
        from test_epmc_search import Clock, Response, page
        import epmc_search
        self.qualified_pool(review_type='systematic_review')
        value=definition();value['queries'][0].update(provider='europe_pmc',strategy=self.f.protocol['scope']['queries'][0]['text'])
        value['resource_policy']['api'].update(page_size=2,max_pages=1)
        p=self.root/'bounded-native-protocol.json';p.write_bytes(encoded(value));out=self.root/'bounded-native';clock=Clock()
        body=page(['1'],hit=2,next_cursor='next');body['request']['queryString']=value['queries'][0]['strategy']
        cp=epmc_search.search(p,'q1',out,transport=lambda u,t:Response(encoded(body)),clock=clock,sleeper=clock.sleep)['search_run']
        self.screening(native_capture=('epmc',out,cp))
        self.value['query_bindings'][0]['coverage_declaration']=dict(status='complete_export',rationale='Caller declares complete',evidence=[dict(**pin(self.f.source),locator='line 1',quote='Synthetic paper')])
        self.value['scope_assessment'].update(status='supported',gaps=[],assumptions=['Caller assumes coverage'])
        r=self.assess();self.assertTrue(r['goals'][0]['source_inference_qualified']);self.assertFalse(r['claims'][2]['supported'])
        self.assertIn('query_coverage_unsupported:q1',r['claims'][2]['gaps'])
        self.assertEqual(r['search_coverage'][0]['native_coverage'],'bounded')

    def test_multiple_reports_same_study_do_not_inflate_primary_independence(self):
        self.qualified_pool(ids=('A',))
        p=Path(self.value['identity_input']['path']);identity=json.loads(p.read_text());identity['reports'].append(dict(identity['reports'][0],report_id='r2'))
        p.write_text(json.dumps(identity));self.value['identity_input']=pin(p)
        self.value['report_sources'].append(dict(self.value['report_sources'][0],report_id='r2'))
        r=self.assess();self.assertFalse(r['claims'][2]['supported']);self.assertEqual(r['identity']['independent_studies'],None)
        self.assertEqual(r['identity']['multiple_reports_same_study'],{'A':['r1','r2']})

    def test_A_same_experiment_pair_remains_authoritative(self):
        from research_pipeline import scientific_readiness as a
        self.qualified_pool();p=self.root/'a-input.json';decisions=json.loads(p.read_text());decisions['study_independence'][0]['status']='same_experiment';p.write_text(json.dumps(decisions))
        a.assess(self.root/'prepared',p,self.root/'same-qualified');self.value['qualifications'][0]['manifest']=pin(self.root/'same-qualified/manifest.json')
        r=self.assess();self.assertFalse(r['claims'][2]['supported']);self.assertEqual(r['goals'][0]['qualification']['request']['independent_studies'],None)

    def test_incomplete_run_accounting_is_a_method_gap(self):
        self.f.evidence['sources'][0]['inventory']=self.f.inventory(complete=False)
        self.f.evaluate('incomplete-run');self.run=self.root/'incomplete-run';self.value['run_manifest_sha256']=pin(self.run/'manifest.json')['sha256']
        r=self.assess();self.assertFalse(r['accounting']['complete']);self.assertIn('bounded_accounting_incomplete',r['method_gaps'])

    def test_missing_D_appraisal_does_not_relabel_supported_A_qualification(self):
        self.qualified_pool();self.value['domains']=[];self.value['appraisals']=[]
        r=self.assess()
        self.assertTrue(r['goals'][0]['qualification']['supported'])
        self.assertFalse(r['goals'][0]['source_inference_qualified']);self.assertFalse(r['claims'][2]['supported'])
        self.assertIn('goal_appraisal_domains_missing',r['claims'][2]['gaps'])
        self.assertNotIn('scientific_qualification_not_supported',r['claims'][2]['gaps'])

    def test_repinned_extra_qualification_children_and_empty_source_dirs_rejected(self):
        self.qualified_pool();self.assess();original=self.root/'methods'
        for index,name in enumerate(('qualifications/unreferenced.txt','qualifications/unused','sources/unused')):
            out=self.root/('extra-closure'+str(index));shutil.copytree(original,out);path=out/name
            if name.endswith('.txt'):path.write_text('Unreferenced payload')
            else:path.mkdir()
            manifest=out/'manifest.json';manifest.write_bytes(self.m.rc._bytes(dict(schema_version=self.m.PACKAGE,**self.m._inventory(out, omit_own_manifest=True))))
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'qualification|source.*inventory'):
                self.m.validate(manifest)

    def test_identity_rebuild_includes_manifest_named_and_ordinary_extra_files(self):
        self.qualified_pool();expected=self.assess();original=self.root/'methods'
        self.assertTrue(expected['claims'][2]['supported'])
        self.assertEqual(self.m.validate(original/'manifest.json'),expected)
        for name in ('manifest.json','other.json'):
            out=self.root/('identity-extra-'+name);shutil.copytree(original,out)
            extra=out/'identity'/name;extra.write_text('{}\n')
            manifest=out/'manifest.json';value=json.loads(manifest.read_text())
            value['files']['identity/'+name]=pin(extra)['sha256'];manifest.write_text(json.dumps(value))
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'identity closure replay'):
                self.m.validate(manifest)

    def test_symlink_and_extra_file_rejected(self):
        self.assess();out=self.root/'methods';(out/'extra').symlink_to(self.f.source)
        with self.assertRaises(ValueError):self.m.validate(out/'manifest.json')
