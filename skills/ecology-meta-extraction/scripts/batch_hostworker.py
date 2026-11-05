"""Host worker payload/replay/finalization helpers; never a model/spawn API.

The host owns actual agent creation (maximum three fork-none children), identity,
claims and B1 mutations. These functions do no concurrency or identity invention.
Worker APIs access only their payload, own inputs and trusted script projection.
"""
import argparse
import copy
import json
from pathlib import Path

import batch_jobs as batch
import file_readings as readings

PAYLOAD_KEYS={'schema_version','job_id','revision','paper_id','protocol_pin','source_pins','input_allowlist','task_scope','task_kind','requested_artifact_types','runtime','output_directory','claim_identity','attempt_id','dependency_fingerprint'}


def validate_payload(path):
    path=Path(path).absolute();root=path.parent
    data=batch.load(batch._safe(root,path.name))
    readings.require(path.name=='payload.json' and isinstance(data,dict) and set(data)==PAYLOAD_KEYS and data['schema_version']=='batch-worker/1','Invalid worker payload')
    for key in ('job_id','paper_id','attempt_id'):batch._identifier(data[key])
    readings.require(type(data['revision']) is int and data['revision']>0,'Invalid worker revision')
    readings.require(data['output_directory']=='output','Exclusive output directory required')
    readings.require(data['task_kind'] in ('file_reading','extraction','metadata_inventory') and isinstance(data['requested_artifact_types'],list),'Invalid worker task')
    readings.require(isinstance(data['source_pins'],list) and bool(data['source_pins']) and isinstance(data['input_allowlist'],list),'Explicit own sources required')
    allowed={'payload.json'}
    for pin in data['input_allowlist']:
        batch._verify(root,pin);readings.require(pin['path'].startswith('inputs/') and len(batch._relative(pin['path']).parts)==2,'Worker input outside inputs');allowed.add(pin['path'])
    readings.require(all(p in data['input_allowlist'] for p in data['source_pins']),'Source pins outside input allowlist')
    batch._verify(root,data['protocol_pin']);allowed.add(data['protocol_pin']['path'])
    protocol=batch.load(root/data['protocol_pin']['path'])
    readings.require(protocol.get('schema_version')=='worker-protocol/1' and protocol.get('paper_id')==data['paper_id'],'Worker protocol identity differs')
    runtime=data['runtime'];readings.require(isinstance(runtime,dict) and runtime.get('schema_version')=='batch-runtime/1' and runtime.get('worker_projection')=='trusted_scripts_only','Trusted script projection required')
    pins=runtime.get('skill',{}).get('module_pins')
    readings.require(isinstance(pins,list) and bool(pins) and runtime['tool']['pins']==pins and runtime['reader']['pins']==pins,'Runtime script closure differs')
    for pin in pins:
        readings.require(pin['path'].startswith('runtime/skill/scripts/') and pin['path'].endswith('.py'),'Non-script worker context forbidden')
        batch._verify(root,pin);allowed.add(pin['path'])
    options=runtime.get('options',{})
    readings.require(options.get('sha256')==batch.fingerprint(options.get('value')),'Payload options hash differs')
    readings.require(isinstance(options.get('value'),dict) and set(options['value'])=={'file_readings'},'B2 worker receives only own expanded file-reading options')
    plans=options.get('value',{}).get('file_readings',{})
    readings.require(isinstance(plans,dict) and set(plans)=={data['job_id']},'Only own job reader plan may enter worker')
    plan=readings.validate_plan(plans[data['job_id']],data['source_pins'])
    actual={name for name in batch._files(root) if not name.startswith('output/')}
    readings.require(actual==allowed,'Extra/missing worker context or runtime file')
    return dict(validated=True,payload=data,reader_plan=plan)


def run_payload(path):
    """Read own sources once. Host/model writes optional source-first notes later."""
    validate_payload(path)
    return readings.read_files(path,Path(path).absolute().parent/'output/raw')


def _local_candidate_path(path, data=None):
    """Recognize only fixed known local roots, without replaying source parsers."""
    path=Path(path).absolute();data=data if data is not None else batch.load(batch._safe(path.parent,path.name))
    if data.get('candidate_version')in ('local-file-readings/1','local-file-readings/2'):return path
    if data.get('reviewed_version')=='1.0':
        readings.require(data.get('review',{}).get('path')=='review/review.json','Fixed reviewed snapshot path required')
        rp=batch._safe(path.parent,'review/review.json');review=batch.load(rp)
        readings.require(review.get('inputs',{}).get('candidate',{}).get('path')=='candidate/candidates.json','Fixed reviewed candidate path required')
        cp=batch._safe(rp.parent,'candidate/candidates.json')
        if batch.load(cp).get('candidate_version')in ('local-file-readings/1','local-file-readings/2'):return cp
    return None


def is_local_artifact(path):
    return _local_candidate_path(path) is not None


def replay_artifact(path, *, expected_binding=None, expected_runtime=None, replay_context=None, _preflight_done=False):
    if replay_context is not None and not _preflight_done:
        import local_admission_transport as admission
        with admission.replay_scope(path,replay_context):
            return replay_artifact(path,_preflight_done=True)
    path=Path(path).absolute();data=batch.load(batch._safe(path.parent,path.name));schema=data.get('schema_version')
    local_path=_local_candidate_path(path,data)
    if local_path is not None:
        import local_candidates
        # Authenticate actual active claim/runtime before ANY source replay,
        # including the nested reviewed derivation's independent revalidation.
        local_report=local_candidates.validate_candidates(local_path,expected_binding=expected_binding,expected_runtime=expected_runtime)
        report=local_report['readings_report']
        if local_path==path:
            kind='candidates';reachable=local_report['reachable_files']
        else:
            import reviewed_dataset
            reviewed_dataset.validate_reviewed(path)
            kind='reviewed_dataset';root=path.parent;reachable={path.name}
            for name in data['files']:reachable.add(batch._safe(root,name).relative_to(root).as_posix())
            rp=batch._safe(root,'review/review.json');review=batch.load(rp);reachable.add(rp.relative_to(root).as_posix())
            pins=list(review['inputs']['files'])+list(review['events'])+list(review['history'])
            for pin in review['events']:
                event=batch.load(batch._safe(rp.parent,pin['path']))
                if event['actor']['kind']=='human':pins.append(event['confirmation'])
            for pin in pins:reachable.add(batch._safe(rp.parent,pin['path']).relative_to(root).as_posix())
            reachable=sorted(reachable)
    else:
        readings.require(schema in ('file-readings/1','semantic-notes/1'),'Expected typed local-file artifact')
        validator=readings.validate_file_readings if schema=='file-readings/1' else readings.validate_semantic_notes
        report=validator(path,expected_binding=expected_binding,expected_runtime=expected_runtime)
        kind='file_readings' if schema=='file-readings/1' else 'semantic_notes';reachable=report['reachable_files']
    coverage=[]
    for document in report['documents']:
        parsed=document['raw_parse'];status=parsed['status']
        read_status='read' if status=='read' and parsed.get('complete') is True else 'unsupported' if status=='unsupported' else 'failed' if status=='read_error' else 'unread'
        coverage.append(dict(path=document['source_pin']['path'],read_status=read_status,target_data_presence='unknown'))
    return dict(validated=report['validated'],artifact_type=kind,source_coverage=coverage,all_sources_read=report['all_sources_read'],reachable_files=reachable,notes_semantics_verified=False,analysis_ready=False)


def finalize_return(run, job_id, artifact_path, *, job_status=None, failures=None):
    """Controller only: construct result dict using private actual B1 claim.

    Does not write a return/result file inside worker output and does not mutate
    queue state. Pass this dict to record_attempt after host review/sealing.
    """
    run=Path(run).absolute();state=batch._validated_state(run)
    readings.require(job_id in state['jobs'],'Unknown return job');item=state['jobs'][job_id];claim=item['active'];job=item['job']
    readings.require(claim is not None,'Return requires active claim')
    worker=run/claim['worker_directory'];payload=validate_payload(worker/'payload.json')['payload']
    for key in ('job_id','revision','attempt_id','claim_identity','dependency_fingerprint'):
        readings.require(payload[key]==claim[key],'Worker payload differs from actual claim')
    readings.require(payload['runtime']==batch._worker_runtime(claim['runtime'],job_id),'Projected runtime differs from actual claim')
    readings.require(payload['source_pins']==job['source_pins'] and payload['protocol_pin']==job['protocol_pin'] and payload['task_kind']==job.get('task_kind','extraction') and payload['requested_artifact_types']==batch._requested(job),'Worker task differs from actual job')
    path=Path(artifact_path).absolute();relative=path.relative_to(worker).as_posix()
    readings.require(relative.startswith('output/'),'Return artifact outside own exclusive output')
    data=batch.load(batch._safe(worker,relative));kind={'file-readings/1':'file_readings','semantic-notes/1':'semantic_notes'}.get(data.get('schema_version'))
    if _local_candidate_path(path,data) is not None:kind='candidates' if data.get('candidate_version')in ('local-file-readings/1','local-file-readings/2') else 'reviewed_dataset'
    readings.require(kind is not None,'Opaque return artifact forbidden')
    artifact=batch._pin(worker,relative,artifact_type=kind)
    context=state['job_admissions'].get((job_id,job['revision']),[])
    report=batch._file_replay(worker,artifact,job,run,claim,admission_context=context,runtime_profile_id=state['runtime_profile_id'])
    artifacts=[batch._pin(worker,name,artifact_type=kind if name==relative else 'supporting_file') for name in batch._files(worker) if name.startswith('output/')]
    requested=set(batch._requested(job));kinds={kind}
    if kind=='semantic_notes':kinds.add('file_readings')
    complete=report['all_sources_read'] and requested<=kinds
    default='succeeded' if complete else 'partial' if report['all_sources_read'] else 'needs_input'
    status=job_status or default
    readings.require(status in ('succeeded','partial','needs_input'),'Reader return only supports succeeded/partial/needs_input; actual process failures use B1 failure contract')
    reasons=copy.deepcopy(failures) if failures is not None else ([] if status=='succeeded' else ['Requested extraction artifacts remain incomplete; physical readings/AI notes do not validate scientific meaning' if report['all_sources_read'] else 'Some supplied sources are unsupported, invalid, over budget or outside declared reader scope; no blind retry'])
    result=dict(schema_version='batch-result/1',job_id=job_id,revision=claim['revision'],attempt_id=claim['attempt_id'],claim_identity=claim['claim_identity'],started_at=claim['claimed_at'],finished_at=batch.now(),runtime=claim['runtime'],dependency_pins=claim['dependency_pins'],dependency_fingerprint=claim['dependency_fingerprint'],process_status='succeeded',format_status='valid',job_status=status,artifacts=artifacts,source_coverage=report['source_coverage'],missing_materials=[m for m in job['materials'] if m['acquisition_status']!='available'],publication_completeness='unknown',failures=reasons,review_queue=['Scientific role, context, unit and n require human review'],scientific_status='pending_human',analysis_ready=False)
    batch._result_check(run,result,claim,job,worker,admission_context=context,runtime_profile_id=state['runtime_profile_id'])
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('validate-payload');p.add_argument('payload',type=Path)
    p=sub.add_parser('read');p.add_argument('payload',type=Path)
    args=parser.parse_args()
    result=validate_payload(args.payload) if args.command=='validate-payload' else str(run_payload(args.payload))
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
