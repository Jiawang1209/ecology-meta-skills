"""Exact pre-figure-context authority; immutable source bytes never execute."""
import ast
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

ROOT = previous.ROOT
SCRIPTS = ROOT / 'skills/ecology-meta-extraction/scripts'
PARENT = 'ebacba42d114ebc9d2907f9bc10337dc1d696d52'
PREFIX = 'legacy-figure-context-pre-'
REGISTRY = previous.SKILL + 'scripts/trusted_artifact_profiles.py'
COUNTS_HASHES = {
    'runtime': (57, '9da0ae1ff121a8b9b8abe3f6dfcd33d1a47accb9e25e362f6b39afab7613a20c'),
    'collection': (41, 'b039882151754deaa0d36bbe9381e925c108541a926fd6ab4293dd933a8cddd8'),
    'predictions': (42, 'c844bd697ff3dc5a925dac2acd817fccca6a265bdeed043aa0d0f4deed53196d'),
}
AUTHORITY_NAMES = (
    'LEGACY_RUNTIMES', 'LEGACY_ARCHIVES', 'ALLOWED_PAIRS', 'V1_CREATOR_PROFILES',
    'DUAL_PRE_RUNTIMES', 'DUAL_PRE_ARCHIVES', 'DUAL_PRE_PAIRS', 'DUAL_PRE_CREATORS',
    'ADAPTIVE_PRE_RUNTIMES', 'ADAPTIVE_PRE_ARCHIVES', 'ADAPTIVE_PRE_PAIRS', 'ADAPTIVE_PRE_CREATORS',
    'EXCEL_PRE_RUNTIMES', 'EXCEL_PRE_ARCHIVES', 'EXCEL_PRE_PAIRS', 'EXCEL_PRE_CREATORS',
    'PRE_EXCEL_INSTRUCTION_PINS', 'PRE_ADAPTIVE_INSTRUCTION_PINS', 'PRE_DUAL_INSTRUCTION_PINS', 'CONTRACTS', 'POLICY', 'DERIVATION', 'COLLECTION_DERIVATION',
)


def parent_authority(raw):
    """Read literal assignments and fixed historical boundaries, never import blobs."""
    names = set(AUTHORITY_NAMES) | {'CURRENT_INSTRUCTION_PINS'}
    result = {}

    def literal(node):
        if isinstance(node, ast.Name) and node.id in names:
            return result[node.id]
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.BitOr):
                return literal(node.left) | literal(node.right)
            if isinstance(node.op, ast.Add):
                return literal(node.left) + literal(node.right)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == 'frozenset' and len(node.args) == 1 and not node.keywords):
            return frozenset(literal(node.args[0]))
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            values = [literal(item) for item in node.elts]
            return tuple(values) if isinstance(node, ast.Tuple) else set(values) if isinstance(node, ast.Set) else values
        return ast.literal_eval(node)

    for node in ast.parse(raw).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in names and target.id not in {'DUAL_PRE_PAIRS', 'ADAPTIVE_PRE_PAIRS', 'EXCEL_PRE_PAIRS'}:
                result[target.id] = literal(node.value)
            elif (isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
                  and target.value.id in {'LEGACY_RUNTIMES', 'LEGACY_ARCHIVES'}):
                result[target.value.id][ast.literal_eval(target.slice)] = literal(node.value)
    result['DUAL_PRE_PAIRS'] = frozenset({
        ('legacy-dual-pre-runtime' if r == 'current-runtime' else r,
         a.replace('current-', 'legacy-dual-pre-'), p, c)
        for r, a, p, c in result['ALLOWED_PAIRS'] if a.startswith('current-')
    } | {
        ('legacy-dual-pre-runtime', 'current-collection', 'batch-collection/1', result['COLLECTION_DERIVATION']),
        ('legacy-dual-pre-runtime', 'current-predictions', result['POLICY'], result['DERIVATION']),
    })
    result['ADAPTIVE_PRE_PAIRS'] = frozenset({
        ('legacy-adaptive-pre-runtime' if r == 'current-runtime' else r,
         a.replace('current-', 'legacy-adaptive-pre-'), p, c)
        for r, a, p, c in result['ALLOWED_PAIRS'] | result['DUAL_PRE_PAIRS'] if a.startswith('current-')
    } | {
        ('legacy-adaptive-pre-runtime', 'current-collection', 'batch-collection/1', result['COLLECTION_DERIVATION']),
        ('legacy-adaptive-pre-runtime', 'current-predictions', result['POLICY'], result['DERIVATION']),
    })
    result['EXCEL_PRE_PAIRS'] = frozenset({
        ('legacy-excel-pre-runtime' if r == 'current-runtime' else r,
         a.replace('current-', 'legacy-excel-pre-'), p, c)
        for r, a, p, c in result['ALLOWED_PAIRS'] | result['DUAL_PRE_PAIRS'] | result['ADAPTIVE_PRE_PAIRS']
        if a.startswith('current-')
    } | {
        ('legacy-excel-pre-runtime', 'current-collection', 'batch-collection/1', result['COLLECTION_DERIVATION']),
        ('legacy-excel-pre-runtime', 'current-predictions', result['POLICY'], result['DERIVATION']),
    })
    return result


class FigureContextInstructionCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = previous.sources_from_git(PARENT, 58)
        cls.inventories = previous.inventories(cls.sources)
        cls.authority = parent_authority(cls.sources[REGISTRY])

    write_profile = previous.UsabilityCompatibilityTests.write_profile
    runtime = staticmethod(previous.UsabilityCompatibilityTests.runtime)

    def test_current_reviewed_closure_is_exactly_16_instructions_and_57_runtime_files(self):
        runtime = profiles._current_runtime(SCRIPTS)
        instructions = [p for p in runtime if not p['path'].endswith('.py')]
        self.assertEqual(len(runtime), 57)
        self.assertEqual(len(instructions), 16)
        self.assertEqual(instructions, profiles.CURRENT_INSTRUCTION_PINS)
        self.assertEqual(hashlib.sha256(previous.canonical(profiles.PRE_WORKFLOW_INSTRUCTION_PINS)).hexdigest(),
                         '52584353aa6a790134b96243fca025f28b01c75918172058f61f824b47f16b02')
        self.assertEqual(profiles.PRE_FIGURE_CONTEXT_INSTRUCTION_PINS, self.authority['CURRENT_INSTRUCTION_PINS'])
        self.assertEqual(len(profiles.PRE_DUAL_INSTRUCTION_PINS), 14)
        self.assertEqual(len(profiles.PRE_FIGURE_CONTEXT_INSTRUCTION_PINS), 16)

    def test_every_previous_authority_value_matches_immutable_parent_and_root_baseline(self):
        expected = {name: self.authority[name] for name in AUTHORITY_NAMES}
        # Captured from the actual trusted parent checkout module, independently of this static reader.
        self.assertEqual(hashlib.sha256(previous.canonical(expected)).hexdigest(),
                         'ef68a37cc22c99651f4dfb62660631f4bb225752fca5d9f815cd228db97455a1')
        for name, value in expected.items():
            with self.subTest(authority=name):
                self.assertEqual(getattr(reviewed if name in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES', 'ALLOWED_PAIRS', 'V1_CREATOR_PROFILES') else profiles, name), value)

    def test_exact_parent_profiles_and_finite_outer_pairs(self):
        self.assertTrue(hasattr(profiles, 'FIGURE_CONTEXT_PRE_RUNTIMES'), 'pre-figure-context runtime profile is missing')
        for kind, (count, digest) in COUNTS_HASHES.items():
            group = profiles.FIGURE_CONTEXT_PRE_RUNTIMES if kind == 'runtime' else profiles.FIGURE_CONTEXT_PRE_ARCHIVES
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual((len(profile['pins']), hashlib.sha256(previous.canonical(profile['pins'])).hexdigest()),
                             (count, digest))
        previous_pairs = self.authority['ALLOWED_PAIRS'] | self.authority['DUAL_PRE_PAIRS'] | self.authority['ADAPTIVE_PRE_PAIRS'] | self.authority['EXCEL_PRE_PAIRS']
        expected = {
            (PREFIX + 'runtime' if r == 'current-runtime' else r, a.replace('current-', PREFIX), p, c)
            for r, a, p, c in previous_pairs if a.startswith('current-')
        } | {
            (PREFIX + 'runtime', 'current-collection', 'batch-collection/1', profiles.COLLECTION_DERIVATION),
            (PREFIX + 'runtime', 'current-predictions', profiles.POLICY, profiles.DERIVATION),
        }
        self.assertEqual(profiles.FIGURE_CONTEXT_PRE_PAIRS, frozenset(expected))
        self.assertEqual(len(expected), 42)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[-1])
        for kind in ('collection', 'predictions'):
            policy, contract = (('batch-collection/1', profiles.COLLECTION_DERIVATION) if kind == 'collection'
                                else (profiles.POLICY, profiles.DERIVATION))
            self.assertEqual(profiles.archive_contract(PREFIX + kind, kind), profiles.CONTRACTS[kind])
            for runtime, archive in (('current-runtime', PREFIX + kind),
                                     (PREFIX + 'runtime', 'legacy-dual-pre-' + kind),
                                     (PREFIX + 'runtime', 'legacy-adaptive-pre-' + kind),
                                     (PREFIX + 'runtime', 'legacy-excel-pre-' + kind)):
                with self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(runtime, archive, policy, contract)
        for r, a, p, c in expected:
            for invalid in ((r, a, 'unknown', c), (r, a, p, 'unknown'), ('unknown', a, p, c)):
                with self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(*invalid)

    def test_parent_runtime_and_both_archives_match_inert_bytes_after_move(self):
        self.assertTrue(hasattr(profiles, 'FIGURE_CONTEXT_PRE_RUNTIMES'), 'pre-figure-context runtime profile is missing')
        for kind in COUNTS_HASHES:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                original = Path(temporary).resolve() / 'original'
                pins = self.write_profile(original, kind)
                moved = original.with_name('moved')
                original.rename(moved)
                before = {p['path']: (moved / p['path']).read_bytes() for p in pins}
                with patch.object(subprocess, 'run', side_effect=AssertionError('Saved code must remain inert')):
                    identity = (profiles.match_runtime_profile(moved, self.runtime(pins), scripts=SCRIPTS)
                                if kind == 'runtime' else profiles.match_archive_profile(
                                    moved, pins, kind, scripts=SCRIPTS, evaluator=ROOT / 'benchmarks/evaluate_extraction.py'))
                self.assertEqual(identity, PREFIX + kind)
                self.assertEqual(before, {p['path']: (moved / p['path']).read_bytes() for p in pins})

    def test_unknown_repin_and_mixed_parent_closures_are_rejected(self):
        for kind in COUNTS_HASHES:
            for variant in ('unrepinned', 'repinned', 'mixed', 'subset', 'extra-pinned'):
                with self.subTest(kind=kind, variant=variant), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary).resolve()
                    pins = self.write_profile(root, kind)
                    selected = next(p for p in pins if p['path'].endswith('/extraction.py'))
                    path = root / selected['path']
                    if variant in ('unrepinned', 'repinned', 'mixed'):
                        raw = (self.sources[previous.SKILL + 'scripts/figure_contract.py'] if variant == 'mixed'
                               else b'raise AssertionError("inert unknown source")\n')
                        path.write_bytes(raw)
                        if variant != 'unrepinned':
                            selected.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                    elif variant == 'subset':
                        path.unlink(); pins.remove(selected)
                    else:
                        extra = path.with_name('unreviewed.py')
                        extra.write_bytes(b'raise AssertionError("inert extra source")\n')
                        pins.append(dict(path=extra.relative_to(root).as_posix(), bytes=extra.stat().st_size,
                                         sha256=hashlib.sha256(extra.read_bytes()).hexdigest()))
                        pins.sort(key=lambda p: p['path'])
                    with patch.object(subprocess, 'run', side_effect=AssertionError('Saved code must remain inert')):
                        with self.assertRaises(ValueError):
                            if kind == 'runtime':
                                profiles.match_runtime_profile(root, self.runtime(pins), scripts=SCRIPTS)
                            else:
                                profiles.match_archive_profile(root, pins, kind, scripts=SCRIPTS,
                                                               evaluator=ROOT / 'benchmarks/evaluate_extraction.py')

    def test_creator_alias_requires_whole_parent_prediction_implementation(self):
        expected = dict(runtime_profile_id=PREFIX + 'runtime', archive_profile_id=PREFIX + 'predictions', validated=True)
        recorded = dict(runtime_profile_id='current-runtime', archive_profile_id='current-predictions', validated=True)
        pins = [dict(p, path='implementation/' + Path(p['path']).name) for p in self.inventories['predictions']]
        paths = [p['path'] for p in pins]
        self.assertTrue(hasattr(profiles, 'FIGURE_CONTEXT_PRE_CREATORS'), 'pre-figure-context creator profile is missing')
        self.assertEqual(profiles.FIGURE_CONTEXT_PRE_CREATORS, ((PREFIX + 'runtime', PREFIX + 'predictions'),))
        self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, pins, paths), recorded)
        for variant in ('subset', 'extra', 'unknown', 'mixed', 'wrong-membership'):
            altered, members = copy.deepcopy(pins), list(paths)
            if variant == 'subset':
                altered.pop(); members.pop()
            elif variant == 'extra':
                altered.append(dict(path='implementation/extra.py', bytes=0, sha256=hashlib.sha256(b'').hexdigest()))
                members.append('implementation/extra.py')
            elif variant == 'unknown':
                altered[0]['sha256'] = '0' * 64
            elif variant == 'mixed':
                old = next(p for p in profiles.DUAL_PRE_ARCHIVES['legacy-dual-pre-predictions']['pins']
                           if p['path'] == 'toolchain/trusted_artifact_profiles.py')
                chosen = next(p for p in altered if p['path'] == 'implementation/trusted_artifact_profiles.py')
                chosen.update(bytes=old['bytes'], sha256=old['sha256'])
            else:
                members.pop()
            with self.subTest(variant=variant):
                self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, altered, members), expected)
        wrong = dict(expected, runtime_profile_id='legacy-dual-pre-runtime', archive_profile_id='legacy-dual-pre-predictions')
        self.assertEqual(profiles.v1_creator_local_validation(wrong, recorded, pins, paths), wrong)


if __name__ == '__main__':
    unittest.main()
