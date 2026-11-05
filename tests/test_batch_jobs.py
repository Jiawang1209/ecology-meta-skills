"""B1 synthetic queue evidence; no scientific reference or real-paper extraction."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'skills/ecology-meta-extraction/scripts'))
try:
    import batch_jobs as batch
except ImportError:
    batch = None


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def pin(root, path, **extra):
    data=(root/path).read_bytes()
    return dict(path=path, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), **extra)


class BatchJobsTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(batch, 'B1 queue implementation missing')
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve(); self.inputs=self.root/'original'; self.inputs.mkdir()
        write(self.inputs/'protocol.json', dict(schema_version='worker-protocol/1', paper_id='paper', version='v1', target={'description':'synthetic metadata only'}))
        write(self.inputs/'split.json', dict(schema_version='split/1', synthetic=True))
        write(self.inputs/'numeric.json', dict(schema_version='numeric/1', synthetic=True, scientific_approval='pending_H'))
        (self.inputs/'inputs').mkdir(); (self.inputs/'inputs/source.txt').write_text('Synthetic source. Not scientific data.\n')
        job=dict(schema_version='batch-job/1', job_id='one', revision=1, paper_id='paper', paper_doi=None, split='dev', protocol_pin=pin(self.inputs,'protocol.json',version='v1'), source_pins=[pin(self.inputs,'inputs/source.txt',source_role='article',source_version='v1')], candidate_input=dict(status='absent',pins=[]), decision_input=dict(status='absent',pins=[]), task_scope='synthetic metadata inventory', task_kind='metadata_inventory', materials=[], publication_completeness='unknown', scientific_status='pending_human', analysis_ready=False)
        self.manifest=dict(schema_version='batch-manifest/1',run_id='synthetic-run',synthetic=True,frozen_at='2026-11-04T00:00:00+00:00',split_pin=pin(self.inputs,'split.json'),numeric_rules_pin=pin(self.inputs,'numeric.json'),jobs=[job],scientific_gates={'status':'pending_H'})
        self.manifest_path=self.inputs/'manifest.json'; write(self.manifest_path,self.manifest)
        self.run=self.root/'run'

    def init(self, **kw):
        write(self.manifest_path,self.manifest)
        return batch.init_jobs(self.manifest_path,self.run,**kw)

    def claim(self, job_id='one', **kw):
        return batch.claim_job(self.run,job_id,batch.summarize_run(self.run)['head'],owner='synthetic-controller',**kw)

    def result(self, claim, status='succeeded', reason=None):
        worker=self.run/claim['worker_directory']; output=worker/'output'; output.mkdir(exist_ok=True)
        data=dict(schema_version='batch-coverage/1',basis='metadata_only',source_pins=claim['dependency_pins']['source_pins'],source_coverage=[dict(path=p['path'],read_status='unread',target_data_presence='unknown') for p in claim['dependency_pins']['source_pins']],missing_materials=[],publication_completeness='unknown',scientific_status='pending_human',analysis_ready=False)
        write(output/'coverage.json',data)
        return dict(schema_version='batch-result/1',job_id=claim['job_id'],revision=claim['revision'],attempt_id=claim['attempt_id'],claim_identity=claim['claim_identity'],started_at=claim['claimed_at'],finished_at=batch.now(),runtime=claim['runtime'],dependency_pins=claim['dependency_pins'],dependency_fingerprint=claim['dependency_fingerprint'],process_status='succeeded',format_status='valid',job_status=status,artifacts=[pin(worker,'output/coverage.json',artifact_type='coverage')],source_coverage=data['source_coverage'],missing_materials=[],publication_completeness='unknown',failures=[] if reason is None else [reason],review_queue=[],scientific_status='pending_human',analysis_ready=False)

    def record(self, claim, result):
        return batch.record_attempt(self.run,result,self.run/claim['result_directory'],expected_head=batch.summarize_run(self.run)['head'])

    def prepare_pdf(self, *, mixed=False, initialize=True):
        import os
        import direct_pdf_reader as pdf
        import file_readings
        import test_direct_pdf_reader as fake
        directory=self.root/'pdf-bin';directory.mkdir();fake.DirectPdfReaderTests.tools(None,directory)
        env=patch.dict(os.environ,PATH=str(directory));env.start();self.addCleanup(env.stop)
        fake.controlled_versions(self,directory)
        source=self.inputs/'inputs/source.pdf';source.write_bytes(b'%PDF synthetic')
        job=self.manifest['jobs'][0];job['task_kind']='file_reading';job['source_pins']=[pin(self.inputs,'inputs/source.pdf')]
        if mixed:
            other=copy.deepcopy(job);other['job_id']='two';other['task_kind']='metadata_inventory';other['source_pins']=[pin(self.inputs,'inputs/source.txt')];self.manifest['jobs'].append(other)
        plan=file_readings.reader_plan(job['source_pins'])
        if initialize:self.init(runtime={'reader_options':{'file_readings':{'one':plan}}})
        return directory

    def test_new_pdf_binding_worker_projection_identity_claim_and_no_transition(self):
        import direct_pdf_reader as pdf
        directory=self.prepare_pdf(mixed=True);runtime=batch.load(self.run/'runtime.json')
        self.assertIn('direct_pdf_execution',runtime)
        c=self.claim('two');self.assertEqual(c['runtime']['direct_pdf_execution'],runtime['direct_pdf_execution'])
        self.record(c,self.result(c))
        before=batch._pins(self.run);head=batch.summarize_run(self.run)['head']
        path=directory/'pdfinfo';path.write_text(path.read_text()+'# changed\n')
        with self.assertRaises(pdf.PdfBindingError):self.claim('one')
        self.assertEqual(batch._pins(self.run),before);self.assertEqual(batch.summarize_run(self.run)['head'],head)

    def test_main_pdf_missing_binding_repin_cannot_downgrade_before_claim(self):
        import direct_pdf_reader as pdf
        self.prepare_pdf(mixed=True);runtime=batch.load(self.run/'runtime.json');runtime.pop('direct_pdf_execution');write(self.run/'runtime.json',runtime)
        event=batch.load(self.run/'history/00000000.json')
        event['pins']=[pin(self.run,p['path']) if p['path']=='runtime.json' else p for p in event['pins']];write(self.run/'history/00000000.json',event)
        head=batch.load(self.run/'head.json');head['event_sha256']=batch.digest(self.run/'history/00000000.json');write(self.run/'head.json',head)
        before=batch._pins(self.run)
        with patch.object(pdf,'_run',side_effect=AssertionError('missing binding must run no binary')),self.assertRaises(pdf.PdfBindingError) as err:self.claim('two')
        self.assertEqual(err.exception.code,'binding_schema');self.assertEqual(batch._pins(self.run),before)

    def test_pdf_capture_and_claim_critical_errors_do_not_publish_or_advance(self):
        import direct_pdf_reader as pdf
        import file_readings
        self.prepare_pdf(initialize=False)
        job=self.manifest['jobs'][0]
        options={'file_readings':{'one':file_readings.reader_plan(job['source_pins'])}}
        with patch.object(pdf,'capture_execution',side_effect=pdf.PdfCleanupError()),self.assertRaises(pdf.PdfCleanupError):self.init(runtime={'reader_options':options})
        self.assertFalse(self.run.exists())
        self.init(runtime={'reader_options':options});before=batch._pins(self.run)
        with patch.object(pdf,'verify_execution',side_effect=pdf.PdfCleanupError()),self.assertRaises(pdf.PdfCleanupError):self.claim()
        self.assertEqual(batch._pins(self.run),before)

    def test_init_claim_result_replay_and_unknown_model_cache_boundary(self):
        self.init(); summary=batch.summarize_run(self.run)
        self.assertEqual(summary['jobs'][0]['status'],'queued')
        claim=self.claim(); result=self.result(claim); self.record(claim,result)
        report=batch.validate_run(self.run)
        self.assertTrue(report['validated']); self.assertFalse(report['analysis_ready'])
        job=batch.summarize_run(self.run)['jobs'][0]
        self.assertTrue(job['frozen_artifact_replay']); self.assertFalse(job['cross_run_predictive_cache'])
        self.assertFalse((self.run/claim['worker_directory']/'manifest.json').exists())
        before=list(self.run.rglob('*')); batch.summarize_run(self.run); batch.validate_run(self.run)
        self.assertEqual(before,list(self.run.rglob('*')))

    def test_manifest_validation_duplicates_schema_paths_and_atomic_out(self):
        variants=[]
        for mutate in (lambda m:m['jobs'].append(copy.deepcopy(m['jobs'][0])),lambda m:m.update(schema_version='batch-manifest/99'),lambda m:m['jobs'][0].update(revision=True),lambda m:m['jobs'][0]['source_pins'][0].update(path='../source.txt'),lambda m:m['jobs'][0].update(analysis_ready=True),lambda m:m['jobs'][0].update(extra='unrecognized')):
            m=copy.deepcopy(self.manifest);mutate(m);variants.append(m)
        for m in variants:
            self.manifest=m
            with self.assertRaises(ValueError):self.init()
            self.assertFalse(self.run.exists())

    def test_existing_out_and_symlink_source_rejected(self):
        source=self.inputs/'inputs/source.txt'; raw=source.read_bytes(); source.unlink(); source.symlink_to(self.inputs/'protocol.json')
        with self.assertRaises(ValueError): self.init()
        source.unlink();source.write_bytes(raw); self.init()
        with self.assertRaises(ValueError):self.init()

    def test_fingerprint_changes_for_protocol_identity_reader_options_tools_and_absence(self):
        self.init(); original=batch.summarize_run(self.run)['jobs'][0]['dependency_fingerprint']
        for key,value in [('model_version','exact-synthetic-v1'),('reader_options',{'delimiter':';'}),('provider','synthetic-provider')]:
            other=self.root/('run-'+key)
            batch.init_jobs(self.manifest_path,other,runtime={key:value})
            self.assertNotEqual(original,batch.summarize_run(other)['jobs'][0]['dependency_fingerprint'])
        self.manifest['jobs'][0]['paper_id']='different-study'
        protocol=json.loads((self.inputs/'protocol.json').read_text());protocol['paper_id']='different-study';write(self.inputs/'protocol.json',protocol)
        self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1');write(self.manifest_path,self.manifest)
        batch.init_jobs(self.manifest_path,self.root/'different-study')
        self.assertNotEqual(original,batch.summarize_run(self.root/'different-study')['jobs'][0]['dependency_fingerprint'])

    def test_claim_cas_lock_duplicates_and_other_job_head_change(self):
        second=copy.deepcopy(self.manifest['jobs'][0]);second['job_id']='two';self.manifest['jobs'].append(second);self.init()
        stale=batch.summarize_run(self.run)['head']; claim=self.claim();other=self.claim('two')
        with self.assertRaises(ValueError): batch.claim_job(self.run,'one',stale)
        with self.assertRaises(ValueError): self.claim()
        (self.run/'.writer.lock').write_text('synthetic lock')
        with self.assertRaises(ValueError):self.record(claim,self.result(claim))
        (self.run/'.writer.lock').unlink(); self.record(claim,self.result(claim))
        self.assertEqual(batch.summarize_run(self.run)['jobs'][1]['status'],'running')
        self.assertIsNotNone(other)

    def test_reject_half_extra_claim_crossjob_and_opaque_artifact_then_accept_fixed(self):
        self.init();claim=self.claim();good=self.result(claim)
        for change in ('half','extra','claim','path','opaque','echo'):
            data=copy.deepcopy(good)
            if change=='half': (self.run/claim['worker_directory']/'output/coverage.json').write_text('{')
            elif change=='extra': (self.run/claim['worker_directory']/'output/extra.tmp').write_text('half')
            elif change=='claim':data['claim_identity']['token']='wrong'
            elif change=='path':data['artifacts'][0]['path']='../other/output.json'
            elif change=='opaque':data['artifacts'][0]['artifact_type']='arbitrary_science'
            else:data['dependency_pins']['source_pins'][0]['sha256']='0'*64
            with self.assertRaises(ValueError):self.record(claim,data)
            (self.run/claim['worker_directory']/'output/extra.tmp').unlink(missing_ok=True)
            good=self.result(claim)
        self.record(claim,good)
        with self.assertRaises(ValueError):self.record(claim,good)
        self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_failed_needs_input_excluded_retry_and_recovery(self):
        self.init();claim=self.claim();result=self.result(claim,'needs_input','synthetic required input missing');self.record(claim,result)
        with self.assertRaises(ValueError):self.claim()
        head=batch.summarize_run(self.run)['head'];batch.retry_job(self.run,'one',head,reason='synthetic retry authorization')
        claim2=self.claim();self.assertNotEqual(claim['attempt_id'],claim2['attempt_id'])
        summary=batch.resume_run(self.run);self.assertEqual(summary['active_attempts'],[claim2['attempt_id']])
        batch.recover_job(self.run,'one',summary['head'],reason='synthetic interruption')
        claim3=self.claim();failed=self.result(claim3,'failed','synthetic process exit 2');failed.update(process_status='failed',artifacts=[])
        shutil.rmtree(self.run/claim3['worker_directory']/'output');self.record(claim3,failed)
        self.assertEqual(batch.summarize_run(self.run)['jobs'][0]['status'],'failed')
        batch.retry_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='synthetic final attempt')
        claim4=self.claim();excluded=self.result(claim4,'excluded','synthetic protocol exclusion');excluded['exclusion_decision']={'reason':'synthetic protocol exclusion','protocol_sha256':claim4['dependency_pins']['protocol_pin']['sha256'],'locator':'target.description'};self.record(claim4,excluded)
        self.assertTrue(batch.validate_run(self.run)['validated'])
        self.assertEqual(len(batch.summarize_run(self.run)['jobs'][0]['attempts']),4)

    def test_move_offline_and_tamper_accepted_worker_input_history_runtime(self):
        self.init();claim=self.claim();self.record(claim,self.result(claim));shutil.rmtree(self.inputs)
        moved=self.root/'moved';shutil.move(self.run,moved);self.run=moved
        with patch('socket.socket',side_effect=AssertionError('network forbidden')):self.assertTrue(batch.validate_run(moved)['validated'])
        candidates=[moved/claim['worker_directory']/'inputs/source.txt',moved/claim['result_directory']/'artifacts/output/coverage.json',moved/'history/00000000.json']
        candidates.append(next((moved/'runtime').rglob('*.py')))
        for target in candidates:
            raw=target.read_bytes();target.write_bytes(raw+b'changed')
            with self.assertRaises(ValueError):batch.validate_run(moved)
            target.write_bytes(raw)
        self.assertTrue(batch.validate_run(moved)['validated'])

    def test_changed_dependency_requires_new_revision_preserves_old(self):
        self.init();claim=self.claim();self.record(claim,self.result(claim));old=(self.run/'jobs/one/revisions/1/job.json').read_bytes()
        replacement=copy.deepcopy(self.manifest['jobs'][0]);replacement['revision']=2;replacement['task_scope']='synthetic revised inventory'
        batch.revise_job(self.run,'one',replacement,batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='synthetic scope revision')
        new=self.claim();self.assertEqual(new['revision'],2);self.assertNotEqual(claim['dependency_fingerprint'],new['dependency_fingerprint'])
        self.assertEqual(old,(self.run/'jobs/one/revisions/1/job.json').read_bytes())
        self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_metadata_cannot_claim_scientific_extraction_success(self):
        self.manifest['jobs'][0]['task_kind']='extraction';self.init();claim=self.claim()
        with self.assertRaises(ValueError):self.record(claim,self.result(claim))
        self.record(claim,self.result(claim,'partial','synthetic extraction not implemented'))

    def test_publish_race_fails_without_overwriting_existing_directory(self):
        out=self.root/'race'
        with self.assertRaises(ValueError):
            with batch._new_output(out) as stage:
                write(stage/'new.json',{'new':True})
                out.mkdir();(out/'keep').write_text('keep')
        self.assertEqual((out/'keep').read_text(),'keep')
        self.assertFalse((out/'new.json').exists())

    def test_complete_worker_tree_cannot_gain_extra_files_after_acceptance(self):
        self.init();claim=self.claim();self.record(claim,self.result(claim))
        (self.run/claim['worker_directory']/'output/new.txt').write_text('extra')
        with self.assertRaises(ValueError):batch.validate_run(self.run)

    def test_failed_process_preserves_unvalidated_partial_bytes_as_diagnostics(self):
        self.init();claim=self.claim();failed=self.result(claim,'failed','synthetic crash')
        failed.update(process_status='failed',artifacts=[])
        (self.run/claim['worker_directory']/'output/coverage.json').write_text('{half')
        self.record(claim,failed)
        self.assertTrue(batch.validate_run(self.run)['validated'])
        self.assertEqual((self.run/claim['result_directory']/'diagnostics/output/coverage.json').read_text(),'{half')

    def test_key_changes_with_protocol_present_candidate_decision_and_tool_modules(self):
        self.init();original=batch.summarize_run(self.run)['jobs'][0]['dependency_fingerprint']
        for field in ('candidate_input','decision_input'):
            candidate=copy.deepcopy(self.manifest)
            (self.inputs/'inputs'/('frozen-'+field+'.json')).write_text('{}')
            candidate['jobs'][0][field]=dict(status='present',pins=[pin(self.inputs,'inputs/frozen-'+field+'.json')])
            path=self.inputs/(field+'.json');write(path,candidate)
            out=self.root/field;batch.init_jobs(path,out)
            self.assertNotEqual(original,batch.summarize_run(out)['jobs'][0]['dependency_fingerprint'])
        protocol=json.loads((self.inputs/'protocol.json').read_text());protocol['version']='v2';write(self.inputs/'protocol.json',protocol)
        changed=copy.deepcopy(self.manifest);changed['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v2');write(self.manifest_path,changed)
        batch.init_jobs(self.manifest_path,self.root/'new-protocol')
        self.assertNotEqual(original,batch.summarize_run(self.root/'new-protocol')['jobs'][0]['dependency_fingerprint'])
        fake=self.root/'trusted-skill';shutil.copytree(Path(batch.__file__).parent.parent,fake,ignore=shutil.ignore_patterns('__pycache__'))
        with patch.object(batch,'__file__',str(fake/'scripts/batch_jobs.py')):
            batch.init_jobs(self.manifest_path,self.root/'tool-a')
            first_key=batch.summarize_run(self.root/'tool-a')['jobs'][0]['dependency_fingerprint']
            (fake/'scripts/attachment_readers.py').write_text((fake/'scripts/attachment_readers.py').read_text()+'\n# synthetic module change\n')
            batch.init_jobs(self.manifest_path,self.root/'tool-b')
            self.assertNotEqual(first_key,batch.summarize_run(self.root/'tool-b')['jobs'][0]['dependency_fingerprint'])
            with self.assertRaisesRegex(ValueError,'Untrusted/incompatible frozen runtime profile'):batch.summarize_run(self.root/'tool-a')
            with self.assertRaises(ValueError):batch.claim_job(self.root/'tool-a','one',batch.summarize_run(self.root/'tool-a')['head'])

    def test_known_readings_replay_requires_own_source_lineage_and_rejects_forgery(self):
        import types
        import test_content_inventory as fixtures
        import test_attachment_readers as docx_fixtures
        import content_inventory
        import attachment_readers
        fixture=self.root/'typed-fixture';fixture.mkdir()
        registry_path=fixtures.ContentInventoryTests.registered(types.SimpleNamespace(root=fixture),docx_fixtures.docx(docx_fixtures.para('synthetic source quote')),'docx')
        registry=json.loads(registry_path.read_text())
        reading=attachment_readers.read_contents(content_inventory.inventory(registry_path,fixture/'inventory'),fixture/'readings')
        job=self.manifest['jobs'][0];job['paper_id']='logical-SYNTHETIC';job['paper_doi']='10.0000/synthetic';job['task_kind']='extraction';job['requested_artifact_types']=['readings']
        job['source_pins']=[]
        for i,asset in enumerate(registry['assets']):
            name='inputs/source'+str(i)+Path(asset['path']).suffix
            shutil.copyfile(registry_path.parent/asset['path'],self.inputs/name)
            job['source_pins'].append(pin(self.inputs,name,source_role=asset['role'],source_version='synthetic-v1'))
        protocol=json.loads((self.inputs/'protocol.json').read_text());protocol['paper_id']='logical-SYNTHETIC';protocol['paper_doi']=job['paper_doi'];write(self.inputs/'protocol.json',protocol)
        job['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        self.init();claim=self.claim();result=self.result(claim)
        worker=self.run/claim['worker_directory'];shutil.rmtree(worker/'output');shutil.copytree(reading.parent,worker/'output/reading')
        result['source_coverage']=[dict(path=p['path'],read_status='read',target_data_presence='unknown') for p in claim['dependency_pins']['source_pins']]
        result['artifacts']=[pin(worker,name,artifact_type='readings' if name=='output/reading/readings.json' else 'supporting_file') for name in batch._files(worker) if name.startswith('output/')]
        data=json.loads((worker/'output/reading/readings.json').read_text());data['documents'][0]['blocks'][0]['text']='forged';write(worker/'output/reading/readings.json',data)
        result['artifacts']=[pin(worker,p['path'],artifact_type=p['artifact_type']) for p in result['artifacts']]
        with self.assertRaises(ValueError):self.record(claim,result)
        shutil.copyfile(reading,worker/'output/reading/readings.json');result['artifacts']=[pin(worker,p['path'],artifact_type=p['artifact_type']) for p in result['artifacts']]
        entry=next(a for a in result['artifacts'] if a['artifact_type']=='readings')
        wrong=copy.deepcopy(job)
        next(p for p in wrong['source_pins'] if p['source_role']=='article')['sha256']='0'*64
        with self.assertRaises(ValueError):batch._typed_replay(worker,entry,wrong,self.run)
        no_doi=copy.deepcopy(job);no_doi['paper_doi']=None
        with self.assertRaises(ValueError):batch._typed_replay(worker,entry,no_doi,self.run)
        self.record(claim,result)
        shutil.rmtree(fixture);shutil.rmtree(self.inputs)
        moved=self.root/'moved-typed';shutil.move(self.run,moved)
        self.assertTrue(batch.validate_run(moved)['validated'])

    def test_per_claim_actual_host_identity_changes_key_without_stealing_other_claims(self):
        second=copy.deepcopy(self.manifest['jobs'][0]);second['job_id']='two';self.manifest['jobs'].append(second);self.init()
        claim=self.claim(runtime_identity=dict(execution_mode='host_subagent',agent_id='actual-synthetic-host-id',provider='unknown',model_version='unknown'))
        self.assertEqual(claim['runtime']['agent_id'],'actual-synthetic-host-id')
        other=self.claim('two',runtime_identity=dict(execution_mode='serial',agent_id=None))
        self.assertNotEqual(claim['dependency_fingerprint'],other['dependency_fingerprint'])
        self.record(claim,self.result(claim))
        self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_worker_runtime_contains_only_trusted_scripts_not_global_reference_context(self):
        self.init();claim=self.claim();worker=self.run/claim['worker_directory']
        self.assertTrue(any('/references/' in p['path'] for p in claim['runtime']['skill']['module_pins']))
        files=batch._files(worker/'runtime')
        self.assertTrue(files)
        self.assertTrue(all(name.startswith('skill/scripts/') and name.endswith('.py') for name in files),files)
        payload=json.loads((worker/'payload.json').read_text())
        self.assertEqual(payload['runtime']['worker_projection'],'trusted_scripts_only')
        self.assertTrue(all(p['path'].endswith('.py') for p in payload['runtime']['skill']['module_pins']))
        self.assertNotIn('tabular-validation',json.dumps(payload))
        self.assertNotIn('candidate-example',json.dumps(payload))
        self.assertNotIn('references/',json.dumps(payload))
        self.record(claim,self.result(claim))
        self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_protocol_doi_requires_exact_matching_presence_and_identity(self):
        for label,job_doi,protocol_doi in [('different','10.0000/one','10.0000/two'),('job_only','10.0000/one',None),('protocol_only',None,'10.0000/one')]:
            with self.subTest(label=label):
                self.run=self.root/('run-'+label)
                self.manifest['jobs'][0]['paper_doi']=job_doi
                protocol=json.loads((self.inputs/'protocol.json').read_text());protocol['paper_doi']=protocol_doi
                write(self.inputs/'protocol.json',protocol);self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
                with self.assertRaises(ValueError):self.init()
                self.assertFalse(self.run.exists())
        self.run=self.root/'matched-doi'
        self.manifest['jobs'][0]['paper_doi']='10.0000/one'
        protocol['paper_doi']='10.0000/one';write(self.inputs/'protocol.json',protocol);self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        self.init();self.claim();self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_declared_job_target_hash_must_bind_protocol_projected_target(self):
        target={'description':'same frozen synthetic target'}
        protocol=json.loads((self.inputs/'protocol.json').read_text());protocol.pop('target')
        protocol.update(target_frozen_from_manifest=target,target_canonical_json_sha256=batch.fingerprint(target))
        write(self.inputs/'protocol.json',protocol);self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        self.manifest['jobs'][0]['target_canonical_json_sha256']='0'*64
        with self.assertRaises(ValueError):self.init()
        self.assertFalse(self.run.exists())
        self.manifest['jobs'][0]['target_canonical_json_sha256']=batch.fingerprint(target)
        self.init();self.claim();self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_protocol_top_level_rejects_global_context_and_unknown_fields(self):
        for key in ('global_examples','reference','filled_records','unexpected_field'):
            self.run=self.root/('run-'+key)
            protocol=json.loads((self.inputs/'protocol.json').read_text());protocol[key]={'otherpaper':'synthetic-other','filled_records':[]}
            write(self.inputs/'protocol.json',protocol);self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
            with self.subTest(key=key),self.assertRaises(ValueError):self.init()
            self.assertFalse(self.run.exists())
            del protocol[key];write(self.inputs/'protocol.json',protocol)

    def test_protocol_split_binds_job(self):
        protocol=json.loads((self.inputs/'protocol.json').read_text());protocol['split']='heldout'
        write(self.inputs/'protocol.json',protocol);self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        with self.assertRaises(ValueError):self.init()
        self.assertFalse(self.run.exists())
        protocol['split']='dev';write(self.inputs/'protocol.json',protocol);self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        self.init();self.claim();self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_recognized_global_groups_bind_job_identity_and_split(self):
        for label,group in [('wrong_split',dict(paper_id='paper',paper_doi=None,split='heldout')),('wrong_doi',dict(paper_id='paper',paper_doi='10.0000/other',split='dev')),('missing_paper',dict(paper_id='other',paper_doi=None,split='dev'))]:
            self.run=self.root/label;write(self.inputs/'split.json',dict(groups=[group]));self.manifest['split_pin']=pin(self.inputs,'split.json')
            with self.subTest(label=label):
                with self.assertRaises(ValueError):self.init()
                self.assertFalse(self.run.exists())
        self.run=self.root/'matching-split';write(self.inputs/'split.json',dict(groups=[dict(paper_id='paper',paper_doi=None,split='dev')]))
        self.manifest['split_pin']=pin(self.inputs,'split.json');self.init();self.claim();self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_declared_protocol_materials_missing_family_completeness_and_numeric_rules_bind(self):
        self.manifest['jobs'][0]['family_grouping']={'family_review_status':'pending','cross_split_no_leakage_certified':False}
        original=json.loads((self.inputs/'protocol.json').read_text())
        variants={'materials':[{'material_id':'foreign'}],'missing_materials':[{'material_id':'foreign'}],'family_grouping':{'family_review_status':'complete','cross_split_no_leakage_certified':True},'publication_completeness':'complete','numeric_comparison_policy':{'author_direct':'rounded_float','unit_conversion':True}}
        for key,value in variants.items():
            self.run=self.root/('bad-'+key);protocol=dict(original,**{key:value});write(self.inputs/'protocol.json',protocol)
            self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
            with self.subTest(key=key):
                with self.assertRaises(ValueError):self.init()
                self.assertFalse(self.run.exists())
        protocol=dict(original,materials=[],missing_materials=[],family_grouping=self.manifest['jobs'][0]['family_grouping'],publication_completeness='unknown',numeric_comparison_policy=json.loads((self.inputs/'numeric.json').read_text()))
        write(self.inputs/'protocol.json',protocol);self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        self.run=self.root/'matching-declarations';self.init();self.claim();self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_malformed_typed_registry_is_structured_rejection_and_keeps_claim_running(self):
        self.init();claim=self.claim()
        for data in [dict(supplement_version='synthetic',paper={'paper_id':'paper'},assets=[{}]),dict(supplement_version='synthetic',paper=None,assets=[])]:
            with self.subTest(paper=data['paper']):
                result=self.result(claim,'partial','synthetic malformed typed graph')
                worker=self.run/claim['worker_directory'];write(worker/'output/coverage.json',data)
                result['artifacts']=[pin(worker,'output/coverage.json',artifact_type='readings')]
                head=batch.summarize_run(self.run)['head']
                with self.assertRaises(batch.BatchError) as rejected:self.record(claim,result)
                self.assertIn('reason',rejected.exception.detail)
                current=batch.summarize_run(self.run)
                self.assertEqual(current['head']['generation'],head['generation']+1)
                event=json.loads((self.run/('history/%08d.json'%current['head']['generation'])).read_text())
                self.assertEqual(event['kind'],'rejected');self.assertEqual(current['jobs'][0]['status'],'running')
                self.assertFalse((self.run/claim['result_directory']).exists())

    def test_no_site_cli_initializes_and_validates_without_optional_dependencies(self):
        write(self.manifest_path,self.manifest)
        cli=[sys.executable,'-B','-S',str(Path(batch.__file__))]
        process=subprocess.run(cli+['init',str(self.manifest_path),'--out',str(self.run)],capture_output=True,text=True)
        self.assertEqual(process.returncode,0,process.stderr)
        process=subprocess.run(cli+['validate',str(self.run)],capture_output=True,text=True)
        self.assertEqual(process.returncode,0,process.stderr)
        self.assertTrue(json.loads(process.stdout)['validated'])

    def test_collect_is_fresh_validated_portable_snapshot_and_cli_help(self):
        self.init();claim=self.claim();self.record(claim,self.result(claim))
        out=self.root/'collected';batch.collect_run(self.run,out)
        with self.assertRaises(ValueError):batch.collect_run(self.run,out)
        self.assertTrue(batch.validate_run(out/'run')['validated'])
        process=subprocess.run([sys.executable,str(Path(batch.__file__)),'--help'],capture_output=True,text=True)
        self.assertEqual(process.returncode,0);self.assertIn('resume',process.stdout)


if __name__=='__main__':unittest.main()
