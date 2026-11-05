"""Passive bounded snapshots and private main-derived local replay expectations.

Transport integrity and leaf validation confer no B1 acceptance. Only the main
event-order accepted prefix can supply historical expectation records.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import copy
import hashlib
import io
from functools import wraps
import json
from pathlib import Path
import time
import tempfile
import zipfile

import batch_jobs as batch

def _require(condition,message):
    if not condition:raise ValueError(message)


CAPS=dict(max_member_bytes=134217728,max_total_bytes=536870912,max_files=10000,max_depth=16,max_ratio=200)
_ACTIVE=ContextVar('local_main_replay_expectations',default=None)
_PROOFS=ContextVar('local_operation_physical_proofs',default=None)


@contextmanager
def physical_operation():
    if _PROOFS.get() is not None:
        yield
        return
    token=_PROOFS.set({})
    try:yield
    finally:_PROOFS.reset(token)


def proof_cache():return _PROOFS.get()


def scoped(function):
    @wraps(function)
    def call(*args,**kwargs):
        with physical_operation():return function(*args,**kwargs)
    return call


class AdmissionNeedsInput(ValueError):
    def __init__(self,message='Accepted dependency exceeds bounded admission limits'):
        super().__init__('needs_input: '+message)


class Budget:
    def __init__(self,**limits):
        _require(not set(limits)-set(CAPS),'Unknown admission budget')
        self.limits=dict(CAPS,**limits)
        _require(all(type(v) is int and 0<v<=CAPS[k] for k,v in self.limits.items()),'Invalid admission budget')
        self.deadline=time.monotonic()+300;self.files_checked=0;self.bytes_checked=0
    def check(self):
        if time.monotonic()>=self.deadline:raise AdmissionNeedsInput('Admission deadline exceeded')
    def charge(self,size):
        self.check()
        if type(size) is not int or size<0 or size>self.limits['max_member_bytes'] or self.bytes_checked+size>self.limits['max_total_bytes'] or self.files_checked+1>self.limits['max_files']:raise AdmissionNeedsInput()
        self.bytes_checked+=size;self.files_checked+=1


def read_body(path,maximum,*,budget=None):
    """Bound actual filesystem reads even if a file grows after stat."""
    _require(type(maximum) is int and 0<maximum<=201326592,'Invalid bounded read maximum')
    limit=maximum
    if budget is not None:
        budget.check();limit=min(limit,budget.limits['max_member_bytes'],budget.limits['max_total_bytes']-budget.bytes_checked)
    chunks=[];size=0
    with Path(path).open('rb') as stream:
        while True:
            if budget is not None:budget.check()
            chunk=stream.read(min(65536,limit-size+1))
            if budget is not None:budget.check()
            size+=len(chunk)
            if size>limit:raise AdmissionNeedsInput('Actual read exceeds byte budget')
            if not chunk:break
            chunks.append(chunk)
    if budget is not None:budget.charge(size)
    return b''.join(chunks)


def _load(path,*,budget=None):return _json(read_body(path,201326592,budget=budget))


def _json(body):
    _require(len(body)<=201326592,'Admission metadata exceeds raw output hard limit')
    try:value=json.loads(body.decode('utf-8'),object_pairs_hook=batch._pairs,parse_constant=lambda _:batch.fail('Nonfinite admission JSON'))
    except (UnicodeError,json.JSONDecodeError,RecursionError) as exc:raise ValueError('Invalid bounded admission JSON') from exc
    batch.canonical(value)
    return value


def review_names(data,read):
    _require(isinstance(data,dict) and data.get('review_version') in ('1.0','1.1'),'Known review snapshot required')
    _require(set(data)=={'review_version','inputs','input_fingerprint','events','history','head_sha256','analysis_ready'},'Fixed review manifest schema required')
    expected_inputs={'candidate','target_linkage','target_content_sha256','files','subjects'}|({'correction'} if data['review_version']=='1.1' else set())
    _require(isinstance(data['inputs'],dict) and set(data['inputs'])==expected_inputs,'Fixed review input schema required')
    pins=list(data['inputs']['files'])+list(data['events'])+list(data['history']);names={'review.json'};hashes={}
    for pin in data['events']:
        event=_json(read(pin['path']))
        if event.get('actor',{}).get('kind')=='human':pins.append(event['confirmation'])
    for pin in pins:
        name=batch._relative(pin['path']).as_posix();_require(isinstance(pin.get('sha256'),str) and batch.SHA.fullmatch(pin['sha256']) is not None,'Invalid snapshot pin')
        _require(name not in hashes or hashes[name]==pin['sha256'],'Conflicting snapshot pins');hashes[name]=pin['sha256'];names.add(name)
    for name,sha in hashes.items():_require(hashlib.sha256(read(name)).hexdigest()==sha,'Review transport pin differs')
    return names


def _write_zip(root,names,out,budget):
    root=Path(root);out=Path(out).absolute();_require(not out.exists() and not out.is_symlink(),'Transport output already exists')
    bodies={};estimated=22
    for name in sorted(names):
        path=batch._safe(root,name);_require(path.stat().st_size<=CAPS['max_member_bytes'],'Transport member exceeds hard cap')
        body=read_body(path,134217728,budget=budget);bodies[name]=body
        estimated+=76+2*len(name.encode('utf-8'))+len(body)
        if estimated>134217728:raise AdmissionNeedsInput('Transport archive exceeds 128 MiB')
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as archive:
        for name,body in bodies.items():
            _require(len(name.split('/'))<=CAPS['max_depth'],'Transport path depth exceeds limit')
            budget.charge(len(body));info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.external_attr=0o100600<<16;archive.writestr(info,body)
            if stream.tell()>134217728:raise AdmissionNeedsInput('Transport archive exceeds 128 MiB')
    out.parent.mkdir(parents=True,exist_ok=True)
    output=stream.getvalue();budget.charge(len(output))
    with out.open('xb') as target:
        for offset in range(0,len(output),65536):budget.check();target.write(output[offset:offset+65536])
    return out


def pack_review(path,out,*,budget=None):
    path=Path(path).absolute();budget=budget or Budget();data=_load(path,budget=budget)
    names=review_names(data,lambda name:read_body(batch._safe(path.parent,name),134217728,budget=budget))
    return _write_zip(path.parent,names,out,budget)


def pack_run(run,out,*,budget=None):
    # Structural closure only; the consuming main validates all saved pins and
    # accepted results under current trusted code before selecting anything.
    run=Path(run).absolute();state=batch._read_state(run)
    _require(all(item['active'] is None and item['status'] in batch.TERMINAL for item in state['jobs'].values()),'Parent run must be closed')
    return _write_zip(run,batch._files(run),out,budget or Budget())


def restore(path,out,*,kind,budget=None):
    import bounded_zip
    import content_inventory as inventory
    import local_zip_reader as archives
    path=Path(path).absolute();budget=budget or Budget();budget.check()
    _require(path.is_file() and not path.is_symlink(),'Regular snapshot archive required')
    if path.stat().st_size>134217728:raise AdmissionNeedsInput('Transport archive exceeds 128 MiB')
    body=read_body(path,134217728,budget=budget)
    try:
        archives._preflight_central(archives._CheckedIO(body,budget),file_bytes=len(body),remaining_files=budget.limits['max_files']-budget.files_checked,budget=budget)
        with zipfile.ZipFile(archives._CheckedIO(body,budget)) as archive:
            entries=inventory._entries(archive,budget.limits)
            _require(len({e.orig_filename.casefold() for e in entries})==len(entries),'Case-colliding snapshot paths')
            for e in entries:_require(not e.is_dir() and len(e.orig_filename.split('/'))<=budget.limits['max_depth'],'Snapshot requires bounded regular-file paths')
            limits=dict(budget.limits,max_total_bytes=budget.limits['max_total_bytes']-budget.bytes_checked,max_files=budget.limits['max_files']-budget.files_checked)
            strict=bounded_zip.StrictZipReader(archive,entries,limits);bodies={}
            for entry in entries:
                data=strict.read_member(entry);budget.charge(len(data));bodies[entry.orig_filename]=data
    except archives.LocalZipReadError as exc:raise AdmissionNeedsInput('Snapshot central preflight failed: '+exc.code) from exc
    except bounded_zip.ZipIntegrityError as exc:
        if 'max_' in str(exc) or 'budget' in str(exc):raise AdmissionNeedsInput(str(exc)) from exc
        raise
    if kind=='review':
        _require('review.json' in bodies,'Snapshot review manifest missing')
        names=review_names(_json(bodies['review.json']),lambda name:bodies[name])
        _require(set(bodies)==names,'Review snapshot exact closure differs')
    else:_require(kind=='run' and {'manifest.json','head.json','history/00000000.json','runtime.json'}<=set(bodies),'Closed parent snapshot required')
    with batch._new_output(out) as stage:
        for name,body in bodies.items():
            budget.charge(len(body));target=stage/batch._relative(name);target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:
                for offset in range(0,len(body),65536):budget.check();stream.write(body[offset:offset+65536])
        if kind=='run':batch._read_state(stage)
    return Path(out).absolute()/('review.json' if kind=='review' else '')


def restore_review(path,out,*,budget=None):return restore(path,out,kind='review',budget=budget)


def copy_pin(source_root,pin,target_root,name=None,*,budget):
    batch._check_pin(pin);source=batch._safe(source_root,pin['path']);body=read_body(source,134217728,budget=budget)
    _require(len(body)==pin['bytes'] and hashlib.sha256(body).hexdigest()==pin['sha256'],'Transport changed before bounded copy')
    name=name or pin['path'];target=Path(target_root)/batch._relative(name);target.parent.mkdir(parents=True,exist_ok=True);budget.charge(len(body))
    with target.open('xb') as stream:
        for offset in range(0,len(body),65536):budget.check();stream.write(body[offset:offset+65536])
    return dict(pin,path=name)


def raw_graph(path):
    """Enumerate fixed local artifact/review roots without invoking validators."""
    path=Path(path).absolute();base=path.parent;result=[];seen=set()
    def candidate(cp,ancestor,review_sha=None):
        data=_load(cp)
        if data.get('candidate_version') not in ('local-file-readings/1','local-file-readings/2'):return
        pin=data.get('readings');_require(isinstance(pin,dict) and pin.get('path')=='readings/file-readings.json','Fixed local raw root required')
        rp=batch._safe(cp.parent,pin['path']);_require(batch.digest(rp)==pin.get('sha256'),'Local raw root SHA differs')
        result.append(dict(raw_relative_path=rp.relative_to(base).as_posix(),raw_sha256=batch.digest(rp),path=rp,ancestor=ancestor,review_sha256=review_sha,candidate_sha256=batch.digest(cp)))
    def review(rp,depth):
        _require(depth<=16,'Review ancestry exceeds limit');sha=batch.digest(rp);_require(sha not in seen,'Review ancestry cycle');seen.add(sha)
        data=_load(rp);_require(data.get('review_version') in ('1.0','1.1'),'Known review root required')
        review_names(data,lambda name:read_body(batch._safe(rp.parent,name),134217728))
        pin=data['inputs']['candidate'];_require(pin.get('path')=='candidate/candidates.json','Fixed review candidate root required')
        cp=batch._safe(rp.parent,pin['path']);_require(batch.digest(cp)==pin['sha256'],'Review candidate root SHA differs');candidate(cp,depth>0,sha)
        if data['review_version']=='1.1':
            p=data['inputs']['correction']['predecessor'];_require(p['path']=='predecessor/review.json','Fixed predecessor root required')
            old=batch._safe(rp.parent,p['path']);_require(batch.digest(old)==p['sha256'],'Predecessor root SHA differs');review(old,depth+1)
    data=_load(path)
    if data.get('reviewed_version')=='1.0':
        pin=data['review'];_require(pin['path']=='review/review.json','Fixed reviewed root required')
        rp=batch._safe(base,pin['path']);_require(batch.digest(rp)==pin['sha256'],'Reviewed review SHA differs');review(rp,0)
    elif data.get('review_version') in ('1.0','1.1'):review(path,0)
    elif data.get('candidate_version') in ('local-file-readings/1','local-file-readings/2'):candidate(path,False)
    elif data.get('schema_version') in ('file-readings/1','semantic-notes/1'):
        rp=path if data['schema_version']=='file-readings/1' else batch._safe(base,data['raw_package_pin']['path'])
        result.append(dict(raw_relative_path=rp.relative_to(base).as_posix(),raw_sha256=batch.digest(rp),path=rp,ancestor=False,review_sha256=None,candidate_sha256=None))
    return result


def expectations(graph,*,current_binding,current_runtime,dependencies,runtime_profile_id='current-runtime'):
    result=[]
    for node in graph:
        matched=[]
        for dep in dependencies:
            exact_review=node['review_sha256'] in dep['review_shas'] if node['review_sha256'] is not None else node['candidate_sha256'] in dep['candidate_shas']
            if node['raw_sha256'] in dep['raws'] and exact_review:matched.append(dep)
        if matched:
            dep=matched[0];expected=copy.deepcopy(dep['raws'][node['raw_sha256']]);origin=copy.deepcopy(dep['selector'])
            if not node['ancestor']:
                previous=expected['expected_binding']
                _require(all(batch.canonical(current_binding.get(k))==batch.canonical(previous.get(k)) for k in ('paper_id','paper_doi','protocol_pin','target_canonical_json_sha256','source_pins')),'Unchanged re-admission requires identical own sources/protocol/scientific target')
        else:
            _require(not node['ancestor'],'Historical raw root lacks declared main-accepted dependency')
            expected=dict(expected_binding=current_binding,expected_runtime=current_runtime,creator_expectation=dict(runtime_profile_id=runtime_profile_id,artifact_family='local-file-readings'))
            origin='current_claim'
        result.append(dict(raw_relative_path=node['raw_relative_path'],raw_sha256=node['raw_sha256'],**expected,origin=origin))
    return result


@contextmanager
def replay_scope(path,expected):
    import file_readings as raw
    graph=raw_graph(path);_require(isinstance(expected,list) and len(expected)==len(graph),'Exact all-raw expectation allowlist required')
    by_path={e['raw_relative_path']:e for e in expected};_require(len(by_path)==len(expected),'Duplicate raw expectation root')
    active={}
    for node in graph:
        e=by_path.get(node['raw_relative_path'])
        _require(isinstance(e,dict) and set(e)=={'raw_relative_path','raw_sha256','expected_binding','expected_runtime','creator_expectation','origin'} and e['raw_sha256']==node['raw_sha256'],'Raw expectation set/digest differs')
        _require(isinstance(e['creator_expectation'],dict) and set(e['creator_expectation'])=={'runtime_profile_id','artifact_family'},'Main creator expectation required')
        _load(node['path'])
        header=raw.validate_file_readings(node['path'],replay=False,expected_binding=e['expected_binding'],expected_runtime=e['expected_runtime'])
        _require(batch.canonical(header['binding'])==batch.canonical(e['expected_binding']) and batch.canonical(header['runtime'])==batch.canonical(e['expected_runtime']),'Canonical raw expectation differs')
        active[str(node['path'])]=e
    token=_ACTIVE.set(active)
    try:
        with physical_operation():yield
    finally:_ACTIVE.reset(token)


def bound_expectations(path,binding=None,runtime=None):
    active=_ACTIVE.get()
    if active is None:return binding,runtime
    e=active.get(str(Path(path).absolute()));_require(e is not None and batch.digest(path)==e['raw_sha256'],'Raw root outside main-preflight allowlist')
    for actual,wanted in ((binding,e['expected_binding']),(runtime,e['expected_runtime'])):
        _require(actual is None or batch.canonical(actual)==batch.canonical(wanted),'Nested validator expectation conflicts with main preflight')
    return e['expected_binding'],e['expected_runtime']


def closure(root):
    return {p['path']:{k:p[k] for k in ('sha256','bytes')} for p in batch._pins(root)}


def accepted_record(run,job,claim,artifact,*,generation,event_sha256,genesis,runtime_profile_id,dependencies):
    """Called only after the main result contract and trusted replay succeeded."""
    if artifact['artifact_type']!='reviewed_dataset':return None
    path=batch._safe(run,claim['result_directory']+'/artifacts/'+artifact['path']);data=batch.load(path)
    graph=raw_graph(path)
    if not graph:return None
    rp=batch._safe(path.parent,data['review']['path']);review=batch.load(rp)
    selector=dict(run_genesis=genesis,result_generation=generation,result_event_sha256=event_sha256,job_id=job['job_id'],revision=job['revision'],attempt_id=claim['attempt_id'],artifact_path=artifact['path'],artifact_sha256=artifact['sha256'],review_sha256=batch.digest(rp),head_sha256=review['head_sha256'],input_fingerprint=review['input_fingerprint'])
    protocol=batch.load(batch._verify(batch._job_root(run,job),job['protocol_pin']))
    import file_readings as raw
    expected=expectations(graph,current_binding=raw.expected_binding(job,claim,protocol),current_runtime=batch._worker_runtime(claim['runtime'],job['job_id']),dependencies=dependencies,runtime_profile_id=runtime_profile_id)
    raws={e['raw_sha256']:{k:copy.deepcopy(e[k]) for k in ('expected_binding','expected_runtime','creator_expectation')} for e in expected}
    return dict(selector=selector,review_sha256=batch.digest(rp),review_closure=closure(rp.parent),raws=raws,
                review_shas={n['review_sha256'] for n in graph if n['review_sha256']},candidate_shas={n['candidate_sha256'] for n in graph if n['candidate_sha256']},
                paper_id=job['paper_id'],paper_doi=job.get('paper_doi'),source_pins=copy.deepcopy(job['source_pins']),protocol=protocol)


def resolve_dependencies(job,job_root,eligible,*,generation,budget=None,parent_entries=()):
    selected=[];budget=budget or Budget()
    pins=[p for p in job['decision_input']['pins'] if p.get('version')=='accepted-review-snapshot/1']
    _require(len(pins)<=1,'Only one fixed predecessor review transport is supported')
    for pin in pins:
        _require(pin['path']=='inputs/predecessor-review.zip','Fixed predecessor review transport path required')
        path=batch._verify(job_root,pin)
        with tempfile.TemporaryDirectory(prefix='local-review-admission-') as temporary:
            rp=restore_review(path,Path(temporary).resolve()/'review',budget=budget);actual=closure(rp.parent);sha=batch.digest(rp)
            matches=[e for e in [*eligible,*parent_entries] if e['review_sha256']==sha and e['review_closure']==actual and e['paper_id']==job['paper_id'] and e['paper_doi']==job.get('paper_doi')]
        _require(matches,'Review dependency is not an earlier main-accepted exact snapshot')
        # Same-run entries are only drawn from a validated earlier prefix.
        for e in matches:
            if e not in parent_entries:_require(e['selector']['result_generation']<generation,'Dependency is forward/self relative to revision admission')
        selected.append(copy.deepcopy(matches[0]))
    return selected


def parent_kind(parent):
    """Classify closed parent contracts without following any referenced path.

    Historical provenance is bookkeeping only. An authority marker can never
    fall back to provenance, even when contradictory inert flags are present.
    """
    if parent is None:return 'none'
    _require(isinstance(parent,dict),'Invalid parent contract')
    if 'schema_version' in parent:
        _require(set(parent)=={'schema_version','archive_pin','head','selected'} and parent['schema_version']=='accepted-parent/1','Invalid accepted parent proof')
        batch._check_pin(parent['archive_pin'])
        selected=parent['selected'];keys={'job_id','revision','attempt_id','artifact_path','artifact_sha256','review_sha256','head_sha256','input_fingerprint'}
        _require(isinstance(selected,dict) and set(selected)==keys,'Exact parent accepted selector required')
        for key in ('job_id','attempt_id'):batch._identifier(selected[key])
        batch._relative(selected['artifact_path'])
        _require(type(selected['revision']) is int and selected['revision']>0,'Invalid parent selected revision')
        _require(all(isinstance(selected[k],str) and batch.SHA.fullmatch(selected[k]) is not None for k in ('artifact_sha256','review_sha256','head_sha256','input_fingerprint')),'Invalid parent selector hash')
        kind='accepted_parent'
    else:
        flags=dict(provenance_only=True,main_process_only=True,never_worker_input=True,external_dependency=False,required_for_worker_or_replay=False,parent_answers_copied=False)
        pins=('controller_context_pin','first_draft_seal_pin','original_manifest_pin','portable_summary_pin')
        _require(set(parent)==set(flags)|set(pins)|{'run_id','head','code_commit'},'Unknown parent provenance contract')
        _require(all(parent[key] is expected for key,expected in flags.items()),'Legacy parent provenance requires literal inert flags')
        batch._identifier(parent['run_id']);commit=parent['code_commit']
        _require(isinstance(commit,str) and 7<=len(commit)<=40 and all(c in '0123456789abcdef' for c in commit),'Invalid legacy parent code commit')
        for name in pins:
            pin=parent[name]
            _require(isinstance(pin,dict) and set(pin)=={'path','sha256','bytes'},'Invalid legacy parent informational pin')
            batch._check_pin(pin)  # Structural only: never verify/open the path.
        kind='legacy_provenance'
    head=parent['head']
    _require(isinstance(head,dict) and set(head)=={'generation','event_sha256'} and type(head['generation']) is int and head['generation']>=0 and isinstance(head['event_sha256'],str) and batch.SHA.fullmatch(head['event_sha256']) is not None,'Invalid parent head metadata')
    return kind


def parent_entries(run,parent,*,ancestry=(),budget=None):
    if parent_kind(parent)!='accepted_parent':return []
    _require(len(ancestry)<16,'Parent run ancestry exceeds limit')
    budget=budget or Budget();path=batch._verify(run,parent['archive_pin']);sha=batch.digest(path);_require(sha not in ancestry,'Parent run ancestry cycle')
    with tempfile.TemporaryDirectory(prefix='local-parent-admission-') as temporary:
        root=restore(path,Path(temporary).resolve()/'run',kind='run',budget=budget)
        state=batch._validated_state(root,_ancestry=(*ancestry,sha),_budget=budget)
        _require(all(i['active'] is None and i['status'] in batch.TERMINAL for i in state['jobs'].values()),'Parent run must be genuinely closed')
        _require(batch.canonical(state['head'])==batch.canonical(parent['head']),'Pinned parent head differs')
        selected=parent['selected'];keys={'job_id','revision','attempt_id','artifact_path','artifact_sha256','review_sha256','head_sha256','input_fingerprint'}
        _require(isinstance(selected,dict) and set(selected)==keys,'Exact parent accepted selector required')
        matches=[e for e in state['accepted_dependencies'] if all(batch.canonical(e['selector'].get(k))==batch.canonical(v) for k,v in selected.items())]
        _require(len(matches)==1,'Parent selector does not select one accepted reviewed artifact')
        return [copy.deepcopy(matches[0])]
