"""Physical attachment evidence, bounded parsing and source-replayed snapshots."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import content_inventory as contents
import test_content_inventory as inventory_tests
try:
    import attachment_readers as readers
except ImportError:
    readers = None

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def docx(body, extra=()):
    return inventory_tests.archive([('[Content_Types].xml', b'<Types/>'),
        ('word/document.xml', ('<w:document xmlns:w="'+W+'"><w:body>'+body+'</w:body></w:document>').encode()), *extra])

def para(text):
    return '<w:p><w:r><w:t xml:space="preserve">'+text+'</w:t></w:r></w:p>'

def cell(text='', props=''):
    return '<w:tc><w:tcPr>'+props+'</w:tcPr>'+para(text)+'</w:tc>'

class AttachmentReaderTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(readers, 'B2 attachment_readers module is not implemented')
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def inventory(self, body, suffix='docx'):
        p = inventory_tests.ContentInventoryTests.registered(self, body, suffix)
        return contents.inventory(p, self.root/'inventory')

    def edit(self, path, change):
        data=json.loads(path.read_text());change(data);path.write_text(json.dumps(data))

    def test_docx_physical_cells_merges_and_grid_disagreement(self):
        body=para('caption')+'<w:tbl><w:tblGrid><w:gridCol/><w:gridCol/><w:gridCol/><w:gridCol/></w:tblGrid>'
        body+='<w:tr><w:trPr><w:gridBefore w:val="1"/><w:gridAfter w:val="1"/></w:trPr>'+cell('a','<w:gridSpan w:val="2"/><w:vMerge w:val="restart"/>')+cell('')+'</w:tr>'
        body+='<w:tr>'+cell('','<w:vMerge/>')+cell('b')+'</w:tr></w:tbl>'
        d=readers.read_docx(docx(body));t=d['tables'][0];r=t['rows'][0]
        self.assertEqual(t['declared_grid_columns'],4);self.assertEqual(len(r['cells']),2)
        self.assertEqual((r['grid_before'],r['grid_after']), (1,1))
        self.assertEqual([c['grid_column_start'] for c in r['cells']],[2,4])
        self.assertEqual(r['cells'][0]['grid_span'],2);self.assertEqual(r['cells'][0]['v_merge'],'restart')
        self.assertEqual(t['rows'][1]['cells'][0]['v_merge'],'continue')
        self.assertEqual(t['rows'][1]['cells'][0]['text'],'')
        self.assertEqual(t['body_child_index'],2);self.assertEqual(r['cells'][1]['cell_index'],2)
        self.assertTrue(any(w['code']=='grid_width_mismatch' for w in d['warnings']))
        self.assertIn('/w:tr[1]/w:tc[2]',r['cells'][1]['locator']['element_path'])

    def test_docx_text_whitespace_and_physical_paragraph_locators(self):
        body='<w:p><w:r><w:t xml:space="preserve">  raw </w:t><w:tab/><w:t>x</w:t><w:br/><w:t> y </w:t><w:cr/></w:r></w:p>'
        body+='<w:tbl><w:tr><w:tc>'+para('first')+para(' second ')+'</w:tc></w:tr></w:tbl>'
        d=readers.read_docx(docx(body));self.assertEqual(d['blocks'][0]['text'],'  raw \tx\n y \n')
        c=d['tables'][0]['rows'][0]['cells'][0]
        self.assertEqual(c['text'],'first\n second ');self.assertEqual(len(c['paragraphs']),2)
        self.assertTrue(c['paragraphs'][1]['locator']['element_path'].endswith('/w:p[2]'))
        self.assertFalse(d['review']['human_reviewed'])

    def test_docx_drawing_nested_revision_and_outside_parts_are_partial(self):
        body='<w:p><w:r><w:drawing/></w:r><w:ins>'+para('hidden revision')+'</w:ins></w:p>'
        body+='<w:tbl><w:tr><w:tc>'+para('outer')+'<w:tbl><w:tr>'+cell('nested')+'</w:tr></w:tbl></w:tc></w:tr></w:tbl>'
        d=readers.read_docx(docx(body,[('word/header1.xml',b'<header/>')]))
        self.assertEqual(d['status'],'partial');self.assertEqual(d['blocks'][0]['drawing_count'],1)
        self.assertEqual(d['tables'][0]['rows'][0]['cells'][0]['text'],'outer')
        codes={w['code'] for w in d['warnings']}
        self.assertTrue({'drawing_not_read','revision_not_read','nested_table_not_read','outside_body_part_not_read'}<=codes)

    def test_docx_unsafe_malformed_missing_body_namespace_and_xml_limits(self):
        cases=[b'<!DOCTYPE document [<!ENTITY e "x">]><document>&e;</document>',b'<broken',b'<document/>',
               ('<w:document xmlns:w="'+W+'"/>').encode()]
        for xml in cases:
            with self.subTest(xml=xml):
                d=readers.read_docx(inventory_tests.archive([('word/document.xml',xml)]))
                self.assertEqual(d['status'],'read_error');self.assertEqual(d['tables'],[])
        d=readers.read_docx(docx(para('x')),max_xml_nodes=2)
        self.assertEqual(d['status'],'read_error');self.assertEqual(d['error']['code'],'limit_exceeded')
        for prop in ('<w:gridSpan w:val="0"/>','<w:vMerge w:val="invented"/>'):
            d=readers.read_docx(docx('<w:tbl><w:tr>'+cell('x',prop)+'</w:tr></w:tbl>'))
            self.assertEqual(d['status'],'read_error')

    def test_docx_internal_zip_crc_and_external_relationship(self):
        raw=bytearray(docx(para('UNIQUE_TEXT')))
        # Use stored member to reliably corrupt the document payload, preserving directory metadata.
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:z.writestr('word/document.xml',b'UNIQUE_TEXT')
        raw=bytearray(stream.getvalue());raw[raw.index(b'UNIQUE_TEXT')]^=1
        self.assertEqual(readers.read_docx(bytes(raw))['status'],'read_error')
        d=readers.read_docx(docx(para('x'), [('word/_rels/document.xml.rels',b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship TargetMode="External" Target="https://example.invalid/"/></Relationships>')]))
        self.assertTrue(any(w['code']=='external_relationship_not_followed' for w in d['warnings']))

    def test_portable_snapshot_replays_source_and_text_and_excludes_extra_files(self):
        p=self.inventory(docx('<w:tbl><w:tr>'+cell('exact quote')+'</w:tr></w:tbl>'))
        (p.parent/'untrusted').symlink_to('/etc/passwd')
        path=readers.read_contents(p,self.root/'reading')
        d=json.loads(path.read_text());self.assertEqual(d['contents_path'],'contents/contents.json')
        self.assertFalse((path.parent/'contents/untrusted').exists())
        self.assertEqual(d['documents'][0]['source']['node_sha256'],json.loads(p.read_text())['nodes'][0]['sha256'])
        shutil.rmtree(p.parent);shutil.rmtree(self.root/'registry')
        moved=self.root/'moved';shutil.move(path.parent,moved);path=moved/'readings.json'
        self.assertTrue(readers.validate_readings(path)['validated'])
        self.edit(path,lambda d:d['documents'][0]['tables'][0]['rows'][0]['cells'][0].update(text='forged'))
        with self.assertRaisesRegex(ValueError,'replay'):readers.validate_readings(path)

    def test_snapshot_rejects_source_tampering_and_overwrite(self):
        p=self.inventory(docx(para('x')));path=readers.read_contents(p,self.root/'reading')
        with self.assertRaises(ValueError):readers.read_contents(p,path.parent)
        d=json.loads(path.read_text());node=json.loads((path.parent/d['contents_path']).read_text())['nodes'][0]
        (path.parent/'contents'/node['path']).write_bytes(b'tampered')
        with self.assertRaises(ValueError):readers.validate_readings(path)

    def fake_poppler(self, mode='ok'):
        folder=self.root/'bin';folder.mkdir(exist_ok=True)
        for name in ('pdfinfo','pdftotext'):
            script=folder/name
            script.write_text('#!'+sys.executable+'\nimport sys,time\n'+
                ('time.sleep(2)\n' if mode=='timeout' else '')+
                ('sys.exit(3)\n' if mode=='fail' else '')+
                ('print("x"*10000)\n' if mode=='large' else '')+
                'if "-v" in sys.argv: print("'+name+' synthetic 1",file=sys.stderr)\n'+
                ('elif True: print("Pages: 2")\n' if name=='pdfinfo' else
                 'else: sys.stdout.write("  exact  \\n\\n\\f" if sys.argv[sys.argv.index("-f")+1]=="1" else "\\f")\n'))
            script.chmod(0o755)
        return {n:str(folder/n) for n in ('pdfinfo','pdftotext')}

    def test_pdf_physical_pages_lines_empty_page_and_no_table_claim(self):
        p=self.root/'input with spaces.pdf';p.write_bytes(b'%PDF-test')
        d=readers.read_pdf(p,tools=self.fake_poppler())
        self.assertEqual([p['physical_page'] for p in d['pages']],[1,2])
        self.assertEqual(d['pages'][0]['layout_text'],'  exact  \n\n')
        self.assertEqual(d['pages'][0]['lines'],[{'line_number':1,'text':'  exact  '},{'line_number':2,'text':''},{'line_number':3,'text':''}])
        self.assertEqual(d['pages'][1]['status'],'no_text_layer_or_empty');self.assertEqual(d['status'],'partial')
        self.assertEqual(d['table_extraction'],'not_performed');self.assertEqual(d['tables'],[])
        self.assertIn('synthetic 1',d['backend']['tools']['pdfinfo']['version'])

    def test_pdf_missing_failed_timeout_and_output_limit_are_not_reads(self):
        p=self.root/'x.pdf';p.write_bytes(b'%PDF-test')
        with patch.object(readers.shutil,'which',return_value=None):
            d=readers.read_pdf(p);self.assertEqual(d['status'],'dependency_missing')
        for mode,options,code in [('fail',{},'process_failed'),('timeout',{'process_timeout':0.05},'timeout'),('large',{'max_process_output_bytes':100},'limit_exceeded')]:
            with self.subTest(mode=mode):
                d=readers.read_pdf(p,tools=self.fake_poppler(mode),**options)
                self.assertEqual(d['status'],'read_error');self.assertEqual(d['error']['code'],code)

    def test_pdf_replay_dependency_missing_cannot_be_validated(self):
        p=self.inventory(b'%PDF-test','pdf')
        with patch.object(readers.shutil,'which',return_value=None):
            path=readers.read_contents(p,self.root/'reading')
            report=readers.validate_readings(path)
        self.assertFalse(report['validated']);self.assertEqual(report['documents'][0]['status'],'dependency_missing')

    def test_docx_missing_content_types_and_property_revisions_are_explicit(self):
        raw=inventory_tests.archive([('word/document.xml', ('<w:document xmlns:w="'+W+'"><w:body/></w:document>').encode())])
        self.assertEqual(readers.read_docx(raw)['status'],'read_error')
        raw=docx('<w:tbl><w:tr><w:trPr><w:del/></w:trPr>'+cell('physical deleted row')+'</w:tr></w:tbl>')
        d=readers.read_docx(raw)
        self.assertEqual(d['status'],'partial')
        self.assertTrue(any(w['code']=='revision_not_read' for w in d['warnings']))
        self.assertEqual(d['tables'][0]['rows'][0]['cells'][0]['text'],'physical deleted row')

    def test_explicit_office_limits_and_unsupported_inline_content(self):
        d=readers.read_docx(docx(para('x')),office_limits=dict(max_files=1))
        self.assertEqual(d['status'],'read_error')
        d=readers.read_docx(docx('<w:p><w:r><w:object><w:t>unread object</w:t></w:object></w:r></w:p>'))
        self.assertEqual(d['status'],'partial');self.assertEqual(d['blocks'][0]['text'],'')

    def test_xml_depth_and_duplicate_office_parts_are_rejected(self):
        d=readers.read_docx(docx(para('x')),max_xml_depth=3)
        self.assertEqual(d['status'],'read_error')
        raw=inventory_tests.archive([('word/document.xml',b'x'),('word/document.xml',b'y')])
        self.assertEqual(readers.read_docx(raw)['status'],'read_error')

    def test_replay_backend_change_is_explicit_and_no_replay_is_unvalidated(self):
        p=self.inventory(docx(para('x')));path=readers.read_contents(p,self.root/'reading')
        self.assertFalse(readers.validate_readings(path,replay=False)['validated'])
        self.edit(path,lambda d:d['documents'][0]['backend'].update(version='other'))
        report=readers.validate_readings(path)
        self.assertFalse(report['validated']);self.assertIn('backend_changed',report['documents'][0]['reason'])

    def test_cli_read_and_validate_readings(self):
        p=self.inventory(docx(para('x')));cli=SCRIPTS/'supplement_contents.py'
        r=subprocess.run([sys.executable,str(cli),'read',str(p),'--out',str(self.root/'reading')],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        r=subprocess.run([sys.executable,str(cli),'validate-readings',str(self.root/'reading/readings.json')],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertIn('VALID',r.stdout)

if __name__=='__main__':unittest.main()
