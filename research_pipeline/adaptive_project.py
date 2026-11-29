"""Local POSIX single-writer dual-reading coordinator; no model SDK or authentication.

All APIs accept a project directory or its manifest.json; init returns that manifest.
Workers receive exclusive source-only inputs/output directories. Host handles and
observations are recorded evidence, not OS-authenticated identity. fcntl locks are
released by process exit; no timeout, PID guess or lock-file deletion frees a slot.
Events are immutable sequenced/hash-chained files with fsync + atomic publication.
Checkpoints are derived only. Fast status replays compact metadata, deep status
also replays every pinned scientific closure. Local POSIX filesystems are the
supported durability scope; remote filesystem/crash guarantees are not asserted.
"""
from contextlib import contextmanager
import copy
from datetime import datetime, timezone
import fcntl
import hashlib
import os
from pathlib import Path
import re
import shutil
import tempfile

from . import dual_agent_review as dual
from . import review_support as io

SCHEMA = 'adaptive-dual-project@1'
ACTIVE = {'reserved','running','launch_unknown'}
ROLES = {'E':'extractor','R':'reviewer','A':'adjudicator'}
BASE = Path(__file__).resolve().parents[1]
INSTRUCTIONS = [BASE/'skills/ecology-meta-extraction/SKILL.md',
                BASE/'skills/ecology-meta-extraction/references/dual-agent-review.md']
TOOLS = [Path(__file__).resolve(), BASE/'research_pipeline/dual_agent_review.py']


def _now():
    return datetime.now(timezone.utc).isoformat()


def _integer(value, label, minimum=0, nullable=False):
    io.require((value is None and nullable) or type(value) is int and value >= minimum,
               label+' must be an integer'+(' or null' if nullable else ''))
    return value


def _identifier(value,label):
    io.require(isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',value),
               'Invalid '+label)
    return value


def _time(value):
    io.text(value,'observed_at')
    try:
        parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
        io.require(parsed.tzinfo is not None,'observed_at requires timezone')
    except (ValueError,TypeError):
        raise ValueError('Invalid ISO observed_at')


def _policy(value, papers=1):
    io.require(isinstance(value,dict) and set(value) <= {'max_in_flight','max_agent_calls',
        'max_attempts_per_stage','max_adjudications_per_paper','resource_limit','max_dispatch_attempts_per_stage'},'Invalid policy keys')
    result=dict(max_in_flight=None,max_agent_calls=max(1,papers*3),max_attempts_per_stage=1,
                max_adjudications_per_paper=1,resource_limit=None,max_dispatch_attempts_per_stage=3)
    result.update(value)
    _integer(result['max_in_flight'],'max_in_flight',1,True)
    _integer(result['resource_limit'],'resource_limit',0,True)
    _integer(result['max_agent_calls'],'max_agent_calls',1)
    _integer(result['max_attempts_per_stage'],'max_attempts_per_stage',1)
    _integer(result['max_dispatch_attempts_per_stage'],'max_dispatch_attempts_per_stage',1)
    io.require(type(result['max_adjudications_per_paper']) is int and
               0 <= result['max_adjudications_per_paper'] <= 1,'max adjudications must be 0 or 1')
    return result


def capacity_status(policy, capacity, active_count, agent_calls_reserved=0):
    """Admission uses child-slot limits; subtract external occupancy exactly once.

    All reserved, running and launch_unknown attempts count as active. Unknown
    host capacity uses explicit configured ceilings or a one-child serial fallback.
    A reservation conservatively consumes call budget before actual host launch.
    """
    policy=_policy(policy)
    io.require(isinstance(capacity,dict) and set(capacity)=={'host_limit','external_active',
        'configured_limit','resource_limit','source','observed_at'},'Invalid capacity report')
    for name in ('host_limit','configured_limit','resource_limit'):
        _integer(capacity[name],name,0,True)
    _integer(capacity['external_active'],'external_active')
    _integer(active_count,'active_count');_integer(agent_calls_reserved,'agent_calls_reserved')
    io.text(capacity['source'],'capacity source');_time(capacity['observed_at'])
    ceilings=[v for v in (capacity['configured_limit'],capacity['resource_limit'],
                         policy['max_in_flight'],policy['resource_limit']) if v is not None]
    host=capacity['host_limit']
    fallback=host is None and not ceilings
    if host is not None:
        ceilings.append(max(0,host-capacity['external_active']))
    elif fallback:
        ceilings.append(max(0,1-capacity['external_active']))
    # Explicit ceilings are project limits; external tasks consume host slots only.
    limit=min(ceilings)
    available=max(0,limit-active_count)
    remaining=max(0,policy['max_agent_calls']-agent_calls_reserved)
    return dict(effective_limit=limit,available=available,active_count=active_count,
                budget_remaining=remaining,can_reserve=available>0 and remaining>0,
                capacity_source=capacity['source'],serial_fallback=fallback)


def _root(project):
    path=Path(project).absolute()
    if path.name=='manifest.json':path=path.parent
    dual._file(path/'manifest.json')
    return path.resolve()


def _fsync_dir(path):
    fd=os.open(str(path),os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def _atomic(path,value,replace=False):
    """Flush complete bytes, publish atomically and flush parent directory."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.pending-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            stream.write(io.canonical(value)+'\n');stream.flush();os.fsync(stream.fileno())
        if replace:
            os.replace(name,path)
        else:
            # link publishes without overwrite; source temp is then removed.
            os.link(name,path);os.unlink(name)
        _fsync_dir(path.parent)
    finally:
        if os.path.exists(name):os.unlink(name)


def _flush_tree(path):
    for item in Path(path).rglob('*'):
        io.require(not item.is_symlink(),'Symlink in project publication')
        if item.is_file():
            with item.open('rb') as stream:os.fsync(stream.fileno())
    for folder,_,_ in os.walk(path,topdown=False):_fsync_dir(folder)


@contextmanager
def _writer(root):
    # Persistent inode; unlinking a stale lock can create two independent locks.
    path=root/'.writer.lock'
    io.require(not path.is_symlink(),'Symlink lock forbidden')
    with path.open('a+b') as stream:
        fcntl.flock(stream.fileno(),fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(stream.fileno(),fcntl.LOCK_UN)


# Explicit local transitive source closure: validator, extraction, geometry and
# publication implementations. No source papers or environment/account data.
RUNTIME_PATHS = (
    'research_pipeline/adaptive_dispatch.py',
    'research_pipeline/adaptive_project.py',
    'research_pipeline/dual_agent_review.py',
    'research_pipeline/figure_geometry.py',
    'research_pipeline/figure_geometry_io.py',
    'research_pipeline/review_support.py',
    'skills/ecology-meta-extraction/scripts/attachment_readers.py',
    'skills/ecology-meta-extraction/scripts/batch_hostworker.py',
    'skills/ecology-meta-extraction/scripts/batch_jobs.py',
    'skills/ecology-meta-extraction/scripts/bounded_zip.py',
    'skills/ecology-meta-extraction/scripts/candidate_locations.py',
    'skills/ecology-meta-extraction/scripts/content_inventory.py',
    'skills/ecology-meta-extraction/scripts/delimited_reader.py',
    'skills/ecology-meta-extraction/scripts/digitize.py',
    'skills/ecology-meta-extraction/scripts/direct_pdf_reader.py',
    'skills/ecology-meta-extraction/scripts/evidence_audit.py',
    'skills/ecology-meta-extraction/scripts/extraction.py',
    'skills/ecology-meta-extraction/scripts/figure_contract.py',
    'skills/ecology-meta-extraction/scripts/file_readings.py',
    'skills/ecology-meta-extraction/scripts/linkage.py',
    'skills/ecology-meta-extraction/scripts/local_admission_transport.py',
    'skills/ecology-meta-extraction/scripts/local_candidate_sources.py',
    'skills/ecology-meta-extraction/scripts/local_candidates.py',
    'skills/ecology-meta-extraction/scripts/local_tabular_proofs.py',
    'skills/ecology-meta-extraction/scripts/local_zip_reader.py',
    'skills/ecology-meta-extraction/scripts/review_bundle.py',
    'skills/ecology-meta-extraction/scripts/review_corrections.py',
    'skills/ecology-meta-extraction/scripts/review_decisions.py',
    'skills/ecology-meta-extraction/scripts/reviewed_dataset.py',
    'skills/ecology-meta-extraction/scripts/supplement_bundle.py',
    'skills/ecology-meta-extraction/scripts/supplement_candidates.py',
    'skills/ecology-meta-extraction/scripts/supplement_content_bundle.py',
    'skills/ecology-meta-extraction/scripts/supplement_discovery.py',
    'skills/ecology-meta-extraction/scripts/supplement_discovery_v11.py',
    'skills/ecology-meta-extraction/scripts/supplement_io.py',
    'skills/ecology-meta-extraction/scripts/supplement_registry.py',
    'skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py',
    'skills/ecology-meta-extraction/scripts/xlsx_reader.py',
)


def _runtime():
    paths={str(path.relative_to(BASE)) for path in INSTRUCTIONS+TOOLS}
    paths.update(str(p.relative_to(BASE)) for p in (BASE/'skills/ecology-meta-extraction/references').glob('*.md'))
    paths.update(name for name in RUNTIME_PATHS
                 if name!='research_pipeline/adaptive_dispatch.py' or (BASE/name).is_file())
    return [dict(path=name,sha256=io.ex.digest(BASE/name)) for name in sorted(paths)]


def _task(paper,stage,seq=0):
    return dict(task_id=paper+':'+stage,paper_id=paper,stage=stage,status='ready',
                created_seq=seq,current_attempt_id=None,attempt_ids=[])


def init_project(spec_path,out):
    """Freeze each paper independently. Existing output is never overwritten."""
    spec_path=dual._file(spec_path);spec=io.load(spec_path)
    io.require(isinstance(spec,dict) and {'schema_version','project_id','papers','policy'} <= set(spec) <= {'schema_version','project_id','papers','policy','execution_mode'}
               and spec['schema_version']==SCHEMA,'Expected adaptive-dual-project@1')
    _identifier(spec['project_id'],'project_id')
    io.require(spec.get('execution_mode','host_subagent') in ('host_subagent','simulation'),'Invalid execution_mode')
    papers=spec['papers'];io.require(isinstance(papers,list) and papers,'Nonempty papers required')
    ids=[]
    for p in papers:
        io.require(isinstance(p,dict) and set(p)=={'paper_id','plan_path','material_gaps'},'Invalid paper keys')
        ids.append(_identifier(p['paper_id'],'paper_id'));io.text(p['plan_path'],'plan_path')
        io.require(isinstance(p['material_gaps'],list) and all(isinstance(x,str) and x.strip()
                   for x in p['material_gaps']),'material_gaps requires text list')
    io.require(len(ids)==len(set(ids)),'Duplicate paper_id')
    policy=_policy(spec['policy'],len(papers))
    dual._guard(out,[spec_path])
    with io.publish(out) as stage:
        records={};tasks={}
        for p in papers:
            name='papers/'+p['paper_id']+'/session/manifest.json'
            manifest=dual.freeze(spec_path.parent/p['plan_path'],stage/Path(name).parent)
            report=dual.validate(manifest)
            records[p['paper_id']]=dict(paper_id=p['paper_id'],revision=1,session=name,
                session_id=report['session_id'],session_pin=io.pin(stage,name),material_gaps=p['material_gaps'],
                has_material_gaps=bool(p['material_gaps']),scientific_unresolved=False,status='reading',
                comparison=None,selection=None,technical_failure=None)
            for role in ('E','R'):
                t=_task(p['paper_id'],role);tasks[t['task_id']]=t
        manifest=dict(schema_version=SCHEMA,project_id=spec['project_id'],execution_mode=spec.get('execution_mode','host_subagent'),policy=policy,runtime=_runtime(),
                      papers=records,tasks=tasks,created_at=_now(),human_reviewed=False,analysis_ready=False)
        manifest['project_fingerprint']=io.fingerprint(manifest)
        io.write_json(stage/'manifest.json',manifest);(stage/'events').mkdir()
        _flush_tree(stage)
    _fsync_dir(Path(out).absolute().parent)
    return Path(out).absolute()/'manifest.json'


def _same(left,right):
    return io.canonical(left)==io.canonical(right)


def _changed(old,new,allowed):
    io.require(set(old)<=set(new) and all(_same(old[k],new[k]) for k in old if k not in allowed)
               and set(new)-set(old)<=allowed,'Immutable stage fields changed')


def _pin_shape(pin,name):
    io.require(isinstance(pin,dict) and set(pin)=={'path','bytes','sha256'} and pin['path']==name,
               'Invalid artifact pin')
    _integer(pin['bytes'],'pin bytes')
    io.require(isinstance(pin['sha256'],str) and re.fullmatch(r'[a-f0-9]{64}',pin['sha256']),
               'Invalid pin digest')


def _paper_shape(p,pid):
    io.require(set(p)=={'paper_id','revision','session','session_id','session_pin','material_gaps',
        'has_material_gaps','scientific_unresolved','status','comparison','selection','technical_failure'} and
        p['paper_id']==pid and type(p['revision']) is int and p['revision']==1,'Invalid paper record')
    io.require(type(p['has_material_gaps']) is bool and type(p['scientific_unresolved']) is bool,
               'Paper flags require booleans')
    io.require(isinstance(p['material_gaps'],list) and all(isinstance(x,str) and x.strip()
               for x in p['material_gaps']),'Invalid material gaps')
    io.require(not p['material_gaps'] or p['has_material_gaps'],'Material gaps cannot disappear')
    io.require(p['session']==f'papers/{pid}/session/manifest.json','Invalid paper session path')
    _pin_shape(p['session_pin'],p['session'])
    io.require(isinstance(p['session_id'],str) and re.fullmatch(r'[a-f0-9]{64}',p['session_id']),'Invalid session_id')
    io.require(p['status'] in {'reading','awaiting_adjudication','completed','completed_with_gaps',
                            'completed_with_unresolved','technical_failed','needs_materials','unsupported'},'Invalid paper status')
    if p['comparison'] is not None:
        io.require(p['comparison']==f'papers/{pid}/comparison/manifest.json','Invalid comparison path')
    if p['selection'] is not None:
        io.require(p['selection']==f'papers/{pid}/selection/manifest.json','Invalid selection path')
    if p['status'] in {'technical_failed','needs_materials','unsupported'}:
        io.require(isinstance(p['technical_failure'],dict) and p['selection'] is None,'Technical outcome needs failure reason')
    else:
        io.require(p['technical_failure'] is None,'Unexpected technical failure flag')
    if p['status'].startswith('completed'):
        expected=('completed_with_unresolved' if p['scientific_unresolved'] else
                  'completed_with_gaps' if p['has_material_gaps'] else 'completed')
        io.require(p['status']==expected and p['comparison'] and p['selection'],
                   'Terminal paper requires evidence and consistent flags')
    else:
        io.require(p['selection'] is None and p['scientific_unresolved'] is False,
                   'Unfinished paper cannot have terminal selection/flags')


def _task_shape(t,key):
    io.require(set(t)=={'task_id','paper_id','stage','status','created_seq','current_attempt_id','attempt_ids'}
        and t['task_id']==key and t['stage'] in ROLES and key==t['paper_id']+':'+t['stage'],'Invalid task identity')
    _integer(t['created_seq'],'created_seq')
    io.require(isinstance(t['attempt_ids'],list) and all(isinstance(x,str) and x for x in t['attempt_ids']) and len(t['attempt_ids'])==len(set(t['attempt_ids'])),
               'Invalid attempt history')
    io.require(t['status'] in {'ready','reserved','running','launch_unknown','stopped','sealed','failed'},'Invalid task status')
    io.require((t['current_attempt_id'] is None and not t['attempt_ids'] and t['status']=='ready') or
               t['attempt_ids'] and t['current_attempt_id']==t['attempt_ids'][-1],'Invalid current attempt')


FAILURES = {'transient_tool','transient_host','invalid_return','unsupported','needs_materials'}
TRANSIENT = {'transient_tool','transient_host'}


def _execution_count(state,task_id):
    return sum(a['task_id']==task_id and a['status']!='not_launched' for a in state['attempts'].values())


def _failure_record(attempt,code,reason):
    io.require(isinstance(code,str) and code in FAILURES,'Invalid failure reason_code')
    io.text(reason,'failure reason')
    return dict(reason_code=code,reason=reason,task_id=attempt['task_id'],attempt_id=attempt['attempt_id'])


def _paper_failure_view(state,paper_id,tasks,attempts):
    """Derive the current paper outcome across all stages, retaining history."""
    p=copy.deepcopy(state['papers'][paper_id]);failures=[]
    for key,old in state['tasks'].items():
        t=tasks.get(key,old)
        if t['paper_id']==paper_id and t['status']=='failed':
            aid=t['current_attempt_id'];a=attempts.get(aid,state['attempts'].get(aid))
            io.require(a is not None and a.get('failure'),'Failed stage lacks explicit failure reason')
            failures.append(a['failure'])
    if failures:
        priority={'needs_materials':0,'unsupported':1}
        failure=min(failures,key=lambda f:(priority.get(f['reason_code'],2),f['task_id']))
        p.update(status=failure['reason_code'] if failure['reason_code'] in priority else 'technical_failed',
                 technical_failure=failure,has_material_gaps=p['has_material_gaps'] or
                 any(f['reason_code']=='needs_materials' for f in failures))
    else:
        p.update(status='awaiting_adjudication' if paper_id+':A' in state['tasks'] else 'reading',technical_failure=None)
    return p


def _recovery_patch(state,attempt_id,observation,reason):
    io.text(reason,'recovery reason');_observation(observation,allow_not_launched=True)
    a,t=_attempt(state,attempt_id)
    io.require(a['status'] in ACTIVE,'Only an active dispatch may be reconciled')
    name=observation['state'];paper=copy.deepcopy(state['papers'][a['paper_id']])
    changes={}
    if name=='not_launched':
        io.require(a['handle'] is None,'Bound actual invocation cannot be declared never launched')
        a.update(status='not_launched',observation=observation,recovery_reason=reason)
        exhausted=len(t['attempt_ids'])>=state['policy']['max_dispatch_attempts_per_stage']
        t['status']='failed' if exhausted else 'ready'
        if exhausted:
            a['failure']=_failure_record(a,'transient_host','Finite dispatch attempt budget exhausted: '+reason)
            paper=_paper_failure_view(state,a['paper_id'],{t['task_id']:t},{attempt_id:a})
            changes['papers']={paper['paper_id']:paper}
        changes['agent_calls_reserved']=state['agent_calls_reserved']-1
    else:
        io.require(name!='running' or a['handle'] is not None,'Running reconciliation requires actual bound handle')
        a.update(status={'running':'running','stopped':'stopped','unknown':'launch_unknown'}[name],
                 observation=observation,recovery_reason=reason)
        t['status']=a['status']
    changes.update(tasks={t['task_id']:t},attempts={attempt_id:a})
    return changes


def _failure_patch(state,attempt_id,code,reason):
    a,t=_attempt(state,attempt_id)
    io.require(a['status']=='stopped','Failure requires actual observed producer stopped')
    failure=_failure_record(a,code,reason);a.update(status='failed',failure=failure);t['status']='failed'
    io.require(state['papers'][a['paper_id']]['selection'] is None,'Accepted completed stage cannot fail')
    p=_paper_failure_view(state,a['paper_id'],{t['task_id']:t},{attempt_id:a})
    return dict(tasks={t['task_id']:t},attempts={attempt_id:a},papers={p['paper_id']:p})


def _retry_patch(state,task_id,code,reason):
    io.require(isinstance(task_id,str) and task_id in state['tasks'],'Unknown retry task')
    io.require(isinstance(code,str) and code in TRANSIENT,'Only categorized transient execution failures may retry')
    io.text(reason,'retry reason');t=copy.deepcopy(state['tasks'][task_id])
    io.require(t['status']=='failed' and t['current_attempt_id'],'Task is not failed')
    a=state['attempts'][t['current_attempt_id']]
    io.require(a['status']=='failed' and a.get('failure',{}).get('reason_code')==code,
               'Retry must match actual stopped transient failure')
    io.require(_execution_count(state,task_id)<state['policy']['max_attempts_per_stage'] and
               len(t['attempt_ids'])<state['policy']['max_dispatch_attempts_per_stage'],'Finite attempt budget exhausted')
    io.require(state['agent_calls_reserved']<state['policy']['max_agent_calls'],'Call budget exhausted')
    t['status']='ready'
    p=_paper_failure_view(state,t['paper_id'],{task_id:t},{})
    return dict(tasks={task_id:t},papers={p['paper_id']:p},
                retry=dict(reason_code=code,reason=reason,attempt_id=a['attempt_id']))


def _orphan_patch(state,attempt_id,intent,observation,reason):
    """Record a canceled pre-event intent; this grants no new host admission."""
    _observation(observation,allow_not_launched=True)
    io.require(observation['state']=='not_launched' and attempt_id not in state['attempts'],
               'Only an unrecorded confirmed never-launched intent can be recovered')
    io.require(isinstance(intent,dict) and set(intent)=={'tasks','attempts','agent_calls_reserved'} and
               set(intent['attempts'])=={attempt_id},'Invalid orphan intent')
    a=copy.deepcopy(intent['attempts'][attempt_id]);task_id=a.get('task_id')
    io.require(task_id in state['tasks'],'Unknown orphan task');t=copy.deepcopy(state['tasks'][task_id])
    io.require(t['status']=='ready' and a.get('number')==len(t['attempt_ids'])+1,'Stale orphan intent')
    _integer(intent['agent_calls_reserved'],'original intent call count',1)
    # Replay normal reservation validation against an empty producer accounting
    # view. The original report/identity remain exact; no live slot is acquired.
    # Current counts may have reached capacity/budget since this canceled intent.
    proof=copy.deepcopy(state);proof.update(attempts={},agent_calls_reserved=0)
    expected=copy.deepcopy(intent);expected['agent_calls_reserved']=1
    proof['papers'][t['paper_id']]['technical_failure']=None
    _apply(proof,dict(seq=state.get('event_seq',0)+1,previous_hash=state.get('event_hash',state['project_fingerprint']),kind='reserve',at=_now(),patch=expected,hash=''))
    io.require(_execution_count(state,task_id)<state['policy']['max_attempts_per_stage'],'Stale orphan execution budget')
    current=copy.deepcopy(state);current['attempts'][attempt_id]=a
    current['tasks'][task_id]=copy.deepcopy(intent['tasks'][task_id]);current['agent_calls_reserved']+=1
    changes=_recovery_patch(current,attempt_id,observation,reason)
    changes['orphan_intent']=intent
    return changes


def _reconcile_event(state,event):
    patch=event['patch'];kind=event['kind']
    if kind=='recover_orphan':
        io.require(isinstance(patch.get('attempts'),dict) and len(patch['attempts'])==1 and 'orphan_intent' in patch,'Invalid orphan event')
        aid,a=next(iter(patch['attempts'].items()))
        expected=_orphan_patch(state,aid,patch['orphan_intent'],a.get('observation'),a.get('recovery_reason'))
    elif kind=='retry':
        io.require(set(patch)=={'tasks','papers','retry'} and isinstance(patch['tasks'],dict) and
                   len(patch['tasks'])==1 and isinstance(patch['retry'],dict) and
                   set(patch['retry'])=={'reason_code','reason','attempt_id'},'Invalid retry event')
        task_id=next(iter(patch['tasks']));info=patch['retry']
        expected=_retry_patch(state,task_id,info['reason_code'],info['reason'])
    else:
        io.require(isinstance(patch.get('attempts'),dict) and len(patch['attempts'])==1,'Invalid reconciliation event')
        aid,a=next(iter(patch['attempts'].items()))
        if kind=='recover':expected=_recovery_patch(state,aid,a.get('observation'),a.get('recovery_reason'))
        else:
            info=a.get('failure',{});expected=_failure_patch(state,aid,info.get('reason_code'),info.get('reason'))
    io.require(_same(patch,expected),'Illegal reconciliation patch or counter change')
    for collection in ('papers','tasks','attempts'):
        for key,value in patch.get(collection,{}).items():
            if collection=='papers':_paper_shape(value,key)
            if collection=='tasks':_task_shape(value,key)
            state[collection][key]=copy.deepcopy(value)
    if 'agent_calls_reserved' in patch:
        _integer(patch['agent_calls_reserved'],'agent_calls_reserved')
        state['agent_calls_reserved']=patch['agent_calls_reserved']
    return state


def _apply(state,event):
    io.require(set(event)=={'seq','previous_hash','kind','at','patch','hash'},'Invalid event shape')
    _integer(event['seq'],'event sequence',1);_time(event['at'])
    kind=event['kind'];io.require(kind in {'reserve','bind','observe','submit','advance','recover','recover_orphan','fail','retry'},'Unsupported event kind')
    patch=event['patch'];io.require(isinstance(patch,dict),'Invalid event patch')
    if kind in {'recover','recover_orphan','fail','retry'}:
        return _reconcile_event(state,event)
    if kind=='advance':
        io.require(set(patch)=={'papers','tasks'} and isinstance(patch['papers'],dict) and
                   len(patch['papers'])==1 and isinstance(patch['tasks'],dict),'Illegal advance patch')
        pid,p=next(iter(patch['papers'].items()));io.require(pid in state['papers'],'Unknown paper')
        old=state['papers'][pid];_paper_shape(p,pid)
        _changed(old,p,{'comparison','selection','status','has_material_gaps','scientific_unresolved'})
        io.require(old['selection'] is None and p['comparison'] is not None,'Paper cannot advance without comparison')
        io.require(old['comparison'] is None or old['comparison']==p['comparison'],'Comparison cannot change')
        for stage in ('E','R'):
            t=state['tasks'][pid+':'+stage]
            io.require(t['status']=='sealed' and state['attempts'][t['current_attempt_id']]['receipt'],
                       'Comparison requires both sealed independent readings')
        at=state['tasks'].get(pid+':A')
        if p['status']=='awaiting_adjudication':
            io.require(old['status']=='reading' and at is None and state['policy']['max_adjudications_per_paper']==1,
                       'Illegal adjudication dependency')
            expected=_task(pid,'A',event['seq'])
            io.require(_same(patch['tasks'],{pid+':A':expected}),'Adjudication task must be fresh and exact')
        else:
            io.require(p['status'].startswith('completed') and not patch['tasks'],'Illegal paper completion')
            io.require(at is None or at['status']=='sealed' and
                       state['attempts'][at['current_attempt_id']]['receipt'],'Completion requires sealed adjudication')
    else:
        keys={'tasks','attempts'}|({'agent_calls_reserved'} if kind=='reserve' else
                                 {'agent_calls_observed'} if kind=='bind' else set())
        io.require(set(patch)==keys and isinstance(patch['tasks'],dict) and isinstance(patch['attempts'],dict)
                   and len(patch['tasks'])==len(patch['attempts'])==1,'Illegal stage event patch')
        aid,new=next(iter(patch['attempts'].items()));old=state['attempts'].get(aid)
        required={'attempt_id','task_id','paper_id','stage','number','session_id','status','output_dir','payload',
                  'handle','observation','receipt','receipt_pin','return_pins','reserved_at','capacity'}
        io.require(isinstance(new,dict) and required<=set(new)<=required|{'bound_at','submitted_at','recovery_reason','failure'},
                   'Invalid attempt record fields')
        _integer(new['number'],'attempt number',1)
        io.require(new['attempt_id']==aid and new['task_id'] in state['tasks'],'Invalid attempt identity')
        task=state['tasks'][new['task_id']];pid=task['paper_id'];paper=state['papers'][pid]
        io.require(new['paper_id']==pid and new['stage']==task['stage'] and
                   new['session_id']==paper['session_id'],'Attempt input identity mismatch')
        io.require(aid==pid+'-'+task['stage']+f"-{new['number']:04d}" and
                   new['output_dir']==f'attempts/{aid}/output' and new['payload']==f'attempts/{aid}/payload.json',
                   'Attempt path/identity mismatch')
        _time(new['reserved_at']);updated=copy.deepcopy(task)
        if kind=='reserve':
            io.require(old is None and new['number']==len(task['attempt_ids'])+1 and task['status']=='ready' and paper['technical_failure'] is None,
                       'Illegal reservation transition')
            io.require(new['status']=='reserved' and new['handle'] is None and new['observation'] is None and
                       new['receipt'] is None and new['receipt_pin'] is None and new['return_pins'] is None
                       and set(new)==required,'Reservation must have no producer/result evidence')
            active=sum(a['status'] in ACTIVE for a in state['attempts'].values())
            cap=capacity_status(state['policy'],new['capacity'],active,state['agent_calls_reserved'])
            io.require(cap['can_reserve'] and _execution_count(state,task['task_id'])<state['policy']['max_attempts_per_stage'] and new['number']<=state['policy']['max_dispatch_attempts_per_stage'],
                       'Replayed reservation exceeds capacity/budget')
            _integer(patch['agent_calls_reserved'],'agent_calls_reserved')
            io.require(patch['agent_calls_reserved']==state['agent_calls_reserved']+1,'Reservation counter mismatch')
            updated.update(status='reserved',current_attempt_id=aid,attempt_ids=task['attempt_ids']+[aid])
        else:
            io.require(old is not None and task['current_attempt_id']==aid,'Unknown/stale attempt transition')
            if kind=='bind':
                _changed(old,new,{'status','handle','bound_at'})
                io.require(old['status'] in {'reserved','launch_unknown','stopped'} and new['status']==('stopped' if old['status']=='stopped' else 'running') and old['handle'] is None
                           and 'bound_at' in new,'Illegal bind transition')
                io.text(new['handle'],'bound handle');_time(new['bound_at'])
                io.require(all(x['handle']!=new['handle'] for x in state['attempts'].values()),'Reused host actor')
                _integer(patch['agent_calls_observed'],'agent_calls_observed')
                io.require(patch['agent_calls_observed']==state['agent_calls_observed']+1,'Invocation counter mismatch')
            elif kind=='observe':
                _changed(old,new,{'status','observation'})
                io.require(old['status'] in ACTIVE and old['handle'] is not None,'Illegal observation transition')
                _observation(new['observation'])
                io.require(new['status']=={'running':'running','unknown':'launch_unknown','stopped':'stopped'}[
                    new['observation']['state']],'Observation state mismatch')
            else:
                _changed(old,new,{'status','receipt','receipt_pin','return_pins','submitted_at'})
                io.require(old['status']=='stopped' and new['status']=='sealed' and new['receipt']==
                           f'attempts/{aid}/accepted/manifest.json' and isinstance(new['receipt_pin'],dict)
                           and isinstance(new['return_pins'],list) and new['return_pins'],'Illegal submission transition')
                _time(new.get('submitted_at'));_pin_shape(new['receipt_pin'],new['receipt'])
                for pin in new['return_pins']:
                    io.require(isinstance(pin,dict) and isinstance(pin.get('path'),str) and
                               pin['path'].startswith(new['output_dir']+'/') and '..' not in Path(pin['path']).parts,
                               'Return pin outside exclusive output')
                    _pin_shape(pin,pin['path'])
            updated['status']=new['status']
        io.require(_same(patch['tasks'],{task['task_id']:updated}),'Task transition differs from attempt')
    for collection in ('papers','tasks','attempts'):
        for key,value in patch.get(collection,{}).items():
            if collection=='tasks':_task_shape(value,key)
            state[collection][key]=copy.deepcopy(value)
    for key in ('agent_calls_reserved','agent_calls_observed'):
        if key in patch:state[key]=patch[key]
    return state


def _replay(root):
    manifest=io.load(root/'manifest.json');identity=manifest.pop('project_fingerprint',None)
    io.require(identity==io.fingerprint(manifest) and manifest.get('schema_version')==SCHEMA,
               'Project manifest changed; create a linked new project/version')
    io.require(set(manifest)=={'schema_version','project_id','execution_mode','policy','runtime','papers','tasks',
                               'created_at','human_reviewed','analysis_ready'},'Invalid project manifest fields')
    _identifier(manifest['project_id'],'project_id');_time(manifest['created_at'])
    io.require(manifest['human_reviewed'] is False and manifest['analysis_ready'] is False and
               manifest['execution_mode'] in ('host_subagent','simulation'),'Invalid project declarations')
    io.require(isinstance(manifest['papers'],dict) and manifest['papers'] and isinstance(manifest['tasks'],dict),
               'Invalid project paper/task registry')
    io.require(_same(_policy(manifest['policy'],len(manifest['papers'])),manifest['policy']),'Noncanonical policy')
    expected={}
    for pid,p in manifest['papers'].items():
        _identifier(pid,'paper_id');_paper_shape(p,pid)
        io.require(p['status']=='reading' and p['comparison'] is None and p['selection'] is None and
                   p['has_material_gaps']==bool(p['material_gaps']) and p['scientific_unresolved'] is False,
                   'Invalid initial paper lifecycle')
        for stage in ('E','R'):expected[pid+':'+stage]=_task(pid,stage)
    io.require(_same(manifest['tasks'],expected),'Invalid initial task registry')
    runtime=manifest['runtime']
    io.require(isinstance(runtime,list) and runtime and all(isinstance(x,dict) and set(x)=={'path','sha256'}
               and isinstance(x['path'],str) and not Path(x['path']).is_absolute() and '..' not in Path(x['path']).parts
               and isinstance(x['sha256'],str) and re.fullmatch(r'[a-f0-9]{64}',x['sha256']) for x in runtime),
               'Invalid runtime closure')
    io.require(len({x['path'] for x in runtime})==len(runtime),'Duplicate runtime closure entry')
    manifest['project_fingerprint']=identity
    state=copy.deepcopy(manifest);state.update(attempts={},agent_calls_reserved=0,agent_calls_observed=0)
    previous=identity;seq=0
    files=sorted((root/'events').glob('*.json'))
    for path in files:
        event=io.load(path);seq+=1
        io.require(path.name==f'{seq:08d}.json' and event.get('seq')==seq and
                   event.get('previous_hash')==previous,'Event sequence/hash chain mismatch')
        content={k:v for k,v in event.items() if k!='hash'}
        io.require(event.get('hash')==io.fingerprint(content),'Event hash mismatch')
        _apply(state,event);previous=event['hash']
    state.update(event_seq=seq,event_hash=previous)
    return state


_VERIFIED = {}


def _load(root,full=False):
    """Byte-verified immutable-prefix cache, never a persisted authority.

    Every cached event's actual bytes are hashed on each read. Changed history
    forces legal replay; deep reads and process restart always replay from zero.
    No mtime/size shortcut can hide rewritten history or substitute checkpoints.
    """
    key=str(root);manifest_hash=hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest()
    paths=sorted((root/'events').glob('*.json'));digests=[]
    for path in paths:
        io.require(not path.is_symlink(),'Symlink event forbidden')
        digests.append((path.name,hashlib.sha256(path.read_bytes()).hexdigest()))
    cached=_VERIFIED.get(key)
    if not full and cached and cached['manifest']==manifest_hash and digests[:len(cached['events'])]==cached['events']:
        # All actual bytes were verified above; unchanged history needs no cache rewrite.
        if digests==cached['events']:
            return copy.deepcopy(cached['state'])
        state=copy.deepcopy(cached['state'])
        for path in paths[len(cached['events']):]:
            event=io.load(path);seq=state['event_seq']+1
            io.require(path.name==f'{seq:08d}.json' and event.get('seq')==seq and
                       event.get('previous_hash')==state['event_hash'],'Event sequence/hash chain mismatch')
            io.require(event.get('hash')==io.fingerprint({k:v for k,v in event.items() if k!='hash'}),'Event hash mismatch')
            _apply(state,event);state.update(event_seq=seq,event_hash=event['hash'])
    else:
        state=_replay(root)
    _VERIFIED[key]=dict(manifest=manifest_hash,events=digests,state=copy.deepcopy(state))
    return state


def _append(root,state,kind,patch):
    event=dict(seq=state['event_seq']+1,previous_hash=state['event_hash'],kind=kind,at=_now(),patch=patch)
    event['hash']=io.fingerprint(event)
    candidate=copy.deepcopy(state);_apply(candidate,event)
    _atomic(root/'events'/f"{event['seq']:08d}.json",event)
    candidate.update(event_seq=event['seq'],event_hash=event['hash'])
    cache=_VERIFIED.get(str(root))
    if cache and cache['state']['event_hash']==state['event_hash']:
        cache['events'].append((f"{event['seq']:08d}.json",hashlib.sha256((io.canonical(event)+'\n').encode()).hexdigest()))
        cache['state']=copy.deepcopy(candidate)
    return candidate


def _path(root,name):
    io.require(isinstance(name,str) and not Path(name).is_absolute() and '..' not in Path(name).parts,
               'Invalid project-relative path')
    return root/name


def _attempt(state,attempt_id):
    io.text(attempt_id,'attempt_id');io.require(attempt_id in state['attempts'],'Unknown attempt')
    a=copy.deepcopy(state['attempts'][attempt_id]);t=copy.deepcopy(state['tasks'][a['task_id']])
    io.require(t['current_attempt_id']==attempt_id,'Stale fenced attempt')
    return a,t


def _own(path,root):
    path=dual._file(path)
    io.require(path.resolve().is_relative_to(root.resolve()),'Return outside own attempt output')
    return path


def _check_selected(root,state,paper):
    io.require(state['runtime']==_runtime(),'Runtime/instruction revision changed; create new linked project')
    p=state['papers'][paper];io.check_pin(root,p['session_pin'])
    report=dual.validate(_path(root,p['session']))
    io.require(report['session_id']==p['session_id'],'Changed frozen session')
    return report


def reserve(project,task_id,capacity):
    """Atomically reserve slot/call budget and return only this role's payload."""
    root=_root(project)
    with _writer(root):
        s=_load(root);io.require(isinstance(task_id,str) and task_id in s['tasks'],'Unknown task')
        t=copy.deepcopy(s['tasks'][task_id]);io.require(t['status']=='ready','Task is not ready')
        io.require(s['papers'][t['paper_id']]['technical_failure'] is None,'Paper has unresolved technical stage failures')
        cap=capacity_status(s['policy'],capacity,sum(a['status'] in ACTIVE for a in s['attempts'].values()),
                            s['agent_calls_reserved'])
        io.require(cap['can_reserve'],'No global slot or call budget available')
        _check_selected(root,s,t['paper_id'])
        number=len(t['attempt_ids'])+1
        io.require(_execution_count(s,task_id)<s['policy']['max_attempts_per_stage'],'Execution attempt budget exhausted')
        io.require(number<=s['policy']['max_dispatch_attempts_per_stage'],'Dispatch attempt budget exhausted')
        aid=t['paper_id']+'-'+t['stage']+f'-{number:04d}'
        folder='attempts/'+aid
        io.require(not (root/folder).exists(),'Unreconciled attempt directory exists')
        p=s['papers'][t['paper_id']]
        a=dict(attempt_id=aid,task_id=task_id,paper_id=t['paper_id'],stage=t['stage'],number=number,
            session_id=p['session_id'],status='reserved',output_dir=folder+'/output',payload=folder+'/payload.json',
            handle=None,observation=None,receipt=None,receipt_pin=None,return_pins=None,
            reserved_at=_now(),capacity=capacity)
        t.update(status='reserved',current_attempt_id=aid,attempt_ids=t['attempt_ids']+[aid])
        with io.publish(root/folder) as stage:
            shutil.copytree(_path(root,p['session']).parent,stage/'input/session')
            (stage/'output').mkdir()
            payload=dict(attempt_id=aid,task_id=task_id,paper_id=t['paper_id'],stage=t['stage'],role=ROLES[t['stage']],
                session_id=p['session_id'],execution_mode=s['execution_mode'],session_manifest=str(root/folder/'input/session/manifest.json'),
                output_dir=str(root/folder/'output'),trusted_instructions=[str(BASE/x['path']) for x in s['runtime'] if x['path'].endswith('.md')],
                trusted_tools=[str(BASE/x['path']) for x in s['runtime'] if x['path'].endswith('.py')],source_only=t['stage']!='A')
            if t['stage']=='A':
                shutil.copytree(_path(root,p['comparison']).parent,stage/'input/comparison')
                payload['comparison_manifest']=str(root/folder/'input/comparison/manifest.json')
            io.write_json(stage/'payload.json',payload)
            io.write_json(stage/'reserve-intent.json',dict(tasks={task_id:t},attempts={aid:a},agent_calls_reserved=s['agent_calls_reserved']+1))
            _flush_tree(stage)
        _fsync_dir(root/'attempts')
        _append(root,s,'reserve',dict(tasks={task_id:t},attempts={aid:a},agent_calls_reserved=s['agent_calls_reserved']+1))
        return payload


def bind(project,attempt_id,handle):
    """Bind raw actual host handle (including /root/...); no invented provider/model."""
    io.text(handle,'actual host handle');root=_root(project)
    with _writer(root):
        s=_load(root);a,t=_attempt(s,attempt_id)
        io.require(a['status'] in {'reserved','launch_unknown','stopped'} and a['handle'] is None,'Attempt cannot bind')
        io.require(all(x['handle']!=handle for x in s['attempts'].values()),'Fresh host actor required')
        a.update(handle=handle,status='stopped' if a['status']=='stopped' else 'running',bound_at=_now());t['status']=a['status']
        _append(root,s,'bind',dict(tasks={t['task_id']:t},attempts={attempt_id:a},
                                 agent_calls_observed=s['agent_calls_observed']+1))
    return status(project)


def _observation(observation,allow_not_launched=False):
    io.require(isinstance(observation,dict) and set(observation)=={'state','source','observed_at'} and
        observation['state'] in ({'running','stopped','unknown','not_launched'} if allow_not_launched else {'running','stopped','unknown'}),'Invalid host observation')
    io.text(observation['source'],'observation source');_time(observation['observed_at'])


def observe(project,attempt_id,observation):
    """Only actual host stopped evidence releases a producer slot; timeout is unknown."""
    _observation(observation);root=_root(project)
    with _writer(root):
        s=_load(root);a,t=_attempt(s,attempt_id)
        io.require(a['status'] in ACTIVE and a['handle'] is not None,'No active bound producer')
        name={'unknown':'launch_unknown','running':'running','stopped':'stopped'}[observation['state']]
        a.update(status=name,observation=observation);t['status']=name
        _append(root,s,'observe',dict(tasks={t['task_id']:t},attempts={attempt_id:a}))
    return status(project)


def _return_files(root,a,path):
    out=_path(root,a['output_dir']);path=_own(path,out)
    data=io.load(path);files=[path]
    if a['stage']!='A':
        dual._submission(data)
        if data.get('extraction_path'):
            extraction=_own(path.parent/data['extraction_path'],out);files.append(extraction)
            draft=io.load(extraction)
            # Sources may only be this attempt's frozen inputs, never a peer draft.
            own_input=_path(root,Path(a['payload']).parent.as_posix())/'input/session'
            for source in draft['sources']:_own(extraction.parent/source['path'],own_input)
        for figure in data['figures'].values():
            figure=_own(path.parent/figure,out)
            for item in figure.parent.rglob('*'):
                if item.is_file():files.append(_own(item,out))
    io.require(data.get('actor')==a['handle'],'Submission actor differs from actual bound handle')
    if a['stage']!='A':io.require(data['role']==ROLES[a['stage']],'Submission role mismatch')
    return data,[io.pin(root,item.relative_to(root).as_posix()) for item in sorted(set(files))]


def submit(project,attempt_id,result_path):
    """Intake only stopped current attempt's own exact original dual submission.

    E/R use existing role/actor/source_only/extraction_path/figures schema. A uses
    existing comparison_id/actor/decisions schema, bound to its frozen comparison.
    """
    root=_root(project)
    with _writer(root):
        s=_load(root);a,t=_attempt(s,attempt_id)
        io.require(a['status'] in {'stopped','sealed'},'Producer must be observed stopped before intake')
        data,pins=_return_files(root,a,result_path)
        if a['status']=='sealed':
            io.require(a['return_pins']==pins,'Changed repeated return rejected')
            dual.validate(_path(root,a['receipt']));return _path(root,a['receipt'])
        _check_selected(root,s,a['paper_id'])
        folder=Path(a['payload']).parent;session=root/folder/'input/session/manifest.json'
        receipt=root/folder/'accepted/manifest.json'
        intent_path=root/folder/'accept-intent.json'
        intent=dict(attempt_id=attempt_id,return_pins=pins,session_id=a['session_id'],handle=a['handle'])
        if intent_path.exists():io.require(_same(io.load(intent_path),intent),'Changed return after intake intent')
        else:_atomic(intent_path,intent)
        if receipt.exists():
            report=dual.validate(receipt)
            original=receipt.parent/('decisions.original.json' if a['stage']=='A' else 'submission.original.json')
            io.require(original.read_bytes()==Path(result_path).read_bytes(),'Published artifact differs from exact return')
            io.require(report['actor']==a['handle'],'Published artifact actor mismatch')
            if a['stage']=='A':
                comparison=root/folder/'input/comparison/manifest.json'
                io.require(report['comparison_id']==dual.validate(comparison)['comparison_id'],'Published adjudication mismatch')
            else:
                io.require(report['role']==ROLES[a['stage']] and report['session_id']==a['session_id'],
                           'Published reader artifact identity mismatch')
                if data.get('extraction_path'):
                    io.require((receipt.parent/'extraction.original.json').read_bytes()==
                               (Path(result_path).parent/data['extraction_path']).read_bytes(),'Published draft differs from return')
                for index,(_,path) in enumerate(sorted(data['figures'].items())):
                    dual.geometry.validate(Path(result_path).parent/path)
                    dual.geometry.validate(receipt.parent/f'figures/{index:04d}/manifest.json')
                    # Geometry manifests carry an exact source/config/output closure.
                    io.require(io.load(receipt.parent/f'figures/{index:04d}/manifest.json')==io.load(Path(result_path).parent/path),
                               'Published geometry differs from returned package')
        elif a['stage']=='A':
            comparison=root/folder/'input/comparison/manifest.json'
            io.require(data.get('comparison_id')==dual.validate(comparison)['comparison_id'],'Stale comparison decisions')
            dual.resolve(comparison,result_path,receipt.parent)
        else:
            io.require(dual.validate(session)['session_id']==a['session_id'],'Attempt session mismatch')
            dual.seal(session,result_path,receipt.parent)
        _flush_tree(receipt.parent);_fsync_dir(receipt.parent.parent)
        a.update(status='sealed',receipt=receipt.relative_to(root).as_posix(),receipt_pin=io.pin(root,receipt.relative_to(root).as_posix()),
                 return_pins=pins,submitted_at=_now());t['status']='sealed'
        _append(root,s,'submit',dict(tasks={t['task_id']:t},attempts={attempt_id:a}))
        return receipt


def _science(selection,comparison):
    rows={r['record_id']:r for r in comparison['records']}
    chosen=selection['selections'];gaps=False;unknown=False
    graph_means=set();known_n=set()
    for item in chosen:
        if item['kind']=='observation':
            alternatives=([item['selected']] if item['selected'] is not None else
                          [rows[item['record_id']][side] for side in ('extractor','reviewer')])
            for alt in filter(None,alternatives):
                fields=alt['observation']['fields'];n=fields.get('analysed_n',fields.get('n',{}))
                if n.get('status')=='reported' and type(n.get('value')) is int and n['value']>0:
                    known_n.add(alt['observation']['observation_id'])
    for item in chosen:
        alternatives=([item['selected']] if item['selected'] is not None else
                      [rows[item['record_id']][side] for side in ('extractor','reviewer')])
        if item['kind']!='observation':
            for alt in filter(None,alternatives):
                if alt['point']['centre']['status']=='visible' and alt['centre_statistic']['type']=='mean':
                    graph_means.add(alt['point'].get('observation_id'))
    for item in chosen:
        row=rows[item['record_id']]
        alternatives=([item['selected']] if item['selected'] is not None else [row[side] for side in ('extractor','reviewer')])
        gaps |= row['expected'] and row['status'] in {'one_sided','both_missing'}
        # Pending disagreement remains unresolved; optional agreed-unknown fields
        # alone do not make supported data unusable. Original differences remain.
        unknown |= item['status']=='pending' and row['status']!='agreed_unknown'
        for alt in filter(None,alternatives):
            if item['kind']=='observation':
                observation=alt['observation'];fields=observation['fields']
                critical=['outcome','group','unit','timepoint','experimental_unit',
                          'analysed_n' if 'analysed_n' in fields else 'n']
                if observation['observation_id'] not in graph_means:critical.append('mean')
                for key in critical:
                    f=fields.get(key,{})
                    unknown |= f.get('status')!='reported' or f.get('value') in (None,'unknown','uncertain','')
            else:
                point=alt['point'];target=alt['target']
                unknown |= point.get('observation_id') not in known_n
                unknown |= not point.get('unit',target.get('unit')) or alt['centre_statistic']['type']=='unknown'
                unknown |= alt['error']['type']=='unknown'
                for mark in ('centre','lower','upper'):
                    unknown |= point[mark]['status'] not in {'visible','not_applicable'}
    return bool(gaps),bool(unknown)


def advance(project,paper_id=None):
    """Compare/resolve deterministic artifacts only; never invokes a model."""
    root=_root(project)
    with _writer(root):
        s=_load(root)
        io.require(paper_id is None or paper_id in s['papers'],'Unknown paper')
        for pid in ([paper_id] if paper_id else list(s['papers'])):
            p=copy.deepcopy(s['papers'][pid]);tasks={};paper_tasks=[s['tasks'][pid+':'+role] for role in ('E','R')]
            if p['selection'] or p['technical_failure'] or any(t['status']!='sealed' for t in paper_tasks):continue
            if not p['comparison']:
                receipts=[_path(root,s['attempts'][t['current_attempt_id']]['receipt']) for t in paper_tasks]
                cmp=root/'papers'/pid/'comparison/manifest.json'
                if not cmp.exists():dual.compare(*receipts,cmp.parent)
                _flush_tree(cmp.parent);_fsync_dir(cmp.parent.parent)
                p['comparison']=cmp.relative_to(root).as_posix()
            comparison=dual.validate(_path(root,p['comparison']))
            io.require(comparison['session_id']==p['session_id'],'Comparison session mismatch')
            for task,key in zip(paper_tasks,('extractor_seal_id','reviewer_seal_id')):
                accepted=dual.validate(_path(root,s['attempts'][task['current_attempt_id']]['receipt']))
                io.require(comparison[key]==accepted['seal_id'],'Published comparison differs from sealed readings')
            disputed=any(r['status'] not in {'agreed','agreed_unknown'} for r in comparison['records'])
            at=s['tasks'].get(pid+':A')
            if disputed and s['policy']['max_adjudications_per_paper'] and at is None:
                task=_task(pid,'A',s['event_seq']+1);tasks[task['task_id']]=task;p['status']='awaiting_adjudication'
            elif disputed and at and at['status']!='sealed':
                continue
            else:
                dest=root/'papers'/pid/'selection'
                if at:
                    source=_path(root,s['attempts'][at['current_attempt_id']]['receipt'])
                    if not dest.exists():
                        with io.publish(dest) as stage:
                            for child in source.parent.iterdir():
                                if child.is_dir():shutil.copytree(child,stage/child.name)
                                else:shutil.copyfile(child,stage/child.name)
                    io.require(dual.validate(dest/'manifest.json')['selection_id']==dual.validate(source)['selection_id'],
                               'Published selection differs from accepted adjudication')
                else:
                    decisions=root/'papers'/pid/'default-decisions.json'
                    expected=dict(comparison_id=comparison['comparison_id'],actor='deterministic-controller',decisions=[])
                    if decisions.exists():io.require(_same(io.load(decisions),expected),'Changed automatic decisions')
                    else:_atomic(decisions,expected)
                    if not dest.exists():dual.resolve(_path(root,p['comparison']),decisions,dest)
                    io.require(_same(io.load(dest/'decisions.original.json'),expected),'Published default selection differs')
                selection=dual.validate(dest/'manifest.json');_flush_tree(dest);_fsync_dir(dest.parent)
                gaps,unresolved=_science(selection,comparison)
                p.update(selection=(dest/'manifest.json').relative_to(root).as_posix(),
                    has_material_gaps=bool(p['material_gaps']) or gaps,scientific_unresolved=unresolved,
                    status='completed_with_unresolved' if unresolved else 'completed_with_gaps' if p['material_gaps'] or gaps else 'completed')
            s=_append(root,s,'advance',dict(papers={pid:p},tasks=tasks))
    return status(project)


def status(project,deep=False):
    io.require(type(deep) is bool,'deep must be boolean');root=_root(project);s=_load(root,full=deep)
    if deep:
        for p in s['papers'].values():
            io.check_pin(root,p['session_pin']);dual.validate(_path(root,p['session']))
            for key in ('comparison','selection'):
                if p[key]:dual.validate(_path(root,p[key]))
            if p['selection']:
                comparison=dual.validate(_path(root,p['comparison']))
                selection=dual.validate(_path(root,p['selection']))
                io.require(comparison['session_id']==p['session_id'] and selection['comparison_id']==comparison['comparison_id'],
                           'Terminal comparison/selection identity mismatch')
                for stage,key in (('E','extractor_seal_id'),('R','reviewer_seal_id')):
                    task=s['tasks'][p['paper_id']+':'+stage]
                    receipt=dual.validate(_path(root,s['attempts'][task['current_attempt_id']]['receipt']))
                    io.require(comparison[key]==receipt['seal_id'],'Comparison does not bind accepted reading')
                at=s['tasks'].get(p['paper_id']+':A')
                disputed=any(row['status'] not in {'agreed','agreed_unknown'} for row in comparison['records'])
                io.require(not disputed or not s['policy']['max_adjudications_per_paper'] or at is not None,
                           'Dispute requires bounded adjudication')
                if at:
                    adjudication=dual.validate(_path(root,s['attempts'][at['current_attempt_id']]['receipt']))
                    io.require(adjudication['selection_id']==selection['selection_id'],'Selection differs from accepted adjudication')
                else:
                    io.require(selection['actor']=='deterministic-controller' and
                               io.load(_path(root,p['selection']).parent/'decisions.original.json')['decisions']==[],
                               'Automatic selection must retain default pending unknowns')
                gaps,unknown=_science(selection,comparison)
                io.require(p['has_material_gaps']==(bool(p['material_gaps']) or gaps) and
                           p['scientific_unresolved']==unknown,'Terminal flags differ from typed artifact replay')
        for a in s['attempts'].values():
            if a['receipt']:
                io.check_pin(root,a['receipt_pin']);report=dual.validate(_path(root,a['receipt']))
                io.require(report['actor']==a['handle'],'Accepted actor differs from host evidence')
                if a['stage']!='A':
                    io.require(report['session_id']==a['session_id'] and report['role']==ROLES[a['stage']],
                               'Accepted role/session differs from current attempt')
    return dict(schema_version=SCHEMA,project_id=s['project_id'],execution_mode=s['execution_mode'],policy=s['policy'],
        papers=list(s['papers'].values()),tasks=list(s['tasks'].values()),attempts=list(s['attempts'].values()),
        active_count=sum(a['status'] in ACTIVE for a in s['attempts'].values()),
        agent_calls_reserved=s['agent_calls_reserved'],agent_calls_observed=s['agent_calls_observed'],
        ready_actions=[t['task_id'] for t in s['tasks'].values() if t['status']=='ready' and
                       s['papers'][t['paper_id']]['technical_failure'] is None],
        event_seq=s['event_seq'],event_hash=s['event_hash'],human_reviewed=False,analysis_ready=False)


def checkpoint(project):
    root=_root(project)
    with _writer(root):
        s=_load(root,full=True);_atomic(root/'checkpoint.json',dict(schema_version='adaptive-checkpoint@1',
                 event_seq=s['event_seq'],event_hash=s['event_hash'],state=s),replace=True)
    return root/'checkpoint.json'


def recover(project,attempt_id,observation,reason):
    """Reconcile actual host evidence, retaining unknown launches as occupied slots.

    ``not_launched`` is an explicit host confirmation only for unbound dispatches.
    It refunds reserved model-call budget, preserves the allocated directory/ID,
    and still consumes the finite per-stage dispatch attempt budget (default 3).
    """
    root=_root(project);_observation(observation,allow_not_launched=True);io.text(reason,'recovery reason')
    with _writer(root):
        s=_load(root)
        if attempt_id not in s['attempts']:
            io.require(observation['state']=='not_launched','Unrecorded reservation requires confirmed no launch')
            _identifier(attempt_id,'attempt_id')
            intent=dual._file(root/'attempts'/attempt_id/'reserve-intent.json')
            changes=io.load(intent)
            io.require(set(changes.get('attempts',{}))=={attempt_id},'Orphan intent identity mismatch')
            a=changes['attempts'][attempt_id]
            _check_selected(root,s,a['paper_id'])
            reconciled=_orphan_patch(s,attempt_id,changes,observation,reason)
            _append(root,s,'recover_orphan',reconciled)
            return status(project)
        a=s['attempts'][attempt_id]
        if a['status']=='not_launched' and _same(a['observation'],observation) and a.get('recovery_reason')==reason:
            return status(project)
        changes=_recovery_patch(s,attempt_id,observation,reason)
        _append(root,s,'recover',changes)
    return status(project)


def fail(project,attempt_id,reason_code,reason):
    """Record a stopped technical failure; no scientific absence is auto-retried."""
    root=_root(project)
    with _writer(root):
        s=_load(root);_append(root,s,'fail',_failure_patch(s,attempt_id,reason_code,reason))
    return status(project)


def retry(project,task_id,reason_code,reason):
    """Make a stopped transient failed stage ready within both finite budgets."""
    root=_root(project)
    with _writer(root):
        s=_load(root);changes=_retry_patch(s,task_id,reason_code,reason)
        _check_selected(root,s,changes['tasks'][task_id]['paper_id'])
        _append(root,s,'retry',changes)
    return status(project)


def main(argv=None):
    """Small local host protocol CLI; it launches no model processes."""
    import argparse
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    p=commands.add_parser('init');p.add_argument('spec');p.add_argument('--out',required=True)
    for name in ('status','bind','observe','recover','submit','advance','fail','retry','checkpoint'):
        p=commands.add_parser(name);p.add_argument('project')
        if name in ('bind','observe','recover','submit','fail'):p.add_argument('attempt')
        if name=='retry':p.add_argument('task')
        if name=='status':p.add_argument('--deep',action='store_true')
        if name=='bind':p.add_argument('--handle',required=True)
        if name in ('observe','recover'):p.add_argument('--observation',required=True,help='JSON object or JSON file path')
        if name in ('recover','fail','retry'):p.add_argument('--reason',required=True)
        if name in ('fail','retry'):p.add_argument('--reason-code',required=True)
        if name=='submit':p.add_argument('result')
        if name=='advance':p.add_argument('--paper')
    args=parser.parse_args(argv)
    if args.command=='init':result=init_project(args.spec,args.out)
    elif args.command=='status':result=status(args.project,args.deep)
    elif args.command=='bind':result=bind(args.project,args.attempt,args.handle)
    elif args.command in ('observe','recover'):
        observation=(json.loads(args.observation) if args.observation.lstrip().startswith('{') else io.load(args.observation))
        result=(observe(args.project,args.attempt,observation) if args.command=='observe' else
                recover(args.project,args.attempt,observation,args.reason))
    elif args.command=='submit':result=submit(args.project,args.attempt,args.result)
    elif args.command=='advance':result=advance(args.project,args.paper)
    elif args.command=='fail':result=fail(args.project,args.attempt,args.reason_code,args.reason)
    elif args.command=='retry':result=retry(args.project,args.task,args.reason_code,args.reason)
    else:result=checkpoint(args.project)
    print(json.dumps(str(result) if isinstance(result,Path) else result,ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
