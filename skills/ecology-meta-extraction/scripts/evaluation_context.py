"""Evaluation-only source-bound context. Never changes archived field derivation."""
import copy
from pathlib import Path

import batch_jobs as batch
import linkage
import review_decisions
import reviewed_dataset
import supplement_candidates

VERSION = 'evaluation-context-view/1'
ADAPTER = 'candidate-target-context/1'
COMPONENTS = ('experiment_id','shared_control_id','stratum')


def shape(value, keys, where):
    if not isinstance(value,dict) or set(value)!=set(keys):
        raise ValueError('Invalid '+where+' keys')
    return value


def text(value, where):
    if not isinstance(value,str) or not value.strip():raise ValueError('Invalid '+where)
    return value


def array(value, where):
    if not isinstance(value,list):raise ValueError('Invalid '+where+' list')
    return value


def pin_shape(pin):
    shape(pin,('path','sha256','bytes'),'file pin')
    batch._relative(pin['path'])
    if not isinstance(pin['sha256'],str) or not batch.SHA.fullmatch(pin['sha256']) or type(pin['bytes']) is not int or pin['bytes']<0:
        raise ValueError('Invalid file pin types')


def _inventories(root,validated):
    """Recover target/candidate pairs only from already replayed typed roots."""
    inventories=[]
    for attempt in validated['history']['attempts']:
        if attempt['result_pin'] is None:continue
        result_path=batch._safe(root,attempt['result_pin']['path']);result=batch.load(result_path)
        for artifact in result['artifacts']:
            if artifact['artifact_type']!='reviewed_dataset':continue
            path=batch._safe(result_path.parent/'artifacts',artifact['path'])
            data=reviewed_dataset.validate_reviewed(path)['data']
            review=batch._safe(path.parent,data['review']['path'])
            rr=review_decisions.validate_review(review)
            cp=Path(rr['candidate_path']);candidate_data=batch.load(cp)
            target_path=Path(rr['target_linkage_path'])
            assessment=linkage.assess(batch.load(target_path),target_path.parent)
            reading_path=batch._safe(cp.parent,candidate_data['readings']['path'])
            reading=batch.load(reading_path)
            inventories.append(dict(job_id=attempt['job_id'],revision=attempt['revision'],attempt_id=attempt['attempt_id'],
                                    candidate_path=cp,candidate_sha=batch.digest(cp),data=candidate_data,
                                    assessment=assessment,reading=reading))
    return inventories


def _proof(proof,component,candidate,inventory,job):
    shape(proof,('source_pin','document_sha256','ref','quote','quote_start'),'context proof')
    pin_shape(proof['source_pin']);own=next((p for p in job['source_pins'] if {k:p[k] for k in ('path','sha256','bytes')}==proof['source_pin']),None)
    if own is None or own.get('source_role') not in ('article','supplement'):
        raise ValueError('Context proof must use exact own original source pin')
    if not own['path'].lower().endswith('.docx') or proof['document_sha256']!=own['sha256'] or proof['document_sha256']!=candidate['document_sha256']:
        raise ValueError('Context v1 requires same own direct DOCX source SHA')
    ref=proof['ref']
    if not isinstance(ref,dict):raise ValueError('Invalid context physical ref')
    expected={'kind','body_child_index'} if ref.get('kind')=='docx_block' else {'kind','table','row','physical_cell'} if ref.get('kind')=='docx_cell' else set()
    if not expected or set(ref)!=expected or any(type(v) is not int or v<1 for k,v in ref.items() if k!='kind'):
        raise ValueError('Context v1 requires exact DOCX block/cell ref')
    quote=text(proof['quote'],'context quote');offset=proof['quote_start']
    if type(offset) is not int or offset<0:raise ValueError('Invalid context quote_start')
    evidence=[e for e in candidate['evidence'] if e['document_sha256']==proof['document_sha256'] and e['ref']==ref and e['quote']==quote]
    if not evidence:raise ValueError('Context proof absent from candidate evidence inventory')
    documents={d['source']['node_id']:d for d in inventory['reading']['documents']}
    replayed=supplement_candidates._evidence(candidate['evidence'],documents,owner=candidate,candidate_version=inventory['data']['candidate_version'])
    for ev in evidence:
        verified=replayed[ev['evidence_id']]
        if verified['_quote_offsets']==[offset] and verified['_physical_text'][offset:offset+len(quote)]==quote:return
    raise ValueError('Context proof exact selected quote occurrence mismatch: '+component)


def _component(value,key,candidate,inventory,job):
    shape(value,('state','value','source_label','declaration_kind','scope_explanation','proof'),'context component '+key)
    text(value['scope_explanation'],'context scope explanation')
    if value['state']=='unknown':
        if value['value'] is not None or value['source_label'] is not None or value['proof'] is not None or value['declaration_kind']!='unresolved':raise ValueError('Malformed unknown context declaration')
        return
    if value['state']=='known':
        text(value['value'],'opaque canonical ID');text(value['source_label'],'separate source label')
        if value['declaration_kind']!=key.replace('_id','')+'_membership':raise ValueError('Wrong component declaration kind')
    elif value['state']=='not_applicable':
        if value['value'] is not None or value['source_label'] is not None or value['declaration_kind']!='explicit_not_applicable':raise ValueError('Malformed explicit not_applicable context')
    else:raise ValueError('Unsupported context state')
    _proof(value['proof'],key,candidate,inventory,job)


def derive(root,validated):
    """Validate every declaration before references, overlay only exact selected scope."""
    root=Path(root);inventories=_inventories(root,validated);declarations=[];seen=set()
    for revision in validated['protocol_index']['revisions']:
        job_path=batch._safe(root,revision['job_pin']['path']);job=batch.load(job_path)
        protocol_path=batch._safe(root,revision['protocol_pin']['path']);protocol=batch.load(protocol_path)
        primary=protocol.get('target_frozen_from_manifest');fallback=protocol.get('target')
        if 'target_frozen_from_manifest' in protocol and isinstance(fallback,dict) and 'canonical_context_bindings' in fallback:raise ValueError('Context declaration in unused/both target locations')
        target=primary if 'target_frozen_from_manifest' in protocol else fallback
        if not isinstance(target,dict) or 'canonical_context_bindings' not in target:continue
        location='target_frozen_from_manifest' if 'target_frozen_from_manifest' in protocol else 'target'
        extension=target['canonical_context_bindings'];shape(extension,('schema_version','context_adapter','bindings'),'canonical context extension')
        if extension['schema_version']!='canonical-context-bindings/1' or extension['context_adapter']!=ADAPTER:raise ValueError('Unsupported canonical context version/adapter')
        ids=set()
        for index,binding in enumerate(array(extension['bindings'],'context bindings')):
            pointer=f'/{location}/canonical_context_bindings/bindings/{index}'
            try:
                shape(binding,('binding_id','target_content_sha256','observation_id','study_id','comparison_id','group_id','timepoint_id','field','components'),'context binding')
                for name in set(binding)-{'components'}:text(binding[name],name)
                if binding['binding_id'] in ids:raise ValueError('Duplicate binding ID')
                ids.add(binding['binding_id']);shape(binding['components'],COMPONENTS,'context components')
                identity=(job['job_id'],job['revision'],binding['target_content_sha256'],binding['observation_id'],binding['field'])
                if identity in seen:raise ValueError('Duplicate/overlapping context binding')
                seen.add(identity)
                candidates=[]
                for inv in inventories:
                    if (inv['job_id'],inv['revision'])!=(job['job_id'],job['revision']):continue
                    old=inv['assessment']['extraction']
                    if supplement_candidates.target_content_sha256(old)!=binding['target_content_sha256']:continue
                    obs=next((o for o in old['observations'] if o['observation_id']==binding['observation_id']),None)
                    if obs is None:continue
                    if any(obs[name]!=binding[name] for name in ('study_id','comparison_id','group_id','timepoint_id')):raise ValueError('Context binding target identity contradiction')
                    for candidate in inv['data']['candidates']:
                        if binding['field'] in candidate['fields']:candidates.append((inv,candidate))
                if not candidates:raise ValueError('Context binding has no validated target/candidate evidence scope')
                failures=[];supported=[]
                for inv,candidate in candidates:
                    try:
                        for component in COMPONENTS:_component(binding['components'][component],component,candidate,inv,job)
                        supported.append((inv['candidate_sha'],candidate['candidate_id']))
                    except ValueError as exc:failures.append(str(exc))
                if not supported:raise ValueError('; '.join(failures))
                declarations.append(dict(job_id=job['job_id'],revision=job['revision'],binding=copy.deepcopy(binding),candidate_scopes=supported,
                                         declaration_pointer=dict(artifact_pin=revision['protocol_pin'],json_pointer=pointer),applied_claim_keys=[]))
            except ValueError as exc:raise ValueError(pointer+': '+str(exc)) from exc
    rows=[]
    for claim in validated['fieldview']['claims']:
        row=dict(claim_key=copy.deepcopy(claim['claim_key']),field=claim['field'],original_field_pointer=copy.deepcopy(claim['representative_pointer']),
                 original_context=copy.deepcopy(claim['context']),effective_context=copy.deepcopy(claim['context']),
                 component_declaration_pointers={},source_proof_pins={},context_blockers=copy.deepcopy(claim['context_blockers']))
        if claim['selected'] and claim['claim_kind']=='candidate' and claim['mapping_scope']['mapping_id'] is not None:
            mapping=claim['mapping_scope']['original_mapping']
            for declaration in declarations:
                b=declaration['binding']
                if (declaration['job_id'],declaration['revision'],b['field'],b['observation_id'],b['target_content_sha256'])!=(claim['job_id'],claim['revision'],claim['field'],mapping['observation_id'],mapping['target_content_sha256']):continue
                if (claim['original_candidate_artifact_sha256'],claim['original_id']) not in declaration['candidate_scopes']:continue
                for key,component in b['components'].items():
                    if component['state']=='unknown':continue
                    if row['effective_context'][key]['state']!='unknown':raise ValueError('Context overlay cannot override existing context')
                    row['effective_context'][key]=dict(state=component['state'],value=component['value'],reason='source_bound_protocol_declaration_not_truth')
                    row['component_declaration_pointers'][key]=dict(declaration['declaration_pointer'],json_pointer=declaration['declaration_pointer']['json_pointer']+'/components/'+key)
                    row['source_proof_pins'][key]=copy.deepcopy(component['proof'])
                    row['context_blockers']=[reason for reason in row['context_blockers'] if reason!=key+' unknown']
                declaration['applied_claim_keys'].append(copy.deepcopy(claim['claim_key']))
        rows.append(row)
    return dict(schema_version=VERSION,context_adapter=ADAPTER,claims=rows,declarations=declarations,
                assertion_limit='Proof replays bytes; declared membership remains a prediction, not scientific truth or independence.',analysis_ready=False)
