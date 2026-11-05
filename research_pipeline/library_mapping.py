"""Portable metadata-only explicit maps. Never search, parse PDFs or copy sources."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile

from . import mapping_contract as contract
from .library_contract import LibraryError, canonical_json, is_sha
from .local_library import validate_library
from .mapping_contract import MappingError, derive_mapping, strict_json, validate_input

CHUNK = 1024 * 1024


def _open(*args, **kwargs):
    return os.open(*args, **kwargs)


def _fstat(fd):
    return os.fstat(fd)


def _require(condition, message="invalid_mapping"):
    if not condition: raise MappingError(message)


def _node(value):
    return value.st_dev, value.st_ino


def _identity(value):
    return _node(value), value.st_size, value.st_mtime_ns


def _directory_flags():
    return os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def _open_root(path):
    fd = None
    try:
        leaf = Path(path)
        before = os.lstat(leaf)
        _require(stat.S_ISDIR(before.st_mode), "directory_unavailable")
        real = leaf.resolve(strict=True)
        fd = _open(real, _directory_flags())
        _require(_node(before) == _node(_fstat(fd)), "directory_changed")
        result = real, fd; fd = None
        return result
    except OSError:
        raise MappingError("directory_unavailable") from None
    finally:
        if fd is not None: os.close(fd)


def _closure(fd, expected):
    with os.scandir(fd) as entries:
        names = []
        for entry in entries:
            names.append(entry.name)
            _require(len(names) <= len(expected), "invalid_package_closure")
    _require(set(names) == set(expected), "invalid_package_closure")


def _read_file(parent_fd, name, limit):
    fd = None
    try:
        fd = _open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
        before = _fstat(fd)
        _require(stat.S_ISREG(before.st_mode), "artifact_not_regular")
        _require(0 <= before.st_size <= limit, "json_size_limit_exceeded")
        data = bytearray()
        while True:
            chunk = os.read(fd, min(CHUNK, limit + 1 - len(data)))
            if not chunk: break
            data.extend(chunk)
            _require(len(data) <= limit, "json_size_limit_exceeded")
        _require(_identity(before) == _identity(_fstat(fd)), "artifact_changed")
        _require(_identity(before) == _identity(os.stat(name, dir_fd=parent_fd, follow_symlinks=False)), "artifact_changed")
        _require(len(data) == before.st_size, "artifact_changed")
        return bytes(data)
    except OSError:
        raise MappingError("artifact_unavailable") from None
    finally:
        if fd is not None: os.close(fd)


def _capture_library(directory=None, directory_fd=None):
    """Capture two bounded raw files, without importing any L0a private helper."""
    fd = None
    try:
        if directory_fd is None:
            real, fd = _open_root(directory)
        else:
            real = None; fd = os.dup(directory_fd)
        _closure(fd, ("inventory.json", "files.json"))
        blobs = {"inventory.json": _read_file(fd, "inventory.json", contract.INVENTORY_BYTE_LIMIT),
                 "files.json": _read_file(fd, "files.json", contract.FILES_BYTE_LIMIT)}
        _closure(fd, ("inventory.json", "files.json"))
        if real is not None:
            _require(_node(os.lstat(real)) == _node(_fstat(fd)), "directory_changed")
        return real, blobs
    finally:
        if fd is not None: os.close(fd)


def _capture_mapping(mapping_dir):
    fd = library_fd = None
    try:
        real, fd = _open_root(mapping_dir)
        _closure(fd, ("mapping.json", "library"))
        raw = _read_file(fd, "mapping.json", contract.JSON_BYTE_LIMIT)
        before = os.stat("library", dir_fd=fd, follow_symlinks=False)
        _require(stat.S_ISDIR(before.st_mode), "invalid_library_directory")
        library_fd = _open("library", _directory_flags(), dir_fd=fd)
        _require(_node(before) == _node(_fstat(library_fd)), "directory_changed")
        _, blobs = _capture_library(directory_fd=library_fd)
        _require(_node(before) == _node(os.stat("library", dir_fd=fd, follow_symlinks=False)), "directory_changed")
        _closure(fd, ("mapping.json", "library"))
        _require(_node(os.lstat(real)) == _node(_fstat(fd)), "directory_changed")
        return real, raw, blobs
    except OSError:
        raise MappingError("package_unavailable") from None
    finally:
        if library_fd is not None: os.close(library_fd)
        if fd is not None: os.close(fd)


def _inside(path, root):
    return path == root or root in path.parents


def _scratch_parent(parent, excluded):
    real = Path(parent).resolve(strict=True)
    _require(real.is_dir(), "scratch_parent_unavailable")
    _require(all(not _inside(real, root) for root in excluded), "scratch_parent_inside_input")
    return real


def _source(source_root):
    if source_root is None: return None
    real, fd = _open_root(source_root)
    os.close(fd)
    return real


def _raw_pins(value, blobs):
    _require(type(value) is dict and type(value.get("inventory_pin")) is dict)
    pin = value["inventory_pin"]; raw = blobs["inventory.json"]
    _require(type(pin.get("bytes")) is int and pin["bytes"] == len(raw)
             and is_sha(pin.get("sha256")) and pin["sha256"] == hashlib.sha256(raw).hexdigest(), "inventory_pin_mismatch")


def _load_snapshot(blobs, scratch_parent, source_root=None):
    """Validate the captured bytes via the public API in an owned external root."""
    inv = strict_json(blobs["inventory.json"], contract.INVENTORY_BYTE_LIMIT)
    files = strict_json(blobs["files.json"], contract.FILES_BYTE_LIMIT)
    _require(type(inv) is dict and type(inv.get("files_pin")) is dict)
    fp = inv["files_pin"]; raw = blobs["files.json"]
    _require(type(fp.get("bytes")) is int and fp["bytes"] == len(raw)
             and fp.get("sha256") == hashlib.sha256(raw).hexdigest(), "files_pin_mismatch")
    actual = hashlib.sha256(blobs["inventory.json"]).hexdigest()
    with tempfile.TemporaryDirectory(prefix=".mapping-snapshot-", dir=scratch_parent) as temporary:
        library = Path(temporary) / "library"; library.mkdir()
        for name, data in blobs.items():
            with (library / name).open("xb") as stream: stream.write(data)
        result = validate_library(library, source_root=source_root, expected_sha256=actual)
    return inv, files["records"], result


def _receipt(raw, blobs, derived, library_result):
    result = {"mapping_sha256": hashlib.sha256(raw).hexdigest(), "mapping_bytes": len(raw),
              "inventory_sha256": hashlib.sha256(blobs["inventory.json"]).hexdigest(),
              "inventory_bytes": len(blobs["inventory.json"]), "metadata_integrity": "valid",
              "mapping_status": derived["mapping_status"], "source_integrity": library_result["source_integrity"],
              "source_scope": None, "verified_file_count": None, "unverified_file_count": None,
              "unverified_reasons": [], "unvisited_entry_count": None, "human_reviewed": False, "analysis_ready": False}
    if library_result["source_integrity"] != "not_checked":
        for key in ("source_scope", "verified_file_count", "unverified_file_count", "unverified_reasons", "unvisited_entry_count"):
            result[key] = library_result[key]
    return result


def _validate_captured(raw, blobs, scratch_parent, source_root=None, expected_mapping_sha256=None):
    if expected_mapping_sha256 is not None:
        _require(is_sha(expected_mapping_sha256), "invalid_mapping_anchor")
        _require(hashlib.sha256(raw).hexdigest() == expected_mapping_sha256, "mapping_anchor_mismatch")
    value = strict_json(raw, contract.JSON_BYTE_LIMIT)
    _require(type(value) is dict and set(value) == contract.OUTPUT_FIELDS)
    _require(value["schema_version"] == contract.OUTPUT_SCHEMA, "unknown_mapping_schema")
    _raw_pins(value, blobs)
    inventory, records, result = _load_snapshot(blobs, scratch_parent, source_root)
    input_value = {key: value[key] for key in contract.INPUT_FIELDS}
    input_value["schema_version"] = contract.INPUT_SCHEMA
    normalized = validate_input(input_value, inventory, records)
    derived = derive_mapping(normalized, inventory, records)
    for key, expected in dict(derived, human_reviewed=False, analysis_ready=False).items():
        _require(canonical_json(value[key]) == canonical_json(expected), "derived_mapping_mismatch")
    return _receipt(raw, blobs, derived, result)


def _write_owned(fd, name, data, owned):
    file_fd = None
    try:
        file_fd = _open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
        # The named node is remembered before the initial fstat, so failure of
        # that check still closes the descriptor and can clean an owned inode.
        node = os.stat(name, dir_fd=fd, follow_symlinks=False)
        owned[name] = _node(node)
        _require(owned[name] == _node(_fstat(file_fd)), "output_changed")
        remaining = memoryview(data)
        while remaining:
            count = os.write(file_fd, remaining)
            _require(count > 0, "output_write_failed")
            remaining = remaining[count:]
    finally:
        if file_fd is not None: os.close(file_fd)


def _clean_files(fd, owned):
    for name, node in owned.items():
        try:
            if _node(os.stat(name, dir_fd=fd, follow_symlinks=False)) == node: os.unlink(name, dir_fd=fd)
        except OSError: pass


def _remove_directory(parent_fd, name, node):
    if node is None: return
    try:
        if _node(os.stat(name, dir_fd=parent_fd, follow_symlinks=False)) == node:
            os.rmdir(name, dir_fd=parent_fd)
    except OSError: pass


def _link(name, source_fd, destination_fd):
    os.link(name, name, src_dir_fd=source_fd, dst_dir_fd=destination_fd, follow_symlinks=False)


def _publish(out, raw, blobs, scratch_parent):
    """No-clobber descriptor-relative publication, mapping marker linked last.

    Identity checks protect observed directories. As with L0a, this is a normal
    concurrent-mutation boundary, not authentication against a hostile process
    controlling the entire same-permission namespace before the first stat.
    """
    stage = None; stage_node = None; stage_fd = stage_library_fd = None
    parent_fd = out_fd = library_fd = None
    out_node = library_node = stage_library_node = None
    staged = {}; staged_library = {}; published = {}; published_library = {}
    success = False
    try:
        parent_fd = _open(scratch_parent, _directory_flags())
        stage = Path(tempfile.mkdtemp(prefix=".mapping-stage-", dir=scratch_parent))
        stage_node = _node(os.lstat(stage))
        stage_fd = _open(stage, _directory_flags())
        _require(_node(_fstat(stage_fd)) == stage_node, "output_changed")
        os.mkdir("library", dir_fd=stage_fd)
        stage_library_node = _node(os.stat("library", dir_fd=stage_fd, follow_symlinks=False))
        stage_library_fd = _open("library", _directory_flags(), dir_fd=stage_fd)
        _require(_node(_fstat(stage_library_fd)) == stage_library_node, "output_changed")
        for name in ("inventory.json", "files.json"): _write_owned(stage_library_fd, name, blobs[name], staged_library)
        _write_owned(stage_fd, "mapping.json", raw, staged)
        _, captured, captured_blobs = _capture_mapping(stage)
        _validate_captured(captured, captured_blobs, scratch_parent)
        os.mkdir(out.name, dir_fd=parent_fd)
        out_node = _node(os.stat(out.name, dir_fd=parent_fd, follow_symlinks=False))
        out_fd = _open(out.name, _directory_flags(), dir_fd=parent_fd)
        _require(_node(_fstat(out_fd)) == out_node, "output_changed")
        os.mkdir("library", dir_fd=out_fd)
        library_node = _node(os.stat("library", dir_fd=out_fd, follow_symlinks=False))
        library_fd = _open("library", _directory_flags(), dir_fd=out_fd)
        _require(_node(_fstat(library_fd)) == library_node, "output_changed")
        def check_identity():
            _require(_node(os.stat(out.name, dir_fd=parent_fd, follow_symlinks=False)) == out_node, "output_changed")
            _require(_node(os.stat("library", dir_fd=out_fd, follow_symlinks=False)) == library_node, "output_changed")
        for name in ("inventory.json", "files.json"):
            check_identity()
            _link(name, stage_library_fd, library_fd)
            published_library[name] = staged_library[name]
        check_identity()
        _link("mapping.json", stage_fd, out_fd)
        published["mapping.json"] = staged["mapping.json"]
        check_identity()
        _closure(out_fd, ("library", "mapping.json")); _closure(library_fd, ("inventory.json", "files.json"))
        _require(_read_file(out_fd, "mapping.json", contract.JSON_BYTE_LIMIT) == raw, "output_changed")
        for name, data in blobs.items():
            limit = contract.INVENTORY_BYTE_LIMIT if name == "inventory.json" else contract.FILES_BYTE_LIMIT
            _require(_read_file(library_fd, name, limit) == data, "output_changed")
        check_identity(); success = True
    except OSError:
        raise MappingError("output_publish_failed") from None
    finally:
        if library_fd is not None:
            if not success: _clean_files(library_fd, published_library)
            os.close(library_fd)
        if out_fd is not None:
            if not success:
                _clean_files(out_fd, published)
                _remove_directory(out_fd, "library", library_node)
            os.close(out_fd)
        if parent_fd is not None and not success: _remove_directory(parent_fd, out.name, out_node)
        if stage_library_fd is not None:
            _clean_files(stage_library_fd, staged_library); os.close(stage_library_fd)
        if stage_fd is not None:
            _clean_files(stage_fd, staged); _remove_directory(stage_fd, "library", stage_library_node); os.close(stage_fd)
        if parent_fd is not None:
            if stage is not None: _remove_directory(parent_fd, stage.name, stage_node)
            os.close(parent_fd)


def freeze_mapping(inventory_dir, expected_inventory_sha256, mapping_input, out, source_root=None):
    """Freeze explicitly supplied relationships and raw L0a metadata only."""
    try:
        _require(is_sha(expected_inventory_sha256), "invalid_inventory_anchor")
        source = _source(source_root)
        real_index, blobs = _capture_library(inventory_dir)
        path = Path(out)
        _require(not os.path.lexists(path), "output_already_exists")
        parent = path.parent.resolve(strict=True); target = parent / path.name
        excluded = [real_index] + ([] if source is None else [source])
        _require(all(not _inside(target, root) for root in excluded), "output_inside_input")
        input_path = Path(mapping_input)
        input_parent = input_path.parent.resolve(strict=True)
        _require(target != input_parent / input_path.name, "output_is_input")
        parent = _scratch_parent(parent, excluded)
        input_fd = _open(input_parent, _directory_flags())
        try: input_raw = _read_file(input_fd, input_path.name, contract.JSON_BYTE_LIMIT)
        finally: os.close(input_fd)
        value = strict_json(input_raw, contract.JSON_BYTE_LIMIT)
        actual = hashlib.sha256(blobs["inventory.json"]).hexdigest()
        _require(actual == expected_inventory_sha256, "inventory_anchor_mismatch")
        _raw_pins(value, blobs)
        inventory, records, library_result = _load_snapshot(blobs, parent, source)
        normalized = validate_input(value, inventory, records)
        derived = derive_mapping(normalized, inventory, records)
        output = dict(normalized, schema_version=contract.OUTPUT_SCHEMA, **derived,
                      human_reviewed=False, analysis_ready=False)
        raw = canonical_json(output)
        strict_json(raw, contract.JSON_BYTE_LIMIT)
        _publish(target, raw, blobs, parent)
        return _receipt(raw, blobs, derived, library_result)
    except (LibraryError, OSError, TypeError, OverflowError) as exc:
        if isinstance(exc, MappingError): raise
        raise MappingError("mapping_freeze_failed") from None


def validate_mapping(mapping_dir, source_root=None, expected_mapping_sha256=None):
    """Validate a self-contained metadata map, optionally checking current sources."""
    try:
        source = _source(source_root)
        real, raw, blobs = _capture_mapping(mapping_dir)
        parent = _scratch_parent(real.parent, [real] + ([] if source is None else [source]))
        return _validate_captured(raw, blobs, parent, source, expected_mapping_sha256)
    except (LibraryError, OSError, TypeError, OverflowError) as exc:
        if isinstance(exc, MappingError): raise
        raise MappingError("mapping_validation_failed") from None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Freeze metadata-only explicit local mappings; choose an independent external output location.")
    commands = parser.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("freeze")
    freeze.add_argument("--inventory", required=True)
    freeze.add_argument("--expected-inventory-sha256", required=True)
    freeze.add_argument("--input", required=True)
    freeze.add_argument("--out", required=True)
    freeze.add_argument("--source-root")
    validate = commands.add_parser("validate")
    validate.add_argument("mapping_dir")
    validate.add_argument("--source-root")
    validate.add_argument("--expected-mapping-sha256")
    args = parser.parse_args(argv)
    try:
        if args.command == "freeze":
            result = freeze_mapping(args.inventory, args.expected_inventory_sha256, args.input, args.out, args.source_root)
        else:
            result = validate_mapping(args.mapping_dir, args.source_root, args.expected_mapping_sha256)
        sys.stdout.write(canonical_json(result).decode("ascii"))
        return 3 if result["mapping_status"] == "unresolved" or result["source_integrity"] == "partial_checked" else 0
    except (MappingError, LibraryError, OSError):
        sys.stderr.write("local mapping operation failed\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
