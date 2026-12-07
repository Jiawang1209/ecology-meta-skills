"""L1 parent authority: immutable Git closure and exact historical projections."""
import hashlib
import json
import shutil
import sys
from unittest.mock import patch
from pathlib import Path
import subprocess
import unittest
import test_k0_compatibility as k0
import trusted_artifact_profiles as profiles
PARENT='f4b04365905b79454e320b96ad3d0dde55d940fb'


def immutable_sources():
    resolved=subprocess.run(['git','rev-parse',PARENT+'^{commit}'],cwd=k0.ROOT,capture_output=True,text=True,check=True).stdout.strip()
    if resolved!=PARENT:raise AssertionError('Exact trusted source commit differs')
    raw=subprocess.run(['git','ls-tree','-rz','--full-tree',PARENT,'--',*k0.SOURCE_ROOTS],cwd=k0.ROOT,capture_output=True,check=True).stdout
    sources={}
    for record in raw.split(b'\0'):
        if not record:continue
        meta,name=record.split(b'\t');mode,kind,oid=meta.decode().split();name=name.decode()
        if (mode,kind)!=('100644','blob') or Path(name).is_absolute() or '..' in Path(name).parts:raise AssertionError('Untrusted producer source')
        value=k0.v1.git_bytes(PARENT,name)
        if hashlib.sha1(b'blob '+str(len(value)).encode()+b'\0'+value).hexdigest()!=oid:raise AssertionError('Git blob differs')
        sources[name]=dict(raw=value,sha256=hashlib.sha256(value).hexdigest(),bytes=len(value),git_blob=oid)
    if len(sources)!=91:raise AssertionError('Exact parent closure requires 91 blobs')
    return sources


from test_usability_compatibility import pre_blind_authority

reviewed = pre_blind_authority()

class L1PdfCompatibilityTests(unittest.TestCase):
    def test_parent_full_113_and_47_unique_match_immutable_git(self):
        sources=immutable_sources();expected=k0.git_inventories(sources);unique=set()
        for kind,size in [('runtime',46),('collection',33),('predictions',34)]:
            group=reviewed.LEGACY_RUNTIMES if kind=='runtime' else reviewed.LEGACY_ARCHIVES
            self.assertIn('legacy-l1-pre-'+kind,group,'L1 whole parent profile missing')
            actual=group['legacy-l1-pre-'+kind];self.assertEqual(actual['source_commit'],PARENT);self.assertEqual(actual['pins'],expected[kind]);self.assertEqual(len(actual['pins']),size)
            unique.update(p['sha256'] for p in actual['pins'])
        self.assertEqual(len(unique),47)

    def test_current_complete_closure_and_16_instruction_pins_are_actual(self):
        scripts=Path(k0.batch.__file__).resolve().parent
        runtime=profiles._current_runtime(scripts)
        expected=[k0.batch._pin(scripts.parent,p.relative_to(scripts.parent).as_posix()) for p in sorted(scripts.parent.rglob('*')) if p.is_file() and p.suffix in ('.py','.md','.json') and '__pycache__' not in p.parts]
        expected=sorted([dict(p,path='runtime/skill/'+p['path']) for p in expected],key=lambda p:p['path'])
        self.assertEqual(runtime,expected);self.assertEqual(len(runtime),57)
        self.assertEqual([p for p in runtime if not p['path'].endswith('.py')],profiles.CURRENT_INSTRUCTION_PINS)
        self.assertEqual(len(profiles.CURRENT_INSTRUCTION_PINS),16)

    def test_old_695_70_5_values_preserved_and_exact_18_new_pairs(self):
        old=k0.profile_snapshot(PARENT)
        self.assertEqual(sum(len(x['pins']) for g in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES') for x in old[g].values()),695)
        for group in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):
            for name,value in old[group].items():self.assertEqual(getattr(profiles,group)[name],value)
        expected={(('legacy-l1-pre-runtime' if r=='current-runtime' else r),a.replace('current-','legacy-l1-pre-'),p,c) for r,a,p,c in old['ALLOWED_PAIRS'] if a.startswith('current-')}
        expected|={('legacy-l1-pre-runtime','current-collection','batch-collection/1','b3-replay-index/1'),('legacy-l1-pre-runtime','current-predictions',profiles.POLICY,profiles.DERIVATION)}
        snapshot=old['ALLOWED_PAIRS']|expected;runtime_ids={p[0] for p in snapshot};archive_ids={p[1] for p in snapshot}
        self.assertEqual(len(expected),18);self.assertEqual({p for p in reviewed.ALLOWED_PAIRS if p[0] in runtime_ids and p[1] in archive_ids},snapshot);self.assertEqual(len(snapshot),88)
        creators=old['V1_CREATOR_PROFILES']+(('legacy-l1-pre-runtime','legacy-l1-pre-predictions'),)
        self.assertEqual(reviewed.V1_CREATOR_PROFILES[:len(creators)],creators)
        self.assertEqual(sum(len(x['pins']) for g in (reviewed.LEGACY_RUNTIMES,reviewed.LEGACY_ARCHIVES) for name,x in g.items() if not name.startswith(('legacy-l1b-pre-','legacy-l1b-b2-pre-','legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))),808)

if __name__=='__main__':unittest.main()


class L1PdfOriginalReplayTests(unittest.TestCase):
    setUp=k0.K0CompatibilityTests.setUp
    repin_report=k0.K0CompatibilityTests.repin_report

    def producer(self):
        root=self.root/'verified-parent';root.mkdir()
        for name,pin in immutable_sources().items():
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(pin['raw'])
        self.assertEqual(len([p for p in root.rglob('*') if p.is_file()]),91)
        return root

    def test_genuine_parent_unsupported_raw_notes_B1_B3_replay_after_true_move(self):
        producer=self.producer();out=self.root/'original-parent'
        script='''import json,sys,shutil
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir()
sys.path[:0]=[str(root/'tests'),str(root/'benchmarks')]
import test_file_readings as f
import batch_collection
c=f.FileReadingsTests();c.setUp()
try:
    c.prepare({'a.txt':b'Synthetic -1.20e-3\\n','z.pdf':b'%PDF-owned-old-unsupported'})
    raw=c.raw();notes=f.readings.write_semantic_notes(raw,[c.note(raw)],c.coverage(raw),c.worker/'output/semantic-notes.json')
    result=c.finish(notes);assert result['job_status']=='needs_input';c.record(c.c,result)
    batch_collection.collect_jobs(c.run,out/'collection')
    shutil.copytree(c.run,out/'run')
    print(json.dumps(dict(raw=str(raw.relative_to(c.run)),notes=str(notes.relative_to(c.run)))))
finally:c.doCleanups()
'''
        result=subprocess.run([sys.executable,'-B','-S','-c',script,str(producer),str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr);paths=json.loads(result.stdout)
        before=k0.batch._pins(out);moved=self.root/'moved-parent';shutil.move(str(out),moved);shutil.rmtree(producer)
        import direct_pdf_reader as pdf
        import file_readings
        import batch_collection
        with patch.object(pdf,'_run',side_effect=AssertionError('legacy unsupported must never probe Poppler')):
            report=file_readings.validate_semantic_notes(moved/'run'/paths['notes']);self.assertFalse(report['all_sources_read'])
            self.assertTrue(k0.batch.validate_run(moved/'run')['validated']);self.assertTrue(batch_collection.validate_collection(moved/'collection')['validated'])
        old=k0.batch.load(moved/'run'/paths['raw'])
        self.assertEqual(old['reader_plan'][1]['format_reader'],'unsupported@1');self.assertEqual(old['documents'][1]['raw_parse']['status'],'unsupported')
        self.assertEqual(before,k0.batch._pins(moved))

    def test_genuine_parent_V1_creator_alias_is_exact_and_current_replay_only(self):
        producer=self.producer();out=self.root/'parent-v1'
        result=subprocess.run([sys.executable,'-B','-S','-c',k0.PRODUCE,str(producer),str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr);receipt=k0.evaluation.EvaluationReceipt(**json.loads(result.stdout));shutil.rmtree(producer)
        root=Path(receipt.path).parent;before=k0.batch._pins(root);moved=self.root/'moved-v1';shutil.move(str(root),moved)
        receipt=k0.evaluation.EvaluationReceipt(str(moved/'evaluation.json'),receipt.sha256,receipt.bytes)
        original=k0.batch.load(receipt.path);self.assertEqual(original['freeze_validation']['runtime_profile_id'],'current-runtime')
        commands=[];real=subprocess.run
        def child(args,*a,**kw):
            if '-c' in args:commands.append(args)
            return real(args,*a,**kw)
        with patch.object(subprocess,'run',side_effect=child),patch('socket.socket',side_effect=AssertionError('offline')):
            self.assertTrue(k0.evaluation.validate_evaluation(receipt)['validated'])
        self.assertTrue(commands)
        for args in commands:self.assertEqual(args[args.index('-c')+2],str(Path(k0.batch.__file__).resolve().parent))
        self.assertEqual(before,k0.batch._pins(moved))
        for kind in ('collection','predictions'):
            with self.assertRaises(ValueError):profiles.admit_pair('current-runtime','legacy-l1-pre-'+kind,profiles.POLICY if kind=='predictions' else 'batch-collection/1',profiles.DERIVATION if kind=='predictions' else profiles.COLLECTION_DERIVATION)
        for variant in ('unknown','mixed','subset','extra'):
            altered=self.root/variant;shutil.copytree(moved,altered);report=k0.batch.load(altered/'evaluation.json')
            if variant=='unknown':(altered/'implementation/evaluate_extraction.py').write_text('raise AssertionError("inert saved code")\n')
            elif variant=='mixed':
                prior=k0.v1.git_bytes(k0.PRE_K0_COMMIT,k0.REGISTRY)
                self.assertNotEqual(prior,(altered/'implementation/trusted_artifact_profiles.py').read_bytes())
                (altered/'implementation/trusted_artifact_profiles.py').write_bytes(prior)
            elif variant=='subset':(altered/'implementation/file_readings.py').unlink()
            else:(altered/'implementation/extra.py').write_text('raise AssertionError("inert extra")\n')
            changed=self.repin_report(altered,report)
            with self.subTest(variant=variant),self.assertRaises(ValueError):k0.evaluation.validate_evaluation(changed)
