"""Physical DOCX citation scopes, independent of rendered pages or science review."""
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_extraction import CLI, dataset


W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def paragraph(text):
    return '<w:p><w:r><w:t xml:space="preserve">' + text + '</w:t></w:r></w:p>'


def cell(text, props=''):
    return '<w:tc><w:tcPr>' + props + '</w:tcPr>' + paragraph(text) + '</w:tc>'


def word_document(body, extras=()):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr('[Content_Types].xml', '<Types/>')
        archive.writestr('word/document.xml', '<w:document xmlns:w="' + W + '"><w:body>' + body + '</w:body></w:document>')
        for name, content in extras:
            archive.writestr(name, content)
    return stream.getvalue()


class DocxAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'paper.docx'
        self.path = self.root / 'extraction.json'
        self.data = dataset()
        self.body = (paragraph('Known record.') + '<w:tbl><w:tr>' +
                     cell('Mean 210.', '<w:gridSpan w:val="2"/>') + cell('SE 12.') +
                     '</w:tr><w:tr>' + cell('Mean 210.') + cell('Other result.') + '</w:tr></w:tbl>' +
                     paragraph('Soil microbial ﬂux is 12.5 mg.'))
        self.write_source(word_document(self.body))
        for kind in ('studies', 'observations'):
            for record in self.data[kind]:
                for field in record['fields'].values():
                    for ev in field['evidence']:
                        ev.update(quote='Known record.', locator='direct paragraph',
                                  ref={'kind': 'docx_block', 'body_child_index': 1})
                        ev.pop('page', None)

    def write_source(self, body):
        self.source.write_bytes(body)
        self.data['sources'][0].update(path=self.source.name, sha256=hashlib.sha256(body).hexdigest())

    def evidence(self):
        return self.data['observations'][0]['fields']['mean']['evidence'][0]

    def target_cell(self, quote='Mean 210.', row=1, physical_cell=1):
        self.evidence().update(quote=quote, locator='physical cell',
                               ref={'kind': 'docx_cell', 'table': 1, 'row': row,
                                    'physical_cell': physical_cell})

    def run_cli(self, *args, no_site=False):
        return subprocess.run([sys.executable, '-B', *(['-S'] if no_site else []), str(CLI),
                               *map(str, args)], capture_output=True, text=True)

    def audit(self, strict=True, no_site=False):
        self.path.write_text(json.dumps(self.data), encoding='utf-8')
        before = self.path.read_bytes(), self.source.read_bytes(), copy.deepcopy(self.data)
        out = self.root / 'audit'
        result = self.run_cli('audit-evidence', self.path, '--out', out,
                              *(['--strict'] if strict else []), no_site=no_site)
        self.assertEqual(self.path.read_bytes(), before[0])
        self.assertEqual(self.source.read_bytes(), before[1])
        self.assertEqual(self.data, before[2])
        report = json.loads((out / 'audit.json').read_text()) if (out / 'audit.json').exists() else None
        return result, report

    def target(self, report):
        return next(g for g in report['groups'] if any(r['record_id'] == 'O1' and r['field'] == 'mean'
                    for r in g['references']))

    def test_exact_cell_ref_uses_physical_not_grid_column_and_actual_xml_locator(self):
        self.target_cell('SE 12.', physical_cell=2)
        result, report = self.audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        group = self.target(report)
        self.assertEqual(group['status'], 'exact_match')
        self.assertEqual(group['source_kind'], 'docx')
        self.assertEqual(group['ref_origin'], 'explicit')
        self.assertEqual(group['claimed_ref'], self.evidence()['ref'])
        self.assertEqual(group['claimed_locator'], {'part': 'word/document.xml',
            'element_path': '/w:document/w:body/*[2]/w:tr[1]/w:tc[2]'})
        self.assertEqual(group['matched_locators'], [group['claimed_locator']])
        self.assertEqual(group['source_page_count'], 0)
        self.assertEqual(group['matched_pages'], [])

    def test_direct_body_child_normalized_quote_with_no_site_packages(self):
        self.evidence().update(quote='Soil microbial flux is 12.5 mg.',
                               ref={'kind': 'docx_block', 'body_child_index': 3})
        result, report = self.audit(no_site=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        group = self.target(report)
        self.assertEqual(group['status'], 'normalized_match')
        self.assertEqual(group['claimed_locator']['element_path'], '/w:document/w:body/*[3]')

    def test_repeated_quote_with_wrong_ref_does_not_share_passing_group(self):
        self.target_cell()
        duplicate = copy.deepcopy(self.evidence())
        duplicate['ref']['physical_cell'] = 2
        self.data['observations'][0]['fields']['se']['evidence'] = [duplicate]
        result, report = self.audit()
        self.assertEqual(result.returncode, 1, result.stderr)
        groups = [g for g in report['groups'] if g['quote'] == 'Mean 210.']
        self.assertEqual(len(groups), 2)
        self.assertEqual({g['status'] for g in groups}, {'exact_match', 'locator_mismatch'})
        wrong = next(g for g in groups if g['status'] == 'locator_mismatch')
        self.assertEqual(len(wrong['matched_locators']), 2)
        self.assertNotIn(wrong['claimed_locator'], wrong['matched_locators'])

    def test_out_of_range_ref_cannot_pass_from_another_cell(self):
        self.target_cell(row=999)
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'locator_out_of_range')
        self.assertIsNone(self.target(report)['claimed_locator'])

    def test_quote_crossing_physical_cells_is_not_found(self):
        self.target_cell('Mean 210. SE 12.')
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'not_found')
        self.assertEqual(self.target(report)['matched_locators'], [])

    def test_quote_crossing_direct_body_paragraphs_is_not_found(self):
        self.write_source(word_document(paragraph('Known record.') + paragraph('Tail.')))
        self.evidence()['quote'] = 'Known record. Tail.'
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'not_found')

    def test_missing_ref_stays_unscoped_even_for_only_one_matching_paragraph(self):
        self.write_source(word_document(paragraph('Known record.')))
        self.evidence().pop('ref')
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'unscoped_match')
        self.assertEqual(self.target(report)['ref_origin'], 'unscoped')

    def test_fuzzy_locator_does_not_supply_structural_ref(self):
        self.target_cell()
        self.evidence().pop('ref')
        self.evidence()['locator'] = 'Table 1 row 1 cell 1 probably'
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'unscoped_match')

    def test_exact_legacy_cell_locator_is_disclosed(self):
        self.target_cell()
        self.evidence().pop('ref')
        self.evidence()['locator'] = 'DOCX word/document.xml physical Table 1, row 1, cell 1; no rendered page'
        result, report = self.audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target(report)['ref_origin'], 'legacy_locator')
        self.assertEqual(self.target(report)['claimed_ref']['physical_cell'], 1)

    def test_exact_legacy_block_locator_is_disclosed(self):
        self.evidence().pop('ref')
        self.evidence()['locator'] = 'DOCX word/document.xml direct body child 1; no rendered page'
        result, report = self.audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target(report)['ref_origin'], 'legacy_locator')

    def test_explicit_ref_overrides_conflicting_legacy_locator(self):
        self.target_cell(physical_cell=2)
        self.evidence()['locator'] = 'DOCX word/document.xml physical Table 1, row 1, cell 1; no rendered page'
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'locator_mismatch')
        self.assertEqual(self.target(report)['ref_origin'], 'explicit')

    def test_word_page_claim_is_unsupported_even_with_valid_ref(self):
        self.evidence()['page'] = 1
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'unsupported_page_claim')

    def test_legacy_word_page_claim_is_unsupported(self):
        self.evidence().pop('ref')
        self.evidence()['locator'] = 'Word physical page 1, first paragraph'
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'unsupported_page_claim')

    def test_partial_body_match_keeps_notes_scope_access_and_unreviewed_state(self):
        self.write_source(word_document(self.body, [('word/footnotes.xml', paragraph('Notes only.'))]))
        self.data['sources'][0]['access'] = 'partial'
        result, report = self.audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        group = self.target(report)
        self.assertEqual(group['status'], 'exact_match')
        self.assertEqual(group['reader_status'], 'partial')
        self.assertEqual(group['source_access'], 'partial')
        self.assertTrue(any(w.get('part') == 'word/footnotes.xml' for w in group['reader_warnings']))
        self.assertTrue(any('no rendered pages' in scope for scope in group['reader_scope']))
        self.assertFalse(self.data['observations'][0]['review'].get('human_reviewed', False))
        self.assertEqual(self.data['observations'][0]['review']['status'], 'unreviewed')
        review = (self.root / 'audit/review.md').read_text()
        self.assertIn('partial', review)
        self.assertIn('footnotes.xml', review)
        self.assertIn('no rendered pages', review)
        self.assertIn('claimed_ref', (self.root / 'audit/evidence-audit.csv').read_text())

    def test_quote_only_in_notes_is_not_borrowed_for_body_ref(self):
        self.write_source(word_document(self.body, [('word/endnotes.xml', paragraph('Notes only.'))]))
        self.evidence()['quote'] = 'Notes only.'
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'not_found')

    def test_corrupt_docx_remains_source_unreadable(self):
        self.write_source(b'not a valid Word ZIP')
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'source_unreadable')
        self.assertEqual(self.target(report)['reader_status'], 'read_error')

    def test_docx_existing_office_limit_is_not_bypassed(self):
        self.write_source(word_document(self.body, [('unused/' + str(i), b'x') for i in range(201)]))
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'source_unreadable')
        self.assertIn('max_files', self.target(report)['detail'])

    def test_docx_ref_cannot_certify_plain_text_source(self):
        self.source = self.root / 'paper.txt'
        self.write_source(b'Known record.')
        result, report = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.target(report)['status'], 'unsupported_ref')

    def test_ref_shape_indices_and_bool_are_validated(self):
        invalid = [None, [], 'T1', {}, {'kind': 'other', 'body_child_index': 1},
                   {'kind': 'docx_block'}, {'kind': 'docx_block', 'body_child_index': 1, 'page': 1},
                   {'kind': 'docx_cell', 'table': 1, 'row': 1, 'cell': 1}]
        for index in (True, False, 0, -1, 1.5, '1', None):
            invalid.append({'kind': 'docx_block', 'body_child_index': index})
            for key in ('table', 'row', 'physical_cell'):
                ref = {'kind': 'docx_cell', 'table': 1, 'row': 1, 'physical_cell': 1}
                ref[key] = index
                invalid.append(ref)
        for ref in invalid:
            with self.subTest(ref=ref):
                self.evidence()['ref'] = ref
                self.path.write_text(json.dumps(self.data))
                result = self.run_cli('validate', self.path)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('evidence ref', result.stderr)


if __name__ == '__main__':
    unittest.main()
