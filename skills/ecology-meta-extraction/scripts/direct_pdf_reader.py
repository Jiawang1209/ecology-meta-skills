"""Bounded Poppler text adapter. Artifact paths never select executable code."""
import copy
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import selectors
import shutil
import signal
import stat
import subprocess
import sys
import time

TOOLS=('pdfinfo','pdftotext')
PDF_OPTIONS=dict(encoding='UTF-8',locale='C',page_basis='physical_cover_inclusive_one_based',line_rule='split_LF_retain_final_empty',terminal_form_feed='remove_one_reject_internal',version_argv=['-v'],pdfinfo_argv=[],pdftotext_argv=['-layout','-enc','UTF-8'],ocr='not_performed',table_extraction='not_performed',image_extraction='not_performed')
DEFAULT_LIMITS=dict(max_bytes=33554432,max_pages=1000,wall_timeout_ms=60000,process_timeout_ms=15000,cleanup_timeout_ms=1000,max_process_output_bytes=4194304,max_total_output_bytes=33554432,max_page_text_bytes=4194304,max_text_bytes=16777216,max_lines=200000,max_line_bytes=1048576)
HARD_LIMITS=dict(max_bytes=134217728,max_pages=10000,wall_timeout_ms=600000,process_timeout_ms=60000,cleanup_timeout_ms=2000,max_process_output_bytes=33554432,max_total_output_bytes=134217728,max_page_text_bytes=16777216,max_text_bytes=67108864,max_lines=1000000,max_line_bytes=16777216)
CAPTURE_LIMITS=dict(wall_timeout_ms=5000,process_timeout_ms=2000,cleanup_timeout_ms=1000,max_process_output_bytes=65536,max_total_output_bytes=131072,max_binary_bytes=134217728)
SHA=re.compile(r'[0-9a-f]{64}\Z')


class PdfBindingError(ValueError):
    def __init__(self,code,tool=None):
        self.code=code
        super().__init__(code+(' '+tool if tool in TOOLS else ''))


class PdfReadError(Exception):
    def __init__(self,code,stage,physical_page=None,exit_status=None):
        self.code=code;self.stage=stage;self.physical_page=physical_page;self.exit_status=exit_status
        super().__init__(code)


class PdfCleanupError(Exception):
    code='cleanup_failed'
    stage='cleanup'
    def __init__(self):super().__init__('cleanup_failed')


def reader_options(options=None, *, snapshot=False):
    if options is not None and options!=PDF_OPTIONS:raise ValueError('PDF options differ')
    if snapshot and options is None:raise ValueError('Complete PDF options required')
    return copy.deepcopy(PDF_OPTIONS)


def reader_limits(limits=None, *, snapshot=False):
    if limits is None and not snapshot:return dict(DEFAULT_LIMITS)
    if not isinstance(limits,dict) or set(limits)-set(DEFAULT_LIMITS) or (snapshot and set(limits)!=set(DEFAULT_LIMITS)):raise ValueError('Complete PDF limits required')
    value=dict(DEFAULT_LIMITS);value.update(limits)
    if any(type(v) is not int or not 0<v<=HARD_LIMITS[k] for k,v in value.items()):raise ValueError('PDF limit outside hard bounds')
    if not (value['process_timeout_ms']<=value['wall_timeout_ms'] and value['max_page_text_bytes']<=value['max_text_bytes']<=value['max_total_output_bytes'] and value['max_process_output_bytes']<=value['max_total_output_bytes'] and value['max_line_bytes']<=value['max_page_text_bytes']):raise ValueError('PDF limit relationship differs')
    return value


class Budget:
    def __init__(self,limits):
        self.limits=dict(limits);self.deadline=time.monotonic()+limits['wall_timeout_ms']/1000
        self.total_output_bytes=0;self.cleanup_granted=False

    def check(self,stage,physical_page=None):
        if time.monotonic()>=self.deadline:raise PdfReadError('document_timeout',stage,physical_page)

    def charge_output(self,n,stage,physical_page=None):
        self.check(stage,physical_page);self.total_output_bytes+=n
        if self.total_output_bytes>self.limits['max_total_output_bytes']:raise PdfReadError('document_output_limit',stage,physical_page)

    def cleanup_deadline(self):
        now=time.monotonic()
        if not self.cleanup_granted:
            self.cleanup_granted=True
            return now+self.limits['cleanup_timeout_ms']/1000
        return self.deadline


def _cleanup(child,budget):
    """Finite, owned-group termination proof is mandatory even after parent exit."""
    end=min(time.monotonic()+budget.limits['cleanup_timeout_ms']/1000,budget.deadline)
    # Cleanup gets its single extra grant only when ordinary time is exhausted.
    if end<=time.monotonic():end=budget.cleanup_deadline()
    try:
        try:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        except OSError:raise PdfCleanupError()
        reaped=False;gone=False
        while True:
            try:
                child.wait(timeout=max(0,min(.01,end-time.monotonic())));reaped=True
            except subprocess.TimeoutExpired:pass
            except OSError:raise PdfCleanupError()
            try:os.killpg(child.pid,0)
            except ProcessLookupError:gone=True
            except OSError:raise PdfCleanupError()
            if reaped and gone:return
            if time.monotonic()>=end:
                if not budget.cleanup_granted:
                    end=budget.cleanup_deadline();continue
                raise PdfCleanupError()
            time.sleep(min(.005,max(0,end-time.monotonic())))
    except PdfCleanupError:raise


def _run(argv,budget,*,stage,physical_page=None):
    budget.check(stage,physical_page);started=time.monotonic();end=min(budget.deadline,started+budget.limits['process_timeout_ms']/1000)
    env=dict(os.environ,LC_ALL='C',LANG='C');child=None;selector=None;streams=[];output={'stdout':bytearray(),'stderr':bytearray()};count=0
    try:
        try:child=subprocess.Popen([str(x) for x in argv],shell=False,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,env=env)
        except OSError:raise PdfReadError('process_unavailable',stage,physical_page)
        selector=selectors.DefaultSelector()
        for name,stream in (('stdout',child.stdout),('stderr',child.stderr)):
            streams.append(stream);os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ,name)
        while selector.get_map():
            budget.check(stage,physical_page)
            if time.monotonic()>=end:raise PdfReadError('process_timeout',stage,physical_page)
            for key,_ in selector.select(max(0,min(.05,end-time.monotonic(),budget.deadline-time.monotonic()))):
                data=os.read(key.fileobj.fileno(),65536)
                if not data:selector.unregister(key.fileobj);continue
                count+=len(data);budget.charge_output(len(data),stage,physical_page)
                if count>budget.limits['max_process_output_bytes']:raise PdfReadError('process_output_limit',stage,physical_page)
                output[key.data].extend(data)
        budget.check(stage,physical_page)
        remaining=end-time.monotonic()
        if remaining<=0:raise PdfReadError('process_timeout',stage,physical_page)
        try:status=child.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            budget.check(stage,physical_page);raise PdfReadError('process_timeout',stage,physical_page)
        budget.check(stage,physical_page)
        if status:raise PdfReadError('process_failed',stage,physical_page,status)
        result={k:bytes(v) for k,v in output.items()}
    finally:
        if selector is not None:selector.close()
        for stream in streams:stream.close()
        if child is not None:_cleanup(child,budget)
    budget.check(stage,physical_page)
    return result


def _absolute(value):return isinstance(value,str) and bool(value) and '\0' not in value and Path(value).is_absolute()


def validate_execution_binding(binding):
    def require(ok):
        if not ok:raise PdfBindingError('binding_schema')
    def utf8_text(value):
        if not isinstance(value,str):return False
        try:value.encode('utf-8')
        except UnicodeError:return False
        return True
    require(isinstance(binding,dict) and set(binding)=={'schema_version','interpreter','tools','capture_limits'})
    require(binding['schema_version']=='direct-pdf-execution/1')
    capture=binding['capture_limits']
    require(isinstance(capture,dict) and set(capture)==set(CAPTURE_LIMITS))
    require(all(type(capture[key]) is int and capture[key]==value for key,value in CAPTURE_LIMITS.items()))
    interpreter=binding['interpreter'];require(isinstance(interpreter,dict) and set(interpreter)=={'absolute_path','sha256','bytes','implementation','version','cache_tag'})
    require(utf8_text(interpreter['absolute_path']) and _absolute(interpreter['absolute_path']) and isinstance(interpreter['sha256'],str) and bool(SHA.fullmatch(interpreter['sha256'])) and type(interpreter['bytes']) is int and 0<interpreter['bytes']<=CAPTURE_LIMITS['max_binary_bytes'])
    require(all(utf8_text(interpreter[k]) and bool(interpreter[k]) for k in ('implementation','version','cache_tag')))
    require(isinstance(binding['tools'],dict) and set(binding['tools'])==set(TOOLS))
    for tool in binding['tools'].values():
        require(isinstance(tool,dict) and set(tool)=={'status','absolute_path','sha256','bytes','version'})
        if tool['status']=='absent':require(all(tool[k] is None for k in ('absolute_path','sha256','bytes','version')))
        else:
            require(tool['status']=='available' and utf8_text(tool['absolute_path']) and _absolute(tool['absolute_path']))
            require(isinstance(tool['sha256'],str) and bool(SHA.fullmatch(tool['sha256'])) and type(tool['bytes']) is int and 0<tool['bytes']<=CAPTURE_LIMITS['max_binary_bytes'])
            require(utf8_text(tool['version']) and bool(tool['version']) and len(tool['version'].encode('utf-8'))<=65536)
    return copy.deepcopy(binding)


def _stat_id(value):return (value.st_dev,value.st_ino,value.st_mode,value.st_size,value.st_mtime_ns,value.st_ctime_ns)


def _measure(path,budget,code,*,source=False):
    try:
        budget.check('source');before=path.lstat()
        if not stat.S_ISREG(before.st_mode):raise PdfBindingError(code)
        if not source and not os.access(path,os.X_OK):raise PdfBindingError(code)
        if not source and not 0<before.st_size<=CAPTURE_LIMITS['max_binary_bytes']:raise PdfBindingError(code)
        h=hashlib.sha256();size=0
        with path.open('rb') as stream:
            if _stat_id(os.fstat(stream.fileno()))!=_stat_id(before):raise PdfBindingError(code)
            while True:
                budget.check('source');chunk=stream.read(65536)
                if not chunk:break
                size+=len(chunk)
                if not source and size>CAPTURE_LIMITS['max_binary_bytes']:raise PdfBindingError(code)
                h.update(chunk)
            if _stat_id(os.fstat(stream.fileno()))!=_stat_id(before):raise PdfBindingError(code)
        budget.check('source')
        if _stat_id(path.lstat())!=_stat_id(before) or size!=before.st_size:raise PdfBindingError(code)
        return dict(absolute_path=str(path),sha256=h.hexdigest(),bytes=size),_stat_id(before)
    except (OSError,ValueError) as exc:
        if isinstance(exc,PdfBindingError):raise
        raise PdfBindingError(code) from None


def _resolve_tools():
    result={}
    for name in TOOLS:
        selected=shutil.which(name)
        try:result[name]=Path(selected).resolve(strict=True) if selected else None
        except (OSError,RuntimeError):raise PdfBindingError('tool_identity_mismatch',name) from None
    return result


def _identities(budget):
    measured,interpreter_stat=_measure(Path(sys.executable).resolve(),budget,'interpreter_identity_mismatch')
    measured.update(implementation=platform.python_implementation(),version=sys.version,cache_tag=sys.implementation.cache_tag)
    paths=_resolve_tools();tools={};stats={'interpreter':interpreter_stat}
    for name,path in paths.items():
        tools[name]=dict(status='absent',absolute_path=None,sha256=None,bytes=None,version=None)
        if path is not None:
            value,stats[name]=_measure(path,budget,'tool_identity_mismatch');tools[name].update(value,status='available')
    return measured,tools,paths,stats


def _probe(path,budget,name):
    try:data=_run([str(path),'-v'],budget,stage='source')
    except PdfReadError:raise PdfBindingError('tool_probe_failed',name) from None
    version=(data['stdout']+data['stderr']).decode('utf-8','replace').strip()
    if not version or len(version.encode('utf-8'))>65536:raise PdfBindingError('tool_probe_failed',name)
    return version


def capture_execution():
    budget=Budget(CAPTURE_LIMITS)
    try:
        interpreter,tools,paths,stats=_identities(budget)
        for name in TOOLS:
            if paths[name] is not None:tools[name]['version']=_probe(paths[name],budget,name)
        again,after,_,after_stats=_identities(budget)
        if again!=interpreter or stats['interpreter']!=after_stats['interpreter']:raise PdfBindingError('interpreter_identity_mismatch')
        for name in TOOLS:
            if stats.get(name)!=after_stats.get(name) or {k:v for k,v in tools[name].items() if k!='version'}!={k:v for k,v in after[name].items() if k!='version'}:raise PdfBindingError('tool_identity_mismatch',name)
        budget.check('source')
        return validate_execution_binding(dict(schema_version='direct-pdf-execution/1',interpreter=interpreter,tools=tools,capture_limits=dict(CAPTURE_LIMITS)))
    except PdfReadError:raise PdfBindingError('tool_probe_failed') from None


def verify_execution(binding,*,budget):
    frozen=validate_execution_binding(binding);interpreter,tools,paths,stats=_identities(budget)
    if interpreter!=frozen['interpreter']:raise PdfBindingError('interpreter_identity_mismatch')
    # Compare both tools before running either one. Artifact paths are inert data.
    for name in TOOLS:
        if any(tools[name][k]!=frozen['tools'][name][k] for k in ('status','absolute_path','sha256','bytes')):raise PdfBindingError('tool_identity_mismatch',name)
    for name in TOOLS:
        if paths[name] is not None and _probe(paths[name],budget,name)!=frozen['tools'][name]['version']:raise PdfBindingError('tool_version_mismatch',name)
    again,after,_,after_stats=_identities(budget)
    if again!=interpreter or stats['interpreter']!=after_stats['interpreter']:raise PdfBindingError('interpreter_identity_mismatch')
    for name in TOOLS:
        if stats.get(name)!=after_stats.get(name) or any(after[name][k]!=tools[name][k] for k in ('status','absolute_path','sha256','bytes')):raise PdfBindingError('tool_identity_mismatch',name)
    return paths


def current_requirements(binding):
    frozen=validate_execution_binding(binding);_,tools,_,_=_identities(Budget(CAPTURE_LIMITS))
    return [dict(name=name,available=tools[name]['status']=='available',sha256=tools[name]['sha256'],matches_frozen_pin=all(tools[name][k]==frozen['tools'][name][k] for k in ('status','absolute_path','sha256','bytes'))) for name in ('pdftotext','pdfinfo')]


def validate_runtime(runtime):
    """Require consistent projections without allowing a caller-supplied resolver."""
    if not isinstance(runtime,dict) or 'direct_pdf_execution' not in runtime:raise PdfBindingError('binding_schema')
    value=validate_execution_binding(runtime['direct_pdf_execution']);interpreter=runtime.get('interpreter',{})
    if any(interpreter.get(k)!=value['interpreter'][v] for k,v in (('executable_sha256','sha256'),('implementation','implementation'),('version','version'),('cache_tag','cache_tag'))):raise PdfBindingError('interpreter_identity_mismatch')
    expected=[dict(name=name,status=value['tools'][name]['status'],sha256=value['tools'][name]['sha256']) for name in ('pdftotext','pdfinfo')]
    if runtime.get('external_readers')!=expected:raise PdfBindingError('binding_schema')
    return value


def has_pdf(options):
    plans=options.get('file_readings',{}) if isinstance(options,dict) else {}
    return isinstance(plans,dict) and any(isinstance(plan,list) and any(isinstance(e,dict) and e.get('format_reader')=='pdf-layout-lines@1' for e in plan) for plan in plans.values())


def read_pdf(path,options,limits,execution_binding,source_pin):
    options=reader_options(options,snapshot=True);limits=reader_limits(limits,snapshot=True);execution_binding=validate_execution_binding(execution_binding);budget=Budget(limits);count=None
    raw=dict(format='pdf',format_reader='pdf-layout-lines@1',status='read_error',complete=False,options=options,limits=limits,backend=dict(reader='direct_pdf_reader',version='1.0',execution_binding_sha256=hashlib.sha256(json.dumps(execution_binding,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()),review=dict(status='unreviewed',human_reviewed=False),physical_page_count=None,pages=[],scope=[],warnings=[],ocr='not_performed',table_extraction='not_performed',image_extraction='not_performed',missing_dependencies=[],error=None)
    try:
        path=Path(path).absolute()
        try:path.lstat()
        except OSError:raise PdfReadError('source_unavailable','source') from None
        if path.is_symlink():raise PdfBindingError('source_identity_mismatch')
        actual,source_stat=_measure(path,budget,'source_identity_mismatch',source=True)
        if actual['sha256']!=source_pin.get('sha256') or actual['bytes']!=source_pin.get('bytes'):raise PdfBindingError('source_identity_mismatch')
        if actual['bytes']>limits['max_bytes']:raise PdfReadError('source_bytes_limit','source')
        if sys.platform not in ('darwin','linux'):raise PdfReadError('platform_unsupported','platform')
        resolved=verify_execution(execution_binding,budget=budget)
        tool_stats={name:_stat_id(path.lstat()) for name,path in resolved.items() if path is not None}
        missing=[name for name in TOOLS if resolved[name] is None]
        if missing:raw.update(status='dependency_missing',missing_dependencies=missing);return raw
        info=_run([resolved['pdfinfo'],str(path)],budget,stage='page_inventory')
        try:decoded=info['stdout'].decode('utf-8','strict')
        except UnicodeError:raise PdfReadError('invalid_utf8','page_inventory') from None
        budget.check('page_inventory');matches=re.findall(r'^Pages:\s+(\d+)\s*$',decoded,re.MULTILINE)
        if len(matches)!=1 or int(matches[0])<=0:raise PdfReadError('page_inventory_failed','page_inventory')
        count=int(matches[0]);raw['physical_page_count']=count
        if count>limits['max_pages']:raise PdfReadError('page_count_limit','page_inventory')
        pages=[];warnings=[];text_bytes=0;line_count=0
        for number in range(1,count+1):
            budget.check('page_text',number)
            result=_run([resolved['pdftotext'],'-layout','-enc','UTF-8','-f',str(number),'-l',str(number),str(path),'-'],budget,stage='page_text',physical_page=number)
            page=result['stdout'];text_bytes+=len(page)
            if len(page)>limits['max_page_text_bytes']:raise PdfReadError('page_text_limit','page_text',number)
            if text_bytes>limits['max_text_bytes']:raise PdfReadError('document_text_limit','page_text',number)
            budget.check('page_text',number)
            try:text=page.decode('utf-8','strict')
            except UnicodeError:raise PdfReadError('invalid_utf8','page_text',number) from None
            if text.endswith('\f'):text=text[:-1]
            if '\f' in text:raise PdfReadError('page_separator_invalid','page_text',number)
            lines=[]
            for n,line in enumerate(text.split('\n'),1):
                budget.check('page_text',number);line_count+=1
                if line_count>limits['max_lines']:raise PdfReadError('line_count_limit','page_text',number)
                if len(line.encode('utf-8'))>limits['max_line_bytes']:raise PdfReadError('line_bytes_limit','page_text',number)
                lines.append(dict(line_number=n,text=line))
            status='text_read' if text.strip() else 'no_text_layer_or_empty'
            if status!='text_read':warnings.append(dict(code='empty_page_text_no_ocr',physical_page=number))
            pages.append(dict(physical_page=number,layout_text=text,lines=lines,status=status));budget.check('page_text',number)
        after,after_stat=_measure(path,budget,'source_identity_mismatch',source=True)
        if after!=actual or after_stat!=source_stat:raise PdfBindingError('source_identity_mismatch')
        # Rehash tools and interpreter without another unbudgeted version command.
        interpreter,tools,_,after_stats=_identities(budget)
        if interpreter!=execution_binding['interpreter']:raise PdfBindingError('interpreter_identity_mismatch')
        for name in TOOLS:
            if tool_stats.get(name)!=after_stats.get(name) or any(tools[name][k]!=execution_binding['tools'][name][k] for k in ('status','absolute_path','sha256','bytes')):raise PdfBindingError('tool_identity_mismatch',name)
        budget.check('page_text');raw.update(status='partial' if warnings else 'read',complete=not warnings,pages=pages,warnings=warnings,scope=['physical cover-inclusive pages 1-'+str(count)+'; Poppler layout text only; no OCR/table/image extraction'])
        return raw
    except PdfReadError as exc:
        raw['error']=dict(code=exc.code,stage=exc.stage,physical_page=exc.physical_page,exit_status=exc.exit_status);return raw
