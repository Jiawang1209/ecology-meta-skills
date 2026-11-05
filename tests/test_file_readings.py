"""B2 tiny synthetic fixtures only; no real-paper or human scientific labels."""
import copy
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest
import zipfile
from unittest.mock import patch

import test_batch_jobs as fixtures
pin, write, batch = fixtures.pin, fixtures.write, fixtures.batch
try:
    import file_readings as readings
    import batch_hostworker as host
except ImportError:
    readings = host = None


class FileReadingsTests(unittest.TestCase):
    setUp = fixtures.BatchJobsTests.setUp
    init = fixtures.BatchJobsTests.init
    claim = fixtures.BatchJobsTests.claim
    record = fixtures.BatchJobsTests.record

    def prepare(self, sources=None, kind='file_reading', limits=None):
        self.assertIsNotNone(readings, 'B2 trusted local-file reader is missing')
        sources = sources or {'source.txt':b'\xef\xbb\xbfSynthetic -1.20e-3\r\n\rblank\n'}
        for name, body in sources.items():
            (self.inputs/'inputs'/name).write_bytes(body)
        job=self.manifest['jobs'][0]
        job['source_pins']=[pin(self.inputs,'inputs/'+name,source_role='article',source_version='synthetic-v1') for name in sorted(sources)]
        job['task_kind']=kind
        if kind=='extraction':job.pop('requested_artifact_types',None)
        plan=readings.reader_plan(job['source_pins'])
        if limits:
            for entry in plan:entry['limits'].update(limits)
        self.init(runtime={'reader_options':{'file_readings':{'one':plan}}})
        self.c=self.claim();self.worker=self.run/self.c['worker_directory']
        self.payload=self.worker/'payload.json'
        return self.c

    def raw(self):
        return host.run_payload(self.payload)

    def finish(self, artifact, **kw):
        return host.finalize_return(self.run,'one',artifact,**kw)

    def test_pdf_default_and_exact_legacy_unsupported_remain_distinct(self):
        source=self.inputs/'inputs/source.pdf';source.write_bytes(b'%PDF synthetic')
        p=pin(self.inputs,'inputs/source.pdf');entry=readings.reader_plan([p])[0]
        self.assertEqual(entry['format_reader'],'pdf-layout-lines@1')
        old=dict(source_pin=p,format='unsupported',format_reader='unsupported@1',options={},limits=dict(max_bytes=33554432))
        self.assertEqual(readings.validate_plan([old],[p]),[old])
        self.assertEqual(readings.parse_file(source,old),dict(format='unsupported',status='unsupported',complete=False,scope=[],error=dict(code='unsupported_format',message='No trusted reader for source extension')))
        import direct_pdf_reader
        with self.assertRaises(direct_pdf_reader.PdfBindingError):readings.parse_file(source,entry,runtime={'worker_projection':'trusted_scripts_only'})
        for mutate in (lambda x:x.update(format_reader='pdf-layout-lines@1'),lambda x:x['limits'].update(max_lines=1),lambda x:x['options'].update(encoding='UTF-8')):
            x=copy.deepcopy(old);mutate(x)
            with self.assertRaises(ValueError):readings.validate_plan([x],[p])

    def prepare_fake_pdf(self, *, textful=False):
        import os
        import test_direct_pdf_reader as fake
        directory=self.root/'pdf-bin';directory.mkdir()
        fake.DirectPdfReaderTests.tools(None,directory,pages=['Cover i\n','Café -1.20e-3 printed 7\n','end\n'] if textful else None)
        env=patch.dict(os.environ,PATH=str(directory));env.start();self.addCleanup(env.stop)
        fake.controlled_versions(self,directory)
        self.prepare({'source.pdf':b'%PDF synthetic'})

    def pdf_note(self, raw):
        data=batch.load(raw);page=data['documents'][0]['raw_parse']['pages'][1];text=page['lines'][0]['text'];a=text.index('-1.20e-3')
        return dict(note_id='N1',context=dict(paper_id='paper',study=None,group=None,timepoint=None,outcome=None,stratum=None),field='unclassified printed value',origin='raw_observation',value_status='source_lexical',lexical='-1.20e-3',evidence=dict(source_sha256=data['binding']['source_pins'][0]['sha256'],locator=dict(kind='pdf_page_line',physical_page=2,line_number=1),quote=text,quote_span=[0,len(text)],token_span=[a,a+8]),role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),questions=['Statistical meaning unknown'],review=dict(status='ai_unreviewed',human_reviewed=False),analysis_ready=False)

    def test_pdf_raw_notes_flat_spans_partial_coverage_and_runtime_binding(self):
        self.prepare_fake_pdf();raw=self.raw();data=batch.load(raw)
        self.assertEqual(data['runtime']['direct_pdf_execution'],self.c['runtime']['direct_pdf_execution'])
        report=readings.validate_file_readings(raw);self.assertFalse(report['all_sources_read'])
        note=self.pdf_note(raw);notes=readings.write_semantic_notes(raw,[note],self.coverage(raw),self.worker/'output/semantic-notes.json')
        self.assertTrue(readings.validate_semantic_notes(notes)['notes_source_spans_verified'])
        original=notes.read_bytes();value=batch.load(notes)
        for change in (dict(physical_page=7),dict(physical_page=-1),dict(line_number=999),dict(extra={'nested':'text'})):
            changed=copy.deepcopy(value);changed['records'][0]['evidence']['locator'].update(change);notes.write_bytes(batch.canonical(changed))
            with self.assertRaises(ValueError):readings.validate_semantic_notes(notes)
        notes.write_bytes(original);result=self.finish(notes)
        self.assertEqual(result['job_status'],'needs_input');self.assertEqual(result['source_coverage'][0]['read_status'],'unread');self.record(self.c,result)
        self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_pdf_textful_read_can_succeed_for_raw_and_critical_replay_never_publishes(self):
        import direct_pdf_reader as pdf
        self.prepare_fake_pdf(textful=True)
        with patch.object(pdf,'read_pdf',side_effect=pdf.PdfCleanupError()),self.assertRaises(pdf.PdfCleanupError):self.raw()
        self.assertFalse((self.worker/'output/raw').exists())
        original=pdf.read_pdf;calls=[]
        def fail_replay(*args,**kw):
            calls.append(1)
            if len(calls)==2:raise pdf.PdfCleanupError()
            return original(*args,**kw)
        with patch.object(pdf,'read_pdf',side_effect=fail_replay),self.assertRaises(pdf.PdfCleanupError):self.raw()
        self.assertEqual(len(calls),2);self.assertFalse((self.worker/'output/raw').exists())
        raw=self.raw();before=raw.read_bytes()
        with patch.object(pdf,'read_pdf',side_effect=pdf.PdfCleanupError()),self.assertRaises(pdf.PdfCleanupError):readings.validate_file_readings(raw)
        self.assertEqual(raw.read_bytes(),before);self.assertEqual(self.finish(raw)['job_status'],'succeeded')

    def test_pdf_job_count_bytes_and_wall_preflight(self):
        p=dict(path='inputs/source.pdf',sha256='0'*64,bytes=1)
        for pins in ([dict(p,path='inputs/'+str(i)+'.pdf') for i in range(33)],[dict(p,path='inputs/'+str(i)+'.pdf',bytes=134217728) for i in range(5)]):
            with self.assertRaises(ValueError):readings.validate_plan(readings.reader_plan(pins),pins)
        pins=[dict(p,path='inputs/'+str(i)+'.pdf') for i in range(7)];plan=readings.reader_plan(pins)
        for e in plan:e['limits']['wall_timeout_ms']=600000
        with self.assertRaises(ValueError):readings.validate_plan(plan,pins)

    def _typed_pdf_notes_fixture(self, *, mixed=False):
        import os
        import test_direct_pdf_reader as fake
        directory=self.root/'typed-pdf-bin';directory.mkdir()
        fake.DirectPdfReaderTests.tools(None,directory,pages=['Café -1.20e-3\n'],info='Pages: 1\n')
        env=patch.dict(os.environ,PATH=str(directory));env.start();self.addCleanup(env.stop)
        fake.controlled_versions(self,directory)
        body=b'Shared -1.20e-3\n'
        self.prepare({'a.pdf':body,'b.txt':body} if mixed else {'a.pdf':body},limits={'max_pages':1} if not mixed else None)
        raw=self.raw();data=batch.load(raw)
        document=next(d for d in data['documents'] if d['raw_parse']['format']=='pdf')
        text=document['raw_parse']['pages'][0]['lines'][0]['text'];a=text.index('-1.20e-3')
        note=dict(note_id='N1',context=dict(paper_id=data['binding']['paper_id'],study=None,group=None,timepoint=None,outcome=None,stratum=None),field='unclassified printed value',origin='raw_observation',value_status='source_lexical',lexical='-1.20e-3',evidence=dict(source_sha256=document['source_pin']['sha256'],locator=dict(kind='pdf_page_line',physical_page=1,line_number=1),quote=text,quote_span=[0,len(text)],token_span=[a,a+8]),role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),questions=['Statistical meaning unknown'],review=dict(status='ai_unreviewed',human_reviewed=False),analysis_ready=False)
        coverage=[]
        for sha in dict.fromkeys(d['source_pin']['sha256'] for d in data['documents']):
            locators=[loc for d in data['documents'] if d['source_pin']['sha256']==sha for loc,text in readings._channels(d['raw_parse'])]
            coverage.append(dict(source_sha256=sha,searched_locators=locators,target_scope='Owned synthetic physical channels',gaps=['Human classification pending'],questions=['Role unresolved']))
        notes=readings.write_semantic_notes(raw,[note],coverage,self.worker/'output/semantic-notes.json')
        self.assertTrue(readings.validate_file_readings(raw)['raw_parse_verified'])
        self.assertTrue(readings.validate_semantic_notes(notes)['notes_source_spans_verified'])
        return raw,notes

    def test_pdf_raw_replay_rejects_json_numeric_and_boolean_aliases(self):
        raw,notes=self._typed_pdf_notes_fixture();original=batch._pins(notes.parent)
        paths=[(('physical_page_count',),1.0),(('physical_page_count',),True),(('pages',0,'physical_page'),1.0),(('pages',0,'physical_page'),True),(('pages',0,'lines',0,'line_number'),1.0),(('pages',0,'lines',0,'line_number'),True),(('complete',),1),(('complete',),1.0),(('review','human_reviewed'),0),(('review','human_reviewed'),0.0)]
        parsed=batch.load(raw)['documents'][0]['raw_parse']
        paths += [(('limits',key),float(value)) for key,value in parsed['limits'].items()]
        paths.append((('limits','max_pages'),True))
        for index,(keys,value) in enumerate(paths):
            with self.subTest(field=keys,type=type(value).__name__):
                copy_root=self.root/('typed-raw-'+str(index));shutil.copytree(raw.parent,copy_root)
                path=copy_root/raw.name;data=batch.load(path);target=data['documents'][0]['raw_parse']
                for key in keys[:-1]:target=target[key]
                target[keys[-1]]=value;write(path,data)
                with self.assertRaisesRegex(ValueError,'^Raw parse differs from trusted replay$'):readings.validate_file_readings(path)
        self.assertEqual(original,batch._pins(notes.parent))
        self.assertTrue(readings.validate_semantic_notes(notes)['notes_source_spans_verified'])

    def test_pdf_note_and_coverage_locators_reject_float_and_bool_aliases(self):
        raw,notes=self._typed_pdf_notes_fixture();original=batch._pins(notes.parent)
        for index,(section,key,value) in enumerate((section,key,value) for section in ('evidence','coverage') for key in ('physical_page','line_number') for value in (1.0,True)):
            with self.subTest(section=section,key=key,type=type(value).__name__):
                copy_root=self.root/('typed-note-'+str(index));shutil.copytree(notes.parent,copy_root)
                path=copy_root/notes.name;data=batch.load(path)
                locator=data['records'][0]['evidence']['locator'] if section=='evidence' else data['coverage_notes'][0]['searched_locators'][0]
                locator[key]=value;write(path,data)
                message='^Note locator does not resolve uniquely$' if section=='evidence' else '^Coverage locator differs$'
                with self.assertRaisesRegex(ValueError,message):readings.validate_semantic_notes(path)
        self.assertEqual(original,batch._pins(notes.parent))
        self.assertTrue(readings.validate_semantic_notes(notes)['notes_source_spans_verified'])

    def test_same_sha_pdf_and_txt_locators_follow_trusted_channel_kind(self):
        raw,notes=self._typed_pdf_notes_fixture(mixed=True);data=batch.load(raw)
        self.assertEqual(len({d['source_pin']['sha256'] for d in data['documents']}),1)
        original=batch._pins(notes.parent);copy_root=self.root/'typed-mixed';shutil.copytree(notes.parent,copy_root)
        path=copy_root/notes.name;value=batch.load(path)
        txt=next(d for d in data['documents'] if d['raw_parse']['format']=='txt')['raw_parse']['lines'][0]
        text=txt['text'];a=text.index('-1.20e-3')
        value['records'][0]['evidence'].update(locator=dict(kind='txt_line',line=1.0),quote=text,quote_span=[0,len(text)],token_span=[a,a+8])
        for loc in value['coverage_notes'][0]['searched_locators']:
            if loc['kind']=='txt_line':loc['line']=float(loc['line'])
        write(path,value)
        # This delta preserves the pre-existing TXT comparison contract even
        # when the same source SHA also has a separately typed PDF channel.
        self.assertTrue(readings.validate_semantic_notes(path)['notes_source_spans_verified'])
        for section in ('evidence','coverage'):
            with self.subTest(section=section):
                changed=copy.deepcopy(batch.load(notes))
                if section=='evidence':changed['records'][0]['evidence']['locator']['physical_page']=1.0
                else:changed['coverage_notes'][0]['searched_locators'][0]['physical_page']=1.0
                write(path,changed)
                message='^Note locator does not resolve uniquely$' if section=='evidence' else '^Coverage locator differs$'
                with self.assertRaisesRegex(ValueError,message):readings.validate_semantic_notes(path)
        self.assertEqual(original,batch._pins(notes.parent))

    def test_direct_files_no_registry_complete_replay_and_claim_acceptance(self):
        self.prepare();raw=self.raw();data=batch.load(raw)
        self.assertEqual(data['schema_version'],'file-readings/1')
        self.assertNotIn('supplement_version',json.dumps(data))
        report=readings.validate_file_readings(raw)
        self.assertTrue(report['validated']);self.assertTrue(report['raw_parse_verified'])
        self.assertFalse(report['binding_verified_against_claim']);self.assertFalse(report['analysis_ready'])
        lines=data['documents'][0]['raw_parse']['lines']
        self.assertEqual(lines[0],dict(line=1,byte_start=3,byte_end=21,terminator='CRLF',text='Synthetic -1.20e-3',locator={'kind':'txt_line','line':1}))
        result=self.finish(raw)
        self.assertEqual(result['job_status'],'succeeded')
        self.assertEqual(result['source_coverage'],[dict(path='inputs/source.txt',read_status='read',target_data_presence='unknown')])
        self.assertEqual(result['runtime'],self.c['runtime'])
        self.record(self.c,result);self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_portable_source_protocol_and_runtime_without_originals(self):
        self.prepare();raw=self.raw();result=self.finish(raw);self.record(self.c,result)
        moved=self.root/'moved';shutil.copytree(self.run,moved);shutil.rmtree(self.inputs);shutil.rmtree(self.run)
        with patch('socket.create_connection',side_effect=AssertionError('network forbidden')):
            self.assertTrue(batch.validate_run(moved)['validated'])
        self.assertTrue(readings.validate_file_readings(moved/raw.relative_to(self.run))['validated'])

    def test_payload_exact_allowlist_hash_projection_and_no_main_claim_access(self):
        self.prepare()
        self.assertTrue(host.validate_payload(self.payload)['validated'])
        path=self.worker/'extra-reference.txt';path.write_text('synthetic forbidden')
        with self.assertRaises(ValueError):host.validate_payload(self.payload)
        path.unlink();data=batch.load(self.payload);data['runtime']['worker_projection']='full';self.payload.write_bytes(batch.canonical(data))
        with self.assertRaises(ValueError):host.validate_payload(self.payload)

    def test_raw_tampering_parse_reader_options_limits_source_and_binding(self):
        self.prepare();raw=self.raw();original=raw.read_bytes();data=batch.load(raw)
        variants=[]
        for mutate in (lambda d:d['documents'][0]['raw_parse']['lines'][0].update(text='forged'),
                       lambda d:d['reader_plan'][0].update(format_reader='invented'),
                       lambda d:d['reader_plan'][0]['limits'].update(max_bytes=1),
                       lambda d:d['binding'].update(job_id='other'),
                       lambda d:d.update(analysis_ready=True),
                       lambda d:d['review'].update(human_reviewed=True)):
            v=copy.deepcopy(data);mutate(v);variants.append(v)
        for v in variants:
            raw.write_bytes(batch.canonical(v))
            with self.assertRaises(ValueError):self.finish(raw)
        raw.write_bytes(original)
        source=raw.parent/data['documents'][0]['copied_source_path'];source.write_bytes(b'forged')
        with self.assertRaises(ValueError):self.finish(raw)

    def test_missing_extra_symlink_and_copied_protocol_rejected(self):
        self.prepare();raw=self.raw();extra=raw.parent/'draft.txt';extra.write_text('draft')
        with self.assertRaises(ValueError):self.finish(raw)
        extra.unlink();data=batch.load(raw);path=raw.parent/data['documents'][0]['copied_source_path'];body=path.read_bytes();path.unlink()
        with self.assertRaises(ValueError):self.finish(raw)
        path.symlink_to(self.worker/'inputs/source.txt')
        with self.assertRaises(ValueError):self.finish(raw)
        path.unlink();path.write_bytes(body);(raw.parent/'protocol.json').write_text('{}')
        with self.assertRaises(ValueError):self.finish(raw)

    def test_extraction_contract_cannot_succeed_from_raw_metadata_or_notes(self):
        self.prepare(kind='extraction');raw=self.raw();result=self.finish(raw)
        self.assertEqual(result['job_status'],'partial');self.assertTrue(result['failures'])
        result['job_status']='succeeded';result['failures']=[]
        with self.assertRaises(ValueError):self.record(self.c,result)

    def test_error_replay_is_integrity_valid_but_never_read_or_success(self):
        self.prepare({'invalid.txt':b'\xff','unknown.zzz':b'%PDF-synthetic'})
        raw=self.raw();report=readings.validate_file_readings(raw)
        self.assertTrue(report['validated']);self.assertFalse(report['all_sources_read'])
        result=self.finish(raw);self.assertEqual(result['job_status'],'needs_input')
        self.assertNotIn('read',[s['read_status'] for s in result['source_coverage']])
        result['source_coverage'][0]['read_status']='read'
        with self.assertRaises(ValueError):self.record(self.c,result)

    def test_csv_tsv_reuse_physical_reader_and_bound_config(self):
        self.prepare({'a.csv':b'label,value\nA,"-1.2e-3"\n','b.tsv':b'x\ty\nA\t001\n'})
        raw=self.raw();data=batch.load(raw)
        self.assertEqual(data['documents'][0]['raw_parse']['records'][1]['cells'][1]['text'],'-1.2e-3')
        self.assertTrue(readings.validate_file_readings(raw)['all_sources_read'])
        payload=batch.load(self.payload);payload['runtime']['options']['value']['file_readings']['one'][0]['options']['delimiter']=';'
        self.payload.write_bytes(batch.canonical(payload))
        with self.assertRaises(ValueError):host.validate_payload(self.payload)

    def test_txt_utf8_bom_empty_newline_and_byte_budgets(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        for body, expected in [(b'',[]),(b'\n',[('',0,0,'LF')]),('微\r\nx'.encode(),[('微',0,3,'CRLF'),('x',5,6,'')])]:
            p=self.root/'text.txt';p.write_bytes(body)
            plan=readings.reader_plan([pin(self.root,'text.txt')])[0]
            parsed=readings.parse_file(p,plan)
            self.assertEqual([(v['text'],v['byte_start'],v['byte_end'],v['terminator']) for v in parsed['lines']],expected)
        p.write_bytes(b'12345');plan['limits']['max_line_bytes']=4
        self.assertEqual(readings.parse_file(p,plan)['status'],'read_error')

    def test_jats_external_doctype_no_network_normalized_stable_channels(self):
        self.prepare({'article.xml':b'<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE article SYSTEM "https://invalid.example/not-read.dtd"><article><body><p>A &amp; B -1.2e-3 <italic>x</italic> tail</p><table><tr><td>42</td></tr></table></body></article>'})
        with patch('socket.create_connection',side_effect=AssertionError('must not fetch DTD')):
            raw=self.raw();self.assertTrue(readings.validate_file_readings(raw)['validated'])
        channels=batch.load(raw)['documents'][0]['raw_parse']['channels']
        self.assertEqual(channels[0]['text'],'A & B -1.2e-3 x tail')
        self.assertEqual(channels[0]['locator']['element_path'],'/article[1]/body[1]/p[1]')
        self.assertEqual(channels[1]['text'],'42')

    def test_xml_internal_entity_unknown_encoding_and_all_budgets_rejected(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        p=self.root/'x.xml'
        bad=[b'<!DOCTYPE article [<!ENTITY x "123">]><article><p>&x;</p></article>',
             b'<!DOCTYPE article SYSTEM "https://invalid.example/not-read.dtd"><article><p>&custom;</p></article>',
             b'<article><p>&custom;</p></article>',b'<?xml version="1.0" encoding="ISO-8859-1"?><article/>',
             b'<article><p></article>']
        for body in bad:
            p.write_bytes(body);plan=readings.reader_plan([pin(self.root,'x.xml')])[0]
            self.assertEqual(readings.parse_file(p,plan)['status'],'read_error')
        p.write_bytes(b'<article a="a"><p>abcdef</p></article>')
        for key in ('max_bytes','max_nodes','max_depth','max_attributes','max_text_bytes','max_events'):
            plan=readings.reader_plan([pin(self.root,'x.xml')])[0];plan['limits'][key]=1
            if key=='max_attributes':p.write_bytes(b'<article a="a" b="b"><p>abcdef</p></article>')
            self.assertEqual(readings.parse_file(p,plan)['status'],'read_error',key)

    def test_xml_unknown_named_entities_in_real_attributes_rejected(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        p=self.root/'attribute.xml'
        for entity in ('custom','名','α'):
            with self.subTest(entity=entity):
                p.write_bytes(('<!DOCTYPE article SYSTEM "https://invalid.example/no.dtd"><article unknown="&'+entity+';"><p>x</p></article>').encode())
                plan=readings.reader_plan([pin(self.root,'attribute.xml')])[0]
                self.assertEqual(readings.parse_file(p,plan)['status'],'read_error')
        # Unknown entity in a nested, unexported element is still unsafe input.
        p.write_bytes(b'<!DOCTYPE article SYSTEM "https://invalid.example/no.dtd"><article><unexported ok=">" unknown=\'&custom;\'/><p>x</p></article>')
        plan=readings.reader_plan([pin(self.root,'attribute.xml')])[0]
        self.assertEqual(readings.parse_file(p,plan)['status'],'read_error')

    def test_xml_attribute_guard_preserves_literal_regions_and_legal_refs(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        p=self.root/'attribute.xml'
        for declaration in ('<!DOCTYPE article SYSTEM "https://invalid.example/&custom;.dtd">', '<!DOCTYPE article PUBLIC "-//Synthetic//DTD Article Test//EN" "https://invalid.example/&custom;.dtd">'):
            body=(declaration+'<?example attribute="&custom;"?><article 属性="&amp; &lt; &gt; &apos; &quot; &#65; &#x3B1; &#38;custom; &#x26;名; >" escaped="&amp;custom;"><!-- literal &custom; <x a=\'&名;\'> --><p><![CDATA[literal &custom; <x a="&名;">]]> &amp; &#x3B1;</p></article>').encode()
            p.write_bytes(body);plan=readings.reader_plan([pin(self.root,'attribute.xml')])[0]
            with patch('socket.create_connection',side_effect=AssertionError('external DTD must not fetch')):
                parsed=readings.parse_file(p,plan)
            self.assertEqual(parsed['status'],'read',parsed)
            self.assertEqual(parsed['channels'][0]['text'],'literal &custom; <x a="&名;"> & α')

    def test_xml_unknown_attribute_end_to_end_error_graph_needs_input(self):
        self.prepare({'article.xml':b'<!DOCTYPE article SYSTEM "https://invalid.example/no.dtd"><article unknown="&custom;"><p>x</p></article>'})
        raw=self.raw();report=readings.validate_file_readings(raw)
        self.assertTrue(report['validated']);self.assertFalse(report['all_sources_read'])
        self.assertEqual(report['documents'][0]['raw_parse']['status'],'read_error')
        result=self.finish(raw);self.assertEqual(result['job_status'],'needs_input')
        self.assertEqual(result['source_coverage'][0]['read_status'],'failed')
        forged=copy.deepcopy(result);forged.update(job_status='succeeded',failures=[])
        with self.assertRaises(ValueError):self.record(self.c,forged)
        self.record(self.c,result);self.assertTrue(batch.validate_run(self.run)['validated'])

    def docx(self, opaque=b'opaque'):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml','<Types/>')
            z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Synthetic 42</w:t></w:r></w:p></w:body></w:document>')
            z.writestr('opaque.bin',opaque)
        return buffer.getvalue()

    def test_docx_strict_all_member_before_legacy_reader(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        p=self.root/'a.docx';p.write_bytes(self.docx());plan=readings.reader_plan([pin(self.root,'a.docx')])[0]
        self.assertEqual(readings.parse_file(p,plan)['status'],'read')
        data=bytearray(self.docx());central=data.index(b'PK\x01\x02',data.index(b'opaque.bin')+10)
        # Forge opaque payload size in both headers, so ZipFile alone can cap the output.
        with zipfile.ZipFile(io.BytesIO(data)) as z:entry=z.getinfo('opaque.bin');offset=entry.header_offset
        idx=data.rindex(b'PK\x01\x02');struct.pack_into('<I',data,offset+22,1);struct.pack_into('<I',data,idx+24,1)
        p.write_bytes(data)
        with patch('attachment_readers.read_docx',side_effect=AssertionError('legacy called before strict checks')):
            self.assertEqual(readings.parse_file(p,plan)['status'],'read_error')

    def note(self, raw):
        data=batch.load(raw);line=data['documents'][0]['raw_parse']['lines'][0];text=line['text'];a=text.index('-1.20e-3')
        return dict(note_id='N1',context=dict(paper_id='paper',study=None,group=None,timepoint=None,outcome=None,stratum=None),field='unclassified printed value',origin='raw_observation',value_status='source_lexical',lexical='-1.20e-3',evidence=dict(source_sha256=data['binding']['source_pins'][0]['sha256'],locator=line['locator'],quote=text,quote_span=[0,len(text)],token_span=[a,a+8]),role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),questions=['Statistical meaning unknown'],review=dict(status='ai_unreviewed',human_reviewed=False),analysis_ready=False)

    def coverage(self, raw):
        return [dict(source_sha256=d['source_pin']['sha256'],searched_locators=[loc for loc,text in readings._channels(d['raw_parse'])],target_scope='Synthetic source-bound field search, scientific meaning unresolved',gaps=['Human classification pending'],questions=['Role and n unresolved']) for d in batch.load(raw)['documents']]

    def test_notes_are_separate_unreviewed_source_exact_and_preserve_origin(self):
        self.prepare();raw=self.raw();before=raw.read_bytes();notes=readings.write_semantic_notes(raw,[self.note(raw)],self.coverage(raw),self.worker/'output/semantic-notes.json')
        self.assertEqual(before,raw.read_bytes())
        report=readings.validate_semantic_notes(notes)
        self.assertTrue(report['notes_source_spans_verified']);self.assertFalse(report['notes_semantics_verified'])
        self.assertEqual(batch.load(notes)['records'][0]['origin'],'raw_observation')
        result=self.finish(notes);self.record(self.c,result);self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_notes_forged_quote_locator_token_crop_approval_and_unknown_rejected(self):
        self.prepare();raw=self.raw();note=self.note(raw)
        mutations=[lambda n:n['evidence'].update(quote='forged'),lambda n:n['evidence'].update(locator={'kind':'txt_line','line':999}),lambda n:n['evidence'].update(source_sha256='0'*64),lambda n:n.update(lexical='1.20e-3',evidence={**n['evidence'],'token_span':[11,18]}),lambda n:n['review'].update(human_reviewed=True),lambda n:n.update(analysis_ready=True),lambda n:n.update(questions=[]),lambda n:n.update(n={**n['n'],'lexical':'7','evidence_note_id':'absent'})]
        for mutate in mutations:
            n=copy.deepcopy(note);mutate(n)
            with self.assertRaises(ValueError):readings.write_semantic_notes(raw,[n],self.coverage(raw),self.worker/'output/semantic-notes.json')
            self.assertFalse((self.worker/'output/semantic-notes.json').exists())

    def test_runtime_plan_binding_before_claim_missing_and_cross_job_rejected(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        self.manifest['jobs'][0]['task_kind']='file_reading'
        with self.assertRaises(ValueError):self.init()

    def test_xlsx_existing_physical_locator_used_in_notes(self):
        import test_xlsx_reader as xlsx_fixture
        self.prepare({'book.xlsx':xlsx_fixture.workbook()});raw=self.raw();data=batch.load(raw)
        parsed=data['documents'][0]['raw_parse'];cell=parsed['sheets'][0]['rows'][0]['cells'][0]
        self.assertIn((cell['locator'],'12'),readings._channels(parsed))
        self.assertTrue(readings.validate_file_readings(raw)['all_sources_read'])

    def test_reader_plan_invalid_before_initialization_not_after_work(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        self.manifest['jobs'][0]['task_kind']='file_reading'
        plan=readings.reader_plan(self.manifest['jobs'][0]['source_pins']);plan[0]['limits']['max_bytes']=True
        with self.assertRaises(ValueError):self.init(runtime={'reader_options':{'file_readings':{'one':plan}}})
        self.assertFalse(self.run.exists())

    def test_nested_xml_export_amplification_is_budgeted(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        p=self.root/'x.xml';p.write_bytes(b'<article><caption><p>abcdef</p></caption></article>')
        entry=readings.reader_plan([pin(self.root,'x.xml')])[0];entry['limits']['max_text_bytes']=8
        self.assertEqual(readings.parse_file(p,entry)['status'],'read_error')

    def test_two_job_plan_projection_and_synthetic_interruption_recovery(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        first=self.manifest['jobs'][0];first['task_kind']='file_reading'
        second=copy.deepcopy(first);second['job_id']='two';self.manifest['jobs'].append(second)
        plan=readings.reader_plan(first['source_pins']);self.init(runtime={'reader_options':{'file_readings':{'one':plan,'two':plan}}})
        self.c=self.claim();self.worker=self.run/self.c['worker_directory'];self.payload=self.worker/'payload.json'
        self.assertEqual(set(batch.load(self.payload)['runtime']['options']['value']['file_readings']),{'one'})
        raw=self.raw();result=self.finish(raw);self.record(self.c,result)
        interrupted=self.claim('two')
        batch.recover_job(self.run,'two',batch.summarize_run(self.run)['head'],reason='SYNTHETIC injected interruption; no actual source failure')
        self.assertEqual(batch.summarize_run(self.run)['jobs'][1]['status'],'queued')
        again=self.claim('two');self.assertNotEqual(interrupted['attempt_id'],again['attempt_id'])
        raw2=host.run_payload(self.run/again['worker_directory']/'payload.json')
        result=host.finalize_return(self.run,'two',raw2)
        batch.record_attempt(self.run,result,self.run/again['result_directory'],expected_head=batch.summarize_run(self.run)['head'])
        self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_docx_partial_scope_stays_unread_and_not_narrow_success(self):
        body=io.BytesIO(self.docx())
        with zipfile.ZipFile(body,'a') as z:z.writestr('word/header1.xml','<header/>')
        self.prepare({'doc.docx':body.getvalue()});raw=self.raw();result=self.finish(raw)
        self.assertEqual(result['job_status'],'needs_input')
        self.assertEqual(result['source_coverage'][0]['read_status'],'unread')

    def test_notes_require_exact_coverage_set_and_boolean_review_flags(self):
        self.prepare();raw=self.raw();note=self.note(raw)
        with self.assertRaises(ValueError):readings.write_semantic_notes(raw,[note],[],self.worker/'output/semantic-notes.json')
        note['review']['human_reviewed']=0
        with self.assertRaises(ValueError):readings.write_semantic_notes(raw,[note],self.coverage(raw),self.worker/'output/semantic-notes.json')

    def test_payload_projection_has_no_sibling_source_protocol_or_reference(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        first=self.manifest['jobs'][0];first['task_kind']='file_reading'
        second=copy.deepcopy(first);second['job_id']='OTHER_PAPER_SECRET_MARKER';second['paper_id']='SIBLING_PAPER_MARKER'
        (self.inputs/'inputs/SIBLING_PRIVATE_SOURCE.txt').write_text('other synthetic source')
        second['source_pins']=[pin(self.inputs,'inputs/SIBLING_PRIVATE_SOURCE.txt',source_role='article')]
        write(self.inputs/'sibling-protocol.json',dict(schema_version='worker-protocol/1',paper_id=second['paper_id'],version='v1',target={'description':'other synthetic target'}))
        second['protocol_pin']=pin(self.inputs,'sibling-protocol.json',version='v1');self.manifest['jobs'].append(second)
        self.init(runtime={'reader_options':{'unused_other_paper_context':{'reference':'MAIN_ONLY_REFERENCE_MARKER'},'file_readings':{j['job_id']:readings.reader_plan(j['source_pins']) for j in self.manifest['jobs']}}})
        claim=self.claim();worker=self.run/claim['worker_directory'];payload=(worker/'payload.json').read_text()
        for marker in ('OTHER_PAPER_SECRET_MARKER','SIBLING_PAPER_MARKER','SIBLING_PRIVATE_SOURCE','unused_other_paper_context','MAIN_ONLY_REFERENCE_MARKER','references/','examples/','benchmarks/'):
            self.assertNotIn(marker,payload);self.assertNotIn(marker,'\n'.join(batch._files(worker)))

    def test_no_site_worker_script_and_cli_run_on_frozen_runtime(self):
        self.prepare();script=self.worker/'runtime/skill/scripts/batch_hostworker.py'
        process=subprocess.run([sys.executable,'-B','-S',str(script),'read',str(self.payload)],capture_output=True,text=True)
        self.assertEqual(process.returncode,0,process.stderr)
        raw=Path(json.loads(process.stdout));result=self.finish(raw);self.record(self.c,result)
        self.assertFalse(list(self.run.rglob('__pycache__')))

    def test_notes_claimed_null_unknown_values_and_n_ambiguity_consistent(self):
        self.prepare();raw=self.raw();base=self.note(raw)
        base['context']={key:('paper' if key=='paper_id' else 'AI unreviewed context') for key in base['context']}
        base['role']=dict(value='unclassified',status='ai_claimed');base['unit']=dict(value='unclassified',status='ai_claimed')
        variants=[]
        for mutate in (lambda n:n['role'].update(value=None),lambda n:n['unit'].update(value=None),lambda n:n['n'].update(status='ai_claimed'),lambda n:n['n'].update(counting_unit='plots'),lambda n:n['n'].update(tier='design_n'),lambda n:n.update(n=dict(lexical=n['lexical'],counting_unit=None,tier='unknown',status='ai_claimed',evidence_note_id='N1'),questions=[])):
            value=copy.deepcopy(base);mutate(value);variants.append(value)
        out=self.worker/'output/semantic-notes.json'
        for index,note in enumerate(variants):
            with self.subTest(case=index):
                try:
                    with self.assertRaises(ValueError):readings.write_semantic_notes(raw,[note],self.coverage(raw),out)
                finally:out.unlink(missing_ok=True)

    def test_cropped_quote_cannot_hide_sign_or_exponent_outside_quote(self):
        self.prepare();raw=self.raw();note=self.note(raw)
        for a,b in ((11,18),(10,15),(15,18)):
            value=copy.deepcopy(note);physical=note['evidence']['quote'];value['lexical']=physical[a:b]
            value['evidence'].update(quote=physical[a:b],quote_span=[a,b],token_span=[a,b])
            with self.assertRaises(ValueError):readings.write_semantic_notes(raw,[value],self.coverage(raw),self.worker/'output/semantic-notes.json')

    def test_active_output_publication_between_state_scans_is_not_orphan(self):
        self.prepare();original=batch._files;published=[]
        def publish_at_run_scan(root,*args,**kwargs):
            if Path(root)==self.run and not published:
                output=self.worker/'output';output.mkdir(exist_ok=True)
                (output/'in-progress-untrusted-draft.txt').write_text('SYNTHETIC async publication')
                published.append(True)
            return original(root,*args,**kwargs)
        with patch.object(batch,'_files',side_effect=publish_at_run_scan):
            try:report=batch.summarize_run(self.run)
            except batch.BatchError as exc:self.fail('Normal active publication must not invalidate immutable run state: '+str(exc))
        self.assertEqual(report['jobs'][0]['status'],'running');self.assertTrue(published)
        # It is untrusted active output, and cannot be accepted as a typed artifact.
        with self.assertRaises(ValueError):self.finish(self.worker/'output/in-progress-untrusted-draft.txt')
        (self.worker/'output/in-progress-untrusted-draft.txt').unlink()
        raw=self.raw();result=self.finish(raw);self.record(self.c,result)
        (self.worker/'output/late-unpinned.txt').write_text('late synthetic extra')
        with self.assertRaises(ValueError):batch.validate_run(self.run)

    def test_active_state_never_traverses_output_but_still_checks_inputs(self):
        self.prepare();output=self.worker/'output';output.mkdir()
        (output/'untrusted-link').symlink_to(self.inputs/'protocol.json')
        try:report=batch.summarize_run(self.run)
        except batch.BatchError as exc:self.fail('Untrusted active output must not be traversed by state reconstruction: '+str(exc))
        self.assertEqual(report['jobs'][0]['status'],'running')
        with self.assertRaises(ValueError):host.validate_payload(self.payload)
        (output/'untrusted-link').unlink()
        (self.worker/'inputs/source.txt').write_text('tampered pinned input')
        with self.assertRaises(ValueError):batch.summarize_run(self.run)

    def test_b2_source_revision_rejects_before_stage_or_history_and_preserves_run(self):
        self.prepare();raw=self.raw();self.record(self.c,self.finish(raw))
        replacement=copy.deepcopy(self.manifest['jobs'][0]);replacement['revision']=2
        (self.inputs/'inputs/source.txt').write_bytes(b'Synthetic replacement bytes.\n')
        replacement['source_pins']=[pin(self.inputs,'inputs/source.txt',source_role='article',source_version='synthetic-v2')]
        before=batch._pins(self.run);head=batch.summarize_run(self.run)['head']
        with patch.object(batch,'_stage_job',wraps=batch._stage_job) as stage, patch.object(batch,'_append',wraps=batch._append) as append:
            with self.assertRaisesRegex(batch.BatchError,'requires a new linked run') as rejected:
                batch.revise_job(self.run,'one',replacement,head,input_root=self.inputs,reason='SYNTHETIC replacement source')
            stage.assert_not_called();append.assert_not_called()
            self.assertEqual(rejected.exception.detail['stage'],'reader_plan')
        self.assertEqual(before,batch._pins(self.run));self.assertEqual(head,batch.summarize_run(self.run)['head'])
        self.assertFalse((self.run/'jobs/one/revisions/2').exists())
        self.assertEqual(len(batch.summarize_run(self.run)['jobs'][0]['attempts']),1)
        self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_b2_compatible_revision_same_frozen_sources_still_runs(self):
        self.prepare();raw=self.raw();self.record(self.c,self.finish(raw));original=raw.read_bytes()
        replacement=copy.deepcopy(self.manifest['jobs'][0]);replacement.update(revision=2,task_scope='SYNTHETIC compatible scope wording revision')
        batch.revise_job(self.run,'one',replacement,batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='SYNTHETIC unchanged source plan')
        c=self.claim();worker=self.run/c['worker_directory'];raw2=host.run_payload(worker/'payload.json')
        result=host.finalize_return(self.run,'one',raw2);self.record(c,result)
        self.assertEqual(result['revision'],2);self.assertEqual(result['job_status'],'succeeded')
        self.assertEqual(original,raw.read_bytes());self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_legacy_b1_source_only_revision_without_file_plan_unchanged(self):
        self.init();c=self.claim();self.record(c,fixtures.BatchJobsTests.result(self,c))
        replacement=copy.deepcopy(self.manifest['jobs'][0]);replacement['revision']=2
        (self.inputs/'inputs/source.txt').write_bytes(b'Synthetic legacy B1 replacement source.\n')
        replacement['source_pins']=[pin(self.inputs,'inputs/source.txt',source_role='article',source_version='synthetic-v2')]
        batch.revise_job(self.run,'one',replacement,batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='SYNTHETIC legacy source revision')
        c2=self.claim();self.record(c2,fixtures.BatchJobsTests.result(self,c2))
        self.assertEqual(c2['revision'],2);self.assertTrue(batch.validate_run(self.run)['validated'])

    def test_old_incompatible_b2_revision_readable_but_claim_rejected_before_write(self):
        self.prepare();raw=self.raw();self.record(self.c,self.finish(raw))
        replacement=copy.deepcopy(self.manifest['jobs'][0]);replacement['revision']=2
        (self.inputs/'inputs/source.txt').write_bytes(b'Synthetic historical incompatible revision.\n')
        replacement['source_pins']=[pin(self.inputs,'inputs/source.txt',source_role='article',source_version='synthetic-v2')]
        # Model only the historical bug: bypass the new revision guard to make an
        # already-published incompatible queued revision. No old history is edited.
        with patch.object(batch,'_validate_frozen_plan',create=True):
            batch.revise_job(self.run,'one',replacement,batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='SYNTHETIC old implementation published incompatible revision')
        self.assertTrue(batch.validate_run(self.run)['validated'])
        self.assertEqual(batch.summarize_run(self.run)['jobs'][0]['revision'],2)
        before=batch._pins(self.run);head=batch.summarize_run(self.run)['head']
        with self.assertRaisesRegex(batch.BatchError,'requires a new linked run'):self.claim()
        self.assertEqual(before,batch._pins(self.run));self.assertEqual(head,batch.summarize_run(self.run)['head'])

    def test_notes_unique_channel_dedup_has_bounded_equality_work(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        class CountedLocator(dict):
            comparisons=0
            def __eq__(self, other):
                type(self).comparisons+=1
                return super().__eq__(other)
        count=1024;sha='a'*64
        cells=[dict(locator=CountedLocator(kind='delimited_cell',record=i+1,physical_cell=1),text='0') for i in range(count)]
        raw=dict(binding={'paper_id':'paper'},documents=[dict(source_pin={'sha256':sha},raw_parse=dict(format='csv',records=[dict(cells=cells)]))])
        data=dict(records=[],coverage_notes=[dict(source_sha256=sha,searched_locators=[],target_scope='SYNTHETIC index workload only',gaps=[],questions=[])])
        readings._validate_notes(data,raw)
        self.assertLess(CountedLocator.comparisons,8*count,'Unique channels must not linearly search all previously seen locator dictionaries')

    def test_notes_duplicate_identical_sources_merge_without_ambiguous_evidence(self):
        body=b'\xef\xbb\xbfSynthetic -1.20e-3\r\n\rblank\n'
        self.prepare({'a.txt':body,'b.txt':body});raw=self.raw()
        note=self.note(raw);coverage=self.coverage(raw)[:1]
        notes=readings.write_semantic_notes(raw,[note],coverage,self.worker/'output/semantic-notes.json')
        report=readings.validate_semantic_notes(notes)
        self.assertTrue(report['notes_source_spans_verified']);self.assertFalse(report['notes_semantics_verified'])

    def test_notes_channel_dedup_preserves_first_seen_resolution_order(self):
        body=b'\xef\xbb\xbfSynthetic -1.20e-3\r\n\rblank\n'
        self.prepare({'a.txt':body,'b.txt':body});raw_path=self.raw();raw=batch.load(raw_path);calls=[]
        class ObservedLocator(dict):
            def __eq__(self, other):
                calls.append(self['line']);return super().__eq__(other)
        for document in raw['documents']:
            for line in document['raw_parse']['lines']:line['locator']=ObservedLocator(line['locator'])
        coverage=self.coverage(raw_path)[:1];coverage[0]['searched_locators']=[]
        readings._validate_notes(dict(records=[self.note(raw_path)],coverage_notes=coverage),raw)
        self.assertEqual(calls,[1,2,3])

    def test_notes_same_locator_different_text_remains_ambiguous(self):
        self.assertIsNotNone(readings, 'B2 reader missing')
        body=b'Synthetic -1.20e-3;other,tail\n'
        job=self.manifest['jobs'][0];job['task_kind']='file_reading'
        for name in ('a.csv','b.csv'):(self.inputs/'inputs'/name).write_bytes(body)
        job['source_pins']=[pin(self.inputs,'inputs/'+name,source_role='article',source_version='synthetic-v1') for name in ('a.csv','b.csv')]
        plan=readings.reader_plan(job['source_pins']);plan[1]['options']['delimiter']=';'
        self.init(runtime={'reader_options':{'file_readings':{'one':plan}}});c=self.claim();worker=self.run/c['worker_directory'];raw=host.run_payload(worker/'payload.json')
        data=batch.load(raw);first=data['documents'][0]['raw_parse']['records'][0]['cells'][0];text=first['text'];a=text.index('-1.20e-3')
        note=dict(note_id='N1',context=dict(paper_id='paper',study=None,group=None,timepoint=None,outcome=None,stratum=None),field='SYNTHETIC unclassified lexical',origin='unknown',value_status='source_lexical',lexical='-1.20e-3',evidence=dict(source_sha256=job['source_pins'][0]['sha256'],locator=first['locator'],quote=text,quote_span=[0,len(text)],token_span=[a,a+8]),role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),questions=['SYNTHETIC ambiguity'],review=dict(status='ai_unreviewed',human_reviewed=False),analysis_ready=False)
        coverage=[dict(source_sha256=job['source_pins'][0]['sha256'],searched_locators=[],target_scope='SYNTHETIC same bytes with different frozen CSV delimiters',gaps=['Ambiguous physical locator'],questions=[])]
        with self.assertRaisesRegex(ValueError,'does not resolve uniquely'):
            readings.write_semantic_notes(raw,[note],coverage,worker/'output/semantic-notes.json')

    def test_main_rejects_result_read_state_human_analysis_and_cross_job_claim(self):
        self.prepare();raw=self.raw();result=self.finish(raw)
        for mutation in (lambda r:r['source_coverage'][0].update(target_data_presence='present'),lambda r:r.update(analysis_ready=True),lambda r:r.update(scientific_status='approved'),lambda r:r.update(dependency_fingerprint='0'*64)):
            r=copy.deepcopy(result);mutation(r)
            with self.assertRaises(ValueError):self.record(self.c,r)

