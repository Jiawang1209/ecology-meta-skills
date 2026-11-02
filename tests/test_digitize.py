import copy
import hashlib
import json
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'skills/ecology-meta-extraction/scripts/digitize.py'


@unittest.skipUnless(Image is not None, 'Pillow required for image digitization tests')
class DigitizeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.source = self.folder / 'source.png'
        Image.new('RGB', (300, 300), 'white').save(self.source)
        self.prepared = self.folder / 'prepared'

    def run_cli(self, *args, no_site=False):
        prefix = [sys.executable] + (['-S'] if no_site else [])
        result = subprocess.run(prefix + [str(CLI), *map(str, args)], capture_output=True, text=True)
        self.assertNotIn("can't open file", result.stderr)
        return result

    def prepare(self, *extra):
        result = self.run_cli('prepare', self.source, '--out', self.prepared, *extra)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.path = self.prepared / 'digitization.json'
        return json.loads(self.path.read_text())

    def configured(self):
        data = self.prepare()
        data['target'] = {'figure_id': 'Figure 1', 'panel_id': 'A', 'outcome': 'Synthetic response', 'unit': 'mg/kg'}
        data['y_axis'] = {'scale': 'linear', 'orientation': 'vertical',
                          'anchors': [{'pixel': [20, 250], 'value': 0}, {'pixel': [20, 50], 'value': 100}],
                          'check_ticks': [{'pixel': [20, 150], 'value': 50}], 'check_tolerance_pixels': 2}
        data['error'] = {'type': 'SE', 'confidence_level': None,
                         'evidence': [{'locator': 'Synthetic caption', 'quote': 'Means ± SE.'}], 'note': ''}
        data['pixel_uncertainty'] = 1
        data['points'] = [{'group_id': 'G1', 'group_label': 'Control', 'observation_id': 'O1',
                           'mean_pixel': [100, 170], 'lower_pixel': [100, 180], 'upper_pixel': [100, 160],
                           'missing_reason': ''}]
        return data

    def convert(self, data, name='converted'):
        self.path.write_text(json.dumps(data), encoding='utf-8')
        out = self.folder / name
        result = self.run_cli('convert', self.path, '--out', out)
        report = json.loads((out / 'results.json').read_text()) if (out / 'results.json').exists() else None
        return result, report, out

    def test_prepare_crop_and_coordinate_frame(self):
        data = self.prepare('--crop', 40, 50, 240, 250)
        self.assertEqual(data['panel_image']['width'], 200)
        self.assertEqual(data['panel_image']['height'], 200)
        self.assertEqual(data['panel_image']['crop'], [40, 50, 240, 250])
        self.assertEqual(data['source']['sha256'], hashlib.sha256(self.source.read_bytes()).hexdigest())
        with Image.open(self.prepared / data['panel_image']['path']) as panel:
            self.assertEqual(panel.size, (200, 200))

    def test_linear_conversion_preserves_endpoints_and_estimate_identity(self):
        data = self.configured()
        result, report, out = self.convert(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = report['results'][0]
        self.assertEqual(row['mean_estimate'], 40)
        self.assertEqual(row['lower_endpoint_estimate'], 35)
        self.assertEqual(row['upper_endpoint_estimate'], 45)
        self.assertEqual(row['lower_error_estimate'], 5)
        self.assertEqual(row['upper_error_estimate'], 5)
        self.assertEqual(row['value_origin'], 'digitized_estimate')
        self.assertEqual(row['error_type'], 'SE')
        self.assertFalse(report['analysis_ready'])
        self.assertEqual(report['pixel_uncertainty_value_bound'], 0.5)
        self.assertEqual(report['difference_uncertainty_value_bound'], 1.0)
        self.assertTrue((out / 'overlay.png').exists())
        self.assertTrue((out / 'panel.png').exists())
        self.assertTrue((out / 'review.md').exists())
        self.assertEqual(json.loads(self.path.read_text()), data)
        with (out / 'data.csv').open(newline='') as stream:
            self.assertEqual(next(csv.DictReader(stream))['group_id'], 'G1')
        self.assertNotEqual(self.run_cli('convert', self.path, '--out', out).returncode, 0)

    def test_nonzero_axis_and_asymmetric_errors_are_not_averaged(self):
        data = self.configured()
        data['y_axis']['anchors'][0]['value'] = 5
        data['y_axis']['anchors'][1]['value'] = 6
        data['y_axis']['check_ticks'] = []
        data['points'][0]['lower_pixel'] = [100, 190]
        result, report, _ = self.convert(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = report['results'][0]
        self.assertAlmostEqual(row['mean_estimate'], 5.4)
        self.assertAlmostEqual(row['lower_error_estimate'], 0.1)
        self.assertAlmostEqual(row['upper_error_estimate'], 0.05)
        self.assertNotIn('se_estimate', row)

    def test_reversed_linear_axis_uses_numerical_endpoint_order(self):
        data = self.configured()
        data['y_axis']['anchors'][0]['value'] = 100
        data['y_axis']['anchors'][1]['value'] = 0
        data['points'][0]['lower_pixel'], data['points'][0]['upper_pixel'] = [100, 160], [100, 180]
        result, report, _ = self.convert(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(report['results'][0]['mean_estimate'], 60)

    def test_unknown_error_and_one_sided_visible_endpoint(self):
        data = self.configured()
        data['error'] = {'type': 'unknown', 'confidence_level': None, 'evidence': [], 'note': 'Caption does not define errors.'}
        data['points'][0]['lower_pixel'] = None
        data['points'][0]['missing_reason'] = 'Only upper endpoint is readable.'
        result, report, _ = self.convert(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = report['results'][0]
        self.assertIsNone(row['lower_endpoint_estimate'])
        self.assertIsNone(row['lower_error_estimate'])
        self.assertEqual(row['upper_error_estimate'], 5)
        self.assertEqual(row['error_type'], 'unknown')

    def test_missing_mean_never_invents_value(self):
        data = self.configured()
        data['points'][0].update(mean_pixel=None, missing_reason='Mean obscured.')
        result, report, _ = self.convert(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIsNone(report['results'][0]['mean_estimate'])
        self.assertIsNone(report['results'][0]['upper_error_estimate'])

    def test_bad_calibration_and_non_linear_axes_fail(self):
        changes = [('scale', 'log10'), ('orientation', 'rotated')]
        for key, value in changes:
            data = self.configured_once()
            data['y_axis'][key] = value
            self.assertNotEqual(self.convert(data, key)[0].returncode, 0)
        data = self.configured_once()
        data['y_axis']['anchors'][1]['pixel'][1] = 250
        self.assertNotEqual(self.convert(data, 'degenerate')[0].returncode, 0)
        data = self.configured_once()
        data['y_axis']['check_ticks'][0]['value'] = 60
        self.assertNotEqual(self.convert(data, 'wrong-tick')[0].returncode, 0)

    def test_check_tick_must_belong_to_same_vertical_axis(self):
        data = self.configured()
        data['y_axis']['check_ticks'][0]['pixel'][0] = 290
        self.assertNotEqual(self.convert(data)[0].returncode, 0)

    def test_missing_mean_still_requires_aligned_visible_endpoints(self):
        data = self.configured()
        data['points'][0].update(mean_pixel=None, lower_pixel=[10, 180], upper_pixel=[280, 160],
                                 missing_reason='Mean obscured.')
        self.assertNotEqual(self.convert(data)[0].returncode, 0)

    def test_source_kind_and_pdf_provenance_types_are_checked(self):
        data = self.configured_once()
        data['source'].update(kind='pdf', page=-999, render_dpi='nonsense')
        self.assertNotEqual(self.convert(data, 'bad-meta')[0].returncode, 0)
        data = self.configured_once()
        data['source'].update(kind='pdf', page=6, render_dpi=200)
        self.assertNotEqual(self.convert(data, 'wrong-kind')[0].returncode, 0)

    def test_actual_pdf_page_and_dpi_types_are_checked(self):
        base = self.configured_once()
        pdf = self.folder / 'source.pdf'
        Image.new('RGB', (300, 300), 'white').save(pdf, 'PDF', resolution=72)
        for index, changes in enumerate(({'page': -1}, {'page': True}, {'render_dpi': '200'}, {'render_dpi': 0})):
            data = copy.deepcopy(base)
            data['source'].update(path=str(pdf), sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),
                                  kind='pdf', page=1, render_dpi=72)
            data['source'].update(changes)
            result, _, _ = self.convert(data, 'pdf-meta-' + str(index))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('positive integer', result.stderr)

    def test_missing_pdf_renderer_reports_dependency_without_creating_output(self):
        pdf = self.folder / 'source.pdf'
        Image.new('RGB', (10, 10), 'white').save(pdf, 'PDF', resolution=72)
        env = dict(os.environ, PATH='')
        result = subprocess.run([sys.executable, str(CLI), 'prepare', str(pdf), '--page', '1',
                                 '--out', str(self.prepared)], capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn('pdftoppm', result.stderr)
        self.assertFalse(self.prepared.exists())

    def configured_once(self):
        if not self.prepared.exists():
            self.template = self.configured()
        return copy.deepcopy(self.template)

    def test_invalid_points_and_numbers_fail_cleanly(self):
        data = self.configured_once()
        for index, point in enumerate(([300, 170], [100, -1], [True, 170], [100, float('nan')])):
            item = copy.deepcopy(data)
            item['points'][0]['mean_pixel'] = point
            result, _, _ = self.convert(item, 'bad' + str(index))
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn('Traceback', result.stderr)
        item = copy.deepcopy(data)
        item['points'][0]['upper_pixel'] = [100, 190]
        self.assertNotEqual(self.convert(item, 'reversed-error')[0].returncode, 0)
        item = copy.deepcopy(data)
        item['points'].append(copy.deepcopy(item['points'][0]))
        self.assertNotEqual(self.convert(item, 'duplicate')[0].returncode, 0)

    def test_error_type_requires_evidence_and_ci_level_not_assumed(self):
        data = self.configured_once()
        data['error']['evidence'] = []
        self.assertNotEqual(self.convert(data, 'no-evidence')[0].returncode, 0)
        data = self.configured_once()
        data['error']['type'] = 'CI'
        result, report, _ = self.convert(data, 'ci')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIsNone(report['confidence_level'])

    def test_source_and_panel_hash_changes_block_conversion(self):
        data = self.configured_once()
        self.source.write_bytes(b'Changed')
        self.assertNotEqual(self.convert(data, 'changed-source')[0].returncode, 0)
        Image.new('RGB', (300, 300), 'white').save(self.source)
        panel = self.prepared / data['panel_image']['path']
        Image.new('RGB', (300, 300), 'red').save(panel)
        self.assertNotEqual(self.convert(data, 'changed-panel')[0].returncode, 0)

    def test_prepare_rejects_bad_crop_and_existing_output(self):
        self.assertNotEqual(self.run_cli('prepare', self.source, '--out', self.prepared, '--crop', 0, 0, 500, 100).returncode, 0)
        self.prepare()
        original = (self.prepared / 'digitization.json').read_bytes()
        self.assertNotEqual(self.run_cli('prepare', self.source, '--out', self.prepared).returncode, 0)
        self.assertEqual((self.prepared / 'digitization.json').read_bytes(), original)

    def test_no_pillow_is_explained_and_help_still_works(self):
        self.assertEqual(self.run_cli('--help', no_site=True).returncode, 0)
        result = self.run_cli('prepare', self.source, '--out', self.prepared, no_site=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('Pillow', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_public_example_paths_replay_and_known_value_acceptance(self):
        config = ROOT / 'examples/linear-figure/digitization.json'
        truth = json.loads((ROOT / 'examples/linear-figure/truth.json').read_text())
        original = config.read_bytes()
        out = self.folder / 'public-example'
        result = self.run_cli('convert', config, '--out', out)
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = json.loads((out / 'results.json').read_text())
        expected = {r['group_id']: r for r in truth['records']}
        self.assertEqual(len(actual['results']), len(expected))
        for row in actual['results']:
            self.assertLessEqual(abs(row['mean_estimate'] - expected[row['group_id']]['mean']),
                                 truth['acceptance']['max_mean_absolute_error'])
            for side in ('lower', 'upper'):
                self.assertLessEqual(abs(row[side + '_error_estimate'] - expected[row['group_id']][side + '_error']),
                                     truth['acceptance']['max_sided_error_absolute_error'])
        second = self.folder / 'snapshot-replay'
        result = self.run_cli('convert', out / 'digitization.json', '--out', second)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(actual['results'], json.loads((second / 'results.json').read_text())['results'])
        self.assertEqual(config.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
