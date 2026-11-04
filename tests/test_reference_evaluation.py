"""B4B synthetic software evidence. No actual human records or scientific gold."""
import copy
import dataclasses
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_extraction_evaluation as archive
import test_supplement_candidates as candidate_fixtures
from test_attachment_readers import docx, para, cell
import test_content_inventory as inventory_fixtures

batch, write, pin = archive.batch, archive.write, archive.pin
evaluation = archive.evaluation
DEFAULT_RULES = dict(schema_version='numeric-rules/1',version='synthetic-policy-1',
                     frozen_at='2026-11-04T00:00:00+00:00',freeze_scope='Synthetic software fixture, before prediction creation.',
                     author_direct='Decimal_exact',display_rounding=None,aliases=[],numeric_tolerance=None,
                     unit_conversion=False,sd_se_conversion=False,raw_aggregation=False,
                     graph_numeric_evaluation='disabled_pending_actual_human_pre_view_approval',
                     graph_tolerance=None,actual_human_approval=None,scientific_approval_status='pending_H',
                     metrics_status='not_evaluable',reference_status='pending_human',
                     change_rule='Any change requires a new frozen version.')

CONTEXT_IDS = dict(experiment_id='opaque-experiment-001',shared_control_id='opaque-control-001',stratum='opaque-stratum-001')
CONTEXT_TEXT = 'Experiment E-one contains Control. Shared control C-one belongs to E-one. Stratum S-one is the 0-10 cm soil stratum.'


def atom(value=None):
    return dict(state='known' if value is not None else 'unknown',value=value)


class ReferenceEvaluationTests(unittest.TestCase):
    setUp=archive.PredictionFreezeTests.setUp
    init=archive.PredictionFreezeTests.init
    claim=archive.PredictionFreezeTests.claim
    result=archive.PredictionFreezeTests.result
    record=archive.PredictionFreezeTests.record
    freeze=archive.PredictionFreezeTests.freeze

    def source_fixture(self, declaration_change=None, absent=False, rules=None,protocol_change=None):
        import review_decisions as reviews
        import reviewed_dataset
        from types import SimpleNamespace
        case=SimpleNamespace(root=self.root/'source-case');case.root.mkdir()
        body=para('Synthetic table: means ± SD; Control; final; mg/kg; response; analysed n=3 plots per group.')
        body+='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell('10±2a; n=3')+'</w:tr></w:tbl>'
        body+=para(CONTEXT_TEXT)
        registry=inventory_fixtures.ContentInventoryTests.registered(case,docx(body),'docx')
        inv=candidate_fixtures.inventory.inventory(registry,case.root/'inventory',content_version='1.1')
        readings=candidate_fixtures.readers.read_contents(inv,case.root/'readings',reading_version='1.1')
        case.path=candidate_fixtures.candidates.init_candidates(readings,case.root/'candidates',candidate_version='1.1')
        case.save=lambda data:write(case.path,data)
        data=candidate_fixtures.CandidateTests.fixture(case)
        c=data['candidates'][0];c.update(value_origin='author_direct',dispersion_kind='SD')
        c['evidence'][1]['quote']='Synthetic table: means ± SD; Control; final; mg/kg; response; analysed n=3 plots per group.'
        c['evidence'].append(dict(copy.deepcopy(c['evidence'][1]),evidence_id='X',ref=dict(kind='docx_block',body_child_index=3),quote=CONTEXT_TEXT,quote_start=0))
        c['fields']['sd']=c['fields'].pop('se');c['fields']['se']=dict(value=None,status='not_reported',reason='Not SE',evidence=[])
        count=dict(value='3',status='reported',reason='Literal analysed count',evidence=['V'],role_evidence=['V'],count_unit='plot',scope='per group',token=dict(text='3',fragments=[dict(evidence_id='V',start=9,end=10)],join_reason=None))
        c['fields'].update(n=copy.deepcopy(count),analysed_n=copy.deepcopy(count))
        case.link=candidate_fixtures.CandidateTests.linkage(case,data)
        candidate_fixtures.candidates.validate_candidates(case.path)
        review=reviews.init_review(case.path,case.link,case.root/'review')
        artifact=reviewed_dataset.materialize_reviewed(review,case.root/'materialized')
        self.assertEqual(reviews.validate_review(review)['events'],[])
        job=self.manifest['jobs'][0];job.update(paper_doi='10.0000/synthetic',task_kind='extraction',requested_artifact_types=['reviewed_dataset'],source_pins=[])
        for asset in batch.load(registry)['assets']:
            name='inputs/source'+str(len(job['source_pins']))+Path(asset['path']).suffix
            shutil.copyfile(registry.parent/asset['path'],self.inputs/name)
            job['source_pins'].append(pin(self.inputs,name,source_role='supplement' if asset['role']=='download' else asset['role']))
        own=next(p for p in job['source_pins'] if p['sha256']==c['document_sha256'])
        proof=dict(source_pin={k:own[k] for k in ('path','sha256','bytes')},document_sha256=c['document_sha256'],ref=copy.deepcopy(c['evidence'][-1]['ref']),quote=CONTEXT_TEXT,quote_start=0)
        binding=dict(binding_id='context-mean',target_content_sha256=data['mappings'][0]['target_content_sha256'],observation_id='O1',study_id='E1',comparison_id='C1',group_id='control',timepoint_id='final',field='mean',components={})
        for component,value in CONTEXT_IDS.items():
            binding['components'][component]=dict(state='known',value=value,source_label=component+' source label',declaration_kind=component.replace('_id','')+'_membership',scope_explanation='Only O1 mean in this invented source.',proof=copy.deepcopy(proof))
        extension=dict(schema_version='canonical-context-bindings/1',context_adapter='candidate-target-context/1',bindings=[binding])
        if declaration_change:declaration_change(extension)
        target=dict(description='Invented source scope')
        if not absent:target['canonical_context_bindings']=extension
        protocol=dict(schema_version='worker-protocol/1',paper_id='paper',paper_doi=job['paper_doi'],version='v1',target=target)
        if protocol_change:protocol_change(protocol)
        write(self.inputs/'protocol.json',protocol)
        job['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        write(self.inputs/'numeric.json',rules or DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json')
        self.init();claim=self.claim();result=self.result(claim);worker=self.run/claim['worker_directory']
        shutil.rmtree(worker/'output');shutil.copytree(artifact.parent,worker/'output')
        result['artifacts']=[pin(worker,name,artifact_type='reviewed_dataset' if name=='output/reviewed.json' else 'supporting_file') for name in batch._files(worker) if name.startswith('output/')]
        result['source_coverage']=[dict(path=p['path'],read_status='read',target_data_presence='unknown') for p in claim['dependency_pins']['source_pins']]
        self.record(claim,result);self.receipt=self.freeze()
        self.case=case;self.source_sha=c['document_sha256'];self.context_proof=proof
        return self.receipt

    def reference_fixture(self, change=None):
        """Expected value/context independently specified from invented source + prior IDs."""
        root=self.root/'reference';root.mkdir()
        shutil.copyfile(Path(self.receipt.path).parent/'protocols.json',root/'protocols.json')
        protocol_sha=self.manifest['jobs'][0]['protocol_pin']['sha256']
        context={k:atom(v) for k,v in dict(paper_id='paper',protocol_sha256=protocol_sha,study_id='E1',group_id='control',timepoint='final',outcome='response',field='mean',**CONTEXT_IDS).items()}
        loc=dict(kind='docx_cell',table=1,row=1,physical_cell=1)
        source=self.context_proof['source_pin'];shutil.copyfile(self.inputs/source['path'],root/'source.docx')
        write(root/'external.json',dict(schema_version='synthetic-reader-record/1',synthetic=True,actor_id='fixture',basis='Invented original source: mean 10, SD 2, analysed n 3. No actual human record.'))
        external=pin(root,'external.json')
        adj=dict(status='not_applicable',method='Synthetic software fixture',external_record_pins=[],limitations=['No actual human review.'])
        record=dict(record_id='R-mean',scope_id='scope-mean',context=context,value_status='known',lexical='10.0',source_reported_label='Control mean',origin='author_direct',role=atom('mean'),plus_minus_role=atom('SD'),unit=atom('mg/kg'),n_assertions=[dict(state='known',tier='analysed_n',lexical='3',counting_unit=atom('plot'),scope=atom('per group'))],source=dict(source_sha256=self.source_sha,locator=loc),annotator_ids=['fixture'],external_record_pins=[external],review_status='reviewed',adjudication=adj,notes=['Independent expected fixture constant; never copied from normalized predictions.'])
        scope=dict(scope_id='scope-mean',paper_id='paper',protocol_sha256=protocol_sha,split='dev',field='mean',reviewed_sources=[dict(source_sha256=self.source_sha,locators=[loc])],missing_materials=[],completeness='enumerated_targets_only',enumerated_contexts=[copy.deepcopy(context)],reviewed_absence_contexts=[],review_status='reviewed',external_record_pins=[external])
        records=dict(schema_version='extraction-reference-records/1',synthetic=True,records=[record],analysis_ready=False)
        manifest=dict(schema_version='extraction-reference/1',synthetic=True,reference_kind='synthetic',created_at=batch.now(),human_gold=False,protocol_index_pin=pin(root,'protocols.json'),source_pins=[pin(root,'source.docx')],record_pins=[],external_record_pins=[external],graph_reference_pins=[],annotators=[dict(annotator_id='fixture',actor_kind='synthetic',external_record_pins=[external],declared_identity='Synthetic fixture only')],record_origin='synthetic_fixture',method=dict(mode='source_first',review_method='Invented source software fixture',input_material_pins=[pin(root,'source.docx'),pin(root,'protocols.json')],prediction_exposure='none_declared',exposure_sequence=[],limitations=['Synthetic only; no independence certificate.']),coverage=[scope],adjudication=adj,review_status='reviewed',files=[],limitations=['No scientific gold.'],analysis_ready=False)
        if change:change(manifest,records)
        write(root/'records.json',records);manifest['record_pins']=[pin(root,'records.json')]
        manifest['files']=batch._pins(root);write(root/'reference.json',manifest)
        return root/'reference.json'

    def evaluate(self,reference=None,name='evaluation'):
        return evaluation.evaluate_predictions(self.receipt,reference,Path(self.receipt.path).parent/'protocols.json',self.root/name)

    def report(self,receipt):
        return batch.load(receipt.path)

    def test_public_source_bound_positive_and_closed_replay(self):
        self.assertTrue(callable(getattr(evaluation,'evaluate_predictions',None)),'public B4B evaluator missing')
        self.source_fixture();before=batch._pins(Path(self.receipt.path).parent)
        reference=self.reference_fixture();result=self.evaluate(reference);report=self.report(result)
        context=batch.load(Path(result.path).parent/'context-view.json')
        mean=next(r for r in context['claims'] if r['field']=='mean')
        self.assertTrue(all(mean['original_context'][k]['state']=='unknown' for k in CONTEXT_IDS))
        self.assertTrue(all(mean['effective_context'][k]['value']==v for k,v in CONTEXT_IDS.items()))
        atomic=next(s for s in report['synthetic_software_evidence']['strata'] if s['partition']=='atomic' and s['field']=='mean')
        for name in ('author_direct_decimal_exact','extraction_precision','extraction_recall'):
            self.assertEqual((atomic['metrics'][name]['numerator'],atomic['metrics'][name]['denominator'],atomic['metrics'][name]['value']),(1,1,1))
        self.assertEqual(report['matching']['paired'],1)
        self.assertEqual(report['family_gates']['status'],'pending')
        self.assertEqual(report['engineering_metrics']['review_required_fraction']['value'],1)
        self.assertTrue(all(s['metrics']['human_review_fraction']['value'] is None for s in report['strata']))
        self.assertTrue(all(m['value'] is None for s in report['strata'] for m in s['metrics'].values()))
        self.assertFalse(report['analysis_ready']);self.assertEqual(before,batch._pins(Path(self.receipt.path).parent))
        self.assertTrue(evaluation.validate_evaluation(result)['validated'])
        moved=self.root/'moved-evaluation';shutil.move(Path(result.path).parent,moved)
        shutil.rmtree(Path(self.receipt.path).parent);shutil.rmtree(self.run);shutil.rmtree(self.inputs);shutil.rmtree(reference.parent);shutil.rmtree(self.case.root)
        moved_receipt=dataclasses.replace(result,path=str(moved/'evaluation.json'))
        self.assertTrue(evaluation.validate_evaluation(moved_receipt)['validated'])

    def test_none_is_valid_pending_and_never_calls_reference_loader(self):
        self.assertTrue(callable(getattr(evaluation,'evaluate_predictions',None)),'public B4B evaluator missing')
        write(self.inputs/'numeric.json',DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json');self.init();self.receipt=self.freeze()
        with patch.object(evaluation,'_load_reference',side_effect=AssertionError('reference loader called for None')):
            receipt=self.evaluate()
        report=self.report(receipt)
        self.assertEqual(report['reference_access']['status'],'not_requested')
        self.assertIsNone(report['reference_access']['first_access_at'])
        self.assertEqual(report['current_slots'][0]['status'],'queued')
        self.assertEqual(report['scientific_status'],'pending_human')
        self.assertIsNone(report['graph_diagnostics']['within_approved_range']['value'])
        self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])

    def test_assisted_synthetic_exposure_is_retained_and_never_human_gold(self):
        self.source_fixture()
        def assisted(manifest,records):
            manifest['method'].update(mode='assisted',prediction_exposure='exposed')
            manifest['method']['exposure_sequence']=[dict(event='Synthetic prediction exposure simulation',at=batch.now(),evidence_pin=manifest['external_record_pins'][0])]
        report=self.report(self.evaluate(self.reference_fixture(assisted)))
        self.assertEqual(report['reference_access']['declaration_exposure']['mode'],'assisted')
        self.assertFalse(report['reference_gate']['eligible_actual_human'])
        self.assertTrue(all(m['value'] is None for s in report['strata'] for m in s['metrics'].values()))

    def test_unknown_graph_provenance_is_valid_but_not_evaluable(self):
        self.source_fixture()
        def graph_unknown(manifest,records):
            point=dict(point_id='synthetic-unknown-image-point',context=copy.deepcopy(records['records'][0]['context']),
                       source_image_pin=None,figure=None,panel=None,x_lexical=None,y_lexical=None,axis_x='unknown',axis_y=None,
                       role=atom(),unit_x=atom(),unit_y=atom(),frozen_rule_document_pin=None,frozen_rule_json_pointer=None,
                       approval_record_pin=None,external_record_pins=[manifest['external_record_pins'][0]],annotator_ids=['fixture'],review_status='unreviewed')
            root=self.root/'reference';write(root/'graph.json',dict(schema_version='graph-reference-points/1',synthetic=True,points=[point],analysis_ready=False))
            manifest['graph_reference_pins']=[pin(root,'graph.json')]
        report=self.report(self.evaluate(self.reference_fixture(graph_unknown)))
        self.assertEqual(report['graph_diagnostics']['status'],'not_evaluable')
        self.assertIsNone(report['graph_diagnostics']['within_approved_range']['value'])
        self.assertIsNone(report['graph_diagnostics']['absolute_error_lexical'])
        self.assertIsNone(report['graph_diagnostics']['statistical_CI'])

    def test_cross_split_overlap_blocks_independence_and_release_without_dropping_slots(self):
        other=copy.deepcopy(self.manifest['jobs'][0]);other.update(job_id='two',paper_id='paper2',split='heldout')
        write(self.inputs/'protocol2.json',dict(schema_version='worker-protocol/1',paper_id='paper2',version='v1',target={'description':'Different synthetic target'}))
        other['protocol_pin']=pin(self.inputs,'protocol2.json',version='v1');self.manifest['jobs'].append(other)
        write(self.inputs/'numeric.json',DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json');self.init();self.receipt=self.freeze()
        report=self.report(self.evaluate())
        self.assertEqual(len(report['current_slots']),2)
        self.assertEqual(report['family_gates']['status'],'blocked')
        self.assertEqual(report['independent_heldout_claim'],'blocked')
        self.assertEqual(report['release_gate']['status'],'blocked')

    def test_declared_family_cross_split_overlap_blocks_even_different_source_bytes(self):
        for component in ('paper_group_id','experiment_family_id'):
            with self.subTest(component=component):
                case=ReferenceEvaluationTests();case.setUp();self.addCleanup(case.doCleanups)
                first=case.manifest['jobs'][0]
                first['family_grouping']=dict(paper_group_id='opaque-group-one',experiment_family_id=None,experiment_family_status='family_unknown',family_review_status='pending',cross_split_no_leakage_certified=False)
                other=copy.deepcopy(first);other.update(job_id='two',paper_id='paper2',split='heldout');other['family_grouping']['paper_group_id']='opaque-group-two'
                for job in (first,other):job['family_grouping'][component]='opaque-declared-shared-id'
                (case.inputs/'inputs/source2.txt').write_text('A different invented source, no shared bytes.')
                other['source_pins']=[pin(case.inputs,'inputs/source2.txt',source_role='article')]
                write(case.inputs/'protocol2.json',dict(schema_version='worker-protocol/1',paper_id='paper2',version='v1',target={'description':'Another synthetic target'}))
                other['protocol_pin']=pin(case.inputs,'protocol2.json',version='v1');case.manifest['jobs'].append(other)
                write(case.inputs/'numeric.json',DEFAULT_RULES);case.manifest['numeric_rules_pin']=pin(case.inputs,'numeric.json');case.init();case.receipt=case.freeze()
                report=case.report(case.evaluate())
                self.assertEqual(report['family_gates']['status'],'blocked')
                self.assertEqual(report['release_gate']['status'],'blocked')
                self.assertEqual(report['family_gates']['cross_split_source_overlap'],[])
                self.assertEqual(len(report['current_slots']),2)
                self.assertFalse(report['family_gates']['independence_certified'])

    def test_context_only_source_locator_is_not_numeric_field_proof(self):
        self.source_fixture()
        def context_locator(manifest,records):
            loc=dict(kind='docx_block',body_child_index=3)
            records['records'][0]['source']['locator']=loc
            manifest['coverage'][0]['reviewed_sources'][0]['locators'].append(loc)
        report=self.report(self.evaluate(self.reference_fixture(context_locator)))
        atomic=next(s for s in report['synthetic_software_evidence']['strata'] if s['partition']=='atomic')
        self.assertEqual(atomic['metrics']['source_correct']['denominator'],1)
        self.assertEqual(atomic['metrics']['source_correct']['numerator'],0)
        self.assertEqual(atomic['metrics']['extraction_precision']['numerator'],0)

    def test_public_invalid_declarations_reject_before_reference_or_none(self):
        mutations=[
            ('version',lambda x:x.update(schema_version='canonical-context-bindings/99')),
            ('duplicate',lambda x:x['bindings'].append(copy.deepcopy(x['bindings'][0]))),
            ('target',lambda x:x['bindings'][0].update(target_content_sha256='0'*64)),
            ('offset',lambda x:x['bindings'][0]['components']['experiment_id']['proof'].update(quote_start=1)),
            ('quote',lambda x:x['bindings'][0]['components']['shared_control_id']['proof'].update(quote='Invented absent quote')),
            ('source',lambda x:x['bindings'][0]['components']['stratum']['proof']['source_pin'].update(sha256='0'*64)),
            ('NA',lambda x:x['bindings'][0]['components']['stratum'].update(state='not_applicable',value=None,source_label=None,declaration_kind='explicit_not_applicable',proof=None)),
        ]
        for name,mutation in mutations:
            with self.subTest(name=name):
                case=ReferenceEvaluationTests();case.setUp();self.addCleanup(case.doCleanups)
                case.source_fixture(mutation)
                with patch.object(evaluation,'_load_reference',side_effect=AssertionError('invalid declaration reached reference')):
                    with self.assertRaises(ValueError):case.evaluate()
                self.assertFalse((case.root/'evaluation').exists())

    def test_public_legacy_absence_and_other_field_do_not_complete_context(self):
        for name,options in [('absent',dict(absent=True)),('other-field',dict(declaration_change=lambda x:x['bindings'][0].update(field='sd')))]:
            with self.subTest(name=name):
                case=ReferenceEvaluationTests();case.setUp();self.addCleanup(case.doCleanups)
                case.source_fixture(**options);report=case.report(case.evaluate(case.reference_fixture()))
                self.assertEqual(report['matching']['paired'],0)
                atomic=next(s for s in report['synthetic_software_evidence']['strata'] if s['partition']=='atomic')
                self.assertEqual(atomic['metrics']['extraction_recall']['denominator'],1)
                self.assertEqual(atomic['metrics']['extraction_recall']['numerator'],0)
                view=batch.load(case.root/'evaluation/context-view.json');mean=next(r for r in view['claims'] if r['field']=='mean')
                self.assertTrue(all(mean['effective_context'][k]['state']=='unknown' for k in CONTEXT_IDS))

    def test_unused_fallback_context_declaration_rejects_instead_of_silent_ignore(self):
        def conflicting_locations(protocol):
            protocol['target_frozen_from_manifest']=dict(description='Frozen primary target')
            protocol['target_canonical_json_sha256']=batch.fingerprint(protocol['target_frozen_from_manifest'])
        self.source_fixture(protocol_change=conflicting_locations)
        with patch.object(evaluation,'_load_reference',side_effect=AssertionError('wrong context location reached reference')):
            with self.assertRaises(ValueError):self.evaluate()

    def test_primary_frozen_target_location_has_source_bound_context(self):
        def primary(protocol):
            protocol['target_frozen_from_manifest']=protocol.pop('target')
            protocol['target_canonical_json_sha256']=batch.fingerprint(protocol['target_frozen_from_manifest'])
        self.source_fixture(protocol_change=primary)
        receipt=self.evaluate();view=batch.load(Path(receipt.path).parent/'context-view.json')
        mean=next(r for r in view['claims'] if r['field']=='mean')
        self.assertTrue(all(mean['effective_context'][k]['state']=='known' for k in CONTEXT_IDS))
        self.assertTrue(all('/target_frozen_from_manifest/' in p['json_pointer'] for p in mean['component_declaration_pointers'].values()))

    def test_queued_retry_keeps_known_reference_false_negative_and_history(self):
        self.source_fixture()
        batch.retry_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='Synthetic queued retry without replacement prediction')
        self.receipt=self.freeze('queued-prediction')
        report=self.report(self.evaluate(self.reference_fixture()))
        atomic=next(s for s in report['synthetic_software_evidence']['strata'] if s['partition']=='atomic')
        self.assertEqual((atomic['metrics']['extraction_recall']['numerator'],atomic['metrics']['extraction_recall']['denominator']),(0,1))
        self.assertEqual(atomic['metrics']['author_direct_decimal_exact']['denominator'],0)
        self.assertEqual(report['current_slots'][0]['status'],'queued')
        self.assertEqual(len(report['history']['attempts']),1)

    def test_rules_tamper_and_requested_path_fail_before_reference_and_publication(self):
        for name,rules in [('legacy',dict(schema_version='numeric/1',synthetic=True)),('tolerance',dict(DEFAULT_RULES,numeric_tolerance='0.1')),('graph',dict(DEFAULT_RULES,graph_tolerance='0.5'))]:
            with self.subTest(name=name):
                case=ReferenceEvaluationTests();case.setUp();self.addCleanup(case.doCleanups)
                write(case.inputs/'numeric.json',rules);case.manifest['numeric_rules_pin']=pin(case.inputs,'numeric.json');case.init();case.receipt=case.freeze()
                with patch.object(evaluation,'_load_reference',side_effect=AssertionError('unsupported rules reached reference')):
                    with self.assertRaises(ValueError):case.evaluate()
                self.assertFalse((case.root/'evaluation').exists())
        write(self.inputs/'numeric.json',DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json');self.init();self.receipt=self.freeze()
        with self.assertRaisesRegex(ValueError,'reference'):self.evaluate(self.root/'missing-reference.json')
        with self.assertRaises(ValueError):self.evaluate(name='prediction/inside')
        bad=dataclasses.replace(self.receipt,sha256='0'*64)
        with patch.object(evaluation,'_load_reference',side_effect=AssertionError('tamper reached reference')):
            with self.assertRaises(ValueError):evaluation.evaluate_predictions(bad,None,Path(bad.path).parent/'protocols.json',self.root/'bad')
        self.assertFalse((self.root/'bad').exists())

    def test_reference_strict_closure_ai_only_empty_and_overlap(self):
        self.source_fixture()
        reference=self.reference_fixture();raw=reference.read_bytes();record_path=reference.parent/'records.json';records_raw=record_path.read_bytes()
        mutations=[lambda m:m.update(extra=True),lambda m:m.update(schema_version='annotation-template/1'),lambda m:m.update(human_gold=True),lambda m:m['coverage'].append(copy.deepcopy(m['coverage'][0])),lambda m:m['annotators'][0].update(actor_kind='human')]
        for index,mutate in enumerate(mutations):
            manifest=json.loads(raw);mutate(manifest);write(reference,manifest)
            with self.subTest(index=index):
                with self.assertRaises(ValueError):self.evaluate(reference,'bad-reference-'+str(index))
        reference.write_bytes(raw)
        for index,change in enumerate((lambda r:r.update(lexical='NaN'),lambda r:r.update(value_status='missing',lexical=None),lambda r:r['n_assertions'][0].update(lexical='3.5'))):
            records=json.loads(records_raw);change(records['records'][0]);write(record_path,records)
            manifest=json.loads(raw);manifest['record_pins']=[pin(reference.parent,'records.json')];manifest['files']=[pin(reference.parent,p['path']) for p in manifest['files']];write(reference,manifest)
            with self.subTest(record_change=index):
                with self.assertRaises(ValueError):self.evaluate(reference,'bad-record-'+str(index))
        record_path.write_bytes(records_raw);reference.write_bytes(raw)
        report=self.report(self.evaluate(reference,'valid-reference'))
        self.assertEqual(report['matching']['paired'],1)
        manifest=json.loads(raw);records=json.loads(records_raw);records['records']=[];write(record_path,records)
        manifest['record_pins']=[pin(reference.parent,'records.json')];manifest['files']=[pin(reference.parent,p['path']) for p in manifest['files']];write(reference,manifest)
        report=self.report(self.evaluate(reference,'empty-reference'))
        self.assertTrue(all(m['value'] is None for s in report['synthetic_software_evidence']['strata'] for m in s['metrics'].values()))

    def test_cli_pending_errors_and_report_integrity(self):
        write(self.inputs/'numeric.json',DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json');self.init();self.receipt=self.freeze()
        command=[sys.executable,'-B','-S','-I',str(archive.ROOT/'benchmarks/evaluate_extraction.py'),'evaluate','--predictions',self.receipt.path,'--predictions-sha256',self.receipt.sha256,'--protocol',str(Path(self.receipt.path).parent/'protocols.json')]
        out=self.root/'cli-report';run=subprocess.run(command+['--out',str(out)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr);receipt=evaluation.EvaluationReceipt(**json.loads(run.stdout))
        self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])
        run=subprocess.run(command+['--out',str(self.root/'invalid-cli'),'--reference',str(self.root/'missing')],capture_output=True,text=True)
        self.assertEqual(run.returncode,2);self.assertFalse(json.loads(run.stderr)['validated']);self.assertFalse((self.root/'invalid-cli').exists())
        view=out/'context-view.json';view.write_text('{}')
        with self.assertRaises(ValueError):evaluation.validate_evaluation(receipt)

    def test_rehashed_report_unknown_nested_properties_and_unowned_files_fail(self):
        write(self.inputs/'numeric.json',DEFAULT_RULES);self.manifest['numeric_rules_pin']=pin(self.inputs,'numeric.json');self.init();self.receipt=self.freeze()
        receipt=self.evaluate();path=Path(receipt.path);raw=path.read_bytes()
        for name in ('runtime','unowned'):
            report=json.loads(raw)
            if name=='runtime':report['evaluator_runtime']['unapproved_option']=True
            else:
                (path.parent/'unowned.txt').write_text('Unowned report material')
                report['files'].append(pin(path.parent,'unowned.txt'))
            write(path,report)
            forged=evaluation.EvaluationReceipt(str(path),batch.digest(path),path.stat().st_size)
            with self.subTest(name=name):
                with self.assertRaises(ValueError):evaluation.validate_evaluation(forged)
            if name=='unowned':(path.parent/'unowned.txt').unlink()
        path.write_bytes(raw)
        self.assertTrue(evaluation.validate_evaluation(receipt)['validated'])


if __name__=='__main__':unittest.main()
