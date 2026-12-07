"""Exact pre-tenpaper closure; frozen source is data, never code."""
import copy
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_usability_compatibility as previous

reviewed = previous.pre_blind_authority()
import trusted_artifact_profiles as profiles

PARENT = '80b56d15de641f85cfaff892ba66cbf021058333'
PREFIX = 'legacy-tenpaper-pre-'
COUNTS_HASHES = {
    'runtime': (55, '1206e2b79b78af11d602e7a242c5c17112a4a777a6db154f7ec014b57ab8947f'),
    'collection': (41, '046f7f734b5e7a71bc2e5269a7d4f3790eafde72282061f65de3aedd79b540c7'),
    'predictions': (42, 'f2a6c3ae39af8bc884beaa15974fa7852254de18449e35dfeee1853dc6d48de6'),
}


class TenpaperCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = previous.sources_from_git(PARENT, 56)
        cls.inventories = previous.inventories(cls.sources)

    write_profile = previous.UsabilityCompatibilityTests.write_profile
    runtime = staticmethod(previous.UsabilityCompatibilityTests.runtime)

    def test_exact_git_source_profiles_and_old_authority_are_preserved(self):
        for kind, (count, sha) in COUNTS_HASHES.items():
            group = reviewed.LEGACY_RUNTIMES if kind == 'runtime' else reviewed.LEGACY_ARCHIVES
            self.assertIn(PREFIX + kind, group)
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual(len(profile['pins']), count)
            self.assertEqual(hashlib.sha256(previous.canonical(profile['pins'])).hexdigest(), sha)
        self.assertEqual(sum(len(v['pins']) for g in (reviewed.LEGACY_RUNTIMES, reviewed.LEGACY_ARCHIVES)
                             for name, v in g.items() if not name.startswith(PREFIX)), 1685)
        self.assertEqual(len([p for p in reviewed.ALLOWED_PAIRS if not any(v.startswith(PREFIX) for v in p)]), 270)
        self.assertEqual(len([p for p in reviewed.V1_CREATOR_PROFILES if not p[0].startswith(PREFIX)]), 13)
        authority = {name: getattr(reviewed if name in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES', 'ALLOWED_PAIRS', 'V1_CREATOR_PROFILES') else profiles, name) for name in (
            'ALLOWED_PAIRS', 'COLLECTION_DERIVATION', 'CONTRACTS', 'DERIVATION',
            'LEGACY_ARCHIVES', 'LEGACY_RUNTIMES', 'POLICY', 'V1_CREATOR_PROFILES')}
        for name in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES'):
            authority[name] = {k: v for k, v in authority[name].items() if not k.startswith(PREFIX)}
        authority['ALLOWED_PAIRS'] = sorted(p for p in authority['ALLOWED_PAIRS'] if not any(v.startswith(PREFIX) for v in p))
        authority['V1_CREATOR_PROFILES'] = [p for p in authority['V1_CREATOR_PROFILES'] if not p[0].startswith(PREFIX)]
        self.assertEqual(hashlib.sha256(previous.canonical(authority)).hexdigest(),
                         'ad7ff5bc704337bdcf01e06eabce849742a8a1540be242a78a91fdda6caadd56')
        self.assertEqual(sum(len(v['pins']) for group in (reviewed.LEGACY_RUNTIMES, reviewed.LEGACY_ARCHIVES)
                             for v in group.values()), 1823)
        self.assertEqual(len(reviewed.ALLOWED_PAIRS), 304)
        self.assertEqual(len(reviewed.V1_CREATOR_PROFILES), 14)

    def test_frozen_source_membership_and_reviewed_current_instruction_delta_are_exact(self):
        self.assertEqual(len(self.sources), 56)
        self.assertEqual(sum(map(len, self.inventories.values())), 138)
        self.assertEqual(len({p['sha256'] for pins in self.inventories.values() for p in pins}), 56)
        instructions = [p for p in self.inventories['runtime'] if not p['path'].endswith('.py')]
        self.assertEqual(len(instructions), 14)
        changed = [p['path'] for p, current in zip(instructions, profiles.PRE_DUAL_INSTRUCTION_PINS)
                   if p != current]
        self.assertEqual(changed, ['runtime/skill/references/counts-and-evidence.md',
                                   'runtime/skill/references/figure-digitization.md'])
        self.assertEqual(hashlib.sha256(previous.canonical(profiles.PRE_DUAL_INSTRUCTION_PINS)).hexdigest(),
                         '787992aff3336b6e29dac35c4a844c7cda1988e6bcd8adb498da8899bc7f35e0')
        for pin in profiles.CURRENT_INSTRUCTION_PINS:
            raw = (previous.ROOT / previous.SKILL / pin['path'].removeprefix('runtime/skill/')).read_bytes()
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (pin['bytes'], pin['sha256']))

    def test_exact_pairs_reuse_only_previous_current_outer_boundaries(self):
        old = {p for p in reviewed.ALLOWED_PAIRS if not any(v.startswith(PREFIX) for v in p)}
        expected = {(PREFIX + 'runtime' if r == 'current-runtime' else r,
                     a.replace('current-', PREFIX), p, c)
                    for r, a, p, c in old if a.startswith('current-')}
        expected |= {(PREFIX + 'runtime', 'current-collection', 'batch-collection/1', 'b3-replay-index/1'),
                     (PREFIX + 'runtime', 'current-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')}
        self.assertEqual(len(expected), 34)
        self.assertEqual({p for p in reviewed.ALLOWED_PAIRS if any(v.startswith(PREFIX) for v in p)}, expected)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[3])
            runtime, archive, policy, contract = pair
            for bad in ((runtime, archive, 'wrong-policy', contract),
                        (runtime, archive, policy, 'wrong-contract')):
                with self.subTest(pair=bad), self.assertRaises(ValueError):
                    profiles.admit_pair(*bad)
        for kind in ('collection', 'predictions'):
            policy, contract = ('batch-collection/1', 'b3-replay-index/1') if kind == 'collection' else (profiles.POLICY, profiles.DERIVATION)
            for runtime, archive in (('current-runtime', PREFIX + kind), (PREFIX + 'runtime', 'legacy-pilot-pre-' + kind), ('unknown-runtime', PREFIX + kind)):
                with self.subTest(runtime=runtime, archive=archive), self.assertRaises(ValueError):
                    profiles.admit_pair(runtime, archive, policy, contract)

    def test_complete_profiles_are_authenticated_without_executing_saved_code(self):
        for kind in COUNTS_HASHES:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                pins = self.write_profile(root, kind)
                before = {p['path']: (root / p['path']).read_bytes() for p in pins}
                with patch.object(subprocess, 'run', side_effect=AssertionError('Saved code must stay inert')):
                    identity = (profiles.match_runtime_profile(root, self.runtime(pins)) if kind == 'runtime'
                                else profiles.match_archive_profile(root, pins, kind, evaluator=previous.ROOT / 'benchmarks/evaluate_extraction.py'))
                self.assertEqual(identity, PREFIX + kind)
                self.assertEqual(before, {p['path']: (root / p['path']).read_bytes() for p in pins})

    def test_unknown_repin_subset_extra_and_mixed_profiles_are_rejected(self):
        for kind in COUNTS_HASHES:
            for variant in ('unknown', 'subset', 'extra', 'mixed'):
                with self.subTest(kind=kind, variant=variant), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary).resolve()
                    pins = self.write_profile(root, kind)
                    selected = next(p for p in pins if p['path'].endswith('/trusted_artifact_profiles.py'))
                    path = root / selected['path']
                    if variant == 'unknown':
                        path.write_bytes(b'raise AssertionError("unknown saved code")\n')
                        selected.update(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                    elif variant == 'subset':
                        path.unlink(); pins.remove(selected)
                    elif variant == 'extra':
                        extra = path.with_name('extra.py'); extra.write_bytes(b'raise AssertionError("extra saved code")\n')
                        pins.append(dict(path=extra.relative_to(root).as_posix(), bytes=extra.stat().st_size, sha256=hashlib.sha256(extra.read_bytes()).hexdigest()))
                    else:
                        raw = previous.sources_from_git()[previous.SKILL + 'scripts/trusted_artifact_profiles.py']
                        path.write_bytes(raw)
                        selected.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                    pins.sort(key=lambda p:p['path'])
                    with patch.object(subprocess, 'run', side_effect=AssertionError('Saved code must stay inert')):
                        with self.assertRaises(ValueError):
                            if kind == 'runtime': profiles.match_runtime_profile(root, self.runtime(pins))
                            else: profiles.match_archive_profile(root, pins, kind, evaluator=previous.ROOT / 'benchmarks/evaluate_extraction.py')

    def test_creator_alias_requires_complete_exact_implementation_and_own_inputs(self):
        expected = dict(runtime_profile_id=PREFIX + 'runtime', archive_profile_id=PREFIX + 'predictions', validated=True)
        recorded = dict(runtime_profile_id='current-runtime', archive_profile_id='current-predictions', validated=True)
        pins = [dict(p, path='implementation/' + Path(p['path']).name) for p in self.inventories['predictions']]
        paths = [p['path'] for p in pins]
        self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, pins, paths), recorded)
        for variant in ('unknown', 'mixed', 'subset', 'extra', 'wrong-membership'):
            altered = copy.deepcopy(pins); members = list(paths)
            if variant == 'subset': altered.pop(); members.pop()
            elif variant == 'extra':
                altered.append(dict(path='implementation/extra.py', bytes=0, sha256=hashlib.sha256(b'').hexdigest())); members.append('implementation/extra.py')
            elif variant == 'wrong-membership': members.pop()
            elif variant == 'unknown': altered[0]['sha256'] = '0' * 64
            else:
                old = next(p for p in profiles.LEGACY_ARCHIVES['legacy-pilot-pre-predictions']['pins'] if p['path'] == 'toolchain/trusted_artifact_profiles.py')
                selected = next(p for p in altered if p['path'] == 'implementation/trusted_artifact_profiles.py')
                selected.update(bytes=old['bytes'], sha256=old['sha256'])
            with self.subTest(variant=variant):
                self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, altered, members), expected)
        wrong = dict(expected, runtime_profile_id='legacy-pilot-pre-runtime', archive_profile_id='legacy-pilot-pre-predictions')
        self.assertEqual(profiles.v1_creator_local_validation(wrong, recorded, pins, paths), wrong)
