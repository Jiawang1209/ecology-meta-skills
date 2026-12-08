"""Source-pinned figure review with real geometry, suggestions, CSV and XLSX."""
import copy
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from xml.sax.saxutils import escape

from research_pipeline import figure_geometry_io as geometry
from research_pipeline import review_support as io
from test_xlsx_reader import workbook

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None

try:
    import research_pipeline.figure_pick_review as review
except ImportError as exc:
    if exc.name != 'research_pipeline.figure_pick_review':
        raise
    review = None


FIXED = ('workspace_id', 'row_id', 'panel', 'source', 'group_id', 'group_label',
         'mark', 'status', 'original_pixel', 'candidate_pixel', 'proposal_reason', 'overlay')
COLUMNS = FIXED + ('action', 'note')


def _mark(pixel, basis):
    return dict(pixel=pixel, basis=basis, status='visible', note='Original selection')


def _withheld(status):
    return dict(pixel=None, basis=None, status=status, note='Not independently visible')


def _figure(root, lower_y=42):
    if Image is None:
        raise unittest.SkipTest('Pillow needed for figure fixture')
    root.mkdir()
    image = Image.new('RGB', (100, 100), 'white')
    draw = ImageDraw.Draw(image)
    for sign in (-1, 1):
        for x in (6, 7, 8):
            draw.point((50 + sign*x, 38), fill='black')
        for x in (3, 4, 5):
            draw.point((50 + sign*x, lower_y), fill='black')
    source = root/'source.png'
    image.save(source)
    path = geometry.prepare(source, root/'prep')
    config = io.load(path)
    config['target'].update(figure_id='Fig. 1', panel_id='A', outcome='SOC')
    config['value_axis'].update(
        anchors=[dict(pixel=[10, 20], value=70), dict(pixel=[10, 80], value=10)],
        check_ticks=[dict(pixel=[10, 50], value=40)])
    config['points'] = [
        dict(group_id='001', group_label='=Control', observation_id='obs-1',
             centre=_mark([50, 42], 'bar_tip'), lower=_mark([50, 46], 'cap'), upper=_withheld('obscured')),
        dict(group_id='related', group_label='另一个组', scope='related', outcome='SOC in another layer',
             centre=_mark([75, 47], 'marker'), lower=_withheld('not_shown'), upper=_withheld('uncertain')),
    ]
    io.write_json(path, config)
    return geometry.convert(path, root/'original')


def _csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _workbook(rows, *, hidden=False, formula=False, merged=False, numeric=False, title='点位复核'):
    body = []
    for r, values in enumerate([COLUMNS] + [[row[k] for k in COLUMNS] for row in rows], 1):
        cells = []
        for c, value in enumerate(values):
            address = chr(ord('A') + c) + str(r)
            if address == 'M2' and formula:
                cells.append('<c r="M2" t="str"><f>&quot;采用&quot;</f><v>采用</v></c>')
            elif address == 'E2' and numeric:
                cells.append('<c r="E2"><v>001</v></c>')
            elif value:
                cells.append(f'<c r="{address}" t="inlineStr"><is><t xml:space="preserve">'
                             f'{escape(value)}</t></is></c>')
        attrs = ' hidden="1"' if hidden and r == 2 else ''
        body.append(f'<row r="{r}"{attrs}>' + ''.join(cells) + '</row>')
    parts = '<cols><col min="1" max="2" hidden="1"/></cols>'
    if merged:
        parts += '<mergeCells><mergeCell ref="M2:N2"/></mergeCells>'
    return workbook(''.join(body), sheets=f'<sheet name="{title}" sheetId="42" r:id="rActual"/>',
                    sheet_extra=parts)


class FigureFixtureDependencyTests(unittest.TestCase):
    def test_missing_pillow_skips_consumers_before_creating_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'fixture'

            class Consumer(unittest.TestCase):
                def runTest(self):
                    _figure(target)

            result = unittest.TestResult()
            with mock.patch(__name__ + '.Image', None):
                Consumer().run(result)
            self.assertEqual(result.errors, [])
            self.assertEqual(result.failures, [])
            self.assertEqual(len(result.skipped), 1)
            self.assertIn('Pillow', result.skipped[0][1])
            self.assertFalse(target.exists())


@unittest.skipUnless(Image is not None, 'Pillow needed for figure review')
class FigureReviewTests(unittest.TestCase):
    def setUp(self):
        if review is None:
            self.fail('Figure review build/apply module has not been implemented')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.original = _figure(self.root/'fixture')

    def build(self, original=None, key='H1', name='workspace', radius=6):
        return review.build({key: original or self.original}, self.root/name, radius=radius)

    def apply(self, path, answers, name='result', actor='test'):
        return review.apply(path, answers, self.root/name, reviewer=' 读者 A ', actor_kind=actor)

    def rows(self, path):
        return io.read_csv(path.parent/'review.csv', COLUMNS)

    def test_csv_adopt_keep_defer_and_blank_survive_portable_replay(self):
        path = self.build()
        original_bytes = self.original.read_bytes()
        self.assertEqual(review.COLUMNS, COLUMNS)
        self.assertEqual(review.FIXED, FIXED)
        rows = self.rows(path)
        self.assertEqual(len(rows), 6)
        self.assertEqual(len({r['row_id'] for r in rows}), 6)
        self.assertEqual([r['mark'] for r in rows[:3]], ['centre', 'lower', 'upper'])
        self.assertEqual([r['status'] for r in rows[:3]], ['visible', 'visible', 'obscured'])
        self.assertEqual(rows[0]['candidate_pixel'], '[50,38.0]')
        self.assertEqual(rows[0]['group_id'], '001')
        self.assertEqual(rows[0]['group_label'], "'=Control")
        self.assertEqual(rows[0]['overlay'], 'proposals/H1/overlay.png')
        self.assertTrue(all(not r['action'] and not r['note'] for r in rows))
        self.assertEqual(rows, review.validate_workspace(path)['rows'])

        rows[0].update(action='采用', note=' 原图核对\n第二行 ')
        rows[1]['action'] = '保留'
        rows[2]['action'] = '待定'
        rows[3]['action'] = '保留'
        # Reordering is allowed and answers retain exact bytes.
        answers = _csv(path.parent/'review.csv', list(reversed(rows)))
        returned = answers.read_bytes()
        result = self.apply(path, answers, actor='human')
        report = review.validate_result(result)
        self.assertEqual(report['data']['actor_kind'], 'human')
        self.assertEqual(report['data']['reviewer'], ' 读者 A ')
        self.assertEqual(report['data']['counts'], dict(adopted=1, kept=2, pending=3))
        self.assertEqual(report['rows'][0]['note'], ' 原图核对\n第二行 ')
        self.assertFalse(report['data']['human_reviewed'])
        self.assertFalse(report['data']['analysis_ready'])
        self.assertEqual((result.parent/'answers.csv').read_bytes(), returned)
        self.assertEqual(self.original.read_bytes(), original_bytes)
        self.assertEqual(answers.read_bytes(), returned)
        self.assertFalse((result.parent/'workspace/review.csv').exists())

        expected = io.load(self.original.parent/'geometry.json')
        expected['points'][0]['centre']['pixel'] = [50, 38.0]
        final = result.parent/'figures/H1'
        self.assertEqual(io.load(final/'geometry.json'), expected)
        computed = geometry.validate(final/'manifest.json')
        self.assertIsNone(computed['results'][0]['mean_estimate'])
        self.assertIsNone(computed['results'][0]['upper_endpoint_estimate'])
        self.assertIsNone(computed['target']['unit'])
        self.assertEqual(computed['results'][1]['scope'], 'related')
        self.assertFalse(computed['human_reviewed'])
        self.assertFalse(computed['analysis_ready'])
        shutil.rmtree(path.parent)
        shutil.rmtree(self.original.parent.parent)
        moved = shutil.move(result.parent, self.root/'moved')
        self.assertEqual(review.validate_result(moved/'result.json'), report)

    def test_stale_edited_duplicate_missing_or_added_rows_do_not_publish(self):
        path = self.build()
        rows = self.rows(path)
        rows[0]['action'] = '采用'
        stale = self.rows(self.build(name='stale', radius=5))
        stale[0]['action'] = '采用'
        edited = copy.deepcopy(rows)
        edited[0]['candidate_pixel'] = '[50,39]'
        cases = {
            'stale': stale, 'edited': edited, 'duplicate': rows[:-1] + rows[:1],
            'missing': rows[:-1], 'added': rows + [dict(rows[-1], row_id='invented')],
        }
        for label, invalid in cases.items():
            with self.subTest(label=label):
                answer = _csv(self.root/'returned.csv', invalid)
                with self.assertRaises(ValueError):
                    self.apply(path, answer)
                self.assertFalse((self.root/'result').exists())

    def test_pending_only_and_invalid_adopt_do_not_publish(self):
        path = self.build()
        rows = self.rows(path)
        for index, action in ((0, ''), (0, '待定'), (2, '采用'), (3, '采用'), (0, 'accept')):
            with self.subTest(index=index, action=action):
                invalid = copy.deepcopy(rows)
                invalid[index]['action'] = action
                with self.assertRaises(ValueError):
                    self.apply(path, _csv(self.root/'returned.csv', invalid))
                self.assertFalse((self.root/'result').exists())

    def test_repinned_overlay_must_show_replayed_proposal(self):
        path = self.build()
        base = path.parent
        rows = self.rows(path)
        overlay = 'proposals/H1/overlay.png'
        proposal = 'proposals/H1/suggestions.json'
        with Image.open(base/overlay) as prior:
            blank = Image.new('RGB', prior.size, 'white')
        blank.save(base/overlay)
        suggestions = io.load(base/proposal)
        suggestions['overlay_sha256'] = io.ex.digest(base/overlay)
        io.write_json(base/proposal, suggestions)
        data = io.load(path)
        data['files'] = [io.pin(base, p['path']) if p['path'] in (overlay,proposal) else p
                         for p in data['files'] if p['path'] != 'template.csv']
        data['workspace_id'] = 'workspace-' + io.fingerprint(
            review._workspace_basis(data['radius_px'], data['panels'], data['files']))
        _csv(base/'template.csv', [dict(row, workspace_id=data['workspace_id']) for row in rows])
        data['files'].append(io.pin(base, 'template.csv'))
        data['files'].sort(key=lambda pin: pin['path'])
        io.write_json(path, data)
        with self.assertRaisesRegex(ValueError, 'overlay disagrees'):
            review.validate_workspace(path)

    def test_subset_cannot_collapse_or_reverse_distinct_visible_marks(self):
        for y in (42, 41):
            with self.subTest(y=y):
                original = self.original if y == 42 else _figure(self.root/'reversal', y)
                path = self.build(original, name=f'workspace-{y}')
                rows = self.rows(path)
                self.assertTrue(rows[0]['candidate_pixel'] and rows[1]['candidate_pixel'])
                rows[1]['action'] = '采用'
                answer = _csv(self.root/'returned.csv', rows)
                with self.assertRaisesRegex(ValueError, 'collapse|reverse'):
                    self.apply(path, answer)
                self.assertFalse((self.root/'result').exists())
                rows[0]['action'] = '采用'
                self.apply(path, _csv(answer, rows), name=f'valid-{y}')

    def test_xlsx_accepts_text_with_hidden_ids_and_rejects_ambiguous_sheet(self):
        path = self.build()
        rows = self.rows(path)
        rows[0].update(action='采用', note='在原图上核对')
        answer = self.root/'answers.xlsx'
        answer.write_bytes(_workbook(rows, hidden=True))
        result = self.apply(path, answer)
        self.assertEqual(review.validate_result(result)['rows'][0]['note'], '在原图上核对')
        self.assertEqual(answer.read_bytes(), (result.parent/'answers.xlsx').read_bytes())
        for kwargs in (dict(formula=True), dict(merged=True),
                       dict(numeric=True), dict(title='其他表')):
            with self.subTest(kwargs=kwargs):
                answer.write_bytes(_workbook(rows, **kwargs))
                with self.assertRaises(ValueError):
                    self.apply(path, answer, name='invalid')
                self.assertFalse((self.root/'invalid').exists())

    def test_workspace_rejects_unpinned_extra_files_and_symlinks(self):
        path = self.build()
        (path.parent/'review.csv').unlink()
        self.assertEqual(len(review.validate_workspace(path)['rows']), 6)
        extra = path.parent/'unexpected'
        extra.mkdir()
        with self.assertRaises(ValueError):
            review.validate_workspace(path)
        extra.rmdir()
        extra.symlink_to(self.original)
        with self.assertRaises(ValueError):
            review.validate_workspace(path)

    def test_rehashed_proposal_without_image_support_is_rejected(self):
        path = self.build()
        relative = 'proposals/H1/suggestions.json'
        proposal = path.parent/relative
        content = io.load(proposal)
        content['suggestions'][0]['candidate_pixel'] = [50, 39.0]
        content['suggestions'][0]['axial_shift'] = -3.0
        io.write_json(proposal, content)
        receipt = io.load(path)
        for pin in receipt['files']:
            if pin['path'] == relative:
                pin.update(io.pin(path.parent, relative))
        io.write_json(path, receipt)
        with self.assertRaisesRegex(ValueError, 'proposal disagrees with image replay'):
            review.validate_workspace(path)

    def test_valid_but_different_geometry_rejected_even_with_updated_result_pins(self):
        path = self.build()
        rows = self.rows(path)
        rows[0]['action'] = '采用'
        result = self.apply(path, _csv(self.root/'answers.csv', rows))
        final = result.parent/'figures/H1'
        shutil.rmtree(final)
        shutil.copytree(self.original.parent, final)
        geometry.validate(final/'manifest.json')
        receipt = io.load(result)
        for pin in receipt['files']:
            pin.update(io.pin(result.parent, pin['path']))
        io.write_json(result, receipt)
        with self.assertRaisesRegex(ValueError, 'replay'):
            review.validate_result(result)

    def test_cli_multi_panel_and_no_overwrite(self):
        def run(*args):
            return subprocess.run([sys.executable, '-B', '-m', 'research_pipeline.figure_pick_review',
                                   *map(str, args)], capture_output=True, text=True, check=False)
        base = self.root/'cli'
        run_build = run('build', '--figure', f'P1={self.original}', '--figure', f'P2={self.original}',
                        '--out', base)
        self.assertEqual(run_build.returncode, 0, run_build.stderr)
        path = base/'workspace.json'
        rows = self.rows(path)
        self.assertEqual(len(rows), 12)
        self.assertEqual(len({r['row_id'] for r in rows}), 12)
        self.assertEqual(run('validate', path).returncode, 0)
        rows[0]['action'] = '保留'
        answer = _csv(self.root/'returned.csv', rows)
        out = self.root/'cli-result'
        arguments = ('apply', path, '--answers', answer, '--reviewer', 'Fixture',
                     '--actor-kind', 'test', '--out', out)
        applied = run(*arguments)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        result = out/'result.json'
        old = result.read_bytes()
        self.assertNotEqual(run(*arguments).returncode, 0)
        self.assertEqual(result.read_bytes(), old)
        self.assertEqual(run('validate', result).returncode, 0)
        bad = run('build', '--figure', f'P1={self.original}', '--figure', f'P1={self.original}',
                  '--out', self.root/'duplicates')
        self.assertNotEqual(bad.returncode, 0)
        self.assertFalse((self.root/'duplicates').exists())


if __name__ == '__main__':
    unittest.main()
