"""Legacy parent bookkeeping is inert, never accepted dependency authority."""
import copy
from unittest.mock import patch

import test_batch_jobs as fixtures
import local_admission_transport as admission

batch=fixtures.batch


def provenance():
    def pin(name):return dict(path='unavailable-old-parent/'+name,sha256='0'*64,bytes=17)
    return dict(code_commit='123abcd',controller_context_pin=pin('context.json'),external_dependency=False,
                first_draft_seal_pin=pin('draft.json'),head=dict(generation=8,event_sha256='1'*64),
                main_process_only=True,never_worker_input=True,original_manifest_pin=pin('manifest.json'),
                parent_answers_copied=False,portable_summary_pin=pin('summary.json'),provenance_only=True,
                required_for_worker_or_replay=False,run_id='legacy-parent')


class ParentProvenanceTests(fixtures.unittest.TestCase):
    setUp=fixtures.BatchJobsTests.setUp
    init=fixtures.BatchJobsTests.init
    claim=fixtures.BatchJobsTests.claim
    result=fixtures.BatchJobsTests.result
    record=fixtures.BatchJobsTests.record

    def test_legacy_parent_is_inert_in_init_claim_revision_and_clone(self):
        parent=provenance();self.manifest['parent_run']=copy.deepcopy(parent)
        with patch.object(admission,'restore',side_effect=AssertionError('inert parent archive followed')):
            self.init();state=batch._validated_state(self.run)
            self.assertEqual(state['parent_dependencies'],[]);self.assertEqual(batch.load(self.run/'manifest.json')['parent_run'],parent)
            self.assertEqual(batch.load(self.run/'preparation-manifest.json')['parent_run'],parent)
            claim=self.claim();worker=self.run/claim['worker_directory'];payload=batch.load(worker/'payload.json')
            self.assertNotIn('parent_run',payload);self.assertEqual(payload['input_allowlist'],self.manifest['jobs'][0]['source_pins'])
            self.record(claim,self.result(claim));job=copy.deepcopy(self.manifest['jobs'][0]);job['revision']=2
            batch.revise_job(self.run,'one',job,batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='Legacy provenance stays inert')
            self.assertEqual(batch.load(self.run/'manifest.json')['parent_run'],parent)
            clone=batch.init_jobs(self.manifest_path,self.root/'clone')
            self.assertEqual(batch.load(clone/'manifest.json')['parent_run'],parent)

    def test_inert_parent_entries_never_open_any_provenance_pin(self):
        parent=provenance();before=copy.deepcopy(parent)
        with patch.object(batch,'_verify',side_effect=AssertionError('informational pin followed')):
            self.assertEqual(admission.parent_entries(self.root,parent),[])
        self.assertEqual(parent,before)

    def test_unknown_malformed_and_hybrid_parent_cannot_downgrade(self):
        parent=provenance();variants=[]
        flags=('provenance_only','main_process_only','never_worker_input','external_dependency','required_for_worker_or_replay','parent_answers_copied')
        for flag in flags:
            for value in (None,'true',int(parent[flag]),not parent[flag]):
                changed=copy.deepcopy(parent);changed[flag]=value;variants.append(changed)
            changed=copy.deepcopy(parent);changed.pop(flag);variants.append(changed)
        for extra in ({'schema_version':'accepted-parent/1'},{'schema_version':'unknown-parent/1'},{'archive_pin':dict(path='inputs/forged.zip',sha256='2'*64,bytes=17)},{'selected':{'job_id':'one'}}):
            variants.append(dict(parent,**extra))
        changed=copy.deepcopy(parent);changed['head']['generation']=True;variants.append(changed)
        changed=copy.deepcopy(parent);changed['controller_context_pin']['bytes']=True;variants.append(changed)
        changed=copy.deepcopy(parent);changed['code_commit']='not-a-commit';variants.append(changed)
        variants.extend([{},dict(schema_version='accepted-parent/1'),{'archive_pin':{},'head':{},'selected':{}}])
        for changed in variants:
            self.manifest['parent_run']=changed
            with self.subTest(parent=changed):
                self.assertRaises(ValueError,self.init);self.assertFalse(self.run.exists())

    def test_provenance_plus_review_transport_grants_no_parent_authority(self):
        import test_local_readmission as local
        case=local.ReadmissionTests();case.setUp();self.addCleanup(case.doCleanups);case.accepted()
        admission.pack_review(case.old_review,case.inputs/'inputs/predecessor-review.zip')
        manifest=copy.deepcopy(case.manifest);manifest['parent_run']=provenance()
        manifest['jobs'][0]['decision_input']=dict(status='present',pins=[fixtures.pin(case.inputs,'inputs/predecessor-review.zip',version='accepted-review-snapshot/1')])
        fixtures.write(case.inputs/'child.json',manifest)
        with self.assertRaisesRegex(ValueError,'not an earlier main-accepted'):
            batch.init_jobs(case.inputs/'child.json',case.root/'child',runtime={'reader_options':case.c['runtime']['options']['value']})
        self.assertFalse((case.root/'child').exists())

    def test_explicit_authority_marker_requires_its_complete_strict_shape(self):
        parent=dict(schema_version='accepted-parent/1',archive_pin=dict(path='dependencies/parent-run.zip',sha256='2'*64,bytes=17),head=dict(generation=2,event_sha256='3'*64),selected=dict(job_id='one',revision=1,attempt_id='accepted-attempt',artifact_path='output/reviewed/reviewed.json',artifact_sha256='4'*64,review_sha256='5'*64,head_sha256='6'*64,input_fingerprint='7'*64))
        with patch.object(batch,'_verify',side_effect=AssertionError('classification followed an archive')):
            self.assertEqual(admission.parent_kind(parent),'accepted_parent')
            variants=[dict(parent,provenance_only=True),dict(parent,schema_version='unknown-parent/1')]
            for owner,key,value in [('head','generation',True),('selected','revision',True),('archive_pin','bytes',True),('selected','review_sha256',False),('selected','unknown','invalid')]:
                changed=copy.deepcopy(parent);changed[owner][key]=value;variants.append(changed)
            for changed in variants:
                with self.subTest(parent=changed):self.assertRaises(ValueError,admission.parent_kind,changed)
