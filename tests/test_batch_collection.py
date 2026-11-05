"""B3 synthetic collection checks, never scientific reference labels."""
import base64
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
import test_batch_jobs as fixtures

batch, write, pin = fixtures.batch, fixtures.write, fixtures.pin
try:
    import batch_collection as collection
except ImportError:
    collection = None


class CollectionTests(unittest.TestCase):
    setUp = fixtures.BatchJobsTests.setUp
    init = fixtures.BatchJobsTests.init
    claim = fixtures.BatchJobsTests.claim
    result = fixtures.BatchJobsTests.result
    record = fixtures.BatchJobsTests.record

    def collect(self):
        self.assertIsNotNone(collection, 'B3 collection implementation missing')
        return collection.collect_jobs(self.run,self.root/'collection')

    def read(self, name):
        return batch.load(self.root/'collection'/name)

    def test_queued_slots_and_full_portable_package_not_fake_results(self):
        self.init();self.collect()
        index=self.read('index.json')
        self.assertEqual(index['current_slots'][0]['status'],'queued')
        self.assertIsNone(index['current_slots'][0]['attempt_id'])
        self.assertEqual(index['attempts'],[])
        self.assertFalse(index['analysis_ready'])
        self.assertEqual(len(index['revisions']),1)
        self.assertTrue(collection.validate_collection(self.root/'collection')['validated'])

    def test_retry_and_new_revision_never_fall_back_to_old_success(self):
        self.init();c=self.claim();self.record(c,self.result(c))
        batch.retry_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='synthetic retry')
        self.collect();idx=self.read('index.json')
        self.assertEqual(idx['attempts'][0]['status'],'succeeded')
        self.assertEqual(idx['current_slots'][0]['status'],'queued')
        self.assertIsNone(idx['current_slots'][0]['attempt_id'])
        shutil.rmtree(self.root/'collection')
        replacement=copy.deepcopy(self.manifest['jobs'][0]);replacement['revision']=2
        batch.revise_job(self.run,'one',replacement,batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='synthetic revision')
        self.collect();idx=self.read('index.json')
        self.assertEqual(len(idx['revisions']),2)
        self.assertEqual(idx['current_slots'][0]['revision'],2)
        self.assertIsNone(idx['current_slots'][0]['attempt_id'])

    def test_active_or_locked_producer_cannot_publish(self):
        self.init();c=self.claim()
        self.assertIsNotNone(collection,'B3 collection implementation missing')
        with self.assertRaises(ValueError):self.collect()
        self.assertFalse((self.root/'collection').exists())
        batch.recover_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='synthetic interrupted')
        (self.run/'.writer.lock').write_text('other producer')
        with self.assertRaises(ValueError):self.collect()

    def test_failure_recovery_rejection_excluded_and_unread_survive(self):
        self.init();c=self.claim()
        bad=self.result(c);bad['claim_identity']['token']='wrong'
        with self.assertRaises(ValueError):self.record(c,bad)
        batch.recover_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='synthetic interruption')
        c=self.claim();r=self.result(c,'failed','synthetic exit');r.update(process_status='failed',artifacts=[])
        shutil.rmtree(self.run/c['worker_directory']/'output');self.record(c,r)
        self.collect();idx=self.read('index.json')
        self.assertEqual([a['status'] for a in idx['attempts']],['recovered','failed'])
        self.assertEqual(idx['attempts'][-1]['artifacts'],[])
        self.assertTrue(any(e['kind']=='rejected' for e in idx['events']))
        self.assertTrue(self.read('review-queue.json')['items'])

    def test_same_doi_versions_and_same_bytes_protocols_are_only_hints(self):
        original=self.manifest['jobs'][0];original['paper_doi']='10.synthetic/same'
        protocol=batch.load(self.inputs/'protocol.json');protocol['paper_doi']=original['paper_doi'];write(self.inputs/'protocol.json',protocol);original['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        for jid,body,protocol in [('two',b'another synthetic version','protocol2.json'),('three',None,'protocol3.json')]:
            j=copy.deepcopy(original);j['job_id']=jid;j['paper_id']='paper-'+jid
            write(self.inputs/protocol,dict(schema_version='worker-protocol/1',paper_id=j['paper_id'],paper_doi=j['paper_doi'],version='v1',target={'description':'synthetic other protocol'}))
            j['protocol_pin']=pin(self.inputs,protocol,version='v1')
            if body:
                (self.inputs/'inputs'/jid).write_bytes(body);j['source_pins']=[pin(self.inputs,'inputs/'+jid,source_role='article')]
            self.manifest['jobs'].append(j)
        self.init();self.collect();idx=self.read('index.json');h=self.read('duplicate-hints.json')
        self.assertEqual(len(idx['revisions']),3)
        self.assertTrue({'possible_version','distinct_protocol','source_byte_alias'} <= {x['kind'] for x in h['hints']})
        self.assertTrue(all(x['status']=='unresolved_hint' for x in h['hints']))
        self.assertEqual(self.read('relations.json')['resolved_cross_paper'],[])

    def test_derived_edit_and_repin_missing_extra_symlink_rejected(self):
        self.init();self.collect();root=self.root/'collection'
        path=root/'index.json';raw=path.read_bytes();data=batch.load(path);data['analysis_ready']=True;write(path,data)
        manifest=batch.load(root/'collection.json');manifest['files']=[pin(root,p['path']) if p['path']=='index.json' else p for p in manifest['files']];write(root/'collection.json',manifest)
        with self.assertRaises(ValueError):collection.validate_collection(root)
        path.write_bytes(raw)
        # Even a valid repin of modified derived output above must not authorize it.
        shutil.rmtree(root);self.collect()
        (root/'extra').write_text('extra')
        with self.assertRaises(ValueError):collection.validate_collection(root)
        (root/'extra').unlink();p=root/'relations.json';body=p.read_bytes();p.unlink()
        with self.assertRaises(ValueError):collection.validate_collection(root)
        p.symlink_to(root/'index.json')
        with self.assertRaises(ValueError):collection.validate_collection(root)
        p.unlink();p.write_bytes(body)
        self.assertTrue(collection.validate_collection(root)['validated'])

    def test_true_move_original_absent_offline_frozen_cli_and_no_replace(self):
        self.init();c=self.claim();self.record(c,self.result(c));self.collect()
        root=self.root/'collection'
        with self.assertRaises(ValueError):collection.collect_jobs(self.run,root)
        shutil.rmtree(self.inputs);shutil.rmtree(self.run)
        moved=self.root/'moved';shutil.move(root,moved)
        with patch('socket.socket',side_effect=AssertionError('offline')):
            self.assertTrue(collection.validate_collection(moved)['validated'])
        code="import socket,sys; socket.socket=lambda *a,**k:(_ for _ in ()).throw(AssertionError('offline'));sys.path.insert(0,sys.argv[1]);import batch_collection as c;c.validate_collection(sys.argv[2])"
        p=subprocess.run([sys.executable,'-B','-I','-c',code,str(moved/'toolchain'),str(moved)],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_notes_no_independent_studies_and_raw_not_expanded(self):
        import test_file_readings as f
        f.FileReadingsTests.prepare(self,{'source.txt':b'Synthetic 10\n'})
        raw=f.FileReadingsTests.raw(self)
        import file_readings as reading
        note=dict(note_id='O1',context=dict(paper_id='paper',study='AI study',group=None,timepoint=None,outcome=None,stratum=None),field='central',origin='raw_observation',value_status='source_lexical',lexical='10',evidence=dict(source_sha256=self.c['dependency_pins']['source_pins'][0]['sha256'],locator=dict(kind='txt_line',line=1),quote='Synthetic 10',quote_span=[0,12],token_span=[10,12]),role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),questions=['Shared control and study identity unresolved'],review=dict(reading.AI_REVIEW),analysis_ready=False)
        cov=[dict(source_sha256=note['evidence']['source_sha256'],searched_locators=[note['evidence']['locator']],target_scope='synthetic',gaps=['unknown group'],questions=['identity?'])]
        notes=reading.write_semantic_notes(raw,[note],cov,self.worker/'output/semantic-notes.json')
        import batch_hostworker as host
        self.record(self.c,host.finalize_return(self.run,'one',notes))
        before={p.relative_to(self.run).as_posix():p.read_bytes() for p in self.run.rglob('*') if p.is_file()}
        self.collect();idx=self.read('index.json')
        records=idx['records'];n=next(x for x in records if x['entity_type']=='note')
        self.assertEqual(n['record'],note);self.assertIsNone(n['study_id']);self.assertIsNone(n['group_id'])
        self.assertEqual(idx['studies'],[]);self.assertEqual(idx['observations'],[])
        self.assertEqual(n['original_id'],'O1')
        token=n['id'][3:];identity=json.loads(base64.urlsafe_b64decode(token+'='*(-len(token)%4)))
        self.assertIn('one',identity);self.assertIn('paper',identity);self.assertIn(1,identity)
        self.assertTrue(any('Shared control' in json.dumps(q) for q in self.read('review-queue.json')['items']))
        self.assertFalse(any(x['entity_type']=='raw_cell' for x in records))
        self.assertEqual(before,{p.relative_to(self.run).as_posix():p.read_bytes() for p in self.run.rglob('*') if p.is_file()})

    def legacy_fixture(self, version='1.0', reviewed=False):
        if reviewed:
            import test_reviewed_dataset as r
            f=r.ReviewedDatasetTests('test_only_accepted_fields_and_mapping_apply_preserving_base');f.setUp();self.addCleanup(f.doCleanups)
            f.accept(human=True);f.accept(mapping=True)
            return f.materialize(),f.root/'registry/supplements.json'
        if version=='1.1':
            import test_tabular_candidates as t
            f=t.TabularCandidateTests('test_csv_and_xlsx_author_summary_and_portable_replay');f.setUp();self.addCleanup(f.doCleanups)
            f.setup_source();f.save(f.fixture())
        else:
            import test_supplement_candidates as c
            f=c.CandidateTests('test_literal_docx_typed_roles_and_unreviewed_survive');f.setUp();self.addCleanup(f.doCleanups)
            f.save(f.fixture());f.linkage(f.fixture(),False)
        # Registry location is explicit from the generated fixture API.
        return f.path,f.root/'registry/supplements.json'

    def legacy_jobs(self, artifact, registry, kind, count=1):
        reg=batch.load(registry);original=self.manifest['jobs'][0]
        original.update(paper_doi='10.0000/synthetic',task_kind='extraction',requested_artifact_types=[kind],source_pins=[])
        for i,asset in enumerate(reg['assets']):
            name='inputs/legacy'+str(i)+Path(asset['path']).suffix
            shutil.copyfile(registry.parent/asset['path'],self.inputs/name)
            original['source_pins'].append(pin(self.inputs,name,source_role=asset['role']))
        self.manifest['jobs']=[]
        for i in range(count):
            j=copy.deepcopy(original);j.update(job_id='job'+str(i),paper_id='paper'+str(i))
            protocol='legacy-protocol'+str(i)+'.json'
            write(self.inputs/protocol,dict(schema_version='worker-protocol/1',paper_id=j['paper_id'],paper_doi=j['paper_doi'],version='v1',target={'description':'synthetic legacy indexing'}))
            j['protocol_pin']=pin(self.inputs,protocol,version='v1');self.manifest['jobs'].append(j)
        self.init()
        for j in self.manifest['jobs']:
            c=self.claim(j['job_id']);r=self.result(c);worker=self.run/c['worker_directory'];shutil.rmtree(worker/'output')
            shutil.copytree(artifact.parent,worker/'output/legacy')
            r['artifacts']=[pin(worker,name,artifact_type=kind if name=='output/legacy/'+artifact.name else 'supporting_file') for name in batch._files(worker) if name.startswith('output/')]
            r['source_coverage']=[dict(path=p['path'],read_status='read',target_data_presence='unknown') for p in c['dependency_pins']['source_pins']]
            self.record(c,r)

    def test_reviewed_two_papers_O1_keep_scoped_fields_shared_control_unknown(self):
        artifact,registry=self.legacy_fixture(reviewed=True)
        self.legacy_jobs(artifact,registry,'reviewed_dataset',2);self.collect();idx=self.read('index.json')
        observations=idx['observations'];self.assertEqual(len(observations),4) # base + provisional views, not four experiments
        self.assertEqual({x['original_id'] for x in observations},{'O1'})
        self.assertEqual(len({x['id'] for x in observations}),4)
        self.assertEqual({x.get('extraction_view') for x in observations},{'base.extraction.unreviewed.json','extraction.provisional.json'})
        self.assertTrue(all(x['independent_experiment_certified'] is False for x in observations))
        self.assertTrue(all(x['record']['review']['status']=='unreviewed' for x in observations))
        fields=[x for x in idx['records'] if x['entity_type']=='reviewed_field']
        self.assertTrue(any(x['record']['status']=='applied' for x in fields))
        self.assertTrue(all(not x['record']['human_confirmed'] for x in fields))
        self.assertTrue(any(x['entity_type']=='candidate_mapping' for x in idx['records']))
        self.assertTrue(any(x['entity_type']=='physical_document' for x in idx['records']))
        self.assertEqual(self.read('relations.json')['resolved_cross_paper'],[])
        self.assertTrue(self.read('relations.json')['unresolved'])
        self.assertTrue(collection.validate_collection(self.root/'collection')['validated'])

    def check_legacy_version(self, version):
        artifact,registry=self.legacy_fixture(version)
        self.legacy_jobs(artifact,registry,'candidates');self.collect();idx=self.read('index.json')
        c=next(x for x in idx['records'] if x['entity_type']=='candidate')
        self.assertEqual(c['record'],batch.load(artifact)['candidates'][0])
        self.assertEqual(idx['observations'],[])
        self.assertTrue(any(x['entity_type']=='physical_document' for x in idx['records']))
        if version=='1.0':self.assertTrue(self.read('relations.json')['unresolved'])

    def test_legacy_candidate_1_0_preserves_unresolved_mappings(self):
        self.check_legacy_version('1.0')

    def test_legacy_candidate_1_1_preserves_author_origin_count_tiers(self):
        self.check_legacy_version('1.1')

    def test_namespace_tuple_encoding_is_reversible_and_delimiter_collision_free(self):
        self.assertIsNotNone(collection,'B3 collection implementation missing')
        values=[('a/b','c',1),('a','b/c',1),('a','b/c','1'),('é','é',None)]
        tokens=[collection.namespace(*v) for v in values]
        self.assertEqual(len(tokens),len(set(tokens)))
        for value,token in zip(values,tokens):
            decoded=json.loads(base64.urlsafe_b64decode(token[3:]+'='*(-len(token[3:])%4)))
            self.assertEqual(decoded,list(value))

    def test_reviewed_graph_accepts_parent_source_but_rejects_escape_symlink_foreign(self):
        artifact,registry=self.legacy_fixture(reviewed=True)
        self.legacy_jobs(artifact,registry,'reviewed_dataset');state=batch._validated_state(self.run)
        item=state['jobs']['job0'];attempt=item['attempts'][0];claim=attempt['claim'];worker=self.run/claim['worker_directory']
        root=worker/'output/legacy';root_manifest=root/artifact.name;original=root_manifest.read_bytes()
        entry=next(a for a in attempt['result']['artifacts'] if a['artifact_type']=='reviewed_dataset')
        self.assertTrue(batch._typed_replay(worker,entry,item['job'],self.run))
        for name in ('../outside.json','/outside.json','C:\\outside.json','../../../../outside.json'):
            data=json.loads(original);data['files'][name]='0'*64;write(root_manifest,data)
            changed=pin(worker,entry['path'],artifact_type='reviewed_dataset')
            with self.assertRaises(ValueError):batch._typed_replay(worker,changed,item['job'],self.run)
        root_manifest.write_bytes(original)
        p=root/'review/target/sources';source=next(p.iterdir());body=source.read_bytes();source.unlink();source.symlink_to(self.inputs/'inputs/source.txt')
        with self.assertRaises(ValueError):batch._typed_replay(worker,entry,item['job'],self.run)
        source.unlink();source.write_bytes(body)
        wrong=copy.deepcopy(item['job']);next(p for p in wrong['source_pins'] if p['source_role']=='article')['sha256']='0'*64
        with self.assertRaises(ValueError):batch._typed_replay(worker,entry,wrong,self.run)

    def test_repinning_writer_lock_cannot_turn_collection_into_active_run(self):
        self.init();self.collect();root=self.root/'collection'
        (root/'run/.writer.lock').write_text('synthetic active controller')
        manifest=batch.load(root/'collection.json');manifest['files'].append(pin(root,'run/.writer.lock'));write(root/'collection.json',manifest)
        with self.assertRaises(ValueError):collection.validate_collection(root)

    def test_explicit_unknown_family_preserves_question_even_without_attempt(self):
        family=dict(family_id=None,status='family_unknown',family_review_status='pending',cross_split_no_leakage_certified=False)
        self.manifest['jobs'][0]['family_grouping']=family
        self.init();self.collect()
        questions=self.read('review-queue.json')['items']
        self.assertTrue(any(q['record'].get('family_grouping')==family and q['record'].get('question') for q in questions))

    def test_all_terminal_states_and_queued_unclaimed_keep_separate_slots(self):
        for status in ('partial','needs_input','excluded'):
            j=copy.deepcopy(self.manifest['jobs'][0]);j['job_id']=status;self.manifest['jobs'].append(j)
        self.init()
        for status in ('partial','needs_input','excluded'):
            c=self.claim(status);r=self.result(c,status,'synthetic '+status)
            if status=='excluded':r['exclusion_decision']=dict(reason='synthetic exclusion',protocol_sha256=c['dependency_pins']['protocol_pin']['sha256'],locator='target.description')
            self.record(c,r)
        self.collect();idx=self.read('index.json')
        self.assertEqual(idx['counts']['current_status'],dict(queued=1,partial=1,needs_input=1,excluded=1))
        self.assertEqual(len(idx['current_slots']),4);self.assertEqual(len(idx['attempts']),3)
        self.assertIsNone(next(x for x in idx['current_slots'] if x['job_id']=='one')['attempt_id'])
        for r in idx['revisions']:
            pkg=self.read(r['package_path']);self.assertTrue((self.root/'collection'/pkg['job_path']).is_file())
            for a in pkg['attempts']:
                self.assertTrue((self.root/'collection'/a['claim_path']).is_file())
                self.assertTrue((self.root/'collection'/a['result_path']).is_file())

    def test_physical_jats_channels_remain_in_source_without_duplicate_raw_expansion(self):
        import test_file_readings as f
        import batch_hostworker as host
        f.FileReadingsTests.prepare(self,{'source.xml':b'<article><p>Synthetic 10</p></article>'})
        raw=f.FileReadingsTests.raw(self);self.record(self.c,host.finalize_return(self.run,'one',raw))
        self.collect();doc=next(x for x in self.read('index.json')['records'] if x['entity_type']=='physical_document')
        self.assertNotIn('channels',doc['record']['raw_parse'])
        source=batch.load(self.root/'collection'/doc['lineage']['artifact_path'])
        self.assertTrue(source['documents'][0]['raw_parse']['channels'])
        self.assertEqual(self.read('index.json')['observations'],[])

    def test_new_pdf_notes_collection_pointer_and_true_move_replay(self):
        import test_file_readings as f
        import batch_hostworker as host
        # Explicitly reuse fixture methods without broadening the collection adapter.
        self.prepare=f.FileReadingsTests.prepare.__get__(self)
        f.FileReadingsTests.prepare_fake_pdf(self)
        raw=f.FileReadingsTests.raw(self)
        note=f.FileReadingsTests.pdf_note(self,raw);coverage=f.FileReadingsTests.coverage(self,raw)
        notes=f.readings.write_semantic_notes(raw,[note],coverage,self.worker/'output/semantic-notes.json')
        result=host.finalize_return(self.run,'one',notes);self.record(self.c,result);self.collect()
        index=self.read('index.json');doc=next(x for x in index['records'] if x['entity_type']=='physical_document')
        self.assertNotIn('pages',doc['record']['raw_parse']);self.assertEqual(doc['record']['raw_parse']['physical_page_count'],3)
        self.assertEqual(doc['record']['raw_parse']['status'],'partial');self.assertEqual(index['observations'],[])
        artifact=self.root/'collection'/doc['lineage']['artifact_path'];self.assertEqual(batch.load(artifact)['documents'][0]['raw_parse']['pages'][1]['physical_page'],2)
        before=batch._pins(self.root/'collection');moved=self.root/'moved';shutil.move(str(self.root/'collection'),moved);shutil.rmtree(self.run);shutil.rmtree(self.inputs)
        self.assertTrue(collection.validate_collection(moved)['validated']);self.assertEqual(before,batch._pins(moved))

if __name__=='__main__':unittest.main()
