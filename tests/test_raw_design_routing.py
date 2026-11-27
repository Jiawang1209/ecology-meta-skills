"""Synthetic native selection/design bridge; no paper-specific scientific gold."""
import copy
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from xml.sax.saxutils import escape
import zipfile

from research_pipeline import raw_units as raw
from test_xlsx_reader import workbook
from test_scientific_readiness import decisions_for
import test_meta_analysis_r as real_r

ROOT=Path(__file__).resolve().parents[1]
VALUES={'c':[9,11,10,13,12], 't':[11,14,12,14,15], 'z':[14,16,15,16,17]}
QUOTE='Five independent biological blocks; native block codes identify matched vessels across arms; mass is mg per vessel.'


def docx(rows):
    def p(t):return '<w:p><w:r><w:t>'+escape(str(t))+'</w:t></w:r></w:p>'
    body=p(QUOTE)+'<w:tbl><w:tblGrid>'+'<w:gridCol/>'*len(rows[0])+'</w:tblGrid>'
    for row in rows:body+='<w:tr>'+''.join('<w:tc>'+p(v)+'</w:tc>' for v in row)+'</w:tr>'
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        z.writestr('[Content_Types].xml','<Types/>')
        z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+body+'</w:tbl></w:body></w:document>')
    return stream.getvalue()


class RawDesignTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'input').mkdir()
        self.rows=[['soil','arm','block','mass']];members=[];groups=[]
        # Deliberately different row orders per arm: matching must use native codes.
        for gid,soil,arm in [('c','A','C'),('t','A','T'),('z','A','Z'),('bc','B','C'),('bt','B','T'),('mix','A','mixture')]:
            groups.append(dict(group_id=gid,label=gid,group_values=[soil,arm],source_reported_design_n=5,author_model_analysed_n=None,author_reported_statistics=None))
            order=[2,0,4,1,3] if gid=='t' else [0,1,2,3,4]
            for i in order:
                self.rows.append([soil,arm,'native-'+str(i+1),VALUES.get(gid,[3,5,6,9,7])[i]])
                members.append(dict(unit_id='u'+str(len(self.rows)),row_index=len(self.rows),group_id=gid,group_values=[soil,arm]))
        methods=self.root/'input/methods.docx';methods.write_bytes(docx([['dummy'],['a'],['b']]))
        self.ev=dict(source_id='methods',locator=dict(kind='docx_block',body_child_index=1),quote=QUOTE)
        self.recipe=dict(schema_version='raw-unit-recipe@1',sources=[dict(source_id='methods',path=methods.name,sha256=hashlib.sha256(methods.read_bytes()).hexdigest())],experiment=dict(study_id='original_experiment',time='harvest',depth='whole vessel',normalization='per vessel'),table=dict(source_id='values',table_id='T1',body_child_index=2,header_row=1,first_record_row=2,last_record_row=len(self.rows),group_columns=[dict(cell_index=1,header='soil'),dict(cell_index=2,header='arm')],components=[dict(component_id='mass',cell_index=4,header='mass',unit='mg',normalization='per vessel')]),members=members,groups=groups,outcomes=[dict(outcome_id='mass',label='vessel mass',component_ids=['mass'],operation='single',unit='mg',normalization='per vessel')],adoption=dict(status='source_supported_independent',role='primary',basis='Published complete biological vessels',source_design='Five complete independent blocks',counting_unit='vessel',measurement_level='individual vessel',interpretation='Native codes identify matched biological units across experimental arms.',evidence=[self.ev],assumptions=['Source methods apply to records'],risks=['Synthetic fixture'],known_invalid_replication=False,decision_actor_type='AI',decision_actor='synthetic analyst',date='2026-11-28',version='1'))
        self.spec=dict(schema_version='raw-unit-analysis-spec@2',outcome_id='mass',measure='MD',kind='primary',question='One background, explicit arms',control_group_id='c',treatment_group_ids=['t','z'],rationale='Predeclared within-soil arms',selection=dict(stratum=[dict(cell_index=1,header='soil',value='A')],experimental_contrasts=[dict(cell_index=2,header='arm',interpretation='Explicit experimental arm contrast')],unselected=[dict(group_id=g,reason='Outside target background or prespecified mixture exclusion') for g in ['bc','bt','mix']]),sampling_design=dict(type='independent_groups',rationale='Declared source design',evidence=[self.ev],interpretation='Independent biological vessels with shared canonical control'))

    def summary(self,format='csv',name='raw',mutate=None):
        r=copy.deepcopy(self.recipe);t=r['table'];rows=copy.deepcopy(self.rows)
        if format=='docx':payload=docx(rows)
        elif format=='csv':
            s=io.StringIO(newline='');csv.writer(s,lineterminator='\n').writerows(rows);payload=s.getvalue().encode()
        else:
            xml=''
            for ri,row in enumerate(rows,1):
                xml+='<row r="'+str(ri)+'">'
                for ci,v in enumerate(row):
                    cell=chr(65+ci)+str(ri)
                    xml+=('<c r="'+cell+'"><v>'+str(v)+'</v></c>' if ri>1 and ci==3 else '<c r="'+cell+'" t="inlineStr"><is><t>'+escape(str(v))+'</t></is></c>')
                xml+='</row>'
            payload=workbook(xml)
        f=self.root/'input'/('values.'+format);f.write_bytes(payload)
        r['sources'].append(dict(source_id='values',path=f.name,sha256=hashlib.sha256(payload).hexdigest()))
        if format!='docx':
            r['schema_version']='raw-unit-recipe@2';t.pop('body_child_index');t.update(format=format,reader_options=dict(encoding='utf-8-sig',delimiter=',') if format=='csv' else dict(encoding='utf-8',formulas='preserve_only',external_relationships='record_only'))
            if format=='xlsx':t.update(sheet_id='42',sheet_name='raw plots')
        if mutate:mutate(r)
        p=self.root/'input/recipe.json';p.write_text(json.dumps(r));return raw.summarize_recipe(p,self.root/name)

    def matched(self):
        self.spec['sampling_design'].update(type='matched_blocks',block_binding=dict(cell_index=3,header='block',members=[dict(unit_id=m['unit_id'],value=self.rows[m['row_index']-1][2]) for m in self.recipe['members'] if m['group_id'] in ['c','t','z']]))
        return self.spec['sampling_design']

    def prepare(self,summary=None,spec=None,name='bridge'):
        summary=summary or self.summary();p=self.root/(name+'-spec.json');p.write_text(json.dumps(spec or self.spec));return raw.prepare(summary,p,self.root/name)

    def test_explicit_stratum_retains_every_unselected_group_member_and_identity(self):
        p=self.prepare();self.assertTrue(raw.validate(p)['validated'])
        data=json.loads((p.parent/'input.json').read_text());ledger=json.loads((p.parent/'selection-design.json').read_text())
        self.assertEqual([c['id'] for c in data['comparisons']],['t','z'])
        self.assertEqual({c['study_id'] for c in data['comparisons']},{'original_experiment'})
        self.assertEqual(len(json.loads((p.parent/'raw/derived.json').read_text())['members']),30)
        self.assertEqual({g['group_id'] for g in ledger['groups'] if g['disposition']=='unselected'},{'bc','bt','mix'})
        self.assertEqual(sum(len(g['member_ids']) for g in ledger['groups']),30)

    def test_unstratified_subset_uses_explicit_contrasts_without_invented_background(self):
        self.spec['selection']['stratum']=[]
        self.spec['selection']['experimental_contrasts'].append(dict(cell_index=1,header='soil',interpretation='Explicit experimental soil factor'))
        self.assertTrue(raw.validate(self.prepare())['validated'])

    def test_absent_wrong_group_scope_or_control_background_refused(self):
        summary=self.summary()
        cases=[lambda s:s['selection']['stratum'].clear(),lambda s:s['selection']['stratum'][0].update(header='cultivar'),lambda s:s['selection']['stratum'][0].update(cell_index=3),lambda s:s['selection']['experimental_contrasts'].clear(),lambda s:s.update(control_group_id='bc'),lambda s:s['selection']['unselected'].pop(),lambda s:s['selection']['unselected'].append(dict(group_id='t',reason='hidden omission'))]
        for i,mutate in enumerate(cases):
            s=copy.deepcopy(self.spec);mutate(s)
            with self.subTest(i=i),self.assertRaises(ValueError):self.prepare(summary,s,'bad'+str(i))

    def test_native_blocks_and_full_md_rom_covariance(self):
        self.matched()
        def cov(x,y):return sum((a-statistics.mean(x))*(b-statistics.mean(y)) for a,b in zip(x,y))/4/5
        for format in ['csv','xlsx','docx']:
            summary=self.summary(format,'raw-'+format)
            for measure in ['MD','ROM']:
                self.spec['measure']=measure;p=self.prepare(summary,name=format+measure)
                audit=json.loads((p.parent/'prepared/design-audit.json').read_text())['records'][0]
                diffs={a:[v/statistics.mean(VALUES[a])-c/statistics.mean(VALUES['c']) if measure=='ROM' else v-c for v,c in zip(VALUES[a],VALUES['c'])] for a in ['t','z']}
                for i,a in enumerate(['t','z']):
                    for j,b in enumerate(['t','z']):self.assertAlmostEqual(audit['effect_covariance'][i][j],cov(diffs[a],diffs[b]),places=13)
                self.assertEqual(audit['blocks'][0]['values'],{a:VALUES[a][0] for a in VALUES})
                self.assertTrue(raw.validate(p)['validated'])

    def test_binding_mismatch_duplicate_missing_or_row_zipping_rejected(self):
        self.matched();summary=self.summary()
        cases=[lambda d:d['block_binding'].update(header='arm'),lambda d:d['block_binding'].update(cell_index=2),lambda d:d['block_binding']['members'].pop(),lambda d:d['block_binding']['members'].append(copy.deepcopy(d['block_binding']['members'][0])),lambda d:d['block_binding']['members'][5].update(value='native-1'),lambda d:d.pop('block_binding')]
        for i,mutate in enumerate(cases):
            s=copy.deepcopy(self.spec);mutate(s['sampling_design'])
            with self.subTest(i=i),self.assertRaises(ValueError):self.prepare(summary,s,'bad-block'+str(i))

    def test_duplicate_native_block_incomplete_native_link_and_mismatched_source_n(self):
        self.matched()
        # These are actual source changes, with honest new pins/bindings, not row edits after preparation.
        for i,kind in enumerate(['duplicate','incomplete','n']):
            rows=copy.deepcopy(self.rows)
            if kind=='duplicate':self.rows[6][2]=self.rows[7][2]
            if kind=='incomplete':self.rows[6][2]='unmatched-native-code'
            self.matched()
            if kind=='n':
                with self.assertRaisesRegex(ValueError,'design n mismatch'):
                    self.summary(name='bad-n',mutate=lambda r:r['groups'][1].update(source_reported_design_n=4))
            else:
                summary=self.summary(name='bad-raw'+str(i))
                with self.assertRaisesRegex(ValueError,'Duplicate native block|Incomplete native'):
                    self.prepare(summary,name='bad-complete'+str(i))
            self.rows=rows

    def test_same_unit_component_sum_uses_original_member_values_before_sd(self):
        self.rows[0].append('part B')
        for row in self.rows[1:]:row.append(int(row[2].split('-')[-1]))
        self.recipe['table']['components'].append(dict(component_id='partB',cell_index=5,header='part B',unit='mg',normalization='per vessel'))
        self.recipe['outcomes'][0].update(component_ids=['mass','partB'],operation='sum_components')
        self.matched();p=self.prepare()
        audit=json.loads((p.parent/'prepared/design-audit.json').read_text())['records'][0]
        self.assertEqual(audit['blocks'][0]['values'],{'c':10,'t':12,'z':15})
        self.assertAlmostEqual(audit['arms']['c']['sd'],statistics.stdev([v+i for i,v in enumerate(VALUES['c'],1)]))
        self.assertNotAlmostEqual(audit['arms']['c']['sd'],statistics.stdev(VALUES['c'])+statistics.stdev(range(1,6)))

    def test_rehashed_retained_source_is_rejected_by_original_source_pin(self):
        p=self.prepare();dest=self.root/'source-tamper';shutil.copytree(p.parent,dest)
        recipe=json.loads((dest/'raw/recipe.json').read_text());source=next(s for s in recipe['sources'] if s['source_id']=='values')
        name='raw/'+source['path'];f=dest/name;f.write_bytes(f.read_bytes()+b'\n')
        m=json.loads((dest/'manifest.json').read_text());m['files'][name]=raw.io.pin(dest,name);(dest/'manifest.json').write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,'source SHA'):raw.validate(dest/'manifest.json')

    def test_source_design_evidence_is_physical_and_never_keyword_inferred(self):
        summary=self.summary()
        for i,change in enumerate([lambda d:d.update(evidence=[]),lambda d:d['evidence'][0].update(quote='fictional methods'),lambda d:d['evidence'][0].update(locator=dict(kind='document',location='Methods'))]):
            s=copy.deepcopy(self.spec);change(s['sampling_design'])
            with self.assertRaises(ValueError):self.prepare(summary,s,'bad-methods'+str(i))

    def test_assumed_grid_explicit_unique_and_never_primary(self):
        d=self.spec['sampling_design'];d.update(type='assumed_block_correlation',rho_grid=[0,.25,.5,.75]);summary=self.summary()
        with self.assertRaises(ValueError):self.prepare(summary,name='primary-rho')
        self.spec['kind']='sensitivity';p=self.prepare(summary,name='rho')
        data=json.loads((p.parent/'input.json').read_text());self.assertEqual(len(data['scenarios']),4)
        self.assertEqual([s['sampling_designs'][0]['rho'] for s in data['scenarios']],[0,.25,.5,.75])
        self.assertTrue(all(s['kind']=='sensitivity' for s in data['scenarios']))
        self.assertTrue(all(c[a]['n']['biological_n']==5 for c in data['comparisons'] for a in ['control','treatment']))
        only=copy.deepcopy(self.spec);only['sampling_design']['rho_grid']=[.5]
        self.assertTrue(raw.validate(self.prepare(summary,only,'rho-nozero'))['validated'])
        for i,grid in enumerate([[],[0,0],[0,1],[0,True]]):
            s=copy.deepcopy(self.spec);s['sampling_design']['rho_grid']=grid
            with self.assertRaises(ValueError):self.prepare(summary,s,'bad-rho'+str(i))

    def test_unknown_route_is_descriptive_gap_and_technical_never_rescued(self):
        summary=self.summary();s=copy.deepcopy(self.spec);s['sampling_design']['type']='unknown'
        with self.assertRaisesRegex(ValueError,'descriptive'):self.prepare(summary,s)
        for i,status in enumerate(['unresolved','known_technical']):
            p=self.summary(name='excluded'+str(i),mutate=lambda r:r['adoption'].update(status=status,role='exclude',known_invalid_replication=status=='known_technical'))
            with self.assertRaises(ValueError):self.prepare(p,name='excluded-bridge'+str(i))

    def test_rehashed_derived_or_input_changes_fail_source_replay(self):
        p=self.prepare()
        for i,file in enumerate(['selection-design.json','input.json','raw/derived.json']):
            dest=self.root/('tamper'+str(i));shutil.copytree(p.parent,dest);f=dest/file
            v=json.loads(f.read_text());v['semantic_tamper']=True;f.write_text(json.dumps(v))
            m=json.loads((dest/'manifest.json').read_text())
            if file=='raw/derived.json':
                inner=json.loads((dest/'raw/summary.json').read_text());inner['artifacts']['derived.json']=raw.io.pin(dest/'raw','derived.json');(dest/'raw/summary.json').write_text(json.dumps(inner))
                m['files']['raw/summary.json']=raw.io.pin(dest,'raw/summary.json')
            m['files'][file]=raw.io.pin(dest,file);(dest/'manifest.json').write_text(json.dumps(m))
            with self.assertRaises(ValueError):raw.validate(dest/'manifest.json')

    def test_v1_actual_parent_creator_bytes_and_replay_unchanged(self):
        import test_raw_units
        f=test_raw_units.RawUnitTests();f.setUp();self.addCleanup(f.doCleanups)
        summary=f.summarize();s=f.root/'spec.json';s.write_text(json.dumps(f.spec))
        old_code=subprocess.check_output(['git','show','c8f9042:research_pipeline/raw_units.py'],cwd=ROOT)
        module_path=self.root/'parent_raw_units.py';module_path.write_bytes(old_code)
        spec=importlib.util.spec_from_file_location('research_pipeline._parent_raw_units',module_path);parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent);parent.__file__=raw.__file__
        old=parent.prepare(summary,s,f.root/'parent');new=raw.prepare(summary,s,f.root/'new')
        self.assertEqual({p.relative_to(old.parent).as_posix():p.read_bytes() for p in old.parent.rglob('*') if p.is_file()},{p.relative_to(new.parent).as_posix():p.read_bytes() for p in new.parent.rglob('*') if p.is_file()})
        self.assertTrue(parent.validate(new)['validated']);self.assertTrue(raw.validate(old)['validated'])

    def qualify(self,bridge,name='qualified',blocked=False):
        from research_pipeline import raw_design
        data=json.loads((bridge.parent/'input.json').read_text());d=decisions_for(data,'blocked_groups' if blocked else 'independent_groups')
        # All facts are explicit test decisions supported by real native methods.
        for row in d['comparisons']:
            row['source_facts']['outcome_definition']['value'].update(construct='vessel mass',material='whole vessel biological material',basis='per vessel')
            row['source_facts']['denominator']['value']='one biological vessel'
            row['source_facts']['biological_unit']['value']['description']='one biological vessel'
            for fact in row['source_facts'].values():
                for ev in fact['evidence']:ev.update(source_id='methods',locator=self.ev['locator'],quote=QUOTE)
        p=self.root/(name+'-decisions.json');p.write_text(json.dumps(d));return raw_design.qualify(bridge,p,self.root/name)

    def test_closed_qualification_move_and_tamper_replay(self):
        from research_pipeline import raw_design
        bridge=self.prepare();p=self.qualify(bridge);moved=self.root/'moved';shutil.move(p.parent,moved)
        shutil.rmtree(self.root/'input');shutil.rmtree(bridge.parent)
        self.assertTrue(raw_design.validate_qualified(moved/'manifest.json')['requests'][0]['run_allowed'])
        q=moved/'bridge/input.json';v=json.loads(q.read_text());v['comparisons'][0]['study_id']='fake';q.write_text(json.dumps(v))
        with self.assertRaises(ValueError):raw_design.validate_qualified(moved/'manifest.json')

    def test_raw_ready_blocked_source_qualification_refuses_independent_V_before_R(self):
        from research_pipeline import raw_design
        bridge=self.prepare();q=self.qualify(bridge,blocked=True)
        report=raw_design.validate_qualified(q);self.assertFalse(report['requests'][0]['run_allowed'])
        with mock.patch.object(raw_design.readiness.subprocess,'run') as call:
            with self.assertRaises(ValueError):raw_design.run(q,self.root/'refused',library=self.root,rscript='/usr/local/bin/Rscript')
            call.assert_not_called()
        self.assertFalse((self.root/'refused').exists())

    @unittest.skipUnless(real_r.available(),'Actual R/metafor library not configured')
    def test_actual_r_through_A_for_independent_matched_and_assumed_routes(self):
        from research_pipeline import raw_design
        summary=self.summary()
        for route in ['independent_groups','matched_blocks','assumed_block_correlation']:
            if route=='matched_blocks':self.matched()
            if route=='assumed_block_correlation':
                self.spec['sampling_design'].pop('block_binding');self.spec['sampling_design'].update(type=route,rho_grid=[0,.5]);self.spec['kind']='sensitivity'
            bridge=self.prepare(summary,name='bridge-'+route);q=self.qualify(bridge,'qualified-'+route,route!='independent_groups')
            out=self.root/('models-'+route);raw_design.run(q,out,library=real_r.LIBRARY,rscript=real_r.RSCRIPT)
            result=json.loads((out/'models/results.json').read_text());self.assertTrue(result['models'])
            self.assertTrue(all(m['status']=='single_study_correlated_effects' for m in result['models']))
            moved=self.root/('moved-result-'+route);shutil.move(out,moved)
            shutil.rmtree(q.parent);shutil.rmtree(bridge.parent)
            if (self.root/'input').exists():shutil.rmtree(self.root/'input')
            self.assertTrue(raw_design.validate_result(moved/'manifest.json')['validated'])
            if route=='matched_blocks':
                result['sampling_design_audit']['records'][0]['effect_covariance'][0][0]+=.1
                (moved/'models/results.json').write_text(json.dumps(result))
                (moved/'execution.json').write_bytes(raw._json(raw_design._result_binding(moved)))
                files,_=raw._tree(moved);files.pop('manifest.json')
                (moved/'manifest.json').write_bytes(raw._json(dict(schema_version=raw_design.RESULT,files=files,human_reviewed=False)))
                with self.assertRaisesRegex(ValueError,'design covariance'):raw_design.validate_result(moved/'manifest.json')

if __name__=='__main__':unittest.main()
