import json
from pathlib import Path
import tempfile
import unittest

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None


def mark(pixel, basis='cap'):
    return dict(pixel=pixel, basis=basis, status='visible', note='Reader selected this mark.')


def hidden():
    return dict(pixel=None, basis=None, status='obscured', note='Not independently visible.')


@unittest.skipUnless(Image is not None, 'Pillow needed for local image profiles')
class PickAssistTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new('RGB', (100, 100), 'white')
        self.draw = ImageDraw.Draw(self.image)

    def locate(self, orientation, point, radius=6):
        from research_pipeline.figure_pick_assist import refine_mark
        return refine_mark(self.image, orientation, point, radius)

    def test_vertical_cap_ignores_stem_and_preserves_x(self):
        self.draw.line((50, 20, 50, 65), fill='black')
        self.draw.line((44, 41, 56, 41), fill='black')
        result = self.locate('vertical', mark([50.5, 45]))
        self.assertEqual(result['candidate_pixel'], [50.5, 41])

    def test_horizontal_bar_tip_uses_visible_edge_not_bar_length(self):
        self.draw.rectangle((25, 36, 59, 64), fill='black')
        self.assertEqual(self.locate('horizontal', mark([55, 50], 'bar_tip'))['candidate_pixel'], [59, 50])

    def test_ambiguous_parallel_caps_do_not_choose_nearest(self):
        for y in (41, 47):
            self.draw.line((44, y, 56, y), fill='black')
        result = self.locate('vertical', mark([50, 42]))
        self.assertEqual(result['reason'], 'multiple_strokes')
        self.assertIsNone(result['candidate_pixel'])

    def test_missing_and_unsupported_marks_are_not_reconstructed(self):
        self.draw.line((44, 41, 56, 41), fill='black')
        for candidate, reason in ((hidden(),'not_visible'), (mark([50, 41], 'marker'),'unsupported_basis')):
            result = self.locate('vertical', candidate)
            self.assertEqual(result['reason'], reason)
            self.assertIsNone(result['candidate_pixel'])

    def test_low_contrast_or_clipped_window_has_no_proposal(self):
        self.draw.line((44, 41, 56, 41), fill=(230, 230, 230))
        self.assertEqual(self.locate('vertical', mark([50, 40]))['reason'], 'weak_contrast')
        self.assertEqual(self.locate('vertical', mark([2, 40]))['reason'], 'incomplete_window')

    def test_caps_are_not_estimated_from_solid_fill_edges(self):
        self.draw.rectangle((22, 42, 70, 65), fill='black')
        self.assertIsNone(self.locate('vertical', mark([50, 45]))['candidate_pixel'])

    def test_subpixel_adjustment_does_not_create_review_work(self):
        self.draw.line((44, 41, 56, 41), fill='black')
        result = self.locate('vertical', mark([50, 41.5]))
        self.assertEqual(result['reason'], 'already_close')
        self.assertIsNone(result['candidate_pixel'])

    def test_sidecar_preserves_source_and_rejects_collapsed_marks(self):
        from research_pipeline import figure_geometry_io as geo, figure_pick_assist as assist
        self.draw.line((40, 44, 60, 44), fill='black')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'source.png'
            self.image.save(source)
            path = geo.prepare(source, root/'prep')
            config = json.loads(path.read_text())
            config['target'].update(figure_id='Fig 1', panel_id='A', outcome='SOC')
            config['value_axis'].update(
                anchors=[dict(pixel=[10, 20], value=70), dict(pixel=[10, 80], value=10)],
                check_ticks=[dict(pixel=[10, 50], value=40)])
            config['points'] = [dict(group_id='C', group_label='Control',
                                     centre=mark([50, 42], 'bar_tip'), lower=mark([50, 46]), upper=hidden())]
            path.write_text(json.dumps(config))
            original = path.read_bytes()
            output = assist.suggest(path, root/'suggestions')
            rows = json.loads(output.read_text())['suggestions']
            self.assertEqual([r['reason'] for r in rows],
                             ['geometry_conflict', 'geometry_conflict', 'not_visible'])
            self.assertTrue(all(r['candidate_pixel'] is None for r in rows))
            self.assertEqual(path.read_bytes(), original)
            self.assertTrue((output.parent/'overlay.png').is_file())
            with self.assertRaises(ValueError):
                assist.suggest(path, output.parent)
