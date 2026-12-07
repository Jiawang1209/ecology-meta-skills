"""Independently read value-only OOXML; controlled synthetic values only."""
import copy
import importlib
from pathlib import Path
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from research_pipeline import excel_export

NS='{'+excel_export.NS+'}'


class BasicXlsxTests(unittest.TestCase):
    def api(self):return importlib.import_module('research_pipeline.basic_xlsx')

    def data(self):
        return dict(sheets=[dict(name='原文证据',columns=['n','bool','null','empty','text','source_link'],rows=[
            [0,False,None,'','汉字 <&> =1+1','sources/reference.txt'],
            [1.23456789012345,True,None,'',' =SUM(A1:A2)',None],
            [-99,False,None,'','=1+1',None]])])

    def test_typed_literal_values_and_source_relationship_survive_saved_readback(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'sources').mkdir();(root/'sources/reference.txt').write_text('synthetic source')
            data=self.data();original=copy.deepcopy(data);book=root/'results.xlsx'
            self.api().write(book,data);excel_export._hyperlinks(book,data)
            self.assertTrue(excel_export.workbook_check(book,data,root));self.assertEqual(original,data)
            with zipfile.ZipFile(book) as z:
                sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                cells={c.attrib['r']:c for c in sheet.iter(NS+'c')}
                self.assertEqual(cells['A2'].find(NS+'v').text,'0')
                self.assertEqual(cells['B2'].attrib['t'],'b')
                self.assertIsNone(cells['C2'].find(NS+'v'))
                self.assertEqual(cells['D2'].attrib['t'],'inlineStr')
                self.assertEqual(cells['E4'].find(NS+'is/'+NS+'t').text,'=1+1')
                self.assertFalse(list(sheet.iter(NS+'f')))
                tags=[e.tag.split('}')[-1] for e in sheet]
                self.assertLess(tags.index('hyperlinks'),tags.index('pageMargins'))
                relationship=ET.fromstring(z.read('xl/worksheets/_rels/sheet1.xml.rels'))[0]
                self.assertEqual(relationship.attrib['Target'],'sources/reference.txt')
                self.assertEqual(relationship.attrib['TargetMode'],'External')

    def test_audit_layout_keeps_arial10_panes_filter_and_readable_dimensions(self):
        with tempfile.TemporaryDirectory() as folder:
            book=Path(folder)/'results.xlsx';self.api().write(book,self.data())
            with zipfile.ZipFile(book) as z:
                styles=ET.fromstring(z.read('xl/styles.xml'));fonts=styles.find(NS+'fonts')
                self.assertTrue(all(f.find(NS+'name').attrib['val']=='Arial' for f in fonts))
                self.assertTrue(all(f.find(NS+'sz').attrib['val']=='10' for f in fonts))
                sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                pane=sheet.find(NS+'sheetViews/'+NS+'sheetView/'+NS+'pane')
                self.assertEqual(pane.attrib['xSplit'],'3');self.assertEqual(pane.attrib['ySplit'],'1')
                self.assertEqual(sheet.find(NS+'autoFilter').attrib['ref'],'A1:F4')
                self.assertEqual(sheet.find(NS+'cols')[5].attrib['width'],'40')
                self.assertEqual(sheet.find(NS+'sheetData')[0].attrib['ht'],'44')

    def test_invalid_xml_precision_nonfinite_and_sheet_collisions_reject_before_write(self):
        with tempfile.TemporaryDirectory() as folder:
            book=Path(folder)/'results.xlsx'
            for value in [float('nan'),float('inf'),1000000000000000,10**400,'bad\x00text','bad\ud800text','bad\ufffetext',object()]:
                data=self.data();data['sheets'][0]['rows'][0][0]=value
                with self.subTest(value=repr(value)),self.assertRaises(ValueError):self.api().write(book,data)
                self.assertFalse(book.exists())
            for name in ['原文证据','原文证据'.upper(),'bad/name','a'*32,"'bad"]:
                data=self.data();data['sheets'].append(dict(name=name,columns=['x'],rows=[]))
                with self.subTest(name=name),self.assertRaises(ValueError):self.api().write(book,data)
                self.assertFalse(book.exists())

    def test_casefold_sheet_collision_and_invalid_row_shape_reject(self):
        with tempfile.TemporaryDirectory() as folder:
            book=Path(folder)/'results.xlsx'
            for data in [dict(sheets=[dict(name='Sheet',columns=['x'],rows=[]),dict(name='sheet',columns=['x'],rows=[])]),
                         dict(sheets=[dict(name='Sheet',columns=['x'],rows=[[1,2]])])]:
                with self.assertRaises(ValueError):self.api().write(book,data)

    def test_literal_carriage_return_and_escape_token_survive_hyperlink_patch(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'sources').mkdir();(root/'sources/reference.txt').write_text('synthetic')
            data=self.data();data['sheets'][0]['rows'][0][4]='raw\rline\n_x0041_ and _x000D_'
            book=root/'results.xlsx';self.api().write(book,data);excel_export._hyperlinks(book,data)
            self.assertTrue(excel_export.workbook_check(book,data,root))
            with zipfile.ZipFile(book) as z:self.assertIn(b'_x005F_x0041_',z.read('xl/worksheets/sheet1.xml'))

    def test_opc_parts_use_compatible_default_namespaces(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'sources').mkdir();(root/'sources/reference.txt').write_text('synthetic')
            book=root/'results.xlsx';data=self.data();self.api().write(book,data);excel_export._hyperlinks(book,data)
            with zipfile.ZipFile(book) as z:
                for part in ['[Content_Types].xml']+[n for n in z.namelist() if n.endswith('.rels')]:
                    xml=z.read(part)
                    self.assertNotIn(b'ns0:',xml,part)
                    self.assertIn(b'xmlns="http://schemas.openxmlformats.org/package/2006/',xml,part)

    def test_actual_optional_host_imports_saved_basic_workbook(self):
        import json
        import subprocess
        node=Path('/Users/liuyue/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        modules=node.parent.parent/'node_modules'
        if not node.is_file() or not (modules/'@oai/artifact-tool/package.json').is_file():
            self.skipTest('Optional host Node/artifact-tool import QA unavailable')
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'sources').mkdir();(root/'sources/reference.txt').write_text('synthetic')
            book=root/'results.xlsx';data=self.data();self.api().write(book,data);excel_export._hyperlinks(book,data)
            script="""const {createRequire}=require('node:module'); const {pathToFileURL}=require('node:url');
const host=createRequire(require('node:path').resolve(process.argv[1],'__basic_xlsx_qa__.cjs'));
(async()=>{const {FileBlob,SpreadsheetFile}=await import(pathToFileURL(host.resolve('@oai/artifact-tool')).href);
const workbook=await SpreadsheetFile.importXlsx(await FileBlob.load(process.argv[2]));
console.log(JSON.stringify(workbook.worksheets.items.map(s=>({name:s.name,values:s.getRange('A1:F4').values}))));})().catch(e=>{console.error(String(e));process.exitCode=1});"""
            result=subprocess.run([str(node),'-e',script,str(modules),str(book)],capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stderr)
            imported=json.loads(result.stdout.strip().splitlines()[-1])
            self.assertEqual(imported[0]['name'],'原文证据')
            self.assertTrue(excel_export.workbook_check(book,data,root))
            # The host normalizes empty inline strings to null; native OOXML stays distinct.
            expected=[data['sheets'][0]['columns']]+[[None if value=='' else value for value in row] for row in data['sheets'][0]['rows']]
            self.assertEqual(imported[0]['values'],expected)

    def test_saved_calculation_properties_follow_workbook_defaults_without_formulas(self):
        with tempfile.TemporaryDirectory() as folder:
            book=Path(folder)/'results.xlsx';self.api().write(book,self.data())
            with zipfile.ZipFile(book) as z:
                workbook=ET.fromstring(z.read('xl/workbook.xml'))
                settings=workbook.find(NS+'calcPr')
                self.assertIsNotNone(settings)
                self.assertEqual(settings.attrib,dict(calcMode='autoNoTable',iterate='1',iterateCount='100',iterateDelta='0.001'))
                for name in z.namelist():
                    if name.startswith('xl/worksheets/') and name.endswith('.xml'):
                        self.assertFalse(list(ET.fromstring(z.read(name)).iter(NS+'f')))
