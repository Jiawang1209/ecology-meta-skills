#!/usr/bin/env python3
"""B3 portable, replay-derived batch indexes. Never merge scientific identities.

Only B1-accepted, typed-replayed artifacts enter indexes. Original payloads and
artifact bytes stay in run/. Logical IDs live exclusively in side tables.
"""
import argparse
import base64
from collections import Counter, defaultdict
import copy
import json
from pathlib import Path
import shutil
import sys

import batch_jobs as batch
import trusted_artifact_profiles as profiles

VERSION = 'batch-collection/1'
LIMITATIONS = [
    'AI semantics and study-family/shared-control identity remain pending human review.',
    'No pooling, unit/SD/SE conversion, effect sizes or independence certification.',
    'Interpreter and external reader binaries are pinned, not vendored; compatible runtime dependencies are required.',
]


def namespace(*parts):
    """Reversible, type-preserving tuple encoding; no delimiter collisions."""
    return 'b3:' + base64.urlsafe_b64encode(batch.canonical(list(parts))).decode().rstrip('=')


def _derive(run, state):
    """Reuse ONE trusted B1 state replay, without replaying it per row."""
    # The genesis event hash binds inputs, runtime, and the exact run identity.
    genesis=batch.digest(run/'history/00000000.json')
    prefix=[VERSION,state['manifest']['run_id'],genesis]
    index=dict(schema_version=VERSION,run_id=state['manifest']['run_id'],head=state['head'],current_slots=[],revisions=[],attempts=[],records=[],studies=[],observations=[],events=copy.deepcopy(state['events']),scientific_status='pending_human',analysis_ready=False)
    relations=dict(schema_version=VERSION,declared=[],unresolved=[],resolved_cross_paper=[],analysis_ready=False)
    queue=[];packages={};cache={};hashes={};adapted=set()

    def read(path):
        key=str(path)
        if key not in cache:cache[key]=batch.load(path)
        return cache[key]

    def ask(kind, owner, record):
        queue.append(dict(id=namespace(*prefix,'question',len(queue)),kind=kind,owner_id=owner,record=copy.deepcopy(record),status='pending_human',analysis_ready=False))

    def sha(path):
        name=str(path)
        if name not in hashes:hashes[name]=batch.digest(path)
        return hashes[name]

    def entity(job, attempt, artifact, pointer, kind, original, record, *, source_path=None):
        lineage=dict(artifact_path='run/'+source_path,artifact_sha256=sha(run/source_path),json_pointer=pointer,root_artifact_pin=artifact) if source_path else None
        ident=namespace(*prefix,job['job_id'],job['paper_id'],job['revision'],attempt,kind,artifact['sha256'] if artifact else None,source_path,pointer,original)
        row=dict(id=ident,entity_type=kind,original_id=original,job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],attempt_id=attempt,lineage=lineage,record=copy.deepcopy(record),study_id=None,group_id=None,analysis_ready=False)
        return row

    def adapt(job, claim, artifact, path, kind=None):
        kind=kind or artifact['artifact_type']
        key=(job['job_id'],claim['attempt_id'],artifact['sha256'],str(path),kind)
        if key in adapted:return
        adapted.add(key)
        data=read(path);name=path.relative_to(run).as_posix();aid=claim['attempt_id']
        def add(entity_type, original, record, pointer, source=name):
            row=entity(job,aid,artifact,pointer,entity_type,original,record,source_path=source)
            index['records'].append(row)
            return row
        add('artifact_metadata',None,{k:v for k,v in data.items() if k not in ('documents','records','candidates','mappings','coverage','coverage_notes','files')},'')
        if kind=='coverage':
            row=add('coverage',None,data,'');ask('coverage',row['id'],data)
        elif kind=='semantic_notes':
            adapt(job,claim,artifact,batch._safe(path.parent,data['raw_package_pin']['path']),'file_readings')
            for i,note in enumerate(data['records']):
                row=add('note',note['note_id'],note,f'/records/{i}')
                # Textual AI context is not an author-verified study/group ID.
                ask('ai_note',row['id'],dict(questions=note['questions'],review=note['review'],context=note['context'],role=note['role'],unit=note['unit'],n=note['n'],origin=note['origin'],value_status=note['value_status']))
                relations['unresolved'].append(dict(owner_id=row['id'],study_id=None,group_id=None,reason='AI context assertions do not establish scientific identity'))
            for i,cov in enumerate(data['coverage_notes']):
                row=add('notes_coverage',None,cov,f'/coverage_notes/{i}');ask('coverage',row['id'],cov)
        elif kind in ('file_readings','readings'):
            for i,doc in enumerate(data['documents']):
                if kind=='file_readings':
                    # Keep parse metadata/locator, not a second copy of every raw cell.
                    record={k:v for k,v in doc.items() if k!='raw_parse'}
                    parsed=doc['raw_parse']
                    if parsed.get('format_reader')=='local-archive-members@1':
                        keys=('format','format_reader','status','complete','options','limits','backend','root_source',
                              'inventory_complete','usage','scope','warnings','error','review','scientific_classification')
                        record['raw_parse']={k:parsed[k] for k in keys}
                    else:
                        record['raw_parse']={k:v for k,v in parsed.items() if k not in ('lines','records','sheets','blocks','tables','channels','pages')}
                    original=None
                else:
                    record={k:v for k,v in doc.items() if k not in ('paragraphs','blocks','tables','sheets','records','lines','channels','pages')}
                    original=doc['reading_id']
                row=add('physical_document',original,record,f'/documents/{i}');ask('physical_reading_only',row['id'],record)
                if kind=='file_readings' and parsed.get('format_reader')=='local-archive-members@1':
                    root_path=doc['source_pin']['path'];root_sha=doc['source_pin']['sha256']
                    gaps={warning['node_id']:warning['code'] for warning in parsed['warnings']}
                    for j,node in enumerate(parsed['nodes']):
                        member=dict(root_source_path=root_path,root_source_sha256=root_sha,
                                    **{k:node[k] for k in ('node_id','parent_id','member_name','member_chain','depth',
                                                          'format','sha256','bytes','status')})
                        member_row=add('archive_member',node['node_id'],member,f'/documents/{i}/raw_parse/nodes/{j}')
                        if node['node_id'] in gaps:
                            ask('archive_member_gap',member_row['id'],dict(root_source_path=root_path,
                                node_id=node['node_id'],code=gaps[node['node_id']]))
                    for j,selected in enumerate(parsed['selected_documents']):
                        leaf=selected['raw_parse'];backend=leaf.get('backend',{});review=leaf.get('review',{})
                        summary=dict(format=leaf['format'],status=leaf['status'],complete=leaf.get('complete',False),
                            backend_name=backend.get('reader'),backend_version=backend.get('version'),
                            execution_binding_sha256=backend.get('execution_binding_sha256'),scope=leaf.get('scope',[]),
                            warning_codes=[w['code'] for w in leaf.get('warnings',[])],
                            error_code=(leaf.get('error') or {}).get('code'),missing_dependencies=leaf.get('missing_dependencies',[]),
                            review_status=review.get('status'),human_reviewed=False)
                        selected_record=dict(root_source_path=root_path,node_id=selected['node_id'],
                            member_chain=selected['member_chain'],source=selected['source'],reader_plan=selected['reader_plan'],parse_summary=summary)
                        selected_row=add('selected_archive_document',selected['node_id'],selected_record,
                                         f'/documents/{i}/raw_parse/selected_documents/{j}')
                        if not (leaf['status']=='read' and leaf.get('complete') is True):
                            ask('selected_archive_document_gap',selected_row['id'],dict(root_source_path=root_path,
                                node_id=selected['node_id'],status=leaf['status'],error_code=summary['error_code'],
                                warning_codes=summary['warning_codes']))
        elif kind=='candidates':
            adapt(job,claim,artifact,batch._safe(path.parent,data['readings']['path']),'file_readings' if data.get('candidate_version')in ('local-file-readings/1','local-file-readings/2') else 'readings')
            for key,typ,idkey in [('candidates','candidate','candidate_id'),('mappings','candidate_mapping','mapping_id'),('coverage','legacy_coverage',None)]:
                for i,record in enumerate(data[key]):
                    row=add(typ,record.get(idkey) if idkey else None,record,f'/{key}/{i}')
                    ask(typ,row['id'],record)
                    if typ=='candidate_mapping':
                        # A field/mapping approval is never cross-paper identity approval.
                        relations['unresolved'].append(dict(owner_id=row['id'],target_original_id=record.get('observation_id'),target_content_sha256=record.get('target_content_sha256'),declared_mapping=copy.deepcopy(record),cross_paper_identity_approved=False))
        elif kind=='reviewed_dataset':
            root=path.parent
            review_path=batch._safe(root,data['review']['path']);review=read(review_path)
            adapt(job,claim,artifact,batch._safe(review_path.parent,review['inputs']['candidate']['path']),'candidates')
            # These fixed keys are the reviewed_dataset schema's canonical outputs,
            # verified by B1; no glob or filename-derived scientific association.
            for label in ('base.extraction.unreviewed.json','extraction.provisional.json'):
                if label not in data['files']:continue
                source=(root/label).relative_to(run).as_posix();extraction=read(root/label)
                study_ids={};group_ids={}
                for i,study in enumerate(extraction['studies']):
                    row=add('study',study['study_id'],study,f'/studies/{i}',source);row.update(extraction_view=label,independent_experiment_certified=False);study_ids[study['study_id']]=row['id'];index['studies'].append(row)
                for i,obs in enumerate(extraction['observations']):
                    row=add('observation',obs['observation_id'],obs,f'/observations/{i}',source)
                    row.update(extraction_view=label,independent_experiment_certified=False)
                    row['study_id']=study_ids.get(obs['study_id'])
                    group=obs.get('group_id')
                    if group is not None:
                        # Identifier is an original, explicitly declared group reference,
                        # scoped within the declared study and extraction snapshot.
                        gkey=(obs['study_id'],group)
                        group_ids.setdefault(gkey,namespace(*prefix,job['job_id'],job['paper_id'],job['revision'],aid,'declared_group',artifact['sha256'],source,*gkey))
                        row['group_id']=group_ids[gkey]
                    index['observations'].append(row)
                    relations['declared'].append(dict(owner_id=row['id'],study_id=row['study_id'],group_id=row['group_id'],basis='original_typed_reference',identity_review='retained_no_promotion'))
                    ask('observation_review',row['id'],dict(review=obs.get('review'),issues=extraction.get('issues',[]),view=label))
                for i,issue in enumerate(extraction.get('issues',[])):
                    row=add('extraction_issue',None,issue,f'/issues/{i}',source);ask('extraction_issue',row['id'],issue)
            for label,key,typ in [('fields.json','fields','reviewed_field'),('coverage.json',None,'reviewed_coverage'),('lineage.json',None,'reviewed_lineage')]:
                if label not in data['files']:continue
                doc=read(root/label);source=(root/label).relative_to(run).as_posix()
                records=doc[key] if key else [doc]
                for i,record in enumerate(records):
                    row=add(typ,record.get('observation_id') if isinstance(record,dict) else None,record,f'/{key}/{i}' if key else '',source)
                    ask(typ,row['id'],record)
        elif kind!='supporting_file':
            raise ValueError('Unsupported typed collection adapter: '+str(kind))

    # Revision files are owned by B1's explicit init/revision events, not globbed.
    revision_jobs={}
    for job in state['manifest']['jobs']:
        revision_jobs[(job['job_id'],job['revision'])]=read(run/f"jobs/{job['job_id']}/revisions/{job['revision']}/job.json")
    for event in state['events']:
        if event['kind']=='revision':
            job=read(batch._safe(run,event['data']['job_path']));revision_jobs[(job['job_id'],job['revision'])]=job
    for job in revision_jobs.values():
        rid=namespace(*prefix,job['job_id'],job['paper_id'],job['revision'],'paper_revision')
        package_name='paperpackages/'+batch.fingerprint(rid)+'.json'
        row=dict(id=rid,job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],paper_doi=job.get('paper_doi'),protocol_pin=job['protocol_pin'],source_pins=job['source_pins'],family_grouping=job.get('family_grouping'),job=copy.deepcopy(job),package_path=package_name,attempt_ids=[],analysis_ready=False)
        index['revisions'].append(row)
        packages[package_name]=dict(schema_version=VERSION,revision_id=rid,job_path=f"run/jobs/{job['job_id']}/revisions/{job['revision']}/job.json",attempts=[],analysis_ready=False)
        ask('family_review',rid,dict(family_grouping=row['family_grouping'],question='Study family and shared-control identity require scoped evidence; declarations are retained without approval'))
    revrows={(r['job_id'],r['revision']):r for r in index['revisions']}
    for jid,item in state['jobs'].items():
        job=item['job'];latest=item['attempts'][-1] if item['attempts'] else None
        # The current slot is distinct from all historical attempts, including
        # queued retry after a succeeded attempt in the SAME revision.
        current=latest if latest and latest['claim']['revision']==job['revision'] and item['status']!='queued' else None
        index['current_slots'].append(dict(job_id=jid,paper_id=job['paper_id'],revision=job['revision'],status=item['status'],attempt_id=current['claim']['attempt_id'] if current else None,analysis_ready=False))
        for attempt in item['attempts']:
            claim=attempt['claim'];result=attempt['result'];oldjob=revision_jobs[(jid,claim['revision'])]
            row=dict(id=namespace(*prefix,jid,oldjob['paper_id'],claim['revision'],claim['attempt_id'],'attempt'),job_id=jid,paper_id=oldjob['paper_id'],revision=claim['revision'],attempt_id=claim['attempt_id'],status=result['job_status'] if result else 'recovered' if 'recovery' in attempt else 'running',claim=copy.deepcopy(claim),result=copy.deepcopy(result),recovery=copy.deepcopy(attempt.get('recovery')),artifacts=copy.deepcopy(result['artifacts']) if result else [],analysis_ready=False)
            if 'admission_basis' in attempt:row['admission_basis']=attempt['admission_basis']
            index['attempts'].append(row);rev=revrows[(jid,claim['revision'])];rev['attempt_ids'].append(claim['attempt_id'])
            packages[rev['package_path']]['attempts'].append(dict(attempt_id=claim['attempt_id'],claim_path='run/'+str(Path(claim['worker_directory']).parent/'claim.json'),result_path='run/'+claim['result_directory']+'/result.json' if result else None,artifacts=[dict(pin=p,path='run/'+claim['result_directory']+'/artifacts/'+p['path']) for p in row['artifacts']],recovery=copy.deepcopy(attempt.get('recovery'))))
            ask('attempt_state',row['id'],dict(status=row['status'],source_coverage=result.get('source_coverage') if result else None,missing_materials=result.get('missing_materials') if result else None,failures=result.get('failures') if result else None,review_queue=result.get('review_queue') if result else None,recovery=row['recovery']))
            if result:
                for artifact in result['artifacts']:
                    if artifact['artifact_type']!='supporting_file':adapt(oldjob,claim,artifact,batch._safe(run,claim['result_directory']+'/artifacts/'+artifact['path']))
    for event in state['events']:
        if event['kind']=='rejected':ask('rejected_return',None,event)
    index['counts']=dict(current_status=dict(Counter(r['status'] for r in index['current_slots'])),historical_attempt_status=dict(Counter(r['status'] for r in index['attempts'])),indexed_records=len(index['records']),counts_are_not_experiments_or_sample_sizes=True)
    hints=[]
    def grouped(kind,groups,condition=lambda rows:True):
        for key,rows in sorted(groups.items(),key=lambda item:str(item[0])):
            if len(rows)>1 and condition(rows):hints.append(dict(id=namespace(*prefix,'hint',kind,key),kind=kind,key=key,revision_ids=[r['id'] for r in rows],status='unresolved_hint',automatic_merge=False,analysis_ready=False))
    dois=defaultdict(list);articles=defaultdict(list);sources=defaultdict(list);identities=defaultdict(list)
    for row in index['revisions']:
        if row['paper_doi']:dois[row['paper_doi']].append(row)
        for sha in sorted({p['sha256'] for p in row['source_pins']}):sources[sha].append(row)
        for sha in sorted({p['sha256'] for p in row['source_pins'] if p.get('source_role')=='article'}):articles[sha].append(row)
        identities[row['paper_id']].append(row)
    grouped('possible_version',dois,lambda rs:len({tuple(sorted(p['sha256'] for p in r['source_pins'] if p.get('source_role')=='article')) for r in rs})>1)
    grouped('same_doi',dois)
    grouped('source_byte_alias',sources)
    grouped('distinct_protocol',articles,lambda rs:len({r['protocol_pin']['sha256'] for r in rs})>1)
    grouped('possible_duplicate_metadata',identities)
    for h in hints:ask('duplicate_or_version_hint',h['id'],h)
    result={'index.json':index,'relations.json':relations,'duplicate-hints.json':dict(schema_version=VERSION,hints=hints,analysis_ready=False),'review-queue.json':dict(schema_version=VERSION,items=queue,analysis_ready=False)}
    result.update(packages)
    return result


def _tools():
    return sorted(p for p in Path(__file__).resolve().parent.glob('*.py')
                  if p.name != 'evaluate_extraction.py')


def _validate(root, state=None, expected=None):
    root=Path(root).absolute();manifest=batch.load(batch._safe(root,'collection.json'))
    if set(manifest)!={'schema_version','head','run_id','files','derived_files','tool_pins','limitations','analysis_ready'} or manifest['schema_version']!=VERSION or manifest['analysis_ready'] is not False:raise ValueError('Invalid collection manifest')
    head=manifest['head']
    if not isinstance(head,dict) or set(head)!={'generation','event_sha256'} or type(head['generation']) is not int or head['generation']<0 or not isinstance(head['event_sha256'],str) or not batch.SHA.fullmatch(head['event_sha256']):raise ValueError('Invalid collection head')
    names=[p['path'] for p in manifest['files']]
    if len(names)!=len(set(names)) or set(batch._files(root))!=set(names)|{'collection.json'}:raise ValueError('Collection file closure differs')
    for p in manifest['files']:batch._verify(root,p)
    archive_id=profiles.match_archive_profile(root,manifest['tool_pins'],'collection',scripts=Path(__file__).resolve().parent)
    contract=profiles.archive_contract(archive_id,'collection')
    if manifest['limitations']!=contract['LIMITATIONS'] or manifest['schema_version']!=contract['VERSION']:raise ValueError('Invalid archived collection contract')
    tools=manifest['tool_pins']
    run=root/'run'
    runtime_id=profiles.match_runtime_profile(run,batch.load(batch._safe(run,'runtime.json')),scripts=Path(__file__).resolve().parent)
    profiles.admit_pair(runtime_id,archive_id,VERSION,profiles.COLLECTION_DERIVATION)
    if (run/'.writer.lock').exists():raise ValueError('Writer lock prevents closed collection')
    state=state or batch._validated_state(run)
    if any(i['active'] for i in state['jobs'].values()):raise ValueError('Active producer prevents closed collection')
    expected=expected if expected is not None else _derive(run,state)
    if batch.canonical(manifest['head'])!=batch.canonical(state['head']) or manifest['run_id']!=state['manifest']['run_id'] or manifest['derived_files']!=sorted(expected):raise ValueError('Collection binding/derived closure differs')
    expected_names={'run/'+p for p in batch._files(run)}|set(expected)|{p['path'] for p in tools}
    if set(names)!=expected_names:raise ValueError('Collection has unowned files')
    for name,value in expected.items():
        if batch.canonical(batch.load(batch._safe(root,name)))!=batch.canonical(value):raise ValueError('Derived content differs from trusted replay: '+name)
    return dict(validated=True,schema_version=VERSION,runtime_profile_id=runtime_id,archive_profile_id=archive_id,derivation_contract_id=profiles.COLLECTION_DERIVATION,replay_mode='current_trusted_frozen_artifact_replay',head=state['head'],run_id=state['manifest']['run_id'],analysis_ready=False)


def validate_collection(path):
    """Recompute every index from full trusted B1 replay and pinned artifacts."""
    return _validate(path)


def collect_jobs(run, out):
    """Publish an atomic no-replace snapshot while holding the single-writer lock."""
    run,out=batch._collector_paths(run,out)
    with batch._writer(run):
        state=batch._validated_state(run)
        if any(i['active'] for i in state['jobs'].values()):raise ValueError('Active producer prevents closed collection')
        with batch._new_output(out) as stage:
            shutil.copytree(run,stage/'run',ignore=lambda directory,names:['.writer.lock'] if Path(directory)==run else [])
            copied=batch._validated_state(stage/'run')
            if copied['head']!=state['head'] or batch.load(run/'head.json')!=state['head']:raise ValueError('Run changed during collection')
            derived=_derive(stage/'run',copied)
            for name,value in derived.items():batch._write(stage/name,value)
            (stage/'toolchain').mkdir()
            for p in _tools():shutil.copyfile(p,stage/'toolchain'/p.name)
            tools=[batch._pin(stage,'toolchain/'+p.name) for p in _tools()]
            batch._write(stage/'collection.json',dict(schema_version=VERSION,head=copied['head'],run_id=copied['manifest']['run_id'],files=batch._pins(stage),derived_files=sorted(derived),tool_pins=tools,limitations=LIMITATIONS,analysis_ready=False))
            _validate(stage,copied,derived)
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('collect');p.add_argument('run',type=Path);p.add_argument('--out',required=True,type=Path)
    p=sub.add_parser('validate');p.add_argument('collection',type=Path)
    args=parser.parse_args()
    try:
        result=str(collect_jobs(args.run,args.out)) if args.command=='collect' else validate_collection(args.collection)
        print(json.dumps(result,ensure_ascii=False));return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps(dict(validated=False,error=str(exc),analysis_ready=False)),file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())
