"""B4B0 synthetic boundary and immutable-source compatibility regressions."""
import copy
import dataclasses
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import io
import unittest
from unittest.mock import patch
import test_batch_jobs as f
import test_batch_collection as c
import test_extraction_evaluation as e

batch,write,pin=f.batch,f.write,f.pin
collection,evaluation=c.collection,e.evaluation
ROOT=f.ROOT
A0='a0d7eef1bbe65275a84d939028538c2927e133b3'
A8='59aff8348e5d534a01ea388bd7fb2269c74e93a0'

class CompatibilityTests(unittest.TestCase):
    setUp=f.BatchJobsTests.setUp
    init=f.BatchJobsTests.init

    def test_collectors_reject_overlap_before_any_mutation(self):
        self.init();before=batch._pins(self.run)
        for index,collector in enumerate((batch.collect_run,collection.collect_jobs,evaluation.freeze_predictions)):
            for source,out in ((self.run,self.run/'snapshot'),(self.run/'..'/self.run.name,self.run/'snapshot'),(self.run,self.root),(str(self.run).replace('/private/','//private/',1),self.run/'snapshot'),(self.run,str(self.run).replace('/run','/RUN')+'/snapshot')):
                if '/RUN/' in str(out) and not (self.root/'RUN').exists():continue
                with self.subTest(collector=index,source=str(source)):
                    with patch.object(batch,'_new_output',side_effect=AssertionError('stage reached')) as stage, patch.object(batch,'_writer',side_effect=AssertionError('writer reached')) as writer, patch.object(shutil,'copytree',side_effect=AssertionError('copy reached')) as copier, patch.object(batch.tempfile,'TemporaryDirectory',side_effect=AssertionError('temp reached')) as temporary:
                        with self.assertRaises(ValueError):collector(source,out)
                        stage.assert_not_called();writer.assert_not_called();copier.assert_not_called();temporary.assert_not_called()
                    self.assertEqual(before,batch._pins(self.run))

    def test_external_paths_check_raw_links_and_normalize_outside_aliases(self):
        self.init();before=batch._pins(self.run)
        link=self.root/'link';link.symlink_to(self.run,target_is_directory=True)
        broken=self.root/'broken';broken.symlink_to(self.root/'missing')
        bad=((link,self.root/'outside'),(str(link)+'/../run',self.root/'outside'),(self.run,link),(self.run,link/'../outside'),(self.run,broken/'child'),(broken,self.root/'outside'),(self.run,'bad\0path'),(None,self.root/'outside'),(self.run,17),(b'run',self.root/'outside'))
        for collector in (batch.collect_run,collection.collect_jobs,evaluation.freeze_predictions):
            for source,out in bad:
                with self.subTest(collector=collector.__name__,source=str(source),out=str(out)):
                    with patch.object(batch,'_new_output',side_effect=AssertionError('stage reached')):
                        with self.assertRaises(ValueError):collector(source,out)
            name=collector.__name__
            out=collector(str(self.run)+'/../run',str(self.root)+'/unused/../'+name)
            self.assertTrue((self.root/name).is_dir())
            with self.assertRaises(ValueError):collector(self.run,self.root/name)
        self.assertEqual(before,batch._pins(self.run))

    def test_b3_head_and_pin_exact_types(self):
        self.init();root=collection.collect_jobs(self.run,self.root/'collection')
        original=batch.load(root/'collection.json')
        for generation in (False,0.0,-1):
            body=copy.deepcopy(original);body['head']['generation']=generation;write(root/'collection.json',body)
            with self.subTest(generation=generation):
                with self.assertRaises(ValueError):collection.validate_collection(root)
        for field in ('files','tool_pins'):
            for value in (True,1.0):
                body=copy.deepcopy(original);body[field][0]['bytes']=value;write(root/'collection.json',body)
                with self.assertRaises(ValueError):collection.validate_collection(root)

    def legacy(self,producer=A0,kind="docx",include_collection=False):
        checkout=self.root/'trusted-source';checkout.mkdir()
        data=subprocess.run(['git','archive',A8,'skills/ecology-meta-extraction','benchmarks/evaluate_extraction.py','tests'],cwd=ROOT,capture_output=True,check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(checkout)
        if producer==A0:
            data=subprocess.run(['git','archive',A0,'skills/ecology-meta-extraction'],cwd=ROOT,capture_output=True,check=True).stdout
            shutil.rmtree(checkout/'skills/ecology-meta-extraction')
            with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(checkout)
        # The actual public producer/claim/reader/result APIs run in a clean process.
        script='''import sys,json\nfrom pathlib import Path\np=Path(sys.argv[1]);sys.path[:0]=[str(p/'tests'),str(p/'benchmarks')]\nimport test_batch_jobs as f\nimport test_file_readings as r\nimport test_attachment_readers as d\nimport evaluate_extraction as e\nt=r.FileReadingsTests('test_direct_files_no_registry_complete_replay_and_claim_acceptance');t.setUp()\nr.FileReadingsTests.prepare(t,{'source.docx':d.docx(d.para('Synthetic source'))})\nraw=t.raw();t.record(t.c,t.finish(raw))\nreceipt=e.freeze_predictions(t.run,Path(sys.argv[2]));print(json.dumps(receipt.__dict__))\nt.doCleanups()\n'''
        if kind=='pdf':
            start=script.index("t=r.FileReadingsTests(")
            end=script.index("receipt=e.freeze_predictions",start)
            script=script[:start]+"""import os,types
import test_extraction_evaluation as ef
import test_content_inventory as ci
import content_inventory as inventory
import attachment_readers as readers
t=ef.PredictionFreezeTests('test_candidate_versions_multi_map_unbound_unknowns_and_legacy_origin');t.setUp()
fixture=t.root/'pdf-fixture';fixture.mkdir()
tools=d.AttachmentReaderTests.fake_poppler(types.SimpleNamespace(root=fixture))
os.environ['PATH']=str(fixture/'bin')+os.pathsep+os.environ.get('PATH','')
registry=ci.ContentInventoryTests.registered(types.SimpleNamespace(root=fixture),b'%PDF-synthetic','pdf')
artifact=readers.read_contents(inventory.inventory(registry,fixture/'inventory'),fixture/'reading')
t.legacy_return([(artifact,'readings')],[registry])
"""+script[end:]
        if include_collection:
            script=script.replace("receipt=e.freeze_predictions", "import batch_collection as collection\ncollection.collect_jobs(t.run,Path(sys.argv[2]).parent/'legacy-collection')\nreceipt=e.freeze_predictions")
        result=subprocess.run([sys.executable,'-B','-c',script,str(checkout),str(self.root/'legacy')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        receipt=evaluation.PredictionReceipt(**json.loads(result.stdout));shutil.rmtree(checkout)
        return receipt

    def test_legacy_public_freeze_true_move_current_and_unchanged_cli(self):
        receipt=self.legacy();root=Path(receipt.path).parent;before=batch._pins(root)
        moved=self.root/'moved';shutil.move(root,moved);receipt=dataclasses.replace(receipt,path=str(moved/'predictions.json'))
        commands=[];real=subprocess.run
        def child(args,*a,**kw):
            if '-c' in args:commands.append(args)
            return real(args,*a,**kw)
        with patch.object(subprocess,'run',side_effect=child),patch('socket.socket',side_effect=AssertionError('offline')):
            report=evaluation.validate_predictions(receipt)
        self.assertEqual(report['runtime_profile_id'],'legacy-a0-runtime')
        self.assertEqual(report['archive_profile_id'],'legacy-b4a008-predictions')
        self.assertEqual(report['replay_mode'],'current_trusted_frozen_artifact_replay')
        self.assertTrue(commands)
        for args in commands:self.assertEqual(args[args.index('-c')+2],str(Path(batch.__file__).resolve().parent))
        self.assertEqual(batch.canonical(report['fieldview']),batch.canonical(batch.load(moved/'prediction-fields.json')))
        for cli in (ROOT/'benchmarks/evaluate_extraction.py',moved/'toolchain/evaluate_extraction.py'):
            result=real([sys.executable,'-B','-S','-I',str(cli),'validate','--predictions',receipt.path,'--predictions-sha256',receipt.sha256],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(before,batch._pins(moved))

    def repin_all(self, root, changed):
        """Adversarial new receipt: propagate byte identities through declarations."""
        replacements={}
        for path,old in changed.items():replacements[old]=(batch.digest(path),path.stat().st_size)
        for _ in range(12):
            progress=False
            for path in sorted(root.rglob('*.json')):
                if path.is_relative_to(root/'toolchain'):continue
                try:data=batch.load(path)
                except ValueError:continue
                def walk(v):
                    if isinstance(v,dict):
                        if isinstance(v.get('path'),str) and v['path'].startswith('toolchain/'):return
                        for key,value in list(v.items()):
                            if key in ('sha256','event_sha256','parent_event_sha256') and isinstance(value,str) and value in replacements:
                                v[key]=replacements[value][0]
                                if key=='sha256' and 'bytes' in v:v['bytes']=replacements[value][1]
                            else:walk(value)
                    elif isinstance(v,list):
                        for value in v:walk(value)
                old=batch.digest(path);walk(data)
                if batch.canonical(batch.load(path))!=batch.canonical(data):
                    write(path,data);replacements[old]=(batch.digest(path),path.stat().st_size);progress=True
            if not progress:break
        path=root/'predictions.json'
        return evaluation.PredictionReceipt(str(path),batch.digest(path),path.stat().st_size)

    def test_unknown_repinned_saved_code_rejected_before_any_child(self):
        self.init();receipt=evaluation.freeze_predictions(self.run,self.root/'prediction');root=Path(receipt.path).parent
        script=root/'run/runtime/skill/scripts/attachment_readers.py';old=batch.digest(script)
        sentinel=self.root/'executed'
        script.write_text('from pathlib import Path\nPath('+repr(str(sentinel))+').write_text("BAD")\n'+script.read_text())
        receipt=self.repin_all(root,{script:old})
        with patch.object(batch.subprocess,'run',side_effect=AssertionError('child reached')) as child:
            with self.assertRaisesRegex(ValueError,'[Uu]ntrusted.*runtime profile'):evaluation.validate_predictions(receipt)
            child.assert_not_called()
        self.assertFalse(sentinel.exists())
        # A lower B1 caller must also reject before replay can run supplied code.
        with patch.object(batch.subprocess,'run',side_effect=AssertionError('child reached')) as child:
            with self.assertRaisesRegex(ValueError,'[Uu]ntrusted.*runtime profile'):batch.validate_run(root/'run')
            child.assert_not_called()

    def test_known_member_mixture_and_fake_version_do_not_admit_profile(self):
        receipt=self.legacy();root=Path(receipt.path).parent
        path=root/'run/runtime/skill/SKILL.md';old=batch.digest(path)
        # One final008 member mixed into A0 is neither complete approved closure.
        path.write_bytes(subprocess.run(['git','show',A8+':skills/ecology-meta-extraction/SKILL.md'],cwd=ROOT,capture_output=True,check=True).stdout)
        receipt=self.repin_all(root,{path:old})
        with patch.object(batch.subprocess,'run',side_effect=AssertionError('child reached')) as child:
            with self.assertRaisesRegex(ValueError,'[Uu]ntrusted.*runtime profile'):evaluation.validate_predictions(receipt)
            child.assert_not_called()

    def test_final008_producer_and_current_portable_inventory(self):
        receipt=self.legacy(A8);report=evaluation.validate_predictions(receipt)
        self.assertEqual(report['runtime_profile_id'],'legacy-b4a008-runtime')
        self.assertEqual(report['archive_profile_id'],'legacy-b4a008-predictions')
        self.init();current=evaluation.freeze_predictions(self.run,self.root/'current')
        root=Path(current.path).parent;before=batch._pins(root)
        moved=self.root/'moved-current';shutil.move(root,moved);current=dataclasses.replace(current,path=str(moved/'predictions.json'))
        import trusted_artifact_profiles as profiles
        self.assertEqual(profiles._current_runtime(Path(batch.__file__).resolve().parent),profiles._current_runtime(moved/'toolchain'))
        result=subprocess.run([sys.executable,'-B','-S','-I',str(moved/'toolchain/evaluate_extraction.py'),'validate','--predictions',current.path,'--predictions-sha256',current.sha256],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['runtime_profile_id'],'current-runtime')
        self.assertEqual(before,batch._pins(moved))

    def test_missing_unused_pdf_dependency_is_disclosed_for_docx(self):
        receipt=self.legacy()
        with patch.object(shutil,'which',return_value=None):report=evaluation.validate_predictions(receipt)
        self.assertTrue(report['validated'])
        self.assertTrue(all(not p['available'] for p in report['runtime_requirements']['current_external_readers']))

    def test_needed_missing_pdf_reader_rejects_current_replay_explicitly(self):
        receipt=self.legacy(kind='pdf')
        with patch.dict(os.environ,{'PATH':''}):
            with self.assertRaisesRegex(ValueError,'[Dd]ependency.*(pdfinfo|pdftotext)'):
                evaluation.validate_predictions(receipt)

    def test_legacy_b3_outer_has_distinct_profile_and_current_children(self):
        self.legacy(include_collection=True);root=self.root/'legacy-collection';before=batch._pins(root)
        moved=self.root/'moved-collection';shutil.move(root,moved)
        commands=[];real=subprocess.run
        def child(args,*a,**kw):
            if '-c' in args:commands.append(args)
            return real(args,*a,**kw)
        with patch.object(subprocess,'run',side_effect=child),patch('socket.socket',side_effect=AssertionError('offline')):
            report=collection.validate_collection(moved)
        self.assertEqual(report['runtime_profile_id'],'legacy-a0-runtime')
        self.assertEqual(report['archive_profile_id'],'legacy-a0-collection')
        self.assertTrue(commands)
        for args in commands:self.assertEqual(args[args.index('-c')+2],str(Path(batch.__file__).resolve().parent))
        self.assertEqual(before,batch._pins(moved))

    def test_individually_known_current_runtime_and_legacy_archive_pair_is_rejected(self):
        self.init();receipt=evaluation.freeze_predictions(self.run,self.root/'current');root=Path(receipt.path).parent
        shutil.rmtree(root/'toolchain');(root/'toolchain').mkdir()
        import trusted_artifact_profiles as profiles
        profile=profiles.LEGACY_ARCHIVES['legacy-b4a008-predictions']
        for p in profile['pins']:
            name=Path(p['path']).name
            source='benchmarks/evaluate_extraction.py' if name=='evaluate_extraction.py' else 'skills/ecology-meta-extraction/scripts/'+name
            (root/p['path']).write_bytes(subprocess.run(['git','show',A8+':'+source],cwd=ROOT,capture_output=True,check=True).stdout)
        manifest=batch.load(root/'predictions.json');manifest['tool_pins']=profile['pins']
        manifest['files']=[p for p in batch._pins(root) if p['path']!='predictions.json'];write(root/'predictions.json',manifest)
        receipt=evaluation.PredictionReceipt(receipt.path,batch.digest(receipt.path),Path(receipt.path).stat().st_size)
        with patch.object(batch.subprocess,'run',side_effect=AssertionError('child reached')) as child:
            with self.assertRaisesRegex(ValueError,'Unsupported runtime/archive compatibility pair'):evaluation.validate_predictions(receipt)
            child.assert_not_called()

    def test_fake_runtime_version_with_approved_code_rejects_before_child(self):
        self.init();receipt=evaluation.freeze_predictions(self.run,self.root/'current');root=Path(receipt.path).parent
        path=root/'run/runtime.json';runtime=batch.load(path);old=batch.digest(path)
        runtime['schema_version']='batch-runtime/fake-approved-a0';write(path,runtime)
        receipt=self.repin_all(root,{path:old})
        with patch.object(batch.subprocess,'run',side_effect=AssertionError('child reached')) as child:
            with self.assertRaisesRegex(ValueError,'Unbound runtime'):evaluation.validate_predictions(receipt)
            child.assert_not_called()
