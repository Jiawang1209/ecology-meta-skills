"""Source-pinned physical raw values and replayed descriptive summaries."""
import copy
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import test_xlsx_reader as fixtures
try:
    from research_pipeline import raw_summaries as raw
except ImportError:
    raw = None


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def text_cell(cell, text):
    return '<c r="'+cell+'" t="inlineStr"><is><t>'+text+'</t></is></c>'


class RawSummaryTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(raw, 'bounded raw-summary implementation is missing')
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.inputs = self.root/'inputs'; self.inputs.mkdir()
        self.source = self.inputs/'source.xlsx'
        self.make_source()
        self.recipe = self.inputs/'recipe.json'
        self.write_recipe(self.recipe_data())

    def make_source(self, values=('1.00', '2', '3', '4'), special=None, styles=None, row_attrs='', explicit=False):
        rows = '<row r="1">'+text_cell('A1','Treatment')+text_cell('B1','SOC g/kg')+text_cell('C1','Harvest')+'</row>'
        for n, value in enumerate(values, 2):
            cell = special if n == 2 and special is not None else '<c r="B'+str(n)+'"'+(' s="0"' if explicit else '')+'><v>'+value+'</v></c>'
            rows += '<row r="'+str(n)+'" '+row_attrs+'>'+text_cell('A'+str(n),'CK')+cell+text_cell('C'+str(n),'Wheat')+'</row>'
        self.source.write_bytes(fixtures.workbook(rows, styles=styles))

    def evidence(self):
        return dict(source_id='raw', locator=dict(kind='xlsx_cell',sheet_id='42',cell='B1'),quote='SOC g/kg',page=None)

    def recipe_data(self):
        return dict(schema_version='raw-summary-recipe@1', sources=[dict(source_id='raw',path='source.xlsx',sha256=digest(self.source))], groups=[dict(
            group_id='soc-ck', context=dict(study='A01',treatment='CK',time='Harvest',outcome='SOC',unit='g/kg',normalization='dry soil',scope='target'),
            source_id='raw',sheet_id='42',value_cells=['B2','B3','B4','B5'],binding_cells=[dict(role='header',cell='B1',text='SOC g/kg')]+[dict(role=role,cell=col+str(n),text=label) for n in range(2,6) for role,col,label in [('group','A','CK'),('time','C','Wheat')]],
            value_role='raw_replicate',evidence=[self.evidence()],independence=dict(mode='unresolved',rationale='No row-to-plot identifiers',evidence=[]),dependency_context='No recovered plot identifiers; shared controls remain dependent')])

    def write_recipe(self, data):
        self.recipe.write_text(json.dumps(data),encoding='utf-8')

    def summarize(self, data=None, name='result'):
        if data is not None: self.write_recipe(data)
        return raw.summarize_recipe(self.recipe,self.root/name)

    def read(self,path):
        return json.loads(Path(path).read_text())

    def derived(self,path):
        return self.read(Path(path).parent/'derived.json')['groups'][0]

    def test_real_descriptive_numbers_no_analysis_n_or_se_without_assumption(self):
        path=self.summarize(); group=self.derived(path)
        self.assertEqual(group['observation_count'],4)
        self.assertEqual(Decimal(group['mean']),Decimal('2.5'))
        with localcontext() as ctx:
            ctx.prec=60
            self.assertLess(abs(Decimal(group['sample_sd'])-(Decimal(5)/3).sqrt()),Decimal('1e-48'))
        self.assertIsNone(group['conditional_se']); self.assertIsNone(group['analysed_n'])
        self.assertFalse(group['analysis_ready']); self.assertFalse(group['human_reviewed'])
        self.assertEqual(group['value_origin'],'researcher_derived')
        self.assertNotIn('se',group)
        self.assertEqual(group['values'][0]['raw_numeric'],'1.00')
        self.assertTrue(raw.validate_summary(path)['validated'])

    def test_explicit_independence_is_conditional_and_preserves_rationale(self):
        data=self.recipe_data(); data['groups'][0]['independence']=dict(mode='assumed_independent_rows',rationale='Assume each physical row is a different experimental unit; identifiers absent',evidence=[self.evidence()])
        group=self.derived(self.summarize(data))
        with localcontext() as ctx:
            ctx.prec=60
            self.assertLess(abs(Decimal(group['conditional_se'])-Decimal(group['sample_sd'])/2),Decimal('1e-48'))
        self.assertEqual(group['independence'],data['groups'][0]['independence'])
        self.assertIsNone(group['analysed_n'])

    def test_singleton_has_null_sd_and_conditional_se(self):
        data=self.recipe_data(); data['groups'][0]['value_cells']=['B2']
        group=self.derived(self.summarize(data))
        self.assertEqual(group['observation_count'],1); self.assertEqual(Decimal(group['mean']),1)
        self.assertIsNone(group['sample_sd']); self.assertIsNone(group['conditional_se'])

    def test_original_lexemes_general_and_two_decimals_retaining_inheritance_metadata(self):
        styles='<cellStyleXfs><xf numFmtId="0"/></cellStyleXfs><cellXfs><xf numFmtId="2" xfId="0" applyNumberFormat="1"/></cellXfs>'
        self.make_source(values=('001.20e+2','2','3','4'),styles=styles,explicit=True)
        group=self.derived(self.summarize(self.recipe_data()))
        self.assertEqual(group['values'][0]['raw_numeric'],'001.20e+2')
        self.assertTrue(group['values'][0]['style']['needs_review'])
        self.assertFalse(group['values'][0]['numeric_eligible'])
        self.assertEqual(Decimal(group['mean']),Decimal('32.25'))
        readings=self.read(self.root/'result/readings.json')
        self.assertTrue(readings['raw']['warnings'])

    def test_formulas_caches_boolean_date_text_blank_rejected(self):
        cases=['<c r="B2"><f>1+1</f><v>2</v></c>','<c r="B2"><f>1+1</f></c>','<c r="B2" t="b"><v>1</v></c>','<c r="B2" t="d"><v>2020-01-01</v></c>','<c r="B2" t="str"><v>12</v></c>','<c r="B2"/>']
        for i,cell in enumerate(cases):
            with self.subTest(cell=cell):
                self.make_source(special=cell)
                with self.assertRaises(ValueError):self.summarize(self.recipe_data(),name='bad'+str(i))
                self.assertFalse((self.root/('bad'+str(i))).exists())

    def test_date_percent_scaled_custom_number_formats_rejected(self):
        for n,fmt in enumerate((14,9,10,3,4,164)):
            with self.subTest(fmt=fmt):
                custom='<numFmts><numFmt numFmtId="164" formatCode="0.00"/></numFmts>' if fmt==164 else ''
                self.make_source(styles=custom+'<cellXfs><xf numFmtId="'+str(fmt)+'"/></cellXfs>')
                with self.assertRaises(ValueError):self.summarize(self.recipe_data(),name='bad'+str(n))

    def test_nonfinite_or_extreme_numeric_lexemes_rejected(self):
        for i,value in enumerate(('NaN','INF','1e999999','1e-999999')):
            self.make_source(values=(value,'2','3','4'))
            with self.assertRaises(ValueError):self.summarize(self.recipe_data(),name='bad'+str(i))

    def test_bad_pin_missing_or_changed_binding_cell_and_empty_selection_rejected(self):
        mutations=[lambda d:d['sources'][0].update(sha256='0'*64),lambda d:d['groups'][0]['binding_cells'][0].update(text='SOC mg/kg'),lambda d:d['groups'][0]['binding_cells'][0].update(cell='Z99'),lambda d:d['groups'][0].update(value_cells=['B99']),lambda d:d['groups'][0].update(value_cells=[]),lambda d:d['groups'][0].update(sheet_id='1')]
        for i,mutate in enumerate(mutations):
            data=self.recipe_data(); mutate(data)
            with self.subTest(case=i), self.assertRaises(ValueError):self.summarize(data,name='bad'+str(i))

    def test_duplicate_cells_groups_sources_and_same_outcome_reuse_rejected(self):
        mutations=[lambda d:d['groups'][0]['value_cells'].append('B2'),lambda d:d['groups'].append(copy.deepcopy(d['groups'][0])),lambda d:d['sources'].append(copy.deepcopy(d['sources'][0])),lambda d:d['groups'].append(dict(copy.deepcopy(d['groups'][0]),group_id='different-context',context=dict(d['groups'][0]['context'],treatment='other')))]
        for i,mutate in enumerate(mutations):
            data=self.recipe_data(); mutate(data)
            with self.subTest(case=i), self.assertRaises(ValueError):self.summarize(data,name='bad'+str(i))

    def test_assumption_requires_nonempty_rationale_and_registered_evidence(self):
        for i,independence in enumerate((dict(mode='assumed_independent_rows',rationale='',evidence=[self.evidence()]),dict(mode='assumed_independent_rows',rationale='assumed',evidence=[]),dict(mode='measured',rationale='yes',evidence=[]))):
            data=self.recipe_data(); data['groups'][0]['independence']=independence
            with self.assertRaises(ValueError):self.summarize(data,name='bad'+str(i))
        data=self.recipe_data();data['groups'][0]['evidence'][0]['source_id']='unregistered'
        with self.assertRaises(ValueError):self.summarize(data,name='unregistered')
        data=self.recipe_data();data['groups'][0]['evidence'][0]['quote']='wrong quote'
        with self.assertRaises(ValueError):self.summarize(data,name='wrongquote')

    def test_exact_schema_roles_and_context_required(self):
        mutations=[lambda d:d.update(extra=True),lambda d:d['groups'][0].update(value_role='author_mean'),lambda d:d['groups'][0]['context'].update(scope='acid_PHOS'),lambda d:d['groups'][0]['context'].pop('time'),lambda d:d['groups'][0].update(binding_cells=[]),lambda d:d['groups'][0]['binding_cells'][0].update(role='imagined')]
        for i,mutate in enumerate(mutations):
            data=self.recipe_data();mutate(data)
            with self.assertRaises(ValueError):self.summarize(data,name='bad'+str(i))

    def test_related_scope_and_dependency_context_are_preserved_without_mapping(self):
        data=self.recipe_data();data['groups'][0]['context'].update(outcome='PHOS',scope='related')
        group=self.derived(self.summarize(data))
        self.assertEqual(group['context'],data['groups'][0]['context'])
        self.assertEqual(group['dependency_context'],data['groups'][0]['dependency_context'])

    def test_allowlist_copy_original_pin_and_moved_replay_after_originals_removed(self):
        (self.inputs/'private.txt').write_text('must not copy')
        original=self.recipe.read_bytes();path=self.summarize()
        manifest=self.read(path)
        self.assertEqual(manifest['original_recipe_pin']['sha256'],hashlib.sha256(original).hexdigest())
        self.assertEqual((path.parent/'recipe.original.json').read_bytes(),original)
        self.assertEqual(sorted(p.name for p in (path.parent/'sources').iterdir()),['source-0001.xlsx'])
        self.assertFalse(any(p.name=='private.txt' for p in path.parent.rglob('*')))
        shutil.rmtree(self.inputs);shutil.move(path.parent,self.root/'moved')
        self.assertTrue(raw.validate_summary(self.root/'moved/summary.json')['validated'])

    def test_tampered_derived_and_reading_fail_even_after_repinning(self):
        path=self.summarize(); original_manifest=path.read_bytes()
        for filename,mutate in [('derived.json',lambda d:d['groups'][0].update(mean='999')),('readings.json',lambda d:d['raw']['sheets'][0]['rows'][1]['cells'][1].update(raw_numeric='999'))]:
            target=path.parent/filename; original=target.read_bytes();data=self.read(target);mutate(data);target.write_text(json.dumps(data))
            manifest=json.loads(original_manifest);manifest['artifacts'][filename]=raw.io.pin(path.parent,filename);raw.io.write_json(path,manifest)
            with self.assertRaises(ValueError):raw.validate_summary(path)
            target.write_bytes(original);path.write_bytes(original_manifest)

    def test_changed_retained_source_and_recipe_binding_rejected(self):
        path=self.summarize(); data=self.read(path.parent/'recipe.json');data['groups'][0]['binding_cells'][0]['text']='bad';raw.io.write_json(path.parent/'recipe.json',data)
        manifest=self.read(path);manifest['recipe_pin']=raw.io.pin(path.parent,'recipe.json');raw.io.write_json(path,manifest)
        with self.assertRaises(ValueError):raw.validate_summary(path)

    def test_overwrite_symlink_and_nested_outputs_rejected(self):
        path=self.summarize()
        with self.assertRaises(ValueError):self.summarize()
        with self.assertRaises(ValueError):raw.summarize_recipe(self.recipe,self.inputs/'nested')
        link=self.root/'linked';link.symlink_to(self.root/'result',target_is_directory=True)
        with self.assertRaises(ValueError):raw.summarize_recipe(self.recipe,link/'nested')
        self.source.rename(self.inputs/'real.xlsx');self.source.symlink_to(self.inputs/'real.xlsx')
        with self.assertRaises(ValueError):raw.summarize_recipe(self.recipe,self.root/'bad-source')

    def test_package_closure_and_symlink_tampering_rejected(self):
        path=self.summarize();extra=path.parent/'unexpected.txt';extra.write_text('bad')
        with self.assertRaises(ValueError):raw.validate_summary(path)
        extra.unlink();target=path.parent/'derived.json';target.rename(self.root/'hidden.json');target.symlink_to(self.root/'hidden.json')
        with self.assertRaises(ValueError):raw.validate_summary(path)

    def test_inspect_preserves_physical_cells_and_replays_after_move(self):
        path=raw.inspect_workbook(self.source,self.root/'inspect')
        readings=self.read(path.parent/'readings.json')
        self.assertEqual(readings['raw']['sheets'][0]['sheet_id'],'42')
        self.assertEqual(readings['raw']['cell_count'],15)
        self.assertTrue(raw.validate_summary(path)['validated'])
        shutil.move(path.parent,self.root/'inspect-moved');shutil.rmtree(self.inputs)
        self.assertTrue(raw.validate_summary(self.root/'inspect-moved/summary.json')['validated'])

    def test_selected_rows_and_column_need_exact_consistent_group_time_and_header_bindings(self):
        mutations=[lambda d:d['groups'][0].update(binding_cells=d['groups'][0]['binding_cells'][:3]),
                   lambda d:d['groups'][0]['binding_cells'][0].update(cell='A1',text='Treatment')]
        for i,mutate in enumerate(mutations):
            data=self.recipe_data();mutate(data)
            with self.assertRaises(ValueError):self.summarize(data,name='bad-binding'+str(i))
        body=self.source.read_bytes()
        import io as stdio
        import zipfile
        with zipfile.ZipFile(stdio.BytesIO(body)) as archive:
            parts=[(n,archive.read(n)) for n in archive.namelist()]
        for index,(old,new,role,row,text) in enumerate([(b'<t>CK</t>',b'<t>High-N</t>','group',3,'High-N'),(b'<t>Wheat</t>',b'<t>Maize</t>','time',3,'Maize')]):
            changed=[]
            for name,payload in parts:
                if name=='xl/worksheets/unusual7.xml':
                    row_marker=b'<row r="3"'
                    head,tail=payload.split(row_marker,1)
                    payload=head+row_marker+tail.replace(old,new,1)
                changed.append((name,payload))
            self.source.write_bytes(fixtures.fixtures.archive(changed))
            data=self.recipe_data()
            for binding in data['groups'][0]['binding_cells']:
                if binding['role']==role and binding['cell'].endswith(str(row)):binding['text']=text
            with self.assertRaises(ValueError):self.summarize(data,name='mixed-row'+str(index))
        self.make_source(special='<c r="D2"><v>1</v></c>')
        data=self.recipe_data();data['groups'][0]['value_cells'][0]='D2'
        with self.assertRaises(ValueError):self.summarize(data,name='mixed-column')

    def test_row_column_and_unsafe_base_style_inheritance_rejected(self):
        cases=[dict(row_attrs='s="0" customFormat="1"',styles='<cellXfs><xf numFmtId="0"/></cellXfs>'),
               dict(styles='<cellStyleXfs><xf numFmtId="9"/></cellStyleXfs><cellXfs><xf numFmtId="2" xfId="0" applyNumberFormat="0"/></cellXfs>',explicit=True)]
        for i,kwargs in enumerate(cases):
            self.make_source(**kwargs)
            with self.assertRaises(ValueError):self.summarize(self.recipe_data(),name='inheritance'+str(i))

    def test_missing_source_changed_retained_source_and_wrong_recipe_pin_rejected(self):
        self.source.rename(self.inputs/'missing.xlsx')
        with self.assertRaises(ValueError):self.summarize()
        (self.inputs/'missing.xlsx').rename(self.source)
        path=self.summarize();retained=path.parent/'sources/source-0001.xlsx'
        retained.write_bytes(retained.read_bytes()+b'changed')
        with self.assertRaises(ValueError):raw.validate_summary(path)

    def test_duplicate_json_keys_unregistered_group_and_malformed_lists_fail_closed(self):
        data=self.recipe_data();original=self.recipe.read_text()
        self.recipe.write_text(original.replace('"schema_version":', '"schema_version":"wrong","schema_version":',1))
        with self.assertRaises(ValueError):self.summarize()
        mutations=[lambda d:d['groups'][0].update(source_id=[]),
                   lambda d:d['groups'][0]['evidence'][0].update(source_id=[]),
                   lambda d:d['groups'][0]['binding_cells'][0].update(role=[]),
                   lambda d:d['groups'][0].update(value_cells=['B0']),
                   lambda d:d['groups'][0].update(value_cells='B2:B5'),
                   lambda d:d['groups'][0].update(source_id='other')]
        for i,mutate in enumerate(mutations):
            data=self.recipe_data();mutate(data)
            with self.assertRaises(ValueError):self.summarize(data,name='malformed'+str(i))

    def test_pinned_document_evidence_is_retained_without_semantic_certification(self):
        document=self.inputs/'paper.pdf';document.write_bytes(b'%PDF-placeholder declared source')
        data=self.recipe_data();data['sources'].append(dict(source_id='paper',path='paper.pdf',sha256=digest(document)))
        data['groups'][0]['evidence'].append(dict(source_id='paper',locator=dict(kind='document',location='Table S1'),quote='Descriptive source declaration',page=2))
        path=self.summarize(data)
        self.assertEqual((path.parent/'sources/source-0002.pdf').read_bytes(),document.read_bytes())
        self.assertTrue(raw.validate_summary(path)['validated'])
        self.assertFalse(self.derived(path)['human_reviewed'])

    def test_source_symlink_parent_and_recipe_symlink_rejected(self):
        link=self.root/'input-link';link.symlink_to(self.inputs,target_is_directory=True)
        data=self.recipe_data();data['sources'][0]['path']=str(link/'source.xlsx')
        with self.assertRaises(ValueError):self.summarize(data,name='linked-source-parent')
        self.write_recipe(self.recipe_data());recipe_link=self.root/'recipe-link.json';recipe_link.symlink_to(self.recipe)
        with self.assertRaises(ValueError):raw.summarize_recipe(recipe_link,self.root/'linked-recipe')

    def test_no_conditional_se_for_singleton_under_explicit_assumption(self):
        data=self.recipe_data();data['groups'][0]['value_cells']=['B2']
        data['groups'][0]['independence']=dict(mode='assumed_independent_rows',rationale='Explicit row independence assumption',evidence=[self.evidence()])
        group=self.derived(self.summarize(data));self.assertIsNone(group['sample_sd']);self.assertIsNone(group['conditional_se'])

    def test_precision_preserves_small_variation_of_large_stored_values(self):
        base=10**80
        self.make_source(values=tuple(str(base+n) for n in (1,2,3,4)))
        group=self.derived(self.summarize(self.recipe_data()))
        with localcontext() as ctx:
            ctx.prec=150
            self.assertEqual(Decimal(group['mean']),Decimal(base)+Decimal('2.5'))
            self.assertLess(abs(Decimal(group['sample_sd'])-(Decimal(5)/3).sqrt()),Decimal('1e-48'))

    def test_readable_csv_and_review_artifacts_preserve_lexemes_and_replay(self):
        import csv
        self.make_source(values=('001.20e+2','2','3','4'))
        path=self.summarize(self.recipe_data());manifest=self.read(path)
        for name in ('derived.csv','raw-values.csv','review.md'):
            self.assertIn(name,manifest['artifacts']);self.assertTrue((path.parent/name).is_file())
        with (path.parent/'derived.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream))
        self.assertEqual(len(rows),1);self.assertEqual(Decimal(rows[0]['mean']),Decimal('32.25'))
        self.assertEqual(rows[0]['observation_count'],'4');self.assertEqual(rows[0]['analysed_n'],'')
        self.assertEqual(rows[0]['conditional_se'],'');self.assertEqual(rows[0]['analysis_ready'],'false')
        with (path.parent/'raw-values.csv').open(encoding='utf-8-sig',newline='') as stream:
            raw_rows=list(csv.DictReader(stream))
        self.assertEqual(len(raw_rows),4);self.assertEqual(raw_rows[0]['raw_numeric'],'001.20e+2')
        self.assertEqual(raw_rows[0]['cell'],'B2');self.assertEqual(raw_rows[0]['sheet_id'],'42')
        review=(path.parent/'review.md').read_text();self.assertIn('SOC',review);self.assertIn('32.25',review)
        for name in ('derived.csv','raw-values.csv','review.md'):
            target=path.parent/name;original=target.read_bytes();original_manifest=path.read_bytes()
            target.write_bytes(original+b'changed')
            changed=self.read(path);changed['artifacts'][name]=raw.io.pin(path.parent,name);raw.io.write_json(path,changed)
            with self.assertRaises(ValueError):raw.validate_summary(path)
            target.write_bytes(original);path.write_bytes(original_manifest)
        self.assertTrue(raw.validate_summary(path)['validated'])

    def test_cli_summarize_validate_and_inspect_no_site(self):
        for args in [('summarize',str(self.recipe),'--out',str(self.root/'cli')),('validate',str(self.root/'cli/summary.json')),('inspect',str(self.source),'--out',str(self.root/'cli-inspect'))]:
            result=subprocess.run([sys.executable,'-S','-m','research_pipeline.raw_summaries']+list(args),cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
        result=subprocess.run([sys.executable,'-S','-m','research_pipeline.raw_summaries','validate',str(self.root/'absent')],cwd=ROOT,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)


    def block_recipe(self, *, earlier=False):
        rows='<row r="1">'+text_cell('A1','Grass')+text_cell('B1','SOC g/kg')+'</row>'
        for n in range(2,6):
            rows+='<row r="'+str(n)+'">'+(text_cell('D2','Fert') if n==2 else '')+'<c r="B'+str(n)+'"><v>'+str(n)+'</v></c></row>'
        self.source.write_bytes(fixtures.workbook(rows))
        data=self.recipe_data();g=data['groups'][0]
        g['binding_cells']=[dict(role='header',cell='B1',text='SOC g/kg')]
        g['group_block']=dict(start_row=2,end_row=5,anchors=[dict(cell='D2',text='Fert')],rationale='Explicit physical block only; scientific dimensions require review')
        if earlier:g['group_block']['anchors'].append(dict(cell='A1',text='Grass'))
        self.add_document_time(data)
        return data

    def add_document_time(self, data, *, paragraphs=('Unrelated context','Sampled at Harvest after treatment.')):
        document=self.inputs/'timing.docx'
        body=''.join('<w:p><w:r><w:t>'+escape(t)+'</w:t></w:r></w:p>' for t in paragraphs)
        document.write_bytes(fixtures.fixtures.archive([('[Content_Types].xml',b'<Types/>'),('word/document.xml',('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+body+'</w:body></w:document>').encode())]))
        data['sources'].append(dict(source_id='timing',path='timing.docx',sha256=digest(document)))
        g=data['groups'][0];g['binding_cells']=[b for b in g['binding_cells'] if b['role']!='time']
        g['source_document_time']=dict(source_id='timing',locator=dict(kind='docx_block',body_child_index=2),quote='Sampled at Harvest after treatment.',time_text='Harvest',rationale='Explicit quote; scientific applicability still requires independent review')

    def test_block_and_document_time_restore_sparse_physical_rows_without_filling(self):
        data=self.block_recipe(earlier=True);path=self.summarize(data);g=self.derived(path)
        self.assertEqual(Decimal(g['mean']),Decimal('3.5'))
        self.assertIsNone(g['conditional_se']);self.assertIsNone(g['analysed_n'])
        self.assertEqual(g['group_block'],data['groups'][0]['group_block'])
        readings=self.read(path.parent/'readings.json')
        self.assertEqual(readings['timing']['format'],'docx');self.assertIn('xml_parser',readings['timing']['backend'])
        self.assertNotIn('A2',{c['cell'] for row in readings['raw']['sheets'][0]['rows'] for c in row['cells']})
        shutil.rmtree(self.inputs);shutil.move(path.parent,self.root/'moved-block')
        self.assertTrue(raw.validate_summary(self.root/'moved-block/summary.json')['validated'])

    def test_block_requires_exact_contiguous_rows_unique_columns_and_start_anchor(self):
        mutations=[lambda g:g['value_cells'].remove('B3'),lambda g:g['group_block'].update(start_row=True),lambda g:g['group_block'].update(end_row=4),lambda g:g['group_block'].update(rationale=''),lambda g:g['group_block']['anchors'].append(dict(cell='D1',text='Grass')),lambda g:g['group_block'].update(anchors=[dict(cell='A1',text='Grass')]),lambda g:g['group_block'].update(anchors=[dict(cell='B2',text='2')]),lambda g:g['group_block']['anchors'][0].update(text='Other'),lambda g:g['group_block']['anchors'][0].update(cell='D3')]
        for i,mutate in enumerate(mutations):
            data=self.block_recipe();mutate(data['groups'][0])
            with self.subTest(i=i),self.assertRaises(ValueError):self.summarize(data,name='invalid-block'+str(i))

    def test_block_cannot_cross_label_formula_or_earlier_anchor_boundary(self):
        for i,extra in enumerate((text_cell('D3','Other'),'<c r="D3"><f>"Fert"</f><v>Fert</v></c>',text_cell('A3','Other'))):
            data=self.block_recipe(earlier=True)
            import io,zipfile
            with zipfile.ZipFile(io.BytesIO(self.source.read_bytes())) as z:
                parts=[(n,z.read(n).replace(b'<row r="3">',('<row r="3">'+extra).encode()) if n=='xl/worksheets/unusual7.xml' else z.read(n)) for n in z.namelist()]
            self.source.write_bytes(fixtures.fixtures.archive(parts));data['sources'][0]['sha256']=digest(self.source)
            with self.subTest(i=i),self.assertRaises(ValueError):self.summarize(data,name='crossing'+str(i))

    def test_block_scan_budget_is_cumulative_and_checked_before_scan(self):
        data=self.block_recipe(earlier=True)
        with patch.object(raw,'MAX_SELECTIONS',8):
            with self.assertRaisesRegex(ValueError,'scan|span'):self.summarize(data)

    def test_new_role_replacements_conflict_only_with_corresponding_old_role(self):
        data=self.recipe_data();self.add_document_time(data)
        self.assertTrue(raw.validate_summary(self.summarize(data,name='document-only'))['validated'])
        data=self.block_recipe();g=data['groups'][0]
        for i,role in enumerate(('group','time')):
            changed=copy.deepcopy(data);changed['groups'][0]['binding_cells'].append(dict(role=role,cell='D2',text='Fert'))
            with self.subTest(role=role),self.assertRaisesRegex(ValueError,'conflict|Conflict'):self.summarize(changed,name='role-conflict'+str(i))
        del g['source_document_time'];g['binding_cells'] += [dict(role='time',cell='D2',text='Fert')]
        g['value_cells']=['B2'];g['group_block']['end_row']=2
        self.assertTrue(raw.validate_summary(self.summarize(data,name='block-only'))['validated'])

    def test_document_time_rejects_wrong_location_quote_time_kind_and_source(self):
        mutations=[lambda t:t['locator'].update(body_child_index=1),lambda t:t.update(quote='wrong Harvest quote'),lambda t:t.update(time_text='Later'),lambda t:t.update(source_id='unregistered'),lambda t:t['locator'].update(body_child_index=True),lambda t:t.update(locator=dict(kind='document',location='somewhere')),lambda t:t.update(rationale='')]
        for i,mutate in enumerate(mutations):
            data=self.block_recipe();mutate(data['groups'][0]['source_document_time'])
            with self.subTest(i=i),self.assertRaises(ValueError):self.summarize(data,name='invalid-document'+str(i))
        data=self.block_recipe();data['groups'][0]['context']['time']='harvest'
        with self.assertRaises(ValueError):self.summarize(data,name='case-sensitive-time')

    def test_document_conservative_normalization_and_original_evidence_declarations(self):
        data=self.recipe_data();self.add_document_time(data,paragraphs=('Other','Sampled at  Harvest\n after treatment.'))
        data['groups'][0]['context']['time']=' Harvest '
        self.assertTrue(raw.validate_summary(self.summarize(data))['validated'])

    def test_unreadable_document_and_backend_changes_fail_closed(self):
        data=self.block_recipe();document=self.inputs/'timing.docx';document.write_bytes(b'invalid docx');data['sources'][1]['sha256']=digest(document)
        with self.assertRaisesRegex(ValueError,'read'):self.summarize(data,name='unreadable')
        data=self.block_recipe();path=self.summarize(data,name='backend')
        readings=self.read(path.parent/'readings.json');readings['timing']['backend']['xml_parser']='different backend'
        raw.io.write_json(path.parent/'readings.json',readings)
        manifest=self.read(path);manifest['artifacts']['readings.json']=raw.io.pin(path.parent,'readings.json');raw.io.write_json(path,manifest)
        with self.assertRaisesRegex(ValueError,'readings'):raw.validate_summary(path)

    def test_builtin_integer_and_explicit_simple_custom_formats_preserve_reader_metadata(self):
        for i,fmt in enumerate(('0','0.0','0.000000000000_ ')):
            styles='<numFmts><numFmt numFmtId="164" formatCode="'+fmt+'"/></numFmts><cellXfs><xf numFmtId="164" applyNumberFormat="true"/></cellXfs>'
            self.make_source(styles=styles,explicit=True)
            g=self.derived(self.summarize(self.recipe_data(),name='custom'+str(i)))
            self.assertEqual(Decimal(g['mean']),Decimal('2.5'))
            self.assertFalse(g['values'][0]['numeric_eligible']);self.assertTrue(g['values'][0]['style']['needs_review'])
            self.assertEqual(g['numeric_adapter_acceptance'][0]['cell'],'B2')
            self.assertIn('custom',g['numeric_adapter_acceptance'][0]['rule'])
        self.make_source(styles='<cellXfs><xf numFmtId="1"/></cellXfs>')
        g=self.derived(self.summarize(self.recipe_data(),name='integer'))
        self.assertNotIn('numeric_adapter_acceptance',g)

    def test_unsafe_custom_format_grammars_and_missing_explicit_override_rejected(self):
        formats=('0.00%','0,000','0.0;0.0','[$-409]0.0','0.0 kg',' 0.0','0.0 ','0.############','0.0000000000000','0.00_  ', 'yyyy-mm-dd')
        for i,fmt in enumerate(formats):
            self.make_source(styles='<numFmts><numFmt numFmtId="164" formatCode="'+fmt+'"/></numFmts><cellXfs><xf numFmtId="164" applyNumberFormat="1"/></cellXfs>',explicit=True)
            with self.subTest(fmt=fmt),self.assertRaises(ValueError):self.summarize(self.recipe_data(),name='bad-custom'+str(i))
        for i,(explicit,apply) in enumerate(((False,'1'),(True,'0'),(True,''))):
            self.make_source(styles='<numFmts><numFmt numFmtId="164" formatCode="0.00"/></numFmts><cellXfs><xf numFmtId="164"'+(' applyNumberFormat="'+apply+'"' if apply else '')+'/></cellXfs>',explicit=explicit)
            with self.subTest(explicit=explicit,apply=apply),self.assertRaises(ValueError):self.summarize(self.recipe_data(),name='bad-override'+str(i))



    def pdf_recipe(self):
        data=self.block_recipe();data['sources'].pop()
        # A deterministic two-page PDF, authored by this test, with an xref table.
        objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>']
        for content_id,text in ((4,'Unrelated context'),(6,'Sampled at Harvest after treatment.')):
            objects.append(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 7 0 R >> >> /Contents '+str(content_id)+' 0 R >>').encode())
            stream=('BT /F1 12 Tf 72 720 Td ('+text+') Tj ET').encode()
            objects.append(b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream')
        objects.append(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
        payload=b'%PDF-1.4\n';offsets=[0]
        for n,obj in enumerate(objects,1):
            offsets.append(len(payload));payload+=str(n).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
        xref=len(payload);payload+=b'xref\n0 8\n0000000000 65535 f \n'
        payload+=b''.join(('%010d 00000 n \n'%o).encode() for o in offsets[1:])
        payload+=b'trailer\n<< /Size 8 /Root 1 0 R >>\nstartxref\n'+str(xref).encode()+b'\n%%EOF\n'
        pdf=self.inputs/'timing.pdf';pdf.write_bytes(payload)
        data['sources'].append(dict(source_id='timing',path='timing.pdf',sha256=digest(pdf)))
        data['groups'][0]['source_document_time']['locator']=dict(kind='pdf_lines',physical_page=2,first_line=1,last_line=1)
        return data

    def test_pdf_time_requires_selected_physical_page_and_lines_with_real_reader(self):
        if not all(shutil.which(name) for name in ('pdfinfo','pdftotext')):self.skipTest('Poppler unavailable; dependency failure separately verified')
        data=self.pdf_recipe();path=self.summarize(data)
        reading=self.read(path.parent/'readings.json')['timing']
        self.assertEqual(reading['physical_page_count'],2)
        self.assertEqual(reading['limits']['max_pages'],100)
        self.assertEqual(reading['limits']['max_process_output_bytes'],8*1024*1024)
        self.assertEqual(reading['limits']['process_timeout'],15)
        self.assertIn('pdfinfo',reading['backend']['tools'])
        for i,mutate in enumerate((lambda l:l.update(physical_page=1),lambda l:l.update(first_line=2,last_line=2),lambda l:l.update(physical_page=3))):
            changed=copy.deepcopy(data);mutate(changed['groups'][0]['source_document_time']['locator'])
            with self.subTest(i=i),self.assertRaisesRegex(ValueError,'physical'):self.summarize(changed,name='wrong-pdf-position'+str(i))

    def test_pdf_time_bounds_and_missing_dependency_never_fallback_to_declaration(self):
        data=self.pdf_recipe()
        for i,mutate in enumerate((lambda l:l.update(last_line=41),lambda l:l.update(first_line=2,last_line=1),lambda l:l.update(physical_page=True),lambda l:l.update(first_line=0))):
            changed=copy.deepcopy(data);mutate(changed['groups'][0]['source_document_time']['locator'])
            with self.subTest(i=i),self.assertRaisesRegex(ValueError,'PDF'):self.summarize(changed,name='invalid-pdf-range'+str(i))
        with patch.object(fixtures.readers.shutil,'which',return_value=None):
            with self.assertRaisesRegex(ValueError,'dependency_missing'):self.summarize(data,name='missing-poppler')

    def test_document_reader_is_cached_per_source_per_derivation(self):
        data=self.block_recipe();second=copy.deepcopy(data['groups'][0]);second['group_id']='another-outcome';second['context']['outcome']='Other outcome';data['groups'].append(second)
        with patch.object(fixtures.readers,'read_docx',wraps=fixtures.readers.read_docx) as reader:
            readings,derived=raw._derive(data,self.inputs)
        self.assertEqual(reader.call_count,1);self.assertEqual(len(derived['groups']),2)
        self.assertEqual(set(readings),{'raw','timing'})

    def test_exact_replacement_objects_no_extra_keys_or_missing_header(self):
        mutations=[lambda g:g['group_block'].update(extra=True),lambda g:g['source_document_time'].update(extra=True),lambda g:g['binding_cells'].clear(),lambda g:g['group_block'].update(anchors=[]),lambda g:g['group_block']['anchors'][0].update(cell=[])]
        for i,mutate in enumerate(mutations):
            data=self.block_recipe();mutate(data['groups'][0])
            with self.subTest(i=i),self.assertRaises(ValueError):self.summarize(data,name='bad-replacement-shape'+str(i))

    def test_docx_block_does_not_match_table_or_fallback_to_other_paragraph(self):
        data=self.block_recipe();document=self.inputs/'timing.docx'
        body='<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Sampled at Harvest after treatment.</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p><w:r><w:t>Unrelated</w:t></w:r></w:p>'
        document.write_bytes(fixtures.fixtures.archive([('[Content_Types].xml',b'<Types/>'),('word/document.xml',('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+body+'</w:body></w:document>').encode())]));data['sources'][1]['sha256']=digest(document)
        for index in (1,2):
            data['groups'][0]['source_document_time']['locator']['body_child_index']=index
            with self.subTest(index=index),self.assertRaises(ValueError):self.summarize(data,name='table-fallback'+str(index))



    def test_document_reading_cannot_be_reused_as_workbook_evidence(self):
        data=self.block_recipe();data['groups'][0]['evidence'][0]['source_id']='timing'
        with self.assertRaisesRegex(ValueError,'Workbook|workbook'):self.summarize(data)

    def test_block_scan_budget_is_cumulative_across_groups(self):
        data=self.block_recipe();second=copy.deepcopy(data['groups'][0]);second['group_id']='another-outcome';second['context']['outcome']='Other outcome';data['groups'].append(second)
        with patch.object(raw,'MAX_SELECTIONS',6):
            with self.assertRaisesRegex(ValueError,'scan span'):self.summarize(data)


if __name__=='__main__':unittest.main()
