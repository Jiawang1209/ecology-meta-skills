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


if __name__=='__main__':unittest.main()
