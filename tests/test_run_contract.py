"""Generic run closure checks use declared inventories, never scenario lists as scope."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'research_pipeline/run_contract.py'
SPEC = importlib.util.spec_from_file_location('run_contract', MODULE) if MODULE.exists() else None
RUN = importlib.util.module_from_spec(SPEC) if SPEC else None
if SPEC:
    SPEC.loader.exec_module(RUN)
PREP_SPEC = importlib.util.spec_from_file_location('existing_prepare', ROOT / 'skills/ecology-meta-analysis/scripts/prepare.py')
PREP = importlib.util.module_from_spec(PREP_SPEC)
PREP_SPEC.loader.exec_module(PREP)


class RunContractTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(RUN, 'generic autonomous run contract has not been implemented')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.protocol = {
            'schema_version': 'autonomous-run-protocol/1', 'question': 'Does grazing affect enzyme activity?',
            'actor': {'type': 'AI', 'human_reviewed': False}, 'review_type': 'systematic_review',
            'goals': [{'id': 'enzyme', 'outcome': 'phosphatase activity', 'unit': 'umol/h/g',
                       'requested_scope': {}, 'effect_measure': 'MD', 'inference': 'pooled', 'scenario_kind': 'primary', 'model_method': 'REML'}],
            'scope': {'source_ids': ['paper'], 'queries': [{'id': 'q1', 'text': 'grazing phosphatase'}]},
            'selection_policy': 'Discover all actual times and doses; selections need recorded rationale.',
            'missingness_policy': 'Keep unavailable statistics unknown; one bounded source revisit.',
            'autonomous_authority': 'AI may select and run supported methods; no author contact or publication.'}
        self.targets = [self.target('early_low', 'A', 'early', 'low'), self.target('late_high', 'A', 'late', 'high')]
        self.source = self.root / 'paper.txt'
        self.source.write_text('Synthetic paper: early low and late high enzyme activity, with independent plots.\n')
        self.evidence = {
            'schema_version': 'autonomous-run-evidence/1',
            'sources': [{'id': 'paper', 'state': 'checked', 'reason': 'Read complete source',
                         **self.pin(self.source), 'inventory': self.inventory()}],
            'query_runs': [{'id': 'q1', 'status': 'complete', 'reason': 'Bounded query executed',
                            'artifact': self.write_pin('query.json', {'hits': []})}],
            'dispositions': [self.disposition(t['id']) for t in self.targets], 'analyses': []}

    def target(self, tid, study, time, dose, outcome='phosphatase activity', unit='umol/h/g'):
        return dict(id=tid, study_id=study, outcome=outcome, unit=unit,
                    dimensions={'time': time, 'dose': dose}, locator='table 2', quote='Synthetic declared target')

    @staticmethod
    def pin(path):
        return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

    def write_pin(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data))
        return self.pin(path)

    def inventory(self, complete=True):
        return self.write_pin('inventory.json', {'schema_version': 'autonomous-target-inventory/1',
            'source_id': 'paper', 'complete': complete, 'targets': self.targets})

    @staticmethod
    def disposition(tid, status='unavailable', **kwargs):
        return dict(target_id=tid, status=status, reason='Source lacks usable biological uncertainty', **kwargs)

    def freeze(self):
        p = self.root / 'protocol-input.json'
        p.write_text(json.dumps(self.protocol))
        return RUN.freeze(p, self.root / 'frozen')

    def evaluate(self, name='evaluation'):
        frozen = self.root / 'frozen'
        if not frozen.exists():
            self.freeze()
        self.evidence.setdefault('protocol_sha256', hashlib.sha256((frozen / 'protocol.json').read_bytes()).hexdigest())
        ep = self.root / 'evidence-input.json'
        ep.write_text(json.dumps(self.evidence))
        RUN.evaluate(frozen, ep, self.root / name)
        return json.loads((self.root / name / 'receipt.json').read_text())

    def test_bounded_workflow_complete_is_separate_from_unfulfilled_pooling(self):
        r = self.evaluate()
        self.assertTrue(r['coverage']['complete'])
        self.assertTrue(r['workflow_complete'])
        self.assertFalse(r['requested_inference_fulfilled'])
        self.assertEqual(r['disposition_counts']['unavailable'], 2)
        self.assertIn('no_independent_model_replay', r['evidence_limits'])
        self.assertEqual(RUN.validate(self.root / 'evaluation'), r)

    def test_all_actual_time_dose_targets_need_dispositions(self):
        self.evidence['dispositions'].pop()
        r = self.evaluate()
        self.assertEqual(r['coverage']['missing_target_ids'], ['late_high'])
        self.assertFalse(r['workflow_complete'])
        self.assertIn('dispose:late_high', r['next_actions'])

    def test_early_requested_scope_does_not_erase_later_discovery(self):
        self.protocol['goals'][0]['requested_scope'] = {'time': ['early']}
        self.evidence['dispositions'][1] = self.disposition('late_high', 'excluded')
        r = self.evaluate()
        self.assertEqual(r['coverage']['discovered_count'], 2)
        self.assertEqual(r['goals'][0]['requested_target_ids'], ['early_low'])

    def test_unseen_outcome_requires_explicit_outside_scope_disposition(self):
        self.targets.append(self.target('water', 'A', 'early', 'low', 'water retention', '%'))
        self.evidence['sources'][0]['inventory'] = self.inventory()
        self.assertIn('water', self.evaluate()['coverage']['missing_target_ids'])
        self.evidence['dispositions'].append(self.disposition('water', 'excluded'))
        self.assertTrue(self.evaluate('resolved')['workflow_complete'])

    def test_unsupported_design_closes_task_but_not_requested_inference(self):
        self.evidence['dispositions'] = [self.disposition(t['id'], 'unsupported') for t in self.targets]
        r = self.evaluate()
        self.assertTrue(r['workflow_complete'])
        self.assertFalse(r['requested_inference_fulfilled'])

    def test_partial_required_queries_cannot_claim_query_completion(self):
        self.protocol['scope']['queries'].append({'id': 'q2', 'text': 'grazing enzyme supplements'})
        r = self.evaluate()
        self.assertFalse(r['queries_complete'])
        self.assertFalse(r['workflow_complete'])
        self.assertIn('query:q2', r['next_actions'])

    def test_unknown_source_and_not_read_remain_distinct(self):
        self.protocol['scope']['source_ids'] += ['unlocated', 'unread']
        self.evidence['sources'] += [dict(id='unlocated', state='unknown', reason='No source located'),
                                     dict(id='unread', state='not_read', reason='Not executed')]
        r = self.evaluate()
        self.assertEqual(r['source_states']['unlocated'], 'unknown')
        self.assertEqual(r['source_states']['unread'], 'not_read')
        self.assertFalse(r['coverage']['complete'])
        self.assertFalse(r['workflow_complete'])
        self.assertIn('read:unread', r['next_actions'])
        self.assertNotIn('read:unlocated', r['next_actions'])

    def test_declared_incomplete_inventory_and_pending_query_require_work(self):
        self.evidence['sources'][0]['inventory'] = self.inventory(False)
        self.evidence['query_runs'][0]['status'] = 'pending'
        r = self.evaluate()
        self.assertFalse(r['coverage']['complete'])
        self.assertFalse(r['workflow_complete'])
        self.assertIn('discover:paper', r['next_actions'])

    def test_duplicate_and_unknown_dispositions_reject(self):
        for disposition in (self.disposition('early_low'), self.disposition('absent')):
            with self.subTest(disposition=disposition):
                self.evidence['dispositions'].append(disposition)
                with self.assertRaises(ValueError):
                    self.evaluate()
                self.evidence['dispositions'].pop()

    def test_actual_source_and_query_artifact_hashes_are_checked(self):
        for path in (self.source, self.root / 'query.json', self.root / 'inventory.json'):
            with self.subTest(path=path):
                before = path.read_bytes()
                path.write_bytes(before + b'changed')
                with self.assertRaises(ValueError):
                    self.evaluate()
                self.assertFalse((self.root / 'evaluation').exists())
                path.write_bytes(before)

    def test_protocol_source_receipt_and_extra_file_tamper_rejected(self):
        self.evaluate()
        for relative in ('protocol/protocol.json', 'receipt.json', 'artifacts/0.bin'):
            path = self.root / 'evaluation' / relative
            with self.subTest(path=path):
                before = path.read_bytes()
                path.write_bytes(before + b' ')
                with self.assertRaises(ValueError):
                    RUN.validate(self.root / 'evaluation')
                path.write_bytes(before)
        extra = self.root / 'evaluation' / 'extra.txt'
        extra.write_text('not pinned')
        with self.assertRaises(ValueError):
            RUN.validate(self.root / 'evaluation')

    def test_new_output_only_and_frozen_protocol_tamper_reject(self):
        self.freeze()
        with self.assertRaises(ValueError):
            RUN.freeze(self.root / 'protocol-input.json', self.root / 'frozen')
        self.evaluate()
        with self.assertRaises(ValueError):
            self.evaluate()
        frozen = self.root / 'frozen/protocol.json'
        frozen.write_bytes(frozen.read_bytes() + b' ')
        with self.assertRaises(ValueError):
            self.evaluate('other')

    def test_permutations_and_filename_renames_preserve_receipt(self):
        r = self.evaluate()
        self.targets.reverse()
        self.evidence['sources'][0]['inventory'] = self.inventory()
        self.evidence['dispositions'].reverse()
        renamed = self.root / 'renamed-paper.txt'
        self.source.rename(renamed)
        self.evidence['sources'][0].update(self.pin(renamed))
        self.assertEqual(r, self.evaluate('permuted'))

    def package(self, studies=2, conditional=False):
        ev = {'source_id': 'paper', 'locator': 'table 2', 'quote': 'Synthetic independent plots'}
        def group(label, mean):
            return dict(label=label, cohort={'id': label, 'statement': 'Same independent biological plots'},
                mean={'value': mean, 'evidence': ev}, error={'value': 2, 'type': 'SD', 'evidence': ev},
                n={'status': 'reported', 'report_n': 4, 'biological_n': 4, 'adopted_n': None, 'evidence': ev})
        comparisons = []
        for i in range(studies):
            comparisons.append(dict(id='c' + str(i), study_id=chr(65 + i), design='independent_groups',
                outcome='phosphatase activity', unit='umol/h/g', unit_evidence=ev,
                treatment=group('grazed' + str(i), -2), control=group('control' + str(i), -4)))
        if conditional:
            comparisons[0]['treatment']['n'].update(status='conditional', biological_n=None, adopted_n=4,
                basis='AI hypothesis', assumptions=['Independent plots'], risks=['Uncertain allocation'])
        data = dict(schema_version=1, question={'text': self.protocol['question'], 'outcome': 'phosphatase activity',
            'unit': 'umol/h/g', 'measure': 'MD'}, sources=[dict(id='paper', **self.pin(self.source))],
            comparisons=comparisons, scenarios=[dict(id='main', kind='primary',
                comparison_ids=[c['id'] for c in comparisons], rationale='Declared early-time question')])
        inp = self.root / 'analysis-input.json'
        inp.write_text(json.dumps(data))
        if conditional:
            # Create a valid sensitivity package, then change primary input and repin everything.
            data['scenarios'][0]['kind'] = 'sensitivity'
            inp.write_text(json.dumps(data))
        PREP.prepare(inp, self.root / 'prepared')
        if conditional:
            data['scenarios'][0]['kind'] = 'primary'
            # prepare validator must reject even when outer hashes match corrupted package bytes.
            prepared_input = self.root / 'prepared/input.json'
            prepared_input.write_text(json.dumps(data))
            manifest_path = self.root / 'prepared/manifest.json'
            manifest = json.loads(manifest_path.read_text())
            manifest['files']['input.json'] = self.pin(prepared_input)['sha256']
            manifest_path.write_text(json.dumps(manifest))
        result = dict(schema_version=1, question=data['question'], models=[dict(scenario_id='main',
            comparison_ids=[c['id'] for c in comparisons], study_ids=[c['study_id'] for c in comparisons],
            k=studies, status='pooled' if studies > 1 else 'single_study_descriptive',
            method='REML' if studies > 1 else 'none', estimate=2.0, se=0.5, ci_lower=1.0, ci_upper=3.0)])
        self.evidence['analyses'] = [dict(id='enzyme_fit', path=str(self.root / 'prepared'),
            results=self.write_pin('results.json', result))]
        self.targets[:] = [self.target('t' + str(i), chr(65 + i), 'early', 'low') for i in range(studies)]
        self.evidence['sources'][0]['inventory'] = self.inventory()
        self.evidence['dispositions'] = [self.disposition('t' + str(i), 'primary',
            binding=dict(package_id='enzyme_fit', scenario_id='main', comparison_id='c' + str(i), dimensions={'time': 'early', 'dose': 'low'})) for i in range(studies)]
        return result

    def test_non_soc_negative_md_two_study_bound_result_fulfills_requested_pool(self):
        self.package()
        r = self.evaluate()
        self.assertTrue(r['requested_inference_fulfilled'])
        self.assertEqual(r['goals'][0]['independent_study_count'], 2)
        self.assertEqual(RUN.validate(self.root / 'evaluation'), r)

    def test_one_study_and_multiple_scenarios_never_count_as_two_studies(self):
        self.package(1)
        r = self.evaluate()
        self.assertTrue(r['workflow_complete'])
        self.assertFalse(r['requested_inference_fulfilled'])
        result_path = self.root / 'results.json'
        result = json.loads(result_path.read_text())
        result['models'][0].update(status='pooled', k=2)
        result_path.write_text(json.dumps(result))
        self.evidence['analyses'][0]['results'] = self.pin(result_path)
        with self.assertRaises(ValueError):
            self.evaluate('false_pool')

    def test_result_question_scenario_comparison_study_identity_mismatch_rejects(self):
        result = self.package()
        for field, value in (('scenario_id', 'other'), ('comparison_ids', ['c0']), ('study_ids', ['A', 'wrong']), ('k', 1)):
            changed = copy.deepcopy(result)
            changed['models'][0][field] = value
            self.evidence['analyses'][0]['results'] = self.write_pin('results.json', changed)
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.evaluate()
        result['question']['unit'] = 'unknown'
        self.evidence['analyses'][0]['results'] = self.write_pin('results.json', result)
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_conditional_n_primary_is_rejected_by_existing_prepare(self):
        self.package(conditional=True)
        with self.assertRaisesRegex(ValueError, 'conditional adopted n allowed only in sensitivity'):
            self.evaluate()

    def test_binding_wrong_role_or_source_study_rejects(self):
        self.package()
        self.evidence['dispositions'][0]['status'] = 'sensitivity'
        with self.assertRaises(ValueError):
            self.evaluate()
        self.evidence['dispositions'][0]['status'] = 'primary'
        self.targets[0]['study_id'] = 'wrong'
        self.evidence['sources'][0]['inventory'] = self.inventory()
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_systematic_review_requires_queries_and_ai_identity_is_truthful(self):
        self.protocol['scope']['queries'] = []
        with self.assertRaises(ValueError):
            self.freeze()
        self.protocol['review_type'] = 'local_corpus'
        self.protocol['actor']['human_reviewed'] = 0
        with self.assertRaises(ValueError):
            self.freeze()

    def test_result_without_finite_fit_cannot_fulfill_inference(self):
        result = self.package()
        del result['models'][0]['estimate']
        self.evidence['analyses'][0]['results'] = self.write_pin('results.json', result)
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_adopted_package_must_share_inventory_source_pin(self):
        self.package()
        # Both packages are internally valid, but their source bytes differ.
        self.source.write_text('Different source, not the source used to fit these comparisons')
        self.evidence['sources'][0].update(self.pin(self.source))
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_binding_time_must_match_when_prepared_input_records_time(self):
        self.package()
        inp = self.root / 'analysis-input.json'
        data = json.loads(inp.read_text())
        for comparison in data['comparisons']:
            comparison['time'] = 'late'
        inp.write_text(json.dumps(data))
        shutil.rmtree(self.root / 'prepared')
        PREP.prepare(inp, self.root / 'prepared')
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_partial_requested_inference_cannot_be_satisfied_by_subset_pool(self):
        self.package()
        self.targets.append(self.target('missing_inference', 'C', 'early', 'high'))
        self.evidence['sources'][0]['inventory'] = self.inventory()
        self.evidence['dispositions'].append(self.disposition('missing_inference', 'unsupported'))
        r = self.evaluate()
        self.assertTrue(r['workflow_complete'])
        self.assertFalse(r['requested_inference_fulfilled'])

    def test_one_comparison_cannot_cover_two_target_dimensions(self):
        self.package()
        extra = self.target('late_alias', 'A', 'late', 'high')
        self.targets.append(extra)
        self.evidence['sources'][0]['inventory'] = self.inventory()
        self.evidence['dispositions'].append(self.disposition('late_alias', 'primary', binding={
            'package_id': 'enzyme_fit', 'scenario_id': 'main', 'comparison_id': 'c0',
            'dimensions': extra['dimensions']}))
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_missing_explicit_dimension_binding_cannot_claim_inference(self):
        self.package()
        del self.evidence['dispositions'][0]['binding']['dimensions']
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_wrong_protocol_anchor_and_unrelated_question_reject(self):
        self.package()
        self.evidence['protocol_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            self.evaluate()
        del self.evidence['protocol_sha256']
        self.protocol['question'] = 'Unrelated direction with the same outcome labels'
        shutil.rmtree(self.root / 'frozen')
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_fe_result_cannot_replace_requested_reml_pool(self):
        result = self.package()
        result['models'][0]['method'] = 'FE'
        self.evidence['analyses'][0]['results'] = self.write_pin('results.json', result)
        self.assertFalse(self.evaluate()['requested_inference_fulfilled'])

    def test_descriptive_requested_goal_accepts_bound_single_study_without_pool_claim(self):
        self.protocol['goals'][0]['inference'] = 'descriptive'
        self.package(1)
        self.evidence['dispositions'][0]['status'] = 'descriptive'
        r = self.evaluate()
        self.assertTrue(r['requested_inference_fulfilled'])
        self.assertEqual(r['disposition_counts']['descriptive'], 1)

    def test_recorded_treatment_label_overrides_fabricated_dimension_mapping(self):
        self.package()
        for target in self.targets:
            target['dimensions']['treatment_label'] = 'opposite experimental group'
        self.evidence['sources'][0]['inventory'] = self.inventory()
        for disposition in self.evidence['dispositions']:
            disposition['binding']['dimensions']['treatment_label'] = 'opposite experimental group'
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_requested_effect_measure_mismatch_and_unimplemented_measure_stay_unfulfilled(self):
        self.package()
        self.protocol['goals'][0]['effect_measure'] = 'OR'
        r = self.evaluate()
        self.assertTrue(r['workflow_complete'])
        self.assertFalse(r['requested_inference_fulfilled'])
        self.assertIn('inference:enzyme', r['next_actions'])

    def test_existing_v2_prepared_validator_imports_sibling_modules_in_isolation(self):
        example = ROOT / 'examples/meta-analysis/shared-input.json'
        prepared = self.root / 'v2-prepared'
        result = subprocess.run([sys.executable, '-B', '-S', str(ROOT / 'skills/ecology-meta-analysis/scripts/prepare.py'),
            str(example), '--out', str(prepared)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(example.read_text())
        self.protocol['question'] = data['question']['text']
        self.protocol['goals'][0].update(outcome=data['question']['outcome'], unit=data['question']['unit'], effect_measure='ROM')
        self.protocol['scope']['source_ids'] = ['shared']
        inventory = self.write_pin('v2-inventory.json', {'schema_version': 'autonomous-target-inventory/1',
            'source_id': 'shared', 'complete': False, 'targets': []})
        self.evidence['sources'] = [dict(id='shared', state='checked', reason='Declared partial inventory',
            **self.pin(example.parent / 'shared-source.txt'), inventory=inventory)]
        self.evidence['dispositions'] = []
        comparisons = {c['id']: c for c in data['comparisons']}
        models = []
        for scenario in data['scenarios']:
            selected = scenario['comparison_ids']
            studies = sorted({comparisons[c]['study_id'] for c in selected})
            models.append(dict(scenario_id=scenario['id'], comparison_ids=selected, study_ids=studies,
                k=len(studies), status='pooled', method='REML', estimate=0.1, se=0.1, ci_lower=-0.1, ci_upper=0.3))
        self.evidence['analyses'] = [dict(id='existing_v2', path=str(prepared),
            results=self.write_pin('v2-results.json', dict(schema_version=1, question=data['question'], models=models)))]
        self.freeze()
        self.evidence['protocol_sha256'] = self.pin(self.root / 'frozen/protocol.json')['sha256']
        ep = self.root / 'isolated-evidence.json'
        ep.write_text(json.dumps(self.evidence))
        result = subprocess.run([sys.executable, '-B', '-S', str(MODULE), 'evaluate', str(self.root / 'frozen'),
            str(ep), '--out', str(self.root / 'v2-evaluation')], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def alias_scenarios(self, cloned_package=False, same_dimensions=False):
        self.package()
        inp = self.root / 'analysis-input.json'
        data = json.loads(inp.read_text())
        data['scenarios'].append(dict(data['scenarios'][0], id='alternative', kind='sensitivity'))
        inp.write_text(json.dumps(data))
        shutil.rmtree(self.root / 'prepared')
        PREP.prepare(inp, self.root / 'prepared')
        result = json.loads((self.root / 'results.json').read_text())
        result['models'].append(dict(result['models'][0], scenario_id='alternative'))
        self.evidence['analyses'][0]['results'] = self.write_pin('results.json', result)
        pid = 'enzyme_fit'
        if cloned_package:
            pid = 'renamed_clone'
            shutil.copytree(self.root / 'prepared', self.root / 'cloned-prepared')
            self.evidence['analyses'].append(dict(self.evidence['analyses'][0], id=pid,
                path=str(self.root / 'cloned-prepared')))
        for i in range(2):
            target = self.target('alternative' + str(i), chr(65 + i), 'early' if same_dimensions else 'late', 'low')
            self.targets.append(target)
            self.evidence['dispositions'].append(self.disposition(target['id'], 'sensitivity', binding=dict(
                package_id=pid, scenario_id='alternative', comparison_id='c' + str(i), dimensions=target['dimensions'])))
        self.evidence['sources'][0]['inventory'] = self.inventory()
        self.protocol['goals'][0]['requested_scope'] = {'time': ['early']}
        self.protocol['goals'].append(dict(self.protocol['goals'][0], id='alternative',
            requested_scope={'time': ['early' if same_dimensions else 'late']}, scenario_kind='sensitivity'))

    def test_same_prepared_contrast_cannot_be_early_and_late_across_scenarios(self):
        self.alias_scenarios()
        with self.assertRaisesRegex(ValueError, 'conflicting source-target dimensions'):
            self.evaluate()

    def test_cloned_package_cannot_relabel_same_source_contrast_dimensions(self):
        self.alias_scenarios(cloned_package=True)
        with self.assertRaisesRegex(ValueError, 'conflicting source-target dimensions'):
            self.evaluate()

    def test_same_dimensions_allow_repeated_source_contrast_across_scenarios(self):
        self.alias_scenarios(same_dimensions=True)
        r = self.evaluate()
        self.assertTrue(r['workflow_complete'])
        self.assertTrue(r['coverage']['complete'])
        # Four declared presentation targets are not two independent new studies,
        # nor one exact scenario covering all four requested presentation IDs.
        self.assertFalse(r['requested_inference_fulfilled'])
        self.assertTrue(all(g['independent_study_count'] == 2 for g in r['goals']))
        self.assertEqual(RUN.validate(self.root / 'evaluation'), r)

    def test_cli_and_isolated_stdlib_import(self):
        self.evaluate()
        result = subprocess.run([sys.executable, '-B', '-S', str(MODULE), 'validate', str(self.root / 'evaluation')],
            capture_output=True, text=True, cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['workflow_complete'])


if __name__ == '__main__':
    unittest.main()
