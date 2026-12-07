"""Finite pre-portable-runtime authority; immutable Git blobs stay inert."""
import ast
import copy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_batch_jobs  # Install the repository's script import path.
import trusted_artifact_profiles as profiles

ROOT = Path(__file__).resolve().parents[1]
PARENT = '44a3b20e8555af46d8f8807959bf133a864239e0'
PREFIX = 'legacy-portable-pre-'
SKILL = 'skills/ecology-meta-extraction/'
REGISTRY = SKILL + 'scripts/trusted_artifact_profiles.py'
COHORTS = ('DUAL', 'ADAPTIVE', 'EXCEL', 'FIGURE_CONTEXT', 'TABLE_DELIVERY',
           'SCOPE_GROUPS', 'WORKFLOW', 'CONDITIONAL', 'HANDOFF', 'AUTONOMOUS',
           'SOURCE_DISCOVERY')
COUNTS_HASHES = {
    'runtime': (57, '934a954a627fc9a276fbb1d578826eb48f697bf4dec24db2ba3bbc3b58f54191'),
    'collection': (41, 'a0fc4d3dee8ee959733bc6e36bdd7a5a4bf7e46d688fc277057ee7a5a08ddbd5'),
    'predictions': (42, 'dc08466a79300fac4a52deb9034d5d8744fbc3ae0997d2a15176fa1e45f009c6'),
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


@lru_cache(maxsize=1)
def frozen_sources():
    """Read only checked regular blobs at the literal reviewed commit."""
    def git(*args):
        return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True).stdout
    if git('rev-parse', PARENT + '^{commit}').decode().strip() != PARENT:
        raise AssertionError('Exact pre-portable source commit differs')
    sources = {}
    for record in git('ls-tree', '-rz', '--full-tree', PARENT, '--', SKILL,
                      'benchmarks/evaluate_extraction.py').split(b'\0'):
        if not record:
            continue
        metadata, encoded = record.split(b'\t', 1)
        mode, kind, oid = metadata.decode().split()
        name = encoded.decode()
        if not ((name.startswith(SKILL) and Path(name).suffix in ('.py', '.md', '.json'))
                or name == 'benchmarks/evaluate_extraction.py'):
            continue
        if (mode, kind) != ('100644', 'blob') or '..' in Path(name).parts or Path(name).is_absolute():
            raise AssertionError('Unexpected frozen source kind or path')
        raw = git('show', PARENT + ':' + name)
        if hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != oid:
            raise AssertionError('Frozen Git blob identity differs')
        sources[name] = raw
    if len(sources) != 58:
        raise AssertionError('Exact pre-portable source membership differs')
    return sources


def inventories(sources):
    result = {}
    for kind in COUNTS_HASHES:
        pins = []
        for name, raw in sources.items():
            if name.startswith(SKILL):
                if kind != 'runtime' and not name.endswith('.py'):
                    continue
                logical = ('runtime/skill/' + name.removeprefix(SKILL) if kind == 'runtime'
                           else 'toolchain/' + Path(name).name)
            elif kind == 'predictions':
                logical = 'toolchain/evaluate_extraction.py'
            else:
                continue
            pins.append(dict(path=logical, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        result[kind] = sorted(pins, key=lambda p: p['path'])
    return result


def all_pairs():
    return set().union(profiles.ALLOWED_PAIRS,
                       *(getattr(profiles, cohort + '_PRE_PAIRS') for cohort in COHORTS))


class PortableInstructionCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = frozen_sources()
        cls.inventories = inventories(cls.sources)

    def write_profile(self, root, kind):
        pins = copy.deepcopy(self.inventories[kind])
        for pin in pins:
            name = pin['path']
            source = (SKILL + name.removeprefix('runtime/skill/') if kind == 'runtime'
                      else 'benchmarks/evaluate_extraction.py' if name == 'toolchain/evaluate_extraction.py'
                      else SKILL + 'scripts/' + Path(name).name)
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.sources[source])
        return pins

    @staticmethod
    def runtime(pins):
        python = [p for p in pins if p['path'].endswith('.py')]
        return dict(skill=dict(module_pins=pins), tool=dict(pins=python), reader=dict(pins=python))

    def test_current_instruction_closure_changes_only_reviewed_portable_guidance(self):
        pins = profiles._current_runtime(ROOT / SKILL / 'scripts')
        instructions = [p for p in pins if not p['path'].endswith('.py')]
        self.assertEqual((len(pins), len(instructions)), (57, 16))
        self.assertEqual(instructions, profiles.CURRENT_INSTRUCTION_PINS)
        old = [p for p in self.inventories['runtime'] if not p['path'].endswith('.py')]
        self.assertEqual(profiles.PRE_PORTABLE_INSTRUCTION_PINS, old)
        changed = [p for p, q in zip(instructions, old) if p != q]
        self.assertEqual(changed, [dict(path='runtime/skill/SKILL.md', bytes=18485,
                                      sha256='a9cc802fd00be20786c5be36d78a83d83ec3a51ea1e87dacd57cc00f48035d8b'),
                                  dict(path='runtime/skill/references/dual-agent-review.md', bytes=14901,
                                      sha256='c6fbb0e2b70405344d15470c13bed624c3d1ebd8693c244c7429af38ee7e3be8')])

    def test_exact_whole_inventories_match_independent_git_blobs(self):
        for kind, (count, digest) in COUNTS_HASHES.items():
            group = profiles.LEGACY_RUNTIMES if kind == 'runtime' else profiles.LEGACY_ARCHIVES
            self.assertIn(PREFIX + kind, group, 'Exact pre-portable cohort missing')
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            if kind != 'runtime':
                self.assertEqual(profile['kind'], kind)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual(len(profile['pins']), count)
            self.assertEqual(hashlib.sha256(canonical(profile['pins'])).hexdigest(), digest)

    def test_registry_is_append_only_and_all_nine_function_bodies_are_unchanged(self):
        old = self.sources[REGISTRY]
        current = (ROOT / REGISTRY).read_bytes()
        self.assertTrue(current.startswith(old), 'Historical registry source bytes changed')
        old_tree, current_tree = ast.parse(old), ast.parse(current)
        old_functions = {n.name: ast.dump(n, include_attributes=False) for n in old_tree.body
                         if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        current_functions = {n.name: ast.dump(n, include_attributes=False) for n in current_tree.body
                             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.assertEqual(len(old_functions), 9)
        self.assertEqual(current_functions, old_functions)

    def test_exact_pairs_translate_only_previous_current_outer_boundaries(self):
        pairs = all_pairs()
        old = {p for p in pairs if not any(v.startswith(PREFIX) for v in p)}
        self.assertEqual(len(old), 928)
        self.assertEqual(hashlib.sha256(canonical(sorted(old))).hexdigest(),
                         '712bca3ac5c188192c6e3e8a7aae22b86a0304a11dce63b2b1e33684ea259bfa')
        expected = {(PREFIX + 'runtime' if r == 'current-runtime' else r,
                     a.replace('current-', PREFIX), policy, contract)
                    for r, a, policy, contract in old if a.startswith('current-')}
        expected |= {(PREFIX + 'runtime', 'current-collection', 'batch-collection/1', 'b3-replay-index/1'),
                     (PREFIX + 'runtime', 'current-predictions', profiles.POLICY, profiles.DERIVATION)}
        actual = pairs - old
        self.assertEqual(len(expected), 62)
        self.assertEqual(actual, expected)
        self.assertTrue(expected <= profiles.ALLOWED_PAIRS)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[3])
            for bad in ((pair[0], pair[1], 'unknown-policy', pair[3]),
                        (pair[0], pair[1], pair[2], 'unknown-contract'),
                        ('unknown-runtime', *pair[1:])):
                with self.subTest(pair=bad), self.assertRaises(ValueError):
                    profiles.admit_pair(*bad)
        for kind, policy, contract in (('collection', 'batch-collection/1', 'b3-replay-index/1'),
                                       ('predictions', profiles.POLICY, profiles.DERIVATION)):
            for runtime, archive in (('current-runtime', PREFIX + kind),
                                     (PREFIX + 'runtime', 'legacy-pdf-table-pre-' + kind)):
                with self.subTest(runtime=runtime, archive=archive), self.assertRaises(ValueError):
                    profiles.admit_pair(runtime, archive, policy, contract)

    def test_frozen_profiles_authenticate_without_executing_saved_code_or_git(self):
        for kind in COUNTS_HASHES:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                pins = self.write_profile(root, kind)
                before = {p['path']: (root / p['path']).read_bytes() for p in pins}
                with patch.object(subprocess, 'run', side_effect=AssertionError('Frozen code must stay inert')):
                    identity = (profiles.match_runtime_profile(root, self.runtime(pins)) if kind == 'runtime'
                                else profiles.match_archive_profile(root, pins, kind,
                                       evaluator=ROOT / 'benchmarks/evaluate_extraction.py'))
                self.assertEqual(identity, PREFIX + kind)
                self.assertEqual(before, {p['path']: (root / p['path']).read_bytes() for p in pins})

    def test_mutation_repin_subsets_extras_and_mixed_profiles_are_rejected(self):
        for kind in COUNTS_HASHES:
            variants = ('unrepinned', 'repinned', 'subset', 'extra', 'extra-pinned', 'mixed')
            if kind == 'runtime':
                variants += ('repinned-instructions', 'repinned-guide', 'symlink')
            for variant in variants:
                with self.subTest(kind=kind, variant=variant), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary).resolve()
                    pins = self.write_profile(root, kind)
                    suffix = ('/SKILL.md' if variant == 'repinned-instructions' else
                              '/dual-agent-review.md' if variant == 'repinned-guide' else '/extraction.py')
                    pin = next(p for p in pins if p['path'].endswith(suffix))
                    target = root / pin['path']
                    if variant in ('unrepinned', 'repinned', 'repinned-instructions', 'repinned-guide'):
                        target.write_bytes(b'Unreviewed inert mutation\n')
                        if variant != 'unrepinned':
                            pin.update(bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest())
                    elif variant == 'subset':
                        target.unlink(); pins.remove(pin)
                    elif variant.startswith('extra'):
                        extra = target.with_name('unreviewed.py')
                        extra.write_bytes(b'Inert extra file\n')
                        if variant == 'extra-pinned':
                            pins.append(dict(path=extra.relative_to(root).as_posix(), bytes=extra.stat().st_size,
                                             sha256=hashlib.sha256(extra.read_bytes()).hexdigest()))
                            pins.sort(key=lambda p: p['path'])
                    elif variant == 'symlink':
                        outside = root / 'outside'
                        target.rename(outside); target.symlink_to(outside)
                    else:
                        source = next(p for p in pins if p['path'].endswith('/figure_contract.py'))
                        target.write_bytes((root / source['path']).read_bytes())
                        pin.update(bytes=source['bytes'], sha256=source['sha256'])
                    with patch.object(subprocess, 'run', side_effect=AssertionError('Frozen code must stay inert')):
                        with self.assertRaises(ValueError):
                            if kind == 'runtime':
                                profiles.match_runtime_profile(root, self.runtime(pins))
                            else:
                                profiles.match_archive_profile(root, pins, kind,
                                    evaluator=ROOT / 'benchmarks/evaluate_extraction.py')

    def test_creator_alias_requires_exact_whole_creator_and_own_input_identities(self):
        creators = (profiles.V1_CREATOR_PROFILES
                    + sum((getattr(profiles, c + '_PRE_CREATORS') for c in COHORTS), ()))
        old = tuple(p for p in creators if not p[0].startswith(PREFIX))
        self.assertEqual(len(old), 27)
        self.assertEqual(hashlib.sha256(canonical(old)).hexdigest(),
                         '04c0f349c8c14f8af4b79ed481ecf2352b7df7e784b6655c152175925b74045f')
        identity = (PREFIX + 'runtime', PREFIX + 'predictions')
        self.assertEqual([p for p in creators if p[0].startswith(PREFIX)], [identity])
        self.assertIn(identity, profiles.V1_CREATOR_PROFILES)
        expected = dict(runtime_profile_id=identity[0], archive_profile_id=identity[1], validated=True)
        recorded = dict(runtime_profile_id='current-runtime', archive_profile_id='current-predictions', validated=True)
        pins = [dict(p, path='implementation/' + Path(p['path']).name) for p in self.inventories['predictions']]
        paths = [p['path'] for p in pins]
        self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, pins, paths), recorded)
        for variant in ('subset', 'extra', 'unknown', 'wrong-membership', 'mixed'):
            altered, members = copy.deepcopy(pins), list(paths)
            if variant == 'subset':
                altered.pop(); members.pop()
            elif variant == 'extra':
                altered.append(dict(path='implementation/extra.py', bytes=0, sha256=hashlib.sha256(b'').hexdigest()))
                members.append('implementation/extra.py')
            elif variant == 'unknown':
                altered[0]['sha256'] = '0' * 64
            elif variant == 'wrong-membership':
                members.pop()
            else:
                old_pin = next(p for p in profiles.LEGACY_ARCHIVES['legacy-pdf-table-pre-predictions']['pins']
                               if p['path'] == 'toolchain/trusted_artifact_profiles.py')
                pin = next(p for p in altered if p['path'] == 'implementation/trusted_artifact_profiles.py')
                pin.update(bytes=old_pin['bytes'], sha256=old_pin['sha256'])
            with self.subTest(variant=variant):
                self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, altered, members), expected)
        wrong = dict(expected, runtime_profile_id='legacy-blind-pre-runtime',
                     archive_profile_id='legacy-blind-pre-predictions')
        self.assertEqual(profiles.v1_creator_local_validation(wrong, recorded, pins, paths), wrong)


if __name__ == '__main__':
    unittest.main()
