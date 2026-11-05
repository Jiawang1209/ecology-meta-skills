"""Finite K0 authority from immutable Git; invented, owned V1 fixtures only."""
import ast
import builtins
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_v1_creator_compatibility as v1

batch, evaluation, ROOT = v1.batch, v1.evaluation, v1.ROOT
K0_COMMIT = 'f4b04365905b79454e320b96ad3d0dde55d940fb'
PRE_K0_COMMIT = '80347b920f494b78f829538af5b4a1f2658b9269'
REGISTRY = 'skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py'
SOURCE_ROOTS = ('skills/ecology-meta-extraction', 'benchmarks/evaluate_extraction.py', 'tests')


def profile_snapshot(commit):
    """Read authorization literals, never execute a historical registry blob."""
    names = {'LEGACY_RUNTIMES', 'LEGACY_ARCHIVES', 'ALLOWED_PAIRS',
             'V1_CREATOR_PROFILES', 'CURRENT_INSTRUCTION_PINS', 'CONTRACTS',
             'POLICY', 'DERIVATION', 'COLLECTION_DERIVATION'}
    result = {}

    def literal(node):
        if isinstance(node, ast.Name):
            if node.id not in {'ALLOWED_PAIRS', 'POLICY', 'DERIVATION', 'COLLECTION_DERIVATION'}:
                raise ValueError('Unexpected authorization name: ' + node.id)
            return result[node.id]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            return literal(node.left) | literal(node.right)
        if isinstance(node, ast.Call):
            if not (isinstance(node.func, ast.Name) and node.func.id == 'frozenset'
                    and len(node.args) == 1 and not node.keywords):
                raise ValueError('Unexpected authorization call')
            return frozenset(literal(node.args[0]))
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            values = [literal(item) for item in node.elts]
            return tuple(values) if isinstance(node, ast.Tuple) else set(values) if isinstance(node, ast.Set) else values
        return ast.literal_eval(node)

    for node in ast.parse(v1.git_bytes(commit, REGISTRY)).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in names:
                result[target.id] = literal(node.value)
            elif (isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
                  and target.value.id in {'LEGACY_RUNTIMES', 'LEGACY_ARCHIVES'}):
                result[target.value.id][ast.literal_eval(target.slice)] = literal(node.value)
    return result


def immutable_sources():
    resolved = subprocess.run(['git', 'rev-parse', PRE_K0_COMMIT + '^{commit}'], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    if resolved != PRE_K0_COMMIT:
        raise AssertionError('Fixed trusted producer Git prerequisite mismatch')
    raw = subprocess.run(['git', 'ls-tree', '-rz', '--full-tree', PRE_K0_COMMIT, '--', *SOURCE_ROOTS],
                         cwd=ROOT, capture_output=True, check=True).stdout
    sources = {}
    for record in raw.split(b'\0'):
        if not record:
            continue
        metadata, encoded = record.split(b'\t', 1)
        mode, kind, oid = metadata.decode().split()
        path = encoded.decode()
        if (mode, kind) != ('100644', 'blob'):
            raise AssertionError('Trusted producer must contain regular tracked blobs only')
        if Path(path).is_absolute() or '..' in Path(path).parts or not any(path == r or path.startswith(r + '/') for r in SOURCE_ROOTS):
            raise AssertionError('Escaping trusted producer path')
        value = v1.git_bytes(PRE_K0_COMMIT, path)
        sources[path] = dict(raw=value, sha256=hashlib.sha256(value).hexdigest(), bytes=len(value), git_blob=oid)
    if len(sources) != 86:
        raise AssertionError('Fixed trusted producer complete source membership changed')
    return sources


def git_inventories(sources):
    inventory = {}
    for kind in ('runtime', 'collection', 'predictions'):
        pins = []
        for path, value in sources.items():
            if path.startswith('skills/ecology-meta-extraction/') and Path(path).suffix in ('.py', '.md', '.json'):
                if kind != 'runtime' and not path.endswith('.py'):
                    continue
                logical = ('runtime/skill/' + path.removeprefix('skills/ecology-meta-extraction/')) if kind == 'runtime' else 'toolchain/' + Path(path).name
            elif kind == 'predictions' and path == 'benchmarks/evaluate_extraction.py':
                logical = 'toolchain/evaluate_extraction.py'
            else:
                continue
            pins.append(dict(path=logical, sha256=value['sha256'], bytes=value['bytes']))
        inventory[kind] = sorted(pins, key=lambda p: p['path'])
    return inventory


PRODUCE = '''import json,sys
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir()
sys.path[:0]=[str(root/'tests'),str(root/'benchmarks')]
import test_reference_evaluation as f
case=f.ReferenceEvaluationTests();case.setUp()
try:
    if len(sys.argv)==3:
        case.source_fixture()
        receipt=case.evaluate(name=str(out/'report'))
    else:
        p=f.evaluation.freeze_predictions(Path(sys.argv[3]),out/'prediction')
        receipt=f.evaluation.evaluate_predictions(p,None,Path(p.path).parent/'protocols.json',out/'report')
    print(json.dumps(receipt.__dict__))
finally:case.doCleanups()
'''

# Audit instrumentation is propagated to the current validator child, never to
# saved implementation/toolchain code. It is deliberately not an OS sandbox.
CHILD_GUARD = '''import sys,socket
from pathlib import Path
_blocked=tuple(Path(p).resolve() for p in BLOCKED)
def _guard(event,args):
    if event.startswith('socket.'):
        raise AssertionError('network during current replay')
    if event in ('open','os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes)):
        path=Path(args[0]).resolve()
        if any(path==p or p in path.parents for p in _blocked):
            raise AssertionError('old path during current replay: '+str(path))
sys.addaudithook(_guard)
'''


class K0CompatibilityTests(unittest.TestCase):
    def setUp(self):
        v1.fixtures.ReferenceEvaluationTests.setUp(self)
        # The shared fixture reserves original/ for inputs; keep that owned
        # directory separate from this test's exclusive producer output.
        self.inputs.rename(self.root / 'fixture-inputs')
        self.inputs = self.root / 'fixture-inputs'

    repin_report = v1.V1CreatorCompatibilityTests.repin_report
    replace_creator = v1.V1CreatorCompatibilityTests.replace_creator

    def verified_producer(self):
        checkout = v1.git_checkout(self.root / 'trusted-pre-k0-source', PRE_K0_COMMIT)
        sources = immutable_sources()
        actual = set()
        for path in checkout.rglob('*'):
            self.assertFalse(path.is_symlink(), 'No symlink in trusted producer')
            if path.is_file():
                actual.add(path.relative_to(checkout).as_posix())
        self.assertEqual(actual, set(sources))
        for path, pin in sources.items():
            raw = (checkout / path).read_bytes()
            self.assertEqual(raw, pin['raw'])
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (pin['bytes'], pin['sha256']))
        inventories = git_inventories(sources)
        self.assertEqual([len(inventories[k]) for k in ('runtime', 'collection', 'predictions')], [46, 33, 34])
        self.assertEqual(len([p for p in inventories['runtime'] if not p['path'].endswith('.py')]), 13)
        self.producer_source_pins = {p: {k: v for k, v in pin.items() if k != 'raw'} for p, pin in sources.items()}
        return checkout

    def pre_k0_original(self, run=None):
        checkout = self.verified_producer()
        out = self.root / 'original'
        args = [sys.executable, '-B', '-S', '-c', PRODUCE, str(checkout), str(out)]
        if run is not None:
            args.append(str(run))
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = evaluation.EvaluationReceipt(**json.loads(result.stdout))
        with (out / 'evaluation-receipt.json').open('x') as stream:
            json.dump(receipt.__dict__, stream, sort_keys=True)
        report = batch.load(receipt.path)
        self.assertEqual(report['schema_version'], 'extraction-evaluation/1')
        self.assertIsNone(report['reference_pin'])
        if run is None:
            self.assertEqual(report['freeze_validation']['runtime_profile_id'], 'current-runtime')
        self.assertEqual(report['freeze_validation']['archive_profile_id'], 'current-predictions')
        self.assertEqual((batch.digest(Path(receipt.path)), Path(receipt.path).stat().st_size), (receipt.sha256, receipt.bytes))
        shutil.rmtree(checkout)
        self.assertFalse(checkout.exists())
        return receipt

    def test_k0_preserves_582_and_registers_113_immutable_git_entries(self):
        import trusted_artifact_profiles as profiles
        old = profile_snapshot(PRE_K0_COMMIT)
        self.assertEqual(sum(len(e['pins']) for g in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES') for e in old[g].values()), 582)
        for group in ('LEGACY_RUNTIMES', 'LEGACY_ARCHIVES'):
            for name, value in old[group].items():
                self.assertEqual(getattr(profiles, group)[name], value)
        expected = git_inventories(immutable_sources())
        unique = set()
        for kind, size in (('runtime', 46), ('collection', 33), ('predictions', 34)):
            group = profiles.LEGACY_RUNTIMES if kind == 'runtime' else profiles.LEGACY_ARCHIVES
            self.assertIn('legacy-k0-pre-' + kind, group, 'K0 whole profile missing')
            entry = group['legacy-k0-pre-' + kind]
            self.assertEqual(entry['source_commit'], PRE_K0_COMMIT)
            if kind != 'runtime':
                self.assertEqual(entry['kind'], kind)
            self.assertEqual(len(entry['pins']), size)
            self.assertEqual(entry['pins'], expected[kind])
            unique.update(p['sha256'] for p in entry['pins'])
        self.assertEqual(len(unique), 47)
        snapshot=profile_snapshot(K0_COMMIT)
        self.assertEqual(sum(len(e['pins']) for g in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES') for e in snapshot[g].values()),695)
        for group in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):
            self.assertEqual({name:getattr(profiles,group)[name] for name in snapshot[group]},snapshot[group])
        self.assertEqual(snapshot['V1_CREATOR_PROFILES'], old['V1_CREATOR_PROFILES'] + (('legacy-k0-pre-runtime', 'legacy-k0-pre-predictions'),))
        self.assertEqual(profiles.V1_CREATOR_PROFILES[:len(snapshot['V1_CREATOR_PROFILES'])],snapshot['V1_CREATOR_PROFILES'])
        for name in ('CONTRACTS', 'POLICY', 'DERIVATION', 'COLLECTION_DERIVATION'):
            self.assertEqual(getattr(profiles, name), old[name])

    def test_k0_adds_exactly_16_pairs_without_cartesian_authority(self):
        import trusted_artifact_profiles as profiles
        old = profile_snapshot(PRE_K0_COMMIT)['ALLOWED_PAIRS']
        expected = {(('legacy-k0-pre-runtime' if r == 'current-runtime' else r), a.replace('current-', 'legacy-k0-pre-'), p, c) for r, a, p, c in old if a.startswith('current-')}
        expected |= {('legacy-k0-pre-runtime', 'current-collection', 'batch-collection/1', 'b3-replay-index/1'), ('legacy-k0-pre-runtime', 'current-predictions', profiles.POLICY, profiles.DERIVATION)}
        self.assertEqual(len(old), 54)
        self.assertEqual(len(expected), 16)
        snapshot=profile_snapshot(K0_COMMIT)['ALLOWED_PAIRS']
        self.assertEqual(snapshot,old|expected);self.assertEqual(len(snapshot),70)
        runtime_ids={p[0] for p in snapshot};archive_ids={p[1] for p in snapshot}
        self.assertEqual({p for p in profiles.ALLOWED_PAIRS if p[0] in runtime_ids and p[1] in archive_ids},snapshot)
        for pair in old | expected:
            profiles.admit_pair(*pair)
        for kind in ('collection', 'predictions'):
            policy = profiles.POLICY if kind == 'predictions' else 'batch-collection/1'
            derivation = profiles.DERIVATION if kind == 'predictions' else profiles.COLLECTION_DERIVATION
            for runtime, archive, p, c in [('current-runtime', 'legacy-k0-pre-' + kind, policy, derivation), ('legacy-k0-pre-runtime', 'legacy-f7-' + kind, policy, derivation), ('unknown-runtime', 'legacy-k0-pre-' + kind, policy, derivation), ('legacy-k0-pre-runtime', 'current-' + kind, 'wrong-policy', derivation), ('legacy-k0-pre-runtime', 'current-' + kind, policy, 'wrong-derivation')]:
                with self.subTest(pair=(runtime, archive, p, c)), self.assertRaises(ValueError):
                    profiles.admit_pair(runtime, archive, p, c)

    def test_k0_whole_runtime_and_archive_reject_repin_mixed_unknown_or_subset(self):
        import trusted_artifact_profiles as profiles
        sources = immutable_sources()
        inventories = git_inventories(sources)
        for kind in ('runtime', 'collection', 'predictions'):
            root = self.root / ('whole-' + kind)
            root.mkdir()
            for pin in inventories[kind]:
                source = ('skills/ecology-meta-extraction/' + pin['path'].removeprefix('runtime/skill/')) if kind == 'runtime' else ('benchmarks/evaluate_extraction.py' if pin['path'] == 'toolchain/evaluate_extraction.py' else 'skills/ecology-meta-extraction/scripts/' + Path(pin['path']).name)
                target = root / pin['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(sources[source]['raw'])

            def match(directory):
                if kind == 'runtime':
                    pins = batch._pins(directory / 'runtime/skill')
                    pins = [dict(p, path='runtime/skill/' + p['path']) for p in pins]
                    python = [p for p in pins if p['path'].endswith('.py')]
                    return profiles.match_runtime_profile(directory, dict(skill=dict(module_pins=pins), tool=dict(pins=python), reader=dict(pins=python)))
                pins = [dict(p, path='toolchain/' + p['path']) for p in batch._pins(directory / 'toolchain')]
                return profiles.match_archive_profile(directory, pins, kind, evaluator=ROOT / 'benchmarks/evaluate_extraction.py')

            self.assertEqual(match(root), 'legacy-k0-pre-' + kind)
            for variant in ('mixed', 'unknown', 'subset', 'extra'):
                altered = self.root / (kind + '-' + variant)
                shutil.copytree(root, altered)
                code = altered / ('runtime/skill/scripts/trusted_artifact_profiles.py' if kind == 'runtime' else 'toolchain/trusted_artifact_profiles.py')
                if variant == 'mixed':
                    # C423 differs in both registry and annotation_kits; swapping
                    # only its registry creates a mixed, never whole, closure.
                    code.write_bytes(v1.git_bytes(v1.COMMITS['c423'], REGISTRY))
                elif variant == 'unknown':
                    code.write_text('raise AssertionError("inert unknown saved code")\n')
                elif variant == 'subset':
                    code.unlink()
                else:
                    (code.parent / 'unlisted.txt').write_text('unlisted physical member\n')
                with self.subTest(kind=kind, variant=variant), patch.object(subprocess, 'run', side_effect=AssertionError('Untrusted whole profile reached child')), self.assertRaises(ValueError):
                    match(altered)

    def test_k0_keeps_all_13_instruction_pins_byte_identical(self):
        import trusted_artifact_profiles as profiles
        expected = [p for p in git_inventories(immutable_sources())['runtime'] if not p['path'].endswith('.py')]
        self.assertEqual(len(expected), 13)
        self.assertEqual(profile_snapshot(K0_COMMIT)['CURRENT_INSTRUCTION_PINS'],expected)
        parent_nonpy=[p for p in profiles.LEGACY_RUNTIMES['legacy-l1-pre-runtime']['pins'] if not p['path'].endswith('.py')]
        self.assertEqual(parent_nonpy,expected)
        self.assertEqual(profile_snapshot(PRE_K0_COMMIT)['CURRENT_INSTRUCTION_PINS'], expected)
        for pin in expected:
            path = ROOT / 'skills/ecology-meta-extraction' / pin['path'].removeprefix('runtime/skill/')
            raw = v1.git_bytes(K0_COMMIT,path.relative_to(ROOT).as_posix())
            self.assertEqual(raw, v1.git_bytes(PRE_K0_COMMIT, path.relative_to(ROOT).as_posix()))
            self.assertEqual((hashlib.sha256(raw).hexdigest(), len(raw)), (pin['sha256'], pin['bytes']))

    def test_original_pre_k0_v1_true_move_keeps_receipt_and_labels(self):
        receipt = self.pre_k0_original()
        original = Path(receipt.path).parent
        before = batch._pins(original)
        labels = batch.load(receipt.path)['freeze_validation']
        copied = self.root / 'owned-copy' / 'report'
        copied.parent.mkdir()
        shutil.copytree(original, copied)
        self.assertEqual(batch._pins(copied), before)
        moved = self.root / 'moved' / 'report'
        moved.parent.mkdir()
        shutil.move(str(copied), moved)
        self.assertFalse(copied.exists())
        relocated = evaluation.EvaluationReceipt(str(moved / 'evaluation.json'), receipt.sha256, receipt.bytes)
        self.assertEqual(batch._pins(moved), before)
        blocked = [self.root / 'trusted-pre-k0-source', original.parent, copied.parent]
        commands = []
        real_run = subprocess.run
        def child(args, *a, **kw):
            if '-c' in args:
                self.assertEqual(args[args.index('-c') + 2], str(Path(batch.__file__).resolve().parent))
                args = list(args)
                index = args.index('-c') + 1
                args[index] = CHILD_GUARD.replace('BLOCKED', repr([str(p) for p in blocked])) + '\n' + args[index]
                completed = real_run(args, *a, **kw)
                commands.append((args, completed.returncode))
                return completed
            raise AssertionError('Unexpected non-current validator subprocess')
        def guard(real):
            def read(path, *a, **kw):
                if isinstance(path, (str, bytes, os.PathLike)):
                    resolved = Path(path).resolve()
                    if any(resolved == p or p in resolved.parents for p in blocked):
                        raise AssertionError('Old path during current replay: ' + str(path))
                return real(path, *a, **kw)
            return read
        with patch.object(subprocess, 'run', side_effect=child), patch('socket.socket', side_effect=AssertionError('network during replay')), patch.object(builtins, 'open', side_effect=guard(builtins.open)), patch.object(io, 'open', side_effect=guard(io.open)), patch.object(os, 'open', side_effect=guard(os.open)), patch.object(os, 'scandir', side_effect=guard(os.scandir)), patch.object(os, 'listdir', side_effect=guard(os.listdir)):
            prediction = moved / 'prediction/predictions.json'
            validated = evaluation.validate_predictions(evaluation.PredictionReceipt(str(prediction), batch.digest(prediction), prediction.stat().st_size))
            self.assertEqual(validated['runtime_profile_id'], 'legacy-k0-pre-runtime')
            self.assertEqual(validated['archive_profile_id'], 'legacy-k0-pre-predictions')
            self.assertTrue(evaluation.validate_evaluation(relocated)['validated'])
        self.assertTrue(commands, 'Typed current validator child required')
        self.assertTrue(all(code == 0 for _, code in commands))
        self.assertEqual(batch._pins(moved), before)
        self.assertEqual(batch._pins(original), before)
        self.assertEqual(batch.load(relocated.path)['freeze_validation'], labels)
        self.assertEqual(json.loads((original.parent / 'evaluation-receipt.json').read_text()), receipt.__dict__)
        self.assertEqual((batch.digest(Path(relocated.path)), Path(relocated.path).stat().st_size), (receipt.sha256, receipt.bytes))

    def test_k0_creator_over_f7_runtime_aliases_only_its_own_outer(self):
        old = v1.V1CreatorCompatibilityTests.original(self, 'f7')
        root = Path(old.path).parent
        before = batch._pins(root)
        receipt = self.pre_k0_original(root / 'prediction/run')
        report = batch.load(receipt.path)
        self.assertEqual(report['freeze_validation']['runtime_profile_id'], 'legacy-f7-runtime')
        self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])
        self.assertEqual(batch._pins(root), before)
        report['freeze_validation']['runtime_profile_id'] = 'current-runtime'
        forged = self.repin_report(Path(receipt.path).parent, report)
        with self.assertRaisesRegex(ValueError, 'Freeze replay evidence mismatch'):
            evaluation.validate_evaluation(forged)

    def test_k0_unknown_mixed_or_wrong_creator_cannot_alias(self):
        receipt = self.pre_k0_original()
        source = Path(receipt.path).parent
        before = batch._pins(source)
        for variant in ('wrong-f7', 'unknown', 'mixed', 'extra.txt', 'nested/extra.py', 'subset'):
            root = self.root / ('negative-' + variant.replace('/', '-'))
            shutil.copytree(source, root)
            report = batch.load(root / 'evaluation.json')
            refresh = True
            if variant == 'wrong-f7':
                self.replace_creator(root, 'f7')
            elif variant == 'unknown':
                (root / 'implementation/evaluate_extraction.py').write_text('raise AssertionError("never execute saved code")\n')
            elif variant == 'mixed':
                (root / 'implementation/evaluate_extraction.py').write_bytes(v1.git_bytes(v1.COMMITS['f7'], 'benchmarks/evaluate_extraction.py'))
            elif variant == 'subset':
                report['evaluator_runtime']['implementation_pins'] = [p for p in report['evaluator_runtime']['implementation_pins'] if p['path'] != 'implementation/annotation_kits.py']
                refresh = False
            else:
                extra = root / 'implementation' / variant
                extra.parent.mkdir(exist_ok=True)
                extra.write_text('raise AssertionError("unlisted saved code stays inert")\n')
                refresh = False
            forged = self.repin_report(root, report, refresh_implementation=refresh)
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                evaluation.validate_evaluation(forged)
        self.assertEqual(batch._pins(source), before)

    def test_unknown_inert_creator_with_stable_labels_keeps_strict_replay(self):
        receipt = self.pre_k0_original()
        root = Path(receipt.path).parent
        report = batch.load(receipt.path)
        report['freeze_validation'].update(runtime_profile_id='legacy-k0-pre-runtime', archive_profile_id='legacy-k0-pre-predictions')
        (root / 'implementation/evaluate_extraction.py').write_text('raise AssertionError("never execute saved code")\n')
        stable = self.repin_report(root, report)
        self.assertTrue(evaluation.validate_evaluation(stable)['validated'])


if __name__ == '__main__':
    unittest.main()
