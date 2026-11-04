"""Lossless delimited text and recorded backend budget replay."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import attachment_readers as readers
import content_inventory as inventory
import test_content_inventory as fixtures


class DelimitedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def read(self, body, *, format='csv', options=None, limits=None):
        from delimited_reader import read_delimited
        path = self.root/('input.'+format); path.write_bytes(body)
        return read_delimited(path, format=format, options=options, limits=limits)

    def contents(self, body=b'a,b\n001,NA\n'):
        registry = fixtures.ContentInventoryTests.registered(self, body, suffix='csv')
        return inventory.inventory(registry, self.root/'inventory')

    def test_actual_read_not_unsupported_and_backend_budget_is_separate(self):
        path=readers.read_contents(self.contents(),self.root/'reading',reading_version='1.1')
        data=json.loads(path.read_text()); document=data['documents'][0]
        self.assertEqual(document['status'],'read')
        self.assertEqual(data['format_readers']['csv'],'delimited@1.0')
        self.assertEqual(document['backend'],dict(reader='delimited',version='1.0'))
        self.assertEqual(document['records'][1]['cells'][0]['text'],'001')
        self.assertEqual(set(data['limits']),set(readers.DEFAULT_LIMITS))
        self.assertEqual(data['reader_limits']['delimited@1.0'],document['limits'])
        self.assertGreaterEqual(document['limits']['max_cells'],2202*62)
        self.assertTrue(readers.validate_readings(path)['validated'])

    def test_bom_quoted_newline_crlf_escaped_quotes_and_exact_spans(self):
        raw=b'\xef\xbb\xbfhead,value\r\n"a,b\r\nc","say ""yes"""\r\n'
        d=self.read(raw)
        self.assertEqual(d['status'],'read'); self.assertTrue(d['complete'])
        self.assertEqual(d['bom_bytes'],3)
        records=d['records']; self.assertEqual(len(records),2)
        self.assertEqual(records[1]['text'],'"a,b\r\nc","say ""yes"""')
        self.assertEqual([c['text'] for c in records[1]['cells']],['a,b\r\nc','say "yes"'])
        self.assertEqual(records[1]['physical_line_start'],2); self.assertEqual(records[1]['physical_line_end'],3)
        rebuilt=b'\xef\xbb\xbf'+b''.join(r['text'].encode()+r['terminator']['text'].encode() for r in records)
        self.assertEqual(rebuilt,raw)
        for record in records:
            a,b=record['raw_span']; self.assertEqual(raw[a:b].decode(),record['text'])
            for cell in record['cells']:
                a,b=cell['raw_span']; self.assertEqual(raw[a:b].decode(),cell['raw_text'])
                self.assertEqual(cell['locator']['kind'],'delimited_cell')
                self.assertEqual(cell['locator']['record'],record['record'])
        self.assertEqual(records[1]['cells'][0]['physical_line_end'],3)

    def test_empty_rows_width_duplicate_header_whitespace_and_no_coercion(self):
        d=self.read(b'id,id,last\n001,NA,0\n\n"",NaN, \nend,\n')
        self.assertEqual(len(d['records']),5)
        self.assertEqual(d['records'][2]['cells'],[])
        self.assertEqual([c['text'] for c in d['records'][1]['cells']],['001','NA','0'])
        self.assertEqual([c['text'] for c in d['records'][3]['cells']],['','NaN',' '])
        self.assertEqual([c['text'] for c in d['records'][4]['cells']],['end',''])
        self.assertTrue(d['complete']); self.assertEqual(d['status'],'read')
        self.assertTrue({'blank_record','record_width_mismatch','duplicate_first_record_text'} <= {w['code'] for w in d['warnings']})
        self.assertEqual(d['header_interpretation'],'not_performed')

    def test_empty_file_quoted_empty_final_empty_and_unterminated_final_line(self):
        self.assertEqual(self.read(b'')['records'],[])
        self.assertEqual(self.read(b'\xef\xbb\xbf')['records'],[])
        for raw,expected in [(b'\n',[[]]),(b'""',[['']]),(b',',[['','']]),(b'a\n',[['a']]),(b'a\n\n',[['a'],[]])]:
            with self.subTest(raw=raw):
                d=self.read(raw)
                self.assertEqual([[c['text'] for c in r['cells']] for r in d['records']],expected)

    def test_tsv_and_explicit_unicode_delimiter_preserve_formula_strings(self):
        for format,raw,options in [('tsv',b'a\tb\n=1+2\t@x\n',None),('csv','a；b\n+1；-2\n'.encode(),{'delimiter':'；'})]:
            d=self.read(raw,format=format,options=options)
            self.assertEqual(len(d['records'][1]['cells']),2)
            self.assertEqual(d['records'][1]['cells'][0]['text'],'=1+2' if format=='tsv' else '+1')

    def test_non_utf8_and_malformed_quotes_reject_every_partial_record(self):
        for raw,code in [(b'ok\n\xff','encoding_unsupported'),(b'ok\n"bad','malformed_quote'),(b'ok\na"b','malformed_quote'),(b'ok\n"a"x','malformed_quote'),(b'ok\n"a" ','malformed_quote')]:
            with self.subTest(raw=raw):
                d=self.read(raw)
                self.assertEqual(d['status'],'read_error');self.assertFalse(d['complete'])
                self.assertEqual(d['error']['code'],code);self.assertEqual(d['records'],[])

    def test_all_limits_reject_before_complete_and_csv_global_is_untouched(self):
        global_before=csv.field_size_limit()
        for limits,raw in [({'max_bytes':3},b'a,b\n'),({'max_records':1},b'a\nb\n'),({'max_cells':2},b'a,b,c'),({'max_field_bytes':3},b'abcd'),({'max_field_bytes':3},b'"ab"')]:
            d=self.read(raw,limits=limits)
            self.assertEqual(d['status'],'read_error');self.assertEqual(d['error']['code'],'limit_exceeded')
            self.assertFalse(d['complete']);self.assertEqual(d['records'],[])
        self.assertEqual(csv.field_size_limit(),global_before)
        self.assertEqual(self.read(b'abc',limits={'max_field_bytes':3})['status'],'read')

    def test_invalid_limits_options_are_rejected(self):
        for limits in [{'max_cells':True},{'max_cells':0},{'max_cells':10**20},{'unknown':1}]:
            with self.assertRaises(ValueError):self.read(b'a',limits=limits)
        for options in [{'delimiter':'"'},{'delimiter':'\n'},{'encoding':'latin-1'},{'unknown':1}]:
            with self.assertRaises(ValueError):self.read(b'a',options=options)

    def test_replay_rejects_source_options_spans_and_budget_changes_and_moves(self):
        path=readers.read_contents(self.contents(),self.root/'reading',reading_version='1.1',delimited_limits={'max_cells':200000})
        original=path.read_bytes()
        for change in [lambda d:d['reader_limits']['delimited@1.0'].update(max_cells=200001),lambda d:d['reader_options']['csv'].update(delimiter=';'),lambda d:d['documents'][0]['records'][0]['cells'][0]['raw_span'].__setitem__(0,1),lambda d:d['documents'][0]['source'].update(node_sha256='0'*64)]:
            data=json.loads(original);change(data);path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):readers.validate_readings(path)
        path.write_bytes(original)
        shutil.rmtree(self.root/'inventory');shutil.rmtree(self.root/'registry')
        shutil.move(path.parent,self.root/'moved')
        self.assertTrue(readers.validate_readings(self.root/'moved/readings.json')['validated'])

    def test_historical_d0_unimplemented_snapshot_keeps_old_exact_limits(self):
        from unittest.mock import patch
        old=dict(readers.FORMAT_READERS_11,csv='unimplemented@1.0',tsv='unimplemented@1.0',xlsx='unimplemented@1.0')
        with patch.object(readers,'FORMAT_READERS_11',old):
            path=readers.read_contents(self.contents(),self.root/'d0',reading_version='1.1')
        data=json.loads(path.read_text());self.assertNotIn('reader_limits',data)
        self.assertEqual(data['documents'][0]['status'],'unsupported')
        self.assertEqual(data['documents'][0]['limits'],readers.DEFAULT_LIMITS)
        self.assertTrue(readers.validate_readings(path)['validated'])

    def test_default_capacity_accepts_realistic_2202_by_62_shape(self):
        raw=((','.join(['001']*62)+'\n')*2202).encode()
        d=self.read(raw)
        self.assertEqual(d['status'],'read');self.assertEqual(len(d['records']),2202)
        self.assertEqual(sum(len(r['cells']) for r in d['records']),136524)

    def test_cli_limits_are_explicit_and_legacy_rejects_them(self):
        contents=self.contents();cli=SCRIPTS/'supplement_contents.py'
        command=[sys.executable,str(cli),'read',str(contents),'--out',str(self.root/'cli'),'--reading-version','1.1','--delimited-limits','{"max_cells":200000}']
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads((self.root/'cli/readings.json').read_text())
        self.assertEqual(data['reader_limits']['delimited@1.0']['max_cells'],200000)
        with self.assertRaises(ValueError):readers.read_contents(contents,self.root/'bad',delimited_limits={'max_cells':1})


if __name__=='__main__':unittest.main()
