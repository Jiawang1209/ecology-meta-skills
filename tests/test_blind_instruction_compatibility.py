"""Reviewed blind-control instructions preserve an inert, finite baseline closure."""
import ast
import copy
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_usability_compatibility as previous
import trusted_artifact_profiles as profiles

ROOT = previous.ROOT
SCRIPTS = ROOT / previous.SKILL / 'scripts'
PARENT = '59cbad99da416e67d13c899ce1a83f8ac435fe97'
PREFIX = 'legacy-blind-pre-'
COUNTS_HASHES = {
    'runtime': (57, '336c4ab579271adf949d04a074a5071307a2169d4cc4bf0a39995588057ad269'),
    'collection': (41, '78a6655b938b0ddcce094321a8cc7ce09d2644a93243e2dede52fb64af4b4ec2'),
    'predictions': (42, 'adf98a3c3a734cb90e9e6659bea6d7e72f6b18d1c1fb493c6264b31bb67a29af'),
}


class BlindInstructionCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = previous.sources_from_git(PARENT, 58)
        cls.inventories = previous.inventories(cls.sources)

    write_profile = previous.UsabilityCompatibilityTests.write_profile
    runtime = staticmethod(previous.UsabilityCompatibilityTests.runtime)

    def test_registry_append_preserves_all_prior_definitions_and_authentication_code(self):
        old = self.sources[previous.SKILL + 'scripts/trusted_artifact_profiles.py']
        self.assertTrue((SCRIPTS / 'trusted_artifact_profiles.py').read_bytes().startswith(old))
        # This reader also checks every old global value, pair and creator
        # against today's registry, before returning the immutable authority.
        authority = previous.pre_blind_authority()
        for name in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES'):
            for identity, value in vars(authority)[name].items():
                self.assertEqual(getattr(profiles, name)[identity], value)

    def test_current_closure_changes_only_two_reviewed_documents_and_registry(self):
        # This delta belongs to the immutable reviewed blind-instruction epoch.
        reviewed = 'ad9d02f1c4eae8b1845c686b6e5ccce145e23eeb'
        runtime = previous.inventories(previous.sources_from_git(reviewed, 58))['runtime']
        old = {p['path']: p for p in self.inventories['runtime']}
        instructions = [p for p in runtime if not p['path'].endswith('.py')]
        self.assertEqual(instructions, profiles.PRE_PDF_TABLE_INSTRUCTION_PINS)
        self.assertEqual(profiles.PRE_BLIND_INSTRUCTION_PINS,
                         [p for p in self.inventories['runtime'] if not p['path'].endswith('.py')])
        self.assertEqual((len(runtime), len(instructions)), (57, 16))
        self.assertEqual([p['path'] for p in instructions if p != old[p['path']]],
                         ['runtime/skill/SKILL.md', 'runtime/skill/references/ecology-coding.md'])
        self.assertEqual([p['path'] for p in runtime if p['path'].endswith('.py') and p != old[p['path']]],
                         ['runtime/skill/scripts/trusted_artifact_profiles.py'])

    def test_exact_baseline_profiles_match_independent_git_blob_inventories(self):
        for kind, (count, digest) in COUNTS_HASHES.items():
            group = profiles.LEGACY_RUNTIMES if kind == 'runtime' else profiles.LEGACY_ARCHIVES
            self.assertIn(PREFIX + kind, group)
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual((len(profile['pins']), hashlib.sha256(previous.canonical(profile['pins'])).hexdigest()),
                             (count, digest))
            with tempfile.TemporaryDirectory() as temporary:
                original = Path(temporary).resolve() / 'original'
                pins = self.write_profile(original, kind)
                root = original.with_name('moved')
                original.rename(root)
                before = {p['path']: (root / p['path']).read_bytes() for p in pins}
                with patch.object(subprocess, 'run', side_effect=AssertionError('Archived code stays inert')):
                    identity = (profiles.match_runtime_profile(root, self.runtime(pins), scripts=SCRIPTS)
                                if kind == 'runtime' else profiles.match_archive_profile(
                                    root, pins, kind, scripts=SCRIPTS, evaluator=ROOT / 'benchmarks/evaluate_extraction.py'))
                self.assertEqual(identity, PREFIX + kind)
                self.assertEqual(before, {p['path']: (root / p['path']).read_bytes() for p in pins})

    def test_repinned_unreviewed_documents_scripts_and_mixed_closures_are_rejected(self):
        for kind, suffix in (('runtime', '/SKILL.md'), ('runtime', '/ecology-coding.md'),
                             ('runtime', '/extraction.py'), ('collection', '/extraction.py'),
                             ('predictions', '/evaluate_extraction.py')):
            with self.subTest(kind=kind, suffix=suffix), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                pins = self.write_profile(root, kind)
                selected = next(p for p in pins if p['path'].endswith(suffix))
                path = root / selected['path']
                path.write_bytes(path.read_bytes() + b'\n# Unreviewed, fully repinned mutation\n')
                selected.update(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                with patch.object(subprocess, 'run', side_effect=AssertionError('Archived code stays inert')):
                    with self.assertRaisesRegex(ValueError, 'Untrusted'):
                        if kind == 'runtime':
                            profiles.match_runtime_profile(root, self.runtime(pins), scripts=SCRIPTS)
                        else:
                            profiles.match_archive_profile(root, pins, kind, scripts=SCRIPTS,
                                                           evaluator=ROOT / 'benchmarks/evaluate_extraction.py')

    def test_only_reviewed_pair_mapping_and_creator_local_identity_are_admitted(self):
        # Baseline current-outer pairs are a finite reviewed list, copied here
        # independently from the registry's future additions.
        runtime_names = ('legacy-a0-runtime', 'legacy-b4a008-runtime', 'legacy-b4b1-runtime',
                         'legacy-b4b2-runtime', 'legacy-c423-runtime', 'legacy-f7-runtime',
                         'legacy-k0-pre-runtime', 'legacy-l1-pre-runtime', 'legacy-l1b-pre-runtime',
                         'legacy-l1b-b2-pre-runtime', 'legacy-l2a-pre-runtime', 'legacy-l2b-pre-runtime',
                         'legacy-pilot-pre-runtime', 'legacy-semantic-pre-runtime', 'legacy-delivery-pre-runtime',
                         'legacy-tenpaper-pre-runtime', 'legacy-dual-pre-runtime', 'legacy-adaptive-pre-runtime',
                         'legacy-excel-pre-runtime', 'legacy-figure-context-pre-runtime',
                         'legacy-table-delivery-pre-runtime', 'legacy-scope-groups-pre-runtime',
                         'legacy-workflow-pre-runtime', 'legacy-conditional-pre-runtime',
                         'legacy-handoff-pre-runtime', 'legacy-autonomous-pre-runtime',
                         'legacy-source-discovery-pre-runtime', PREFIX + 'runtime')
        expected = set()
        for kind in ('collection', 'predictions'):
            policy, contract = (('batch-collection/1', profiles.COLLECTION_DERIVATION)
                                if kind == 'collection' else (profiles.POLICY, profiles.DERIVATION))
            expected.update((runtime, PREFIX + kind, policy, contract) for runtime in runtime_names)
            expected.add((PREFIX + 'runtime', 'current-' + kind, policy, contract))
            self.assertEqual(profiles.archive_contract(PREFIX + kind, kind), profiles.CONTRACTS[kind])
            for invalid in (('current-runtime', PREFIX + kind, policy, contract),
                            (PREFIX + 'runtime', 'legacy-source-discovery-pre-' + kind, policy, contract),
                            (PREFIX + 'runtime', PREFIX + kind, 'unknown', contract)):
                with self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(*invalid)
        # Freeze this historical assertion at its reviewed ad9 epoch. Read
        # inert literal registrations only; later PDF-archive chain pairs have
        # their own exact live-authority tests in test_pdf_instruction_compatibility.
        reviewed_raw = subprocess.run(
            ['git', 'show', 'ad9d02f1c4eae8b1845c686b6e5ccce145e23eeb:'
             + previous.SKILL + 'scripts/trusted_artifact_profiles.py'],
            cwd=ROOT, check=True, capture_output=True).stdout
        self.assertTrue((SCRIPTS / 'trusted_artifact_profiles.py').read_bytes().startswith(reviewed_raw))
        reviewed = {}
        for node in ast.parse(reviewed_raw).body:
            if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and isinstance(node.value, ast.BinOp)):
                continue
            name, right = node.targets[0].id, node.value.right
            if not any(isinstance(value, ast.Constant) and isinstance(value.value, str)
                       and value.value.startswith(PREFIX) for value in ast.walk(right)):
                continue
            if name == 'ALLOWED_PAIRS' and isinstance(right, ast.Call):
                literal = ast.literal_eval(right.args[0])
                if any(any(value.startswith(PREFIX) for value in pair) for pair in literal):
                    reviewed[name] = set(literal)
            elif name == 'V1_CREATOR_PROFILES':
                literal = ast.literal_eval(right)
                if any(pair[0].startswith(PREFIX) for pair in literal):
                    reviewed[name] = literal
        self.assertEqual(reviewed['ALLOWED_PAIRS'], expected)
        self.assertEqual(reviewed['V1_CREATOR_PROFILES'],
                         ((PREFIX + 'runtime', PREFIX + 'predictions'),))
        self.assertEqual(tuple(pair for pair in profiles.V1_CREATOR_PROFILES
                               if pair[0].startswith(PREFIX)), reviewed['V1_CREATOR_PROFILES'])
        epoch_archives = {'current-' + kind for kind in ('collection', 'predictions')}
        epoch_archives.update(runtime.removesuffix('runtime') + kind
                              for runtime in runtime_names for kind in ('collection', 'predictions'))
        actual = {p for p in profiles.ALLOWED_PAIRS
                  if any(v.startswith(PREFIX) for v in p) and p[1] in epoch_archives}
        self.assertEqual(actual, expected)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[-1])
        pins = [dict(p, path='implementation/' + Path(p['path']).name) for p in self.inventories['predictions']]
        members = [p['path'] for p in pins]
        expected_identity = dict(runtime_profile_id=PREFIX + 'runtime', archive_profile_id=PREFIX + 'predictions', validated=True)
        recorded = dict(expected_identity, runtime_profile_id='current-runtime', archive_profile_id='current-predictions')
        self.assertEqual(profiles.v1_creator_local_validation(expected_identity, recorded, pins, members), recorded)
        altered = copy.deepcopy(pins)
        altered[0]['sha256'] = '0' * 64
        for inventory, paths in ((pins[:-1], members[:-1]), (pins, members[:-1]), (altered, members)):
            self.assertEqual(profiles.v1_creator_local_validation(expected_identity, recorded, inventory, paths), expected_identity)
        wrong = dict(expected_identity, runtime_profile_id='legacy-source-discovery-pre-runtime',
                     archive_profile_id='legacy-source-discovery-pre-predictions')
        self.assertEqual(profiles.v1_creator_local_validation(wrong, recorded, pins, members), wrong)


if __name__ == '__main__':
    unittest.main()
