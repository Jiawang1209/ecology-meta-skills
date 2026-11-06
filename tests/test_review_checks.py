"""Scoped questions are not statistical inference or human acceptance."""
import copy
import hashlib
import importlib
import json
from pathlib import Path
import tempfile
import unittest

from test_extraction import reported, missing
from test_v11 import v11_dataset


class ReviewChecksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'extraction.json'
        self.data = v11_dataset()

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.review_checks'),
                             'Scoped identity and source checks are not implemented')
        return importlib.import_module('research_pipeline.review_checks')

    def write(self):
        self.path.write_text(json.dumps(self.data))

    def run_check(self, claims=None):
        self.write()
        return self.api().check_extraction(self.path, claims)

    def test_unknown_central_and_error_remain_unknown_with_own_evidence(self):
        f = self.data['observations'][0]['fields']
        f.update(mean=missing('unclear'), central_statistic=reported(210),
                 central_statistic_type=reported('unknown'),
                 error_value=reported(12), error_type=reported('unknown'))
        before = copy.deepcopy(self.data)
        r = self.run_check()
        codes = {x['code'] for x in r['findings']}
        self.assertTrue({'central_identity', 'error_identity', 'analysis_n'} <= codes)
        central = next(x for x in r['findings'] if x['code'] == 'central_identity')
        self.assertEqual(central['observation_ids'], ['O1'])
        self.assertTrue(central['evidence'])
        self.assertEqual(self.data, before)
        self.assertEqual(json.loads(self.path.read_text()), before)
        self.assertFalse(r['analysis_ready'])

    def test_unrelated_definition_is_only_a_hint_and_never_fills_error(self):
        f = self.data['observations'][0]['fields']
        f.update(error_value=reported(12), error_type=missing('unclear'))
        f['outcome']['evidence'][0]['quote'] = 'Unrelated diversity Table 3: mean +/- SD'
        r = self.run_check()
        self.assertIn('error_identity', {x['code'] for x in r['findings']})
        hint = next(x for x in r['definition_hints'] if 'SD' in x['tokens'])
        self.assertEqual(hint['field'], 'outcome')
        self.assertEqual(hint['scope_status'], 'not_established')
        self.assertEqual(json.loads(self.path.read_text())['observations'][0]['fields']['error_type']['value'], None)

    def test_empty_target_does_not_inherit_n_from_design(self):
        f = self.data['observations'][0]['fields']
        f.update(mean=missing(), se=missing())
        r = self.run_check()
        self.assertIn('target_unavailable', {x['code'] for x in r['findings']})
        self.assertNotIn('analysis_n', {x['code'] for x in r['findings']})

    def test_explicit_conflict_keeps_all_sources_and_no_selected_value(self):
        f = self.data['observations'][0]['fields']
        f['mean'] = dict(value=None, status='conflicting', reason='Two source values disagree',
                         evidence=[reported(1)['evidence'][0], reported(2)['evidence'][0]])
        r = self.run_check()
        issue = next(x for x in r['findings'] if x['code'] == 'source_conflict')
        self.assertEqual(len(issue['evidence']), 2)
        self.assertIsNone(issue['original']['value'])

    def claims(self):
        self.write()
        api = self.api()
        context = api.context_fingerprint(self.data['observations'][0])
        claims = dict(claims_version='review-claims/1', extraction_sha256=hashlib.sha256(self.path.read_bytes()).hexdigest(),
                      claims=[dict(claim_id='c1', observation_id='O1', field='mean', value=210,
                                   context_sha256=context, evidence=reported(210)['evidence']),
                              dict(claim_id='c2', observation_id='O1', field='mean', value=211,
                                   context_sha256=context, evidence=reported(211)['evidence'])])
        p = self.root / 'claims.json'
        p.write_text(json.dumps(claims))
        return p, claims

    def test_declared_same_scope_alternatives_report_difference_not_acceptance(self):
        p, claims = self.claims()
        r = self.api().check_extraction(self.path, p)
        pair = next(x for x in r['findings'] if x['code'] == 'declared_claim_difference')
        self.assertEqual(pair['alternatives'][1]['value'], 211)
        self.assertEqual(pair['semantic_scope'], 'declared_not_certified')
        self.assertFalse(r['human_reviewed'])

    def test_claim_stale_context_source_boolean_duplicate_or_extra_rejects(self):
        p, baseline = self.claims()
        changes = [('context_sha256', '0'*64), ('observation_id', 'absent'),
                   ('value', True), ('claim_id', 'c1')]
        for key, value in changes:
            bad = copy.deepcopy(baseline)
            bad['claims'][1][key] = value
            p.write_text(json.dumps(bad))
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.api().check_extraction(self.path, p)
        bad = copy.deepcopy(baseline)
        bad['claims'][0]['evidence'][0]['source_id'] = 'other'
        p.write_text(json.dumps(bad))
        self.assertRaises(ValueError, self.api().check_extraction, self.path, p)
        baseline['extraction_sha256'] = '0'*64
        p.write_text(json.dumps(baseline))
        self.assertRaises(ValueError, self.api().check_extraction, self.path, p)

    def test_unit_and_group_contexts_are_not_normalized_or_cross_compared(self):
        self.write()
        p, claims = self.claims()
        self.data['observations'][0]['fields']['unit'] = reported('nmol g-1 SOC h-1')
        self.write()
        claims['extraction_sha256'] = hashlib.sha256(self.path.read_bytes()).hexdigest()
        p.write_text(json.dumps(claims))
        self.assertRaises(ValueError, self.api().check_extraction, self.path, p)

    def test_missing_claim_quote_is_disclosed_not_hidden_as_match(self):
        p, claims = self.claims()
        claims['claims'][1]['evidence'][0]['quote'] = 'A nonexistent but explicitly declared quotation'
        p.write_text(json.dumps(claims))
        r = self.api().check_extraction(self.path, p)
        statuses = [x['status'] for x in r['claim_quote_checks']]
        self.assertTrue(any(s not in ('exact_match','normalized_match') for s in statuses))

    def test_corrupt_original_source_rejects(self):
        self.data['sources'][0]['sha256'] = '0'*64
        self.write()
        self.assertRaises(ValueError, self.api().check_extraction, self.path)

    def test_mean_field_and_explicit_median_role_raise_identity_conflict(self):
        self.data['observations'][0]['fields']['central_statistic_type'] = reported('median')
        r = self.run_check()
        self.assertIn('inconsistent_identity', {x['code'] for x in r['findings']})

    def test_equal_numeric_alternatives_do_not_create_false_conflict(self):
        p, claims = self.claims()
        claims['claims'][1]['value'] = 210.0
        p.write_text(json.dumps(claims))
        r = self.api().check_extraction(self.path,p)
        self.assertNotIn('declared_claim_difference', {x['code'] for x in r['findings']})

    def test_different_groups_are_never_compared_by_similar_names(self):
        second = copy.deepcopy(self.data['observations'][0])
        second.update(observation_id='O2',group_id='other',timepoint_id='another-season')
        second['fields']['mean'] = reported(999)
        self.data['observations'].append(second)
        self.assertNotIn('declared_claim_difference', {x['code'] for x in self.run_check()['findings']})

    def test_ci_only_identity_question_preserves_triggering_endpoint_evidence(self):
        f=self.data['observations'][0]['fields']
        f.update(se=missing(),ci_lower=reported(190),ci_upper=reported(230),error_type=missing('unclear'))
        q=next(q for q in self.run_check()['findings'] if q['code']=='error_identity')
        self.assertTrue(q['evidence'])

    def test_single_alternative_is_compared_with_existing_original_field(self):
        p,claims=self.claims();claims['claims']=claims['claims'][1:]
        p.write_text(json.dumps(claims))
        q=next(q for q in self.api().check_extraction(self.path,p)['findings'] if q['code']=='declared_claim_difference')
        self.assertEqual(q['original']['value'],210)

    def test_large_integer_alternatives_compare_exactly_without_decimal_rounding(self):
        a=10000000000000000000000000001;b=10000000000000000000000000002
        self.data['observations'][0]['fields']['mean']=reported(a)
        p,claims=self.claims()
        claims['claims'][0]['value']=a;claims['claims'][1]['value']=b
        p.write_text(json.dumps(claims))
        self.assertIn('declared_claim_difference',{q['code'] for q in self.api().check_extraction(self.path,p)['findings']})

    def test_actual_optional_figure_positive_and_unknown_mean_paths(self):
        from test_review_summary import ReviewSummaryTests
        fixture=ReviewSummaryTests('test_figures_remain_unlinked_estimates_and_do_not_replace_reported_values')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        figure,config=fixture.figure()
        positive=self.api().check_extraction(fixture.path,figures=[figure])
        self.assertEqual(positive['figures'][0]['results'][0]['mean_estimate'],50)
        config['points'][0]['mean_pixel']=None
        figure.write_text(json.dumps(config))
        unknown=self.api().check_extraction(fixture.path,figures=[figure])
        self.assertIn('figure_mean_unresolved',{q['code'] for q in unknown['findings']})
        self.assertIsNone(unknown['figures'][0]['results'][0]['mean_estimate'])
