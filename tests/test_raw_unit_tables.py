"""Generic tabular raw-unit fixtures, never scientific accuracy evidence."""
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from xml.sax.saxutils import escape

import test_raw_units as unit_fixtures
raw=unit_fixtures.raw
ROOT=unit_fixtures.ROOT
from test_xlsx_reader import workbook, worksheet, relationship


def xlsx_rows(rows):
    result=''
    for ri,row in enumerate(rows,1):
        cells=''
        for ci,value in enumerate(row):
            address=chr(65+ci)+str(ri)
            if ri==1 or ci==0:
                cells+='<c r="'+address+'" t="inlineStr"><is><t>'+escape(str(value))+'</t></is></c>'
            else:cells+='<c r="'+address+'"><v>'+str(value)+'</v></c>'
        result+='<row r="'+str(ri)+'">'+cells+'</row>'
    return result


class RawUnitTableTests(unittest.TestCase):
    def setUp(self):
        self.fixture=unit_fixtures.RawUnitTests();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root;self.rows=self.fixture.rows;self.recipe=copy.deepcopy(self.fixture.recipe)

    def tabular(self,format,rows=None,body=None):
        recipe=copy.deepcopy(self.recipe);recipe['schema_version']='raw-unit-recipe@2'
        table=recipe['table'];table.pop('body_child_index');table['format']=format
        if format=='xlsx':
            table.update(sheet_id='42',sheet_name='raw plots',reader_options=dict(encoding='utf-8',formulas='preserve_only',external_relationships='record_only'))
            payload=body if body is not None else workbook(xlsx_rows(rows or self.rows))
        else:
            table['reader_options']=dict(encoding='utf-8-sig',delimiter=',')
            stream=io.StringIO(newline='');csv.writer(stream,lineterminator='\n').writerows(rows or self.rows)
            payload=body if body is not None else stream.getvalue().encode()
        source=self.root/'input'/('values.'+format);source.write_bytes(payload)
        # Physical methods remain the existing real DOCX paragraph, not a fake table.
        recipe['sources'].append(dict(source_id='values',path=source.name,sha256=hashlib.sha256(payload).hexdigest()))
        table['source_id']='values'
        return recipe

    def summarize(self,recipe,name='raw'):
        return self.fixture.summarize(recipe,name)

    def assert_bad(self,recipe,name='bad'):
        with self.assertRaises((ValueError,TypeError,KeyError)):
            self.summarize(recipe,name)
        self.assertFalse((self.root/name).exists())

    def test_cross_format_same_unit_summaries_and_full_covariance(self):
        baseline=self.summarize(self.recipe,'docx');native=json.loads((baseline.parent/'derived.json').read_text())
        for format in ['xlsx','csv']:
            p=self.summarize(self.tabular(format),format);data=json.loads((p.parent/'derived.json').read_text())
            self.assertEqual(data['summaries'],native['summaries'])
            self.assertEqual([m['outcome_values'] for m in data['members']],[m['outcome_values'] for m in native['members']])
            self.assertTrue(raw.validate_summary(p)['validated'])
            self.assertNotIn('body_child_index',data['members'][0])
            self.assertEqual(data['members'][0]['physical_locator']['kind'],'xlsx_row' if format=='xlsx' else 'delimited_record')
            self.assertEqual(data['members'][0]['component_bindings']['a']['kind'],'xlsx_cell' if format=='xlsx' else 'delimited_cell')
            for measure in ['ROM','MD']:
                spec=copy.deepcopy(self.fixture.spec);spec['measure']=measure
                path=self.root/'spec.json';path.write_text(json.dumps(spec))
                d=raw.prepare(baseline,path,self.root/('docx-'+format+'-'+measure))
                t=raw.prepare(p,path,self.root/(format+'-'+measure))
                for filename in ['effects.csv','covariance.csv']:
                    self.assertEqual((d.parent/'prepared'/filename).read_bytes(),(t.parent/'prepared'/filename).read_bytes())
                bridge=json.loads((t.parent/'input.json').read_text());loc=json.loads(bridge['comparisons'][0]['treatment']['mean']['evidence']['locator'])
                self.assertEqual(loc['source_format'],format);self.assertNotIn('source_body_child_index',loc)
                self.assertTrue(raw.validate(t)['validated'])

    def test_tabular_signed_numeric_text_projection_and_native_evidence(self):
        for format in ['csv','xlsx']:
            rows=copy.deepcopy(self.rows);rows[1][1]='-5';rows[2][1]='-3';rows[1][2]='+2E+0'
            recipe=self.tabular(format,rows);recipe['groups'][0]['label']='=danger'
            recipe['adoption']['evidence']=[dict(source_id='values',locator=(dict(kind='xlsx_cell',sheet_id='42',cell='A1',value_source='resolved_text') if format=='xlsx' else dict(kind='delimited_cell',record=1,physical_cell=1)),quote='vessel')]
            p=self.summarize(recipe,'signed-'+format);data=json.loads((p.parent/'derived.json').read_text())
            self.assertEqual(data['members'][0]['component_tokens'],dict(a='-5',b='+2E+0'))
            with (p.parent/'derived.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
            self.assertEqual(rows[0]['mean'],'-4');self.assertEqual(rows[0]['label'],"'=danger")
            self.assertTrue(raw.validate_summary(p)['validated'])

    def test_plain_numeric_group_bindings_preserve_exact_native_lexemes(self):
        rows=xlsx_rows(self.rows)
        for ri,token in enumerate(['0','0','+1E+0','+1E+0','+1E+0','2.00','2.00'],2):
            old='<c r="A'+str(ri)+'" t="inlineStr"><is><t>'+self.rows[ri-1][0]+'</t></is></c>'
            rows=rows.replace(old,'<c r="A'+str(ri)+'"><v>'+token+'</v></c>')
        recipe=self.tabular('xlsx',body=workbook(rows))
        tokens={'c':'0','t':'+1E+0','z':'2.00'}
        for g in recipe['groups']:g['group_values']=[tokens[g['group_id']]]
        for m in recipe['members']:m['group_values']=[tokens[m['group_id']]]
        p=self.summarize(recipe);self.assertTrue(raw.validate_summary(p)['validated'])
        readings=json.loads((p.parent/'readings.json').read_text())
        self.assertEqual(readings['values']['sheets'][0]['rows'][3]['cells'][0]['raw_numeric'],'+1E+0')
        styles=['<cellXfs><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs>',
                '<cellXfs><xf numFmtId="0"/><xf numFmtId="9"/></cellXfs>',
                '<numFmts><numFmt numFmtId="164" formatCode="0,"/></numFmts><cellXfs><xf numFmtId="0"/><xf numFmtId="164"/></cellXfs>']
        for index,style in enumerate(styles):
            changed=self.tabular('xlsx',body=workbook(rows.replace('<c r="A2">','<c r="A2" s="1">'),styles=style))
            for g in changed['groups']:g['group_values']=[tokens[g['group_id']]]
            for m in changed['members']:m['group_values']=[tokens[m['group_id']]]
            self.assert_bad(changed,'bad-numeric-group-'+str(index))

    def test_explicit_schema_and_dialect_header_group_roster_rejections(self):
        for format in ['csv','xlsx']:
            recipe=self.tabular(format)
            changes=[lambda r:r['table'].pop('format'),lambda r:r['table'].pop('reader_options'),lambda r:r['table']['group_columns'][0].update(header='wrong'),lambda r:r['members'].pop(),lambda r:r['members'][1].update(row_index=2),lambda r:r['members'][0].update(group_values=['wrong']),lambda r:r['sources'].append(dict(r['sources'][-1],source_id='alias')),lambda r:r['groups'][0].update(source_reported_design_n=4),lambda r:r['table'].update(last_record_row=7)]
            if format=='xlsx':changes += [lambda r:r['table'].update(sheet_id='1'),lambda r:r['table'].update(sheet_name='wrong')]
            else:changes += [lambda r:r['table']['reader_options'].update(delimiter=';'),lambda r:r['table']['reader_options'].update(encoding='latin1')]
            for index,change in enumerate(changes):
                changed=copy.deepcopy(recipe);change(changed)
                with self.subTest(format=format,index=index):self.assert_bad(changed,'bad-'+format+str(index))

    def test_numeric_and_incomplete_domain_refusals(self):
        for format in ['csv','xlsx']:
            for index,bad in enumerate(['NaN','1 +/- 2','','1e1001','=1+1']):
                rows=copy.deepcopy(self.rows);rows[1][1]=bad
                if format=='xlsx' and bad not in ('','1e1001'):continue # invalid numeric XML rejected separately below
                self.assert_bad(self.tabular(format,rows),'bad-number-'+format+str(index))
        for index,body in enumerate([b'vessel,a,b\nblank,1\n',b'vessel,a,b\n\nblank,1,2\n',b'vessel,a,b\n"oops,1,2\n',b'\xff,1,2\n']):
            self.assert_bad(self.tabular('csv',body=body),'bad-csv'+str(index))
        rows=xlsx_rows(self.rows)
        alterations=[rows.replace('<v>1</v>','<f>1+0</f><v>1</v>',1),rows.replace(' r="B2"',' r="B2" s="0"',1),rows.replace('<c r="B2"><v>1</v></c>','',1),rows.replace('r="2"','r="9"',1),rows.replace('<c r="A2" t="inlineStr"><is><t>blank</t></is></c>','<c r="A2"><v>1</v></c>')]
        for index,rowxml in enumerate(alterations):
            styles='<cellXfs><xf numFmtId="14"/></cellXfs>' if index==1 else None
            self.assert_bad(self.tabular('xlsx',body=workbook(rowxml,styles=styles)),'bad-xlsx'+str(index))
        for index,extra in enumerate(['<mergeCells><mergeCell ref="A2:A3"/></mergeCells>','']):
            styles='<cellXfs><xf numFmtId="9"/></cellXfs>' if index==1 else None
            self.assert_bad(self.tabular('xlsx',body=workbook(rows,styles=styles,sheet_extra=extra)),'bad-style'+str(index))

    def test_unresolved_units_remain_excluded_and_native_quotes_are_checked(self):
        for format in ['csv','xlsx']:
            recipe=self.tabular(format);recipe['adoption'].update(status='unresolved',role='exclude')
            p=self.summarize(recipe,'unresolved-'+format)
            data=json.loads((p.parent/'derived.json').read_text())
            self.assertFalse(data['analysis_ready']);self.assertTrue(all(s['analysis_adopted_n'] is None for s in data['summaries']))
            spec=self.root/'spec.json';spec.write_text(json.dumps(self.fixture.spec))
            with self.assertRaises(ValueError):raw.prepare(p,spec,self.root/('excluded-'+format))
            recipe['adoption'].update(status='source_supported_independent',role='primary')
            recipe['adoption']['evidence']=[dict(source_id='values',locator=(dict(kind='xlsx_cell',sheet_id='42',cell='A1',value_source='resolved_text') if format=='xlsx' else dict(kind='delimited_cell',record=1,physical_cell=1)),quote='invented methods')]
            self.assert_bad(recipe,'bad-quote-'+format)

    def test_xlsx_text_numeric_custom_scaling_unknown_refused(self):
        rows=xlsx_rows(self.rows)
        bodies=[workbook(rows.replace('<c r="B2"><v>1</v></c>','<c r="B2" t="inlineStr"><is><t>1</t></is></c>')),
            workbook(rows,styles='<numFmts><numFmt numFmtId="164" formatCode="0.00%"/></numFmts><cellXfs><xf numFmtId="164"/></cellXfs>'),
            workbook(rows,styles='<cellXfs><xf numFmtId="199"/></cellXfs>')]
        for index,body in enumerate(bodies):self.assert_bad(self.tabular('xlsx',body=body),'typed-'+str(index))

    def test_explicit_sheet_selection_isolates_other_physical_sheet(self):
        rows=xlsx_rows(self.rows)
        other=xlsx_rows([['other','a','b'],['unselected',999,999]])
        body=workbook(rows,sheets='<sheet name="raw plots" sheetId="42" r:id="rActual"/><sheet name="other experiment" sheetId="9" r:id="rOther"/>',workbook_rels=relationship('rActual','worksheets/unusual7.xml')+relationship('rOther','worksheets/other.xml'),extra=[('xl/worksheets/other.xml',worksheet(other))])
        recipe=self.tabular('xlsx',body=body)
        p=self.summarize(recipe,'selected-sheet')
        data=json.loads((p.parent/'derived.json').read_text())
        readings=json.loads((p.parent/'readings.json').read_text())
        self.assertEqual(len(readings['values']['sheets']),2)
        self.assertEqual(len(data['members']),7)
        self.assertTrue(all(m['sheet_id']=='42' for m in data['members']))
        self.assertEqual(data['members'][0]['component_tokens'],dict(a='1',b='2'))
        self.assertTrue(raw.validate_summary(p)['validated'])
        recipe['table']['last_record_row']=7;self.assert_bad(recipe,'incomplete-selected-sheet')

    def test_tabular_rehashed_replay_and_relocated_cli(self):
        for format in ['csv','xlsx']:
            p=self.summarize(self.tabular(format),'portable-'+format)
            for name in ['derived.json','readings.json','raw-values.csv']:
                changed=self.root/('tamper-'+format+'-'+name);shutil.copytree(p.parent,changed)
                f=changed/name;f.write_bytes(f.read_bytes()+b' ');m=json.loads((changed/'summary.json').read_text());m['artifacts'][name]=raw.io.pin(changed,name);(changed/'summary.json').write_text(json.dumps(m))
                with self.assertRaisesRegex(ValueError,'replay'):raw.validate_summary(changed/'summary.json')
            moved=self.root/('moved-'+format);shutil.move(str(p.parent),moved)
            source=self.root/'input'/('values.'+format);source.unlink()
            result=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.raw_units','validate',str(moved/'summary.json')],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__':unittest.main()
