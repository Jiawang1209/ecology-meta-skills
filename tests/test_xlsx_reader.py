"""Restricted XLSX physical identities, typed lexemes and fail-closed budgets."""
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import attachment_readers as readers
import content_inventory as inventory
import test_content_inventory as fixtures
try:
    import xlsx_reader as xlsx
except ImportError:
    xlsx = None

S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'

def rels(items):
    return ('<Relationships xmlns="'+P+'">'+items+'</Relationships>').encode()

def relationship(id, target, kind='worksheet', mode=''):
    return '<Relationship Id="'+id+'" Target="'+target+'" Type="'+R+'/'+kind+'" '+mode+'/>'

def worksheet(rows, extra=''):
    return ('<worksheet xmlns="'+S+'"><sheetData>'+rows+'</sheetData>'+extra+'</worksheet>').encode()

def workbook(rows='<row r="1"><c r="A1"><v>12</v></c></row>', *, extra=(), sheets=None,
             workbook_rels=None, props='', sheet_extra='', shared=None, styles=None):
    # Deliberately nonordinal sheetId and part suffix.
    sheets = sheets or '<sheet name="raw plots" sheetId="42" r:id="rActual"/>'
    relationships = relationship('rActual','worksheets/unusual7.xml') if workbook_rels is None else workbook_rels
    parts = [('[Content_Types].xml', ('<Types xmlns="'+CT+'"><Override PartName="/xl/workbook.xml" ContentType="'+MIME+'"/></Types>').encode()),
             ('_rels/.rels', rels(relationship('rWorkbook','xl/workbook.xml','officeDocument'))),
             ('xl/workbook.xml', ('<workbook xmlns="'+S+'" xmlns:r="'+R+'">'+props+'<sheets>'+sheets+'</sheets></workbook>').encode()),
             ('xl/_rels/workbook.xml.rels', rels(relationships)),
             ('xl/worksheets/unusual7.xml', worksheet(rows, sheet_extra))]
    if shared is not None:
        parts.append(('xl/sharedStrings.xml', ('<sst xmlns="'+S+'">'+shared+'</sst>').encode()))
        relationships += relationship('rShared','sharedStrings.xml','sharedStrings')
    if styles is not None:
        parts.append(('xl/styles.xml', ('<styleSheet xmlns="'+S+'">'+styles+'</styleSheet>').encode()))
        relationships += relationship('rStyles','styles.xml','styles')
    parts[3] = ('xl/_rels/workbook.xml.rels',rels(relationships))
    return fixtures.archive(parts+list(extra))


class XlsxReaderTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(xlsx, 'restricted XLSX reader is not implemented')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def read(self, body=None, **kwargs):
        p=self.root/'source.xlsx';p.write_bytes(body if body is not None else workbook())
        return xlsx.read_xlsx(p, **kwargs)

    def cells(self, data):
        return {c['cell']:c for r in data['sheets'][0]['rows'] for c in r['cells']}

    def assert_error(self, body, **kwargs):
        d=self.read(body, **kwargs)
        self.assertEqual(d['status'],'read_error',d)
        self.assertFalse(d['complete']);self.assertEqual(d['sheets'],[])
        self.assertEqual(d['scope'],[])
        return d

    def test_actual_sheet_relationship_sparse_address_and_numeric_lexeme(self):
        d=self.read(workbook('<row r="1"><c r="A1"><v>001.20e+2</v></c></row><row r="5"><c r="C5"/></row>'))
        self.assertEqual(d['status'],'read');self.assertTrue(d['complete'])
        s=d['sheets'][0];self.assertEqual((s['sheet_id'],s['name'],s['part']),('42','raw plots','xl/worksheets/unusual7.xml'))
        cells=self.cells(d);self.assertEqual(set(cells),{'A1','C5'})
        self.assertEqual(cells['A1']['raw_numeric'],'001.20e+2');self.assertTrue(cells['A1']['numeric_eligible'])
        self.assertEqual(cells['A1']['locator'],dict(kind='xlsx_cell',sheet_id='42',cell='A1',value_source='stored_numeric'))
        self.assertIsNone(cells['C5']['raw_value']);self.assertFalse(cells['C5']['numeric_eligible'])

    def test_shared_inline_rich_text_preserves_whitespace_excludes_phonetics(self):
        rows='<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><r><t> A </t></r><rPh sb="0" eb="1"><t>phonetic</t></rPh><r><t>B</t></r></is></c><c r="C1" t="str"><v>12</v></c></row>'
        shared='<si><r><t xml:space="preserve"> 12</t></r><r><t> x </t></r><rPh sb="0" eb="2"><t>ignore</t></rPh></si>'
        d=self.read(workbook(rows,shared=shared));self.assertEqual(d['status'],'read')
        c=self.cells(d)
        self.assertEqual(c['A1']['text'],' 12 x ');self.assertEqual(c['A1']['raw_value'],'0')
        self.assertEqual(c['A1']['shared_string_index'],0);self.assertIsNone(c['A1']['raw_numeric'])
        self.assertEqual(c['B1']['text'],' A B');self.assertEqual(c['C1']['text'],'12')
        self.assertTrue(all(not item['numeric_eligible'] for item in c.values()))

    def test_formula_cache_boolean_error_and_blank_never_numeric(self):
        rows='<row r="1"><c r="A1"><f t="shared" si="0" ref="A1:A2">SUM(B1:B2)</f><v>12</v></c><c r="B1" t="b"><v>1</v></c><c r="C1" t="e"><v>#N/A</v></c><c r="D1"><v/></c><c r="E1" t="d"><v>2020-01-01</v></c></row>'
        d=self.read(workbook(rows));c=self.cells(d)
        self.assertEqual(c['A1']['formula'],dict(text='SUM(B1:B2)',attributes=dict(t='shared',si='0',ref='A1:A2')))
        self.assertEqual(c['A1']['cached_value'],dict(raw_value='12',storage_type='n',text='12'))
        self.assertEqual(c['A1']['raw_numeric'],'12')
        self.assertEqual(c['D1']['raw_value'],'')
        self.assertTrue(all(not item['numeric_eligible'] for item in c.values()))
        self.assertIn('formula_not_evaluated',[w['code'] for w in d['warnings']])

    def test_merges_hidden_sheet_rows_columns_retained_without_expansion(self):
        body=workbook('<row r="1" hidden="1"><c r="A1"><v>12</v></c></row>',sheets='<sheet name="raw" sheetId="42" r:id="rActual" state="veryHidden"/>',sheet_extra='<cols><col min="1" max="3" hidden="1"/></cols><mergeCells count="1"><mergeCell ref="A1:C3"/></mergeCells>')
        d=self.read(body);s=d['sheets'][0]
        self.assertEqual(s['state'],'veryHidden');self.assertTrue(s['rows'][0]['hidden'])
        self.assertEqual(s['columns'][0],dict(min=1,max=3,hidden=True,attributes=dict(min='1',max='3',hidden='1')))
        self.assertEqual(s['merges'],[dict(range='A1:C3',anchor='A1')]);self.assertEqual(set(self.cells(d)),{'A1'})

    def test_date_system_style_numfmt_no_date_or_percent_scaling(self):
        styles='<numFmts count="1"><numFmt numFmtId="164" formatCode="[Blue]0.0 &quot; widgets&quot;"/></numFmts><cellXfs count="4"><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="9"/><xf numFmtId="164"/></cellXfs>'
        rows='<row r="1"><c r="A1" s="1"><v>45200</v></c><c r="B1" s="2"><v>0.12</v></c><c r="C1" s="3"><v>12</v></c></row>'
        d=self.read(workbook(rows,props='<workbookPr date1904="1"/>',styles=styles));c=self.cells(d)
        self.assertTrue(d['date1904']);self.assertFalse(c['A1']['numeric_eligible'])
        self.assertEqual(c['A1']['style']['num_fmt_id'],14);self.assertEqual(c['A1']['raw_numeric'],'45200')
        self.assertEqual(c['B1']['text'],'0.12');self.assertEqual(c['B1']['raw_numeric'],'0.12')
        self.assertTrue(c['C1']['style']['needs_review']);self.assertFalse(c['C1']['numeric_eligible'])

    def test_unread_custom_xml_is_crc_checked_but_not_parsed_as_cell_content(self):
        d=self.read(workbook(extra=[('customXml/item1.xml','<?xml version="1.0" encoding="utf-16"?><data>opaque</data>'.encode('utf-16'))]))
        self.assertEqual(d['status'],'read');self.assertTrue(d['complete'])
        self.assertIn('customXml/item1.xml',d['unread_parts'])
        self.assertEqual(d['cell_count'],1)

    def test_external_relationships_are_recorded_without_network(self):
        external=rels(relationship('rRemote','https://example.invalid/book.xlsx','externalLink','TargetMode="External"'))
        with patch('urllib.request.urlopen',side_effect=AssertionError('network forbidden')):
            d=self.read(workbook(extra=[('xl/worksheets/_rels/unusual7.xml.rels',external)]))
        self.assertEqual(d['external_relationships'][0]['target'],'https://example.invalid/book.xlsx')
        self.assertIn('external_relationship_not_followed',[w['code'] for w in d['warnings']])

    def test_duplicate_cell_row_sheet_relationship_and_bad_reference_rejected(self):
        cases=[workbook('<row r="1"><c r="A1"/><c r="A1"/></row>'),
               workbook('<row r="1"/><row r="1"/>'),
               workbook(sheets='<sheet name="x" sheetId="42" r:id="rActual"/><sheet name="y" sheetId="42" r:id="rActual"/>'),
               workbook(workbook_rels=relationship('rActual','worksheets/unusual7.xml')*2),
               workbook(workbook_rels=relationship('other','worksheets/unusual7.xml')),
               workbook(workbook_rels=relationship('rActual','../absent.xml')),
               workbook('<row r="1"><c r="A2"/></row>'),
               workbook('<row r="1"><c r="XFE1"/></row>'),
               workbook('<row r="1"><c r="A0"/></row>'),
               workbook('<row r="1"><c r="A1" t="s"><v>0</v></c></row>'),
               workbook('<row r="1"><c r="A1" t="s"><v>2</v></c></row>',shared='<si><t>x</t></si>'),
               workbook('<row r="1"><c r="A1" s="2"/></row>'),
               workbook('<row r="1"><c r="A1"><v>12</v><v>13</v></c></row>'),
               workbook('<row r="1"><c r="A1" t="b"><v>2</v></c></row>'),
               workbook('<row r="1"><c r="A1"><v>NaN</v></c></row>'),
               workbook(sheet_extra='<mergeCells><mergeCell ref="C3:A1"/></mergeCells>')]
        for body in cases:
            with self.subTest(body_sha=__import__('hashlib').sha256(body).hexdigest()):self.assert_error(body)

    def test_rejects_unsafe_zip_xml_strict_macro_encryption_and_crc(self):
        cases=[workbook(extra=[('../evil',b'payload')]),workbook(extra=[('xl/workbook.xml',b'bad')]),
               workbook().replace(b'never-match',b'never-match')]
        cases.pop()
        normal=workbook()
        with zipfile.ZipFile(io.BytesIO(normal)) as z:parts=[(n,z.read(n)) for n in z.namelist()]
        for name,replacement in [('xl/worksheets/unusual7.xml',b'<!DOCTYPE x [<!ENTITY e "bad">]><x/>'),
                                 ('xl/worksheets/unusual7.xml',('<worksheet xmlns="'+S+'"/>').encode('utf-16')),
                                 ('xl/workbook.xml',b'<workbook xmlns="http://purl.oclc.org/ooxml/spreadsheetml/main"/>'),
                                 ('[Content_Types].xml',('<Types xmlns="'+CT+'"><Override PartName="/xl/workbook.xml" ContentType="application/vnd.ms-excel.sheet.macroEnabled.main+xml"/></Types>').encode())]:
            cases.append(fixtures.archive([(n,replacement if n==name else b) for n,b in parts]))
        cases.append(workbook(extra=[('xl/vbaProject.bin',b'macro')]))
        # Corrupt first compressed member; standard ZIP CRC/decompression validation must fail.
        corrupted=bytearray(normal);start=30+struct.unpack_from('<H',normal,26)[0]+struct.unpack_from('<H',normal,28)[0];corrupted[start+4]^=255;cases.append(bytes(corrupted))
        encrypted=bytearray(normal);struct.pack_into('<H',encrypted,6,struct.unpack_from('<H',encrypted,6)[0]|1);cases.append(bytes(encrypted))
        for body in cases:
            with self.subTest(size=len(body)):self.assert_error(body)

    def test_broken_unused_relationship_alias_sheet_ids_and_unsupported_string_content_rejected(self):
        for body in [workbook(workbook_rels=relationship('rActual','worksheets/unusual7.xml')+relationship('rBad','missing.xml','drawing')),
                     workbook(sheets='<sheet name="x" sheetId="42" r:id="rActual"/><sheet name="y" sheetId="042" r:id="rOther"/>',workbook_rels=relationship('rActual','worksheets/unusual7.xml')+relationship('rOther','worksheets/other.xml'),extra=[('xl/worksheets/other.xml',worksheet('<row r="1"/>'))]),
                     workbook('<row r="1"><c r="A1" t="inlineStr"><is><unknown><t>hidden text</t></unknown></is></c></row>'),
                     workbook('<row r="1"><c r="A1" t="n"><v><unknown/></v></c></row>')]:
            with self.subTest(size=len(body)):self.assert_error(body)

    def test_shared_string_resolution_expansion_has_its_own_charged_text(self):
        body=workbook('<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>0</v></c></row>',shared='<si><t>abc</t></si>')
        self.assert_error(body,limits={'max_total_string_bytes':8})
        self.assertEqual(self.read(body,limits={'max_total_string_bytes':9})['status'],'read')

    def test_row_column_and_base_style_context_is_conservatively_non_numeric(self):
        styles='<cellStyleXfs><xf numFmtId="14"/></cellStyleXfs><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="0" xfId="0" applyNumberFormat="0"/></cellXfs>'
        rows='<row r="1" s="1" customFormat="1"><c r="A1"><v>45000</v></c><c r="B1" s="0"><v>12</v></c></row><row r="2"><c r="A2"><v>45001</v></c><c r="B2" s="2"><v>45002</v></c></row>'
        d=self.read(workbook(rows,styles=styles,sheet_extra='<cols><col min="1" max="1" style="1"/></cols>'));c=self.cells(d)
        self.assertEqual(d['status'],'read')
        self.assertFalse(c['A1']['numeric_eligible']);self.assertFalse(c['A2']['numeric_eligible']);self.assertFalse(c['B2']['numeric_eligible'])
        self.assertTrue(c['B1']['numeric_eligible'])
        self.assertTrue(c['A1']['style']['needs_review']);self.assertTrue(c['A2']['style']['needs_review'])

    def test_all_backend_budgets_fail_closed_and_validate_complete_limits(self):
        body=workbook('<row r="1"><c r="A1" t="inlineStr"><is><t>abc</t></is></c><c r="B1"/></row><row r="2"/>',shared='<si><t>x</t></si><si><t>y</t></si>')
        cases={'max_bytes':1,'max_files':1,'max_member_bytes':1,'max_total_bytes':1,'max_ratio':1,
               'max_xml_bytes':1,'max_xml_depth':1,'max_xml_nodes':1,'max_rows':1,'max_cells':1,
               'max_string_bytes':1,'max_strings':1,'max_total_string_bytes':1}
        for key,value in cases.items():
            with self.subTest(limit=key):self.assert_error(body,limits={key:value})
        two=workbook(sheets='<sheet name="one" sheetId="42" r:id="rActual"/><sheet name="two" sheetId="99" r:id="rOther"/>',workbook_rels=relationship('rActual','worksheets/unusual7.xml')+relationship('rOther','worksheets/other.xml'),extra=[('xl/worksheets/other.xml',worksheet('<row r="1"/>'))])
        self.assert_error(two,limits={'max_sheets':1})
        for limit in ({'unknown':1},{'max_cells':True},{'max_cells':0},{'max_cells':10**20}):
            with self.assertRaises(ValueError):self.read(limits=limit)
        with self.assertRaises(ValueError):xlsx.reader_limits({},snapshot=True)
        with self.assertRaises(ValueError):self.read(options={'execute_formulas':True})

    def contents(self):
        registered=fixtures.ContentInventoryTests.registered(self,workbook(),'xlsx')
        return inventory.inventory(registered,self.root/'inventory')

    def test_new_dispatch_own_complete_limits_tamper_move_and_historical_11_replay(self):
        path=readers.read_contents(self.contents(),self.root/'new',reading_version='1.1',xlsx_limits={'max_cells':2000})
        data=json.loads(path.read_text());self.assertEqual(data['format_readers']['xlsx'],'xlsx@1.0')
        self.assertEqual(data['reader_limits']['xlsx@1.0']['max_cells'],2000)
        self.assertEqual(set(data['limits']),set(readers.DEFAULT_LIMITS))
        self.assertEqual(data['documents'][0]['status'],'read');self.assertTrue(readers.validate_readings(path)['validated'])
        original=path.read_bytes()
        for mutate in [lambda d:d['reader_limits']['xlsx@1.0'].pop('max_cells'),lambda d:d['reader_options']['xlsx'].update(encoding='utf-16'),lambda d:d['documents'][0]['sheets'][0]['rows'][0]['cells'][0].update(raw_numeric='13')]:
            data=json.loads(original);mutate(data);path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):readers.validate_readings(path)
        path.write_bytes(original);shutil.rmtree(self.root/'inventory');shutil.rmtree(self.root/'registry');shutil.move(path.parent,self.root/'moved')
        self.assertTrue(readers.validate_readings(self.root/'moved/readings.json')['validated'])
        old=dict(readers.FORMAT_READERS_11,xlsx='unimplemented@1.0')
        with patch.object(readers,'FORMAT_READERS_11',old):
            legacy=readers.read_contents(self.contents(),self.root/'old',reading_version='1.1')
        data=json.loads(legacy.read_text());self.assertEqual(data['reader_options']['xlsx'],{})
        self.assertNotIn('xlsx@1.0',data['reader_limits']);self.assertEqual(data['documents'][0]['status'],'unsupported')
        self.assertTrue(readers.validate_readings(legacy)['validated'])

    def test_noncore_members_also_require_actual_stream_integrity(self):
        name='xl/worksheets/unusual7.xml'
        normal=workbook()
        with zipfile.ZipFile(io.BytesIO(normal)) as z:
            parts=[(n,z.read(n)) for n in z.namelist()]
        # Complete valid XML plus hidden bytes, with a prefix-only size/CRC.
        for method in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):
            stream=io.BytesIO()
            with zipfile.ZipFile(stream,'w',method) as z:
                for part,body in parts:z.writestr(part,body+b'HIDDEN'*1000 if part==name else body)
            body=bytearray(stream.getvalue())
            with zipfile.ZipFile(io.BytesIO(body)) as z:offset=z.getinfo(name).header_offset
            prefix=dict(parts)[name];crc=__import__('zlib').crc32(prefix)
            struct.pack_into('<I',body,offset+14,crc);struct.pack_into('<I',body,offset+22,len(prefix))
            pos=0
            while True:
                pos=body.index(b'PK\x01\x02',pos);n=struct.unpack_from('<H',body,pos+28)[0]
                if body[pos+46:pos+46+n].decode()==name:break
                pos+=4
            struct.pack_into('<I',body,pos+16,crc);struct.pack_into('<I',body,pos+24,len(prefix))
            with self.subTest(method=method):self.assert_error(body,limits={'max_member_bytes':1000})

    def test_cli_budget_and_legacy_rejection(self):
        contents=self.contents();cli=SCRIPTS/'supplement_contents.py'
        command=[sys.executable,str(cli),'read',str(contents),'--out',str(self.root/'cli'),'--reading-version','1.1','--xlsx-limits','{"max_cells":2000}']
        result=subprocess.run(command,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
        d=json.loads((self.root/'cli/readings.json').read_text());self.assertEqual(d['reader_limits']['xlsx@1.0']['max_cells'],2000)
        with self.assertRaises(ValueError):readers.read_contents(contents,self.root/'reject',xlsx_limits={})

if __name__=='__main__':unittest.main()
