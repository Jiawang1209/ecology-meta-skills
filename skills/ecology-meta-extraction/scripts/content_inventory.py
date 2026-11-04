"""Bounded offline supplement inventory, with source-archive replay verification.

The entire run fails closed on unsafe/corrupt input or an exceeded limit. Ordinary
ZIPs are expanded to hash-named objects; Office packages remain document leaves.
Their internal entries are integrity/safety checked, never exposed as data tables.
This module does not parse scientific text, execute files, or access the network.
"""

import ctypes
import errno
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import stat
import sys
import tempfile
import zipfile
import zlib

from extraction import digest, load
import supplement_registry
from bounded_zip import StrictZipReader


DEFAULT_LIMITS = dict(max_member_bytes=32*1024*1024, max_total_bytes=128*1024*1024,
                      max_files=200, max_depth=3, max_ratio=200)
# Limits may be explicitly raised, but manifests cannot request unbounded replay.
HARD_LIMITS = dict(max_member_bytes=128*1024*1024, max_total_bytes=512*1024*1024,
                   max_files=10000, max_depth=16, max_ratio=10000)


INTEGRITY_BACKEND = 'zip-stream@1.0'


def _version(value):
    if not isinstance(value, str) or value not in ('1.0', '1.1'):
        raise ValueError('content_version must be 1.0 or 1.1')
    return value


def _limits(overrides):
    if set(overrides) - set(DEFAULT_LIMITS):
        raise ValueError('Unknown inventory limit')
    result = dict(DEFAULT_LIMITS, **overrides)
    for key, value in result.items():
        minimum = 0 if key == 'max_depth' else 1
        if type(value) is not int or not minimum <= value <= HARD_LIMITS[key]:
            raise ValueError(key+' must be an integer from '+str(minimum)+' to '+str(HARD_LIMITS[key]))
    return result


def _relative(name, directory=False):
    """Accept one unambiguous portable relative path, never a Windows path."""
    if not isinstance(name, str) or not name or '\x00' in name or '\\' in name:
        raise ValueError('Unsafe relative/member path: '+repr(name))
    value = name[:-1] if directory and name.endswith('/') else name
    if (not value or PurePosixPath(value).is_absolute() or PureWindowsPath(value).drive
            or any(part in ('', '.', '..') for part in value.split('/'))):
        raise ValueError('Unsafe relative/member path: '+repr(name))
    return value


def _file(base, relative):
    relative = _relative(relative)
    target = base
    for part in relative.split('/'):
        target = target / part
        if target.is_symlink():
            raise ValueError('Symlink source/materialized path is forbidden: '+relative)
    if not target.is_file():
        raise ValueError('Missing regular source/materialized file: '+relative)
    return target


def _input(path):
    path = Path(path).absolute()
    # Canonicalize the caller-selected base (macOS /var itself is a symlink),
    # while rejecting a symlink at the actual source file and every asset path.
    if path.is_symlink():
        raise ValueError('Symlink input file is forbidden')
    return _file(path.parent.resolve(), path.name)


class _Budget:
    def __init__(self, limits):
        self.limits = limits
        self.files_checked = 0
        self.bytes_checked = 0

    def charge(self, size):
        if size > self.limits['max_member_bytes']:
            raise ValueError('Single file exceeds max_member_bytes')
        self.files_checked += 1
        self.bytes_checked += size
        if self.files_checked > self.limits['max_files']:
            raise ValueError('Inventory exceeds max_files (including directories and Office internals)')
        if self.bytes_checked > self.limits['max_total_bytes']:
            raise ValueError('Inventory exceeds max_total_bytes (including containers and Office internals)')

    def usage(self):
        return dict(files_checked=self.files_checked, bytes_checked=self.bytes_checked)


def _entries(archive, limits):
    """Validate the whole directory before any member is decompressed."""
    entries = archive.infolist()
    if len(entries) > limits['max_files']:
        raise ValueError('Archive directory exceeds max_files')
    seen = set()
    for entry in entries:
        name = _relative(entry.orig_filename, entry.is_dir())
        if name in seen:
            raise ValueError('Duplicate archive member path: '+name)
        seen.add(name)
        mode = entry.external_attr >> 16
        kind = stat.S_IFMT(mode)
        if kind not in (0, stat.S_IFREG, stat.S_IFDIR) or (kind == stat.S_IFDIR and not entry.is_dir()):
            raise ValueError('Symlink or special archive member is forbidden: '+name)
        if entry.flag_bits & 1:
            raise ValueError('Encrypted archive member is forbidden: '+name)
        if entry.file_size > limits['max_member_bytes']:
            raise ValueError('Archive member exceeds max_member_bytes: '+name)
        if entry.file_size > max(1, entry.compress_size) * limits['max_ratio']:
            raise ValueError('Archive member exceeds max_ratio: '+name)
        if entry.is_dir() and entry.file_size:
            raise ValueError('Directory member contains unexpected data: '+name)
    return entries


def _read_member(archive, entry, budget):
    budget.charge(entry.file_size)
    # ZipFile.open checks local headers and read() checks CRC at EOF. The extra
    # byte plus the declared-size comparison prevent accepting partial payloads.
    with archive.open(entry) as stream:
        body = stream.read(budget.limits['max_member_bytes'] + 1)
    if len(body) != entry.file_size:
        raise ValueError('Archive member byte size mismatch: '+entry.filename)
    return body


def _strict_member(reader, entry, budget):
    # Each archive owns this limits copy. Nested reads and other root archives
    # share budget, so refresh the actual remaining total before every inflate.
    reader.limits['max_total_bytes'] = reader.bytes_checked + budget.limits['max_total_bytes'] - budget.bytes_checked
    reader.limits['max_files'] = reader.files_checked + budget.limits['max_files'] - budget.files_checked
    body = reader.read_member(entry)
    budget.charge(len(body))
    return body


def _format(body, name):
    if body.startswith(b'%PDF-'):
        return 'pdf'
    if body.startswith(b'PK'):
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            names = {entry.filename for entry in archive.infolist()}
        return 'docx' if 'word/document.xml' in names else 'xlsx' if 'xl/workbook.xml' in names else 'zip'
    suffix = PurePosixPath(name or '').suffix.lower().lstrip('.')
    if body.startswith(bytes.fromhex('D0CF11E0A1B11AE1')) and suffix in ('doc', 'xls'):
        return suffix
    if suffix in ('csv', 'tsv', 'txt'):
        try:
            body.decode('utf-8-sig')
            return suffix
        except UnicodeError:
            pass
    return 'unsupported'


def _tree(data, registry_path, limits, materialize=None, verify_base=None, content_version='1.0'):
    """Build deterministic expected nodes from actual registered archive bytes."""
    nodes, records = [], []
    budget = _Budget(limits)
    assets = {asset['asset_id']: asset for asset in data['assets']}

    def visit(body, record_id, asset_id, parent_id, member_name, depth, source_name=None, directory=False):
        if depth > limits['max_depth']:
            raise ValueError('Archive member exceeds max_depth')
        kind = 'directory' if directory else _format(body, member_name or source_name)
        sha = hashlib.sha256(body).hexdigest()
        path = None if directory else 'objects/'+sha+'.'+('bin' if kind == 'unsupported' else kind)
        node_id = 'N'+format(len(nodes)+1, '05d')
        node = dict(node_id=node_id, parent_id=parent_id, member_name=member_name,
                    depth=depth, format=kind, bytes=len(body), sha256=sha, path=path,
                    record_id=record_id, asset_id=asset_id,
                    status='directory' if directory else 'inventoried' if kind == 'zip' else
                    'unsupported' if kind in ('unsupported', 'doc', 'xls') else 'unread')
        nodes.append(node)
        if path:
            if materialize is not None:
                target = materialize/path
                target.parent.mkdir(parents=True, exist_ok=True)
                # Identical objects may be referenced by multiple source nodes.
                if not target.exists():
                    target.write_bytes(body)
            if verify_base is not None:
                target = _file(verify_base, path)
                if target.stat().st_size != len(body) or digest(target) != sha:
                    raise ValueError('Materialized node bytes differ from actual source member: '+node_id)
        if kind in ('zip', 'docx', 'xlsx'):
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                entries = _entries(archive, limits)
                reader = StrictZipReader(archive, entries, dict(limits)) if content_version == '1.1' else None
                for entry in entries:
                    if kind == 'zip' and depth + 1 > limits['max_depth']:
                        raise ValueError('Archive member exceeds max_depth')
                    child = _strict_member(reader, entry, budget) if reader is not None else _read_member(archive, entry, budget)
                    if kind == 'zip':
                        visit(child, record_id, asset_id, node_id, entry.filename, depth+1,
                              directory=entry.is_dir())
        return node_id

    for record in data['records']:
        if record['status'] != 'downloaded':
            records.append(dict(record_id=record['record_id'], status='skipped', registry_status=record['status'],
                                reason='No verified downloaded file in source registry', root_node_id=None))
            continue
        asset = assets[record['download']['asset_id']]
        source = _file(registry_path.parent, asset['path'])
        budget.charge(source.stat().st_size)
        node_id = visit(source.read_bytes(), record['record_id'], asset['asset_id'], None, None, 0,
                        source_name=asset['path'])
        records.append(dict(record_id=record['record_id'], status='inventoried', registry_status='downloaded',
                            reason=None, root_node_id=node_id))
    return nodes, records, budget.usage()


def _registry(path):
    path = _input(path)
    # Required V3 validation comes first; V3 provenance and contract stay intact.
    data = supplement_registry.validate(path)
    seen = set()
    for asset in data['assets']:
        name = _relative(asset['path'])
        if name == 'supplements.json' or name in seen:
            raise ValueError('Registry asset path collision')
        seen.add(name)
        _file(path.parent, name)
    return path, data


def _replay(data, registry_path, limits, **kwargs):
    try:
        return _tree(data, registry_path, limits, **kwargs)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, NotImplementedError, zlib.error, EOFError) as exc:
        raise ValueError('Invalid, corrupt or unsupported archive: '+str(exc)) from exc


def _publish(folder, out):
    """Atomic rename with no replacement, including an empty concurrent target."""
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform == 'darwin':
        operation = libc.renamex_np
        operation.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        result = operation(os.fsencode(folder), os.fsencode(out), 4)  # RENAME_EXCL
    elif sys.platform.startswith('linux') and hasattr(libc, 'renameat2'):
        operation = libc.renameat2
        operation.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        result = operation(-100, os.fsencode(folder), -100, os.fsencode(out), 1)  # RENAME_NOREPLACE
    else:
        raise ValueError('Atomic no-replace directory publication requires macOS or Linux rename support')
    if result:
        code = ctypes.get_errno()
        if code in (errno.EEXIST, errno.ENOTEMPTY):
            raise ValueError('Output directory already exists')
        raise OSError(code, os.strerror(code), str(out))


def inventory(registry, out, *, content_version='1.0', **overrides):
    """Create a new portable inventory directory; no partial output on failure.

    Limits count root containers, recursively expanded members, directories and
    Office internal entries. Each byte is charged every time it is inspected;
    metadata/source snapshot copies are preserved separately, without parsing.
    """
    version = _version(content_version)
    out = Path(out).absolute()
    if os.path.lexists(out):
        raise ValueError('Output directory already exists')
    limits = _limits(overrides)
    registry_path, data = _registry(registry)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.content-inventory-', dir=out.parent) as temporary:
        folder = Path(temporary)/'inventory'
        sources = folder/'sources/registry'
        sources.mkdir(parents=True)
        # Preserve the original JSON bytes, including original relative paths.
        shutil.copyfile(registry_path, sources/'supplements.json')
        for asset in data['assets']:
            target = sources/asset['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(_file(registry_path.parent, asset['path']), target)
        # Validate copied sources as well, so a changed source cannot be published.
        copied, copied_data = _registry(sources/'supplements.json')
        nodes, records, usage = _replay(copied_data, copied, limits, materialize=folder, content_version=version)
        document = dict(content_version=version, registry=dict(path='sources/registry/supplements.json',
                        sha256=digest(copied), bytes=copied.stat().st_size), paper=data['paper'],
                        limits=limits, usage=usage, nodes=nodes, records=records,
                        inventory_status='complete', scientific_contents_parsed=False,
                        scope='All verified downloaded records; unread/unsupported documents are not scientific extraction. '
                              'Non-downloaded records are explicitly skipped. Unsafe/corrupt/over-limit input fails the entire run.')
        if version == '1.1':
            document['integrity_backend'] = INTEGRITY_BACKEND
        (folder/'contents.json').write_text(json.dumps(document, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        validate(folder/'contents.json')
        _publish(folder, out)
    return out/'contents.json'


def validate(path):
    """Replay source archives and compare complete expected trees, not claims.

    This verifies internal provenance against the copied V3 registry. Like V3,
    it is not a signature/authenticity service against coordinated replacement
    of every source file and every pin; keep an external trusted registry hash
    when authenticity across untrusted transfers is required.
    """
    path = _input(path)
    document = load(path)
    if not isinstance(document, dict):
        raise ValueError('Inventory must be an object')
    version = _version(document.get('content_version'))
    if version == '1.0' and 'integrity_backend' in document:
        raise ValueError('content 1.0 cannot contain integrity_backend')
    if version == '1.1' and document.get('integrity_backend') != INTEGRITY_BACKEND:
        raise ValueError('content 1.1 requires integrity_backend '+INTEGRITY_BACKEND)
    source = document.get('registry')
    if not isinstance(source, dict) or source.get('path') != 'sources/registry/supplements.json':
        raise ValueError('Inventory requires its portable source registry')
    pinned = _file(path.parent, source['path'])
    if source.get('sha256') != digest(pinned) or type(source.get('bytes')) is not int or source['bytes'] != pinned.stat().st_size:
        raise ValueError('Source registry SHA-256/byte size mismatch')
    registry_path, data = _registry(pinned)
    limits = document.get('limits')
    if not isinstance(limits, dict) or set(limits) != set(DEFAULT_LIMITS):
        raise ValueError('Inventory requires explicit limits')
    limits = _limits(limits)
    nodes, records, usage = _replay(data, registry_path, limits, verify_base=path.parent, content_version=version)
    # Exact tree comparison proves roots, ancestry, member coverage, association,
    # original member names and byte/hash declarations match the real archives.
    for key, expected in (('nodes', nodes), ('records', records), ('usage', usage), ('paper', data['paper']),
                          ('inventory_status', 'complete'), ('scientific_contents_parsed', False)):
        # JSON equality also distinguishes booleans from numeric declarations.
        if json.dumps(document.get(key), sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError('Inventory '+key+' differs from actual source archive replay')
    return document
