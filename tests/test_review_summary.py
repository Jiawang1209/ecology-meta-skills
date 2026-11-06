"""Provisional review views: numeric coverage never implies scientific acceptance."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_extraction import reported, missing, ROOT
from test_v11 import v11_dataset

SCRIPTS = ROOT / 'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
try:
    import review_summary as summary
except ImportError:
    summary = None


class ReviewSummaryTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(summary, 'The concise provisional review view is not implemented')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'extraction.json'
        self.data = v11_dataset()
        first = self.data['observations'][0]
        first['fields']['mean'] = reported(0)
        second = copy.deepcopy(first)
        second.update(observation_id='O2', group_id='marginal')
        second['fields'].update(group=reported('Lithology marginal'), mean=missing('unclear'),
                                central_statistic=reported(210),
                                central_statistic_type=missing('unclear'),
                                unit=reported('nmol g-1 SOC h-1'),
                                error_value=reported(12), error_type=missing('unclear'))
        third = copy.deepcopy(first)
        third.update(observation_id='O3', group_id='joint')
        third['fields'].update(group=reported('Lithology x land use joint'), mean=missing(),
                               se=missing(), unit=reported('nmol g-1 dry soil h-1'))
        self.data['observations'].extend([second, third])
        self.write()

    def write(self):
        self.path.write_text(json.dumps(self.data), encoding='utf-8')

    def test_counts_distinguish_zero_mean_untyped_value_and_coverage_slot(self):
        result = summary.build_summary(self.path)
        counts = result['counts']
        self.assertEqual(counts['observation_slots'], 3)
        self.assertEqual(counts['reported_mean_records'], 1)
        self.assertEqual(counts['untyped_central_records'], 1)
        self.assertEqual(counts['coverage_without_central_value'], 1)
        self.assertEqual(counts['figure_estimate_records'], 0)
        self.assertFalse(result['analysis_ready'])
        self.assertFalse(result['human_reviewed'])
        self.assertEqual(result['source_integrity'], 'checked')

    def test_mean_error_unit_and_n_states_are_not_inferred_or_promoted(self):
        result = summary.build_summary(self.path)
        second = result['observations'][1]
        self.assertEqual(second['fields']['central_statistic']['value'], 210)
        self.assertIsNone(second['fields']['mean']['value'])
        self.assertEqual(second['fields']['unit']['value'], 'nmol g-1 SOC h-1')
        self.assertEqual(second['fields']['design_n']['value'], 3)
        self.assertIsNone(second['fields']['analysed_n']['value'])
        self.assertEqual(second['fields']['design_n']['count_unit'], 'plot')
        self.assertTrue(result['review_questions'])
        self.assertEqual(result['comparability_status'], 'requires_explicit_mapping')

    def test_explicit_unknown_statistic_labels_remain_review_questions(self):
        for obs in self.data['observations']:
            obs['fields']['error_type'] = reported('unknown')
        self.data['observations'][1]['fields']['central_statistic_type'] = reported('unknown')
        self.write()
        result = summary.build_summary(self.path)
        questions = {q['field'] for q in result['review_questions']}
        self.assertIn('error_type', questions)
        self.assertIn('central_statistic_type', questions)
        self.assertEqual(result['observations'][1]['fields']['error_type']['status'], 'reported')
        self.assertEqual(result['observations'][1]['fields']['error_type']['value'], 'unknown')

    def test_mean_category_does_not_hide_an_additional_unknown_central_identity(self):
        self.data['observations'][0]['fields'].update(central_statistic=reported(15),
                                                     central_statistic_type=reported('unknown'))
        self.write()
        result = summary.build_summary(self.path)
        ids = {rid for q in result['review_questions'] if q['field'] == 'central_statistic_type'
               for rid in q['observation_ids']}
        self.assertIn('O1', ids)
        self.assertEqual(result['observations'][0]['category'], 'reported_mean_records')

    def test_existing_n_consistency_warning_remains_actionable_in_view(self):
        from test_v11 import count
        fields = self.data['observations'][0]['fields']
        fields.update(sampled_n=count(2), analysed_n=count(3), n=count(3))
        self.write()
        result = summary.build_summary(self.path)
        self.assertTrue(any('analysed_n exceeds' in w for w in result.get('validation_warnings', [])))
        out = self.root / 'n-warning'
        summary.write_summary(self.path, out)
        self.assertIn('analysed_n exceeds', (out / 'review.md').read_text())
        self.assertEqual(result['observations'][0]['fields']['analysed_n']['value'], 3)

    def test_reported_ci_and_quartiles_are_not_hidden_as_missing_uncertainty(self):
        self.data['observations'][0]['fields'].update(
            se=missing(), error_type=reported('CI'), ci_lower=reported(-2),
            ci_upper=reported(3), ci_level=reported('95%'))
        self.data['observations'][1]['fields'].update(median=reported(7), q1=reported(5), q3=reported(9))
        self.write()
        result = summary.build_summary(self.path)
        self.assertEqual(result['observations'][0]['fields'].get('ci_lower', {}).get('value'), -2)
        self.assertEqual(result['observations'][0]['fields'].get('ci_upper', {}).get('value'), 3)
        self.assertEqual(result['observations'][0]['fields'].get('ci_level', {}).get('value'), '95%')
        self.assertEqual(result['observations'][1]['fields'].get('q1', {}).get('value'), 5)
        self.assertEqual(result['observations'][1]['fields'].get('q3', {}).get('value'), 9)
        out = self.root / 'ci-view'
        summary.write_summary(self.path, out)
        import csv
        with (out / 'review.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(rows[0]['ci_lower.value'], '-2')
        self.assertEqual(rows[1]['q3.value'], '9')
        preview = (out / 'review.md').read_text()
        self.assertIn('ci_lower=-2', preview)
        self.assertIn('ci_upper=3', preview)
        self.assertIn('ci_level=95%', preview)
        self.assertIn('q1=5', preview)
        self.assertIn('q3=9', preview)

    def test_changed_source_or_invalid_record_fails_before_publishing(self):
        self.data['sources'][0]['sha256'] = '0' * 64
        self.write()
        out = self.root / 'bad'
        with self.assertRaises(ValueError):
            summary.write_summary(self.path, out)
        self.assertFalse(out.exists())

    def test_output_keeps_receipts_and_original_review_without_overwrite(self):
        self.data['observations'][0]['review'].update(status='source_checked', reviewer='synthetic AI')
        self.data['observations'][0]['fields']['group'] = reported('=UNTRUSTED()')
        self.write()
        before = self.path.read_bytes()
        out = self.root / 'view'
        summary.write_summary(self.path, out)
        result = json.loads((out / 'summary.json').read_text())
        self.assertEqual(result['input_receipts'][0]['sha256'], hashlib.sha256(before).hexdigest())
        self.assertEqual(result['observations'][0]['review']['status'], 'source_checked')
        self.assertFalse(result['human_reviewed'])
        self.assertIn("'=UNTRUSTED()", (out / 'review.csv').read_text())
        payload = {p.name: p.read_bytes() for p in out.iterdir()}
        with self.assertRaises((ValueError, FileExistsError)):
            summary.write_summary(self.path, out)
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(payload, {p.name: p.read_bytes() for p in out.iterdir()})

    def test_core_cli_works_without_site_packages_from_unrelated_cwd(self):
        out = self.root / 'cli-view'
        proc = subprocess.run([sys.executable, '-B', '-S', str(SCRIPTS / 'review_summary.py'),
                               str(self.path), '--out', str(out)], cwd=self.root,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue((out / 'review.md').is_file())

    def figure(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Pillow is optional; core review views do not need it')
        image = self.root / 'source.png'
        Image.new('RGB', (100, 100), 'white').save(image)
        sha = hashlib.sha256(image.read_bytes()).hexdigest()
        self.data['sources'].append(dict(source_id='FIG', path=str(image), sha256=sha,
                                         access='full_text', notes='Synthetic diagram'))
        self.write()
        asset = dict(path='source.png', sha256=sha, width=100, height=100)
        data = dict(digitization_version='1.0',
                    source=dict(path='source.png', sha256=sha, kind='image', page=None, render_dpi=None),
                    page_image=asset, panel_image=dict(asset, crop=[0, 0, 100, 100]),
                    target=dict(figure_id='F1', panel_id='A', outcome='Synthetic response', unit='mg/kg'),
                    y_axis=dict(scale='linear', orientation='vertical',
                                anchors=[dict(pixel=[10, 90], value=0), dict(pixel=[10, 10], value=100)],
                                check_ticks=[dict(pixel=[10, 50], value=50)], check_tolerance_pixels=2),
                    error=dict(type='unknown', confidence_level=None, evidence=[]), pixel_uncertainty=1,
                    points=[dict(group_id='control', group_label='Control', observation_id='O1',
                                 mean_pixel=[50, 50], lower_pixel=None, upper_pixel=None,
                                 missing_reason='Endpoints not discernible')],
                    review=dict(status='unreviewed', reviewer=None, notes='Synthetic fixture'))
        path = self.root / 'digitization.json'
        path.write_text(json.dumps(data))
        return path, data

    def test_figures_remain_unlinked_estimates_and_do_not_replace_reported_values(self):
        path, _ = self.figure()
        try:
            result = summary.build_summary(self.path, figures=[path])
        except ValueError as exc:
            self.fail('Existing valid digitization should be summarized separately: ' + str(exc))
        self.assertEqual(result['counts']['figure_estimate_records'], 1)
        self.assertEqual(result['counts']['reported_mean_records'], 1)
        self.assertEqual(result['observations'][0]['fields']['mean']['value'], 0)
        figure = result['figures'][0]
        self.assertEqual(figure['linkage_status'], 'not_assessed')
        self.assertEqual(figure['results'][0]['value_origin'], 'digitized_estimate')
        self.assertEqual(figure['results'][0]['mean_estimate'], 50)
        self.assertIsNone(figure['results'][0]['lower_error_estimate'])
        out = self.root / 'with-figure'
        summary.write_summary(self.path, out, figures=[path])
        self.assertTrue((out / 'figure-estimates.csv').exists())

    def test_duplicate_or_unregistered_figure_is_not_counted_as_extra_evidence(self):
        path, data = self.figure()
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            summary.build_summary(self.path, figures=[path, path])
        data['source']['sha256'] = '0' * 64
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'not registered'):
            summary.build_summary(self.path, figures=[path])


if __name__ == '__main__':
    unittest.main()
