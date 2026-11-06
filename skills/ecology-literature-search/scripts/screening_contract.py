"""Bounded data-only screening-registry/1 primitives (no legacy imports)."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import time

MAX_CAPTURES = 64
MAX_OCCURRENCES = 100000
MAX_JSON_DEPTH = 32
MAX_JSON_NODES = 1000000
MAX_NUMBER_BYTES = 128
INPUT_MAX_BYTES = 1048576
SHORT_MAX_BYTES = 4096
LONG_MAX_BYTES = 1048576
OUTPUT_MAX_BYTES = 268435456
DATA_IO_MAX_BYTES = 1073741824
WORK_MAX_UNITS = 68719476736
COPY_CHUNK_BYTES = 65536
PIPE_CHUNK_BYTES = 4096
MAX_CAPTURE_FILES = 3004
MAX_OUTPUT_FILES = 192259
MODULE_MAX_BYTES = 1048576
CONTROL_MAX_BYTES = 1048576
REPLY_MAX_BYTES = 65536
HELPER_STDERR_MAX_BYTES = 2048
REPLY_WORK_UNITS = 8388608
RECIPE = 'screening-registry-recipe/1'
LIMITATIONS = [
    'Duplicate candidates are non-destructive hints, not report or study identity.',
    'No occurrences are removed, merged, screened, scientifically corrected, or made analysis ready.',
    'Whole input means complete retained input bytes, not a complete export, database, query, or paper set.',
    'Parent is an external declaration only; parent contents and competing heads are not checked.',
    'Pins require an external receipt; self hashes do not authenticate data.',
    'Observed rechecks do not guarantee TOCTOU immunity, crash recovery, or multiwriter safety.',
]


class RegistryError(ValueError):
    pass


class _ReplayAbort(RuntimeError):
    """Must escape legacy semantic/anomaly catch classes."""


class _Ledgers:
    def __init__(self, io_limit=DATA_IO_MAX_BYTES, work_limit=WORK_MAX_UNITS, *, error=RegistryError):
        if type(io_limit) is not int or type(work_limit) is not int or min(io_limit, work_limit) < 0 or io_limit > DATA_IO_MAX_BYTES or work_limit > WORK_MAX_UNITS:
            raise error('invalid ledger limits')
        self.io_limit, self.work_limit, self.error = io_limit, work_limit, error
        self.io_reserved_bytes = self.work_reserved_units = 0
        self.counters = dict(read_calls=0, read_requested_bytes=0, write_calls=0, write_proposed_bytes=0,
                             hash_calls=0, hash_input_bytes=0, json_decode_calls=0, json_encode_passes=0,
                             json_reserved_units=0, inventory_entries=0, resource_nodes=0)
        self.stage = 'bootstrap'
        self.deadline = None
        self.blocked = None

    def fail(self, message):
        raise self.error(message)

    def check_deadline(self):
        if self.deadline is not None and time.monotonic() >= self.deadline:
            self.fail('public call deadline exceeded')

    def _check(self, io, work, label):
        self.check_deadline()
        if type(io) is not int or type(work) is not int or min(io, work) < 0:
            self.fail('negative or invalid reservation')
        self.stage = label.split(':', 1)[0]
        if self.io_reserved_bytes + io > self.io_limit or self.work_reserved_units + work > self.work_limit:
            self.blocked = self.stage
            self.fail('budget before %s (data IO/work units)' % label)

    def reserve_io(self, amount, label):
        self._check(amount, amount, label)
        self.io_reserved_bytes += amount
        self.work_reserved_units += amount

    def reserve_work(self, amount, label):
        self._check(0, amount, label)
        self.work_reserved_units += amount

    def prepay_child(self, io_bytes, work_units):
        if work_units < io_bytes:
            self.fail('child work grant must include IO')
        self._check(io_bytes, work_units, 'bootstrap:child grants')
        self.io_reserved_bytes += io_bytes
        self.work_reserved_units += work_units

    def subpool(self, io_bytes, work_units):
        self.prepay_child(io_bytes, work_units)
        return _Ledgers(io_bytes, work_units, error=self.error)


def _utf8_size(value, maximum=None, *, error=RegistryError, label='string', check=None):
    count = 0
    for offset,char in enumerate(value):
        if check is not None and offset % 4096 == 0: check()
        cp = ord(char)
        if 0xD800 <= cp <= 0xDFFF:
            raise error('invalid surrogate in ' + label)
        count += 1 if cp < 128 else 2 if cp < 2048 else 3 if cp < 65536 else 4
        if maximum is not None and count > maximum:
            raise error(label + ' UTF8 byte limit')
    return count


class _Syntax(Exception):
    pass


class _Scanner:
    """Resource lexer; never constructs value strings or decoder trees."""
    def __init__(self, data, budget, mode, short_paths):
        self.data, self.i, self.budget, self.mode = data, 0, budget, mode
        self.short_paths = set(short_paths)
        self.nodes = self.text = self.depth = 0
        self.items = self.source_bytes = self.id_bytes = 0
        self.syntax = True
        self.containers = []
        budget.reserve_work(len(data), 'scan:JSON bytes')

    def node(self):
        if self.nodes >= MAX_JSON_NODES:
            self.budget.fail('JSON node limit before decoder')
        self.budget.reserve_work(64, 'scan:node')
        self.nodes += 1
        self.budget.counters['resource_nodes'] += 1

    def white(self):
        while self.i < len(self.data) and self.data[self.i] in b' \t\r\n':
            self.i += 1

    def string(self, key=False, path=()):
        self.i += 1
        size, chars = 0, [] if key else None
        maximum = SHORT_MAX_BYTES if key or path in self.short_paths else LONG_MAX_BYTES
        while self.i < len(self.data):
            if self.i % 4096 == 0: self.budget.check_deadline()
            c = self.data[self.i]
            self.i += 1
            if c == 34:
                self.text += size
                if path[-3:-1] == ('result', '*'):
                    if path[-1] == 'source': self.source_bytes = max(self.source_bytes, size)
                    if path[-1] == 'id': self.id_bytes = max(self.id_bytes, size)
                return ''.join(chars) if key else size
            if c == 92:
                if self.i >= len(self.data): raise _Syntax('unclosed escape')
                esc = self.data[self.i]; self.i += 1
                if esc == 117:
                    try:
                        cp = int(self.data[self.i:self.i + 4].decode('ascii'), 16)
                        if len(self.data[self.i:self.i + 4]) != 4: raise ValueError()
                    except (ValueError, UnicodeError): raise _Syntax('invalid unicode escape')
                    self.i += 4
                    if 0xD800 <= cp <= 0xDBFF:
                        if self.data[self.i:self.i + 2] != b'\\u': raise _Syntax('unpaired surrogate')
                        try: low = int(self.data[self.i + 2:self.i + 6].decode('ascii'), 16)
                        except (ValueError, UnicodeError): raise _Syntax('unpaired surrogate')
                        if not 0xDC00 <= low <= 0xDFFF: raise _Syntax('unpaired surrogate')
                        self.i += 6; cp = 0x10000 + ((cp - 0xD800) << 10) + low - 0xDC00
                    elif 0xDC00 <= cp <= 0xDFFF: raise _Syntax('unpaired surrogate')
                    char = chr(cp)
                elif esc in b'"\\/bfnrt':
                    char = {34: '"', 92: '\\', 47: '/', 98: '\b', 102: '\f', 110: '\n', 114: '\r', 116: '\t'}[esc]
                else: raise _Syntax('invalid escape')
            elif c < 32:
                raise _Syntax('unescaped control')
            elif c < 128:
                char = chr(c)
            else:
                n = 2 if 0xC2 <= c <= 0xDF else 3 if 0xE0 <= c <= 0xEF else 4 if 0xF0 <= c <= 0xF4 else 0
                if not n: raise _Syntax('invalid UTF8')
                try: char = self.data[self.i - 1:self.i - 1 + n].decode('utf-8')
                except UnicodeError: raise _Syntax('invalid UTF8')
                if len(char) != 1: raise _Syntax('invalid UTF8')
                self.i += n - 1
            size += _utf8_size(char, error=self.budget.error)
            if size > maximum:
                self.budget.fail(('key/short' if key else 'string/long') + ' UTF8 byte limit before decoder')
            if key:
                self.budget.reserve_work(len(char) + 4, 'scan:key buffer')
                chars.append(char)
        raise _Syntax('unclosed string')

    def value(self, depth=0, path=()):
        self.white()
        self.node()
        if self.i >= len(self.data): raise _Syntax('missing value')
        c = self.data[self.i]
        if c in (123, 91):
            depth += 1
            if depth > MAX_JSON_DEPTH: self.budget.fail('JSON depth limit before decoder')
            self.depth = max(self.depth, depth)
            is_object = c == 123; self.containers.append(c); self.i += 1; self.white()
            end = 125 if is_object else 93
            keys = set()
            if self.i < len(self.data) and self.data[self.i] == end:
                self.i += 1; self.containers.pop(); return
            while True:
                if is_object:
                    if self.i >= len(self.data) or self.data[self.i] != 34: raise _Syntax('object key')
                    self.node(); key = self.string(True)
                    if key in keys and self.mode == 'metadata': self.budget.fail('duplicate JSON key')
                    self.budget.reserve_work(64, 'scan:key storage'); keys.add(key)
                    self.white()
                    if self.data[self.i:self.i + 1] != b':': raise _Syntax('missing colon')
                    self.i += 1; self.value(depth, path + (key,))
                else:
                    if path[-2:] == ('resultList', 'result'): self.items += 1
                    self.value(depth, path + ('*',))
                self.white()
                if self.data[self.i:self.i + 1] == bytes([end]): self.i += 1; self.containers.pop(); return
                if self.data[self.i:self.i + 1] != b',': raise _Syntax('missing comma')
                self.i += 1; self.white()
        elif c == 34:
            self.string(False, path)
        else:
            if c not in b'-0123456789tfn': raise _Syntax('invalid JSON token')
            if c in b'tfn':
                literal={116:b'true',102:b'false',110:b'null'}[c]
                end=self.i+len(literal)
                if self.data[self.i:end]!=literal or (end<len(self.data) and self.data[end] not in b' \t\r\n,]}:'): raise _Syntax('invalid literal')
                self.i=end;return
            start = self.i
            while self.i < len(self.data) and self.data[self.i] not in b' \t\r\n,]}:':
                self.i += 1
                if self.i - start > MAX_NUMBER_BYTES: self.budget.fail('JSON numeric token byte limit')
            token = self.data[start:self.i]
            if token in (b'true', b'false', b'null'): return
            if not re.fullmatch(rb'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', token): raise _Syntax('invalid JSON token')
            if b'.' in token or b'e' in token.lower():
                if not math.isfinite(float(token)): raise _Syntax('nonfinite JSON number')

    def recovery_key(self, previous, containers):
        if containers and containers[-1] == 123 and previous != 58: return True
        j=self.i+1;escaped=False
        while j<len(self.data):
            self.budget.reserve_work(1,'scan:malformed key role lookahead')
            char=self.data[j];j+=1
            if escaped:escaped=False;continue
            if char==92:escaped=True;continue
            if char==34:
                while j<len(self.data) and (self.data[j] in b' \t\r\n' or self.data[j]>=128):
                    self.budget.reserve_work(1,'scan:key role whitespace');j+=1
                return self.data[j:j+1]==b':'
        return bool(containers and containers[-1]==123 and previous!=58)

    def wire_string(self,key):
        # Tolerant lexical recovery only: never forms a decoded string/key. Invalid
        # sequences contribute a conservative UTF8 bound; legacy syntax still decides.
        maximum=SHORT_MAX_BYTES if key else LONG_MAX_BYTES
        self.i+=1;size=0
        while self.i<len(self.data):
            if self.i%4096==0:self.budget.check_deadline()
            byte=self.data[self.i];self.i+=1
            if byte==34:break
            width=1
            if byte==92 and self.i<len(self.data):
                escape=self.data[self.i];self.i+=1
                if escape==117:
                    token=self.data[self.i:self.i+4]
                    if len(token)==4 and all(x in b'0123456789abcdefABCDEF' for x in token):
                        cp=int(token,16);self.i+=4
                        if 0xD800<=cp<=0xDBFF and self.data[self.i:self.i+2]==b'\\u':
                            low=self.data[self.i+2:self.i+6]
                            if len(low)==4 and all(x in b'0123456789abcdefABCDEF' for x in low) and 0xDC00<=int(low,16)<=0xDFFF:
                                self.i+=6;cp=0x10000+((cp-0xD800)<<10)+int(low,16)-0xDC00
                        width=4 if 0xD800<=cp<=0xDFFF or cp>=65536 else 1 if cp<128 else 2 if cp<2048 else 3
                    else:width=2
                elif escape not in b'"\\/bfnrt':width=2
            elif byte>=128:
                n=2 if 0xC2<=byte<=0xDF else 3 if 0xE0<=byte<=0xEF else 4 if 0xF0<=byte<=0xF4 else 0
                try:
                    char=self.data[self.i-1:self.i-1+n].decode('utf8') if n else ''
                    if len(char)!=1:raise UnicodeError()
                    self.i+=n-1;width=n
                except UnicodeError:width=4
            size+=width
            if size>maximum:self.budget.fail(('key/short' if key else 'string/long')+' UTF8 byte limit in malformed wire')
        self.text+=size

    def recover_wire(self):
        # Rescan from a known quote boundary, not midway through the string that
        # caused the syntax error. This closes invalid-UTF8/escape quote desync.
        self.budget.reserve_work(len(self.data),'scan:malformed wire recovery pass')
        self.i=0;self.nodes=0;self.text=0;self.depth=0
        self.items=self.source_bytes=self.id_bytes=0
        containers=[];previous=None
        while self.i<len(self.data):
            self.budget.check_deadline();byte=self.data[self.i]
            if byte==34:
                self.node();self.wire_string(self.recovery_key(previous,containers));previous=34
            elif byte in (91,123):
                self.node();containers.append(byte)
                if len(containers)>MAX_JSON_DEPTH:self.budget.fail('JSON depth limit in malformed wire')
                self.depth=max(self.depth,len(containers));previous=byte;self.i+=1
            elif byte in (93,125):
                if containers:containers.pop()
                previous=byte;self.i+=1
            elif byte in b' \t\r\n,:':
                if byte in (44,58):previous=byte
                self.i+=1
            else:
                self.node();start=self.i;number=byte in b'-0123456789';previous=byte
                while self.i<len(self.data) and self.data[self.i] not in b'{}[]\" \t\r\n,:':
                    if self.i%4096==0:self.budget.check_deadline()
                    self.i+=1
                    if number and self.i-start>MAX_NUMBER_BYTES:self.budget.fail('wire numeric token limit')

    def run(self):
        try:
            self.value(); self.white()
            if self.i != len(self.data): raise _Syntax('trailing JSON data')
        except _Syntax as error:
            self.syntax = False
            if self.mode == 'metadata': self.budget.fail('invalid UTF8/surrogate/JSON syntax: ' + str(error))
            self.recover_wire()
        return dict(input_bytes=len(self.data), nodes=self.nodes, decoded_utf8_bytes=self.text,
                    max_depth=self.depth, wire_result_items=self.items,
                    wire_max_source_bytes=self.source_bytes, wire_max_id_bytes=self.id_bytes,
                    syntax_valid=self.syntax)


def _scan_json_resources(data, *, budget, mode='metadata', short_paths=()):
    if type(data) is not bytes: budget.fail('JSON input must be bytes')
    return _Scanner(data, budget, mode, short_paths).run()


def _load_json(data, label, *, budget, mode='metadata', short_paths=(), stats_out=None):
    info = _scan_json_resources(data, budget=budget, mode=mode, short_paths=short_paths)
    budget.reserve_work(64 * info['nodes'] + 4 * info['decoded_utf8_bytes'] + 4 * len(data), 'decode:' + label)
    budget.counters['json_decode_calls'] += 1
    try:
        value = json.loads(data.decode('utf-8'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite')))
    except (ValueError, UnicodeError, RecursionError) as error:
        budget.fail('invalid ' + label + ': ' + str(error)[:160])
    budget.check_deadline()
    if stats_out is not None: stats_out.append(info)
    return value


def _object_stats(value, budget, depth=0, totals=None):
    if totals is None: totals = [0, 0]
    if totals[0] >= MAX_JSON_NODES: budget.fail('JSON node limit before encoder')
    budget.reserve_work(64, 'encode:node walk'); totals[0] += 1
    if isinstance(value, (dict, list)):
        depth += 1
        if depth > MAX_JSON_DEPTH: budget.fail('JSON depth before encoder')
        if isinstance(value, dict):
            for key, item in value.items():
                if type(key) is not str: budget.fail('JSON key type')
                budget.reserve_work(64, 'encode:key'); totals[0] += 1
                if totals[0] > MAX_JSON_NODES: budget.fail('JSON node limit before encoder')
                totals[1] += _utf8_size(key, SHORT_MAX_BYTES, error=budget.error, label='key',check=budget.check_deadline)
                _object_stats(item, budget, depth, totals)
        else:
            for item in value: _object_stats(item, budget, depth, totals)
    elif type(value) is str:
        totals[1] += _utf8_size(value, LONG_MAX_BYTES, error=budget.error,check=budget.check_deadline)
    elif value is None or type(value) is bool: pass
    elif type(value) is int:
        if value.bit_length() > 426 or len(str(value)) > MAX_NUMBER_BYTES: budget.fail('numeric token limit before encoder')
    elif type(value) is float:
        if not math.isfinite(value): budget.fail('nonfinite JSON before encoder')
    else: budget.fail('unsupported JSON value')
    return totals


def _encoder_reserve(value, budget):
    nodes, text = _object_stats(value, budget)
    amount = 5 * (6 * text + 256 * nodes + 1)
    budget.reserve_work(amount, 'encode:whole stream before first next')
    budget.counters['json_reserved_units'] += amount
    budget.counters['json_encode_passes'] += 1


class _JSONProxy:
    def __init__(self, delegate, budget): self.delegate, self.budget = delegate, budget
    def __getattr__(self, name): return getattr(self.delegate, name)
    def loads(self, data, *args, **kwargs):
        if type(data) is str:
            self.budget.reserve_work(4 * len(data), 'scan:decoded input encode')
            raw = data.encode('utf-8')
        else: raw = data
        info = _scan_json_resources(raw, budget=self.budget, mode='wire')
        self.budget.reserve_work(64 * info['nodes'] + 4 * info['decoded_utf8_bytes'] + 4 * len(raw), 'decode:old loads')
        self.budget.counters['json_decode_calls'] += 1
        return self.delegate.loads(data, *args, **kwargs)
    def dumps(self, value, *args, **kwargs):
        _encoder_reserve(value, self.budget)
        return self.delegate.dumps(value, *args, **kwargs)
    def JSONEncoder(self, *args, **kwargs):
        original = self.delegate.JSONEncoder(*args, **kwargs)
        budget = self.budget
        class Encoder:
            def iterencode(self, value, *a, **kw):
                _encoder_reserve(value, budget)
                yield from original.iterencode(value, *a, **kw)
        return Encoder()


class _HashlibProxy:
    def __init__(self, delegate, budget): self.delegate, self.budget = delegate, budget
    def __getattr__(self, name): return getattr(self.delegate, name)
    def sha256(self, data=b''):
        budget = self.budget
        budget.reserve_work(len(data), 'hash:constructor')
        budget.counters['hash_calls'] += 1; budget.counters['hash_input_bytes'] += len(data)
        original = self.delegate.sha256(data)
        class Hash:
            def update(self, value):
                budget.reserve_work(len(value), 'hash:update')
                budget.counters['hash_calls'] += 1; budget.counters['hash_input_bytes'] += len(value)
                return original.update(value)
            def hexdigest(self):
                budget.reserve_work(64, 'hash:final'); return original.hexdigest()
            def digest(self):
                budget.reserve_work(64, 'hash:final'); return original.digest()
        return Hash()


def canonical(value, budget, maximum=OUTPUT_MAX_BYTES):
    encoder = _JSONProxy(json, budget).JSONEncoder(ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
    count = 1
    for chunk in encoder.iterencode(value):
        size = _utf8_size(chunk, error=budget.error,check=budget.check_deadline)
        count += size
        if count > maximum: budget.fail('JSON output byte limit before buffer')
    budget.reserve_work(count, 'encode:bounded buffer')
    output = bytearray()
    for chunk in encoder.iterencode(value): output.extend(chunk.encode('utf-8'))
    output.extend(b'\n')
    result=bytes(output)
    budget.check_deadline()
    return result


def sha(data, budget):
    return _HashlibProxy(hashlib, budget).sha256(data).hexdigest()


def pin(name, data, budget): return dict(path=name, sha256=sha(data, budget), bytes=len(data))


def exact(value, keys, label, error=RegistryError):
    if type(value) is not dict or set(value) != set(keys): raise error(label + ' closed keys mismatch')
    return value


def short(value, label, *, nullable=False, nonblank=True, error=RegistryError):
    if value is None and nullable: return value
    if type(value) is not str or (nonblank and not value.strip()): raise error(label + ' must be nonblank string')
    _utf8_size(value, SHORT_MAX_BYTES, error=error, label=label)
    return value


def digest_text(value, label, error=RegistryError):
    if type(value) is not str or not re.fullmatch('[0-9a-f]{64}', value): raise error(label + ' SHA type/format')
    return value


def safe_path(value, error=RegistryError):
    if not isinstance(value, (str, Path)): raise error('path type')
    _utf8_size(str(value), SHORT_MAX_BYTES, error=error, label='path')
    path = Path(value)
    if not path.is_absolute(): path = Path.cwd() / path
    current = Path(path.anchor)
    for component in path.parts[1:]:
        current = current / component
        try:
            if stat.S_ISLNK(current.lstat().st_mode): raise error('symlink path forbidden')
        except FileNotFoundError: pass
    result=Path(os.path.abspath(str(path)))
    _utf8_size(str(result),SHORT_MAX_BYTES,error=error,label='absolute path')
    return result


def identity(path, relative, error=RegistryError):
    try: info = path.lstat()
    except OSError as exc: raise error('missing closure file: ' + relative) from exc
    if not stat.S_ISREG(info.st_mode): raise error('nonregular/symlink closure file: ' + relative)
    return dict(path=relative, dev=info.st_dev, ino=info.st_ino, mode=info.st_mode, size=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


def inventory(root, adapter, budget, native=os, attempt_limit=3000):
    root = safe_path(root, budget.error)
    try:
        if not stat.S_ISDIR(root.lstat().st_mode): budget.fail('capture root directory type')
    except OSError: budget.fail('missing capture directory')
    top = {'protocol.json', 'records.json', 'raw', 'capture.json'} if adapter != 'epmc' else {'protocol.json', 'records.json', 'raw', 'search-run.json', 'attempts.json'}
    files = []
    def scan(parent, allowed, cap, raw=False):
        names = set()
        with native.scandir(parent) as stream:
            for entry in stream:
                name = entry.name
                if (raw and adapter == 'epmc' and not re.fullmatch('attempt-[0-9]{6}\\.bin', name)) or (not (raw and adapter == 'epmc') and name not in allowed): budget.fail('unexpected inventory entry')
                if len(names) >= cap: budget.fail('inventory entry limit before storage')
                budget.reserve_work(64, 'inventory:entry'); budget.counters['inventory_entries'] += 1
                p = parent / name; mode = p.lstat().st_mode
                if name == 'raw' and not raw:
                    if not stat.S_ISDIR(mode): budget.fail('raw symlink/non-directory')
                elif not stat.S_ISREG(mode): budget.fail('nonregular/symlink inventory payload')
                names.add(name)
                if name != 'raw' or raw: files.append(p.relative_to(root).as_posix())
        return names
    found = scan(root, top, len(top))
    if found != top: budget.fail('missing capture closure entry')
    allowed = {'export.' + adapter} if adapter in ('csv', 'ris') else set()
    raw_names = scan(root / 'raw', allowed, 1 if adapter != 'epmc' else attempt_limit, True)
    if adapter != 'epmc' and raw_names != allowed: budget.fail('missing raw source')
    if len(files) > MAX_CAPTURE_FILES: budget.fail('capture file limit')
    return sorted(files)


class _Entry:
    def __init__(self, parent, name): self.name, self.path = name, str(parent / name)
    def stat(self, follow_symlinks=False): return Path(self.path).lstat()
    def is_symlink(self): return stat.S_ISLNK(self.stat().st_mode)
    def is_dir(self, follow_symlinks=False): return stat.S_ISDIR(self.stat().st_mode)
    def is_file(self, follow_symlinks=False): return stat.S_ISREG(self.stat().st_mode)


class _Entries:
    def __init__(self, entries): self.entries = entries
    def __enter__(self): return iter(self.entries)
    def __exit__(self, *args): pass
    def __iter__(self): return iter(self.entries)


class _ClosedOSProxy:
    def __init__(self, native_os, root, adapter, files, identities, budget):
        self.native, self.root, self.adapter, self.budget = native_os, Path(root), adapter, budget
        self.files = {v['path'] for v in files}
        self.identities = {v['path']: v for v in identities}
    def __getattr__(self, name): return getattr(self.native, name)
    def _check(self):
        names = inventory(self.root, self.adapter, self.budget, self.native)
        if set(names) != self.files: self.budget.fail('closed inventory membership mismatch')
        for name in names:
            if identity(self.root / name, name, self.budget.error) != self.identities[name]: self.budget.fail('inventory identity changed')
        return names
    def walk(self, top, *args, **kwargs):
        if safe_path(top, self.budget.error) != self.root: self.budget.fail('walk outside closure')
        names = self._check()
        yield str(self.root), ['raw'], [n for n in names if '/' not in n]
        yield str(self.root / 'raw'), [], [n.split('/')[1] for n in names if n.startswith('raw/')]
    def scandir(self, path):
        names = self._check(); p = safe_path(path, self.budget.error)
        if p == self.root: selected = [n for n in names if '/' not in n] + ['raw']
        elif p == self.root / 'raw': selected = [n.split('/')[1] for n in names if n.startswith('raw/')]
        else: self.budget.fail('scandir outside closed directory')
        return _Entries([_Entry(p, n) for n in selected])
