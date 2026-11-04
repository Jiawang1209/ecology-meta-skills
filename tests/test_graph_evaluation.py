"""G1-G6: invented raster/software evidence; no actual human-positive fixtures."""
import copy
import dataclasses
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest
import zlib
from unittest.mock import patch

import test_reference_evaluation as fields
import test_supplement_candidates as candidate_fixtures
import test_content_inventory as inventory_fixtures
from test_attachment_readers import docx, para

batch, write, pin, evaluation = fields.batch, fields.write, fields.pin, fields.evaluation
atom=fields.atom


def png(path,color=(255,255,255)):
    """Entirely invented PNG via stdlib so -S fixture creation remains testable."""
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    raw=b''.join(b'\0'+bytes(color)*100 for _ in range(100))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',100,100,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))


class GraphEvaluationTests(unittest.TestCase):
    setUp=fields.ReferenceEvaluationTests.setUp
    init=fields.ReferenceEvaluationTests.init
    claim=fields.ReferenceEvaluationTests.claim
    result=fields.ReferenceEvaluationTests.result
    record=fields.ReferenceEvaluationTests.record
    freeze=fields.ReferenceEvaluationTests.freeze
    evaluate=fields.ReferenceEvaluationTests.evaluate
    report=fields.ReferenceEvaluationTests.report

    def fixture(self, mutate=None, queued=False, output_change=None, rules=None, policy_setup=None, not_applicable=False, result_status="succeeded"):
        from types import SimpleNamespace
        case=SimpleNamespace(root=self.root/'source-case');case.root.mkdir()
        caption='Invented Figure F panel A point P group G: study S experiment E group C shared H final response stratum T; group_summary_mean mg/kg.'
        if not_applicable:caption=caption.replace('stratum T','stratum explicitly not_applicable in this panel')
        registry=inventory_fixtures.ContentInventoryTests.registered(case,docx(para(caption)),'docx')
        inv=candidate_fixtures.inventory.inventory(registry,case.root/'inventory',content_version='1.1')
        readings=candidate_fixtures.readers.read_contents(inv,case.root/'readings',reading_version='1.1')
        cp=candidate_fixtures.candidates.init_candidates(readings,case.root/'candidates',candidate_version='1.1')
        job=self.manifest['jobs'][0];job.update(paper_doi='10.0000/synthetic',task_kind='extraction',requested_artifact_types=['candidates'])
        src=next(a for a in batch.load(registry)['assets'] if a['path'].endswith('.docx'));shutil.copyfile(registry.parent/src['path'],self.inputs/'inputs/caption.docx')
        png(self.inputs/'inputs/original.png')
        job['source_pins']=[pin(self.inputs,'inputs/caption.docx',source_role='supplement'),pin(self.inputs,'inputs/original.png',source_role='supplement')]
        for i,a in enumerate(batch.load(registry)['assets']):
            if a['sha256']==src['sha256']:continue
            name='inputs/asset'+str(i)+Path(a['path']).suffix;shutil.copyfile(registry.parent/a['path'],self.inputs/name);job['source_pins'].append(pin(self.inputs,name,source_role='article' if a['role']=='article' else 'supplement'))
        context={k:atom(v) for k,v in dict(paper_id='paper',study_id='S',experiment_id='E',group_id='C',shared_control_id='H',timepoint='final',outcome='response',stratum='T',field='mean').items()}
        if not_applicable:context['stratum']=dict(state='not_applicable',value=None)
        proof=dict(components=[k for k in context if k not in ('paper_id','field')]+['role','unit','figure','panel','figure_group_id','point_id'],source_pin=pin(self.inputs,'inputs/caption.docx'),ref=dict(kind='docx_block',body_child_index=1),quote=caption,quote_start=0,scope_explanation='Explicit invented canonical membership/caption declaration, not inferred from label.')
        self.binding=dict(point_id='P',figure_group_id='G',figure='F',panel='A',context=context,role=atom('group_summary_mean'),unit=atom('mg/kg'),source_evidence=[proof])
        contract=dict(schema_version='graph-output-contract/1',adapter='current-raster-y-mean/1',carrier_relative_name='output/candidates.json',manifest_relative_name='output/graph.json',carrier_member='graph_output',prediction_schema='current-graph-output/1',point_kind='mean',x_semantics='categorical_group',y_scale='linear',range_policy=dict(schema_version='graph-range-policy/1',kind='synthetic_predeclared',absolute_range_lexical='2',actual_human_approval=False),analysis_ready=False)
        target=dict(description='Invented answer-free graph research target',graph_output_contract=contract,graph_point_bindings=dict(schema_version='graph-point-bindings/1',bindings=[self.binding]))
        protocol=dict(schema_version='worker-protocol/1',paper_id='paper',paper_doi=job['paper_doi'],version='v1',target=target)
        if policy_setup:rules=policy_setup(self,job,protocol)
        if mutate:mutate(protocol)
        write(self.inputs/'protocol.json',protocol);job['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        write(self.inputs/'numeric.json',rules or fields.DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json')
        self.init()
        if queued:self.receipt=self.freeze();return
        claim=self.claim();result=self.result(claim,status=result_status,reason='Synthetic additional targets remain incomplete' if result_status!='succeeded' else None);worker=self.run/claim['worker_directory']
        shutil.rmtree(worker/'output');shutil.copytree(cp.parent,worker/'output')
        out=worker/'output';shutil.copyfile(self.inputs/'inputs/original.png',out/'original.png')
        (out/'inputs').mkdir(exist_ok=True);shutil.copyfile(self.inputs/'inputs/caption.docx',out/'inputs/caption.docx')
        # Existing calibration float boundary: anchors and pick exactly representable.
        config=dict(digitization_version='1.0',source=dict(pin(out,'original.png'),kind='image',page=None,render_dpi=None),page_image=dict(pin(out,'original.png'),width=100,height=100),panel_image=dict(pin(out,'original.png'),width=100,height=100,crop=[0,0,100,100]),target=dict(figure_id='F',panel_id='A',outcome='response',unit='mg/kg'),y_axis=dict(scale='linear',orientation='vertical',anchors=[dict(pixel=[10,90],value=0),dict(pixel=[10,10],value=80)],check_ticks=[dict(pixel=[10,50],value=40)],check_tolerance_pixels=0),pixel_uncertainty=3,error=dict(type='none',evidence=[]),review=dict(status='unreviewed',reviewer=None),points=[dict(group_id='G',group_label='label never used for canonical ID',mean_pixel=[50,50],lower_pixel=None,upper_pixel=None,missing_reason='No bars')])
        write(out/'digitization.json',config)
        context=copy.deepcopy(self.binding['context']);context['protocol_sha256']=atom(job['protocol_pin']['sha256'])
        point={k:copy.deepcopy(self.binding[k]) for k in ('point_id','figure_group_id','role','unit','source_evidence')};point.update(context=context,point_kind='mean')
        graph=dict(schema_version='current-graph-output/1',synthetic=True,binding=dict(job_id='one',paper_id='paper',revision=1,attempt_id=claim['attempt_id'],protocol_sha256=job['protocol_pin']['sha256']),digitization_pin=pin(out,'digitization.json'),points=[point],analysis_ready=False)
        write(out/'graph.json',graph);data=batch.load(out/'candidates.json');data['baseline_input_only']={'reported_mean':'999'};data['graph_output']=pin(out,'graph.json');write(out/'candidates.json',data)
        if output_change:output_change(out)
        data=batch.load(out/'candidates.json')
        if 'graph_output' in data:data['graph_output']=pin(out,'graph.json')
        write(out/'candidates.json',data)
        result['artifacts']=[pin(worker,name,artifact_type='candidates' if name=='output/candidates.json' else 'supporting_file') for name in batch._files(worker) if name.startswith('output/')]
        result['source_coverage']=[dict(path=p['path'],read_status='read',target_data_presence='unknown') for p in claim['dependency_pins']['source_pins']]
        self.record(claim,result);self.receipt=self.freeze();self.case=case

    def reference(self, change=None):
        root=self.root/'reference';root.mkdir();pred=Path(self.receipt.path).parent
        shutil.copyfile(pred/'protocols.json',root/'protocols.json');shutil.copyfile(self.inputs/'inputs/original.png',root/'original.png');shutil.copyfile(self.inputs/'inputs/caption.docx',root/'caption.docx')
        shutil.copyfile(pred/'run/dependencies/numeric-rules.json',root/'rules.json')
        write(root/'external.json',dict(schema_version='synthetic-reader-record/1',synthetic=True,actor_id='fixture',basis='Independent invented expected y=41. No actual human record/approval.'))
        ext=pin(root,'external.json');adj=dict(status='not_applicable',method='Synthetic software fixture',external_record_pins=[],limitations=['No actual human review.'])
        ctx=copy.deepcopy(self.binding['context']);ctx['protocol_sha256']=atom(self.manifest['jobs'][0]['protocol_pin']['sha256'])
        point=dict(point_id='P',scope_id='scope-graph',context=ctx,source_image_pin=pin(root,'original.png'),figure='F',panel='A',figure_group_id='G',x_semantics='categorical_group',axis_y='linear',y_lexical='41',role=atom('group_summary_mean'),unit_y=atom('mg/kg'),frozen_rule_document_pin=pin(root,'rules.json'),frozen_rule_json_pointer='/graph_tolerance',approval_record_pin=ext,external_record_pins=[ext],annotator_ids=['fixture'],review_status='reviewed',adjudication=adj)
        scope=dict(scope_id='scope-graph',paper_id='paper',protocol_sha256=ctx['protocol_sha256']['value'],split='dev',field='mean',reviewed_sources=[dict(source_sha256=pin(root,'caption.docx')['sha256'],locators=[dict(kind='docx_block',body_child_index=1)]),dict(source_sha256=pin(root,'original.png')['sha256'],locators=[dict(kind='image_panel',figure='F',panel='A')])],missing_materials=[],completeness='enumerated_targets_only',enumerated_contexts=[copy.deepcopy(ctx)],reviewed_absence_contexts=[],review_status='reviewed',external_record_pins=[ext])
        graph=dict(schema_version='graph-y-reference-points/1',synthetic=True,points=[point],analysis_ready=False)
        manifest=dict(schema_version='extraction-reference/1',synthetic=True,reference_kind='synthetic',created_at=batch.now(),human_gold=False,protocol_index_pin=pin(root,'protocols.json'),source_pins=[pin(root,'original.png'),pin(root,'caption.docx')],record_pins=[],external_record_pins=[ext],graph_reference_pins=[],annotators=[dict(annotator_id='fixture',actor_kind='synthetic',external_record_pins=[ext],declared_identity='Invented software actor')],record_origin='synthetic_fixture',method=dict(mode='source_first',review_method='Invented source software fixture',input_material_pins=[pin(root,'original.png'),pin(root,'caption.docx'),pin(root,'protocols.json')],prediction_exposure='none_declared',exposure_sequence=[],limitations=['Synthetic only']),coverage=[scope],adjudication=adj,review_status='reviewed',files=[],limitations=['No actual human gold.'],analysis_ready=False)
        if change:change(graph,manifest)
        write(root/'graph.json',graph);manifest['graph_reference_pins']=[pin(root,'graph.json')];manifest['files']=batch._pins(root);write(root/'reference.json',manifest);return root/'reference.json'

    def dependency_request(self):
        import importlib.util
        if importlib.util.find_spec('PIL') is not None:return False
        self.fixture()
        with patch.object(evaluation,'_load_reference',side_effect=AssertionError('No reference access before dependency failure')):
            with self.assertRaisesRegex(ValueError,'Pillow'):self.evaluate()
        self.assertFalse((self.root/'evaluation').exists());return True

    def test_G1_public_synthetic_positive(self):
        if self.dependency_request():return
        self.fixture();receipt=self.evaluate(self.reference());report=self.report(receipt)
        g=report['synthetic_software_evidence']['graph_diagnostics']
        self.assertEqual(g['errors'][0]['absolute_error_lexical'],'1')
        self.assertEqual((g['within_approved_range']['numerator'],g['within_approved_range']['denominator']),(1,1))
        self.assertIsNone(report['graph_diagnostics']['within_approved_range']['value']);self.assertIsNone(g['statistical_CI']);self.assertFalse(report['analysis_ready'])
        self.assertEqual((report['engineering_metrics']['graph_review_required_fraction']['numerator'],report['engineering_metrics']['graph_review_required_fraction']['denominator']),(1,1))
        decoder=report['evaluator_runtime']['graph_decoder'];self.assertTrue(decoder['available']);self.assertTrue(decoder['required']);self.assertTrue(decoder['version']);self.assertFalse(decoder['vendored'])
        self.assertNotIn('runtime_profile_id',report['freeze_validation']);self.assertIn('runtime_inventory_sha256',report['freeze_validation'])
        self.assertEqual(report['matching']['paired'],0);self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])
        partial=self.fresh();partial.fixture(result_status='partial');r=partial.report(partial.evaluate(partial.reference()))
        self.assertEqual(r['corpus_status'],'partial');self.assertEqual(len(r['synthetic_software_evidence']['graph_diagnostics']['errors']),1)

    def fresh(self):
        case=GraphEvaluationTests();case.setUp();self.addCleanup(case.doCleanups);return case

    def test_G2_closed_producer_rejects_before_reference(self):
        def graph_change(fn):
            def change(out):
                d=batch.load(out/'graph.json');fn(d);write(out/'graph.json',d)
            return change
        def config_change(fn):
            def change(out):
                d=batch.load(out/'digitization.json');fn(d);write(out/'digitization.json',d)
                g=batch.load(out/'graph.json');g['digitization_pin']=pin(out,'digitization.json');write(out/'graph.json',g)
            return change
        def page(out):
            png(out/'different.png',(0,0,0));config_change(lambda d:d.update(page_image=dict(pin(out,'different.png'),width=100,height=100)))(out)
        cases=[graph_change(lambda d:d.update(schema_version='unknown')),graph_change(lambda d:d['binding'].update(attempt_id='old')),graph_change(lambda d:d['points'][0].update(point_id='not-prefrozen')),config_change(lambda d:d['panel_image'].update(crop=[0,0,90,90])),config_change(lambda d:d['source'].update(kind='pdf')),config_change(lambda d:d['source'].update(sha256='0'*64)),config_change(lambda d:d['source'].pop('bytes')),config_change(lambda d:d['target'].update(outcome='wrong-variable')),graph_change(lambda d:d['points'][0]['source_evidence'][0].update(quote_start=100)),page]
        for index,change in enumerate(cases):
            with self.subTest(index=index):
                case=self.fresh();case.fixture(output_change=change)
                with patch.object(evaluation,'_load_reference',side_effect=AssertionError('reference must not load')):
                    with self.assertRaises(ValueError):case.evaluate()
                self.assertFalse((case.root/'evaluation').exists())
                if index==0:
                    never=case.root/'never-reference/reference.json';never.parent.mkdir();never.write_text('{invalid reference')
                    with patch.object(evaluation,'_load_reference',side_effect=AssertionError('Present reference opened before invalid graph')):
                        with self.assertRaises(ValueError):case.evaluate(never)
        case=self.fresh();case.fixture(mutate=lambda p:p['target'].update(graph_output_contract=dict(p['target']['graph_output_contract'],manifest_relative_name='output/absent.json')))
        with self.assertRaises(ValueError):case.evaluate()
        case=self.fresh();case.fixture(queued=True)
        receipt=case.evaluate();self.assertEqual(len(batch.load(Path(receipt.path).parent/'graph-view.json')['coverage_gaps']),1)
        self.reference_image_cases()

    def test_G3_identity_before_values_and_coverage(self):
        if self.dependency_request():return
        import evaluation_graph as graph
        for key,value in (('panel','wrong'),('figure_group_id','wrong'),('point_id','wrong'),('y_lexical','40')):
            case=self.fresh();case.fixture()
            def changed_reference(d,m):
                d['points'][0].update(**{key:value})
                if key=='panel':
                    for material in m['coverage'][0]['reviewed_sources']:
                        for locator in material['locators']:
                            if locator['kind']=='image_panel':locator['panel']=value
            reference=case.reference(changed_reference)
            report=case.report(case.evaluate(reference));g=report['synthetic_software_evidence']['graph_diagnostics']
            self.assertEqual(len(g['errors']),1 if key=='y_lexical' else 0)
            if key!='y_lexical':self.assertEqual((g['unmatched_prediction_ids'],g['unmatched_reference_ids']),(['P'],['wrong' if key=='point_id' else 'P']))
        case=self.fresh();case.fixture(not_applicable=True);r=case.report(case.evaluate(case.reference()));self.assertEqual(len(r['synthetic_software_evidence']['graph_diagnostics']['errors']),1)
        case=self.fresh();case.fixture();validated,_=evaluation._evaluation_inputs(case.receipt,Path(case.receipt.path).parent/'protocols.json')
        reference=evaluation._load_reference(case.reference(),validated['protocol_index'],True)
        view=copy.deepcopy(validated['_graph_view']);other=copy.deepcopy(view['predictions'][0]);other['attempt_id']='000';other['mean_lexical']='99';view['predictions'].append(other)
        g=graph.compare(view,validated['_approval_view'],validated['_graph_rules'],reference)
        self.assertEqual(g['errors'][0]['absolute_error_lexical'],'58');self.assertEqual(g['unmatched_prediction_ids'],['P'])
        for property_name in ('role','unit'):
            wrong=copy.deepcopy(validated['_graph_view']);wrong['predictions'][0][property_name]=atom()
            g=graph.compare(wrong,validated['_approval_view'],validated['_graph_rules'],reference)
            self.assertEqual((g['within_approved_range']['numerator'],g['within_approved_range']['denominator']),(0,1));self.assertIsNone(g['errors'][0]['absolute_error_lexical'])
        unknown=copy.deepcopy(view);unknown['predictions'][0]['context']['stratum']=atom();reference['graphs'][0]['points'][0]['context']['stratum']=atom()
        self.assertEqual(graph.compare(unknown,validated['_approval_view'],validated['_graph_rules'],reference)['errors'],[])

    def test_G4_retry_overlap_and_legacy(self):
        import evaluation_reference as reference
        self.point_reader_helper_cases(reference)
        if self.dependency_request():return
        self.historical_revision_case()
        import evaluation_graph as graph
        import evaluation_reference as reference
        software_graph=[dict(schema_version='graph-y-reference-points/1',synthetic=True,points=[dict(_software_completed=True)])]
        self.assertTrue(reference.completed_support([],software_graph,allow_graph=True,software_mode=True));self.assertFalse(reference.completed_support([],software_graph,allow_graph=True))
        self.assertFalse(reference.completed_support([],software_graph,software_mode=True))
        self.fixture();batch.retry_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='Synthetic retry')
        self.receipt=self.freeze('retry-prediction');report=self.report(self.evaluate())
        view=batch.load(self.root/'evaluation/graph-view.json');self.assertEqual(view['predictions'],[]);self.assertEqual(len(view['coverage_gaps']),1)
        self.assertEqual(report['current_slots'][0]['status'],'queued')
        def absent(out):
            d=batch.load(out/'candidates.json');d.pop('graph_output');write(out/'candidates.json',d)
            for name in ('graph.json','digitization.json','original.png','inputs/caption.docx'):(out/name).unlink()
            (out/'inputs').rmdir()
        case=self.fresh();case.fixture(output_change=absent);r=case.report(case.evaluate())
        self.assertEqual(r['current_slots'][0]['status'],'succeeded');self.assertEqual(r['corpus_status'],'partial')
        case=self.fresh();case.fixture(queued=True,policy_setup=self.synthetic_policy_setup)
        validated_policy=graph.validate_approval_record(case.synthetic_policy,case.synthetic_policy['approved_policy'],[fields.DEFAULT_RULES['frozen_at']],software_mode=True)
        self.assertTrue(validated_policy['software_only'])
        p=pin(case.inputs,'inputs/policy.json');hint=dict(source_sha256=p['sha256'],job_ids=['a','b'])
        index=dict(cross_split_source_overlap=[hint]);occ=[dict(job_id=j,revision=1,pin=dict(p,source_role='policy_approval')) for j in ('a','b')];proof=[dict(job_id=j,revision=1,pin=p,approved_policy_sha256=validated_policy['approved_policy_sha256']) for j in ('a','b')]
        self.assertEqual(graph.effective_overlap(index,occ,proof)['effective_scientific_source_overlap'],[]);self.assertEqual(index['cross_split_source_overlap'],[hint])
        for variant in ('role','bytes','scope','scientific'):
            rows=copy.deepcopy(occ);proofs=copy.deepcopy(proof)
            if variant=='role':rows[0]['pin']['source_role']='article'
            if variant=='bytes':proofs[0]['pin']['bytes']+=1
            if variant=='scope':proofs[0]['revision']=2
            g=graph.effective_overlap(index,rows,proofs,[p['sha256']] if variant=='scientific' else [])
            self.assertEqual(g['effective_scientific_source_overlap'],[hint])
        # Genuine immutable B4B1 public positive report, generated by its own code.
        old=self.root/'legacy-source';old.mkdir()
        import io, tarfile
        raw=subprocess.check_output(['git','archive','1c67d33489b4f2d924ff276c18d2a3c2a4db5e2c','skills/ecology-meta-extraction','tests','benchmarks/evaluate_extraction.py'])
        with tarfile.open(fileobj=io.BytesIO(raw)) as archive:archive.extractall(old)
        dest=self.root/'legacy-report'
        script="import sys,shutil;from pathlib import Path;sys.path.insert(0,'tests');import test_reference_evaluation as t;c=t.ReferenceEvaluationTests();c.setUp();c.source_fixture();r=c.evaluate(c.reference_fixture());shutil.copytree(Path(r.path).parent,sys.argv[1]);c.doCleanups()"
        proc=subprocess.run([sys.executable,'-B','-c',script,str(dest)],cwd=old,capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        r=evaluation.EvaluationReceipt(str(dest/'evaluation.json'),batch.digest(dest/'evaluation.json'),(dest/'evaluation.json').stat().st_size)
        self.assertTrue(evaluation.validate_evaluation(r)['validated']);self.assertEqual(batch.load(r.path)['schema_version'],'extraction-evaluation/1')

    def test_G5_true_move_offline_and_repin(self):
        if self.dependency_request():return
        self.fixture();refpath=self.reference();receipt=self.evaluate(refpath);original=batch._pins(Path(self.receipt.path).parent)
        reportroot=Path(receipt.path).parent;moved=self.root/'moved';shutil.move(reportroot,moved)
        shutil.rmtree(self.run);shutil.rmtree(self.inputs);shutil.rmtree(refpath.parent);shutil.rmtree(self.case.root);shutil.rmtree(Path(self.receipt.path).parent)
        receipt=dataclasses.replace(receipt,path=str(moved/'evaluation.json'))
        with patch('socket.socket',side_effect=AssertionError('Network forbidden')):
            self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])
        self.assertEqual(original,batch._pins(moved/'prediction'))
        import test_review_corrections as corrections
        guard=corrections.offline_guard([self.root],[moved])
        wrapper=("import subprocess\n_real_run=subprocess.run\n_child_guard="+repr(guard)+"\n"
                 "def _guarded_run(args,*a,**kw):\n"
                 " if isinstance(args,(list,tuple)) and '-c' in args:\n"
                 "  args=list(args);i=args.index('-c')+1;args[i]=_child_guard+args[i]\n"
                 " return _real_run(args,*a,**kw)\n"
                 "subprocess.run=_guarded_run\n")
        code=guard+wrapper+"import runpy;sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__')"
        proc=subprocess.run([sys.executable,'-B','-c',code,str(Path(evaluation.__file__)),'validate-evaluation','--report',receipt.path,'--report-sha256',receipt.sha256],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        for filename,key in (('graph-view.json','graph_view_pin'),('approval-view.json','approval_view_pin')):
            raw=(moved/filename).read_bytes();report_raw=(moved/'evaluation.json').read_bytes();d=batch.load(moved/filename);d['analysis_ready']=True;write(moved/filename,d)
            report=batch.load(moved/'evaluation.json');report[key]=pin(moved,filename);report['files']=[pin(moved,p['path']) if p['path']==filename else p for p in report['files']];write(moved/'evaluation.json',report)
            forged=dataclasses.replace(receipt,sha256=batch.digest(moved/'evaluation.json'),bytes=(moved/'evaluation.json').stat().st_size)
            with self.assertRaisesRegex(ValueError,'rederivation'):evaluation.validate_evaluation(forged)
            (moved/filename).write_bytes(raw);(moved/'evaluation.json').write_bytes(report_raw)

    def test_G6_rules_and_dependency(self):
        self.provenance_gate_cases()
        import evaluation_reference as ref
        ref.validate_rules(fields.DEFAULT_RULES)
        rules=copy.deepcopy(fields.DEFAULT_RULES);rules.update(schema_version='numeric-rules/2',graph_numeric_evaluation='enabled_actual_human_pre_view_approval',graph_tolerance=dict(schema_version='graph-range-policy/2',adapter='current-raster-y-mean/1',metric='absolute_y_read_off_error',absolute_range_lexical='2',approved_policy_sha256='0'*64),actual_human_approval=dict(schema_version='graph-human-approval-binding/1',approval_record_source_pin=dict(path='inputs/policy.json',sha256='0'*64,bytes=0),approved_policy_sha256='0'*64,approved_at='2026-11-03T00:00:00+00:00',method='external_source_first_policy_approval',prediction_exposure='none_declared',reference_exposure='none_declared'))
        self.assertEqual(ref.validate_rules(rules)['schema_version'],'numeric-rules/2')
        for change in ({'extra':True},{'numeric_tolerance':'1'},{'graph_numeric_evaluation':'enabled'}):
            with self.assertRaises(ValueError):ref.validate_rules(dict(rules,**change))
        import evaluation_graph as graph
        case=self.fresh();case.fixture(queued=True,policy_setup=self.synthetic_policy_setup)
        record=case.synthetic_policy
        proof=graph.validate_approval_record(record,record['approved_policy'],[fields.DEFAULT_RULES['frozen_at']],software_mode=True)
        self.assertTrue(proof['software_only'])
        for change in ('actor','exposed','late','digest','extra','scope','range','selector','source'):
            d=copy.deepcopy(record)
            if change=='actor':d['actor']['actor_kind']='ai'
            if change=='exposed':d['method']['prediction_exposure']='exposed'
            if change=='late':d['completed_at']=fields.DEFAULT_RULES['frozen_at']
            if change=='digest':d['approved_policy_sha256']='0'*64
            if change=='extra':d['predicted_mean']='40'
            if change=='scope':d['approved_policy']['job_scopes'][0]['revision']=2
            if change=='range':d['approved_policy']['absolute_range_lexical']='3'
            if change=='selector':d['approved_policy']['output_contract']['manifest_relative_name']='output/other.json'
            if change=='source':d['approved_policy']['job_scopes'][0]['scientific_source_pins'][0]['bytes']+=1
            with self.assertRaises(ValueError):graph.validate_approval_record(d,record['approved_policy'],[fields.DEFAULT_RULES['frozen_at']],software_mode=True)
        with self.assertRaisesRegex(ValueError,'actual human'):graph.validate_approval_record(record,record['approved_policy'],[fields.DEFAULT_RULES['frozen_at']])
        with patch.object(evaluation,'_load_reference',side_effect=AssertionError('Actual invalid policy must fail before reference')):
            with self.assertRaisesRegex(ValueError,'explicit actual run'):case.evaluate()
        self.assertFalse((case.root/'evaluation').exists())
        for name in ('absent','exposed','range','extra'):
            case=self.fresh();bad=copy.deepcopy(rules)
            if name=='exposed':bad['actual_human_approval']['reference_exposure']='unknown'
            if name=='range':bad['graph_tolerance']['absolute_range_lexical']='NaN'
            if name=='extra':bad['unexpected']=True
            def actual_target(p):p['target']['graph_output_contract']['range_policy']=dict(schema_version='graph-range-policy/2',kind='actual_human_pre_view',approved_policy_sha256='0'*64)
            case.fixture(queued=True,rules=bad,mutate=actual_target)
            with patch.object(evaluation,'_load_reference',side_effect=AssertionError('Invalid /2 read reference')):
                with self.assertRaises(ValueError):case.evaluate()
            self.assertFalse((case.root/'evaluation').exists())
        text_case=fields.ReferenceEvaluationTests();text_case.setUp();self.addCleanup(text_case.doCleanups)
        write(text_case.inputs/'numeric.json',fields.DEFAULT_RULES);text_case.manifest['numeric_rules_pin']=pin(text_case.inputs,'numeric.json');text_case.init();text_case.receipt=text_case.freeze()
        self.assertEqual(text_case.report(text_case.evaluate())['schema_version'],'extraction-evaluation/1')
        self.fixture();out=self.root/'no-site-evaluation';receipt=self.receipt
        cli=Path(evaluation.__file__)
        proc=subprocess.run([sys.executable,'-S',str(cli),'evaluate','--predictions',receipt.path,'--predictions-sha256',receipt.sha256,'--protocol',str(Path(receipt.path).parent/'protocols.json'),'--out',str(out)],capture_output=True,text=True)
        self.assertNotEqual(proc.returncode,0);self.assertIn('Pillow',proc.stderr);self.assertFalse(out.exists())

    @staticmethod
    def synthetic_policy_setup(case,job,protocol):
        """All actors/approval bytes explicitly synthetic; actual ingestion rejects."""
        import evaluation_graph as graph
        c=protocol['target']['graph_output_contract']
        payload=dict(schema_version='approved-graph-policy/1',adapter=graph.ADAPTER,point_kind='mean',x_semantics='categorical_group',y_scale='linear',metric='absolute_y_read_off_error',absolute_range_lexical='2',job_scopes=[dict(job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],split=job['split'],scientific_source_pins=[{k:p[k] for k in ('path','sha256','bytes','source_role')} for p in sorted(job['source_pins'],key=lambda p:p['path'])])],output_contract={k:c[k] for k in graph.ANSWER_FREE_KEYS})
        h=graph.digest(payload);record=dict(schema_version='graph-policy-approval/1',record_id='synthetic-policy',record_origin='synthetic_fixture',actor=dict(annotator_id='software-actor',actor_kind='synthetic',declared_identity='Invented software actor; never actual human'),method=dict(kind='source_first_policy_approval',prediction_exposure='none_declared',reference_exposure='none_declared',approval_timing='before_prediction_generation_and_any_prediction_or_reference_view'),started_at='2026-11-02T00:00:00+00:00',completed_at='2026-11-03T00:00:00+00:00',approved_policy=payload,approved_policy_sha256=h,decision='approved',limitations=['Declaration-based identity and exposure assurance only; invented software fixture.'])
        write(case.inputs/'inputs/policy.json',record);p=pin(case.inputs,'inputs/policy.json');job['source_pins'].append(dict(p,source_role='policy_approval'))
        c['range_policy']=dict(schema_version='graph-range-policy/2',kind='actual_human_pre_view',approved_policy_sha256=h)
        rules=copy.deepcopy(fields.DEFAULT_RULES);rules.update(schema_version='numeric-rules/2',graph_numeric_evaluation='enabled_actual_human_pre_view_approval',graph_tolerance=dict(schema_version='graph-range-policy/2',adapter=graph.ADAPTER,metric='absolute_y_read_off_error',absolute_range_lexical='2',approved_policy_sha256=h),actual_human_approval=dict(schema_version='graph-human-approval-binding/1',approval_record_source_pin=p,approved_policy_sha256=h,approved_at=record['completed_at'],method='external_source_first_policy_approval',prediction_exposure='none_declared',reference_exposure='none_declared'))
        case.synthetic_policy=record
        return rules


    def point_reader_helper_cases(self,reference):
        """Explicit synthetic helper records; never actual-human-positive input."""
        actors={aid:dict(annotator_id=aid,actor_kind='synthetic',declared_identity='Invented software reader '+aid,external_record_pins=[]) for aid in ('software-a','software-b')}
        image=dict(path='synthetic-image.png',sha256='0'*64,bytes=12)
        records={}
        for aid in actors:
            records[aid]=dict(schema_version='synthetic-point-reader/1',synthetic=True,input_material_pins=[image],annotator_id=aid,kind='source_first_read',prediction_exposure='none_declared',reference_record_ids=['P'],scope_ids=['scope-P'],independent_of=[other for other in actors if other!=aid])
        point=dict(point_id='P',scope_id='scope-P',source_image_pin=image,annotator_ids=list(actors),external_record_pins=[dict(path=aid) for aid in actors])
        self.assertTrue(reference.independent_point_reads(point,records,actors,software_mode=True))
        self.assertFalse(reference.independent_point_reads(point,records,actors))
        for variant in ('other_point','wrong_scope','review_only','not_mutual','unknown_exposure','one_linked','image_not_read'):
            altered=copy.deepcopy(records);p=copy.deepcopy(point)
            if variant=='other_point':
                for r in altered.values():r['reference_record_ids']=['OTHER']
            if variant=='wrong_scope':altered['software-b']['scope_ids']=['other-scope']
            if variant=='review_only':altered['software-b']['kind']='completed_review'
            if variant=='not_mutual':altered['software-b']['independent_of']=[]
            if variant=='unknown_exposure':altered['software-b']['prediction_exposure']='unknown'
            if variant=='one_linked':p['external_record_pins']=p['external_record_pins'][:1]
            if variant=='image_not_read':altered['software-b']['input_material_pins']=[]
            with self.subTest(point_reader_variant=variant):self.assertFalse(reference.independent_point_reads(p,altered,actors,software_mode=True))


    def reference_image_cases(self):
        import importlib.util
        if importlib.util.find_spec('PIL') is None:
            case=self.fresh();case.fixture();path=case.reference()
            with patch.object(evaluation,'_load_reference',side_effect=AssertionError('Image reference must remain unread before dependency gate')):
                with self.assertRaisesRegex(ValueError,'Pillow'):case.evaluate(path)
            self.assertFalse((case.root/'evaluation').exists());return
        for variant in ('not_source','not_method_material','not_reviewed_panel'):
            case=self.fresh();case.fixture()
            def change(d,m):
                if variant=='not_source':
                    m['coverage'][0]['reviewed_sources']=[p for p in m['coverage'][0]['reviewed_sources'] if p['source_sha256']!=pin(case.root/'reference','original.png')['sha256']]
                    m['source_pins']=[p for p in m['source_pins'] if p['path']!='original.png']
                    m['method']['input_material_pins']=[p for p in m['method']['input_material_pins'] if p['path']!='original.png']
                if variant=='not_method_material':m['method']['input_material_pins']=[p for p in m['method']['input_material_pins'] if p['path']!='original.png']
                if variant=='not_reviewed_panel':m['coverage'][0]['reviewed_sources']=[p for p in m['coverage'][0]['reviewed_sources'] if p['source_sha256']!=pin(case.root/'reference','original.png')['sha256']]
            with self.subTest(reference_image_variant=variant):
                with self.assertRaises(ValueError):case.evaluate(case.reference(change))
            self.assertFalse((case.root/'evaluation').exists())

        case=self.fresh();case.fixture()
        def unreviewed(d,m):
            d['points'][0]['review_status']='unreviewed'
            m['coverage'][0]['reviewed_sources']=[p for p in m['coverage'][0]['reviewed_sources'] if p['source_sha256']!=pin(case.root/'reference','original.png')['sha256']]
            m['source_pins']=[p for p in m['source_pins'] if p['path']!='original.png']
            m['method']['input_material_pins']=[p for p in m['method']['input_material_pins'] if p['path']!='original.png']
        report=case.report(case.evaluate(case.reference(unreviewed)))
        self.assertIsNone(report['synthetic_software_evidence']['graph_diagnostics']['within_approved_range']['value'])

    def historical_revision_case(self):
        case=self.fresh();case.fixture();job=copy.deepcopy(case.manifest['jobs'][0]);job.update(revision=2,task_kind='metadata_inventory',requested_artifact_types=['coverage'])
        protocol=dict(schema_version='worker-protocol/1',paper_id=job['paper_id'],paper_doi=job['paper_doi'],version='v2',target=dict(description='Synthetic new revision requests metadata only; no graph request'))
        write(case.inputs/'protocol-v2.json',protocol);job['protocol_pin']=pin(case.inputs,'protocol-v2.json',version='v2')
        batch.revise_job(case.run,'one',job,batch.summarize_run(case.run)['head'],input_root=case.inputs,reason='Synthetic non-graph revision')
        claim=case.claim();case.record(claim,case.result(claim));case.receipt=case.freeze('revision2-prediction')
        report=case.report(case.evaluate());view=batch.load(case.root/'evaluation/graph-view.json')
        self.assertEqual(view['coverage_gaps'],[]);self.assertEqual(view['predictions'],[]);self.assertEqual(report['corpus_status'],'complete_traceable_results')
        self.assertEqual(report['current_slots'][0]['revision'],2);self.assertEqual(report['current_slots'][0]['status'],'succeeded')
        reference=case.reference();report=case.report(case.evaluate(reference,name='historical-reference-evaluation'))
        graph=report['synthetic_software_evidence']['graph_diagnostics'];self.assertEqual(graph['errors'],[]);self.assertEqual(graph['missing_required_reference_ids'],[])


    def provenance_gate_cases(self,check_approval=True):
        """Negative admission spies only: no human record/actor/value is created."""
        import evaluation_graph as graph
        import evaluation_reference as reference
        for run_flag in (('true','omitted') if check_approval else ()):
            case=self.fresh()
            def manifest_flag(protocol):
                if run_flag=='omitted':case.manifest.pop('synthetic')
            case.fixture(queued=True,policy_setup=self.synthetic_policy_setup,mutate=manifest_flag)
            loader=evaluation._strict_load
            def no_approval_read(path):
                if Path(path).name=='policy.json':raise AssertionError('Approval input must remain unread for a non-actual run')
                return loader(path)
            with patch.object(evaluation,'_strict_load',side_effect=no_approval_read), patch.object(graph,'validate_approval_record',side_effect=AssertionError('Actual approval validator must remain uncalled')) as approval_spy, patch.object(evaluation,'_load_reference',side_effect=AssertionError('Reference loader must remain uncalled')) as reference_spy:
                with self.subTest(actual_rule_run_flag=run_flag):
                    with self.assertRaisesRegex(ValueError,'explicit actual run'):case.evaluate()
                approval_spy.assert_not_called();reference_spy.assert_not_called()
            self.assertFalse((case.root/'evaluation').exists())
        # The shim is an admission flag sentinel, not a reference schema or truth
        # fixture. Every arithmetic consumer is spied to prevent any SCI result.
        case=self.fresh();case.fixture(queued=True)
        path=case.root/'admission-probe/reference.json';write(path,dict(schema_version='synthetic-boundary-probe/1',synthetic=True,actors=[],records=[]))
        flags=dict(synthetic=False,eligible_human=True,label='admission_probe_only',eligibility_reasons=[],scopes={})
        with patch.object(evaluation,'_load_reference',return_value=flags), patch.object(reference,'compare',side_effect=AssertionError('Mixed-provenance field SCI must not run')) as field_spy, patch.object(graph,'compare',side_effect=AssertionError('Mixed-provenance graph SCI must not run')) as graph_spy:
            with self.assertRaisesRegex(ValueError,'explicit actual run'):case.evaluate(path)
            field_spy.assert_not_called();graph_spy.assert_not_called()
        self.assertFalse((case.root/'evaluation').exists())
