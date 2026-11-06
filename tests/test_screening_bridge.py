"""Invented bridge declarations and real B1 initialization; no scientific claims."""
import copy
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
sys.path.insert(0, str(SCRIPTS))


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_bytes(encoded(value))


def pin(path, name=None, **extra):
    raw = path.read_bytes()
    return {'path': name or path.name, 'sha256': sha(raw), 'bytes': len(raw), **extra}


class AvailabilityTests(unittest.TestCase):
    def test_bridge_public_api_exists(self):
        self.assertTrue((SCRIPTS / 'screening_bridge.py').is_file(), 'minimal S2c bridge is absent')


@unittest.skipUnless((SCRIPTS / 'screening_bridge.py').is_file(), 'implementation absent at first RED')
class ScreeningBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = importlib.import_module('screening_bridge')
        cls.temp = tempfile.TemporaryDirectory(prefix='screening-bridge-invented-')
        cls.base = Path(cls.temp.name).resolve()
        source = cls.base / 'invented.csv'
        source.write_text('record_id,title,doi,year,authors,journal,abstract,url\none,Invented engineering report,,2020,,,,\n')
        capture = cls.base / 'capture'
        cap = importlib.import_module('search_records').import_csv(ROOT / 'examples/search-records/protocol.json', 'q1', source, capture)
        definition = cls.base / 'registry-input.json'
        write(definition, {'schema_version': 'screening-registry-input/1', 'parent': None,
            'captures': [{'adapter': 'csv', 'directory': str(capture), 'receipt_sha256': cap['sha256'], 'source_namespace': 'invented'}]})
        cls.registry = cls.base / 'registry'
        cls.registry_pin = importlib.import_module('screening_registry').build_registry(definition, cls.registry)
        cls.ref = read(cls.registry / 'registry.json')['occurrences'][0]['ref']

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.temp_run = tempfile.TemporaryDirectory(dir=self.base)
        self.addCleanup(self.temp_run.cleanup)
        self.directory = Path(self.temp_run.name)
        self.prepared = self.directory / 'prepared'; self.prepared.mkdir()
        (self.prepared / 'source.txt').write_text('Invented source only.\n')
        write(self.prepared / 'protocol.json', {'schema_version': 'worker-protocol/1', 'paper_id': 'paper-explicit', 'version': 'v1',
            'target': {'description': 'Invented engineering metadata only'}})
        write(self.prepared / 'numeric.json', {'schema_version': 'numeric/1', 'synthetic': True, 'scientific_approval': 'pending_H'})
        write(self.prepared / 'split.json', {'schema_version': 'split/1', 'groups': [
            {'paper_id': 'paper-explicit', 'paper_doi': None, 'split': 'dev'}]})
        self.manifest = {'schema_version': 'batch-manifest/1', 'run_id': 'invented-bridge', 'synthetic': True,
            'frozen_at': '2026-11-06T00:00:00+00:00', 'scientific_gates': {'status': 'pending_H'},
            'split_pin': pin(self.prepared / 'split.json'), 'numeric_rules_pin': pin(self.prepared / 'numeric.json'),
            'jobs': [{'schema_version': 'batch-job/1', 'job_id': 'job-explicit', 'paper_id': 'paper-explicit', 'paper_doi': None,
                'revision': 1, 'split': 'dev', 'task_kind': 'metadata_inventory', 'task_scope': 'Invented engineering only',
                'materials': [], 'publication_completeness': 'unknown', 'scientific_status': 'pending_human', 'analysis_ready': False,
                'source_pins': [pin(self.prepared / 'source.txt', 'inputs/logical.txt', source_role='article', source_version='v1')],
                'protocol_pin': pin(self.prepared / 'protocol.json', version='v1'),
                'candidate_input': {'status': 'absent', 'pins': []}, 'decision_input': {'status': 'absent', 'pins': []}}]}
        # Deliberately different physical and logical paths exercise B1 audit mapping.
        self.audit = self.directory / 'audit.json'
        write(self.audit, {'schema_version': 'batch-audit-map/1', 'main_process_only': True, 'jobs': [
            {'job_id': 'job-explicit', 'source_mapping': [{'logical_path': 'inputs/logical.txt', 'original_pin': pin(self.prepared / 'source.txt')}]}]})
        self.screen_definition = {'schema_version': 'screening-input/1', 'registry': {
            'directory': str(self.registry), 'receipt_sha256': self.registry_pin['sha256']}, 'parent': None,
            'protocol': {'protocol_id': 'invented', 'version': 1, 'criteria': [], 'approval_status': 'not_supplied'},
            'reports': [{'report_id': 'report-explicit', 'members': [self.ref], 'reason': 'Explicit invented mapping',
                'local_sources': [{'source_id': 'source-explicit', 'sha256': sha((self.prepared / 'source.txt').read_bytes()),
                                   'bytes': len((self.prepared / 'source.txt').read_bytes())}]}],
            'decisions': [{'decision_id': stage, 'report_id': 'report-explicit', 'stage': stage, 'actor_id': 'invented-actor',
                'layer': 'human_supplied', 'origin': 'synthetic', 'outcome': 'include', 'criterion_ids': [], 'pending_reason': None,
                'reason': 'Invented engineering declaration', 'evidence': [{'source_id': 'source-explicit', 'locator': 'Invented text', 'read_scope': stage}]}
                for stage in ('title_abstract', 'fulltext')],
            'views': [{'view_id': 'chosen', 'layer': 'human_supplied', 'origin': 'synthetic', 'actor_ids': ['invented-actor']}]}
        self.screening = self.directory / 'screening'
        self.value = {'schema_version': 'screening-handoff-input/1', 'screening': {'directory': 'screening', 'receipt_sha256': ''},
            'manifest': {'path': 'prepared/manifest.json', 'sha256': '', 'bytes': 0}, 'view_id': 'chosen',
            'bindings': [{'job_id': 'job-explicit', 'report_id': 'report-explicit',
                          'sources': [{'path': 'inputs/logical.txt', 'source_id': 'source-explicit'}]}]}
        self.input = self.directory / 'handoff-input.json'; self.out = self.directory / 'handoff'; self.run = self.directory / 'run'

    def prepare(self):
        write(self.prepared / 'manifest.json', self.manifest)
        self.value['manifest'].update(pin(self.prepared / 'manifest.json', 'prepared/manifest.json'))
        if not self.screening.exists():
            definition = self.directory / 'screening-input.json'; write(definition, self.screen_definition)
            receipt = importlib.import_module('screening_decisions').build_screening(definition, self.screening)
            self.value['screening']['receipt_sha256'] = receipt['sha256']
        write(self.input, self.value)

    def build(self):
        self.prepare()
        return self.module.build_handoff(self.input, self.out)

    def initialize(self, receipt, **kwargs):
        return self.module.init_run(self.out, receipt['sha256'], self.run, input_root=self.prepared, audit_map=self.audit, **kwargs)

    def test_explicit_pins_portable_handoff_and_real_b1_init(self):
        receipt = self.build()
        original_manifest = (self.prepared / 'manifest.json').read_bytes()
        self.assertEqual((self.out / 'manifest.json').read_bytes(), original_manifest)
        expected = [{'job_id': 'job-explicit', 'paper_id': 'paper-explicit', 'report_id': 'report-explicit',
                     'sources': [{'path': 'inputs/logical.txt', 'source_id': 'source-explicit',
                                 'sha256': sha((self.prepared / 'source.txt').read_bytes()), 'bytes': 22}]}]
        self.assertEqual(read(self.out / 'handoff.json')['jobs'], expected)
        self.assertEqual(read(self.out / 'handoff.json')['source_verification'], 'requires_b1_init')
        self.assertEqual(read(self.out / 'input.json')['manifest']['path'], 'manifest.json')
        self.assertEqual(read(self.out / 'input.json')['screening']['directory'], 'screening/')
        moved = self.directory / 'moved-handoff'; self.out.rename(moved); self.out = moved
        self.assertTrue(self.module.validate(moved, receipt['sha256'])['valid'])
        # B1 uses the sealed bytes after the original manifest is changed.
        (self.prepared / 'manifest.json').write_text('invalid original manifest')
        result = self.initialize(receipt)
        self.assertTrue(result['b1_validation']['validated'])
        self.assertEqual((self.run / 'jobs/job-explicit/revisions/1/inputs/logical.txt').read_bytes(), (self.prepared / 'source.txt').read_bytes())
        self.assertTrue(self.module.validate(self.out, receipt['sha256'])['valid'])

    def test_existing_sources_outside_definition_parent_allow_absolute_and_parent_paths(self):
        self.prepare()
        intake = self.directory / 'intake'; intake.mkdir()
        self.input = intake / 'input.json'
        original = (self.prepared / 'manifest.json').read_bytes()
        self.value['screening']['directory'] = str(self.screening)
        self.value['manifest']['path'] = str(self.prepared / 'manifest.json')
        write(self.input, self.value)
        first = self.module.build_handoff(self.input, self.out)
        self.assertTrue(self.module.validate(self.out, first['sha256'])['valid'])
        self.value['screening']['directory'] = '../screening'
        self.value['manifest']['path'] = '../prepared/manifest.json'
        write(self.input, self.value)
        self.out = self.directory / 'parent-path-handoff'
        self.assertEqual(self.module.build_handoff(self.input, self.out), first)
        self.assertEqual((self.prepared / 'manifest.json').read_bytes(), original)

    def test_exact_job_report_and_source_mapping_rejects(self):
        self.prepare()
        variants = []
        def change(fn):
            value = copy.deepcopy(self.value); fn(value); variants.append(value)
        change(lambda v: v.update(view_id='unknown'))
        change(lambda v: v['bindings'][0].update(job_id='unknown'))
        change(lambda v: v['bindings'][0].update(report_id='unknown'))
        change(lambda v: v.update(bindings=[]))
        change(lambda v: v['bindings'].append(copy.deepcopy(v['bindings'][0])))
        change(lambda v: v['bindings'][0].update(sources=[]))
        change(lambda v: v['bindings'][0]['sources'][0].update(path='unknown'))
        change(lambda v: v['bindings'][0]['sources'][0].update(source_id='unknown'))
        change(lambda v: v['bindings'][0]['sources'].append(copy.deepcopy(v['bindings'][0]['sources'][0])))
        change(lambda v: v['manifest'].update(sha256='a' * 64))
        change(lambda v: v['manifest'].update(bytes=True))
        change(lambda v: v.update(extra=True))
        for value in variants:
            write(self.input, value)
            with self.subTest(value=value), self.assertRaises(ValueError): self.module.build_handoff(self.input, self.out)
            self.assertFalse(self.out.exists())

    def test_title_fulltext_and_membership_are_required(self):
        original = copy.deepcopy(self.screen_definition)
        for mode in ('title_pending', 'fulltext_pending', 'membership_conflict', 'source_pin_mismatch'):
            self.screen_definition = copy.deepcopy(original)
            if mode.endswith('pending'):
                stage = 'title_abstract' if mode.startswith('title') else 'fulltext'
                decision = next(x for x in self.screen_definition['decisions'] if x['stage'] == stage)
                decision.update(outcome='pending', pending_reason='unread', evidence=[])
            elif mode == 'membership_conflict':
                self.screen_definition['reports'].append({**copy.deepcopy(original['reports'][0]), 'report_id': 'another'})
            else: self.screen_definition['reports'][0]['local_sources'][0]['bytes'] += 1
            self.screening = self.directory / mode
            self.value['screening']['directory'] = mode
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.build()
            self.assertFalse(self.out.exists())

    def test_extra_manifest_job_and_source_reject_without_silent_filtering(self):
        self.manifest['jobs'].append({**copy.deepcopy(self.manifest['jobs'][0]), 'job_id': 'extra'})
        with self.assertRaises(ValueError): self.build()
        self.manifest['jobs'].pop()
        self.manifest['jobs'][0]['source_pins'].append({**self.manifest['jobs'][0]['source_pins'][0], 'path': 'inputs/extra.txt'})
        with self.assertRaises(ValueError): self.build()

    def test_b1_rejects_actual_source_split_and_protocol_preserving_handoff(self):
        self.prepare()
        original_manifest = copy.deepcopy(self.manifest)
        for mode in ('source', 'split', 'protocol'):
            self.manifest = copy.deepcopy(original_manifest)
            self.out = self.directory / ('handoff-' + mode); self.run = self.directory / ('run-' + mode)
            if mode == 'split':
                write(self.prepared / 'split.json', {'groups': [{'paper_id': 'paper-explicit', 'paper_doi': None, 'split': 'heldout'}]})
                self.manifest['split_pin'] = pin(self.prepared / 'split.json')
            if mode == 'protocol':
                write(self.prepared / 'protocol.json', {'schema_version': 'worker-protocol/1', 'paper_id': 'wrong', 'version': 'v1'})
                self.manifest['jobs'][0]['protocol_pin'] = pin(self.prepared / 'protocol.json', version='v1')
            receipt = self.build()
            if mode == 'source': (self.prepared / 'source.txt').write_text('tampered')
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, 'B1 init failed'):
                self.initialize(receipt)
            self.assertTrue(self.module.validate(self.out, receipt['sha256'])['valid'])
            self.assertFalse(self.run.exists())
            (self.prepared / 'source.txt').write_text('Invented source only.\n')
            write(self.prepared / 'split.json', {'schema_version': 'split/1', 'groups': [{'paper_id': 'paper-explicit', 'paper_doi': None, 'split': 'dev'}]})

    def test_b1_actual_preparation_must_match_sealed_manifest_after_transient_change(self):
        receipt = self.build()
        original = self.module._run_b1
        sealed = (self.out / 'manifest.json').read_bytes()
        def transient(arguments, stage):
            if stage != 'init': return original(arguments, stage)
            other = json.loads(sealed); other['run_id'] = 'different-frozen-input'
            write(self.out / 'manifest.json', other)
            try: return original(arguments, stage)
            finally: (self.out / 'manifest.json').write_bytes(sealed)
        with mock.patch.object(self.module, '_run_b1', side_effect=transient), \
             self.assertRaisesRegex(ValueError, 'sealed manifest'):
            self.initialize(receipt)
        self.assertTrue(self.run.is_dir())
        self.assertTrue(self.module.validate(self.out, receipt['sha256'])['valid'])

    def test_anchor_overlap_existing_symlink_and_closed_layout(self):
        receipt = self.build()
        for expected in (None, 'a' * 64):
            with self.assertRaises(ValueError): self.module.init_run(self.out, expected, self.run, input_root=self.prepared)
        for target in (self.out / 'run', self.out.parent, self.prepared / 'run', self.prepared.parent):
            with self.assertRaises(ValueError): self.module.init_run(self.out, receipt['sha256'], target, input_root=self.prepared)
        self.run.mkdir()
        with self.assertRaises(ValueError): self.initialize(receipt)
        (self.out / 'extra').write_text('extra')
        with self.assertRaises(ValueError): self.module.validate(self.out, receipt['sha256'])
        (self.out / 'extra').unlink()
        raw = (self.out / 'manifest.json').read_bytes(); (self.out / 'manifest.json').unlink()
        (self.out / 'manifest.json').symlink_to(self.prepared / 'manifest.json')
        with self.assertRaises(ValueError): self.module.validate(self.out, receipt['sha256'])
        (self.out / 'manifest.json').unlink(); (self.out / 'manifest.json').write_bytes(raw)
        self.out = self.directory / 'existing'; self.out.mkdir()
        with self.assertRaises(ValueError): self.build()
        self.out = self.screening / 'overlap'
        with self.assertRaises(ValueError): self.build()

    def test_reanchored_semantic_forgery_rejected(self):
        self.build()
        document = read(self.out / 'handoff.json'); document['jobs'][0]['report_id'] = 'forged'
        raw = encoded(document); (self.out / 'handoff.json').write_bytes(raw)
        receipt = read(self.out / 'receipt.json')
        receipt['files'] = [pin(self.out / 'handoff.json') if p['path'] == 'handoff.json' else p for p in receipt['files']]
        write(self.out / 'receipt.json', receipt)
        with self.assertRaisesRegex(ValueError, 'semantic'): self.module.validate(self.out, sha((self.out / 'receipt.json').read_bytes()))

    def test_source_recheck_and_write_failure_cleanup(self):
        self.prepare()
        original = self.module._write_file
        def changing(root, name, data, owned):
            original(root, name, data, owned)
            if name == 'handoff.json': (self.prepared / 'manifest.json').write_bytes(b'changed')
        with mock.patch.object(self.module, '_write_file', side_effect=changing), self.assertRaises(ValueError):
            self.module.build_handoff(self.input, self.out)
        self.assertFalse(self.out.exists())
        self.prepare()
        with mock.patch.object(self.module, '_write_file', side_effect=OSError('invented failure')), self.assertRaises(ValueError):
            self.module.build_handoff(self.input, self.out)
        self.assertFalse(self.out.exists())

    def test_cli_unrelated_cwd_and_bounded_timeout(self):
        receipt = self.build()
        result = subprocess.run([sys.executable, '-B', '-S', str(SCRIPTS / 'screening_bridge.py'), 'validate', str(self.out),
            '--expected-sha256', receipt['sha256']], cwd='/', capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['valid'])
        with mock.patch.object(self.module, 'B1_TIMEOUT_SECONDS', 0), self.assertRaisesRegex(ValueError, 'timeout'):
            self.initialize(receipt)
        self.assertTrue(self.module.validate(self.out, receipt['sha256'])['valid'])


class SyntheticExampleTests(unittest.TestCase):
    def test_public_example_runs_real_b1_from_unrelated_cwd(self):
        script = ROOT / 'examples/screening/run_demo.py'
        self.assertTrue(script.is_file(), 'complete invented screening example is absent')
        with tempfile.TemporaryDirectory(prefix='screening-demo-') as temporary:
            out = Path(temporary).resolve() / 'new-demo'
            env = dict(os.environ); env.pop('PYTHONPATH', None); env['PATH'] = '/no-external-tools'
            started = datetime.now(timezone.utc)
            result = subprocess.run([sys.executable, '-B', '-S', str(script), '--out', str(out)],
                cwd='/', env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads(result.stdout)
            self.assertTrue(summary['b1_validation']['validated'])
            self.assertEqual(summary['scientific_status'], 'pending_human')
            self.assertFalse(summary['analysis_ready'])
            self.assertTrue((out / 'handoff/receipt.json').is_file())
            self.assertTrue((out / 'run/head.json').is_file())
            self.assertEqual(read(out / 'prepared/manifest.json')['jobs'][0]['task_kind'], 'metadata_inventory')
            self.assertEqual(read(out / 'prepared/manifest.json')['jobs'][0]['source_pins'][0]['path'], 'inputs/invented.txt')
            frozen = datetime.fromisoformat(read(out / 'prepared/manifest.json')['frozen_at'])
            self.assertGreaterEqual(frozen, started)
            self.assertLessEqual(frozen, datetime.now(timezone.utc))
            repeated = subprocess.run([sys.executable, '-B', '-S', str(script), '--out', str(out)],
                cwd='/', env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual(repeated.returncode, 2)


class B1ProcessBoundaryTests(unittest.TestCase):
    def test_timeout_bounds_reaping_closes_streams_and_keeps_original_detail(self):
        bridge = importlib.import_module('screening_bridge')
        streams = []
        writers = []
        for _ in range(2):
            reader, writer = os.pipe(); streams.append(os.fdopen(reader, 'rb')); writers.append(writer)
        process = mock.Mock(pid=987654, stdout=streams[0], stderr=streams[1])
        process.poll.return_value = 0  # Leader exited while descendant holds pipes.
        process.wait.side_effect = subprocess.TimeoutExpired('invented child', 1)
        try:
            with mock.patch.object(bridge.subprocess, 'Popen', return_value=process), \
                 mock.patch.object(bridge, 'B1_TIMEOUT_SECONDS', 0), \
                 mock.patch.object(bridge.os, 'killpg') as kill:
                with self.assertRaisesRegex(ValueError, 'timeout.*cleanup'):
                    bridge._run_b1(['validate', 'invented'], 'validate')
                kill.assert_called_once_with(process.pid, bridge.signal.SIGKILL)
            self.assertTrue(all(stream.closed for stream in streams))
            self.assertTrue(process.wait.call_args_list)
            self.assertTrue(all(call.kwargs.get('timeout') == 1 for call in process.wait.call_args_list))
        finally:
            for stream in streams: stream.close()
            for writer in writers: os.close(writer)

    def test_wait_timeout_after_closed_pipes_also_kills_and_bounded_reaps(self):
        bridge = importlib.import_module('screening_bridge')
        streams = []
        for _ in range(2):
            reader, writer = os.pipe(); os.close(writer); streams.append(os.fdopen(reader, 'rb'))
        process = mock.Mock(pid=987654, stdout=streams[0], stderr=streams[1])
        process.wait.side_effect = [subprocess.TimeoutExpired('invented child', 2), 0]
        try:
            with mock.patch.object(bridge.subprocess, 'Popen', return_value=process), \
                 mock.patch.object(bridge, 'B1_TIMEOUT_SECONDS', 2), \
                 mock.patch.object(bridge.os, 'killpg') as kill:
                with self.assertRaisesRegex(ValueError, 'timeout'):
                    bridge._run_b1(['validate', 'invented'], 'validate')
                kill.assert_called_once_with(process.pid, bridge.signal.SIGKILL)
            self.assertEqual(len(process.wait.call_args_list), 2)
            self.assertEqual(process.wait.call_args_list[-1].kwargs, {'timeout': 1})
            self.assertTrue(all(stream.closed for stream in streams))
        finally:
            for stream in streams: stream.close()
