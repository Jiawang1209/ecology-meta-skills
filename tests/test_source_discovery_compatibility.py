"""Source-first revision preserves the exact 52e closure without executing archived code."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_batch_jobs
import test_usability_compatibility as previous
import trusted_artifact_profiles as profiles

ROOT = previous.ROOT
SCRIPTS = ROOT / previous.SKILL / 'scripts'
PARENT = '52e075296f236e21105dfdee6c51d7498b035d36'
PREFIX = 'legacy-source-discovery-pre-'
COUNTS_HASHES = {'runtime': (57, 'ebab55a8b0196fea255d0b3d2d5838d16b5f5435697a42f190106c7e6bab3e92'), 'collection': (41, 'bdad9bbb3302629c9c24dbb0aa65537c59afca7b283d60ed2a8f0cd8e3407b96'), 'predictions': (42, 'ed7bda6fb3cda7bdd25fed1ceaf00c62bbd529db8850fc577d105c970a32e3f0')}


class SourceDiscoveryCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = previous.sources_from_git(PARENT, 58)
        cls.inventories = previous.inventories(cls.sources)

    write_profile = previous.UsabilityCompatibilityTests.write_profile
    runtime = staticmethod(previous.UsabilityCompatibilityTests.runtime)

    def test_current_closure_changes_only_reviewed_source_discovery_route(self):
        # The historical delta is measured at the last reviewed pre-blind commit.
        runtime = previous.inventories(previous.sources_from_git(
            '59cbad99da416e67d13c899ce1a83f8ac435fe97', 58))['runtime']
        old = {pin['path']: pin for pin in self.inventories['runtime']}
        instructions = [pin for pin in runtime if not pin['path'].endswith('.py')]
        self.assertEqual(instructions, profiles.PRE_BLIND_INSTRUCTION_PINS)
        self.assertEqual(profiles.PRE_SOURCE_DISCOVERY_INSTRUCTION_PINS,
                         [pin for pin in self.inventories['runtime'] if not pin['path'].endswith('.py')])
        self.assertEqual((len(runtime), len(instructions)), (57, 16))
        self.assertEqual([p['path'] for p in instructions if p != old[p['path']]],
                         ['runtime/skill/references/dual-agent-review.md'])
        self.assertEqual([p['path'] for p in runtime if p['path'].endswith('.py') and p != old[p['path']]],
                         ['runtime/skill/scripts/trusted_artifact_profiles.py'])

    def test_exact_old_profiles_match_independent_immutable_inventories(self):
        self.assertTrue(hasattr(profiles, 'SOURCE_DISCOVERY_PRE_RUNTIMES'), 'f665 autonomous compatibility missing')
        for kind, (count, digest) in COUNTS_HASHES.items():
            group = profiles.SOURCE_DISCOVERY_PRE_RUNTIMES if kind == 'runtime' else profiles.SOURCE_DISCOVERY_PRE_ARCHIVES
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual((len(profile['pins']), hashlib.sha256(previous.canonical(profile['pins'])).hexdigest()),
                             (count, digest))
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                pins = self.write_profile(root, kind)
                with patch.object(subprocess, 'run', side_effect=AssertionError('Archived code must remain inert')):
                    identity = (profiles.match_runtime_profile(root, self.runtime(pins), scripts=SCRIPTS)
                                if kind == 'runtime' else profiles.match_archive_profile(
                                    root, pins, kind, scripts=SCRIPTS, evaluator=ROOT / 'benchmarks/evaluate_extraction.py'))
                self.assertEqual(identity, PREFIX + kind)

    def test_repinned_unknown_old_document_and_script_are_rejected(self):
        # The physical files and every supplied pin agree; only trust admission must reject them.
        for kind, suffix in (('runtime', '/dual-agent-review.md'), ('runtime', '/extraction.py'),
                             ('collection', '/extraction.py'), ('predictions', '/evaluate_extraction.py')):
            with self.subTest(kind=kind, suffix=suffix), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                pins = self.write_profile(root, kind)
                selected = next(pin for pin in pins if pin['path'].endswith(suffix))
                path = root / selected['path']
                path.write_bytes(path.read_bytes() + b'\n# Unreviewed handoff mutation\n')
                selected.update(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                with self.assertRaisesRegex(ValueError, 'Untrusted'):
                    if kind == 'runtime':
                        profiles.match_runtime_profile(root, self.runtime(pins), scripts=SCRIPTS)
                    else:
                        profiles.match_archive_profile(root, pins, kind, scripts=SCRIPTS,
                                                       evaluator=ROOT / 'benchmarks/evaluate_extraction.py')

    def test_finite_pairs_and_creator_alias_require_exact_old_implementation(self):
        self.assertTrue(hasattr(profiles, 'SOURCE_DISCOVERY_PRE_PAIRS'), 'f665 autonomous pairs missing')
        self.assertEqual(len(profiles.SOURCE_DISCOVERY_PRE_PAIRS), 56)
        for pair in profiles.SOURCE_DISCOVERY_PRE_PAIRS:
            self.assertEqual(profiles.admit_pair(*pair), pair[-1])
        for kind in ('collection', 'predictions'):
            policy, contract = (('batch-collection/1', profiles.COLLECTION_DERIVATION)
                                if kind == 'collection' else (profiles.POLICY, profiles.DERIVATION))
            self.assertEqual(profiles.archive_contract(PREFIX + kind, kind), profiles.CONTRACTS[kind])
            for pair in (('current-runtime', PREFIX + kind, policy, contract),
                         (PREFIX + 'runtime', 'legacy-handoff-pre-' + kind, policy, contract),
                         (PREFIX + 'runtime', PREFIX + kind, 'unknown', contract)):
                with self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(*pair)
        pins = [dict(p, path='implementation/' + Path(p['path']).name) for p in self.inventories['predictions']]
        members = [p['path'] for p in pins]
        expected = dict(runtime_profile_id=PREFIX + 'runtime', archive_profile_id=PREFIX + 'predictions', validated=True)
        recorded = dict(expected, runtime_profile_id='current-runtime', archive_profile_id='current-predictions')
        self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, pins, members), recorded)
        for altered, paths in ((pins[:-1], members[:-1]), (pins, members[:-1]),
                               ([dict(p, sha256='0' * 64) if i == 0 else p for i, p in enumerate(pins)], members)):
            self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, altered, paths), expected)

    def test_old_b1_and_predictions_replay_after_move_without_git_or_site(self):
        fixture = test_batch_jobs.BatchJobsTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        source = fixture.root / 'old-source'
        for name, raw in self.sources.items():
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        env = dict(os.environ, PATH='')
        env.pop('PYTHONPATH', None)
        def command(script, *args):
            result = subprocess.run([sys.executable, '-B', '-S', '-E', '-s', str(script), *map(str, args)],
                                    cwd=fixture.root, env=env, text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return json.loads(result.stdout)
        command(source / previous.SKILL / 'scripts/batch_jobs.py', 'init', fixture.manifest_path, '--out', fixture.run)
        old = command(source / 'benchmarks/evaluate_extraction.py', 'freeze', '--run', fixture.run,
                      '--out', fixture.root / 'old-predictions')
        before = {p.relative_to(fixture.root).as_posix(): p.read_bytes()
                  for root in (fixture.run, fixture.root / 'old-predictions') for p in root.rglob('*') if p.is_file()}
        shutil.rmtree(source)
        moved = fixture.root / 'moved'
        moved.mkdir()
        fixture.run.rename(moved / 'run')
        (fixture.root / 'old-predictions').rename(moved / 'predictions')
        self.assertTrue(command(SCRIPTS / 'batch_jobs.py', 'validate', moved / 'run')['validated'])
        replay = command(ROOT / 'benchmarks/evaluate_extraction.py', 'validate',
                         '--predictions', moved / 'predictions/predictions.json', '--predictions-sha256', old['sha256'])
        self.assertEqual((replay['runtime_profile_id'], replay['archive_profile_id']),
                         (PREFIX + 'runtime', PREFIX + 'predictions'))
        self.assertEqual(before, {old_name + '/' + p.relative_to(moved / new_name).as_posix(): p.read_bytes()
                                 for old_name, new_name in (('run', 'run'), ('old-predictions', 'predictions'))
                                 for p in (moved / new_name).rglob('*') if p.is_file()})


if __name__ == '__main__':
    unittest.main()
