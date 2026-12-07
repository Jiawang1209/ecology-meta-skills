"""Exact pre-workflow authority; immutable source bytes never execute."""
import ast
import copy
import hashlib
from pathlib import Path
import subprocess
import shutil
import tempfile
import unittest
from unittest.mock import patch

import test_usability_compatibility as previous

reviewed = previous.pre_blind_authority()
import test_scope_groups_compatibility as scope_previous
import trusted_artifact_profiles as profiles

ROOT = previous.ROOT
SCRIPTS = ROOT / 'skills/ecology-meta-extraction/scripts'
PARENT = '35bd5d9810209fb8e9fd38e50b8ba19a4edb8296'
PREFIX = 'legacy-workflow-pre-'
REGISTRY = previous.SKILL + 'scripts/trusted_artifact_profiles.py'
COUNTS_HASHES = {
    'runtime': (57, 'ae7a67265688222bbe74482b59e0f62f6b84954293530abdda86bd35b39083c2'),
    'collection': (41, 'acf004ea980410b38426951496ca4f30b53f9c3300de6a5c9cf36815eddcdfeb'),
    'predictions': (42, 'd4d2a3cded1044ad06e282facea1e02f5beac0f8d0d80e809bf97679eaef1bf9'),
}
AUTHORITY_NAMES = scope_previous.AUTHORITY_NAMES + (
    'SCOPE_GROUPS_PRE_RUNTIMES', 'SCOPE_GROUPS_PRE_ARCHIVES',
    'SCOPE_GROUPS_PRE_PAIRS', 'SCOPE_GROUPS_PRE_CREATORS',
    'PRE_SCOPE_GROUPS_INSTRUCTION_PINS',
)


def parent_authority(raw):
    """Read fixed historical assignments as data, never execute archived source."""
    result = scope_previous.parent_authority(raw)
    for node in ast.parse(raw).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in (
                    'SCOPE_GROUPS_PRE_RUNTIMES', 'SCOPE_GROUPS_PRE_ARCHIVES',
                    'SCOPE_GROUPS_PRE_CREATORS'):
                result[target.id] = ast.literal_eval(node.value)
    result['SCOPE_GROUPS_PRE_PAIRS'] = frozenset({
        ('legacy-scope-groups-pre-runtime' if r == 'current-runtime' else r,
         a.replace('current-', 'legacy-scope-groups-pre-'), p, c)
        for r, a, p, c in result['ALLOWED_PAIRS'] | result['DUAL_PRE_PAIRS']
        | result['ADAPTIVE_PRE_PAIRS'] | result['EXCEL_PRE_PAIRS']
        | result['FIGURE_CONTEXT_PRE_PAIRS'] | result['TABLE_DELIVERY_PRE_PAIRS']
        if a.startswith('current-')
    } | {
        ('legacy-scope-groups-pre-runtime', 'current-collection', 'batch-collection/1', result['COLLECTION_DERIVATION']),
        ('legacy-scope-groups-pre-runtime', 'current-predictions', result['POLICY'], result['DERIVATION']),
    })
    return result


class WorkflowInstructionCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = previous.sources_from_git(PARENT, 58)
        cls.inventories = previous.inventories(cls.sources)
        cls.authority = parent_authority(cls.sources[REGISTRY])
        cls.earlier_registry = previous.sources_from_git(scope_previous.PARENT, 58)[REGISTRY]

    write_profile = previous.UsabilityCompatibilityTests.write_profile
    runtime = staticmethod(previous.UsabilityCompatibilityTests.runtime)

    def test_current_reviewed_closure_is_exactly_16_instructions_and_57_runtime_files(self):
        actual = []
        for path in SCRIPTS.parent.rglob('*'):
            if path.is_file() and path.suffix in ('.md', '.json') and '__pycache__' not in path.parts:
                data = path.read_bytes()
                actual.append(dict(path='runtime/skill/' + path.relative_to(SCRIPTS.parent).as_posix(),
                                   bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
        actual.sort(key=lambda pin: pin['path'])
        self.assertEqual(actual, profiles.CURRENT_INSTRUCTION_PINS,
                         'Current instruction profile differs from reviewed workflow closure')
        # The historical delta is measured at the last reviewed pre-blind commit.
        runtime = previous.inventories(previous.sources_from_git(
            '59cbad99da416e67d13c899ce1a83f8ac435fe97', 58))['runtime']
        instructions = [p for p in runtime if not p['path'].endswith('.py')]
        self.assertEqual(len(runtime), 57)
        self.assertEqual(len(instructions), 16)
        self.assertEqual(instructions, profiles.PRE_BLIND_INSTRUCTION_PINS)
        self.assertEqual(hashlib.sha256(previous.canonical(profiles.PRE_CONDITIONAL_INSTRUCTION_PINS)).hexdigest(),
                         'fead751e76b6e006bdf0f1d33d3c3dcecb8d5568d975b7580226526c49ee2647')
        self.assertEqual(profiles.PRE_WORKFLOW_INSTRUCTION_PINS, self.authority['CURRENT_INSTRUCTION_PINS'])
        self.assertEqual(len(profiles.PRE_WORKFLOW_INSTRUCTION_PINS), 16)
        self.assertEqual(hashlib.sha256(previous.canonical(profiles.PRE_WORKFLOW_INSTRUCTION_PINS)).hexdigest(),
                         '52584353aa6a790134b96243fca025f28b01c75918172058f61f824b47f16b02')
        old = {pin['path']: pin for pin in self.inventories['runtime']}
        self.assertEqual(set(old), {pin['path'] for pin in runtime})
        changed_instructions = [pin['path'] for pin in instructions if pin != old[pin['path']]]
        self.assertEqual(changed_instructions, [
            'runtime/skill/SKILL.md', 'runtime/skill/references/dual-agent-review.md',
            'runtime/skill/references/real-paper-review.md'])
        self.assertEqual([pin['path'] for pin in runtime if pin['path'].endswith('.py')
                          and pin != old[pin['path']]],
                         ['runtime/skill/scripts/trusted_artifact_profiles.py'])
        self.assertEqual(len(self.sources), 58)
        self.assertEqual(sum(map(len, self.inventories.values())), 140)

    def test_every_previous_authority_value_matches_immutable_parent_and_root_baseline(self):
        expected = {name: self.authority[name] for name in AUTHORITY_NAMES}
        self.assertEqual(len(expected), 38)
        old = {name: self.authority[name] for name in scope_previous.AUTHORITY_NAMES}
        self.assertEqual(len(old), 33)
        self.assertEqual(hashlib.sha256(previous.canonical(old)).hexdigest(),
                         'ebdaccf59b9dd3ed49b5879075cff516a204c8961df77e49ae908399d32b262d')
        self.assertEqual(len(profiles.SCOPE_GROUPS_PRE_PAIRS), 46)
        # Captured from the actual trusted parent checkout module, independently of this static reader.
        self.assertEqual(hashlib.sha256(previous.canonical(expected)).hexdigest(),
                         '48e23447046491188c4407ab18df147673da8a347f4d5686e044c08cd113f131')
        for name, value in expected.items():
            with self.subTest(authority=name):
                self.assertEqual(getattr(reviewed if name in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES', 'ALLOWED_PAIRS', 'V1_CREATOR_PROFILES') else profiles, name), value)

    def test_previous_authority_definitions_remain_byte_for_byte(self):
        def definitions(raw):
            names = set(AUTHORITY_NAMES) | {'CURRENT_INSTRUCTION_PINS'}
            result = []
            lines = raw.splitlines(keepends=True)
            for node in ast.parse(raw).body:
                if not isinstance(node, ast.Assign):
                    continue
                if any((isinstance(t, ast.Name) and t.id in names) or
                       (isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name)
                        and t.value.id in names) for t in node.targets):
                    result.append(b''.join(lines[node.lineno - 1:node.end_lineno]))
            return result
        old = definitions(self.sources[REGISTRY])
        current = definitions((SCRIPTS / 'trusted_artifact_profiles.py').read_bytes())
        # These exact tail assertions were reviewed before source discovery.
        frozen = subprocess.run(['git', 'show',
                                 '52e075296f236e21105dfdee6c51d7498b035d36:' + REGISTRY],
                                cwd=ROOT, check=True, capture_output=True).stdout
        new = definitions(frozen)
        self.assertEqual(current[:len(new)], new)
        self.assertEqual(new[:len(old)], old)
        self.assertEqual(len(new), len(old) + 4)
        self.assertEqual(ast.literal_eval(ast.parse(new[-3]).body[0].value),
                         profiles.PRE_HANDOFF_INSTRUCTION_PINS)
        self.assertEqual(ast.literal_eval(ast.parse(new[-2]).body[0].value),
                         profiles.PRE_AUTONOMOUS_INSTRUCTION_PINS)
        self.assertEqual(ast.literal_eval(ast.parse(new[-1]).body[0].value),
                         profiles.PRE_SOURCE_DISCOVERY_INSTRUCTION_PINS)

    def test_exact_parent_profiles_and_finite_outer_pairs(self):
        self.assertTrue(hasattr(profiles, 'WORKFLOW_PRE_RUNTIMES'), 'pre-workflow runtime profile is missing')
        for kind, (count, digest) in COUNTS_HASHES.items():
            group = profiles.WORKFLOW_PRE_RUNTIMES if kind == 'runtime' else profiles.WORKFLOW_PRE_ARCHIVES
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual((len(profile['pins']), hashlib.sha256(previous.canonical(profile['pins'])).hexdigest()),
                             (count, digest))
        previous_pairs = self.authority['ALLOWED_PAIRS'] | self.authority['DUAL_PRE_PAIRS'] | self.authority['ADAPTIVE_PRE_PAIRS'] | self.authority['EXCEL_PRE_PAIRS'] | self.authority['FIGURE_CONTEXT_PRE_PAIRS'] | self.authority['TABLE_DELIVERY_PRE_PAIRS'] | self.authority['SCOPE_GROUPS_PRE_PAIRS']
        self.assertEqual(len(previous_pairs), 550)
        expected = {
            (PREFIX + 'runtime' if r == 'current-runtime' else r, a.replace('current-', PREFIX), p, c)
            for r, a, p, c in previous_pairs if a.startswith('current-')
        } | {
            (PREFIX + 'runtime', 'current-collection', 'batch-collection/1', profiles.COLLECTION_DERIVATION),
            (PREFIX + 'runtime', 'current-predictions', profiles.POLICY, profiles.DERIVATION),
        }
        self.assertEqual(profiles.WORKFLOW_PRE_PAIRS, frozenset(expected))
        self.assertEqual(len(expected), 48)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[-1])
        for kind in ('collection', 'predictions'):
            policy, contract = (('batch-collection/1', profiles.COLLECTION_DERIVATION) if kind == 'collection'
                                else (profiles.POLICY, profiles.DERIVATION))
            self.assertEqual(profiles.archive_contract(PREFIX + kind, kind), profiles.CONTRACTS[kind])
            old_archives = {**self.authority['LEGACY_ARCHIVES'], **self.authority['DUAL_PRE_ARCHIVES'],
                            **self.authority['ADAPTIVE_PRE_ARCHIVES'], **self.authority['EXCEL_PRE_ARCHIVES'],
                            **self.authority['FIGURE_CONTEXT_PRE_ARCHIVES'], **self.authority['TABLE_DELIVERY_PRE_ARCHIVES'],
                            **self.authority['SCOPE_GROUPS_PRE_ARCHIVES']}
            rejected = [('current-runtime', PREFIX + kind)] + [
                (PREFIX + 'runtime', archive) for archive, profile in old_archives.items()
                if profile['kind'] == kind]
            for runtime, archive in rejected:
                with self.subTest(runtime=runtime, archive=archive), self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(runtime, archive, policy, contract)
            other = 'predictions' if kind == 'collection' else 'collection'
            with self.assertRaisesRegex(ValueError, 'Unknown'):
                profiles.archive_contract(PREFIX + kind, other)
        for r, a, p, c in expected:
            for invalid in ((r, a, 'unknown', c), (r, a, p, 'unknown'), ('unknown', a, p, c), (r, 'unknown', p, c)):
                with self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(*invalid)

    def test_parent_runtime_and_both_archives_match_inert_bytes_after_move(self):
        self.assertTrue(hasattr(profiles, 'WORKFLOW_PRE_RUNTIMES'), 'pre-workflow runtime profile is missing')
        for kind in COUNTS_HASHES:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                original = Path(temporary).resolve() / 'original'
                pins = self.write_profile(original, kind)
                copied = original.with_name('copied')
                shutil.copytree(original, copied)
                moved = copied.with_name('moved')
                for saved in (original, copied, moved):
                    if saved == moved:
                        copied.rename(moved)
                    before = {p['path']: (saved / p['path']).read_bytes() for p in pins}
                    with patch.object(subprocess, 'run', side_effect=AssertionError('Saved code must remain inert')):
                        identity = (profiles.match_runtime_profile(saved, self.runtime(pins), scripts=SCRIPTS)
                                    if kind == 'runtime' else profiles.match_archive_profile(
                                        saved, pins, kind, scripts=SCRIPTS, evaluator=ROOT / 'benchmarks/evaluate_extraction.py'))
                    self.assertEqual(identity, PREFIX + kind)
                    self.assertEqual(before, {p['path']: (saved / p['path']).read_bytes() for p in pins})

    def test_unknown_repin_and_mixed_parent_closures_are_rejected(self):
        for kind in COUNTS_HASHES:
            for variant in ('unrepinned', 'repinned', 'mixed', 'subset', 'extra', 'extra-pinned'):
                with self.subTest(kind=kind, variant=variant), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary).resolve()
                    pins = self.write_profile(root, kind)
                    selected = next(p for p in pins if p['path'].endswith('/trusted_artifact_profiles.py'))
                    path = root / selected['path']
                    if variant in ('unrepinned', 'repinned', 'mixed'):
                        raw = (self.earlier_registry if variant == 'mixed'
                               else b'raise AssertionError("inert unknown source")\n')
                        path.write_bytes(raw)
                        if variant != 'unrepinned':
                            selected.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                    elif variant == 'subset':
                        path.unlink(); pins.remove(selected)
                    else:
                        extra = path.with_name('unreviewed.py')
                        extra.write_bytes(b'raise AssertionError("inert extra source")\n')
                        if variant == 'extra-pinned':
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
        self.assertTrue(hasattr(profiles, 'WORKFLOW_PRE_CREATORS'), 'pre-workflow creator profile is missing')
        self.assertEqual(profiles.WORKFLOW_PRE_CREATORS, ((PREFIX + 'runtime', PREFIX + 'predictions'),))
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
