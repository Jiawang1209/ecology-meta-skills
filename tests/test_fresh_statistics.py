"""Synthetic replay contract tests, not scientific validation."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('fresh_statistics', ROOT/'benchmarks/fresh_statistics.py')
try:
    fresh = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(fresh)
except FileNotFoundError:
    fresh = None


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


class FreshStatisticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)/'packet'
        self.root.mkdir()
        self.docs = {}
        self.sources = ['S1']
        text = b'L1: A | 10\nL2: B | 10\nL3: Proportion | 20\nL4: Extra | 30\n'
        self.docs['S1.capture.txt'] = text
        self.docs['S1.capture.json'] = ['retained tool capture']
        self.docs['S1.web.json'] = 'exact raw tool result'
        self.docs['access-failures.json'] = {'original_download': 'failed'}
        self.docs['acquisition.json'] = {'sources': []}
        self.protocol = {'schema_version':'fresh-source-reading/1','frozen_at':'2026-12-09T00:00:00Z',
                         'sources':[{'source_id':'S1','path':'/missing/original/S1.capture.txt',
                                     'sha256':hashlib.sha256(text).hexdigest(),
                                     'capture_sha256':hashlib.sha256(encoded(self.docs['S1.capture.json'])).hexdigest()}]}
        self.docs['reading-protocol.json'] = self.protocol
        self.crosswalk = {'schema_version':'fresh-statistics-crosswalk/1','phases':{}}
        for phase, actor in [('reference','fresh-reference'),('extractor','fresh-extractor'),
                             ('reviewer','fresh-reviewer'),('adjudication','fresh-adjudicator')]:
            rows = [self.row(1),self.row(2)] + ([self.row(3,20)] if phase=='reference' else [])
            key = 'final_rows' if phase=='adjudication' else 'rows'
            self.docs[phase+'.json'] = {'actor_id':actor,'adopted':False,
                'schema_version':('fresh-source-reference/1' if phase=='reference' else
                                  'fresh-source-adjudication/1' if phase=='adjudication' else 'fresh-source-reading/1'),
                'protocol_sha256':'','source_pins':copy.deepcopy(self.protocol['sources']),
                'cases':[{'source_id':'S1',key:rows}]}
            self.crosswalk['phases'][phase] = {'file':phase+'.json','sha256':'','rows_key':key,
                'mappings':[{'source_id':'S1','row_index':i,'physical_id':f'S1:L{i+1}:value-column-1',
                             'locator':row['locator']} for i,row in enumerate(rows)]}
        self.docs['crosswalk.json'] = self.crosswalk
        self.repin()

    def row(self, line, value=10):
        return {'source_id':'S1','locator':f'Table 1; L{line}; A','central_value':value,
                'error_value':None,'central_statistic_type':None,'error_type':None,'n':None,
                'group':'A','time':'T','unit':'U','outcome':'O','n_scope':'unknown',
                'n_counting_unit':None,'evidence':[],'unknowns':['unknown']}

    def repin(self):
        protocol_hash = hashlib.sha256(encoded(self.protocol)).hexdigest()
        for phase, mapping in self.crosswalk['phases'].items():
            self.docs[phase+'.json']['protocol_sha256'] = protocol_hash
            mapping['sha256'] = hashlib.sha256(encoded(self.docs[phase+'.json'])).hexdigest()
        files = []
        for name, doc in self.docs.items():
            data = doc if isinstance(doc, bytes) else encoded(doc)
            (self.root/name).write_bytes(data)
            files.append({'path':name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
        self.receipt = {'schema_version':'fresh-statistics-receipt/1','files':files,
            'sources':[{'source_id':'S1','url':'https://example.test/S1',
                        'value_columns':{'1':1,'2':1,'3':1,'4':1}}],
            'scope_exclusions':{'S1:L3:value-column-1':'Proportion is outside target scope'},
            'limitations':['Synthetic test'],'chronology':'parallel cold readings; not presealed gold'}

    def replay(self):
        self.assertIsNotNone(fresh, 'fresh-statistics replay implementation missing')
        return fresh.replay(self.root, receipt=self.receipt)

    def test_full_reference_denominator_unknown_exclusion_and_scope_separate(self):
        out = self.replay()['comparisons']['reference_to_extractor']
        self.assertEqual(out['reference_targets'],3)
        self.assertEqual(out['matched_targets'],2)
        self.assertEqual(out['missing_targets'],['S1:L3:value-column-1'])
        self.assertEqual(len(out['scope_exclusions_among_missing']),1)
        self.assertEqual(out['fields']['central_value']['agree'],2)
        self.assertEqual(out['fields']['central_value']['missing_known'],1)
        self.assertEqual(out['fields']['central_statistic_type']['comparable_known'],0)
        self.assertEqual(out['fields']['central_statistic_type']['unknown_assertions'],0)

    def test_same_values_do_not_match_different_physical_cells_and_extra_retained(self):
        for phase in ['extractor','reviewer','adjudication']:
            self.docs[phase+'.json']['cases'][0][self.crosswalk['phases'][phase]['rows_key']][1]['locator']='Table 1; L4; Extra'
            self.crosswalk['phases'][phase]['mappings'][1].update(physical_id='S1:L4:value-column-1',locator='Table 1; L4; Extra')
        self.repin()
        out=self.replay()['comparisons']['reference_to_extractor']
        self.assertEqual(out['matched_targets'],1)
        self.assertEqual(out['extra_targets'],['S1:L4:value-column-1'])

    def test_unknown_assertions_n_disagreement_and_label_diagnostics(self):
        row=self.docs['reviewer.json']['cases'][0]['rows'][0]
        row.update(n=1,central_statistic_type='mean',group='Different label')
        self.repin()
        out=self.replay()['comparisons']['reference_to_reviewer']
        self.assertEqual(out['fields']['n']['unknown_assertions'],1)
        self.assertEqual(out['fields']['central_statistic_type']['unknown_assertions'],1)
        self.assertEqual(out['label_differences']['group'],1)
        self.assertEqual(out['raw_reference_relative_error_count'],3) # one missing target + two unsupported assertions

    def test_tampered_and_missing_file_rejected(self):
        self.replay()
        (self.root/'extractor.json').write_text('{}')
        with self.assertRaises(ValueError):self.replay()
        (self.root/'extractor.json').unlink()
        with self.assertRaises(ValueError):self.replay()

    def test_move_replays_without_original_paths_or_supplied_results_or_code(self):
        before=self.replay()
        moved=Path(self.temp.name)/'moved'
        shutil.move(self.root,moved); self.root=moved
        (moved/'latest-results.json').write_text('{"forged":true}')
        (moved/'fresh_statistics.py').write_text('raise Exception("must not execute")')
        self.assertEqual(before,self.replay())

    def test_duplicate_indices_physical_keys_missing_and_invalid_mappings_rejected(self):
        pristine=copy.deepcopy(self.crosswalk)
        for change in ['index','physical','negative','bool','locator','line','column','missing','extra']:
            with self.subTest(change=change):
                self.crosswalk.clear();self.crosswalk.update(copy.deepcopy(pristine))
                maps=self.crosswalk['phases']['extractor']['mappings']
                if change=='index':maps[1]['row_index']=0
                if change=='physical':maps[1]['physical_id']=maps[0]['physical_id']
                if change=='negative':maps[0]['row_index']=-1
                if change=='bool':maps[0]['row_index']=True
                if change=='locator':maps[0]['locator']='invented'
                if change=='line':maps[0]['physical_id']='S1:L999:value-column-1'
                if change=='column':maps[0]['physical_id']='S1:L1:value-column-2'
                if change=='missing':maps.pop()
                if change=='extra':maps.append(copy.deepcopy(maps[0]))
                self.repin()
                with self.assertRaises(ValueError):self.replay()

    def test_roles_sources_protocol_pin_and_row_types_rejected(self):
        for change in ['role','source','protocol','non_number','bool_number']:
            saved=copy.deepcopy(self.docs['extractor.json'])
            if change=='role':self.docs['extractor.json']['actor_id']='fresh-reviewer'
            if change=='source':self.docs['extractor.json']['source_pins'][0]['source_id']='other'
            if change=='non_number':self.docs['extractor.json']['cases'][0]['rows'][0]['central_value']='10'
            if change=='bool_number':self.docs['extractor.json']['cases'][0]['rows'][0]['central_value']=True
            self.repin()
            if change=='protocol':
                self.docs['extractor.json']['protocol_sha256']='0'*64
                data=encoded(self.docs['extractor.json']);(self.root/'extractor.json').write_bytes(data)
                for pin in self.receipt['files']:
                    if pin['path']=='extractor.json':pin.update(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
            with self.subTest(change=change),self.assertRaises(ValueError):self.replay()
            self.docs['extractor.json']=saved

    def test_receipt_duplicates_symlink_root_fifo_and_equal_length_tamper_rejected(self):
        self.replay()
        self.receipt['files'].append(copy.deepcopy(self.receipt['files'][0]))
        with self.assertRaises(ValueError):self.replay()
        self.receipt['files'].pop()
        target=self.root/'S1.capture.txt'
        data=target.read_bytes();target.write_bytes(data.replace(b'10',b'11',1))
        with self.assertRaises(ValueError):self.replay()
        target.write_bytes(data)
        alias=Path(self.temp.name)/'alias';alias.symlink_to(self.root,target_is_directory=True)
        original=self.root;self.root=alias
        with self.assertRaises(ValueError):self.replay()
        self.root=original
        target.unlink();os.mkfifo(target)
        with self.assertRaises(ValueError):self.replay()

    def test_unsafe_inputs_invalid_nonfinite_duplicate_json_and_bounds_rejected(self):
        self.replay()
        pin=self.receipt['files'][0]
        for name in ['../escape','/absolute','nested/file','.', 'bad\\name']:
            old=pin['path'];pin['path']=name
            with self.subTest(name=name),self.assertRaises(ValueError):self.replay()
            pin['path']=old
        target=self.root/'S1.capture.txt'; data=target.read_bytes(); target.unlink()
        target.symlink_to(self.root/'S1.web.json')
        with self.assertRaises(ValueError):self.replay()
        target.unlink();target.write_bytes(data)
        for data in [b'{invalid',b'{"a":NaN}',b'{"a":1,"a":2}',b'{"a":1e999}']:
            target=self.root/'access-failures.json';target.write_bytes(data)
            for pin in self.receipt['files']:
                if pin['path']==target.name:pin.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            with self.subTest(data=data),self.assertRaises(ValueError):self.replay()
        self.receipt['files'][0]['bytes']=100000000
        with self.assertRaises(ValueError):self.replay()


if __name__=='__main__':unittest.main()
