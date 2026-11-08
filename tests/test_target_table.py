"""Target cells are explicit projections, never scientific substitutions."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_extraction import dataset, missing, reported

ROOT = Path(__file__).resolve().parents[1]


class TargetTableTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.data = dataset()
        self.original_source = self.base / 'paper.txt'
        shutil.copyfile(self.data['sources'][0]['path'], self.original_source)
        self.data['sources'][0]['path'] = str(self.original_source)
        self.data['observations'][0]['fields']['group_summary_level'] = reported('marginal')
        self.plan = dict(rows=[dict(row_id='R1', label='Control', study_id='E1', comparison_id='C1',
                                  group_id='control', timepoint_id='final', summary_level='marginal')],
                         columns=[dict(column_id='M', label='Mean', outcome='Microbial biomass carbon', statistic='mean', unit='mg C kg-1 dry soil'),
                                  dict(column_id='E', label='SE', outcome='Microbial biomass carbon', statistic='se', unit='mg C kg-1 dry soil')],
                         mappings=[dict(row_id='R1', column_id=c, observation_id='O1') for c in ['M', 'E']])
        self.dataset = self.base / 'dataset.json'
        self.planpath = self.base / 'plan.json'
        self.out = self.base / 'out'

    def run_cli(self, *args):
        return subprocess.run([sys.executable, '-B', '-m', 'research_pipeline.target_table', *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True)

    def build(self, ok=True):
        self.dataset.write_text(json.dumps(self.data), encoding='utf-8')
        self.planpath.write_text(json.dumps(self.plan), encoding='utf-8')
        before = (self.dataset.read_bytes(), self.planpath.read_bytes())
        p = self.run_cli('build', '--dataset', self.dataset, '--plan', self.planpath, '--out', self.out)
        self.assertEqual(before, (self.dataset.read_bytes(), self.planpath.read_bytes()))
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads((self.out / 'table.json').read_text())
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse(self.out.exists())
        return p

    def test_exact_mean_se_order_units_and_relative_relocatable_package(self):
        table = self.build()
        self.assertEqual(table['values'], [[210, 12]])
        self.assertFalse(table['analysis_ready'])
        with (self.out / 'table.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ['row_id', 'label', 'Mean', 'SE'])
        self.assertEqual(rows[1], ['unit', '', 'mg C kg-1 dry soil', 'mg C kg-1 dry soil'])
        self.assertEqual(rows[2], ['R1', 'Control', '210', '12'])
        moved = self.base / 'moved'
        shutil.move(str(self.out), moved)
        self.dataset.unlink()
        self.planpath.unlink()
        self.original_source.unlink()
        p = self.run_cli('validate', moved)
        self.assertEqual(p.returncode, 0, p.stderr)
        saved = json.loads((moved / 'input/dataset.json').read_text())
        self.assertFalse(Path(saved['sources'][0]['path']).is_absolute())
        self.assertEqual(saved['observations'], self.data['observations'])

    def test_mixed_observation_statistic_set_blanks_all_candidates(self):
        first = self.data['observations'][0]
        second = copy.deepcopy(first)
        second['observation_id'] = 'O2'
        second['fields']['sd'] = reported(20)
        second['fields']['analysed_n'] = dict(reported(4), count_unit='plot', scope='Control final')
        self.data['observations'].append(second)
        self.plan['columns'] += [dict(self.plan['columns'][0], column_id='D', statistic='sd'),
                                 dict(self.plan['columns'][0], column_id='N', statistic='analysed_n', unit='n')]
        self.plan['mappings'][1]['observation_id'] = 'O2'
        self.plan['mappings'] += [dict(row_id='R1', column_id=c, observation_id='O2') for c in ['D', 'N']]
        table = self.build()
        self.assertEqual(table['values'], [[None, None, None, None]])
        self.assertEqual(table['summary']['mapped_cells'], 4)
        self.assertEqual(table['summary']['populated_cells'], 0)
        for cell, obs, value, statistic in zip(table['cells'], ['O1', 'O2', 'O2', 'O2'],
                                                [210, 12, 20, 4], ['mean', 'se', 'sd', 'analysed_n']):
            self.assertIn('statistic_set_mismatch', cell['reason'])
            self.assertEqual(cell['observation_id'], obs)
            self.assertEqual(cell['raw_candidate']['fields'][statistic]['value'], value)
            self.assertTrue(cell['evidence'])
            self.assertTrue(cell['source_links'])
        with (self.out / 'gaps.csv').open(encoding='utf-8-sig', newline='') as f:
            self.assertEqual(len(list(csv.DictReader(f))), 4)
        self.assertEqual(self.run_cli('validate', self.out).returncode, 0)

    def test_rejected_other_observation_does_not_poison_usable_set(self):
        second = copy.deepcopy(self.data['observations'][0])
        second['observation_id'] = 'O2'
        self.data['observations'].append(second)
        self.plan['columns'].append(dict(self.plan['columns'][1], column_id='X'))
        self.plan['mappings'].append(dict(row_id='R1', column_id='X', observation_id='O2'))
        variants = [('unit', reported('wrong unit'), 'unit: exact value mismatch'),
                    ('se', missing('unclear'), 'se: unclear')]
        for field, value, reason in variants:
            with self.subTest(field=field):
                old = second['fields'][field]
                second['fields'][field] = value
                table = self.build()
                self.assertEqual(table['values'], [[210, 12, None]])
                self.assertIn(reason, table['cells'][2]['reason'])
                self.assertNotIn('statistic_set_mismatch', table['cells'][2]['reason'])
                shutil.rmtree(self.out)
                second['fields'][field] = old
        self.plan['columns'][2]['unit'] = None
        table = self.build()
        self.assertEqual(table['values'], [[210, 12, None]])
        self.assertIn('target_unit_unknown', table['cells'][2]['reason'])

    def test_different_outcomes_and_display_rows_have_independent_statistic_sets(self):
        second = copy.deepcopy(self.data['observations'][0])
        second['observation_id'] = 'O2'
        second['fields']['outcome'] = reported('DON')
        self.data['observations'].append(second)
        self.plan['columns'][1]['outcome'] = 'DON'
        self.plan['mappings'][1]['observation_id'] = 'O2'
        table = self.build()
        self.assertEqual(table['values'], [[210, 12]])
        shutil.rmtree(self.out)
        second['fields']['outcome'] = reported('Microbial biomass carbon')
        self.plan['columns'][1]['outcome'] = 'Microbial biomass carbon'
        self.plan['rows'].append(dict(self.plan['rows'][0], row_id='R2'))
        self.plan['mappings'][1]['row_id'] = 'R2'
        table = self.build()
        self.assertEqual(table['values'], [[210, None], [None, 12]])

    def test_one_observation_may_use_table_and_methods_evidence_from_different_sources(self):
        methods = self.base / 'methods.txt'
        methods.write_text('Independent experimental replicates are plots: n = 3 per treatment.')
        self.data['sources'].append(dict(source_id='S2', path=str(methods),
                                         sha256=hashlib.sha256(methods.read_bytes()).hexdigest(),
                                         access='full_text', notes='Synthetic methods evidence.'))
        self.data['studies'][0]['source_ids'].append('S2')
        fields = self.data['observations'][0]['fields']
        fields['analysed_n'] = dict(reported(3), count_unit='plot', scope='Control final')
        fields['analysed_n']['evidence'] = [dict(source_id='S2', locator='Methods',
                                                quote='Independent experimental replicates are plots: n = 3 per treatment.')]
        self.plan['columns'].append(dict(self.plan['columns'][0], column_id='N', statistic='analysed_n', unit='n'))
        self.plan['mappings'].append(dict(row_id='R1', column_id='N', observation_id='O1'))
        table = self.build()
        self.assertEqual(table['values'], [[210, 12, 3]])
        self.assertEqual({ev['source_id'] for ev in table['cells'][2]['evidence']}, {'S1', 'S2'})
        self.assertEqual(self.run_cli('validate', self.out).returncode, 0)

    def test_semantic_conflicts_stay_blank_and_keep_raw_candidate(self):
        changes = [('statistic', 'sd', 'sd: not_reported'), ('outcome', 'DON', 'outcome'),
                   ('unit', 'g kg-1', 'unit')]
        for key, value, reason in changes:
            with self.subTest(key=key):
                self.plan['columns'][0][key] = value
                table = self.build()
                self.assertIsNone(table['values'][0][0])
                self.assertIn(reason, table['cells'][0]['reason'])
                self.assertEqual(table['cells'][0]['raw_candidate']['fields']['se']['value'], 12)
                self.assertTrue(table['cells'][0]['source_links'])
                shutil.rmtree(self.out)
                self.plan['columns'][0][key] = {'statistic': 'mean', 'outcome': 'Microbial biomass carbon', 'unit': 'mg C kg-1 dry soil'}[key]

    def test_marginal_never_joint_and_each_identity_is_checked(self):
        for key in ['study_id', 'comparison_id', 'group_id', 'timepoint_id', 'summary_level']:
            with self.subTest(key=key):
                old = self.plan['rows'][0][key]
                self.plan['rows'][0][key] = 'joint'
                table = self.build()
                self.assertEqual(table['values'], [[None, None]])
                self.assertIn('group_summary_level' if key == 'summary_level' else key, table['cells'][0]['reason'])
                shutil.rmtree(self.out)
                self.plan['rows'][0][key] = old

    def test_unknown_central_identity_mean_and_count_never_promoted(self):
        fields = self.data['observations'][0]['fields']
        fields.update(mean=missing('unclear'), central_statistic=reported(210),
                      central_statistic_type=reported('unknown'), design_n=reported(3),
                      analysed_n=missing('unclear'))
        self.plan['columns'] += [dict(self.plan['columns'][0], column_id='C', statistic='central_statistic'),
                                 dict(self.plan['columns'][0], column_id='N', statistic='analysed_n', unit='n')]
        self.plan['mappings'] += [dict(row_id='R1', column_id=c, observation_id='O1') for c in ['C', 'N']]
        table = self.build()
        self.assertEqual(table['values'], [[None, 12, None, None]])
        self.assertIn('central_statistic_type', table['cells'][2]['reason'])
        self.assertEqual(table['cells'][0]['raw_candidate']['fields']['central_statistic']['value'], 210)

    def test_missing_mapping_retains_every_row_and_column(self):
        self.plan['mappings'] = []
        self.plan['rows'].append(dict(self.plan['rows'][0], row_id='R2', label='Unresolved'))
        table = self.build()
        self.assertEqual(table['values'], [[None, None], [None, None]])
        self.assertEqual(len(table['cells']), 4)
        with (self.out / 'gaps.csv').open(encoding='utf-8-sig', newline='') as f:
            self.assertEqual(len(list(csv.DictReader(f))), 4)
        self.assertEqual(table['summary']['blank_cells'], 4)

    def test_unresolved_summary_and_unit_are_blank(self):
        for name in ['group_summary_level', 'unit', 'outcome']:
            old = self.data['observations'][0]['fields'][name]
            self.data['observations'][0]['fields'][name] = missing('unclear')
            table = self.build()
            self.assertEqual(table['values'], [[None, None]])
            shutil.rmtree(self.out)
            self.data['observations'][0]['fields'][name] = old

    def test_explicit_unit_alias_preserves_source_unit_without_conversion(self):
        column = self.plan['columns'][0]
        column['unit'] = 'mg/kg dry soil'
        column['unit_aliases'] = [dict(source_unit='mg C kg-1 dry soil',
                                      reason='Source checked: same carbon mass and dry soil basis; spelling only.')]
        table = self.build()
        cell = table['cells'][0]
        self.assertEqual(cell['value'], 210)
        self.assertEqual(cell['source_unit'], 'mg C kg-1 dry soil')
        self.assertEqual(cell['target_unit'], 'mg/kg dry soil')
        self.assertEqual(cell['unit_alias_reason'], column['unit_aliases'][0]['reason'])
        self.assertEqual(cell['raw_candidate']['fields']['unit']['value'], 'mg C kg-1 dry soil')
        shutil.rmtree(self.out)
        column.pop('unit_aliases')
        column['unit'] = 'g SOC/g soil'
        self.assertIsNone(self.build()['values'][0][0])

    def test_alias_shape_and_duplicate_rejected(self):
        for aliases in [[dict(source_unit='x', reason='')],
                        [dict(source_unit='x', reason='reason', factor=1)],
                        [dict(source_unit='x', reason='reason')] * 2, 'x']:
            self.plan['columns'][0]['unit_aliases'] = aliases
            self.build(ok=False)

    def test_analysed_count_requires_its_own_scope_not_legacy_n(self):
        fields = self.data['observations'][0]['fields']
        fields['analysed_n'] = reported(3)
        self.plan['columns'][0]['statistic'] = 'analysed_n'
        self.plan['columns'][0]['unit'] = 'n'
        table = self.build()
        self.assertIsNone(table['values'][0][0])
        self.assertIn('count_unit', table['cells'][0]['reason'])
        shutil.rmtree(self.out)
        fields['analysed_n'].update(count_unit='plot', scope='Control at final timepoint')
        self.assertEqual(self.build()['values'][0][0], 3)

    def test_unknown_central_numeric_string_never_admitted(self):
        self.data['observations'][0]['fields'].update(central_statistic=reported('210'),
                                                      central_statistic_type=reported('mean'))
        self.plan['columns'][0]['statistic'] = 'central_statistic'
        table = self.build()
        self.assertIsNone(table['values'][0][0])
        self.assertIn('finite numeric', table['cells'][0]['reason'])

    def test_source_copy_tampering_and_output_symlink_rejected(self):
        self.build()
        source = next((self.out / 'input/sources').iterdir())
        source.write_text('tampered')
        self.assertNotEqual(self.run_cli('validate', self.out).returncode, 0)
        shutil.rmtree(self.out)
        self.out.symlink_to(self.base, target_is_directory=True)
        p = self.run_cli('build', '--dataset', self.dataset, '--plan', self.planpath, '--out', self.out)
        self.assertNotEqual(p.returncode, 0)
        self.assertTrue(self.out.is_symlink())

    def test_csv_formula_guard_does_not_change_json_value(self):
        self.plan['rows'][0]['label'] = '=1+1'
        table = self.build()
        self.assertEqual(table['rows'][0]['label'], '=1+1')
        self.assertIn("'=1+1", (self.out / 'table.csv').read_text(encoding='utf-8-sig'))

    def test_analysed_n_uses_count_unit_and_duplicate_labels_keep_order(self):
        fields = self.data['observations'][0]['fields']
        fields['analysed_n'] = dict(reported(4), count_unit='plot', scope='Control final timepoint')
        self.plan['columns'][0].update(statistic='analysed_n', unit='n', label='Sample size')
        self.plan['columns'][1].update(label='Sample size')
        table = self.build()
        self.assertEqual(table['values'], [[4, 12]])
        cell = table['cells'][0]
        self.assertEqual(cell['source_unit'], 'plot')
        self.assertEqual(cell['target_unit'], 'n')
        self.assertEqual(cell['count_scope'], 'Control final timepoint')
        with (self.out / 'table.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ['row_id', 'label', 'Sample size', 'Sample size'])
        self.assertEqual(rows[1], ['unit', '', 'n', 'mg C kg-1 dry soil'])

    def test_negative_numeric_values_export_as_numbers_strings_are_guarded(self):
        self.data['observations'][0]['fields']['mean'] = reported(-1.25)
        self.plan['rows'][0]['label'] = '-1+formula'
        table = self.build()
        self.assertEqual(table['values'][0][0], -1.25)
        with (self.out / 'table.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[2][2], '-1.25')
        self.assertEqual(rows[2][1], "'-1+formula")

    def test_unknown_target_unit_retains_blank_cells_raw_values_and_rows(self):
        self.plan['columns'][0]['unit'] = None
        self.data['observations'][0]['fields']['mean'] = reported(42)
        self.plan['rows'].append(dict(self.plan['rows'][0], row_id='R2', label='Unreported row'))
        table = self.build()
        self.assertEqual(table['values'], [[None, 12], [None, None]])
        self.assertEqual(table['cells'][0]['target_unit'], None)
        self.assertIn('target_unit_unknown', table['cells'][0]['reason'])
        self.assertEqual(table['cells'][0]['raw_candidate']['fields']['mean']['value'], 42)
        self.assertEqual(table['cells'][2]['row_id'], 'R2')
        self.assertIn('missing_mapping', table['cells'][2]['reason'])
        with (self.out / 'table.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[1], ['unit', '', '', 'mg C kg-1 dry soil'])
        self.assertEqual(len(rows), 4)
        self.assertEqual(self.run_cli('validate', self.out).returncode, 0)

    def test_oversized_projection_refuses_publication_without_side_effects(self):
        from research_pipeline import target_table
        self.data['observations'][0]['fields']['mean']['evidence'][0]['quote'] = 'x' * 12000
        self.plan['rows'] = [dict(self.plan['rows'][0], row_id='R' + str(i)) for i in range(12)]
        self.plan['mappings'] = [dict(row_id=r['row_id'], column_id='M', observation_id='O1')
                                 for r in self.plan['rows']]
        self.dataset.write_text(json.dumps(self.data), encoding='utf-8')
        self.planpath.write_text(json.dumps(self.plan), encoding='utf-8')
        before = {p.name: p.read_bytes() for p in self.base.iterdir() if p.is_file()}
        # Scale down only the writer budget: reproduce repeated-evidence growth
        # without producing a 40 MiB artifact on every regression run.
        with mock.patch.object(target_table, 'MAX_PACKAGE_FILE_BYTES', 65536, create=True):
            with self.assertRaisesRegex(ValueError, 'exceeds.*byte limit'):
                target_table.build(self.dataset, self.planpath, self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.base.iterdir() if p.is_file()})
        self.assertEqual(set(p.name for p in self.base.iterdir()), set(before))

    def test_invalid_plans_rejected_without_output(self):
        original = copy.deepcopy(self.plan)
        variants = []
        for collection in ['rows', 'columns', 'mappings']:
            p = copy.deepcopy(original); p[collection].append(copy.deepcopy(p[collection][0])); variants.append(p)
        for key in ['row_id', 'column_id', 'observation_id']:
            p = copy.deepcopy(original); p['mappings'][0][key] = 'ABSENT'; variants.append(p)
        for statistic in ['n', 'design_n', True, ['mean']]:
            p = copy.deepcopy(original); p['columns'][0]['statistic'] = statistic; variants.append(p)
        p = copy.deepcopy(original); p['rows'][0]['extra'] = 'ignored?'; variants.append(p)
        p = copy.deepcopy(original); p['rows'] = 'wrong'; variants.append(p)
        p = copy.deepcopy(original); p['columns'] *= 101; variants.append(p)
        for p in variants:
            self.plan = p
            with self.subTest(plan=p): self.build(ok=False)

    def test_missing_evidence_corrupt_sources_and_duplicate_ids_rejected(self):
        original = copy.deepcopy(self.data)
        self.data['observations'][0]['fields']['mean']['evidence'] = []
        self.build(ok=False)
        self.data = copy.deepcopy(original)
        self.data['sources'][0]['sha256'] = '0' * 64
        self.build(ok=False)
        self.data = copy.deepcopy(original)
        self.data['observations'].append(copy.deepcopy(self.data['observations'][0]))
        self.build(ok=False)

    def test_existing_output_and_unsafe_paths_do_not_mutate_inputs(self):
        self.out.mkdir(); marker = self.out / 'keep'; marker.write_text('keep')
        self.dataset.write_text(json.dumps(self.data)); self.planpath.write_text(json.dumps(self.plan))
        before = self.dataset.read_bytes()
        p = self.run_cli('build', '--dataset', self.dataset, '--plan', self.planpath, '--out', self.out)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(marker.read_text(), 'keep')
        self.assertEqual(self.dataset.read_bytes(), before)
        p = self.run_cli('build', '--dataset', self.base, '--plan', self.planpath, '--out', self.base / 'new')
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse((self.base / 'new').exists())

    def test_replay_detects_output_and_source_tampering(self):
        self.build()
        (self.out / 'table.csv').write_text('forged')
        self.assertNotEqual(self.run_cli('validate', self.out).returncode, 0)

    def test_semantic_replay_detects_resealed_output(self):
        self.build()
        from research_pipeline.review_support import pin, write_json
        table = json.loads((self.out / 'table.json').read_text()); table['values'][0][0] = 999
        write_json(self.out / 'table.json', table)
        manifest = json.loads((self.out / 'manifest.json').read_text())
        manifest['files'] = [pin(self.out, p['path']) for p in manifest['files']]
        write_json(self.out / 'manifest.json', manifest)
        self.assertNotEqual(self.run_cli('validate', self.out).returncode, 0)


if __name__ == '__main__':
    unittest.main()
