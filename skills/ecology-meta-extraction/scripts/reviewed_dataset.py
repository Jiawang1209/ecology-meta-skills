#!/usr/bin/env python3
"""Replayable reviewed field views; no observation or analysis approval is implied.

Provisional exports include AI suggestions. Human-confirmed exports select only
explicitly declared field AND mapping confirmations; identities are not verified.
Every artifact retains the original immutable review and requires an explicit new
review/rebind for its changed target. Standard library only, no network access.
"""
import argparse
from collections import Counter
import copy
import csv
from decimal import Decimal, InvalidOperation
import io
import json
import math
from pathlib import Path
import tempfile

import content_inventory as inventory
import extraction
import linkage
import review_decisions as reviews
import supplement_candidates as candidates

VERSION = '1.0'
MODES = ('provisional', 'human_confirmed')
FORMATS = ('json', 'csv')


def compatible_number(value):
    """Exact V1 conversion or refusal; preserve Decimal/token separately."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError('Numeric value must be a Decimal-compatible token')
    try:
        decimal = Decimal(str(value))
        if not decimal.is_finite(): raise ValueError('Nonfinite numeric value')
        # Integers are represented exactly, but V1 requires finite machine range.
        converted = int(decimal) if decimal == decimal.to_integral_value() else float(decimal)
        if not math.isfinite(converted) or Decimal(str(converted)) != decimal:
            raise ValueError('Lossy V1 numeric conversion; Decimal retained in sidecar')
        return converted
    except (InvalidOperation, OverflowError) as exc:
        raise ValueError('Unrepresentable V1 numeric value') from exc


def csv_safe(value):
    text = '' if value is None else str(value)
    if text.startswith(('=', '+', '-', '@', '\t', '\r', '\n')) or text.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + text
    return text


def _csv_text(columns, rows):
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n');writer.writeheader()
    for row in rows:
        writer.writerow({key:csv_safe(json.dumps(row[key],ensure_ascii=False,sort_keys=True) if isinstance(row.get(key),(dict,list)) else row.get(key)) for key in columns})
    return stream.getvalue()


def _origin(candidate, field):
    tags = [owner[key] for owner in (candidate,field) for key in ('value_origin','origin') if key in owner]
    if not tags:
        return 'author_direct','legacy_B3_literal_local_source_replay'
    aliases={'direct_author':'author_direct','author_direct':'author_direct',
             'digitized_estimate':'digitized_estimate','researcher_interpretation':'researcher_interpretation'}
    normalized=[aliases.get(tag,'unsupported_origin') if isinstance(tag,str) else 'unsupported_origin' for tag in tags]
    if len(set(normalized)) != 1:return 'unsupported_origin','conflicting_explicit_origin_declarations'
    return normalized[0],'explicit_origin_declaration'


def v1_evidence(evidence, source_id):
    """Preserve B3 physical location and quote; never invent DOCX page numbers."""
    ref=evidence['ref']
    item=dict(source_id=source_id,locator=json.dumps(ref,sort_keys=True,ensure_ascii=False),quote=evidence['quote'])
    if ref.get('kind')=='pdf':item['page']=ref['page']
    elif ref.get('kind')=='pdf_page_line':item['page']=ref['physical_page']
    return item


def _relative_source(source_path, base, root):
    verified=reviews._safe_reference(base,source_path)
    try:return verified.relative_to(root).as_posix()
    except ValueError as exc:raise ValueError('Source must remain inside retained review snapshot') from exc


def _derive(review_path):
    """Compute all scientific outputs from replayed review, never from sidecars."""
    review_path=inventory._input(review_path)
    report=reviews.validate_review(review_path)
    if not report['inputs_verified'] or report['stale']:
        raise ValueError('Stale review cannot be materialized: '+'; '.join(report['stale_reasons']))
    ledger=report['data'];root=review_path.parent.parent
    cp=Path(report['candidate_path']);tp=Path(report['target_linkage_path'])
    candidate_report=candidates.validate_candidates(cp);data=candidate_report['data']
    is_local=data['candidate_version']in ('local-file-readings/1','local-file-readings/2')
    assessment=linkage.assess(extraction.load(tp),tp.parent)
    comparison=candidates.compare_candidates(cp,tp)
    base=copy.deepcopy(assessment['extraction'])
    for source in base['sources']:
        source['path']=_relative_source(source['path'],assessment['extraction_path'].parent,root)
    provisional=copy.deepcopy(base)
    states={reviews._subject_key(s['subject']):s for s in reviews.reduce_decisions(review_path)['subjects']}
    if is_local:
        nodes=candidate_report['documents']
    else:
        contents_path=cp.parent/'readings/contents/contents.json';contents=extraction.load(contents_path)
        nodes={n['node_id']:n for n in contents['nodes']}
    observations={o['observation_id']:o for o in provisional['observations']}
    studies={s['study_id']:s for s in provisional['studies']}
    rows=[]
    for candidate in data['candidates']:
        cid=candidate['candidate_id'];maps=[m for m in data['mappings'] if m['candidate_id']==cid] or [None]
        for mapping in maps:
            mid=mapping['mapping_id'] if mapping else None
            ms=states.get((cid,None,mid)) if mapping else None
            obs=None;unknown=[];unreported_context=[]
            if mapping and mapping['status']=='linked':
                original,unknown=candidates._bind(data,candidate,mapping,assessment)
                obs=observations[original['observation_id']]
                study=studies[obs['study_id']]
                # B3 detects asymmetric unknowns; retain bilateral gaps as well.
                for context_name in candidates.CONTEXT_FIELDS:
                    candidate_known=candidate['fields'][context_name].get('status')=='reported'
                    target_known=original['fields'].get(context_name,{}).get('status')=='reported'
                    if context_name in linkage.STRATA:
                        target_known=target_known or study['fields'].get(context_name,{}).get('status')=='reported'
                    if context_name in linkage.STRATA and not candidate_known and not target_known:
                        unreported_context.append(context_name+' unreported on both sides; applicability/compatibility unknown, not evidence of conflict')
                    elif (not candidate_known or not target_known) and not any(context_name+' is unresolved' in item for item in unknown):
                        unknown.append(context_name+' is unresolved on one or both sides')
            for name,field in candidate['fields'].items():
                fs=states[(cid,name,None)];origin,basis=_origin(candidate,field)
                origin_dependency=None;origin_declaration=dict(value_origin=origin,origin_basis=basis)
                if name=='n' and fs['state']=='accepted':
                    analysed_origin,analysed_basis=_origin(candidate,candidate['fields']['analysed_n'])
                    origin_dependency=dict(field='analysed_n',value_origin=analysed_origin,origin_basis=analysed_basis,
                                           decision_id=states[(cid,'analysed_n',None)]['decision_id'])
                    # An alias requires both provenance claims. Neither claim can
                    # relabel an interpretation/estimate/unknown as author-reported.
                    if analysed_origin!='author_direct':
                        origin=analysed_origin if origin=='author_direct' else origin if origin==analysed_origin else 'unsupported_origin'
                    basis='compatibility_alias_requires_n_and_analysed_n_origins'
                numeric=name in candidates.NUMERIC_FIELDS
                match=next((c for c in comparison['checks'] if c['candidate_id']==cid and c['mapping_id']==mid and c['field']==name and c['target_kind']=='reported_observation'),None)
                row=dict(candidate_id=cid,mapping_id=mid,observation_id=obs['observation_id'] if obs else None,field=name,
                         state=fs['state'],mapping_state=ms['state'] if ms else 'unreviewed',
                         decision_id=fs['decision_id'],mapping_decision_id=ms['decision_id'] if ms else None,
                         actor=fs['actor'],mapping_actor=ms['actor'] if ms else None,
                         value=copy.deepcopy(field.get('value')),decimal_value=str(field['value']) if numeric and field['value'] is not None else None,
                         raw_token=copy.deepcopy(field.get('token')),value_origin=origin,origin_basis=basis,
                         evidence=copy.deepcopy(candidate['evidence']),field_evidence_ids=list(field.get('evidence',[])),
                         role_evidence_ids=list(field.get('role_evidence',[])),
                         context_blockers=list(unknown),unreported_context=list(unreported_context),
                         context_compatible=bool(obs and not unknown and not unreported_context),
                         context_assurance='literal_declared_only_not_scientifically_validated',comparison=copy.deepcopy(match),
                         status='proposed',blocked_reasons=[],applied_value=None,human_confirmed=False,
                         identity_assurance='declared_only_not_authenticated',analysis_ready=False)
                correction_scope=ledger['review_version']=='1.1' and fs['subject']==ledger['inputs']['correction']['new_claim']['subject']
                correction_mapping=ledger['inputs']['correction']['new_claim']['mapping_id'] if correction_scope else None
                if correction_scope and mid==correction_mapping:
                    import review_corrections
                    row['correction']=dict(accept_decision_id=fs['decision_id'] if fs['state']=='accepted' else None,
                                           supersedes_decision_ref=review_corrections.old_ref(ledger['inputs']['correction']),new_candidate=review_corrections.new_ref(ledger))
                if name in candidates.COUNT_FIELDS:
                    row.update(count_unit=field.get('count_unit'),scope=field.get('scope'))
                if origin_dependency is not None:
                    row.update(origin_dependency=origin_dependency,origin_declaration=origin_declaration)
                if fs['state']!='accepted':
                    row['blocked_reasons']=['Field decision is '+fs['state']]
                else:
                    reasons=row['blocked_reasons']
                    if correction_scope and mid!=correction_mapping:reasons.append('Correction field acceptance is limited to its explicitly bound mapping')
                    if not obs:reasons.append('Requires explicitly linked existing observation')
                    if not ms or ms['state']!='accepted':reasons.append('Corresponding mapping is not accepted')
                    if name not in ('mean','sd','se','analysed_n','n'):reasons.append('Field retained in sidecar; V1 application unsupported')
                    if origin!='author_direct':reasons.append('Only author_direct can become V1 reported')
                    if field.get('status')!='reported' or field.get('value') is None:reasons.append('Candidate field is not reported')
                    if name in ('mean','sd','se') and (candidate['role']!='group_summary' or candidate['summary_kind']!='mean' or (name!='mean' and candidate['dispersion_kind']!=name.upper())):
                        reasons.append('Unresolved or incompatible local statistical role')
                    if name in ('n','analysed_n'):
                        analysed=candidate['fields']['analysed_n'];ans=states[(cid,'analysed_n',None)]
                        if ans['state']!='accepted' or analysed.get('status')!='reported':reasons.append('n requires separately accepted analysed_n claim')
                        if not field.get('count_unit') or not field.get('scope'):reasons.append('Analysed count requires count_unit and scope')
                        if name=='analysed_n' and base['schema_version']=='1.0':reasons.append('Schema 1.0 count tiers are retained in sidecar; no schema migration')
                        if name=='n' and any(field.get(k)!=analysed.get(k) for k in ('value','status','count_unit','scope')):reasons.append('n must copy analysed_n with the same count unit and scope')
                        if name=='analysed_n' and base['schema_version']=='1.1':
                            ns=states[(cid,'n',None)]
                            if ns['state']!='accepted':reasons.append('Schema 1.1 compatibility n requires its own accepted claim')
                    if not reasons:
                        try:row['applied_value']=compatible_number(field['value'])
                        except ValueError as exc:reasons.append(str(exc))
                    row['status']='blocked' if reasons else 'applied'
                    row['human_confirmed']=bool(not reasons and fs['human_confirmed'] and ms['human_confirmed']
                                                and (name!='n' or states[(cid,'analysed_n',None)]['human_confirmed']))
                rows.append(row)
    counts=Counter((r['observation_id'],r['field']) for r in rows if r['status']=='applied')
    for row in rows:
        if row['status']=='applied' and counts[(row['observation_id'],row['field'])]>1:
            row.update(status='blocked',applied_value=None,human_confirmed=False)
            row['blocked_reasons'].append('Multiple accepted candidates target the same field; explicit new revision required')
    # n/analysed_n in 1.1 is atomic: conflicts/lossy fields may not leave aliases unequal.
    if base['schema_version']=='1.1':
        applied={(r['candidate_id'],r['mapping_id'],r['field']):r for r in rows if r['status']=='applied'}
        for row in rows:
            if row['status']=='applied' and row['field'] in ('analysed_n','n'):
                peer='n' if row['field']=='analysed_n' else 'analysed_n'
                if (row['candidate_id'],row['mapping_id'],peer) not in applied:
                    row.update(status='blocked',applied_value=None,human_confirmed=False)
                    row['blocked_reasons'].append('Both analysed_n and compatibility n must apply atomically')
    source_ids={s['source_id'] for s in provisional['sources']}
    for row in rows:
        if row['status']!='applied':continue
        candidate=next(c for c in data['candidates'] if c['candidate_id']==row['candidate_id'])
        node=nodes[candidate['node_id']]
        if is_local:
            pin=node['source_pin'];role=pin['source_role']
            mapping=next(m for m in data['mappings'] if m['mapping_id']==row['mapping_id'])
            sid=mapping['source_id'] if role=='article' else 'ATT-'+reviews.canonical_sha256(pin)
            source=next((v for v in provisional['sources'] if v['source_id']==sid),None)
            if source is not None:
                if source['sha256']!=pin['sha256'] or any(source.get(k,role)!=role for k in ('source_type','source_role')) or (source.get('local_source_pin') is not None and source['local_source_pin']!=pin):
                    raise ValueError('Local source role/occurrence ID collision')
                if role=='attachment' and source.get('local_source_pin')!=pin:
                    raise ValueError('Local attachment occurrence ID collision')
            else:
                source=dict(source_id=sid,sha256=pin['sha256'],access='partial');provisional['sources'].append(source);source_ids.add(sid)
            source.update(path=Path(node['source_path']).relative_to(root).as_posix(),source_type=role,source_role=role,local_source_pin=copy.deepcopy(pin))
            row.update(local_source_pin=copy.deepcopy(pin),source_role=role)
            if data['candidate_version']=='local-file-readings/2':
                occurrence=copy.deepcopy(node['local_source_occurrence'])
                if source.get('local_source_occurrence',occurrence)!=occurrence:raise ValueError('Local source occurrence collision')
                source['local_source_occurrence']=occurrence;row['local_source_occurrence']=copy.deepcopy(occurrence)
        else:
            sid='ATT-'+node['sha256'][:16]
            if sid in source_ids and not any(s['source_id']==sid and s.get('source_type')=='attachment' and s['sha256']==node['sha256'] for s in provisional['sources']):
                raise ValueError('Attachment source ID collision')
            if sid not in source_ids:
                path=inventory._file(contents_path.parent,node['path'])
                provisional['sources'].append(dict(source_id=sid,path=path.relative_to(root).as_posix(),sha256=node['sha256'],access='partial',
                                                   source_type='attachment',notes='Retained B2 physical attachment node; not article body evidence'))
                source_ids.add(sid)
        obs=observations[row['observation_id']];study=studies[obs['study_id']]
        if sid not in study['source_ids']:study['source_ids'].append(sid)
        original=candidate['fields'][row['field']]
        evidence=[]
        for ev in row['evidence']:
            if ev['evidence_id'] not in row['field_evidence_ids']+row['role_evidence_ids']:continue
            # Typed B3 evidence is local; never relabel a cross-document quote as this attachment.
            if ev['node_id']!=candidate['node_id']:raise ValueError('Applied field evidence must come from its actual attachment node')
            evidence.append(v1_evidence(ev,sid))
        new=dict(value=row['applied_value'],status='reported',evidence=evidence)
        if row['field'] in ('n','analysed_n'):new.update(count_unit=original['count_unit'],scope=original['scope'])
        obs['fields'][row['field']]=new
        row.update(source_id=sid,previous_field=copy.deepcopy(next(o for o in base['observations'] if o['observation_id']==obs['observation_id'])['fields'].get(row['field'])))
    errors,_=extraction.validate(provisional,root,check_files=True)
    if errors:raise ValueError('Derived extraction is invalid: '+'; '.join(errors))
    lineage=dict(reviewed_version=VERSION,parent_target_content_sha256=ledger['inputs']['target_content_sha256'],
                 parent_extraction_sha256=ledger['inputs']['target_linkage']['original_extraction_sha256'],
                 decision_head_sha256=ledger['head_sha256'],input_fingerprint=ledger['input_fingerprint'],
                 source_review_sha256=extraction.digest(review_path),input_pins=copy.deepcopy(ledger['inputs']),
                 new_target_content_sha256=candidates.target_content_sha256(provisional),
                 rebind_required=True,rebind_policy='Explicit new target/review revision; original mapping and decisions remain pinned to parent',
                 analysis_ready=False,changes=[copy.deepcopy(r) for r in rows if r['status']=='applied'])
    if ledger['review_version']=='1.1':
        lineage['correction']=copy.deepcopy(next(r['correction'] for r in rows if 'correction' in r))
    return dict(fields=rows,base=base,provisional=provisional,lineage=lineage)


def _artifacts(derived,kind,mode,target_format):
    allrows=derived['fields'];selected=[r for r in allrows if r['human_confirmed']] if mode=='human_confirmed' else allrows
    coverage=dict(mode=mode,analysis_ready=False,identity_assurance='declared_only_not_authenticated',
                  counts=dict(Counter(r['status'] for r in allrows)),
                  applied=[r for r in allrows if r['status']=='applied'],proposed=[r for r in allrows if r['status']=='proposed'],
                  blocked=[r for r in allrows if r['status']=='blocked'],human_pending=[r for r in allrows if not r['human_confirmed']],
                  observation_review='retained_from_parent_no_promotion')
    fields=dict(mode=mode,analysis_ready=False,identity_assurance='declared_only_not_authenticated',fields=selected)
    result={'fields.json':fields,'coverage.json':coverage,'lineage.json':derived['lineage'],
            'base.extraction.unreviewed.json':derived['base']}
    if mode=='provisional':result['extraction.provisional.json']=derived['provisional']
    text=('Reviewed field view — '+mode+'\n\nAnalysis ready: false. Human identity assurance: declared only, not authenticated.\n'
          'Accepted fields do not approve an observation. Parent review/issues/context are retained.\n'
          'The base snapshot retains its original review state; this export gives it no human confirmation.\n'
          'A new target requires explicit rebind; original decisions remain pinned to their parent.\n\n'
          +''.join(name+': '+str(len(coverage[name]))+'\n' for name in ('applied','proposed','blocked','human_pending')))
    result['review.md']=text
    columns=['candidate_id','mapping_id','observation_id','field','status','state','mapping_state','decimal_value','value_origin','human_confirmed','context_blockers','blocked_reasons']
    result['coverage.csv']=_csv_text(columns,allrows)
    if target_format=='csv':result['fields.csv']=_csv_text(columns+['applied_value','raw_token','evidence'],selected)
    return result


def _write_artifacts(stage,artifacts):
    for name,value in artifacts.items():
        if isinstance(value,str):(stage/name).write_text(value,encoding='utf-8')
        else:reviews._write(stage/name,value)


def _create(review_path,out,kind,mode,target_format):
    if mode not in MODES:raise ValueError('mode must be provisional or human_confirmed')
    if target_format not in FORMATS:raise ValueError('format must be json or csv')
    out=reviews._new_out(out)
    with tempfile.TemporaryDirectory(prefix='.reviewed-dataset-',dir=out.parent) as temporary:
        stage=Path(temporary)/'dataset';stage.mkdir();snapshot=stage/'review';snapshot.mkdir()
        reviews.copy_review_snapshot(review_path,snapshot)
        derived=_derive(snapshot/'review.json');artifacts=_artifacts(derived,kind,mode,target_format);_write_artifacts(stage,artifacts)
        manifest=dict(reviewed_version=VERSION,artifact_kind=kind,mode=mode,target_format=target_format,
                      review=dict(path='review/review.json',sha256=extraction.digest(snapshot/'review.json')),
                      decision_head_sha256=derived['lineage']['decision_head_sha256'],
                      dataset_id=reviews.canonical_sha256(derived['lineage']),analysis_ready=False,
                      files={n:extraction.digest(stage/n) for n in sorted(artifacts)})
        reviews._write(stage/'reviewed.json',manifest);validate_reviewed(stage/'reviewed.json')
        inventory._publish(stage,out)
    return out/'reviewed.json'


def materialize_reviewed(review,out):
    """Publish a new provisional dataset with its immutable source review."""
    return _create(inventory._input(review),out,'materialized','provisional','json')


def validate_reviewed(path):
    """Replay source review and compare every derived artifact, including exports."""
    path=inventory._input(path);data=extraction.load(path)
    required={'reviewed_version','artifact_kind','mode','target_format','review','decision_head_sha256','dataset_id','analysis_ready','files'}
    if not isinstance(data,dict) or set(data)!=required:raise ValueError('Invalid reviewed manifest')
    if data['reviewed_version']!=VERSION or data['analysis_ready'] is not False:raise ValueError('Reviewed invariants violated')
    if data['artifact_kind'] not in ('materialized','export'):raise ValueError('Unknown artifact kind')
    if data['mode'] not in MODES or data['target_format'] not in FORMATS:raise ValueError('Invalid reviewed mode/format')
    if data['artifact_kind']=='materialized' and (data['mode']!='provisional' or data['target_format']!='json'):raise ValueError('Invalid materialized mode/format')
    if not isinstance(data['review'],dict) or set(data['review'])!={'path','sha256'} or data['review']['path']!='review/review.json':raise ValueError('Fixed source review path required')
    review_path=inventory._file(path.parent,'review/review.json')
    if extraction.digest(review_path)!=data['review']['sha256']:raise ValueError('Source review SHA mismatch')
    derived=_derive(review_path);lineage=derived['lineage']
    if data['decision_head_sha256']!=lineage['decision_head_sha256'] or data['dataset_id']!=reviews.canonical_sha256(lineage):raise ValueError('Derived head/dataset ID mismatch')
    expected=_artifacts(derived,data['artifact_kind'],data['mode'],data['target_format'])
    if not isinstance(data['files'],dict) or set(data['files'])!=set(expected):raise ValueError('Derived file allowlist differs')
    for name,value in expected.items():
        f=inventory._file(path.parent,name)
        if extraction.digest(f)!=data['files'][name]:raise ValueError('Derived SHA mismatch: '+name)
        if isinstance(value,str):
            matches=f.read_bytes()==value.encode('utf-8')
        else:
            # JSON equality conflates True/1 and 10/10.0; canonical JSON preserves types.
            matches=reviews.canonical_sha256(extraction.load(f))==reviews.canonical_sha256(value)
        if not matches:raise ValueError('Derived content differs from source review replay: '+name)
    return dict(validated=True,analysis_ready=False,data=data,fields=derived['fields'],
                human_identity_assurance='declared_only_not_authenticated',rebind_required=True)


def export_reviewed(path,out,target_format='json',mode='provisional'):
    """Export a new self-contained field view; human mode never promotes base."""
    path=inventory._input(path);validate_reviewed(path)
    _create(inventory._file(path.parent,'review/review.json'),out,'export',mode,target_format)
    return Path(out).absolute()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('materialize');p.add_argument('review',type=Path);p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('validate');p.add_argument('reviewed',type=Path)
    p=sub.add_parser('export');p.add_argument('reviewed',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--format',dest='target_format',choices=FORMATS,default='json');p.add_argument('--mode',choices=MODES,default='provisional')
    args=parser.parse_args()
    try:
        if args.command=='materialize':result=dict(reviewed=str(materialize_reviewed(args.review,args.out)),mode='provisional',analysis_ready=False)
        elif args.command=='validate':result=validate_reviewed(args.reviewed)
        else:result=dict(out=str(export_reviewed(args.reviewed,args.out,args.target_format,args.mode)),mode=args.mode,analysis_ready=False)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:parser.exit(1,'error: '+str(exc)+'\n')


from local_admission_transport import scoped as _scoped
materialize_reviewed=_scoped(materialize_reviewed)
validate_reviewed=_scoped(validate_reviewed)
export_reviewed=_scoped(export_reviewed)

if __name__=='__main__':main()
