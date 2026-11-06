"""Portable review forms; direct receipts annotate, candidate forms reuse the ledger."""
import argparse
from collections import Counter
import copy
import csv
import json
from pathlib import Path
import shutil
import sys

from . import review_checks as checks
from .review_support import (canonical, check_pin, csv_safe, ex, extraction_input,
                             fingerprint, inventory, ledger, load, pin, publish,
                             read_csv, require, text, write_csv, write_json)

VERSION = 'review-workspace/1'
FIXED = ('workspace_fingerprint','question_id','priority','code','subject_json',
         'original_json','context_json','evidence_json','detail')
EDITABLE = ('action','reason','evidence_ids_json','actor_kind','actor_id','reference',
            'record_path','record_sha256','proposal_json')
COLUMNS = FIXED + EDITABLE
DIRECT_ACTIONS = {'confirm_transcription','reject','defer','propose_correction'}


def _portable_checks(report):
    result = copy.deepcopy(report)
    def visit(value):
        if isinstance(value,dict):
            if 'input_receipt' in value:
                value['input_receipt'].pop('path',None)
            for child in value.values(): visit(child)
        elif isinstance(value,list):
            for child in value: visit(child)
    visit(result)
    return result


def _questions(data, report):
    rows = copy.deepcopy(report['findings'])
    for obs in data['observations']:
        for field, value in obs['fields'].items():
            if value['status'] == 'reported' and field in checks.STAT_FIELDS | {'unit','experimental_unit'}:
                rows.append(checks._finding('transcription',obs,field,'low',
                                            'Confirm only the exact original transcription; this does not establish unknown roles or analysis eligibility.'))
    for issue in report['open_issues']:
        rows.append(dict(question_id='Q-'+fingerprint(['issue',issue])[:24],code='existing_issue',severity='high',
                         observation_ids=[],field='issue',context={},original=issue,evidence=[],
                         detail='Original extraction issue remains open; a receipt does not resolve it automatically.'))
    for row in rows:
        row['evidence'] = [dict(copy.deepcopy(e),evidence_id='E'+str(i+1)) for i,e in enumerate(row['evidence'])]
    rank = {'high':0,'medium':1,'low':2,'info':3}
    return sorted(rows,key=lambda r:(rank[r['severity']],r['code'],r['question_id']))


def _form_rows(questions, workspace_fingerprint):
    result=[]
    for q in questions:
        row = dict(workspace_fingerprint=workspace_fingerprint,question_id=q['question_id'],priority=q['severity'],
                   code=q['code'],subject_json=canonical(q.get('subject',dict(observation_ids=q.get('observation_ids',[]),field=q['field']))),
                   original_json=canonical(q['original']),context_json=canonical(q.get('context',{})),
                   evidence_json=canonical(q['evidence']),detail=q['detail'])
        result.append(dict({key:csv_safe(value) for key,value in row.items()},**{k:'' for k in EDITABLE}))
    return result


def _finalize(stage, kind, origin, questions, extra):
    write_json(stage/'questions.json',questions)
    _review_index(stage,kind,questions)
    # Hash only immutable inputs/derived data. The returned answers are separate.
    files=[pin(stage,p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()]
    basis=dict(workspace_version=VERSION,kind=kind,origin=origin,files=files,**extra)
    workspace_fingerprint=fingerprint(basis)
    rows=_form_rows(questions,workspace_fingerprint)
    write_csv(stage/'template.csv',COLUMNS,rows)
    shutil.copyfile(stage/'template.csv',stage/'answers.csv')
    manifest=dict(basis,workspace_fingerprint=workspace_fingerprint,template=pin(stage,'template.csv'),
                  analysis_ready=False,human_reviewed=False)
    write_json(stage/'workspace.json',manifest)


def _review_index(stage,kind,questions):
    lines=['# Source-bound review workspace','',
           'Analysis readiness: false. Human review is pending; AI agreement is not human confirmation.','',
           'Edit only the action/reason/evidence/actor/confirmation/proposal columns in answers.csv. '
           'Keep every row and all fixed cells. Blank actions stay pending. '
           'Full original claims, quotations and scope are in questions.json.','',
           'Direct confirm_transcription accepts only a transcription receipt; it never changes a statistic role or value. '
           'Candidate ledger forms use the existing separate field/mapping gates.','']
    if kind=='direct':
        data=load(stage/'input/extraction.json')
        lines+=['## Local original sources','']
        for s in data['sources']:
            name=str(Path(s['path']).relative_to('..'))
            lines.append('- ['+s['source_id']+']('+name+') — '+s['access'])
    lines+=['','## Risk counts','']
    for key,count in sorted(Counter(q['code'] for q in questions).items()):
        lines.append('- '+key+': '+str(count))
    lines+=['','## First 80 questions (full list in answers.csv / questions.json)','']
    for q in questions[:80]:
        def escape(value): return str(value).replace('\n',' ').replace('|','\\|').replace('<','&lt;')
        lines.append('- **'+escape(q['question_id'])+' / '+escape(q['code'])+'**: '+escape(q['detail']))
        for ev in q['evidence'][:2]:
            lines.append('  - '+escape(ev.get('source_id',ev.get('evidence_id','')))+' / '+escape(ev.get('locator',''))+': '+escape(ev.get('quote',''))[:240])
    (stage/'review.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def _copy_figures(paths, stage, sources):
    copied=[]
    for i,supplied in enumerate(paths):
        original=inventory._input(supplied);config=load(original)
        import digitize
        digitize.validate_and_convert(config,original.parent)
        require(config['source']['sha256'] in sources,'Figure source is not registered')
        dest=stage/'figures'/str(i+1);dest.mkdir(parents=True)
        for key in ('source','page_image','panel_image'):
            asset=config[key];source=inventory._input(original.parent/asset['path'])
            require(ex.digest(source)==asset['sha256'],'Figure asset changed')
            if key=='source':
                asset['path']='../../'+sources[asset['sha256']]
            else:
                name=key+source.suffix;shutil.copyfile(source,dest/name);asset['path']=name
        name='figures/'+str(i+1)+'/digitization.json';write_json(stage/name,config);copied.append(name)
    return copied


def build_workspace(extraction_path, out, claims_path=None, figures=()):
    original,data,_=extraction_input(extraction_path)
    # Validate alternatives and figures before any publication; preserve originals.
    checks.check_extraction(original,claims_path,figures)
    origin=dict(path=str(original),sha256=ex.digest(original))
    with publish(out) as stage:
        snapshot=copy.deepcopy(data);sources={}
        for i,source in enumerate(snapshot['sources']):
            actual=inventory._input(original.parent/source['path'])
            name='sources/'+str(i+1)+actual.suffix
            (stage/'sources').mkdir(exist_ok=True);shutil.copyfile(actual,stage/name)
            require(ex.digest(stage/name)==source['sha256'],'Source changed during workspace copy')
            source['path']='../'+name;sources[source['sha256']]=name
        write_json(stage/'input/extraction.json',snapshot)
        claims_name=None
        if claims_path is not None:
            raw=inventory._input(claims_path)
            shutil.copyfile(raw,stage/'input/claims.original.json')
            claims=load(raw);claims['extraction_sha256']=ex.digest(stage/'input/extraction.json')
            claims_name='input/claims.snapshot.json';write_json(stage/claims_name,claims)
            origin['claims_sha256']=ex.digest(raw)
        figure_names=_copy_figures(figures,stage,sources)
        report=_portable_checks(checks.check_extraction(stage/'input/extraction.json',stage/claims_name if claims_name else None,
                                                       [stage/n for n in figure_names]))
        write_json(stage/'checks.json',report)
        questions=_questions(snapshot,report)
        _finalize(stage,'direct',origin,questions,dict(claims_path=claims_name,figure_paths=figure_names))
        validate_workspace(stage/'workspace.json')
    return Path(out).absolute()/'workspace.json'


def _ledger_questions(path):
    replay=ledger.validate_review(path)
    require(replay['inputs_verified'] and not replay['stale'],'Existing ledger inputs are stale')
    states=ledger.reduce_decisions(path)['subjects'];data=replay['data']
    candidates=load(path.parent/data['inputs']['candidate']['path'])
    by_id={c['candidate_id']:c for c in candidates['candidates']}
    questions=[]
    for state in states:
        subject=state['subject'];candidate=by_id[subject['candidate_id']]
        original=(candidate['fields'][subject['field']] if subject['field'] else
                  next(m for m in candidates['mappings'] if m['mapping_id']==subject['mapping_id'] and m['candidate_id']==subject['candidate_id']))
        key=subject['field'] or 'mapping'
        questions.append(dict(question_id='L-'+fingerprint(subject)[:24],code='ledger_subject',severity='medium',
                              field=key,subject=copy.deepcopy(subject),original=copy.deepcopy(original),
                              context=dict(summary_kind=candidate['summary_kind'],dispersion_kind=candidate['dispersion_kind'],
                                           role=candidate['role']),evidence=copy.deepcopy(candidate['evidence']),
                              current_decision_id=state['decision_id'],current_state=state['state'],
                              detail='Existing candidate '+key+'; field and mapping decisions remain separate. Unknown roles are not inferred.'))
        if data['review_version']=='1.1' and subject==data['inputs']['correction']['new_claim']['subject']:
            import review_corrections
            questions[-1]['cross_version_ref']=review_corrections.old_ref(data['inputs']['correction'])
            questions[-1]['context']['correction_old_decision']=questions[-1]['cross_version_ref']
            questions[-1]['context']['correction_new_candidate']=review_corrections.new_ref(data)
    return questions,replay


def build_ledger_workspace(review_path,out):
    original=inventory._input(review_path)
    _ledger_questions(original)
    origin=dict(path=str(original),sha256=ex.digest(original))
    require(not Path(out).absolute().resolve().is_relative_to(original.parent.resolve()),'Output cannot be nested in input ledger')
    with publish(out) as stage:
        (stage/'ledger').mkdir();ledger.copy_review_snapshot(original,stage/'ledger')
        questions,replay=_ledger_questions(stage/'ledger/review.json')
        data=replay['data']
        _finalize(stage,'ledger',origin,questions,dict(ledger_head=data['head_sha256'],
                  ledger_version=data['review_version'],ledger_input_fingerprint=data['input_fingerprint']))
        validate_workspace(stage/'workspace.json')
    return Path(out).absolute()/'workspace.json'


def _validate_ledger_workspace(base,manifest,questions):
    expected,replay=_ledger_questions(base/'ledger/review.json');data=replay['data']
    require(data['head_sha256']==manifest['ledger_head'] and data['review_version']==manifest['ledger_version']
            and data['input_fingerprint']==manifest['ledger_input_fingerprint'],'Existing ledger head/input changed')
    require(questions==expected,'Derived ledger question catalog differs')
    return expected


def _apply_ledger(stage,report,decisions):
    current=stage/'workspace/ledger/review.json'
    questions={q['question_id']:q for q in report['questions']}
    for i,decision in enumerate(decisions):
        q=questions[decision['question_id']]
        event=dict(subject=q['subject'],action=decision['action'],actor=decision['actor'],
                   reason=decision['reason'],evidence_ids=decision['evidence_ids'],
                   parent_head_sha256=load(current)['head_sha256'],
                   supersedes_decision_id=q['current_decision_id'],confirmation=copy.deepcopy(decision['confirmation']))
        if event['confirmation']['kind']=='researcher_record':
            event['confirmation']['path']=str(stage/event['confirmation']['path'])
        if decision['proposal'] is not None: event['proposal']=decision['proposal']
        if decision['action']=='accept' and 'cross_version_ref' in q:
            event['supersedes_decision_ref']=q['cross_version_ref']
        current=ledger.record_decision(current,event,stage/'ledger-steps'/str(i+1))
    (stage/'ledger-final').mkdir();ledger.copy_review_snapshot(current,stage/'ledger-final')
    if (stage/'ledger-steps').exists(): shutil.rmtree(stage/'ledger-steps')


def _validate_ledger_result(base,report,decisions):
    original=ledger.validate_review(base/'workspace/ledger/review.json')
    final=ledger.validate_review(base/'ledger-final/review.json')
    require(final['inputs_verified'] and not final['stale'],'Final ledger is stale')
    require(final['data']['inputs']==original['data']['inputs'],'Final ledger inputs changed')
    prefix=len(original['events']);events=final['events']
    require(len(events)==prefix+len(decisions),'Final ledger event count differs')
    require(events[:prefix]==original['events'],'Original ledger events changed')
    questions={q['question_id']:q for q in report['questions']}
    for event,decision in zip(events[prefix:],decisions):
        q=questions[decision['question_id']]
        for key,value in [('subject',q['subject']),('action',decision['action']),('actor',decision['actor']),
                          ('reason',decision['reason']),('evidence_ids',decision['evidence_ids']),
                          ('supersedes_decision_id',q['current_decision_id'])]:
            require(event[key]==value,'Final ledger event differs from answer: '+key)
        require(event.get('proposal')==decision['proposal'],'Final correction proposal differs')
        if decision['action']=='accept' and 'cross_version_ref' in q:
            require(event.get('supersedes_decision_ref')==q['cross_version_ref'],'Final cross-version correction ref differs')
        confirmation=decision['confirmation']
        if confirmation['kind']=='agent_source_check':
            require(event['confirmation']==confirmation,'Final AI confirmation differs')
        else:
            require(event['confirmation']['kind']=='researcher_record' and event['confirmation']['sha256']==confirmation['sha256'],
                    'Final researcher record differs')


def validate_workspace(path):
    path=inventory._input(path);base=path.parent;manifest=load(path)
    require(manifest.get('workspace_version')==VERSION,'Unsupported workspace version')
    require(manifest.get('kind') in ('direct','ledger'),'Unknown workspace kind')
    require(manifest.get('analysis_ready') is False and manifest.get('human_reviewed') is False,'Workspace review flags must remain false')
    basis={k:v for k,v in manifest.items() if k not in ('workspace_fingerprint','template','analysis_ready','human_reviewed')}
    require(fingerprint(basis)==manifest['workspace_fingerprint'],'Workspace fingerprint mismatch')
    names=[]
    for item in manifest['files']+[manifest['template']]:
        check_pin(base,item);names.append(item['path'])
    require(len(names)==len(set(names)),'Duplicate workspace file pins')
    actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}
    require(actual==set(names)|{'workspace.json','answers.csv'},'Workspace payload closure differs')
    questions=load(base/'questions.json')
    require(len({q['question_id'] for q in questions})==len(questions),'Duplicate question IDs')
    if manifest['kind']=='direct':
        _,data,_=extraction_input(base/'input/extraction.json')
        claims=base/manifest['claims_path'] if manifest['claims_path'] else None
        report=_portable_checks(checks.check_extraction(base/'input/extraction.json',claims,[base/n for n in manifest['figure_paths']]))
        require(report==load(base/'checks.json'),'Derived checks differ from current replay')
        require(questions==_questions(data,report),'Derived question catalog differs')
    else:
        questions=_validate_ledger_workspace(base,manifest,questions)
    expected=_form_rows(questions,manifest['workspace_fingerprint'])
    require(read_csv(base/'template.csv',COLUMNS)==expected,'Immutable CSV template differs')
    return dict(manifest,questions=questions)


def _json_cell(value, default):
    return json.loads(value,object_pairs_hook=ex.unique_keys,parse_constant=ex.reject_constant) if value else copy.deepcopy(default)


def _read_answers(workspace, answers_path):
    report=validate_workspace(workspace);answers_path=inventory._input(answers_path)
    actual=read_csv(answers_path,COLUMNS)
    expected=_form_rows(report['questions'],report['workspace_fingerprint'])
    expected_by_id={r['question_id']:r for r in expected}
    ids=[r['question_id'] for r in actual]
    require(len(ids)==len(set(ids)) and set(ids)==set(expected_by_id),'Missing, duplicate or extra answer IDs')
    questions={r['question_id']:r for r in report['questions']}
    decisions=[]
    for row in actual:
        require(all(row[k]==expected_by_id[row['question_id']][k] for k in FIXED),'Immutable review cells changed or stale')
        action=row['action']
        if not action:
            require(not any(row[k] for k in EDITABLE),'Blank action contains unassigned decision metadata')
            continue
        allowed=DIRECT_ACTIONS if report['kind']=='direct' else set(ledger.ACTIONS)
        require(action in allowed,'Unsupported review action')
        q=questions[row['question_id']];reason=text(row['reason'],'reason')
        evidence_ids=_json_cell(row['evidence_ids_json'],[])
        require(isinstance(evidence_ids,list) and all(isinstance(e,str) for e in evidence_ids)
                and len(set(evidence_ids))==len(evidence_ids),'Invalid evidence IDs')
        require(set(evidence_ids)<={e['evidence_id'] for e in q['evidence']},'Evidence outside question scope')
        actor=dict(kind=row['actor_kind'],actor_id=text(row['actor_id'],'actor_id'))
        require(actor['kind'] in ('ai','human'),'actor_kind must be ai or human')
        if actor['kind']=='ai':
            require(not row['record_path'] and not row['record_sha256'],'AI cannot supply a human record')
            confirmation=dict(kind='agent_source_check',reference=text(row['reference'],'AI source reference'))
        else:
            require(not row['reference'],'Human uses an external scoped record, not AI reference')
            record_path=inventory._input(answers_path.parent/text(row['record_path'],'external record path'))
            require(ex.digest(record_path)==row['record_sha256'],'External researcher record hash mismatch')
            record=load(record_path)
            required=dict(actor_id=actor['actor_id'],action=action,reason=reason)
            if report['kind']=='direct':
                required.update(workspace_fingerprint=report['workspace_fingerprint'],question_id=row['question_id'],
                                evidence_ids=evidence_ids,proposal=_json_cell(row['proposal_json'],None))
            else:
                required.update(subject=q['subject'])
                if report['ledger_version']=='1.1': required['input_fingerprint']=report['ledger_input_fingerprint']
            require(all(record.get(k)==v for k,v in required.items()),'External researcher record scope differs')
            confirmation=dict(kind='researcher_record',path=str(record_path),sha256=row['record_sha256'])
        if action=='confirm_transcription':
            require(q['code']=='transcription' and q['original']['status']=='reported' and bool(evidence_ids),
                    'Confirm transcription requires a reported value and its evidence')
        if report['kind']=='ledger': require(bool(evidence_ids),'Ledger event requires explicit evidence')
        proposal=_json_cell(row['proposal_json'],None)
        if action=='propose_correction':
            require(isinstance(proposal,dict),'Correction requires proposal JSON object');text(proposal.get('description'),'proposal.description')
        else: require(proposal is None,'Proposal is only valid for propose_correction')
        decisions.append(dict(question_id=row['question_id'],action=action,reason=reason,evidence_ids=evidence_ids,
                              actor=actor,confirmation=confirmation,proposal=proposal,
                              human_confirmed=actor['kind']=='human' and action==('confirm_transcription' if report['kind']=='direct' else 'accept'),
                              confirmation_scope='transcription_only' if report['kind']=='direct' else 'existing_ledger_subject'))
    return report,actual,decisions


def _write_raw_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as s:
        writer=csv.DictWriter(s,fieldnames=COLUMNS);writer.writeheader();writer.writerows(rows)


def import_answers(workspace, answers_path, out):
    workspace=inventory._input(workspace);answers_path=inventory._input(answers_path)
    require(not Path(out).absolute().resolve().is_relative_to(workspace.parent.resolve()),'Output cannot be nested in input workspace')
    report,rows,decisions=_read_answers(workspace,answers_path)
    with publish(out) as stage:
        shutil.copytree(workspace.parent,stage/'workspace')
        shutil.copyfile(answers_path,stage/'answers.original.csv')
        for i,d in enumerate(decisions):
            if d['actor']['kind']=='human':
                meta=d['confirmation'];source=inventory._input(meta['path'])
                name='confirmations/'+str(i+1)+'.json';(stage/'confirmations').mkdir(exist_ok=True)
                shutil.copyfile(source,stage/name);require(ex.digest(stage/name)==meta['sha256'],'Researcher record changed during copy')
                meta['path']=name
                row=next(r for r in rows if r['question_id']==d['question_id']);row['record_path']=name
        _write_raw_csv(stage/'answers.rebased.csv',rows)
        if report['kind']=='ledger': _apply_ledger(stage,report,decisions)
        files=[pin(stage,p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()]
        receipt=dict(result_version='review-result/1',kind=report['kind'],workspace_fingerprint=report['workspace_fingerprint'],
                     files=files,decisions=decisions,pending_count=len(report['questions'])-len(decisions),
                     analysis_ready=False,human_reviewed=False,
                     limits='Direct receipts never change data/unknown roles; candidate events require existing separate field and mapping gates. Identity declarations are not authenticated.')
        write_json(stage/'result.json',receipt)
        validate_result(stage/'result.json')
    return Path(out).absolute()/'result.json'


def validate_result(path):
    path=inventory._input(path);base=path.parent;r=load(path)
    require(r.get('result_version')=='review-result/1' and r.get('analysis_ready') is False and r.get('human_reviewed') is False,'Invalid result invariants')
    for item in r['files']: check_pin(base,item)
    names=[p['path'] for p in r['files']]
    require(len(names)==len(set(names)),'Duplicate result file pins')
    actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}
    require(actual==set(names)|{'result.json'},'Result file closure differs')
    report,_,decisions=_read_answers(base/'workspace/workspace.json',base/'answers.rebased.csv')
    require(r['workspace_fingerprint']==report['workspace_fingerprint'] and r['kind']==report['kind'],'Result workspace differs')
    # During replay relative confirmation paths resolve within the new result.
    for decision in decisions:
        if decision['actor']['kind']=='human':
            decision['confirmation']['path']=str(Path(decision['confirmation']['path']).relative_to(base))
    require(decisions==r['decisions'],'Derived decisions differ from retained answers')
    require(r['pending_count']==len(report['questions'])-len(decisions),'Pending count differs')
    if report['kind']=='ledger': _validate_ledger_result(base,report,decisions)
    return r


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('build');p.add_argument('extraction');p.add_argument('--out',required=True);p.add_argument('--claims');p.add_argument('--figure',action='append',default=[])
    p=sub.add_parser('build-ledger');p.add_argument('review');p.add_argument('--out',required=True)
    p=sub.add_parser('import');p.add_argument('workspace');p.add_argument('--answers',required=True);p.add_argument('--out',required=True)
    for name in ('validate','status'):
        p=sub.add_parser(name);p.add_argument('path')
    args=parser.parse_args()
    if args.command=='build': result=build_workspace(args.extraction,args.out,args.claims,args.figure)
    elif args.command=='build-ledger': result=build_ledger_workspace(args.review,args.out)
    elif args.command=='import': result=import_answers(args.workspace,args.answers,args.out)
    else:
        data=load(args.path)
        r=validate_result(args.path) if 'result_version' in data else validate_workspace(args.path)
        print(canonical(dict(kind=r['kind'],question_count=len(r.get('questions',[])),
                             decision_count=len(r.get('decisions',[])),pending_count=r.get('pending_count'),analysis_ready=False)))
        return
    print(str(result))


if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(str(exc),file=sys.stderr);sys.exit(1)
