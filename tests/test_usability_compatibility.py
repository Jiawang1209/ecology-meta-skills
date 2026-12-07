"""Exact pre-usability authority; Git blobs are read as data and never imported."""
import ast
import copy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import test_batch_jobs
import trusted_artifact_profiles as profiles

ROOT = Path(__file__).resolve().parents[1]
PARENT = 'd87df3a8774b320a9bcab0437c3253c85bf74324'
PREFIX = 'legacy-pilot-pre-'
SKILL = 'skills/ecology-meta-extraction/'
COUNTS_HASHES = {
    'runtime': (52, '8e7cf12c687783a3bfba283cc0dc9d099ff65178d06974af517b3edb0c2dd6d7'),
    'collection': (39, 'bf12e2a0e626b6fdb7524530fadea27fddd40405b3b0f93e6c5e5fe3569e0f4b'),
    'predictions': (40, 'b96a8d9b29f68e56d514d8198750dd3ad3efee295e50c678d5dab2df647b8067'),
}


@lru_cache(maxsize=1)
def pre_blind_authority():
    """Freeze historical totals at reviewed Git bytes, checking every old value.

    New revision registrations may append authority. Historical tests retain
    their original inventories and totals; live authentication stays on profiles.
    Only literal assignments are read, never historical Python execution.
    """
    commit = '59cbad99da416e67d13c899ce1a83f8ac435fe97'
    raw = subprocess.run(['git', 'show', commit + ':' + SKILL + 'scripts/trusted_artifact_profiles.py'],
                         cwd=ROOT, check=True, capture_output=True).stdout
    names = {'LEGACY_RUNTIMES', 'LEGACY_ARCHIVES', 'ALLOWED_PAIRS', 'V1_CREATOR_PROFILES',
             'POLICY', 'DERIVATION', 'COLLECTION_DERIVATION'}
    values = {}

    def literal(node):
        if isinstance(node, ast.Name) and node.id in names:
            return values[node.id]
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.BitOr, ast.Add)):
            left, right = literal(node.left), literal(node.right)
            return left | right if isinstance(node.op, ast.BitOr) else left + right
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == 'frozenset' and len(node.args) == 1 and not node.keywords):
            return frozenset(literal(node.args[0]))
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            items = [literal(item) for item in node.elts]
            return tuple(items) if isinstance(node, ast.Tuple) else set(items) if isinstance(node, ast.Set) else items
        return ast.literal_eval(node)

    for node in ast.parse(raw).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in names:
                values[target.id] = literal(node.value)
            elif (isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
                  and target.value.id in {'LEGACY_RUNTIMES', 'LEGACY_ARCHIVES'}):
                values[target.value.id][ast.literal_eval(target.slice)] = literal(node.value)
    for name, old in values.items():
        current = getattr(profiles, name)
        if isinstance(old, dict):
            if any(current.get(key) != value for key, value in old.items()):
                raise AssertionError('Reviewed historical authority changed: ' + name)
        elif isinstance(old, frozenset):
            if not old <= current:
                raise AssertionError('Reviewed historical pairs removed: ' + name)
        elif isinstance(old, tuple) and current[:len(old)] != old:
            raise AssertionError('Reviewed historical creator identities changed: ' + name)
        elif isinstance(old, str) and current != old:
            raise AssertionError('Reviewed historical contract changed: ' + name)
    return SimpleNamespace(**values)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), default=sorted).encode()


def sources_from_git(parent=PARENT, expected_count=53):
    """Capture only inert, regular source blobs at one immutable commit."""
    def git(*args):
        return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True).stdout
    if git('rev-parse', parent + '^{commit}').decode().strip() != parent:
        raise AssertionError('Exact pre-usability source commit differs')
    records = git('ls-tree', '-rz', '--full-tree', parent, '--', SKILL,
                  'benchmarks/evaluate_extraction.py')
    sources = {}
    for record in records.split(b'\0'):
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
        raw = git('show', parent + ':' + name)
        if hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != oid:
            raise AssertionError('Frozen Git blob identity differs')
        sources[name] = raw
    if len(sources) != expected_count:
        raise AssertionError('Exact pre-usability source membership differs')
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


reviewed = pre_blind_authority()


class UsabilityCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = sources_from_git()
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

    def test_current_instruction_closure_matches_reviewed_semantic_text(self):
        runtime = profiles._current_runtime(ROOT / SKILL / 'scripts')
        instructions = [p for p in runtime if not p['path'].endswith('.py')]
        self.assertEqual(len(runtime), 57)
        self.assertEqual(len(instructions), 16)
        self.assertEqual(instructions, profiles.CURRENT_INSTRUCTION_PINS)
        self.assertEqual(len(profiles.PRE_WORKFLOW_INSTRUCTION_PINS), 16)
        self.assertEqual(hashlib.sha256(canonical(profiles.PRE_WORKFLOW_INSTRUCTION_PINS)).hexdigest(),
                         '52584353aa6a790134b96243fca025f28b01c75918172058f61f824b47f16b02')

    def test_exact_131_pins_and_previous_whole_authority_are_preserved(self):
        for kind, (count, sha) in COUNTS_HASHES.items():
            group = reviewed.LEGACY_RUNTIMES if kind == 'runtime' else reviewed.LEGACY_ARCHIVES
            self.assertTrue(PREFIX + kind in group, 'Exact pre-usability cohort missing')
            profile = group[PREFIX + kind]
            self.assertEqual(profile['source_commit'], PARENT)
            self.assertEqual(profile['pins'], self.inventories[kind])
            self.assertEqual(len(profile['pins']), count)
            self.assertEqual(hashlib.sha256(canonical(profile['pins'])).hexdigest(), sha)
        old = {name: getattr(reviewed if name in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES', 'ALLOWED_PAIRS', 'V1_CREATOR_PROFILES') else profiles, name) for name in (
            'ALLOWED_PAIRS', 'COLLECTION_DERIVATION', 'CONTRACTS', 'DERIVATION',
            'LEGACY_ARCHIVES', 'LEGACY_RUNTIMES', 'POLICY', 'V1_CREATOR_PROFILES')}
        for name in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES'):
            old[name] = {k: v for k, v in old[name].items() if not k.startswith((PREFIX, 'legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))}
        old['ALLOWED_PAIRS'] = sorted(p for p in old['ALLOWED_PAIRS'] if not any(v.startswith((PREFIX, 'legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p))
        old['V1_CREATOR_PROFILES'] = [p for p in old['V1_CREATOR_PROFILES'] if not any(v.startswith((PREFIX, 'legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p)]
        self.assertEqual(hashlib.sha256(canonical(old)).hexdigest(),
                         '870eaa5a20e465c4398f8cdac965ab596e43ccb2f75a213856587d1177940983')
        self.assertEqual(sum(len(v['pins']) for group in (reviewed.LEGACY_RUNTIMES, reviewed.LEGACY_ARCHIVES)
                             for name, v in group.items() if not name.startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))), 1415)
        self.assertEqual(len([p for p in reviewed.ALLOWED_PAIRS if not any(v.startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p)]), 208)
        self.assertEqual(len([p for p in reviewed.V1_CREATOR_PROFILES if not p[0].startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))]), 11)

    def test_exact_pairs_reuse_only_previous_current_outer_boundaries(self):
        old = {p for p in reviewed.ALLOWED_PAIRS if not any(v.startswith((PREFIX, 'legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p)}
        expected = {(PREFIX + 'runtime' if r == 'current-runtime' else r,
                     a.replace('current-', PREFIX), p, c)
                    for r, a, p, c in old if a.startswith('current-')}
        expected |= {(PREFIX + 'runtime', 'current-collection', 'batch-collection/1', 'b3-replay-index/1'),
                     (PREFIX + 'runtime', 'current-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')}
        actual = {p for p in reviewed.ALLOWED_PAIRS if any(v.startswith(PREFIX) for v in p) and not any(v.startswith(('legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p)}
        self.assertEqual(len(expected), 28)
        self.assertEqual(actual, expected)
        for pair in expected:
            self.assertEqual(profiles.admit_pair(*pair), pair[3])
        for runtime, archive, policy, contract in expected:
            for bad in ((runtime, archive, 'wrong-policy', contract),
                        (runtime, archive, policy, 'wrong-contract'),
                        ('unknown-runtime', archive, policy, contract)):
                with self.subTest(pair=bad), self.assertRaises(ValueError):
                    profiles.admit_pair(*bad)
        for kind in ('collection', 'predictions'):
            policy, contract = ('batch-collection/1', 'b3-replay-index/1') if kind == 'collection' else (
                'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
            for runtime, archive in (('current-runtime', PREFIX + kind),
                                     (PREFIX + 'runtime', 'legacy-l2b-pre-' + kind)):
                with self.assertRaises(ValueError):
                    profiles.admit_pair(runtime, archive, policy, contract)

    def test_complete_frozen_runtime_and_both_archives_are_inert_and_authenticated(self):
        for kind in COUNTS_HASHES:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                pins = self.write_profile(root, kind)
                before = {p['path']: (root / p['path']).read_bytes() for p in pins}
                with patch.object(subprocess, 'run', side_effect=AssertionError('Saved code must stay inert')):
                    identity = (profiles.match_runtime_profile(root, self.runtime(pins)) if kind == 'runtime'
                                else profiles.match_archive_profile(root, pins, kind, evaluator=ROOT / 'benchmarks/evaluate_extraction.py'))
                self.assertEqual(identity, PREFIX + kind)
                self.assertEqual(before, {p['path']: (root / p['path']).read_bytes() for p in pins})

    def test_unknown_repin_subset_extra_and_mixed_closures_are_rejected(self):
        for kind in COUNTS_HASHES:
            for variant in (('unrepinned', 'repinned', 'subset', 'extra', 'extra-pinned', 'mixed')
                            + (('symlink',) if kind == 'runtime' else ())):
                with self.subTest(kind=kind, variant=variant), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary).resolve()
                    pins = self.write_profile(root, kind)
                    pin = next(p for p in pins if p['path'].endswith('/extraction.py'))
                    path = root / pin['path']
                    if variant in ('unrepinned', 'repinned'):
                        path.write_bytes(b'raise AssertionError("inert unknown code")\n')
                        if variant == 'repinned':
                            pin.update(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                    elif variant == 'subset':
                        path.unlink()
                        pins.remove(pin)
                    elif variant.startswith('extra'):
                        target = path.with_name('unreviewed.py')
                        target.write_bytes(b'raise AssertionError("inert extra code")\n')
                        if variant == 'extra-pinned':
                            pins.append(dict(path=target.relative_to(root).as_posix(), bytes=target.stat().st_size,
                                             sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
                            pins.sort(key=lambda p: p['path'])
                    elif variant == 'symlink':
                        outside = root / 'outside'
                        path.rename(outside)
                        path.symlink_to(outside)
                    else:
                        other = next(p for p in pins if p['path'].endswith('/figure_contract.py'))
                        path.write_bytes((root / other['path']).read_bytes())
                        pin.update(bytes=other['bytes'], sha256=other['sha256'])
                    with patch.object(subprocess, 'run', side_effect=AssertionError('Saved code must stay inert')):
                        with self.assertRaises(ValueError):
                            if kind == 'runtime':
                                profiles.match_runtime_profile(root, self.runtime(pins))
                            else:
                                profiles.match_archive_profile(root, pins, kind, evaluator=ROOT / 'benchmarks/evaluate_extraction.py')

    def test_creator_alias_needs_exact_whole_creator_and_its_own_input_profiles(self):
        expected = dict(runtime_profile_id=PREFIX + 'runtime', archive_profile_id=PREFIX + 'predictions', validated=True)
        recorded = dict(runtime_profile_id='current-runtime', archive_profile_id='current-predictions', validated=True)
        pins = [dict(p, path='implementation/' + Path(p['path']).name) for p in self.inventories['predictions']]
        paths = [p['path'] for p in pins]
        self.assertEqual([p for p in reviewed.V1_CREATOR_PROFILES if p[0].startswith(PREFIX)],
                         [(PREFIX + 'runtime', PREFIX + 'predictions')])
        self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, pins, paths), recorded)
        for variant in ('subset', 'extra', 'unknown', 'wrong-membership', 'mixed'):
            altered = copy.deepcopy(pins)
            members = list(paths)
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
                old = next(p for p in reviewed.LEGACY_ARCHIVES['legacy-l2b-pre-predictions']['pins']
                           if p['path'] == 'toolchain/trusted_artifact_profiles.py')
                selected = next(p for p in altered if p['path'] == 'implementation/trusted_artifact_profiles.py')
                selected.update(bytes=old['bytes'], sha256=old['sha256'])
            with self.subTest(variant=variant):
                self.assertEqual(profiles.v1_creator_local_validation(expected, recorded, altered, members), expected)
        wrong = dict(expected, runtime_profile_id='legacy-l2b-pre-runtime', archive_profile_id='legacy-l2b-pre-predictions')
        self.assertEqual(profiles.v1_creator_local_validation(wrong, recorded, pins, paths), wrong)
        self.assertEqual(recorded['runtime_profile_id'], 'current-runtime')
