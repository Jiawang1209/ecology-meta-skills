"""Synthetic local v2 source occurrences; no scientific accuracy assertion."""
import copy
import hashlib
import io
import shutil
import subprocess
import sys
import zipfile
from unittest.mock import patch

import test_batch_jobs as b
from test_local_candidates import LocalCandidateTests, TEXT
import local_candidates as local
import file_readings as raw
import local_zip_reader as zipreader
import supplement_candidates as shared
import review_decisions as reviews
import reviewed_dataset as reviewed
from test_extraction import dataset, reported, missing


def archive(entries):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        for name,body in entries:z.writestr(name,body)
    return stream.getvalue()


class LocalSourcesTests(LocalCandidateTests):
    # Reuse fixture helpers, not inherited v1 tests.
    def prepare_v2(self, *, entries=None, occurrences=None, direct=None, unselected=()):
        self.assertIn('local-file-readings/2',getattr(local,'VERSIONS',()),'explicit local v2 source adaptation is missing')
        entries=entries or [('article.txt',TEXT.encode()),('attachment.txt',TEXT.encode())]
        job=self.manifest['jobs'][0]
        if direct is None:
            body=archive([*entries,*unselected]);(self.inputs/'inputs/mixed.zip').write_bytes(body)
            pins=[b.pin(self.inputs,'inputs/mixed.zip',source_role='container')]
            requests=[];occs=[]
            for i,(name,body) in enumerate(entries):
                entry=raw.reader_plan([dict(path='inputs/leaf.'+name.rsplit('.',1)[-1],sha256=hashlib.sha256(body).hexdigest(),bytes=len(body))])[0]
                requests.append(dict(member_chain=[name],sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),**{k:entry[k] for k in ('format','format_reader','options','limits')}))
                occs.append(dict(root_source_path=pins[0]['path'],member_chain=[name],sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),source_role='article' if i==0 else 'attachment'))
            plan=raw.reader_plan(pins,archive_selections={pins[0]['path']:requests})
            article_body=entries[0][1]
        else:
            name,article_body=direct;(self.inputs/'inputs'/name).write_bytes(article_body)
            pins=[b.pin(self.inputs,'inputs/'+name,source_role='article')];plan=raw.reader_plan(pins)
            occs=[dict(root_source_path=pins[0]['path'],member_chain=[],sha256=pins[0]['sha256'],bytes=pins[0]['bytes'],source_role='article')]
        occs=sorted(occs,key=lambda o:(o['root_source_path'],o['member_chain']))
        if occurrences is not None:occurrences(occs)
        self.occurrences=occs;self.plan=plan
        target=dataset();article=self.root/'article.txt';article.write_bytes(article_body)
        occurrence=dict(root_source_pin=pins[0],member_chain=occs[0]['member_chain'],sha256=occs[0]['sha256'],bytes=occs[0]['bytes'],source_role='article')
        target['sources'][0].update(path=str(article),sha256=hashlib.sha256(article_body).hexdigest(),bytes=len(article_body),source_type='article',source_role='article',local_source_occurrence=occurrence)
        target['observations'][0]['fields'].update(outcome=reported('response'),group=reported('Control'),timepoint=reported('final'),unit=reported('mg/kg'),mean=missing(),sd=missing(),se=missing(),n=missing())
        self.target=target;self.target_path=self.root/'target.json';b.write(self.target_path,target)
        self.link=self.root/'linkage.json';b.write(self.link,dict(linkage_version='1.0',extraction=dict(path='target.json',sha256=b.batch.digest(self.target_path)),figures=[]))
        frozen=copy.deepcopy(target)
        for s in frozen['sources']:s.pop('path')
        protocol=b.batch.load(self.inputs/'protocol.json');protocol.update(target={'local_source_occurrences':occs},target_frozen_from_manifest=frozen,target_canonical_json_sha256=shared.target_content_sha256(target));b.write(self.inputs/'protocol.json',protocol)
        job.update(task_kind='extraction',requested_artifact_types=['reviewed_dataset'],source_pins=pins,protocol_pin=b.pin(self.inputs,'protocol.json',version='v2'),target_canonical_json_sha256=shared.target_content_sha256(target))
        self.init(runtime={'reader_options':{'file_readings':{'one':plan}}});self.c=self.claim();self.worker=self.run/self.c['worker_directory']
        self.raw=raw.read_files(self.worker/'payload.json',self.root/'sealed-raw')
        self.cp=local.init_candidates(self.raw,self.root/'draft',candidate_version='local-file-readings/2')
        self.data=b.batch.load(self.cp)
        return self.cp

    def test_v2_mixed_roles_leaf_bytes_and_one_inventory(self):
        self.prepare_v2()
        with patch.object(zipreader,'inspect_archive',wraps=zipreader.inspect_archive) as inventory:
            report=local.validate_candidates(self.cp)
        self.assertEqual(inventory.call_count,1)
        self.assertTrue(report['readings_report']['raw_parse_verified'])
        self.assertEqual(len(report['documents']),2)
        docs=list(report['documents'].values());self.assertNotEqual(docs[0]['node_id'],docs[1]['node_id'])
        for d in docs:
            self.assertEqual(b.batch.digest(d['source_path']),d['document_sha256'])
            self.assertEqual(d['local_source_occurrence']['root_source_pin']['path'],'inputs/mixed.zip')
        self.assertEqual({d['source_role'] for d in docs},{'article','attachment'})
        shutil.rmtree(self.root/'sealed-raw');self.assertTrue(local.validate_candidates(self.cp)['validated'])

    def test_v2_wrong_occurrence_rejects_before_init_publish(self):
        for mutate in (lambda o:o[0].update(member_chain=['missing.txt']),lambda o:o[0].update(source_role='attachment'),lambda o:o[0].update(bytes=True)):
            with self.subTest(mutate=mutate):
                case=LocalSourcesTests();case.setUp();self.addCleanup(case.doCleanups)
                with self.assertRaises(ValueError):case.prepare_v2(occurrences=mutate)
                self.assertFalse(case.run.exists())

    def test_v2_leaf_closure_and_article_before_review(self):
        self.prepare_v2();report=local.validate_candidates(self.cp);doc=next(d for d in report['documents'].values() if d['source_role']=='article')
        self.fill(self.data,doc);self.save(self.data)
        review=reviews.init_review(self.cp,self.link,self.root/'review');review=self.accept(review);review=self.accept(review,mapping=True)
        path=reviewed.materialize_reviewed(review,self.worker/'output/reviewed')
        row=next(r for r in reviewed.validate_reviewed(path)['fields'] if r['field']=='mean')
        self.assertEqual(row['status'],'applied');self.assertEqual(row['local_source_occurrence'],doc['local_source_occurrence'])
        target=copy.deepcopy(self.target);target['sources'][0]['local_source_occurrence']['member_chain']=['attachment.txt'];b.write(self.target_path,target)
        link=b.batch.load(self.link);link['extraction']['sha256']=b.batch.digest(self.target_path);b.write(self.link,link)
        self.assertRaises(ValueError,shared.compare_candidates,self.cp,self.link)

    def test_v2_header_only_cannot_prove_replay_and_type_changes_fail(self):
        self.prepare_v2();header=raw.validate_file_readings(self.cp.parent/'readings/file-readings.json',replay=False)
        self.assertFalse(header['validated']);self.assertFalse(header['raw_parse_verified'])
        rp=self.cp.parent/'readings/file-readings.json';data=b.batch.load(rp)
        data['documents'][0]['raw_parse']['selected_documents'][0]['raw_parse']['lines'][0]['line']=True
        b.write(rp,data);self.data['readings']['sha256']=b.batch.digest(rp);self.save(self.data)
        self.assertRaises(ValueError,local.validate_candidates,self.cp)

    def test_v2_wrong_binding_precedes_any_parser(self):
        self.prepare_v2();binding=raw.validate_file_readings(self.raw,replay=False)['binding'];binding['attempt_id']='wrong'
        with patch.object(raw,'parse_file',side_effect=AssertionError('parser before binding check')),patch.object(zipreader,'read_zip',side_effect=AssertionError('ZIP before binding check')):
            self.assertRaises(ValueError,local.validate_candidates,self.cp,expected_binding=binding)

    def test_v2_b1_b3_and_member_bytes_are_closed(self):
        import batch_hostworker as host
        import batch_collection
        self.prepare_v2();report=local.validate_candidates(self.cp);doc=next(d for d in report['documents'].values() if d['source_role']=='article')
        self.fill(self.data,doc);self.save(self.data)
        review=reviews.init_review(self.cp,self.link,self.root/'review');review=self.accept(review);review=self.accept(review,mapping=True)
        path=reviewed.materialize_reviewed(review,self.worker/'output/reviewed')
        result=host.finalize_return(self.run,'one',path);self.record(self.c,result)
        collection=batch_collection.collect_jobs(self.run,self.root/'collection');self.assertTrue(batch_collection.validate_collection(collection)['validated'])
        member=next((self.cp.parent/'members').iterdir());member.write_bytes(b'forged')
        self.assertRaises(ValueError,local.validate_candidates,self.cp)

    def test_v2_public_review_operation_shares_proof_then_resets(self):
        self.prepare_v2();doc=next(d for d in local.validate_candidates(self.cp)['documents'].values() if d['source_role']=='article');self.fill(self.data,doc);self.save(self.data)
        review=reviews.init_review(self.cp,self.link,self.root/'review');review=self.accept(review);review=self.accept(review,mapping=True);path=reviewed.materialize_reviewed(review,self.root/'materialized')
        with patch.object(zipreader,'inspect_archive',wraps=zipreader.inspect_archive) as inventory:
            reviewed.validate_reviewed(path);self.assertEqual(inventory.call_count,1,'one public validation must share verified physical proof')
            reviewed.validate_reviewed(path);self.assertEqual(inventory.call_count,2,'a new operation must replay independently')

    def test_v2_public_candidate_cli_is_json_safe_normal_and_no_site(self):
        self.prepare_v2()
        for flags in ([],['-S']):
            result=subprocess.run([sys.executable,'-B',*flags,str(shared.__file__),'validate',str(self.cp)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            report=b.json.loads(result.stdout);self.assertTrue(report['validated']);self.assertNotIn('_selected_payloads',report['readings_report'])

    def test_v2_source_and_raw_are_rechecked_after_parse(self):
        for kind in ('source','raw'):
            case=LocalSourcesTests();case.setUp();self.addCleanup(case.doCleanups);case.prepare_v2(direct=('body.txt',TEXT.encode()))
            original=raw.parse_file;rp=case.cp.parent/'readings/file-readings.json'
            def change(path,entry,**kwargs):
                result=original(path,entry,**kwargs)
                if kind=='source':path.write_bytes(b'changed after verified physical parse')
                else:
                    with rp.open('ab') as stream:stream.write(b'\n')
                return result
            with self.subTest(kind=kind),patch.object(raw,'parse_file',side_effect=change):self.assertRaises(ValueError,local.validate_candidates,case.cp)

    def test_v2_operation_error_resets_proof(self):
        self.prepare_v2();member=next((self.cp.parent/'members').iterdir());old=member.read_bytes();member.write_bytes(b'changed')
        with patch.object(zipreader,'inspect_archive',wraps=zipreader.inspect_archive) as inventory:
            self.assertRaises(ValueError,local.validate_candidates,self.cp);self.assertEqual(inventory.call_count,1)
            member.write_bytes(old);self.assertTrue(local.validate_candidates(self.cp)['validated']);self.assertEqual(inventory.call_count,2)


# unittest normally inherits tests; keep the imported v1 fixture methods as helpers.
for _name in tuple(vars(LocalCandidateTests)):
    if _name.startswith('test_') and _name not in vars(LocalSourcesTests):setattr(LocalSourcesTests,_name,None)
del LocalCandidateTests
