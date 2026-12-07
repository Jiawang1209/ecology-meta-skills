"""Register one exact pre-dual closure without broadening old authorities."""
import copy
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

from research_pipeline import review_support as io
import trusted_artifact_profiles as profiles

from test_usability_compatibility import pre_blind_authority

reviewed = pre_blind_authority()

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/ecology-meta-extraction/scripts'
PARENT = '6c07176a3e7042886ddbf990fd2491853f609475'
PREFIX = 'legacy-dual-pre-'
EXPECTED = {
    'runtime': (55, 'f6e9a47aeddc28465c6151e98392eabe69650a5067b0ebcdc6c84f87249a5c43'),
    'collection': (41, '2d05fca1516df48ab54901507c44c0fe7cd9af0391c98a896db1943110c44230'),
    'predictions': (42, '5c95dc679f8a286abfc2ff9a904299b5f623cb951050a0b9cde646a79e205f08'),
}


class DualInstructionCompatibilityTests(unittest.TestCase):
    def test_current_instruction_closure_is_exact_and_legacy_authorities_unchanged(self):
        actual = profiles._current_runtime(SCRIPTS)
        instructions = [p for p in actual if not p['path'].endswith('.py')]
        self.assertEqual(len(actual), 57)
        self.assertEqual(len(instructions), 16)
        self.assertEqual(instructions, profiles.CURRENT_INSTRUCTION_PINS)
        self.assertEqual(sum(len(p['pins']) for group in
                             (reviewed.LEGACY_RUNTIMES, reviewed.LEGACY_ARCHIVES)
                             for p in group.values()), 1823)
        self.assertEqual(len(reviewed.ALLOWED_PAIRS), 304)
        self.assertEqual(len(reviewed.V1_CREATOR_PROFILES), 14)

    def test_only_exact_parent_inventories_and_existing_outer_pair_boundaries(self):
        self.assertTrue(hasattr(profiles, 'DUAL_PRE_RUNTIMES'), 'pre-dual runtime profile is missing')
        for kind, (count, digest) in EXPECTED.items():
            group = profiles.DUAL_PRE_RUNTIMES if kind == 'runtime' else profiles.DUAL_PRE_ARCHIVES
            profile = group[PREFIX+kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual((len(profile['pins']), hashlib.sha256(profiles._canonical(profile['pins'])).hexdigest()),
                             (count, digest))
        expected = {
            (PREFIX+'runtime' if r == 'current-runtime' else r, a.replace('current-', PREFIX), p, c)
            for r, a, p, c in reviewed.ALLOWED_PAIRS if a.startswith('current-')}
        expected |= {
            (PREFIX+'runtime', 'current-collection', 'batch-collection/1', profiles.COLLECTION_DERIVATION),
            (PREFIX+'runtime', 'current-predictions', profiles.POLICY, profiles.DERIVATION)}
        self.assertEqual(profiles.DUAL_PRE_PAIRS, frozenset(expected))
        for args in expected:
            self.assertEqual(profiles.admit_pair(*args), args[-1])
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            profiles.admit_pair(PREFIX+'runtime', PREFIX+'predictions', 'invented', profiles.DERIVATION)

    def test_true_parent_bytes_move_replay_and_reject_repinning(self):
        self.assertTrue(hasattr(profiles, 'DUAL_PRE_RUNTIMES'), 'pre-dual runtime profile is missing')
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary).resolve()
            pins = profiles.DUAL_PRE_RUNTIMES[PREFIX+'runtime']['pins']
            for pin in pins:
                path = base/pin['path']
                name = 'skills/ecology-meta-extraction/'+pin['path'].removeprefix('runtime/skill/')
                raw = subprocess.check_output(['git', 'show', PARENT+':'+name], cwd=ROOT)
                self.assertEqual(hashlib.sha256(raw).hexdigest(), pin['sha256'])
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            python = [p for p in pins if p['path'].endswith('.py')]
            runtime = dict(skill=dict(module_pins=pins), tool=dict(pins=python), reader=dict(pins=python))
            self.assertEqual(profiles.match_runtime_profile(base, runtime, scripts=SCRIPTS), PREFIX+'runtime')
            altered = copy.deepcopy(runtime)
            path = base/'runtime/skill/SKILL.md'
            path.write_bytes(path.read_bytes()+b'\nextra instruction\n')
            changed = next(p for p in altered['skill']['module_pins'] if p['path'] == 'runtime/skill/SKILL.md')
            changed.update(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            with self.assertRaisesRegex(ValueError, 'Untrusted'):
                profiles.match_runtime_profile(base, altered, scripts=SCRIPTS)


if __name__ == '__main__':
    unittest.main()
