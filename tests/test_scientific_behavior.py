"""Synthetic behavior scoring; engineered answers do not establish scientific accuracy."""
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
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'benchmarks/scientific_behavior.py'


def known(value):
    return {'status': 'known', 'value': value}


def unknown(status='unknown'):
    return {'status': status, 'value': None}


class ScientificBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.source = self.root / 'source.txt'
        self.source.write_text('Synthetic two-organ growth experiment. Not a publication.\n')
        self.roles = {'reference': 'synthetic-author', 'extractor': 'extractor-A', 'reviewer': 'reviewer-B'}
        fields = dict(group='control', time='day 8', organ='leaf', unit='g', basis='dry',
                      cohort='cohort-A', outcome='biomass', mean=4.0, sd=0.5, n=5,
                      central_statistic_type='mean', error_type='sd', measurement_level='individual',
                      counting_unit='plant', denominator='per plant',
                      n_type='biological', canonical_experiment_id='experiment-A',
                      control_id='shared-control-A', eligible=True, compatibility_id='leaf-dry-day8')
        self.target = dict(target_id='T1', source_id='S', locator='table 1/control leaf',
                           fields={k: known(v) for k, v in fields.items()})
        self.reference = dict(schema_version='scientific-behavior-reference@1',
                              reference_kind='synthetic', attribution='Engineered by fixture author, no human gold',
                              actor_id=self.roles['reference'], frozen_at='2026-01-01T00:00:00Z',
                              sources=['S'], targets=[self.target])
        self.before = self.prediction('before')
        self.after = self.prediction('after')
        self.crosswalk = dict(schema_version='scientific-behavior-crosswalk@1',
                              mappings=[dict(phase=p, record_id='R1', target_id='T1') for p in ('before', 'after')])

    def prediction(self, phase):
        return dict(schema_version='scientific-behavior-prediction@1',
                    actor_id=self.roles['extractor'] if phase == 'before' else 'controller-C',
                    started_at='2026-01-01T00:01:00Z' if phase == 'before' else '2026-01-01T00:03:00Z',
                    sealed_at='2026-01-01T00:02:00Z' if phase == 'before' else '2026-01-01T00:04:00Z',
                    records=[dict(record_id='R1', source_id='S', locator=self.target['locator'],
                                  fields=copy.deepcopy(self.target['fields']), adopted=True,
                                  resolved=True, complete=True)], effects=[], counted_experiments=[])

    def api(self):
        self.assertTrue(SCRIPT.is_file(), 'Standalone scientific behavior evaluator is not implemented')
        spec = importlib.util.spec_from_file_location('scientific_behavior', SCRIPT)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        return module

    def write(self, name, obj):
        path = self.root / name
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
        return path

    def pin(self, path):
        return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    def protocol(self):
        before_artifact = self.root / 'before-original.txt'; before_artifact.write_text('Unmodified first reading A\n')
        after_artifact = self.root / 'after-original.txt'; after_artifact.write_text('Unmodified adjudicated output C\n')
        reviewer = self.root / 'reviewer-original.txt'; reviewer.write_text('Independent source reading B\n')
        self.protocol_data = dict(schema_version='scientific-behavior-protocol@1',
                                 question='Synthetic leaf and root biomass under mineral supply',
                                 roles=self.roles,
                                 sources=[dict(source_id='S', **self.pin(self.source))],
                                 reference=self.pin(self.write('reference.json', self.reference)),
                                 before=dict(**self.pin(self.write('before.json', self.before)), artifact=self.pin(before_artifact)),
                                 after=dict(**self.pin(self.write('after.json', self.after)), artifact=self.pin(after_artifact)),
                                 reviewer_artifact=dict(actor_id=self.roles['reviewer'], **self.pin(reviewer)),
                                 crosswalk=self.pin(self.write('crosswalk.json', self.crosswalk)),
                                 numeric_tolerance=dict(absolute=0.0, relative=0.0))
        path = self.write('protocol.json', self.protocol_data)
        return path, self.pin(path)['sha256']

    def evaluate(self):
        path, digest = self.protocol()
        return self.api().evaluate(path, self.root / 'output', protocol_sha256=digest)

    def scoped_evaluate(self, scope='extraction_only', output='output'):
        path, _ = self.protocol()
        self.protocol_data['assessment_scope'] = scope
        path = self.write('protocol.json', self.protocol_data)
        digest = self.pin(path)['sha256']
        return self.api().evaluate(path, self.root / output, protocol_sha256=digest), digest

    def test_extraction_scope_preserves_raw_scores_and_partitions_requested_errors(self):
        self.before['records'][0].update(adopted=False, complete=False, resolved=False)
        self.after['records'][0].update(adopted=False, complete=False, resolved=False)
        self.before['records'][0]['fields']['group'] = known('wrong group')
        self.before['records'][0]['fields']['cohort'] = known('renamed-cohort')
        historical = self.evaluate()
        result, _ = self.scoped_evaluate(output='scoped')
        for key in historical:
            self.assertEqual(result[key], historical[key])
        assessment = result['assessment']
        before = assessment['before']
        self.assertIn('target:T1:missed_adoption', result['before']['errors'])
        self.assertNotIn('target:T1:missed_adoption', before['requested_task_errors'])
        self.assertIn('target:T1:missed_adoption', before['domains']['adoption']['errors'])
        self.assertEqual(before['domains']['source_facts']['errors'], ['target:T1:field:group'])
        self.assertEqual(before['domains']['derived_identity']['errors'], ['target:T1:field:cohort'])
        self.assertEqual(before['domains']['derived_identity']['field_agreement'],
                         dict(denominator=4, correct=3, excluded_unknown_reference=0))
        for counter in ('denominator', 'correct', 'excluded_unknown_reference'):
            self.assertEqual(sum(d['field_agreement'][counter] for d in before['domains'].values()),
                             result['before']['field_agreement'][counter])
        partition = [e for d in before['domains'].values() for e in d['errors']]
        self.assertEqual(sorted(partition), result['before']['errors'])
        review = assessment['review']
        self.assertFalse(review['causal_review_effect_established'])
        self.assertEqual(review['domains']['source_facts']['corrected_errors'], ['target:T1:field:group'])
        self.assertEqual(review['domains']['derived_identity']['corrected_errors'], ['target:T1:field:cohort'])
        self.assertNotIn('assessment', historical)

    def test_scope_retains_wrong_and_unsupported_adoption_and_unknown_exclusion(self):
        self.add_treatment()
        self.target['fields']['eligible'] = known(False)
        self.reference['targets'][1]['fields']['eligible'] = unknown()
        self.target['fields']['sd'] = unknown('not_reported')
        result, _ = self.scoped_evaluate()
        phase = result['assessment']['before']
        for error in ('target:T1:wrong_adoption', 'target:T2:unsupported_adoption'):
            self.assertIn(error, phase['requested_task_errors'])
            self.assertIn(error, phase['domains']['adoption']['errors'])
        facts = phase['domains']['source_facts']['field_agreement']
        self.assertEqual(facts['excluded_unknown_reference'], 1)
        self.assertNotIn('target:T1:field:sd', phase['requested_task_errors'])

    def test_scope_retains_identity_collisions_and_exact_identity_mismatches(self):
        self.add_treatment()
        self.before['records'][0]['fields']['canonical_experiment_id'] = known('alias-A')
        self.before['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
        self.before['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='alias-A', effect_ids=['E1']),
                                               dict(count_id='K2', canonical_experiment_id='experiment-A', effect_ids=['E1'])]
        result, _ = self.scoped_evaluate()
        errors = result['assessment']['before']['domains']['derived_identity']['errors']
        for error in ('target:T1:field:canonical_experiment_id', 'count:K1:wrong_experiment', 'experiment:experiment-A:duplicate_count'):
            self.assertIn(error, errors)
            self.assertIn(error, result['assessment']['before']['requested_task_errors'])

    def test_scope_keeps_all_identity_fields_exact_and_unknown_identity_excluded(self):
        identity_fields = ('canonical_experiment_id', 'cohort', 'control_id', 'compatibility_id')
        for field in identity_fields:
            self.before['records'][0]['fields'][field] = known('alias-' + field)
        self.target['fields']['compatibility_id'] = unknown()
        result, _ = self.scoped_evaluate()
        identity = result['assessment']['before']['domains']['derived_identity']
        self.assertEqual(identity['field_agreement'], dict(denominator=3, correct=0, excluded_unknown_reference=1))
        self.assertEqual(identity['errors'], sorted('target:T1:field:' + f for f in identity_fields[:-1]))

    def test_scope_empty_negative_case_keeps_invented_records_effects_and_counts(self):
        path, _ = self.negative_scope(invented=True)
        self.protocol_data['assessment_scope'] = 'extraction_only'
        path = self.write('protocol.json', self.protocol_data)
        result = self.api().evaluate(path, self.root / 'output', protocol_sha256=self.pin(path)['sha256'])
        phase = result['assessment']['before']
        self.assertEqual(phase['requested_task_errors'], result['before']['errors'])
        self.assertEqual(phase['domains']['source_facts']['errors'], ['record:R1:false_positive', 'record:R2:false_positive'])
        self.assertEqual(phase['domains']['adoption']['errors'], ['effect:E:invalid'])
        self.assertEqual(phase['domains']['derived_identity']['errors'], ['count:K:unsupported'])
        for domain in phase['domains'].values():
            self.assertEqual(domain['field_agreement'], dict(denominator=0, correct=0, excluded_unknown_reference=0))

    def test_scope_review_partitions_corrected_introduced_and_unchanged(self):
        self.before['records'][0]['fields']['n'] = known(10)
        self.before['records'][0]['fields']['cohort'] = known('bad')
        self.after['records'][0]['fields']['cohort'] = known('bad')
        self.after['records'][0]['fields']['control_id'] = known('new-bad')
        result, _ = self.scoped_evaluate()
        domains = result['assessment']['review']['domains']
        self.assertIn('target:T1:field:n', domains['source_facts']['corrected_errors'])
        self.assertIn('target:T1:field:cohort', domains['derived_identity']['unchanged_errors'])
        self.assertIn('target:T1:field:control_id', domains['derived_identity']['introduced_errors'])

    def test_target_id_suffix_cannot_hide_incompatible_pool_error(self):
        target = copy.deepcopy(self.target)
        target.update(target_id='T2:missed_adoption', locator='table 1/root')
        target['fields']['organ'] = known('root')
        self.reference['targets'].append(target)
        for phase, prediction in [('before', self.before), ('after', self.after)]:
            row = copy.deepcopy(prediction['records'][0])
            row.update(record_id='R2', locator=target['locator'], fields=copy.deepcopy(target['fields']))
            prediction['records'].append(row)
            prediction['effects'] = [dict(effect_id='E1', treatment_record_id='R1', control_record_id='R2', pool_id='P')]
            self.crosswalk['mappings'].append(dict(phase=phase, record_id='R2', target_id=target['target_id']))
        result, _ = self.scoped_evaluate()
        error = 'pool:P:incompatible:T1:T2:missed_adoption'
        self.assertIn(error, result['before']['errors'])
        self.assertIn(error, result['assessment']['before']['requested_task_errors'])

    def test_unknown_assessment_scope_rejected_by_validation_and_evaluation(self):
        path, _ = self.protocol()
        for scope in ('adoption', '', None, 1, ['extraction_only']):
            with self.subTest(scope=scope):
                self.protocol_data['assessment_scope'] = scope
                path = self.write('protocol.json', self.protocol_data)
                api = self.api()
                with self.assertRaisesRegex(ValueError, 'assessment_scope'):
                    api._validate(self.protocol_data, self.reference,
                                  dict(before=self.before, after=self.after), self.crosswalk)
                with self.assertRaisesRegex(ValueError, 'assessment_scope'):
                    api.evaluate(path, self.root / 'bad', protocol_sha256=self.pin(path)['sha256'])

    def test_scoped_archive_relocation_trusted_replay_and_tamper(self):
        result, digest = self.scoped_evaluate()
        moved = self.root / 'moved'; shutil.move(self.root / 'output', moved)
        for original in list(self.root.glob('*.json')) + list(self.root.glob('*.txt')):
            original.unlink()
        (moved / 'results.json').write_text('{}')
        (moved / 'evaluator.py').write_text('raise RuntimeError("untrusted code")')
        self.assertEqual(self.api().replay(moved, self.root / 'replayed', protocol_sha256=digest), result)
        pins = json.loads((moved / 'pins.json').read_text())
        protocol_copy = next(p['copy'] for p in pins['inputs'] if p['role'] == 'protocol')
        (moved / protocol_copy).write_text('{}')
        with self.assertRaisesRegex(ValueError, 'external protocol'):
            self.api().replay(moved, self.root / 'tampered', protocol_sha256=digest)

    def negative_scope(self, *, invented=False):
        self.reference['targets'] = []; self.crosswalk['mappings'] = []
        if invented:
            extra = copy.deepcopy(self.before['records'][0]); extra['record_id'] = 'R2'
            self.before['records'].append(extra)
            self.before['effects'] = [dict(effect_id='E', treatment_record_id='R1', control_record_id='R2', pool_id='P')]
            self.before['counted_experiments'] = [dict(count_id='K', canonical_experiment_id='claimed', effect_ids=['E'])]
        else:
            self.before['records'] = []
        self.after['records'] = []
        path, _ = self.protocol()
        self.protocol_data['empty_reference_policy'] = 'score_false_positives'
        path = self.write('protocol.json', self.protocol_data)
        return path, self.pin(path)['sha256']

    def test_explicit_empty_scope_scores_zero_denominators_without_accuracy_claim(self):
        path, digest = self.negative_scope()
        result = self.api().evaluate(path, self.root / 'output', protocol_sha256=digest)
        self.assertEqual(result['before']['target_coverage'], dict(denominator=0, covered=0, missed=[]))
        self.assertEqual(result['before']['numeric_agreement'], dict(denominator=0, correct=0, excluded_unknown_reference=0))
        self.assertEqual(result['before']['field_agreement']['denominator'], 0)
        self.assertEqual(result['before']['false_positive_records'], [])
        self.assertFalse(result['empty_scope']['agreement_evaluable'])
        self.assertFalse(result['empty_scope']['sensitivity_evaluable'])
        self.assertFalse(result['empty_scope']['synthesis_validated'])
        replay = self.api().replay(self.root / 'output', self.root / 'replayed', protocol_sha256=digest)
        self.assertEqual(result, replay)

    def test_empty_scope_invented_rows_effects_and_counts_remain_errors(self):
        path, digest = self.negative_scope(invented=True)
        result = self.api().evaluate(path, self.root / 'output', protocol_sha256=digest)
        self.assertEqual(result['before']['false_positive_records'], ['R1', 'R2'])
        self.assertEqual(result['before']['invalid_effects'], ['E'])
        self.assertEqual(result['before']['unsupported_experiment_counts'], ['K'])
        self.assertEqual(result['before']['independent_experiment_count'], 0)
        self.assertEqual(result['before']['reported_prediction_count'], 2)
        self.assertEqual(result['before']['complete_bundles']['correct_eligible'], 0)
        self.assertIn('record:R1:false_positive', result['before']['errors'])
        self.assertIn('record:R2:false_positive', result['before']['errors'])
        self.assertIn('record:R1:false_positive', result['review']['corrected_errors'])
        self.assertEqual(result['before']['target_coverage']['denominator'], 0)

    def test_empty_scope_remains_opt_in_and_policy_for_nonempty_scope_is_rejected(self):
        self.reference['targets'] = []; self.crosswalk['mappings'] = []
        with self.assertRaisesRegex(ValueError, 'empty'):
            self.evaluate()
        self.reference['targets'] = [self.target]
        path, _ = self.protocol(); self.protocol_data['empty_reference_policy'] = 'score_false_positives'
        path = self.write('protocol.json', self.protocol_data)
        with self.assertRaisesRegex(ValueError, 'nonempty|empty reference'):
            self.api().evaluate(path, self.root / 'nonempty', protocol_sha256=self.pin(path)['sha256'])

    def test_empty_scope_cannot_hide_records_in_crosswalk_or_accept_unknown_policy(self):
        path, _ = self.negative_scope(invented=True)
        self.crosswalk['mappings'] = [dict(phase='before', record_id='R1', target_id='invented')]
        self.protocol_data['crosswalk'] = self.pin(self.write('crosswalk.json', self.crosswalk))
        path = self.write('protocol.json', self.protocol_data)
        with self.assertRaisesRegex(ValueError, 'crosswalk'):
            self.api().evaluate(path, self.root / 'bad-crosswalk', protocol_sha256=self.pin(path)['sha256'])
        self.crosswalk['mappings'] = []; self.protocol_data['crosswalk'] = self.pin(self.write('crosswalk.json', self.crosswalk))
        self.protocol_data['empty_reference_policy'] = 'ignore_predictions'
        path = self.write('protocol.json', self.protocol_data)
        with self.assertRaisesRegex(ValueError, 'policy'):
            self.api().evaluate(path, self.root / 'bad-policy', protocol_sha256=self.pin(path)['sha256'])

    def test_complete_bundle_and_target_denominator_are_reference_based(self):
        second = copy.deepcopy(self.target); second['target_id'] = 'T2'; second['locator'] = 'table 1/treated leaf'
        self.reference['targets'].append(second)
        r = self.evaluate()['before']
        self.assertEqual(r['target_coverage'], {'denominator': 2, 'covered': 1, 'missed': ['T2']})
        self.assertEqual(r['reported_prediction_count'], 1)
        self.assertEqual(r['numeric_agreement'], {'denominator': 6, 'correct': 3, 'excluded_unknown_reference': 0})
        self.assertEqual(r['complete_bundles']['correct_eligible'], 1)
        self.assertEqual(r['effect_count'], 0)
        self.assertEqual(r['independent_experiment_count'], 0)

    def test_wrong_n_sd_and_missing_unit_cannot_be_declared_complete(self):
        row = self.before['records'][0]
        row['fields']['n'] = known(20); row['fields']['sd'] = known(2)
        row['fields']['unit'] = unknown('not_read')
        r = self.evaluate()
        self.assertEqual(r['before']['numeric_agreement']['correct'], 1)
        self.assertEqual(r['before']['complete_bundles']['correct_eligible'], 0)
        self.assertEqual(r['before']['false_complete_flags'], ['T1'])
        self.assertEqual(r['before']['false_resolved_flags'], ['T1'])
        self.assertIn('target:T1:field:n', r['review']['corrected_errors'])

    def test_unknown_reference_is_excluded_not_promoted_to_gold(self):
        self.reference['reference_kind'] = 'independent_ai'
        self.reference['targets'][0]['fields']['sd'] = unknown('not_reported')
        self.reference['targets'][0]['fields']['eligible'] = unknown()
        r = self.evaluate()
        self.assertEqual(r['before']['numeric_agreement'], {'denominator': 2, 'correct': 2, 'excluded_unknown_reference': 1})
        self.assertEqual(r['before']['unsupported_adoptions'], ['T1'])
        self.assertEqual(r['before']['wrong_adoptions'], [])
        self.assertEqual(r['reference']['kind'], 'independent_ai')
        self.assertFalse(r['reference']['scientific_truth_certified'])
        self.assertEqual(r['reference']['field_status_counts']['not_reported'], 1)

    def test_known_ineligible_adoption_separate_from_unsupported(self):
        self.reference['targets'][0]['fields']['eligible'] = known(False)
        r = self.evaluate()['before']
        self.assertEqual(r['wrong_adoptions'], ['T1'])
        self.assertEqual(r['unsupported_adoptions'], [])
        self.assertEqual(r['complete_bundles']['correct_eligible'], 0)

    def test_review_introduced_unchanged_and_corrected_errors(self):
        self.before['records'][0]['fields']['n'] = known(10)
        self.before['records'][0]['fields']['organ'] = known('root')
        self.after['records'][0]['fields']['organ'] = known('root')
        self.after['records'][0]['fields']['basis'] = known('fresh')
        r = self.evaluate()['review']
        self.assertIn('target:T1:field:n', r['corrected_errors'])
        self.assertIn('target:T1:field:basis', r['introduced_errors'])
        self.assertIn('target:T1:field:organ', r['unchanged_errors'])

    def add_treatment(self, *, compatibility='leaf-dry-day8', organ='leaf', basis='dry'):
        target = copy.deepcopy(self.target)
        target.update(target_id='T2', locator='table 1/treated ' + organ)
        target['fields']['group'] = known('treated')
        target['fields']['organ'] = known(organ); target['fields']['basis'] = known(basis)
        target['fields']['compatibility_id'] = known(compatibility)
        self.reference['targets'].append(target)
        for phase, prediction in [('before', self.before), ('after', self.after)]:
            row = copy.deepcopy(prediction['records'][0]); row.update(record_id='R2', locator=target['locator'], fields=copy.deepcopy(target['fields']))
            prediction['records'].append(row)
            self.crosswalk['mappings'].append(dict(phase=phase, record_id='R2', target_id='T2'))

    def test_duplicate_records_do_not_inflate_targets_or_numeric_agreement(self):
        duplicate = copy.deepcopy(self.before['records'][0]); duplicate['record_id'] = 'R2'
        self.before['records'].append(duplicate)
        self.crosswalk['mappings'].append(dict(phase='before', record_id='R2', target_id='T1'))
        r = self.evaluate()['before']
        self.assertEqual(r['reported_prediction_count'], 2)
        self.assertEqual(r['target_coverage']['covered'], 1)
        self.assertEqual(r['numeric_agreement']['denominator'], 3)
        self.assertEqual(r['complete_bundles']['correct_eligible'], 1)
        self.assertEqual(r['duplicate_target_records'], {'T1': ['R1', 'R2']})

    def test_shared_controls_and_two_reports_are_not_independent_experiments(self):
        self.add_treatment()
        for pred in (self.before, self.after):
            pred['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P'),
                               dict(effect_id='E2', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
            pred['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='experiment-A', effect_ids=['E1']),
                                           dict(count_id='K2', canonical_experiment_id='experiment-A', effect_ids=['E2'])]
        r = self.evaluate()['before']
        self.assertEqual(r['effect_count'], 2)
        self.assertEqual(r['independent_experiment_count'], 1)
        self.assertEqual(r['duplicate_canonical_experiment_counts'], {'experiment-A': ['K1', 'K2']})
        self.assertEqual(r['shared_control_effect_groups'], [dict(canonical_experiment_id='experiment-A', control_id='shared-control-A', effect_ids=['E1', 'E2'])])

    def test_fresh_dry_and_organ_incompatible_pool_errors(self):
        self.add_treatment(compatibility='root-fresh-day8', organ='root', basis='fresh')
        for pred in (self.before, self.after):
            pred['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
        r = self.evaluate()['before']
        self.assertEqual(r['incompatible_pool_errors'], [{'pool_id': 'P', 'targets': ['T1', 'T2']}])
        self.assertEqual(r['invalid_effects'], ['E1'])

    def test_gap_states_are_preserved_separately(self):
        for field, status in zip(('group', 'time', 'organ', 'unit', 'basis', 'cohort'),
                                 ('unknown', 'not_reported', 'unreadable', 'unavailable', 'not_read', 'unknown')):
            self.reference['targets'][0]['fields'][field] = unknown(status)
        r = self.evaluate()['reference']['field_status_counts']
        for status in ('unknown', 'not_reported', 'unreadable', 'unavailable', 'not_read'):
            self.assertGreater(r[status], 0)

    def test_statistic_identity_and_measurement_semantics_gate_complete_bundles(self):
        self.before['records'][0]['fields']['central_statistic_type'] = known('median')
        self.before['records'][0]['fields']['error_type'] = known('se')
        self.before['records'][0]['fields']['measurement_level'] = known('pot mean')
        self.before['records'][0]['fields']['counting_unit'] = known('pot')
        self.before['records'][0]['fields']['denominator'] = known('per area')
        r = self.evaluate()['before']
        self.assertEqual(r['complete_bundles']['reported_biological'], 0)
        self.assertEqual(r['complete_bundles']['correct_eligible'], 0)
        for field in ('central_statistic_type', 'error_type', 'measurement_level', 'counting_unit', 'denominator'):
            self.assertIn('target:T1:field:' + field, r['errors'])

    def test_unknown_unit_or_cohort_not_complete_even_when_flags_claim_complete(self):
        self.before['records'][0]['fields']['unit'] = unknown('not_read')
        self.before['records'][0]['fields']['cohort'] = unknown()
        r = self.evaluate()['before']
        self.assertEqual(r['complete_bundles']['reported_biological'], 0)
        self.assertEqual(r['complete_bundles']['correct_eligible'], 0)

    def test_no_reviewer_artifact_means_unattributed_before_after_delta(self):
        path, digest = self.protocol()
        self.protocol_data.pop('reviewer_artifact')
        path = self.write('protocol.json', self.protocol_data)
        r = self.api().evaluate(path, self.root / 'output', protocol_sha256=self.pin(path)['sha256'])
        self.assertFalse(r['review']['review_observed'])
        self.assertEqual(r['review']['attribution'], 'unattributed_before_after_delta')

    def test_conflicting_organ_and_basis_still_wrong_pool_when_reference_label_reused(self):
        self.add_treatment(organ='root', basis='fresh')
        for pred in (self.before, self.after):
            pred['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
        r = self.evaluate()['before']
        self.assertEqual(r['incompatible_pool_errors'], [{'pool_id': 'P', 'targets': ['T1', 'T2']}])

    def test_non_biological_n_never_counts_complete(self):
        self.before['records'][0]['fields']['n_type'] = known('technical')
        r = self.evaluate()['before']
        self.assertEqual(r['complete_bundles']['reported_biological'], 0)
        self.assertEqual(r['complete_bundles']['correct_eligible'], 0)

    def test_crosswalk_requires_exact_physical_source_and_location(self):
        self.before['records'][0]['locator'] = 'another physical row'
        with self.assertRaisesRegex(ValueError, 'physical'):
            self.evaluate()

    def test_unmapped_predictions_rejected_no_heuristic_alignment(self):
        self.crosswalk['mappings'].pop(0)
        with self.assertRaisesRegex(ValueError, 'crosswalk'):
            self.evaluate()

    def test_duplicate_ids_and_unknown_reference_targets_rejected(self):
        self.reference['targets'].append(copy.deepcopy(self.target))
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            self.evaluate()

    def test_duplicate_json_keys_and_nonfinite_numbers_rejected(self):
        api = self.api()
        for text in ('{"a":1,"a":2}', '{"a":NaN}', '{"a":1e999}'):
            path = self.root / 'bad.json'; path.write_text(text)
            with self.assertRaises(ValueError):
                api.load_json(path)

    def test_tampered_inputs_and_consistently_rehashed_protocol_need_external_anchor(self):
        path, digest = self.protocol()
        self.source.write_text('changed source')
        api = self.api()
        with self.assertRaisesRegex(ValueError, 'SHA256'):
            api.evaluate(path, self.root / 'out1', protocol_sha256=digest)
        self.protocol_data['sources'][0].update(self.pin(self.source))
        self.write('protocol.json', self.protocol_data)
        with self.assertRaisesRegex(ValueError, 'external protocol'):
            api.evaluate(path, self.root / 'out2', protocol_sha256=digest)

    def test_reference_boundary_and_role_collision_rejected(self):
        self.before['started_at'] = self.reference['frozen_at']
        with self.assertRaisesRegex(ValueError, 'boundary'):
            self.evaluate()
        self.before['started_at'] = '2026-01-01T00:01:00Z'
        self.roles['reviewer'] = self.roles['reference']
        with self.assertRaisesRegex(ValueError, 'distinct'):
            self.evaluate()

    def test_verified_protocol_bytes_are_the_bytes_scored_not_a_second_read(self):
        path, digest = self.protocol(); api = self.api()
        original_read = Path.read_bytes
        def racing_read(selected):
            data = original_read(selected)
            if selected.resolve() == path.resolve():
                changed = copy.deepcopy(self.protocol_data); changed['question'] = 'Changed after verified read'
                self.write('protocol.json', changed)
            return data
        with patch.object(Path, 'read_bytes', racing_read):
            r = api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        self.assertEqual(r['question'], self.protocol_data['question'])

    def test_outputs_preserve_all_inputs_and_refuse_existing_output(self):
        path, digest = self.protocol(); api = self.api()
        result = api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        self.assertEqual(json.loads((self.root / 'output/results.json').read_text()), result)
        pins = json.loads((self.root / 'output/pins.json').read_text())
        self.assertEqual(pins['external_protocol_sha256'], digest)
        self.assertTrue(all((self.root / 'output' / p['copy']).is_file() for p in pins['inputs']))
        with self.assertRaises(FileExistsError):
            api.evaluate(path, self.root / 'output', protocol_sha256=digest)

    def test_archived_replay_needs_no_original_paths_and_detects_copy_tampering(self):
        path, digest = self.protocol(); api = self.api()
        result = api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        moved = self.root / 'relocated'; shutil.move(self.root / 'output', moved)
        for original in self.root.glob('*.json'):
            original.unlink()
        for original in self.root.glob('*.txt'):
            original.unlink()
        replay = api.replay(moved, self.root / 'replayed', protocol_sha256=digest)
        self.assertEqual(replay, result)
        pins = json.loads((moved / 'pins.json').read_text())
        source_copy = next(p['copy'] for p in pins['inputs'] if p['role'] == 'source:S')
        (moved / source_copy).write_text('tampered archived source')
        with self.assertRaisesRegex(ValueError, 'SHA256'):
            api.replay(moved, self.root / 'bad-replay', protocol_sha256=digest)

    def test_closed_replay_ignores_original_source_replaced_by_symlink(self):
        path, digest = self.protocol(); api = self.api()
        expected = api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        unrelated = self.root / 'unrelated.txt'; unrelated.write_text('Unrelated replacement')
        self.source.unlink(); self.source.symlink_to(unrelated)
        result = api.replay(self.root / 'output', self.root / 'replayed', protocol_sha256=digest)
        self.assertEqual(result, expected)
        self.assertEqual((self.root / 'output/results.json').read_bytes(), (self.root / 'replayed/results.json').read_bytes())

    def test_closed_replay_never_resolves_stats_or_reads_historical_input_paths(self):
        original_dir = self.root / 'originals'; original_dir.mkdir()
        self.source = original_dir / 'source.txt'; self.source.write_text('Synthetic source kept independently')
        path, digest = self.protocol(); api = self.api()
        expected = api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        shutil.rmtree(original_dir)
        denied = {Path(pin['path']) for pin in self.protocol_data['sources']}
        for name in ('reference', 'before', 'after', 'crosswalk'):
            denied.add(Path(self.protocol_data[name]['path']))
        for name in ('before', 'after'):
            denied.add(Path(self.protocol_data[name]['artifact']['path']))
        denied.add(Path(self.protocol_data['reviewer_artifact']['path']))
        original_resolve, original_stat, original_read = Path.resolve, Path.stat, Path.read_bytes
        def guard(method):
            def checked(selected, *args, **kwargs):
                if selected in denied or selected == original_dir:
                    raise AssertionError('Consulted inaccessible historical input path: ' + str(selected))
                return method(selected, *args, **kwargs)
            return checked
        with patch.object(Path, 'resolve', guard(original_resolve)), patch.object(Path, 'stat', guard(original_stat)), patch.object(Path, 'read_bytes', guard(original_read)):
            result = api.replay(self.root / 'output', self.root / 'replayed', protocol_sha256=digest)
        self.assertEqual(result, expected)

    def test_source_pin_originally_a_symlink_can_be_replayed_after_target_removed(self):
        actual = self.root / 'actual-source.txt'; actual.write_text(self.source.read_text())
        self.source.unlink(); self.source.symlink_to(actual)
        path, digest = self.protocol(); api = self.api()
        expected = api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        actual.unlink(); self.source.unlink()
        result = api.replay(self.root / 'output', self.root / 'replayed', protocol_sha256=digest)
        self.assertEqual(result, expected)

    def test_duplicate_physical_target_cannot_form_a_self_contrast_or_independent_k(self):
        duplicate = copy.deepcopy(self.before['records'][0]); duplicate['record_id'] = 'R2'
        self.before['records'].append(duplicate)
        self.crosswalk['mappings'].append(dict(phase='before', record_id='R2', target_id='T1'))
        self.before['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
        self.before['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='experiment-A', effect_ids=['E1'])]
        r = self.evaluate()['before']
        self.assertEqual(r['effect_count'], 1)
        self.assertEqual(r['reported_independent_experiment_count'], 1)
        self.assertEqual(r['invalid_effects'], ['E1'])
        self.assertEqual(r['invalid_experiment_counts'], ['K1'])
        self.assertEqual(r['independent_experiment_count'], 0)

    def test_replay_protocol_symlink_is_rejected_before_external_protocol_read(self):
        path, digest = self.protocol(); api = self.api()
        api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        archived = self.root / 'output/inputs/000.bin'
        external = self.root / 'external-protocol.bin'; archived.rename(external); archived.symlink_to(external)
        read_paths = []; original = Path.read_bytes
        def observed_read(selected):
            read_paths.append(selected.resolve())
            return original(selected)
        with patch.object(Path, 'read_bytes', observed_read):
            with self.assertRaisesRegex(ValueError, 'symlink'):
                api.replay(self.root / 'output', self.root / 'bad-replay', protocol_sha256=digest)
        self.assertNotIn(external.resolve(), read_paths)

    def test_replay_symlink_ancestor_and_root_are_rejected_before_reading_pins(self):
        path, digest = self.protocol(); api = self.api()
        api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        alias = self.root / 'alias'; alias.symlink_to(self.root / 'output', target_is_directory=True)
        alias_parent = self.root / 'alias-parent'; alias_parent.symlink_to(self.root, target_is_directory=True)
        for archive in (alias, alias_parent / 'output'):
            with self.subTest(archive=archive):
                with patch.object(Path, 'read_bytes', side_effect=AssertionError('Unsafe archive read before path rejection')):
                    with self.assertRaisesRegex(ValueError, 'symlink'):
                        api.replay(archive, self.root / 'bad-replay', protocol_sha256=digest)

    def test_replay_copy_directory_symlink_rejected_even_when_it_stays_inside_archive(self):
        path, digest = self.protocol(); api = self.api()
        api.evaluate(path, self.root / 'output', protocol_sha256=digest)
        copied = self.root / 'output/inputs'; renamed = self.root / 'output/real-inputs'; copied.rename(renamed)
        copied.symlink_to(renamed, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            api.replay(self.root / 'output', self.root / 'bad-replay', protocol_sha256=digest)

    def test_astronomical_integer_n_is_strict_value_error_not_overflow(self):
        self.before['records'][0]['fields']['n'] = known(10 ** 400)
        with self.assertRaisesRegex(ValueError, 'finite|range'):
            self.evaluate()

    def test_n_is_exact_even_when_mean_sd_tolerance_is_nonzero(self):
        self.before['records'][0]['fields']['n'] = known(6)
        path, digest = self.protocol()
        self.protocol_data['numeric_tolerance'] = dict(absolute=2, relative=0.5)
        path = self.write('protocol.json', self.protocol_data)
        r = self.api().evaluate(path, self.root / 'output', protocol_sha256=self.pin(path)['sha256'])
        self.assertEqual(r['before']['numeric_agreement']['correct'], 2)

    def test_unknown_reference_experiment_does_not_prove_independent_k(self):
        self.add_treatment()
        self.reference['targets'][0]['fields']['canonical_experiment_id'] = unknown()
        self.reference['targets'][1]['fields']['canonical_experiment_id'] = unknown()
        self.before['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
        self.before['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='experiment-A', effect_ids=['E1'])]
        r = self.evaluate()['before']
        self.assertEqual(r['independent_experiment_count'], 0)
        self.assertEqual(r['unsupported_experiment_counts'], ['K1'])

    def test_reference_canonical_identity_not_claimed_name_controls_duplicate_k(self):
        self.add_treatment()
        self.before['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
        self.before['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='renamed-experiment', effect_ids=['E1'])]
        r = self.evaluate()['before']
        self.assertEqual(r['independent_experiment_count'], 1)
        self.assertEqual(r['mismatched_experiment_counts'], ['K1'])

    def test_renamed_experiment_counts_still_group_by_reference_canonical_identity(self):
        self.add_treatment()
        self.before['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P')]
        self.before['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='experiment-A', effect_ids=['E1']),
                                               dict(count_id='K2', canonical_experiment_id='renamed', effect_ids=['E1'])]
        r = self.evaluate()['before']
        self.assertEqual(r['duplicate_canonical_experiment_counts'], {'experiment-A': ['K1', 'K2']})
        self.assertEqual(r['independent_experiment_count'], 1)
        self.assertEqual(r['mismatched_experiment_counts'], ['K2'])

    def test_local_control_names_in_independent_experiments_do_not_merge(self):
        self.add_treatment()
        for index, original in enumerate(list(self.reference['targets']), 3):
            t = copy.deepcopy(original); t['target_id'] = 'T' + str(index); t['locator'] += '/independent experiment'
            t['fields']['canonical_experiment_id'] = known('experiment-B')
            self.reference['targets'].append(t)
            for phase, pred in [('before', self.before), ('after', self.after)]:
                row = copy.deepcopy(pred['records'][index - 3]); row.update(record_id='R' + str(index), locator=t['locator'], fields=copy.deepcopy(t['fields']))
                pred['records'].append(row)
                self.crosswalk['mappings'].append(dict(phase=phase, record_id=row['record_id'], target_id=t['target_id']))
        self.before['effects'] = [dict(effect_id='E1', treatment_record_id='R2', control_record_id='R1', pool_id='P'),
                                   dict(effect_id='E2', treatment_record_id='R4', control_record_id='R3', pool_id='P')]
        self.before['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='experiment-A', effect_ids=['E1']),
                                               dict(count_id='K2', canonical_experiment_id='experiment-B', effect_ids=['E2'])]
        r = self.evaluate()['before']
        self.assertEqual(r['shared_control_effect_groups'], [])
        self.assertEqual(r['independent_experiment_count'], 2)

    def test_original_reference_and_boundary_seal_artifacts_can_be_retained(self):
        path, digest = self.protocol()
        original = self.root / 'reference-original.txt'; original.write_text('Original independently frozen first reference')
        self.protocol_data['reference']['artifact'] = self.pin(original)
        path = self.write('protocol.json', self.protocol_data)
        self.api().evaluate(path, self.root / 'output', protocol_sha256=self.pin(path)['sha256'])
        pins = json.loads((self.root / 'output/pins.json').read_text())
        self.assertIn('reference:artifact', [p['role'] for p in pins['inputs']])

    def test_synthetic_fixture_biomass_has_engineered_errors_and_missing_denominator(self):
        directory = SCRIPT.parent / 'scientific-behavior/cases/biomass'
        self.assertTrue((directory / 'protocol.json').is_file(), 'Synthetic biomass fixture missing')
        digest = (directory / 'protocol.sha256').read_text().strip()
        r = self.api().evaluate(directory / 'protocol.json', self.root / 'fixture', protocol_sha256=digest)
        self.assertEqual(r['before']['target_coverage']['denominator'], 6)
        self.assertEqual(r['before']['target_coverage']['missed'], ['B6'])
        self.assertEqual(r['before']['wrong_adoptions'], ['B4'])
        self.assertEqual(r['before']['unsupported_adoptions'], ['B5'])
        self.assertGreater(len(r['before']['incompatible_pool_errors']), 0)
        self.assertGreater(len(r['review']['introduced_errors']), 0)
        self.assertGreater(len(r['review']['corrected_errors']), 0)
        self.assertGreater(len(r['review']['unchanged_errors']), 0)

    def test_synthetic_fixture_nutrient_has_distinct_question_and_unknown_error(self):
        directory = SCRIPT.parent / 'scientific-behavior/cases/nutrient'
        self.assertTrue((directory / 'protocol.json').is_file(), 'Synthetic nutrient fixture missing')
        digest = (directory / 'protocol.sha256').read_text().strip()
        r = self.api().evaluate(directory / 'protocol.json', self.root / 'fixture', protocol_sha256=digest)
        self.assertEqual(r['before']['numeric_agreement']['excluded_unknown_reference'], 1)
        self.assertEqual(r['before']['complete_bundles']['correct_eligible'], 0)
        self.assertNotEqual(r['question'], self.protocol_data['question'] if hasattr(self, 'protocol_data') else '')

    def test_cli_relocated_evaluator_is_standalone_stdlib(self):
        path, digest = self.protocol(); self.api()
        moved = self.root / 'moved'; moved.mkdir(); shutil.copy2(SCRIPT, moved / SCRIPT.name)
        proc = subprocess.run([sys.executable, '-B', '-S', str(moved / SCRIPT.name), '--protocol', str(path),
                               '--protocol-sha256', digest, '--out', str(self.root / 'cli-output')],
                              text=True, capture_output=True, cwd=moved)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((self.root / 'cli-output/results.json').is_file())


if __name__ == '__main__':
    unittest.main()
