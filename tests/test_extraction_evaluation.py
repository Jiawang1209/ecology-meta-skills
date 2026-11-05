"""B4A synthetic software evidence only; no reference labels or scientific scores."""
import copy
import dataclasses
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_batch_jobs as fixtures
import test_batch_collection as collection_fixtures

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'benchmarks'))
try:
    import evaluate_extraction as evaluation
except ImportError:
    evaluation = None
batch, write, pin = fixtures.batch, fixtures.write, fixtures.pin


class PredictionFreezeTests(unittest.TestCase):
    setUp = fixtures.BatchJobsTests.setUp
    init = fixtures.BatchJobsTests.init
    claim = fixtures.BatchJobsTests.claim
    result = fixtures.BatchJobsTests.result
    record = fixtures.BatchJobsTests.record
    legacy_fixture = collection_fixtures.CollectionTests.legacy_fixture

    def freeze(self, name='prediction'):
        self.assertIsNotNone(evaluation, 'B4A prediction freeze implementation missing')
        return evaluation.freeze_predictions(self.run, self.root/name)

    def read(self, name='prediction-fields.json', receipt=None):
        return batch.load(Path((receipt or self.receipt).path).parent/name)

    def repin(self, name):
        root=Path(self.receipt.path).parent
        data=batch.load(root/'predictions.json')
        data['files']=[pin(root,p['path']) if p['path']==name else p for p in data['files']]
        write(root/'predictions.json',data)
        return evaluation.PredictionReceipt(str(root/'predictions.json'),batch.digest(root/'predictions.json'),(root/'predictions.json').stat().st_size)

    def legacy_return(self, roots, registries):
        """Use only generated fixture packages, with explicit typed root selection."""
        original=self.manifest['jobs'][0]
        original.update(paper_doi='10.0000/synthetic',task_kind='extraction',requested_artifact_types=[roots[0][1]],source_pins=[])
        seen=set()
        for registry in registries:
            for asset in batch.load(registry)['assets']:
                if asset['sha256'] in seen:continue
                seen.add(asset['sha256']);name='inputs/legacy'+str(len(seen))+Path(asset['path']).suffix
                shutil.copyfile(registry.parent/asset['path'],self.inputs/name)
                original['source_pins'].append(pin(self.inputs,name,source_role=asset['role']))
        protocol=batch.load(self.inputs/'protocol.json');protocol['paper_doi']=original['paper_doi']
        write(self.inputs/'protocol.json',protocol);original['protocol_pin']=pin(self.inputs,'protocol.json',version='v1')
        self.init();claim=self.claim();result=self.result(claim);worker=self.run/claim['worker_directory']
        shutil.rmtree(worker/'output');types={}
        for index,(artifact,kind) in enumerate(roots):
            label='output/root'+str(index)
            shutil.copytree(artifact.parent,worker/label)
            types[label+'/'+artifact.name]=kind
        result['artifacts']=[pin(worker,name,artifact_type=types.get(name,'supporting_file')) for name in batch._files(worker) if name.startswith('output/')]
        result['source_coverage']=[dict(path=p['path'],read_status='read',target_data_presence='unknown') for p in claim['dependency_pins']['source_pins']]
        self.record(claim,result)
        return claim

    def test_direct_two_job_receipt_closed_history_protocols_and_retry_gap(self):
        self.assertIsNotNone(evaluation,'B4A prediction freeze implementation missing')
        other=copy.deepcopy(self.manifest['jobs'][0]);other['job_id']='two';self.manifest['jobs'].append(other)
        self.init();c=self.claim();self.record(c,self.result(c))
        batch.retry_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='synthetic retry')
        self.receipt=self.freeze();root=Path(self.receipt.path).parent
        self.assertTrue(Path(self.receipt.path).is_absolute())
        self.assertEqual(self.receipt.sha256,batch.digest(self.receipt.path))
        self.assertEqual(self.receipt.bytes,Path(self.receipt.path).stat().st_size)
        report=evaluation.validate_predictions(self.receipt)
        self.assertTrue(report['validated']);self.assertFalse(report['analysis_ready'])
        self.assertEqual(len(report['current_slots']),2)
        self.assertTrue(all(s['attempt_id'] is None for s in report['current_slots']))
        self.assertEqual(len(report['history']['attempts']),1)
        self.assertEqual(report['fieldview']['counts']['selected_claims'],0)
        self.assertTrue(report['runtime_requirements']['current_interpreter']['available'])
        self.assertEqual(report['runtime_requirements']['current_interpreter']['sha256'],batch.digest(Path(sys.executable).resolve()))
        self.assertTrue(all('available' in reader and 'matches_frozen_pin' in reader for reader in report['runtime_requirements']['current_external_readers']))
        self.assertEqual(self.read('protocols.json')['schema_version'],'evaluation-protocols/1')
        self.assertEqual(len(self.read('protocols.json')['revisions']),2)
        self.assertEqual(batch._pins(self.run),batch._pins(root/'run'))
        with self.assertRaises(ValueError):evaluation.validate_predictions(dataclasses.replace(self.receipt,sha256='0'*64))
        with self.assertRaises(ValueError):evaluation.validate_predictions(dataclasses.replace(self.receipt,bytes=self.receipt.bytes+1))
        with self.assertRaises(ValueError):evaluation.validate_predictions(self.receipt.path)

    def test_active_lock_existing_output_and_copy_race_never_publish(self):
        self.init();c=self.claim()
        with self.assertRaises(ValueError):self.freeze()
        self.assertFalse((self.root/'prediction').exists())
        batch.recover_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='synthetic stop')
        (self.run/'.writer.lock').write_text('other owner')
        with self.assertRaises(ValueError):self.freeze()
        (self.run/'.writer.lock').unlink()
        self.receipt=self.freeze()
        with self.assertRaises(ValueError):self.freeze()
        original=shutil.copytree
        def race(src,dst,*args,**kwargs):
            result=original(src,dst,*args,**kwargs)
            if Path(src)==self.run:write(self.run/'head.json',dict(generation=999,event_sha256='0'*64))
            return result
        with patch.object(shutil,'copytree',side_effect=race):
            with self.assertRaises(ValueError):self.freeze('raced')
        self.assertFalse((self.root/'raced').exists())

    def test_derived_repin_strict_json_and_closed_member_guards(self):
        self.init();self.receipt=self.freeze();root=Path(self.receipt.path).parent
        field=root/'prediction-fields.json';raw=field.read_bytes()
        data=batch.load(field);data['counts']['selected_claims']=999;write(field,data)
        forged=self.repin('prediction-fields.json')
        with self.assertRaisesRegex(ValueError,'[Dd]erived'):evaluation.validate_predictions(forged)
        field.write_bytes(raw);self.receipt=self.repin('prediction-fields.json')
        manifest=root/'predictions.json';body=manifest.read_bytes()
        for value in (b'{"schema_version":"predictions/1","schema_version":"predictions/1"}', b'{"bad":NaN}', b'{"bad":1e999}'):
            manifest.write_bytes(value)
            receipt=evaluation.PredictionReceipt(str(manifest),batch.digest(manifest),manifest.stat().st_size)
            with self.subTest(value=value):
                with self.assertRaises(ValueError):evaluation.validate_predictions(receipt)
        manifest.write_bytes(body)
        for change in ('extra','missing','symlink','unknown','duplicate','case'):
            with self.subTest(change=change):
                if change=='extra':(root/'extra').write_text('extra')
                elif change=='missing':field.unlink()
                elif change=='symlink':field.unlink();field.symlink_to(root/'protocols.json')
                else:
                    data=json.loads(body)
                    if change=='unknown':data['schema_version']='predictions/99'
                    elif change=='duplicate':data['files'].append(copy.deepcopy(data['files'][0]))
                    else:data['files'].append(dict(data['files'][0],path=data['files'][0]['path'].upper()))
                    write(manifest,data)
                receipt=evaluation.PredictionReceipt(str(manifest),batch.digest(manifest),manifest.stat().st_size)
                with self.assertRaises(ValueError):evaluation.validate_predictions(receipt)
                (root/'extra').unlink(missing_ok=True)
                if field.is_symlink():field.unlink()
                field.write_bytes(raw);manifest.write_bytes(body)

    def test_changed_source_runtime_identity_rules_protocol_and_old_history_rejected(self):
        self.init();c=self.claim();self.record(c,self.result(c))
        replacement=copy.deepcopy(self.manifest['jobs'][0]);replacement['revision']=2
        batch.revise_job(self.run,'one',replacement,batch.summarize_run(self.run)['head'],input_root=self.inputs,reason='synthetic revised')
        targets=['jobs/one/revisions/1/inputs/source.txt','runtime.json','dependencies/numeric-rules.json','jobs/one/revisions/1/protocol.json','history/00000000.json',str(Path(c['result_directory'])/'result.json')]
        for i,name in enumerate(targets):
            path=self.run/name;raw=path.read_bytes();path.write_bytes(raw+b'changed')
            with self.subTest(name=name):
                with self.assertRaises(ValueError):self.freeze('bad'+str(i))
                self.assertFalse((self.root/('bad'+str(i))).exists())
            path.write_bytes(raw)
        self.receipt=self.freeze()
        self.assertEqual(len(self.read('protocols.json')['revisions']),2)

    def test_candidate_versions_multi_map_unbound_unknowns_and_legacy_origin(self):
        for version in ('1.0','1.1'):
            artifact,registry=self.legacy_fixture(version)
            data=batch.load(artifact)
            if not data['mappings']:
                # 1.1 fixture intentionally has no mappings.
                pass
            else:
                data['mappings'][0]['status']='linked';data['mappings'][0]['observation_id']='O1'
                second=copy.deepcopy(data['mappings'][0]);second.update(mapping_id='M2',observation_id='O2');data['mappings'].append(second);write(artifact,data)
            self.legacy_return([(artifact,'candidates')],[registry]);self.receipt=self.freeze('prediction-'+version)
            view=self.read();mean=[r for r in view['claims'] if r['field']=='mean' and r['selected']]
            self.assertEqual(len(mean),2 if version=='1.0' else 1)
            self.assertEqual(mean[0]['lexical'],'10')
            self.assertEqual(mean[0]['original_value_status'],'reported')
            self.assertEqual(mean[0]['origin'],'unknown' if version=='1.0' else 'author_direct')
            self.assertEqual(mean[0]['context']['experiment_id']['state'],'unknown')
            self.assertEqual(mean[0]['context']['shared_control_id']['state'],'unknown')
            self.assertFalse(view['counts']['counts_are_independent_samples'])
            if version=='1.1':
                n=next(r for r in view['claims'] if r['field']=='analysed_n')
                self.assertEqual(n['n']['tier'],'analysed_n');self.assertEqual(n['n']['counting_unit'],'plot')
                self.assertEqual(n['n']['scope'],'per group')
            shutil.rmtree(self.run)

    def reviewed_fixture(self, accepted=False):
        import test_reviewed_dataset as f
        case=f.ReviewedDatasetTests('test_only_accepted_fields_and_mapping_apply_preserving_base');case.setUp();self.addCleanup(case.doCleanups)
        if accepted:case.accept();case.accept(mapping=True)
        return case

    def test_reviewed_exact_lineage_alias_unaccepted_human_empty_and_independent_same_value(self):
        import reviewed_dataset
        case=self.reviewed_fixture()
        reviewed=case.materialize();empty=reviewed_dataset.export_reviewed(reviewed,case.root/'empty',mode='human_confirmed')/'reviewed.json'
        self.assertEqual(batch.load(empty.parent/'fields.json')['fields'],[])
        registry=case.root/'registry/supplements.json'
        self.legacy_return([(reviewed,'reviewed_dataset'),(empty,'reviewed_dataset'),(case.path,'candidates')],[registry])
        self.receipt=self.freeze();view=self.read();mean=[r for r in view['claims'] if r['field']=='mean' and r['selected']]
        self.assertEqual(len(mean),1);self.assertEqual(mean[0]['review_state'],'unreviewed')
        self.assertGreater(len(mean[0]['representation_pointers']),2)
        self.assertTrue(any(r['role']=='baseline_input_only' for r in view['representations']))
        self.assertTrue(any(r['role']=='provisional_projection' for r in view['representations']))
        # Same values without a ledger lineage edge remain separate assertions.
        shutil.rmtree(self.run);other=case.root/'independent';shutil.copytree(case.path.parent,other)
        data=batch.load(other/case.path.name);data['candidates'][0]['review']['reason']='independent generated fixture';write(other/case.path.name,data)
        self.legacy_return([(case.path,'candidates'),(other/case.path.name,'candidates')],[registry])
        self.receipt=self.freeze('independent')
        self.assertEqual(len([r for r in self.read()['claims'] if r['field']=='mean' and r['selected']]),2)

    def test_competing_review_heads_are_explicitly_rejected(self):
        case=self.reviewed_fixture();first=case.materialize('first');case.accept();second=case.materialize('second')
        self.legacy_return([(first,'reviewed_dataset'),(second,'reviewed_dataset')],[case.root/'registry/supplements.json'])
        with self.assertRaisesRegex(ValueError,'unsupported_competing_current_review_heads'):self.freeze()
        self.assertFalse((self.root/'prediction').exists())

    def test_correction_bound_map_cannot_escape_through_inner_root_or_old_predecessor(self):
        import test_review_corrections as f
        import reviewed_dataset
        case=f.CorrectionTests('test_corrected_field_cannot_apply_to_a_second_fresh_accepted_mapping');case.setUp();self.addCleanup(case.doCleanups)
        # Reuse the existing synthetic relation builder and its independently validated M2 block.
        case.test_corrected_field_cannot_apply_to_a_second_fresh_accepted_mapping()
        product=case.root/'second-map-product/reviewed.json'
        if not product.exists():product=next(p for p in (case.root/'second-map-product').glob('*.json') if 'reviewed_version' in batch.load(p) and 'artifact_kind' in batch.load(p))
        self.legacy_return([(product,'reviewed_dataset'),(case.new_candidate,'candidates'),(case.old_candidate,'candidates')],[case.root/'v1/registry/supplements.json',case.root/'v2/registry/supplements.json'])
        self.receipt=self.freeze();rows=self.read()['claims']
        new=[r for r in rows if r['original_id']=='B' and r['field']=='mean']
        self.assertEqual([r['mapping_scope']['mapping_id'] for r in new if r['selected']],['M'])
        other=next(r for r in new if r['mapping_scope']['mapping_id']=='M2')
        self.assertFalse(other['selected']);self.assertEqual(other['selection_reason'],'correction_mapping_out_of_scope')
        self.assertEqual(other['application_state'],'blocked');self.assertTrue(other['blocked_reasons'])
        old=[r for r in rows if r['original_id']=='A' and r['field']=='mean' and r['mapping_scope']['mapping_id']=='M']
        self.assertTrue(old);self.assertTrue(all(not r['selected'] for r in old))
        self.assertTrue(any(r['original_id']=='A' and r['field']=='se' and r['selected'] for r in rows))

    def test_notes_are_ai_claims_raw_not_predictions_unknowns_not_invented(self):
        import test_file_readings as f
        import file_readings as reading
        import batch_hostworker as host
        f.FileReadingsTests.prepare(self,{'source.txt':b'Synthetic 10\n'});raw=f.FileReadingsTests.raw(self)
        note=dict(note_id='N',context=dict(paper_id='paper',study='free text',group=None,timepoint=None,outcome=None,stratum=None),field='central',origin='source_reported',value_status='source_lexical',lexical='10',evidence=dict(source_sha256=self.c['dependency_pins']['source_pins'][0]['sha256'],locator=dict(kind='txt_line',line=1),quote='Synthetic 10',quote_span=[0,12],token_span=[10,12]),role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),questions=['identity and role unknown'],review=dict(reading.AI_REVIEW),analysis_ready=False)
        cov=[dict(source_sha256=note['evidence']['source_sha256'],searched_locators=[note['evidence']['locator']],target_scope='synthetic',gaps=['unknown'],questions=['identity?'])]
        notes=reading.write_semantic_notes(raw,[note],cov,self.worker/'output/semantic-notes.json')
        self.record(self.c,host.finalize_return(self.run,'one',notes));self.receipt=self.freeze();view=self.read()
        self.assertEqual(len(view['claims']),1);row=view['claims'][0]
        self.assertEqual(row['origin'],'unknown');self.assertEqual(row['original_origin'],'source_reported')
        self.assertEqual(row['context']['study_id']['state'],'unknown');self.assertIsNone(row['n']['lexical'])
        self.assertEqual(row['context_assertions'],note['context']);self.assertEqual(row['questions'],note['questions'])
        self.assertTrue(any(r['role']=='physical_reading_only' for r in view['representations']))

    def test_true_move_offline_frozen_isolated_cli_receipt_and_no_original_mutation(self):
        import test_review_corrections as correction_fixtures
        case=self.reviewed_fixture(accepted=True);artifact=case.materialize()
        self.legacy_return([(artifact,'reviewed_dataset')],[case.root/'registry/supplements.json']);before=batch._pins(self.run)
        self.receipt=self.freeze();root=Path(self.receipt.path).parent;frozen=batch._pins(root)
        self.assertEqual(before,batch._pins(self.run))
        original_cli=ROOT/'benchmarks/evaluate_extraction.py'
        missing_sha=subprocess.run([sys.executable,'-B',str(original_cli),'validate','--predictions',self.receipt.path],capture_output=True,text=True)
        self.assertEqual(missing_sha.returncode,2)
        shutil.rmtree(self.inputs);shutil.rmtree(self.run);shutil.rmtree(case.root);moved=self.root/'moved';shutil.move(root,moved)
        receipt=dataclasses.replace(self.receipt,path=str(moved/'predictions.json'))
        with patch('socket.socket',side_effect=AssertionError('offline')):self.assertTrue(evaluation.validate_predictions(receipt)['validated'])
        command=[sys.executable,'-B','-S','-I',str(moved/'toolchain/evaluate_extraction.py'),'validate','--predictions',receipt.path,'--predictions-sha256',receipt.sha256]
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(json.loads(result.stdout)['validated'])
        self.assertEqual(frozen,batch._pins(moved))
        guard=correction_fixtures.offline_guard([self.root,case.root],[moved])
        wrapper=("import subprocess\n_real_run=subprocess.run\n_child_guard="+repr(guard)+"\n"
                 "def _guarded_run(args,*a,**kw):\n"
                 " if isinstance(args,(list,tuple)) and '-c' in args:\n"
                 "  args=list(args);i=args.index('-c')+1;args[i]=_child_guard+args[i]\n"
                 " return _real_run(args,*a,**kw)\n"
                 "subprocess.run=_guarded_run\n")
        code=guard+wrapper+"import runpy;sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__')"
        result=subprocess.run([sys.executable,'-B','-S','-I','-c',code,*command[4:]],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(frozen,batch._pins(moved))
        if os.environ.get('B4A_EVIDENCE_DIR'):
            evidence=Path(os.environ['B4A_EVIDENCE_DIR']);evidence.mkdir(parents=True,exist_ok=True)
            batch._write(evidence/'move-filepins.json',dict(synthetic=True,original_run_before=before,bundle_before=frozen,bundle_after=batch._pins(moved),original_roots_unavailable=True,offline_instrumentation_includes_validator_children=True,instrumentation_is_OS_sandbox=False,cli_flags=['-B','-S','-I']))

    def test_projection_paths_mapping_metadata_count_tiers_and_unknown_units(self):
        case=self.reviewed_fixture(accepted=True);artifact=case.materialize()
        self.legacy_return([(artifact,'reviewed_dataset')],[case.root/'registry/supplements.json']);self.receipt=self.freeze()
        view=self.read();mean=next(r for r in view['claims'] if r['field']=='mean')
        paths=[p['artifact_pin']['path'] for p in mean['representation_pointers']]
        self.assertTrue(any(p.endswith('coverage.json') for p in paths))
        self.assertTrue(any(p.endswith('extraction.provisional.json') for p in paths))
        self.assertTrue(any(p.endswith('lineage.json') for p in paths))
        self.assertTrue(any(r['role']=='candidate_mapping' for r in view['representations']))
        self.assertEqual(set(mean['count_assertions']),{'n','design_n','sampled_n','analysed_n'})
        self.assertIsNone(mean['count_assertions']['analysed_n']['lexical'])
        self.assertEqual(mean['statistical_role']['value'],'mean')
        self.assertEqual(mean['origin'],'unknown')

    def test_strict_public_rejection_of_malformed_and_foreign_validator_code(self):
        self.init();self.receipt=self.freeze();root=Path(self.receipt.path).parent
        manifest=root/'predictions.json';body=manifest.read_bytes();data=json.loads(body);data['files']=[None];write(manifest,data)
        receipt=evaluation.PredictionReceipt(str(manifest),batch.digest(manifest),manifest.stat().st_size)
        with self.assertRaises(ValueError):evaluation.validate_predictions(receipt)
        manifest.write_bytes(body)
        module=root/'run/runtime/skill/scripts/extraction.py';module.write_bytes(module.read_bytes()+b'\nraise RuntimeError("foreign code must never execute")\n')
        receipt=self.repin(module.relative_to(root).as_posix())
        with patch.object(batch,'_validated_state',side_effect=AssertionError('must reject before replay')):
            with self.assertRaises(ValueError):evaluation.validate_predictions(receipt)

    def test_case_colliding_directory_prefixes_and_invalid_receipt_shapes_fail_closed(self):
        self.init();self.receipt=self.freeze();root=Path(self.receipt.path).parent
        data=batch.load(root/'predictions.json')
        data['files'].extend([dict(path='case/a',sha256='0'*64,bytes=0),dict(path='CASE/b',sha256='0'*64,bytes=0)])
        write(root/'predictions.json',data)
        receipt=evaluation.PredictionReceipt(str(root/'predictions.json'),batch.digest(root/'predictions.json'),(root/'predictions.json').stat().st_size)
        with self.assertRaisesRegex(ValueError,'[Cc]ase'):evaluation.validate_predictions(receipt)
        with self.assertRaises(ValueError):evaluation.validate_predictions(evaluation.PredictionReceipt(None,'0'*64,0))
        with self.assertRaises(ValueError):evaluation.freeze_predictions(dict(validated=True,path=str(self.run)),self.root/'flag')

    def test_review_lineage_cannot_spoof_another_original_candidate_sha(self):
        import review_decisions as reviews
        case=self.reviewed_fixture();data=batch.load(case.review)
        data['inputs']['candidate']['original_sha256']='0'*64
        data['input_fingerprint']=reviews.canonical_sha256(data['inputs'])
        data['head_sha256']=reviews.initial_head(data['input_fingerprint'])
        write(case.review,data)
        self.assertTrue(reviews.validate_review(case.review)['inputs_verified'])
        artifact=case.materialize()
        self.legacy_return([(artifact,'reviewed_dataset')],[case.root/'registry/supplements.json'])
        with self.assertRaisesRegex(ValueError,'[Ll]ineage'):self.freeze()
        self.assertFalse((self.root/'prediction').exists())

    def test_unknown_historical_typed_version_rejected_after_consistent_repin(self):
        artifact,registry=self.legacy_fixture('1.0')
        c=self.legacy_return([(artifact,'candidates')],[registry])
        batch.retry_job(self.run,'one',batch.summarize_run(self.run)['head'],reason='synthetic retry before freeze')
        # Rehash the entire test history so pin failure cannot substitute for
        # exercising the historical typed validator. This is never a real run.
        for base in (self.run/c['worker_directory'],self.run/c['result_directory']/'artifacts'):
            path=base/'output/root0'/artifact.name;data=batch.load(path);data['candidate_version']='99';write(path,data)
        result_path=self.run/c['result_directory']/'result.json';result=batch.load(result_path)
        result['artifacts']=[pin(result_path.parent/'artifacts',p['path'],artifact_type=p['artifact_type']) for p in result['artifacts']]
        write(result_path,result)
        parent=None
        for event_path in sorted((self.run/'history').glob('*.json')):
            event=batch.load(event_path);event['parent_event_sha256']=parent
            event['pins']=[dict(p,**pin(self.run,p['path'])) for p in event['pins']]
            write(event_path,event);parent=batch.digest(event_path)
        head=batch.load(self.run/'head.json');head['event_sha256']=parent;write(self.run/'head.json',head)
        with self.assertRaisesRegex(ValueError,'[Tt]yped artifact replay'):self.freeze()
        self.assertFalse((self.root/'prediction').exists())

    def test_heterogeneous_protocol_index_retains_split_overlap_and_family_unknown(self):
        other=copy.deepcopy(self.manifest['jobs'][0]);other.update(job_id='two',paper_id='paper2',split='heldout')
        write(self.inputs/'protocol2.json',dict(schema_version='worker-protocol/1',paper_id='paper2',version='other',target={'description':'different synthetic scope'}))
        other['protocol_pin']=pin(self.inputs,'protocol2.json',version='other');self.manifest['jobs'].append(other)
        self.init();self.receipt=self.freeze();index=self.read('protocols.json')
        self.assertEqual(len({r['protocol_pin']['sha256'] for r in index['revisions']}),2)
        self.assertEqual({r['split'] for r in index['revisions']},{'dev','heldout'})
        self.assertTrue(all(r['family_grouping'] is None for r in index['revisions']))
        self.assertEqual(index['cross_split_source_overlap'][0]['job_ids'],['one','two'])
        self.assertEqual(index['scientific_gates'],self.manifest['scientific_gates'])

    def test_every_terminal_gap_rejection_and_recovery_survives_freeze(self):
        self.manifest['jobs']=[dict(copy.deepcopy(self.manifest['jobs'][0]),job_id=name) for name in ('ok','partial','failed','needs','excluded','queued')]
        gap=dict(material_id='unavailable',acquisition_status='not_accessible',target_relevance='required',read_status='unread',pin=None,failure='synthetic unavailable material')
        self.manifest['jobs'][-1]['materials']=[gap]
        self.init()
        for name,status in [('ok','succeeded'),('partial','partial'),('failed','failed'),('needs','needs_input'),('excluded','excluded')]:
            c=self.claim(name);r=self.result(c,status,None if status=='succeeded' else 'synthetic '+status)
            if status=='failed':
                r.update(process_status='failed',artifacts=[]);shutil.rmtree(self.run/c['worker_directory']/'output')
            if status=='excluded':r['exclusion_decision']=dict(reason='synthetic exclusion',protocol_sha256=c['dependency_pins']['protocol_pin']['sha256'],locator='target.description')
            self.record(c,r)
        c=self.claim('queued');bad=self.result(c);bad['claim_identity']['token']='wrong'
        with self.assertRaises(ValueError):self.record(c,bad)
        batch.recover_job(self.run,'queued',batch.summarize_run(self.run)['head'],reason='synthetic interrupted producer')
        self.receipt=self.freeze();report=evaluation.validate_predictions(self.receipt)
        self.assertEqual([row['status'] for row in report['current_slots']],['succeeded','partial','failed','needs_input','excluded','queued'])
        self.assertEqual(len(report['history']['attempts']),6)
        self.assertIn('rejected',{event['kind'] for event in report['history']['events']})
        self.assertIn('recovered',{row['status'] for row in report['history']['attempts']})
        queued=next(row for row in report['protocol_index']['revisions'] if row['job_id']=='queued')
        self.assertEqual(queued['missing_materials'],[gap]);self.assertIsNone(queued['family_grouping'])

    def test_prediction_flat_b3_collection_after_true_move(self):
        import batch_collection
        self.init();receipt=self.freeze();frozen=Path(receipt.path).parent
        moved=self.root/'moved-flat';shutil.move(frozen,moved)
        shutil.rmtree(self.run);shutil.rmtree(self.inputs)
        before=batch._pins(moved)
        out=self.root/'flat-collection'
        cli=moved/'toolchain/batch_collection.py'
        result=subprocess.run([sys.executable,'-B','-S',str(cli),'collect',str(moved/'run'),'--out',str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(batch_collection.validate_collection(out)['validated'])
        result=subprocess.run([sys.executable,'-B','-S',str(cli),'validate',str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)['validated'])
        tools={p['path'] for p in batch.load(out/'collection.json')['tool_pins']}
        self.assertNotIn('toolchain/evaluate_extraction.py',tools)
        self.assertIn('toolchain/evaluate_extraction.py',{p['path'] for p in batch.load(moved/'predictions.json')['tool_pins']})
        self.assertEqual(before,batch._pins(moved))

    def test_cli_argument_rejections_are_json_diagnostics(self):
        result=subprocess.run([sys.executable,'-B',str(ROOT/'benchmarks/evaluate_extraction.py'),'validate','--predictions','/nonexistent/predictions.json'],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertFalse(json.loads(result.stderr)['validated'])
        self.assertIn('predictions-sha256',json.loads(result.stderr)['reason'])

    def test_unbound_reviewed_field_keeps_field_decision_without_selecting_failed_maps(self):
        import review_decisions as reviews
        case=self.reviewed_fixture();data=batch.load(case.path)
        data['mappings'][0].update(status='unresolved',observation_id=None)
        write(case.path,data)
        case.review=reviews.init_review(case.path,case.link,case.root/'unresolved-review')
        case.accept();artifact=case.materialize()
        self.legacy_return([(artifact,'reviewed_dataset')],[case.root/'registry/supplements.json'])
        self.receipt=self.freeze();view=self.read();mean=next(r for r in view['claims'] if r['field']=='mean')
        self.assertTrue(mean['selected']);self.assertIsNone(mean['mapping_scope']['mapping_id'])
        self.assertEqual(mean['review_state'],'accepted')
        self.assertEqual(mean['application_state'],'blocked')
        self.assertTrue(mean['blocked_reasons']);self.assertEqual(mean['review_assertions'][0]['mapping_id'],'M')
        self.assertEqual(len([r for r in view['claims'] if r['field']=='mean' and r['selected']]),1)

    def test_same_content_candidate_roots_keep_both_occurrences_and_one_scoped_claim(self):
        artifact,registry=self.legacy_fixture('1.0');other=artifact.parent.parent/'same-content-root'
        shutil.copytree(artifact.parent,other)
        self.assertEqual(batch.digest(artifact),batch.digest(other/artifact.name))
        self.legacy_return([(artifact,'candidates'),(other/artifact.name,'candidates')],[registry])
        self.receipt=self.freeze();view=self.read();mean=[r for r in view['claims'] if r['field']=='mean' and r['selected']]
        self.assertEqual(len(mean),1)
        pointers=mean[0]['representation_pointers']
        self.assertTrue(any('/root0/' in p['artifact_pin']['path'] for p in pointers))
        self.assertTrue(any('/root1/' in p['artifact_pin']['path'] for p in pointers))
        self.assertTrue(any(p['role']=='duplicate_root_reference' for p in pointers))
        self.assertEqual(view['counts']['duplicate_root_references'],1)

    def test_malformed_runtime_shapes_fail_before_replay_with_cli_json(self):
        self.run.mkdir()
        invalid=[
            {'skill':{'module_pins':[{'path':1}]}},
            [],
            {'skill':None},
            {'skill':{'module_pins':None}},
            {'skill':{'module_pins':[None]}},
            {'skill':{'module_pins':[{'path':'../bad.py','sha256':'0'*64,'bytes':0}]}},
            {'skill':{'module_pins':[{'path':'runtime/skill/scripts/bad.py','sha256':None,'bytes':0}]}},
        ]
        for i,data in enumerate(invalid):
            with self.subTest(index=i):
                write(self.run/'runtime.json',data)
                with patch.object(batch,'_validated_state',side_effect=AssertionError('malformed runtime must fail before replay')):
                    with self.assertRaises(ValueError):self.freeze('invalid-api-'+str(i))
                out=self.root/('invalid-cli-'+str(i))
                result=subprocess.run([sys.executable,'-B',str(ROOT/'benchmarks/evaluate_extraction.py'),'freeze','--run',str(self.run),'--out',str(out)],capture_output=True,text=True)
                self.assertEqual(result.returncode,2,result.stderr)
                self.assertFalse(json.loads(result.stderr)['validated'])
                self.assertNotIn('Traceback',result.stderr);self.assertFalse(out.exists())

    def test_same_content_note_roots_keep_both_occurrences_and_one_claim(self):
        original_record=self.record
        def duplicate_record(claim,result):
            worker=self.run/claim['worker_directory'];output=worker/'output';staging=worker/'note-staging'
            output.rename(staging);output.mkdir();shutil.move(staging,output/'root0');shutil.copytree(output/'root0',output/'root1')
            result['artifacts']=[pin(worker,name,artifact_type='semantic_notes' if name.endswith('/semantic-notes.json') else 'supporting_file') for name in batch._files(worker) if name.startswith('output/')]
            return original_record(claim,result)
        self.record=duplicate_record
        self.test_notes_are_ai_claims_raw_not_predictions_unknowns_not_invented()
        view=self.read();self.assertEqual(len(view['claims']),1)
        row=view['claims'][0];self.assertTrue(row['selected'])
        paths={p['artifact_pin']['path'] for p in row['representation_pointers']}
        self.assertEqual(paths,{root['artifact_pin']['path'] for root in view['current_typed_roots']})
        self.assertTrue(any(p['role']=='duplicate_root_reference' for p in row['representation_pointers']))
        self.assertEqual(view['counts']['duplicate_root_references'],1)
        self.assertTrue(evaluation.validate_predictions(self.receipt)['validated'])

    def test_malformed_legacy_history_is_a_fail_closed_json_rejection(self):
        self.init();write(self.run/'history/00000000.json',[])
        with self.assertRaisesRegex(ValueError,'[Mm]alformed B1') as caught:
            self.freeze('invalid-history-api')
        self.assertIsInstance(caught.exception.__cause__,AttributeError)
        self.assertEqual(caught.exception.detail['stage'],'b1_replay')
        self.assertEqual(caught.exception.detail['exception_class'],'AttributeError')
        out=self.root/'invalid-history-cli'
        result=subprocess.run([sys.executable,'-B',str(ROOT/'benchmarks/evaluate_extraction.py'),'freeze','--run',str(self.run),'--out',str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertFalse(json.loads(result.stderr)['validated'])
        self.assertEqual(json.loads(result.stderr)['detail']['exception_class'],'AttributeError')
        self.assertNotIn('Traceback',result.stderr);self.assertFalse(out.exists())

    def test_new_b4_head_and_sideview_pin_types_are_strict_before_replay(self):
        self.init();self.receipt=self.freeze();path=Path(self.receipt.path);original=path.read_bytes()
        variants=[]
        for value in (False,0.0,-1):
            data=json.loads(original);data['head']['generation']=value;variants.append(data)
        for key in ('protocol_index','field_view'):
            data=json.loads(original);data[key]['bytes']=float(data[key]['bytes']);variants.append(data)
        data=json.loads(original);data['run_id']=False;variants.append(data)
        data=json.loads(original);data['head']['event_sha256']=123;variants.append(data)
        for index,data in enumerate(variants):
            with self.subTest(index=index):
                write(path,data);receipt=evaluation.PredictionReceipt(str(path),batch.digest(path),path.stat().st_size)
                with patch.object(batch,'_validated_state',side_effect=AssertionError('strict new B4 schema must fail before B1 replay')):
                    with self.assertRaises(ValueError):evaluation.validate_predictions(receipt)
        path.write_bytes(original)
        for value in (True,False,float(self.receipt.bytes)):
            with self.assertRaises(ValueError):evaluation.validate_predictions(dataclasses.replace(self.receipt,bytes=value))
        self.assertTrue(evaluation.validate_predictions(self.receipt)['validated'])

    def test_path_alias_containment_normalizes_only_after_symlink_checks(self):
        self.init();before=batch._pins(self.run)
        aliases=[(self.root/'run/../run',self.run/'prediction'),(self.run,self.root/'run/../run/prediction')]
        for source,out in aliases:
            with self.subTest(source=str(source),out=str(out)):
                with patch.object(shutil,'copytree',side_effect=AssertionError('inside-source alias reached copy')):
                    with self.assertRaises(ValueError):evaluation.freeze_predictions(source,out)
                self.assertEqual(before,batch._pins(self.run));self.assertFalse((self.run/'prediction').exists())
        link=self.root/'linked';link.symlink_to(self.run,target_is_directory=True)
        for source,out in [(link/'../run',self.root/'outside'),(self.run,link/'../outside')]:
            with self.assertRaisesRegex(ValueError,'[Ss]ymlink'):evaluation.freeze_predictions(source,out)
        self.assertEqual(before,batch._pins(self.run))
        receipt=evaluation.freeze_predictions(self.root/'run/../run',self.root/'missing/../normalized')
        self.assertEqual(Path(receipt.path),self.root/'normalized/predictions.json')
        self.assertTrue(evaluation.validate_predictions(receipt)['validated'])

    def assert_physical_alias_blocked(self,source):
        before=batch._pins(self.run);out=self.run/'prediction'
        self.assertTrue(source.samefile(self.run))
        with patch.object(shutil,'copytree',side_effect=AssertionError('physical source alias reached copy')) as copy_call:
            with self.assertRaises(ValueError):evaluation.freeze_predictions(source,out)
        self.assertEqual(copy_call.call_count,0)
        self.assertEqual(before,batch._pins(self.run));self.assertFalse(out.exists())
        self.assertFalse((self.run/'.writer.lock').exists())
        self.assertEqual(list(self.run.glob('.batch-staging-*')),[])

    def test_double_root_source_alias_rejected_by_physical_identity(self):
        self.init();self.assert_physical_alias_blocked(Path('/'+str(self.run)))

    def test_case_source_alias_rejected_by_physical_identity(self):
        self.init();alias=self.run.with_name(self.run.name.upper())
        if not alias.exists():self.skipTest('Case-alias regression requires a case-insensitive filesystem')
        self.assert_physical_alias_blocked(alias)

class LocalPredictionInputTests(unittest.TestCase):
    def local_case(self,version):
        import test_local_candidates as direct
        import test_local_candidate_sources as local_sources
        import test_reference_evaluation as reference
        import local_candidates
        import review_decisions
        import reviewed_dataset
        import batch_hostworker
        case=(direct.LocalCandidateTests if version==1 else local_sources.LocalSourcesTests)();case.setUp();self.addCleanup(case.doCleanups)
        write(case.inputs/'numeric.json',reference.DEFAULT_RULES);case.manifest['numeric_rules_pin']=pin(case.inputs,'numeric.json')
        if version==1:case.prepare()
        else:
            case.prepare_v2();doc=next(d for d in local_candidates.validate_candidates(case.cp)['documents'].values() if d['source_role']=='article');case.fill(case.data,doc);case.save(case.data)
        review=review_decisions.init_review(case.cp,case.link,case.root/'review');review=case.accept(review);review=case.accept(review,mapping=True)
        product=reviewed_dataset.materialize_reviewed(review,case.worker/'output/reviewed');result=batch_hostworker.finalize_return(case.run,'one',product);case.record(case.c,result)
        return case

    def test_known_local_families_freeze_and_none_reference_evaluation(self):
        for version in (1,2):
            case=self.local_case(version)
            with self.subTest(version=version):
                receipt=evaluation.freeze_predictions(case.run,case.root/'prediction')
                report=evaluation.validate_predictions(receipt);self.assertTrue(report['validated'])
                claims=report['fieldview']['claims'];mean=next(r for r in claims if r['field']=='mean')
                self.assertEqual(mean['lexical'],'10');self.assertEqual(mean['review_state'],'accepted');self.assertEqual(mean['application_state'],'applied')
                self.assertEqual(mean['raw_token']['text'],'10');self.assertEqual(mean['original_schema']['candidate_version'],'local-file-readings/'+str(version))
                output=evaluation.evaluate_predictions(receipt,None,Path(receipt.path).parent/'protocols.json',case.root/'evaluation')
                self.assertTrue(evaluation.validate_evaluation(output)['validated'])
                result=batch.load(output.path);self.assertEqual(result['reference_access']['status'],'not_requested');self.assertFalse(result['analysis_ready']);self.assertEqual(result['scientific_status'],'pending_human')


if __name__=='__main__':unittest.main()
