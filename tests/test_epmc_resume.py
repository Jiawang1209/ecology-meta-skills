"""Bounded continuation uses invented responses; no fixture makes network calls."""
import copy
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
sys.path.insert(0, str(SCRIPTS))
from test_search_records import definition, encoded
from test_epmc_search import Clock, Response, page
import epmc_search
from search_contract import ContractError


class ContinuationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.protocol = definition()
        self.protocol['queries'][0]['provider'] = 'europe_pmc'
        self.protocol['resource_policy']['api'].update(page_size=1, max_records=3, max_pages=1)
        self.path = self.base / 'protocol.json'; self.path.write_bytes(encoded(self.protocol))
        self.parent = self.base / 'first'; clock = Clock()
        self.receipt = epmc_search.search(self.path, 'q1', self.parent,
            transport=lambda u,t: Response(encoded(page(['1'], hit=3, next_cursor='next', page_size=1))),
            clock=clock, sleeper=clock.sleep)['search_run']['sha256']
        self.calls = []
        self.assertTrue((SCRIPTS / 'epmc_resume.py').is_file(), 'bounded continuation implementation is missing')
        self.mod = importlib.import_module('epmc_resume')
    def expand(self, **changes):
        value = copy.deepcopy(self.protocol)
        value['resource_policy']['api'].update(max_pages=3, **changes)
        path = self.base / 'expanded.json'; path.write_bytes(encoded(value)); return path
    def resume(self, pages=None, **kwargs):
        items = iter(pages or [page(['2'], hit=3, cursor='next', next_cursor='last', page_size=1),
                               page(['3'], hit=3, cursor='last', page_size=1)])
        def send(url, timeout):
            self.calls.append((url, timeout)); return Response(encoded(next(items)))
        clock = Clock()
        return self.mod.resume(self.parent, self.expand(), self.base / 'continued',
            expected_parent_sha256=self.receipt, transport=send, clock=clock, sleeper=clock.sleep, **kwargs)
    def snapshot(self, root):
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}
    def test_continue_prefix_cursor_cumulative_and_native_registry(self):
        original = self.snapshot(self.parent)
        result = self.resume()
        root = self.base / 'continued'; capture = root / 'capture'
        self.assertEqual(self.snapshot(self.parent), original)
        self.assertEqual(self.snapshot(root / 'parent'), original)
        self.assertEqual(parse_qs(urlsplit(self.calls[0][0]).query)['cursorMark'], ['next'])
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(result['status'], 'exhausted')
        self.assertTrue(self.mod.validate(root, result['continuation']['sha256'])['valid'])
        self.assertTrue(epmc_search.validate(capture, result['search_run']['sha256'])['valid'])
        attempts = json.loads((capture / 'attempts.json').read_bytes())
        old = json.loads((self.parent / 'attempts.json').read_bytes())
        self.assertEqual(attempts[:len(old)], old)
        self.assertEqual((capture / 'raw/attempt-000001.bin').read_bytes(), original['raw/attempt-000001.bin'])
        run = json.loads((capture / 'search-run.json').read_bytes())
        self.assertEqual(run['normalized_occurrence_count'], 3)
        self.assertEqual(run['observed_bytes'], sum((capture/a['body']['path']).stat().st_size for a in attempts))
        self.assertEqual(run['transport_mode'], 'injected_test'); self.assertEqual(run['timing_mode'], 'injected_test')
        import screening_registry
        recipe = self.base / 'registry-input.json'
        recipe.write_bytes(encoded({'schema_version':'screening-registry-input/1','parent':None,
            'captures':[{'adapter':'epmc','directory':str(capture),'receipt_sha256':result['search_run']['sha256'],
                         'source_namespace':None}]}))
        screening_registry.build_registry(recipe, self.base / 'registry')
        self.assertTrue(screening_registry.validate(self.base / 'registry')['valid'])
    def test_explicit_receipt_and_policy_required_before_output_or_network(self):
        for path, receipt in [(self.path,self.receipt),(self.expand(), '0'*64), (self.expand(), None)]:
            with self.subTest(path=path, receipt=receipt), self.assertRaises(ContractError):
                self.mod.resume(self.parent, path, self.base/'continued', expected_parent_sha256=receipt,
                                transport=lambda u,t: self.fail('must not network'))
            self.assertFalse((self.base/'continued').exists())
    def test_changed_science_or_lowered_fixed_policy_rejected(self):
        mutations = [('query',None),('scope',None),('max_records',2),('page_size',2),('request_timeout_seconds',1),
                     ('min_interval_seconds',1),('total_byte_budget',10000)]
        for key,value in mutations:
            protocol = copy.deepcopy(self.protocol); protocol['resource_policy']['api']['max_pages']=3
            if key=='query': protocol['queries'][0]['strategy']='CHANGED'
            elif key=='scope': protocol['research_question']='CHANGED'
            else: protocol['resource_policy']['api'][key]=value
            self.path.write_bytes(encoded(protocol))
            with self.subTest(key=key), self.assertRaises(ContractError):
                self.mod.resume(self.parent,self.path,self.base/'continued',expected_parent_sha256=self.receipt)
            self.assertFalse((self.base/'continued').exists())
    def test_duplicate_cursor_cycle_and_hit_drift_are_retained_anomalies(self):
        for value in [page(['1'],hit=3,cursor='next',page_size=1),
                      page(['2'],hit=4,cursor='next',page_size=1),
                      page(['2'],hit=3,cursor='next',next_cursor='*',page_size=1)]:
            with self.subTest(value=value):
                result = self.resume([value]); self.assertEqual(result['status'],'anomalous')
                self.assertTrue(self.mod.validate(self.base/'continued')['valid'])
                shutil.rmtree(self.base/'continued')
    def test_tampered_parent_overlap_and_output_overwrite_rejected(self):
        with self.assertRaises(ContractError):
            self.mod.resume(self.parent,self.expand(),self.parent/'inside',expected_parent_sha256=self.receipt)
        with self.assertRaises(ContractError):
            self.mod.resume(self.parent,self.expand(),self.parent,expected_parent_sha256=self.receipt)
        (self.parent/'raw/attempt-000001.bin').write_bytes(b'tampered')
        with self.assertRaises(ContractError): self.resume()
        self.assertFalse((self.base/'continued').exists())
    def test_relocated_wrapper_offline_and_ancestry_prefix_tamper_rejected(self):
        result=self.resume(); moved=self.base/'relocated'; shutil.copytree(self.base/'continued',moved)
        shutil.rmtree(self.base/'continued'); shutil.rmtree(self.parent)
        with mock.patch.object(epmc_search,'urllib_transport',side_effect=AssertionError('network')):
            self.assertTrue(self.mod.validate(moved,result['continuation']['sha256'])['valid'])
        (moved/'parent/raw/attempt-000001.bin').write_bytes(b'tampered')
        with self.assertRaises(ContractError): self.mod.validate(moved)
    def test_nonboundary_parents_rejected(self):
        for data,policy in [(page(['1'],page_size=1),{}),
                            (page(['1'],hit=2,next_cursor='*',page_size=1),{}),
                            (b'x'*100,{'max_response_bytes':20})]:
            directory=self.base/'bad'; protocol=copy.deepcopy(self.protocol); protocol['resource_policy']['api'].update(policy)
            self.path.write_bytes(encoded(protocol)); clock=Clock()
            receipt=epmc_search.search(self.path,'q1',directory,transport=lambda u,t:Response(data if isinstance(data,bytes) else encoded(data)),clock=clock,sleeper=clock.sleep)
            with self.assertRaises(ContractError):
                self.mod.resume(directory,self.expand(),self.base/'continued',expected_parent_sha256=receipt['search_run']['sha256'])
            self.assertFalse((self.base/'continued').exists()); shutil.rmtree(directory)
    def test_nested_continuation_preserves_cumulative_history(self):
        protocol=self.expand(); value=json.loads(protocol.read_bytes()); value['resource_policy']['api']['max_pages']=2
        protocol.write_bytes(encoded(value)); clock=Clock()
        result=self.mod.resume(self.parent,protocol,self.base/'second',expected_parent_sha256=self.receipt,
            transport=lambda u,t:Response(encoded(page(['2'],hit=3,cursor='next',next_cursor='last',page_size=1))),clock=clock,sleeper=clock.sleep)
        self.assertEqual(result['status'],'bounded')
        clock=Clock(); result=self.mod.resume(self.base/'second',self.expand(),self.base/'third',
            expected_parent_sha256=result['continuation']['sha256'],
            transport=lambda u,t:Response(encoded(page(['3'],hit=3,cursor='last',page_size=1))),clock=clock,sleeper=clock.sleep)
        self.assertTrue(self.mod.validate(self.base/'third')['valid'])
        self.assertEqual(result['status'],'exhausted')
        self.assertEqual(len(json.loads((self.base/'third/capture/attempts.json').read_bytes())),3)


    def test_accepted_total_byte_boundary_can_continue_with_expanded_cumulative_bytes(self):
        shutil.rmtree(self.parent)
        data=encoded(page(['1'],hit=2,next_cursor='next',page_size=1))
        self.protocol['resource_policy']['api'].update(max_response_bytes=len(data),total_byte_budget=len(data))
        self.path.write_bytes(encoded(self.protocol));clock=Clock()
        self.receipt=epmc_search.search(self.path,'q1',self.parent,transport=lambda u,t:Response(data),
            clock=clock,sleeper=clock.sleep)['search_run']['sha256']
        self.assertEqual(json.loads((self.parent/'search-run.json').read_bytes())['termination_reason'],'total_bytes')
        protocol=self.expand(total_byte_budget=len(data)*3);clock=Clock()
        result=self.mod.resume(self.parent,protocol,self.base/'continued',expected_parent_sha256=self.receipt,
            transport=lambda u,t:Response(encoded(page(['2'],hit=2,cursor='next',page_size=1))),clock=clock,sleeper=clock.sleep)
        self.assertEqual(result['status'],'exhausted');self.assertTrue(self.mod.validate(self.base/'continued')['valid'])
    def test_accepted_deadline_boundary_preserves_active_time(self):
        shutil.rmtree(self.parent)
        self.protocol['resource_policy']['api'].update(request_timeout_seconds=1,total_deadline_seconds=1)
        self.path.write_bytes(encoded(self.protocol));clock=Clock();reads=[]
        def on_read():
            reads.append(1)
            if len(reads)==2:clock.value=1.0
        self.receipt=epmc_search.search(self.path,'q1',self.parent,
            transport=lambda u,t:Response(encoded(page(['1'],hit=2,next_cursor='next',page_size=1)),on_read=on_read),
            clock=clock,sleeper=clock.sleep)['search_run']['sha256']
        self.assertEqual(json.loads((self.parent/'search-run.json').read_bytes())['termination_reason'],'deadline')
        clock=Clock()
        result=self.mod.resume(self.parent,self.expand(total_deadline_seconds=3),self.base/'continued',
            expected_parent_sha256=self.receipt,transport=lambda u,t:Response(encoded(page(['2'],hit=2,cursor='next',page_size=1))),
            clock=clock,sleeper=clock.sleep)
        self.assertEqual(result['status'],'exhausted');self.assertTrue(self.mod.validate(self.base/'continued')['valid'])
        attempts=json.loads((self.base/'continued/capture/attempts.json').read_bytes())
        self.assertGreaterEqual(attempts[1]['start_elapsed'],1.0)
    def test_parent_growth_after_inventory_is_bounded_before_copying_changed_file(self):
        reserve=self.mod.reserve_output;source=self.parent/'raw/attempt-000001.bin'
        def reserve_and_grow(out):
            result=reserve(out);source.write_bytes(source.read_bytes()+b'x'*100);return result
        with mock.patch.object(self.mod,'reserve_output',side_effect=reserve_and_grow),self.assertRaises(ContractError):
            self.resume()
        self.assertFalse((self.base/'continued/parent/raw/attempt-000001.bin').exists())
        self.assertFalse(self.calls)

    def test_copied_parent_growth_before_executor_cannot_escape_pin_bound(self):
        execute=epmc_search._execute
        def grow_then_execute(*args,**kwargs):
            seed=kwargs['seed'];source=seed['directory']/seed['attempts'][0]['body']['path']
            source.write_bytes(source.read_bytes()+b'x'*100)
            return execute(*args,**kwargs)
        with mock.patch.object(epmc_search,'_execute',side_effect=grow_then_execute),self.assertRaises(ContractError):
            self.resume()
        self.assertFalse(self.calls)
        self.assertFalse((self.base/'continued/capture/raw/attempt-000001.bin').exists())
        self.assertTrue((self.base/'continued/capture/incomplete.json').is_file())

    def test_validation_prefix_comparison_rechecks_bounded_pins_after_replay(self):
        self.resume();root=self.base/'continued';expanded=self.mod._expanded
        name='raw/attempt-000001.bin'
        parent_raw=root/'parent'/name;capture_raw=root/'capture'/name
        original=parent_raw.read_bytes()
        for changed in [original+b' '*100,original.replace(b'Invented',b'Tampered')]:
            def replay_then_change(parent,protocol):
                result=expanded(parent,protocol)
                parent_raw.write_bytes(changed);capture_raw.write_bytes(changed)
                return result
            with self.subTest(grown=len(changed)>len(original)):
                with mock.patch.object(self.mod,'_expanded',side_effect=replay_then_change):
                    with self.assertRaises(ContractError):self.mod.validate(root)
            parent_raw.write_bytes(original);capture_raw.write_bytes(original)

    def test_validate_cli_exits_zero_for_valid_failed_and_anomalous_wrappers(self):
        for status,response in [('failed',Response(b'forbidden',status=403)),
                                ('anomalous',Response(encoded(page(['1'],hit=3,cursor='next',page_size=1))))]:
            clock=Clock()
            result=self.mod.resume(self.parent,self.expand(),self.base/'continued',expected_parent_sha256=self.receipt,
                transport=lambda u,t:response,clock=clock,sleeper=clock.sleep)
            self.assertEqual(result['status'],status)
            command=[sys.executable,str(SCRIPTS/'epmc_resume.py'),'validate',str(self.base/'continued'),
                     '--expected-sha256',result['continuation']['sha256']]
            checked=subprocess.run(command,capture_output=True,text=True,timeout=10)
            with self.subTest(status=status):
                self.assertEqual(checked.returncode,0,checked.stderr)
                payload=json.loads(checked.stdout)
                self.assertTrue(payload['valid']);self.assertEqual(payload['status'],status)
            shutil.rmtree(self.base/'continued')

    def repin_capture(self, root, mutate):
        capture=root/'capture'
        run=json.loads((capture/'search-run.json').read_bytes()); mutate(run)
        epmc_search.write_json_bounded(capture/'search-run.json',run,epmc_search.SEARCH_RUN_MAX_BYTES)
        manifest=json.loads((root/'continuation.json').read_bytes())
        manifest['capture']=epmc_search.make_pin('search-run.json',(capture/'search-run.json').read_bytes())
        (root/'continuation.json').write_bytes(encoded(manifest))
    def test_valid_native_successor_with_changed_original_attempt_is_rejected(self):
        self.resume();root=self.base/'continued';capture=root/'capture'
        attempts=json.loads((capture/'attempts.json').read_bytes())
        attempts[0]['started_at']='2025-12-31T23:59:59+00:00'
        (capture/'attempts.json').write_bytes(encoded(attempts))
        pin=epmc_search.make_pin('attempts.json',(capture/'attempts.json').read_bytes())
        def update(run):
            run['attempts']=pin
            run['files']=[pin if item['path']=='attempts.json' else item for item in run['files']]
        self.repin_capture(root,update)
        self.assertTrue(epmc_search.validate(capture)['valid'])
        with self.assertRaises(ContractError):self.mod.validate(root)

    def test_injected_ancestry_cannot_upgrade_transport_or_timing(self):
        for field,value in [('transport_mode','urllib_live'),('timing_mode','actual_segmented_monotonic')]:
            self.resume(); root=self.base/'continued'
            self.repin_capture(root,lambda run:run.update({field:value}))
            self.assertTrue(epmc_search.validate(root/'capture')['valid'])
            with self.subTest(field=field),self.assertRaises(ContractError): self.mod.validate(root)
            shutil.rmtree(root)
    def test_native_replay_compatible_prefix_is_mandatory(self):
        # The old request used only the one remaining record. Enlarging max_records
        # would change its original pageSize, so unchanged-prefix replay rejects it.
        shutil.rmtree(self.parent)
        self.protocol['resource_policy']['api'].update(page_size=2,max_records=1)
        self.path.write_bytes(encoded(self.protocol)); clock=Clock()
        self.receipt=epmc_search.search(self.path,'q1',self.parent,
            transport=lambda u,t:Response(encoded(page(['1'],hit=3,next_cursor='next',page_size=1))),
            clock=clock,sleeper=clock.sleep)['search_run']['sha256']
        with self.assertRaises(ContractError): self.resume()
        self.assertFalse((self.base/'continued').exists())
    def test_bounded_cumulative_limits_do_not_reset_between_segments(self):
        protocol=self.expand(max_records=3)
        value=json.loads(protocol.read_bytes()); value['resource_policy']['api']['max_pages']=2
        protocol.write_bytes(encoded(value)); clock=Clock()
        result=self.mod.resume(self.parent,protocol,self.base/'continued',expected_parent_sha256=self.receipt,
            transport=lambda u,t:Response(encoded(page(['2'],hit=3,cursor='next',next_cursor='last',page_size=1))),
            clock=clock,sleeper=clock.sleep)
        run=json.loads((self.base/'continued/capture/search-run.json').read_bytes())
        self.assertEqual(run['termination_reason'],'max_pages');self.assertEqual(run['attempt_count'],2)
        self.assertEqual(run['normalized_occurrence_count'],2)
    def test_parent_receipt_metadata_tamper_and_extra_closure_are_rejected(self):
        self.resume(); root=self.base/'continued'
        manifest=json.loads((root/'continuation.json').read_bytes());manifest['previous_attempt_count']=0
        (root/'continuation.json').write_bytes(encoded(manifest))
        with self.assertRaises(ContractError):self.mod.validate(root)
        (root/'unexpected').write_text('extra')
        with self.assertRaises(ContractError):self.mod.validate(root)
    def test_bounded_ancestry_depth_bytes_entries_and_symlinks(self):
        self.resume(); root=self.base/'continued'
        for name,value in [('MAX_DEPTH',1),('MAX_TREE_BYTES',10),('MAX_TREE_ENTRIES',2)]:
            with self.subTest(name=name),mock.patch.object(self.mod,name,value),self.assertRaises(ContractError):
                self.mod.validate(root)
        (root/'link').symlink_to(self.path)
        with self.assertRaises(ContractError):self.mod.validate(root)
    def test_expanded_policy_still_exhausted_is_rejected_without_output(self):
        value=copy.deepcopy(self.protocol);value['resource_policy']['api']['total_deadline_seconds']+=1
        self.path.write_bytes(encoded(value))
        with self.assertRaises(ContractError):
            self.mod.resume(self.parent,self.path,self.base/'continued',expected_parent_sha256=self.receipt)
        self.assertFalse((self.base/'continued').exists())
    def test_simulated_live_label_branch_uses_segmented_timing_and_methods(self):
        # Patch at the transport boundary to exercise live-labelled code paths only;
        # these invented responses are NOT evidence of an actual network run.
        shutil.rmtree(self.parent)
        with mock.patch.object(epmc_search,'urllib_transport',return_value=Response(encoded(
                page(['1'],hit=3,next_cursor='next',page_size=1)))):
            self.receipt=epmc_search.search(self.path,'q1',self.parent)['search_run']['sha256']
        pages=iter([page(['2'],hit=3,cursor='next',next_cursor='last',page_size=1),
                    page(['3'],hit=3,cursor='last',page_size=1)])
        with mock.patch.object(epmc_search,'urllib_transport',side_effect=lambda u,t:Response(encoded(next(pages)))):
            result=self.mod.resume(self.parent,self.expand(),self.base/'continued',expected_parent_sha256=self.receipt)
        run=json.loads((self.base/'continued/capture/search-run.json').read_bytes())
        self.assertEqual(run['transport_mode'],'urllib_live');self.assertEqual(run['timing_mode'],'actual_segmented_monotonic')
        self.assertTrue(self.mod.validate(self.base/'continued')['valid'])
        from research_pipeline import review_methods
        data={'query_bindings':[{'query_id':'q','capture_sha256':'s','coverage_declaration':None}]}
        protocol={'scope':{'queries':[{'id':'q','text':'EXACT SYNTHETIC QUERY'}]}}
        captures=[{'capture_sha256':'s','adapter':'epmc','query':{'strategy':'EXACT SYNTHETIC QUERY'},
                   'source_namespace':None,'original_declaration':run,'whole_input_complete':True}]
        rows,gaps=review_methods._queries(data,protocol,captures,self.base,False)
        self.assertTrue(rows[0]['actual_search']);self.assertNotIn('synthetic_capture:q',gaps)


if __name__=='__main__': unittest.main()
