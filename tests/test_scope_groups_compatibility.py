"""Exact pre-scope-groups authority; immutable source bytes never execute."""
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
import test_table_delivery_compatibility as table_previous
import trusted_artifact_profiles as profiles

ROOT = previous.ROOT
SCRIPTS = ROOT / 'skills/ecology-meta-extraction/scripts'
PARENT = 'd16df8b965f0772cf7c0e7849899704342ef1d09'
PREFIX = 'legacy-scope-groups-pre-'
REGISTRY = previous.SKILL + 'scripts/trusted_artifact_profiles.py'
COUNTS_HASHES = {
    'runtime': (57, '0b19f549912c33ac4b08d677c9b44d29fcc76f10ee3b050613d6894d8b6138c5'),
    'collection': (41, '4927ff5cc55024a2bc774e0686483e283c995e2547bd72b01c0f77623bbd8916'),
    'predictions': (42, '6f783c1399c1fa77618979d64dd84eb286c858bb69dfceaeac1e543bd6e6d7c8'),
}
AUTHORITY_NAMES = table_previous.AUTHORITY_NAMES + (
    'TABLE_DELIVERY_PRE_RUNTIMES', 'TABLE_DELIVERY_PRE_ARCHIVES',
    'TABLE_DELIVERY_PRE_PAIRS', 'TABLE_DELIVERY_PRE_CREATORS',
    'PRE_TABLE_DELIVERY_INSTRUCTION_PINS',
)


def parent_authority(raw):
    """Read fixed historical assignments as data, never execute archived source."""
    result = table_previous.parent_authority(raw)
    current = None
    for node in ast.parse(raw).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if not isinstance(target, ast.Name):
                continue
            if target.id in ('TABLE_DELIVERY_PRE_RUNTIMES', 'TABLE_DELIVERY_PRE_ARCHIVES',
                             'TABLE_DELIVERY_PRE_CREATORS'):
                result[target.id] = ast.literal_eval(node.value)
            elif target.id == 'CURRENT_INSTRUCTION_PINS':
                current = ast.literal_eval(node.value)
            elif (target.id.startswith('PRE_') and target.id.endswith('_INSTRUCTION_PINS')
                  and isinstance(node.value, ast.Name) and node.value.id == 'CURRENT_INSTRUCTION_PINS'):
                result[target.id] = current
    result['TABLE_DELIVERY_PRE_PAIRS'] = frozenset({
        ('legacy-table-delivery-pre-runtime' if r == 'current-runtime' else r,
         a.replace('current-', 'legacy-table-delivery-pre-'), p, c)
        for r, a, p, c in result['ALLOWED_PAIRS'] | result['DUAL_PRE_PAIRS']
        | result['ADAPTIVE_PRE_PAIRS'] | result['EXCEL_PRE_PAIRS']
        | result['FIGURE_CONTEXT_PRE_PAIRS'] if a.startswith('current-')
    } | {
        ('legacy-table-delivery-pre-runtime', 'current-collection', 'batch-collection/1', result['COLLECTION_DERIVATION']),
        ('legacy-table-delivery-pre-runtime', 'current-predictions', result['POLICY'], result['DERIVATION']),
    })
    return result



class ScopeGroupsInstructionCompatibilityTests(unittest.TestCase):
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
        self.assertTrue(hasattr(profiles, 'PRE_SCOPE_GROUPS_INSTRUCTION_PINS'), 'pre-scope-groups instruction boundary is missing')
        self.assertEqual(profiles.PRE_SCOPE_GROUPS_INSTRUCTION_PINS, self.authority['CURRENT_INSTRUCTION_PINS'])
        self.assertEqual(len(profiles.PRE_DUAL_INSTRUCTION_PINS), 14)
        self.assertEqual(len(profiles.PRE_SCOPE_GROUPS_INSTRUCTION_PINS), 16)

    def test_every_previous_authority_value_matches_immutable_parent_and_root_baseline(self):
        expected = {name: self.authority[name] for name in AUTHORITY_NAMES}
        # Captured from the actual trusted parent checkout module, independently of this static reader.
        self.assertEqual(hashlib.sha256(previous.canonical(expected)).hexdigest(),
                         'ebdaccf59b9dd3ed49b5879075cff516a204c8961df77e49ae908399d32b262d')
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
        self.assertEqual(len(new), len(old) + 5)
        self.assertEqual(ast.literal_eval(ast.parse(new[-3]).body[0].value),
                         profiles.PRE_HANDOFF_INSTRUCTION_PINS)
        self.assertEqual(ast.literal_eval(ast.parse(new[-2]).body[0].value),
                         profiles.PRE_AUTONOMOUS_INSTRUCTION_PINS)
        self.assertEqual(ast.literal_eval(ast.parse(new[-1]).body[0].value),
                         profiles.PRE_SOURCE_DISCOVERY_INSTRUCTION_PINS)

    def test_exact_parent_profiles_and_finite_outer_pairs(self):
        self.assertTrue(hasattr(profiles, 'SCOPE_GROUPS_PRE_RUNTIMES'), 'pre-scope-groups runtime profile is missing')
        for kind, (count, digest) in COUNTS_HASHES.items():
            group = profiles.SCOPE_GROUPS_PRE_RUNTIMES if kind == 'runtime' else profiles.SCOPE_GROUPS_PRE_ARCHIVES
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual((len(profile['pins']), hashlib.sha256(previous.canonical(profile['pins'])).hexdigest()),
                             (count, digest))
        previous_pairs = self.authority['ALLOWED_PAIRS'] | self.authority['DUAL_PRE_PAIRS'] | self.authority['ADAPTIVE_PRE_PAIRS'] | self.authority['EXCEL_PRE_PAIRS'] | self.authority['FIGURE_CONTEXT_PRE_PAIRS'] | self.authority['TABLE_DELIVERY_PRE_PAIRS']
        expected = {
            (PREFIX + 'runtime' if r == 'current-runtime' else r, a.replace('current-', PREFIX), p, c)
            for r, a, p, c in previous_pairs if a.startswith('current-')
        } | {
            (PREFIX + 'runtime', 'current-collection', 'batch-collection/1', profiles.COLLECTION_DERIVATION),
            (PREFIX + 'runtime', 'current-predictions', profiles.POLICY, profiles.DERIVATION),
        }
        self.assertEqual(profiles.SCOPE_GROUPS_PRE_PAIRS, frozenset(expected))
        self.assertEqual(len(expected), 46)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[-1])
        for kind in ('collection', 'predictions'):
            policy, contract = (('batch-collection/1', profiles.COLLECTION_DERIVATION) if kind == 'collection'
                                else (profiles.POLICY, profiles.DERIVATION))
            self.assertEqual(profiles.archive_contract(PREFIX + kind, kind), profiles.CONTRACTS[kind])
            for runtime, archive in (('current-runtime', PREFIX + kind),
                                     (PREFIX + 'runtime', 'legacy-dual-pre-' + kind),
                                     (PREFIX + 'runtime', 'legacy-adaptive-pre-' + kind),
                                     (PREFIX + 'runtime', 'legacy-excel-pre-' + kind),
                                     (PREFIX + 'runtime', 'legacy-figure-context-pre-' + kind),
                                     (PREFIX + 'runtime', 'legacy-table-delivery-pre-' + kind)):
                with self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(runtime, archive, policy, contract)
        for r, a, p, c in expected:
            for invalid in ((r, a, 'unknown', c), (r, a, p, 'unknown'), ('unknown', a, p, c), (r, 'unknown', p, c)):
                with self.assertRaisesRegex(ValueError, 'Unsupported'):
                    profiles.admit_pair(*invalid)

    def test_parent_runtime_and_both_archives_match_inert_bytes_after_move(self):
        self.assertTrue(hasattr(profiles, 'SCOPE_GROUPS_PRE_RUNTIMES'), 'pre-scope-groups runtime profile is missing')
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
        self.assertTrue(hasattr(profiles, 'SCOPE_GROUPS_PRE_CREATORS'), 'pre-scope-groups creator profile is missing')
        self.assertEqual(profiles.SCOPE_GROUPS_PRE_CREATORS, ((PREFIX + 'runtime', PREFIX + 'predictions'),))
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
