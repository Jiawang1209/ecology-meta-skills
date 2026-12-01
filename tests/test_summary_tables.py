"""Synthetic physical DOCX contracts; no scientific or real-paper accuracy claim."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.sax.saxutils import escape

from test_attachment_readers import docx, para, cell
try:
    from research_pipeline import summary_tables as adapter
except ImportError:
    adapter = None

ROOT = Path(__file__).resolve().parents[1]


class SummaryTableTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(adapter, 'summary_tables adapter is not implemented')
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inputs = self.root/'input'; self.inputs.mkdir()
        self.reset()

    def reset(self, tokens=None, extra='', nested=False, broken=False, blank=False):
        values = tokens or ['-1.20e+2 +/- +3E-1', '2 ± 0.2', '3 ± 0.3', '4 ± 0.4']
        grid = '<w:tblGrid>'+('<w:gridCol/>'*4)+'</w:tblGrid>'
        rows = '<w:tr>'+cell('Background')+cell('Time')+cell('Biomass', '<w:gridSpan w:val="2"/>')+'</w:tr>'
        rows += '<w:tr>'+cell('')+cell('')+cell('Control')+cell('Treatment')+'</w:tr>'
        a = cell('Soil A', '<w:vMerge w:val="restart"/>' if not blank else '')
        b = cell('', '<w:vMerge/>' if not blank else '')
        if broken: a = cell('Soil A')
        rows += '<w:tr>'+a+cell('Day 1')+cell(escape(values[0]))+cell(escape(values[1]))+'</w:tr>'
        rows += '<w:tr>'+b+cell('Day 2')+cell(escape(values[2]))+cell(escape(values[3]))+'</w:tr>'
        if nested: rows = rows.replace(para('Day 1'), para('Day 1')+'<w:tbl><w:tr>'+cell('hidden')+'</w:tr></w:tbl>')
        body = para('Results are mean ± standard error; n=6 independent plots; units g; cohort Soil A, Day 1.')+'<w:tbl>'+grid+rows+'</w:tbl>'+extra
        source = self.inputs/'source.docx'; source.write_bytes(docx(body))
        reading = adapter_read(source)
        self.cells = {(r['row_index'], c['grid_column_start']):c for r in reading['tables'][0]['rows'] for c in r['cells']}
        self.recipe = dict(schema_version='summary-table-recipe@1', sources=[dict(source_id='s',path='source.docx',sha256=hashlib.sha256(source.read_bytes()).hexdigest())], table=dict(source_id='s',table_id='T1',header_rows=[1,2],data_rows=[3,4],value_columns=[3,4]),bindings=[])
        self.bind('outcome','Biomass',[3,4],[3,4],1,3,'header')
        self.bind('treatment','Control',[3,4],[3],2,3,'header')
        self.bind('treatment','Treatment',[3,4],[4],2,4,'header')
        self.bind('background','Soil A',[3,4],[3,4],3,1,'row')
        for r in [3,4]: self.bind('time','Day '+str(r-2),[r],[3,4],r,2,'row')

    def bind(self, field, value, rows, columns, r=None, c=None, kind='document', source_text=None):
        quote = self.cells[(r,c)]['text'] if r else 'Results are mean ± standard error; n=6 independent plots; units g; cohort Soil A, Day 1.'
        locator = self.cells[(r,c)]['locator'] if r else dict(kind='docx_block',body_child_index=1)
        b = dict(field=field,value=value,rows=rows,columns=columns,kind=kind,source_text=source_text or value,evidence=dict(source_id='s',locator=copy.deepcopy(locator),quote=quote),rationale='Synthetic source interpretation, subject to review')
        self.recipe['bindings'].append(b); return b

    def replace_caption(self, old, new):
        import io,zipfile
        source=self.inputs/'source.docx'
        with zipfile.ZipFile(source) as z:
            members=[(name,z.read(name).replace(old.encode(),new.encode())) for name in z.namelist()]
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            for name,payload in members:z.writestr(name,payload)
        source.write_bytes(stream.getvalue())
        self.recipe['sources'][0]['sha256']=hashlib.sha256(stream.getvalue()).hexdigest()
        for b in self.recipe['bindings']:b['evidence']['quote']=b['evidence']['quote'].replace(old,new)

    def run_recipe(self, name='package'):
        p=self.inputs/'recipe.json'; p.write_text(json.dumps(self.recipe))
        return adapter.extract(p,self.root/name)

    def bad(self, name='bad'):
        with self.assertRaises(ValueError): self.run_recipe(name)
        self.assertFalse((self.root/name).exists())

    def test_native_headers_vmerge_distinct_time_and_unknown_identity(self):
        p=self.run_recipe(); d=json.loads((p.parent/'rows.json').read_text())
        self.assertEqual(len(d['rows']),4)
        self.assertEqual([r['time'] for r in d['rows']],['Day 1','Day 1','Day 2','Day 2'])
        self.assertEqual({r['background'] for r in d['rows']},{'Soil A'})
        self.assertEqual(d['rows'][0]['centre'],'-1.20e+2'); self.assertEqual(d['rows'][0]['error'],'+3E-1')
        self.assertIsNone(d['rows'][0]['centre_kind']); self.assertIsNone(d['rows'][0]['n'])
        self.assertFalse(d['analysis_ready']); self.assertFalse(d['human_reviewed'])
        self.assertTrue(adapter.validate(p)['validated'])

    def test_explicit_mean_se_and_same_cohort_n(self):
        self.bind('centre_kind','mean',[3,4],[3,4],source_text='mean')
        self.bind('error_kind','SE',[3,4],[3,4],source_text='standard error')
        self.bind('unit','g',[3,4],[3,4],source_text='g')
        b=self.bind('n','6',[3],[3],source_text='6'); b.update(counting_unit='independent plots',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
        p=self.run_recipe(); rows=json.loads((p.parent/'rows.json').read_text())['rows']
        self.assertEqual(rows[0]['n'],'6'); self.assertEqual(rows[0]['error_kind'],'SE')
        self.assertTrue(rows[0]['source_bundle_complete']); self.assertIsNone(rows[1]['n'])

    def test_wrong_header_col_table_quote_hash_and_band_refused(self):
        base=copy.deepcopy(self.recipe)
        changes=[lambda r:r['bindings'][1]['evidence'].update(locator=self.cells[2,4]['locator']),lambda r:r['table'].update(table_id='T2'),lambda r:r['bindings'][0]['evidence'].update(quote='fake'),lambda r:r['sources'][0].update(sha256='0'*64),lambda r:r['table'].update(header_rows=[1])]
        for i,change in enumerate(changes):
            self.recipe=copy.deepcopy(base);change(self.recipe);self.bad('wrong'+str(i))

    def test_arbitrary_blank_and_broken_merge_refused(self):
        self.reset(blank=True); self.bad('blank')
        self.reset(broken=True); self.bad('broken')

    def test_cross_time_cohort_n_conflicting_scope_and_identity_refused(self):
        b=self.bind('n','6',[3,4],[3],source_text='6'); b.update(counting_unit='plots',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
        self.bad('cross-time'); self.recipe['bindings'].pop()
        self.bind('time','Day 2',[3],[3],4,2,'row'); self.bad('cross-row')
        self.recipe['bindings'].pop(); self.bind('error_kind','SD',[3],[3],3,3,'row',source_text='0.2'); self.bad('identity')

    def test_selected_nested_refused_but_outside_drawing_retained(self):
        self.reset(nested=True); self.bad('nested')
        self.reset(extra='<w:p><w:r><w:drawing/></w:r></w:p>')
        p=self.run_recipe(); audit=json.loads((p.parent/'audit.json').read_text())
        self.assertTrue(audit['source_warnings']['s'])

    def test_full_token_suffix_missing_negative_error_remain_gaps(self):
        self.reset(tokens=['1 ± 2a','', '1 ± -2','1 ± 2 (5%)'])
        p=self.run_recipe(); rows=json.loads((p.parent/'rows.json').read_text())['rows']
        self.assertEqual(len(rows),4); self.assertTrue(all(r['centre'] is None for r in rows))
        self.assertEqual([r['raw'] for r in rows],['1 ± 2a','','1 ± -2','1 ± 2 (5%)'])
        self.assertTrue(all('unsupported_combined_token' in r['gaps'] for r in rows))

    def test_header_conflict_and_unaccounted_intervening_header_refused(self):
        self.bind('outcome','Treatment',[3,4],[4],2,4,'header'); self.bad('conflict')
        self.recipe['bindings'].pop(); self.recipe['bindings']=[b for b in self.recipe['bindings'] if b['value']!='Control']; self.bad('missing-header')

    def test_nonmean_centre_remains_unadopted(self):
        self.bind('centre_kind','other',[3,4],[3,4],source_text='Results')
        p=self.run_recipe(); rows=json.loads((p.parent/'rows.json').read_text())['rows']
        self.assertTrue(all(r['centre_kind']=='other' and not r['source_bundle_complete'] for r in rows))
        self.assertNotIn('mean',rows[0])

    def test_audit_separates_parsed_pairs_from_mean_error_and_complete_bundles(self):
        p=self.run_recipe();audit=json.loads((p.parent/'audit.json').read_text())
        self.assertIn('parsed_pair_count',audit);self.assertEqual(audit['parsed_pair_count'],4)
        self.assertEqual(audit['mean_error_pair_count'],0)
        self.assertEqual(audit['complete_source_bundle_count'],0)

    def test_omitted_intervening_header_and_nonliteral_n_refused(self):
        self.recipe['table']['header_rows']=[1]
        self.recipe['bindings']=[b for b in self.recipe['bindings'] if b['field']!='treatment']
        self.bad('omitted-header')

    def test_numeric_substring_is_not_explicit_n(self):
        b=self.bind('n','6',[3],[3],source_text='6');b.update(counting_unit='plots',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
        # The physical paragraph says n=6; selecting a digit from a different count is refused.
        b['value']='1';b['source_text']='1'
        # Source has Day 1, so this does not test a numeric substring: change actual source first.
        source=self.inputs/'source.docx';payload=source.read_bytes()
        import zipfile,io
        with zipfile.ZipFile(io.BytesIO(payload)) as z:members=[(n,z.read(n).replace(b'n=6 ',b'n=16 ')) for n in z.namelist()]
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            for n,data in members:z.writestr(n,data)
        source.write_bytes(out.getvalue());self.recipe['sources'][0]['sha256']=hashlib.sha256(out.getvalue()).hexdigest()
        b['value']='6';b['source_text']='6';b['evidence']['quote']=b['evidence']['quote'].replace('n=6 ','n=16 ')
        self.bad('substring-n')

    def test_n_counting_unit_and_known_conflicting_caption_context_refused(self):
        b=self.bind('n','6',[3],[3],source_text='6');b.update(counting_unit='bananas',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
        self.bad('invented-counting-unit');b['counting_unit']='plots'
        source=self.inputs/'source.docx'
        import zipfile,io
        with zipfile.ZipFile(source) as z:members=[(n,z.read(n).replace(b'cohort Soil A, Day 1.',b'cohort Soil A, Day 2.')) for n in z.namelist()]
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            for n,data in members:z.writestr(n,data)
        source.write_bytes(out.getvalue());self.recipe['sources'][0]['sha256']=hashlib.sha256(out.getvalue()).hexdigest()
        b['evidence']['quote']=b['evidence']['quote'].replace('cohort Soil A, Day 1.','cohort Soil A, Day 2.')
        self.bad('conflicting-caption-cohort')

    def test_n_never_salvages_signed_exponent_percent_grouped_or_fraction_prefix(self):
        for index,token in enumerate(['-6','+6','6e2','6%','6,000','6/12']):
            with self.subTest(token=token):
                self.reset()
                b=self.bind('n','6',[3],[3],source_text='6')
                b.update(counting_unit='independent plots',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
                self.replace_caption('n=6 independent plots','n='+token+' independent plots')
                self.bad('noninteger-n-'+str(index))

    def test_n_multi_cohort_quote_cannot_disambiguate_counts(self):
        for row,time in [(3,'Day 1'),(4,'Day 2')]:
            with self.subTest(time=time):
                self.reset()
                b=self.bind('n','6',[row],[3],source_text='6')
                b.update(counting_unit='independent plots',cohort=dict(treatment='Control',time=time,background='Soil A'))
                old=b['evidence']['quote']
                self.replace_caption(old,'n=6 independent plots for Soil A Day 1; n=9 independent plots for Soil A Day 2')
                self.bad('ambiguous-n-'+str(row))
        self.reset()
        b=self.bind('n','6',[3],[3],source_text='6')
        b.update(counting_unit='independent plots',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
        self.replace_caption(b['evidence']['quote'],'n=6 independent plots.')
        p=self.run_recipe('general-n')
        self.assertEqual(json.loads((p.parent/'rows.json').read_text())['rows'][0]['n'],'6')

    def test_foreign_unit_requires_whole_self_describing_label_not_prose(self):
        for index,text in enumerate(['The Biomass was measured in g.','Biomass (g) increased with treatment.','g and Biomass']):
            with self.subTest(text=text):
                extra='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell(text)+'</w:tr></w:tbl>'
                self.reset(extra=extra)
                native=adapter_read(self.inputs/'source.docx')['tables'][1]['rows'][0]['cells'][0]
                b=self.bind('unit','g',[3,4],[3,4]);b['evidence']=dict(source_id='s',locator=native['locator'],quote=native['text'])
                self.bad('foreign-prose-'+str(index))
        extra='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell('row1')+'</w:tr><w:tr>'+cell('row2')+'</w:tr><w:tr>'+cell('  Biomass\n ( g )  ')+'</w:tr></w:tbl>'
        self.reset(extra=extra)
        native=adapter_read(self.inputs/'source.docx')['tables'][1]['rows'][2]['cells'][0]
        b=self.bind('unit','g',[3,4],[3,4]);b['evidence']=dict(source_id='s',locator=native['locator'],quote=native['text'])
        p=self.run_recipe('literal-label-row3');self.assertTrue(adapter.validate(p)['validated'])

    def test_foreign_unit_label_allows_only_narrow_postfix_footnotes(self):
        for index,text in enumerate(['Biomass* (g)','Biomass† (g)','Biomass (g)‡','Biomass*** (g)']):
            with self.subTest(text=text):
                extra='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell(text)+'</w:tr></w:tbl>'
                self.reset(extra=extra)
                native=adapter_read(self.inputs/'source.docx')['tables'][1]['rows'][0]['cells'][0]
                b=self.bind('unit','g',[3,4],[3,4]);b['evidence']=dict(source_id='s',locator=native['locator'],quote=native['text'])
                try:p=self.run_recipe('footnote-'+str(index))
                except ValueError as exc:self.fail('Narrow footnote label support missing: '+str(exc))
                self.assertTrue(adapter.validate(p)['validated'])
        for index,text in enumerate(['*Biomass (g)','Biomass NOTE (g)','Biomass (g) means grams']):
            with self.subTest(text=text):
                extra='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell(text)+'</w:tr></w:tbl>'
                self.reset(extra=extra)
                native=adapter_read(self.inputs/'source.docx')['tables'][1]['rows'][0]['cells'][0]
                b=self.bind('unit','g',[3,4],[3,4]);b['evidence']=dict(source_id='s',locator=native['locator'],quote=native['text'])
                self.bad('foreign-not-postfix-'+str(index))

    def test_malformed_binding_and_pin_rejected_as_validation_errors(self):
        self.recipe['bindings'][0]=[];self.bad('malformed-binding');self.reset()
        p=self.run_recipe();m=json.loads(p.read_text());m['artifacts']['rows.json']=[];p.write_text(json.dumps(m))
        with self.assertRaises(ValueError):adapter.validate(p)

    def test_json_duplicate_keys_bounded_input_and_rebased_original_tamper(self):
        p=self.inputs/'duplicate.json';p.write_text('{"schema_version":"a","schema_version":"b"}')
        with self.assertRaises(ValueError):adapter.extract(p,self.root/'dup-json')
        source=self.inputs/'source.docx'
        with source.open('wb') as stream:stream.truncate(32*1024*1024+1)
        with self.assertRaises(ValueError):adapter.inspect(source,self.root/'large')
        self.reset();p=self.run_recipe();(p.parent/'recipe.original.json').write_text('{}')
        manifest=json.loads(p.read_text());manifest['artifacts']['recipe.original.json']=adapter.io.pin(p.parent,'recipe.original.json');p.write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):adapter.validate(p)

    def test_installed_poppler_optional_pinned_context_replays(self):
        if not all(shutil.which(t) for t in ('pdfinfo','pdftotext')):self.skipTest('Optional installed Poppler unavailable; no PDF context claim')
        stream=b'BT /F1 12 Tf 72 720 Td (Units g) Tj ET'
        objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
        payload=b'%PDF-1.4\n';offsets=[]
        for i,obj in enumerate(objects,1):offsets.append(len(payload));payload+=str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
        xref=len(payload);payload+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(('%010d 00000 n \n'%o).encode() for o in offsets)+b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+str(xref).encode()+b'\n%%EOF\n'
        pdf=self.inputs/'context.pdf';pdf.write_bytes(payload)
        self.recipe['sources'].append(dict(source_id='pdf',path=pdf.name,sha256=hashlib.sha256(payload).hexdigest()))
        b=self.bind('unit','g',[3,4],[3,4]);b['evidence']=dict(source_id='pdf',locator=dict(kind='pdf_lines',physical_page=1,first_line=1,last_line=1),quote='Units g')
        p=self.run_recipe();self.assertTrue(adapter.validate(p)['validated'])
        b['evidence']['locator']['physical_page']=2;self.bad('wrong-pdf-page')

    def test_each_point_accounts_for_whole_header_band(self):
        self.recipe['bindings']=[b for b in self.recipe['bindings'] if b['field'] not in ('outcome','treatment')]
        self.bind('outcome','Biomass',[3],[3,4],1,3,'header')
        self.bind('outcome','Control',[4],[3],2,3,'header')
        self.bind('outcome','Treatment',[4],[4],2,4,'header')
        self.bad('split-conflicting-headers')

    def test_boolean_paragraph_locator_is_not_physical_index(self):
        b=self.bind('unit','g',[3,4],[3,4]);b['evidence']['locator']['body_child_index']=True
        self.bad('boolean-locator')

    def test_cross_table_unit_requires_same_literal_outcome_and_unit_only(self):
        extra='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell('Biomass (g)')+'</w:tr></w:tbl>'
        self.reset(extra=extra)
        source=self.inputs/'source.docx';native=adapter_read(source)['tables'][1]['rows'][0]['cells'][0]
        b=self.bind('unit','g',[3,4],[3,4]);b['evidence']=dict(source_id='s',locator=native['locator'],quote=native['text'])
        try:p=self.run_recipe()
        except ValueError as exc:self.fail('Same-outcome cross-table unit support missing: '+str(exc))
        self.assertEqual({r['unit'] for r in json.loads((p.parent/'rows.json').read_text())['rows']},{'g'})
        for field in ['time','treatment','n','centre_kind','error_kind']:
            changed=copy.deepcopy(b);changed['field']=field
            values={'time':'Day 1','treatment':'Control','centre_kind':'mean','error_kind':'SE'}
            if field in values:changed.update(value=values[field],source_text=values[field])
            if field=='n':changed.update(value='6',source_text='6',counting_unit='plots',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
            self.recipe['bindings'][-1]=changed;self.bad('foreign-'+field)
        self.reset(extra=extra.replace('Biomass (g)','Chlorophyll (g)'))
        native=adapter_read(self.inputs/'source.docx')['tables'][1]['rows'][0]['cells'][0]
        b=self.bind('unit','g',[3,4],[3,4]);b['evidence']=dict(source_id='s',locator=native['locator'],quote=native['text'])
        self.bad('foreign-outcome')

    def test_tamper_resealed_report_still_recomputed(self):
        p=self.run_recipe(); data=json.loads((p.parent/'rows.json').read_text());data['rows'][0]['centre']='999'
        (p.parent/'rows.json').write_text(json.dumps(data)); manifest=json.loads(p.read_text());manifest['artifacts']['rows.json']=adapter.io.pin(p.parent,'rows.json');p.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'replay'): adapter.validate(p)

    def test_missing_closure_unsafe_symlink_duplicates_and_overwrite_refused(self):
        p=self.run_recipe(); (p.parent/'extra.txt').write_text('extra')
        with self.assertRaises(ValueError):adapter.validate(p)
        (p.parent/'extra.txt').unlink();(p.parent/'sources/source-0001.docx').unlink()
        with self.assertRaises(ValueError):adapter.validate(p)
        self.recipe['sources'].append(dict(self.recipe['sources'][0],source_id='alias'));self.bad('duplicate')
        self.recipe['sources'].pop();self.recipe['sources'][0]['path']='../input/source.docx';self.bad('unsafe')
        self.recipe['sources'][0]['path']='linked.docx';(self.inputs/'linked.docx').symlink_to(self.inputs/'source.docx');self.bad('link')

    def test_moved_package_cli_and_inspection_replay(self):
        p=self.run_recipe(); inspected=adapter.inspect(self.inputs/'source.docx',self.root/'inspection')
        self.assertTrue(adapter.validate(inspected)['validated'])
        shutil.rmtree(self.inputs); moved=self.root/'moved';shutil.move(p.parent,moved)
        result=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.summary_tables','validate',str(moved/'package.json')],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr); self.assertTrue(json.loads(result.stdout)['validated'])
        with self.assertRaises(ValueError):adapter.inspect(inspected.parent/'sources/source-0001.docx',inspected.parent)


def adapter_read(source):
    from research_pipeline import review_support
    import attachment_readers
    return attachment_readers.read_docx(source.read_bytes())


if __name__=='__main__':unittest.main()
