import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_extraction import CLI, dataset


class EvidenceAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.source = self.folder / 'paper.txt'
        self.source.write_text('Known record.\nMean 210.\fSecond page has SE 12.\n', encoding='utf-8')
        self.path = self.folder / 'extraction.json'
        self.data = dataset()
        self.data['sources'][0].update(path='paper.txt', sha256=hashlib.sha256(self.source.read_bytes()).hexdigest())
        for kind in ('studies', 'observations'):
            for record in self.data[kind]:
                for field in record['fields'].values():
                    for evidence in field['evidence']:
                        evidence.update(quote='Known record.', locator='paragraph one', page=1)

    def set_quote(self, quote, page=1, locator='target paragraph'):
        ev = self.data['observations'][0]['fields']['mean']['evidence'][0]
        ev.update(quote=quote, locator=locator)
        ev.pop('page', None)
        if page is not None:
            ev['page'] = page

    def audit(self, strict=False, env=None):
        self.path.write_text(json.dumps(self.data), encoding='utf-8')
        out = self.folder / 'audit'
        cmd = [sys.executable, str(CLI), 'audit-evidence', str(self.path), '--out', str(out)]
        if strict:
            cmd.append('--strict')
        result = subprocess.run(cmd, capture_output=True, text=True, env=env)
        report = json.loads((out / 'audit.json').read_text()) if (out / 'audit.json').exists() else None
        return result, report

    def target(self, report):
        return next(g for g in report['groups'] if any(r['record_id'] == 'O1' and r['field'] == 'mean' for r in g['references']))

    def test_exact_page_match_and_grouped_references(self):
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(report['summary']['unresolved_groups'], 0)
        self.assertEqual(len(report['groups']), 1)
        self.assertGreater(len(report['groups'][0]['references']), 1)
        self.assertEqual(report['groups'][0]['status'], 'exact_match')
        self.assertEqual(report['groups'][0]['claimed_page'], 1)
        self.assertTrue((self.folder / 'audit/evidence-audit.csv').exists())
        self.assertTrue((self.folder / 'audit/review.md').exists())

    def test_unicode_and_alphabetic_line_wrap_normalization(self):
        self.source.write_text('Known record.\nSoil micro-\nbial ﬂux is 12.5 mg.\fSecond page.')
        self.data['sources'][0]['sha256'] = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.set_quote('Soil microbial flux is 12.5 mg.')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target(report)['status'], 'normalized_match')

    def test_changed_number_cannot_pass_normalization(self):
        self.set_quote('Mean 21.0.')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.target(report)['status'], 'not_found')

    def test_negation_not_removed_to_create_match(self):
        self.source.write_text('Known record.\nTreatment did not increase biomass.')
        self.data['sources'][0]['sha256'] = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.set_quote('Treatment did increase biomass.')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'not_found')

    def test_whitespace_between_numbers_not_removed(self):
        self.source.write_text('Known record.\nMean 2 10.')
        self.data['sources'][0]['sha256'] = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.set_quote('Mean 210.')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'not_found')

    def test_superscript_exponent_not_changed_to_ordinary_digits(self):
        self.source.write_text('Known record.\n10⁴ cells.')
        self.data['sources'][0]['sha256'] = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.set_quote('104 cells.')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'not_found')

    def test_wrong_page_not_certified_by_document_wide_match(self):
        self.set_quote('Second page has SE 12.', page=1)
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1)
        target = self.target(report)
        self.assertEqual(target['status'], 'page_mismatch')
        self.assertEqual(target['matched_pages'], [2])

    def test_out_of_range_page_does_not_silently_search_all_pages(self):
        self.set_quote('Mean 210.', page=999)
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'page_out_of_range')

    def test_unscoped_multipage_match_requires_review(self):
        self.set_quote('Second page has SE 12.', page=None)
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'unscoped_match')

    def test_legacy_locator_page_is_disclosed(self):
        self.set_quote('Second page has SE 12.', page=None, locator='PDF physical page 2, Results')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target(report)['page_origin'], 'legacy_locator')

    def test_legacy_chinese_locator_page(self):
        self.set_quote('Second page has SE 12.', page=None, locator='PDF物理第2页，结果')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target(report)['claimed_page'], 2)

    def test_nonpage_chinese_ordinals_do_not_supply_page(self):
        self.set_quote('Second page has SE 12.', page=None, locator='第2处理，第2章，结果段落')
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'unscoped_match')
        self.assertIsNone(self.target(report)['claimed_page'])

    def test_missing_pdf_reader_stays_unreadable(self):
        pdf = self.folder / 'paper.pdf'
        pdf.write_bytes(b'%PDF-1.4\nNo real PDF parser fixture.\n')
        self.data['sources'][0].update(path='paper.pdf', sha256=hashlib.sha256(pdf.read_bytes()).hexdigest())
        env = dict(os.environ, PATH='')
        result, report = self.audit(strict=True, env=env)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.target(report)['status'], 'source_unreadable')
        self.assertIn('pdftotext', self.target(report)['detail'])

    def test_mismatch_report_default_succeeds_but_preserves_input(self):
        self.set_quote('Unreported value.')
        result, report = self.audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreater(report['summary']['unresolved_groups'], 0)
        self.assertEqual(json.loads(self.path.read_text()), self.data)
        out = self.folder / 'audit'
        original = (out / 'audit.json').read_bytes()
        result = subprocess.run([sys.executable, str(CLI), 'audit-evidence', str(self.path), '--out', str(out)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((out / 'audit.json').read_bytes(), original)

    def test_changed_source_stops_audit_before_writing_report(self):
        self.source.write_text('Changed source.')
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertIsNone(report)
        self.assertIn('mismatch', result.stderr)


if __name__ == '__main__':
    unittest.main()
