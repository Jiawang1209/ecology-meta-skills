#!/usr/bin/env python3
"""Experimental repository-only, non-destructive screening registry CLI."""
import argparse
import hashlib
import importlib
import importlib.util
import importlib.machinery
import json
import os
from pathlib import Path
import re
import selectors
import stat
import subprocess
import sys
import threading
import time
import types

SCRIPTS = Path(__file__).absolute().parent
_candidate = sys.modules.get('screening_contract')
if _candidate is not None and type(_candidate) is not types.ModuleType:
    raise ValueError('wrong origin NEW contract module type')
_cached = vars(_candidate) if _candidate is not None else {}
_spec = _cached.get('__spec__') if _candidate is not None else importlib.util.find_spec('screening_contract')
if type(_spec) is not importlib.machinery.ModuleSpec or _spec.loader is None:
    raise ValueError('wrong origin NEW contract spec before attribute execution')
_origin = _cached.get('__file__') if _candidate is not None else _spec.origin
if _origin is None or Path(_origin).absolute() != SCRIPTS / 'screening_contract.py' or Path(_spec.origin).absolute() != SCRIPTS / 'screening_contract.py':
    raise ValueError('wrong origin NEW contract before import')
_loader_type = type(_spec.loader)
if _loader_type is not importlib.machinery.SourceFileLoader and not (sys.flags.isolated and _loader_type.__module__ == '__main__' and _loader_type.__name__ == 'Loader'):
    raise ValueError('wrong origin NEW contract loader')
if _candidate is not None:
    for _name in ('canonical', '_load_json', '_scan_json_resources'):
        _function = _cached.get(_name)
        if type(_function) is not types.FunctionType or Path(_function.__code__.co_filename).absolute() != SCRIPTS / 'screening_contract.py':
            raise ValueError('wrong origin NEW contract cached function')
    for _name, _base in [('RegistryError', ValueError), ('_ReplayAbort', RuntimeError)]:
        _error = _cached.get(_name)
        if type(_error) is not type or _error.__bases__ != (_base,) or _error.__module__ != 'screening_contract':
            raise ValueError('wrong origin NEW contract cached error')
import screening_contract as c

RegistryError = c.RegistryError
_NAMES = ('screening_contract', 'screening_registry', 'search_contract', 'search_records',
          'ris_parser', 'ris_contract', 'ris_import', 'epmc_search')
_SLOTS = threading.BoundedSemaphore(2)
_IS_VALIDATOR_CHILD = False
MAX_HELPER_LAUNCHES = 128
MAX_VALIDATE_HELPER_LAUNCHES = 64
HELPER_SLOT_WAIT_SECONDS = 5
HELPER_TIMEOUT_SECONDS = 30
CALL_TIMEOUT_SECONDS = 300
HELPER_TERMINATE_WAIT_SECONDS = .5
HELPER_KILL_WAIT_SECONDS = 1

# This bootstrap is fixed CURRENT source code. All project imports use verified
# source bytes; neither capture directories nor artifact code enter the finder.
_DRIVER = r'''
import sys,os,stat,time,hashlib,importlib.abc,importlib.util
from pathlib import Path
try:
 root=Path(sys.argv[1]); hashes=sys.argv[2]; ig=int(sys.argv[3]); wg=int(sys.argv[4]); length=int(sys.argv[5])
 if not root.is_absolute() or len(str(root).encode('utf8'))>4096 or len(hashes)!=512 or any(x not in '0123456789abcdef' for x in hashes): raise RuntimeError('bootstrap arguments')
 if not (0<ig<=1073741824 and 0<wg<=68719476736 and 0<length<=1048576): raise RuntimeError('bootstrap limits')
 names=('screening_contract','screening_registry','search_contract','search_records','ris_parser','ris_contract','ris_import','epmc_search')
 state={'io':0,'work':0,'ledger':None,'reads':0,'read_bytes':0,'hashes':0,'hash_bytes':0,'pins':{n+'.py':hashes[i*64:(i+1)*64] for i,n in enumerate(names)}}
 def debit(n,io=False):
  if state['ledger'] is not None:
   (state['ledger'].reserve_io if io else state['ledger'].reserve_work)(n,'bootstrap:current module')
  else:
   if state['work']+n>wg or (io and state['io']+n>ig): raise RuntimeError('bootstrap budget')
   state['work']+=n
   if io: state['io']+=n
 def safe(p):
  q=Path(p.anchor)
  for x in p.parts[1:]:
   q=q/x
   if stat.S_ISLNK(q.lstat().st_mode): raise RuntimeError('bootstrap symlink')
 sizes={n:(root/(n+'.py')).lstat().st_size for n in names}
 state['boot_work']=65536+8*sum(sizes.values())
 debit(state['boot_work'])
 class Loader(importlib.abc.MetaPathFinder,importlib.abc.Loader):
  def find_spec(self,fullname,path=None,target=None):
   if fullname in names: return importlib.util.spec_from_file_location(fullname,str(root/(fullname+'.py')),loader=self)
  def create_module(self,spec): return None
  def exec_module(self,module):
   name=module.__name__; p=root/(name+'.py'); safe(p); before=p.lstat()
   if not stat.S_ISREG(before.st_mode) or not 0<before.st_size<=1048576: raise RuntimeError('module source bound')
   debit(before.st_size+1,True); state['reads']+=1;state['read_bytes']+=before.st_size+1
   if state['ledger'] is not None:
    state['ledger'].counters['read_calls']+=1;state['ledger'].counters['read_requested_bytes']+=before.st_size+1
   fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|getattr(os,'O_NOFOLLOW',0)); opened=os.fstat(fd)
   if not stat.S_ISREG(opened.st_mode) or (opened.st_dev,opened.st_ino)!=(before.st_dev,before.st_ino): raise RuntimeError('module changed at open')
   with os.fdopen(fd,'rb') as f: data=f.read(before.st_size+1)
   after=p.lstat()
   if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns) or len(data)!=before.st_size: raise RuntimeError('module source changed')
   debit(len(data)+64);state['hashes']+=1;state['hash_bytes']+=len(data)
   if state['ledger'] is not None:
    state['ledger'].counters['hash_calls']+=1;state['ledger'].counters['hash_input_bytes']+=len(data)
   if hashlib.sha256(data).hexdigest()!=hashes[names.index(name)*64:(names.index(name)+1)*64]: raise RuntimeError('module pin mismatch before execution')
   module.__file__=str(p)
   exec(compile(data,str(p),'exec'),module.__dict__)
 sys.meta_path.insert(0,Loader())
 import screening_registry
 screening_registry._child_main(root,ig,wg,length,state)
except BaseException:
 os._exit(2)
'''


def _observe(event, data):
    """Private diagnostic hook; no public metadata, clock or transport option."""


def _integer(value, label, minimum=0, maximum=None):
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
        raise RegistryError(label + ' integer type/range')
    return value


def _open_read(path, expected, error=RegistryError):
    path = c.safe_path(path, error)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, 'O_NOFOLLOW', 0))
    try:
        info = os.fstat(fd)
        actual = dict(path=expected['path'], dev=info.st_dev, ino=info.st_ino, mode=info.st_mode,
                      size=info.st_size, mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)
        if not stat.S_ISREG(info.st_mode) or actual != expected: raise error('nonregular/changed source at open')
        handle = os.fdopen(fd, 'rb'); fd = None
        return handle
    finally:
        if fd is not None: os.close(fd)


def _read(path, maximum, budget, expected_pin=None, expected_id=None):
    path = c.safe_path(path, budget.error)
    before = c.identity(path, path.name, budget.error)
    if expected_id is not None:
        before['path'] = expected_id['path']
        if before != expected_id: budget.fail('identity changed before read')
    if before['size'] > maximum: budget.fail('read byte limit before open')
    budget.reserve_io(before['size'] + 1, 'read:' + path.name)
    budget.counters['read_calls'] += 1; budget.counters['read_requested_bytes'] += before['size'] + 1
    try:
        with _open_read(path,before,budget.error) as handle: data = handle.read(before['size'] + 1)
    except OSError as error: budget.fail('read failure: ' + str(error)[:200])
    after = c.identity(path, before['path'], budget.error)
    if before != after or len(data) != before['size']: budget.fail('identity/bytes changed during read')
    if expected_pin is not None and c.pin(expected_pin['path'], data, budget) != expected_pin:
        budget.fail('pinned bytes changed during read')
    return data, after


def _root_check(root, adapter, budget):
    expected = {'protocol.json', 'records.json', 'raw', 'capture.json'} if adapter != 'epmc' else {'protocol.json', 'records.json', 'raw', 'search-run.json', 'attempts.json'}
    seen = set()
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.name not in expected or len(seen) >= len(expected): budget.fail('unexpected root inventory')
            budget.reserve_work(64, 'inventory:root entry')
            mode = (root / entry.name).lstat().st_mode
            if not (stat.S_ISDIR(mode) if entry.name == 'raw' else stat.S_ISREG(mode)):
                budget.fail('nonregular/symlink root payload')
            seen.add(entry.name)
    if seen != expected: budget.fail('missing root inventory')


def _load_capture(root, adapter, anchor, namespace, budget, expected=None):
    root = c.safe_path(root, budget.error)
    _root_check(root, adapter, budget)
    ids = {} if expected is None else expected['ids']
    pp = expected['pins']['protocol.json'] if expected is not None else None
    protocol_raw, pi = _read(root / 'protocol.json', 1048576, budget, pp, ids.get('protocol.json'))
    pi['path'] = 'protocol.json'
    stats = []
    protocol = c._load_json(protocol_raw, 'source protocol', budget=budget, stats_out=stats)
    try:
        policy = protocol['resource_policy']; api = policy['api']
        for key, maximum in [('max_import_bytes', 16777216), ('max_import_records', 10000), ('max_field_chars', 1048576)]:
            _integer(policy[key], key, 1, maximum)
        for key, maximum in [('max_pages', 1000), ('max_attempts', 3), ('max_records', 100000), ('page_size', 1000), ('max_response_bytes', 16777216)]:
            _integer(api[key], key, 1, maximum)
    except (KeyError, TypeError) as error: budget.fail('source protocol resource schema')
    files = c.inventory(root, adapter, budget, attempt_limit=api['max_pages'] * api['max_attempts'])
    if expected is not None and files != sorted(expected['pins']): budget.fail('closure membership changed')
    data = {'protocol.json': protocol_raw}; result_ids = {'protocol.json': pi}
    receipt_name = 'search-run.json' if adapter == 'epmc' else 'capture.json'
    maximums = {'protocol.json': 1048576, 'capture.json': 1048576, 'search-run.json': 4194304, 'attempts.json': 33554432, 'records.json': 268435456}
    for name in files:
        if name == 'protocol.json': continue
        maximum = maximums.get(name, api['max_response_bytes'] + 1 if adapter == 'epmc' else policy['max_import_bytes'])
        raw, info = _read(root / name, maximum, budget,
                          expected['pins'][name] if expected is not None else None, ids.get(name))
        info['path'] = name; data[name] = raw; result_ids[name] = info
    pins = {name: c.pin(name, data[name], budget) for name in files}
    if pins[receipt_name]['sha256'] != anchor: budget.fail('capture differs from external receipt')
    meta = c._load_json(data[receipt_name], 'source receipt', budget=budget, stats_out=stats)
    records = c._load_json(data['records.json'], 'source records', budget=budget, stats_out=stats)
    try:
        if type(records['occurrences']) is not list: budget.fail('source occurrence list type')
        maximum = api['max_records'] if adapter == 'epmc' else policy['max_import_records']
        if len(records['occurrences']) > min(maximum, c.MAX_OCCURRENCES): budget.fail('occurrence cap before projection')
        query_id = meta['query_id']
        if type(query_id) is not str: budget.fail('query_id type')
        queries = [v for v in protocol['queries'] if v['query_id'] == query_id]
        if len(queries) != 1: budget.fail('selected query ambiguous/missing')
        query = queries[0]
    except (KeyError, TypeError): budget.fail('capture metadata source schema')
    attempts, wire_stats = [], []
    if adapter == 'epmc':
        attempts = c._load_json(data['attempts.json'], 'attempts', budget=budget, stats_out=stats)
        if type(attempts) is not list or len(attempts) > api['max_pages'] * api['max_attempts']: budget.fail('attempt count cap')
        if set(files) != {'protocol.json', 'records.json', receipt_name, 'attempts.json'} | {'raw/attempt-%06d.bin' % (i + 1) for i in range(len(attempts))}:
            budget.fail('attempt closure names mismatch')
        for a in attempts:
            try:
                body = data[a['body']['path']]
                if a['http_status'] == 200 and a['body_complete'] is True and a['truncated'] is False and a['transport_error'] is None and a['read_deadline'] is False:
                    wire_stats.append(c._scan_json_resources(body, budget=budget, mode='wire'))
            except (KeyError, TypeError): budget.fail('attempt source schema')
    cap = dict(root=root, adapter=adapter, anchor=anchor, namespace=namespace, pins=pins, ids=result_ids,
               data=data, meta=meta, protocol=protocol, query=query, records=records, attempts=attempts,
               stats=stats, wire_stats=wire_stats, receipt_name=receipt_name)
    cap['dirs'] = {name: _dir_identity(root / name if name else root) for name in ('', 'raw')}
    if expected is not None and cap['dirs'] != expected['dirs']: budget.fail('directory identity changed')
    return cap


def _dir_identity(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode): raise RegistryError('directory identity/type changed')
    return (info.st_dev, info.st_ino, info.st_mode, info.st_mtime_ns, info.st_ctime_ns)


def _recheck(cap, budget, read=True):
    names = c.inventory(cap['root'], cap['adapter'], budget)
    if names != sorted(cap['pins']): budget.fail('capture closure changed')
    for name in names:
        if c.identity(cap['root'] / name, name, budget.error) != cap['ids'][name]: budget.fail('source identity changed')
        if read: _read(cap['root'] / name, cap['pins'][name]['bytes'], budget, cap['pins'][name], cap['ids'][name])
    if {name: _dir_identity(cap['root'] / name if name else cap['root']) for name in ('', 'raw')} != cap['dirs']:
        budget.fail('source directory changed')


def _grants(cap, module_pins, budget):
    f = len(cap['pins']); s = sum(p['bytes'] for p in cap['pins'].values())
    budget.reserve_work(4096 + 64 * (f + 8), 'materialize:grant plan')
    policy = cap['protocol']['resource_policy']; a = len(cap['attempts'])
    q = c._utf8_size(cap['meta']['query_id'], c.LONG_MAX_BYTES, error=budget.error)
    comparison = scan_extra = 0
    if cap['adapter'] == 'csv':
        raw = cap['data']['raw/export.csv']; r = min(policy['max_import_records'] + 1, raw.count(b'\r') + raw.count(b'\n') + 1)
        u = 64 * r + 64; v = 16 * len(raw) + 64 * u + q
    elif cap['adapter'] == 'ris':
        raw = cap['data']['raw/export.ris']; lines = len(re.findall(rb'\r\n|\r|\n', raw)) + int(bool(raw) and not raw.endswith((b'\r', b'\n')))
        r = min(policy['max_import_records'], raw.count(b'TY') + 1)
        u = 128 * (lines + r + 1) + 64; v = 16 * len(raw) + 64 * u + q
        scan_extra = 64 * (16 * min(100000, lines) + 6 * lines + r) + 16 * len(raw)
    else:
        j = sum(x['nodes'] for x in cap['wire_stats']); w = sum(x['decoded_utf8_bytes'] for x in cap['wire_stats'])
        r = min(policy['api']['max_records'], j); u = 4 * j + 128 * r + 256 * a + 64; v = 8 * w + 64 * u + q
        for x in cap['wire_stats']:
            m = min(policy['api']['page_size'], x['wire_result_items']); k = x['wire_max_source_bytes'] + x['wire_max_id_bytes']
            comparison += (m * (m - 1) // 2 + m) * (64 + 2 * k)
    d = 6 * v + 256 * u + 4096
    p = 256 * (sum(x['nodes'] for x in cap['stats']) + u) + 16 * (sum(x['decoded_utf8_bytes'] for x in cap['stats']) + v) + 65536 * (a + 1) + scan_extra + comparison
    code = sum(x['bytes'] for x in module_pins)
    replay = s + f if cap['adapter'] != 'epmc' else 2 * s - cap['pins'][cap['receipt_name']]['bytes'] + 2 * f - 1
    pc = 2 * (c.CONTROL_MAX_BYTES + 1) + 2 * c.REPLY_MAX_BYTES + 2 * c.HELPER_STDERR_MAX_BYTES
    ig = code + 8 + 2 * (s + f) + replay + pc
    boot = 65536 + 8 * code
    wg = boot + p + 16 * (s + d) + ig + 512 * c.CONTROL_MAX_BYTES + 1024 * c.MAX_CAPTURE_FILES + c.REPLY_WORK_UNITS
    return ig, wg, dict(p=p, comparison=comparison, boot=boot, u=u, v=v, expected_claim=256 * u + 16 * v + scan_extra + comparison)


class _Operation:
    def __init__(self, validate=False, budget=None):
        self.budget = budget if budget is not None else c._Ledgers(c.DATA_IO_MAX_BYTES, c.WORK_MAX_UNITS)
        self.deadline = time.monotonic() + CALL_TIMEOUT_SECONDS
        self.publication = None
        self.completed = False
        self.launches, self.maximum = 0, MAX_VALIDATE_HELPER_LAUNCHES if validate else MAX_HELPER_LAUNCHES
        self.module_pins, self.module_ids = [], {}
        self.reports = []
        for name in _NAMES:
            path = c.safe_path(SCRIPTS / (name + '.py'))
            data, info = _read(path, c.MODULE_MAX_BYTES, self.budget)
            self.module_pins.append(c.pin(name + '.py', data, self.budget)); self.module_ids[name] = info
        self.module_pins.sort(key=lambda p:p['path'])
    @property
    def deadline(self): return self.budget.deadline
    @deadline.setter
    def deadline(self,value): self.budget.deadline=value
    def check_deadline(self): self.budget.check_deadline()
    def modules_unchanged(self):
        for name, info in self.module_ids.items():
            if c.identity(SCRIPTS / (name + '.py'), name + '.py') != info: raise RegistryError('current module identity changed')
    def finish(self):
        self.check_deadline();self.modules_unchanged();self.check_deadline()
        if not self.completed:
            _observe('operation_complete', dict(io_reserved_bytes=self.budget.io_reserved_bytes,
                     work_reserved_units=self.budget.work_reserved_units, launches=self.launches, helpers=self.reports))
            self.check_deadline();self.completed=True


def _spawn_helper(argv):
    return subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            close_fds=True, start_new_session=True)


def _reap(child):
    if child.poll() is not None: return
    try:
        try: child.terminate()
        except ProcessLookupError: pass
        try: child.wait(timeout=HELPER_TERMINATE_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            try: child.kill()
            except ProcessLookupError: pass
            child.wait(timeout=HELPER_KILL_WAIT_SECONDS)
    except (subprocess.TimeoutExpired,OSError) as error:
        raise RegistryError('helper reap failure; residual PID %d: %s' % (child.pid,str(error)[:160])) from error


def _pump(child, control, budget, deadline):
    outputs = {'stdout': bytearray(), 'stderr': bytearray()}
    limits = {'stdout': c.REPLY_MAX_BYTES, 'stderr': c.HELPER_STDERR_MAX_BYTES}
    allowances = {'stdin': 2 * c.CONTROL_MAX_BYTES, 'stdout': 2 * (c.REPLY_MAX_BYTES + 1), 'stderr': 2 * (c.HELPER_STDERR_MAX_BYTES + 1)}
    position = 0
    with selectors.DefaultSelector() as selector:
        for kind, stream, event in [('stdin', child.stdin, selectors.EVENT_WRITE), ('stdout', child.stdout, selectors.EVENT_READ), ('stderr', child.stderr, selectors.EVENT_READ)]:
            os.set_blocking(stream.fileno(), False); selector.register(stream, event, kind)
        while selector.get_map():
            if time.monotonic() >= deadline: raise RegistryError('helper deadline exceeded')
            for key, mask in selector.select(min(.1, max(0, deadline - time.monotonic()))):
                kind, stream = key.data, key.fileobj
                if kind == 'stdin':
                    if position >= len(control): selector.unregister(stream); stream.close(); continue
                    request = min(c.PIPE_CHUNK_BYTES, len(control) - position)
                    if allowances[kind] < request: raise RegistryError('control pipe allowance exhausted')
                    allowances[kind] -= request; budget.reserve_io(request, 'read:parent control write')
                    try: count = os.write(stream.fileno(), control[position:position + request])
                    except BrokenPipeError: selector.unregister(stream); stream.close(); continue
                    if count <= 0: raise RegistryError('control pipe short write')
                    position += count
                else:
                    request = min(c.PIPE_CHUNK_BYTES, limits[kind] + 1 - len(outputs[kind]), allowances[kind])
                    if request <= 0: raise RegistryError('helper reply/pipe limit')
                    allowances[kind] -= request; budget.reserve_io(request, 'read:parent ' + kind)
                    data = os.read(stream.fileno(), request)
                    if not data: selector.unregister(stream); stream.close(); continue
                    if len(outputs[kind]) + len(data) > limits[kind]: raise RegistryError('helper reply byte limit')
                    outputs[kind].extend(data)
    remaining = deadline - time.monotonic()
    if remaining <= 0: raise RegistryError('helper deadline before terminal exit')
    try: child.wait(timeout=remaining)
    except subprocess.TimeoutExpired as error: raise RegistryError('helper deadline awaiting exit') from error
    return bytes(outputs['stdout']), bytes(outputs['stderr'])


_ACCOUNTING_KEYS = {'io_grant_bytes','io_reserved_bytes','work_grant_units','work_reserved_units','bootstrap_work_prepay','prepaid_materialization_units','prepaid_comparison_units','reply_io_reserved_bytes','reply_work_reserved_units','observed_scope','read_calls','read_requested_bytes','write_calls','write_proposed_bytes','hash_calls','hash_input_bytes','json_decode_calls','json_encode_passes','json_reserved_units','inventory_entries','resource_nodes','last_stage','blocked_before'}


def _run_adapter_replay(ctx, cap):
    budget = ctx.budget; ctx.modules_unchanged()
    ig, wg, plan = _grants(cap, ctx.module_pins, budget)
    control = dict(schema_version='screening-validator-control/1', adapter=cap['adapter'], root=str(cap['root']),
                   receipt_sha256=cap['anchor'], files=[cap['pins'][n] for n in sorted(cap['pins'])],
                   identities=[cap['ids'][n] for n in sorted(cap['ids'])], module_pins=ctx.module_pins,
                   io_grant_bytes=ig, work_grant_units=wg, operation_timeout_seconds=30,
                   limits=dict(max_json_depth=c.MAX_JSON_DEPTH,max_json_nodes=c.MAX_JSON_NODES,max_number_bytes=c.MAX_NUMBER_BYTES,
                               short_max_bytes=c.SHORT_MAX_BYTES,long_max_bytes=c.LONG_MAX_BYTES,
                               data_io_max_bytes=ig,work_max_units=wg))
    encoded = c.canonical(control, budget, c.CONTROL_MAX_BYTES)
    budget.prepay_child(ig, wg)
    if ctx.launches >= ctx.maximum: raise RegistryError('helper launch limit')
    ctx.launches += 1
    remaining = ctx.deadline - time.monotonic()
    if remaining <= 0 or not _SLOTS.acquire(timeout=min(HELPER_SLOT_WAIT_SECONDS, remaining)): raise RegistryError('helper slot/deadline limit')
    child = None
    try:
        deadline = min(ctx.deadline, time.monotonic() + HELPER_TIMEOUT_SECONDS)
        argv = [sys.executable, '-I', '-S', '-B', '-c', _DRIVER, str(SCRIPTS),
                ''.join(next(p['sha256'] for p in ctx.module_pins if p['path']==n+'.py') for n in _NAMES), str(ig), str(wg), str(len(encoded))]
        child = _spawn_helper(argv)
        _observe('helper_launch', dict(pid=child.pid, argv=argv, io_grant_bytes=ig, work_grant_units=wg))
        raw, stderr = _pump(child, encoded, budget, deadline)
        if not raw: raise RegistryError('helper missing reply/transport failure (exit %s)' % child.returncode)
        reply = c._load_json(raw, 'helper reply', budget=budget)
        c.exact(reply, {'schema_version','status','result','error','accounting'}, 'helper reply')
        if raw != c.canonical(reply, budget, c.REPLY_MAX_BYTES): raise RegistryError('helper reply noncanonical')
        if reply['schema_version'] != 'screening-validator-reply/1': raise RegistryError('helper reply schema')
        acc = c.exact(reply['accounting'], _ACCOUNTING_KEYS, 'helper accounting')
        for key, value in acc.items():
            if key not in ('observed_scope','last_stage','blocked_before'): _integer(value, 'accounting ' + key)
        if acc['io_grant_bytes'] != ig or acc['work_grant_units'] != wg or acc['io_reserved_bytes'] > ig or acc['work_reserved_units'] > wg:
            raise RegistryError('helper accounting grant mismatch')
        if acc['observed_scope'] != 'through_replay_before_reply_encoding': raise RegistryError('helper observation scope')
        stages={'bootstrap','control','inventory','read','scan','materialize','decode','encode','hash','result','reply','complete'}
        if type(acc['last_stage']) is not str or acc['last_stage'] not in stages or (acc['blocked_before'] is not None and (type(acc['blocked_before']) is not str or acc['blocked_before'] not in stages-{'complete'})):
            raise RegistryError('helper accounting stage enum')
        if reply['status'] not in ('ok','error'): raise RegistryError('helper status enum')
        if reply['status']=='error':
            if reply['result'] is not None or type(reply['error']) is not str: raise RegistryError('helper error type')
            c._utf8_size(reply['error'],1536)
        elif reply['error'] is not None: raise RegistryError('helper success error field')
        ctx.reports.append(acc)
        if reply['status'] != 'ok' or child.returncode != 0 or stderr or reply['error'] is not None:
            raise RegistryError('guarded current-code replay failed: ' + str(reply['error'])[:1536])
        result = reply['result']; ep = cap['adapter'] == 'epmc'
        c.exact(result, {'valid','search_run','status','normalized_occurrence_count'} if ep else {'valid','capture','occurrence_count'}, 'adapter result')
        if ep and (result['status'] not in ('exhausted','bounded','anomalous','failed') or result['status']!=cap['meta']['status']): raise RegistryError('adapter status mismatch')
        if result['valid'] is not True or result['search_run' if ep else 'capture'] != cap['pins'][cap['receipt_name']]: raise RegistryError('adapter result receipt mismatch')
        _integer(result['normalized_occurrence_count' if ep else 'occurrence_count'],'adapter count')
        rp=result['search_run' if ep else 'capture'];c.exact(rp,{'path','sha256','bytes'},'adapter pin');_integer(rp['bytes'],'adapter pin bytes');c.digest_text(rp['sha256'],'adapter pin');c.short(rp['path'],'adapter pin path')
        if result['normalized_occurrence_count' if ep else 'occurrence_count'] != len(cap['records']['occurrences']): raise RegistryError('adapter result count mismatch')
        return result
    except (OSError, ValueError) as error:
        if isinstance(error, RegistryError): raise
        raise RegistryError('helper transport: ' + str(error)[:200]) from error
    finally:
        try:
            if child is not None:
                active_error=sys.exc_info()[1]
                try:
                    try:_reap(child)
                    except RegistryError as cleanup:
                        if active_error is not None: raise RegistryError('%s; reap cleanup failed: %s'%(str(active_error)[:400],str(cleanup)[:400])) from active_error
                        raise
                finally:
                    _observe('helper_terminal' if child.returncode is not None else 'helper_residual', dict(pid=child.pid, exit=child.returncode))
                    for stream in (child.stdin, child.stdout, child.stderr):
                        if stream is not None: stream.close()
        finally: _SLOTS.release()


def _install_guards(cap,modules,budget,plan,control):
    if not _IS_VALIDATOR_CHILD or not sys.flags.isolated: raise RegistryError('private guards require fresh isolated child')
    root=cap['root'];expected_pins=cap['pins'];expected_ids=cap['ids']
    pool=[plan['p']]
    def claim(amount,label):
        if amount>pool[0]: raise c._ReplayAbort('materialization prepay exhausted before '+label)
        pool[0]-=amount
    for name in ('search_contract','ris_contract','epmc_search'):
        modules[name].json = c._JSONProxy(json,budget)
    for name in ('search_contract','epmc_search'):
        modules[name].hashlib = c._HashlibProxy(hashlib,budget)
    for name in ('search_records','ris_import','epmc_search'):
        modules[name].os = c._ClosedOSProxy(os,root,cap['adapter'],control['files'],control['identities'],budget)
    def reader(path, maximum, label):
        p = c.safe_path(path,c._ReplayAbort)
        try: relative = p.relative_to(root).as_posix()
        except ValueError: raise c._ReplayAbort('read outside capture')
        if relative not in expected_pins: raise c._ReplayAbort('read outside pinned closure')
        value, _ = _read(p,min(maximum,expected_pins[relative]['bytes']),budget,expected_pins[relative],expected_ids[relative])
        budget.reserve_work(4*len(value),'decode:pre-old UTF8 allocation')
        return value
    for name in ('search_records','ris_import','epmc_search'): modules[name].read_bounded = reader
    if cap['adapter'] in ('csv','ris'):
        mod = modules['search_records'] if cap['adapter']=='csv' else modules['ris_contract']
        original = mod.derive_records
        def derive(*args, **kwargs):
            claim(plan['expected_claim'],'expected-record construction'); return original(*args,**kwargs)
        mod.derive_records = derive
    else:
        base = modules['epmc_search'].Reducer
        class Reducer(base):
            def __init__(self,*a,**kw):
                claim(plan['expected_claim'],'Reducer initialization'); self._remaining_entries=len(cap['attempts']); super().__init__(*a,**kw)
            def apply(self,*a,**kw):
                if self._remaining_entries<=0: raise c._ReplayAbort('unexpected apply before construction')
                claim(64,'Reducer.apply entry');self._remaining_entries-=1;return super().apply(*a,**kw)
        modules['epmc_search'].Reducer = Reducer


def _check_control(control,ig,wg,bootstrap):
    error=c._ReplayAbort
    c.exact(control,{'schema_version','adapter','root','receipt_sha256','files','identities','module_pins','io_grant_bytes','work_grant_units','operation_timeout_seconds','limits'},'control',error)
    if control['schema_version']!='screening-validator-control/1' or control['adapter'] not in ('csv','ris','epmc'): raise error('control enum')
    c.short(control['root'],'control root',error=error);c.digest_text(control['receipt_sha256'],'control receipt',error)
    if not Path(control['root']).is_absolute(): raise error('control absolute root')
    for key,expected in [('io_grant_bytes',ig),('work_grant_units',wg),('operation_timeout_seconds',30)]:
        if type(control[key]) is not int or control[key]!=expected: raise error('control grant/type')
    if type(control['files']) is not list or not 1<=len(control['files'])<=c.MAX_CAPTURE_FILES: raise error('control file count')
    paths=[]
    for pin in control['files']:
        c.exact(pin,{'path','sha256','bytes'},'control pin',error);c.short(pin['path'],'pin path',error=error);c.digest_text(pin['sha256'],'pin hash',error)
        if type(pin['bytes']) is not int or not 0<=pin['bytes']<=c.OUTPUT_MAX_BYTES: raise error('pin bytes type')
        if Path(pin['path']).is_absolute() or any(p in ('.','..') for p in Path(pin['path']).parts): raise error('unsafe control path')
        paths.append(pin['path'])
    if paths!=sorted(set(paths)): raise error('control inventory sorted/distinct')
    if type(control['identities']) is not list or len(control['identities'])!=len(paths): raise error('identity count')
    for name,info in zip(paths,control['identities']):
        c.exact(info,{'path','dev','ino','mode','size','mtime_ns','ctime_ns'},'identity',error)
        if info['path']!=name or any(type(info[k]) is not int for k in info if k!='path') or not stat.S_ISREG(info['mode']): raise error('identity type/membership')
        if min(info['dev'],info['ino'],info['size'])<0: raise error('negative identity')
    mp=control['module_pins']
    if type(mp) is not list or [p.get('path') for p in mp if type(p) is dict]!=sorted(n+'.py' for n in _NAMES): raise error('module pin inventory')
    for pin in mp:
        c.exact(pin,{'path','sha256','bytes'},'module pin',error)
        if type(pin['bytes']) is not int or not 0<pin['bytes']<=c.MODULE_MAX_BYTES or pin['sha256']!=bootstrap['pins'][pin['path']]: raise error('module pin type/anchor')


def _audit_guard(allowed):
    stdlib=str(Path(os.__file__).parent)
    def audit(event,args):
        if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.fork','os.posix_spawn','os.exec','os.spawn','os.remove','os.rmdir','os.rename','os.mkdir'):
            raise c._ReplayAbort('child forbidden operation '+event)
        if event=='open':
            path,mode,flags=args
            if isinstance(path,int): return
            if (isinstance(mode,str) and any(ch in mode for ch in 'wax+')) or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND): raise c._ReplayAbort('child write forbidden')
            actual=os.path.abspath(os.fspath(path))
            if actual not in allowed and not actual.startswith(stdlib+os.sep): raise c._ReplayAbort('child open outside closed paths')
    return audit


def _child_main(scripts, ig, wg, length, bootstrap):
    global _IS_VALIDATOR_CHILD
    _IS_VALIDATOR_CHILD=True
    budget = c._Ledgers(ig, wg, error=c._ReplayAbort)
    budget.io_reserved_bytes = bootstrap['io']; budget.work_reserved_units = bootstrap['work']
    budget.counters.update(read_calls=bootstrap['reads'],read_requested_bytes=bootstrap['read_bytes'],
                           hash_calls=bootstrap['hashes'],hash_input_bytes=bootstrap['hash_bytes'])
    bootstrap['ledger'] = budget
    plan, result, failure = None, None, None
    try:
        data = bytearray(); allowance = 2 * (c.CONTROL_MAX_BYTES + 1)
        deadline = time.monotonic() + HELPER_TIMEOUT_SECONDS
        while True:
            request = min(c.PIPE_CHUNK_BYTES, length + 1 - len(data), allowance)
            if request <= 0: raise c._ReplayAbort('control input limit')
            if time.monotonic() >= deadline: raise c._ReplayAbort('control deadline')
            allowance -= request; budget.reserve_io(request,'read:child control')
            chunk = os.read(0, request)
            budget.counters['read_calls'] += 1; budget.counters['read_requested_bytes'] += request
            if not chunk: break
            data.extend(chunk)
            if len(data) > length: raise c._ReplayAbort('control length mismatch')
        if len(data) != length: raise c._ReplayAbort('control truncated')
        control = c._load_json(bytes(data),'control',budget=budget)
        _check_control(control,ig,wg,bootstrap)
        c.exact(control, {'schema_version','adapter','root','receipt_sha256','files','identities','module_pins','io_grant_bytes','work_grant_units','operation_timeout_seconds','limits'},'control',c._ReplayAbort)
        if control['schema_version'] != 'screening-validator-control/1' or control['adapter'] not in ('csv','ris','epmc') or control['io_grant_bytes'] != ig or control['work_grant_units'] != wg or control['operation_timeout_seconds'] != 30: raise c._ReplayAbort('control value mismatch')
        limits = c.exact(control['limits'], {'max_json_depth','max_json_nodes','max_number_bytes','short_max_bytes','long_max_bytes','data_io_max_bytes','work_max_units'},'limits',c._ReplayAbort)
        for key, attr in [('max_json_depth','MAX_JSON_DEPTH'),('max_json_nodes','MAX_JSON_NODES'),('max_number_bytes','MAX_NUMBER_BYTES'),('short_max_bytes','SHORT_MAX_BYTES'),('long_max_bytes','LONG_MAX_BYTES')]:
            value = limits[key]
            if type(value) is not int or not 0 < value <= getattr(c,attr): raise c._ReplayAbort('effective limit type/range')
            setattr(c,attr,value)  # private NEW module only, no parent/shared runtime.
        if limits['data_io_max_bytes'] != ig or limits['work_max_units'] != wg: raise c._ReplayAbort('effective grant mismatch')
        root = c.safe_path(control['root'],c._ReplayAbort)
        expected_ids = {x['path']:x for x in control['identities']}; expected_pins = {x['path']:x for x in control['files']}
        cap = _load_capture(root,control['adapter'],control['receipt_sha256'],None,budget)
        if cap['ids'] != expected_ids or cap['pins'] != expected_pins: raise c._ReplayAbort('preflight source identity/pins mismatch')
        # Standard canonical imports occur only in this fresh private interpreter.
        modules = {name:importlib.import_module(name) for name in _NAMES}
        for name, module in modules.items():
            if Path(module.__file__).absolute() != scripts/(name+'.py'): raise c._ReplayAbort('wrong child module origin')
        for p in control['module_pins']:
            actual = scripts/p['path']
            if actual.lstat().st_size != p['bytes']: raise c._ReplayAbort('module pin bytes mismatch')
        _, _, plan = _grants(cap,control['module_pins'],budget)
        budget.reserve_work(plan['p'],'materialize:prepaid complete helper plan')
        _install_guards(cap,modules,budget,plan,control)
        allowed = {str(root/n) for n in expected_pins} | {str(scripts/(n+'.py')) for n in _NAMES}
        stdlib = str(Path(os.__file__).parent)
        sys.addaudithook(_audit_guard(allowed))
        result=modules[{'csv':'search_records','ris':'ris_import','epmc':'epmc_search'}[cap['adapter']]].validate(root,cap['anchor'])
        _recheck(cap,budget)
    except BaseException as error:
        failure = str(error)[:1000]
    try:
        reply_io=2*c.REPLY_MAX_BYTES+2*c.HELPER_STDERR_MAX_BYTES
        reply_pool=budget.subpool(reply_io,c.REPLY_WORK_UNITS+reply_io)
        counters=dict(budget.counters)
        acc=dict(io_grant_bytes=ig,io_reserved_bytes=budget.io_reserved_bytes,work_grant_units=wg,work_reserved_units=budget.work_reserved_units,
                 bootstrap_work_prepay=plan['boot'] if plan else bootstrap.get('boot_work',0),prepaid_materialization_units=plan['p'] if plan else 0,
                 prepaid_comparison_units=plan['comparison'] if plan else 0,reply_io_reserved_bytes=reply_io,reply_work_reserved_units=c.REPLY_WORK_UNITS+reply_io,
                 observed_scope='through_replay_before_reply_encoding',last_stage=budget.stage if budget.stage in ('bootstrap','control','inventory','read','scan','materialize','decode','encode','hash','result','reply','complete') else 'result',
                 blocked_before=budget.blocked if budget.blocked in ('bootstrap','control','inventory','read','scan','materialize','decode','encode','hash','result','reply') else None,**counters)
        reply=dict(schema_version='screening-validator-reply/1',status='ok' if failure is None else 'error',result=result if failure is None else None,error=failure,accounting=acc)
        raw=c.canonical(reply,reply_pool,c.REPLY_MAX_BYTES)
        offset=0
        while offset<len(raw):
            chunk=raw[offset:offset+c.PIPE_CHUNK_BYTES];reply_pool.reserve_io(len(chunk),'reply:write')
            count=os.write(1,chunk)
            if count<=0: raise c._ReplayAbort('reply short write')
            offset+=count
        os._exit(0 if failure is None else 2)
    except BaseException: os._exit(2)


def _parent(value, expected=None, build=False):
    if value is None:
        if build and expected is not None: raise RegistryError('null parent forbids expected-parent anchor')
        return 'absent'
    c.exact(value,{'receipt_sha256','reason'},'parent');c.digest_text(value['receipt_sha256'],'parent');c.short(value['reason'],'parent reason')
    if build and (expected is None or expected!=value['receipt_sha256']): raise RegistryError('parent expected external anchor mismatch')
    return 'external_not_checked'


def _project(captures,parent,budget):
    rows, occurrences, buckets = [], [], {}
    raw_identities = {}
    def add(rule,key,member,evidence):
        encoded=c.canonical(key,budget)
        budget.reserve_work(256,'materialize:group member/evidence edge')
        bucket=buckets.setdefault((rule,encoded),dict(rule=rule,key=key,members=[],evidence=[]))
        bucket['members'].append(member);bucket['evidence'].append(evidence)
    for index,cap in enumerate(captures,1):
        adapter=cap['adapter'];meta=cap['meta'];query=cap['query'];anchor=cap['anchor'];namespace=cap['namespace']
        budget.reserve_work(128,'materialize:capture row')
        if adapter=='epmc':
            attempts=[dict(sequence=a['sequence'],body=dict(sha256=a['body']['sha256'],bytes=a['body']['bytes']),body_complete=a['body_complete'],truncated=a['truncated'],transport_error=a['transport_error']) for a in cap['attempts']]
            raw_identity=dict(recipe='europe-pmc-core/1',export=None,attempts=attempts)
            complete=bool(attempts) and all(a['body_complete'] is True and a['truncated'] is False and a['transport_error'] is None for a in attempts)
            names=('status','termination_reason','diagnostics','attempt_count','successful_pages','observed_bytes','reported_hit_counts','source_record_count','normalized_occurrence_count','unique_provider_count','unconsumed','terminal_seen')
        else:
            p=cap['pins']['raw/export.'+adapter]
            raw_identity=dict(recipe=adapter+'-raw/1',export=dict(sha256=p['sha256'],bytes=p['bytes']),attempts=None);complete=True
            names=('occurrence_count','reported_hits','searched_at','coverage')
        raw_bytes=c.canonical(raw_identity,budget);raw_sha=c.sha(raw_bytes,budget)
        if raw_sha in raw_identities and raw_identities[raw_sha] != raw_bytes: raise RegistryError('raw identity hash collision')
        raw_identities[raw_sha]=raw_bytes
        row=dict(capture_sha256=anchor,adapter=adapter,directory='captures/%04d'%index,receipt=cap['pins'][cap['receipt_name']],protocol=cap['pins']['protocol.json'],query=query,
                 source_namespace=namespace,raw_identity=raw_identity,raw_identity_sha256=raw_sha,whole_input_complete=complete,
                 original_counts={name:meta[name] for name in names},original_declaration=meta,files=[cap['pins'][n] for n in sorted(cap['pins'])])
        rows.append(row)
        for rule in ('same_retained_input','same_whole_input'):
            if rule=='same_whole_input' and not complete: continue
            add(rule,dict(raw_identity_sha256=raw_sha),dict(capture_sha256=anchor,occurrence_id=None),dict(capture_sha256=anchor,raw_identity=raw_identity,whole_input_complete=complete))
        seen=set()
        for original in cap['records']['occurrences']:
            if len(occurrences)>=c.MAX_OCCURRENCES: raise RegistryError('occurrence cap before append')
            oid=c.short(original['occurrence_id'],'occurrence_id')
            if oid in seen: raise RegistryError('duplicate occurrence ref')
            seen.add(oid);budget.reserve_work(128,'materialize:occurrence row')
            ref=dict(capture_sha256=anchor,occurrence_id=oid);issues=[]
            if adapter=='ris':
                title=original['derived']['title']['value'];doi=original['derived']['doi']['value'];source=None;literal=original['derived']['source_id']['value'];locator={n:original[n] for n in ('byte_span','line_span')}
            else:
                title=original['raw'].get('title');doi=original['doi']['normalized'];source=None;literal=original['raw'].get('record_id')
                if adapter=='epmc':
                    if type(title) is not str: title=None;issues.append('title_not_string')
                    source=original['raw'].get('source');literal=original['raw'].get('id')
                    if type(source) is not str:source=None;issues.append('source_not_string')
                    if type(literal) is not str:literal=None;issues.append('id_not_string')
                    locator={n:original[n] for n in ('response_sha256','page','result_index')}
                else:locator={n:original[n] for n in ('csv_record_number','physical_start_line','physical_end_line')}
            for field,value in [('provider',query['provider']),('database',query['database']),('source',source),('id',literal)]:
                c.short(value,field,nullable=True,nonblank=False)
            title_key=None if title is None else re.sub('[A-Z]',lambda m:chr(ord(m.group())+32),re.sub('[ \t\r\n\f\v]+',' ',title).strip(' \t\r\n\f\v'))
            provider=dict(provider=query['provider'],database=query['database'],source_namespace=namespace,source=source,id=literal)
            occurrence=dict(ref=ref,adapter=adapter,source_namespace=namespace,source_locator=locator,title=title,title_key=title_key,doi=doi,provider_identity=provider,issues=issues,original_record=original)
            occurrences.append(occurrence)
            if literal is not None and literal.strip() and (adapter=='epmc' and source is not None and source.strip() or adapter!='epmc' and namespace is not None):
                key={**provider,'source_namespace':None if adapter=='epmc' else namespace};add('scoped_literal_id',key,ref,dict(ref=ref,value=key))
            for rule,value in [('doi',doi),('exact_title',title),('title_key/1',title_key)]:
                if value is not None and (bool(value) if rule=='title_key/1' else bool(value.strip())):add(rule,dict(value=value),ref,dict(ref=ref,value=value))
    groups=[]
    for _,group in sorted(buckets.items()):
        if len(group['members'])<2:continue
        order=sorted(range(len(group['members'])),key=lambda i:(group['members'][i]['capture_sha256'],group['members'][i]['occurrence_id'] or ''))
        group['members']=[group['members'][i] for i in order];group['evidence']=[group['evidence'][i] for i in order];groups.append(group)
    occurrences.sort(key=lambda o:(o['ref']['capture_sha256'],o['ref']['occurrence_id']))
    registry=dict(schema_version='screening-registry/1',recipe=c.RECIPE,parent=parent,parent_check=_parent(parent),captures=rows,occurrences=occurrences,capture_count=len(rows),occurrence_count=len(occurrences),limitations=list(c.LIMITATIONS))
    candidates=dict(schema_version='screening-candidates/1',recipe=c.RECIPE,groups=groups,group_count=len(groups),limitations=list(c.LIMITATIONS))
    return registry,candidates


def _write_file(path,data,budget):
    budget.reserve_io(len(data),'reply:payload write')
    with path.open('xb') as handle:
        if handle.write(data)!=len(data):raise OSError('short payload write: '+path.name)


def _copy_capture(cap,out,budget):
    out.mkdir();(out/'raw').mkdir()
    for name in sorted(cap['pins']):
        source=cap['root']/name;expected=cap['ids'][name]
        if c.identity(source,name)!=expected:raise RegistryError('identity changed before copy')
        remaining=expected['size']; digest=c._HashlibProxy(hashlib,budget).sha256()
        request=min(c.COPY_CHUNK_BYTES,remaining+1)
        budget.reserve_io(request,'read:copy before first open')
        with _open_read(source,expected,budget.error) as reader, (out/name).open('xb') as writer:
            while True:
                overflow_probe=request>remaining
                chunk=reader.read(request)
                if not chunk:break
                if len(chunk)>remaining:raise RegistryError('source size changed during copy')
                budget.reserve_io(len(chunk),'reply:copy write')
                if writer.write(chunk)!=len(chunk):raise OSError('short copied payload write: '+name)
                digest.update(chunk);remaining-=len(chunk)
                if overflow_probe and remaining==0:break
                request=min(c.COPY_CHUNK_BYTES,remaining+1)
                budget.reserve_io(request,'read:copy next chunk')
        if remaining or digest.hexdigest()!=cap['pins'][name]['sha256'] or c.identity(source,name)!=expected:raise RegistryError('pinned source changed during copy')


def _cleanup_owned(out,owner,captures):
    # Finite known paths only: never recurse through a failure-time unexpected tree.
    if _dir_identity(out)[:3]!=owner[:3]: raise OSError('cleanup ownership changed; refusing replacement root')
    for index,cap in enumerate(captures,1):
        for name in sorted(cap['pins']):
            relative=Path('captures')/('%04d'%index)/name
            parent=out;missing=False
            for component in relative.parts[:-1]:
                parent=parent/component
                try:mode=parent.lstat().st_mode
                except FileNotFoundError:missing=True;break
                if not stat.S_ISDIR(mode): raise OSError('cleanup ancestor changed; residual ownership unknown')
            if missing:continue
            target=out/relative
            try:mode=target.lstat().st_mode
            except FileNotFoundError:continue
            if not (stat.S_ISREG(mode) or stat.S_ISLNK(mode)): raise OSError('cleanup unexpected payload type')
            target.unlink()
    for name in ('registry.json','candidates.json','receipt.json'):
        target=out/name
        try:mode=target.lstat().st_mode
        except FileNotFoundError:continue
        if not (stat.S_ISREG(mode) or stat.S_ISLNK(mode)): raise OSError('cleanup unexpected derived type')
        target.unlink()
    for index in range(len(captures),0,-1):
        for relative in ('captures/%04d/raw'%index,'captures/%04d'%index):
            target=out/relative
            try:
                if not stat.S_ISDIR(target.lstat().st_mode): raise OSError('cleanup directory type changed')
                target.rmdir()
            except FileNotFoundError:pass
    try:(out/'captures').rmdir()
    except FileNotFoundError:pass
    out.rmdir()  # Foreign/extra entries retain the residual rather than being traversed.


def _build(input_definition,out,expected_parent_sha256,ctx):
    budget=ctx.budget;path=c.safe_path(input_definition);out=c.safe_path(out)
    raw,input_id=_read(path,c.INPUT_MAX_BYTES,budget)
    input_pin=c.pin(path.name,raw,budget)
    value=c._load_json(raw,'registry input',budget=budget,short_paths={('schema_version',),('captures','*','adapter'),('captures','*','directory'),('captures','*','receipt_sha256'),('captures','*','source_namespace'),('parent','reason'),('parent','receipt_sha256')})
    c.exact(value,{'schema_version','captures','parent'},'input')
    if value['schema_version']!='screening-registry-input/1':raise RegistryError('input schema version')
    if type(value['captures']) is not list or not 1<=len(value['captures'])<=c.MAX_CAPTURES:raise RegistryError('capture list count limit')
    if expected_parent_sha256 is not None:c.digest_text(expected_parent_sha256,'expected parent')
    _parent(value['parent'],expected_parent_sha256,True)
    declarations=[];seen=set();roots=[]
    for item in value['captures']:
        c.exact(item,{'adapter','directory','receipt_sha256','source_namespace'},'input capture')
        if item['adapter'] not in ('csv','ris','epmc'):raise RegistryError('adapter enum')
        c.short(item['directory'],'directory');c.digest_text(item['receipt_sha256'],'receipt');c.short(item['source_namespace'],'namespace',nullable=True)
        if item['receipt_sha256'] in seen:raise RegistryError('duplicate capture receipt')
        seen.add(item['receipt_sha256']);root=c.safe_path(path.parent/item['directory'])
        if out==root or out in root.parents or root in out.parents or out==path:raise RegistryError('output overlaps input capture')
        if any(root==r or root in r.parents or r in root.parents for r in roots):raise RegistryError('input capture roots overlap')
        roots.append(root);declarations.append((item,root))
    if os.path.lexists(out):raise RegistryError('output already exists')
    captures=[]
    for item,root in sorted(declarations,key=lambda x:x[0]['receipt_sha256']):
        cap=_load_capture(root,item['adapter'],item['receipt_sha256'],item['source_namespace'],budget)
        _run_adapter_replay(ctx,cap)
        cap=_load_capture(root,item['adapter'],item['receipt_sha256'],item['source_namespace'],budget,cap)
        captures.append(cap)
    _read(path,c.INPUT_MAX_BYTES,budget,input_pin,input_id)
    registry,candidates=_project(captures,value['parent'],budget)
    registry_raw=c.canonical(registry,budget);candidate_raw=c.canonical(candidates,budget)
    if len(registry_raw)+len(candidate_raw)>c.OUTPUT_MAX_BYTES:raise RegistryError('derived aggregate output byte limit')
    budget.reserve_work(1024*(sum(len(x['pins']) for x in captures)+2*len(captures)+5),'materialize:finite cleanup prepayment')
    owned=False
    try:
        out.mkdir();owned=True;owned_identity=_dir_identity(out);(out/'captures').mkdir()
        copied=[]
        for index,cap in enumerate(captures,1):
            _recheck(cap,budget,False);destination=out/'captures'/('%04d'%index)
            _copy_capture(cap,destination,budget)
            copy=_load_capture(destination,cap['adapter'],cap['anchor'],cap['namespace'],budget)
            _run_adapter_replay(ctx,copy);_recheck(copy,budget);_recheck(cap,budget)
            copied.append(copy)
        payloads=[c.pin('registry.json',registry_raw,budget),c.pin('candidates.json',candidate_raw,budget)]
        for index,cap in enumerate(copied,1):
            for name in sorted(cap['pins']):payloads.append({**cap['pins'][name],'path':'captures/%04d/%s'%(index,name)})
        payloads.sort(key=lambda p:p['path'])
        receipt=dict(schema_version='screening-registry-receipt/1',recipe=c.RECIPE,registry=c.pin('registry.json',registry_raw,budget),candidates=c.pin('candidates.json',candidate_raw,budget),files=payloads,
                     parent=value['parent'],parent_check=_parent(value['parent']),capture_count=registry['capture_count'],occurrence_count=registry['occurrence_count'],limitations=list(c.LIMITATIONS))
        receipt_raw=c.canonical(receipt,budget,c.OUTPUT_MAX_BYTES-len(registry_raw)-len(candidate_raw))
        ctx.modules_unchanged()
        for name,data in [('registry.json',registry_raw),('candidates.json',candidate_raw)]:
            if _dir_identity(out)[:3]!=owned_identity[:3]: raise RegistryError('publication ownership changed')
            _write_file(out/name,data,budget)
        for original,copy in zip(captures,copied):
            _recheck(original,budget);_recheck(copy,budget)
        _read(path,c.INPUT_MAX_BYTES,budget,input_pin,input_id)
        _registry_layout(out,len(captures),budget,False)
        if _dir_identity(out)[:3]!=owned_identity[:3]: raise RegistryError('publication ownership changed')
        _write_file(out/'receipt.json',receipt_raw,budget)
        for cap in captures+copied:_recheck(cap,budget,False)
        if c.identity(path,input_id['path'])!=input_id: raise RegistryError('input identity changed after publication')
        _registry_layout(out,len(captures),budget)
        derived_ids={}
        for name,data in [('registry.json',registry_raw),('candidates.json',candidate_raw),('receipt.json',receipt_raw)]:
            _,derived_ids[name]=_read(out/name,len(data),budget,c.pin(name,data,budget))
        for name,info in derived_ids.items():
            if c.identity(out/name,name)!=info: raise RegistryError('derived identity changed after readback')
        result=c.pin('receipt.json',receipt_raw,budget)
        ctx.finish()  # Still inside owned publication cleanup scope.
        ctx.publication=(out,owned_identity,captures)
        return result
    except BaseException as error:
        if owned:
            try:
                _cleanup_owned(out,owned_identity,captures)
            except (OSError,RegistryError) as cleanup:raise RegistryError('publication failed: %s; cleanup failed: %s; residual output: %s'%(str(error)[:400],str(cleanup)[:400],str(out)[:400])) from error
        if isinstance(error,RegistryError):raise
        raise RegistryError('publication failed: '+str(error)[:800]) from error


def build_registry(input_definition,out,*,expected_parent_sha256=None):
    try:
        ctx=_Operation();return _build(input_definition,out,expected_parent_sha256,ctx)
    except (OSError,KeyError,TypeError,UnicodeError,RecursionError) as error:raise RegistryError('registry build failed: '+str(error)[:400]) from error


def _registry_layout(root,count,budget,sealed=True):
    root=c.safe_path(root,budget.error)
    expected={'registry.json','candidates.json','captures'} | ({'receipt.json'} if sealed else set());seen=set()
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.name not in expected or len(seen)>=len(expected): budget.fail('unexpected registry closure entry')
            budget.reserve_work(64,'inventory:outer entry')
            mode=(root/entry.name).lstat().st_mode
            if not (stat.S_ISDIR(mode) if entry.name=='captures' else stat.S_ISREG(mode)): budget.fail('nonregular outer closure')
            seen.add(entry.name)
    if seen!=expected: budget.fail('missing outer closure entry')
    found=set()
    with os.scandir(root/'captures') as entries:
        for entry in entries:
            if len(found)>=count or entry.name not in {'%04d'%i for i in range(1,count+1)}: budget.fail('unexpected capture closure directory')
            budget.reserve_work(64,'inventory:outer capture entry')
            if not stat.S_ISDIR((root/'captures'/entry.name).lstat().st_mode): budget.fail('capture closure directory type')
            found.add(entry.name)
    if len(found)!=count: budget.fail('missing capture closure directory')


def _validate(directory,expected_sha256,ctx):
    budget=ctx.budget;root=c.safe_path(directory)
    if expected_sha256 is not None:c.digest_text(expected_sha256,'expected external receipt')
    expected={'registry.json','candidates.json','receipt.json','captures'};seen=set()
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.name not in expected or len(seen)>=4:raise RegistryError('unexpected registry root entry')
            budget.reserve_work(64,'inventory:registry entry');budget.counters['inventory_entries']+=1
            mode=(root/entry.name).lstat().st_mode
            if not (stat.S_ISDIR(mode) if entry.name=='captures' else stat.S_ISREG(mode)):raise RegistryError('nonregular registry root')
            seen.add(entry.name)
    if seen!=expected:raise RegistryError('missing registry root entry')
    originals={};ids={};docs={};total=0
    for name in ('receipt.json','registry.json','candidates.json'):
        raw,info=_read(root/name,c.OUTPUT_MAX_BYTES-total,budget);total+=len(raw);originals[name]=raw;ids[name]=info
        if name=='receipt.json' and expected_sha256 is not None and c.sha(raw,budget)!=expected_sha256: raise RegistryError('registry differs from expected external receipt')
        docs[name]=c._load_json(raw,name,budget=budget)
        if c.canonical(docs[name],budget)!=raw:raise RegistryError('derived JSON noncanonical')
    receipt=docs['receipt.json'];actual_pin=c.pin('receipt.json',originals['receipt.json'],budget)
    if expected_sha256 is not None and actual_pin['sha256']!=expected_sha256:raise RegistryError('registry differs from expected external receipt')
    c.exact(receipt,{'schema_version','recipe','registry','candidates','files','parent','parent_check','capture_count','occurrence_count','limitations'},'receipt')
    registry=docs['registry.json'];c.exact(registry,{'schema_version','recipe','parent','parent_check','captures','occurrences','capture_count','occurrence_count','limitations'},'registry')
    count=_integer(receipt['capture_count'],'capture count',1,c.MAX_CAPTURES)
    if type(registry['captures']) is not list or len(registry['captures'])!=count:raise RegistryError('capture rows count')
    capture_names=[]
    with os.scandir(root/'captures') as entries:
        for entry in entries:
            if len(capture_names)>=count or entry.name not in {'%04d'%i for i in range(1,count+1)} or not stat.S_ISDIR((root/'captures'/entry.name).lstat().st_mode):raise RegistryError('unexpected capture directory')
            budget.reserve_work(64,'inventory:capture directory');budget.counters['inventory_entries']+=1
            capture_names.append(entry.name)
    if len(capture_names)!=count:raise RegistryError('missing capture directory')
    captures=[];sha_seen=set()
    for index,row in enumerate(registry['captures'],1):
        if row['directory']!='captures/%04d'%index or row['adapter'] not in ('csv','ris','epmc'):raise RegistryError('capture row coordinate')
        c.digest_text(row['capture_sha256'],'capture');c.short(row['source_namespace'],'namespace',nullable=True)
        if row['capture_sha256'] in sha_seen:raise RegistryError('duplicate receipt')
        sha_seen.add(row['capture_sha256'])
        cap=_load_capture(root/row['directory'],row['adapter'],row['capture_sha256'],row['source_namespace'],budget)
        _run_adapter_replay(ctx,cap);captures.append(cap)
    if [x['anchor'] for x in captures]!=sorted(sha_seen):raise RegistryError('capture sort')
    generated,groups=_project(captures,registry['parent'],budget)
    if c.canonical(generated,budget)!=originals['registry.json'] or c.canonical(groups,budget)!=originals['candidates.json']:raise RegistryError('registry/candidate semantic replay mismatch')
    payloads=[c.pin(n,originals[n],budget) for n in ('registry.json','candidates.json')]
    for index,cap in enumerate(captures,1):
        for name in sorted(cap['pins']):payloads.append({**cap['pins'][name],'path':'captures/%04d/%s'%(index,name)})
    payloads.sort(key=lambda p:p['path'])
    expected_receipt=dict(schema_version='screening-registry-receipt/1',recipe=c.RECIPE,registry=c.pin('registry.json',originals['registry.json'],budget),candidates=c.pin('candidates.json',originals['candidates.json'],budget),files=payloads,
                          parent=generated['parent'],parent_check=generated['parent_check'],capture_count=count,occurrence_count=generated['occurrence_count'],limitations=list(c.LIMITATIONS))
    if c.canonical(expected_receipt,budget)!=originals['receipt.json']:raise RegistryError('receipt inventory/count/type semantic mismatch')
    for cap in captures:_recheck(cap,budget)
    for name in originals:_read(root/name,len(originals[name]),budget,c.pin(name,originals[name],budget),ids[name])
    _registry_layout(root,count,budget)
    return dict(valid=True,receipt=actual_pin,capture_count=count,occurrence_count=generated['occurrence_count'],parent_check=generated['parent_check'])


def validate(directory,expected_sha256=None):
    try:
        ctx=_Operation(True);result=_validate(directory,expected_sha256,ctx);ctx.finish();return result
    except (OSError,KeyError,TypeError,UnicodeError,RecursionError) as error:raise RegistryError('registry validation failed: '+str(error)[:400]) from error


def main(argv=None):
    parent=c._Ledgers(c.DATA_IO_MAX_BYTES,c.WORK_MAX_UNITS)
    try:
        framing=parent.subpool(4096,131072)
    except RegistryError:
        return 2  # No off-ledger diagnostic if even bounded framing is unfundable.
    class Parser(argparse.ArgumentParser):
        def error(self,message): raise RegistryError(message[:400])
    ctx=None
    try:
        parser=Parser(description=__doc__);commands=parser.add_subparsers(dest='command',required=True)
        build=commands.add_parser('build');build.add_argument('--input',required=True);build.add_argument('--out',required=True);build.add_argument('--expected-parent-sha256')
        check=commands.add_parser('validate');check.add_argument('directory');check.add_argument('--expected-sha256')
        args=parser.parse_args(argv)
        ctx=_Operation(args.command=='validate',parent)
        result=_build(args.input,args.out,args.expected_parent_sha256,ctx) if args.command=='build' else _validate(args.directory,args.expected_sha256,ctx)
        framing.deadline=ctx.deadline
        data=c.canonical(result,framing,2048);framing.reserve_io(len(data),'reply:CLI stdout')
        ctx.finish();ctx.check_deadline()
        sys.stdout.write(data.decode('utf-8'));return 0
    except (RegistryError,OSError,KeyError,TypeError,UnicodeError,RecursionError) as error:
        framing.deadline=None  # Bounded diagnostics/cleanup remain funded after timeout.
        if ctx is not None and ctx.publication is not None:
            out,owner,captures=ctx.publication;ctx.publication=None
            try:_cleanup_owned(out,owner,captures)
            except (OSError,RegistryError) as cleanup:error=RegistryError('%s; cleanup failed: %s; residual output: %s'%(str(error)[:400],str(cleanup)[:400],str(out)[:400]))
        text='screening registry: '+str(error).replace('\n',' ')
        try:
            framing.reserve_work(4*len(text),'reply:CLI diagnostic encoding')
            message=text.encode('utf-8',errors='replace')[:2047].decode('utf-8',errors='ignore')+'\n'
            framing.reserve_io(len(message.encode('utf8')),'reply:CLI error')
        except RegistryError:return 2
        sys.stderr.write(message);return 2


if __name__=='__main__':
    raise SystemExit(main())
