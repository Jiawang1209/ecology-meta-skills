"""Exact pre-conditional authority; immutable source bytes never execute."""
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
import test_workflow_compatibility as workflow_previous
import trusted_artifact_profiles as profiles

ROOT = previous.ROOT
SCRIPTS = ROOT / 'skills/ecology-meta-extraction/scripts'
PARENT = '002ddd837bd0c187c37687d59b3fe61a0efed13f'
PREFIX = 'legacy-conditional-pre-'
REGISTRY = previous.SKILL + 'scripts/trusted_artifact_profiles.py'
COUNTS_HASHES = {
    'runtime': (57, '2d10a419d0a48e836e9b496f3ca7bab739b23b8fc210aa02dfbaf43cd1430221'),
    'collection': (41, '3f9d216c680201bd070f0c0903895b687bcdb0fa809d249f79845cd482ba2ffb'),
    'predictions': (42, '26a75e81bf8fafb959975fafed2f9636ef86a3db1bb33054a42c5546a91e9c9a'),
}
AUTHORITY_NAMES = workflow_previous.AUTHORITY_NAMES + (
    'WORKFLOW_PRE_RUNTIMES', 'WORKFLOW_PRE_ARCHIVES', 'WORKFLOW_PRE_PAIRS',
    'WORKFLOW_PRE_CREATORS', 'PRE_WORKFLOW_INSTRUCTION_PINS',
)


def parent_authority(raw):
    """Parse immutable assignments as data; never import the old registry."""
    result = workflow_previous.parent_authority(raw)
    for node in ast.parse(raw).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in (
                    'WORKFLOW_PRE_RUNTIMES', 'WORKFLOW_PRE_ARCHIVES', 'WORKFLOW_PRE_CREATORS'):
                result[target.id] = ast.literal_eval(node.value)
    result['WORKFLOW_PRE_PAIRS'] = frozenset({
        ('legacy-workflow-pre-runtime' if r == 'current-runtime' else r,
         a.replace('current-', 'legacy-workflow-pre-'), p, c)
        for r, a, p, c in set().union(*(result[name] for name in result if name.endswith('PAIRS')))
        if a.startswith('current-')
    } | {
        ('legacy-workflow-pre-runtime', 'current-collection', 'batch-collection/1', result['COLLECTION_DERIVATION']),
        ('legacy-workflow-pre-runtime', 'current-predictions', result['POLICY'], result['DERIVATION']),
    })
    return result


class ConditionalAdoptionCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = previous.sources_from_git(PARENT, 58)
        cls.inventories = previous.inventories(cls.sources)
        cls.authority = parent_authority(cls.sources[REGISTRY])
        cls.earlier_module = previous.sources_from_git()[previous.SKILL + 'scripts/evidence_audit.py']

    write_profile = previous.UsabilityCompatibilityTests.write_profile
    runtime = staticmethod(previous.UsabilityCompatibilityTests.runtime)

    def test_only_entrypoint_changes_in_current_instruction_closure(self):
        self.assertTrue(hasattr(profiles, 'PRE_CONDITIONAL_INSTRUCTION_PINS'), 'pre-conditional instructions missing')
        runtime = profiles._current_runtime(SCRIPTS)
        instructions = [p for p in runtime if not p['path'].endswith('.py')]
        old = {p['path']: p for p in self.inventories['runtime']}
        actual = []
        for path in SCRIPTS.parent.rglob('*'):
            if path.is_file() and path.suffix in ('.md', '.json') and '__pycache__' not in path.parts:
                raw = path.read_bytes()
                actual.append(dict(path='runtime/skill/' + path.relative_to(SCRIPTS.parent).as_posix(),
                                   bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        actual.sort(key=lambda p: p['path'])
        self.assertEqual(instructions, actual)
        self.assertEqual(instructions, profiles.CURRENT_INSTRUCTION_PINS)
        self.assertEqual((len(runtime), len(instructions)), (57, 16))
        self.assertEqual(set(old), {p['path'] for p in runtime})
        # Preserve the conditional epoch's exact change set, then check this handoff delta.
        self.assertEqual([p['path'] for p in profiles.PRE_HANDOFF_INSTRUCTION_PINS
                          if p != old[p['path']]], ['runtime/skill/SKILL.md'])
        pre_handoff = {p['path']: p for p in profiles.PRE_HANDOFF_INSTRUCTION_PINS}
        self.assertEqual([p['path'] for p in profiles.PRE_AUTONOMOUS_INSTRUCTION_PINS if p != pre_handoff[p['path']]],
                         ['runtime/skill/references/dual-agent-review.md'])
        self.assertEqual([p['path'] for p in runtime if p['path'].endswith('.py') and p != old[p['path']]],
                         ['runtime/skill/scripts/trusted_artifact_profiles.py'])
        self.assertEqual(profiles.PRE_CONDITIONAL_INSTRUCTION_PINS, self.authority['CURRENT_INSTRUCTION_PINS'])
        self.assertEqual(hashlib.sha256(previous.canonical(profiles.PRE_CONDITIONAL_INSTRUCTION_PINS)).hexdigest(),
                         'fead751e76b6e006bdf0f1d33d3c3dcecb8d5568d975b7580226526c49ee2647')
        self.assertEqual(len(self.sources), 58)
        self.assertEqual(sum(map(len, self.inventories.values())), 140)
        self.assertEqual(hashlib.sha256(self.sources[REGISTRY]).hexdigest(),
                         'c200d8baebca646840e175abc74873a2c1acd95f9d154f1d31559a529d09ce69')

    def test_every_previous_authority_value_matches_immutable_parent(self):
        expected = {name: self.authority[name] for name in AUTHORITY_NAMES}
        self.assertEqual(len(expected), 43)
        self.assertEqual(hashlib.sha256(previous.canonical(expected)).hexdigest(),
                         'd9d0237c9f87b82f65e87d11e5e7745120355494e9e588323e54c889b6fb002b')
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
        self.assertEqual(len(new), len(old) + 3)
        self.assertEqual(ast.literal_eval(ast.parse(new[-3]).body[0].value),
                         profiles.PRE_HANDOFF_INSTRUCTION_PINS)
        self.assertEqual(ast.literal_eval(ast.parse(new[-2]).body[0].value),
                         profiles.PRE_AUTONOMOUS_INSTRUCTION_PINS)
        self.assertEqual(ast.literal_eval(ast.parse(new[-1]).body[0].value),
                         profiles.PRE_SOURCE_DISCOVERY_INSTRUCTION_PINS)

    def test_exact_parent_profiles_and_finite_outer_pairs(self):
        self.assertTrue(hasattr(profiles, 'CONDITIONAL_PRE_RUNTIMES'), 'pre-conditional runtime profile is missing')
        for kind, (count, digest) in COUNTS_HASHES.items():
            group = profiles.CONDITIONAL_PRE_RUNTIMES if kind == 'runtime' else profiles.CONDITIONAL_PRE_ARCHIVES
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual((len(profile['pins']), hashlib.sha256(previous.canonical(profile['pins'])).hexdigest()),
                             (count, digest))
        previous_pairs = self.authority['ALLOWED_PAIRS'] | self.authority['DUAL_PRE_PAIRS'] | self.authority['ADAPTIVE_PRE_PAIRS'] | self.authority['EXCEL_PRE_PAIRS'] | self.authority['FIGURE_CONTEXT_PRE_PAIRS'] | self.authority['TABLE_DELIVERY_PRE_PAIRS'] | self.authority['SCOPE_GROUPS_PRE_PAIRS'] | self.authority['WORKFLOW_PRE_PAIRS']
        self.assertEqual(len(previous_pairs), 598)
        expected = {
            (PREFIX + 'runtime' if r == 'current-runtime' else r, a.replace('current-', PREFIX), p, c)
            for r, a, p, c in previous_pairs if a.startswith('current-')
        } | {
            (PREFIX + 'runtime', 'current-collection', 'batch-collection/1', profiles.COLLECTION_DERIVATION),
            (PREFIX + 'runtime', 'current-predictions', profiles.POLICY, profiles.DERIVATION),
        }
        self.assertEqual(profiles.CONDITIONAL_PRE_PAIRS, frozenset(expected))
        self.assertEqual(len(expected), 50)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[-1])
        for kind in ('collection', 'predictions'):
            policy, contract = (('batch-collection/1', profiles.COLLECTION_DERIVATION) if kind == 'collection'
                                else (profiles.POLICY, profiles.DERIVATION))
            self.assertEqual(profiles.archive_contract(PREFIX + kind, kind), profiles.CONTRACTS[kind])
            old_archives = {**self.authority['LEGACY_ARCHIVES'], **self.authority['DUAL_PRE_ARCHIVES'],
                            **self.authority['ADAPTIVE_PRE_ARCHIVES'], **self.authority['EXCEL_PRE_ARCHIVES'],
                            **self.authority['FIGURE_CONTEXT_PRE_ARCHIVES'], **self.authority['TABLE_DELIVERY_PRE_ARCHIVES'],
                            **self.authority['SCOPE_GROUPS_PRE_ARCHIVES'], **self.authority['WORKFLOW_PRE_ARCHIVES']}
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
        self.assertTrue(hasattr(profiles, 'CONDITIONAL_PRE_RUNTIMES'), 'pre-conditional runtime profile is missing')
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
                    module = '/evidence_audit.py' if variant == 'mixed' else '/trusted_artifact_profiles.py'
                    selected = next(p for p in pins if p['path'].endswith(module))
                    path = root / selected['path']
                    if variant in ('unrepinned', 'repinned', 'mixed'):
                        raw = (self.earlier_module if variant == 'mixed'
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
        self.assertTrue(hasattr(profiles, 'CONDITIONAL_PRE_CREATORS'), 'pre-conditional creator profile is missing')
        self.assertEqual(profiles.CONDITIONAL_PRE_CREATORS, ((PREFIX + 'runtime', PREFIX + 'predictions'),))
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
