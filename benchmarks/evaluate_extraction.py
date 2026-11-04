#!/usr/bin/env python3
"""B4A immutable prediction freezes and replay-derived assertion views.

No reference loading, matching, scoring, annotation, or scientific approval.
Use an externally retained PredictionReceipt to anchor the original freeze.
"""
import argparse
from dataclasses import dataclass
import copy
import json
import math
import os
from pathlib import Path
import shutil
import sys

# The same entry point runs from the repository or a trusted, moved freeze.
HERE = Path(__file__).resolve().parent
SCRIPTS = HERE if (HERE/'batch_jobs.py').is_file() else HERE.parent/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import batch_jobs as batch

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
    if not isinstance(path,(str,Path)):raise ValueError('Run/output/receipt must be a filesystem path')
    path=Path(path).absolute()
    if any(p.is_symlink() for p in (path,*path.parents)):raise ValueError('Symlink path forbidden')
    # Check the spelling first: resolving before this check could hide a
    # symlink followed by '..'. Normalize only after every ancestor is safe.
    return Path(os.path.normpath(path))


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
    if not isinstance(runtime,dict):raise ValueError('Invalid frozen runtime object')
    for owner,key in (('skill','module_pins'),('tool','pins'),('reader','pins')):
        section=runtime.get(owner)
        if not isinstance(section,dict) or not isinstance(section.get(key),list):
            raise ValueError('Invalid frozen runtime '+owner+'.'+key)
        # Pin shape/path validation must precede suffix checks or execution.
        for pin in section[key]:batch._check_pin(pin)
    pins=runtime['skill']['module_pins']
    scripts=[p for p in pins if p['path'].endswith('.py')]
    expected={'runtime/skill/scripts/'+p.name:batch.digest(p) for p in SCRIPTS.glob('*.py') if p.name!='evaluate_extraction.py'}
    if len({p['path'] for p in scripts})!=len(scripts) or {p['path']:p['sha256'] for p in scripts}!=expected:
        raise ValueError('Untrusted/incompatible frozen B1 validator version')
    for p in scripts:batch._verify(run,p)
    for owner,key in ((runtime['tool'],'pins'),(runtime['reader'],'pins')):
        if batch.canonical(owner[key])!=batch.canonical(scripts):raise ValueError('Frozen runtime tool/reader pins differ')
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
    if not isinstance(manifest,dict) or set(manifest)!=ROOT_KEYS or manifest['schema_version']!=VERSION or manifest['prediction_policy']!=POLICY or manifest['limitations']!=LIMITATIONS or manifest['scientific_status']!='pending_human' or manifest['analysis_ready'] is not False:raise ValueError('Unknown/invalid prediction manifest schema')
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
    tools=_tools();toolpins=[batch._pin(root,'toolchain/'+name) for name in tools]
    if batch.canonical(toolpins)!=batch.canonical(manifest['tool_pins']):raise ValueError('B4 toolchain pins differ')
    for pin in toolpins:
        if pin['sha256']!=batch.digest(tools[Path(pin['path']).name]):raise ValueError('Untrusted B4 toolchain')
    run=root/'run'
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
    run=_plain_path(validated_b1_run);out=_plain_path(out)
    inside_source=out==run or run in out.parents
    if run.exists():
        inside_source=inside_source or any(parent.exists() and parent.samefile(run) for parent in (out,*out.parents))
    if inside_source:raise ValueError('Prediction output must be outside source run')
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


class _ArgumentParser(argparse.ArgumentParser):
    def error(self,message):
        print(json.dumps(dict(validated=False,stage='arguments',reason=message)),file=sys.stderr)
        raise SystemExit(2)


def main():
    parser=_ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('freeze');p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    p=sub.add_parser('validate');p.add_argument('--predictions',required=True,type=Path);p.add_argument('--predictions-sha256',required=True)
    args=parser.parse_args()
    try:
        if args.command=='freeze':
            receipt=freeze_predictions(args.run,args.out);result=dict(path=receipt.path,sha256=receipt.sha256,bytes=receipt.bytes)
        else:
            path=args.predictions.absolute();result=validate_predictions(PredictionReceipt(str(path),args.predictions_sha256,path.stat().st_size))
        print(json.dumps(result,ensure_ascii=False,allow_nan=False));return 0
    except (ValueError,OSError,TypeError,KeyError,ImportError,RuntimeError) as exc:
        diagnostic=dict(validated=False,stage='prediction_freeze' if args.command=='freeze' else 'prediction_validation',reason=str(exc))
        if isinstance(exc,batch.BatchError):diagnostic['detail']=exc.detail
        print(json.dumps(diagnostic,ensure_ascii=False),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
