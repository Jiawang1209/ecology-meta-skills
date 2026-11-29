"""Optional persistent admission guard over the existing adaptive dispatcher.

No provider/model is launched. Project events own attempts; this sidecar owns
explicit admission decisions and attributed retrospective usage receipts only.
Local POSIX flock and a trustworthy UTC clock are assumed, not authenticated.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from . import adaptive_dispatch as dispatch
from . import adaptive_project as project
from . import review_support as io
from . import dual_agent_review as dual

BASE = Path(__file__).resolve().parents[1]
MAX_BYTES = 32 * 1024 * 1024
MAX_RECORDS = 100000
POLICY = 'batch-runtime-policy/1'
USAGE = 'batch-runtime-usage/1'
_DECISION = {'actor','reason','deadline_at','max_reserved_calls','max_admissions','usage_stop'}
_POLICY = {'schema_version','version','previous_policy_sha256','decision','attached_at',
           'original_started_at','deadline_at','project','wrapper_runtime','max_reserved_calls',
           'max_admissions','usage_stop','hash'}
_REPORT = {'attempt_id','handle','reported_at','source','actor','locator','receipt_path','total_tokens','cost'}
_ENTRY = {'schema_version','seq','previous_hash','attempt_id','handle','project_event_seq',
          'project_event_hash','reported_at','source','actor','receipt','total_tokens','cost','hash'}
_VERIFIED = set()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _time(value):
    io.text(value,'timestamp')
    try:
        parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
        io.require(parsed.tzinfo is not None,'timestamp requires timezone')
        return parsed
    except (ValueError,TypeError,OverflowError):
        raise ValueError('Invalid offset ISO timestamp')


def _integer(value,label,minimum=0):
    io.require(type(value) is int and minimum <= value <= 10**15,label+' must be a bounded integer')
    return value


def _cost(value):
    if value is None:return None
    io.require(isinstance(value,dict) and set(value)=={'amount','currency'},'Invalid reported cost')
    amount=value['amount'];currency=value['currency']
    io.require(isinstance(amount,str) and len(amount)<=100 and
               re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',amount),'Cost amount requires finite nonnegative decimal string')
    io.require(isinstance(currency,str) and re.fullmatch(r'[A-Z]{3}',currency),'Explicit uppercase currency required')
    try:io.require(Decimal(amount).is_finite(),'Nonfinite cost')
    except InvalidOperation:raise ValueError('Invalid decimal cost')
    return dict(amount=amount,currency=currency)


def _stop(value):
    if value is None:return None
    io.require(isinstance(value,dict) and set(value)=={'reported_total_tokens','reported_cost'},'Invalid usage_stop')
    if value['reported_total_tokens'] is not None:_integer(value['reported_total_tokens'],'reported_total_tokens threshold',1)
    _cost(value['reported_cost'])
    io.require(any(v is not None for v in value.values()),'At least one admission-stop threshold required')
    return value


def _decision(value,manifest):
    value=_input(value)
    io.require(isinstance(value,dict) and set(value)==_DECISION,'Invalid closed batch decision')
    io.text(value['actor'],'actor');io.text(value['reason'],'reason');_time(value['deadline_at'])
    _integer(value['max_reserved_calls'],'max_reserved_calls',1)
    io.require(value['max_reserved_calls']<=manifest['policy']['max_agent_calls'],'Wrapper calls exceed project budget')
    _integer(value['max_admissions'],'max_admissions',1);_stop(value['usage_stop'])
    return value


def _bytes(path):
    """Bounded regular bytes; reject symlinks in every ancestor, never execute."""
    path=dual._file(path)
    fd=os.open(str(path),os.O_RDONLY|os.O_NOFOLLOW)
    try:
        info=os.fstat(fd)
        io.require(stat.S_ISREG(info.st_mode) and info.st_size<=MAX_BYTES,'Receipt/JSON requires bounded regular file')
        with os.fdopen(fd,'rb',closefd=False) as stream:data=stream.read(MAX_BYTES+1)
        io.require(len(data)<=MAX_BYTES,'File exceeds byte bound')
        return data
    finally:os.close(fd)


def _json(path):
    try:return json.loads(_bytes(path).decode('utf-8'),parse_constant=lambda v: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    except (UnicodeDecodeError,json.JSONDecodeError):raise ValueError('Invalid bounded JSON')


def _input(value):
    return _json(value) if isinstance(value,(str,Path)) else value


def _digest(path):
    return hashlib.sha256(_bytes(path)).hexdigest()


def _runtime():
    return [dict(path=name,sha256=_digest(BASE/name)) for name in
            ('research_pipeline/batch_runtime.py','research_pipeline/batch-runtime-workflow.md')]


def _directory(path):
    io.require(path.is_dir() and not path.is_symlink(),'Missing/unsafe sidecar directory: '+str(path))


@contextmanager
def _guard(root):
    """Fixed lock order: wrapper first, project operations acquire their own lock."""
    side=Path(root)/'.batch-runtime';_directory(side)
    lock=side/'.guard.lock'
    fd=os.open(str(lock),os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        io.require(stat.S_ISREG(os.fstat(fd).st_mode),'Guard lock must be a regular persistent inode')
        fcntl.flock(fd,fcntl.LOCK_EX)
        try:yield side
        finally:fcntl.flock(fd,fcntl.LOCK_UN)
    finally:os.close(fd)


def _files(folder):
    _directory(folder);paths=sorted(folder.iterdir())
    io.require(len(paths)<=MAX_RECORDS,'Sidecar record count exceeds bound')
    for i,path in enumerate(paths,1):
        io.require(path.name==f'{i:08d}.json' and path.is_file() and not path.is_symlink(),'Partial/invalid sequential sidecar publication')
    return paths


def _prefix(root,seq,event_hash,manifest):
    _integer(seq,'project_event_seq')
    expected=manifest['project_fingerprint'] if seq==0 else _json(root/'events'/f'{seq:08d}.json').get('hash')
    io.require(expected==event_hash,'Attached/usage project event prefix differs')


def _seal(value):
    return dict(value,hash=io.fingerprint(value))


def _load(root,deep=False):
    side=root/'.batch-runtime';_directory(side)
    io.require(set(p.name for p in side.iterdir()) <= {'.guard.lock','policies','usage','receipts','snapshot.json','summary.md'},
               'Partial/unknown guard publication')
    manifest=_json(root/'manifest.json');manifest_hash=_digest(root/'manifest.json')
    policies=_files(side/'policies');io.require(bool(policies),'Missing policy; partial publication cannot resume')
    previous=None;all_policies=[]
    current_runtime=_runtime()
    io.require(manifest['runtime']==project._runtime(),'Project runtime/instruction revision changed')
    for number,path in enumerate(policies,1):
        policy=_json(path)
        io.require(isinstance(policy,dict) and set(policy)==_POLICY and policy['schema_version']==POLICY,'Invalid policy schema')
        io.require(policy['hash']==io.fingerprint({k:v for k,v in policy.items() if k!='hash'}),'Policy hash mismatch')
        _integer(policy['version'],'policy version',1)
        io.require(policy['version']==number and policy['previous_policy_sha256']==previous,'Policy chain mismatch')
        io.require(isinstance(policy['decision'],dict) and set(policy['decision'])=={'actor','reason'},'Invalid decision attribution')
        _decision(dict(policy['decision'],**{k:policy[k] for k in _DECISION-{'actor','reason'}}),manifest)
        _time(policy['attached_at'])
        io.require(policy['original_started_at']==manifest['created_at'],'Original project start changed')
        binding=policy['project']
        io.require(isinstance(binding,dict) and set(binding)=={'manifest_sha256','project_fingerprint','created_at','attached_event_seq','attached_event_hash'},'Invalid project binding')
        io.require(binding['manifest_sha256']==manifest_hash and binding['project_fingerprint']==manifest['project_fingerprint'] and
                   binding['created_at']==manifest['created_at'],'Project manifest binding changed')
        io.require(policy['wrapper_runtime']==current_runtime,'Wrapper runtime/guide revision changed')
        _prefix(root,binding['attached_event_seq'],binding['attached_event_hash'],manifest)
        previous=policy['hash'];all_policies.append(policy)
    policy=all_policies[-1]
    # First access in each process replays the whole closure; later admissions
    # retain project byte-verified event-prefix caching and selected-source checks.
    key=(str(root),manifest_hash,all_policies[0]['hash'])
    full=deep or key not in _VERIFIED
    state=project.status(root,deep=full);_VERIFIED.add(key)
    for p in all_policies:
        io.require(p['project']['attached_event_seq']<=state['event_seq'],'Truncated attached project history')
    attempts={a['attempt_id']:a for a in state['attempts']}
    usage_paths=_files(side/'usage');receipts=_files(side/'receipts')
    io.require(len(usage_paths)==len(receipts),'Partial usage receipt publication; reconcile retained evidence explicitly')
    previous=None;latest={};entries=[];currency=None
    for number,path in enumerate(usage_paths,1):
        entry=_json(path)
        io.require(isinstance(entry,dict) and set(entry)==_ENTRY and entry['schema_version']==USAGE,'Invalid usage schema')
        _integer(entry['seq'],'usage seq',1)
        io.require(entry['seq']==number and entry['previous_hash']==previous and
                   entry['hash']==io.fingerprint({k:v for k,v in entry.items() if k!='hash'}),'Usage hash/sequence mismatch')
        aid=entry['attempt_id'];io.require(isinstance(aid,str) and aid in attempts,'Usage references unknown attempt')
        a=attempts[aid]
        io.require(a['handle'] is not None and a['handle']==entry['handle'] and a['status']!='not_launched','Usage handle/attempt mismatch')
        _time(entry['reported_at'])
        for field in ('source','actor'):io.text(entry[field],field)
        receipt=entry['receipt']
        io.require(isinstance(receipt,dict) and set(receipt)=={'path','sha256','locator'} and
                   receipt['path']=='receipts/'+f'{number:08d}.json','Invalid retained receipt path')
        io.text(receipt['locator'],'locator')
        io.require(_digest(side/receipt['path'])==receipt['sha256'],'Retained raw receipt changed')
        io.require(entry['project_event_seq']<=state['event_seq'],'Usage event prefix truncated')
        _prefix(root,entry['project_event_seq'],entry['project_event_hash'],manifest)
        if entry['total_tokens'] is not None:_integer(entry['total_tokens'],'reported total tokens')
        _cost(entry['cost'])
        _merge(latest,aid,entry)
        if entry['cost'] is not None:
            if currency is not None:io.require(currency==entry['cost']['currency'],'Conflicting reported currencies')
            currency=entry['cost']['currency']
        previous=entry['hash'];entries.append(entry)
    configured=policy['usage_stop']
    if configured and configured['reported_cost'] and currency:
        io.require(configured['reported_cost']['currency']==currency,'Policy/usage currency differs')
    folder=root/'attempts'
    if folder.exists():
        _directory(folder)
        directories=list(folder.iterdir());io.require(len(directories)<=MAX_RECORDS,'Attempt directory count exceeds bound')
        for path in directories:io.require(path.is_dir() and not path.is_symlink(),'Unsafe attempt directory')
        orphans=sorted(path.name for path in directories if path.name not in attempts)
    else:orphans=[]
    return side,manifest,policy,state,latest,entries,orphans,full


def _merge(latest,aid,entry):
    old=latest.get(aid)
    if old:
        for metric in ('total_tokens','cost'):
            if old[metric] is not None:
                io.require(entry[metric] is not None,'Known telemetry cannot revert to null')
                if metric=='cost':
                    io.require(old[metric]['currency']==entry[metric]['currency'] and
                               Decimal(old[metric]['amount'])==Decimal(entry[metric]['amount']),'Conflicting known cost')
                else:io.require(old[metric]==entry[metric],'Conflicting known token total')
    latest[aid]=entry


def _summary(policy,state,latest,orphans,full):
    relevant=[a for a in state['attempts'] if a['status']!='not_launched']
    unknown_tokens=[a['attempt_id'] for a in relevant if latest.get(a['attempt_id'],{}).get('total_tokens') is None]+list(orphans)
    unknown_cost=[a['attempt_id'] for a in relevant if latest.get(a['attempt_id'],{}).get('cost') is None]+list(orphans)
    tokens=sum(latest[a['attempt_id']]['total_tokens'] for a in relevant if a['attempt_id'] not in unknown_tokens)
    costs=[latest[a['attempt_id']]['cost'] for a in relevant if a['attempt_id'] not in unknown_cost]
    threshold=policy['usage_stop'];currency=costs[0]['currency'] if costs else (
        threshold['reported_cost']['currency'] if threshold and threshold['reported_cost'] else None)
    with localcontext() as context:
        context.prec=256  # 100 reported digits + bounded 100000-attempt sum, exact.
        cost=dict(amount=format(sum((Decimal(c['amount']) for c in costs),Decimal('0')),'f'),currency=currency) if currency else None
    reasons=[]
    if _time(_now())>=_time(policy['deadline_at']):reasons.append('deadline_reached')
    if state['agent_calls_reserved']>=policy['max_reserved_calls']:reasons.append('reserved_call_ceiling')
    if len(state['attempts'])>=policy['max_admissions']:reasons.append('admission_ceiling')
    if orphans:reasons.append('unreconciled_orphan_attempts')
    if threshold:
        if threshold['reported_total_tokens'] is not None:
            if unknown_tokens:reasons.append('required_total_tokens_unknown')
            if tokens>=threshold['reported_total_tokens']:reasons.append('reported_total_tokens_threshold')
        if threshold['reported_cost'] is not None:
            if unknown_cost:reasons.append('required_cost_unknown')
            if cost and Decimal(cost['amount'])>=Decimal(threshold['reported_cost']['amount']):reasons.append('reported_cost_threshold')
    return dict(schema_version='batch-runtime-status/1',project_id=state['project_id'],policy_version=policy['version'],
        policy_hash=policy['hash'],original_started_at=policy['original_started_at'],deadline_at=policy['deadline_at'],
        max_reserved_calls=policy['max_reserved_calls'],max_admissions=policy['max_admissions'],
        admissions=len(state['attempts']),agent_calls_reserved=state['agent_calls_reserved'],
        agent_calls_observed=state['agent_calls_observed'],active_count=state['active_count'],
        event_seq=state['event_seq'],event_hash=state['event_hash'],orphan_attempts=orphans,
        stop_reasons=reasons,can_admit=not reasons,source_validation=('whole_project_deep' if full else 'selected_source_only_on_reserve; unrelated sources unchecked'),
        usage=dict(known_total_tokens_subtotal=tokens,complete_total_tokens=None if unknown_tokens else tokens,
                   known_cost_subtotal=cost,complete_cost_total=None if unknown_cost else cost,
                   unknown_total_tokens=unknown_tokens,unknown_cost=unknown_cost,
                   possible_in_flight_overshoot=state['active_count']>0 or bool(orphans),
                   scope='Attributed reported totals per attempt; admission stops, not hard future provider spend caps.'),
        next_safe_action=('Reconcile actual host evidence/telemetry or make an explicit new decision; never infer stopped from age.' if reasons else 'Use existing guarded reservation and host bind/observe/submit protocol.'),
        limits='Local POSIX/UTC mechanical consistency; direct legacy APIs bypass guard; no provider billing authentication or scientific accuracy claim.')


def attach(project_path,decision):
    """Publish first policy or an explicit next decision, never reset history."""
    root=project._root(project_path);manifest=_json(root/'manifest.json');value=_decision(decision,manifest)
    side=root/'.batch-runtime';new=False
    try:side.mkdir();new=True;project._fsync_dir(root)
    except FileExistsError:pass
    with _guard(root):
        if new:
            state=project.status(root,deep=True)
            io.require(manifest['runtime']==project._runtime(),'Project runtime changed')
            for name in ('policies','usage','receipts'):(side/name).mkdir()
            previous=None;version=1
        else:
            _,_,old,state,latest,_,_,_=_load(root,deep=True)
            if value['usage_stop'] and value['usage_stop']['reported_cost']:
                currency=value['usage_stop']['reported_cost']['currency']
                io.require(all(entry['cost'] is None or entry['cost']['currency']==currency for entry in latest.values()),
                           'New policy currency differs from retained usage')
            previous=old['hash'];version=old['version']+1
        policy=dict(schema_version=POLICY,version=version,previous_policy_sha256=previous,
                    decision={k:value[k] for k in ('actor','reason')},attached_at=_now(),
                    original_started_at=manifest['created_at'],deadline_at=value['deadline_at'],
                    project=dict(manifest_sha256=_digest(root/'manifest.json'),project_fingerprint=manifest['project_fingerprint'],
                                 created_at=manifest['created_at'],attached_event_seq=state['event_seq'],attached_event_hash=state['event_hash']),
                    wrapper_runtime=_runtime(),**{k:value[k] for k in ('max_reserved_calls','max_admissions','usage_stop')})
        policy=_seal(policy)
        project._atomic(side/'policies'/f'{version:08d}.json',policy)
        # Mark only after a complete publication. A crash/partial publication is
        # refused rather than interpreted as a fresh decision or empty ledger.
        _load(root,deep=True)
        return policy


def status(project_path,deep=False):
    io.require(type(deep) is bool,'deep must be boolean');root=project._root(project_path)
    with _guard(root):
        _,_,policy,state,latest,_,orphans,full=_load(root,deep)
        return _summary(policy,state,latest,orphans,full)


def reserve_next(project_path,capacity):
    """Return payload only after both guarded admission and deadline checks."""
    root=project._root(project_path)
    with _guard(root):
        _,_,policy,state,latest,_,orphans,full=_load(root)
        report=_summary(policy,state,latest,orphans,full)
        if report['stop_reasons']:return dict(payload=None,admission_report=report)
        payload=dispatch.reserve_next(root,capacity,_snapshot=state)
        if payload is not None and _time(_now())>=_time(policy['deadline_at']):
            project.recover(root,payload['attempt_id'],dict(state='not_launched',source='batch guard retained never-exposed payload; no host dispatch',observed_at=_now()),
                            'Deadline crossed while atomic project reservation waited; payload never exposed by this controller')
            state=project.status(root);report=_summary(policy,state,latest,orphans,False)
            report['stop_reasons'].append('deadline_crossed_during_reserve');report['can_admit']=False
            return dict(payload=None,admission_report=report)
        state=project.status(root)
        report=_summary(policy,state,latest,orphans,False)
        return dict(payload=payload,admission_report=report)


def record_usage(project_path,reported):
    """Retain attributed raw receipt; append monotonic null-to-known totals."""
    root=project._root(project_path);raw=_input(reported)
    io.require(isinstance(raw,dict) and set(raw)==_REPORT,'Invalid closed usage report')
    _time(raw['reported_at'])
    for field in ('source','actor','locator','handle','attempt_id'):io.text(raw[field],field)
    if raw['total_tokens'] is not None:_integer(raw['total_tokens'],'reported total tokens')
    _cost(raw['cost']);receipt=_bytes(raw['receipt_path'])
    with _guard(root):
        side,_,policy,state,latest,entries,orphans,full=_load(root)
        attempts={a['attempt_id']:a for a in state['attempts']};aid=raw['attempt_id']
        io.require(aid in attempts and attempts[aid]['handle']==raw['handle'] and attempts[aid]['status']!='not_launched','Usage requires actual matching bound handle')
        seq=len(entries)+1;_integer(seq,'usage seq',1);io.require(seq<=MAX_RECORDS,'Usage count exceeds bound')
        entry=dict(schema_version=USAGE,seq=seq,previous_hash=entries[-1]['hash'] if entries else None,
                   attempt_id=aid,handle=raw['handle'],project_event_seq=state['event_seq'],project_event_hash=state['event_hash'],
                   reported_at=raw['reported_at'],source=raw['source'],actor=raw['actor'],
                   receipt=dict(path='receipts/'+f'{seq:08d}.json',sha256=hashlib.sha256(receipt).hexdigest(),locator=raw['locator']),
                   total_tokens=raw['total_tokens'],cost=raw['cost'])
        old=latest.get(aid);_merge(dict(latest),aid,entry)
        currency=raw['cost']['currency'] if raw['cost'] else None
        if currency:
            for known in latest.values():
                if known['cost']:io.require(currency==known['cost']['currency'],'Conflicting reported currency')
            threshold=policy['usage_stop']
            if threshold and threshold['reported_cost']:io.require(currency==threshold['reported_cost']['currency'],'Policy/report currency differs')
        if old and all(old[k]==entry[k] for k in ('attempt_id','handle','reported_at','source','actor','total_tokens','cost')) and old['receipt']['sha256']==entry['receipt']['sha256'] and old['receipt']['locator']==entry['receipt']['locator']:
            return _summary(policy,state,latest,orphans,full)
        path=side/entry['receipt']['path'];fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as stream:stream.write(receipt);stream.flush();os.fsync(stream.fileno())
        project._fsync_dir(path.parent);project._atomic(side/'usage'/f'{seq:08d}.json',_seal(entry))
        latest[aid]=entry
        return _summary(policy,state,latest,orphans,full)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('attach','reserve','record-usage','status'))
    parser.add_argument('project');parser.add_argument('--decision');parser.add_argument('--capacity');parser.add_argument('--report');parser.add_argument('--deep',action='store_true')
    args=parser.parse_args(argv)
    if args.command=='status':result=status(args.project,args.deep)
    elif args.command=='attach':
        if not args.decision:parser.error('--decision is required')
        result=attach(args.project,args.decision)
    elif args.command=='reserve':
        if not args.capacity:parser.error('--capacity is required')
        result=reserve_next(args.project,_json(args.capacity))
    else:
        if not args.report:parser.error('--report is required')
        result=record_usage(args.project,args.report)
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
