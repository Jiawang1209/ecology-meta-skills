#!/usr/bin/env python3
"""Append-only, portable source-pinned decisions; never scientific data approval.

Canonical hashes use UTF-8 sorted compact JSON (ensure_ascii=False,
allow_nan=False). initial_head hashes review_version and input_fingerprint;
event_head hashes parent_head_sha256 and the exact event file SHA-256.
Integrity is relative to retained pins, not an external authenticity signature.
"""
import argparse
import contextlib
import copy
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import uuid

import attachment_readers as readers
import content_inventory as inventory
from extraction import digest, load
import linkage
import review_bundle
from supplement_bundle import assess_bindings
import supplement_candidates as candidates
from direct_pdf_reader import PdfBindingError

VERSION = '1.0'
ACTIONS = {'accept':'accepted', 'reject':'rejected', 'defer':'deferred', 'propose_correction':'deferred'}
SHA = re.compile(r'[0-9a-f]{64}\Z')
EVENT_KEYS = {'decision_id','timestamp','parent_head_sha256','input_fingerprint','subject','action','actor',
              'confirmation','reason','evidence_ids','supersedes_decision_id','proposal'}


def canonical_sha256(value):
    """Public canonical input fingerprint algorithm, shared with materializers."""
    encoded = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def initial_head(input_fingerprint, review_version=VERSION):
    return canonical_sha256(dict(review_version=review_version, input_fingerprint=input_fingerprint))


def event_head(parent_head_sha256, event_sha256):
    return canonical_sha256(dict(parent_head_sha256=parent_head_sha256, event_sha256=event_sha256))


def _object(value, label):
    if not isinstance(value, dict): raise ValueError(label+' must be an object')
    return value


def _text(value, label):
    if not isinstance(value, str) or not value.strip(): raise ValueError(label+' must be nonempty text')
    return value


def _sha(value, label):
    if not isinstance(value, str) or not SHA.fullmatch(value): raise ValueError(label+' must be SHA-256')
    return value


def _list(value, label):
    if not isinstance(value, list): raise ValueError(label+' must be a list')
    return value


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')


def _new_out(out):
    out = Path(out).absolute()
    if os.path.lexists(out): raise ValueError('Output directory already exists')
    # Reject every user-controlled symlink ancestor, including non-immediate ones.
    current=Path(out.anchor)
    for part in out.parent.parts[1:]:
        current=current/part
        if current.is_symlink():
            if str(current) in ('/var','/tmp','/etc') and str(current.resolve()) == '/private'+str(current):
                current=current.resolve()
            else: raise ValueError('Symlink output parent is forbidden')
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def _pin(base, name):
    path = inventory._file(base, name)
    return dict(path=name, sha256=digest(path))


def _pin_shape(pin, prefix=None):
    _object(pin, 'file pin')
    name = inventory._relative(pin.get('path'))
    _sha(pin.get('sha256'), 'file pin.sha256')
    if prefix and not name.startswith(prefix+'/'): raise ValueError('Pin outside '+prefix)
    return name


def _copy_pins(source, target, pins):
    """Copy a validated regular-file allowlist, checking bytes before and after."""
    for pin in pins:
        name = _pin_shape(pin)
        old = inventory._file(source, name)
        if digest(old) != pin['sha256']: raise ValueError('Input changed during copy: '+name)
        new = target/name
        new.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(old, new)
        if digest(new) != pin['sha256']: raise ValueError('Copied file SHA-256 mismatch: '+name)


def _candidate_files(path):
    data = candidates.validate_candidates(path)['data']
    if data['candidate_version'] in ('local-file-readings/1','local-file-readings/2'):
        import local_candidates
        return data, local_candidates.snapshot_files(path)
    reading = inventory._file(path.parent, data['readings']['path'])
    reading_data = load(reading)
    contents = inventory._file(reading.parent, reading_data['contents_path'])
    names = ['candidates.json','readings/readings.json']
    names += ['readings/contents/'+n for n in readers._snapshot_files(contents, load(contents))]
    # The input filename is caller-selected; the portable snapshot is fixed.
    result = []
    for name in names:
        old = path if name == 'candidates.json' else inventory._file(path.parent, name)
        result.append((name, old, digest(old)))
    return data, result


def _subject_key(subject):
    return (subject['candidate_id'], subject['field'], subject['mapping_id'])


def _catalog(data):
    result = []
    for candidate in data['candidates']:
        evidence = [e['evidence_id'] for e in candidate['evidence']]
        for field in candidate['fields']:
            result.append(dict(subject=dict(candidate_id=candidate['candidate_id'],field=field,mapping_id=None), evidence_ids=evidence))
        for mapping in data['mappings']:
            if mapping['candidate_id'] == candidate['candidate_id']:
                result.append(dict(subject=dict(candidate_id=candidate['candidate_id'],field=None,mapping_id=mapping['mapping_id']), evidence_ids=evidence))
    return result


def _safe_reference(base, name):
    """Legacy target refs may contain '..'; reject symlink traversal before resolve."""
    _text(name, 'target reference')
    p = Path(name)
    current = Path(p.anchor) if p.is_absolute() else base.resolve()
    for part in p.parts[1:] if p.is_absolute() else p.parts:
        current = current/part
        if current.is_symlink():
            if str(current) in ('/var','/tmp','/etc') and str(current.resolve()) == '/private'+str(current):
                current=current.resolve()
            else: raise ValueError('Symlink target reference is forbidden')
    return inventory._input(current)


def _check_target_references(path):
    manifest = load(path)
    extraction_path = _safe_reference(path.parent, manifest['extraction']['path'])
    extraction = load(extraction_path)
    for source in extraction['sources']: _safe_reference(extraction_path.parent, source['path'])
    for figure in manifest.get('figures', []):
        config_path = _safe_reference(path.parent, figure['config']['path'])
        config = load(config_path)
        for name in ('source','page_image','panel_image'): _safe_reference(config_path.parent, config[name]['path'])
    for supplement in manifest.get('supplements', []):
        registry_path = _safe_reference(path.parent, supplement['registry']['path'])
        for asset in load(registry_path)['assets']: _safe_reference(registry_path.parent, asset['path'])
        if 'candidate_artifact' in supplement:
            candidate_path = _safe_reference(path.parent, supplement['candidate_artifact']['path'])
            _candidate_files(candidate_path)


def init_review(candidates_path, linkage_path, out):
    """Replay inputs and atomically publish a new self-contained empty ledger."""
    path = inventory._input(candidates_path)
    target = inventory._input(linkage_path)
    out = _new_out(out)
    data, files = _candidate_files(path)
    _check_target_references(target)
    comparison = candidates.compare_candidates(path, target)
    original_candidate, original_target = digest(path), digest(target)
    target_manifest = load(target)
    original_extraction = target_manifest['extraction']['sha256']
    with tempfile.TemporaryDirectory(prefix='.review-decisions-',dir=out.parent) as temporary:
        stage = Path(temporary)/'review';stage.mkdir()
        for name, old, expected in files:
            new = stage/'candidate'/name;new.parent.mkdir(parents=True,exist_ok=True)
            if digest(old) != expected: raise ValueError('Candidate changed during copy')
            shutil.copyfile(old,new)
            if digest(new) != expected: raise ValueError('Copied candidate SHA mismatch')
        with contextlib.redirect_stdout(io.StringIO()): review_bundle.build(target,stage/'target')
        if digest(path) != original_candidate or digest(target) != original_target: raise ValueError('Input changed during snapshot')
        bundle = load(stage/'target/bundle.json')
        names = ['candidate/'+name for name, _, _ in files]
        names += ['target/'+_pin_shape(pin) for pin in bundle['files']] + ['target/bundle.json']
        if len(set(names)) != len(names): raise ValueError('Duplicate input snapshot paths')
        inputs = dict(candidate=dict(**_pin(stage,'candidate/candidates.json'),original_sha256=original_candidate),
                      target_linkage=dict(**_pin(stage,'target/linkage.json'),original_sha256=original_target,
                                          original_extraction_sha256=original_extraction),
                      target_content_sha256=comparison['target_content_sha256'],
                      files=[_pin(stage,n) for n in sorted(names)], subjects=_catalog(data))
        fingerprint = canonical_sha256(inputs)
        manifest = dict(review_version=VERSION,inputs=inputs,input_fingerprint=fingerprint,events=[],history=[],
                        head_sha256=initial_head(fingerprint),analysis_ready=False)
        result=stage/'review.json';_write(result,manifest)
        if not validate_review(result)['inputs_verified']: raise ValueError('Snapshot replay failed')
        inventory._publish(stage,out)
    return out/'review.json'


def init_correction_review(candidates_path, linkage_path, predecessor_review, correction, out):
    """Publish a fresh 1.1 ledger with verified immutable predecessor provenance."""
    import review_corrections
    review_corrections.reject_local(candidates_path)
    if not isinstance(correction,dict):correction=load(inventory._input(correction))
    correction=copy.deepcopy(review_corrections.shape(correction))
    predecessor=inventory._input(predecessor_review);parent=validate_review(predecessor)
    if not parent['inputs_verified']:raise ValueError('Stale predecessor cannot authorize correction')
    out=_new_out(out)
    with tempfile.TemporaryDirectory(prefix='.review-correction-',dir=out.parent) as temporary:
        stage=Path(temporary)/'review'
        manifest=init_review(candidates_path,linkage_path,stage)
        retained=stage/'predecessor';retained.mkdir();copy_review_snapshot(predecessor,retained)
        data=load(manifest);data['review_version']='1.1';data['inputs']['correction']=correction
        pins=[dict(path='predecessor/'+p['path'],sha256=p['sha256']) for p in _snapshot_pins(parent)]
        pins.append(_pin(stage,'predecessor/review.json'))
        data['inputs']['files']=sorted(data['inputs']['files']+pins,key=lambda p:p['path'])
        data['input_fingerprint']=canonical_sha256(data['inputs']);data['head_sha256']=initial_head(data['input_fingerprint'],'1.1')
        _write(manifest,data)
        report=validate_review(manifest)
        if not report['inputs_verified']:raise ValueError('Correction replay failed: '+'; '.join(report['stale_reasons']))
        inventory._publish(stage,out)
    return out/'review.json'


def _subjects(inputs):
    catalog = {}
    for item in _list(inputs.get('subjects'),'inputs.subjects'):
        _object(item,'subject catalog');subject=_object(item.get('subject'),'subject')
        if set(subject) != {'candidate_id','field','mapping_id'}: raise ValueError('Subject keys must be candidate_id/field/mapping_id')
        _text(subject['candidate_id'],'subject.candidate_id')
        field, mapping=subject['field'],subject['mapping_id']
        if (field is None)==(mapping is None): raise ValueError('Subject requires field xor mapping_id')
        _text(field if mapping is None else mapping,'subject claim')
        key=_subject_key(subject)
        if key in catalog: raise ValueError('Duplicate subject')
        evidence=_list(item.get('evidence_ids'),'catalog evidence')
        if any(not isinstance(e,str) or not e.strip() for e in evidence) or len(set(evidence))!=len(evidence): raise ValueError('Invalid catalog evidence')
        catalog[key]=item
    return catalog


def _confirmation(event, base, review_version=VERSION):
    actor=_object(event.get('actor'),'actor')
    if set(actor) != {'actor_id','kind'}: raise ValueError('actor requires actor_id/kind')
    _text(actor.get('actor_id'),'actor_id')
    confirmation=_object(event.get('confirmation'),'confirmation')
    if actor['kind']=='ai':
        if set(confirmation) != {'kind','reference'} or confirmation.get('kind')!='agent_source_check': raise ValueError('AI requires agent_source_check')
        _text(confirmation.get('reference'),'agent source reference')
    elif actor['kind']=='human':
        if set(confirmation) != {'kind','path','sha256'} or confirmation.get('kind')!='researcher_record': raise ValueError('Human requires external researcher_record file pin')
        name=_pin_shape(confirmation,'confirmations')
        path=inventory._file(base,name)
        if digest(path)!=confirmation['sha256']: raise ValueError('Researcher record SHA-256 mismatch')
        record=_object(load(path),'researcher record')
        for key,value in [('actor_id',actor['actor_id']),('subject',event['subject']),('action',event['action']),('reason',event['reason'])]:
            if record.get(key)!=value: raise ValueError('Researcher record '+key+' differs from decision')
        if review_version=='1.1' and record.get('input_fingerprint')!=event['input_fingerprint']:raise ValueError('Researcher record input_fingerprint differs from decision')
    else: raise ValueError('actor.kind must be ai or human')


def _check_event(event, head, fingerprint, catalog, current, ids, base, data=None, history=()):
    _object(event,'event')
    version=data['review_version'] if data else VERSION
    allowed=EVENT_KEYS|({'supersedes_decision_ref'} if version=='1.1' else set())
    if set(event)-allowed: raise ValueError('Unknown decision event fields')
    required=EVENT_KEYS-{'proposal'}
    if not required.issubset(event): raise ValueError('Missing decision event fields')
    decision_id=_text(event.get('decision_id'),'decision_id')
    if decision_id in ids: raise ValueError('Duplicate decision_id')
    if event.get('parent_head_sha256') != head: raise ValueError('Wrong parent head; concurrency conflict')
    if event.get('input_fingerprint') != fingerprint: raise ValueError('Wrong event input_fingerprint')
    timestamp=_text(event.get('timestamp'),'timestamp')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z',timestamp): raise ValueError('timestamp must be UTC ISO-8601 ending Z')
    try: datetime.fromisoformat(timestamp.replace('Z','+00:00'))
    except ValueError as exc: raise ValueError('Invalid timestamp') from exc
    subject=_object(event.get('subject'),'subject')
    if set(subject)!={'candidate_id','field','mapping_id'}: raise ValueError('Invalid subject keys')
    try: key=_subject_key(subject); item=catalog[key]
    except (KeyError,TypeError) as exc: raise ValueError('Unknown candidate field/mapping subject') from exc
    action=event.get('action')
    if not isinstance(action,str) or action not in ACTIONS: raise ValueError('Unknown decision action')
    _text(event.get('reason'),'reason')
    evidence=_list(event.get('evidence_ids'),'evidence_ids')
    if not evidence or any(not isinstance(e,str) or e not in item['evidence_ids'] for e in evidence) or len(set(evidence))!=len(evidence): raise ValueError('Explicit existing candidate evidence required')
    previous=current.get(key)
    if event.get('supersedes_decision_id') != (previous['decision_id'] if previous else None): raise ValueError('Explicit current same-subject supersedes required; no cycles or cross-subject references')
    if event.get('supersedes_decision_id') == decision_id: raise ValueError('Self supersedes cycle')
    if action=='propose_correction':
        proposal=event.get('proposal')
        corrected=version=='1.1' and subject==data['inputs']['correction']['new_claim']['subject']
        if previous is None and not corrected: raise ValueError('Correction proposal requires superseded decision')
        _object(proposal,'correction proposal');_text(proposal.get('description'),'proposal description')
    elif 'proposal' in event: raise ValueError('Only propose_correction can carry a proposal')
    if version=='1.1':
        import review_corrections
        review_corrections.check_event(event,data,previous,history)
    _confirmation(event,base,version)
    ids.add(decision_id);current[key]=event


def validate_review(path, *, _depth=0, _seen=frozenset()):
    """Reject ledger corruption; report stale source pins/replay without repinning.

    Returns data, events, candidate_path and target_linkage_path for read-only
    consumers. inputs_verified must be True before materialization or appending.
    Human evidence verifies a declaration, never the identity of its author.
    """
    path=inventory._input(path);data=_object(load(path),'review')
    if set(data)!={'review_version','inputs','input_fingerprint','events','history','head_sha256','analysis_ready'}: raise ValueError('Invalid review manifest fields')
    if data['review_version'] not in (VERSION,'1.1') or data['analysis_ready'] is not False: raise ValueError('Review version/analysis_ready invariant violated')
    inputs=_object(data['inputs'],'inputs')
    version=data['review_version']
    expected_inputs={'candidate','target_linkage','target_content_sha256','files','subjects'}|({'correction'} if version=='1.1' else set())
    if set(inputs)!=expected_inputs: raise ValueError('Invalid input manifest fields')
    fingerprint=_sha(data['input_fingerprint'],'input_fingerprint')
    if canonical_sha256(inputs)!=fingerprint: raise ValueError('Input fingerprint mismatch')
    if fingerprint in _seen:raise ValueError('Repeated correction ancestor fingerprint/cycle')
    seen=_seen|{fingerprint}
    catalog=_subjects(inputs)
    cp=_pin_shape(inputs['candidate'],'candidate');tp=_pin_shape(inputs['target_linkage'],'target')
    if cp!='candidate/candidates.json' or tp!='target/linkage.json': raise ValueError('Fixed portable input paths required')
    for pin in (inputs['candidate'],inputs['target_linkage']):_sha(pin.get('original_sha256'),'original_sha256')
    _sha(inputs['target_linkage'].get('original_extraction_sha256'),'original_extraction_sha256')
    _sha(inputs.get('target_content_sha256'),'target_content_sha256')
    pins=_list(inputs.get('files'),'inputs.files');names=set()
    for pin in pins:
        name=_pin_shape(pin)
        prefixes=('candidate/','target/','predecessor/') if version=='1.1' else ('candidate/','target/')
        if not name.startswith(prefixes) or name in names: raise ValueError('Invalid/duplicate snapshot path')
        names.add(name)
    indexed={p['path']:p['sha256'] for p in pins}
    if indexed.get(cp)!=inputs['candidate']['sha256'] or indexed.get(tp)!=inputs['target_linkage']['sha256']: raise ValueError('Input file pins disagree')
    parent_report=None
    if version=='1.1':
        import review_corrections
        parent_report=review_corrections.parent_report(data,path.parent,_depth,seen)
    history_names=set()
    for pin in _list(data.get('history'),'history'):
        name=_pin_shape(pin,'history')
        if name != 'history/'+format(len(history_names)+1,'06d')+'.json': raise ValueError('Historical manifests require ordered immutable paths')
        if name in history_names: raise ValueError('Duplicate history pin')
        history_names.add(name)
        if digest(inventory._file(path.parent,name))!=pin['sha256']: raise ValueError('History SHA-256 mismatch')
    if len(data['history']) != len(data['events']): raise ValueError('Each event requires its exact parent manifest snapshot')
    head=initial_head(fingerprint,version);current={};ids=set();events=[];event_names=set()
    for pin in _list(data.get('events'),'events'):
        name=_pin_shape(pin,'events')
        if name != 'events/'+format(len(event_names)+1,'06d')+'.json': raise ValueError('Events require ordered immutable paths')
        if name in event_names: raise ValueError('Duplicate event path')
        event_names.add(name);ep=inventory._file(path.parent,name)
        if digest(ep)!=pin['sha256']: raise ValueError('Event SHA-256 mismatch')
        index=len(events)
        parent=load(inventory._file(path.parent,data['history'][index]['path']))
        expected=dict(data,events=data['events'][:index],history=data['history'][:index],head_sha256=head)
        if parent!=expected: raise ValueError('Historical manifest does not match preserved ledger prefix')
        event=load(ep);_check_event(event,head,fingerprint,catalog,current,ids,path.parent,data,events)
        if event['actor']['kind']=='human' and event['confirmation']['path'] != 'confirmations/'+format(index+1,'06d')+'.json':
            raise ValueError('Researcher records require immutable event-specific paths')
        events.append(event);head=event_head(head,pin['sha256'])
    if head!=data.get('head_sha256'): raise ValueError('Ledger head SHA-256 mismatch')
    reasons=[]
    if parent_report and not parent_report['inputs_verified']:reasons.extend('Predecessor: '+reason for reason in parent_report['stale_reasons'])
    for pin in pins:
        try:
            if digest(inventory._file(path.parent,pin['path']))!=pin['sha256']: reasons.append('Input SHA-256 mismatch: '+pin['path'])
        except (OSError,ValueError) as exc: reasons.append(str(exc))
    candidate_path=path.parent/cp;target_path=path.parent/tp
    if not reasons:
        try:
            candidate_data=candidates.validate_candidates(candidate_path)['data']
            if _catalog(candidate_data)!=inputs['subjects']: raise ValueError('Pinned subject catalog differs from candidate')
            _check_target_references(target_path)
            target_manifest=load(target_path)
            assessment=linkage.assess(target_manifest,target_path.parent)
            assess_bindings(target_manifest,assessment['extraction'],target_path.parent)
            comparison=candidates.compare_candidates(candidate_path,target_path)
            if comparison['target_content_sha256']!=inputs['target_content_sha256']: raise ValueError('Target scientific content changed')
            if version=='1.1':
                review_corrections.check_relation(data,dict(candidate_path=str(candidate_path),target_linkage_path=str(target_path)),parent_report)
        except PdfBindingError as exc:
            if load(candidate_path).get('candidate_version') in ('local-file-readings/1','local-file-readings/2'):raise
            reasons.append('Input replay failed: '+str(exc))
        except (OSError,ValueError,TypeError,KeyError,ImportError,RuntimeError) as exc: reasons.append('Input replay failed: '+str(exc))
    return dict(structural_valid=True,validated=not reasons,inputs_verified=not reasons,stale=bool(reasons),stale_reasons=reasons,
                analysis_ready=False,data=data,events=events,candidate_path=str(candidate_path),target_linkage_path=str(target_path),
                identity_assurance='declaration_only_not_authenticated')


def _snapshot_pins(report):
    data=report['data'];pins=list(data['inputs']['files'])+list(data['events'])+list(data['history'])
    for event in report['events']:
        if event['actor']['kind']=='human': pins.append(event['confirmation'])
    result={}
    for pin in pins:
        previous=result.setdefault(pin['path'],pin)
        if previous['sha256']!=pin['sha256']: raise ValueError('Conflicting file pins')
    return list(result.values())


def copy_review_snapshot(review_path, out):
    """Copy only verified ledger files into an existing private staging directory.

    Used by future consumers; callers must publish their final artifact atomically.
    No extra adjacent files are copied and no input pin is refreshed.
    """
    path=inventory._input(review_path);report=validate_review(path)
    if not report['inputs_verified']: raise ValueError('Stale review inputs: '+'; '.join(report['stale_reasons']))
    out=Path(out)
    if not out.is_dir() or out.is_symlink() or any(out.iterdir()): raise ValueError('Snapshot staging must be an empty regular directory')
    _copy_pins(path.parent,out,_snapshot_pins(report))
    old=_pin(path.parent,path.name)
    new=out/'review.json';shutil.copyfile(path,new)
    if digest(new)!=old['sha256']: raise ValueError('Review manifest changed during snapshot copy')
    return report


def record_decision(review_path, event, out):
    """Append one expected-head event to a new immutable snapshot; no repinning."""
    path=inventory._input(review_path);out=_new_out(out)
    report=validate_review(path)
    if not report['inputs_verified']: raise ValueError('Cannot record on stale review; create a new revision')
    if not isinstance(event,dict):
        event_path=inventory._input(event);event_base=event_path.parent;event=load(event_path)
    else: event_base=Path.cwd()
    event=copy.deepcopy(_object(event,'event'));data=copy.deepcopy(report['data'])
    event.setdefault('decision_id','D-'+uuid.uuid4().hex)
    event.setdefault('timestamp',datetime.now(timezone.utc).isoformat().replace('+00:00','Z'))
    event.setdefault('input_fingerprint',data['input_fingerprint'])
    event.setdefault('supersedes_decision_id',None)
    with tempfile.TemporaryDirectory(prefix='.review-decisions-',dir=out.parent) as temporary:
        stage=Path(temporary)/'review';stage.mkdir()
        copy_review_snapshot(path,stage)
        (stage/'review.json').unlink()
        actor=event.get('actor',{})
        if isinstance(actor,dict) and actor.get('kind')=='human':
            confirmation=_object(event.get('confirmation'),'confirmation')
            if set(confirmation)!={'kind','path','sha256'} or confirmation['kind']!='researcher_record': raise ValueError('Human requires external researcher record')
            record_path=_safe_reference(event_base,confirmation['path'])
            if digest(record_path)!=confirmation['sha256']: raise ValueError('External researcher record SHA mismatch')
            name='confirmations/'+format(len(data['events'])+1,'06d')+'.json'
            dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(record_path,dest)
            if digest(dest)!=confirmation['sha256']: raise ValueError('Researcher record changed during copy')
            confirmation['path']=name
        catalog=_subjects(data['inputs']);current={_subject_key(e['subject']):e for e in report['events']};ids={e['decision_id'] for e in report['events']}
        _check_event(event,data['head_sha256'],data['input_fingerprint'],catalog,current,ids,stage,data,report['events'])
        name='events/'+format(len(data['events'])+1,'06d')+'.json';_write(stage/name,event)
        pin=_pin(stage,name);data['events'].append(pin)
        name='history/'+format(len(data['history'])+1,'06d')+'.json';dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dest)
        data['history'].append(_pin(stage,name));data['head_sha256']=event_head(data['head_sha256'],pin['sha256'])
        result=stage/'review.json';_write(result,data)
        if not validate_review(result)['inputs_verified']: raise ValueError('New review snapshot replay failed')
        inventory._publish(stage,out)
    return out/'review.json'


def reduce_decisions(path):
    """Return field/mapping scopes independently, retaining stale decision history."""
    report=validate_review(path);current={_subject_key(e['subject']):e for e in report['events']};states=[]
    for item in report['data']['inputs']['subjects']:
        subject=item['subject'];event=current.get(_subject_key(subject));state=ACTIONS[event['action']] if event else 'unreviewed'
        row=dict(subject=copy.deepcopy(subject),state=state,decision_id=event['decision_id'] if event else None,
                 actor=copy.deepcopy(event['actor']) if event else None,evidence_ids=list(event['evidence_ids']) if event else [],
                 human_confirmed=bool(event and event['actor']['kind']=='human' and state=='accepted' and not report['stale']),
                 identity_assurance='declaration_only_not_authenticated')
        if event:
            for name in ('reason','action','confirmation','supersedes_decision_id','proposal','supersedes_decision_ref'):
                if name in event:row[name]=copy.deepcopy(event[name])
        if report['stale']:row.update(state='stale',previous_state=state,stale_reasons=report['stale_reasons'])
        states.append(row)
    return dict(review_version=report['data']['review_version'],head_sha256=report['data']['head_sha256'],input_fingerprint=report['data']['input_fingerprint'],
                inputs_verified=report['inputs_verified'],stale=report['stale'],stale_reasons=report['stale_reasons'],subjects=states,analysis_ready=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('init');p.add_argument('candidates',type=Path);p.add_argument('--linkage',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('init-correction');p.add_argument('candidates',type=Path);p.add_argument('--linkage',type=Path,required=True);p.add_argument('--predecessor',type=Path,required=True);p.add_argument('--correction',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('record');p.add_argument('review',type=Path);p.add_argument('--event',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    for name in ('validate','status'):p=sub.add_parser(name);p.add_argument('review',type=Path)
    args=parser.parse_args()
    try:
        if args.command=='init':result=dict(review_path=str(init_review(args.candidates,args.linkage,args.out)),analysis_ready=False)
        elif args.command=='init-correction':result=dict(review_path=str(init_correction_review(args.candidates,args.linkage,args.predecessor,args.correction,args.out)),analysis_ready=False)
        elif args.command=='record':result=dict(review_path=str(record_decision(args.review,args.event,args.out)),analysis_ready=False)
        elif args.command=='validate':result=validate_review(args.review)
        else:result=reduce_decisions(args.review)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False));return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:print('ERROR: '+str(exc),file=sys.stderr);return 1


from local_admission_transport import scoped as _scoped
for _operation_name in ('init_review','init_correction_review','validate_review','copy_review_snapshot','record_decision','reduce_decisions'):
    globals()[_operation_name]=_scoped(globals()[_operation_name])

if __name__=='__main__':sys.exit(main())
