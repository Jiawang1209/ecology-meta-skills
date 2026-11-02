"""Acceptance checks for one synthetic case; not a real-paper accuracy benchmark."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'examples/synthetic/extraction.json'
CLI = ROOT / 'skills/ecology-meta-extraction/scripts/extraction.py'


class SyntheticExampleTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(EXAMPLE.read_text(encoding='utf-8'))
        self.source = (ROOT / 'tests/fixtures/synthetic-paper.txt').read_text(encoding='utf-8')

    def test_example_has_valid_structure_and_resolvable_source(self):
        result = subprocess.run([sys.executable, str(CLI), 'validate', str(EXAMPLE), '--check-files'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        source = EXAMPLE.parent / self.data['sources'][0]['path']
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), self.data['sources'][0]['sha256'])

    def test_every_quote_occurs_in_supplied_text(self):
        count = 0
        for kind in ('studies', 'observations'):
            for record in self.data[kind]:
                for field in record['fields'].values():
                    for ev in field['evidence']:
                        self.assertIn(ev['quote'], self.source)
                        count += 1
        self.assertGreater(count, 0)

    def test_biomass_preserves_reported_se_n_and_missing_sd(self):
        biomass = [o for o in self.data['observations']
                   if o['fields']['outcome']['value'] == 'Microbial biomass carbon']
        self.assertEqual(len(biomass), 2)
        values = {(o['fields']['mean']['value'], o['fields']['se']['value'], o['fields']['n']['value'])
                  for o in biomass}
        self.assertEqual(values, {(210, 12, 3), (252, 15, 3)})
        for obs in biomass:
            self.assertIsNone(obs['fields']['sd']['value'])
            self.assertEqual(obs['fields']['experimental_unit']['value'], 'plot')

    def test_missing_figure_not_invented_and_review_not_promoted(self):
        diversity = [o for o in self.data['observations']
                     if o['fields']['outcome']['value'] == 'Bacterial Shannon diversity']
        self.assertEqual(len(diversity), 2)
        for obs in diversity:
            for key in ('mean', 'sd', 'se', 'n', 'timepoint'):
                self.assertIsNone(obs['fields'][key]['value'])
        self.assertTrue(any(i['status'] == 'open' and 'Supplementary Table S1' in i['message']
                            for i in self.data['issues']))
        self.assertTrue(all(o['review']['status'] != 'human_reviewed' for o in self.data['observations']))


class V11PublicExampleTests(unittest.TestCase):
    def test_explicit_sample_counts_and_strict_evidence_audit(self):
        path = ROOT / 'examples/v11-synthetic/extraction.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data['schema_version'], '1.1')
        for obs in data['observations']:
            for key in ('design_n', 'sampled_n', 'analysed_n', 'n'):
                self.assertEqual(obs['fields'][key]['value'], 3)
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([sys.executable, str(CLI), 'audit-evidence', str(path),
                                     '--out', str(Path(folder) / 'audit'), '--strict'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads((Path(folder) / 'audit/audit.json').read_text())
            self.assertEqual(report['summary']['unresolved_groups'], 0)


if __name__ == '__main__':
    unittest.main()
