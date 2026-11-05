"""Bounded 1.1 correction relations; imported only by explicit review 1.1 paths."""
import copy
from decimal import Decimal
from pathlib import Path

import content_inventory as inventory
from extraction import load, digest
import linkage
import supplement_candidates as candidates

MAX_ANCESTORS = 16
# These are the physical keys consumed by the replayed location resolvers.
# Legacy DOCX/PDF permit extra ref metadata; it is not a physical revision.
LOCATOR_KEYS = {
    'docx_cell': ('kind','table','row','physical_cell'),
    'docx_block': ('kind','body_child_index'),
    'pdf': ('kind','page','line_start','line_end'),
    'delimited_cell': ('kind','record','physical_cell'),
    'xlsx_cell': ('kind','sheet_id','cell','value_source'),
}


def shape(correction):
    import review_decisions as r
    r._object(correction,'correction')
    if set(correction)!={'predecessor','old_claim','new_claim'}:raise ValueError('Invalid correction keys')
    parent=r._object(correction['predecessor'],'predecessor')
    if set(parent)!={'path','sha256','head_sha256','input_fingerprint'} or parent['path']!='predecessor/review.json':raise ValueError('Fixed predecessor review reference required')
    for key in ('sha256','head_sha256','input_fingerprint'):r._sha(parent[key],'predecessor.'+key)
    old=r._object(correction['old_claim'],'old_claim');new=r._object(correction['new_claim'],'new_claim')
    if set(old)!={'decision_id','event_sha256','subject','mapping_id'} or set(new)!={'subject','mapping_id'}:raise ValueError('Invalid correction claim keys')
    r._text(old['decision_id'],'old decision_id');r._sha(old['event_sha256'],'old event_sha256')
    for claim in (old,new):
        subject=r._object(claim['subject'],'correction subject')
        if set(subject)!={'candidate_id','field','mapping_id'} or subject['mapping_id'] is not None:raise ValueError('Correction must reference a field subject')
        r._text(subject['candidate_id'],'candidate_id');r._text(subject['field'],'field');r._text(claim['mapping_id'],'mapping_id')
    if old['subject']['field']!=new['subject']['field']:raise ValueError('Correction field differs')
    return correction


def old_ref(correction):
    return copy.deepcopy({key:correction[key] for key in ('predecessor','old_claim')})


def new_ref(data):
    return dict(candidate_sha256=data['inputs']['candidate']['sha256'],input_fingerprint=data['input_fingerprint'],new_claim=copy.deepcopy(data['inputs']['correction']['new_claim']))


def parent_report(data, base, depth, seen):
    """Guard BEFORE descending. Every ancestor is replayed against retained bytes."""
    import review_decisions as r
    c=shape(data['inputs']['correction'])
    if depth>=MAX_ANCESTORS:raise ValueError('Correction ancestor depth exceeds limit')
    p=inventory._file(base,c['predecessor']['path'])
    if digest(p)!=c['predecessor']['sha256']:raise ValueError('Predecessor manifest SHA-256 mismatch')
    report=r.validate_review(p,_depth=depth+1,_seen=seen)
    parent=report['data']
    for key in ('head_sha256','input_fingerprint'):
        if parent[key]!=c['predecessor'][key]:raise ValueError('Predecessor '+key+' mismatch')
    expected={'predecessor/'+pin['path']:pin['sha256'] for pin in r._snapshot_pins(report)}
    expected['predecessor/review.json']=digest(p)
    actual={pin['path']:pin['sha256'] for pin in data['inputs']['files'] if pin['path'].startswith('predecessor/')}
    if actual!=expected:raise ValueError('Predecessor closure must be exact')
    old=c['old_claim'];current={r._subject_key(e['subject']):e for e in report['events']}
    event=current.get(r._subject_key(old['subject']))
    if not event or event['action']!='accept' or event['decision_id']!=old['decision_id']:raise ValueError('Old claim must be current accepted field decision')
    index=report['events'].index(event)
    if parent['events'][index]['sha256']!=old['event_sha256']:raise ValueError('Old claim event SHA-256 mismatch')
    return report


def reject_local(path):
    # Legacy call site retained; local adapters now validate their own claims.
    return None


def _local_logical(report,claim):
    import local_candidates as local
    import batch_jobs as batch
    local_report=local.validate_candidates(report['candidate_path']);data=local_report['data'];subject=claim['subject']
    candidate=next((c for c in data['candidates'] if c['candidate_id']==subject['candidate_id']),None)
    mapping=next((m for m in data['mappings'] if m['mapping_id']==claim['mapping_id'] and m['candidate_id']==subject['candidate_id']),None)
    if candidate is None or subject['field'] not in candidate['fields'] or not mapping or mapping['status']!='linked':raise ValueError('Correction requires individually linked local field claims')
    path=Path(report['target_linkage_path']);assessment=linkage.assess(load(path),path.parent);local.check_target(local_report,assessment)
    obs,_=candidates._bind(data,candidate,mapping,assessment);study=next(s for s in assessment['extraction']['studies'] if s['study_id']==obs['study_id'])
    def contexts(owner):return {key:{k:owner.get('fields',{}).get(key,{}).get(k) for k in ('value','status')} for key in candidates.CONTEXT_FIELDS}
    document=local_report['documents'][candidate['node_id']]
    identity=dict(paper_id=data['paper_id'],doi=candidates.doi(data.get('doi')),field=subject['field'],bound={k:obs[k] for k in ('study_id','observation_id','comparison_id','timepoint_id','group_id')},candidate_context=contexts(candidate),target_context=contexts(obs),study_context=contexts(study),mapping_context=mapping['context'],expected_group_id=mapping['expected_group_id'],source_role=document['source_pin']['source_role'])
    verified=local._candidate(candidate,local_report['documents'],data['candidate_version']);field=candidate['fields'][subject['field']]
    physical={eid:dict(document_sha256=e['document_sha256'],scope=e['scope'],ref=copy.deepcopy(e['ref']),quote=e['quote'],quote_offsets=list(e['_quote_offsets']),physical_text=e['_physical_text']) for eid,e in verified.items()}
    used=field.get('evidence',[])+field.get('role_evidence',[]);proof=field.get('table_proof')
    normalized_proof=None
    if proof is not None:
        normalized_proof=copy.deepcopy(proof)
        for key in ('value_evidence_id','role_header_evidence_id','row_kind_evidence_id','count_unit_evidence_id','count_scope_evidence_id'):
            eid=proof[key];normalized_proof[key]=None if eid is None else physical[eid]
            if eid is not None:used.append(eid)
        normalized_proof['context_evidence_ids']={k:physical[eid] for k,eid in proof['context_evidence_ids'].items()};used+=list(proof['context_evidence_ids'].values())
    by_proof={batch.fingerprint(physical[eid]):physical[eid] for eid in used}
    token=field.get('token')
    if token is not None:token=dict(text=token['text'],fragments=[dict(evidence=physical[f['evidence_id']],start=f['start'],end=f['end']) for f in token['fragments']])
    value=field.get('value')
    if subject['field'] in candidates.NUMERIC_FIELDS and value is not None:value=Decimal(str(value))
    revision=dict(value=value,token=token,evidence=[by_proof[k] for k in sorted(by_proof)],source_sha256=document['document_sha256'],source_bytes=document['source_pin']['bytes'],table_proof=normalized_proof,count_unit=field.get('count_unit'),scope=field.get('scope'))
    return identity,revision


def _logical(report,claim):
    """Identity is replayed bound data, never caller supplied logical IDs."""
    if load(Path(report['candidate_path'])).get('candidate_version') in ('local-file-readings/1','local-file-readings/2'):return _local_logical(report,claim)
    data=candidates.validate_candidates(Path(report['candidate_path']))['data']
    subject=claim['subject']
    candidate=next((c for c in data['candidates'] if c['candidate_id']==subject['candidate_id']),None)
    mapping=next((m for m in data['mappings'] if m['mapping_id']==claim['mapping_id'] and m['candidate_id']==subject['candidate_id']),None)
    if candidate is None or subject['field'] not in candidate['fields'] or not mapping or mapping['status']!='linked':raise ValueError('Correction requires individually linked field claims')
    target=Path(report['target_linkage_path']);assessment=linkage.assess(load(target),target.parent)
    obs,_=candidates._bind(data,candidate,mapping,assessment)
    study=next(s for s in assessment['extraction']['studies'] if s['study_id']==obs['study_id'])
    def contexts(owner):return {key:{k:owner.get('fields',{}).get(key,{}).get(k) for k in ('value','status')} for key in candidates.CONTEXT_FIELDS}
    identity=dict(paper_id=data['paper_id'],article_sha256=data['article_sha256'],doi=candidates.doi(data.get('doi')),
                  field=subject['field'],bound={key:obs[key] for key in ('study_id','observation_id','comparison_id','timepoint_id','group_id')},
                  candidate_context=contexts(candidate),target_context=contexts(obs),study_context=contexts(study),mapping_context=mapping['context'],expected_group_id=mapping['expected_group_id'])
    field=candidate['fields'][subject['field']]
    used=field.get('evidence',[])+field.get('role_evidence',[])
    # Labels and reviewer prose are not source revisions. Resolve token refs to
    # physical evidence before comparing, so renaming an evidence/reading ID
    # cannot turn an identical claim into an apparent new version.
    reading_path=inventory._file(Path(report['candidate_path']).parent,data['readings']['path'])
    if digest(reading_path)!=data['readings']['sha256']:raise ValueError('Correction reading pin changed')
    reading,_=candidates._reading(reading_path,data['candidate_version'])
    documents={d['source']['node_id']:d for d in reading['documents']}
    verified=candidates._evidence(candidate['evidence'],documents,candidate,data['candidate_version'])
    physical={}
    for eid,e in verified.items():
        keys=LOCATOR_KEYS[e['ref']['kind']]
        physical[eid]=dict(document_sha256=e['document_sha256'],scope=e['scope'],
                           ref={key:copy.deepcopy(e['ref'][key]) for key in keys},
                           quote=e['quote'],quote_offsets=list(e['_quote_offsets']),physical_text=e['_physical_text'])
    import review_decisions as r
    by_proof={r.canonical_sha256(physical[eid]):physical[eid] for eid in used}
    evidence=[by_proof[key] for key in sorted(by_proof)]
    token=field.get('token')
    if token is not None:
        token=dict(text=token['text'],fragments=[dict(evidence=physical[f['evidence_id']],start=f['start'],end=f['end']) for f in token['fragments']])
    value=field.get('value')
    if subject['field'] in candidates.NUMERIC_FIELDS and value is not None:value=Decimal(str(value))
    revision=dict(value=value,token=token,evidence=evidence,source_sha256=candidate['document_sha256'])
    return identity,revision


def check_relation(data,current_report,parent):
    if data['inputs']['candidate']['sha256']==parent['data']['inputs']['candidate']['sha256']:raise ValueError('Correction requires new candidate artifact')
    old_identity,old_revision=_logical(parent,data['inputs']['correction']['old_claim'])
    new_identity,new_revision=_logical(current_report,data['inputs']['correction']['new_claim'])
    if old_identity!=new_identity:raise ValueError('Correction logical field identity/context differs')
    old_data=load(Path(parent['candidate_path']));new_data=load(Path(current_report['candidate_path']))
    if old_data.get('candidate_version') in ('local-file-readings/1','local-file-readings/2') and new_data.get('candidate_version') in ('local-file-readings/1','local-file-readings/2'):
        cp=Path(current_report['candidate_path']);protocol=load(cp.parent/'readings/protocol.json')
        relation=protocol.get('target',{}).get('local_source_version_relation')
        if (relation is not None or old_data['article_sha256']!=new_data['article_sha256']) and relation!={'previous_article_sha256':old_data['article_sha256'],'article_sha256':new_data['article_sha256']}:raise ValueError('Changed local article leaf requires an exact frozen source-version relation')
    if old_revision==new_revision:raise ValueError('Correction requires changed value/token/evidence/source')


def check_event(event, data, previous, history):
    import review_decisions as r
    c=data['inputs']['correction'];corrected=event['subject']==c['new_claim']['subject']
    if not corrected:
        if 'supersedes_decision_ref' in event:raise ValueError('Cross-version ref is only for corrected subject')
        return
    if previous is None and event['action']!='propose_correction':raise ValueError('Corrected subject must begin with propose_correction')
    if event['action']=='propose_correction':
        proposal=r._object(event.get('proposal'),'correction proposal')
        if set(proposal)!={'description','old_decision','new_candidate'}:raise ValueError('Correction proposal requires exact old/new references')
        r._text(proposal['description'],'proposal description')
        if proposal['old_decision']!=old_ref(c) or proposal['new_candidate']!=new_ref(data):raise ValueError('Correction proposal refs differ from pinned inputs')
    if event['action']=='accept':
        if not previous or previous['action'] not in ('propose_correction','defer','reject'):raise ValueError('Correction accept requires local proposal/defer/reject')
        if not any(e['subject']==event['subject'] and e['action']=='propose_correction' for e in history):raise ValueError('Correction accept requires same-subject proposal history')
        if event.get('supersedes_decision_ref')!=old_ref(c):raise ValueError('Correction accept requires exact supersedes_decision_ref')
    elif 'supersedes_decision_ref' in event:raise ValueError('Only accept carries supersedes_decision_ref')
