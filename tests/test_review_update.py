"""Incremental updates over actual canonical screening/registry checkpoints."""
import copy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-literature-search/scripts'
sys.path[:0] = [str(ROOT), str(SCRIPTS)]
SPEC = importlib.util.find_spec('research_pipeline.review_update')
UPDATE = importlib.import_module('research_pipeline.review_update') if SPEC else None
NATIVE = importlib.import_module('screening_decisions')
REGISTRY = importlib.import_module('screening_registry')
SEARCH = importlib.import_module('search_records')


def raw(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def tree(path):
    return {str(p.relative_to(path)): p.read_bytes() for p in path.rglob('*') if p.is_file()}


class ReviewUpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='review-update-synthetic-')
        cls.base = Path(cls.tmp.name).resolve()
        protocol = cls.base / 'protocol.json'
        protocol.write_bytes((ROOT / 'examples/search-records/protocol.json').read_bytes())
        captures = []
        for index, title in enumerate(['Invented first report', 'Invented changed metadata'], 1):
            csv = cls.base / ('input%d.csv' % index)
            csv.write_text('record_id,title,doi,year,authors,journal,abstract,url\n%d,%s,,2020,,,,\n' % (index, title))
            out = cls.base / ('capture%d' % index)
            pin = SEARCH.import_csv(protocol, 'q1', csv, out)
            captures.append(dict(adapter='csv', directory=str(out), receipt_sha256=pin['sha256'], source_namespace='synthetic'))
        cls.registries = []
        for index, entries in enumerate([captures[:1], captures, captures[1:]], 1):
            definition = cls.base / ('registry%d-input.json' % index)
            definition.write_bytes(raw(dict(schema_version='screening-registry-input/1', parent=None, captures=entries)))
            out = cls.base / ('registry%d' % index)
            pin = REGISTRY.build_registry(definition, out)
            cls.registries.append((out, pin))
        cls.old_ref = read(cls.registries[0][0] / 'registry.json')['occurrences'][0]['ref']
        cls.new_ref = read(cls.registries[2][0] / 'registry.json')['occurrences'][0]['ref']

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.assertIsNotNone(UPDATE, 'incremental screening update implementation missing')
        self.tmpcase = tempfile.TemporaryDirectory(dir=self.base); self.addCleanup(self.tmpcase.cleanup)
        self.root = Path(self.tmpcase.name)
        self.source = self.root / 'original.pdf'; self.source.write_bytes(b'%PDF synthetic original bytes; not a real study')
        self.protocol = dict(protocol_id='synthetic', version=1, approval_status='not_supplied', criteria=[
            dict(criterion_id='ta', stage='title_abstract', description='Invented TA rule', priority=1),
            dict(criterion_id='ft', stage='fulltext', description='Invented FT rule', priority=1)])
        sourcepin = dict(source_id='pdf', sha256=sha(self.source.read_bytes()), bytes=self.source.stat().st_size)
        report = dict(report_id='r1', members=[copy.deepcopy(self.old_ref)], local_sources=[sourcepin], reason='Explicit synthetic report mapping')
        self.old = dict(schema_version='screening-input/1', parent=None,
            registry=dict(directory=str(self.registries[0][0]), receipt_sha256=self.registries[0][1]['sha256']),
            protocol=self.protocol, reports=[report], views=[dict(view_id='ai', layer='ai_draft', origin='synthetic', actor_ids=['model'])],
            decisions=[dict(decision_id=stage, report_id='r1', stage=stage, actor_id='model', layer='ai_draft',
                origin='synthetic', outcome='include', criterion_ids=[], pending_reason=None,
                reason='Synthetic supplied reading declaration', evidence=[dict(source_id=self.old_ref['occurrence_id'] if stage == 'title_abstract' else 'pdf', locator='Synthetic location', read_scope=stage)])
                for stage in ['title_abstract', 'fulltext']])
        definition = self.root / 'previous-input.json'; definition.write_bytes(raw(self.old))
        self.previous = self.root / 'previous'; pin = NATIVE.build_screening(definition, self.previous)
        self.request = dict(schema_version='screening-update-input/1',
            previous=dict(directory=str(self.previous), receipt_sha256=pin['sha256']),
            registry=dict(directory=str(self.registries[1][0]), receipt_sha256=self.registries[1][1]['sha256']),
            protocol=None, reason='Explicit synthetic incremental update', reports=copy.deepcopy(self.old['reports']),
            sources=[dict(report_id='r1', source_id='pdf', path=str(self.source), sha256=sourcepin['sha256'], bytes=sourcepin['bytes'])])
        self.definition = self.root / 'update-input.json'; self.out = self.root / 'update'

    def build(self):
        self.definition.write_bytes(raw(self.request))
        return UPDATE.build_update(self.definition, self.out)

    def successor(self):
        return read(self.out / 'successor/input.json')

    def test_unchanged_native_decisions_reuse_and_explicit_parent_authority(self):
        pin = self.build()
        self.assertEqual(self.successor()['decisions'], self.old['decisions'])
        delta = read(self.out / 'delta.json')
        self.assertEqual(delta['carried_decision_ids'], ['fulltext', 'title_abstract'])
        self.assertEqual(delta['invalidated_decisions'], [])
        self.assertEqual(delta['ancestor_check'], 'explicit_previous_closure_checked')
        status = UPDATE.validate(self.out, pin['sha256'])
        self.assertTrue(status['valid'])
        self.assertEqual(status['native_parent_check'], 'supplied_not_checked')
        self.assertEqual(NATIVE.validate(self.out / 'successor')['parent_check'], 'supplied_not_checked')
        self.assertEqual(tree(self.previous), tree(self.out / 'previous'))
        self.assertEqual((self.out / 'sources/0001.bin').read_bytes(), self.source.read_bytes())

    def test_changed_pdf_invalidates_fulltext_only_and_keeps_unassessed(self):
        self.source.write_bytes(b'%PDF synthetic revised bytes')
        self.request['reports'][0]['local_sources'][0].update(sha256=sha(self.source.read_bytes()), bytes=self.source.stat().st_size)
        self.request['sources'][0].update(sha256=sha(self.source.read_bytes()), bytes=self.source.stat().st_size)
        self.build()
        self.assertEqual([d['decision_id'] for d in self.successor()['decisions']], ['title_abstract'])
        delta = read(self.out / 'delta.json')
        self.assertEqual(delta['invalidated_decisions'], [dict(decision_id='fulltext', report_id='r1', reasons=['local_sources_changed'])])
        counts = read(self.out / 'successor/counts.json')['views'][0]['stages']['fulltext']['search_derived']
        self.assertEqual(counts['unassessed'], ['r1'])
        self.assertEqual(counts['exclude'], [])

    def test_source_removal_invalidates_fulltext_without_access_gap_exclusion(self):
        self.request['reports'][0]['local_sources'] = []; self.request['sources'] = []
        self.build()
        self.assertEqual([d['decision_id'] for d in self.successor()['decisions']], ['title_abstract'])
        self.assertEqual(read(self.out / 'successor/counts.json')['views'][0]['stages']['fulltext']['search_derived']['unassessed'], ['r1'])

    def test_changed_members_or_protocol_requires_reassessment(self):
        for change in ['members', 'criteria']:
            with self.subTest(change=change):
                saved = copy.deepcopy(self.request)
                if change == 'members': self.request['reports'][0]['members'] = [self.new_ref]
                else:
                    self.request['protocol'] = copy.deepcopy(self.protocol)
                    self.request['protocol']['criteria'][0]['description'] = 'Revised criteria'
                self.out = self.root / change; self.build()
                self.assertEqual(self.successor()['decisions'], [])
                self.assertEqual(len(read(self.out / 'delta.json')['invalidated_decisions']), 2)
                self.request = saved

    def test_ta_citing_changed_local_fulltext_requires_rereading_too(self):
        self.old['decisions'][0]['evidence'][0].update(source_id='pdf', read_scope='fulltext')
        definition = self.root / 'local-evidence-input.json'; definition.write_bytes(raw(self.old))
        self.previous = self.root / 'local-evidence-previous'
        pin = NATIVE.build_screening(definition, self.previous)
        self.request['previous'] = dict(directory=str(self.previous), receipt_sha256=pin['sha256'])
        self.source.write_bytes(b'%PDF changed source for title abstract evidence')
        changed = dict(sha256=sha(self.source.read_bytes()), bytes=self.source.stat().st_size)
        self.request['reports'][0]['local_sources'][0].update(changed)
        self.request['sources'][0].update(changed)
        self.build()
        self.assertEqual(self.successor()['decisions'], [])
        self.assertEqual([d['decision_id'] for d in read(self.out / 'delta.json')['invalidated_decisions']], ['fulltext', 'title_abstract'])

    def test_new_report_sharing_old_member_invalidates_old_ownership(self):
        self.request['reports'].append(dict(report_id='r2', members=[self.old_ref], local_sources=[], reason='Explicit conflicting mapping'))
        self.build()
        self.assertEqual(self.successor()['decisions'], [])
        invalidated = read(self.out / 'delta.json')['invalidated_decisions']
        self.assertTrue(all(d['reasons'] == ['membership_ownership_changed'] for d in invalidated))
        self.assertEqual(read(self.out / 'successor/reports.json')['membership_conflicted'], ['r1', 'r2'])

    def test_full_explicit_new_report_stays_unassessed_without_identity_merge(self):
        self.request['reports'].append(dict(report_id='r2', members=[self.new_ref], local_sources=[], reason='Explicit new separate report'))
        self.build()
        self.assertEqual(read(self.out / 'delta.json')['new_report_ids'], ['r2'])
        ta = read(self.out / 'successor/counts.json')['views'][0]['stages']['title_abstract']['search_derived']
        self.assertEqual(ta['unassessed'], ['r2'])
        self.assertEqual(ta['include'], ['r1'])

    def test_missing_old_report_capture_or_actual_source_pin_rejected(self):
        for change in ['report', 'capture', 'source', 'badpin', 'wrongancestor']:
            with self.subTest(change=change):
                saved = copy.deepcopy(self.request)
                if change == 'report': self.request['reports'] = []
                elif change == 'capture': self.request['registry'] = dict(directory=str(self.registries[2][0]), receipt_sha256=self.registries[2][1]['sha256'])
                elif change == 'source': self.request['sources'] = []
                elif change == 'badpin': self.request['sources'][0]['sha256'] = '0' * 64
                else: self.request['previous']['receipt_sha256'] = '0' * 64
                with self.assertRaises(ValueError): self.build()
                self.assertFalse(self.out.exists())
                self.request = saved

    def test_sources_and_prior_checkpoints_untouched_nooverwrite_or_overlap(self):
        before = tree(self.previous); data = self.source.read_bytes()
        self.build(); output = tree(self.out)
        with self.assertRaises(ValueError): self.build()
        self.assertEqual(tree(self.out), output)
        self.out = self.previous / 'bad-child'
        with self.assertRaises(ValueError): self.build()
        self.assertEqual(tree(self.previous), before); self.assertEqual(self.source.read_bytes(), data)

    def test_external_and_reanchored_semantic_tamper_rejected(self):
        pin = self.build()
        with self.assertRaises(ValueError): UPDATE.validate(self.out, '0' * 64)
        delta = read(self.out / 'delta.json'); delta['carried_decision_ids'] = []
        changed = raw(delta); (self.out / 'delta.json').write_bytes(changed)
        receipt = read(self.out / 'receipt.json')
        receipt['files'] = [dict(p, sha256=sha(changed), bytes=len(changed)) if p['path'] == 'delta.json' else p for p in receipt['files']]
        receipt_raw = raw(receipt); (self.out / 'receipt.json').write_bytes(receipt_raw)
        with self.assertRaisesRegex(ValueError, 'replay|delta'): UPDATE.validate(self.out, sha(receipt_raw))

    def test_relocation_outside_git_cli_no_site_and_closed_inventory(self):
        pin = self.build()
        moved = self.root / 'moved'; shutil.copytree(self.out, moved)
        self.source.unlink(); shutil.rmtree(self.previous)
        portable = self.root / 'portable-package'
        (portable / 'research_pipeline').mkdir(parents=True)
        scripts = portable / 'skills/ecology-literature-search/scripts'; scripts.mkdir(parents=True)
        for name in ['__init__.py', 'review_update.py']:
            shutil.copyfile(ROOT / 'research_pipeline' / name, portable / 'research_pipeline' / name)
        for name in (*REGISTRY._NAMES, 'screening_decisions'):
            shutil.copyfile(SCRIPTS / (name + '.py'), scripts / (name + '.py'))
        command = [sys.executable, '-B', '-S', str(portable / 'research_pipeline/review_update.py'), 'validate', str(moved), '--expected-sha256', pin['sha256']]
        result = subprocess.run(command, cwd=self.root, capture_output=True, timeout=120)
        self.assertEqual((result.returncode, result.stderr), (0, b''))
        self.assertTrue(json.loads(result.stdout)['valid'])
        (moved / 'extra').write_bytes(b'unexpected')
        with self.assertRaises(ValueError): UPDATE.validate(moved, pin['sha256'])

    def test_cli_no_site_build_matches_api_and_rejects_wrong_sha(self):
        pin = self.build()
        command = [sys.executable, '-B', '-S', str(ROOT / 'research_pipeline/review_update.py')]
        cli_out = self.root / 'cli-build'
        result = subprocess.run(command + ['build', '--input', str(self.definition), '--out', str(cli_out)], cwd=self.root, capture_output=True, timeout=120)
        self.assertEqual((result.returncode, result.stderr), (0, b''))
        self.assertEqual(json.loads(result.stdout), pin)
        result = subprocess.run(command + ['validate', str(cli_out), '--expected-sha256', '0' * 64], cwd=self.root, capture_output=True, timeout=120)
        self.assertEqual((result.returncode, result.stdout), (2, b''))
        self.assertLessEqual(len(result.stderr), 2048)

    def test_malformed_anchored_checkpoint_is_bounded_value_error(self):
        malformed = b'{}\n'
        (self.previous / 'receipt.json').write_bytes(malformed)
        self.request['previous']['receipt_sha256'] = sha(malformed)
        with self.assertRaises(ValueError): self.build()
        self.assertFalse(self.out.exists())

    def test_changed_source_before_publication_cleans_owned_output(self):
        original = NATIVE._write_file
        def change(root, name, content, owned):
            original(root, name, content, owned)
            if Path(root) == self.out and name == 'delta.json':
                self.source.write_bytes(b'synthetic concurrent replacement')
        with patch.object(NATIVE, '_write_file', side_effect=change):
            with self.assertRaisesRegex(ValueError, 'changed|byte limit|nonregular'): self.build()
        self.assertFalse(self.out.exists())

    def test_reanchored_local_source_and_native_successor_tamper_rejected(self):
        self.build()
        for name in ['sources/0001.bin', 'successor/decisions.json']:
            with self.subTest(name=name):
                saved = tree(self.out)
                changed = b'forged retained bytes'
                (self.out / name).write_bytes(changed)
                receipt = read(self.out / 'receipt.json')
                receipt['files'] = [dict(p, sha256=sha(changed), bytes=len(changed)) if p['path'] == name else p for p in receipt['files']]
                pinned = raw(receipt); (self.out / 'receipt.json').write_bytes(pinned)
                with self.assertRaises(ValueError): UPDATE.validate(self.out, sha(pinned))
                for item, content in saved.items(): (self.out / item).write_bytes(content)

    def test_bounds_symlinks_duplicate_keys_and_source_change_rejected(self):
        self.definition.write_bytes(b'{"schema_version":1,"schema_version":2}')
        with self.assertRaises(ValueError): UPDATE.build_update(self.definition, self.out)
        linked = self.root / 'link.pdf'; linked.symlink_to(self.source)
        self.request['sources'][0]['path'] = str(linked)
        with self.assertRaises(ValueError): self.build()
        self.request['sources'][0]['path'] = str(self.source)
        for limit in ['MAX_SOURCE_BYTES', 'MAX_TOTAL_BYTES', 'MAX_FILES', 'MAX_SOURCES']:
            with self.subTest(limit=limit), patch.object(UPDATE, limit, 0):
                with self.assertRaises(ValueError): self.build()
            self.assertFalse(self.out.exists())


if __name__ == '__main__': unittest.main()
