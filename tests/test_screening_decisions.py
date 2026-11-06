"""Small, invented checkpoints; expected report sets are handwritten, not scientific truth."""
import copy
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
sys.path.insert(0, str(SCRIPTS))


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


class AvailabilityTests(unittest.TestCase):
    def test_minimal_checkpoint_api_exists(self):
        self.assertTrue((SCRIPTS / 'screening_decisions.py').is_file(), 'minimal S2b implementation is absent')


@unittest.skipUnless((SCRIPTS / 'screening_decisions.py').is_file(), 'implementation absent at first RED')
class ScreeningDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = importlib.import_module('screening_decisions')
        cls.temp = tempfile.TemporaryDirectory(prefix='screening-decisions-synthetic-')
        cls.base = Path(cls.temp.name).resolve()
        protocol = cls.base / 'search-protocol.json'
        protocol.write_bytes((ROOT / 'examples/search-records/protocol.json').read_bytes())
        source = cls.base / 'synthetic.csv'
        source.write_text('record_id,title,doi,year,authors,journal,abstract,url\n' + ''.join(
            '%s,Invented %s,,2020,,,,\n' % (i, i) for i in range(1, 10)))
        capture = cls.base / 'capture'
        pin = importlib.import_module('search_records').import_csv(protocol, 'q1', source, capture)
        definition = cls.base / 'registry-input.json'
        definition.write_bytes(encoded({'schema_version': 'screening-registry-input/1', 'parent': None,
            'captures': [{'adapter': 'csv', 'directory': str(capture), 'receipt_sha256': pin['sha256'], 'source_namespace': 'synthetic'}]}))
        cls.registry = cls.base / 'registry'
        cls.registry_pin = importlib.import_module('screening_registry').build_registry(definition, cls.registry)
        cls.refs = [row['ref'] for row in read(cls.registry / 'registry.json')['occurrences']]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.run = tempfile.TemporaryDirectory(prefix='checkpoint-test-', dir=self.base)
        self.addCleanup(self.run.cleanup)
        self.directory = Path(self.run.name)
        self.input = self.directory / 'input.json'
        self.out = self.directory / 'screening'
        self.value = {'schema_version': 'screening-input/1', 'registry': {'directory': str(self.registry),
            'receipt_sha256': self.registry_pin['sha256']}, 'parent': None,
            'protocol': {'protocol_id': 'invented', 'version': 1, 'approval_status': 'not_supplied',
                'criteria': [{'criterion_id': 'late', 'stage': 'title_abstract', 'description': 'Invented reason B', 'priority': 2},
                             {'criterion_id': 'early', 'stage': 'title_abstract', 'description': 'Invented reason A', 'priority': 1},
                             {'criterion_id': 'full', 'stage': 'fulltext', 'description': 'Invented fulltext reason', 'priority': 1}]},
            'reports': [self.report('r%d' % (i + 1), [ref]) for i, ref in enumerate(self.refs[:8])],
            'decisions': [], 'views': [{'view_id': 'human', 'layer': 'human_supplied', 'origin': 'synthetic', 'actor_ids': ['a', 'b']},
                                     {'view_id': 'ai', 'layer': 'ai_draft', 'origin': 'synthetic', 'actor_ids': ['model']},
                                     {'view_id': 'actual', 'layer': 'human_supplied', 'origin': 'actual_supplied', 'actor_ids': ['a']}]}
        # r7/r8 deliberately share one occurrence; r9 is explicitly local-only.
        self.value['reports'][7]['members'] = [self.refs[6]]
        self.value['reports'].append(self.report('r9', [], [{'source_id': 'local', 'sha256': 'a' * 64, 'bytes': 12}]))

    def report(self, name, members, sources=None):
        return {'report_id': name, 'members': copy.deepcopy(members), 'local_sources': sources or [], 'reason': 'Supplied synthetic mapping'}

    def decision(self, report, outcome, actor='a', stage='title_abstract', **changes):
        found = next(r for r in self.value['reports'] if r['report_id'] == report)
        source = found['members'][0]['occurrence_id'] if found['members'] else 'local'
        item = {'decision_id': 'd%d' % (len(self.value['decisions']) + 1), 'report_id': report,
                'stage': stage, 'actor_id': actor, 'layer': 'human_supplied', 'origin': 'synthetic', 'outcome': outcome,
                'criterion_ids': ['late', 'early'] if outcome == 'exclude' and stage == 'title_abstract' else (['full'] if outcome == 'exclude' else []),
                'pending_reason': 'missing_fulltext' if outcome == 'pending' else None,
                'reason': 'Invented supplied decision', 'evidence': [] if outcome == 'pending' else
                    [{'source_id': source, 'locator': 'Supplied section', 'read_scope': stage}]}
        item.update(changes)
        self.value['decisions'].append(item)
        return item

    def build(self):
        self.input.write_bytes(encoded(self.value))
        try:
            return self.module.build_screening(self.input, self.out)
        except NotImplementedError as error:
            self.fail(str(error))

    def populated(self):
        for r, outcome in [('r1', 'include'), ('r2', 'exclude'), ('r3', 'pending'), ('r5', 'include'), ('r9', 'include')]:
            self.decision(r, outcome)
            self.decision(r, outcome, 'b')
        self.decision('r5', 'exclude', 'b')  # duplicate actor, and disagreement
        self.decision('r6', 'include')  # missing actor b -> pending
        self.decision('r1', 'pending', stage='fulltext')
        self.decision('r2', 'include', stage='fulltext')  # retained but inapplicable
        self.decision('r4', 'include', actor='model', layer='ai_draft')

    def stage(self, counts, view='human', stage='title_abstract', origin='search_derived'):
        return next(v for v in counts['views'] if v['view_id'] == view)['stages'][stage][origin]

    def test_handwritten_partitions_membership_origins_and_exclusion_priority(self):
        self.populated()
        pin = self.build()
        counts = read(self.out / 'counts.json')
        stage = self.stage(counts)
        self.assertEqual(stage['denominator'], ['r1', 'r2', 'r3', 'r4', 'r5', 'r6'])
        self.assertEqual({k: stage[k] for k in ['include', 'exclude', 'pending', 'unassessed', 'conflicted']},
                         {'include': ['r1'], 'exclude': ['r2'], 'pending': ['r3', 'r6'], 'unassessed': ['r4'], 'conflicted': ['r5']})
        self.assertEqual(stage['exclusion_buckets'], {'early': ['r2']})
        self.assertEqual(self.stage(counts, origin='local_only')['include'], ['r9'])
        self.assertEqual(self.stage(counts, stage='fulltext')['denominator'], ['r1'])
        self.assertEqual(self.stage(counts, stage='fulltext')['pending'], ['r1'])
        self.assertEqual(self.stage(counts, view='ai')['include'], ['r4'])
        self.assertEqual(self.stage(counts, view='actual')['unassessed'], ['r1', 'r2', 'r3', 'r4', 'r5', 'r6'])
        reports = read(self.out / 'reports.json')
        self.assertEqual(reports['membership_conflicted'], ['r7', 'r8'])
        self.assertEqual(reports['unassigned_occurrences'], [self.refs[7], self.refs[8]])
        self.assertEqual(self.module.validate(self.out, pin['sha256'])['valid'], True)
        self.assertEqual(read(self.out / 'input.json')['registry']['directory'], 'registry/')

    def test_move_determinism_checkpoint_and_original_bytes_preserved(self):
        before = {p.relative_to(self.registry).as_posix(): p.read_bytes() for p in self.registry.rglob('*') if p.is_file()}
        first = self.build()
        self.out = self.directory / 'second'
        self.assertEqual(self.build(), first)
        for name, data in before.items():
            self.assertEqual((self.registry / name).read_bytes(), data)
            self.assertEqual((self.out / 'registry' / name).read_bytes(), data)
        moved = self.directory / 'moved'
        self.out.rename(moved)
        self.assertTrue(self.module.validate(moved, first['sha256'])['valid'])
        self.value['parent'] = {'receipt_sha256': first['sha256'], 'reason': 'Supplied history only'}
        self.out = self.directory / 'third'
        self.assertNotEqual(self.build()['sha256'], first['sha256'])
        self.assertTrue(self.module.validate(moved, first['sha256'])['valid'])

    def test_closed_shapes_refs_evidence_and_bool_reject(self):
        variants = []
        def change(fn):
            item = copy.deepcopy(self.value); fn(item); variants.append(item)
        change(lambda v: v.update(extra=True))
        change(lambda v: v['protocol'].update(version=True))
        change(lambda v: v['protocol']['criteria'][0].update(priority=1))
        change(lambda v: v['reports'][0]['members'][0].update(occurrence_id='unknown'))
        change(lambda v: v['reports'][0].update(members=[]))
        change(lambda v: v['reports'][0]['members'].append(copy.deepcopy(v['reports'][0]['members'][0])))
        change(lambda v: v['views'][0].update(actor_ids=['a', 'a']))
        change(lambda v: v['reports'][-1]['local_sources'][0].update(bytes=False))
        original = copy.deepcopy(self.value)
        for item in variants:
            self.value = item
            with self.subTest(item=item), self.assertRaises(ValueError): self.build()
            self.assertFalse(self.out.exists())
        self.value = original
        good = self.decision('r1', 'include')
        for field, value in [('evidence', []), ('criterion_ids', ['early']), ('pending_reason', 'unread'), ('report_id', 'unknown'), ('stage', 'bad')]:
            self.value['decisions'] = [{**good, field: value}]
            with self.subTest(field=field), self.assertRaises(ValueError): self.build()
        self.value['decisions'] = [{**good, 'stage': 'fulltext'}]
        with self.assertRaises(ValueError): self.build()
        self.value['decisions'] = [{**good, 'outcome': 'exclude', 'criterion_ids': ['full']}]
        with self.assertRaises(ValueError): self.build()

    def test_duplicate_actor_conflicts_even_identical_and_read_scope_is_supplied(self):
        self.value['views'][0]['actor_ids'] = ['a']
        self.decision('r1', 'include')
        self.decision('r1', 'include')
        self.decision('r2', 'pending', evidence=[{'source_id': self.refs[1]['occurrence_id'], 'locator': 'Unavailable', 'read_scope': 'not_read'}])
        self.build()
        stage = self.stage(read(self.out / 'counts.json'))
        self.assertEqual(stage['conflicted'], ['r1'])
        self.assertEqual(stage['pending'], ['r2'])
        self.assertEqual(stage['pending_annotations'], {'missing_fulltext': ['r2']})

    def test_tamper_extra_missing_symlink_and_reanchored_derived_forgery_reject(self):
        pin = self.build()
        counts = (self.out / 'counts.json').read_bytes()
        receipt = (self.out / 'receipt.json').read_bytes()
        forged = read(self.out / 'counts.json'); forged['views'][0]['stages']['title_abstract']['search_derived']['include'] = ['r1']
        raw = encoded(forged); (self.out / 'counts.json').write_bytes(raw)
        seal = json.loads(receipt)
        seal['files'] = [{**p, 'sha256': sha(raw), 'bytes': len(raw)} if p['path'] == 'counts.json' else p for p in seal['files']]
        (self.out / 'receipt.json').write_bytes(encoded(seal))
        with self.assertRaises(ValueError): self.module.validate(self.out, sha(encoded(seal)))
        (self.out / 'counts.json').write_bytes(counts); (self.out / 'receipt.json').write_bytes(receipt)
        (self.out / 'extra').write_text('unexpected')
        with self.assertRaises(ValueError): self.module.validate(self.out, pin['sha256'])
        (self.out / 'extra').unlink()
        (self.out / 'counts.json').unlink()
        with self.assertRaises(ValueError): self.module.validate(self.out, pin['sha256'])
        (self.out / 'counts.json').symlink_to(self.input)
        with self.assertRaises(ValueError): self.module.validate(self.out, pin['sha256'])

    def test_json_bounds_duplicate_keys_existing_output_overlap_and_source_symlink(self):
        self.input.write_bytes(b'{"schema_version":1,"schema_version":2}')
        with self.assertRaises(ValueError): self.module.build_screening(self.input, self.out)
        self.input.write_bytes(b'[' * 33 + b'0' + b']' * 33)
        with self.assertRaises(ValueError): self.module.build_screening(self.input, self.out)
        self.input.write_bytes(b' ' * (16 * 1024 * 1024 + 1))
        with self.assertRaises(ValueError): self.module.build_screening(self.input, self.out)
        self.out.mkdir(); (self.out / 'keep').write_text('keep')
        with self.assertRaises(ValueError): self.build()
        self.assertEqual((self.out / 'keep').read_text(), 'keep')
        self.out = self.registry / 'illegal-child'
        with self.assertRaises(ValueError): self.build()
        self.assertFalse(self.out.exists())
        linked = self.directory / 'registry-link'; linked.symlink_to(self.registry, target_is_directory=True)
        self.value['registry']['directory'] = str(linked)
        self.out = self.directory / 'bad-source'
        with self.assertRaises(ValueError): self.build()

    def test_write_failure_cleanup_and_source_change_before_publication(self):
        original = self.module._write_file
        def fail(root, name, data, owned):
            original(root, name, data, owned)
            if name == 'counts.json': raise OSError('injected write failure')
        with mock.patch.object(self.module, '_write_file', side_effect=fail):
            with self.assertRaisesRegex(ValueError, 'injected write failure'): self.build()
        self.assertFalse(self.out.exists())
        source = self.registry / 'candidates.json'
        before = source.read_bytes()
        def change(root, name, data, owned):
            original(root, name, data, owned)
            if name == 'counts.json': source.write_bytes(before + b' ')
        try:
            with mock.patch.object(self.module, '_write_file', side_effect=change):
                with self.assertRaises(ValueError): self.build()
            self.assertFalse(self.out.exists())
        finally: source.write_bytes(before)

    def test_resource_caps_are_enforced_before_publication(self):
        for name, limit in [('MAX_REPORTS', 8), ('MAX_VIEWS', 2), ('MAX_REPORT_VIEW_STAGES', 53),
                            ('MAX_EDGES', 7), ('MAX_CLOSURE_BYTES', 100), ('MAX_FILES', 5), ('MAX_DERIVED_BYTES', 100),
                            ('MAX_JSON_NODES', 20), ('MAX_STRING_BYTES', 8)]:
            with self.subTest(limit=name), mock.patch.object(self.module, name, limit):
                with self.assertRaises(ValueError): self.build()
            self.assertFalse(self.out.exists())
        self.decision('r1', 'include')
        with mock.patch.object(self.module, 'MAX_DECISIONS', 0):
            with self.assertRaises(ValueError): self.build()
        for bad in [b'{"x":NaN}', b'{"x":1e999}', b'{"x":"\\ud800"}', b'{"x":"' + b'x' * (1024 * 1024 + 1) + b'"}']:
            self.input.write_bytes(bad)
            with self.assertRaises(ValueError): self.module.build_screening(self.input, self.out)

    def test_numeric_tokens_are_bounded_before_integer_conversion(self):
        with self.assertRaisesRegex(ValueError, 'number token'):
            self.module._json(b'{"version":' + b'1' * 129 + b'}', 'invented input', True)

    def test_inventory_paths_have_finite_length_and_depth(self):
        for path in ['a/' * 17 + 'file', 'a' * 4097]:
            with self.subTest(path_length=len(path)), self.assertRaisesRegex(ValueError, 'inventory path'):
                self.module._pin_list([{'path': path, 'sha256': 'a' * 64, 'bytes': 0}])

    def test_ambiguous_member_id_requires_unique_declared_local_source(self):
        # Same literal occurrence_id in distinct validated captures is ambiguous.
        # Use a small synthetic registry projection solely for this lexical source rule.
        registry = read(self.registry / 'registry.json')
        extra = copy.deepcopy(registry['occurrences'][0]); extra['ref']['capture_sha256'] = 'b' * 64
        registry['occurrences'].append(extra)
        self.value['reports'][0]['members'].append(extra['ref'])
        self.decision('r1', 'include')
        with self.assertRaises(ValueError): self.module._derive(self.value, registry)
        self.value['reports'][0]['local_sources'] = [{'source_id': 'unique-pdf', 'sha256': 'c' * 64, 'bytes': 100}]
        self.value['decisions'][0]['evidence'][0]['source_id'] = 'unique-pdf'
        result = self.module._derive(self.value, registry)
        self.assertEqual(self.stage(result['counts.json'])['pending'], ['r1'])

    def test_normalized_input_must_fit_portable_input_limit(self):
        # Pretty canonical input expands a compact supplied file. It must remain replayable.
        raw = json.dumps(self.value, separators=(',', ':')).encode()
        self.input.write_bytes(raw)
        with mock.patch.object(self.module, 'MAX_INPUT_BYTES', len(raw) + 1):
            with self.assertRaisesRegex(ValueError, 'normalized input'):
                self.module.build_screening(self.input, self.out)
        self.assertFalse(self.out.exists())

    def test_validate_input_limit_rejects_before_read_or_parse(self):
        pin = self.build()
        size = (self.out / 'input.json').stat().st_size
        original = self.module._read_file
        def guard(path, maximum):
            if Path(path) == self.out / 'input.json':
                self.fail('validator consumed oversized input before checking its pin')
            return original(path, maximum)
        with mock.patch.object(self.module, 'MAX_INPUT_BYTES', size - 1), mock.patch.object(self.module, '_read_file', side_effect=guard):
            with self.assertRaisesRegex(ValueError, 'input byte limit'):
                self.module.validate(self.out, pin['sha256'])

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX FIFO replacement check')
    def test_regular_replaced_with_fifo_cannot_block_open(self):
        selected = self.directory / 'replace-before-open'
        selected.write_bytes(b'ordinary regular bytes')
        original_open = os.open
        def swap(path, flags, *args, **kwargs):
            if Path(path) == selected:
                selected.unlink(); os.mkfifo(selected)
            return original_open(path, flags, *args, **kwargs)
        with mock.patch.object(self.module.os, 'open', side_effect=swap), mock.patch.object(Path, 'open', side_effect=AssertionError('blocking path.open is not permitted')):
            with self.assertRaisesRegex(ValueError, 'changed|nonregular'):
                self.module._read_file(selected, 100)

    def test_cli_normal_and_no_site_success_and_bounded_errors(self):
        self.input.write_bytes(encoded(self.value))
        for flag in [[], ['-S']]:
            out = self.directory / ('cli' + ('-S' if flag else ''))
            cmd = [sys.executable, '-B'] + flag + [str(SCRIPTS / 'screening_decisions.py')]
            result = subprocess.run(cmd + ['build', '--input', str(self.input), '--out', str(out)], capture_output=True, timeout=120)
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            pin = json.loads(result.stdout)
            result = subprocess.run(cmd + ['validate', str(out), '--expected-sha256', pin['sha256']], capture_output=True, timeout=120)
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            result = subprocess.run(cmd + ['validate', str(out), '--expected-sha256', '0' * 64], capture_output=True, timeout=120)
            self.assertEqual((result.returncode, result.stdout), (2, b''))
            self.assertLessEqual(len(result.stderr), 2048)


if __name__ == '__main__':
    unittest.main()
