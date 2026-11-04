"""Invented B4C material only: no human records or scientific gold."""
import copy
import dataclasses
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_reference_evaluation as reference

archive=reference.archive
batch,write,pin,evaluation=archive.batch,archive.write,archive.pin,archive.evaluation


class AnnotationKitTests(unittest.TestCase):
    setUp=archive.PredictionFreezeTests.setUp
    init=archive.PredictionFreezeTests.init
    freeze=archive.PredictionFreezeTests.freeze

    def fixture(self, protocol_change=None, role='article'):
        self.manifest['jobs'][0]['source_pins'][0]['source_role']=role
        protocol=batch.load(self.inputs/'protocol.json')
        protocol['source_inputs']=[dict(self.manifest['jobs'][0]['source_pins'][0])]
        if protocol_change:protocol_change(protocol)
        write(self.inputs/'protocol.json',protocol)
        self.manifest['jobs'][0]['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        self.manifest['jobs'][0]['source_pins'][0]['source_role']=role
        write(self.inputs/'numeric.json',reference.DEFAULT_RULES)
        self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json')
        self.init();self.receipt=self.freeze()
        return self.receipt

    def build(self,name='kits'):
        self.assertTrue(callable(getattr(evaluation,'build_annotation_kits',None)),'public build_annotation_kits missing')
        return evaluation.build_annotation_kits(self.receipt,self.root/name)

    def own(self,root):
        path=root/'kit.json'
        return evaluation.AnnotationKitReceipt(str(path),batch.digest(path),path.stat().st_size)

    def repin(self,root):
        data=batch.load(root/'kit.json');data['files']=batch._pins(root)
        data['files']=[p for p in data['files'] if p['path']!='kit.json']
        data['protocol_index_pin']=pin(root,'annotation-protocols.json');data['template_pin']=pin(root,'annotation-template.json');write(root/'kit.json',data)
        return self.own(root)

    def test_separate_blank_closed_payloads_and_external_controller(self):
        self.fixture();before=batch._pins(Path(self.receipt.path).parent);controller=self.build()
        c=batch.load(controller.path);root=Path(controller.path).parent
        for method in ('source-first','assisted'):
            kit=root/method;data=batch.load(kit/'kit.json')
            self.assertEqual(data['method'],method)
            blank=batch.load(kit/'annotation-template.json')
            self.assertEqual(blank['schema_version'],'annotation-template/1');self.assertFalse(blank['is_reference']);self.assertEqual(blank['records'],[])
            self.assertTrue(evaluation.validate_annotation_kit(self.own(kit))['validated'])
        blind=root/'source-first';names=batch._files(blind)
        self.assertFalse(any('toolchain' in n or 'prediction' in n or 'run/' in n for n in names))
        text=(blind/'kit.json').read_text();self.assertNotIn(self.receipt.sha256,text)
        self.assertNotIn('job_pin',(blind/'annotation-protocols.json').read_text())
        self.assertEqual((root/'assisted/prediction/predictions.json').read_bytes(),Path(self.receipt.path).read_bytes())
        self.assertEqual(c['prediction']['sha256'],self.receipt.sha256)
        self.assertEqual(before,batch._pins(Path(self.receipt.path).parent))
        protocol=next(blind.glob('jobs/*/revisions/*/protocol.json'))
        self.assertEqual(protocol.read_bytes(),(self.inputs/'protocol.json').read_bytes())
        self.assertEqual((protocol.parent/'inputs/source.txt').read_bytes(),(self.inputs/'inputs/source.txt').read_bytes())

    def test_nested_protocol_leaks_rejected_without_mutation_or_publish(self):
        for key in ('predictions','old_drafts','old-drafts','derived_answer','derived-answer','ai_notes','graph_output','answers'):
            with self.subTest(key=key):
                self.setUp();self.fixture(lambda p:p['target'].update(nested={key:[{'mean':'10'}]}))
                before=batch._pins(Path(self.receipt.path).parent)
                with self.assertRaisesRegex(ValueError,'[Ll]eak|[Aa]nswer|[Pp]rediction'):self.build()
                self.assertFalse((self.root/'kits').exists());self.assertEqual(before,batch._pins(Path(self.receipt.path).parent))

    def test_derived_and_unknown_source_roles_fail_explicitly(self):
        for role in ('ai_output','derived','unknown','policy_approval'):
            with self.subTest(role=role):
                self.setUp();self.fixture(role=role)
                with self.assertRaisesRegex(ValueError,'[Ss]ource role'):self.build()
                self.assertFalse((self.root/'kits').exists())

    def test_tamper_repinned_extra_and_unknown_versions_fail(self):
        self.fixture();self.build();blind=self.root/'kits/source-first';original=batch._pins(blind)
        source=next(blind.glob('jobs/*/revisions/*/inputs/*'));raw=source.read_bytes();source.write_bytes(raw+b'changed')
        with self.assertRaises(ValueError):evaluation.validate_annotation_kit(self.own(blind))
        source.write_bytes(raw)
        (blind/'ai-answer.json').write_text('{"prediction":10}')
        with self.assertRaisesRegex(ValueError,'[Cc]los|[Rr]ecipe|[Ww]hitelist'):evaluation.validate_annotation_kit(self.repin(blind))
        (blind/'ai-answer.json').unlink();self.repin(blind)
        data=batch.load(blind/'annotation-protocols.json');data['schema_version']='annotation-protocols/99';write(blind/'annotation-protocols.json',data)
        with self.assertRaises(ValueError):evaluation.validate_annotation_kit(self.repin(blind))

    def test_move_each_independently_without_old_paths_or_network(self):
        self.fixture();self.build();before=batch._pins(Path(self.receipt.path).parent)
        moved=[]
        for method in ('source-first','assisted'):
            target=self.root/('moved-'+method);own=self.own(self.root/'kits'/method);shutil.move(self.root/'kits'/method,target)
            moved.append(dataclasses.replace(own,path=str(target/'kit.json')))
        shutil.rmtree(self.root/'kits');shutil.rmtree(self.run);shutil.rmtree(self.inputs);shutil.rmtree(Path(self.receipt.path).parent)
        import socket
        with patch.object(socket,'socket',side_effect=AssertionError('unexpected network')):
            for own in moved:self.assertTrue(evaluation.validate_annotation_kit(own)['validated'])
        command=[sys.executable,'-S',str(archive.ROOT/'benchmarks/evaluate_extraction.py'),'validate-kit','--kit',moved[0].path,'--kit-sha256',moved[0].sha256]
        result=subprocess.run(command,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)['validated'])

    def test_full_freeze_before_publish_paths_nooverwrite_and_metadata_gates(self):
        self.fixture();self.build();existing=batch._pins(self.root/'kits')
        with self.assertRaises(ValueError):self.build()
        self.assertEqual(existing,batch._pins(self.root/'kits'))
        for out in (Path(self.receipt.path).parent/'bad',Path(self.receipt.path).parent,self.root):
            with self.assertRaises(ValueError):evaluation.build_annotation_kits(self.receipt,out)
        link=self.root/'linked';link.symlink_to(Path(self.receipt.path).parent,target_is_directory=True)
        with self.assertRaises(ValueError):evaluation.build_annotation_kits(self.receipt,link/'bad')
        Path(self.receipt.path).write_bytes(Path(self.receipt.path).read_bytes()+b' ')
        with self.assertRaises(ValueError):self.build('bad-freeze')
        self.assertFalse((self.root/'bad-freeze').exists())
        index=batch.load(self.root/'kits/source-first/annotation-protocols.json')
        self.assertEqual(index['revisions'][0]['family_grouping'],None)
        self.assertEqual(index['revisions'][0]['publication_completeness'],'unknown')
        self.assertFalse(index['analysis_ready'])

    def test_exact_B2_whole_inventory_compatibility_and_immutable_prior_profiles(self):
        import ast
        import hashlib
        import trusted_artifact_profiles as profiles
        base='623cfc4e74b8338188bd040167f4bbb8328c7f01'
        raw=subprocess.run(['git','show',base+':skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py'],cwd=archive.ROOT,capture_output=True,check=True).stdout
        prior={}
        for node in ast.parse(raw).body:
            if isinstance(node,ast.Assign):
                for target in node.targets:
                    if isinstance(target,ast.Name) and target.id in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):prior[target.id]=ast.literal_eval(node.value)
                    elif isinstance(target,ast.Subscript) and isinstance(target.value,ast.Name) and target.value.id in prior:prior[target.value.id][ast.literal_eval(target.slice)]=ast.literal_eval(node.value)
        for name,old in prior['LEGACY_RUNTIMES'].items():self.assertEqual(old,profiles.LEGACY_RUNTIMES[name])
        for name,old in prior['LEGACY_ARCHIVES'].items():self.assertEqual(old,profiles.LEGACY_ARCHIVES[name])
        paths=subprocess.run(['git','ls-tree','-r','--name-only',base,'skills/ecology-meta-extraction','benchmarks/evaluate_extraction.py'],cwd=archive.ROOT,capture_output=True,text=True,check=True).stdout.splitlines()
        expected={}
        for path in paths:
            if Path(path).suffix not in ('.py','.md','.json'):continue
            raw=subprocess.run(['git','show',base+':'+path],cwd=archive.ROOT,capture_output=True,check=True).stdout
            expected[path]=(hashlib.sha256(raw).hexdigest(),len(raw))
        runtime=profiles.LEGACY_RUNTIMES.get('legacy-b4b2-runtime')
        self.assertIsNotNone(runtime,'B2 whole runtime inventory missing')
        self.assertEqual({p['path']:(p['sha256'],p['bytes']) for p in runtime['pins']},{'runtime/skill/'+p.removeprefix('skills/ecology-meta-extraction/'):v for p,v in expected.items() if p.startswith('skills/')})
        for kind in ('collection','predictions'):
            actual=profiles.LEGACY_ARCHIVES['legacy-b4b2-'+kind]['pins']
            wanted={'toolchain/'+Path(p).name:v for p,v in expected.items() if p.startswith('skills/') and p.endswith('.py') or kind=='predictions' and p.startswith('benchmarks/')}
            self.assertEqual({p['path']:(p['sha256'],p['bytes']) for p in actual},wanted)
            profiles.admit_pair('legacy-b4b2-runtime','legacy-b4b2-'+kind,profiles.POLICY if kind=='predictions' else 'batch-collection/1',profiles.DERIVATION if kind=='predictions' else profiles.COLLECTION_DERIVATION)

    def test_answer_free_protocol_metadata_allowed_and_synthetic_policy_never_actual(self):
        import test_graph_evaluation as graphs
        case=graphs.GraphEvaluationTests();case.setUp();self.addCleanup(case.doCleanups)
        case.fixture(queued=True)
        receipt=evaluation.build_annotation_kits(case.receipt,case.root/'kits')
        self.assertTrue(Path(receipt.path).is_file())
        case2=graphs.GraphEvaluationTests();case2.setUp();self.addCleanup(case2.doCleanups)
        case2.fixture(queued=True,policy_setup=graphs.GraphEvaluationTests.synthetic_policy_setup)
        with self.assertRaisesRegex(ValueError,'explicit actual run|actual human'):
            evaluation.build_annotation_kits(case2.receipt,case2.root/'kits')
        self.assertFalse((case2.root/'kits').exists())

    def test_B2_graph_report_replays_after_current_code_changes(self):
        import io
        import tarfile
        base='623cfc4e74b8338188bd040167f4bbb8328c7f01'
        checkout=self.root/'base-source';checkout.mkdir()
        raw=subprocess.run(['git','archive',base,'skills/ecology-meta-extraction','benchmarks/evaluate_extraction.py','tests'],cwd=archive.ROOT,capture_output=True,check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(raw)) as tar:tar.extractall(checkout)
        script="""import dataclasses,json,shutil,sys
from pathlib import Path
root=Path(sys.argv[1]);sys.path[:0]=[str(root/'tests'),str(root/'benchmarks')]
import test_graph_evaluation as g
case=g.GraphEvaluationTests();case.setUp()
try:
    case.fixture(queued=True)
    result=case.evaluate()
    output=Path(sys.argv[2]);shutil.copytree(Path(result.path).parent,output)
    print(json.dumps(dataclasses.replace(result,path=str(output/'evaluation.json')).__dict__))
finally:case.doCleanups()
"""
        result=subprocess.run([sys.executable,'-B','-c',script,str(checkout),str(self.root/'base-report')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        receipt=evaluation.EvaluationReceipt(**json.loads(result.stdout));shutil.rmtree(checkout)
        before=batch._pins(Path(receipt.path).parent)
        with patch('socket.socket',side_effect=AssertionError('network during B2 replay')):
            self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])
        self.assertEqual(before,batch._pins(Path(receipt.path).parent))

    def test_explicit_pending_material_family_and_protocol_gates(self):
        self.fixture();self.build();index=batch.load(self.root/'kits/source-first/annotation-protocols.json')
        gates=index.get('review_gates')
        self.assertIsInstance(gates,dict,'explicit review gates missing')
        self.assertEqual(gates['protocol_review'],'pending_human')
        self.assertEqual(gates['material_review'],'pending_human')
        self.assertEqual(gates['family_review']['status'],'pending')
        self.assertFalse(gates['family_review']['independence_certified'])
        blind=self.root/'kits/source-first';index['revisions'][0].pop('missing_materials');write(blind/'annotation-protocols.json',index)
        with self.assertRaises(ValueError):evaluation.validate_annotation_kit(self.repin(blind))

    def test_graph_payload_copy_and_own_replay_do_not_require_scoring_or_Pillow(self):
        import test_graph_evaluation as graphs
        import evaluation_graph as graph
        case=graphs.GraphEvaluationTests();case.setUp();self.addCleanup(case.doCleanups);case.fixture()
        before=batch._pins(Path(case.receipt.path).parent)
        with patch.object(graph,'derive',side_effect=AssertionError('unnecessary graph geometry scoring')):
            receipt=evaluation.build_annotation_kits(case.receipt,case.root/'kits')
        self.assertEqual(before,batch._pins(Path(case.receipt.path).parent))
        for method in ('source-first','assisted'):
            kit=Path(receipt.path).parent/method;own=self.own(kit)
            proc=subprocess.run([sys.executable,'-B','-S',str(archive.ROOT/'benchmarks/evaluate_extraction.py'),'validate-kit','--kit',own.path,'--kit-sha256',own.sha256],capture_output=True,text=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertTrue(json.loads(proc.stdout)['validated'])

    def test_synthetic_B2_policy_metadata_kernel_preserves_scopes_and_never_labels(self):
        # Kernel-only software mode injection; no public actual-human-positive fixture.
        import annotation_kits
        import evaluation_graph as graph
        import test_graph_evaluation as graphs
        case=graphs.GraphEvaluationTests();case.setUp();self.addCleanup(case.doCleanups)
        case.fixture(queued=True,policy_setup=graphs.GraphEvaluationTests.synthetic_policy_setup)
        frozen=Path(case.receipt.path).parent;index=batch.load(frozen/'protocols.json');rows=[];protocols=[]
        local=self.root/'software-policy';local.mkdir()
        for r in index['revisions']:
            job=batch.load(frozen/r['job_pin']['path']);row={k:job[k] for k in ('job_id','paper_id','revision','split')};row['sources']=[]
            protocols.append(batch.load(frozen/r['protocol_pin']['path']))
            for i,p in enumerate(job['source_pins']):
                original=copy.deepcopy(p);mapped=dict(path='source'+str(i),sha256=p['sha256'],bytes=p['bytes'])
                if p['source_role']!='policy_approval':original['source_version']='original-version-metadata'
                shutil.copyfile((frozen/r['job_pin']['path']).parent/p['path'],local/mapped['path'])
                row['sources'].append(dict(original_pin=original,kit_pin=mapped))
            rows.append(row)
        rules=batch.load(frozen/index['numeric_rules_pin']['path'])
        plain=dict(revisions=rows,policy_before=batch.load(frozen/'run/manifest.json')['initialized_at'])
        actual=graph.validate_approval_record
        def software(record,expected,clocks):return actual(record,expected,clocks,software_mode=True)
        with patch.object(graph,'validate_approval_record',side_effect=software) as validator:
            annotation_kits._policy(plain,local,protocols,rules,evaluation)
            self.assertTrue(validator.called)
        changed=copy.deepcopy(rows);changed[0]['sources'][0]['original_pin']['sha256']='0'*64
        with patch.object(graph,'validate_approval_record',side_effect=software):
            with self.assertRaises(ValueError):annotation_kits._policy(dict(plain,revisions=changed),local,protocols,rules,evaluation)
        with self.assertRaises(ValueError):evaluation.build_annotation_kits(case.receipt,case.root/'public-not-actual')
        self.assertFalse((case.root/'public-not-actual').exists())

    def test_repin_cannot_promote_publication_completeness_beyond_current_contract(self):
        self.fixture();self.build();blind=self.root/'kits/source-first'
        index=batch.load(blind/'annotation-protocols.json');index['revisions'][0]['publication_completeness']='complete'
        write(blind/'annotation-protocols.json',index)
        with self.assertRaises(ValueError):evaluation.validate_annotation_kit(self.repin(blind))

    def test_publication_race_preserves_competing_output(self):
        self.fixture();out=self.root/'kits';real=batch._publish
        def collision(stage,destination):
            Path(destination).mkdir();(Path(destination)/'owner.txt').write_text('Other writer owns this output.')
            return real(stage,destination)
        with patch.object(batch,'_publish',side_effect=collision):
            with self.assertRaisesRegex(ValueError,'collision|publish'):self.build()
        self.assertEqual(batch._files(out),['owner.txt'])
        self.assertEqual((out/'owner.txt').read_text(),'Other writer owns this output.')

    def test_original_attachment_role_is_preserved_without_relabelling(self):
        self.fixture(role='attachment');self.build();blind=self.root/'kits/source-first'
        index=batch.load(blind/'annotation-protocols.json')
        self.assertEqual(index['revisions'][0]['sources'][0]['original_pin']['source_role'],'attachment')
        self.assertTrue(evaluation.validate_annotation_kit(self.own(blind))['validated'])

    def test_validation_copy_race_cannot_change_external_prediction_identity(self):
        self.fixture();actual=evaluation.validate_predictions
        def race(receipt):
            result=actual(receipt)
            if str(receipt.path)==str(self.receipt.path):
                path=Path(receipt.path);path.write_bytes(path.read_bytes()+b' ')
            return result
        with patch.object(evaluation,'validate_predictions',side_effect=race):
            with self.assertRaises(ValueError):self.build()
        self.assertFalse((self.root/'kits').exists())

    def test_spec_nested_metadata_leaks_reject_before_any_copy(self):
        sentinel='INVENTED_AI_METADATA_SENTINEL'
        for location in ('scientific_gates','materials','family_grouping'):
            with self.subTest(location=location):
                self.setUp();job=self.manifest['jobs'][0]
                if location=='scientific_gates':self.manifest['scientific_gates']['nested']={'ai_notes':sentinel}
                elif location=='materials':job['materials']=[dict(material_id='source',acquisition_status='available',target_relevance='unknown',read_status='unread',pin=copy.deepcopy(job['source_pins'][0]),ai_notes=sentinel)]
                else:job['family_grouping']=dict(family_review_status='pending',cross_split_no_leakage_certified=False,nested={'ai_notes':sentinel})
                self.fixture();before=batch._pins(Path(self.receipt.path).parent)
                with patch.object(shutil,'copyfile',side_effect=AssertionError('metadata screening happened after copy')):
                    with self.assertRaisesRegex(ValueError,'[Ll]eak|[Mm]etadata|[Gg]ate|[Mm]aterial|[Ff]amily'):self.build()
                self.assertFalse((self.root/'kits').exists());self.assertEqual(before,batch._pins(Path(self.receipt.path).parent))

    def test_spec_repinned_metadata_status_and_missing_consistency_reject(self):
        self.manifest['jobs'][0]['materials']=[dict(material_id='source',acquisition_status='available',target_relevance='unknown',read_status='unread',pin=copy.deepcopy(self.manifest['jobs'][0]['source_pins'][0]))]
        self.fixture();self.build();blind=self.root/'kits/source-first';original=batch.load(blind/'annotation-protocols.json')
        variants=[]
        for field,value in (('acquisition_status','teleported'),('read_status','trusted_by_ai'),('target_relevance','oracle')):
            data=copy.deepcopy(original);data['revisions'][0]['materials'][0][field]=value;variants.append(data)
        data=copy.deepcopy(original);data['revisions'][0]['missing_materials']=[{'ai_notes':'INVENTED'}];variants.append(data)
        data=copy.deepcopy(original);data['scientific_gates']['status']='released';variants.append(data)
        data=copy.deepcopy(original);data['revisions'][0]['materials'][0]['pin']['sha256']='0'*64;variants.append(data)
        data=copy.deepcopy(original);data['revisions'][0]['family_grouping']=dict(family_review_status='complete',cross_split_no_leakage_certified=True);variants.append(data)
        for data in variants:
            with self.subTest(data=data):
                write(blind/'annotation-protocols.json',data)
                with self.assertRaises(ValueError):evaluation.validate_annotation_kit(self.repin(blind))
        write(blind/'annotation-protocols.json',original);self.assertTrue(evaluation.validate_annotation_kit(self.repin(blind))['validated'])

    def test_public_pending_alias_gates_roundtrip_without_promoting_reference(self):
        pending=dict(status='pending_H',formal_protocol='not_supplied',human_reference='absent',family_identity='unknown')
        self.manifest['scientific_gates']=copy.deepcopy(pending)
        self.fixture();before=batch._pins(Path(self.receipt.path).parent)
        self.assertTrue(evaluation.validate_predictions(self.receipt)['validated'])
        report=evaluation.evaluate_predictions(self.receipt,None,Path(self.receipt.path).parent/'protocols.json',self.root/'no-reference')
        self.assertTrue(evaluation.validate_evaluation(report)['validated'])
        self.build()
        for method in ('source-first','assisted'):
            kit=self.root/'kits'/method;index=batch.load(kit/'annotation-protocols.json')
            self.assertEqual(index['scientific_gates'],pending)
            self.assertEqual(index['review_gates']['scientific_release'],'pending_human')
            checked=evaluation.validate_annotation_kit(self.own(kit))
            self.assertFalse(checked['is_reference']);self.assertFalse(checked['analysis_ready'])
            self.assertEqual(checked['scientific_status'],'pending_human')
        self.assertEqual(before,batch._pins(Path(self.receipt.path).parent))

    def test_pending_alias_gates_reject_escalation_unknown_nested_and_wrong_types(self):
        import annotation_kits
        pending=dict(status='pending_H',formal_protocol='not_supplied',human_reference='absent',family_identity='unknown')
        for key in pending:
            for value in ('approved','released','complete','human_ready','escalated',True,False,0,None,[],{},dict(ai_notes='INVENTED')):
                with self.subTest(key=key,value=value):
                    data=dict(pending);data[key]=value
                    with self.assertRaises(ValueError):annotation_kits._scientific_gates(data)
        for extra in ({'opaque':'pending'},{'nested':{'status':'pending_H'}},{'ai_notes':'INVENTED'}):
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):annotation_kits._scientific_gates(dict(pending,**extra))
        self.manifest['scientific_gates']=pending;self.fixture();self.build()
        kit=self.root/'kits/source-first';original=batch.load(kit/'annotation-protocols.json')
        for key in pending:
            data=copy.deepcopy(original);data['scientific_gates'][key]='approved';write(kit/'annotation-protocols.json',data)
            with self.assertRaises(ValueError):evaluation.validate_annotation_kit(self.repin(kit))
        write(kit/'annotation-protocols.json',original)
        self.assertTrue(evaluation.validate_annotation_kit(self.repin(kit))['validated'])

    def test_supported_material_diagnostics_pending_gates_and_family_roundtrip(self):
        job=self.manifest['jobs'][0];source=copy.deepcopy(job['source_pins'][0]);job['materials']=[]
        for i,(acquisition,relevance,read) in enumerate(zip(('available','declared_unacquired','not_accessible','available'),('unknown','required','relevant','not_required_verified'),('unread','read','unsupported','failed'))):
            job['materials'].append(dict(material_id='invented-'+str(i),acquisition_status=acquisition,target_relevance=relevance,read_status=read,pin=copy.deepcopy(source) if acquisition=='available' else None,source_role='article',source_urls=['https://example.invalid/invented'],mimetype='text/plain',supplement_id=None,attempted=False,api_digest_metadata=dict(api_digest=None,api_digest_type=None,api_reported_bytes=None),failure=dict(error='',error_type=None,retrieval_started_at=None,retrieved_at=None,http_status=None),reason='Invented source-backed diagnostic prose.',locator=dict(kind='docx_block',body_child_index=1)))
        job['family_grouping']=dict(paper_group_id='invented-paper-family',experiment_family_id=None,experiment_family_status='family_unknown',family_review_status='pending',cross_split_no_leakage_certified=False)
        self.manifest['scientific_gates']=dict(formal_protocol_approval='pending_H',numeric_rules_human_approval='pending_H',human_reference='pending_human',family_review='pending',metrics_status='not_evaluable',analysis_ready=False,cross_split_no_leakage_certified=False)
        self.fixture(lambda p:p.update(status='engineering_frozen_scientific_approval_pending',human_approval_status='pending_H',formal_meta_analysis_protocol=False,human_gold=False,analysis_ready=False))
        self.build();blind=self.root/'kits/source-first';data=batch.load(blind/'annotation-protocols.json')
        self.assertEqual(data['revisions'][0]['materials'],job['materials'])
        self.assertEqual(data['revisions'][0]['missing_materials'],[m for m in job['materials'] if m['acquisition_status']!='available'])
        self.assertEqual(data['scientific_gates'],self.manifest['scientific_gates'])
        self.assertTrue(evaluation.validate_annotation_kit(self.own(blind))['validated'])

    def test_protocol_gate_claims_and_unknown_opaque_metadata_reject_before_copy(self):
        for location in ('approval','formal_protocol','nested_gate','material_extra','family_extra','failure_extra'):
            with self.subTest(location=location):
                self.setUp();job=self.manifest['jobs'][0]
                if location=='material_extra':job['materials']=[dict(material_id='invented',acquisition_status='declared_unacquired',target_relevance='unknown',read_status='unread',opaque={'content':'INVENTED'})]
                if location=='family_extra':job['family_grouping']={'opaque':{'content':'INVENTED'}}
                if location=='failure_extra':job['materials']=[dict(material_id='invented',acquisition_status='not_accessible',target_relevance='unknown',read_status='failed',failure={'opaque':{'content':'INVENTED'}})]
                def protocol(p):
                    if location=='approval':p['human_approval_status']='approved'
                    if location=='formal_protocol':p['formal_meta_analysis_protocol']=True
                    if location=='nested_gate':p['target']['human_gold']=True
                self.fixture(protocol)
                with patch.object(shutil,'copyfile',side_effect=AssertionError('metadata screening after copy')):
                    with self.assertRaises(ValueError):self.build()
                self.assertFalse((self.root/'kits').exists())

    def test_spec_split_binding_public_route_repin_cannot_change_declared_assignment(self):
        import annotation_kits
        write(self.inputs/'split.json',dict(schema_version='split/1',synthetic=True,groups=[dict(paper_id='paper',paper_doi=None,split='dev')]))
        self.manifest['split_pin']=pin(self.inputs,'split.json')
        self.fixture();before=batch._pins(Path(self.receipt.path).parent);self.build();blind=self.root/'kits/source-first'
        data=batch.load(blind/'annotation-protocols.json');data['revisions'][0]['split']='heldout'
        data['review_gates']=annotation_kits._gates(data,evaluation)
        write(blind/'annotation-protocols.json',data)
        with self.assertRaisesRegex(ValueError,'split|identity'):evaluation.validate_annotation_kit(self.repin(blind))
        self.assertEqual(before,batch._pins(Path(self.receipt.path).parent))

    def test_split_group_contract_uses_existing_B1_unknown_and_declared_rules(self):
        self.fixture();self.build();blind=self.root/'kits/source-first';original=batch.load(blind/'annotation-protocols.json')
        self.assertTrue(evaluation.validate_annotation_kit(self.own(blind))['validated']) # Minimal split has no declared groups.
        own=dict(paper_id='paper',paper_doi=None,split='dev')
        variants=[([],False),([own,dict(paper_id='undispatched',paper_doi=None,split='heldout')],True),([own,copy.deepcopy(own)],False),([dict(own,split='oracle')],False),([dict(paper_id='paper',split='dev')],False),([dict(own,paper_doi='10.0000/invented-other-doi')],False)]
        for groups,valid in variants:
            with self.subTest(groups=groups):
                write(blind/'split.json',dict(schema_version='split/1',synthetic=True,groups=groups))
                data=copy.deepcopy(original);data['split_pin']=pin(blind,'split.json');write(blind/'annotation-protocols.json',data)
                if valid:self.assertTrue(evaluation.validate_annotation_kit(self.repin(blind))['validated'])
                else:
                    with self.assertRaises(ValueError):evaluation.validate_annotation_kit(self.repin(blind))

    def pin_fixture(self,source_extra=None,protocol_extra=None):
        # Original public B1 route with optional protocol.source_inputs absent.
        self.manifest['jobs'][0]['source_pins'][0].update(source_extra or {})
        self.manifest['jobs'][0]['protocol_pin'].update(protocol_extra or {})
        write(self.inputs/'numeric.json',reference.DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json')
        self.init();self.receipt=self.freeze()

    def test_quality_original_source_and_protocol_pin_metadata_leaks_reject_before_copy(self):
        for kind in ('source','protocol'):
            with self.subTest(kind=kind):
                self.setUp();extra={'artifact_type':{'nested':{'ai_notes':'INVENTED_PIN_METADATA_SENTINEL'}}}
                self.pin_fixture(source_extra=extra if kind=='source' else None,protocol_extra=extra if kind=='protocol' else None)
                self.assertTrue(evaluation.validate_predictions(self.receipt)['validated']);before=batch._pins(Path(self.receipt.path).parent)
                with patch.object(shutil,'copyfile',side_effect=AssertionError('pin screening happened after copy')):
                    with self.assertRaisesRegex(ValueError,'[Ll]eak|[Pp]in|[Mm]etadata'):self.build()
                self.assertFalse((self.root/'kits').exists());self.assertEqual(before,batch._pins(Path(self.receipt.path).parent))

    def test_quality_repinned_pin_metadata_recursively_rejects_and_CLI_fails(self):
        self.pin_fixture();self.build();blind=self.root/'kits/source-first';original=batch.load(blind/'annotation-protocols.json')
        for kind in ('source','protocol'):
            for extra in ({'artifact_type':{'nested':{'ai_notes':'INVENTED'}}},{'artifact_type':{'opaque':{'text':'INVENTED'}}},{'source_version':{'opaque':'INVENTED'}},{'source_urls':[{'ai_notes':'INVENTED'}]}):
                with self.subTest(kind=kind,extra=extra):
                    data=copy.deepcopy(original);target=data['revisions'][0]['sources'][0]['original_pin'] if kind=='source' else data['revisions'][0]['original_protocol_pin'];target.update(extra)
                    write(blind/'annotation-protocols.json',data);receipt=self.repin(blind)
                    with self.assertRaises(ValueError):evaluation.validate_annotation_kit(receipt)
                    proc=subprocess.run([sys.executable,'-B','-S',str(archive.ROOT/'benchmarks/evaluate_extraction.py'),'validate-kit','--kit',receipt.path,'--kit-sha256',receipt.sha256],capture_output=True,text=True)
                    self.assertEqual(proc.returncode,2,proc.stdout+proc.stderr)
        write(blind/'annotation-protocols.json',original);self.assertTrue(evaluation.validate_annotation_kit(self.repin(blind))['validated'])

    def test_positive_declared_source_and_protocol_pin_metadata_retained(self):
        source=dict(source_version='invented-source-v2',source_urls=['https://example.invalid/invented-source'],version='invented-source-pin-v1',protocol_id='invented-source-declaration')
        protocol=dict(version='v1',protocol_id='invented-protocol-pin')
        self.pin_fixture(source_extra=source,protocol_extra=protocol);self.build();blind=self.root/'kits/source-first';data=batch.load(blind/'annotation-protocols.json')
        self.assertEqual(data['revisions'][0]['sources'][0]['original_pin'],self.manifest['jobs'][0]['source_pins'][0])
        self.assertEqual(data['revisions'][0]['original_protocol_pin'],self.manifest['jobs'][0]['protocol_pin'])
        self.assertTrue(evaluation.validate_annotation_kit(self.own(blind))['validated'])

if __name__=='__main__':unittest.main()
