"""Opt-in finite v2 source correspondence; no scientific certification claim."""
import copy
import json
import shutil
import subprocess
import sys
import unittest

import test_summary_tables as legacy
ROOT, adapter = legacy.ROOT, legacy.adapter


class SummaryContextTests(unittest.TestCase):
    setUp = legacy.SummaryTableTests.setUp
    reset = legacy.SummaryTableTests.reset
    bind = legacy.SummaryTableTests.bind
    replace_caption = legacy.SummaryTableTests.replace_caption
    run_recipe = legacy.SummaryTableTests.run_recipe
    bad = legacy.SummaryTableTests.bad

    def v2(self):
        self.recipe['schema_version'] = 'summary-table-recipe@2'
        self.replace_caption('cohort Soil A, Day 1.', 'cohort Soil A.')

    def scope(self, **changes):
        return dict(outcome=['Biomass'], treatment=['Control', 'Treatment'],
                    time=['Day 1', 'Day 2'], background=['Soil A'], **changes)

    def scoped(self, field, value, source_text=None, rows=None, columns=None):
        b = self.bind(field, value, rows or [3,4], columns or [3,4], source_text=source_text)
        b['evidence']['quote'] = legacy.adapter_read(self.inputs/'source.docx')['blocks'][0]['text']
        b['scope'] = self.scope()
        return b

    def test_v2_scoped_mean_se_preserves_missing_counts_and_unknowns(self):
        self.v2()
        self.scoped('centre_kind', 'mean', 'mean')
        self.scoped('error_kind', 'SE', 'standard error')
        p = self.run_recipe()
        rows = json.loads((p.parent/'rows.json').read_text())['rows']
        self.assertTrue(all(r['centre_kind']=='mean' and r['error_kind']=='SE' for r in rows))
        self.assertTrue(all(r['n'] is None and r['analysed_n'] is None and r['unit'] is None for r in rows))
        self.assertIn('unknown_analysed_n', rows[0]['gaps'])
        self.assertIn('unknown_unit', rows[0]['gaps'])
        self.assertTrue(adapter.validate(p)['validated'])

    def test_v2_wrong_identity_and_token_substrings_rejected(self):
        for field, value, text in [('centre_kind','mean','Results'), ('centre_kind','mean','median'),
                                  ('error_kind','SD','6'), ('error_kind','SD','standard error'),
                                  ('centre_kind','mean','meanwhile'), ('error_kind','SE','SEcond')]:
            with self.subTest(text=text):
                self.reset(); self.v2()
                self.replace_caption('Results', 'Results median meanwhile SEcond')
                self.scoped(field, value, text)
                with self.assertRaisesRegex(ValueError, 'identity'): self.run_recipe('bad-identity')

    def test_v2_excerpt_cannot_manufacture_token_boundaries(self):
        self.v2();self.replace_caption('mean ± standard error','meanwhile ± standard error')
        b=self.scoped('centre_kind','mean','mean');b['evidence']['quote']='mean'
        with self.assertRaisesRegex(ValueError,'quote'):self.run_recipe('mean-fragment')
        for index, token in enumerate(['-6','+6','6e2','6%','6,000','6/12']):
            self.reset();self.v2();self.replace_caption('n=6 independent plots','n='+token+' independent plots')
            b=self.count('analysed_n');b['evidence']['quote']='6' if token!='-6' else '6 independent plots'
            with self.assertRaisesRegex(ValueError,'quote'):self.run_recipe('count-fragment'+str(index))

    def test_v2_finite_aliases_and_conflicting_identity_excerpt(self):
        for index, (mean, error, kind) in enumerate([('Means','SD','SD'),('averages','SEM','SE'),('average','standard deviations','SD')]):
            self.reset(); self.v2()
            self.replace_caption('mean ± standard error', mean+' ± '+error)
            self.scoped('centre_kind','mean',mean); self.scoped('error_kind',kind,error)
            self.assertTrue(adapter.validate(self.run_recipe('alias'+str(index)))['validated'])
        self.reset(); self.v2()
        self.replace_caption('mean ± standard error', 'mean ± standard error; other panel mean ± standard deviation')
        b = self.scoped('error_kind', 'SE', 'standard error')
        with self.assertRaisesRegex(ValueError, 'Conflicting.*identity'): self.run_recipe('conflicting-caption')
        b['evidence']['quote'] = 'mean ± standard error'
        self.assertTrue(adapter.validate(self.run_recipe('narrow'))['validated'])
        b['evidence']['quote'] = 'mean standard error'
        with self.assertRaisesRegex(ValueError, 'quote'): self.run_recipe('noncontinuous')

    def test_v2_source_observed_dotted_and_expanded_error_aliases(self):
        aliases=[('S.E.','SE'),('S.E.M.','SE'),('Standard Error of Mean','SE'),
                 ('standard error of the mean','SE'),('S.D.','SD')]
        for index,(word,identity) in enumerate(aliases):
            with self.subTest(word=word):
                self.reset();self.v2();self.replace_caption('standard error',word)
                self.scoped('error_kind',identity,word)
                p=self.run_recipe('observed-alias'+str(index))
                self.assertTrue(adapter.validate(p)['validated'])
                self.assertEqual(json.loads((p.parent/'rows.json').read_text())['rows'][0]['error_kind'],identity)

    def test_v2_observed_error_alias_boundaries_and_conflict(self):
        for index,(word,selected) in enumerate([('XS.E.','S.E.'),('S.E.M.more','S.E.M.'),
                                                ('standard error of meaning','standard error of mean')]):
            self.reset();self.v2();self.replace_caption('standard error',word)
            self.scoped('error_kind','SE',selected)
            with self.assertRaisesRegex(ValueError,'identity'):self.run_recipe('alias-fragment'+str(index))
        self.reset();self.v2();self.replace_caption('standard error','S.E.; separate panel S.D.')
        b=self.scoped('error_kind','SE','S.E.')
        with self.assertRaisesRegex(ValueError,'Conflicting.*identity'):self.run_recipe('dotted-conflict')
        b['evidence']['quote']='mean ± S.E.'
        self.assertTrue(adapter.validate(self.run_recipe('dotted-narrow'))['validated'])

    def test_v2_dimension_labels_cannot_borrow_substrings_of_native_labels(self):
        for index,(label,actual) in enumerate([('Day 1','Day 10'),('Control','ControlXYZ'),
                                               ('Biomass','BiomassX'),('Soil A','Soil AB')]):
            with self.subTest(label=label):
                self.reset();self.v2();self.replace_caption(label,actual)
                self.count('analysed_n')
                with self.assertRaisesRegex(ValueError,'label'):self.run_recipe('dimension-fragment'+str(index))

    def test_v2_decimal_and_compound_label_fragments_and_excerpt_bypass_rejected(self):
        pairs=[('Day 1','Day 1.5'),('Control','Control-2'),('Biomass','Biomass-C'),
               ('Soil A','Soil A-2'),('Control','Pre-Control'),('Control','Control.2'),
               ('Day 1','Day 1 (morning)')]
        for index,(label,actual) in enumerate(pairs):
            for excerpt in [False,True]:
                with self.subTest(label=actual,excerpt=excerpt):
                    self.reset();self.v2();self.replace_caption(label,actual)
                    if excerpt:
                        for b in self.recipe['bindings']:
                            if b['value']==label:b['evidence']['quote']=label
                    self.count('analysed_n')
                    with self.assertRaisesRegex(ValueError,'label|quote'):
                        self.run_recipe('compound-fragment'+str(index)+str(excerpt))

    def test_v2_scope_mentions_do_not_truncate_decimal_or_compound_labels(self):
        self.v2();self.replace_caption('Day 2','Day 1.5')
        for b in self.recipe['bindings']:
            if b['field']=='time' and b['value']=='Day 2':b['value']=b['source_text']='Day 1.5'
        self.replace_caption('cohort Soil A.','cohort Soil A Day 1.5.')
        b=self.count('analysed_n');b['rows']=[4];b['scope']['time']=['Day 1.5']
        self.assertTrue(adapter.validate(self.run_recipe('decimal-scope'))['validated'])
        self.reset();self.v2();self.replace_caption('Treatment','Control-2')
        for b in self.recipe['bindings']:
            if b['field']=='treatment' and b['value']=='Treatment':b['value']=b['source_text']='Control-2'
        self.replace_caption('cohort Soil A.','cohort Soil A Control-2.')
        b=self.count('analysed_n');b['columns']=[4];b['scope']['treatment']=['Control-2']
        self.assertTrue(adapter.validate(self.run_recipe('compound-scope'))['validated'])

    def test_v2_sentence_punctuation_remains_a_label_delimiter(self):
        self.v2()
        self.replace_caption('cohort Soil A.','cohort Soil A, Day 1.')
        self.count('analysed_n')
        self.assertTrue(adapter.validate(self.run_recipe('sentence-period'))['validated'])

    def test_v2_replay_rejects_resealed_false_time_label_and_count_scope(self):
        self.v2();self.replace_caption('Day 1','Day 10')
        time=next(b for b in self.recipe['bindings'] if b['field']=='time' and b['value']=='Day 1')
        time['value']=time['source_text']='Day 10'
        b=self.count('analysed_n');b['scope']['time']=['Day 10']
        p=self.run_recipe('valid-time');self.assertTrue(adapter.validate(p)['validated'])
        # Resealing both recipes cannot turn the actual Day 10 row into Day 1.
        for name in ['recipe.original.json','recipe.json']:
            recipe=json.loads((p.parent/name).read_text())
            for binding in recipe['bindings']:
                if binding['field']=='time' and binding['value']=='Day 10':binding['value']=binding['source_text']='Day 1'
                if binding['field']=='analysed_n':binding['scope']['time']=['Day 1']
            (p.parent/name).write_text(json.dumps(recipe))
        data=json.loads((p.parent/'rows.json').read_text());data['bindings']=copy.deepcopy(recipe['bindings'])
        for row in data['rows']:
            if row['time']=='Day 10':row['time']='Day 1'
            if row['n_cohort'] is not None:row['n_cohort']['time']=['Day 1']
            for provenance in row['count_provenance'].values():provenance['scope']['time']=['Day 1']
        (p.parent/'rows.json').write_text(json.dumps(data))
        (p.parent/'rows.csv').write_bytes((p.parent/'rows.csv').read_bytes().replace(b'Day 10',b'Day 1'))
        manifest=json.loads(p.read_text())
        for name in ['recipe.original.json','recipe.json','rows.json','rows.csv']:manifest['artifacts'][name]=adapter.io.pin(p.parent,name)
        p.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'label'):adapter.validate(p)

    def test_v2_scope_requires_all_dimensions_and_matches_all_selected_rows(self):
        for field in ['unit','centre_kind','error_kind']:
            for dimension, wrong in [('outcome',['Respiration']),('treatment',['Control']),('time',['Day 1']),('background',None)]:
                with self.subTest(field=field,dimension=dimension):
                    self.reset(); self.v2()
                    b=self.scoped(field, {'unit':'g','centre_kind':'mean','error_kind':'SE'}[field],
                                  {'unit':'g','centre_kind':'mean','error_kind':'standard error'}[field])
                    b['scope'][dimension]=wrong
                    with self.assertRaisesRegex(ValueError, 'scope'): self.run_recipe('scope-bad')
        self.reset(); self.v2(); b=self.scoped('unit','g'); del b['scope']['outcome']
        with self.assertRaisesRegex(ValueError, 'scope'): self.run_recipe('missing-dimension')
        del b['scope']
        with self.assertRaisesRegex(ValueError, 'binding'): self.run_recipe('missing-scope')

    def test_v2_caption_context_must_be_narrowed_and_unit_token_is_exact(self):
        self.v2(); self.replace_caption('cohort Soil A.', 'Control Day 1 Biomass Soil A; Treatment Day 2 Biomass Soil A.')
        b=self.scoped('unit','g',rows=[3],columns=[3]); b['scope']['treatment']=['Control']; b['scope']['time']=['Day 1']
        with self.assertRaisesRegex(ValueError,'competing'): self.run_recipe('unit-neighbor')
        # Selecting a continuous source quote avoids borrowing the competing clause.
        self.replace_caption('units g;', 'units g Control Day 1 Biomass Soil A;')
        b['evidence']['quote']='units g Control Day 1 Biomass Soil A'
        self.assertTrue(adapter.validate(self.run_recipe('unit-narrow'))['validated'])
        self.reset(); self.v2(); self.replace_caption('units g;', 'units mg;');self.scoped('unit','g')
        with self.assertRaisesRegex(ValueError,'token'):self.run_recipe('unit-substring')

    def count(self, field, value='6'):
        b=self.scoped(field,value,rows=[3],columns=[3]); b['counting_unit']='independent plots'
        b['scope']['treatment']=['Control'];b['scope']['time']=['Day 1']
        return b

    def test_v2_separate_count_provenance_and_n_only_aliases_analysed(self):
        self.v2()
        self.replace_caption('n=6 independent plots;', 'Design 6 independent plots; sampled 5 independent plots; analysed 4 independent plots;')
        self.count('design_n')
        p=self.run_recipe('design-only'); first=json.loads((p.parent/'rows.json').read_text())['rows'][0]
        self.assertEqual(first['design_n'],'6');self.assertIsNone(first['analysed_n']);self.assertIsNone(first['n'])
        self.assertIn('unknown_analysed_n',first['gaps'])
        self.count('sampled_n','5');self.count('analysed_n','4')
        p=self.run_recipe('separate');d=json.loads((p.parent/'rows.json').read_text());r=d['rows'][0]
        self.assertEqual([r[k] for k in ['design_n','sampled_n','analysed_n','n']],['6','5','4','4'])
        self.assertEqual(set(r['count_provenance']),{'design_n','sampled_n','analysed_n'})
        self.assertEqual(r['count_provenance']['analysed_n']['counting_unit'],'independent plots')
        self.assertEqual(r['count_provenance']['analysed_n']['scope']['time'],['Day 1'])
        self.assertEqual(r['count_provenance']['analysed_n']['evidence']['quote'],self.recipe['bindings'][-1]['evidence']['quote'])
        self.assertTrue(all(row['n'] is None for row in d['rows'][1:]))
        self.assertFalse(d['analysis_ready']);self.assertFalse(d['human_reviewed'])

    def test_v2_complete_statistics_do_not_require_design_or_sampled_count(self):
        self.v2();self.scoped('centre_kind','mean','mean');self.scoped('error_kind','SE','standard error');self.scoped('unit','g')
        self.count('analysed_n')
        p=self.run_recipe();r=json.loads((p.parent/'rows.json').read_text())['rows'][0]
        self.assertIn('unknown_design_n',r['gaps']);self.assertIn('unknown_sampled_n',r['gaps'])
        self.assertTrue(r['source_bundle_complete'])

    def test_v2_rejects_legacy_n_duplicate_counts_and_nonfinite_bool_counts(self):
        for value in [True, 6, 'NaN', 'Infinity', '-6', '6e0', '0']:
            self.reset(); self.v2();self.count('analysed_n',value)
            with self.assertRaises(ValueError):self.run_recipe('invalid-count')
        self.reset();self.v2();self.count('n')
        with self.assertRaisesRegex(ValueError,'binding|field'):self.run_recipe('legacy-n')
        self.reset();self.v2();self.count('design_n');self.count('design_n')
        with self.assertRaisesRegex(ValueError,'Conflicting'):self.run_recipe('duplicate-count')

    def test_v2_broad_declared_scope_cannot_hide_actual_competing_time(self):
        self.v2();self.replace_caption('cohort Soil A.', 'cohort Soil A Day 2.')
        self.scoped('unit','g')
        with self.assertRaisesRegex(ValueError,'competing'):self.run_recipe('broad-scope')

    def test_v2_count_scope_all_dimensions_and_near_label_boundaries(self):
        for dimension, wrong in [('outcome',['Other']),('treatment',['Treatment']),('time',['Day 2']),('background',None)]:
            self.reset();self.v2();b=self.count('analysed_n');b['scope'][dimension]=wrong
            with self.assertRaisesRegex(ValueError,'scope'):self.run_recipe('count-scope')
        self.reset();self.v2();self.replace_caption('Day 2','Day 10')
        # Rebind the physical time label to Day 10 as the source really says.
        for b in self.recipe['bindings']:
            if b['field']=='time' and b['value']=='Day 2':b['value']=b['source_text']='Day 10'
        self.replace_caption('cohort Soil A.', 'cohort Soil A Day 10.')
        b=self.count('analysed_n');b['rows']=[4];b['scope']['time']=['Day 10']
        self.assertTrue(adapter.validate(self.run_recipe('day10'))['validated'])

    def test_v2_null_scope_unknown_context_and_explicit_unknown_identity(self):
        self.v2();self.recipe['bindings']=[b for b in self.recipe['bindings'] if b['field']!='background']
        b=self.scoped('centre_kind','unknown','Results');b['scope']['background']=None
        p=self.run_recipe();r=json.loads((p.parent/'rows.json').read_text())['rows'][0]
        self.assertIsNone(r['centre_kind']);self.assertIsNone(r['background'])
        self.assertIn('unknown_centre_kind',r['gaps'])

    def test_v2_relocation_and_resealed_tamper_replay(self):
        self.v2();self.count('design_n');p=self.run_recipe()
        shutil.rmtree(self.inputs);moved=self.root/'moved';shutil.move(p.parent,moved);p=moved/'package.json'
        self.assertTrue(adapter.validate(p)['validated'])
        d=json.loads((moved/'rows.json').read_text());d['rows'][0]['n']='6'
        (moved/'rows.json').write_text(json.dumps(d));m=json.loads(p.read_text());m['artifacts']['rows.json']=adapter.io.pin(moved,'rows.json');p.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,'replay'):adapter.validate(p)

    def test_v2_counting_unit_is_not_substring_and_unreplicated_is_not_n_one(self):
        self.v2();self.replace_caption('independent plots','independent plotsXYZ');self.count('analysed_n')
        with self.assertRaisesRegex(ValueError,'counting unit'):self.run_recipe('unit-fragment')
        self.reset();self.v2();self.replace_caption('n=6 independent plots','No replicates')
        self.count('analysed_n','1')
        with self.assertRaises(ValueError):self.run_recipe('unreplicated')

    def test_v2_excerpt_does_not_weaken_cross_table_unit_geometry(self):
        from test_attachment_readers import cell
        extra='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell('Biomass (g) increased.')+'</w:tr></w:tbl>'
        self.reset(extra=extra);self.v2()
        b=self.scoped('unit','g');native=legacy.adapter_read(self.inputs/'source.docx')['tables'][1]['rows'][0]['cells'][0]
        b['evidence'].update(locator=native['locator'],quote='Biomass (g)')
        with self.assertRaisesRegex(ValueError,'literal'):self.run_recipe('foreign-excerpt')

    def test_v2_moved_portable_bundle_extracts_and_replays_without_originals(self):
        self.v2();self.count('design_n');recipe=self.inputs/'recipe.json';recipe.write_text(json.dumps(self.recipe))
        bundle=self.root/'bundle'
        built=subprocess.run([sys.executable,'-B','-S',str(ROOT/'tools/build_skill_bundle.py'),'--out',str(bundle)],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(built.returncode,0,built.stderr)
        moved=self.root/'moved-bundle';bundle.rename(moved)
        unrelated=self.root/'unrelated';unrelated.mkdir();package=self.root/'portable-package'
        code="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));sys.argv[0]='summary_tables';runpy.run_module('research_pipeline.summary_tables',run_name='__main__')"
        def cli(*args):
            result=subprocess.run([sys.executable,'-B','-S','-c',code,str(moved),*args],cwd=unrelated,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            return result
        cli('extract',str(recipe),'--out',str(package))
        shutil.rmtree(self.inputs);relocated=self.root/'relocated-package';package.rename(relocated)
        result=cli('validate',str(relocated/'package.json'))
        self.assertTrue(json.loads(result.stdout)['validated'])
        r=json.loads((relocated/'rows.json').read_text())['rows'][0]
        self.assertEqual(r['design_n'],'6');self.assertIsNone(r['n'])

    def test_v1_output_bytes_match_head(self):
        self.bind('centre_kind','mean',[3,4],[3,4],source_text='mean')
        self.bind('error_kind','SE',[3,4],[3,4],source_text='standard error')
        self.bind('unit','g',[3,4],[3,4])
        b=self.bind('n','6',[3],[3]);b.update(counting_unit='plots',cohort=dict(treatment='Control',time='Day 1',background='Soil A'))
        # Execute the immutable committed implementation against the same source/recipe.
        baseline=subprocess.run(['git','show','HEAD:research_pipeline/summary_tables.py'],cwd=ROOT,capture_output=True,check=True).stdout
        baseline_path=self.root/'baseline.py';baseline_path.write_bytes(baseline)
        recipe=self.inputs/'recipe.json';recipe.write_text(json.dumps(self.recipe));old=self.root/'old'
        code="import research_pipeline,runpy,sys; ns=runpy.run_path(sys.argv[1],run_name='research_pipeline.baseline');ns['extract'](sys.argv[2],sys.argv[3])"
        result=subprocess.run([sys.executable,'-B','-S','-c',code,str(baseline_path),str(recipe),str(old)],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        new=self.run_recipe('new').parent
        for path in old.rglob('*'):
            if path.is_file():self.assertEqual(path.read_bytes(),(new/path.relative_to(old)).read_bytes(),str(path))
