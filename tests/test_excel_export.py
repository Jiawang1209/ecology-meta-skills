"""Source-bound workbook views; synthetic fixtures, never scientific accuracy."""
import importlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
import test_dual_agent_review as fixtures
from research_pipeline import dual_agent_review as dual
from research_pipeline import review_support as io

class ExcelExportTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.DualAgentReviewTests();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.excel_export'),'Unified Excel exporter is missing')
        return importlib.import_module('research_pipeline.excel_export')

    def selection(self,pending=False):
        self.fixture.data['observations'][0]['fields']['mean']['value']=0
        self.fixture.data['observations'][0]['fields']['group']['value']='=1+1'
        comparison=self.fixture.comparison()
        records=dual.validate(comparison)['records']
        decisions=[] if pending else [dict(record_id=r['record_id'],choice='extractor',reason='Controlled synthetic selection.',evidence=[dict(source_id='S1',locator='Synthetic source',quote='Control')]) for r in records]
        path=self.fixture.decisions(comparison,decisions)
        return dual.resolve(comparison,path,self.root/'selection')

    def test_projection_keeps_zero_unknowns_all_fields_and_both_alternatives(self):
        selection=self.selection();data=self.api().projection([('P1',selection)])
        tables={s['name']:s for s in data['sheets']}
        self.assertTrue({'总览','作者统计','图形估值','未知与缺失','分歧记录','逐字段原稿','原文证据','来源索引'}<=set(tables))
        author=tables['作者统计'];row=dict(zip(author['columns'],author['rows'][0]))
        self.assertEqual(row['mean'],0);self.assertIsNone(row['analysed_n'])
        self.assertEqual(row['group'],'=1+1')
        raw=tables['逐字段原稿'];i=raw['columns'].index('view')
        self.assertEqual({r[i] for r in raw['rows']},{'extractor','reviewer','selected'})
        self.assertTrue(tables['未知与缺失']['rows']);self.assertTrue(tables['原文证据']['rows'])
        self.assertFalse(data['human_reviewed']);self.assertFalse(data['analysis_ready'])

    def test_pending_record_stays_in_author_view_without_promoting_an_alternative(self):
        data=self.api().projection([('P1',self.selection(True))])
        sheet=next(s for s in data['sheets'] if s['name']=='作者统计');r=dict(zip(sheet['columns'],sheet['rows'][0]))
        self.assertEqual(r['choice'],'pending');self.assertIsNone(r['mean'])
        self.assertTrue(next(s for s in data['sheets'] if s['name']=='未知与缺失')['rows'])

    def test_duplicate_ids_and_nonselection_reject(self):
        p=self.selection();api=self.api()
        with self.assertRaises(ValueError):api.projection([('P1',p),('P1',p)])
        with self.assertRaises(ValueError):api.projection([('P1',p.parent/'comparison/manifest.json')])

    def test_pack_roundtrip_and_moved_links_with_actual_renderer(self):
        api=self.api();selection=self.selection();out=self.root/'delivery'
        node=Path('/Users/liuyue/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        modules=node.parent.parent/'node_modules'
        if not node.is_file():self.skipTest('Optional actual host artifact-tool renderer unavailable')
        manifest=api.export(out,selections=[('P1',selection)],node=node,modules=modules)
        report=api.validate(manifest)
        self.assertEqual(report['papers'],1);self.assertTrue((out/'results.xlsx').is_file())
        moved=self.root/'moved';shutil.copytree(out,moved)
        shutil.rmtree(selection.parent)
        self.assertEqual(api.validate(moved)['papers'],1)
        with zipfile.ZipFile(moved/'results.xlsx') as z:
            xml=''.join(z.read(n).decode() for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml'))
            self.assertNotIn('<f>',xml);self.assertIn('hyperlink',xml)
            ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
            sheet=ET.fromstring(z.read('xl/worksheets/sheet2.xml'))
            tags=[n.tag.split('}')[-1] for n in sheet]
            self.assertLess(tags.index('hyperlinks'),tags.index('tableParts'))
            strings=[''.join(t.text or '' for t in item.iter(ns+'t')) for item in ET.fromstring(z.read('xl/sharedStrings.xml'))]
            cell=next(c for c in sheet.iter(ns+'c') if c.attrib['r']=='E2')
            literal=''.join(t.text or '' for t in cell.iter(ns+'t')) if cell.attrib.get('t')=='inlineStr' else strings[int(cell.find(ns+'v').text)]
            self.assertEqual(literal,'=1+1')
        with self.assertRaises(ValueError):api.export(out,selections=[('P1',moved/'evidence/P1/manifest.json')],node=node,modules=modules)
        source=next((moved/'sources').iterdir());source.write_bytes(b'changed')
        with self.assertRaises(ValueError):api.validate(moved)

    def test_renderer_failure_never_publishes_a_partial_package(self):
        api=self.api();p=self.selection();out=self.root/'absent-renderer'
        with self.assertRaises((ValueError,OSError)):
            api.export(out,selections=[('P1',p)],node=self.root/'missing-node',modules=self.root/'missing-modules')
        self.assertFalse(out.exists())

    def test_exported_workbook_edit_rejects_even_when_file_pin_is_updated(self):
        api=self.api();p=self.selection();out=self.root/'tamper'
        node=Path('/Users/liuyue/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        if not node.is_file():self.skipTest('Optional actual renderer unavailable')
        api.export(out,selections=[('P1',p)],node=node,modules=node.parent.parent/'node_modules')
        book=out/'results.xlsx'
        with zipfile.ZipFile(book) as z:files={n:z.read(n) for n in z.namelist()}
        name='xl/worksheets/sheet2.xml';self.assertIn(b'<v>0</v>',files[name])
        files[name]=files[name].replace(b'<v>0</v>',b'<v>999</v>',1)
        with zipfile.ZipFile(book,'w',zipfile.ZIP_DEFLATED) as z:
            for n,b in files.items():z.writestr(n,b)
        meta=io.load(out/'manifest.json')
        meta['files']=[io.pin(out,x['path']) for x in meta['files']]
        io.write_json(out/'manifest.json',meta)
        with self.assertRaises(ValueError):api.validate(out)

    def test_conflicting_project_summary_cannot_hide_typed_unknowns(self):
        api=self.api();selection=self.selection()
        with self.assertRaises(ValueError):api.projection([('P1',selection)],metadata={'P1':dict(status='completed',scientific_unresolved=False,material_gaps=[])})

    def test_repointed_named_sheets_reject_after_repin(self):
        api=self.api();p=self.selection();out=self.root/'swapped'
        node=Path('/Users/liuyue/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        if not node.is_file():self.skipTest('Optional renderer unavailable')
        api.export(out,selections=[('P1',p)],node=node,modules=node.parent.parent/'node_modules')
        book=out/'results.xlsx'
        with zipfile.ZipFile(book) as z:files={n:z.read(n) for n in z.namelist()}
        name='xl/_rels/workbook.xml.rels';rels=ET.fromstring(files[name]);sheets=[r for r in rels if r.attrib['Type'].endswith('/worksheet')]
        sheets[1].attrib['Target'],sheets[2].attrib['Target']=sheets[2].attrib['Target'],sheets[1].attrib['Target']
        files[name]=ET.tostring(rels)
        with zipfile.ZipFile(book,'w',zipfile.ZIP_DEFLATED) as z:
            for n,b in files.items():z.writestr(n,b)
        meta=io.load(out/'manifest.json');meta['files']=[io.pin(out,x['path']) for x in meta['files']];io.write_json(out/'manifest.json',meta)
        with self.assertRaises(ValueError):api.validate(out)

    def test_rehashed_extra_package_member_rejects(self):
        api=self.api();p=self.selection();out=self.root/'extra'
        node=Path('/Users/liuyue/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        if not node.is_file():self.skipTest('Optional renderer unavailable')
        api.export(out,selections=[('P1',p)],node=node,modules=node.parent.parent/'node_modules')
        (out/'arbitrary.txt').write_text('Not a declared export member')
        meta=io.load(out/'manifest.json');meta['files'].append(io.pin(out,'arbitrary.txt'));io.write_json(out/'manifest.json',meta)
        with self.assertRaises(ValueError):api.validate(out)

    def test_graph_only_n_unknown_scope_and_actual_source_are_visible(self):
        f=self.fixture;original_session=f.session
        def session(*args,**kwargs):
            first=f.root/'unrelated.txt';first.write_text('First source is unrelated to figure')
            f.plan['sources'].insert(0,dict(source_id='S0',path=str(first)))
            return original_session(*args,**kwargs)
        f.session=session
        comparison=f.figure_pair(both=f.known_geometry,expected_groups=['001'])
        records=dual.validate(comparison)['records']
        decisions=[dict(record_id=r['record_id'],choice='extractor',reason='Controlled synthetic graph choice',evidence=[dict(source_id='S1',locator='Synthetic image',quote='Synthetic')]) for r in records if r['extractor']]
        selection=dual.resolve(comparison,f.decisions(comparison,decisions),self.root/'graph-selection')
        data=self.api().projection([('PFIG',selection)])
        tables={s['name']:s for s in data['sheets']}
        graph=[dict(zip(tables['图形估值']['columns'],r)) for r in tables['图形估值']['rows']]
        self.assertTrue(all(r['source_link'].endswith('.png') for r in graph if r['choice']!='pending'))
        self.assertTrue(all('scope' in r and 'expected' in r and 'observation_id' in r for r in graph))
        unknown=[dict(zip(tables['未知与缺失']['columns'],r)) for r in tables['未知与缺失']['rows']]
        self.assertTrue(any('analysed_n' in r['field'] for r in unknown))

    def test_overflow_rejected_field_links_to_its_exact_original(self):
        f=self.fixture;data=json.loads(json.dumps(f.data));long='rejected:'+('x'*33000)
        data['observations'][0]['fields']['group']['value']=long
        comp=f.comparison(b=data);records=dual.validate(comp)['records']
        choices=[dict(record_id=r['record_id'],choice='extractor',reason='Synthetic selection',evidence=[dict(source_id='S1',locator='Source',quote='Control')]) for r in records]
        selected=dual.resolve(comp,f.decisions(comp,choices),self.root/'selected-overflow')
        projected=self.api().projection([('P1',selected)])
        tab=next(s for s in projected['sheets'] if s['name']=='逐字段原稿')
        row=next(dict(zip(tab['columns'],r)) for r in tab['rows'] if dict(zip(tab['columns'],r))['view']=='reviewer' and dict(zip(tab['columns'],r))['field']=='group')
        self.assertIn('完整内容',row['value']);self.assertEqual(row['evidence_link'],'evidence/P1/comparison/reviewer/projection.json')
        self.assertIn(long,io.load(selected.parent/'comparison/reviewer/projection.json')['observations']['O1']['observation']['fields']['group']['value'])

    def test_preview_path_cannot_overwrite_a_source(self):
        api=self.api();p=self.selection();out=self.root/'preview-fenced'
        node=Path('/Users/liuyue/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        with self.assertRaises(ValueError):api.export(out,selections=[('P1',p)],node=node,modules=node.parent.parent/'node_modules',previews=p.parent)
        self.assertFalse((p.parent/'1.png').exists());self.assertFalse(out.exists())

    def test_metadata_cannot_introduce_acceptance_flags(self):
        api=self.api();p=self.selection()
        with self.assertRaises(ValueError):api.projection([('P1',p)],metadata={'P1':{'human_reviewed':True}})

    def test_project_output_cannot_be_nested_in_original_project(self):
        from benchmarks.adaptive_stress import run
        api=self.api();run(self.root/'sim',papers=1,capacity=1)
        original=self.root/'sim/project';out=original/'new-export'
        node=Path('/Users/liuyue/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        with self.assertRaises(ValueError):api.export(out,project=original,node=node,modules=node.parent.parent/'node_modules')
        self.assertFalse(out.exists())

    def test_study_metadata_difference_remains_visible_in_disagreement_view(self):
        f=self.fixture;right=json.loads(json.dumps(f.data));right['studies'][0]['eligibility']='uncertain'
        comp=f.comparison(b=right);records=dual.validate(comp)['records']
        decisions=[dict(record_id=r['record_id'],choice='extractor',reason='Synthetic',evidence=[dict(source_id='S1',locator='Source',quote='Control')]) for r in records]
        sel=dual.resolve(comp,f.decisions(comp,decisions),self.root/'context-study')
        data=self.api().projection([('P1',sel)]);table=next(s for s in data['sheets'] if s['name']=='分歧记录')
        row=next(dict(zip(table['columns'],r)) for r in table['rows'] if dict(zip(table['columns'],r))['field']=='study_context')
        self.assertNotEqual(row['extractor'],row['reviewer']);self.assertIn('eligibility',row['reviewer'])

    def test_falsey_metadata_is_not_silently_replaced(self):
        api=self.api();sel=self.selection()
        for value in [[],False,'']:
            with self.subTest(value=value),self.assertRaises(ValueError):api.projection([('P1',sel)],metadata=value)

    def test_long_decisions_and_project_gaps_link_exact_retained_content(self):
        f=self.fixture;right=json.loads(json.dumps(f.data));right['observations'][0]['fields']['mean']['value']=99
        comp=f.comparison(b=right);records=dual.validate(comp)['records'];long='decision:'+('x'*33000)
        decisions=[dict(record_id=r['record_id'],choice='extractor',reason=long,evidence=[dict(source_id='S1',locator='Source',quote='Control')]) for r in records]
        sel=dual.resolve(comp,f.decisions(comp,decisions),self.root/'long-decision')
        data=self.api().projection([('P1',sel)],metadata={'P1':dict(status='completed_with_unresolved',scientific_unresolved=True,material_gaps=[long])})
        tables={s['name']:s for s in data['sheets']}
        rows=[dict(zip(tables['分歧记录']['columns'],r)) for r in tables['分歧记录']['rows']]
        self.assertTrue(rows)
        for row in rows:
            self.assertIn('完整内容',row['decision_reason']);self.assertEqual(row['decision_link'],'evidence/P1/selections.json')
        gaps=[dict(zip(tables['未知与缺失']['columns'],r)) for r in tables['未知与缺失']['rows'] if r[tables['未知与缺失']['columns'].index('view')]=='project']
        self.assertEqual(gaps[0]['evidence_link'],'projection.json')
