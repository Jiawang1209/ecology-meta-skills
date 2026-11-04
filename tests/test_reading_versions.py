"""Versioned dispatch preserves old snapshots while new options stay explicit."""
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
import supplement_candidates as candidates
import test_attachment_readers as legacy
import test_content_inventory as fixtures
import test_xlsx_reader as xlsx_fixtures


class ReadingVersionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def contents(self):
        payload = fixtures.archive([
            ('table.docx', legacy.docx(legacy.para('exact source'))),
            ('data.csv', b'group,value\nA,001\n'),
            ('data.tsv', b'group\tvalue\nA\t2\n'),
            ('sheet.xlsx', xlsx_fixtures.workbook()),
        ])
        registry = fixtures.ContentInventoryTests.registered(self, payload)
        return inventory.inventory(registry, self.root/'inventory')

    def edit(self, path, change):
        data=json.loads(path.read_text()); change(data); path.write_text(json.dumps(data))

    def test_explicit_legacy_version_is_byte_identical_to_default_and_unsupported_stays_pinned(self):
        p=self.contents()
        default=readers.read_contents(p, self.root/'default')
        explicit=readers.read_contents(p, self.root/'explicit', reading_version='1.0')
        self.assertEqual(default.read_bytes(), explicit.read_bytes())
        data=json.loads(default.read_text())
        self.assertEqual(set(data['limits']), set(readers.DEFAULT_LIMITS))
        self.assertNotIn('reader_options', data); self.assertNotIn('format_readers', data)
        self.assertEqual([(d['format'],d['status']) for d in data['documents']],
                         [('zip','unsupported'),('docx','read'),('csv','unsupported'),('tsv','unsupported'),('xlsx','unsupported')])
        self.assertTrue(all(d['backend']['version']=='1.0' for d in data['documents']))
        self.assertTrue(readers.validate_readings(default)['validated'])

    def test_new_version_records_explicit_backend_options_and_moves_offline(self):
        p=self.contents()
        path=readers.read_contents(p,self.root/'new',reading_version='1.1',
                                  reader_options={'csv':{'delimiter':';'}})
        data=json.loads(path.read_text())
        self.assertEqual(data['reading_version'],'1.1')
        self.assertEqual(data['reader_options']['csv'],{'encoding':'utf-8-sig','delimiter':';'})
        self.assertEqual(data['reader_options']['tsv']['delimiter'],'\t')
        self.assertEqual(data['format_readers']['csv'],'delimited@1.0')
        self.assertEqual(data['documents'][2]['reader_options'],data['reader_options']['csv'])
        self.assertEqual(data['documents'][2]['backend'],{'reader':'delimited','version':'1.0'})
        self.assertEqual(data['documents'][1]['backend']['version'],'1.0')
        self.assertEqual(data['scientific_classification'],'not_performed')
        shutil.rmtree(self.root/'inventory');shutil.rmtree(self.root/'registry')
        moved=self.root/'moved';shutil.move(path.parent,moved)
        self.assertTrue(readers.validate_readings(moved/'readings.json')['validated'])

    def test_options_change_is_detected_without_replacing_document_snapshot(self):
        path=readers.read_contents(self.contents(),self.root/'new',reading_version='1.1')
        self.edit(path,lambda d:d['reader_options']['csv'].update(delimiter=';'))
        with self.assertRaisesRegex(ValueError,'replay'):
            readers.validate_readings(path)

    def test_unknown_version_and_options_are_rejected_before_publication(self):
        p=self.contents()
        cases=[dict(reading_version='2.0'),dict(reading_version=1.1),
               dict(reading_version='1.0',reader_options={'csv':{'delimiter':';'}}),
               dict(reading_version='1.1',reader_options={'unknown':{}}),
               dict(reading_version='1.1',reader_options={'csv':{'guess':True}}),
               dict(reading_version='1.1',reader_options={'csv':{'delimiter':'||'}}),
               dict(reading_version='1.1',reader_options={'csv':{'delimiter':'\n'}}),
               dict(reading_version='1.1',reader_options={'csv':{'encoding':'latin-1'}}),
               dict(reading_version='1.1',reader_options=[])]
        for i,options in enumerate(cases):
            with self.subTest(options=options):
                out=self.root/('rejected-'+str(i))
                with self.assertRaises(ValueError): readers.read_contents(p,out,**options)
                self.assertFalse(out.exists())

    def test_saved_version_options_and_backend_contract_cannot_be_unknown_or_incomplete(self):
        p=self.contents();path=readers.read_contents(p,self.root/'new',reading_version='1.1')
        original=path.read_bytes()
        changes=[lambda d:d.update(reading_version='2.0'),
                 lambda d:d.pop('reader_options'),
                 lambda d:d['reader_options'].pop('tsv'),
                 lambda d:d['reader_options']['csv'].update(guess=True),
                 lambda d:d['format_readers'].update(csv='future@999'),
                 lambda d:d['format_readers'].pop('xlsx'),
                 lambda d:d.update(format_readers=None),
                 lambda d:d['format_readers'].update(csv=[]),
                 lambda d:d['format_readers'].update(csv={}),
                 lambda d:d['documents'][2].update(reader_options={})]
        for change in changes:
            path.write_bytes(original);self.edit(path,change)
            with self.assertRaises(ValueError):readers.validate_readings(path)

    def test_legacy_candidate_cannot_silently_consume_new_reading_version(self):
        p=self.contents()
        path=readers.read_contents(p,self.root/'new',reading_version='1.1')
        with self.assertRaisesRegex(ValueError,'candidate 1.0.*reading 1.0'):
            candidates.init_candidates(path,self.root/'candidate')
        self.assertFalse((self.root/'candidate').exists())

    def test_cli_new_version_options_are_explicit_and_legacy_default_is_unchanged(self):
        p=self.contents();cli=SCRIPTS/'supplement_contents.py'
        command=[sys.executable,str(cli),'read',str(p),'--out',str(self.root/'new'),
                 '--reading-version','1.1','--reader-options',json.dumps({'csv':{'delimiter':';'}})]
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads((self.root/'new/readings.json').read_text())
        self.assertEqual(data['reading_version'],'1.1');self.assertEqual(data['reader_options']['csv']['delimiter'],';')
        result=subprocess.run([sys.executable,str(cli),'validate-readings',str(self.root/'new/readings.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        command[-1]='not-json';command[command.index('--out')+1]=str(self.root/'bad')
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertFalse((self.root/'bad').exists())


if __name__=='__main__':unittest.main()
