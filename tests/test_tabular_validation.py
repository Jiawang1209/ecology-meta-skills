"""Raw-format benchmark replay, not scientific accuracy or HTTP authentication."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'benchmarks'))
sys.path.insert(0, str(ROOT/'skills/ecology-meta-extraction/scripts'))
try:
    import validate_tabular_attachments as benchmark
except ImportError:
    benchmark = None
import delimited_reader
import xlsx_reader
from test_xlsx_reader import workbook


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


class TabularValidationTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(benchmark, 'D4 benchmark CLI is missing')
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root/'data.csv').write_bytes(b'head,value\r\n"a,b\r\nc",001\r\n')
        (self.root/'data.xlsx').write_bytes(workbook())
        (self.root/'evidence.txt').write_text('Historical receipt declaration; not authenticated HTTP.\n')
        self.manifest = dict(manifest_version='1.0', scope='raw_format', evidence=[self.pin('evidence.txt')], cases=[
            dict(id='csv', format='csv', classification='synthetic', source=self.pin('data.csv'),
                 reader_options=delimited_reader.reader_options('csv'), reader_limits=delimited_reader.reader_limits(),
                 targets=[dict(kind='delimited_cell', record=2, physical_cell=2)],
                 paper_doi=None, scientific_role='synthetic fixture'),
            dict(id='xlsx', format='xlsx', classification='synthetic', source=self.pin('data.xlsx'),
                 reader_options=xlsx_reader.reader_options(), reader_limits=xlsx_reader.reader_limits(),
                 targets=[dict(kind='xlsx_cell', sheet_id='42', cell='A1', value_source='stored_numeric'),
                          dict(kind='xlsx_cell', sheet_id='42', cell='B1', value_source='absent')],
                 paper_doi=None, scientific_role='synthetic fixture')])
        self.path = self.root/'manifest.json'; write(self.path, self.manifest)

    def pin(self, name):
        body = (self.root/name).read_bytes()
        return dict(path=name, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())

    def run_bundle(self):
        return benchmark.run_benchmark(self.path, self.root/'bundle')

    def test_recomputes_bytes_cells_features_and_actual_sheet_identity(self):
        result = json.loads(self.run_bundle().read_text())
        csv, xlsx = result['cases']
        self.assertEqual((csv['record_count'], csv['cell_count'], csv['quoted_multiline_records']), (2, 4, 1))
        self.assertEqual(csv['targets'][0]['physical_context']['cell']['raw_text'], '001')
        self.assertEqual(xlsx['sheet_identities'][0]['sheet_id'], '42')
        self.assertEqual(xlsx['targets'][0]['text'], '12')
        self.assertEqual(xlsx['targets'][1]['presence'], 'absent')
        self.assertFalse(result['analysis_ready']); self.assertFalse(result['human_gold'])
        self.assertEqual(result['gates']['primary_typed_summary'], 'pending')
        self.assertEqual(result['gates']['real_csv_xlsx_format_workflow'], 'pending')
        self.assertTrue(benchmark.validate_bundle(self.root/'bundle')['validated'])

    def test_real_and_synthetic_separate_and_move_never_accesses_original_sources_or_network(self):
        for case in self.manifest['cases']:
            case['classification'] = 'real_format'
            case['paper_doi'] = '10.1234/declared-test'
        write(self.path, self.manifest); self.run_bundle()
        moved = self.root/'moved'; shutil.move(self.root/'bundle', moved)
        for name in ('data.csv', 'data.xlsx', 'evidence.txt', 'manifest.json'):
            (self.root/name).unlink()
        import socket
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            self.assertTrue(benchmark.validate_bundle(moved)['validated'])
        self.assertEqual(json.loads((moved/'summary.json').read_text())['gates']['real_csv_xlsx_format_workflow'], 'passed')
        self.assertFalse(json.loads((moved/'summary.json').read_text())['source_authentication'])

    def test_strict_manifest_rejects_unknown_keys_versions_types_and_duplicate_ids(self):
        variants = []
        for key, value in [('unknown', 1), ('manifest_version', '99'), ('cases', {}), ('scope', 'science')]:
            item = copy.deepcopy(self.manifest); item[key] = value; variants.append(item)
        for mutate in (lambda m: m['cases'][0].update(extra=1),
                       lambda m: m['cases'][0]['source'].update(bytes=True),
                       lambda m: m['cases'][0]['reader_limits'].update(max_records=True),
                       lambda m: m['cases'][0]['targets'][0].update(record=True),
                       lambda m: m['cases'][0].update(format='xls'),
                       lambda m: m['cases'][0].update(classification='gold'),
                       lambda m: m['cases'][1].update(id='csv')):
            item=copy.deepcopy(self.manifest); mutate(item); variants.append(item)
        for item in variants:
            with self.subTest(item=item):
                write(self.path, item)
                with self.assertRaises(ValueError): self.run_bundle()
                self.assertFalse((self.root/'bundle').exists())

    def test_rejects_bad_pins_traversal_symlinks_and_output_overwrite(self):
        for value in ('../data.csv', '/tmp/data.csv', 'sub/../data.csv'):
            item=copy.deepcopy(self.manifest); item['cases'][0]['source']['path']=value; write(self.path,item)
            with self.assertRaises(ValueError): self.run_bundle()
        write(self.path,self.manifest)
        original=(self.root/'data.csv').read_bytes(); (self.root/'data.csv').write_bytes(b'changed')
        with self.assertRaises(ValueError): self.run_bundle()
        (self.root/'data.csv').write_bytes(original)
        (self.root/'link').symlink_to(self.root, target_is_directory=True)
        item=copy.deepcopy(self.manifest); item['cases'][0]['source']['path']='link/data.csv'; write(self.path,item)
        with self.assertRaises(ValueError): self.run_bundle()
        write(self.path,self.manifest); self.run_bundle()
        with self.assertRaises(ValueError): self.run_bundle()
        with self.assertRaises(ValueError): benchmark.run_benchmark(self.path,self.root/'data.csv'/'out')

    def test_replay_rejects_report_reading_source_config_evidence_and_bool_integer_tampering(self):
        self.run_bundle(); original=self.root/'bundle'
        for name, mutate in [
            ('summary.json', lambda d: d['cases'][0].update(record_count=9)),
            ('summary.json', lambda d: d.update(analysis_ready=0)),
            ('readings/csv.json', lambda d: d['records'][1]['cells'][1].update(text='1')),
            ('manifest.json', lambda d: d['cases'][0]['reader_limits'].update(max_records=99999)),
            ('manifest.json', lambda d: d['cases'][0]['reader_options'].update(delimiter=';'))]:
            bad=self.root/'bad'; shutil.copytree(original,bad)
            data=json.loads((bad/name).read_text()); mutate(data); write(bad/name,data)
            with self.subTest(name=name), self.assertRaises(ValueError): benchmark.validate_bundle(bad)
            shutil.rmtree(bad)
        for name in ('sources/csv.csv','evidence/0000.txt'):
            bad=self.root/'bad'; shutil.copytree(original,bad); (bad/name).write_bytes(b'changed')
            with self.assertRaises(ValueError): benchmark.validate_bundle(bad)
            shutil.rmtree(bad)
        (original/'extra').write_text('unlisted')
        with self.assertRaises(ValueError): benchmark.validate_bundle(original)

    def test_replay_recomputes_even_if_mutable_inventory_is_rehashed_and_external_anchor_is_optional(self):
        self.run_bundle(); bundle=self.root/'bundle'
        anchor=benchmark.bundle_sha256(bundle)
        self.assertTrue(benchmark.validate_bundle(bundle, expected_sha256=anchor)['validated'])
        data=json.loads((bundle/'summary.json').read_text()); data['cases'][0]['cell_count']=999
        write(bundle/'summary.json',data)
        inventory=json.loads((bundle/'bundle.json').read_text())
        for entry in inventory['files']:
            if entry['path']=='summary.json': entry.update(self.pin('bundle/summary.json'),path='summary.json')
        write(bundle/'bundle.json',inventory)
        with self.assertRaises(ValueError): benchmark.validate_bundle(bundle)
        with self.assertRaises(ValueError): benchmark.validate_bundle(bundle,expected_sha256=anchor)

    def test_cli_validate_and_failure_does_not_leave_output(self):
        self.run_bundle()
        result=subprocess.run([sys.executable,str(ROOT/'benchmarks/validate_tabular_attachments.py'),
                               '--validate-bundle',str(self.root/'bundle')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)['validated'])
        item=copy.deepcopy(self.manifest); item['cases'][0]['reader_limits']['max_records']=1; write(self.path,item)
        with self.assertRaises(ValueError): benchmark.run_benchmark(self.path,self.root/'failed')
        self.assertFalse((self.root/'failed').exists())

    def test_source_change_during_reader_and_duplicate_json_keys_fail_closed(self):
        original=delimited_reader.read_delimited
        def changing_reader(path, *args, **kwargs):
            result=original(path,*args,**kwargs)
            Path(path).write_bytes(b'changed after reader')
            return result
        with patch.object(delimited_reader,'read_delimited',side_effect=changing_reader):
            with self.assertRaisesRegex(ValueError,'modified during reading'): self.run_bundle()
        self.assertFalse((self.root/'bundle').exists())
        self.path.write_text('{"manifest_version":"1.0","manifest_version":"1.0"}')
        with self.assertRaisesRegex(ValueError,'Duplicate JSON'): self.run_bundle()

    def test_absent_xlsx_target_must_be_inside_the_actual_ooxml_grid(self):
        for address in ('XFE1','A1048577','XFE1048577','A0','a1','1A','A01',''):
            item=copy.deepcopy(self.manifest)
            item['cases'][1]['targets'][1]['cell']=address
            write(self.path,item)
            with self.subTest(address=address), self.assertRaises(ValueError): self.run_bundle()
            self.assertFalse((self.root/'bundle').exists())

    def test_atomic_publish_preserves_empty_directory_created_after_last_exists_check(self):
        destination=self.root/'bundle'; original_exists=Path.exists; concurrent=[]
        def raced_exists(path):
            result=original_exists(path)
            # Inject a real concurrent empty target after the last stale lookup,
            # while the fully validated staging directory is ready to publish.
            if path == destination and not result and list(self.root.glob('.tabular-*')):
                path.mkdir(); concurrent.append(path.stat().st_ino)
            return result
        with patch.object(Path,'exists',raced_exists):
            with self.assertRaises(ValueError): self.run_bundle()
        self.assertEqual(len(concurrent),1)
        self.assertTrue(destination.is_dir())
        self.assertEqual(destination.stat().st_ino,concurrent[0])
        self.assertEqual(list(destination.iterdir()),[])
        self.assertEqual(list(self.root.glob('.tabular-*')),[])

    def test_mutable_inventory_cannot_hide_raw_or_configuration_replay_differences(self):
        self.run_bundle(); bundle=self.root/'bundle'
        for file, mutate in [('manifest.json',lambda d:d['cases'][0]['reader_limits'].update(max_records=99999)),
                             ('manifest.json',lambda d:d['cases'][0]['reader_options'].update(delimiter=';')),
                             ('readings/csv.json',lambda d:d['records'][0]['cells'][0].update(text='different'))]:
            bad=self.root/'bad'; shutil.copytree(bundle,bad)
            data=json.loads((bad/file).read_text()); mutate(data); write(bad/file,data)
            inv=json.loads((bad/'bundle.json').read_text())
            for entry in inv['files']:
                if entry['path']==file: entry.update(benchmark.pin(bad/file,file))
            write(bad/'bundle.json',inv)
            with self.assertRaises(ValueError): benchmark.validate_bundle(bad)
            shutil.rmtree(bad)


if __name__ == '__main__': unittest.main()
