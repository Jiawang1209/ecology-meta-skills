"""Synthetic physical-unit tests; no paper defaults or scientific gold."""
import copy
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.sax.saxutils import escape
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from research_pipeline import raw_units as raw
except ImportError:
    raw = None


def docx(rows, merge=False):
    def para(t):
        return '<w:p><w:r><w:t>'+escape(t)+'</w:t></w:r></w:p>'
    body = para('Independent biological vessels; each row measures one vessel, both parts from that vessel.')
    body += '<w:tbl><w:tblGrid>'+ '<w:gridCol/>'*3 +'</w:tblGrid>'
    for ri,row in enumerate(rows):
        body += '<w:tr>'
        for ci,text in enumerate(row):
            props = '<w:tcPr><w:vMerge w:val="restart"/></w:tcPr>' if merge and ri==1 and ci==1 else ''
            body += '<w:tc>'+props+para(str(text))+'</w:tc>'
        body += '</w:tr>'
    body += '</w:tbl>'
    stream = io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        z.writestr('[Content_Types].xml','<Types/>')
        z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+body+'</w:body></w:document>')
    return stream.getvalue()


class RawUnitTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(raw,'raw unit adapter is not implemented')
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); (self.root/'input').mkdir()
        self.rows = [['vessel','part A mg','part B mg'],['blank',1,2],['blank',3,4],['low',5,6],['low',7,8],['low',9,10],['high',11,12],['high',13,14]]
        self.source = self.root/'input/records.docx'
        self.source.write_bytes(docx(self.rows))
        ev = dict(source_id='records',locator=dict(kind='docx_block',body_child_index=1),quote='Independent biological vessels; each row measures one vessel, both parts from that vessel.')
        self.recipe = dict(schema_version='raw-unit-recipe@1',sources=[dict(source_id='records',path='records.docx',sha256=hashlib.sha256(self.source.read_bytes()).hexdigest())],
            experiment=dict(study_id='synthetic',time='harvest',depth='not applicable',normalization='per vessel'),
            table=dict(source_id='records',table_id='T1',body_child_index=2,header_row=1,first_record_row=2,last_record_row=8,
                group_columns=[dict(cell_index=1,header='vessel')],components=[dict(component_id=k,cell_index=c,header=h,unit='mg',normalization='per vessel') for k,c,h in [('a',2,'part A mg'),('b',3,'part B mg')]]),
            members=[dict(unit_id='v'+str(i),row_index=i,group_id=g,group_values=[label]) for i,g,label in [(2,'c','blank'),(3,'c','blank'),(4,'t','low'),(5,'t','low'),(6,'t','low'),(7,'z','high'),(8,'z','high')]],
            groups=[dict(group_id=g,label=l,group_values=[l],source_reported_design_n=n,author_model_analysed_n=None,author_reported_statistics=None) for g,l,n in [('c','blank',2),('t','low',3),('z','high',2)]],
            outcomes=[dict(outcome_id='a',label='Part A',component_ids=['a'],operation='single',unit='mg',normalization='per vessel'),dict(outcome_id='total',label='Both parts',component_ids=['a','b'],operation='sum_components',unit='mg',normalization='per vessel')],
            adoption=dict(status='source_supported_independent',role='primary',basis='Complete published vessel records',source_design='Separate biological vessels',counting_unit='one vessel',measurement_level='individual vessel',interpretation='Physical rows are vessel units, not author identifiers; parts share the vessel.',evidence=[ev],assumptions=['Source description applies to this table'],risks=['Allocation details unknown'],known_invalid_replication=False,decision_actor_type='AI',decision_actor='synthetic test',date='2026-11-15',version='1'))
        self.spec = dict(schema_version='raw-unit-analysis-spec@1',outcome_id='total',measure='ROM',kind='primary',question='Synthetic vessel contrast',control_group_id='c',treatment_group_ids=['t','z'],rationale='All complete independent treatment arms share one canonical control')

    def summarize(self, recipe=None, name='raw'):
        path=self.root/'input/recipe.json';path.write_text(json.dumps(recipe or self.recipe))
        return raw.summarize_recipe(path,self.root/name)

    def failure(self, change):
        recipe=copy.deepcopy(self.recipe);change(recipe)
        with self.assertRaises((ValueError,TypeError,KeyError)):
            self.summarize(recipe)
        self.assertFalse((self.root/'raw').exists())

    def test_exact_member_sums_and_four_separate_counts(self):
        manifest=self.summarize()
        data=json.loads((manifest.parent/'derived.json').read_text())
        total=next(x for x in data['summaries'] if x['group_id']=='t' and x['outcome_id']=='total')
        self.assertEqual(total['mean'],'15');self.assertEqual(total['sample_sd'],'4')
        self.assertEqual(total['source_reported_design_n'],3)
        self.assertEqual(total['observed_member_count'],3);self.assertEqual(total['analysis_adopted_n'],3)
        self.assertIsNone(total['author_model_analysed_n'])
        self.assertEqual([m['outcome_values']['total'] for m in data['members'] if m['group_id']=='t'],['11','15','19'])
        self.assertTrue(raw.validate_summary(manifest)['validated'])

    def test_equal_values_are_not_identity_duplicates(self):
        self.rows[2][1]=1;self.source.write_bytes(docx(self.rows));self.recipe['sources'][0]['sha256']=hashlib.sha256(self.source.read_bytes()).hexdigest()
        p=self.summarize();data=json.loads((p.parent/'derived.json').read_text())
        c=next(x for x in data['summaries'] if x['group_id']=='c' and x['outcome_id']=='a')
        self.assertEqual(c['observed_member_count'],2);self.assertEqual(c['sample_sd'],'0')

    def test_duplicate_physical_members_source_aliases_omission_and_wrong_group_reject(self):
        changes=[lambda r:r['members'][1].update(row_index=2),lambda r:r['sources'].append(dict(r['sources'][0],source_id='alias')),lambda r:r['members'].pop(),lambda r:r['members'][0].update(group_id='t'),lambda r:r['members'][0].update(group_values=['low']),lambda r:r['groups'][0].update(source_reported_design_n=3),lambda r:r['table'].update(last_record_row=7),lambda r:r['table']['components'][1].update(cell_index=2),lambda r:r['outcomes'][1].update(component_ids=['a','missing'])]
        for change in changes:
            with self.subTest(change=change):self.failure(change)

    def test_merge_nonfinite_mixed_and_missing_component_refuse(self):
        for bad in ['NaN','1 +/- 2','1,234','', '1e1001']:
            with self.subTest(bad=bad):
                self.rows[1][1]=bad;self.source.write_bytes(docx(self.rows));self.recipe['sources'][0]['sha256']=hashlib.sha256(self.source.read_bytes()).hexdigest()
                self.failure(lambda r:None)
        self.source.write_bytes(docx(self.rows,merge=True));self.recipe['sources'][0]['sha256']=hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.failure(lambda r:None)

    def test_physical_evidence_and_source_sha_required(self):
        for change in [lambda r:r['adoption']['evidence'][0].update(quote='invented'),lambda r:r['adoption'].update(evidence=[]),lambda r:r['sources'][0].update(sha256='0'*64),lambda r:r['adoption']['evidence'][0].update(locator=dict(kind='document',location='Methods'))]:
            with self.subTest(change=change):self.failure(change)

    def test_unresolved_and_technical_cannot_prepare(self):
        for index,status in enumerate(['unresolved','known_technical']):
            recipe=copy.deepcopy(self.recipe);recipe['adoption'].update(status=status,role='exclude',known_invalid_replication=status=='known_technical')
            p=self.summarize(recipe,'raw'+str(index));data=json.loads((p.parent/'derived.json').read_text())
            self.assertTrue(all(x['analysis_adopted_n'] is None for x in data['summaries']))
            spec=self.root/'spec.json';spec.write_text(json.dumps(self.spec))
            with self.assertRaises(ValueError):raw.prepare(p,spec,self.root/'analysis')
            self.assertFalse((self.root/'analysis').exists())

    def test_rehashed_derived_artifacts_cannot_pass_replay(self):
        p=self.summarize();m=json.loads(p.read_text());f=p.parent/'derived.csv';f.write_bytes(f.read_bytes()+b'tamper\n')
        m['artifacts']['derived.csv']=raw.io.pin(p.parent,'derived.csv');p.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,'replay'):raw.validate_summary(p)

    def prepare(self,measure='ROM'):
        p=self.summarize();self.spec['measure']=measure;s=self.root/'spec.json';s.write_text(json.dumps(self.spec))
        return raw.prepare(p,s,self.root/'analysis')

    def test_rom_md_shared_control_diagonal_and_offdiagonal(self):
        for measure in ['ROM','MD']:
            with self.subTest(measure=measure):
                p=self.prepare(measure)
                prepared=p.parent/'prepared'
                with (prepared/'effects.csv').open() as f:effects=list(csv.DictReader(f))
                with (prepared/'covariance.csv').open() as f:matrix={(x['row_id'],x['col_id']):float(x['covariance']) for x in csv.DictReader(f)}
                self.assertAlmostEqual(float(effects[0]['yi']),math.log(3) if measure=='ROM' else 10)
                self.assertAlmostEqual(float(effects[0]['vi']),16/(3*225)+8/(2*25) if measure=='ROM' else 16/3+8/2)
                self.assertAlmostEqual(matrix['t','z'],8/(2*25) if measure=='ROM' else 8/2)
                data=json.loads((prepared/'input.json').read_text())
                self.assertEqual(data['comparisons'][0]['control'],data['comparisons'][1]['control'])
                self.assertEqual(data['comparisons'][0]['treatment']['n']['adopted_n'],None)
                self.assertTrue(raw.validate(p)['validated'])
                shutil.rmtree(self.root/'analysis');shutil.rmtree(self.root/'raw')

    def test_analysis_evidence_has_physical_members_and_explicit_derivation_note(self):
        p=self.prepare();data=json.loads((p.parent/'prepared/input.json').read_text())
        ev=data['comparisons'][0]['treatment']['mean']['evidence']
        self.assertTrue(ev['locator'].startswith('{'),'derivation evidence lacks structured physical source locator')
        locator=json.loads(ev['locator'])
        self.assertEqual(locator['source_table_id'],'T1')
        self.assertEqual(locator['source_body_child_index'],2)
        self.assertEqual(locator['source_member_rows'],[4,5,6])
        self.assertEqual(locator['source_component_columns'],[2,3])
        self.assertEqual(locator['derived_artifact'],'../raw/derived.json')
        self.assertIn('Derivation note, not author quotation:',ev['quote'])

    def test_bridge_requires_all_unique_treatments_and_control(self):
        p=self.summarize();s=self.root/'spec.json'
        for key,value in [('treatment_group_ids',['t','t']),('treatment_group_ids',['t']),('treatment_group_ids',['t','c']),('control_group_id','missing')]:
            spec=copy.deepcopy(self.spec);spec[key]=value;s.write_text(json.dumps(spec))
            with self.assertRaises(ValueError):raw.prepare(p,s,self.root/'analysis')
            self.assertFalse((self.root/'analysis').exists())

    def test_bridge_input_rewrite_rehash_and_nested_extra_fail(self):
        p=self.prepare();base=p.parent;m=json.loads(p.read_text());f=base/'prepared/input.json';data=json.loads(f.read_text());data['comparisons'][0]['study_id']='fake';f.write_text(json.dumps(data))
        child=base/'prepared/manifest.json';cm=json.loads(child.read_text());cm['files']['input.json']=hashlib.sha256(f.read_bytes()).hexdigest();child.write_text(json.dumps(cm))
        # Rehash every outer pin so only the semantic replay can catch this.
        for name in m['files']:m['files'][name]=raw.io.pin(base,name)
        p.write_text(json.dumps(m))
        with self.assertRaises(ValueError):raw.validate(p)

    def test_each_cli_stage_normal_and_no_site(self):
        recipe=self.root/'input/recipe.json';recipe.write_text(json.dumps(self.recipe))
        spec=self.root/'spec.json';spec.write_text(json.dumps(self.spec))
        for index,flags in enumerate([[],['-S']]):
            summary=self.root/('cli-raw'+str(index));analysis=self.root/('cli-analysis'+str(index))
            for command in [['summarize',str(recipe),'--out',str(summary)],['prepare',str(summary/'summary.json'),str(spec),'--out',str(analysis)],['validate',str(analysis/'manifest.json')]]:
                result=subprocess.run([sys.executable,'-B',*flags,'-m','research_pipeline.raw_units',*command],cwd=ROOT,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)

    def test_author_model_n_and_statistics_remain_separate(self):
        self.recipe['groups'][1]['author_model_analysed_n']=2
        self.recipe['groups'][1]['author_reported_statistics']=[dict(outcome_id='total',mean='999',sd='123',evidence=self.recipe['adoption']['evidence'][0])]
        p=self.summarize();data=json.loads((p.parent/'derived.json').read_text())
        x=next(x for x in data['summaries'] if x['group_id']=='t' and x['outcome_id']=='total')
        self.assertEqual(x['mean'],'15');self.assertEqual(x['sample_sd'],'4')
        self.assertEqual(x['analysis_adopted_n'],3);self.assertEqual(x['author_model_analysed_n'],2)
        self.assertEqual(x['author_reported_statistics'][0]['mean'],'999')

    def test_rehashed_every_summary_artifact_and_reading_fail_replay(self):
        for index,name in enumerate(['derived.json','raw-values.csv','readings.json','review.md']):
            p=self.summarize(name='tamper'+str(index));m=json.loads(p.read_text());f=p.parent/name
            if name.endswith('.json'):
                data=json.loads(f.read_text());data['invented']=True;f.write_text(json.dumps(data))
            else:f.write_bytes(f.read_bytes()+b'invented\n')
            m['artifacts'][name]=raw.io.pin(p.parent,name);p.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'replay'):raw.validate_summary(p)

    def test_unreferenced_binary_sources_are_retained_without_parsing(self):
        extra=self.root/'input/extra.xml';extra.write_bytes(b'<supplement/>')
        self.recipe['sources'].append(dict(source_id='extra',path='extra.xml',sha256=hashlib.sha256(extra.read_bytes()).hexdigest()))
        p=self.summarize();self.assertEqual((p.parent/'sources/source-0002.bin').read_bytes(),extra.read_bytes())
        self.assertTrue(raw.validate_summary(p)['validated'])

    def test_csv_preserves_validated_numeric_lexemes_and_escapes_text_labels(self):
        self.rows[1][1]=-5;self.rows[2][1]=-3;self.rows[1][2]='+2E+0'
        self.source.write_bytes(docx(self.rows));self.recipe['sources'][0]['sha256']=hashlib.sha256(self.source.read_bytes()).hexdigest()
        for group,label in zip(self.recipe['groups'],['=1+1','+danger','-danger']):group['label']=label
        p=self.summarize()
        with (p.parent/'derived.csv').open(encoding='utf-8-sig',newline='') as f:summaries=list(csv.DictReader(f))
        c=next(x for x in summaries if x['group_id']=='c' and x['outcome_id']=='a')
        self.assertEqual(c['mean'],'-4')
        self.assertEqual(c['label'],"'=1+1")
        self.assertEqual({x['label'] for x in summaries},{"'=1+1","'+danger","'-danger"})
        with (p.parent/'raw-values.csv').open(encoding='utf-8-sig',newline='') as f:values=list(csv.DictReader(f))
        tokens={(x['row_index'],x['component_id']):x['token'] for x in values}
        self.assertEqual(tokens['2','a'],'-5');self.assertEqual(tokens['2','b'],'+2E+0')
        self.assertTrue(raw.validate_summary(p)['validated'])

    def test_csv_numeric_fields_cannot_bypass_numeric_validation(self):
        for key in ['mean','sample_sd','token','row_index','analysis_adopted_n']:
            with self.subTest(key=key):
                with self.assertRaises(ValueError):raw._csv([key],[{key:'=1+1'}])

    def test_group_and_component_binding_lists_enforce_their_own_schema(self):
        # Numeric group tokens make a misplaced component otherwise parseable;
        # a single outcome leaves the misplaced column unused by that outcome.
        labels={'blank':'0','low':'1','high':'2'}
        for row in self.rows[1:]:row[0]=labels[row[0]]
        for group in self.recipe['groups']:group['group_values']=[labels[group['group_values'][0]]]
        for member in self.recipe['members']:member['group_values']=[labels[member['group_values'][0]]]
        self.source.write_bytes(docx(self.rows));self.recipe['sources'][0]['sha256']=hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.recipe['outcomes']=self.recipe['outcomes'][:1]
        for index in [0,1]:
            recipe=copy.deepcopy(self.recipe)
            if index==0:recipe['table']['components'][1]=dict(cell_index=3,header='part B mg')
            else:recipe['table']['group_columns'][0]=dict(component_id='misplaced',cell_index=1,header='vessel',unit='mg',normalization='per vessel')
            path=self.root/'input/recipe.json';path.write_text(json.dumps(recipe));out=self.root/('shape'+str(index))
            with self.subTest(placement=index):
                with self.assertRaisesRegex(ValueError,'Invalid (group|component) column binding keys'):raw.summarize_recipe(path,out)
                self.assertFalse(out.exists())

    def test_bridge_escapes_only_display_labels_and_preserves_native_labels(self):
        labels=['=1+1','+danger','-danger','@danger','\tdanger','\ndanger']
        for index,label in enumerate(labels):
            with self.subTest(label=label):
                self.recipe['groups'][0]['label']=label
                self.recipe['groups'][1]['label']=label
                summary=self.summarize(name='display-raw'+str(index));spec=self.root/'display-spec.json';spec.write_text(json.dumps(self.spec))
                p=raw.prepare(summary,spec,self.root/('display-analysis'+str(index)))
                recipe=json.loads((p.parent/'raw/recipe.json').read_text())
                native=json.loads((p.parent/'raw/derived.json').read_text())
                self.assertEqual(recipe['groups'][0]['label'],label)
                self.assertTrue(all(x['label']==label for x in native['summaries'] if x['group_id']=='c'))
                with (p.parent/'raw/derived.csv').open(encoding='utf-8-sig',newline='') as f:raw_csv=list(csv.DictReader(f))
                self.assertTrue(all(x['label']=="'"+label.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t') for x in raw_csv if x['group_id']=='c'))
                data=json.loads((p.parent/'prepared/input.json').read_text())
                self.assertEqual(data['comparisons'][0]['control']['label'],"'"+label.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t'))
                self.assertEqual(data['comparisons'][0]['treatment']['label'],"'"+label.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t'))
                self.assertEqual(data['comparisons'][1]['treatment']['label'],'high')
                self.assertEqual(data['comparisons'][0]['control'],data['comparisons'][1]['control'])
                self.assertIn('CSV-safe analysis display labels; source labels retained',data['comparisons'][0]['transformations'])
                self.assertEqual(data['comparisons'][0]['treatment']['mean']['value'],15)
                self.assertEqual(data['comparisons'][0]['treatment']['n']['biological_n'],3)
                with (p.parent/'prepared/effects.csv').open(newline='') as f:effects=list(csv.DictReader(f))
                self.assertEqual(effects[0]['control_label'],"'"+label.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t'))
                self.assertEqual(effects[0]['treatment_label'],"'"+label.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t'))
                self.assertEqual(effects[1]['treatment_label'],'high')
                self.assertTrue(raw.validate(p)['validated'])

    def test_bridge_projects_outcome_unit_and_decision_reason_text_safely(self):
        for index,text in enumerate(['=1+1','+danger','-danger','@danger','\tdanger','\ndanger']):
            with self.subTest(text=text):
                for outcome in self.recipe['outcomes']:outcome['unit']=text
                for component in self.recipe['table']['components']:component['unit']=text
                self.recipe['outcomes'][1]['label']=text;self.spec['rationale']=text
                summary=self.summarize(name='text-raw'+str(index));spec=self.root/'text-spec.json';spec.write_text(json.dumps(self.spec))
                p=raw.prepare(summary,spec,self.root/('text-analysis'+str(index)))
                native=json.loads((p.parent/'raw/recipe.json').read_text())
                self.assertEqual(native['outcomes'][1]['label'],text);self.assertEqual(native['outcomes'][1]['unit'],text)
                self.assertEqual(json.loads((p.parent/'analysis-spec.json').read_text())['rationale'],text)
                with (p.parent/'prepared/effects.csv').open(newline='') as f:effects=list(csv.DictReader(f))
                self.assertTrue(all(x['outcome']=="'"+text.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t') and x['unit']=="'"+text.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t') for x in effects))
                with (p.parent/'prepared/decisions.csv').open(newline='') as f:decisions=list(csv.DictReader(f))
                self.assertTrue(all(x['reason']=="'"+text.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t') for x in decisions))
                self.assertTrue(raw.validate(p)['validated'])

    def test_ordinary_analysis_display_has_no_projection_note(self):
        p=self.prepare();data=json.loads((p.parent/'prepared/input.json').read_text())
        self.assertEqual(data['question']['outcome'],'Both parts');self.assertEqual(data['question']['unit'],'mg')
        self.assertTrue(all('CSV-safe analysis display labels; source labels retained' not in c['transformations'] for c in data['comparisons']))

    def test_control_characters_have_visible_csv_display_without_record_splitting(self):
        texts=['\rhead','head\rtail','\nhead','head\ntail','\thead','head\ttail',
               '\r\nhead','head\r\n\ttail','=1\r\n+2','+x\rY','-x\nY','@x\tY']
        for index,text in enumerate(texts):
            with self.subTest(text=text):
                for group in self.recipe['groups']:group['label']=text
                for outcome in self.recipe['outcomes']:outcome['unit']=text
                for component in self.recipe['table']['components']:component['unit']=text
                self.recipe['outcomes'][1]['label']=text;self.spec['rationale']=text
                summary=self.summarize(name='controls-raw'+str(index));spec=self.root/'controls-spec.json';spec.write_text(json.dumps(self.spec))
                p=raw.prepare(summary,spec,self.root/('controls-analysis'+str(index)))
                native=json.loads((p.parent/'raw/recipe.json').read_text())
                self.assertEqual(native['groups'][0]['label'],text);self.assertEqual(native['outcomes'][1]['label'],text)
                self.assertEqual(native['outcomes'][1]['unit'],text)
                self.assertEqual(json.loads((p.parent/'analysis-spec.json').read_text())['rationale'],text)
                expected=text.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t')
                if text.startswith(('=','+','-','@','\r','\n','\t')):expected="'"+expected
                for filename,count,fields in [('raw/derived.csv',6,['label','unit']),('prepared/effects.csv',2,['treatment_label','control_label','outcome','unit']),('prepared/decisions.csv',2,['reason'])]:
                    with (p.parent/filename).open(encoding='utf-8-sig',newline='') as f:
                        reader=csv.DictReader(f);rows=list(reader);columns=reader.fieldnames
                    self.assertEqual(len(rows),count,filename)
                    self.assertTrue(all(set(row)==set(columns) and None not in row and all(value is not None for value in row.values()) for row in rows),filename)
                    for row in rows:
                        for field in fields:
                            self.assertFalse(any(c in row[field] for c in '\r\n\t'),(filename,field,repr(row[field])))
                            self.assertEqual(row[field],expected,(filename,field))
                self.assertTrue(raw.validate(p)['validated'])

    def test_moved_package_cli_normal_and_no_site(self):
        p=self.prepare();moved=self.root/'moved';shutil.move(str(p.parent),moved);shutil.rmtree(self.root/'raw');shutil.rmtree(self.root/'input')
        for flags in [[],['-S']]:
            result=subprocess.run([sys.executable,'-B',*flags,'-m','research_pipeline.raw_units','validate',str(moved/'manifest.json')],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
