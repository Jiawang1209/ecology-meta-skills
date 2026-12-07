"""Selected PDF archive engineering contracts; owned synthetic fixtures only."""
import copy
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_file_readings as direct
import test_local_zip_reader as archives
import test_direct_pdf_reader as fake
import test_k0_compatibility as history
import trusted_artifact_profiles as profiles

readings, batch, pdf = direct.readings, direct.batch, fake.pdf
local = archives.local
from test_usability_compatibility import pre_blind_authority

reviewed = pre_blind_authority()

PARENT = 'b5a924639a66d27e4f9b1a49629c2bd0ce439c46'


def request(body=b'%PDF-owned-synthetic', name='selected.pdf', **limits):
    leaf = readings.reader_plan([archives.pin(body, 'inputs/leaf.pdf')])[0]
    leaf['limits'].update(limits)
    return dict(member_chain=[name], sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                **{k: leaf[k] for k in ('format', 'format_reader', 'options', 'limits')})


def child_record(argv, completed, **extra):
    """Keep controller-owned fault transport byte-for-byte in evidence runners."""
    def body(value):return value if isinstance(value,bytes) else value.encode('utf-8','surrogatepass')
    return dict(argv=argv,returncode=completed.returncode,
                stdout_hex=body(completed.stdout).hex(),stderr_hex=body(completed.stderr).hex(),**extra)


class SelectedPdfTests(unittest.TestCase):
    setUp = direct.FileReadingsTests.setUp
    init = direct.FileReadingsTests.init
    claim = direct.FileReadingsTests.claim
    record = direct.FileReadingsTests.record

    def prepare_zip(self, *, initialize=True, pages=None, info='Pages: 3\n', selected=None, mixed=False):
        directory = self.root/'pdf-bin'; directory.mkdir()
        fake.DirectPdfReaderTests.tools(None, directory, pages=pages, info=info)
        env = patch.dict(os.environ, PATH=str(directory)); env.start(); self.addCleanup(env.stop)
        fake.controlled_versions(self, directory)
        body = b'%PDF-owned-synthetic'
        members=[('selected.pdf',body)];requests=[request(body)]
        if mixed:
            office=direct.FileReadingsTests.docx(self);members.insert(0,('a.docx',office))
            leaf=readings.reader_plan([archives.pin(office,'inputs/a.docx')])[0]
            requests.insert(0,dict(member_chain=['a.docx'],sha256=hashlib.sha256(office).hexdigest(),bytes=len(office),**{k:leaf[k] for k in ('format','format_reader','options','limits')}))
        outer = archives.archive(members)
        (self.inputs/'inputs/source.zip').write_bytes(outer)
        job = self.manifest['jobs'][0]; job['task_kind'] = 'file_reading'
        job['source_pins'] = [direct.pin(self.inputs, 'inputs/source.zip', source_role='supplement', source_version='synthetic-v1')]
        plan = readings.reader_plan(job['source_pins'], archive_selections={'inputs/source.zip': requests if selected is None else selected})
        options = {'file_readings': {'one': plan}}
        if initialize:
            self.init(runtime={'reader_options': options})
            self.c = self.claim(); self.worker = self.run/self.c['worker_directory']; self.payload = self.worker/'payload.json'
        return directory, plan, options

    def test_selected_pdf_plan_acceptance_and_capture_before_initialization(self):
        directory, plan, options = self.prepare_zip(initialize=False)
        self.assertEqual(readings.validate_plan(plan, self.manifest['jobs'][0]['source_pins']), plan)
        captured = []; original = pdf.capture_execution
        def capture():
            self.assertFalse(self.run.exists()); captured.append(True)
            return original()
        with patch.object(pdf, 'capture_execution', side_effect=capture):
            self.init(runtime={'reader_options': options})
        self.assertEqual(captured, [True])
        self.assertIn('direct_pdf_execution', batch.load(self.run/'runtime.json'))

    def test_aggregate_rejections_precede_init_capture_and_all_processes(self):
        self.prepare_zip(initialize=False)
        for counts,top,size,wall in [([8,8,8,8],1,1,60000),([1,1,1,1],1,134217728,60000),([2,2],3,1,600000)]:
            pins,plan=PdfProjectionAdmissionTests.plan(self,counts,top=top,size=size,wall=wall)
            for pin,entry in zip(pins,plan):
                body=b'%PDF-owned-synthetic' if pin['path'].endswith('.pdf') else archives.archive([('selected.pdf',b'%PDF-owned-synthetic')])
                (self.inputs/pin['path']).write_bytes(body);pin.update(direct.pin(self.inputs,pin['path']));entry['source_pin']=copy.deepcopy(pin)
            self.manifest['jobs'][0]['source_pins']=pins
            with patch.object(pdf,'capture_execution',side_effect=AssertionError('Overbudget init captured')),patch('subprocess.Popen',side_effect=AssertionError('Overbudget init launched')):
                with self.assertRaisesRegex(ValueError,'PDF job budget'):self.init(runtime={'reader_options':{'file_readings':{'one':plan}}})
            self.assertFalse(self.run.exists())

    def test_record_pdf_binding_error_does_not_append_rejected_event(self):
        self.prepare_zip();raw=self.raw();result=direct.host.finalize_return(self.run,'one',raw);before=batch._pins(self.run)
        with patch.object(pdf,'verify_execution',side_effect=pdf.PdfBindingError('tool_identity_mismatch')),self.assertRaises(pdf.PdfBindingError):
            self.record(self.c,result)
        self.assertEqual(batch._pins(self.run),before)

    def test_actual_child_critical_errors_roundtrip_before_record_head_advancement(self):
        self.prepare_zip();raw=self.raw();result=direct.host.finalize_return(self.run,'one',raw)
        self.child_process_records=[];real_run=subprocess.run
        for error_name in ('PdfCleanupError','PdfBindingError'):
            before=batch._pins(self.run)
            def injected(argv,**kwargs):
                command=list(argv)
                if len(command)>4 and command[3]=='-c' and 'h.replay_artifact' in command[4]:
                    # Controller-owned test prefix; no artifact bytes are code.
                    prefix=("import sys;sys.path.insert(0,sys.argv[1]);import direct_pdf_reader as _test_pdf\n"
                            "def _test_critical(*args,**kwargs):\n raise _test_pdf."+error_name+("('binding_schema')" if error_name=='PdfBindingError' else '()')+"\n"
                            "_test_pdf.read_pdf=_test_critical\n")
                    command[4]=prefix+command[4]
                    completed=real_run(command,**kwargs)
                    self.child_process_records.append(child_record(command,completed,fault=error_name))
                    return completed
                return real_run(command,**kwargs)
            with patch.object(batch.subprocess,'run',side_effect=injected):
                try:self.record(self.c,result)
                except Exception as exc:
                    self.child_process_records[-1].update(parent_exception=type(exc).__name__,head_before=next(p for p in before if p['path']=='head.json'),head_after=direct.pin(self.run,'head.json'))
                    self.assertIsInstance(exc,getattr(pdf,error_name))
                else:self.fail('Critical child failure was accepted')
            self.assertEqual(batch._pins(self.run),before)
            self.assertFalse((self.run/self.c['result_directory']).exists())
        self.assertEqual(len(self.child_process_records),2)

    def test_nonreserved_replay_failures_keep_ordinary_rejected_event_behavior(self):
        self.prepare_zip();raw=self.raw();result=direct.host.finalize_return(self.run,'one',raw);real_run=subprocess.run
        valid=dict(_trusted_file_replay_critical='PdfCleanupError',code='cleanup_failed')
        variants=[(0,batch.canonical(valid).decode()+'\n',''),(0,'null\n',''),(0,'[]\n',''),(1,'{}\n','ordinary replay failure')]
        for status,stdout,stderr in variants:
            before=batch.load(self.run/'head.json')
            def replace(argv,**kwargs):
                if len(argv)>4 and argv[3]=='-c' and 'h.replay_artifact' in argv[4]:return subprocess.CompletedProcess(argv,status,stdout,stderr)
                return real_run(argv,**kwargs)
            with patch.object(batch.subprocess,'run',side_effect=replace),self.assertRaises(batch.BatchError):self.record(self.c,result)
            self.assertEqual(batch.load(self.run/'head.json')['generation'],before['generation']+1)

    def test_reserved_unknown_or_noncanonical_frame_is_unclassified_critical_without_head(self):
        self.prepare_zip();raw=self.raw();result=direct.host.finalize_return(self.run,'one',raw);real_run=subprocess.run
        valid=dict(_trusted_file_replay_critical='PdfCleanupError',code='cleanup_failed')
        frames=[batch.canonical(dict(valid,extra=True))+b'\n',batch.canonical(dict(valid,code='unknown'))+b'\n',
                b'{"code":"cleanup_failed","code":"cleanup_failed","_trusted_file_replay_critical":"PdfCleanupError"}\n',
                batch.canonical(valid)+b'\n\n',b'\xff',b'null\n',b'{}\n',b'['*2000+b']'*2000]
        self.assertEqual(batch.CriticalFileReplayError.__bases__,(Exception,))
        for stdout in frames:
            before=batch._pins(self.run)
            def replace(argv,**kwargs):
                if len(argv)>4 and argv[3]=='-c' and 'h.replay_artifact' in argv[4]:return subprocess.CompletedProcess(argv,74,stdout,b'\xff')
                return real_run(argv,**kwargs)
            with patch.object(batch.subprocess,'run',side_effect=replace),self.assertRaises(batch.CriticalFileReplayError):self.record(self.c,result)
            self.assertEqual(batch._pins(self.run),before)

    def test_nonreserved_deep_frame_preserves_existing_exception_behavior(self):
        self.prepare_zip();raw=self.raw();result=direct.host.finalize_return(self.run,'one',raw);real_run=subprocess.run;before=batch._pins(self.run)
        def replace(argv,**kwargs):
            if len(argv)>4 and argv[3]=='-c' and 'h.replay_artifact' in argv[4]:return subprocess.CompletedProcess(argv,0,b'['*2000+b']'*2000,b'')
            return real_run(argv,**kwargs)
        with patch.object(batch.subprocess,'run',side_effect=replace),self.assertRaises(RecursionError):self.record(self.c,result)
        self.assertEqual(batch._pins(self.run),before)

    def critical_child_transport_probe(self, *, malformed, raw_diagnostic=False):
        self.prepare_zip();raw=self.raw();result=direct.host.finalize_return(self.run,'one',raw);before=batch._pins(self.run)
        real_run=subprocess.run;self.child_process_records=[]
        prefix=("import sys;sys.path.insert(0,sys.argv[1]);import direct_pdf_reader as _test_pdf\n"
                "def _test_critical(*args,**kwargs):\n raise _test_pdf.PdfCleanupError()\n"
                "_test_pdf.read_pdf=_test_critical\n")
        if malformed:
            prefix+=("import json\n_test_dumps=json.dumps\n"
                     "def _test_frame(value,*args,**kwargs):\n"
                     " if isinstance(value,dict) and '_trusted_file_replay_critical' in value:return '{\"unknown\":true}'\n"
                     " return _test_dumps(value,*args,**kwargs)\njson.dumps=_test_frame\n")
        elif raw_diagnostic:prefix+="sys.stderr.buffer.write(b'\\xff')\n"
        else:prefix+="sys.stderr.write('owned controller diagnostic\\n')\n"
        def injected(argv,**kwargs):
            command=list(argv)
            if len(command)>4 and command[3]=='-c' and 'h.replay_artifact' in command[4]:
                command[4]=prefix+command[4]
                try:completed=real_run(command,**kwargs)
                except UnicodeDecodeError as exc:
                    self.child_process_records.append(dict(argv=command,decoder_exception=type(exc).__name__,decoder_bytes_hex=exc.object.hex()))
                    raise
                self.child_process_records.append(child_record(command,completed))
                return completed
            return real_run(command,**kwargs)
        with patch.object(batch.subprocess,'run',side_effect=injected):
            try:self.record(self.c,result)
            except Exception as exc:
                self.child_process_records[-1].update(parent_exception=type(exc).__name__,head_before=next(p for p in before if p['path']=='head.json'),head_after=direct.pin(self.run,'head.json'))
                self.assertEqual(type(exc).__name__,'CriticalFileReplayError' if malformed else 'PdfCleanupError')
            else:self.fail('Critical lane accepted')
        self.assertEqual(batch._pins(self.run),before);self.assertFalse((self.run/self.c['result_directory']).exists())

    def test_actual_child_cleanup_with_diagnostic_keeps_exact_critical_type_and_head(self):
        self.critical_child_transport_probe(malformed=False)

    def test_actual_child_malformed_reserved_frame_blocks_head_without_false_classification(self):
        self.critical_child_transport_probe(malformed=True)

    def test_actual_child_non_utf8_stderr_keeps_cleanup_type_and_head(self):
        self.critical_child_transport_probe(malformed=False,raw_diagnostic=True)

    def raw(self):
        return direct.host.run_payload(self.payload)

    def notes(self, raw):
        data = batch.load(raw); document = data['documents'][0]
        channels = readings._channels(document['raw_parse'], source_pin=document['source_pin'])
        locator, text = next((loc, text) for loc, text in channels if '-1.20e-3' in text)
        start = text.index('-1.20e-3'); sha = document['source_pin']['sha256']
        note = dict(note_id='N1',context=dict(paper_id='paper',study=None,group=None,timepoint=None,outcome=None,stratum=None),
                    field='unclassified printed value',origin='raw_observation',value_status='source_lexical',lexical='-1.20e-3',
                    evidence=dict(source_sha256=sha,locator=locator,quote=text,quote_span=[0,len(text)],token_span=[start,start+8]),
                    role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),
                    n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),
                    questions=['Scientific role/group unresolved'],review=dict(status='ai_unreviewed',human_reviewed=False),analysis_ready=False)
        coverage = [dict(source_sha256=sha,searched_locators=[loc for loc,text in channels],target_scope='Selected physical lines',gaps=['Scientific meaning unreviewed'],questions=['Human review pending'])]
        return readings.write_semantic_notes(raw,[note],coverage,self.worker/'output/semantic-notes.json')

    def test_physical_pages_empty_unicode_prefix_and_raw_typed_aliases(self):
        _, plan, _ = self.prepare_zip(pages=['\f','Café -1.20e-3\n\f'], info='Pages: 2\n')
        raw = self.raw(); data = batch.load(raw); parsed = data['documents'][0]['raw_parse']
        leaf = parsed['selected_documents'][0]['raw_parse']
        self.assertEqual(leaf['status'],'partial'); self.assertEqual(leaf['physical_page_count'],2)
        self.assertEqual([p['physical_page'] for p in leaf['pages']],[1,2])
        self.assertEqual([v['text'] for v in leaf['pages'][1]['lines']],['Café -1.20e-3',''])
        self.assertEqual(local.physical_channels(leaf),[(dict(kind='pdf_page_line',physical_page=p['physical_page'],line_number=l['line_number']),l['text']) for p in leaf['pages'] for l in p['lines']])
        for key,value in [('physical_page',True),('physical_page',1.0)]:
            changed = copy.deepcopy(data); changed['documents'][0]['raw_parse']['selected_documents'][0]['raw_parse']['pages'][0][key] = value
            raw.write_bytes(batch.canonical(changed))
            with self.assertRaisesRegex(ValueError,'Raw parse differs'):readings.validate_file_readings(raw)
        raw.write_bytes(batch.canonical(data))
        entry = copy.deepcopy(plan[0]);entry['options']['selected_members'][0]['limits']['max_pages']=1
        parsed = readings.parse_file(self.inputs/'inputs/source.zip',entry,runtime=data['runtime'])
        self.assertEqual(parsed['selected_documents'][0]['raw_parse']['error']['code'],'page_count_limit')

    def test_pdf_note_and_coverage_require_exact_positive_int_trusted_member_kind(self):
        self.prepare_zip(); raw=self.raw(); notes=self.notes(raw); original=notes.read_bytes(); value=batch.load(notes)
        for field in ('leaf__physical_page','leaf__line_number'):
            for alias in (True,1.0,0,-1):
                for target in ('note','coverage'):
                    changed=copy.deepcopy(value)
                    loc=changed['records'][0]['evidence']['locator'] if target=='note' else changed['coverage_notes'][0]['searched_locators'][0]
                    loc[field]=alias;notes.write_bytes(batch.canonical(changed))
                    with self.subTest(field=field,alias=alias,target=target),self.assertRaises(ValueError):readings.validate_semantic_notes(notes)
        for field,alias in [('kind','txt_line'),('leaf__kind','txt_line'),('format','txt'),('node_id','N00001'),('root_source_path','inputs/other.zip')]:
            changed=copy.deepcopy(value);changed['records'][0]['evidence']['locator'][field]=alias;notes.write_bytes(batch.canonical(changed))
            with self.assertRaises(ValueError):readings.validate_semantic_notes(notes)
        changed=copy.deepcopy(value);changed['records'][0]['evidence']['token_span'][1]-=1;notes.write_bytes(batch.canonical(changed))
        with self.assertRaises(ValueError):readings.validate_semantic_notes(notes)
        notes.write_bytes(original);self.assertTrue(readings.validate_semantic_notes(notes)['notes_source_spans_verified'])

    def test_selected_pdf_notes_reject_escaped_surrogate_free_string(self):
        self.prepare_zip();raw=self.raw();notes=self.notes(raw);data=batch.load(notes)
        data['records'][0]['questions']=['\ud800'];notes.write_text(json.dumps(data,ensure_ascii=True))
        with self.assertRaises(ValueError):readings.validate_semantic_notes(notes)

    def test_selected_pdf_surrogate_notes_reject_before_creating_output_file(self):
        self.prepare_zip();raw=self.raw();notes=self.notes(raw);data=batch.load(notes);notes.unlink()
        data['coverage_notes'][0]['questions']=['\ud800']
        with self.assertRaises(ValueError):readings.write_semantic_notes(raw,data['records'],data['coverage_notes'],notes)
        self.assertFalse(notes.exists())

    def test_critical_pdf_errors_escape_parse_read_replay_and_finalize_without_publication(self):
        self.prepare_zip(); entry=batch.load(self.payload)['runtime']['options']['value']['file_readings']['one'][0]
        runtime=batch.load(self.payload)['runtime'];before=batch.load(self.run/'head.json')
        for error in (pdf.PdfBindingError('binding_schema'),pdf.PdfCleanupError()):
            with patch.object(pdf,'read_pdf',side_effect=error):
                with self.assertRaises(type(error)):readings.parse_file(self.inputs/'inputs/source.zip',entry,runtime=runtime)
                with self.assertRaises(type(error)):self.raw()
            self.assertFalse((self.worker/'output/raw').exists());self.assertEqual(batch.load(self.run/'head.json'),before)
        raw=self.raw(); original=raw.read_bytes()
        for error in (pdf.PdfBindingError('binding_schema'),pdf.PdfCleanupError()):
            with patch.object(pdf,'read_pdf',side_effect=error):
                with self.assertRaises(type(error)):readings.validate_file_readings(raw)
                with self.assertRaises(type(error)):direct.host.replay_artifact(raw)
            self.assertEqual(raw.read_bytes(),original);self.assertEqual(batch.load(self.run/'head.json'),before)
        # A genuine standalone current CLI sees the real changed binary and
        # exits before publishing worker output; no monkeypatch crosses it.
        tool=self.root/'pdf-bin/pdfinfo';tool.write_text(tool.read_text()+'# changed\n')
        with self.assertRaises(pdf.PdfBindingError):direct.host.finalize_return(self.run,'one',raw)
        self.assertEqual(batch.load(self.run/'head.json'),before)
        shutil.rmtree(raw.parent)
        result=subprocess.run([sys.executable,'-B','-S',str(Path(readings.__file__)),'read',str(self.payload),'--out',str(raw.parent)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('PdfBindingError',result.stderr)
        self.assertFalse(raw.parent.exists());self.assertEqual(batch.load(self.run/'head.json'),before)

    def test_binding_removal_path_version_interpreter_mismatch_precede_claim(self):
        directory, _, _ = self.prepare_zip(initialize=False)
        options={'file_readings':{'one':readings.reader_plan(self.manifest['jobs'][0]['source_pins'],archive_selections={'inputs/source.zip':[request()]})}}
        self.init(runtime={'reader_options':options});before=batch._pins(self.run)
        other=self.root/'other-bin';other.mkdir();fake.DirectPdfReaderTests.tools(None,other)
        with patch.dict(os.environ,PATH=str(other)),self.assertRaises(pdf.PdfBindingError):self.claim()
        self.assertEqual(batch._pins(self.run),before)
        with patch.object(pdf,'_probe',return_value='different version'),self.assertRaises(pdf.PdfBindingError):self.claim()
        with patch.object(pdf.sys,'executable',str(directory/'pdfinfo')),self.assertRaises(pdf.PdfBindingError):self.claim()
        runtime=batch.load(self.run/'runtime.json');runtime.pop('direct_pdf_execution');direct.write(self.run/'runtime.json',runtime)
        event=batch.load(self.run/'history/00000000.json');event['pins']=[direct.pin(self.run,p['path']) if p['path']=='runtime.json' else p for p in event['pins']];direct.write(self.run/'history/00000000.json',event)
        head=batch.load(self.run/'head.json');head['event_sha256']=batch.digest(self.run/'history/00000000.json');direct.write(self.run/'head.json',head)
        before=batch._pins(self.run)
        revised=copy.deepcopy(self.manifest['jobs'][0]);revised['revision']=2
        actions=[self.claim,lambda:batch.recover_job(self.run,'one',head,reason='owned explicit recovery'),
                 lambda:batch.retry_job(self.run,'one',head,reason='owned explicit retry'),
                 lambda:batch.revise_job(self.run,'one',revised,head,input_root=self.inputs,reason='owned explicit revision')]
        for action in actions:
            with patch.object(pdf,'_run',side_effect=AssertionError('Missing binding probed tool')),self.assertRaises(pdf.PdfBindingError):action()
        self.assertEqual(batch._pins(self.run),before)

    def test_no_selection_and_malformed_selection_have_zero_pdf_tools(self):
        _, plan, options=self.prepare_zip(initialize=False,selected=[])
        with patch.object(pdf,'capture_execution',side_effect=AssertionError('Empty selection captured')),patch('subprocess.Popen',side_effect=AssertionError('Empty selection parsed PDF')):
            self.init(runtime={'reader_options':options});c=self.claim();raw=direct.host.run_payload(self.run/c['worker_directory']/'payload.json')
        self.assertNotIn('direct_pdf_execution',batch.load(self.run/'runtime.json'))
        self.assertEqual(batch.load(raw)['documents'][0]['raw_parse']['selected_documents'],[])
        for mutate in (lambda r:r['options'].update(encoding='\ud800'),lambda r:r.update(bytes=True),lambda r:r.update(member_chain=['../selected.pdf'])):
            r=request();mutate(r)
            with patch.object(pdf,'capture_execution',side_effect=AssertionError('Malformed selection captured')),patch('subprocess.Popen',side_effect=AssertionError('Malformed selection parsed')):
                with self.assertRaises(ValueError):readings.reader_plan(self.manifest['jobs'][0]['source_pins'],archive_selections={'inputs/source.zip':[r]})

    def test_selection_identity_prechecks_all_occurrences_before_pdf_callback(self):
        _,plan,options=self.prepare_zip();entry=copy.deepcopy(plan[0]);entry['options']['selected_members'][0]['sha256']='0'*64
        with patch.object(pdf,'read_pdf',side_effect=AssertionError('Bad selected identity parsed PDF')):
            with self.assertRaises(local.LocalZipBindingError):readings.parse_file(self.inputs/'inputs/source.zip',entry,runtime=batch.load(self.payload)['runtime'])

    def test_pdf_b3_exact_metadata_and_true_move_pointers(self):
        import batch_collection as collection
        self.prepare_zip(mixed=True);raw=self.raw();notes=self.notes(raw);result=direct.host.finalize_return(self.run,'one',notes);self.record(self.c,result)
        target=self.root/'collection';collection.collect_jobs(self.run,target);before=batch._pins(target);moved=self.root/'moved';shutil.move(target,moved)
        self.assertEqual(before,batch._pins(moved));self.assertTrue(collection.validate_collection(moved)['validated'])
        rows=batch.load(moved/'index.json')['records'];queue=batch.load(moved/'review-queue.json')['items']
        selected=[r for r in rows if r['entity_type']=='selected_archive_document'];self.assertEqual(len(selected),2)
        self.assertEqual({r['record']['parse_summary']['format'] for r in selected},{'docx','pdf'})
        row=next(r for r in selected if r['record']['parse_summary']['format']=='pdf');self.assertEqual(set(row['record']),{'root_source_path','node_id','member_chain','source','reader_plan','parse_summary'})
        self.assertEqual(row['record']['reader_plan']['source_pin']['path'],'inputs/L00002.pdf')
        self.assertEqual(set(row['record']['parse_summary']),{'format','status','complete','backend_name','backend_version','execution_binding_sha256','scope','warning_codes','error_code','missing_dependencies','review_status','human_reviewed'})
        self.assertEqual(row['record']['parse_summary']['format'],'pdf')
        self.assertFalse(any(r['entity_type']=='candidate' for r in rows))
        for item in rows:
            if item['entity_type'] in ('physical_document','selected_archive_document','archive_member','artifact_metadata'):
                self.assertNotIn('Café',str(item['record']));self.assertNotIn('layout_text',str(item['record']));self.assertNotIn("'pages':",str(item['record']))
        for item in queue:self.assertNotIn('Café',str(item['record']))
        lineage=row['lineage'];value=batch.load(moved/lineage['artifact_path'])
        for part in lineage['json_pointer'].strip('/').split('/'):
            key=part.replace('~1','/').replace('~0','~');value=value[int(key)] if isinstance(value,list) else value[key]
        self.assertEqual(value['raw_parse']['format'],'pdf');self.assertIn('pages',value['raw_parse'])

    def test_same_sha_pdf_nested_chains_and_roots_keep_distinct_channels(self):
        self.prepare_zip();runtime=batch.load(self.payload)['runtime'];body=b'%PDF-owned-synthetic'
        nested=archives.archive([('selected.pdf',body)]);outer=archives.archive([('a.pdf',body),('nested.zip',nested)])
        selected=[request(body,'a.pdf'),dict(request(body),member_chain=['nested.zip','selected.pdf'])]
        channels=[]
        for name in ('A.zip','B.zip'):
            path=self.root/name;path.write_bytes(outer);pin=archives.pin(outer,'inputs/'+name)
            entry=readings.reader_plan([pin],archive_selections={pin['path']:selected})[0]
            parsed=readings.parse_file(path,entry,runtime=runtime)
            self.assertEqual([d['member_chain'] for d in parsed['selected_documents']],[['a.pdf'],['nested.zip','selected.pdf']])
            self.assertEqual([d['reader_plan']['source_pin']['path'] for d in parsed['selected_documents']],['inputs/L00001.pdf','inputs/L00002.pdf'])
            channels.extend(readings._channels(parsed,source_pin=pin))
        self.assertEqual({loc['root_source_path'] for loc,text in channels},{'inputs/A.zip','inputs/B.zip'})
        numbered=[loc for loc,text in channels if '-1.20e-3' in text]
        self.assertEqual(len(numbered),4);self.assertEqual(len({(v['root_source_path'],v['node_id']) for v in numbered}),4)


class PdfProjectionAdmissionTests(unittest.TestCase):
    def plan(self, counts, *, top=0, size=1, wall=60000):
        pins=[dict(path='inputs/a%02d.pdf'%i,sha256='1'*64,bytes=size) for i in range(top)]
        pins += [dict(path='inputs/z%02d.zip'%i,sha256='2'*64,bytes=1) for i in range(len(counts))]
        selections={p['path']:[dict(request(name='%02d.pdf'%j,wall_timeout_ms=wall,max_bytes=134217728),bytes=size) for j in range(n)] for p,n in zip(pins[top:],counts)}
        # Construct declarations independently: no archive/tool access is needed.
        plan=readings.reader_plan(pins)
        for entry in plan:
            if entry['format']=='pdf':entry['limits'].update(max_bytes=134217728,wall_timeout_ms=wall)
            else:
                entry['options']['selected_members']=selections[entry['source_pin']['path']]
                entry['limits']['archive']['max_member_bytes']=134217728
                entry['limits']['max_selected_declared_bytes']=536870912
                entry['limits']['max_selected_members']=32
        return pins,plan

    def test_projection_is_shallow_pure_occurrence_based_and_matches_leaf_metadata(self):
        pins,plan=self.plan([2,1],top=1)
        txt=readings.reader_plan([archives.pin(b'x','inputs/x.txt')])[0]
        plan[1]['options']['selected_members'].insert(0,dict(member_chain=['00-first.txt'],sha256='3'*64,bytes=1,**{k:txt[k] for k in ('format','format_reader','options','limits')}))
        plan[1]['source_pin'].update(source_role='supplement',source_version='v1');before=copy.deepcopy(plan)
        with patch.object(readings,'reader_plan',side_effect=AssertionError('Projection called factory')),patch.object(readings,'validate_plan',side_effect=AssertionError('Projection recursed')),patch('subprocess.Popen',side_effect=AssertionError('Projection probed tools')):
            pdfs=readings.pdf_entries_validated(plan)
        self.assertEqual(len(pdfs),4);self.assertEqual(plan,before)
        self.assertEqual([p['source_pin']['path'] for p in pdfs],[pins[0]['path'],'inputs/L00002.pdf','inputs/L00003.pdf','inputs/L00001.pdf'])
        self.assertEqual(pdfs[1]['source_pin']['source_role'],'supplement')
        self.assertEqual(pdfs[1],local._selected_metadata(dict(node_id='N1',sha256='x',bytes=1),plan[1]['options']['selected_members'][1],2,plan[1]['source_pin'])['reader_plan'])

    def test_combined_count_32_and_33_across_zip_top_and_duplicate_sha(self):
        for top,accepted in [(1,True),(2,False)]:
            pins,plan=self.plan([8,8,8,7],top=top)
            with patch.object(pdf,'capture_execution',side_effect=AssertionError('Admission captured')):
                if accepted:self.assertEqual(readings.validate_plan(plan,pins),plan)
                else:
                    with self.assertRaisesRegex(ValueError,'PDF job budget'):readings.validate_plan(plan,pins)

    def test_combined_bytes_boundary_and_one_over_independent_of_count_wall(self):
        pins,plan=self.plan([1,1],top=2,size=134217728)
        self.assertEqual(readings.validate_plan(plan,pins),plan)
        extra=dict(path='inputs/y.pdf',sha256='4'*64,bytes=1);pins.append(extra);pins.sort(key=lambda p:p['path']);plan.append(readings.reader_plan([extra])[0]);plan.sort(key=lambda p:p['source_pin']['path'])
        with self.assertRaisesRegex(ValueError,'PDF job budget'):readings.validate_plan(plan,pins)

    def test_combined_wall_exact_and_one_over_across_roots(self):
        pins,plan=self.plan([2,2],top=2,wall=600000);self.assertEqual(readings.validate_plan(plan,pins),plan)
        pins2,plan2=self.plan([2,2],top=3,wall=600000)
        plan2[2]['limits'].update(wall_timeout_ms=1,process_timeout_ms=1)
        self.assertEqual(sum(e['limits']['wall_timeout_ms'] for e in readings.pdf_entries_validated(plan2)),3600001)
        with self.assertRaisesRegex(ValueError,'PDF job budget'):readings.validate_plan(plan2,pins2)

    def test_runtime_known_mapping_validation_precedes_capture_preserves_main_options(self):
        self.assertEqual(batch._pdf_entries({'delimiter':';','main_only':{'format_reader':'pdf-layout-lines@1'}}),[])
        for value in (None,[],{'job':None},{'job':[None]},{'job':[{}]}):
            with patch.object(pdf,'capture_execution',side_effect=AssertionError('Malformed mapping captured')),patch('subprocess.Popen',side_effect=AssertionError('Malformed mapping probed')):
                with self.assertRaises(ValueError):batch._pdf_entries({'file_readings':value})
        pins,plan=self.plan([8,8,8,8],top=1)
        with patch.object(pdf,'capture_execution',side_effect=AssertionError('Overbudget captured')):
            with self.assertRaisesRegex(ValueError,'PDF job budget'):batch._pdf_entries({'file_readings':{'one':plan}})
        # Bounds apply independently to each job, not to the run as a whole.
        pins,plan=self.plan([8,8],top=1)
        self.assertEqual(len(batch._pdf_entries({'file_readings':{'one':plan,'two':plan}})),34)

    def test_selected_pdf_root_pin_free_strings_are_strict_utf8_before_capture(self):
        pins,plan=self.plan([1]);pins[0]['source_version']='\ud800';plan[0]['source_pin']=copy.deepcopy(pins[0])
        with patch.object(pdf,'capture_execution',side_effect=AssertionError('Invalid UTF-8 captured')),patch('subprocess.Popen',side_effect=AssertionError('Invalid UTF-8 probed')):
            with self.assertRaises(ValueError):readings.validate_plan(plan,pins)
            with self.assertRaises(ValueError):batch._pdf_entries({'file_readings':{'one':plan}})


class PdfArchiveBudgetTests(unittest.TestCase):
    setUp = archives.LocalZipTests.setUp
    source = archives.LocalZipTests.source

    def fixture(self):
        body=b'%PDF-owned-synthetic';text=b'plain\n'
        path,pin=self.source(archives.archive([('a.pdf',body),('b.pdf',body),('c.txt',text)]))
        txt=readings.reader_plan([archives.pin(text,'inputs/c.txt')])[0]
        selected=[request(body,'a.pdf'),request(body,'b.pdf'),dict(member_chain=['c.txt'],sha256=hashlib.sha256(text).hexdigest(),bytes=len(text),**{k:txt[k] for k in ('format','format_reader','options','limits')})]
        parsed=dict(format='pdf',status='partial',complete=False,pages=[dict(physical_page=1,lines=[dict(line_number=1,text='é'),dict(line_number=2,text='')])])
        def callback(body,req,index):
            return copy.deepcopy(parsed) if req['format']=='pdf' else dict(format='txt',status='read',complete=True,lines=[dict(locator=dict(kind='txt_line',line=1),text='plain')])
        return path,pin,local.reader_options(selected),callback

    def test_pdf_channels_count_empty_lines_unicode_repeated_occurrences_and_mixed_formats(self):
        path,pin,options,callback=self.fixture();limits=local.reader_limits()
        baseline=local.read_zip(path,options,limits,pin,leaf_reader=callback)
        self.assertEqual(len(baseline['selected_documents']),3)
        self.assertEqual(sum(len(local.physical_channels(d['raw_parse'])) for d in baseline['selected_documents']),5)
        sizes=dict(max_selected_parse_json_bytes=sum(len(local.canonical_bytes(d['raw_parse'])) for d in baseline['selected_documents']),max_selected_channels=5,max_channel_text_bytes=9,max_raw_parse_json_bytes=len(local.canonical_bytes(baseline)))
        for key,maximum in sizes.items():
            limited=copy.deepcopy(limits);limited[key]=maximum
            if key=='max_raw_parse_json_bytes':
                limited['max_metadata_json_bytes']=min(limited['max_metadata_json_bytes'],maximum)
                limited['max_selected_parse_json_bytes']=min(limited['max_selected_parse_json_bytes'],maximum)
                # Limits are retained in raw JSON; converge their measured
                # encoded length before choosing the exact final raw cap.
                for _ in range(4):
                    measured=local.read_zip(path,options,limited,pin,leaf_reader=callback)
                    maximum=len(local.canonical_bytes(measured))
                    limited[key]=maximum
                    limited['max_metadata_json_bytes']=min(limited['max_metadata_json_bytes'],maximum)
                    limited['max_selected_parse_json_bytes']=min(limited['max_selected_parse_json_bytes'],maximum)
            exact=local.read_zip(path,options,limited,pin,leaf_reader=callback)
            self.assertIsNone(exact['error'],key)
            limited[key]-=1
            if key=='max_raw_parse_json_bytes':
                limited['max_metadata_json_bytes']=min(limited['max_metadata_json_bytes'],limited[key])
                limited['max_selected_parse_json_bytes']=min(limited['max_selected_parse_json_bytes'],limited[key])
            rejected=local.read_zip(path,options,limited,pin,leaf_reader=callback)
            self.assertEqual(rejected['status'],'read_error',key);self.assertEqual(rejected['selected_documents'],[],key);self.assertEqual(rejected['nodes'],[],key);self.assertIsNone(rejected['root_source'],key)
            self.assertEqual(rejected['error']['code'],dict(max_selected_parse_json_bytes='selected_parse_limit',max_selected_channels='selected_channel_limit',max_channel_text_bytes='selected_channel_limit',max_raw_parse_json_bytes='raw_output_limit')[key])

    def test_explicit_pdf_disabled_rejects_and_snapshot_config_reuses_pdf_contract(self):
        _,_,options,_=self.fixture();limits=local.reader_limits()
        with self.assertRaisesRegex(ValueError,'Unsupported selected'):local.validate_selections(options,limits,pdf_allowed=False)
        self.assertEqual(local.validate_selections(options,limits,pdf_allowed=True),options['selected_members'])
        for key,value in [('max_pages',True),('wall_timeout_ms',1.0)]:
            changed=copy.deepcopy(options);changed['selected_members'][0]['limits'][key]=value
            with self.assertRaises(ValueError):local.validate_selections(changed,limits,pdf_allowed=True)


class ParentAuthorityTests(unittest.TestCase):
    def test_exact_whole_parent_and_finite_119_22_1_additions(self):
        result=subprocess.run(['git','ls-tree','-rz','--full-tree',PARENT,'--',*history.SOURCE_ROOTS],cwd=history.ROOT,capture_output=True,check=True)
        sources={}
        for record in result.stdout.split(b'\0'):
            if not record:continue
            metadata,name=record.split(b'\t');mode,kind,oid=metadata.decode().split();name=name.decode();raw=history.v1.git_bytes(PARENT,name)
            self.assertEqual((mode,kind),('100644','blob'));self.assertEqual(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),oid)
            sources[name]=dict(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
        self.assertEqual(len(sources),97);inventories=history.git_inventories(sources);self.assertEqual(len({p['sha256'] for group in inventories.values() for p in group}),49)
        hashes={'runtime':'a9b6c8dba8000976b22097f1186e882fb43e96d2ba3d107ae7cbcbdbaac04500','collection':'5494d9831990cf0f31aed500558b0c032100268542409c3658a6aec65899faa4','predictions':'0c3e7691ac3785ea4bda436bdca1c5d6796d095b178ceeb5e0b73c50decfe3d8'}
        for kind,count in [('runtime',48),('collection',35),('predictions',36)]:
            group=reviewed.LEGACY_RUNTIMES if kind=='runtime' else reviewed.LEGACY_ARCHIVES
            value=group['legacy-l1b-b2-pre-'+kind];self.assertEqual(value['source_commit'],PARENT);self.assertEqual(value['pins'],inventories[kind]);self.assertEqual(len(value['pins']),count)
            self.assertEqual(hashlib.sha256(batch.canonical(inventories[kind])).hexdigest(),hashes[kind])
        old=history.profile_snapshot(PARENT)
        for key in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):
            for name,value in old[key].items():self.assertEqual(getattr(profiles,key)[name],value)
        additions={(('legacy-l1b-b2-pre-runtime' if r=='current-runtime' else r),a.replace('current-','legacy-l1b-b2-pre-'),p,c) for r,a,p,c in old['ALLOWED_PAIRS'] if a.startswith('current-')}
        additions|={('legacy-l1b-b2-pre-runtime','current-collection','batch-collection/1',profiles.COLLECTION_DERIVATION),('legacy-l1b-b2-pre-runtime','current-predictions',profiles.POLICY,profiles.DERIVATION)}
        preceding_pairs={p for p in reviewed.ALLOWED_PAIRS if not any(v.startswith(('legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p[:2])}
        self.assertEqual(len(additions),22);self.assertEqual(preceding_pairs,old['ALLOWED_PAIRS']|additions);self.assertEqual(len(preceding_pairs),130)
        preceding_creators=tuple(p for p in reviewed.V1_CREATOR_PROFILES if not any(v.startswith(('legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p))
        self.assertEqual(preceding_creators,old['V1_CREATOR_PROFILES']+(('legacy-l1b-b2-pre-runtime','legacy-l1b-b2-pre-predictions'),));self.assertEqual(len(preceding_creators),8)
        self.assertEqual(sum(len(x['pins']) for group in (reviewed.LEGACY_RUNTIMES,reviewed.LEGACY_ARCHIVES) for name,x in group.items() if not name.startswith(('legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))),1043)
        old_tree=ast.parse(history.v1.git_bytes(PARENT,history.REGISTRY))
        # Preserve this historical no-function-change assertion at its last
        # reviewed epoch. Later finite registries legitimately extended the
        # lookup functions; the blind-revision test checks today's full prefix.
        new_tree=ast.parse(history.v1.git_bytes('d15ad6539bf91bda912ab12b3e99c402ee7c6f1f',history.REGISTRY))
        old_functions={n.name:ast.dump(n) for n in old_tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
        new_functions={n.name:ast.dump(n) for n in new_tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
        self.assertEqual(old_functions,new_functions)
