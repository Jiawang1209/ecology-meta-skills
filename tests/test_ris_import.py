"""Handwritten contract tests for bounded search RIS recipe/1 (stdlib only).

Public API frozen before production: parse_ris(raw, *, limits=None); import_ris(
protocol_path, query_id, source_path, out, *, searched_at=None, reported_hits=None); validate(directory, expected_sha256=None). CLI: import --protocol
FILE --query-id ID --source FILE --out NEWDIR [--searched-at UTC]
[--reported-hits INT]; validate DIR [--expected-sha256 SHA].

Closed records: schema_version/source_sha256/bom_span/separators/occurrences;
imported records additionally query_id. Occurrences retain control proofs,
byte/line spans, ordered entries/segments, padding, derived views and issues.
Capture: search-ris-capture/1, manual_export, imported_at (not searched_at),
protocol/source/records pins, query_id, searched_at, reported_hits,
occurrence_count, coverage, human_reviewed, analysis_ready, limitations, files.
"""
import contextlib
import datetime
import io
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
TINY = b'TY  - JOUR\r\nTI  - \xce\xb1\r\nER  - \r\n'
# Official Zotero translators c7551c1a4d5b9623273119c7fbadf8735731dc92 RIS.js
# embedded regression INPUT (not an application-created export), retained exactly.
# Decoded input SHA256 cab54d8d77e130347ff66cd4a7375893b048cdc2180732776dd87623cc580e43.
UPSTREAM_INPUT = b'TY  - JOUR\nA1  - Baldwin,S.A.\nA1  - Fugaccia,I.\nA1  - Brown,D.R.\nA1  - Brown,L.V.\nA1  - Scheff,S.W.\nT1  - Blood-brain barrier breach following\ncortical contusion in the rat\nJO  - J.Neurosurg.\nY1  - 1996\nVL  - 85\nSP  - 476\nEP  - 481\nRP  - Not In File\nKW  - cortical contusion\nKW  - blood-brain barrier\nKW  - horseradish peroxidase\nKW  - head trauma\nKW  - hippocampus\nKW  - rat\nN2  - Adult Fisher 344 rats were subjected to a unilateral impact to the dorsal cortex above the hippocampus at 3.5 m/sec with a 2 mm cortical depression. This caused severe cortical damage and neuronal loss in hippocampus subfields CA1, CA3 and hilus. Breakdown of the blood-brain barrier (BBB) was assessed by injecting the protein horseradish peroxidase (HRP) 5 minutes prior to or at various times following injury (5 minutes, 1, 2, 6, 12 hours, 1, 2, 5, and 10 days). Animals were killed 1 hour after HRP injection and brain sections were reacted with diaminobenzidine to visualize extravascular accumulation of the protein. Maximum staining occurred in animals injected with HRP 5 minutes prior to or 5 minutes after cortical contusion. Staining at these time points was observed in the ipsilateral hippocampus. Some modest staining occurred in the dorsal contralateral cortex near the superior sagittal sinus. Cortical HRP stain gradually decreased at increasing time intervals postinjury. By 10 days, no HRP stain was observed in any area of the brain. In the ipsilateral hippocampus, HRP stain was absent by 3 hours postinjury and remained so at the 6- and 12- hour time points. Surprisingly, HRP stain was again observed in the ipsilateral hippocampus 1 and 2 days following cortical contusion, indicating a biphasic opening of the BBB following head trauma and a possible second wave of secondary brain damage days after the contusion injury. These data indicate regions not initially destroyed by cortical impact, but evidencing BBB breach, may be accessible to neurotrophic factors administered intravenously both immediately and days after brain trauma.\nER  - '


def source_record(fields, newline='\n'):
    return ('TY  - JOUR' + newline + fields + newline + 'ER  - ' + newline).encode('utf-8')


def decoded(path):
    return json.loads(path.read_bytes())


class MissingRecipeTest(unittest.TestCase):
    def test_000_new_recipe_exists_before_import(self):
        for name in ('ris_parser.py', 'ris_contract.py', 'ris_import.py'):
            self.assertTrue((SCRIPTS / name).is_file(), 'missing new RIS recipe: ' + name)


class RISAPIMixin:
    @classmethod
    def setUpClass(cls):
        # Meaningful absent-recipe RED precedes imports; never collection-only error.
        for name in ('ris_parser.py', 'ris_contract.py', 'ris_import.py'):
            if not (SCRIPTS / name).is_file():
                raise AssertionError('missing new RIS recipe: ' + name)
        sys.path.insert(0, str(SCRIPTS))
        cls.parser = importlib.import_module('ris_parser')
        cls.contract = importlib.import_module('ris_contract')
        cls.importer = importlib.import_module('ris_import')
        cls.legacy = importlib.import_module('search_records')
        cls.Error = importlib.import_module('search_contract').ContractError

    def parse(self, raw, **limits):
        return self.parser.parse_ris(raw, limits=limits or None)

    def one(self, fields):
        return self.parse(source_record(fields))['occurrences'][0]


@unittest.skipUnless(all((SCRIPTS / n).is_file() for n in ('ris_parser.py', 'ris_contract.py', 'ris_import.py')), 'recipe absent; missing-recipe assertion is the RED')
class RISRecipeTests(RISAPIMixin, unittest.TestCase):
    def test_handwritten_crlf_multibyte_and_bom_spans(self):
        self.assertEqual(len(TINY), 30)
        result = self.parse(TINY)
        self.assertEqual(set(result), {'schema_version', 'source_sha256', 'bom_span', 'separators', 'occurrences'})
        self.assertEqual(result['schema_version'], 'search-ris-records/1')
        self.assertEqual(result['source_sha256'], hashlib.sha256(TINY).hexdigest())
        self.assertIsNone(result['bom_span'])
        rec = result['occurrences'][0]
        self.assertEqual(rec['byte_span'], [0, 30])
        self.assertEqual(rec['line_span'], [1, 3])
        self.assertEqual(rec['controls']['ty']['line_span'], [0, 12])
        self.assertEqual(rec['controls']['er']['line_span'], [22, 30])
        seg = rec['entries'][0]['segments'][0]
        self.assertEqual(seg, {'line': 2, 'line_span': [12, 22], 'content_span': [12, 20],
                               'value_span': [18, 20], 'prefix': 'TI  - ', 'terminator': '\r\n', 'text': 'α'})
        self.assertEqual(rec['derived']['title'], {'value': 'α', 'entry_indexes': [0]})
        bom = self.parse(b'\xef\xbb\xbf' + TINY)
        self.assertEqual(bom['bom_span'], [0, 3])
        self.assertEqual(bom['occurrences'][0]['byte_span'], [3, 33])
        self.assertEqual(bom['occurrences'][0]['controls']['ty']['line_span'], [0, 15])
        self.assertEqual(bom['occurrences'][0]['controls']['ty']['content_span'], [3, 13])
        self.assertEqual(bom['occurrences'][0]['entries'][0]['segments'][0]['value_span'], [21, 23])
        self.assertNotEqual(rec['occurrence_id'], bom['occurrences'][0]['occurrence_id'])

    def test_pinned_upstream_regression_input_unindented_title(self):
        self.assertEqual(len(UPSTREAM_INPUT), 2050)
        self.assertEqual(hashlib.sha256(UPSTREAM_INPUT).hexdigest(), 'cab54d8d77e130347ff66cd4a7375893b048cdc2180732776dd87623cc580e43')
        result = self.parse(UPSTREAM_INPUT)
        self.assertEqual(len(result['occurrences']), 1)
        first = result['occurrences'][0]
        title = [e for e in first['entries'] if e['tag'] == 'T1'][0]
        self.assertEqual([s['line'] for s in title['segments']], [7, 8])
        self.assertEqual(title['segments'][1]['prefix'], '')
        self.assertTrue(title['segments'][1]['text'])
        self.assertEqual(title['joined_value'], 'Blood-brain barrier breach following\ncortical contusion in the rat')
        self.assertEqual(first['derived']['authors'][0], {'entry_index': 0, 'value': 'Baldwin,S.A.'})
        self.assertEqual(first['derived']['dates'][0], {'entry_index': 7, 'tag': 'Y1', 'raw': '1996', 'parsed': {'year': 1996, 'month': None, 'day': None, 'precision': 'year'}, 'part': None, 'issues': []})

    def test_line_terminators_and_lossless_continuations(self):
        raw = b'\n \t\rTY - JOUR\r\n\t\rTI  - Head\nunindented\r  wrapped\r\n\n\t \rZZ - literal\\ntext\nplain\rER -\n\r\n'
        result = self.parse(raw)
        rec = result['occurrences'][0]
        self.assertEqual(rec['entries'][0]['joined_value'], 'Head\nunindented\n  wrapped\n\n\t ')
        self.assertEqual(rec['entries'][1]['joined_value'], 'literal\\ntext\nplain')
        self.assertEqual([s['text'] for s in rec['entries'][0]['segments']], ['Head', 'unindented', '  wrapped', '', '\t '])
        self.assertEqual([s['terminator'] for s in rec['entries'][0]['segments']], ['\n', '\r', '\r\n', '\n', '\r'])
        spans = result['separators'] + rec['padding'] + list(rec['controls'].values())
        spans += [s for e in rec['entries'] for s in e['segments']]
        spans.sort(key=lambda s: s['line_span'][0])
        self.assertEqual(spans[0]['line_span'][0], 0)
        self.assertEqual(spans[-1]['line_span'][1], len(raw))
        for left, right in zip(spans, spans[1:]):
            self.assertEqual(left['line_span'][1], right['line_span'][0])
        for segment in spans:
            lo, hi = segment['value_span']
            self.assertEqual(raw[lo:hi].decode('utf-8'), segment['text'])
        for tag in ('AB', 'N1', 'N2', 'RN', 'KW', 'ZZ'):
            with self.subTest(tag=tag):
                r = self.one(tag + '  - x\n\n \t\ntail')
                self.assertEqual(r['entries'][0]['joined_value'], 'x\n\n \t\ntail')

    def test_header_precedence_taglike_finite_rejection(self):
        accepted = ['X1 - x', 'A0  - x', 'ZZ -', 'ZZ - ', 'ZZ -  x']
        for line in accepted:
            with self.subTest(line=line):
                self.assertEqual(len(self.one(line)['entries']), 1)
        rejected = ['ti - x', '1A - x', 'TI   - x', 'TI\t- x', 'TI -x', ' TI - x',
                    '\tAU  - x', 'TY', 'ty discussion', 'ER\tbroken', 'er',
                    'we - prose', '1a\t \t - x', 'A1- x', 'TI                  -x']
        for line in rejected:
            with self.subTest(line=line), self.assertRaisesRegex(self.Error, r'line 3.*byte'):
                self.parse(source_record('TI  - title\n' + line))
        # Outside that finite ambiguity boundary, prose is a literal continuation.
        for line in ['T', 'TYdiscussion', 'we discuss - result', '123 text', 'ER: discussion']:
            with self.subTest(line=line):
                self.assertEqual(self.one('TI  - title\n' + line)['entries'][0]['joined_value'], 'title\n' + line)

    def test_framing_and_utf8_reject_without_recovery(self):
        cases = [b'', b'\n\t\n', b'ER  -\n', b'TI - title\n', b'TY - JOUR\n',
                 b'TY - JOUR\nTY - BOOK\nER -\n', b'TY - JOUR\nER - extra\n',
                 b'TY - JOUR\nprose\nER -\n', b'TY - JOUR\nER -\nprose',
                 b'TY - JOUR\nTI - \xff\nER -\n', b'TY - JOUR\nTI - \xef\xbb\xbf\nER -\n']
        for raw in cases:
            with self.subTest(raw=raw), self.assertRaises(self.Error):
                self.parse(raw)
        self.assertEqual(self.parse(b'TY -\nER -')['occurrences'][0]['type'], '')
        self.assertEqual(len(self.parse(b'TY - JOUR\nER -\nTY - BOOK\nER -')['occurrences']), 2)

    def test_total_cardinality_aliases_and_fixed_blank_set(self):
        cases = [('TI  - \nT1  - Real', None, [0, 1], 'repeated_singleton'),
                 ('TI  -  \t\nT1  - Real', None, [0, 1], 'repeated_singleton'),
                 ('TI  -  \t', None, [0], 'empty_singleton'),
                 ('TI  - \u00a0', None, [0], 'empty_singleton'),
                 ('TI  -  Real ', ' Real ', [0], None),
                 ('TI  - \u200b', '\u200b', [0], None)]
        for fields, value, indexes, code in cases:
            with self.subTest(fields=fields):
                rec = self.one(fields)
                self.assertEqual(rec['derived']['title'], {'value': value, 'entry_indexes': indexes})
                title_codes = [i['code'] for i in rec['issues'] if i.get('field') == 'title']
                self.assertEqual(title_codes, [code] if code else [])
        self.assertEqual(self.one('ZZ - x')['derived']['title'], {'value': None, 'entry_indexes': []})
        self.assertEqual(self.one('JO - Journal\nJF - Journal')['derived']['container']['value'], None)
        self.assertEqual(self.one('AB -\nN2 - real')['derived']['abstract']['value'], None)
        self.assertEqual(self.one('ID - x')['derived']['source_id']['value'], 'x')
        self.assertEqual(self.one('TI - \x1c')['derived']['title']['value'], '\x1c')
        blanks = '\t\n\v\f\r \u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000'
        self.assertTrue(self.parser.is_blank(blanks))
        self.assertFalse(self.parser.is_blank('\u200b'))

    def test_ordered_authors_keywords_languages_doi_unknowns(self):
        rec = self.one('AU - A, B; C\nA1 - A, B; C\nAU -\nKW - x;y\nKW -\nA2 - Editor\nA3 - Other\nLA - en\nLA - French\nLA -\nUR - https://example.test\nDO -\nDO - 10.1234/ABC\nZZ - ignored?')
        view = rec['derived']
        self.assertEqual(view['authors'], [{'entry_index': 0, 'value': 'A, B; C'}, {'entry_index': 1, 'value': 'A, B; C'}, {'entry_index': 2, 'value': ''}])
        self.assertEqual(view['keywords'], [{'entry_index': 3, 'value': 'x;y'}, {'entry_index': 4, 'value': ''}])
        self.assertEqual(view['languages'], [{'entry_index': 7, 'value': 'en'}, {'entry_index': 8, 'value': 'French'}, {'entry_index': 9, 'value': ''}])
        self.assertEqual(view['doi']['value'], None)
        self.assertEqual(view['doi']['entry_indexes'], [11, 12])
        self.assertEqual(view['doi']['entries'], [{'entry_index': 11, 'raw': '', 'normalized': None, 'issues': ['missing']}, {'entry_index': 12, 'raw': '10.1234/ABC', 'normalized': '10.1234/abc', 'issues': []}])
        self.assertIn({'code': 'uninterpreted_tag', 'entry_index': 13}, rec['issues'])
        self.assertIn({'code': 'unmapped_language_declaration', 'entry_index': 7}, rec['issues'])
        self.assertIn({'code': 'empty_language', 'entry_index': 9}, rec['issues'])
        self.assertEqual(self.one('DO - https://doi.org/10.1234/ABC')['derived']['doi']['value'], '10.1234/abc')
        self.assertIsNone(self.one('DO - 10.1234/a 10.5678/b')['derived']['doi']['value'])
        self.assertIsNone(self.one('UR - https://doi.org/10.1234/abc')['derived']['doi']['value'])

    def test_handwritten_date_matrix(self):
        year = {'year': 2020, 'month': None, 'day': None, 'precision': 'year'}
        month = {'year': 2020, 'month': 3, 'day': None, 'precision': 'month'}
        day = {'year': 2020, 'month': 3, 'day': 4, 'precision': 'day'}
        leap = {'year': 2020, 'month': 2, 'day': 29, 'precision': 'day'}
        cases = [('2020', year, None, []), ('2020/', year, None, []), ('2020//', year, None, []),
                 ('2020///', year, '', []), ('2020/03', month, None, []), ('2020/03/', month, None, []),
                 ('2020/03//', month, '', []), ('2020/03/04', day, None, []), ('2020/03/04/', day, '', []),
                 ('2020-03-04', day, None, []), ('2020//04/', None, '', ['day_without_month']),
                 ('2020/3/04/', None, '', ['invalid_date_shape']), ('20/03/04/', None, '', ['invalid_date_shape']),
                 (' 2020', None, None, ['invalid_date_shape']), ('2020/03/04 ', None, None, ['invalid_date_shape']),
                 ('0000/01/01/', None, '', ['invalid_calendar_date']), ('2020/00/01/', None, '', ['invalid_calendar_date']),
                 ('2019/02/29/', None, '', ['invalid_calendar_date']), ('2020/02/29/', leap, '', []),
                 ('2020/03/04/ ', day, ' ', ['whitespace_date_part']),
                 ('2020/03/04/Spring', day, 'Spring', ['uninterpreted_date_part']),
                 ('2020/03/04/early/late', day, 'early/late', ['uninterpreted_date_part']),
                 ('2020///Spring', year, 'Spring', ['uninterpreted_date_part'])]
        for tag in ['PY', 'Y1', 'DA', 'Y2']:
            for literal, parsed, part, issues in cases:
                with self.subTest(tag=tag, literal=literal):
                    date = self.one(tag + ' - ' + literal)['derived']['dates'][0]
                    self.assertEqual(date, {'entry_index': 0, 'tag': tag, 'raw': literal,
                                            'parsed': parsed, 'part': part, 'issues': issues})

    def test_many_empty_continuations_are_preserved_and_charged(self):
        raw = b'TY - J\nAB - x\n' + b'\n' * 5000 + b'ER -\n'
        result = self.parse(raw, max_field_chars=5001, max_lines=5003)
        entry = result['occurrences'][0]['entries'][0]
        self.assertEqual(len(entry['segments']), 5001)
        self.assertEqual(entry['joined_value'], 'x' + '\n' * 5000)
        with self.assertRaisesRegex(self.Error, 'field.*limit'):
            self.parse(raw, max_field_chars=5000)
        with self.assertRaisesRegex(self.Error, 'line.*limit'):
            self.parse(raw, max_lines=5002)

    def test_each_budget_boundary_including_controls_padding_and_repeats(self):
        self.parse(TINY, max_import_bytes=30, max_import_records=1, max_field_chars=4,
                   max_line_bytes=12, max_lines=3, max_entries=1, max_entries_per_record=1)
        self.parse(b'TY - J\nTI - \xce\xb1\nER -', max_field_chars=1)
        cases = [(TINY, {'max_import_bytes': 29}), (TINY, {'max_line_bytes': 11}),
                 (TINY, {'max_lines': 2}), (source_record('TI - xx'), {'max_field_chars': 1}),
                 (TINY + TINY, {'max_import_records': 1}),
                 (source_record('TI - x\nTI - x'), {'max_entries': 1}),
                 (source_record('TI - x\nTI - x'), {'max_entries_per_record': 1}),
                 (source_record('TI - x\n\n'), {'max_lines': 4}),
                 (source_record('TI - x\ny'), {'max_field_chars': 2})]
        for raw, limits in cases:
            with self.subTest(limits=limits), self.assertRaisesRegex(self.Error, 'limit'):
                self.parse(raw, **limits)
        for limits in [{'max_import_records': True}, {'max_lines': 1.0}, {'max_entries': '1'}, {'bogus': 1}]:
            with self.subTest(limits=limits), self.assertRaises(self.Error):
                self.parse(TINY, **limits)
        with self.assertRaisesRegex(self.Error, 'JSON.*limit'):
            self.contract.bounded_json({'x': 'α' * 50}, 40)


@unittest.skipUnless(all((SCRIPTS / n).is_file() for n in ('ris_parser.py', 'ris_contract.py', 'ris_import.py')), 'recipe absent; missing-recipe assertion is the RED')
class RISCaptureTests(RISAPIMixin, unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.protocol = self.base / 'input-protocol.json'
        self.protocol.write_bytes((ROOT / 'examples/search-records/protocol.json').read_bytes())
        self.query = decoded(self.protocol)['queries'][0]['query_id']
        self.source = self.base / 'original.ris'
        self.source.write_bytes(TINY)
        self.out = self.base / 'capture'

    def create(self, **options):
        return self.importer.import_ris(self.protocol, self.query, self.source, self.out,
                                       **options)

    def repin(self):
        capture = decoded(self.out / 'capture.json')
        data = (self.out / 'records.json').read_bytes()
        pin = {'path': 'records.json', 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
        capture['records'] = pin
        capture['files'][2] = pin
        (self.out / 'capture.json').write_bytes(self.contract.bounded_json(capture))

    def test_record_forgeries_cover_doi_dates_controls_padding_and_source_pin(self):
        self.source.write_bytes(b'\xef\xbb\xbfTY - JOUR\n \t\nTI - title\nDO - DOI:10.1234/ABC\nPY - 2020/03/04/Spring\nER -\n\n')
        self.create()
        original = (self.out / 'records.json').read_bytes()
        original_capture = (self.out / 'capture.json').read_bytes()
        changes = [lambda r: r['occurrences'][0]['derived']['doi']['entries'][0].__setitem__('normalized', '10.1234/forged'),
                   lambda r: r['occurrences'][0]['derived']['dates'][0]['parsed'].__setitem__('day', 5),
                   lambda r: r['occurrences'][0]['controls']['ty'].__setitem__('prefix', 'TY - forged'),
                   lambda r: r['occurrences'][0]['padding'][0].__setitem__('text', ''),
                   lambda r: r.__setitem__('bom_span', [False, 3]),
                   lambda r: r['separators'][0]['line_span'].__setitem__(1, 99),
                   lambda r: r.__setitem__('source_sha256', '0' * 64)]
        for change in changes:
            value = json.loads(original)
            change(value)
            (self.out / 'records.json').write_bytes(self.contract.bounded_json(value))
            (self.out / 'capture.json').write_bytes(original_capture)
            self.repin()
            with self.subTest(change=change), self.assertRaisesRegex(self.Error, 'semantic replay'):
                self.importer.validate(self.out)

    def test_capture_closed_typed_manual_unknown_and_replay(self):
        before = datetime.datetime.now(datetime.timezone.utc)
        receipt = self.create()
        after = datetime.datetime.now(datetime.timezone.utc)
        self.assertEqual(receipt, {'path': 'capture.json', 'sha256': hashlib.sha256((self.out / 'capture.json').read_bytes()).hexdigest(), 'bytes': (self.out / 'capture.json').stat().st_size})
        self.assertEqual({p.relative_to(self.out).as_posix() for p in self.out.rglob('*')}, {'protocol.json', 'raw', 'raw/export.ris', 'records.json', 'capture.json'})
        capture = decoded(self.out / 'capture.json')
        self.assertEqual(set(capture), {'schema_version', 'kind', 'protocol', 'source', 'records', 'query_id', 'imported_at', 'searched_at', 'reported_hits', 'occurrence_count', 'coverage', 'human_reviewed', 'analysis_ready', 'limitations', 'files'})
        self.assertEqual(capture['schema_version'], 'search-ris-capture/1')
        self.assertRegex(capture['imported_at'], r'^\d{4}-\d{2}-\d{2}T')
        imported = datetime.datetime.fromisoformat(capture['imported_at'])
        self.assertLessEqual(before, imported)
        self.assertLessEqual(imported, after)
        self.assertEqual(capture['searched_at'], {'status': 'unknown', 'value': None})
        self.assertIsNone(capture['reported_hits'])
        self.assertEqual(capture['kind'], 'manual_export')
        self.assertEqual(capture['coverage'], 'manual_export_unknown')
        self.assertIs(capture['human_reviewed'], False)
        self.assertIs(capture['analysis_ready'], False)
        self.assertEqual((self.out / 'raw/export.ris').read_bytes(), TINY)
        self.assertEqual((self.out / 'protocol.json').read_bytes(), self.protocol.read_bytes())
        self.assertTrue(self.importer.validate(self.out, receipt['sha256'])['valid'])
        self.assertEqual([p['path'] for p in capture['files']], ['protocol.json', 'raw/export.ris', 'records.json'])
        old_records = (self.out / 'records.json').read_bytes()
        second = self.base / 'second'
        self.importer.import_ris(self.protocol, self.query, self.source, second)
        self.assertEqual((second / 'records.json').read_bytes(), old_records)
        with self.assertRaisesRegex(self.Error, 'already exists'):
            self.create()
        with self.assertRaisesRegex(self.Error, 'external receipt'):
            self.importer.validate(self.out, '0' * 64)

    def test_known_search_and_epmc_declaration_still_manual(self):
        value = decoded(self.protocol)
        value['queries'][0]['provider'] = 'europe_pmc'
        self.protocol.write_text(json.dumps(value), encoding='utf-8')
        self.create(searched_at='2026-01-01T00:00:00Z', reported_hits=3)
        capture = decoded(self.out / 'capture.json')
        self.assertEqual(capture['searched_at'], {'status': 'known', 'value': '2026-01-01T00:00:00Z'})
        self.assertEqual(capture['reported_hits'], 3)
        self.assertEqual(capture['kind'], 'manual_export')
        self.assertRegex(capture['imported_at'], r'^\d{4}-\d{2}-\d{2}T')

    def test_bad_options_and_protocol_limits_precede_reservation(self):
        for option in [{'reported_hits': True}, {'reported_hits': 1.0}, {'reported_hits': '1'},
                       {'searched_at': '2020'}]:
            with self.subTest(option=option), self.assertRaises(self.Error):
                self.create(**option)
            self.assertFalse(self.out.exists())
        value = decoded(self.protocol)
        value['resource_policy']['max_import_bytes'] = 29
        self.protocol.write_text(json.dumps(value), encoding='utf-8')
        with self.assertRaises(self.Error):
            self.create()
        self.assertFalse(self.out.exists())
        value['resource_policy']['max_import_bytes'] = 100
        value['resource_policy']['max_field_chars'] = 1
        self.protocol.write_text(json.dumps(value), encoding='utf-8')
        self.source.write_bytes(source_record('TI - ab'))
        with self.assertRaises(self.Error):
            self.create()
        self.assertFalse(self.out.exists())

    def test_repinned_record_forgeries_rejected_including_numeric_aliases(self):
        changes = [lambda r: r['occurrences'][0]['byte_span'].__setitem__(0, False),
                   lambda r: r['occurrences'][0]['line_span'].__setitem__(0, 1.0),
                   lambda r: r['occurrences'][0]['entries'][0]['segments'][0]['value_span'].__setitem__(0, '18'),
                   lambda r: r['occurrences'][0]['issues'].append({'code': 'invented'}),
                   lambda r: r['occurrences'][0]['derived']['title'].__setitem__('value', 'corrected'),
                   lambda r: r.__setitem__('extra', 1),
                   lambda r: r['occurrences'][0].pop('controls')]
        self.create()
        original = (self.out / 'records.json').read_bytes()
        original_capture = (self.out / 'capture.json').read_bytes()
        for change in changes:
            value = json.loads(original)
            change(value)
            (self.out / 'records.json').write_bytes(self.contract.bounded_json(value))
            (self.out / 'capture.json').write_bytes(original_capture)
            self.repin()
            with self.subTest(change=change), self.assertRaisesRegex(self.Error, 'semantic replay'):
                self.importer.validate(self.out)
        (self.out / 'records.json').write_bytes(original)
        (self.out / 'capture.json').write_bytes(original_capture)
        self.assertTrue(self.importer.validate(self.out)['valid'])

    def test_reformatted_repinned_derived_records_reject_canonical_encoding(self):
        self.create()
        path = self.out / 'records.json'
        original = path.read_bytes()
        original_capture = (self.out / 'capture.json').read_bytes()
        alternative = json.dumps(json.loads(original), ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        self.assertNotEqual(original, alternative)
        self.assertEqual(json.loads(original), json.loads(alternative))
        path.write_bytes(alternative)
        self.repin()
        with self.assertRaisesRegex(self.Error, 'canonical'):
            self.importer.validate(self.out)
        path.write_bytes(original)
        (self.out / 'capture.json').write_bytes(original_capture)
        self.assertTrue(self.importer.validate(self.out)['valid'])

    def test_capture_forgeries_are_closed_and_strictly_typed(self):
        self.create()
        original = (self.out / 'capture.json').read_bytes()
        patches = [('occurrence_count', True), ('occurrence_count', 1.0), ('occurrence_count', '1'), ('reported_hits', 1.0), ('human_reviewed', 0),
                   ('analysis_ready', 0), ('imported_at', None), ('kind', 'europe_pmc'),
                   ('extra', 1), ('limitations', []), ('searched_at', {'status': 'unknown', 'value': ''})]
        for key, value in patches:
            capture = json.loads(original)
            capture[key] = value
            (self.out / 'capture.json').write_bytes(self.contract.bounded_json(capture))
            with self.subTest(key=key), self.assertRaises(self.Error):
                self.importer.validate(self.out)
        (self.out / 'capture.json').write_bytes(original)

    def test_extra_missing_symlink_and_special_entries_rejected(self):
        self.create()
        extra = self.out / 'extra'
        extra.write_bytes(b'x')
        with self.assertRaises(self.Error):
            self.importer.validate(self.out)
        extra.unlink()
        extra.symlink_to(self.source)
        with self.assertRaises(self.Error):
            self.importer.validate(self.out)
        extra.unlink()
        if hasattr(os, 'mkfifo'):
            os.mkfifo(extra)
            with self.assertRaises(self.Error):
                self.importer.validate(self.out)
            extra.unlink()
        data = (self.out / 'records.json').read_bytes()
        (self.out / 'records.json').unlink()
        with self.assertRaises(self.Error):
            self.importer.validate(self.out)
        (self.out / 'records.json').write_bytes(data)
        linked = self.base / 'linked.ris'
        linked.symlink_to(self.source)
        with self.assertRaises(self.Error):
            self.importer.import_ris(self.protocol, self.query, linked, self.base / 'new')

    def test_each_real_write_partial_failure_cleans_only_owned_directory(self):
        original_open = Path.open
        inputs = {p: p.read_bytes() for p in (self.protocol, self.source)}
        sentinel = self.base / 'sentinel'
        sentinel.write_bytes(b'keep')
        for relative in ['protocol.json', 'raw/export.ris', 'records.json', 'capture.json']:
            touched = []
            class Partial:
                def __init__(inner, handle):
                    inner.handle = handle
                def __enter__(inner):
                    return inner
                def __exit__(inner, *args):
                    inner.handle.close()
                def write(inner, data):
                    inner.handle.write(data[:7])
                    touched.append(relative)
                    raise OSError('injected partial write ' + relative)
            def fault(path, mode='r', *args, **kwargs):
                handle = original_open(path, mode, *args, **kwargs)
                if mode == 'xb' and path == self.out / relative:
                    return Partial(handle)
                return handle
            with self.subTest(payload=relative), mock.patch.object(Path, 'open', fault):
                with self.assertRaisesRegex(self.Error, 'injected partial write'):
                    self.create()
            self.assertEqual(touched, [relative])
            self.assertFalse(self.out.exists())
            for path, data in inputs.items():
                self.assertEqual(path.read_bytes(), data)
            self.assertEqual(sentinel.read_bytes(), b'keep')

    def test_refused_reservation_never_cleans_and_cleanup_error_retains_original(self):
        self.out.mkdir()
        (self.out / 'sentinel').write_bytes(b'old')
        with mock.patch.object(self.importer.shutil, 'rmtree', side_effect=AssertionError('must not cleanup')):
            with self.assertRaisesRegex(self.Error, 'already exists'):
                self.create()
        self.assertEqual((self.out / 'sentinel').read_bytes(), b'old')
        other = self.base / 'residual'
        original_open = Path.open
        class Broken:
            def __init__(inner, handle):
                inner.handle = handle
            def __enter__(inner):
                return inner
            def __exit__(inner, *args):
                inner.handle.close()
            def write(inner, data):
                inner.handle.write(data[:5])
                raise OSError('original failure')
        def fault(path, mode='r', *args, **kwargs):
            handle = original_open(path, mode, *args, **kwargs)
            return Broken(handle) if mode == 'xb' and path == other / 'capture.json' else handle
        with mock.patch.object(Path, 'open', fault), mock.patch.object(self.importer.shutil, 'rmtree', side_effect=OSError('cleanup failure')):
            with self.assertRaisesRegex(self.Error, r'original failure.*cleanup failure.*residual'):
                self.importer.import_ris(self.protocol, self.query, self.source, other)
        self.assertTrue((other / 'capture.json').exists())
        self.assertEqual((self.out / 'sentinel').read_bytes(), b'old')

    def test_source_over_byte_cap_has_no_prefix_sha_and_short_write_is_failure(self):
        value = decoded(self.protocol)
        value['resource_policy']['max_import_bytes'] = 29
        self.protocol.write_text(json.dumps(value), encoding='utf-8')
        with self.assertRaises(self.Error) as caught:
            self.create()
        self.assertRegex(str(caught.exception), r'RIS line 1 byte 0:.*byte limit')
        self.assertNotIn(hashlib.sha256(TINY[:29]).hexdigest(), str(caught.exception))
        self.assertFalse(self.out.exists())
        value['resource_policy']['max_import_bytes'] = 100
        self.protocol.write_text(json.dumps(value), encoding='utf-8')
        original_open = Path.open
        class Short:
            def __init__(inner, handle):
                inner.handle = handle
            def __enter__(inner):
                return inner
            def __exit__(inner, *args):
                inner.handle.close()
            def write(inner, data):
                return inner.handle.write(data[:3])
        def fault(path, mode='r', *args, **kwargs):
            handle = original_open(path, mode, *args, **kwargs)
            return Short(handle) if mode == 'xb' and path == self.out / 'records.json' else handle
        with mock.patch.object(Path, 'open', fault), self.assertRaisesRegex(self.Error, 'short payload write'):
            self.create()
        self.assertFalse(self.out.exists())

    def test_cli_cleanup_failure_retains_both_long_errors_and_residual(self):
        original_open = Path.open
        class Broken:
            def __init__(inner, handle):
                inner.handle = handle
            def __enter__(inner):
                return inner
            def __exit__(inner, *args):
                inner.handle.close()
            def write(inner, data):
                inner.handle.write(data[:5])
                raise OSError('original failure ' + 'x' * 2000)
        def fault(path, mode='r', *args, **kwargs):
            handle = original_open(path, mode, *args, **kwargs)
            return Broken(handle) if mode == 'xb' and path == self.out / 'capture.json' else handle
        stdout, stderr = io.StringIO(), io.StringIO()
        argv = ['import', '--protocol', str(self.protocol), '--query-id', self.query,
                '--source', str(self.source), '--out', str(self.out)]
        with mock.patch.object(Path, 'open', fault), mock.patch.object(self.importer.shutil, 'rmtree', side_effect=OSError('cleanup failure ' + 'y' * 2000)), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = self.importer.main(argv)
        self.assertEqual(result, 2)
        self.assertEqual(stdout.getvalue(), '')
        self.assertIn('original failure', stderr.getvalue())
        self.assertIn('cleanup failure', stderr.getvalue())
        self.assertIn('residual output', stderr.getvalue())
        self.assertIn(str(self.out), stderr.getvalue())
        self.assertLess(len(stderr.getvalue()), 1608)
        self.assertTrue((self.out / 'capture.json').exists())

    def test_json_budget_precedes_output_reservation_and_actual_bounded_read(self):
        with mock.patch.object(self.contract, 'RECORDS_MAX_BYTES', 100):
            with self.assertRaisesRegex(self.Error, 'JSON.*limit'):
                self.create()
        self.assertFalse(self.out.exists())
        original_open = Path.open
        sizes = []
        class ReadSpy:
            def __init__(inner, handle):
                inner.handle = handle
            def __enter__(inner):
                return inner
            def __exit__(inner, *args):
                inner.handle.close()
            def read(inner, size=-1):
                sizes.append(size)
                return inner.handle.read(size)
        def spy(path, mode='r', *args, **kwargs):
            handle = original_open(path, mode, *args, **kwargs)
            return ReadSpy(handle) if mode == 'rb' and path == self.source else handle
        with mock.patch.object(Path, 'open', spy):
            self.create()
        self.assertEqual(sizes, [decoded(self.protocol)['resource_policy']['max_import_bytes'] + 1])

    def test_cli_contract_help_success_and_bounded_error(self):
        script = str(SCRIPTS / 'ris_import.py')
        help_result = subprocess.run([sys.executable, '-B', '-S', script, 'import', '--help'], capture_output=True)
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn(b'--searched-at', help_result.stdout)
        command = [sys.executable, '-B', '-S', script, 'import', '--protocol', str(self.protocol), '--query-id', self.query,
                   '--source', str(self.source), '--out', str(self.out)]
        result = subprocess.run(command, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)
        check = subprocess.run([sys.executable, '-B', '-S', script, 'validate', str(self.out), '--expected-sha256', receipt['sha256']], capture_output=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        self.source.write_bytes(b'TY - JOUR\nTI - title\nER broken\n')
        command[-1] = str(self.base / 'bad')
        bad = subprocess.run(command, capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, b'')
        self.assertIn(b'line 3', bad.stderr)
        self.assertLess(len(bad.stderr), 2048)
        self.assertFalse((self.base / 'bad').exists())


if __name__ == '__main__':
    unittest.main()
