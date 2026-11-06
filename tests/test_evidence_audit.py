import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_extraction import CLI, dataset


def minimal_pdf():
    stream = b'BT /F1 12 Tf 72 720 Td (Known record.) Tj ET'
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream']
    pdf, offsets = b'%PDF-1.4\n', []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += str(index).encode() + b' 0 obj\n' + obj + b'\nendobj\n'
    xref = len(pdf)
    pdf += b'xref\n0 6\n0000000000 65535 f \n' + b''.join(('%010d 00000 n \n' % offset).encode() for offset in offsets)
    return pdf + b'trailer << /Size 6 /Root 1 0 R >>\nstartxref\n' + str(xref).encode() + b'\n%%EOF\n'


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

    def assert_legacy_report_shape(self, report):
        self.assertEqual(set(self.target(report)), {'group_id', 'source_id', 'source_kind', 'reader',
            'source_page_count', 'quote', 'claimed_page', 'page_origin', 'matched_pages', 'status', 'detail', 'references'})
        with (self.folder / 'audit/evidence-audit.csv').open(newline='') as stream:
            self.assertEqual(csv.DictReader(stream).fieldnames, ['group_id', 'source_id', 'quote',
                'claimed_page', 'page_origin', 'matched_pages', 'status', 'reference_count', 'detail'])
        self.assertNotIn('## DOCX scope', (self.folder / 'audit/review.md').read_text())

    def use_readable_pdf(self):
        pdf = self.folder / 'paper.pdf'
        pdf.write_bytes(minimal_pdf())
        self.data['sources'][0].update(path='paper.pdf', sha256=hashlib.sha256(pdf.read_bytes()).hexdigest())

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
        self.assert_legacy_report_shape(report)

    @unittest.skipUnless(shutil.which('pdftotext'), 'Poppler unavailable')
    def test_readable_pdf_keeps_page_matching_and_legacy_report_shape(self):
        self.use_readable_pdf()
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target(report)['source_kind'], 'pdf')
        self.assertEqual(self.target(report)['status'], 'exact_match')
        self.assertEqual(self.target(report)['matched_pages'], [1])
        self.assert_legacy_report_shape(report)

    @unittest.skipUnless(shutil.which('pdftotext'), 'Poppler unavailable')
    def test_docx_ref_cannot_certify_readable_pdf(self):
        self.use_readable_pdf()
        self.data['observations'][0]['fields']['mean']['evidence'][0]['ref'] = {'kind': 'docx_block', 'body_child_index': 1}
        result, report = self.audit(strict=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.target(report)['status'], 'unsupported_ref')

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
