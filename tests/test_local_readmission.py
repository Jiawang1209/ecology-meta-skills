"""Synthetic main-accepted history and passive transport, never worker authority."""
import copy
import shutil
import io
import hashlib
from pathlib import Path
from unittest.mock import patch

import test_local_candidates as fixtures
import test_local_candidate_sources as source_fixtures
import test_batch_jobs as b
import file_readings as raw
import local_candidates as local
import batch_hostworker as host
import review_decisions as reviews
import reviewed_dataset as reviewed
try:
    import local_admission_transport as admission
except ImportError:
    admission=None


class ReadmissionTests(fixtures.LocalCandidateTests):
    def available(self):self.assertIsNotNone(admission,'bounded local accepted-history adapter is missing')

    def accepted(self,version=1,partial=False):
        self.available();text=fixtures.TEXT+'Control final response; unit mg/kg; mean 12; SD 2\n'
        if version==1:self.prepare(text)
        else:
            source_fixtures.LocalSourcesTests.prepare_v2(self,entries=[('article.txt',text.encode())],unselected=[('unsupported.bin',b'unknown physical material')] if partial else ());doc=next(iter(local.validate_candidates(self.cp)['documents'].values()));self.fill(self.data,doc);self.save(self.data)
        self.old_review=reviews.init_review(self.cp,self.link,self.root/'old-review');self.old_review=self.accept(self.old_review);self.old_review=self.accept(self.old_review,mapping=True)
        self.old_product=reviewed.materialize_reviewed(self.old_review,self.worker/'output/reviewed')
        result=host.finalize_return(self.run,'one',self.old_product,job_status='partial' if partial else None,failures=['Unselected material remains a physical gap'] if partial else None);self.record(self.c,result)
        self.old_claim=copy.deepcopy(self.c);self.old_run_pins=b.batch._pins(self.run)
        return result

    def revision(self):
        self.transport=admission.pack_review(self.old_review,self.inputs/'inputs/predecessor-review.zip')
        job=b.batch.load(self.run/'jobs/one/revisions/1/job.json');job['revision']=2
        job['decision_input']={'status':'present','pins':[b.pin(self.inputs,'inputs/predecessor-review.zip',version='accepted-review-snapshot/1')]}
        b.batch.revise_job(self.run,'one',job,b.batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='Synthetic explicit accepted dependency')
        self.c=self.claim();self.worker=self.run/self.c['worker_directory']
        return job

    def test_passive_review_transport_preserves_bytes_and_bounds(self):
        self.accepted();transport=admission.pack_review(self.old_review,self.root/'review.zip')
        with patch.object(raw,'parse_file',side_effect=AssertionError('transport parsed source')):
            restored=admission.restore_review(transport,self.root/'restored')
        self.assertEqual(restored.read_bytes(),self.old_review.read_bytes())
        self.assertEqual(b.batch._pins(restored.parent),b.batch._pins(self.old_review.parent))
        with self.assertRaises(admission.AdmissionNeedsInput):admission.restore_review(transport,self.root/'over',budget=admission.Budget(max_total_bytes=1))
        self.assertFalse((self.root/'over').exists())

    def test_unchanged_accepted_dependency_is_replayed_under_original_claim(self):
        self.accepted();old_raw=(self.old_product.parent/'review/candidate/readings/file-readings.json').read_bytes();self.revision()
        copied=self.worker/'output/reused';shutil.copytree(self.old_product.parent,copied)
        result=host.finalize_return(self.run,'one',copied/'reviewed.json');self.assertEqual(result['job_status'],'succeeded');self.record(self.c,result)
        self.assertEqual((copied/'review/candidate/readings/file-readings.json').read_bytes(),old_raw)
        state=b.batch._validated_state(self.run);attempt=state['jobs']['one']['attempts'][-1]
        self.assertEqual(attempt['admission_basis'],'pinned_accepted_dependency')

    def test_worker_review_without_prior_main_acceptance_is_not_dependency(self):
        self.available();self.prepare();review=reviews.init_review(self.cp,self.link,self.root/'unaccepted-review');review=self.accept(review);review=self.accept(review,mapping=True)
        admission.pack_review(review,self.inputs/'inputs/predecessor-review.zip')
        b.batch.recover_job(self.run,'one',b.batch.summarize_run(self.run)['head'],reason='Synthetic producer stopped')
        job=b.batch.load(self.run/'jobs/one/revisions/1/job.json');job.update(revision=2,decision_input={'status':'present','pins':[b.pin(self.inputs,'inputs/predecessor-review.zip',version='accepted-review-snapshot/1')]})
        before=b.batch._pins(self.run)
        self.assertRaises(ValueError,b.batch.revise_job,self.run,'one',job,b.batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='Unaccepted review must not authorize')
        self.assertEqual(before,b.batch._pins(self.run))

    def corrected(self,version=1,noop=False):
        self.accepted(version);self.revision();rp=raw.read_files(self.worker/'payload.json',self.root/'new-raw');cp=local.init_candidates(rp,self.root/'new-candidate',candidate_version=b.batch.load(self.cp)['candidate_version'])
        data=b.batch.load(cp);doc=next(iter(local.validate_candidates(cp)['documents'].values()));self.fill(data,doc,fixtures.TEXT)
        field=data['candidates'][0]['fields']['mean'];ev=data['candidates'][0]['evidence'][2];start=ev['quote'].index('12')
        if not noop:field.update(value='12',evidence=['E2'],role_evidence=['E2'],token={'text':'12','fragments':[{'evidence_id':'E2','start':start,'end':start+2}]})
        b.write(cp,data)
        parent=reviews.validate_review(self.old_review);old=parent['events'][0]
        spec=dict(predecessor=dict(path='predecessor/review.json',sha256=b.batch.digest(self.old_review),head_sha256=parent['data']['head_sha256'],input_fingerprint=parent['data']['input_fingerprint']),old_claim=dict(decision_id=old['decision_id'],event_sha256=parent['data']['events'][0]['sha256'],subject=old['subject'],mapping_id='M'),new_claim=dict(subject={'candidate_id':'A','field':'mean','mapping_id':None},mapping_id='M'))
        review=reviews.init_correction_review(cp,self.link,self.old_review,spec,self.root/'correction')
        return review,spec

    def decision(self,review,action,where,*,mapping=False,spec=None,evidence_id='E2'):
        data=b.batch.load(review);event=dict(decision_id=where,parent_head_sha256=data['head_sha256'],subject={'candidate_id':'A','field':None if mapping else 'mean','mapping_id':'M' if mapping else None},action=action,actor={'actor_id':'synthetic-ai','kind':'ai'},confirmation={'kind':'agent_source_check','reference':'synthetic'},reason='Synthetic physical correction review',evidence_ids=[evidence_id] if not mapping else ['E0'],supersedes_decision_id=None)
        previous=[e for e in reviews.validate_review(review)['events'] if e['subject']==event['subject']]
        event['supersedes_decision_id']=previous[-1]['decision_id'] if previous else None
        if action=='propose_correction':
            import review_corrections as corrections
            event['proposal']={'description':'Different explicit source summary','old_decision':corrections.old_ref(spec),'new_candidate':corrections.new_ref(data)}
        if action=='accept' and not mapping:
            import review_corrections as corrections
            event['supersedes_decision_ref']=corrections.old_ref(spec)
        return reviews.record_decision(review,event,self.root/where)

    def test_local_correction_requires_proposal_field_and_mapping_accepts(self):
        review,spec=self.corrected();review=self.decision(review,'propose_correction','proposal',spec=spec)
        review=self.decision(review,'accept','corrected-field',spec=spec)
        before=reviewed.materialize_reviewed(review,self.root/'before-mapping');self.assertFalse(any(r['status']=='applied' for r in reviewed.validate_reviewed(before)['fields']))
        review=self.decision(review,'accept','corrected-mapping',mapping=True,spec=spec)
        path=reviewed.materialize_reviewed(review,self.worker/'output/corrected');self.assertEqual(next(r for r in reviewed.validate_reviewed(path)['fields'] if r['field']=='mean')['applied_value'],12)
        result=host.finalize_return(self.run,'one',path);self.record(self.c,result);self.assertTrue(b.batch.validate_run(self.run)['validated'])

    def test_all_historical_raw_headers_precede_every_parser(self):
        self.accepted();self.revision();copied=self.worker/'output/reused';shutil.copytree(self.old_product.parent,copied)
        graph=admission.raw_graph(copied/'reviewed.json')
        expectations=admission.expectations(graph,current_binding={'wrong':'claim'},current_runtime={},dependencies=[])
        with patch.object(raw,'parse_file',side_effect=AssertionError('header mismatch parsed source')):
            self.assertRaises(ValueError,host.replay_artifact,copied/'reviewed.json',replay_context=expectations)

    def test_two_root_correct_current_and_wrong_ancestor_header_runs_zero_readers(self):
        import local_zip_reader
        import direct_pdf_reader
        review,_=self.corrected(version=2);graph=admission.raw_graph(review);self.assertEqual(len(graph),2)
        state=b.batch._validated_state(self.run);job=state['jobs']['one']['job'];protocol=b.batch.load(b.batch._job_root(self.run,job)/'protocol.json')
        context=admission.expectations(graph,current_binding=raw.expected_binding(job,self.c,protocol),current_runtime=b.batch._worker_runtime(self.c['runtime'],'one'),dependencies=state['job_admissions'][('one',2)])
        self.assertEqual(context[0]['origin'],'current_claim');self.assertIsInstance(context[1]['origin'],dict)
        # All source roots and accepted selectors are genuine. Only the independently
        # supplied ancestor expectation is made wrong; the current header is correct.
        wrong=copy.deepcopy(context);wrong[1]['expected_runtime']['worker_projection']='wrong-original-runtime'
        with patch.object(raw,'parse_file',side_effect=AssertionError('direct parser ran')),patch.object(local_zip_reader,'read_zip',side_effect=AssertionError('ZIP parser ran')),patch.object(direct_pdf_reader,'_run',side_effect=AssertionError('PDF tool probe ran')):
            with self.assertRaisesRegex(ValueError,'actual runtime'):
                with admission.replay_scope(review,wrong):self.fail('ancestor mismatch accepted')

    def test_claim_and_reading_renames_do_not_create_corrections(self):
        with self.assertRaisesRegex(ValueError,'changed value/token/evidence/source'):self.corrected(noop=True)

    def test_local_v2_correction_uses_accepted_prefix(self):
        review,spec=self.corrected(version=2);review=self.decision(review,'propose_correction','proposal2',spec=spec);review=self.decision(review,'accept','accept2',spec=spec);review=self.decision(review,'accept','mapping2',mapping=True,spec=spec)
        path=reviewed.materialize_reviewed(review,self.worker/'output/corrected');result=host.finalize_return(self.run,'one',path);self.record(self.c,result)
        self.assertTrue(b.batch.validate_run(self.run)['validated'])

    def test_linked_parent_is_closed_main_proof_with_separate_clock(self):
        self.accepted();state=b.batch._validated_state(self.run);selected=state['accepted_dependencies'][0]['selector']
        parent_zip=admission.pack_run(self.run,self.inputs/'inputs/parent-run.zip');admission.pack_review(self.old_review,self.inputs/'inputs/predecessor-review.zip')
        manifest=copy.deepcopy(self.manifest);manifest['run_id']='child-run';job=manifest['jobs'][0];job['decision_input']={'status':'present','pins':[b.pin(self.inputs,'inputs/predecessor-review.zip',version='accepted-review-snapshot/1')]}
        keys=('job_id','revision','attempt_id','artifact_path','artifact_sha256','review_sha256','head_sha256','input_fingerprint')
        manifest['parent_run']=dict(schema_version='accepted-parent/1',archive_pin=b.pin(self.inputs,'inputs/parent-run.zip'),head=state['head'],selected={k:selected[k] for k in keys})
        b.write(self.inputs/'child-manifest.json',manifest);child=self.root/'child'
        b.batch.init_jobs(self.inputs/'child-manifest.json',child,runtime={'reader_options':copy.deepcopy(self.c['runtime']['options']['value'])})
        claim=b.batch.claim_job(child,'one',b.batch.summarize_run(child)['head']);worker=child/claim['worker_directory'];shutil.copytree(self.old_product.parent,worker/'output/reused')
        result=host.finalize_return(child,'one',worker/'output/reused/reviewed.json');b.batch.record_attempt(child,result,child/claim['result_directory'],expected_head=b.batch.summarize_run(child)['head'])
        self.assertEqual(b.batch._validated_state(child)['jobs']['one']['attempts'][0]['admission_basis'],'pinned_accepted_dependency')

    def test_transport_reads_actual_bytes_with_positive_bounded_requests(self):
        self.available();reader=getattr(admission,'read_body',None);self.assertTrue(callable(reader),'new transport must have bounded actual IO')
        class Growing(io.BytesIO):
            def read(inner,size=-1):
                self.assertGreater(size,0,'unbounded filesystem read');return super(Growing,inner).read(size)
        path=self.root/'small.zip';path.write_bytes(b'a')
        with patch.object(Path,'open',return_value=Growing(b'abcdef')):
            self.assertRaises(admission.AdmissionNeedsInput,reader,path,2,budget=admission.Budget())

    def test_main_accepted_partial_review_reuse_preserves_physical_gap(self):
        original=self.accepted(version=2,partial=True);self.assertEqual(original['job_status'],'partial');self.assertEqual(original['source_coverage'][0]['read_status'],'unread')
        self.revision();copied=self.worker/'output/reused';shutil.copytree(self.old_product.parent,copied)
        result=host.finalize_return(self.run,'one',copied/'reviewed.json',job_status='partial',failures=['Unselected material remains a physical gap']);self.assertEqual(result['job_status'],'partial');self.assertEqual(result['source_coverage'],original['source_coverage']);self.record(self.c,result)
        self.assertEqual(b.batch._validated_state(self.run)['jobs']['one']['attempts'][-1]['admission_basis'],'pinned_accepted_dependency')

    def test_revision_uses_one_cumulative_transport_budget(self):
        self.accepted();admission.pack_review(self.old_review,self.inputs/'inputs/predecessor-review.zip')
        job=b.batch.load(self.run/'jobs/one/revisions/1/job.json');job.update(revision=2,decision_input={'status':'present','pins':[b.pin(self.inputs,'inputs/predecessor-review.zip',version='accepted-review-snapshot/1')]})
        created=[];constructor=admission.Budget
        def measured(*args,**kwargs):
            budget=constructor(*args,**kwargs);created.append(budget);return budget
        head=b.batch.summarize_run(self.run)['head']
        with patch.object(admission,'Budget',side_effect=measured):b.batch.revise_job(self.run,'one',job,head,input_root=self.inputs,reason='One cumulative admission budget')
        self.assertEqual(len(created),1,'validation, restores and stage copies share one operation budget')

    def test_alternate_unaccepted_ledger_cannot_borrow_accepted_raw_authority(self):
        _,spec=self.corrected();original=b.batch._pins(self.old_review.parent)
        alternate=reviews.init_review(self.cp,self.link,self.root/'alternate-ledger')
        for did,mapping in [('alternate-old-field',False),('alternate-old-map',True)]:
            ledger=b.batch.load(alternate);event=dict(decision_id=did,parent_head_sha256=ledger['head_sha256'],subject={'candidate_id':'A','field':None if mapping else 'mean','mapping_id':'M' if mapping else None},action='accept',actor={'actor_id':'synthetic-ai','kind':'ai'},confirmation={'kind':'agent_source_check','reference':'Never accepted by main'},reason='Adversarial alternate ledger',evidence_ids=['E0'],supersedes_decision_id=None)
            alternate=reviews.record_decision(alternate,event,self.root/did)
        parent=reviews.validate_review(alternate);old=parent['events'][0];spec=copy.deepcopy(spec)
        spec['predecessor'].update(sha256=b.batch.digest(alternate),head_sha256=parent['data']['head_sha256'],input_fingerprint=parent['data']['input_fingerprint']);spec['old_claim'].update(decision_id=old['decision_id'],event_sha256=parent['data']['events'][0]['sha256'])
        review=reviews.init_correction_review(self.root/'new-candidate/candidates.json',self.link,alternate,spec,self.root/'alternate-correction')
        review=self.decision(review,'propose_correction','alternate-proposal',spec=spec);review=self.decision(review,'accept','alternate-field',spec=spec);review=self.decision(review,'accept','alternate-map',mapping=True,spec=spec)
        path=reviewed.materialize_reviewed(review,self.worker/'output/alternate');state=b.batch._validated_state(self.run);head=copy.deepcopy(state['head'])
        self.assertRaises(ValueError,host.finalize_return,self.run,'one',path)
        self.assertEqual(head,b.batch.load(self.run/'head.json'))
        artifact=b.pin(self.worker,path.relative_to(self.worker).as_posix(),artifact_type='reviewed_dataset')
        with patch.object(b.batch.subprocess,'run',side_effect=AssertionError('unaccepted ancestry must reject before child parsers')):
            self.assertRaises(ValueError,b.batch._file_replay,self.worker,artifact,state['jobs']['one']['job'],self.run,self.c,admission_context=state['job_admissions'][('one',2)])
        self.assertEqual(original,b.batch._pins(self.old_review.parent));self.assertEqual(len(b.batch._validated_state(self.run)['accepted_dependencies']),1)

    def test_article_leaf_change_requires_frozen_source_version_relation(self):
        self.accepted();parent=reviews.validate_review(self.old_review);old=parent['events'][0]
        other=fixtures.LocalCandidateTests();other.setUp();self.addCleanup(other.doCleanups);other.prepare(fixtures.TEXT.replace('mean 10','mean 12'),mean_token='12')
        spec=dict(predecessor=dict(path='predecessor/review.json',sha256=b.batch.digest(self.old_review),head_sha256=parent['data']['head_sha256'],input_fingerprint=parent['data']['input_fingerprint']),old_claim=dict(decision_id=old['decision_id'],event_sha256=parent['data']['events'][0]['sha256'],subject=old['subject'],mapping_id='M'),new_claim=dict(subject={'candidate_id':'A','field':'mean','mapping_id':None},mapping_id='M'))
        self.assertRaisesRegex(ValueError,'source.version relation',reviews.init_correction_review,other.cp,other.link,self.old_review,spec,other.root/'unlinked-version')

    def test_exact_dependency_cannot_be_admitted_at_its_result_generation(self):
        self.accepted();state=b.batch._validated_state(self.run);entry=state['accepted_dependencies'][0];admission.pack_review(self.old_review,self.inputs/'inputs/predecessor-review.zip')
        job=b.batch.load(self.run/'jobs/one/revisions/1/job.json');job['decision_input']={'status':'present','pins':[b.pin(self.inputs,'inputs/predecessor-review.zip',version='accepted-review-snapshot/1')]}
        with patch.object(raw,'parse_file',side_effect=AssertionError('cutoff rejection parsed source')):
            self.assertRaisesRegex(ValueError,'forward/self',admission.resolve_dependencies,job,self.inputs,[entry],generation=entry['selector']['result_generation'])

    def test_changed_article_correction_requires_linked_parent_and_frozen_relation(self):
        self.accepted();state=b.batch._validated_state(self.run);selected=state['accepted_dependencies'][0]['selector'];old=reviews.validate_review(self.old_review)
        other=fixtures.LocalCandidateTests();other.setUp();self.addCleanup(other.doCleanups);text=fixtures.TEXT.replace('mean 10','mean 12')
        protocol=b.batch.load(other.inputs/'protocol.json');protocol['target']['local_source_version_relation']={'previous_article_sha256':b.batch.load(self.cp)['article_sha256'],'article_sha256':hashlib.sha256(text.encode()).hexdigest()};b.write(other.inputs/'protocol.json',protocol)
        other.prepare(text,mean_token='12');admission.pack_run(self.run,other.inputs/'inputs/parent-run.zip');admission.pack_review(self.old_review,other.inputs/'inputs/predecessor-review.zip')
        manifest=copy.deepcopy(other.manifest);manifest['run_id']='linked-source-version';manifest['jobs'][0]['decision_input']={'status':'present','pins':[b.pin(other.inputs,'inputs/predecessor-review.zip',version='accepted-review-snapshot/1')]}
        keys=('job_id','revision','attempt_id','artifact_path','artifact_sha256','review_sha256','head_sha256','input_fingerprint')
        manifest['parent_run']=dict(schema_version='accepted-parent/1',archive_pin=b.pin(other.inputs,'inputs/parent-run.zip'),head=state['head'],selected={k:selected[k] for k in keys});b.write(other.inputs/'linked.json',manifest)
        run=other.root/'linked';b.batch.init_jobs(other.inputs/'linked.json',run,runtime={'reader_options':other.c['runtime']['options']['value']});claim=b.batch.claim_job(run,'one',b.batch.summarize_run(run)['head']);worker=run/claim['worker_directory']
        rp=raw.read_files(worker/'payload.json',other.root/'linked-raw');cp=local.init_candidates(rp,other.root/'linked-candidate');data=b.batch.load(cp);doc=next(iter(local.validate_candidates(cp)['documents'].values()));other.fill(data,doc,text,mean_token='12');b.write(cp,data)
        ev=old['events'][0];spec=dict(predecessor=dict(path='predecessor/review.json',sha256=b.batch.digest(self.old_review),head_sha256=old['data']['head_sha256'],input_fingerprint=old['data']['input_fingerprint']),old_claim=dict(decision_id=ev['decision_id'],event_sha256=old['data']['events'][0]['sha256'],subject=ev['subject'],mapping_id='M'),new_claim=dict(subject={'candidate_id':'A','field':'mean','mapping_id':None},mapping_id='M'))
        review=reviews.init_correction_review(cp,other.link,self.old_review,spec,other.root/'linked-review')
        for action,name,mapping in [('propose_correction','linked-proposal',False),('accept','linked-field',False),('accept','linked-mapping',True)]:review=self.decision(review,action,name,mapping=mapping,spec=spec,evidence_id='E0')
        path=reviewed.materialize_reviewed(review,worker/'output/corrected');result=host.finalize_return(run,'one',path);b.batch.record_attempt(run,result,run/claim['result_directory'],expected_head=b.batch.summarize_run(run)['head'])
        self.assertTrue(b.batch.validate_run(run)['validated']);self.assertEqual(next(r for r in reviewed.validate_reviewed(path)['fields'] if r['field']=='mean')['applied_value'],12)

    def test_v2_repack_and_member_rename_is_noop_correction(self):
        self.accepted(version=2);parent=reviews.validate_review(self.old_review);old=parent['events'][0]
        other=source_fixtures.LocalSourcesTests();other.setUp();self.addCleanup(other.doCleanups)
        text=fixtures.TEXT+'Control final response; unit mg/kg; mean 12; SD 2\n';other.prepare_v2(entries=[('renamed-article.txt',text.encode())]);doc=next(iter(local.validate_candidates(other.cp)['documents'].values()));other.fill(other.data,doc);other.save(other.data)
        self.assertNotEqual(b.batch.load(self.cp)['readings']['sha256'],other.data['readings']['sha256']);self.assertEqual(b.batch.load(self.cp)['article_sha256'],other.data['article_sha256'])
        spec=dict(predecessor=dict(path='predecessor/review.json',sha256=b.batch.digest(self.old_review),head_sha256=parent['data']['head_sha256'],input_fingerprint=parent['data']['input_fingerprint']),old_claim=dict(decision_id=old['decision_id'],event_sha256=parent['data']['events'][0]['sha256'],subject=old['subject'],mapping_id='M'),new_claim=dict(subject={'candidate_id':'A','field':'mean','mapping_id':None},mapping_id='M'))
        self.assertRaisesRegex(ValueError,'changed value/token/evidence/source',reviews.init_correction_review,other.cp,other.link,self.old_review,spec,other.root/'no-op')

    def test_source_version_relation_shape_is_frozen_before_claim(self):
        for relation in (False,{'previous_article_sha256':'0'*64},{'previous_article_sha256':'0'*64,'article_sha256':True},{'previous_article_sha256':'0'*64,'article_sha256':'1'*64,'extra':'invalid'}):
            case=fixtures.LocalCandidateTests();case.setUp();self.addCleanup(case.doCleanups);protocol=b.batch.load(case.inputs/'protocol.json');protocol['target']['local_source_version_relation']=relation;b.write(case.inputs/'protocol.json',protocol)
            with self.subTest(relation=relation):
                self.assertRaises(ValueError,case.prepare);self.assertFalse(case.run.exists())


for _name in tuple(vars(fixtures.LocalCandidateTests)):
    if _name.startswith('test_') and _name not in vars(ReadmissionTests):setattr(ReadmissionTests,_name,None)
