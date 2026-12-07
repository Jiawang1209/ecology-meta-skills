"""V1 creator-local names: immutable public Git source and invented fixtures only."""
import ast
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import unittest
from unittest.mock import patch

import test_reference_evaluation as fixtures

batch,evaluation=fixtures.batch,fixtures.evaluation
from test_usability_compatibility import pre_blind_authority

reviewed = pre_blind_authority()

ROOT=fixtures.archive.ROOT
COMMITS={'l1-pre':'f4b04365905b79454e320b96ad3d0dde55d940fb','b4b1':'1c67d33','b4b2':'623cfc4','c423':'4233c08a96db16dba0177518213a00d910d4aa7e','f7':'f7a426b912063b6203fd41a3322cbb2a085c23ce','k0-pre':'80347b920f494b78f829538af5b4a1f2658b9269'}


def git_bytes(commit,path):
    return subprocess.run(['git','show',commit+':'+path],cwd=ROOT,capture_output=True,check=True).stdout


def git_checkout(destination,commit):
    destination.mkdir()
    raw=subprocess.run(['git','archive',commit,'skills/ecology-meta-extraction','benchmarks/evaluate_extraction.py','tests'],cwd=ROOT,capture_output=True,check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:archive.extractall(destination)
    return destination


class V1CreatorCompatibilityTests(unittest.TestCase):
    setUp=fixtures.ReferenceEvaluationTests.setUp

    def original(self,cohort):
        checkout=git_checkout(self.root/('git-'+cohort),COMMITS[cohort]);out=self.root/('original-'+cohort)
        script='''import json,shutil,sys
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir()
sys.path[:0]=[str(root/'tests'),str(root/'benchmarks')]
import test_reference_evaluation as f
case=f.ReferenceEvaluationTests();case.setUp()
try:
    case.source_fixture()
    report=case.evaluate()
    shutil.copytree(Path(report.path).parent,out/'report')
    print(json.dumps(dict(report=str(out/'report/evaluation.json'))))
finally:case.doCleanups()
'''
        result=subprocess.run([sys.executable,'-B','-S','-c',script,str(checkout),str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr);shutil.rmtree(checkout)
        path=Path(json.loads(result.stdout)['report']);receipt=evaluation.EvaluationReceipt(str(path),batch.digest(path),path.stat().st_size)
        report=batch.load(path)
        self.assertEqual(report['schema_version'],'extraction-evaluation/1')
        self.assertIsNone(report['reference_pin'])
        self.assertEqual(report['freeze_validation']['runtime_profile_id'],'current-runtime')
        self.assertEqual(report['freeze_validation']['archive_profile_id'],'current-predictions')
        return receipt

    def replay_original(self,cohort):
        receipt=self.original(cohort);root=Path(receipt.path).parent;before=batch._pins(root)
        prediction=root/'prediction/predictions.json'
        pred=evaluation.PredictionReceipt(str(prediction),batch.digest(prediction),prediction.stat().st_size)
        validated=evaluation.validate_predictions(pred)
        self.assertEqual(validated['runtime_profile_id'],'legacy-'+cohort+'-runtime')
        self.assertEqual(validated['archive_profile_id'],'legacy-'+cohort+'-predictions')
        commands=[];real=subprocess.run
        def child(args,*a,**kw):
            if '-c' in args:commands.append(args)
            return real(args,*a,**kw)
        with patch.object(subprocess,'run',side_effect=child),patch('socket.socket',side_effect=AssertionError('network during current replay')):
            self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])
        self.assertTrue(commands,'Historical typed fixture must use current trusted children')
        for args in commands:self.assertEqual(args[args.index('-c')+2],str(Path(batch.__file__).resolve().parent))
        self.assertEqual(before,batch._pins(root))
        self.assertTrue(all(m['value'] is None for s in batch.load(receipt.path)['strata'] for m in s['metrics'].values()))
        return receipt

    def test_C423_genuine_non_graph_V1_current_local_report_replays_unchanged(self):
        self.replay_original('c423')

    def test_F7_genuine_non_graph_V1_current_local_report_replays_unchanged(self):
        self.replay_original('f7')

    def test_B4B1_and_B4B2_original_V1_creators_remain_readable(self):
        for cohort in ('b4b1','b4b2'):
            with self.subTest(cohort=cohort):self.replay_original(cohort)

    def test_F7_inventories_preserve_all_prior_entries_and_match_immutable_git(self):
        import trusted_artifact_profiles as profiles
        old_creators=tuple(('legacy-'+c+'-runtime','legacy-'+c+'-predictions') for c in ('b4b1','b4b2','c423','f7','k0-pre','l1-pre'))
        self.assertEqual(profiles.V1_CREATOR_PROFILES[:len(old_creators)],old_creators)
        old={}
        for node in ast.parse(git_bytes(COMMITS['f7'],'skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py')).body:
            if not isinstance(node,ast.Assign):continue
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):old[target.id]=ast.literal_eval(node.value)
                elif isinstance(target,ast.Subscript) and isinstance(target.value,ast.Name) and target.value.id in old:old[target.value.id][ast.literal_eval(target.slice)]=ast.literal_eval(node.value)
        self.assertEqual(sum(len(p['pins']) for group in old.values() for p in group.values()),469)
        for group,entries in old.items():
            for name,entry in entries.items():self.assertEqual(entry,getattr(profiles,group)[name])
        unique=set()
        for kind,count in (('runtime',46),('collection',33),('predictions',34)):
            entry=(reviewed.LEGACY_RUNTIMES if kind=='runtime' else reviewed.LEGACY_ARCHIVES)['legacy-f7-'+kind]
            self.assertEqual(len(entry['pins']),count)
            self.assertEqual(entry['pins'],sorted(entry['pins'],key=lambda p:p['path']))
            for pin in entry['pins']:
                path=('skills/ecology-meta-extraction/'+pin['path'].removeprefix('runtime/skill/')) if kind=='runtime' else ('benchmarks/evaluate_extraction.py' if pin['path']=='toolchain/evaluate_extraction.py' else 'skills/ecology-meta-extraction/scripts/'+Path(pin['path']).name)
                raw=git_bytes(COMMITS['f7'],path);self.assertEqual((pin['sha256'],pin['bytes']),(hashlib.sha256(raw).hexdigest(),len(raw)));unique.add(pin['sha256'])
        self.assertEqual(len(unique),47)
        self.assertEqual(sum(len(p['pins']) for group in (reviewed.LEGACY_RUNTIMES,reviewed.LEGACY_ARCHIVES) for name,p in group.items() if not name.startswith(('legacy-l1b-pre-','legacy-l1b-b2-pre-','legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))),808)
        from test_k0_compatibility import profile_snapshot
        baseline=profile_snapshot(COMMITS['k0-pre'])
        self.assertEqual(sum(len(p['pins']) for group in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES') for p in baseline[group].values()),582)
        for group in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):
            for name,entry in baseline[group].items():self.assertEqual(entry,getattr(profiles,group)[name])

    def test_F7_pairs_derive_only_from_F7_supported_current_outer_mappings(self):
        import trusted_artifact_profiles as profiles
        from test_k0_compatibility import profile_snapshot
        old=profile_snapshot(COMMITS['f7'])
        expected={(('legacy-f7-runtime' if r=='current-runtime' else r),a.replace('current-','legacy-f7-'),p,c) for r,a,p,c in old['ALLOWED_PAIRS'] if a.startswith('current-')}
        for kind in ('collection','predictions'):
            expected.add(('legacy-f7-runtime','current-'+kind,profiles.POLICY if kind=='predictions' else 'batch-collection/1',profiles.DERIVATION if kind=='predictions' else profiles.COLLECTION_DERIVATION))
        actual={p for p in profiles.ALLOWED_PAIRS if p[1] in {'legacy-f7-collection','legacy-f7-predictions'} or (p[0]=='legacy-f7-runtime' and p[1] in {'current-collection','current-predictions'})}
        self.assertEqual(len(expected),14);self.assertEqual(actual,expected)
        for kind in ('collection','predictions'):
            policy=profiles.POLICY if kind=='predictions' else 'batch-collection/1';contract=profiles.DERIVATION if kind=='predictions' else profiles.COLLECTION_DERIVATION
            for runtime,archive in (('current-runtime','legacy-f7-'+kind),('legacy-f7-runtime','legacy-c423-'+kind)):
                with self.assertRaises(ValueError):profiles.admit_pair(runtime,archive,policy,contract)

    def repin_report(self,root,report,refresh_implementation=True):
        if refresh_implementation:report['evaluator_runtime']['implementation_pins']=[batch._pin(root,'implementation/'+p.name) for p in sorted((root/'implementation').glob('*.py'))]
        report['files']=[p for p in batch._pins(root) if p['path']!='evaluation.json']
        fixtures.write(root/'evaluation.json',report)
        path=root/'evaluation.json';return evaluation.EvaluationReceipt(str(path),batch.digest(path),path.stat().st_size)

    def replace_creator(self,root,cohort):
        shutil.rmtree(root/'implementation');(root/'implementation').mkdir()
        import trusted_artifact_profiles as profiles
        for pin in profiles.LEGACY_ARCHIVES['legacy-'+cohort+'-predictions']['pins']:
            name=Path(pin['path']).name
            path='benchmarks/'+name if name=='evaluate_extraction.py' else 'skills/ecology-meta-extraction/scripts/'+name
            (root/'implementation'/name).write_bytes(git_bytes(COMMITS[cohort],path))

    def test_aliases_require_the_whole_known_creator_and_its_own_input_cohort(self):
        receipt=self.original('c423');source=Path(receipt.path).parent;before=batch._pins(source)
        for variant in ('wrong-b4b1','wrong-b4b2','wrong-f7','unknown','mixed','archive-only-a0','extra'):
            root=self.root/variant;shutil.copytree(source,root);report=batch.load(root/'evaluation.json')
            if variant.startswith('wrong-'):self.replace_creator(root,variant.removeprefix('wrong-'))
            elif variant=='unknown':(root/'implementation/evaluate_extraction.py').write_text('raise AssertionError("saved code must never execute")\n')
            elif variant=='mixed':(root/'implementation/evaluate_extraction.py').write_bytes(git_bytes(COMMITS['b4b2'],'benchmarks/evaluate_extraction.py'))
            elif variant=='archive-only-a0':
                # A0 is an admitted archive profile, but never a V1 report creator.
                import trusted_artifact_profiles as profiles
                shutil.rmtree(root/'implementation');(root/'implementation').mkdir()
                for p in profiles.LEGACY_ARCHIVES['legacy-b4a008-predictions']['pins']:
                    name=Path(p['path']).name;path='benchmarks/'+name if name=='evaluate_extraction.py' else 'skills/ecology-meta-extraction/scripts/'+name
                    (root/'implementation'/name).write_bytes(git_bytes('59aff8348e5d534a01ea388bd7fb2269c74e93a0',path))
            else:(root/'implementation/extra.py').write_text('raise AssertionError("inert extra")\n')
            forged=self.repin_report(root,report)
            with self.subTest(variant=variant),self.assertRaisesRegex(ValueError,'Freeze replay evidence mismatch'):evaluation.validate_evaluation(forged)
        self.assertEqual(before,batch._pins(source))

    def test_unknown_inert_creator_without_alias_keeps_existing_replay_semantics(self):
        receipt=self.original('c423');root=Path(receipt.path).parent;report=batch.load(receipt.path)
        report['freeze_validation'].update(runtime_profile_id='legacy-c423-runtime',archive_profile_id='legacy-c423-predictions')
        (root/'implementation/evaluate_extraction.py').write_text('raise AssertionError("never execute saved implementation")\n')
        strict=self.repin_report(root,report)
        self.assertTrue(evaluation.validate_evaluation(strict)['validated'])

    def test_B4B1_local_alias_no_longer_accepts_unknown_or_wrong_creator(self):
        receipt=self.original('b4b1');source=Path(receipt.path).parent
        for variant in ('unknown','wrong-c423'):
            root=self.root/variant;shutil.copytree(source,root);report=batch.load(root/'evaluation.json')
            if variant=='unknown':(root/'implementation/evaluate_extraction.py').write_text('raise AssertionError("saved code remains inert")\n')
            else:self.replace_creator(root,'c423')
            forged=self.repin_report(root,report)
            with self.subTest(variant=variant),self.assertRaisesRegex(ValueError,'Freeze replay evidence mismatch'):evaluation.validate_evaluation(forged)

    def test_alias_requires_physical_implementation_membership_equal_to_known_pins(self):
        receipt=self.original('c423');source=Path(receipt.path).parent
        for variant in ('unlisted.py','unlisted.txt','nested/extra.py','subset'):
            root=self.root/('physical-'+variant.replace('/','-'));shutil.copytree(source,root);report=batch.load(root/'evaluation.json')
            if variant=='subset':
                report['evaluator_runtime']['implementation_pins']=[p for p in report['evaluator_runtime']['implementation_pins'] if p['path']!='implementation/annotation_kits.py']
            else:
                extra=root/'implementation'/variant;extra.parent.mkdir(exist_ok=True);extra.write_text('raise AssertionError("unlisted saved member stays inert")\n')
            forged=self.repin_report(root,report,refresh_implementation=False)
            with self.subTest(variant=variant),self.assertRaisesRegex(ValueError,'Freeze replay evidence mismatch'):evaluation.validate_evaluation(forged)

    def test_F7_creator_over_C423_runtime_aliases_only_its_own_outer(self):
        original=self.original('c423');oldroot=Path(original.path).parent;before=batch._pins(oldroot)
        checkout=git_checkout(self.root/'git-f7-mixed',COMMITS['f7']);out=self.root/'f7-over-c423'
        script='''import json,sys
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root/'benchmarks'))
import evaluate_extraction as e
p=e.freeze_predictions(Path(sys.argv[2]),Path(sys.argv[3])/'prediction')
r=e.evaluate_predictions(p,None,Path(p.path).parent/'protocols.json',Path(sys.argv[3])/'report')
print(json.dumps(r.__dict__))
'''
        result=subprocess.run([sys.executable,'-B','-S','-c',script,str(checkout),str(oldroot/'prediction/run'),str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr);shutil.rmtree(checkout)
        receipt=evaluation.EvaluationReceipt(**json.loads(result.stdout));report=batch.load(receipt.path)
        self.assertEqual(report['freeze_validation']['runtime_profile_id'],'legacy-c423-runtime')
        self.assertEqual(report['freeze_validation']['archive_profile_id'],'current-predictions')
        saved=batch._pins(Path(receipt.path).parent)
        self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])
        self.assertEqual(saved,batch._pins(Path(receipt.path).parent));self.assertEqual(before,batch._pins(oldroot))
        report['freeze_validation']['runtime_profile_id']='current-runtime'
        forged=self.repin_report(Path(receipt.path).parent,report)
        with self.assertRaisesRegex(ValueError,'Freeze replay evidence mismatch'):evaluation.validate_evaluation(forged)


if __name__=='__main__':unittest.main()
