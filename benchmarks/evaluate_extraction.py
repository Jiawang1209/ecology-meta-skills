#!/usr/bin/env python3
"""Immutable prediction archives and scoped source-bound field/graph evaluation.

Replay frozen inputs before loading external references; scientific release gates remain separate.
Use an externally retained PredictionReceipt to anchor the original freeze.
"""
import argparse
from dataclasses import dataclass
from datetime import datetime
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

# The same entry point runs from the repository or a trusted, moved freeze.
HERE = Path(__file__).resolve().parent
SCRIPTS = HERE if (HERE/'batch_jobs.py').is_file() else HERE.parent/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import batch_jobs as batch
import trusted_artifact_profiles as profiles

VERSION = 'predictions/1'
FIELD_VERSION = 'prediction-fields/1'
PROTOCOL_VERSION = 'evaluation-protocols/1'
POLICY = 'current_attempt_field_assertions/1'
LIMITATIONS = [
    'Assertion views preserve predictions, not source truth or independent samples.',
    'AI review and declared context do not establish human reference or scientific identity.',
    'No reference loading, scientific metrics, annotation kits, aggregation or effect sizes in B4A.',
    'Complete final extraction snapshot scoring is unsupported; baseline inputs are context only.',
    'Interpreter and external reader binaries are not vendored; compatible runtime dependencies are required.',
    'Artifact replay does not establish host/model predictive equivalence or remove runtime dependencies.',
    'Replay is not an OS sandbox or an authorship/independence certificate.',
]
ROOT_KEYS = {'schema_version','prediction_policy','run_id','head','frozen_at','current_slots','history','protocol_index','field_view','files','tool_pins','limitations','scientific_status','analysis_ready'}


@dataclass(frozen=True)
class PredictionReceipt:
    """External identity anchor. Retain outside the writable prediction bundle."""
    path: str
    sha256: str
    bytes: int


def _strict_load(path):
    def finite(token):
        value=float(token)
        if not math.isfinite(value):raise ValueError('Nonfinite JSON number')
        return value
    return json.loads(Path(path).read_text(encoding='utf-8'),object_pairs_hook=batch._pairs,
                      parse_constant=lambda token:batch.fail('Nonfinite JSON: '+token),parse_float=finite)


def _plain_path(path):
    return batch._external_path(path)


def _path_set(names):
    """Reject case collisions in every path component, including directories."""
    seen={};exact=set()
    for name in names:
        parts=batch._relative(name).parts
        if name in exact:raise ValueError('Duplicate path')
        exact.add(name)
        for size in range(1,len(parts)+1):
            prefix='/'.join(parts[:size]);folded=prefix.casefold()
            if folded in seen and seen[folded]!=prefix:raise ValueError('Case-colliding path components')
            seen[folded]=prefix
    return exact


def _tools():
    result={p.name:p for p in SCRIPTS.glob('*.py')}
    result['evaluate_extraction.py']=Path(__file__).resolve()
    return dict(sorted(result.items()))


def _trusted_run(run):
    """Authenticate code BEFORE B1 invokes any frozen validator children.

    The current trusted installation is the authority. We never import arbitrary
    code from the supplied bundle to decide whether that same bundle is valid.
    """
    runtime=batch.load(batch._safe(run,'runtime.json'))
    profiles.match_runtime_profile(run,runtime,scripts=SCRIPTS)
    try:
        state=batch._validated_state(run)
        # B1 replays every attempt. Also explicitly verify never-executed
        # historical revisions and their protocols, not only current jobs.
        jobs=_revisions(run,state)
        rules=batch.load(batch._verify(run,state['manifest']['numeric_rules_pin']))
        for job in jobs:batch._verify_job(run,job,numeric_rules=rules)
        batch._bind_split(jobs,batch.load(batch._verify(run,state['manifest']['split_pin'])))
        return state
    except (AttributeError,IndexError,KeyError,TypeError) as exc:
        # Legacy validators may encounter a wrong JSON container before their
        # normal ValueError checks. Normalize only this trusted replay boundary.
        error=batch.BatchError('Malformed B1 replay structure: '+type(exc).__name__+': '+str(exc),stage='b1_replay')
        error.detail['exception_class']=type(exc).__name__
        raise error from exc


def _revisions(run,state):
    jobs={}
    for initial in state['manifest']['jobs']:
        name=f"jobs/{initial['job_id']}/revisions/{initial['revision']}/job.json"
        job=batch.load(batch._safe(run,name));jobs[(job['job_id'],job['revision'])]=job
    for event in state['events']:
        if event['kind']=='revision':
            job=batch.load(batch._safe(run,event['data']['job_path']));jobs[(job['job_id'],job['revision'])]=job
    return list(jobs.values())


def _bundle_pin(run,path):
    pin=batch._pin(run,Path(path).relative_to(run).as_posix())
    return dict(pin,path='run/'+pin['path'])


def _assertion(value=None, *, explicit=False, status=None):
    if status in ('not_applicable','N_A'):return dict(state='not_applicable',value=None,reason='explicit_not_applicable')
    if explicit and value is not None:return dict(state='known',value=str(value),reason='original_explicit_declaration')
    return dict(state='unknown',value=None,reason='not_explicitly_established')


def _context(job,field,mapping=None,target=None,candidate=None):
    context={k:_assertion() for k in ('study_id','experiment_id','group_id','shared_control_id','timepoint','outcome','stratum')}
    context.update(paper_id=_assertion(job['paper_id'],explicit=True),protocol_sha256=_assertion(job['protocol_pin']['sha256'],explicit=True),field=_assertion(field,explicit=True))
    blockers=[]
    if mapping and target:
        import supplement_candidates as candidates
        obs,unknown=candidates._bind(target['candidate_data'],candidate,mapping,target['assessment'])
        blockers.extend(unknown)
        for key in ('study_id','group_id'):context[key]=_assertion(obs.get(key),explicit=key in obs)
        # Legacy schemas do not declare experiment/shared-control/stratum IDs.
        # Never fill these from study IDs, aliases, prose or bilateral nulls.
        for key in ('timepoint','outcome'):
            f=obs.get('fields',{}).get(key,{})
            if key=='outcome' and mapping.get('aliases',{}).get('outcome'):
                blockers.append('outcome alias is not a B4 canonical identity rule')
            else:context[key]=_assertion(f.get('value'),explicit=f.get('status')=='reported',status=f.get('status'))
    elif mapping:blockers.append('mapping target content not available through a validated pinned target')
    else:blockers.append('no linked mapping')
    blockers.extend(key+' unknown' for key,value in context.items() if value['state']=='unknown')
    return context,blockers


def _origin(candidate,field):
    import reviewed_dataset
    original=[owner[key] for owner in (candidate,field) for key in ('value_origin','origin') if key in owner]
    origin,basis=reviewed_dataset._origin(candidate,field)
    if basis!='explicit_origin_declaration':return 'unknown',basis,original or None
    allowed={'author_direct','digitized_estimate','researcher_interpretation'}
    if origin not in allowed:return 'unknown',basis,original
    if origin=='author_direct' and candidate.get('role')!='group_summary':return 'unknown','explicit_origin_without_source_bound_summary_role',original
    return origin,basis,original


def _lexical(value):
    if value is None or isinstance(value,str):return value
    return json.dumps(value,ensure_ascii=False,allow_nan=False)


def _counts(candidate):
    result={}
    for name in ('n','design_n','sampled_n','analysed_n'):
        field=candidate['fields'][name]
        result[name]=dict(tier=name if name!='n' else 'unknown',lexical=_lexical(field.get('value')),
                          original_value_status=field['status'],counting_unit=field.get('count_unit'),
                          scope=field.get('scope'),original_assertion=copy.deepcopy(field),
                          reason='compatibility_n_alias_not_an_independent_count' if name=='n' else 'original_count_tier')
    return result


def _statistical_role(candidate,field):
    if field in ('mean','central'):role=candidate.get('summary_kind')
    elif field in ('sd','se','plus_minus'):role=candidate.get('dispersion_kind')
    elif field in ('n','design_n','sampled_n','analysed_n'):role=field
    else:role=None
    return _assertion(role,explicit=role not in (None,'unknown'))


def _review_candidate_lineage(review_path,ledger):
    """Supported snapshots copy candidate bytes exactly; no hash-only aliases."""
    while True:
        pin=ledger['inputs']['candidate'];cp=batch._safe(review_path.parent,pin['path'])
        if pin['original_sha256']!=pin['sha256'] or batch.digest(cp)!=pin['sha256']:
            raise ValueError('Unsupported candidate lineage translation: original SHA differs from exact pinned copy')
        if ledger['review_version']=='1.0':return
        if ledger['review_version']!='1.1':raise ValueError('Unsupported review lineage version')
        review_path=batch._safe(review_path.parent,ledger['inputs']['correction']['predecessor']['path'])
        ledger=batch.load(review_path)


def _field_view(run,state):
    """A bounded pass over current explicitly typed roots and proven projections."""
    import reviewed_dataset
    import review_decisions
    import supplement_candidates
    import linkage
    claims={};representations=[];current_roots=[];cache={}
    counts=dict(selected_claims=0,raw_representations=0,proven_aliases=0,duplicate_root_references=0,unbound_claims=0,scope_blocked_claims=0,unsupported=0,counts_are_independent_samples=False)

    def read(path):
        key=str(path)
        if key not in cache:cache[key]=batch.load(path)
        return cache[key]

    def pointer(path,where,role):
        return dict(artifact_pin=_bundle_pin(run,path),json_pointer=where,role=role)

    def representation(path,where,role,**extra):
        row=pointer(path,where,role);row.update(extra);representations.append(row)
        return row

    for jid,item in state['jobs'].items():
        job=item['job'];latest=item['attempts'][-1] if item['attempts'] else None
        current=latest if latest and latest['claim']['revision']==job['revision'] and item['status']!='queued' else None
        if current is None or current['result'] is None:continue
        claim=current['claim'];aid=claim['attempt_id'];root=run/claim['result_directory']/'artifacts'
        roots=[];assertion_root_ids=set();duplicate_root_paths=set()
        for artifact in current['result']['artifacts']:
            kind=artifact['artifact_type']
            if kind=='supporting_file':continue
            path=batch._safe(root,artifact['path']);roots.append((path,kind))
            root_pin=_bundle_pin(run,path);reference_kind='explicit_typed_root'
            if kind in ('candidates','semantic_notes'):
                content_id=(kind,root_pin['sha256'])
                if content_id in assertion_root_ids:
                    duplicate_root_paths.add(path);reference_kind='duplicate_root_reference';counts['duplicate_root_references']+=1
                assertion_root_ids.add(content_id)
            current_roots.append(dict(job_id=jid,paper_id=job['paper_id'],revision=job['revision'],attempt_id=aid,artifact_pin=root_pin,artifact_type=kind,reference_kind=reference_kind))
        candidates=[];reviews=[];review_heads={};corrections={};suppressed=set()
        # Review roots are processed first, so an independently returned inner
        # candidate cannot bypass correction routing or lineage deduplication.
        for path,kind in roots:
            if kind!='reviewed_dataset':continue
            report=reviewed_dataset.validate_reviewed(path);data=report['data']
            review_path=batch._safe(path.parent,data['review']['path']);rr=review_decisions.validate_review(review_path);ledger=rr['data']
            if not rr['inputs_verified']:raise ValueError('Stale review root')
            _review_candidate_lineage(review_path,ledger)
            cp=Path(rr['candidate_path']);sha=ledger['inputs']['candidate']['original_sha256']
            proof=sha
            head=(ledger['input_fingerprint'],ledger['head_sha256'])
            review_heads.setdefault(proof,{}).setdefault(head,[]).append(_bundle_pin(run,path))
            candidates.append((cp,sha,dict(candidate_data=read(cp),assessment=linkage.assess(read(rr['target_linkage_path']),Path(rr['target_linkage_path']).parent)),report['fields']))
            reviews.append((path,review_path,report,ledger,sha))
            if ledger['review_version']=='1.1':
                correction=ledger['inputs']['correction'];new=correction['new_claim'];subject=new['subject']
                scope=(sha,subject['candidate_id'],subject['field'])
                if scope in corrections and corrections[scope]!=new['mapping_id']:raise ValueError('Conflicting correction scopes')
                corrections[scope]=new['mapping_id']
                # Only a validated explicit supersession relation suppresses a
                # separately returned old root; parent-only input is never read
                # as a current prediction stream.
                old=correction['old_claim'];parent_path=batch._safe(review_path.parent,correction['predecessor']['path']);parent=read(parent_path)
                if any(e['action']=='accept' and e['subject']==subject and e.get('supersedes_decision_ref')=={k:correction[k] for k in ('predecessor','old_claim')} for e in rr['events']):
                    suppressed.add((parent['inputs']['candidate']['original_sha256'],old['subject']['candidate_id'],old['subject']['field'],old['mapping_id']))
        for proof,heads in review_heads.items():
            if len(heads)>1:raise ValueError('unsupported_competing_current_review_heads: '+json.dumps([p for paths in heads.values() for p in paths],sort_keys=True))
        # Exact returned root SHA is a proof only within this same attempt.
        for path,kind in roots:
            if kind=='candidates':candidates.append((path,batch.digest(path),None,None))
        for cp,sha,target,review_rows in candidates:
            data=read(cp)
            if data.get('candidate_version') not in ('1.0','1.1'):raise ValueError('Unsupported candidate version')
            rp=cp.parent/data['readings']['path'];reading=read(rp)
            for i,_doc in enumerate(reading['documents']):representation(rp,f'/documents/{i}','physical_reading_only')
            for i,mapping in enumerate(data['mappings']):
                representation(cp,f'/mappings/{i}','candidate_mapping',record=copy.deepcopy(mapping))
            for i,candidate in enumerate(data['candidates']):
                representation(cp,f'/candidates/{i}','candidate_record')
                cid=candidate['candidate_id'];maps=[m for m in data['mappings'] if m['candidate_id']==cid and m['status']=='linked']
                for field,assertion in candidate['fields'].items():
                    bound=corrections.get((sha,cid,field))
                    # A supported correction always supplies its bound mapping;
                    # no unbound fallback can expand a corrected assertion.
                    associations=maps if maps else [None]
                    if bound and not maps:raise ValueError('Correction bound mapping absent')
                    for mapping in associations:
                        mid=mapping['mapping_id'] if mapping else None
                        key=(jid,job['paper_id'],job['revision'],aid,sha,cid,field,mid)
                        ptr=pointer(cp,f'/candidates/{i}/fields/{field}','duplicate_root_reference' if cp in duplicate_root_paths else 'original_claim')
                        row=claims.get(key)
                        selected=True;reason='current_scoped_candidate_assertion' if mapping else 'current_unbound_candidate_assertion'
                        if bound and mid!=bound:selected=False;reason='correction_mapping_out_of_scope'
                        elif (sha,cid,field,mid) in suppressed:selected=False;reason='verified_superseded_claim'
                        field_reviews=[r for r in review_rows or [] if (r['candidate_id'],r['field'])==(cid,field)]
                        derived=next((r for r in field_reviews if r['mapping_id']==mid),None)
                        field_states={r['state'] for r in field_reviews}
                        if len(field_states)>1:raise ValueError('Inconsistent validated field decision projections')
                        review_state=derived['state'] if derived else next(iter(field_states)) if field_states else candidate['review']['status']
                        application_states={r['status'] for r in field_reviews}
                        application_state=derived['status'] if derived else next(iter(application_states)) if len(application_states)==1 else 'proposed'
                        blocked_reasons=copy.deepcopy(derived['blocked_reasons']) if derived else list(dict.fromkeys(reason for r in field_reviews for reason in r['blocked_reasons']))
                        context,blockers=_context(job,field,mapping,target,candidate)
                        origin,basis,original=_origin(candidate,assertion)
                        lexical=_lexical(assertion.get('value'))
                        n=dict(
                            tier=field if field in ('design_n','sampled_n','analysed_n') else 'unknown',
                            lexical=lexical if field in supplement_candidates.COUNT_FIELDS else None,
                            counting_unit=assertion.get('count_unit'),
                            scope=assertion.get('scope'),
                            reason='original_count_assertion' if field in supplement_candidates.COUNT_FIELDS else 'no_count_assertion',
                        )
                        if row is None:
                            row=dict(
                                claim_key=list(key),
                                claim_kind='candidate',
                                job_id=jid,
                                paper_id=job['paper_id'],
                                revision=job['revision'],
                                attempt_id=aid,
                                original_candidate_artifact_sha256=sha,
                                original_id=cid,
                                original_schema=dict(candidate_version=data['candidate_version']),
                                field=field,
                                selected=selected,
                                selection_reason=reason,
                                representative_pointer=ptr,
                                representation_pointers=[ptr],
                                mapping_scope=dict(mapping_id=mid,status='linked_declared' if mapping else 'unbound',original_mapping=copy.deepcopy(mapping)),
                                lexical=lexical,
                                raw_token=copy.deepcopy(assertion.get('token')),
                                original_value_status=assertion.get('status'),
                                original_assertion=copy.deepcopy(assertion),
                                original_origin=original,
                                origin=origin,
                                origin_basis=basis,
                                role=_assertion(candidate.get('role'),explicit=True),
                                plus_minus_role=_assertion(candidate.get('dispersion_kind'),explicit=candidate.get('dispersion_kind') not in (None,'unknown')),
                                unit=_assertion(candidate['fields']['unit'].get('value'),explicit=candidate['fields']['unit'].get('status')=='reported',status=candidate['fields']['unit'].get('status')),
                                n=n,
                                context=context,
                                context_assertions=copy.deepcopy(candidate['fields']),
                                context_blockers=blockers,
                                source_sha256=candidate['document_sha256'],
                                physical_locators=copy.deepcopy(candidate['evidence']),
                                review_state=review_state,
                                application_state=application_state,
                                blocked_reasons=blocked_reasons,
                                review_projection=copy.deepcopy(derived),
                                review_assertions=copy.deepcopy(field_reviews),
                                questions=[],
                                analysis_ready=False,
                            )
                            claims[key]=row
                            row.update(count_assertions=_counts(candidate),statistical_role=_statistical_role(candidate,field))
                        else:
                            if ptr not in row['representation_pointers']:
                                row['representation_pointers'].append(ptr)
                                if ptr['role']!='duplicate_root_reference':counts['proven_aliases']+=1
                            # A later alias lacking target proof cannot erase
                            # context/review information from the replayed ledger.
                            if derived and row['review_projection'] is None:
                                row.update(review_state=derived['state'],application_state=derived['status'],blocked_reasons=copy.deepcopy(derived['blocked_reasons']),review_projection=copy.deepcopy(derived),context=context,context_blockers=blockers)
                        if mapping:
                            mi=data['mappings'].index(mapping);mp=pointer(cp,f'/mappings/{mi}','mapping_association')
                            if mp not in row['representation_pointers']:row['representation_pointers'].append(mp)
        # All reviewed projections remain reachable; only exact replay-proven
        # (candidate, field, mapping) edges are aliases of selected assertions.
        for path,review_path,report,ledger,sha in reviews:
            data=report['data'];base=path.parent
            for name,role in (('base.extraction.unreviewed.json','baseline_input_only'),('extraction.provisional.json','provisional_projection'),('lineage.json','review_lineage'),('coverage.json','review_coverage')):
                if name in data['files']:representation(base/name,'',role)
            for name in ('fields.json','coverage.json','lineage.json'):
                if name not in data['files']:continue
                doc=read(base/name)
                labels=('applied','proposed','blocked','human_pending') if name=='coverage.json' else ('changes',) if name=='lineage.json' else ('fields',)
                for label in labels:
                    for i,r in enumerate(doc[label]):
                        key=(jid,job['paper_id'],job['revision'],aid,sha,r['candidate_id'],r['field'],r['mapping_id'])
                        if key in claims:
                            ptr=pointer(base/name,f'/{label}/{i}','review_projection')
                            if ptr not in claims[key]['representation_pointers']:claims[key]['representation_pointers'].append(ptr);counts['proven_aliases']+=1
                        if name=='lineage.json' and 'extraction.provisional.json' in data['files']:
                            provisional_path=base/'extraction.provisional.json'
                            observations=read(provisional_path)['observations']
                            oi=next(j for j,obs in enumerate(observations) if obs['observation_id']==r['observation_id'])
                            ptr=pointer(provisional_path,f"/observations/{oi}/fields/{r['field']}",'applied_field_projection')
                            if key in claims and ptr not in claims[key]['representation_pointers']:claims[key]['representation_pointers'].append(ptr);counts['proven_aliases']+=1
            # Even a human-filtered empty fields.json cannot reduce the universe:
            # report.fields above contains the complete replay-derived rows.
            for i,r in enumerate(report['fields']):
                key=(jid,job['paper_id'],job['revision'],aid,sha,r['candidate_id'],r['field'],r['mapping_id'])
                if key in claims:
                    ptr=pointer(review_path,'','validated_complete_derived_row')
                    ptr['derived_subject']=dict(candidate_id=r['candidate_id'],field=r['field'],mapping_id=r['mapping_id'])
                    if ptr not in claims[key]['representation_pointers']:claims[key]['representation_pointers'].append(ptr)
        for path,kind in roots:
            data=read(path)
            if kind=='semantic_notes':
                if data.get('schema_version')!='semantic-notes/1':raise ValueError('Unsupported semantic notes version')
                raw=batch._safe(path.parent,data['raw_package_pin']['path']);rawdata=read(raw)
                for i,_ in enumerate(rawdata['documents']):representation(raw,f'/documents/{i}','physical_reading_only')
                for i,note in enumerate(data['records']):
                    key=(jid,job['paper_id'],job['revision'],aid,batch.digest(path),note['note_id'],note['field'])
                    ptr=pointer(path,f'/records/{i}','duplicate_root_reference' if path in duplicate_root_paths else 'original_ai_note')
                    if key in claims:
                        if ptr not in claims[key]['representation_pointers']:claims[key]['representation_pointers'].append(ptr)
                        continue
                    context,blockers=_context(job,note['field'])
                    original=note['origin'];origin={'raw_observation':'raw_observation','secondary_meta':'secondary_model_or_meta','not_applicable':'not_applicable'}.get(original,'unknown')
                    claims[key]=dict(
                        claim_key=list(key),
                        claim_kind='semantic_note',
                        job_id=jid,
                        paper_id=job['paper_id'],
                        revision=job['revision'],
                        attempt_id=aid,
                        original_id=note['note_id'],
                        original_schema=dict(schema_version=data['schema_version']),
                        field=note['field'],
                        selected=True,
                        selection_reason='current_ai_note_assertion',
                        representative_pointer=ptr,
                        representation_pointers=[ptr],
                        mapping_scope=None,
                        lexical=note['lexical'],
                        original_value_status=note['value_status'],
                        assertion_state={'source_lexical':'known','ambiguous':'unresolved','not_reported':'absence_claim','unreadable':'unreadable','not_applicable':'not_applicable'}[note['value_status']],
                        original_assertion=copy.deepcopy(note),
                        original_origin=original,
                        origin=origin,
                        origin_basis='AI_source_bound_claim_not_source_truth' if note['value_status']=='source_lexical' else 'original_AI_assertion',
                        role=_assertion(note['role']['value'],explicit=note['role']['status']=='ai_claimed',status=note['role']['status']),
                        plus_minus_role=_assertion(),
                        unit=_assertion(note['unit']['value'],explicit=note['unit']['status']=='ai_claimed',status=note['unit']['status']),
                        n=dict(copy.deepcopy(note['n']),scope=None,reason='scope_not_declared_in_notes_schema'),
                        context=context,
                        context_assertions=copy.deepcopy(note['context']),
                        context_blockers=blockers,
                        source_sha256=note['evidence']['source_sha256'],
                        physical_locators=[copy.deepcopy(note['evidence'])],
                        review_state=note['review']['status'],
                        application_state='AI_assertion',
                        blocked_reasons=[],
                        questions=copy.deepcopy(note['questions']),
                        analysis_ready=False,
                    )
            elif kind in ('readings','file_readings'):
                for i,_ in enumerate(data['documents']):representation(path,f'/documents/{i}','physical_reading_only')
            elif kind=='coverage':representation(path,'','metadata_coverage_only')
            elif kind not in ('candidates','reviewed_dataset'):raise ValueError('Unsupported typed prediction root: '+kind)
    rows=list(claims.values())
    counts.update(selected_claims=sum(r['selected'] for r in rows),raw_representations=len(representations)+sum(len(r['representation_pointers']) for r in rows),unbound_claims=sum(r['selected'] and r['mapping_scope'] is not None and r['mapping_scope']['mapping_id'] is None for r in rows),scope_blocked_claims=sum(not r['selected'] for r in rows))
    return dict(schema_version=FIELD_VERSION,prediction_policy=POLICY,claims=rows,representations=representations,current_typed_roots=current_roots,counts=counts,analysis_ready=False)


def _derive(run,state):
    revisions=_revisions(run,state);current=[];attempts=[]
    for jid,item in state['jobs'].items():
        job=item['job'];latest=item['attempts'][-1] if item['attempts'] else None
        chosen=latest if latest and latest['claim']['revision']==job['revision'] and item['status']!='queued' else None
        current.append(dict(job_id=jid,paper_id=job['paper_id'],revision=job['revision'],status=item['status'],attempt_id=chosen['claim']['attempt_id'] if chosen else None,analysis_ready=False))
        for attempt in item['attempts']:
            claim=attempt['claim'];result=attempt['result']
            attempts.append(dict(
                job_id=jid,
                paper_id=claim['paper_id'],
                revision=claim['revision'],
                attempt_id=claim['attempt_id'],
                status=result['job_status'] if result else 'recovered' if 'recovery' in attempt else 'running',
                claim_pin=_bundle_pin(run,run/Path(claim['worker_directory']).parent/'claim.json'),
                result_pin=_bundle_pin(run,run/claim['result_directory']/'result.json') if result else None,
                recovery=copy.deepcopy(attempt.get('recovery')),
            ))
    protocols=dict(
        schema_version=PROTOCOL_VERSION,
        run_id=state['manifest']['run_id'],
        head=state['head'],
        split_pin=_bundle_pin(run,run/state['manifest']['split_pin']['path']),
        numeric_rules_pin=_bundle_pin(run,run/state['manifest']['numeric_rules_pin']['path']),
        policy_binding='integrity_bound',
        scoring_support='not_evaluated_by_freezer',
        scientific_gates=copy.deepcopy(state['manifest']['scientific_gates']),
        cross_split_source_overlap=[],
        revisions=[],
        analysis_ready=False,
    )
    for job in revisions:
        jr=batch._job_root(run,job)
        protocols['revisions'].append(dict(
            job_id=job['job_id'],
            paper_id=job['paper_id'],
            revision=job['revision'],
            split=job['split'],
            job_pin=_bundle_pin(run,jr/'job.json'),
            protocol_pin=dict(_bundle_pin(run,jr/job['protocol_pin']['path']),original_pin=copy.deepcopy(job['protocol_pin'])),
            source_pins=[_bundle_pin(run,jr/p['path']) for p in job['source_pins']],
            family_grouping=copy.deepcopy(job.get('family_grouping')),
            missing_materials=copy.deepcopy(job.get('missing_materials',[m for m in job['materials'] if m['acquisition_status']!='available'])),
            publication_completeness='unknown',
            scientific_status='pending_human',
            analysis_ready=False,
        ))
    sources={}
    for job in revisions:
        for pin in job['source_pins']:sources.setdefault(pin['sha256'],[]).append(job)
    for sha,jobs in sorted(sources.items()):
        if len({job['split'] for job in jobs})>1:
            protocols['cross_split_source_overlap'].append(dict(
                source_sha256=sha,
                job_ids=sorted({job['job_id'] for job in jobs}),
                revisions=[dict(job_id=job['job_id'],revision=job['revision'],paper_id=job['paper_id'],split=job['split']) for job in jobs],
                status='unresolved_overlap_hint',
                automatic_merge=False,
                independence_certified=False,
            ))
    history=dict(events=copy.deepcopy(state['events']),event_pins=[_bundle_pin(run,run/f'history/{i:08d}.json') for i in range(len(state['events']))],attempts=attempts)
    return current,history,protocols,_field_view(run,state)


def _runtime_requirements(runtime):
    current_sha=batch.digest(Path(sys.executable).resolve())
    readers=[]
    for frozen in runtime['external_readers']:
        executable=shutil.which(frozen['name'])
        actual=batch.digest(Path(executable).resolve()) if executable else None
        readers.append(dict(name=frozen['name'],available=executable is not None,
                            sha256=actual,matches_frozen_pin=actual==frozen['sha256']))
    return dict(interpreter=copy.deepcopy(runtime['interpreter']),
                external_readers=copy.deepcopy(runtime['external_readers']),
                current_interpreter=dict(available=True,version=sys.version,sha256=current_sha,
                                         matches_frozen_pin=current_sha==runtime['interpreter']['executable_sha256']),
                current_external_readers=readers,binaries_vendored=False,
                compatible_runtime_required=True,compatibility_basis='full_typed_replay_on_current_runtime')


def _b4_pin_shape(pin):
    if not isinstance(pin,dict) or set(pin)!={'path','sha256','bytes'}:
        raise ValueError('Invalid B4 file pin schema')
    batch._check_pin(pin)


def _validate(receipt, *, state=None, derived=None):
    if not isinstance(receipt,PredictionReceipt):raise ValueError('External PredictionReceipt required')
    if not isinstance(receipt.path,(str,Path)):raise ValueError('Invalid prediction receipt path')
    path=Path(receipt.path)
    if not path.is_absolute() or path.name!='predictions.json':raise ValueError('Absolute predictions.json receipt path required')
    path=_plain_path(path);root=path.parent
    if not isinstance(receipt.sha256,str) or not batch.SHA.fullmatch(receipt.sha256) or type(receipt.bytes) is not int or receipt.bytes<0:raise ValueError('Invalid prediction receipt')
    if not path.is_file() or path.stat().st_size!=receipt.bytes or batch.digest(path)!=receipt.sha256:raise ValueError('Prediction receipt SHA/bytes mismatch')
    manifest=_strict_load(path)
    if not isinstance(manifest,dict) or set(manifest)!=profiles.CONTRACTS['predictions']['ROOT_KEYS'] or manifest['schema_version']!=profiles.CONTRACTS['predictions']['VERSION'] or manifest['prediction_policy']!=profiles.CONTRACTS['predictions']['POLICY'] or manifest['scientific_status']!='pending_human' or manifest['analysis_ready'] is not False:raise ValueError('Unknown/invalid prediction manifest schema')
    head=manifest['head']
    if not isinstance(head,dict) or set(head)!={'generation','event_sha256'} or type(head['generation']) is not int or head['generation']<0 or not isinstance(head['event_sha256'],str) or not batch.SHA.fullmatch(head['event_sha256']):
        raise ValueError('Invalid B4 head schema')
    if not isinstance(manifest['run_id'],str) or not manifest['run_id']:
        raise ValueError('Invalid B4 run identity')
    batch._utc(manifest['frozen_at'])
    if not isinstance(manifest['files'],list) or not isinstance(manifest['tool_pins'],list):raise ValueError('Invalid B4 pin lists')
    for pin in manifest['tool_pins']+[manifest['protocol_index'],manifest['field_view']]:_b4_pin_shape(pin)
    names=[]
    for pin in manifest['files']:
        _b4_pin_shape(pin);names.append(pin['path'])
    expected_paths=_path_set(names)
    if 'predictions.json' in expected_paths:raise ValueError('Self pin forbidden')
    if _path_set(batch._files(root))!=expected_paths|{'predictions.json'}:raise ValueError('Prediction file closure differs')
    for pin in manifest['files']:batch._verify(root,pin)
    archive_id=profiles.match_archive_profile(root,manifest['tool_pins'],'predictions',scripts=SCRIPTS,evaluator=Path(__file__).resolve())
    contract=profiles.archive_contract(archive_id,'predictions')
    if manifest['limitations']!=contract['LIMITATIONS'] or manifest['schema_version']!=contract['VERSION'] or manifest['prediction_policy']!=contract['POLICY'] or set(manifest)!=contract['ROOT_KEYS']:raise ValueError('Invalid archived prediction contract')
    toolpins=manifest['tool_pins'];tools=[Path(p['path']).name for p in toolpins]
    run=root/'run'
    runtime_id=profiles.match_runtime_profile(run,batch.load(batch._safe(run,'runtime.json')),scripts=SCRIPTS)
    profiles.admit_pair(runtime_id,archive_id,manifest['prediction_policy'],profiles.DERIVATION)
    if (run/'.writer.lock').exists():raise ValueError('Writer lock prevents closed freeze')
    state=state or _trusted_run(run)
    if any(item['active'] for item in state['jobs'].values()):raise ValueError('Active producer prevents closed freeze')
    current,history,protocols,fields=derived or _derive(run,state)
    if batch.canonical(manifest['head'])!=batch.canonical(state['head']) or manifest['run_id']!=state['manifest']['run_id'] or batch.canonical(manifest['current_slots'])!=batch.canonical(current) or batch.canonical(manifest['history'])!=batch.canonical(history):raise ValueError('Derived current/history binding differs')
    for key,name,value in (('protocol_index','protocols.json',protocols),('field_view','prediction-fields.json',fields)):
        if batch.canonical(manifest[key])!=batch.canonical(batch._pin(root,name)):raise ValueError('Derived sideview pin differs')
        if batch.canonical(_strict_load(root/name))!=batch.canonical(value):raise ValueError('Derived content differs from trusted replay: '+name)
    expected={'run/'+name for name in batch._files(run)}|{'toolchain/'+name for name in tools}|{'protocols.json','prediction-fields.json'}
    if set(names)!=expected:raise ValueError('Prediction has unowned/unlisted files')
    return dict(
        validated=True,
        schema_version=VERSION,
        prediction_policy=POLICY,
        runtime_profile_id=runtime_id,
        archive_profile_id=archive_id,
        derivation_contract_id=profiles.DERIVATION,
        replay_mode='current_trusted_frozen_artifact_replay',
        receipt=dict(path=str(path),sha256=receipt.sha256,bytes=receipt.bytes),
        run_id=state['manifest']['run_id'],
        head=state['head'],
        current_slots=current,
        history=history,
        protocol_index=protocols,
        fieldview=fields,
        runtime_requirements=_runtime_requirements(state['runtime']),
        scientific_status='pending_human',
        analysis_ready=False,
    )


def validate_predictions(receipt):
    """Verify external anchor, exact closure, trusted full B1 replay and all views."""
    return _validate(receipt)


def freeze_predictions(validated_b1_run,out):
    """Validate a B1 path ourselves; publish the complete closed run atomically."""
    run,out=batch._collector_paths(validated_b1_run,out)
    with batch._writer(run):
        state=_trusted_run(run)
        if any(item['active'] for item in state['jobs'].values()):raise ValueError('Active producer prevents closed freeze')
        before=[pin for pin in batch._pins(run) if pin['path']!='.writer.lock']
        with batch._new_output(out) as stage:
            shutil.copytree(run,stage/'run',ignore=lambda directory,names:['.writer.lock'] if Path(directory)==run else [])
            copied=_trusted_run(stage/'run')
            if copied['head']!=state['head'] or batch.load(run/'head.json')!=state['head'] or before!=batch._pins(stage/'run') or before!=[pin for pin in batch._pins(run) if pin['path']!='.writer.lock']:raise ValueError('Run changed during prediction copy')
            current,history,protocols,fields=derived=_derive(stage/'run',copied)
            batch._write(stage/'protocols.json',protocols);batch._write(stage/'prediction-fields.json',fields)
            (stage/'toolchain').mkdir()
            for name,path in _tools().items():shutil.copyfile(path,stage/'toolchain'/name)
            tools=[batch._pin(stage,'toolchain/'+name) for name in _tools()]
            batch._write(stage/'predictions.json',dict(
                schema_version=VERSION,
                prediction_policy=POLICY,
                run_id=copied['manifest']['run_id'],
                head=copied['head'],
                frozen_at=batch.now(),
                current_slots=current,
                history=history,
                protocol_index=batch._pin(stage,'protocols.json'),
                field_view=batch._pin(stage,'prediction-fields.json'),
                files=batch._pins(stage),
                tool_pins=tools,
                limitations=LIMITATIONS,
                scientific_status='pending_human',
                analysis_ready=False,
            ))
            receipt=PredictionReceipt(str(stage/'predictions.json'),batch.digest(stage/'predictions.json'),(stage/'predictions.json').stat().st_size)
            _validate(receipt,state=copied,derived=derived)
            # A producer violating the lock while deriving must not publish.
            if before!=[pin for pin in batch._pins(run) if pin['path']!='.writer.lock']:raise ValueError('Run changed before prediction publication')
    return PredictionReceipt(str(out/'predictions.json'),receipt.sha256,receipt.bytes)


# B4B is deliberately separate from the immutable B4A normalization above.
EVALUATION_VERSION = 'extraction-evaluation/1'
EVALUATION_DERIVATION = 'source-bound-scoped-evaluation/1'
EVALUATION_OPTIONS = dict(context_adapter='candidate-target-context/1',numeric='Decimal_exact',
                          matching='full_context_stable_one_to_one/1',reference='extraction-reference/1',
                          graph='disabled_without_supported_prediction_representation_and_actual_approval',analysis_ready=False)

GRAPH_EVALUATION_VERSION = 'extraction-evaluation/2'
GRAPH_EVALUATION_DERIVATION = 'source-bound-scoped-graph-evaluation/2'
GRAPH_EVALUATION_OPTIONS = dict(EVALUATION_OPTIONS,graph='current-raster-y-mean/1',graph_view='evaluation-graph-view/1',approval_view='evaluation-approval-view/1',reference_completion='field_or_graph/1')

@dataclass(frozen=True)
class EvaluationReceipt:
    """External report identity; move its path while retaining SHA/bytes."""
    path: str
    sha256: str
    bytes: int


def _load_reference(path,protocol_index,graph_mode=False):
    import evaluation_reference
    return evaluation_reference.load_reference(path,path.parent,protocol_index,_strict_load,_path_set,graph_mode=graph_mode)


def _evaluation_inputs(receipt,protocol,graph_mode=True):
    import evaluation_context
    import evaluation_reference
    validated=validate_predictions(receipt);root=Path(receipt.path).parent
    protocol=_plain_path(protocol)
    if not protocol.is_file():raise ValueError('Requested protocol index does not exist')
    expected=_strict_load(root/'protocols.json')
    if protocol.read_bytes()!=(root/'protocols.json').read_bytes():raise ValueError('Pinned protocol index must be byte-identical to sealed freeze')
    # Per-job protocols were already bound by historical/full trusted replay.
    rules_path=batch._safe(root,expected['numeric_rules_pin']['path'])
    rules=evaluation_reference.validate_rules(_strict_load(rules_path))
    view=evaluation_context.derive(root,validated)
    if not graph_mode:
        import evaluation_graph
        if rules['schema_version']!='numeric-rules/1' or any('graph_output_contract' in evaluation_graph.effective_target(_strict_load(batch._safe(root,r['protocol_pin']['path']))) for r in validated['protocol_index']['revisions']):raise ValueError('Graph declarations/actual policy require evaluation derivation /2')
        evaluation_graph.derive(root,validated,rules,{'validated_metadata':[]},[],_strict_load)
    if graph_mode:
        import evaluation_graph
        approval,declarations=evaluation_graph.derive_policy(root,validated,rules,_strict_load)
        graph=evaluation_graph.derive(root,validated,rules,approval,declarations,_strict_load)
        validated.update(_graph_mode=bool(declarations or rules['schema_version']=='numeric-rules/2'),_graph_view=graph,_approval_view=approval,_graph_rules=rules)
    return validated,view


def _evaluation_families(index,effective_source=None):
    """Retain byte-overlap and explicit B0 identity hints; never certify identity."""
    declared={};declarations=[]
    for revision in index['revisions']:
        row={name:copy.deepcopy(revision[name]) for name in ('job_id','paper_id','revision','split','family_grouping')}
        declarations.append(row);grouping=revision['family_grouping']
        if not isinstance(grouping,dict):continue
        for component in ('paper_group_id','experiment_family_id'):
            value=grouping.get(component)
            if isinstance(value,str) and value.strip():declared.setdefault((component,value),[]).append(row)
    overlaps=[]
    for (component,value),rows in sorted(declared.items()):
        if len({r['split'] for r in rows})>1:
            overlaps.append(dict(component=component,declared_id=value,revisions=rows,status='declared_cross_split_overlap_hint',automatic_merge=False,independence_certified=False))
    source=copy.deepcopy(index['cross_split_source_overlap'] if effective_source is None else effective_source);blocked=bool(source or overlaps)
    return dict(status='blocked' if blocked else 'pending',cross_split_source_overlap=source,declared_cross_split_overlap=overlaps,
                declarations=declarations,independence_certified=False,
                reasons=['Cross-split source bytes or declared paper/experiment family overlap retained; no automatic merge or independence certification.'] if blocked else ['Family identity and actual independent-sample review remain pending.'])


def _freeze_validation(validated,root,graph_mode):
    result=dict(validated=True,full_graph_replayed=True,head=validated['head'])
    if graph_mode:
        runtime=_strict_load(Path(root)/'run/runtime.json');archive=_strict_load(Path(root)/'predictions.json')
        result.update(runtime_inventory_sha256=hashlib.sha256(batch.canonical(runtime['skill']['module_pins'])).hexdigest(),
                      archive_inventory_sha256=hashlib.sha256(batch.canonical(archive['tool_pins'])).hexdigest())
    else:result.update(runtime_profile_id=validated['runtime_profile_id'],archive_profile_id=validated['archive_profile_id'])
    return result


def _evaluation_result(root,validated,view,reference,graph_mode=False):
    import evaluation_reference as ref
    if graph_mode and reference is not None and reference['eligible_human'] and reference['synthetic'] is not True and batch.load(Path(root)/'run/manifest.json').get('synthetic') is not False:raise ValueError('NEWV2 actual-human scientific evaluation requires an explicit actual run')
    revisions={(r['job_id'],r['revision']):r for r in validated['protocol_index']['revisions']}
    views={tuple(row['claim_key']):row for row in view['claims']}
    rows=[]
    for claim in validated['fieldview']['claims']:
        if not claim['selected']:continue
        row=copy.deepcopy(claim);overlay=views[tuple(row['claim_key'])]
        if row['claim_kind']=='candidate':
            row['assertion_state']={'reported':'known','not_reported':'absence_claim','unclear':'unknown','unreadable':'unreadable','not_applicable':'not_applicable'}.get(row['original_value_status'],'unknown')
            evidence_ids={f['evidence_id'] for f in (row['original_assertion'].get('token') or {}).get('fragments',[])}
            row['field_physical_locators']=[e for e in row['physical_locators'] if e['evidence_id'] in evidence_ids]
        else:row['field_physical_locators']=row['physical_locators']
        row.update(effective_context=overlay['effective_context'],context_blockers=overlay['context_blockers'],split=revisions[(row['job_id'],row['revision'])]['split'])
        rows.append(row)
    required=sum(r['review_state'] not in ('human_confirmed',) or bool(r['context_blockers']) or bool(r['blocked_reasons']) or bool(r['questions']) or any(a['state']=='unknown' for a in r['effective_context'].values()) for r in rows)
    engineering=dict(review_required_fraction=ref.metric(required,len(rows),['Engineering claim review requirement; not scientific accuracy.']))
    empty={name:ref.metric(reasons=['No eligible actual human reference.'],eligible=False) for name in ref.METRICS}
    # Emit atomic strata even when a run is queued or no field claims exist.
    atomic_keys={(r['paper_id'],r['effective_context']['protocol_sha256']['value'],r['split'],r['field']) for r in rows}
    if reference:
        atomic_keys.update((s['paper_id'],s['protocol_sha256'],s['split'],s['field']) for s in reference['scopes'].values())
    null_strata=[dict(partition='atomic',paper_id=p,protocol_sha256=h,split=s,field=f,metrics=copy.deepcopy(empty)) for p,h,s,f in sorted(atomic_keys)]
    matching=dict(paired=0,pairs=[],coverage=[],unlabelled_claim_keys=[r['claim_key'] for r in rows],identity_rule='full_context_before_values; stable artifact/pointer/job/revision/attempt order; one_to_one',duplicates_preserved=True)
    synthetic=dict(status='not_run',strata=[],graph_diagnostics=dict(status='not_evaluable',errors=[],reasons=['No synthetic graph prediction/reference pairing requested.']))
    strata=null_strata;human=False;label='absent';reference_reasons=['Actual external human reference not supplied.']
    if reference:
        label=reference['label'];human=reference['eligible_human'];reference_reasons=reference['eligibility_reasons']
        compared=ref.compare(rows,reference);matching=compared['matching']
        if reference['synthetic']:
            if batch.load(Path(root)/'run/manifest.json').get('synthetic') is not True:raise ValueError('Synthetic software evidence requires a declared synthetic run')
            synthetic.update(status='computed_synthetic_only',strata=compared['strata'])
        elif human:strata=compared['strata']
    actual_graph=None
    if graph_mode:
        import evaluation_graph
        graph_count=len(validated['_graph_view']['predictions'])
        engineering['graph_review_required_fraction']=ref.metric(graph_count,graph_count,['Current graph picks remain unreviewed predictions; policy approval is not point-truth review.'])
        graph=evaluation_graph.compare(validated['_graph_view'],validated['_approval_view'],validated['_graph_rules'],reference)
        if reference and reference['synthetic']:
            synthetic['graph_diagnostics']=graph
            if graph['errors']:synthetic['status']='computed_synthetic_only'
        else:actual_graph=graph
    family_gate=_evaluation_families(validated['protocol_index'],validated['_approval_view']['effective_scientific_source_overlap'] if graph_mode else None);family=family_gate['status']=='blocked'
    slots=[]
    for slot in validated['current_slots']:
        revision=revisions[(slot['job_id'],slot['revision'])]
        slots.append(dict(copy.deepcopy(slot),split=revision['split'],protocol_sha256=revision['protocol_pin']['sha256'],missing_materials=copy.deepcopy(revision['missing_materials'])))
    pending=any(s['status'] not in ('succeeded',) for s in slots)
    critical={name:sum(m['denominator']-m['numerator'] for s in strata if s['partition']=='atomic' for metric_name,m in s['metrics'].items() if metric_name==name) for name in ('author_direct_decimal_exact','role_correct','unit_correct','n_tier_correct','source_correct','origin_correct')}
    if actual_graph:
        critical['graph_within_approved_range']=actual_graph['within_approved_range']['denominator']-actual_graph['within_approved_range']['numerator']
        critical['graph_missing_required_points']=len(actual_graph['missing_required_reference_ids'])
    release_blocked=bool(family) or human and any(critical.values())
    result=dict(synthetic=batch.load(Path(root)/'run/manifest.json').get('synthetic') is True,
                engineering_status='passed',corpus_status='partial' if pending or graph_mode and validated['_graph_view']['coverage_gaps'] else 'complete_traceable_results',
                metrics_status='partial' if human and (any(m['denominator'] for s in strata for m in s['metrics'].values()) or actual_graph and actual_graph['within_approved_range']['denominator']) else 'not_evaluable',
                scientific_status='blocked' if release_blocked else 'pending_scientific_gates' if human else 'pending_human',
                reference_gate=dict(status='passed' if human else 'pending',label=label,eligible_actual_human=human,
                                    reasons=reference_reasons or ([] if human else ['Synthetic/AI/absent inputs do not supply actual human scientific truth.']),
                                    identity_assurance='Declared records/bytes checked; actual person identity and sincerity not authenticated.'),
                family_gates=family_gate,scientific_gates=copy.deepcopy(validated['protocol_index']['scientific_gates']),
                release_gate=dict(status='blocked' if release_blocked else 'pending',covered_critical_errors=critical,
                                  reasons=['Cross-split overlap or covered critical semantic/numeric errors block release.'] if release_blocked else ['Formal scientific protocol/H/family release gates remain separate from covered arithmetic.']),
                independent_heldout_claim='blocked' if family else 'pending',current_slots=slots,
                history=copy.deepcopy(validated['history']),strata=strata,engineering_metrics=engineering,
                synthetic_software_evidence=synthetic,matching=matching,
                graph_diagnostics=dict(status='not_evaluable',errors=[],within_approved_range=ref.metric(reasons=['Actual graph image/point/axes/pre-view approved rule and supported prediction representation required.']),
                                       absolute_error_lexical=None,statistical_CI=None,
                                       reasons=['No supported graph prediction representation paired with independently recorded image/panel/axes/point and pre-view actual human approved frozen range.','B4A complete final-dataset snapshots and implicit graph values remain unsupported.']),
                analysis_ready=False)
    if actual_graph is not None:result['graph_diagnostics']=actual_graph
    return result


def _evaluation_out(receipt,reference,out):
    root,out=batch._collector_paths(Path(receipt.path).parent,out)
    if out.exists():raise ValueError('Evaluation output already exists')
    if any(all((parent/name).is_file() for name in ('manifest.json','runtime.json','head.json')) for parent in out.parents):raise ValueError('Evaluation output cannot be inside a B1 run')
    if reference is not None:
        reference=_plain_path(reference)
        if not reference.is_file():raise ValueError('Requested reference path does not exist')
        batch._collector_paths(reference.parent,out)
    return root,reference,out


def evaluate_predictions(receipt,reference_manifest,pinned_protocol_index,out):
    """Replay predictions/context/rules first; score only explicit external scope.

    Returned closed output includes byte-identical input copies. Report validation
    uses the current trusted implementation of EVALUATION_DERIVATION, never saved
    evaluator code as its own authority. Saved tool bytes are historical evidence.
    """
    if not isinstance(receipt,PredictionReceipt):raise ValueError('External PredictionReceipt required')
    root,reference_path,out=_evaluation_out(receipt,reference_manifest,out)
    validated,view=_evaluation_inputs(receipt,pinned_protocol_index)
    graph_mode=validated['_graph_mode']
    first_access=batch.now() if reference_path is not None else None
    reference_before=batch._pins(reference_path.parent) if reference_path else None
    reference=_load_reference(reference_path,validated['protocol_index'],graph_mode=True) if reference_path is not None and graph_mode else _load_reference(reference_path,validated['protocol_index']) if reference_path is not None else None
    if reference_path and reference_before!=batch._pins(reference_path.parent):raise ValueError('Reference input changed during first access')
    result=_evaluation_result(root,validated,view,reference,graph_mode)
    before=batch._pins(root)
    with batch._new_output(out) as stage:
        shutil.copytree(root,stage/'prediction')
        if reference_path:shutil.copytree(reference_path.parent,stage/'reference')
        (stage/'implementation').mkdir()
        for name,path in _tools().items():shutil.copyfile(path,stage/'implementation'/name)
        implementation=[batch._pin(stage,'implementation/'+name) for name in _tools()]
        options=copy.deepcopy(GRAPH_EVALUATION_OPTIONS if graph_mode else EVALUATION_OPTIONS);batch._write(stage/'options.json',options)
        batch._write(stage/'context-view.json',view)
        batch._write(stage/'protocols.json',validated['protocol_index'])
        if graph_mode:
            batch._write(stage/'graph-view.json',validated['_graph_view']);batch._write(stage/'approval-view.json',validated['_approval_view'])
        report=dict(schema_version=GRAPH_EVALUATION_VERSION if graph_mode else EVALUATION_VERSION,derivation_contract=GRAPH_EVALUATION_DERIVATION if graph_mode else EVALUATION_DERIVATION,created_at=batch.now(),
                    prediction_receipt=dict(path='prediction/predictions.json',sha256=receipt.sha256,bytes=receipt.bytes),
                    original_prediction_receipt=dict(path=str(receipt.path),sha256=receipt.sha256,bytes=receipt.bytes),
                    protocol_pin=batch._pin(stage,'protocols.json'),reference_pin=batch._pin(stage,'reference/'+reference_path.name) if reference_path else None,
                    context_view_pin=batch._pin(stage,'context-view.json'),options_pin=batch._pin(stage,'options.json'),
                    frozen_at=batch.load(root/'predictions.json')['frozen_at'],
                    freeze_validation=_freeze_validation(validated,root,graph_mode),
                    reference_access=dict(status='read' if reference_path else 'not_requested',first_access_at=first_access,
                                          method='local_read_after_freeze_context_rules_validation' if reference_path else 'none',
                                          declaration_exposure=copy.deepcopy(reference['manifest']['method']) if reference else None,
                                          previous_access='Not independently established; timestamps and declarations are not proof of no previous exposure.'),
                    evaluator_runtime=dict(implementation_pins=implementation,options_sha256=hashlib.sha256(batch.canonical(options)).hexdigest(),
                                           interpreter=dict(version=sys.version,executable_sha256=batch.digest(Path(sys.executable).resolve())),
                                           readers=validated['runtime_requirements']['current_external_readers'],
                                           saved_code_authority='Historical bytes only; validation rederives with current trusted compatible contract.'),
                    portability=dict(mode='closed_byte_identical_inputs',external_runtime_required=True,interpreter_and_reader_binaries_vendored=False,
                                     replay='Current trusted validate_evaluation with matching supported derivation/options; saved implementation is never executed.'),
                    limitations=['Covered arithmetic does not establish publication completeness, actual human identity, family independence or scientific release.',
                                 'Synthetic ratios are software evidence only; real scientific metrics remain null without eligible external human records.',
                                 'Source-bound context declarations remain predictions, not source truth.',
                                 'Binaries are not vendored; compatible runtime is required for full typed replay.'],
                    files=[])
        if graph_mode:
            import evaluation_graph
            report['evaluator_runtime']['graph_decoder']=evaluation_graph.decoder_metadata(validated['_graph_view'])
        if graph_mode:report.update(graph_view_pin=batch._pin(stage,'graph-view.json'),approval_view_pin=batch._pin(stage,'approval-view.json'))
        report.update(result)
        report['files']=batch._pins(stage);batch._write(stage/'evaluation.json',report)
        if batch._pins(root)!=before or reference_path and batch._pins(reference_path.parent)!=reference_before:raise ValueError('Evaluation input changed during publication')
        report_receipt=EvaluationReceipt(str(stage/'evaluation.json'),batch.digest(stage/'evaluation.json'),(stage/'evaluation.json').stat().st_size)
        validate_evaluation(report_receipt)
    return EvaluationReceipt(str(out/'evaluation.json'),report_receipt.sha256,report_receipt.bytes)


def validate_evaluation(receipt):
    """Verify closed report and rederive context, pairing, denominators and gates."""
    if not isinstance(receipt,EvaluationReceipt) or not isinstance(receipt.path,(str,Path)) or type(receipt.bytes) is not int or receipt.bytes<0 or not isinstance(receipt.sha256,str) or not batch.SHA.fullmatch(receipt.sha256):raise ValueError('External EvaluationReceipt required')
    path=Path(receipt.path)
    if not path.is_absolute() or path.name!='evaluation.json':raise ValueError('Absolute evaluation.json receipt path required')
    path=_plain_path(path);root=path.parent
    if not path.is_file() or path.stat().st_size!=receipt.bytes or batch.digest(path)!=receipt.sha256:raise ValueError('Evaluation receipt SHA/bytes mismatch')
    report=_strict_load(path)
    from evaluation_context import shape,text,array
    result_keys={'synthetic','engineering_status','corpus_status','metrics_status','scientific_status','reference_gate','family_gates','scientific_gates','release_gate','independent_heldout_claim','current_slots','history','strata','engineering_metrics','synthetic_software_evidence','matching','graph_diagnostics','analysis_ready'}
    keys={'schema_version','derivation_contract','created_at','prediction_receipt','original_prediction_receipt','protocol_pin','reference_pin','context_view_pin','options_pin','frozen_at','freeze_validation','reference_access','evaluator_runtime','portability','limitations','files'}|result_keys
    if not isinstance(report,dict):raise ValueError('Unsupported evaluation report object')
    graph_mode=report.get('schema_version')==GRAPH_EVALUATION_VERSION and report.get('derivation_contract')==GRAPH_EVALUATION_DERIVATION
    if graph_mode:keys|={'graph_view_pin','approval_view_pin'}
    if not isinstance(report,dict) or set(report)!=keys or (not graph_mode and (report['schema_version']!=EVALUATION_VERSION or report['derivation_contract']!=EVALUATION_DERIVATION)) or report['analysis_ready'] is not False:raise ValueError('Unsupported evaluation report schema/derivation')
    batch._utc(report['created_at']);batch._utc(report['frozen_at'])
    for pin in array(report['files'],'evaluation files'):_b4_pin_shape(pin);batch._verify(root,pin)
    names=[p['path'] for p in report['files']]
    if _path_set(names)!=_path_set(batch._files(root))-{'evaluation.json'}:raise ValueError('Evaluation report file closure differs')
    for name in ('protocol_pin','context_view_pin','options_pin'):
        _b4_pin_shape(report[name]);batch._verify(root,report[name])
    for key,filename in (('protocol_pin','protocols.json'),('context_view_pin','context-view.json'),('options_pin','options.json')):
        if report[key]!=batch._pin(root,filename):raise ValueError('Report sideview pin differs: '+key)
    runtime=report['evaluator_runtime']
    shape(runtime,{'implementation_pins','options_sha256','interpreter','readers','saved_code_authority'}|({'graph_decoder'} if graph_mode else set()),'evaluation runtime')
    shape(runtime['interpreter'],('version','executable_sha256'),'evaluation interpreter')
    text(runtime['interpreter']['version'],'interpreter version')
    if not isinstance(runtime['interpreter']['executable_sha256'],str) or not batch.SHA.fullmatch(runtime['interpreter']['executable_sha256']):raise ValueError('Invalid evaluator interpreter hash')
    for reader in array(runtime['readers'],'evaluation readers'):
        shape(reader,('name','available','sha256','matches_frozen_pin'),'evaluation reader');text(reader['name'],'reader name')
        if type(reader['available']) is not bool or type(reader['matches_frozen_pin']) is not bool or reader['sha256'] is not None and (not isinstance(reader['sha256'],str) or not batch.SHA.fullmatch(reader['sha256'])):raise ValueError('Invalid evaluator reader evidence')
    if runtime['saved_code_authority']!='Historical bytes only; validation rederives with current trusted compatible contract.':raise ValueError('Unsupported saved code authority')
    implementation=array(runtime['implementation_pins'],'evaluation implementation pins')
    for pin in implementation:
        _b4_pin_shape(pin);batch._verify(root,pin)
        if len(Path(pin['path']).parts)!=2 or Path(pin['path']).parts[0]!='implementation' or Path(pin['path']).suffix!='.py':raise ValueError('Invalid saved implementation path')
    if len({p['path'] for p in implementation})!=len(implementation) or 'implementation/evaluate_extraction.py' not in {p['path'] for p in implementation}:raise ValueError('Incomplete/duplicate evaluator implementation inventory')
    shape(report['reference_access'],('status','first_access_at','method','declaration_exposure','previous_access'),'reference access')
    text(report['reference_access']['previous_access'],'previous access limitation')
    expected_portability=dict(mode='closed_byte_identical_inputs',external_runtime_required=True,interpreter_and_reader_binaries_vendored=False,
                             replay='Current trusted validate_evaluation with matching supported derivation/options; saved implementation is never executed.')
    if batch.canonical(report['portability'])!=batch.canonical(expected_portability):raise ValueError('Unsupported report portability contract')
    for limitation in array(report['limitations'],'evaluation limitations'):text(limitation,'evaluation limitation')
    if report['prediction_receipt']['path']!='prediction/predictions.json':raise ValueError('Invalid local prediction receipt path')
    p=report['prediction_receipt'];_b4_pin_shape(p)
    original=report['original_prediction_receipt']
    if not isinstance(original,dict) or set(original)!={'path','sha256','bytes'} or not isinstance(original['path'],str) or not Path(original['path']).is_absolute() or (original['sha256'],original['bytes'])!=(p['sha256'],p['bytes']):raise ValueError('Original prediction anchor differs')
    local=PredictionReceipt(str(root/p['path']),p['sha256'],p['bytes'])
    validated,view=_evaluation_inputs(local,root/report['protocol_pin']['path'],graph_mode=graph_mode)
    if graph_mode:
        for key,name,derived in (('graph_view_pin','graph-view.json',validated['_graph_view']),('approval_view_pin','approval-view.json',validated['_approval_view'])):
            _b4_pin_shape(report[key]);batch._verify(root,report[key])
            if report[key]!=batch._pin(root,name) or batch.canonical(_strict_load(root/name))!=batch.canonical(derived):raise ValueError('Graph/approval sideview differs from current trusted rederivation')
    current_decoder=None
    if graph_mode:
        import evaluation_graph
        from evaluation_context import text
        saved=runtime['graph_decoder'];shape(saved,('name','required','available','version','vendored'),'historical graph decoder')
        current_decoder=evaluation_graph.decoder_metadata(validated['_graph_view'])
        if saved['name']!='Pillow' or saved['vendored'] is not False or saved['required'] is not current_decoder['required']:raise ValueError('Graph decoder requirement mismatch')
        if saved['required']:
            if saved['available'] is not True:raise ValueError('Graph decoder was unavailable during claimed replay')
            text(saved['version'],'historical graph decoder version')
        elif saved['available'] is not None or saved['version'] is not None:raise ValueError('Unrequested graph decoder must not assert a measurement')
    expected_validation=_freeze_validation(validated,root/'prediction',graph_mode)
    # Immutable B4B1 reports recorded these exact creator-local profile names.
    # Current replay recognizes their complete Git-pinned inventories as legacy;
    # permit only those two explicit historical names, never rewrite the report.
    if not isinstance(report['freeze_validation'],dict):raise ValueError('Invalid freeze replay evidence')
    if not graph_mode:
        for key,legacy,created in (('runtime_profile_id','legacy-b4b1-runtime','current-runtime'),('archive_profile_id','legacy-b4b1-predictions','current-predictions')):
            if expected_validation[key]==legacy and report['freeze_validation'].get(key)==created:expected_validation[key]=created
    if batch.canonical(report['freeze_validation'])!=batch.canonical(expected_validation):raise ValueError('Freeze replay evidence mismatch')
    if batch.canonical(view)!=batch.canonical(_strict_load(root/report['context_view_pin']['path'])):raise ValueError('Evaluation context differs from trusted rederivation')
    options=_strict_load(root/report['options_pin']['path'])
    if batch.canonical(options)!=batch.canonical(GRAPH_EVALUATION_OPTIONS if graph_mode else EVALUATION_OPTIONS) or report['evaluator_runtime']['options_sha256']!=hashlib.sha256(batch.canonical(options)).hexdigest():raise ValueError('Unsupported evaluation options')
    refpin=report['reference_pin'];reference=None
    reference_names=set()
    if refpin is not None:
        _b4_pin_shape(refpin);reference_path=batch._verify(root,refpin)
        if not refpin['path'].startswith('reference/'):raise ValueError('Invalid reference input location')
        reference=_load_reference(reference_path,validated['protocol_index'],graph_mode=True) if graph_mode else _load_reference(reference_path,validated['protocol_index'])
        reference_names={'reference/'+p for p in batch._files(root/'reference')}
        batch._utc(report['reference_access']['first_access_at'])
        if report['reference_access']['status']!='read' or report['reference_access']['method']!='local_read_after_freeze_context_rules_validation' or report['reference_access']['declaration_exposure']!=reference['manifest']['method']:raise ValueError('Reference exposure/history mismatch')
        if not datetime.fromisoformat(report['frozen_at'])<=datetime.fromisoformat(report['reference_access']['first_access_at'])<=datetime.fromisoformat(report['created_at']):raise ValueError('Invalid evaluation/reference UTC sequence')
    elif report['reference_access']['status']!='not_requested' or report['reference_access']['method']!='none' or report['reference_access']['first_access_at'] is not None or report['reference_access']['declaration_exposure'] is not None:raise ValueError('Absent reference access mismatch')
    expected_names={'prediction/'+p for p in batch._files(root/'prediction')}|reference_names|{p['path'] for p in implementation}|{'context-view.json','protocols.json','options.json'}
    if graph_mode:expected_names|={'graph-view.json','approval-view.json'}
    if set(names)!=expected_names:raise ValueError('Evaluation has unowned files')
    if report['frozen_at']!=batch.load(root/'prediction/predictions.json')['frozen_at']:raise ValueError('Freeze time mismatch')
    derived=_evaluation_result(root/'prediction',validated,view,reference,graph_mode)
    if any(batch.canonical(report[k])!=batch.canonical(derived[k]) for k in result_keys):raise ValueError('Evaluation result differs from current trusted rederivation')
    result=dict(validated=True,schema_version=report['schema_version'],derivation_contract=report['derivation_contract'],replay='current_trusted_contract_rederivation',analysis_ready=False)
    if graph_mode:result['current_graph_decoder']=current_decoder
    return result


class _ArgumentParser(argparse.ArgumentParser):
    def error(self,message):
        print(json.dumps(dict(validated=False,stage='arguments',reason=message)),file=sys.stderr)
        raise SystemExit(2)


@dataclass(frozen=True)
class AnnotationKitReceipt:
    """Externally retained own-kit identity, independent of prediction identity."""
    path: str
    sha256: str
    bytes: int


@dataclass(frozen=True)
class AnnotationKitsReceipt:
    """Outside controller binding a prediction freeze and two reader payloads."""
    path: str
    sha256: str
    bytes: int


def build_annotation_kits(receipt,out):
    """Build two fresh closed reader kits after full trusted freeze validation."""
    import annotation_kits
    return annotation_kits.build(receipt,out,sys.modules[__name__])


def validate_annotation_kit(receipt):
    """Validate an independently moved kit with its external own-kit receipt."""
    import annotation_kits
    return annotation_kits.validate(receipt,sys.modules[__name__])


def main():
    parser=_ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('freeze');p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    p=sub.add_parser('validate');p.add_argument('--predictions',required=True,type=Path);p.add_argument('--predictions-sha256',required=True)
    p=sub.add_parser('evaluate');p.add_argument('--predictions',required=True,type=Path);p.add_argument('--predictions-sha256',required=True);p.add_argument('--protocol',required=True,type=Path);p.add_argument('--reference',type=Path);p.add_argument('--out',required=True,type=Path)
    p=sub.add_parser('validate-evaluation');p.add_argument('--report',required=True,type=Path);p.add_argument('--report-sha256',required=True)
    p=sub.add_parser('kits');p.add_argument('--predictions',required=True,type=Path);p.add_argument('--predictions-sha256',required=True);p.add_argument('--out',required=True,type=Path)
    p=sub.add_parser('validate-kit');p.add_argument('--kit',required=True,type=Path);p.add_argument('--kit-sha256',required=True)
    args=parser.parse_args()
    try:
        if args.command=='freeze':
            receipt=freeze_predictions(args.run,args.out);result=dict(path=receipt.path,sha256=receipt.sha256,bytes=receipt.bytes)
        elif args.command=='validate-kit':
            path=args.kit.absolute();result=validate_annotation_kit(AnnotationKitReceipt(str(path),args.kit_sha256,path.stat().st_size))
        elif args.command=='kits':
            path=args.predictions.absolute();receipt=build_annotation_kits(PredictionReceipt(str(path),args.predictions_sha256,path.stat().st_size),args.out);result=dict(path=receipt.path,sha256=receipt.sha256,bytes=receipt.bytes)
        elif args.command=='validate-evaluation':
            path=args.report.absolute();result=validate_evaluation(EvaluationReceipt(str(path),args.report_sha256,path.stat().st_size))
        else:
            path=args.predictions.absolute();result=validate_predictions(PredictionReceipt(str(path),args.predictions_sha256,path.stat().st_size))
            if args.command=='evaluate':
                receipt=evaluate_predictions(PredictionReceipt(str(path),args.predictions_sha256,path.stat().st_size),args.reference,args.protocol,args.out)
                result=dict(path=receipt.path,sha256=receipt.sha256,bytes=receipt.bytes)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False));return 0
    except (ValueError,OSError,TypeError,KeyError,ImportError,RuntimeError) as exc:
        diagnostic=dict(validated=False,stage={'freeze':'prediction_freeze','validate':'prediction_validation','evaluate':'evaluation','validate-evaluation':'evaluation_validation','kits':'annotation_kits','validate-kit':'annotation_kit_validation'}[args.command],reason=str(exc))
        if isinstance(exc,batch.BatchError):diagnostic['detail']=exc.detail
        print(json.dumps(diagnostic,ensure_ascii=False),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
