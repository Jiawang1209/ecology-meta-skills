import csv
import hashlib
import json
from pathlib import Path
import random
import shutil
import tempfile
import unittest
from unittest.mock import patch

try:
    from PIL import Image
except ImportError:
    Image = None


@unittest.skipUnless(Image is not None, 'Pillow required for figure packages')
class FigurePackageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'source.png'
        Image.new('RGB', (240, 160), (232, 233, 234)).save(self.src)

    def recipe(self):
        from research_pipeline import figure_geometry_io as pkg
        prep = self.root / 'prep'
        path = pkg.prepare(self.src, prep, crop=[10, 10, 230, 150])
        data = json.loads(path.read_text())
        self.assertEqual(data['schema_version'], 'figure-geometry@1')
        data['target'] = dict(figure_id='Synthetic', panel_id='A', outcome='Concentration', unit='mg/kg')
        data['value_axis'] = dict(scale='linear', orientation='horizontal',
                                 anchors=[dict(pixel=[20, 120], value=-20), dict(pixel=[180, 120], value=20)],
                                 check_ticks=[dict(pixel=[100, 120], value=0)], check_tolerance_pixels=2)
        data['centre_statistic'] = dict(type='unknown', note='Identity absent', evidence=[])
        data['error'] = dict(type='SE', evidence=[dict(locator='Caption', quote='Error bars show SE.')])
        def mark(x, basis):
            return dict(pixel=[x, 50], status='visible', basis=basis, note='Selected visible mark.')
        data['points'] = [dict(group_id='C', group_label='=unsafe()', centre=mark(80, 'bar_tip'),
                               lower=mark(72, 'cap'), upper=mark(88, 'cap'))]
        path.write_text(json.dumps(data))
        return pkg, path, data

    def test_moves_without_original_and_preserves_negative_numeric_csv(self):
        pkg, path, _ = self.recipe()
        manifest = pkg.convert(path, self.root / 'bundle')
        moved = self.root / 'moved'
        shutil.move(str(manifest.parent), moved)
        shutil.rmtree(path.parent)
        self.src.unlink()
        report = pkg.validate(moved / 'manifest.json')
        row = report['results'][0]
        self.assertAlmostEqual(row['centre_estimate'], -5)
        self.assertIsNone(row['mean_estimate'])
        self.assertAlmostEqual(row['lower_error_estimate'], 2)
        self.assertFalse(report['analysis_ready'])
        with (moved / 'data.csv').open(encoding='utf-8-sig', newline='') as stream:
            cell = next(csv.DictReader(stream))
        self.assertEqual(float(cell['centre_estimate']), -5)
        self.assertEqual(cell['group_label'], "'=unsafe()")
        self.assertTrue((moved / 'overlay.png').is_file())

    def test_repin_changed_number_still_fails_replay(self):
        pkg, path, _ = self.recipe()
        manifest = pkg.convert(path, self.root / 'bundle')
        p = manifest.parent / 'results.json'
        result = json.loads(p.read_text())
        result['results'][0]['mean_estimate'] = -5
        p.write_text(json.dumps(result))
        pins = json.loads(manifest.read_text())
        for pin in pins['files']:
            if pin['path'] == p.name:
                pin.update(bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        manifest.write_text(json.dumps(pins))
        with self.assertRaisesRegex(ValueError, 'replay'):
            pkg.validate(manifest)

    def test_csv_preserves_style_evidence_from_later_rows(self):
        pkg, path, data = self.recipe()
        second = json.loads(json.dumps(data['points'][0]))
        second['group_id'] = 'N'
        second['upper'].update(basis='uncapped_endpoint',
                               style_evidence='Caption and two isolated lines show capless ends.')
        data['points'].append(second)
        path.write_text(json.dumps(data))
        manifest = pkg.convert(path, self.root / 'bundle')
        with (manifest.parent / 'data.csv').open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(rows[0]['upper_style_evidence'], '')
        self.assertEqual(rows[1]['upper_style_evidence'], second['upper']['style_evidence'])
        self.assertEqual(len(pkg.validate(manifest)['results']), 2)

    def test_repin_wrong_crop_cannot_publish(self):
        pkg, path, data = self.recipe()
        p = path.parent / 'panel.png'
        Image.new('RGB', (220, 140), 'red').save(p)
        data['panel_image']['sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'crop'):
            pkg.convert(path, self.root / 'bundle')
        self.assertFalse((self.root / 'bundle').exists())

    def test_preparation_does_not_publish_png_over_conversion_budget(self):
        from research_pipeline import figure_geometry_io as pkg
        source = self.root / 'compressed.jpg'
        rgb = random.Random(42).randbytes(100*100*3)
        Image.frombytes('RGB', (100, 100), rgb).save(source, quality=30)
        out = self.root / 'prep'
        with patch.object(pkg, 'IMAGE_LIMIT', source.stat().st_size + 100):
            with self.assertRaisesRegex(ValueError, 'size limit'):
                pkg.prepare(source, out)
        self.assertFalse(out.exists())

    def test_repin_invalid_overlay_cannot_validate_as_a_package(self):
        pkg, path, _ = self.recipe()
        manifest = pkg.convert(path, self.root / 'bundle')
        overlay = manifest.parent / 'overlay.png'
        overlay.write_bytes(b'not a PNG')
        pins = json.loads(manifest.read_text())
        for pin in pins['files']:
            if pin['path'] == overlay.name:
                pin.update(bytes=overlay.stat().st_size, sha256=hashlib.sha256(overlay.read_bytes()).hexdigest())
        manifest.write_text(json.dumps(pins))
        with self.assertRaisesRegex(ValueError, 'overlay'):
            pkg.validate(manifest)

    def test_preserves_existing_output_and_rejects_unpinned_file(self):
        pkg, path, _ = self.recipe()
        manifest = pkg.convert(path, self.root / 'bundle')
        before = manifest.read_bytes()
        with self.assertRaisesRegex(ValueError, 'already exists'):
            pkg.convert(path, manifest.parent)
        self.assertEqual(before, manifest.read_bytes())
        (manifest.parent / 'extra.txt').write_text('Unexpected')
        with self.assertRaisesRegex(ValueError, 'closure'):
            pkg.validate(manifest)

    def test_rejects_changed_source_and_nested_output(self):
        pkg, path, _ = self.recipe()
        with self.assertRaisesRegex(ValueError, 'inside'):
            pkg.convert(path, path.parent / 'nested')
        Image.new('RGB', (240, 160), 'red').save(self.src)
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            pkg.convert(path, self.root / 'bundle')
        self.assertFalse((self.root / 'bundle').exists())
