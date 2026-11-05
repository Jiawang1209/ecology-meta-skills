#!/usr/bin/env python3
"""Portable, one-writer batch queue. No model invocation or scientific approval.

Inputs are frozen as bytes. Only trusted typed artifact replay can complete an
extraction task. Metadata coverage alone never validates scientific numbers.
"""
import argparse
from contextlib import contextmanager
import copy
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

VERSION = 'batch-runtime/1'
TERMINAL = {'succeeded', 'partial', 'failed', 'needs_input', 'excluded'}
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z')
SHA = re.compile(r'[0-9a-f]{64}\Z')
MANIFEST_KEYS = {'schema_version','version','run_id','frozen_at','status','initialization_status','split_pin','numeric_rules_pin','jobs','scientific_gates','synthetic','parent_run'}
JOB_KEYS = {'schema_version','job_id','revision','paper_id','paper_doi','split','protocol_pin','source_pins','target_canonical_json_sha256','candidate_input','decision_input','task_scope','task_kind','requested_artifact_types','materials','missing_materials','publication_completeness','family_grouping','runtime','status','attempt','output_directory','dependency_fingerprint','cache_status','scientific_status','analysis_ready'}
RESULT_KEYS = {'schema_version','synthetic','job_id','revision','attempt_id','claim_identity','started_at','finished_at','runtime','dependency_pins','dependency_fingerprint','process_status','format_status','job_status','artifacts','source_coverage','missing_materials','publication_completeness','failures','review_queue','scientific_status','analysis_ready','exclusion_decision'}
PIN_KEYS = {'path','sha256','bytes','version','source_role','source_version','source_urls','protocol_id','artifact_type'}

PROTOCOL_KEYS = {'schema_version','version','protocol_id','frozen_at','paper_id','paper_doi','split','status','formal_meta_analysis_protocol','human_approval_status','human_gold','analysis_ready','target_frozen_from_manifest','target_canonical_json_sha256','target_change_rule','scope','eligibility_rules','required_provenance_fields','numeric_comparison_policy','family_grouping','source_inputs','materials','missing_materials','publication_completeness','worker_rules','target'}


class BatchError(ValueError):
    """Machine-readable rejection; rejection is never a failed worker result."""
    def __init__(self, reason, stage='validation', affected=None):
        super().__init__(reason)
        self.detail = dict(reason=reason, stage=stage, affected=affected)


class CriticalFileReplayError(Exception):
    """An unclassified critical child lane cannot publish a history event."""
    def __init__(self):
        super().__init__('critical_file_replay_transport')


def fail(reason, stage='validation', affected=None):
    raise BatchError(reason, stage, affected)


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def _external_path(raw):
    """Check raw external spelling before lexical normalization; never resolve links."""
    if not isinstance(raw,(str,Path)) or '\0' in str(raw):fail('Invalid filesystem path')
    path=Path(raw)
    if not path.is_absolute():path=Path.cwd()/path
    if any(p.is_symlink() for p in (path,*path.parents)):fail('Symlink path forbidden')
    # POSIX permits exactly two leading slashes; use a single local root so
    # lexical aliases cannot evade containment on Darwin or other local hosts.
    return Path('/'+os.path.normpath(str(path)).lstrip('/'))


def _collector_paths(run, out):
    run=_external_path(run);out=_external_path(out)
    if not run.is_dir():fail('Source run must be an existing directory')
    overlap=run==out or run in out.parents or out in run.parents
    # Compare identities in both directions for case-insensitive aliases and
    # existing mount aliases. No destination is created by this check.
    overlap=overlap or any(p.exists() and p.samefile(run) for p in (out,*out.parents))
    if out.exists():overlap=overlap or any(p.exists() and p.samefile(out) for p in (run,*run.parents))
    if overlap:fail('Collection output must be outside source run; paths must not overlap')
    return run,out


def _pairs(items):
    result={}
    for key,value in items:
        if key in result: fail('Duplicate JSON key: '+key)
        result[key]=value
    return result


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=_pairs,
                          parse_constant=lambda s:fail('Nonfinite JSON: '+s))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail('Unreadable JSON: '+str(exc), affected=str(path))


def _write(path, data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:
        f.write(canonical(data)+b'\n');f.flush();os.fsync(f.fileno())


def _identifier(value):
    if not isinstance(value,str) or not IDENTIFIER.fullmatch(value): fail('Unsafe identifier',affected=value)
    return value


def _relative(value):
    if not isinstance(value,str) or not value or '\\' in value or '\x00' in value:
        fail('Invalid relative path',affected=value)
    p=PurePosixPath(value)
    if p.is_absolute() or str(p)!=value or any(x in ('','.','..') for x in value.split('/')) or ':' in value:
        fail('Unsafe relative path',affected=value)
    return p


def _safe(root, name, *, file=True):
    rel=_relative(name);root=Path(root).absolute()
    if root.is_symlink():fail('Symlink root forbidden',affected=str(root))
    target=root
    for part in rel.parts:
        target=target/part
        if target.is_symlink():fail('Symlink forbidden',affected=str(target))
    if file and not target.is_file():fail('Missing regular file',affected=name)
    return target


def _pin(root, name, **extra):
    p=_safe(root,name)
    return dict(path=name,bytes=p.stat().st_size,sha256=digest(p),**extra)


def _check_pin(pin):
    if not isinstance(pin,dict) or set(pin)-PIN_KEYS or not {'path','sha256','bytes'}<=set(pin):fail('Invalid pin schema')
    _relative(pin['path'])
    if not isinstance(pin['sha256'],str) or not SHA.fullmatch(pin['sha256']):fail('Invalid SHA pin')
    if type(pin['bytes']) is not int or pin['bytes']<0:fail('Invalid byte count')
    for key in ('version','source_role','source_version','protocol_id'):
        if key in pin and (not isinstance(pin[key],str) or not pin[key]):fail('Invalid pin '+key)
    if 'source_urls' in pin and (not isinstance(pin['source_urls'],list) or not all(isinstance(v,str) for v in pin['source_urls'])):fail('Invalid source URLs')
    return pin


def _verify(root, pin):
    _check_pin(pin);p=_safe(root,pin['path'])
    if p.stat().st_size!=pin['bytes'] or digest(p)!=pin['sha256']:fail('Pin bytes/SHA mismatch',affected=pin['path'])
    return p


def _files(root, *, exclude_subtrees=()):
    root=Path(root);result=[];folded=set();excluded=set(exclude_subtrees)
    for name in excluded:_relative(name)
    if root.is_symlink():fail('Symlink directory forbidden')
    def walk(directory):
        with os.scandir(directory) as stream:entries=sorted(stream,key=lambda e:e.name)
        for entry in entries:
            p=Path(entry.path);name=p.relative_to(root).as_posix()
            # Prune before stat/iteration. Active worker outputs may be created,
            # renamed or deleted while main reconstructs immutable queue state.
            if name in excluded:continue
            if entry.is_symlink():fail('Symlink forbidden',affected=str(p))
            if entry.is_file(follow_symlinks=False):
                if name.casefold() in folded:fail('Case-colliding files',affected=name)
                folded.add(name.casefold());result.append(name)
            elif entry.is_dir(follow_symlinks=False):walk(p)
            else:fail('Nonregular filesystem entry',affected=str(p))
    walk(root)
    return sorted(result)


def _pins(root):
    return [_pin(root,name) for name in _files(root)]


def _copy_pin(source_root, pin, dest_root, name=None):
    source=_verify(source_root,pin);name=name or pin['path'];dest=_safe(dest_root,name,file=False)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as src,dest.open('xb') as out:shutil.copyfileobj(src,out)
    updated=dict(pin,path=name);_verify(dest_root,updated)
    # Verify original again to detect a source changing while copied.
    _verify(source_root,pin)
    return updated


def _publish(stage, out):
    """Atomic directory publish with native no-replace; never overwrite a race."""
    stage=Path(stage).absolute();out=Path(out).absolute()
    libc=ctypes.CDLL(None,use_errno=True)
    if sys.platform=='darwin':
        fn=libc.renamex_np;fn.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint]
        result=fn(os.fsencode(stage),os.fsencode(out),4)  # RENAME_EXCL
    elif sys.platform.startswith('linux'):
        fn=libc.renameat2;fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
        result=fn(-100,os.fsencode(stage),-100,os.fsencode(out),1)  # RENAME_NOREPLACE
    else:fail('Atomic no-replace directory publish unsupported on this platform')
    if result:fail('Output collision or publish failure: '+os.strerror(ctypes.get_errno()),'publish',str(out))


@contextmanager
def _new_output(out):
    out=Path(out).absolute()
    if os.path.lexists(out):fail('Output directory already exists','publish',str(out))
    out.parent.mkdir(parents=True,exist_ok=True)
    # Reject symlink ancestors, including the user-selected output root.
    for parent in (out.parent,*out.parent.parents):
        if parent.is_symlink():fail('Symlink output ancestor forbidden')
    with tempfile.TemporaryDirectory(prefix='.batch-staging-',dir=out.parent) as temporary:
        stage=Path(temporary)/'new';stage.mkdir()
        yield stage
        _publish(stage,out)


@contextmanager
def _writer(run):
    run=Path(run).absolute();lock=run/'.writer.lock'
    if run.is_symlink():fail('Symlink run forbidden')
    try:fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:fail('Another writer owns the run','lock')
    try:
        os.write(fd,canonical(dict(pid=os.getpid(),created_at=now())));os.close(fd)
        yield
    finally:lock.unlink()


def _utc(value):
    if not isinstance(value,str):fail('UTC timestamp required')
    try:parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    except ValueError:fail('Invalid timestamp')
    if parsed.utcoffset() is None or parsed.utcoffset().total_seconds()!=0:fail('Timestamp must be UTC')
    return parsed


def _absent(value):
    if not isinstance(value,dict) or set(value)!={'status','pins'} or value['status'] not in ('present','absent') or not isinstance(value['pins'],list):fail('Explicit present/absent dependency required')
    if (value['status']=='present')!=bool(value['pins']):fail('Present/absent pins disagree')
    for p in value['pins']:_check_pin(p)


def _job_schema(job):
    required={'schema_version','job_id','revision','paper_id','split','protocol_pin','source_pins','candidate_input','decision_input','task_scope','materials','analysis_ready'}
    if not isinstance(job,dict) or set(job)-JOB_KEYS or not required<=set(job) or job['schema_version']!='batch-job/1':fail('Invalid job schema')
    _identifier(job['job_id']);_identifier(job['paper_id'])
    if type(job['revision']) is not int or job['revision']<1:fail('Invalid revision')
    if job['split'] not in ('dev','heldout'):fail('Invalid paper split')
    if job['analysis_ready'] is not False or job.get('scientific_status','pending_human')!='pending_human':fail('Scientific release prohibited')
    if not isinstance(job['task_scope'],str) or not job['task_scope'].strip():fail('Task scope required')
    if job.get('task_kind','extraction') not in ('extraction','metadata_inventory','file_reading'):fail('Unknown task kind')
    requested=_requested(job)
    if not isinstance(requested,list) or not requested or len(requested)!=len(set(requested)) or any(v not in ('coverage','readings','candidates','reviewed_dataset','file_readings','semantic_notes') for v in requested):fail('Invalid requested artifact types')
    if job.get('task_kind')=='file_reading' and 'file_readings' not in requested:fail('File reading task requires file_readings')
    _check_pin(job['protocol_pin'])
    if not isinstance(job['source_pins'],list) or not job['source_pins']:fail('Source pins required')
    for p in job['source_pins']:_check_pin(p)
    _absent(job['candidate_input']);_absent(job['decision_input'])
    names=[]
    for p in job['source_pins']+job['candidate_input']['pins']+job['decision_input']['pins']:
        parts=_relative(p['path']).parts
        if len(parts)!=2 or parts[0]!='inputs':fail('Worker inputs require inputs/<basename>',affected=p['path'])
        names.append(p['path'].casefold())
    if len(names)!=len(set(names)):fail('Duplicate/case-colliding job input paths')
    if not isinstance(job['materials'],list):fail('Materials must be a list')
    seen=set()
    for item in job['materials']:
        if not isinstance(item,dict) or not isinstance(item.get('material_id'),str) or item['material_id'] in seen:fail('Invalid/duplicate material')
        seen.add(item['material_id'])
        if item.get('acquisition_status') not in ('available','declared_unacquired','not_accessible') or item.get('target_relevance') not in ('unknown','required','relevant','not_required_verified') or item.get('read_status') not in ('unread','read','unsupported','failed'):fail('Invalid material state')
        if item.get('pin') is not None:
            if item['pin'] not in job['source_pins']:fail('Material pin must be own source')
        if item['acquisition_status']=='available' and item.get('pin') is None:fail('Available material requires a pin')
    expected=[m for m in job['materials'] if m['acquisition_status']!='available']
    if job.get('missing_materials',expected)!=expected:fail('Missing material declarations differ')
    if job.get('publication_completeness','unknown')!='unknown':fail('Publication completeness requires separate future evidence contract')


def _protocol(path, job, *, numeric_rules=None):
    p=load(path)
    if not isinstance(p,dict) or set(p)-PROTOCOL_KEYS or p.get('schema_version')!='worker-protocol/1' or p.get('paper_id')!=job['paper_id']:fail('Worker protocol schema/paper mismatch')
    # Both absent is valid. A DOI supplied on either side requires the same
    # exact nonempty declaration on both sides; never silently fill or alias it.
    protocol_doi=p.get('paper_doi');job_doi=job.get('paper_doi')
    for value in (protocol_doi,job_doi):
        if value is not None and (not isinstance(value,str) or not value.strip()):fail('Invalid protocol/job DOI declaration')
    if protocol_doi!=job_doi:fail('Worker protocol/job DOI mismatch or one-sided DOI')
    declared_bindings=dict(split=job['split'],materials=job['materials'],missing_materials=[m for m in job['materials'] if m['acquisition_status']!='available'],family_grouping=job.get('family_grouping'),publication_completeness=job.get('publication_completeness','unknown'))
    for field,expected in declared_bindings.items():
        if field in p and canonical(p[field])!=canonical(expected):fail('Worker protocol/job frozen declaration differs: '+field)
    if 'numeric_comparison_policy' in p and canonical(p['numeric_comparison_policy'])!=canonical(numeric_rules):fail('Worker numeric policy differs from pinned numeric rules')
    if isinstance(p.get('target'),dict) and 'local_source_version_relation' in p['target']:
        relation=p['target']['local_source_version_relation']
        if not isinstance(relation,dict) or set(relation)!={'previous_article_sha256','article_sha256'} or any(not isinstance(v,str) or SHA.fullmatch(v) is None for v in relation.values()):fail('Invalid frozen local source-version relation')
    if p.get('analysis_ready',False) is not False or p.get('human_gold',False) is not False:fail('Worker protocol claims scientific approval')
    if 'source_inputs' in p and p['source_inputs']!=job['source_pins']:fail('Protocol source pins differ')
    target=p.get('target_frozen_from_manifest')
    if target is not None or 'target_canonical_json_sha256' in p:
        if target is None or fingerprint(target)!=p.get('target_canonical_json_sha256'):fail('Protocol target canonical SHA mismatch')
    if 'target_canonical_json_sha256' in job:
        declared=job['target_canonical_json_sha256']
        if not isinstance(declared,str) or not SHA.fullmatch(declared) or declared!=p.get('target_canonical_json_sha256'):fail('Job target SHA differs from worker projected target')
    # Protocol strings are instructions, but explicit path fields can only point
    # to this worker's own fixed files. Never follow arbitrary source prose.
    forbidden={'metadata_evidence','source_manifest_audit_pin','preserved_but_not_worker_inputs','original_pin','original_path','parent_protocol_pin','reference_path','audit_map'}
    own={x['path'] for x in job['source_pins']}|{'protocol.json'}
    def walk(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key in forbidden:fail('Main-only field leaked into worker protocol',affected=key)
                if key in ('path','source_path','file_path') and isinstance(item,str) and item not in own:fail('Protocol path outside own input allowlist',affected=item)
                walk(item)
        elif isinstance(value,list):
            for item in value:walk(item)
    walk(p)
    if isinstance(p.get('target'),dict) and 'local_source_occurrences' in p['target']:
        import local_candidate_sources
        local_candidate_sources.validate_occurrences(p,job['source_pins'])
    return p


def _bind_split(jobs, split):
    """A declared groups list is the supported paper/DOI/split assignment.

    Minimal synthetic split objects without groups remain byte-pinned only.
    Extra panel groups may remain undispatched; every actual job must match.
    """
    if not isinstance(split,dict) or 'groups' not in split:return
    groups=split['groups']
    if not isinstance(groups,list):fail('Pinned split groups must be a list')
    indexed={}
    for group in groups:
        if not isinstance(group,dict) or not {'paper_id','paper_doi','split'}<=set(group):fail('Malformed pinned split group identity')
        paper=_identifier(group['paper_id'])
        if paper in indexed:fail('Duplicate pinned split paper')
        if group['paper_doi'] is not None and (not isinstance(group['paper_doi'],str) or not group['paper_doi'].strip()):fail('Invalid pinned split DOI')
        if group['split'] not in ('dev','heldout'):fail('Invalid pinned split assignment')
        indexed[paper]=group
    for job in jobs:
        group=indexed.get(job['paper_id'])
        if group is None or canonical(group['paper_doi'])!=canonical(job.get('paper_doi')) or group['split']!=job['split']:fail('Job identity/split differs from pinned split groups',affected=job['job_id'])


def _pdf_entries(options):
    """Inspect only the known job-plan mapping; preserve main-only options."""
    if not isinstance(options,dict):fail('Runtime reader options must be an object')
    if 'file_readings' not in options:return []
    plans=options['file_readings']
    if not isinstance(plans,dict):fail('Reader plans must be a job mapping')
    import file_readings
    pdfs=[]
    for job_id,plan in plans.items():
        _identifier(job_id)
        if not isinstance(plan,list) or not all(isinstance(entry,dict) and 'source_pin' in entry for entry in plan):
            fail('Reader plan entries must be objects with source pins')
        file_readings.validate_plan(plan,[entry['source_pin'] for entry in plan])
        pdfs.extend(file_readings.pdf_entries_validated(plan))
    return pdfs


def _runtime(stage, override):
    override=override or {}
    allowed={'model_version','provider','reader_options','execution_mode','agent_id'}
    if not isinstance(override,dict) or set(override)-allowed:fail('Unsupported runtime override; implementation pins are measured, not supplied')
    options=override.get('reader_options',{})
    pdfs=_pdf_entries(options)
    code=Path(__file__).resolve().parent;skill=code.parent
    for name in sorted(p.relative_to(skill).as_posix() for p in skill.rglob('*') if p.is_file() and p.suffix in ('.py','.md','.json') and '__pycache__' not in p.parts):
        source=skill/name;target=stage/'runtime/skill'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    executable=Path(sys.executable).resolve()
    interpreter=dict(implementation=platform.python_implementation(),version=sys.version,cache_tag=sys.implementation.cache_tag,executable_sha256=digest(executable),platform=platform.platform(),stdlib='actual_interpreter_runtime')
    import direct_pdf_reader
    pdf_binding=direct_pdf_reader.capture_execution() if pdfs else None
    external=[]
    for name in ('pdftotext','pdfinfo'):
        if pdf_binding is not None:
            tool=pdf_binding['tools'][name];external.append(dict(name=name,status=tool['status'],sha256=tool['sha256']))
        else:
            path=shutil.which(name)
            external.append(dict(name=name,status='available' if path else 'absent',sha256=digest(Path(path).resolve()) if path else None))
    pins=_pins(stage/'runtime')
    pins=[dict(p,path='runtime/'+p['path']) for p in pins]
    options=override.get('reader_options',{})
    canonical(options)
    mode=override.get('execution_mode','serial')
    if mode not in ('serial','host_subagent'):fail('Runtime execution mode must be actual serial or host_subagent')
    for name in ('model_version','provider'):
        if name in override and (not isinstance(override[name],str) or not override[name]):fail('Runtime identity must be text or unknown')
    value=dict(schema_version=VERSION,binding_status='bound',model_version=override.get('model_version','unknown'),provider=override.get('provider','unknown'),execution_mode=mode,agent_id=override.get('agent_id'),interpreter=interpreter,external_readers=external,tool=dict(status='bound',pins=[p for p in pins if p['path'].endswith('.py')]),reader=dict(status='bound',pins=[p for p in pins if p['path'].endswith('.py')]),options=dict(status='bound',value=options,sha256=fingerprint(options)),skill=dict(status='bound',module_pins=pins),predictive_equivalence_contract=None)
    if pdf_binding is not None:value['direct_pdf_execution']=pdf_binding
    _write(stage/'runtime.json',value)
    return value


def _dependencies(job, manifest, runtime):
    return dict(source_pins=sorted(job['source_pins'],key=lambda p:p['path']),protocol_pin=job['protocol_pin'],split_pin=manifest['split_pin'],numeric_rules_pin=manifest['numeric_rules_pin'],candidate_input=job['candidate_input'],decision_input=job['decision_input'])


def _key(job, deps, runtime):
    return fingerprint(dict(job={k:v for k,v in job.items() if k not in {'runtime','status','attempt','output_directory','dependency_fingerprint','cache_status'}},dependencies=deps,runtime=runtime))


def _stage_job(root, job, input_root, mapping=None, *, numeric_rules=None, admission_budget=None):
    _job_schema(job);result=copy.deepcopy(job)
    for field in ('source_pins',):
        for p in job[field]:
            original=mapping.get(p['path']) if mapping is not None else p
            if original is None or any(original.get(k)!=p[k] for k in ('sha256','bytes')):fail('Audit source mapping mismatch')
            _copy_pin(input_root,original,root,p['path'])
    for field in ('candidate_input','decision_input'):
        copied=[]
        for p in job[field]['pins']:
            if p.get('version')=='accepted-review-snapshot/1':
                import local_admission_transport as admission
                copied.append(admission.copy_pin(input_root,p,root,budget=admission_budget or admission.Budget()))
            else:copied.append(_copy_pin(input_root,p,root))
        result[field]['pins']=sorted(copied,key=lambda p:p['path'])
    result['source_pins']=sorted(result['source_pins'],key=lambda p:p['path'])
    result['protocol_pin']=_copy_pin(input_root,job['protocol_pin'],root,'protocol.json')
    _protocol(root/'protocol.json',result,numeric_rules=numeric_rules)
    result.update(status='queued',attempt=None,output_directory=None,scientific_status='pending_human',analysis_ready=False)
    result.pop('runtime',None);result.pop('dependency_fingerprint',None);result.pop('cache_status',None)
    _write(root/'job.json',result)
    return result


def _append(run, state, kind, *, job_id=None, data=None, pins=None):
    old=state['head'] if state else None;generation=0 if old is None else old['generation']+1
    event=dict(schema_version='batch-event/1',generation=generation,parent_event_sha256=None if old is None else old['event_sha256'],created_at=now(),kind=kind,job_id=job_id,data=data or {},pins=pins or [])
    name=f'history/{generation:08d}.json';_write(run/name,event)
    head=dict(generation=generation,event_sha256=digest(run/name))
    temp=run/('.head-'+uuid.uuid4().hex);_write(temp,head);os.replace(temp,run/'head.json')
    return head


def init_jobs(manifest, out, *, input_root=None, audit_map=None, runtime=None):
    """Atomically freeze a manifest and actual toolchain; never dispatch a job."""
    source=Path(manifest).absolute();m=load(source)
    if not isinstance(m,dict) or set(m)-MANIFEST_KEYS or m.get('schema_version')!='batch-manifest/1':fail('Invalid manifest schema')
    for name in ('frozen_at','split_pin','numeric_rules_pin','jobs','scientific_gates'):
        if name not in m:fail('Manifest missing '+name)
    _utc(m['frozen_at'])
    if not isinstance(m['jobs'],list) or not m['jobs']:fail('Nonempty jobs required')
    names=[]
    for job in m['jobs']:_job_schema(job);names.append(job['job_id'].casefold())
    if len(names)!=len(set(names)):fail('Duplicate/case-colliding job IDs')
    # Local-file plans are fully expanded before any runtime/claim is frozen.
    if runtime is not None and not isinstance(runtime,dict):fail('Runtime override must be an object')
    supplied_options=(runtime or {}).get('reader_options',{})
    if not isinstance(supplied_options,dict):fail('Runtime reader options must be an object')
    plans=supplied_options.get('file_readings',{})
    if not isinstance(plans,dict) or set(plans)-{j['job_id'] for j in m['jobs']}:fail('Reader plans must be keyed only by own run jobs')
    for job in m['jobs']:
        if job['job_id'] in plans:
            import file_readings
            file_readings.validate_plan(plans[job['job_id']],job['source_pins'])
        elif job.get('task_kind')=='file_reading':fail('File reading job needs explicit reader plan before init/claim')
    input_root=Path(input_root).absolute() if input_root is not None else source.parent
    for job in m['jobs']:
        protocol=load(_verify(input_root,job['protocol_pin']))
        if isinstance(protocol.get('target'),dict) and 'local_source_occurrences' in protocol['target']:
            import local_candidate_sources
            if job['job_id'] not in plans:fail('Local occurrences require frozen physical plan')
            local_candidate_sources.validate_occurrences(protocol,job['source_pins'],plans[job['job_id']])
    audit=load(audit_map) if audit_map else None
    if audit is not None and (not isinstance(audit,dict) or audit.get('schema_version')!='batch-audit-map/1' or audit.get('main_process_only') is not True):fail('Invalid main-only audit map')
    mappings={}
    if audit is not None:
        for item in audit['jobs']:
            jid=item['job_id']
            if jid in mappings:fail('Duplicate audit job')
            mappings[jid]={}
            for entry in item['source_mapping']:
                key=entry['logical_path']
                if key in mappings[jid]:fail('Duplicate audit source mapping')
                mappings[jid][key]=entry['original_pin']
    import local_admission_transport as admission
    parent_mode=admission.parent_kind(m.get('parent_run'))
    admission_budget=admission.Budget()
    with _new_output(out) as stage:
        bound=_runtime(stage,runtime);final=copy.deepcopy(m)
        final.update(run_id=_identifier(m.get('run_id') or 'run-'+uuid.uuid4().hex),status='initialized',initialization_status='bound',initialized_at=now())
        # Input manifest retained only in main process; workers never see it.
        _write(stage/'preparation-manifest.json',m)
        if audit is not None:_write(stage/'main-audit-map.json',audit)
        for name,target in (('split_pin','dependencies/split.json'),('numeric_rules_pin','dependencies/numeric-rules.json')):
            final[name]=_copy_pin(input_root,m[name],stage,target)
        if parent_mode=='accepted_parent':
            parent=copy.deepcopy(m['parent_run'])
            parent['archive_pin']=admission.copy_pin(input_root,parent['archive_pin'],stage,'dependencies/parent-run.zip',budget=admission_budget);final['parent_run']=parent
        jobs=[]
        for job in m['jobs']:
            folder=stage/f"jobs/{job['job_id']}/revisions/{job['revision']}"
            folder.mkdir(parents=True)
            jobs.append(_stage_job(folder,job,input_root,mappings.get(job['job_id']) if audit is not None else None,numeric_rules=load(stage/'dependencies/numeric-rules.json'),admission_budget=admission_budget))
        final['jobs']=jobs;_write(stage/'manifest.json',final)
        _append(stage,None,'init',data=dict(run_id=final['run_id']),pins=_pins(stage))
        _validated_state(stage,_budget=admission_budget)
    return Path(out).absolute()


def _read_state(run):
    run=Path(run).absolute();head=load(_safe(run,'head.json'))
    if not isinstance(head,dict) or set(head)!={'generation','event_sha256'} or type(head['generation']) is not int or head['generation']<0 or not isinstance(head['event_sha256'],str) or not SHA.fullmatch(head['event_sha256']):fail('Invalid head')
    manifest=load(_safe(run,'manifest.json'));runtime=load(_safe(run,'runtime.json'))
    jobs={j['job_id']:dict(job=j,status='queued',attempts=[],active=None,admission_generation=0) for j in manifest['jobs']}
    expected=set();parent=None;events=[]
    for n in range(head['generation']+1):
        name=f'history/{n:08d}.json';path=_safe(run,name);event=load(path)
        if event.get('schema_version')!='batch-event/1' or event.get('generation')!=n or event.get('parent_event_sha256')!=parent:fail('Broken history chain')
        _utc(event['created_at']);parent=digest(path);expected.add(name);events.append(event)
        for p in event['pins']:_verify(run,p);expected.add(p['path'])
        kind=event['kind'];data=event['data'];jid=event['job_id']
        if n==0:
            if kind!='init':fail('Missing initial event')
            continue
        if jid not in jobs:fail('History job missing')
        item=jobs[jid]
        if kind=='claim':
            if item['status']!='queued' or item['active'] is not None:fail('Illegal claim transition')
            claim=load(_safe(run,data['claim_path']));item['status']='running';item['active']=claim;item['attempts'].append(dict(claim=claim,result=None,claim_generation=n,admission_generation=item['admission_generation']))
        elif kind=='result':
            if item['active'] is None:fail('Result without active claim')
            result=load(_safe(run,data['result_path']))
            if result['attempt_id']!=item['active']['attempt_id']:fail('Result attempt history mismatch')
            item['attempts'][-1]['result']=result;item['attempts'][-1]['result_generation']=n;item['status']=result['job_status'];item['active']=None
        elif kind=='recovery':
            if item['active'] is None or data['attempt_id']!=item['active']['attempt_id']:fail('Recovery without current claim')
            item['attempts'][-1]['recovery']=data;item['status']='queued';item['active']=None
        elif kind=='retry':
            if item['status'] not in TERMINAL:fail('Retry requires terminal state')
            item['status']='queued'
        elif kind=='revision':
            if item['active'] is not None:fail('Revision while running')
            replacement=load(_safe(run,data['job_path']))
            if replacement['revision']!=item['job']['revision']+1:fail('Non-monotone revision')
            item.update(job=replacement,status='queued',active=None,admission_generation=n)
        elif kind!='rejected':fail('Unknown history transition')
    if parent!=head['event_sha256']:fail('Head SHA mismatch')
    expected.update({'head.json','.writer.lock'})
    # Active output is untrusted and asynchronous; never traverse/snapshot it
    # during state reconstruction. Finalize/record/recovery enumerate and pin it
    # after the host stops the producer. Closed attempts remain fully checked.
    active_outputs={item['active']['worker_directory']+'/output' for item in jobs.values() if item['active'] is not None}
    extras=set(_files(run,exclude_subtrees=active_outputs))-expected
    if extras:fail('Unpublished/orphan/extra run files',affected=sorted(extras))
    return dict(head=head,manifest=manifest,runtime=runtime,jobs=jobs,events=events)


def _job_root(run, job):
    return Path(run)/f"jobs/{job['job_id']}/revisions/{job['revision']}"


def _check_runtime(run, runtime, *, current=False):
    if runtime.get('schema_version')!=VERSION or runtime.get('binding_status')!='bound':fail('Unbound runtime')
    for p in runtime['skill']['module_pins']:_verify(run,p)
    if fingerprint(runtime['options']['value'])!=runtime['options']['sha256']:fail('Runtime options changed')
    import direct_pdf_reader
    new_pdf=bool(_pdf_entries(runtime['options']['value']))
    if new_pdf or 'direct_pdf_execution' in runtime:
        binding=direct_pdf_reader.validate_runtime(runtime)
        if current:direct_pdf_reader.verify_execution(binding,budget=direct_pdf_reader.Budget(direct_pdf_reader.CAPTURE_LIMITS))
    if current:
        skill=Path(__file__).resolve().parent.parent
        actual_names={'runtime/skill/'+p.relative_to(skill).as_posix() for p in skill.rglob('*') if p.is_file() and p.suffix in ('.py','.md','.json') and '__pycache__' not in p.parts}
        if actual_names!={p['path'] for p in runtime['skill']['module_pins']}:fail('Actual tool/skill closure changed')
        for p in runtime['skill']['module_pins']:
            logical=p['path'].removeprefix('runtime/skill/')
            _verify(skill,dict(p,path=logical))
        if digest(Path(sys.executable).resolve())!=runtime['interpreter']['executable_sha256']:fail('Actual interpreter changed')
        for ext in ([] if 'direct_pdf_execution' in runtime else runtime['external_readers']):
            path=shutil.which(ext['name'])
            actual=digest(Path(path).resolve()) if path else None
            if actual!=ext['sha256']:fail('External reader changed')


def _verify_job(run, job, *, numeric_rules=None, runtime=None):
    _job_schema(job);root=_job_root(run,job)
    for p in job['source_pins']+job['candidate_input']['pins']+job['decision_input']['pins']+[job['protocol_pin']]:_verify(root,p)
    protocol=_protocol(root/'protocol.json',job,numeric_rules=numeric_rules)
    if isinstance(protocol.get('target'),dict) and 'local_source_occurrences' in protocol['target']:
        import local_candidate_sources
        plan=(runtime or load(_safe(run,'runtime.json')))['options']['value'].get('file_readings',{}).get(job['job_id'])
        if plan is None:fail('Local occurrences require frozen physical plan')
        local_candidate_sources.validate_occurrences(protocol,job['source_pins'],plan)


def _cas(state, expected_head):
    if canonical(state['head'])!=canonical(expected_head):fail('Stale expected_head','compare_and_swap')


def _requested(job):
    return job.get('requested_artifact_types',{'metadata_inventory':['coverage'],'file_reading':['file_readings']}.get(job.get('task_kind'),['candidates']))


def _validate_frozen_plan(job, runtime):
    """Reject incompatible B2 work before publishing a revision or claim.

    The exact source pins are part of frozen reader options. Preserve read-only
    inspection of old runs; changing that plan requires a fresh linked run.
    Legacy B1 jobs without a file plan keep their source-revision contract.
    """
    plans=runtime['options']['value'].get('file_readings',{})
    plan=plans.get(job['job_id'])
    if plan is None and job.get('task_kind')!='file_reading':return
    try:
        import file_readings
        file_readings.validate_plan(plan,job['source_pins'])
    except ValueError as exc:
        fail('Frozen B2 reader options/plan changed; requires a new linked run: '+str(exc),'reader_plan',job['job_id'])


def _worker_runtime(runtime, job_id=None):
    """Only trusted scripts, never cross-paper reference/example context."""
    result=copy.deepcopy(runtime)
    scripts=[p for p in runtime['skill']['module_pins'] if p['path'].startswith('runtime/skill/scripts/') and p['path'].endswith('.py')]
    result['tool']['pins']=copy.deepcopy(scripts)
    result['reader']['pins']=copy.deepcopy(scripts)
    result['skill']['module_pins']=copy.deepcopy(scripts)
    # Reader plans from other papers are main-only. The controller retains the
    # full options fingerprint in the actual claim; this is a strict projection.
    options=result['options']['value']
    if 'file_readings' in options:
        own={job_id:options['file_readings'][job_id]} if job_id in options['file_readings'] else {}
        result['options']['value']={'file_readings':own}
        result['options']['sha256']=fingerprint(result['options']['value'])
    result['worker_projection']='trusted_scripts_only'
    return result


def claim_job(run, job_id, expected_head, *, owner='controller', runtime_identity=None):
    run=Path(run).absolute();_identifier(owner)
    with _writer(run):
        state=_validated_state(run);_cas(state,expected_head);_check_runtime(run,state['runtime'],current=True)
        if job_id not in state['jobs']:fail('Unknown job')
        item=state['jobs'][job_id];job=item['job']
        if item['status']!='queued' or item['active'] is not None:fail('Job is not queued')
        _validate_frozen_plan(job,state['runtime'])
        actual_runtime=copy.deepcopy(state['runtime'])
        identity=runtime_identity or {}
        if not isinstance(identity,dict) or set(identity)-{'execution_mode','agent_id','provider','model_version'}:fail('Invalid actual claim runtime identity')
        if 'execution_mode' in identity and identity['execution_mode'] not in ('serial','host_subagent'):fail('Invalid actual execution mode')
        for key in ('provider','model_version'):
            if key in identity and (not isinstance(identity[key],str) or not identity[key]):fail('Identity must be nonempty text or unknown')
        if identity.get('agent_id') is not None and not isinstance(identity['agent_id'],str):fail('Agent identity must be actual text or null')
        actual_runtime.update(identity)
        attempt='attempt-'+uuid.uuid4().hex;base=f'jobs/{job_id}/attempts/{attempt}'
        dependencies=_dependencies(job,state['manifest'],state['runtime'])
        claim=dict(schema_version='batch-claim/1',job_id=job_id,revision=job['revision'],paper_id=job['paper_id'],attempt_id=attempt,claim_identity=dict(owner=owner,token=uuid.uuid4().hex),claimed_at=now(),dependency_pins=dependencies,dependency_fingerprint=_key(job,dependencies,actual_runtime),runtime=actual_runtime,worker_directory=base+'/worker',result_directory=base+'/accepted',status='running')
        with _new_output(run/base) as stage:
            worker=stage/'worker';worker.mkdir()
            root=_job_root(run,job)
            for p in job['source_pins']+job['candidate_input']['pins']+job['decision_input']['pins']+[job['protocol_pin']]:
                if p.get('version')=='accepted-review-snapshot/1':
                    import local_admission_transport as admission
                    admission.copy_pin(root,p,worker,budget=state['_admission_budget'])
                else:_copy_pin(root,p,worker)
            # Trusted code is copied, not linked to a shared/source tree.
            projected_runtime=_worker_runtime(actual_runtime,job_id)
            for p in projected_runtime['skill']['module_pins']:_copy_pin(run,p,worker)
            payload=dict(schema_version='batch-worker/1',job_id=job_id,revision=job['revision'],paper_id=job['paper_id'],protocol_pin=job['protocol_pin'],source_pins=job['source_pins'],input_allowlist=job['source_pins']+job['candidate_input']['pins']+job['decision_input']['pins'],task_scope=job['task_scope'],task_kind=job.get('task_kind','extraction'),requested_artifact_types=_requested(job),runtime=projected_runtime,output_directory='output',claim_identity=claim['claim_identity'],attempt_id=attempt,dependency_fingerprint=claim['dependency_fingerprint'])
            _write(worker/'payload.json',payload);_write(stage/'claim.json',claim)
        pins=[dict(p,path=base+'/'+p['path']) for p in _pins(run/base)]
        _append(run,state,'claim',job_id=job_id,data=dict(claim_path=base+'/claim.json'),pins=pins)
        return claim


def _reason(value):
    if not isinstance(value,str) or not value.strip():fail('Explicit nonempty reason required')


def _source_coverage(value, job):
    if not isinstance(value,list) or len(value)!=len(job['source_pins']):fail('Explicit source coverage required')
    seen=set()
    for item in value:
        if not isinstance(item,dict) or set(item)!={'path','read_status','target_data_presence'} or item['path'] in seen or item['path'] not in {p['path'] for p in job['source_pins']}:fail('Coverage source mismatch')
        seen.add(item['path'])
        if item['read_status'] not in ('unread','read','unsupported','failed') or item['target_data_presence'] not in ('unknown','present','no_target_data'):fail('Invalid source coverage state')


def _coverage(path, job, result):
    data=load(path);keys={'schema_version','basis','source_pins','source_coverage','missing_materials','publication_completeness','scientific_status','analysis_ready'}
    if not isinstance(data,dict) or set(data)!=keys or data['schema_version']!='batch-coverage/1' or data['basis']!='metadata_only':fail('Only strict metadata coverage is supported by this handler')
    if canonical(data['source_pins'])!=canonical(result['dependency_pins']['source_pins']) or data['source_coverage']!=result['source_coverage'] or data['missing_materials']!=result['missing_materials']:fail('Coverage echoes differ')
    if any(c['read_status']!='unread' or c['target_data_presence']!='unknown' for c in data['source_coverage']):fail('Metadata cannot claim source reading or target presence')
    if data['analysis_ready'] is not False or data['scientific_status']!='pending_human' or data['publication_completeness']!='unknown':fail('Coverage scientific status invalid')


def _registry_shape(registry):
    """Reject malformed worker graphs before indexing their nested fields."""
    paper=registry.get('paper');assets=registry.get('assets')
    if not isinstance(paper,dict) or not isinstance(assets,list):fail('Malformed typed registry paper/assets',stage='artifact_shape')
    for field in ('paper_id','article_asset_id'):
        if not isinstance(paper.get(field),str) or not paper[field].strip():fail('Malformed typed registry paper.'+field,stage='artifact_shape')
    seen=set()
    for asset in assets:
        if not isinstance(asset,dict) or not {'asset_id','path','sha256','bytes','role'}<=set(asset):fail('Malformed typed registry asset',stage='artifact_shape')
        if not isinstance(asset['asset_id'],str) or not asset['asset_id'] or asset['asset_id'] in seen:fail('Invalid/duplicate typed registry asset ID',stage='artifact_shape')
        seen.add(asset['asset_id'])
        if not isinstance(asset['role'],str) or not asset['role']:fail('Malformed typed registry asset role',stage='artifact_shape')
        _check_pin({k:asset[k] for k in ('path','sha256','bytes')})


def _file_replay(root, artifact, job, run, claim, *, admission_context=None, runtime_profile_id='current-runtime'):
    """Main-only full claim supplies the binding to frozen trusted code."""
    protocol=load(_verify(_job_root(run,job),job['protocol_pin']))
    # Private control transport from this fixed trusted child, never an
    # artifact/report schema. Critical PDF failures must not become ordinary
    # rejected submissions (which publish a new history event).
    script="""import sys,json
sys.path.insert(0,sys.argv[1])
import batch_hostworker as h
from direct_pdf_reader import PdfBindingError,PdfCleanupError
try:
    r=h.replay_artifact(sys.argv[2],**json.load(sys.stdin))
except (PdfBindingError,PdfCleanupError) as exc:
    print(json.dumps({'_trusted_file_replay_critical':type(exc).__name__,'code':exc.code},sort_keys=True,separators=(',',':')))
    sys.exit(74)
print(json.dumps(r))
"""
    # Compute expected binding using main-owned job/claim, never worker echoes.
    target=protocol.get('target_canonical_json_sha256') or fingerprint(protocol.get('target'))
    binding=dict(job_id=job['job_id'],revision=job['revision'],attempt_id=claim['attempt_id'],paper_id=job['paper_id'],paper_doi=job.get('paper_doi'),protocol_pin=job['protocol_pin'],target_canonical_json_sha256=target,source_pins=sorted(job['source_pins'],key=lambda p:p['path']),dependency_fingerprint=claim['dependency_fingerprint'])
    import local_admission_transport as admission
    graph=admission.raw_graph(Path(root)/artifact['path'])
    context=admission.expectations(graph,current_binding=binding,current_runtime=_worker_runtime(claim['runtime'],job['job_id']),dependencies=admission_context or [],runtime_profile_id=runtime_profile_id)
    process=subprocess.run([sys.executable,'-B','-I','-c',script,str(Path(__file__).resolve().parent),str(Path(root)/artifact['path'])],input=canonical(dict(expected_binding=binding,expected_runtime=_worker_runtime(claim['runtime'],job['job_id']),replay_context=context)),capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    if process.returncode==74:
        try:report=load_json_stdout(process.stdout)
        except RecursionError:raise CriticalFileReplayError() from None
        if not isinstance(report,dict) or set(report)!={'_trusted_file_replay_critical','code'}:raise CriticalFileReplayError()
        try:exact=process.stdout==canonical(report)+b'\n'
        except (ValueError,TypeError,RecursionError):raise CriticalFileReplayError() from None
        if not exact:raise CriticalFileReplayError()
        import direct_pdf_reader
        kind,code=report['_trusted_file_replay_critical'],report['code']
        if kind=='PdfCleanupError' and code=='cleanup_failed':raise direct_pdf_reader.PdfCleanupError()
        if kind=='PdfBindingError' and code in ('binding_schema','source_identity_mismatch','interpreter_identity_mismatch','tool_identity_mismatch','tool_probe_failed','tool_version_mismatch'):
            raise direct_pdf_reader.PdfBindingError(code)
        raise CriticalFileReplayError()
    report=load_json_stdout(process.stdout)
    if process.returncode or not isinstance(report,dict) or report.get('validated') is not True:fail('File artifact trusted replay failed',affected=artifact['path'])
    if report.get('artifact_type')!=artifact['artifact_type']:fail('File artifact type differs from root schema')
    report['reachable_files']={(PurePosixPath(artifact['path']).parent/name).as_posix() for name in report['reachable_files']}
    return report


def _typed_replay(root, artifact, job, run):
    """Execute fixed validators from the current trusted installation."""
    handlers={'readings':('attachment_readers','validate_readings'),'candidates':('supplement_candidates','validate_candidates'),'reviewed_dataset':('reviewed_dataset','validate_reviewed')}
    module,function=handlers[artifact['artifact_type']]
    # Every file in the portable graph is pinned by the result. Root registry
    # article/download hashes must be from this paper, never another job.
    allowed={p['sha256'] for p in job['source_pins']}
    root=Path(root);reachable=set();registries=[]
    def graph(name):
        _relative(name)
        if name in reachable:return
        path=_safe(root,name);reachable.add(name)
        if path.suffix!='.json':return
        data=load(path)
        if isinstance(data,dict) and 'supplement_version' in data:
            _registry_shape(data);registries.append(data)
        def walk(value):
            if isinstance(value,dict):
                for key,item in value.items():
                    if key in ('path','contents_path') and isinstance(item,str):
                        target=_safe(path.parent,item)
                        graph(target.relative_to(root).as_posix())
                    elif key=='files' and isinstance(item,dict):
                        for relative in item:
                            target=_safe(path.parent,relative)
                            graph(target.relative_to(root).as_posix())
                    else:walk(item)
            elif isinstance(value,list):
                for item in value:walk(item)
        walk(data)
    if artifact['artifact_type']=='reviewed_dataset':
        # Review events/history and derived lineage carry pins relative to the
        # ledger root, not to each JSON file. Enumerate the schema's explicit
        # snapshot closure; never reinterpret arbitrary semantic path fields.
        target=_safe(root,artifact['path']);data=load(target)
        reachable.add(artifact['path'])
        for name in data['files']:
            p=_safe(target.parent,name);reachable.add(p.relative_to(root).as_posix())
        review_path=_safe(target.parent,data['review']['path']);ledger=load(review_path)
        reachable.add(review_path.relative_to(root).as_posix())
        pins=list(ledger['inputs']['files'])+list(ledger['events'])+list(ledger['history'])
        for pin in ledger['events']:
            event=load(_safe(review_path.parent,pin['path']))
            if event['actor']['kind']=='human':pins.append(event['confirmation'])
        for pin in pins:
            p=_safe(review_path.parent,pin['path']);reachable.add(p.relative_to(root).as_posix())
        for name in sorted(reachable):
            p=_safe(root,name)
            if p.suffix=='.json':
                value=load(p)
                if isinstance(value,dict) and 'supplement_version' in value:
                    _registry_shape(value);registries.append(value)
    else:graph(artifact['path'])
    if not registries:fail('Typed artifact requires replayable source registry lineage')
    for registry in registries:
        paper=registry.get('paper',{})
        if job.get('paper_doi'):
            if paper.get('doi')!=job['paper_doi']:fail('Artifact DOI differs from own job')
        elif paper.get('paper_id')!=job['paper_id']:fail('Absent DOI requires identical paper ID; logical namespace bridge is unproven')
        assets=registry.get('assets',[])
        article=next((a for a in assets if a['asset_id']==registry['paper'].get('article_asset_id')),None)
        article_hashes={p['sha256'] for p in job['source_pins'] if p.get('source_role')=='article'}
        if article is None or article.get('sha256') not in article_hashes:fail('Artifact article is not an own-job article source')
        if any(a.get('sha256') not in allowed for a in assets):fail('Artifact consumed input outside own-job source pins')
    script="import sys,json,shutil;sys.path.insert(0,sys.argv[1]);m=__import__(sys.argv[2]);r=getattr(m,sys.argv[3])(sys.argv[4]);missing=any(d.get('status')=='dependency_missing' for d in r.get('documents',[]));print(json.dumps({'validated':r.get('validated') is True,'dependency_missing':missing,'missing_readers':[n for n in ('pdfinfo','pdftotext') if missing and not shutil.which(n)]}))"
    process=subprocess.run([sys.executable,'-B','-I','-c',script,str(Path(__file__).resolve().parent),module,function,str(Path(root)/artifact['path'])],capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    report=load_json_stdout(process.stdout)
    if report.get('dependency_missing'):fail('Replay dependency unavailable: '+', '.join(report.get('missing_readers') or ['PDF reader']),affected=artifact['path'])
    if process.returncode or report.get('validated') is not True:fail('Typed artifact replay did not fully validate',affected=artifact['path'])
    return reachable


def load_json_stdout(text):
    try:return json.loads(text)
    except (ValueError,TypeError):return {}


def _result_check(run, result, claim, job, artifact_root, *, replay=True, admission_context=None, runtime_profile_id='current-runtime'):
    if not isinstance(result,dict) or set(result)-RESULT_KEYS or not (RESULT_KEYS-{'synthetic','exclusion_decision'})<=set(result) or result.get('schema_version')!='batch-result/1':fail('Invalid result schema')
    for key in ('job_id','revision','attempt_id','claim_identity','runtime','dependency_pins','dependency_fingerprint'):
        if canonical(result[key])!=canonical(claim[key]):fail('Result does not echo claim '+key)
    started=_utc(result['started_at']);finished=_utc(result['finished_at'])
    if started<_utc(claim['claimed_at']) or finished<started:fail('Invalid attempt time order')
    if result['process_status'] not in ('succeeded','failed') or result['format_status']!='valid' or result['job_status'] not in TERMINAL:fail('Invalid process/format/job state')
    if result['analysis_ready'] is not False or result['scientific_status']!='pending_human' or result['publication_completeness']!='unknown':fail('Scientific release prohibited')
    _source_coverage(result['source_coverage'],job)
    missing=[m for m in job['materials'] if m['acquisition_status']!='available']
    if canonical(result['missing_materials'])!=canonical(missing):fail('Result lost material declarations')
    if not isinstance(result['failures'],list) or not isinstance(result['review_queue'],list):fail('Failures/review queue must be lists')
    if result['job_status']!='succeeded' and not result['failures']:fail('Non-success result requires reasons')
    for reason in result['failures']:_reason(reason)
    if result['process_status']=='failed' and result['job_status']!='failed':fail('Failed process must record failed job')
    if result['job_status']=='failed' and result['process_status']!='failed':fail('Failed job must trace an actual process failure; use partial/needs_input for successful processes')
    if result['job_status']=='excluded':
        exclusion=result.get('exclusion_decision')
        if not isinstance(exclusion,dict) or set(exclusion)!={'reason','protocol_sha256','locator'} or exclusion['protocol_sha256']!=job['protocol_pin']['sha256']:fail('Excluded requires protocol-bound exclusion decision')
        _reason(exclusion['reason']);_reason(exclusion['locator'])
    artifacts=result['artifacts']
    if not isinstance(artifacts,list):fail('Artifact list required')
    names=[];typed=[]
    for artifact in artifacts:
        _check_pin(artifact);name=artifact['path']
        if not name.startswith('output/'):fail('Artifact outside exclusive output')
        kind=artifact.get('artifact_type')
        if kind not in {'coverage','readings','candidates','reviewed_dataset','file_readings','semantic_notes','supporting_file'}:fail('Unknown/opaque artifact type')
        if name.casefold() in names:fail('Duplicate/case-colliding artifacts')
        names.append(name.casefold());_verify(artifact_root,artifact)
        if kind=='coverage':_coverage(Path(artifact_root)/name,job,result)
        elif kind!='supporting_file':typed.append(artifact)
    actual={name for name in _files(artifact_root) if name.startswith('output/')}
    if actual!={a['path'] for a in artifacts} and not (result['process_status']=='failed' and not artifacts):fail('Extra/missing/half-written output artifacts')
    if any(a['artifact_type']=='supporting_file' for a in artifacts) and not typed:fail('Supporting files require a validated typed artifact graph')
    if result['process_status']=='succeeded' and not artifacts:fail('Successful process requires validated artifacts')
    if result['job_status']=='succeeded':
        if result['failures']:fail('Successful result cannot carry execution failures')
        requested=_requested(job)
        kinds={a['artifact_type'] for a in artifacts}
        if 'semantic_notes' in kinds:kinds.add('file_readings')  # Strict notes DAG always replays its raw root.
        if not set(requested)<=kinds:fail('Requested artifact contract is incomplete')
        if job.get('task_kind','extraction')!='metadata_inventory' and not typed:fail('Metadata-only output cannot complete extraction')
        if job.get('task_kind','extraction')!='metadata_inventory' and any(c['read_status']!='read' for c in result['source_coverage']):fail('Success requires all supplied source processing')
    if replay and typed:
        reachable=set()
        for artifact in typed:
            import batch_hostworker
            if artifact['artifact_type'] in ('file_readings','semantic_notes') or batch_hostworker.is_local_artifact(_safe(artifact_root,artifact['path'])):
                report=_file_replay(artifact_root,artifact,job,run,claim,admission_context=admission_context,runtime_profile_id=runtime_profile_id)
                if report['source_coverage']!=result['source_coverage']:fail('Result source coverage differs from physical replay')
                if result['job_status']=='succeeded' and not report['all_sources_read']:fail('Reader errors/partial scope cannot complete job')
                reachable.update(report['reachable_files'])
            else:reachable.update(_typed_replay(artifact_root,artifact,job,run))
        if any(a['path'] not in reachable for a in artifacts if a['artifact_type']=='supporting_file'):fail('Unreferenced supporting file is outside typed lineage graph')
    return True


def record_attempt(run, result, out, *, expected_head):
    """Validate and snapshot worker outputs in a new claimed accepted directory."""
    run=Path(run).absolute();result=load(result) if isinstance(result,(str,Path)) else copy.deepcopy(result)
    from direct_pdf_reader import PdfBindingError
    with _writer(run):
        state=_validated_state(run);_cas(state,expected_head)
        jid=result.get('job_id') if isinstance(result,dict) else None
        if jid not in state['jobs']:fail('Unknown result job')
        item=state['jobs'][jid];claim=item['active']
        if claim is None:fail('No active attempt for result')
        try:
            _check_runtime(run,state['runtime'],current=True)
            if Path(out).absolute()!=run/claim['result_directory']:fail('Result out must be the controller allocated directory')
            worker=run/claim['worker_directory']
            context=state['job_admissions'].get((jid,item['job']['revision']),[])
            _result_check(run,result,claim,item['job'],worker,admission_context=context,runtime_profile_id=state['runtime_profile_id'])
            with _new_output(out) as stage:
                artifacts=stage/'artifacts';artifacts.mkdir()
                for p in result['artifacts']:_copy_pin(worker,p,artifacts)
                if result['process_status']=='failed' and not result['artifacts']:
                    for name in _files(worker):
                        if name.startswith('output/'):_copy_pin(worker,_pin(worker,name),stage/'diagnostics')
                _result_check(run,result,claim,item['job'],artifacts,admission_context=context,runtime_profile_id=state['runtime_profile_id'])
                _write(stage/'result.json',result)
            base=claim['result_directory'];pins=[dict(p,path=base+'/'+p['path']) for p in _pins(run/base)]
            # Also freeze every worker output byte, so accepted results do not
            # silently permit later mutation of the worker's original files.
            pins += [dict(_pin(worker,name),path=claim['worker_directory']+'/'+name) for name in _files(worker) if name.startswith('output/')]
            _append(run,state,'result',job_id=jid,data=dict(result_path=base+'/result.json'),pins=pins)
            return run/base/'result.json'
        except PdfBindingError:
            raise
        except (ValueError,OSError) as exc:
            detail=exc.detail if isinstance(exc,BatchError) else dict(reason=str(exc),stage='submission',affected=None)
            _append(run,state,'rejected',job_id=jid,data=dict(attempt_id=claim['attempt_id'],diagnostic=detail))
            raise


def _validated_state(run, *, _ancestry=(), _budget=None):
    state=_read_state(run);_check_runtime(run,state['runtime'])
    import trusted_artifact_profiles as profiles
    state['runtime_profile_id']=profiles.match_runtime_profile(run,state['runtime'],scripts=Path(__file__).resolve().parent)
    for name in ('split_pin','numeric_rules_pin'):_verify(run,state['manifest'][name])
    _bind_split([item['job'] for item in state['jobs'].values()],load(_verify(run,state['manifest']['split_pin'])))
    numeric_rules=load(_verify(run,state['manifest']['numeric_rules_pin']))
    attempts={}
    for item in state['jobs'].values():
        _verify_job(run,item['job'],numeric_rules=numeric_rules,runtime=state['runtime'])
        for attempt in item['attempts']:
            claim=attempt['claim']
            job=load(_safe(run,f"jobs/{claim['job_id']}/revisions/{claim['revision']}/job.json"))
            deps=_dependencies(job,state['manifest'],state['runtime'])
            if canonical(deps)!=canonical(claim['dependency_pins']) or _key(job,deps,claim['runtime'])!=claim['dependency_fingerprint']:fail('Claim dependency identity mismatch')
            identities={'execution_mode','agent_id','provider','model_version'}
            if canonical({k:v for k,v in claim['runtime'].items() if k not in identities})!=canonical({k:v for k,v in state['runtime'].items() if k not in identities}):fail('Claim tool/runtime binding mismatch')
            attempts[claim['attempt_id']]=(attempt,job)
    import local_admission_transport as admission
    budget=_budget or admission.Budget()
    parents=admission.parent_entries(run,state['manifest'].get('parent_run'),ancestry=_ancestry,budget=budget)
    eligible=[];admissions={};genesis=digest(Path(run)/'history/00000000.json')
    for event in state['events']:
        generation=event['generation'];kind=event['kind']
        if kind=='init':jobs=state['manifest']['jobs']
        elif kind=='revision':jobs=[load(_safe(run,event['data']['job_path']))]
        else:jobs=[]
        for job in jobs:
            _verify_job(run,job,numeric_rules=numeric_rules,runtime=state['runtime'])
            admissions[(job['job_id'],job['revision'])]=admission.resolve_dependencies(job,_job_root(run,job),eligible,generation=generation,budget=budget,parent_entries=parents)
        if kind=='claim':
            claim=load(_safe(run,event['data']['claim_path']));attempt,job=attempts[claim['attempt_id']]
            context=admissions[(job['job_id'],job['revision'])]
            for dep in context:
                if dep not in parents and dep['selector']['run_genesis']==genesis and dep['selector']['result_generation']>=generation:fail('Forward/self claim dependency')
            attempt['admission_context']=context
        if kind=='result':
            result=load(_safe(run,event['data']['result_path']));attempt,job=attempts[result['attempt_id']];claim=attempt['claim'];context=attempt['admission_context']
            _result_check(run,result,claim,job,Path(run)/claim['result_directory']/'artifacts',admission_context=context,runtime_profile_id=state['runtime_profile_id'])
            if result['job_status'] in ('succeeded','partial','needs_input') and result['process_status']=='succeeded':
                for artifact in result['artifacts']:
                    record=admission.accepted_record(run,job,claim,artifact,generation=generation,event_sha256=digest(Path(run)/('history/'+format(generation,'08d')+'.json')),genesis=genesis,runtime_profile_id=state['runtime_profile_id'],dependencies=context)
                    if record is not None:
                        if context:attempt['admission_basis']='current_claim'
                        eligible.append(record)
                        graph=admission.raw_graph(_safe(run,claim['result_directory']+'/artifacts/'+artifact['path']))
                        if graph and any(not n['ancestor'] and any(n['raw_sha256'] in d['raws'] for d in context) for n in graph):attempt['admission_basis']='pinned_accepted_dependency'
    state['accepted_dependencies']=eligible;state['job_admissions']=admissions;state['parent_dependencies']=parents;state['_admission_budget']=budget
    return state


def validate_run(path):
    state=_validated_state(Path(path).absolute())
    return dict(validated=True,head=state['head'],run_id=state['manifest']['run_id'],scientific_status='pending_human',analysis_ready=False)


def _summary(state):
    rows=[]
    for item in state['jobs'].values():
        job=item['job'];deps=_dependencies(job,state['manifest'],state['runtime']);attempts=item['attempts']
        latest=attempts[-1] if attempts else None
        complete=item['status']=='succeeded' and latest is not None and latest['result'] is not None
        actual_runtime=latest['claim']['runtime'] if latest and latest['claim']['revision']==job['revision'] else state['runtime']
        rows.append(dict(job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],status=item['status'],dependency_fingerprint=_key(job,deps,actual_runtime),attempts=[dict(attempt_id=a['claim']['attempt_id'],revision=a['claim']['revision'],status=a['result']['job_status'] if a['result'] else 'failed' if 'recovery' in a else 'running') for a in attempts],frozen_artifact_replay=complete,cross_run_predictive_cache=False,publication_completeness='unknown',scientific_status='pending_human',analysis_ready=False))
    return dict(validated=True,run_id=state['manifest']['run_id'],head=state['head'],jobs=rows,scientific_status='pending_human',analysis_ready=False,cache_limitation='Exact model/provider and explicit predictive equivalence contract required; B1 offers frozen artifact replay only.')


def summarize_run(path):
    """Read-only status; never repair, dispatch or steal claims."""
    return _summary(_validated_state(Path(path).absolute()))


def resume_run(path):
    try:
        state=_validated_state(Path(path).absolute());summary=_summary(state)
        summary.update(active_attempts=[x['active']['attempt_id'] for x in state['jobs'].values() if x['active']],unfinished_jobs=[j['job_id'] for j in summary['jobs'] if j['status']!='succeeded'],invalid=[])
        return summary
    except (ValueError,OSError) as exc:
        return dict(validated=False,invalid=[str(exc)],active_attempts=None,unfinished_jobs=None,scientific_status='pending_human',analysis_ready=False)


def retry_job(run, job_id, expected_head, *, reason):
    _reason(reason);run=Path(run).absolute()
    with _writer(run):
        state=_validated_state(run);_cas(state,expected_head)
        if job_id not in state['jobs'] or state['jobs'][job_id]['status'] not in TERMINAL:fail('Retry requires terminal job')
        return _append(run,state,'retry',job_id=job_id,data=dict(reason=reason,authorization='explicit_controller_request'))


def recover_job(run, job_id, expected_head, *, reason):
    _reason(reason);run=Path(run).absolute()
    with _writer(run):
        state=_validated_state(run);_cas(state,expected_head)
        if job_id not in state['jobs'] or state['jobs'][job_id]['active'] is None:fail('Recovery requires active interrupted claim')
        claim=state['jobs'][job_id]['active']
        worker=run/claim['worker_directory']
        pins=[dict(_pin(worker,name),path=claim['worker_directory']+'/'+name) for name in _files(worker) if name.startswith('output/')]
        return _append(run,state,'recovery',job_id=job_id,data=dict(attempt_id=claim['attempt_id'],reason=reason,process_status='failed',job_status='failed',closed_at=now(),authorization='explicit_controller_request'),pins=pins)


def revise_job(run, job_id, job, expected_head, *, input_root, reason, audit_map=None):
    _reason(reason);_job_schema(job);run=Path(run).absolute()
    with _writer(run):
        state=_validated_state(run);_cas(state,expected_head)
        if job_id not in state['jobs']:fail('Unknown job')
        old=state['jobs'][job_id]
        if old['active'] is not None or job['job_id']!=job_id or job['revision']!=old['job']['revision']+1:fail('Revision must increment exactly with no active claim')
        _validate_frozen_plan(job,state['runtime'])
        mapping=None
        if audit_map:
            audit=load(audit_map)
            entries=[x for x in audit['jobs'] if x['job_id']==job_id]
            if len(entries)!=1:fail('Revision audit mapping missing/duplicated')
            mapping={x['logical_path']:x['original_pin'] for x in entries[0]['source_mapping']}
        _bind_split([job],load(_verify(run,state['manifest']['split_pin'])))
        import local_admission_transport as admission
        if admission.parent_kind(state['manifest'].get('parent_run'))=='accepted_parent':_verify(run,state['manifest']['parent_run']['archive_pin'])
        admission.resolve_dependencies(job,Path(input_root).absolute(),state['accepted_dependencies'],generation=state['head']['generation']+1,parent_entries=state['parent_dependencies'],budget=state['_admission_budget'])
        base=f"jobs/{job_id}/revisions/{job['revision']}"
        with _new_output(run/base) as stage:_stage_job(stage,job,Path(input_root).absolute(),mapping,numeric_rules=load(_verify(run,state['manifest']['numeric_rules_pin'])),admission_budget=state['_admission_budget'])
        pins=[dict(p,path=base+'/'+p['path']) for p in _pins(run/base)]
        return _append(run,state,'revision',job_id=job_id,data=dict(job_path=base+'/job.json',reason=reason),pins=pins)


def collect_run(run, out):
    """B1 engineering snapshot only. Scientific B3 collection is separate."""
    run,out=_collector_paths(run,out);summary=summarize_run(run)
    with _new_output(out) as stage:
        shutil.copytree(run,stage/'run',ignore=shutil.ignore_patterns('.writer.lock'))
        validate_run(stage/'run')
        if summarize_run(run)['head']!=summary['head']:fail('Run changed during collection')
        _write(stage/'status.json',summary)
    return Path(out).absolute()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('init');p.add_argument('manifest',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--input-root',type=Path);p.add_argument('--audit-map',type=Path);p.add_argument('--runtime',type=Path,help='JSON: actual execution mode/agent/provider/model identity and reader_options only')
    for name in ('status','validate','resume'):
        p=sub.add_parser(name);p.add_argument('run',type=Path)
    p=sub.add_parser('collect');p.add_argument('run',type=Path);p.add_argument('--out',type=Path,required=True)
    for name in ('claim','recover','retry','revise'):
        p=sub.add_parser(name);p.add_argument('run',type=Path);p.add_argument('job_id');p.add_argument('--expected-head',type=Path,required=True,help='JSON exact generation/event_sha256 pair')
        if name=='claim':
            p.add_argument('--owner',default='controller');p.add_argument('--runtime-identity',type=Path,help='Actual exposed execution_mode/agent_id/provider/model_version JSON')
        else:p.add_argument('--reason',required=True)
        if name=='revise':p.add_argument('--job',type=Path,required=True);p.add_argument('--input-root',type=Path,required=True);p.add_argument('--audit-map',type=Path)
    p=sub.add_parser('record');p.add_argument('run',type=Path);p.add_argument('result',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--expected-head',type=Path,required=True)
    args=parser.parse_args()
    try:
        c=args.command
        if c=='init':value=str(init_jobs(args.manifest,args.out,input_root=args.input_root,audit_map=args.audit_map,runtime=load(args.runtime) if args.runtime else None))
        elif c=='status':value=summarize_run(args.run)
        elif c=='validate':value=validate_run(args.run)
        elif c=='resume':value=resume_run(args.run)
        elif c=='collect':value=str(collect_run(args.run,args.out))
        elif c=='claim':value=claim_job(args.run,args.job_id,load(args.expected_head),owner=args.owner,runtime_identity=load(args.runtime_identity) if args.runtime_identity else None)
        elif c=='record':value=str(record_attempt(args.run,args.result,args.out,expected_head=load(args.expected_head)))
        elif c=='recover':value=recover_job(args.run,args.job_id,load(args.expected_head),reason=args.reason)
        elif c=='retry':value=retry_job(args.run,args.job_id,load(args.expected_head),reason=args.reason)
        else:value=revise_job(args.run,args.job_id,load(args.job),load(args.expected_head),reason=args.reason,input_root=args.input_root,audit_map=args.audit_map)
        print(json.dumps(value,ensure_ascii=False,allow_nan=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        detail=exc.detail if isinstance(exc,BatchError) else dict(reason=str(exc),stage='runtime',affected=None)
        parser.exit(1,json.dumps(dict(error=detail),ensure_ascii=False)+'\n')


if __name__=='__main__':main()
