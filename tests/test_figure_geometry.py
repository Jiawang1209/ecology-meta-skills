"""Calibrate reader-picked geometry without guessing statistical identity."""
import copy
import importlib.util
import json
import unittest


SIZE = (220, 180)


def tick(x, y, value):
    return {'pixel': [x, y], 'value': value}


def mark(x=None, y=None, basis=None, status='visible', **extra):
    return {'pixel': [x, y] if x is not None else None, 'status': status,
            'basis': basis, 'note': 'Reader assessment of this mark.', **extra}


def cited(quote):
    return [{'locator': 'Figure caption', 'page': 9, 'quote': quote}]


def config():
    return {
        'schema_version': 'figure-geometry@1',
        'target': {'figure_id': '2', 'panel_id': 'A', 'outcome': 'enzyme', 'unit': 'native unit'},
        'value_axis': {
            'scale': 'linear', 'orientation': 'horizontal',
            'anchors': [tick(20, 100, -10), tick(120, 101, 40)],
            'check_ticks': [tick(60, 100, 10)],
        },
        'centre_statistic': {'type': 'unknown', 'note': 'Caption does not establish the centre.',
                             'evidence': []},
        'error': {'type': 'SE', 'evidence': cited('Bars show standard errors.')},
        'pixel_uncertainty': 2,
        'points': [{
            'group_id': 'g1', 'group_label': 'Control',
            'centre': mark(60, 50, 'bar_tip'), 'lower': mark(50, 49, 'cap'),
            'upper': mark(76, 51, 'cap'),
        }],
    }


class FigureGeometryTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.figure_geometry'),
                             'Reader geometry evaluator is not implemented')
        self.evaluate = importlib.import_module('research_pipeline.figure_geometry').evaluate
        self.data = config()
        self.point = self.data['points'][0]
        self.axis = self.data['value_axis']

    def test_horizontal_signed_values_keep_unknown_centre_even_with_se(self):
        before = copy.deepcopy(self.data)
        report = self.evaluate(self.data, SIZE)
        self.assertEqual(self.data, before)
        self.assertEqual(json.loads(json.dumps(report, allow_nan=False)), report)
        self.assertEqual(report['schema_version'], 'figure-geometry-result@1')
        self.assertEqual(report['calibration'], {'orientation': 'horizontal', 'slope_per_pixel': 0.5,
                                                 'intercept': -20})
        self.assertEqual(report['target'], self.data['target'])
        self.assertEqual(report['centre_statistic']['type'], 'unknown')
        self.assertEqual(report['error']['evidence'], self.data['error']['evidence'])
        self.assertIs(report['human_reviewed'], False)
        self.assertIs(report['analysis_ready'], False)
        self.assertEqual(report['pixel_uncertainty_value_bound'], 1)
        self.assertEqual(report['difference_uncertainty_value_bound'], 2)
        self.assertIn('Picking allowance', report['uncertainty_note'])
        row, = report['results']
        self.assertEqual(row['centre_estimate'], 10)
        self.assertEqual(row['centre_statistic_type'], 'unknown')
        self.assertIsNone(row['mean_estimate'])
        self.assertEqual((row['lower_endpoint_estimate'], row['upper_endpoint_estimate']), (5, 18))
        self.assertEqual((row['lower_distance_estimate'], row['upper_distance_estimate']), (5, 8))
        self.assertEqual((row['lower_error_estimate'], row['upper_error_estimate']), (5, 8))
        self.assertEqual((row['group_id'], row['group_label'], row['scope']), ('g1', 'Control', 'target'))
        self.assertEqual((row['outcome'], row['unit'], row['observation_id']), ('enzyme', 'native unit', None))

    def test_reversed_vertical_axis_orders_by_value_not_screen_side(self):
        self.axis.update(orientation='vertical', anchors=[tick(20, 100, 40), tick(21, 20, 80)],
                         check_ticks=[tick(22, 60, 60)])
        self.data['centre_statistic'].update(type='mean', evidence=cited('Markers show group means.'))
        self.point.update(centre=mark(55, 60, 'marker'), lower=mark(56, 80, 'cap'),
                          upper=mark(54, 40, 'cap'))
        report = self.evaluate(self.data, SIZE)
        self.assertEqual(report['calibration']['slope_per_pixel'], -0.5)
        row, = report['results']
        self.assertEqual((row['lower_endpoint_estimate'], row['mean_estimate'], row['upper_endpoint_estimate']),
                         (50, 60, 70))
        self.point['lower'], self.point['upper'] = self.point['upper'], self.point['lower']
        with self.assertRaisesRegex(ValueError, 'numeric.*order'):
            self.evaluate(self.data, SIZE)

    def test_visible_endpoints_survive_missing_centre_without_distances(self):
        self.point.update(centre=mark(status='obscured'), scope='related', outcome='other enzyme',
                          observation_id='reader cross-reference')
        row, = self.evaluate(self.data, SIZE)['results']
        self.assertEqual(row['centre_status'], 'obscured')
        self.assertIsNone(row['centre_basis'])
        self.assertTrue(row['centre_note'])
        self.assertEqual((row['lower_status'], row['upper_basis']), ('visible', 'cap'))
        self.assertEqual((row['lower_endpoint_estimate'], row['upper_endpoint_estimate']), (5, 18))
        self.assertEqual((row['scope'], row['outcome'], row['observation_id']),
                         ('related', 'other enzyme', 'reader cross-reference'))
        for field in ('centre_estimate', 'mean_estimate', 'lower_distance_estimate', 'upper_distance_estimate',
                      'lower_error_estimate', 'upper_error_estimate'):
            self.assertIsNone(row[field], field)
        self.point['lower'], self.point['upper'] = self.point['upper'], self.point['lower']
        with self.assertRaisesRegex(ValueError, 'numeric.*order'):
            self.evaluate(self.data, SIZE)

    def test_partial_unknown_error_keeps_only_the_visible_geometric_distance(self):
        self.data['error'] = {'type': 'unknown', 'evidence': []}
        self.point['lower'] = mark(status='not_shown')
        report = self.evaluate(self.data, SIZE)
        row, = report['results']
        self.assertIsNone(row['lower_endpoint_estimate'])
        self.assertIsNone(row['lower_distance_estimate'])
        self.assertEqual(row['upper_distance_estimate'], 8)
        self.assertIsNone(row['upper_error_estimate'])
        self.assertTrue(any('no missing' in warning for warning in report['warnings']))

    def test_confidence_level_requires_matching_explicit_percentage(self):
        self.data['error'] = {'type': 'CI', 'evidence': cited('90% confidence intervals.')}
        report = self.evaluate(self.data, SIZE)
        self.assertIsNone(report['error']['confidence_level'])
        self.assertTrue(any('95%' in warning for warning in report['warnings']))
        self.data['error'].update(confidence_level=90, confidence_level_unit='percent')
        report = self.evaluate(self.data, SIZE)
        row, = report['results']
        self.assertEqual(report['error']['confidence_level'], 90)
        self.assertEqual(report['error']['confidence_level_unit'], 'percent')
        self.assertEqual((row['lower_endpoint_estimate'], row['upper_endpoint_estimate']), (5, 18))
        self.assertIsNone(row['upper_error_estimate'])
        for overrides in ({'confidence_level': 0.90}, {'confidence_level_unit': None},
                          {'evidence': cited('Confidence intervals are shown.')},
                          {'evidence': cited('90% confidence intervals; 95% confidence intervals.')}):
            bad = {**self.data, 'error': {**self.data['error'], **overrides}}
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.evaluate(bad, SIZE)

    def test_known_centre_and_statistical_error_need_reader_evidence(self):
        for key, changes in [('centre_statistic', {'type': 'mean'}),
                             ('centre_statistic', {'type': 'median', 'evidence': [{'locator': 'caption'}]}),
                             ('error', {'type': 'SD', 'evidence': []}),
                             ('error', {'evidence': [{'locator': 'caption', 'quote': 'SE', 'page': 0}]})]:
            bad = {**self.data, key: {**self.data[key], **changes}}
            with self.subTest(key=key, changes=changes), self.assertRaisesRegex(ValueError, 'evidence|Evidence'):
                self.evaluate(bad, SIZE)
        self.data['centre_statistic'].update(type='median', evidence=cited('Bars show medians.'))
        self.data['error'].update(type='SD', evidence=cited('Bars show standard deviations.'))
        row, = self.evaluate(self.data, SIZE)['results']
        self.assertEqual(row['centre_statistic_type'], 'median')
        self.assertEqual(row['centre_estimate'], 10)
        self.assertIsNone(row['mean_estimate'])
        self.assertEqual(row['upper_error_estimate'], 8)

    def test_distinct_checks_must_confirm_the_same_axis_within_tolerance(self):
        cases = [
            ('no independent tick', {'check_ticks': []}),
            ('same anchor location', {'check_ticks': [tick(20, 101, -9.5)]}),
            ('same anchor value', {'check_ticks': [tick(21, 100, -10)]}),
            ('near copy of anchor', {'check_ticks': [tick(20.25, 100, -9.875)]}),
            ('near anchor when tolerance is zero', {'check_ticks': [tick(20.25, 100, -9.875)],
                                                    'check_tolerance_pixels': 0}),
            ('repeated check', {'check_ticks': [tick(60, 100, 10), tick(60, 101, 10)]}),
            ('off axis', {'check_ticks': [tick(60, 104, 10)]}),
            ('disagrees', {'check_ticks': [tick(60, 100, 20)]}),
            ('huge tolerance', {'check_tolerance_pixels': 10_000}),
            ('nonlinear', {'scale': 'log'}),
        ]
        for name, changes in cases:
            bad = {**self.data, 'value_axis': {**self.axis, **changes}}
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.evaluate(bad, SIZE)
        self.axis['check_ticks'] = [tick(60, 99, 10), tick(80, 102, 20)]
        self.evaluate(self.data, SIZE)

    def test_numeric_extrapolation_is_visible_and_does_not_repair_hidden_marks(self):
        self.point.update(centre=mark(126, 50, 'marker'), lower=mark(status='uncertain'),
                          upper=mark(status='obscured'))
        report = self.evaluate(self.data, SIZE)
        row, = report['results']
        self.assertEqual(row['centre_estimate'], 43)
        self.assertIsNone(row['lower_endpoint_estimate'])
        self.assertIsNone(row['upper_endpoint_estimate'])
        self.assertTrue(any('g1' in warning and 'extrapolat' in warning for warning in report['warnings']))

    def test_visibility_and_same_bar_rules_reject_impossible_declarations(self):
        cases = [
            ('centre', mark(status='not_applicable')),
            ('centre', mark(60, 50, 'cap')),
            ('centre', mark(60, 50, None)),
            ('lower', mark(50, 49, 'cap', status='obscured')),
            ('lower', mark(basis='cap', status='uncertain')),
            ('lower', mark(status='not_applicable')),
            ('lower', mark(50, 46, 'cap')),
            ('upper', mark(76, 51, 'uncapped_endpoint')),
            ('upper', mark(76, 51, 'marker')),
            ('upper', mark(220, 51, 'cap')),
            ('upper', mark(76, 51, 'cap', note='')),
        ]
        for side, replacement in cases:
            with self.subTest(side=side, replacement=replacement), self.assertRaises(ValueError):
                self.evaluate({**self.data, 'points': [{**self.point, side: replacement}]}, SIZE)
        self.point['upper'] = mark(76, 51, 'uncapped_endpoint', style_evidence='Clear same-style endpoints.')
        row, = self.evaluate(self.data, SIZE)['results']
        self.assertEqual(row['upper_basis'], 'uncapped_endpoint')
        self.assertEqual(row['upper_style_evidence'], 'Clear same-style endpoints.')

    def test_absence_of_error_requires_both_endpoints_not_applicable(self):
        self.data['error'] = {'type': 'none', 'evidence': []}
        with self.assertRaisesRegex(ValueError, 'not_applicable'):
            self.evaluate(self.data, SIZE)
        self.point.update(lower=mark(status='not_applicable'), upper=mark(status='not_applicable'))
        row, = self.evaluate(self.data, SIZE)['results']
        self.assertEqual(row['lower_status'], 'not_applicable')
        self.assertIsNone(row['lower_endpoint_estimate'])
        self.assertIsNone(row['upper_error_estimate'])

    def test_nonfinite_inputs_and_derived_values_do_not_escape_into_json(self):
        for bad in (True, float('nan'), float('inf'), -1, 10**1000):
            with self.subTest(bad=repr(bad)[:20]), self.assertRaises(ValueError):
                self.evaluate({**self.data, 'pixel_uncertainty': bad}, SIZE)
        self.axis.update(anchors=[tick(70, 100, -1e307), tick(90, 100, 1e307)],
                         check_ticks=[tick(80, 100, 0)])
        with self.assertRaisesRegex(ValueError, 'allowance.*finite'):
            self.evaluate({**self.data, 'pixel_uncertainty': 100}, SIZE)
        self.point.update(lower=mark(0, 49, 'cap'), centre=mark(200, 50, 'marker'),
                          upper=mark(status='uncertain'))
        with self.assertRaisesRegex(ValueError, 'non-finite.*distance'):
            self.evaluate(self.data, SIZE)

    def test_large_offsets_do_not_erase_relative_mark_order_or_distance(self):
        self.axis.update(anchors=[tick(20, 100, 1e16), tick(120, 100, 1e16 + 10)],
                         check_ticks=[tick(60, 100, 1e16 + 4)])
        self.point.update(centre=mark(61, 50, 'marker'), lower=mark(62, 50, 'cap'),
                          upper=mark(65, 50, 'cap'))
        with self.assertRaisesRegex(ValueError, 'numeric.*order'):
            self.evaluate(self.data, SIZE)
        self.point['lower'] = mark(60, 50, 'cap')
        row, = self.evaluate(self.data, SIZE)['results']
        self.assertEqual(row['centre_estimate'], row['lower_endpoint_estimate'])
        self.assertAlmostEqual(row['lower_distance_estimate'], 0.1)
        self.assertAlmostEqual(row['upper_distance_estimate'], 0.4)

    def test_bounds_and_unique_ids_are_enforced_before_processing_bulk_rows(self):
        with self.assertRaisesRegex(ValueError, 'points'):
            self.evaluate({**self.data, 'points': [self.point] * 10_001}, SIZE)
        with self.assertRaisesRegex(ValueError, 'group_id'):
            self.evaluate({**self.data, 'points': [self.point, self.point]}, SIZE)
        with self.assertRaisesRegex(ValueError, 'panel size'):
            self.evaluate(self.data, (True, 100))
        with self.assertRaisesRegex(ValueError, 'schema_version'):
            self.evaluate({**self.data, 'schema_version': 'digitization@1'}, SIZE)


if __name__ == '__main__':
    unittest.main()
