"""Synthetic L2a direct-source assertions; no real or human scientific labels."""
import copy
import json
from pathlib import Path
import shutil
import sys
import subprocess
import unittest
from unittest.mock import patch

import test_batch_jobs as b
from test_extraction import dataset, reported, missing
from test_attachment_readers import docx, para
import file_readings as raw
import batch_hostworker as host
import supplement_candidates as shared
import review_decisions as reviews
import reviewed_dataset as reviewed

try:
    import local_candidates as local
except ImportError:
    local = None

TEXT = 'Control final response; unit mg/kg; mean 10; SD 2\nAnalysed n = 3 plots per group\n'


class LocalCandidateTests(unittest.TestCase):
    setUp_base = b.BatchJobsTests.setUp
    init = b.BatchJobsTests.init
    claim = b.BatchJobsTests.claim
    record = b.BatchJobsTests.record

    def setUp(self):
        self.assertIsNotNone(local, 'L2a explicit direct-local candidate module is missing')
        self.setUp_base()

    def prepare(self, text=TEXT, *, sources=None, roles=None, count=True, mean_token='10'):
        sources=sources or {'body.txt':text.encode()}
        roles=roles or {name:('article' if i==0 else 'attachment') for i,name in enumerate(sorted(sources))}
        for name,body in sources.items():(self.inputs/'inputs'/name).write_bytes(body)
        job=self.manifest['jobs'][0]
        job.update(task_kind='extraction',requested_artifact_types=['reviewed_dataset'],source_pins=[b.pin(self.inputs,'inputs/'+name,source_role=roles[name],source_version='synthetic-v1') for name in sorted(sources)])
        article=next(p for p in job['source_pins'] if p['source_role']=='article')
        target=dataset();target['sources'][0].update(path=str(self.inputs/article['path']),sha256=article['sha256'],source_type='article',source_role='article')
        target['observations'][0]['fields'].update(outcome=reported('response'),group=reported('Control'),timepoint=reported('final'),unit=reported('mg/kg'),mean=missing(),sd=missing(),se=missing(),n=missing())
        self.target=target;self.target_path=self.root/'target.json';b.write(self.target_path,target)
        self.link=self.root/'linkage.json';b.write(self.link,dict(linkage_version='1.0',extraction=dict(path='target.json',sha256=b.batch.digest(self.target_path)),figures=[]))
        frozen=copy.deepcopy(target)
        for s in frozen['sources']:s.pop('path')
        protocol=b.batch.load(self.inputs/'protocol.json');protocol.update(target_frozen_from_manifest=frozen,target_canonical_json_sha256=shared.target_content_sha256(target));b.write(self.inputs/'protocol.json',protocol)
        job.update(protocol_pin=b.pin(self.inputs,'protocol.json',version='v1'),target_canonical_json_sha256=shared.target_content_sha256(target))
        self.init(runtime={'reader_options':{'file_readings':{'one':raw.reader_plan(job['source_pins'])}}})
        self.c=self.claim();self.worker=self.run/self.c['worker_directory']
        self.raw=raw.read_files(self.worker/'payload.json',self.root/'sealed-raw')
        self.cp=local.init_candidates(self.raw,self.root/'draft')
        data=b.batch.load(self.cp);doc=local.source_document(self.cp,data['coverage'][0]['node_id'])
        self.source_doc=doc
        self.fill(data,doc,text,count=count,mean_token=mean_token)
        b.write(self.cp,data);self.data=data
        return self.cp

    def fill(self,data,doc,text=TEXT,*,count=True,mean_token='10'):
        identity={k:doc[k] for k in ('node_id','document_sha256','reading_id')}
        channels=[(r,t) for r,t in raw._channels(doc['raw_parse']) if t.strip()]
        evidence=[]
        for i,(ref,quote) in enumerate(channels):evidence.append(dict(evidence_id='E'+str(i),**identity,scope='local',ref=ref,quote=quote,quote_start=0))
        fields={k:dict(value=None,status='not_reported',reason='Synthetic unresolved',evidence=[]) for k in shared.CONTEXT_FIELDS+shared.NUMERIC_FIELDS}
        for k,v in [('outcome','response'),('group','Control'),('timepoint','final'),('unit','mg/kg')]:fields[k]=dict(value=v,status='reported',reason='Synthetic literal context',evidence=['E0'])
        def number(key,value,index):
            quote=evidence[index]['quote'];start=quote.index(value,quote.index('mean') if key=='mean' else quote.index('SD') if key=='sd' else 0)
            fields[key]=dict(value=value,status='reported',reason='Synthetic author literal',evidence=['E'+str(index)],role_evidence=['E'+str(index)],token=dict(text=value,fragments=[dict(evidence_id='E'+str(index),start=start,end=start+len(value))]))
        number('mean',mean_token,0);number('sd','2',0)
        if count:
            number('analysed_n','3',1);fields['analysed_n'].update(count_unit='plots',scope='per group');fields['n']=copy.deepcopy(fields['analysed_n'])
        data['candidates']=[dict(candidate_id='A',**identity,role='group_summary',summary_kind='mean',dispersion_kind='SD',value_origin='author_direct',raw_text=text,fields=fields,evidence=evidence,review=dict(status='unreviewed'))]
        data['coverage'][0].update(status='candidates_recorded',reason='Synthetic direct summary')
        data['mappings']=[dict(mapping_id='M',candidate_id='A',status='linked',observation_id='O1',expected_group_id='control',source_id='S1',reason='Synthetic explicit target',evidence=['E0'],review=dict(status='unreviewed'),target_content_sha256=shared.target_content_sha256(self.target),context=dict(study_id='E1',comparison_id='C1',timepoint_id='final',outcome='response',group='Control',timepoint='final',unit='mg/kg',fields={},study_fields={}),aliases={})]

    def save(self,data):b.write(self.cp,data);return self.cp

    def accept(self,review,field='mean',mapping=False):
        ledger=b.batch.load(review);i=len(ledger['events'])+1
        event=dict(decision_id='D'+str(i),parent_head_sha256=ledger['head_sha256'],subject=dict(candidate_id='A',field=None if mapping else field,mapping_id='M' if mapping else None),action='accept',actor=dict(actor_id='synthetic-ai',kind='ai'),confirmation=dict(kind='agent_source_check',reference='synthetic'),reason='Synthetic source-only decision',evidence_ids=['E0'],supersedes_decision_id=None)
        return reviews.record_decision(review,event,self.root/('decision-'+str(i)))

    def test_init_direct_and_exact_occurrence_closure(self):
        self.prepare();r=shared.validate_candidates(self.cp)
        self.assertTrue(r['validated']);self.assertEqual(r['local_library_mapping_validation'],'not_performed')
        self.assertEqual(self.data['candidate_version'],'local-file-readings/1');self.assertFalse(self.data['analysis_ready'])
        self.assertEqual(self.data['provenance'],{'kind':'user_supplied_local'})
        self.assertFalse(any('registry' in name for name,_,_ in local.snapshot_files(self.cp)))
        self.assertRaises(ValueError,local.init_candidates,self.raw,self.cp.parent)
        shutil.rmtree(self.root/'sealed-raw');self.assertTrue(local.validate_candidates(self.cp)['validated'])

    def test_literal_mutations_and_physical_type_aliases_reject(self):
        self.prepare();base=copy.deepcopy(self.data)
        mutations=[lambda d:d['candidates'][0]['evidence'][0]['ref'].update(line=True),lambda d:d['candidates'][0]['evidence'][0]['ref'].update(line=1.0),lambda d:d['candidates'][0]['evidence'][0]['ref'].update(line='1'),lambda d:d['candidates'][0]['evidence'][0]['ref'].update(extra=1),lambda d:d['candidates'][0]['evidence'][0].update(reading_id='wrong'),lambda d:d['candidates'][0]['fields']['mean'].update(value=True),lambda d:d['candidates'][0]['fields']['mean']['token']['fragments'].append(dict(evidence_id='E0',start=0,end=1))]
        for mutate in mutations:
            d=copy.deepcopy(base);mutate(d)
            with self.subTest(mutate=mutate):self.assertRaises(ValueError,local.validate_candidates,self.save(d))
        self.save(base);rp=self.cp.parent/'readings/file-readings.json';d=b.batch.load(rp);d['documents'][0]['raw_parse']['lines'][0]['text']='forged';b.write(rp,d);base['readings']['sha256']=b.batch.digest(rp)
        self.assertRaises(ValueError,local.validate_candidates,self.save(base))

    def test_count_anchored_clause_and_exact_alias_proof(self):
        self.prepare();base=copy.deepcopy(self.data)
        self.assertTrue(local.validate_candidates(self.cp)['validated'])
        for scope in ('per','plots per group','group'):
            d=copy.deepcopy(base)
            for k in ('n','analysed_n'):d['candidates'][0]['fields'][k]['scope']=scope
            with self.subTest(scope=scope):self.assertRaises(ValueError,local.validate_candidates,self.save(d))
        d=copy.deepcopy(base);d['candidates'][0]['fields']['n']['role_evidence']=['E0'];self.assertRaises(ValueError,local.validate_candidates,self.save(d))

    def test_design_bare_sample_negated_and_cropped_count_reject(self):
        for line in ('Design n 3 plots per group','n = 3 plots per group','Sample size = 3 plots per group','Not Analysed n = 3 plots per group','Design Analysed n = 3 plots per group','Analysed n = 3 plots','Analysed n = 3 plots per group 4'):
            with self.subTest(line=line):
                # Each fixture is an independent real B1/raw parse, not editable text.
                case=LocalCandidateTests();case.setUp();self.addCleanup(case.doCleanups)
                case.prepare(TEXT.splitlines()[0]+'\n'+line+'\n')
                self.assertRaises(ValueError,local.validate_candidates,case.cp)

    def test_mean_only_with_pending_count_validates(self):
        self.prepare(count=False);self.assertTrue(local.validate_candidates(self.cp)['validated'])

    def test_actual_binding_runtime_and_target_mutations_reject(self):
        self.prepare();rr=raw.validate_file_readings(self.raw);binding=rr['binding']
        for key,val in [('attempt_id','other'),('revision',2),('paper_id','other'),('target_canonical_json_sha256','0'*64),('dependency_fingerprint','0'*64)]:
            changed=copy.deepcopy(binding);changed[key]=val
            with self.subTest(key=key):self.assertRaises(ValueError,local.validate_candidates,self.cp,expected_binding=changed,expected_runtime=rr['runtime'])
        changed=copy.deepcopy(rr['runtime']);changed['worker_projection']='wrong';self.assertRaises(ValueError,local.validate_candidates,self.cp,expected_runtime=changed)
        target=copy.deepcopy(self.target);target['protocol']['question']='wrong target';b.write(self.target_path,target);link=b.batch.load(self.link);link['extraction']['sha256']=b.batch.digest(self.target_path);b.write(self.link,link)
        self.assertRaises(ValueError,shared.compare_candidates,self.cp,self.link)

    def test_review_export_article_identity_and_immutable_draft(self):
        self.prepare();old=self.cp.read_bytes();target=self.target_path.read_bytes()
        review=reviews.init_review(self.cp,self.link,self.root/'review');first=review.read_bytes()
        review=self.accept(review);p=reviewed.materialize_reviewed(review,self.root/'blocked')
        self.assertFalse(any(r['status']=='applied' for r in reviewed.validate_reviewed(p)['fields']))
        review=self.accept(review,mapping=True);p=reviewed.materialize_reviewed(review,self.root/'materialized')
        r=reviewed.validate_reviewed(p);row=next(r for r in r['fields'] if r['field']=='mean')
        self.assertEqual(row['status'],'applied');self.assertEqual(row['source_id'],'S1');self.assertEqual(row['source_role'],'article');self.assertEqual(row['local_source_pin']['path'],'inputs/body.txt')
        ex=b.batch.load(p.parent/'extraction.provisional.json');s=next(s for s in ex['sources'] if s['source_id']=='S1');self.assertEqual(s['source_type'],'article');self.assertTrue((p.parent/s['path']).is_file())
        self.assertNotIn('page',ex['observations'][0]['fields']['mean']['evidence'][0])
        for fmt in ('json','csv'):self.assertTrue(reviewed.export_reviewed(p,self.root/('export-'+fmt),fmt).is_dir())
        human=reviewed.export_reviewed(p,self.root/'human',mode='human_confirmed');self.assertEqual(b.batch.load(human/'fields.json')['fields'],[])
        self.assertEqual(self.cp.read_bytes(),old);self.assertEqual(self.target_path.read_bytes(),target);self.assertEqual((self.root/'review/review.json').read_bytes(),first)

    def test_equal_sha_roles_have_distinct_occurrences_and_attachment_export(self):
        self.prepare(sources={'a.txt':TEXT.encode(),'b.txt':TEXT.encode()})
        data=copy.deepcopy(self.data);ids=[c['node_id'] for c in data['coverage']];self.assertNotEqual(*ids)
        doc=local.source_document(self.cp,ids[1]);self.fill(data,doc);self.save(data)
        r=reviews.init_review(self.cp,self.link,self.root/'review');r=self.accept(r);r=self.accept(r,mapping=True);p=reviewed.materialize_reviewed(r,self.root/'materialized');row=next(x for x in reviewed.validate_reviewed(p)['fields'] if x['field']=='mean')
        self.assertEqual(row['source_role'],'attachment');self.assertNotEqual(row['source_id'],'S1');self.assertEqual(row['local_source_pin']['path'],'inputs/b.txt')

    def test_one_reviewed_root_b1_b3_and_extra_file_rejection(self):
        self.prepare();r=reviews.init_review(self.cp,self.link,self.root/'review');r=self.accept(r);r=self.accept(r,mapping=True)
        p=reviewed.materialize_reviewed(r,self.worker/'output/reviewed');before_head=b.batch.load(self.run/'head.json')
        (p.parent/'secret.txt').write_text('extra');before=b.batch._pins(self.run);self.assertRaises(ValueError,host.finalize_return,self.run,'one',p);self.assertEqual(b.batch.load(self.run/'head.json'),before_head);self.assertEqual(b.batch._pins(self.run),before)
        (p.parent/'secret.txt').unlink();result=host.finalize_return(self.run,'one',p);self.assertEqual(result['job_status'],'succeeded');self.assertEqual(sum(a['artifact_type']=='reviewed_dataset' for a in result['artifacts']),1)
        self.record(self.c,result)
        import batch_collection
        collection=batch_collection.collect_jobs(self.run,self.root/'collection');self.assertTrue(batch_collection.validate_collection(collection)['validated'])

    def test_local_pdf_binding_error_is_not_stale_review(self):
        self.prepare();r=reviews.init_review(self.cp,self.link,self.root/'review')
        import direct_pdf_reader as pdf
        with patch.object(raw,'parse_file',side_effect=pdf.PdfBindingError('tool_identity_mismatch')):
            with self.assertRaises(pdf.PdfBindingError):reviews.validate_review(r)

    def test_count_tier_requires_its_actual_explicit_role(self):
        self.prepare();d=copy.deepcopy(self.data);d['candidates'][0]['fields']['design_n']=copy.deepcopy(d['candidates'][0]['fields']['analysed_n'])
        self.assertRaises(ValueError,local.validate_candidates,self.save(d))

    def test_explicit_target_role_conflict_and_local_correction_reject(self):
        self.prepare();target=copy.deepcopy(self.target);target['sources'][0]['source_type']='attachment';b.write(self.target_path,target)
        link=b.batch.load(self.link);link['extraction']['sha256']=b.batch.digest(self.target_path);b.write(self.link,link)
        self.assertRaises(ValueError,shared.compare_candidates,self.cp,self.link)
        with self.assertRaisesRegex(ValueError,'Unsupported local correction'):
            reviews.init_correction_review(self.cp,self.link,self.root/'absent',{},self.root/'forbidden-correction')
        self.assertFalse((self.root/'forbidden-correction').exists())

    def test_unsupported_direct_formats_and_missing_article_fail_before_publish(self):
        self.prepare();rp=b.batch.load(self.raw)
        for mutate in (lambda d:d['binding']['source_pins'][0].update(source_role='attachment'),lambda d:d['reader_plan'][0].update(format='xml')):
            # Repinned edits are still rejected by retained raw/plan/role validation.
            d=copy.deepcopy(rp);mutate(d);path=self.root/'sealed-raw/file-readings.json';b.write(path,d)
            out=self.root/'unsupported'
            self.assertRaises(ValueError,local.init_candidates,path,out);self.assertFalse(out.exists())
        b.write(self.raw,rp)
        # A genuinely read direct XML has a valid physical raw package but no L2a typed scope.
        case=LocalCandidateTests();case.setUp();self.addCleanup(case.doCleanups)
        with self.assertRaisesRegex(ValueError,'Unsupported local typed scope'):
            case.prepare(sources={'body.xml':b'<article>mean 10</article>'})
        self.assertFalse((case.root/'draft').exists())

    def test_docx_physical_coordinates_and_count_clause(self):
        self.prepare(sources={'body.docx':docx(para(TEXT.splitlines()[0])+para(TEXT.splitlines()[1]))})
        self.assertTrue(local.validate_candidates(self.cp)['validated'])
        self.assertEqual(self.data['candidates'][0]['evidence'][0]['ref'],{'part':'word/document.xml','element_path':'/w:document/w:body/*[1]'})

    def test_pdf_physical_page_and_critical_child_transport(self):
        import os
        import test_direct_pdf_reader as fake
        import direct_pdf_reader as pdf
        directory=self.root/'pdf-bin';directory.mkdir();fake.DirectPdfReaderTests.tools(None,directory,pages=TEXT.splitlines(),info='Pages: 2\n')
        env=patch.dict(os.environ,PATH=str(directory));env.start();self.addCleanup(env.stop);fake.controlled_versions(self,directory)
        self.prepare(sources={'body.pdf':b'%PDF synthetic owned fixture'})
        self.assertEqual(self.data['candidates'][0]['evidence'][0]['ref']['kind'],'pdf_page_line')
        base=copy.deepcopy(self.data)
        for v in (True,1.0,'1'):
            d=copy.deepcopy(base);d['candidates'][0]['evidence'][0]['ref']['physical_page']=v;self.assertRaises(ValueError,local.validate_candidates,self.save(d))
        self.save(base);r=reviews.init_review(self.cp,self.link,self.root/'review');r=self.accept(r);r=self.accept(r,mapping=True);p=reviewed.materialize_reviewed(r,self.worker/'output/reviewed')
        ex=b.batch.load(p.parent/'extraction.provisional.json');self.assertEqual(ex['observations'][0]['fields']['mean']['evidence'][0]['page'],1)
        before_head=b.batch.load(self.run/'head.json');before=b.batch._pins(self.run)
        # Current trusted child executes owned helper bytes, which are now changed.
        tool=directory/'pdfinfo';tool.write_text(tool.read_text()+'# changed\n')
        artifact=b.pin(self.worker,p.relative_to(self.worker).as_posix(),artifact_type='reviewed_dataset')
        with self.assertRaises(pdf.PdfBindingError):b.batch._file_replay(self.worker,artifact,self.manifest['jobs'][0],self.run,self.c)
        with self.assertRaises(pdf.PdfBindingError):host.finalize_return(self.run,'one',p)
        self.assertEqual(b.batch.load(self.run/'head.json'),before_head);self.assertEqual(b.batch._pins(self.run),before)

    def test_current_trusted_true_move_and_expected_binding_before_parser(self):
        self.prepare();r=reviews.init_review(self.cp,self.link,self.root/'review');r=self.accept(r);r=self.accept(r,mapping=True);p=reviewed.materialize_reviewed(r,self.worker/'output/reviewed')
        result=host.finalize_return(self.run,'one',p);self.record(self.c,result)
        import batch_collection
        collection=batch_collection.collect_jobs(self.run,self.root/'collection')
        moved=self.root/'moved';shutil.move(collection,moved)
        shutil.rmtree(self.run);shutil.rmtree(self.inputs);shutil.rmtree(self.root/'sealed-raw');shutil.rmtree(self.cp.parent)
        self.assertTrue(batch_collection.validate_collection(moved)['validated'])
        cp=next(moved.rglob('candidate/candidates.json'))
        process=subprocess.run([sys.executable,'-B','-S',str(Path(shared.__file__)), 'validate',str(cp)],capture_output=True,text=True)
        self.assertEqual(process.returncode,0,process.stdout+process.stderr);self.assertTrue(json.loads(process.stdout)['validated'])
        rr=local.validate_candidates(cp);wrong=copy.deepcopy(rr['readings_report']['binding']);wrong['attempt_id']='wrong'
        with patch.object(raw,'parse_file',side_effect=AssertionError('mismatch must precede parsing')):
            self.assertRaises(ValueError,local.validate_candidates,cp,expected_binding=wrong)

    def test_all_editable_local_metadata_requires_valid_utf8(self):
        self.prepare();base=copy.deepcopy(self.data)
        for mutate in (lambda d:d['candidates'][0]['fields']['mean'].update(reason=chr(0xd800)),lambda d:d['candidates'][0]['fields']['group'].update(value=chr(0xd800)),lambda d:d['mappings'][0].update(reason=chr(0xd800)),lambda d:d['coverage'][0].update(reason=chr(0xd800)),lambda d:d['mappings'][0]['context'].update(comment=chr(0xd800))):
            d=copy.deepcopy(base);mutate(d);self.cp.write_text(json.dumps(d,ensure_ascii=True))
            with self.subTest(mutate=mutate),patch.object(local,'_raw',side_effect=AssertionError('UTF8 rejection must precede source parser')):self.assertRaises(ValueError,local.validate_candidates,self.cp)

    def test_count_unit_and_scope_are_case_sensitive_source_literals(self):
        self.prepare();base=copy.deepcopy(self.data)
        for key,value in (('count_unit','PLOTS'),('scope','PER GROUP')):
            d=copy.deepcopy(base)
            for field in ('n','analysed_n'):d['candidates'][0]['fields'][field][key]=value
            with self.subTest(key=key):self.assertRaises(ValueError,local.validate_candidates,self.save(d))

    def test_local_review_boolean_and_count_label_separator_are_strict(self):
        self.prepare();d=copy.deepcopy(self.data);d['review']['human_reviewed']=0
        with self.subTest(kind='review_boolean'):self.assertRaises(ValueError,local.validate_candidates,self.save(d))
        case=LocalCandidateTests();case.setUp();self.addCleanup(case.doCleanups)
        case.prepare(TEXT.splitlines()[0]+'\nAnalysed n3 plots per group\n')
        with self.subTest(kind='count_separator'):self.assertRaises(ValueError,local.validate_candidates,case.cp)


    def test_local_complete_annotation_lexeme_cannot_be_cropped(self):
        for lexeme,selected in (('12.50a','12.50'),('12.50abc','12.50'),('12.50abc','12.50a'),('12.50e2abc','12.50e2'),('-12.50','12.50'),('12.50e2','12.50'),('12.500','12.50')):
            with self.subTest(lexeme=lexeme,selected=selected):
                case=LocalCandidateTests();case.setUp();self.addCleanup(case.doCleanups)
                case.prepare(TEXT.replace('mean 10','mean '+lexeme),mean_token=selected)
                data=copy.deepcopy(case.data);data['candidates'][0]['fields']['mean']['value']=shared.TOKEN.fullmatch(selected)[1];case.save(data)
                self.assertRaises(ValueError,local.validate_candidates,case.cp)

    def test_local_complete_annotation_lexeme_is_retained_and_decoded(self):
        for lexeme,value in (('12.50','12.50'),('12.50a','12.50'),('12.50abc','12.50'),('12.50e2abc','1250'),('-12.50a','-12.50')):
            with self.subTest(lexeme=lexeme):
                case=LocalCandidateTests();case.setUp();self.addCleanup(case.doCleanups)
                case.prepare(TEXT.replace('mean 10','mean '+lexeme),mean_token=lexeme)
                data=copy.deepcopy(case.data);data['candidates'][0]['fields']['mean']['value']=value;case.save(data)
                report=local.validate_candidates(case.cp)
                field=report['data']['candidates'][0]['fields']['mean'];self.assertEqual(field['token']['text'],lexeme);self.assertEqual(field['value'],value)


    def test_generic_legacy_11_annotation_acceptance_is_unchanged(self):
        self.prepare(TEXT.replace('mean 10','mean 12.50abc'),mean_token='12.50')
        candidate=self.data['candidates'][0]
        verified=shared._candidate(candidate,{self.source_doc['node_id']:self.source_doc},'1.1',resolve_evidence=local._resolver)
        self.assertIn('E0',verified)
