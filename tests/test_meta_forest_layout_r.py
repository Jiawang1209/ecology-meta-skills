"""Actual synthetic R forest pages: readable geometry and complete identities."""
import copy
import json
import re
import shutil
import struct
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

import test_meta_analysis_r as base


PDFTOTEXT = shutil.which('pdftotext')


@unittest.skipUnless(base.available(), 'Actual R/metafor library not configured')
@unittest.skipUnless(PDFTOTEXT, 'pdftotext unavailable for native PDF geometry checks')
class ForestLayoutRTests(unittest.TestCase):
    def setUp(self):
        self.fixture = base.RAnalysisTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.template = copy.deepcopy(self.fixture.data['comparisons'][0])

    def run_forest(self, count, name='models', shared_control=False):
        template = copy.deepcopy(self.template)
        comparisons = []
        for i in range(1, max(1, count) + 1):
            row = copy.deepcopy(template)
            row.update(id=f'FC{i:04d}', study_id=f'FS{i:04d}', source_class='synthetic')
            row['treatment']['mean']['value'] = 10.5 + i * .075
            if shared_control:
                row.update(study_id='FS0001' if i <= count // 2 else 'FS0002',
                           time='same-time', depth='same-depth')
                for arm in ('treatment', 'control'):
                    row[arm].update(unit='g/kg', unit_evidence=row['unit_evidence'])
                    row[arm]['cohort']['id'] = row['id'] + '_treatment' if arm == 'treatment' else row['study_id'] + '_control'
            comparisons.append(row)
        # Sensitivity-only avoids irrelevant O(n) leave-one-study refits in a
        # presentation test. The same full-data REML/FE fits are still executed.
        self.fixture.data['comparisons'] = comparisons
        self.fixture.data['schema_version'] = 2 if shared_control else 1
        self.ids = [row['id'] for row in comparisons[:count]]
        self.study_by_comparison = {row['id']: row['study_id'] for row in comparisons}
        self.fixture.data['scenarios'] = [dict(id='layout', kind='sensitivity',
            comparison_ids=[row['id'] for row in comparisons], rationale='Synthetic forest presentation check')]
        if shared_control:
            self.fixture.data['scenarios'][0]['dependence'] = dict(type='shared_control',
                rationale='Synthetic independent treatments share one control within each declared study',
                evidence=template['unit_evidence'])
        prepared = self.fixture.prepare()
        if count:
            self.fixture.run_r(prepared, name=name)
        else:
            # Public preparation requires a nonempty declared selection. Exercise
            # the existing defensive zero-row R branch with a test-only runner;
            # the source package and the production analyzer are unchanged.
            runner = self.fixture.base / 'zero-rows.R'
            code = (base.SCRIPTS / 'analyze.R').read_text()
            anchor = '  dependent_mode <- '
            self.assertEqual(code.count(anchor), 1)
            runner.write_text(code.replace(anchor, '  effects <- effects[FALSE, , drop = FALSE]\n' + anchor))
            shutil.copy2(base.SCRIPTS / 'prepare.py', self.fixture.base / 'prepare.py')
            command = [base.RSCRIPT, '--vanilla', str(runner), str(prepared),
                       str(self.fixture.base / name), '--python', sys.executable]
            if base.LIBRARY:
                command += ['--library', base.LIBRARY]
            result = subprocess.run(command, capture_output=True, text=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.output = self.fixture.base / name
        xml = subprocess.check_output([PDFTOTEXT, '-bbox', str(self.output / 'forest.pdf'), '-'], text=True)
        root = ET.fromstring(xml)
        self.pages = []
        for page in root.iter('{http://www.w3.org/1999/xhtml}page'):
            words = [dict(text=(word.text or '').replace('\N{MINUS SIGN}', '-'),
                          **{k: float(v) for k, v in word.attrib.items()})
                     for word in page.iter('{http://www.w3.org/1999/xhtml}word')]
            self.pages.append(dict(width=float(page.attrib['width']),
                                   height=float(page.attrib['height']), words=words))
        return json.loads((self.output / 'results.json').read_text())

    def assert_readable_geometry(self):
        for page in self.pages:
            labels = [word for word in page['words'] if re.fullmatch(r'FS\d{4}', word['text'])]
            labels.sort(key=lambda word: word['yMin'])
            for word in labels:
                # At least roughly 8 point type, entirely on the physical page.
                self.assertGreaterEqual(word['yMax'] - word['yMin'], 7.0)
                self.assertGreater(word['yMin'], 0)
                self.assertLess(word['yMax'], page['height'])
            for before, after in zip(labels, labels[1:]):
                self.assertGreaterEqual(after['yMin'] - before['yMax'], 2.0,
                    'Native PDF study-label bounding boxes overlap or have no readable line gap')

    def assert_index_and_outputs(self, count):
        self.assertTrue((self.output / 'forest-pages.json').is_file(),
                        'Forest needs a machine-readable complete page inventory')
        index = json.loads((self.output / 'forest-pages.json').read_text())
        self.assertEqual(index['scenario_id'], 'layout')
        self.assertEqual(index['n_effects'], count)
        self.assertEqual(index['comparison_ids'], self.ids)
        self.assertEqual(index['pointwise_interval'], '95% normal approximation')
        self.assertEqual(index['pooled_scope'], 'all_selected_effects' if count > 1 else 'none')
        entries = index['pages']
        self.assertEqual(len(entries), max(1, (count + 39) // 40))
        self.assertEqual(len(self.pages), len(entries))
        self.assertEqual([identity for entry in entries for identity in entry['comparison_ids']], self.ids)
        shown = []
        for number, (entry, page) in enumerate(zip(entries, self.pages), 1):
            self.assertEqual(entry['page'], number)
            self.assertEqual(entry['n_effects'], len(entry['comparison_ids']))
            self.assertLessEqual(entry['n_effects'], 40)
            expected_name = 'forest.png' if number == 1 else f'forest-{number:03d}.png'
            self.assertEqual(entry['png'], expected_name)
            raw = (self.output / expected_name).read_bytes()
            self.assertEqual(raw[:8], b'\x89PNG\r\n\x1a\n')
            width, height = struct.unpack('>II', raw[16:24])
            self.assertEqual(width, 1800)
            # Verify actual device dimensions, not merely an R formula or index.
            self.assertGreaterEqual(page['height'] / 72, 6)
            self.assertLessEqual(page['height'] / 72, 12)
            self.assertAlmostEqual(height / 180, page['height'] / 72, delta=.01)
            labels = [word for word in page['words'] if re.fullmatch(r'FS\d{4}', word['text'])]
            labels.sort(key=lambda word: word['yMin'])
            expected_labels = [self.study_by_comparison[identity] for identity in entry['comparison_ids']]
            self.assertEqual([word['text'] for word in labels], expected_labels)
            shown.extend(word['text'] for word in labels)
        self.assertEqual(shown, [self.study_by_comparison[identity] for identity in self.ids])
        self.assertEqual(sorted(path.name for path in self.output.glob('forest*.png')),
                         sorted(entry['png'] for entry in entries))
        return index

    def test_58_effects_have_readable_native_pdf_rows_and_complete_pages(self):
        result = self.run_forest(58)
        self.assert_readable_geometry()
        index = self.assert_index_and_outputs(58)
        self.assertEqual([page['n_effects'] for page in index['pages']], [40, 18])
        model = result['models'][0]
        self.assertEqual(model['comparison_ids'], self.ids)
        self.assertEqual(model['k'], 58)
        self.assertEqual(index['pooled_comparison_ids'], self.ids)
        self.assertEqual(index['pooled_study_count'], 58)
        for page_number, (entry, page) in enumerate(zip(index['pages'], self.pages), 1):
            text = ' '.join(word['text'] for word in page['words'])
            final = page_number == len(self.pages)
            self.assertEqual(entry['shows_global_pooled'], final)
            self.assertEqual('REML pooled:' in text, final)
            if final:
                self.assertIn('ALL 58 effects', text)
                self.assertIn('Knapp-Hartung 95% CI', text)
            self.assertIn('pointwise 95% CI', text)
        # Common reference axes are checked from actual PDF tick text/positions.
        ticks = []
        for page in self.pages:
            groups = {}
            for word in page['words']:
                if re.fullmatch(r'[-\N{MINUS SIGN}]?\d+\.\d+', word['text']):
                    groups.setdefault(round(word['yMin'], 1), []).append((word['text'], round(word['xMin'], 2)))
            # Axis is the lowest line with more than one standalone numeric tick.
            ticks.append(max((y, sorted(items)) for y, items in groups.items() if len(items) > 1)[1])
        self.assertEqual(ticks[0], ticks[1], 'Every page must retain the full-data x axis')
        report = (self.output / 'report.md').read_text()
        for filename in ('forest.pdf', 'forest.png', 'forest-002.png'):
            self.assertIn(f']({filename})', report,
                          'Readers need report links to the complete forest and every continuation page')

    def test_58_effects_from_two_studies_label_global_pool_and_method_on_separate_rows(self):
        result = self.run_forest(58, shared_control=True)
        self.assert_readable_geometry()
        index = self.assert_index_and_outputs(58)
        self.assertEqual(result['models'][0]['k'], 2)
        self.assertEqual(result['models'][0]['test'], 't_study_df')
        self.assertEqual(index['pooled_study_count'], 2)
        words = self.pages[-1]['words']
        text = ' '.join(word['text'] for word in words)
        self.assertIn('ALL 58 effects (2 studies)', text)
        self.assertIn('REML multilevel: t CI with independent-study df', text)
        scope = next(word for word in words if word['text'] == 'ALL')
        method = next(word for word in words if word['text'] == 'REML')
        self.assertGreaterEqual(method['yMin'] - scope['yMax'], 2,
            'Put the long inference-method legend below the global diamond row to avoid their collision')
        shown_ids = [word['text'] for page in self.pages for word in page['words']
                     if re.fullmatch(r'FC\d{4}', word['text'])]
        self.assertEqual(shown_ids, self.ids)

    def test_83_effects_have_three_bounded_pages_and_no_subset_pooled_diamond(self):
        self.run_forest(83)
        self.assert_readable_geometry()
        index = self.assert_index_and_outputs(83)
        self.assertEqual([page['n_effects'] for page in index['pages']], [40, 40, 3])
        self.assertEqual([page['shows_global_pooled'] for page in index['pages']], [False, False, True])
        for number, page in enumerate(self.pages):
            text = ' '.join(word['text'] for word in page['words'])
            self.assertEqual('REML pooled:' in text, number == 2)
        self.assertIn('ALL 83 effects', ' '.join(word['text'] for word in self.pages[-1]['words']))

    def test_zero_one_and_three_effects_keep_single_page_and_honest_pool_status(self):
        for count in (0, 1, 3):
            with self.subTest(count=count):
                # Each count gets an independent immutable prepared/model pair.
                if (self.fixture.base / 'prepared').exists():
                    (self.fixture.base / 'prepared').rename(self.fixture.base / f'prepared-before-{count}')
                self.run_forest(count, name=f'models-{count}')
                self.assert_readable_geometry()
                index = self.assert_index_and_outputs(count)
                self.assertEqual(self.pages[0]['height'], 432)
                self.assertEqual(index['pages'][0]['shows_global_pooled'], count > 1)
                text = ' '.join(word['text'] for word in self.pages[0]['words'])
                self.assertEqual('REML pooled:' in text, count > 1)
                if count == 0:
                    self.assertIn('No eligible effects', text)
                    self.assertEqual(index['pooled_comparison_ids'], [])


if __name__ == '__main__':
    unittest.main()
