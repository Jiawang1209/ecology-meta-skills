"""Immutable C423 producer compatibility using only invented source fixtures."""
import ast
import dataclasses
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

import test_annotation_kits as kits

batch,evaluation=kits.batch,kits.evaluation
ROOT=kits.archive.ROOT
BASE='4233c08a96db16dba0177518213a00d910d4aa7e'


def git_bytes(path):
    return subprocess.run(['git','show',BASE+':'+path],cwd=ROOT,capture_output=True,check=True).stdout


def old_profiles():
    result={}
    for node in ast.parse(git_bytes('skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py')).body:
        if not isinstance(node,ast.Assign):continue
        for target in node.targets:
            if isinstance(target,ast.Name) and target.id in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):result[target.id]=ast.literal_eval(node.value)
            elif isinstance(target,ast.Subscript) and isinstance(target.value,ast.Name) and target.value.id in result:result[target.value.id][ast.literal_eval(target.slice)]=ast.literal_eval(node.value)
    return result


class C423CompatibilityTests(unittest.TestCase):
    setUp=kits.AnnotationKitTests.setUp

    def test_C423_whole_inventories_match_immutable_git_and_prior_entries_unchanged(self):
        import trusted_artifact_profiles as profiles
        old=old_profiles();count=0
        for group,entries in old.items():
            for name,entry in entries.items():
                self.assertEqual(entry,getattr(profiles,group)[name]);count+=len(entry['pins'])
        self.assertEqual(count,356)
        paths=subprocess.run(['git','ls-tree','-r','--name-only',BASE,'skills/ecology-meta-extraction','benchmarks/evaluate_extraction.py'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.splitlines()
        expected={}
        for path in paths:
            if Path(path).suffix in ('.py','.md','.json'):
                raw=git_bytes(path);expected[path]=(hashlib.sha256(raw).hexdigest(),len(raw))
        runtime=profiles.LEGACY_RUNTIMES.get('legacy-c423-runtime')
        self.assertIsNotNone(runtime,'C423 complete runtime closure missing')
        wanted={'runtime/skill/'+p.removeprefix('skills/ecology-meta-extraction/'):v for p,v in expected.items() if p.startswith('skills/')}
        self.assertEqual(len(wanted),46)
        self.assertEqual({p['path']:(p['sha256'],p['bytes']) for p in runtime['pins']},wanted)
        for kind,size in (('collection',33),('predictions',34)):
            actual=profiles.LEGACY_ARCHIVES['legacy-c423-'+kind]['pins']
            wanted={'toolchain/'+Path(p).name:v for p,v in expected.items() if p.startswith('skills/') and p.endswith('.py') or kind=='predictions' and p.startswith('benchmarks/')}
            self.assertEqual(len(wanted),size)
            self.assertEqual(actual,sorted(actual,key=lambda p:p['path']))
            self.assertEqual({p['path']:(p['sha256'],p['bytes']) for p in actual},wanted)

    def test_C423_pairs_are_deliberate_supported_producer_mappings(self):
        import trusted_artifact_profiles as profiles
        # C423's current archives supported these four historical runtime closures
        # plus its own current closure. The new producer can also archive C423 runs.
        expected=set()
        for kind in ('collection','predictions'):
            policy=profiles.POLICY if kind=='predictions' else 'batch-collection/1'
            contract=profiles.DERIVATION if kind=='predictions' else profiles.COLLECTION_DERIVATION
            for runtime in ('legacy-a0-runtime','legacy-b4a008-runtime','legacy-b4b1-runtime','legacy-b4b2-runtime','legacy-c423-runtime'):
                pair=(runtime,'legacy-c423-'+kind,policy,contract);expected.add(pair)
                profiles.admit_pair(*pair)
            pair=('legacy-c423-runtime','current-'+kind,policy,contract);expected.add(pair)
            profiles.admit_pair(*pair)
            for runtime,archive in (('current-runtime','legacy-c423-'+kind),('legacy-c423-runtime','legacy-b4b2-'+kind)):
                with self.assertRaises(ValueError):profiles.admit_pair(runtime,archive,policy,contract)
        historical_archives={'legacy-c423-collection','legacy-c423-predictions','legacy-f7-collection','legacy-f7-predictions','current-collection','current-predictions'}
        actual={p for p in profiles.ALLOWED_PAIRS if p[1] in historical_archives and (p[0]=='legacy-c423-runtime' or p[1].startswith('legacy-c423-'))}
        # The independently registered F7 outer producer can archive C423 runs.
        for kind in ('collection','predictions'):
            expected.add(('legacy-c423-runtime','legacy-f7-'+kind,profiles.POLICY if kind=='predictions' else 'batch-collection/1',profiles.DERIVATION if kind=='predictions' else profiles.COLLECTION_DERIVATION))
        self.assertEqual(len(expected),14)
        self.assertEqual(actual,expected)

    def test_C423_original_runtime_collection_freeze_report_and_new_kit_replay(self):
        import batch_collection as collection
        checkout=self.root/'trusted-git423';checkout.mkdir()
        raw=subprocess.run(['git','archive',BASE,'skills/ecology-meta-extraction','benchmarks/evaluate_extraction.py','tests'],cwd=ROOT,capture_output=True,check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(raw)) as archive:archive.extractall(checkout)
        script="""import dataclasses,json,shutil,sys
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir()
sys.path[:0]=[str(root/'tests'),str(root/'benchmarks')]
import test_graph_evaluation as g
import batch_collection as collection
case=g.GraphEvaluationTests();case.setUp()
try:
    case.manifest['scientific_gates']=dict(status='pending_H',formal_protocol='not_supplied',human_reference='absent',family_identity='unknown')
    case.fixture(queued=True)
    collected=collection.collect_jobs(case.run,case.root/'collection')
    report=case.evaluate()
    for name,path in (('run',case.run),('collection',collected),('prediction',Path(case.receipt.path).parent),('report',Path(report.path).parent)):
        shutil.copytree(path,out/name)
    import test_file_readings as r
    import test_attachment_readers as d
    typed=r.FileReadingsTests();typed.setUp()
    try:
        r.FileReadingsTests.prepare(typed,{'source.docx':d.docx(d.para('Invented historical source'))})
        raw=typed.raw();typed.record(typed.c,typed.finish(raw))
        receipt=g.evaluation.freeze_predictions(typed.run,out/'typed')
    finally:typed.doCleanups()
    print(json.dumps(dict(prediction=dataclasses.replace(case.receipt,path=str(out/'prediction/predictions.json')).__dict__,report=dataclasses.replace(report,path=str(out/'report/evaluation.json')).__dict__,typed=receipt.__dict__)))
finally:case.doCleanups()
"""
        result=subprocess.run([sys.executable,'-B','-S','-c',script,str(checkout),str(self.root/'original-c423')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        receipts=json.loads(result.stdout);shutil.rmtree(checkout)
        original=self.root/'original-c423';before=batch._pins(original)
        prediction=evaluation.PredictionReceipt(**receipts['prediction']);report=evaluation.EvaluationReceipt(**receipts['report'])
        commands=[];real=subprocess.run
        def child(args,*a,**kw):
            if '-c' in args:commands.append(args)
            return real(args,*a,**kw)
        with patch.object(subprocess,'run',side_effect=child),patch('socket.socket',side_effect=AssertionError('network during current replay')):
            self.assertTrue(batch.validate_run(original/'run')['validated'])
            c=collection.validate_collection(original/'collection');self.assertEqual(c['archive_profile_id'],'legacy-c423-collection')
            validated=evaluation.validate_predictions(prediction)
            self.assertEqual(validated['runtime_profile_id'],'legacy-c423-runtime');self.assertEqual(validated['archive_profile_id'],'legacy-c423-predictions')
            self.assertTrue(evaluation.validate_evaluation(report)['validated'])
            self.assertTrue(evaluation.validate_predictions(evaluation.PredictionReceipt(**receipts['typed']))['validated'])
            controller=evaluation.build_annotation_kits(prediction,self.root/'new-kits')
            for method in ('source-first','assisted'):
                root=Path(controller.path).parent/method;path=root/'kit.json'
                receipt=evaluation.AnnotationKitReceipt(str(path),batch.digest(path),path.stat().st_size)
                self.assertTrue(evaluation.validate_annotation_kit(receipt)['validated'])
                self.assertEqual(batch.load(root/'annotation-protocols.json')['scientific_gates'],dict(status='pending_H',formal_protocol='not_supplied',human_reference='absent',family_identity='unknown'))
            # A current producer may preserve the complete old runtime unchanged.
            new=evaluation.freeze_predictions(original/'run',self.root/'new-prediction')
            self.assertTrue(evaluation.validate_predictions(new)['validated'])
            self.assertTrue(collection.validate_collection(collection.collect_jobs(original/'run',self.root/'new-collection'))['validated'])
        self.assertTrue(commands,'typed historical DOCX must use current trusted child replay')
        for args in commands:self.assertEqual(args[args.index('-c')+2],str(Path(batch.__file__).resolve().parent))
        self.assertEqual(before,batch._pins(original))
        # A known new member cannot be mixed into the old C423 whole closure.
        mixed=self.root/'mixed';shutil.copytree(original/'prediction',mixed)
        name='toolchain/annotation_kits.py';shutil.copyfile(Path(batch.__file__).parent/'annotation_kits.py',mixed/name)
        manifest=batch.load(mixed/'predictions.json')
        manifest['tool_pins']=[batch._pin(mixed,p['path']) for p in manifest['tool_pins']]
        manifest['files']=[p for p in batch._pins(mixed) if p['path']!='predictions.json'];kits.write(mixed/'predictions.json',manifest)
        path=mixed/'predictions.json';receipt=evaluation.PredictionReceipt(str(path),batch.digest(path),path.stat().st_size)
        with patch.object(subprocess,'run',side_effect=AssertionError('mixed profile reached child')) as child:
            with self.assertRaisesRegex(ValueError,'Untrusted archive'):evaluation.validate_predictions(receipt)
            child.assert_not_called()



if __name__=='__main__':unittest.main()
