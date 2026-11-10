"""Actual R output labels follow fitted models, rather than the input schema."""
import shutil
import subprocess
import unittest

import test_meta_analysis_r as base
import test_meta_shared_control_r as shared


PDFTOTEXT = shutil.which('pdftotext')


@unittest.skipUnless(base.available(), 'Actual R/metafor library not configured')
@unittest.skipUnless(PDFTOTEXT, 'pdftotext unavailable for generated-PDF label checks')
class MethodLabelRTests(unittest.TestCase):
    def setUp(self):
        self.fixture = shared.SharedControlRTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.data = self.fixture.data
        self.output = self.fixture.fixture.base / 'models'

    def independent_studies(self, comparison_ids):
        self.data['scenarios'] = [dict(id='primary', kind='primary',
            comparison_ids=comparison_ids, rationale='Synthetic independent-study label check')]

    def pdf_text(self, name):
        text = subprocess.check_output([PDFTOTEXT, str(self.output / name), '-'], text=True)
        return text.replace('\N{MINUS SIGN}', '-')

    def test_v2_independent_studies_report_explains_knapp_hartung_route(self):
        self.independent_studies(['c1', 'c2'])
        result = self.fixture.run_model()
        model = result['models'][0]
        self.assertEqual((model['status'], model['engine'], model['test']),
                         ('pooled', 'rma.uni', 'knha'))
        report = (self.output / 'report.md').read_text()
        self.assertIn('one contrast per independent study uses REML with Knapp-Hartung', report)
        self.assertNotIn('Multilevel t df uses independent studies minus one; it is not', report)

    def test_v2_independent_studies_pdf_labels_actual_knapp_hartung_fit(self):
        self.independent_studies(['c1', 'c2'])
        self.fixture.run_model()
        forest = self.pdf_text('forest.pdf')
        self.assertIn('REML pooled: Knapp-Hartung 95% CI', forest)
        sensitivity = self.pdf_text('sensitivity.pdf')
        self.assertIn('Pooled REML: Knapp-Hartung', sensitivity)
        self.assertNotIn('Covariance-aware GLS/multilevel models', sensitivity)

    def test_v2_repeated_study_pdf_and_report_keep_multilevel_labels(self):
        result = self.fixture.run_model()
        model = result['models'][0]
        self.assertEqual((model['status'], model['engine'], model['test']),
                         ('pooled', 'rma.mv', 't_study_df'))
        self.assertIn('REML multilevel: t CI with independent-study df', self.pdf_text('forest.pdf'))
        self.assertIn('Covariance-aware GLS/multilevel models', self.pdf_text('sensitivity.pdf'))
        report = (self.output / 'report.md').read_text()
        self.assertIn('t inference uses declared independent-study count minus one df; not Knapp-Hartung or CR2', report)

    def test_v2_single_study_pdf_does_not_claim_a_pooled_fit(self):
        self.independent_studies(['c1'])
        result = self.fixture.run_model()
        self.assertEqual(result['models'][0]['status'], 'single_study_descriptive')
        self.assertIn('no pooled model fitted', (self.output / 'report.md').read_text())
        self.assertNotIn('REML pooled:', self.pdf_text('forest.pdf'))
        sensitivity = self.pdf_text('sensitivity.pdf')
        self.assertIn('no pooled model fitted', sensitivity)
        self.assertNotIn('Covariance-aware GLS/multilevel models', sensitivity)
        self.assertNotIn('Pooled REML:', sensitivity)


if __name__ == '__main__':
    unittest.main()
