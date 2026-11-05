"""Source-only local ZIP lineage and explicit physical member readings.

No downloaded-registry fiction, network, author-code execution or scientific
classification. Inflation accounting belongs to one inventory invocation; each
selected physical reader retains its own independently frozen limits.
"""
import argparse
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
import time
import zipfile
import zlib

import attachment_readers
from bounded_zip import StrictZipReader, ZipIntegrityError
import content_inventory as inventory
import delimited_reader
import direct_pdf_reader
import xlsx_reader


READER = 'local-archive-members@1'
BACKEND = dict(reader='local_zip_reader', version='1.0', integrity_backend='zip-stream@1.0')
DEFAULT_LIMITS = dict(max_bytes=33554432, archive=inventory.DEFAULT_LIMITS,
                     inventory_wall_timeout_ms=30000, max_selected_members=8,
                     max_selected_declared_bytes=134217728, max_metadata_json_bytes=8388608,
                     max_selected_parse_json_bytes=33554432, max_raw_parse_json_bytes=67108864,
                     max_selected_channels=200000, max_channel_text_bytes=16777216)
HARD_LIMITS = dict(max_bytes=134217728, archive=inventory.HARD_LIMITS,
                  inventory_wall_timeout_ms=300000, max_selected_members=32,
                  max_selected_declared_bytes=536870912, max_metadata_json_bytes=33554432,
                  max_selected_parse_json_bytes=134217728, max_raw_parse_json_bytes=201326592,
                  max_selected_channels=1000000, max_channel_text_bytes=67108864)
_OPTIONS = dict(acquisition_method='user_supplied_local', declared_search_history=None,
                integrity_backend='zip-stream@1.0',
                archive_rule='expand ZIP containers; integrity-check Office packages as opaque document leaves',
                selection_rule='explicit root-relative member chain and expected leaf bytes before claim')
ERROR_STAGES = dict(source_unavailable='source', source_bytes_limit='source',
                    invalid_archive='inventory', inventory_limit='inventory',
                    inventory_timeout='inventory', metadata_limit='inventory',
                    selected_parse_limit='selected_output', selected_channel_limit='selected_output',
                    raw_output_limit='selected_output')
_SHA = re.compile(r'[0-9a-f]{64}\Z')


class LocalZipReadError(Exception):
    def __init__(self, code, stage=None):
        if code not in ERROR_STAGES or stage not in (None, ERROR_STAGES[code]):
            raise ValueError('Invalid local archive error')
        self.code, self.stage = code, ERROR_STAGES[code]
        super().__init__(code)


class LocalZipBindingError(ValueError):
    def __init__(self, code):
        if code not in ('source_identity_mismatch', 'selected_member_missing',
                        'selected_member_identity_mismatch', 'selected_member_format_mismatch'):
            raise ValueError('Invalid local archive binding error')
        self.code = code
        super().__init__(code)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _utf8(value):
    if isinstance(value, str):
        try:
            value.encode('utf-8', 'strict')
        except UnicodeError as exc:
            raise ValueError('Invalid UTF-8 string') from exc
    elif isinstance(value, dict):
        for key, item in value.items():
            _utf8(key)
            _utf8(item)
    elif isinstance(value, list):
        for item in value:
            _utf8(item)


def canonical_bytes(value):
    _utf8(value)
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


def reader_options(selected_members=None, *, snapshot=False):
    if snapshot:
        value = selected_members
        _require(isinstance(value, dict) and set(value) == set(_OPTIONS) | {'selected_members'},
                 'Complete local archive options required')
        _utf8(value)
        _require(canonical_bytes({k: value[k] for k in _OPTIONS}) == canonical_bytes(_OPTIONS),
                 'Local archive options differ')
        _require(isinstance(value['selected_members'], list), 'Selected members must be a list')
        return copy.deepcopy(value)
    _require(selected_members is None or isinstance(selected_members, list), 'Selected members must be a list')
    value = dict(copy.deepcopy(_OPTIONS), selected_members=copy.deepcopy(selected_members or []))
    _utf8(value)
    return value


def reader_limits(limits=None, *, snapshot=False):
    _require(limits is None or isinstance(limits, dict), 'Local archive limits must be an object')
    limits = limits or {}
    _require(not set(limits) - set(DEFAULT_LIMITS), 'Unknown local archive limit')
    if snapshot:
        _require(set(limits) == set(DEFAULT_LIMITS), 'Complete local archive limits required')
    value = copy.deepcopy(DEFAULT_LIMITS)
    value.update(copy.deepcopy(limits))
    for key in value:
        if key == 'archive':
            _require(isinstance(value[key], dict), 'Archive limits must be an object')
            if snapshot:
                _require(set(value[key]) == set(inventory.DEFAULT_LIMITS), 'Complete archive limits required')
            value[key] = inventory._limits(value[key])
        else:
            _require(type(value[key]) is int and 0 < value[key] <= HARD_LIMITS[key],
                     'Local archive limit outside hard bounds: ' + key)
    _require(value['max_metadata_json_bytes'] <= value['max_raw_parse_json_bytes'] and
             value['max_selected_parse_json_bytes'] <= value['max_raw_parse_json_bytes'],
             'Local archive output cross-limits differ')
    return value


def _pin(value):
    _require(isinstance(value, dict) and {'path', 'sha256', 'bytes'} <= set(value), 'Source pin required')
    _utf8(value)
    inventory._relative(value['path'])
    _require(isinstance(value['sha256'], str) and _SHA.fullmatch(value['sha256']) is not None,
             'Invalid source SHA')
    _require(type(value['bytes']) is int and value['bytes'] >= 0, 'Invalid source size')


def _leaf_config(request, pdf_allowed):
    fmt, opts, limits = request['format'], request['options'], request['limits']
    ids = dict(docx='docx-strict-wrapper@1', csv='delimited@1.0', tsv='delimited@1.0',
               xlsx='xlsx@1.0', txt='utf8-lines@1', xml='jats-physical@1')
    if pdf_allowed:
        ids['pdf'] = 'pdf-layout-lines@1'
    _require(isinstance(fmt, str) and fmt in ids and request['format_reader'] == ids[fmt], 'Unsupported selected member reader')
    # These two direct-reader contracts live in file_readings; duplicating only
    # their fixed data avoids importing that controller back into its helper.
    if fmt == 'pdf':
        direct_pdf_reader.reader_options(opts, snapshot=True)
        direct_pdf_reader.reader_limits(limits, snapshot=True)
        return
    if fmt == 'txt':
        expected = dict(encoding='utf-8-sig', whitespace='verbatim', line_breaks='LF_CRLF_CR',
                        byte_offsets='zero_based_end_exclusive_original')
        hard = dict(max_bytes=134217728, max_lines=1000000, max_line_bytes=16777216)
    elif fmt == 'xml':
        expected = dict(encoding='utf-8-sig', external_doctype='record_only_no_resolution',
                        internal_subset='reject', custom_entities='reject', parameter_entity_parsing='never',
                        xinclude='inert_physical_node',
                        text_rules='XML-normalized decoded element text; descendant text in document order')
        hard = dict(max_bytes=134217728, max_nodes=2000000, max_depth=512,
                    max_attributes=4000000, max_text_bytes=134217728, max_events=5000000)
    elif fmt in ('csv', 'tsv'):
        _require(canonical_bytes(opts) == canonical_bytes(delimited_reader.reader_options(fmt, opts)),
                 'Complete selected delimited options required')
        delimited_reader.reader_limits(limits, snapshot=True)
        return
    elif fmt == 'xlsx':
        xlsx_reader.reader_options(opts, snapshot=True)
        xlsx_reader.reader_limits(limits, snapshot=True)
        return
    else:
        expected = dict(external_relationships='record_only', word_pages='not_rendered',
                        scope='legacy_direct_physical_body')
        _require(isinstance(limits, dict) and set(limits) == {'max_bytes', 'office', 'attachment'},
                 'Complete selected DOCX limits required')
        _require(type(limits['max_bytes']) is int and 0 < limits['max_bytes'] <= 134217728,
                 'Selected DOCX source limit differs')
        _require(isinstance(limits['office'], dict) and set(limits['office']) == set(inventory.DEFAULT_LIMITS),
                 'Complete selected Office limits required')
        _require(isinstance(limits['attachment'], dict) and
                 set(limits['attachment']) == set(attachment_readers.DEFAULT_LIMITS),
                 'Complete selected attachment limits required')
        inventory._limits(limits['office'])
        attachment_readers._limits(limits['attachment'])
        _require(canonical_bytes(opts) == canonical_bytes(expected), 'Selected DOCX options differ')
        return
    _require(canonical_bytes(opts) == canonical_bytes(expected), 'Selected reader options differ')
    _require(isinstance(limits, dict) and set(limits) == set(hard) and
             all(type(v) is int and 0 < v <= hard[k] for k, v in limits.items()),
             'Selected reader limits differ')


def _raw(options, limits):
    return dict(format='zip', format_reader=READER, status='partial', complete=False,
                options=copy.deepcopy(options), limits=copy.deepcopy(limits), backend=dict(BACKEND),
                root_source=None, inventory_complete=False, usage=None, nodes=[], selected_documents=[],
                scope=[], warnings=[], error=None, review=dict(status='unreviewed', human_reviewed=False),
                scientific_classification='not_performed')


def _error(options, limits, code):
    value = _raw(options, limits)
    value.update(status='read_error', error=dict(code=code, stage=ERROR_STAGES[code]))
    _require(len(canonical_bytes(value)) <= limits['max_raw_parse_json_bytes'], 'Root error exceeds raw cap')
    return value


def validate_selections(options, limits, *, pdf_allowed=False):
    options = reader_options(options, snapshot=True)
    limits = reader_limits(limits, snapshot=True)
    selected = options['selected_members']
    _require(len(selected) <= limits['max_selected_members'], 'Too many selected members')
    chains = []
    total = 0
    for item in selected:
        _require(isinstance(item, dict) and set(item) ==
                 {'member_chain', 'sha256', 'bytes', 'format', 'format_reader', 'options', 'limits'},
                 'Selected member schema differs')
        _utf8(item)
        chain = item['member_chain']
        _require(isinstance(chain, list) and 0 < len(chain) <= limits['archive']['max_depth'],
                 'Invalid selected member chain')
        for name in chain:
            inventory._relative(name)
        _require(isinstance(item['sha256'], str) and _SHA.fullmatch(item['sha256']) is not None,
                 'Invalid selected member SHA')
        _leaf_config(item, pdf_allowed)
        _require(type(item['bytes']) is int and 0 <= item['bytes'] <=
                 min(limits['archive']['max_member_bytes'], item['limits']['max_bytes']),
                 'Selected member size outside reader limits')
        total += item['bytes']
        chains.append(tuple(chain))
    _require(chains == sorted(chains) and len(chains) == len(set(chains)), 'Selected member order/duplicates differ')
    _require(total <= limits['max_selected_declared_bytes'], 'Selected member declared-byte budget exceeded')
    # Compare the full retained envelope under this exact frozen configuration.
    for code in ERROR_STAGES:
        _error(options, limits, code)
    return selected


class _Budget:
    def __init__(self, limits):
        self.limits = limits['archive']
        self.deadline = time.monotonic() + limits['inventory_wall_timeout_ms'] / 1000
        self.files_checked = 0
        self.bytes_checked = 0

    def check(self):
        if time.monotonic() >= self.deadline:
            raise LocalZipReadError('inventory_timeout')

    def admit(self, size):
        self.check()
        if (size > self.limits['max_member_bytes'] or
                self.files_checked + 1 > self.limits['max_files'] or
                self.bytes_checked + size > self.limits['max_total_bytes']):
            raise LocalZipReadError('inventory_limit')

    def charge(self, size):
        self.admit(size)
        self.files_checked += 1
        self.bytes_checked += size


class _CheckedIO(io.BytesIO):
    def __init__(self, body, budget):
        super().__init__(body)
        self.budget = budget

    def read(self, size=-1):
        self.budget.check()
        value = super().read(size)
        self.budget.check()
        return value

    def seek(self, *args):
        self.budget.check()
        return super().seek(*args)


def _preflight_central(fp, *, file_bytes, remaining_files, budget):
    """Count real classic central records before ZipFile allocates ZipInfo."""
    budget.check()
    tail_size = min(file_bytes, 65557)
    fp.seek(file_bytes - tail_size)
    tail = fp.read(tail_size)
    position = len(tail)
    while True:
        position = tail.rfind(b'PK\x05\x06', 0, position)
        if position < 0:
            raise LocalZipReadError('invalid_archive')
        if position + 22 <= len(tail):
            end = struct.unpack_from('<4s4H2IH', tail, position)
            if position + 22 + end[-1] == len(tail):
                break
    # ZipFile uses the last signature, even if its declared comment does not
    # reach EOF. Admit only an unambiguous end record shared by both parsers.
    if position != tail.rfind(b'PK\x05\x06'):
        raise LocalZipReadError('invalid_archive')
    eocd = file_bytes - tail_size + position
    _, disk, first_disk, disk_count, claimed, size, offset, _ = end
    if (disk or first_disk or disk_count != claimed or claimed == 65535 or
            size == 0xffffffff or offset == 0xffffffff):
        raise LocalZipReadError('invalid_archive')
    if eocd >= 20:
        fp.seek(eocd - 20)
        if fp.read(4) == b'PK\x06\x07':
            raise LocalZipReadError('invalid_archive')
    concat = eocd - size - offset
    start = offset + concat
    if concat < 0 or start < 0 or start + size != eocd:
        raise LocalZipReadError('invalid_archive')
    count, current = 0, start
    while current < eocd:
        budget.check()
        if current + 46 > eocd:
            raise LocalZipReadError('invalid_archive')
        fp.seek(current)
        fixed = fp.read(46)
        if len(fixed) != 46:
            raise LocalZipReadError('invalid_archive')
        record = struct.unpack('<4s6H3I5H2I', fixed)
        if (record[0] != b'PK\x01\x02' or record[2] > 20 or record[13] != 0 or
                0xffffffff in (record[8], record[9], record[16])):
            raise LocalZipReadError('invalid_archive')
        count += 1
        if count > remaining_files:
            raise LocalZipReadError('inventory_limit')
        nlen, xlen, clen = record[10:13]
        finish = current + 46 + nlen + xlen + clen
        if finish > eocd:
            raise LocalZipReadError('invalid_archive')
        fp.seek(current + 46 + nlen)
        extra_end = current + 46 + nlen + xlen
        while fp.tell() < extra_end:
            budget.check()
            if fp.tell() + 4 > extra_end:
                raise LocalZipReadError('invalid_archive')
            kind, length = struct.unpack('<HH', fp.read(4))
            if kind == 1 or fp.tell() + length > extra_end:
                raise LocalZipReadError('invalid_archive')
            fp.seek(length, 1)
        current = finish
    if current != eocd or count != claimed:
        raise LocalZipReadError('invalid_archive')
    return dict(actual_count=count, central_start=start, central_bytes=size)


def _detect_format(body, name, *, remaining_files, budget):
    budget.check()
    try:
        if body.startswith(b'PK'):
            _preflight_central(_CheckedIO(body, budget), file_bytes=len(body),
                               remaining_files=remaining_files, budget=budget)
        fmt = inventory._format(body, name)
        if fmt == 'unsupported' and Path(name or '').suffix.lower() == '.xml':
            try:
                body.decode('utf-8-sig', 'strict')
            except UnicodeError:
                pass  # Unsupported leaf bytes do not make their ZIP corrupt.
            else:
                fmt = 'xml'
    except (zipfile.BadZipFile, zipfile.LargeZipFile, UnicodeError) as exc:
        raise LocalZipReadError('invalid_archive') from exc
    budget.check()
    return fmt


def _signature(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns)


def _source(path, pin, limits, budget):
    """No-follow regular source, bounded streaming hash, identity before/after."""
    try:
        before = os.lstat(path)
        if not stat.S_ISREG(before.st_mode):
            raise LocalZipReadError('source_unavailable')
        if before.st_size > limits['max_bytes']:
            raise LocalZipReadError('source_bytes_limit')
        fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
        with os.fdopen(fd, 'rb') as stream:
            opened = os.fstat(stream.fileno())
            if _signature(opened) != _signature(before):
                raise LocalZipBindingError('source_identity_mismatch')
            pieces, size, digest = [], 0, hashlib.sha256()
            while True:
                budget.check()
                part = stream.read(min(65536, limits['max_bytes'] - size + 1))
                budget.check()
                if not part:
                    break
                size += len(part)
                if size > limits['max_bytes']:
                    raise LocalZipReadError('source_bytes_limit')
                digest.update(part)
                pieces.append(part)
            after = os.fstat(stream.fileno())
        if (_signature(before) != _signature(after) or _signature(os.lstat(path)) != _signature(before) or
                size != pin['bytes'] or digest.hexdigest() != pin['sha256']):
            raise LocalZipBindingError('source_identity_mismatch')
        return b''.join(pieces), _signature(before)
    except OSError as exc:
        raise LocalZipReadError('source_unavailable') from exc


def inspect_archive(path, limits, source_pin):
    limits = reader_limits(limits, snapshot=True)
    _pin(source_pin)
    budget = _Budget(limits)
    body, identity = _source(path, source_pin, limits, budget)
    budget.charge(len(body))
    nodes, payloads, node_bytes = [], {}, 2

    def visit(data, name, parent, chain, directory=False):
        nonlocal node_bytes
        budget.check()
        depth = len(chain)
        if depth > budget.limits['max_depth']:
            raise LocalZipReadError('inventory_limit')
        fmt = 'directory' if directory else _detect_format(
            data, name, remaining_files=budget.limits['max_files'] - budget.files_checked, budget=budget)
        if parent is None and fmt != 'zip':
            raise LocalZipReadError('invalid_archive')
        digest = hashlib.sha256(data).hexdigest()
        node_id = 'N' + format(len(nodes) + 1, '05d')
        object_path = None if directory else 'objects/' + digest + '.' + (
            fmt if fmt in ('zip', 'docx', 'xlsx', 'pdf', 'csv', 'tsv', 'txt', 'xml') else 'bin')
        node = dict(node_id=node_id, parent_id=parent, member_name=name if parent else None,
                    member_chain=list(chain), depth=depth, format=fmt, sha256=digest, bytes=len(data),
                    object_path=object_path, status='directory' if directory else 'container' if fmt == 'zip'
                    else 'unsupported' if fmt in ('unsupported', 'doc', 'xls') else 'leaf_unread')
        node_bytes += len(canonical_bytes(node)) + (1 if nodes else 0)
        if node_bytes > limits['max_metadata_json_bytes']:
            raise LocalZipReadError('metadata_limit')
        nodes.append(node)
        if not directory:
            payloads[node_id] = data
        if fmt in ('zip', 'docx', 'xlsx'):
            _preflight_central(_CheckedIO(data, budget), file_bytes=len(data),
                               remaining_files=budget.limits['max_files'] - budget.files_checked, budget=budget)
            # Only archive operations are translated here; selected reader calls
            # occur later, outside this boundary, so critical failures propagate.
            try:
                with zipfile.ZipFile(_CheckedIO(data, budget)) as archive:
                    for entry in archive.infolist():
                        if (entry.file_size > budget.limits['max_member_bytes'] or entry.file_size >
                                max(1, entry.compress_size) * budget.limits['max_ratio']):
                            raise LocalZipReadError('inventory_limit')
                    entries = inventory._entries(archive, budget.limits)
                    strict = StrictZipReader(archive, entries, dict(budget.limits))
                    for entry in entries:
                        budget.admit(entry.file_size)
                        strict.limits['max_total_bytes'] = (strict.bytes_checked +
                            budget.limits['max_total_bytes'] - budget.bytes_checked)
                        strict.limits['max_files'] = (strict.files_checked +
                            budget.limits['max_files'] - budget.files_checked)
                        child = strict.read_member(entry)
                        budget.charge(len(child))
                        budget.check()
                        if fmt == 'zip':
                            visit(child, entry.orig_filename, node_id, chain + [entry.orig_filename], entry.is_dir())
            except (zipfile.BadZipFile, zipfile.LargeZipFile, ZipIntegrityError, zlib.error, EOFError, ValueError) as exc:
                raise LocalZipReadError('invalid_archive') from exc
        budget.check()

    visit(body, None, None, [])
    _, after_identity = _source(path, source_pin, limits, budget)
    if identity != after_identity:
        raise LocalZipBindingError('source_identity_mismatch')
    budget.check()
    return dict(root_source=dict(sha256=source_pin['sha256'], bytes=source_pin['bytes']),
                limits=limits, usage=dict(files_checked=budget.files_checked, bytes_checked=budget.bytes_checked),
                nodes=nodes, inventory_complete=True, _payloads=payloads)


def physical_channels(parsed):
    """Known selected formats only; never recurse through arbitrary strings."""
    fmt = parsed['format']
    if fmt == 'pdf' and parsed.get('status') in ('read', 'partial'):
        return [(dict(kind='pdf_page_line', physical_page=page['physical_page'],
                      line_number=line['line_number']), line['text'])
                for page in parsed['pages'] for line in page['lines']]
    if fmt == 'txt':
        return [(v['locator'], v['text']) for v in parsed.get('lines', [])]
    if fmt == 'xml':
        return [(v['locator'], v['text']) for v in parsed.get('channels', [])]
    if fmt in ('csv', 'tsv'):
        return [(c['locator'], c['text']) for r in parsed.get('records', []) for c in r['cells']]
    if fmt == 'xlsx':
        return [(c['locator'], c['text']) for s in parsed.get('sheets', []) for r in s['rows']
                for c in r['cells'] if isinstance(c.get('text'), str)]
    if fmt == 'docx':
        return ([(v['locator'], v['text']) for v in parsed.get('blocks', []) if v['kind'] == 'paragraph'] +
                [(c['locator'], c['text']) for t in parsed.get('tables', []) for r in t['rows'] for c in r['cells']])
    return []


def _selected_metadata(node, request, index, source_pin):
    leaf_pin = dict(path='inputs/L' + format(index, '05d') + '.' + request['format'],
                    sha256=request['sha256'], bytes=request['bytes'])
    for field in ('source_role', 'source_version'):
        if field in source_pin:
            leaf_pin[field] = source_pin[field]
    leaf_plan = dict(source_pin=leaf_pin, **{k: copy.deepcopy(request[k]) for k in
                     ('format', 'format_reader', 'options', 'limits')})
    return dict(node_id=node['node_id'], member_chain=list(request['member_chain']),
                source=dict(sha256=node['sha256'], bytes=node['bytes']), reader_plan=leaf_plan)


def read_zip(path, options, limits, source_pin, *, leaf_reader):
    options = reader_options(options, snapshot=True)
    limits = reader_limits(limits, snapshot=True)
    selected = validate_selections(options, limits, pdf_allowed=True)
    _pin(source_pin)
    try:
        info = inspect_archive(path, limits, source_pin)
        by_chain = {tuple(n['member_chain']): n for n in info['nodes']}
        # Verify every selected occurrence before invoking even the first reader.
        for request in selected:
            node = by_chain.get(tuple(request['member_chain']))
            if node is None:
                raise LocalZipBindingError('selected_member_missing')
            if (node['sha256'], node['bytes']) != (request['sha256'], request['bytes']):
                raise LocalZipBindingError('selected_member_identity_mismatch')
            if node['format'] != request['format']:
                raise LocalZipBindingError('selected_member_format_mismatch')
        value = _raw(options, limits)
        value.update({k: info[k] for k in ('root_source', 'inventory_complete', 'usage', 'nodes')})
        chosen = {by_chain[tuple(r['member_chain'])]['node_id'] for r in selected}
        known_gaps = [dict(code='unsupported_leaf' if n['status'] == 'unsupported' else 'unselected_leaf',
                          node_id=n['node_id']) for n in info['nodes']
                      if n['status'] not in ('container', 'directory') and n['node_id'] not in chosen]
        scope = (['complete bounded root archive integrity and explicitly selected physical member readings; no target search, OCR upgrade or scientific completeness claim']
                 if selected else ['complete bounded root archive integrity; inventory only; no member text reading or target search'])
        # All these metadata bytes are already known. Use the shortest possible
        # successful selected-reader outcome; incomplete readers may later add
        # warnings and must pass the exact final cap again. No false rejection
        # at the exact completed-metadata threshold for a complete reading.
        metadata = dict(value, status='read' if selected and not known_gaps else 'partial',
                        complete=bool(selected and not known_gaps), warnings=known_gaps, scope=scope,
                        selected_documents=[])
        if len(canonical_bytes(metadata)) > limits['max_metadata_json_bytes']:
            raise LocalZipReadError('metadata_limit')
        planned = []
        for index, request in enumerate(selected, 1):
            node = by_chain[tuple(request['member_chain'])]
            candidate = planned + [_selected_metadata(node, request, index, source_pin)]
            metadata['selected_documents'] = candidate
            if len(canonical_bytes(metadata)) > limits['max_metadata_json_bytes']:
                raise LocalZipReadError('metadata_limit')
            planned = candidate
        selected_bytes, channel_count, text_bytes = 0, 0, 0
        for index, request in enumerate(selected, 1):
            node = by_chain[tuple(request['member_chain'])]
            parsed = leaf_reader(info['_payloads'][node['node_id']], copy.deepcopy(request), index)
            selected_bytes += len(canonical_bytes(parsed))
            if selected_bytes > limits['max_selected_parse_json_bytes']:
                raise LocalZipReadError('selected_parse_limit')
            for locator, text in physical_channels(parsed):
                _require(isinstance(locator, dict) and all(isinstance(k, str) and
                         (isinstance(v, str) or type(v) is int) for k, v in locator.items()),
                         'Invalid physical leaf locator')
                channel_count += 1
                text_bytes += len(text.encode('utf-8', 'strict'))
                if channel_count > limits['max_selected_channels'] or text_bytes > limits['max_channel_text_bytes']:
                    raise LocalZipReadError('selected_channel_limit')
            value['selected_documents'].append(dict(planned[index - 1], raw_parse=parsed))
        documents = {v['node_id']: v for v in value['selected_documents']}
        for node in value['nodes']:
            if node['status'] in ('container', 'directory'):
                continue
            doc = documents.get(node['node_id'])
            code = ('unsupported_leaf' if node['status'] == 'unsupported' else 'unselected_leaf' if doc is None else
                    'selected_leaf_incomplete' if not (doc['raw_parse'].get('status') == 'read' and
                    doc['raw_parse'].get('complete') is True) else None)
            if code:
                value['warnings'].append(dict(code=code, node_id=node['node_id']))
        value['scope'] = (['complete bounded root archive integrity and explicitly selected physical member readings; no target search, OCR upgrade or scientific completeness claim']
                          if selected else ['complete bounded root archive integrity; inventory only; no member text reading or target search'])
        if selected and not value['warnings']:
            value.update(status='read', complete=True)
        metadata = dict(value, selected_documents=[{k: v for k, v in d.items() if k != 'raw_parse'}
                                                  for d in value['selected_documents']])
        if len(canonical_bytes(metadata)) > limits['max_metadata_json_bytes']:
            raise LocalZipReadError('metadata_limit')
        if len(canonical_bytes(value)) > limits['max_raw_parse_json_bytes']:
            raise LocalZipReadError('raw_output_limit')
        return value
    except LocalZipReadError as exc:
        return _error(options, limits, exc.code)


def _manifest(info):
    return dict(schema_version='local-archive/1', acquisition_method='user_supplied_local',
                declared_search_history=None, source=dict(path='source/root.zip', **info['root_source']),
                limits=info['limits'], usage=info['usage'], nodes=info['nodes'], inventory_complete=True,
                scientific_contents_parsed=False, human_reviewed=False, analysis_ready=False)


def inventory_local_zip(path, source_pin, out, *, limits=None):
    limits = reader_limits(limits)
    info = inspect_archive(path, limits, source_pin)
    value = _manifest(info)
    encoded = canonical_bytes(value)
    if len(encoded) > limits['max_metadata_json_bytes']:
        raise LocalZipReadError('metadata_limit')
    out = Path(out).absolute()
    if os.path.lexists(out):
        raise ValueError('Output directory already exists')
    original = Path(path).resolve()
    _require(original not in out.parents and out != original and out != original.parent,
             'Output must be separate from source')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.local-archive-', dir=out.parent) as temporary:
        folder = Path(temporary) / 'inventory'
        (folder / 'source').mkdir(parents=True)
        (folder / 'objects').mkdir()
        (folder / 'source/root.zip').write_bytes(info['_payloads']['N00001'])
        for node in info['nodes']:
            if node['object_path']:
                target = folder / node['object_path']
                if not target.exists():
                    target.write_bytes(info['_payloads'][node['node_id']])
        (folder / 'local-archive.json').write_bytes(encoded)
        validate_local_zip_inventory(folder / 'local-archive.json')
        inventory._publish(folder, out)
    return out / 'local-archive.json'


def _json_input(path):
    path = inventory._input(path)
    with path.open('rb') as stream:
        raw = stream.read(HARD_LIMITS['max_metadata_json_bytes'] + 1)
    _require(len(raw) <= HARD_LIMITS['max_metadata_json_bytes'], 'Archive manifest exceeds hard metadata limit')
    depth, quoted, escaped = 0, False, False
    for byte in raw:
        if quoted:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                quoted = False
        elif byte == 34:
            quoted = True
        elif byte in (123, 91):
            depth += 1
            _require(depth <= 64, 'Archive manifest nesting too deep')
        elif byte in (125, 93):
            depth -= 1
    def pairs(items):
        value = {}
        for key, item in items:
            _require(key not in value, 'Duplicate manifest key')
            value[key] = item
        return value
    def constant(value):
        raise ValueError('Nonfinite manifest constant')
    try:
        value = json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=pairs, parse_constant=constant)
    except UnicodeError as exc:
        raise ValueError('Invalid manifest UTF-8') from exc
    _require(canonical_bytes(value) == raw, 'Archive manifest must be canonical')
    return path, raw, value


def validate_local_zip_inventory(path, *, expected_manifest_sha256=None):
    path = Path(path)
    if path.is_dir():
        path = path / 'local-archive.json'
    path, raw, value = _json_input(path)
    _require(path.name == 'local-archive.json' and isinstance(value, dict), 'Local archive manifest required')
    if expected_manifest_sha256 is not None:
        _require(isinstance(expected_manifest_sha256, str) and _SHA.fullmatch(expected_manifest_sha256) and
                 hashlib.sha256(raw).hexdigest() == expected_manifest_sha256, 'Manifest external SHA mismatch')
    expected_keys = {'schema_version', 'acquisition_method', 'declared_search_history', 'source', 'limits',
                     'usage', 'nodes', 'inventory_complete', 'scientific_contents_parsed', 'human_reviewed', 'analysis_ready'}
    _require(set(value) == expected_keys, 'Local archive manifest schema differs')
    limits = reader_limits(value['limits'], snapshot=True)
    _require(len(raw) <= limits['max_metadata_json_bytes'], 'Manifest exceeds saved metadata cap')
    source = value['source']
    _pin(source)
    _require(set(source) == {'path', 'sha256', 'bytes'} and source['path'] == 'source/root.zip',
             'Local archive source path differs')
    info = inspect_archive(inventory._file(path.parent, source['path']), limits, source)
    expected = _manifest(info)
    _require(raw == canonical_bytes(expected), 'Local archive graph/metadata replay differs')
    files = {'local-archive.json', 'source/root.zip'} | {n['object_path'] for n in info['nodes'] if n['object_path']}
    directories = {'source', 'objects'}
    seen = set()
    for item in path.parent.rglob('*'):
        relative = item.relative_to(path.parent).as_posix()
        _require(not item.is_symlink(), 'Symlink archive package entry')
        if item.is_dir():
            _require(relative in directories, 'Extra archive package directory')
        else:
            _require(item.is_file() and relative in files, 'Extra/special archive package entry')
            seen.add(relative)
    _require(seen == files, 'Missing archive package member')
    for node in info['nodes']:
        if node['object_path']:
            target = inventory._file(path.parent, node['object_path'])
            _require(target.stat().st_size == node['bytes'] and
                     hashlib.sha256(target.read_bytes()).hexdigest() == node['sha256'], 'Archive object identity differs')
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('inventory')
    create.add_argument('source')
    create.add_argument('--source-pin', required=True, help='JSON pin file supplied by the controller')
    create.add_argument('--out', required=True)
    create.add_argument('--limits', help='JSON limit overrides')
    check = commands.add_parser('validate')
    check.add_argument('path')
    check.add_argument('--expected-sha256')
    args = parser.parse_args(argv)
    try:
        if args.command == 'inventory':
            with open(args.source_pin, encoding='utf-8') as stream:
                source_pin = json.load(stream)
            limits = None
            if args.limits:
                with open(args.limits, encoding='utf-8') as stream:
                    limits = json.load(stream)
            result = inventory_local_zip(args.source, source_pin, args.out, limits=limits)
            raw = result.read_bytes()
            print(json.dumps(dict(path=str(result), sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))))
        else:
            value = validate_local_zip_inventory(args.path, expected_manifest_sha256=args.expected_sha256)
            print(json.dumps(dict(validated=True, inventory_complete=True, nodes=len(value['nodes']), analysis_ready=False)))
    except (ValueError, LocalZipReadError, OSError) as exc:
        print(json.dumps(dict(validated=False, error=str(exc))))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
