"""PDF cells are source-bound candidates, never inferred study statistics."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
try:
    from research_pipeline import pdf_tables as pdf
except ImportError:
    pdf = None

XML = '''<pdf2xml><page number="1" width="200" height="200">
<fontspec id="0" size="10" family="body" color="#000000"/>
<fontspec id="1" size="6" family="body" color="#000000"/>
<text left="10" top="10" width="80" height="10" font="0">Dry mass (mg)</text>
<text left="10" top="30" width="80" height="10" font="0">0 NaCl</text>
<text left="100" top="30" width="20" height="10" font="0">62.7</text>
<text left="122" top="30" width="8" height="10" font="0">±</text>
<text left="132" top="30" width="15" height="10" font="0">1.8</text>
<text left="148" top="28" width="3" height="6" font="1">1</text>
<text left="10" top="70" width="170" height="10" font="0">1 denotes significance; values mean ± SD.</text>
<text left="10" top="100" width="80" height="10" font="0">0 CaCl2</text>
</page></pdf2xml>'''


def recipe():
    return dict(regions=[
        dict(id='header',page=1,box=[9,9,91,21],fragments=['p1-f1']),
        dict(id='arm',page=1,box=[9,29,91,41],fragments=['p1-f2']),
        dict(id='note',page=1,box=[9,69,181,81],fragments=['p1-f7']),
        dict(id='other_arm',page=1,box=[9,99,91,111],fragments=['p1-f8'])],
        cells=[dict(id='c1',page=1,box=[99,27,152,41],fragments=['p1-f3','p1-f4','p1-f5','p1-f6'],
                    bindings={'header':['header'],'arm':['arm'],'statistic':['note']},
                    supplied={'statistic_identity':'SD','unit':None,'count_scope':None},
                    exclusions=[dict(fragment='p1-f6',context='note',context_quote='1 denotes significance',reason='The note identifies superscript 1 as significance.')])])


class PdfTableTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(pdf, 'PDF table evidence reader is missing')
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.obs = pdf.parse_native(XML)

    def test_native_keeps_fonts_geometry_and_literal_trailing_digit(self):
        f=self.obs['pages'][0]['fragments'][-3]
        self.assertEqual(f['text'],'1')
        self.assertEqual(f['box'],[148.0,28.0,151.0,34.0])
        self.assertEqual(f['font']['size'],'6')
        rows=pdf.derive_cells(self.obs,recipe())
        self.assertEqual(rows[0]['parsed'],{'centre':'62.7','error':'1.8'})
        self.assertEqual(rows[0]['source_tokens'],['62.7','±','1.8','1'])
        self.assertEqual(rows[0]['supplied']['statistic_identity'],'SD')
        self.assertIsNone(rows[0]['supplied']['unit'])
        r=recipe();r['cells'][0]['exclusions']=[]
        self.assertIsNone(pdf.derive_cells(self.obs,r)[0]['parsed'])

    def test_regions_must_be_complete_and_cell_selection_cannot_borrow(self):
        for mutate in ('missing','partial','outside','duplicate','overlap','binding','invented_note','invented_quote','unbound_statistic'):
            r=recipe();c=r['cells'][0]
            if mutate=='missing': c['fragments'].remove('p1-f6')
            if mutate=='partial': c['box'][2]=149
            if mutate=='outside': c['fragments'].append('p1-f2')
            if mutate=='duplicate':c['fragments'].append('p1-f3')
            if mutate=='overlap':r['cells'].append(copy.deepcopy(c));r['cells'][1]['id']='c2'
            if mutate=='binding':c['bindings']['arm']=['missing']
            if mutate=='invented_note':c['exclusions'][0]['context']='missing'
            if mutate=='invented_quote':c['exclusions'][0]['context_quote']='not in actual context'
            if mutate=='unbound_statistic':del c['bindings']['statistic']
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):pdf.derive_cells(self.obs,r)

    def test_zero_arms_keep_source_identity_and_unknown_statistics(self):
        r=recipe();c=copy.deepcopy(r['cells'][0]);c['id']='c2';c['box']=[99,97,152,111]
        # Distinct data position; same value tokens never identify the arm.
        obs=copy.deepcopy(self.obs)
        for i,f in enumerate(obs['pages'][0]['fragments'][2:6],9):
            f=copy.deepcopy(f);f['id']=f'p1-f{i}';f['box'][1]+=70;f['box'][3]+=70
            obs['pages'][0]['fragments'].append(f)
        c['fragments']=[f'p1-f{i}' for i in range(9,13)];c['exclusions'][0]['fragment']='p1-f12'
        c['bindings']['arm']=['other_arm'];c['supplied']['statistic_identity']=None
        r['cells'].append(c);rows=pdf.derive_cells(obs,r)
        self.assertNotEqual(rows[0]['bindings']['arm'],rows[1]['bindings']['arm'])
        self.assertIsNone(rows[1]['supplied']['statistic_identity'])

    def test_ocr_pixels_become_point_estimates_with_confidence(self):
        tsv='level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n5\t1\t1\t1\t1\t1\t20\t40\t30\t10\t83.5\t1.8\n'
        obs=pdf.parse_ocr(tsv,7,200,200,144)
        f=obs['pages'][0]['fragments'][0]
        self.assertEqual(f['box'],[10,20,25,25])
        self.assertEqual(f['ocr_confidence'],83.5)
        self.assertEqual(obs['route'],'ocr_estimate')
        self.assertEqual(obs['pages'][0]['number'],7)

    def test_strict_json(self):
        from unittest.mock import patch
        import sys
        for content in ('{"same":1,"same":2}', '{"x":NaN}', '{"x":Infinity}', '{"x":1e999}'):
            path=self.root/'unsafe.json';path.write_text(content)
            with self.assertRaises(ValueError):pdf.load(path)
    def test_bounded_process_stderr(self):
        from unittest.mock import patch
        import sys
        with patch.object(pdf, 'MAX_RAW', 100):
            with self.assertRaisesRegex(ValueError,'bounded'):
                pdf.run([sys.executable,'-c','import sys;sys.stderr.write("x"*1000)'])

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'),'Poppler required')
    def test_resealed_package_tool_path_never_executes(self):
        source=self.make_pdf();reading=pdf.prepare(source,self.root/'prepared',[1])
        f=pdf.load(reading/'observations.json')['pages'][0]['fragments'][0]
        r=dict(regions=[],cells=[dict(id='one',page=1,box=f['box'],fragments=[f['id']],bindings={})])
        marker=self.root/'EXECUTED'
        malicious=self.root/'fake-renderer'
        malicious.write_text('#!/bin/sh\ntouch '+str(marker)+'\n')
        malicious.chmod(0o755)
        metadata=pdf.load(reading/'reading.json')
        metadata['tools']['pdftoppm']=dict(path=str(malicious),sha256=pdf.sha(malicious),version='forged')
        pdf.save(reading/'reading.json',metadata);pdf.seal(reading)
        self.assertTrue(pdf.validate(reading)['validated'])
        with self.assertRaises(ValueError):pdf.extract(reading,r,self.root/'extracted')
        self.assertFalse(marker.exists(),'package-selected executable ran')
        with self.assertRaises(ValueError):pdf.validate(reading,rerun_reader=True)
        self.assertFalse(marker.exists(),'package-selected executable ran during rerun')

    def test_save_enforces_serialized_bytes_before_destination_write(self):
        from unittest.mock import patch
        for value in ({'text':'草'*100}, {'nonfinite':float('nan')}):
            destination=self.root/'bounded.json'
            with patch.object(pdf,'MAX_RAW',100),self.assertRaises(ValueError):
                pdf.save(destination,value)
            self.assertFalse(destination.exists(),'failed serialization wrote final JSON')

    def test_output_limit_kills_process_before_followup_side_effect(self):
        from unittest.mock import patch
        import sys
        marker=self.root/'PROCESS_FINISHED'
        code='import pathlib,sys,time;sys.stdout.write("x"*1000);sys.stdout.flush();time.sleep(.5);pathlib.Path('+repr(str(marker))+').touch()'
        with patch.object(pdf,'MAX_RAW',100),self.assertRaisesRegex(ValueError,'bounded'):
            pdf.run([sys.executable,'-c',code])
        self.assertFalse(marker.exists(),'oversized process was allowed to continue')

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'),'Poppler required')
    def test_prepare_json_failure_has_no_success_seal(self):
        from unittest.mock import patch
        source=self.make_pdf()
        with patch.object(pdf,'MAX_RAW',500),self.assertRaisesRegex(ValueError,'bounded'):
            pdf.prepare(source,self.root/'small-prepare',[1])
        self.assertFalse((self.root/'small-prepare/closure.json').exists())
        self.assertFalse((self.root/'small-prepare/reading.json').exists())
        self.assertTrue((self.root/'small-prepare/failure.json').exists())

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'),'Poppler required')
    def test_expanded_context_fails_without_success_seal(self):
        from unittest.mock import patch
        source=self.make_pdf()
        reading=pdf.prepare(source,self.root/'prepared',[1])
        f=pdf.load(reading/'observations.json')['pages'][0]['fragments'][0]
        region=dict(id='context',page=1,box=f['box'],fragments=[f['id']])
        r=dict(regions=[region],cells=[dict(id='one',page=1,box=f['box'],fragments=[f['id']],bindings={f'context{i}':['context'] for i in range(100)})])
        with patch.object(pdf,'MAX_RAW',20000),self.assertRaisesRegex(ValueError,'bounded'):
            pdf.extract(reading,r,self.root/'expanded')
        self.assertFalse((self.root/'expanded/closure.json').exists())
        self.assertFalse((self.root/'expanded/rows.json').exists())
        self.assertTrue((self.root/'expanded/failure.json').exists())

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'),'Poppler required')
    def test_resealed_malformed_reader_metadata_is_rejected_before_tools(self):
        from unittest.mock import patch
        source=self.make_pdf();reading=pdf.prepare(source,self.root/'prepared',[1])
        original=pdf.load(reading/'reading.json');observations=pdf.load(reading/'observations.json')
        for mutate in ('empty_tools','empty_pages','wrong_route_tools','dpi','duplicate_pages','bool_page','source_hash','relative_tool','empty_version','upper_hash','extra_field','missing_field'):
            metadata=copy.deepcopy(original);observed=copy.deepcopy(observations)
            if mutate=='empty_tools':metadata['tools']={}
            if mutate=='empty_pages':metadata['pages']=[];observed['pages']=[]
            if mutate=='wrong_route_tools':metadata['route']='ocr'
            if mutate=='dpi':metadata['dpi']=72
            if mutate=='duplicate_pages':metadata['pages']=[1,1]
            if mutate=='bool_page':metadata['pages']=[True]
            if mutate=='source_hash':metadata['source_sha256']='not a sha'
            if mutate=='relative_tool':metadata['tools']['pdftoppm']['path']='bin/reader'
            if mutate=='empty_version':metadata['tools']['pdftoppm']['version']=' '
            if mutate=='upper_hash':metadata['tools']['pdftoppm']['sha256']='A'*64
            if mutate=='extra_field':metadata['invented']=True
            if mutate=='missing_field':del metadata['dpi']
            pdf.save(reading/'reading.json',metadata);pdf.save(reading/'observations.json',observed);pdf.seal(reading)
            for rerun in (False,True):
                with self.subTest(mutate=mutate,rerun=rerun),patch.object(pdf,'tool',side_effect=AssertionError('malformed metadata invoked tool')) as resolver:
                    with self.assertRaises(ValueError):pdf.validate(reading,rerun_reader=rerun)
                    resolver.assert_not_called()

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'),'Poppler required')
    def test_retained_replay_validates_receipt_without_requiring_tools(self):
        from unittest.mock import patch
        source=self.make_pdf();reading=pdf.prepare(source,self.root/'prepared',[1])
        metadata=pdf.load(reading/'reading.json')
        for receipt in metadata['tools'].values():receipt['path']='/offline-original-host/bin/reader'
        pdf.save(reading/'reading.json',metadata);pdf.seal(reading)
        with patch.object(pdf,'tool',side_effect=AssertionError('retained replay invoked tool')) as resolver:
            self.assertTrue(pdf.validate(reading)['validated']);resolver.assert_not_called()

    def make_pdf(self):
        path=self.root/'input.pdf';stream=b'BT /F1 12 Tf 10 100 Td (62.7) Tj ET'
        objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
        data=b'%PDF-1.4\n';offsets=[0]
        for i,obj in enumerate(objects,1):offsets.append(len(data));data+=str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
        start=len(data);data+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(f'{v:010d} 00000 n \n'.encode() for v in offsets[1:])+b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+str(start).encode()+b'\n%%EOF\n';path.write_bytes(data);return path

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'),'Poppler required')
    def test_actual_native_package_replay_relocation_and_tamper_rejection(self):
        source=self.make_pdf();reading=pdf.prepare(source,self.root/'prepared',[1])
        obs=json.loads((reading/'observations.json').read_text());f=obs['pages'][0]['fragments'][0]
        r=dict(regions=[],cells=[dict(id='one',page=1,box=f['box'],fragments=[f['id']],bindings={},supplied={},exclusions=[])])
        output=pdf.extract(reading,r,self.root/'extracted')
        self.assertTrue(pdf.validate(output,rerun_reader=True)['validated'])
        shutil.rmtree(reading);source.unlink();moved=self.root/'moved';shutil.move(output,moved)
        self.assertTrue(pdf.validate(moved)['validated'])
        rows=json.loads((moved/'rows.json').read_text());rows[0]['parsed']={'mean':'999','error':'1'}
        (moved/'rows.json').write_text(json.dumps(rows))
        # Even refreshing closure cannot make invented rows a replay of raw XML.
        pdf.seal(moved)
        with self.assertRaisesRegex(ValueError,'replay'):pdf.validate(moved)

    @unittest.skipUnless(shutil.which('pdftoppm') and shutil.which('tesseract'),
                         'Poppler and Tesseract required')
    def test_actual_ocr_package_replay_relocation_and_tamper_rejection(self):
        from unittest.mock import patch
        source = self.make_pdf()
        reading = pdf.prepare(source, self.root/'ocr-prepared', [1], route='ocr')
        observations = pdf.load(reading/'observations.json')
        self.assertEqual(observations['route'], 'ocr_estimate')
        fragments = observations['pages'][0]['fragments']
        self.assertTrue(fragments, 'actual Tesseract returned no readable words')
        self.assertIn('62.7', [f['text'] for f in fragments])
        self.assertTrue(all(-1 <= f['ocr_confidence'] <= 100 for f in fragments))
        self.assertIn('62.7', (reading/'raw/page-1.tsv').read_text())
        f = next(f for f in fragments if f['text'] == '62.7')
        recipe = dict(regions=[], cells=[dict(id='one', page=1, box=f['box'],
                      fragments=[f['id']], bindings={}, supplied={}, exclusions=[])])
        output = pdf.extract(reading, recipe, self.root/'ocr-extracted')
        self.assertTrue(pdf.validate(output, rerun_reader=True)['validated'])
        shutil.rmtree(reading)
        source.unlink()
        moved = self.root/'ocr-moved'
        shutil.move(output, moved)
        with patch.object(pdf, 'tool', side_effect=AssertionError('retained replay invoked tool')):
            self.assertTrue(pdf.validate(moved)['validated'])
        # A refreshed closure cannot make invented text a replay of actual TSV.
        changed = pdf.load(moved/'reading/observations.json')
        changed['pages'][0]['fragments'][0]['text'] = 'invented OCR text'
        pdf.save(moved/'reading/observations.json', changed)
        pdf.seal(moved/'reading')
        pdf.seal(moved)
        with self.assertRaisesRegex(ValueError, 'replay'):
            pdf.validate(moved)

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'),'Poppler required')
    def test_bounds_new_directories_and_source_hash(self):
        source=self.make_pdf()
        for pages in ([],[0],[True],[1]*30,[1,1]):
            with self.assertRaises(ValueError):pdf.prepare(source,self.root/'bad',pages)
        with self.assertRaises(ValueError):pdf.prepare(source,self.root,[1])
        p=pdf.prepare(source,self.root/'ok',[1])
        with self.assertRaises(ValueError):pdf.validate(p,expected_source_sha256='0'*64)
        with self.assertRaises(ValueError):pdf.prepare(source,self.root/'missing',[2])

if __name__=='__main__':unittest.main()
