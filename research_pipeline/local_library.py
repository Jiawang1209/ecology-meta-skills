"""Read-only, bounded byte inventories. No PDF parser, network, or source copying."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import time

from .library_contract import (
    LibraryError, INVENTORY_FIELDS, canonical_json, default_policy, exact_keys,
    extension, file_id, format_hints, integer, is_sha, require, summarize,
    valid_library_id, valid_relative_path, validate_policy, validate_record,
    validate_traversal,
)

INVENTORY_JSON_LIMIT = 4 * 1024 * 1024
FILES_JSON_LIMIT = 256 * 1024 * 1024
CHUNK = 1024 * 1024
JSON_DEPTH_LIMIT = 32


def _fstat(fd):
    return os.fstat(fd)


def _read(fd, count):
    return os.read(fd, count)


def _platform():
    require(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NONBLOCK")
            and os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
            and os.stat in os.supports_follow_symlinks and os.scandir in os.supports_fd
            and os.link in os.supports_dir_fd and os.link in os.supports_follow_symlinks,
            "descriptor_relative_nofollow_required")


def _identity(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


def _same_node(a, b):
    return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def _directory_flags():
    return os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def _root(root):
    """Check the lexical leaf before canonicalizing permitted ancestor aliases."""
    _platform()
    fd = None
    try:
        path = Path(root)
        before = os.lstat(path)
        require(stat.S_ISDIR(before.st_mode) and not stat.S_ISLNK(before.st_mode), "source_root_unavailable")
        real = path.resolve(strict=True)
        fd = os.open(real, _directory_flags())
        if not _same_node(before, os.fstat(fd)):
            raise LibraryError("source_root_changed")
        result = real, fd
        fd = None  # Ownership transfers only after every opening check succeeds.
        return result
    except (OSError, TypeError, ValueError) as exc:
        if isinstance(exc, LibraryError): raise
        raise LibraryError("source_root_unavailable") from None
    finally:
        if fd is not None:
            os.close(fd)


def _output(out, real_root):
    try:
        path = Path(out)
        # lexists (unlike exists) also rejects dangling symlinks.
        require(not os.path.lexists(path), "output_already_exists")
        parent = path.parent.resolve(strict=True)
        require(parent.is_dir(), "output_parent_unavailable")
        target = parent / path.name
        require(target != real_root and real_root not in target.parents, "output_inside_source")
        return target
    except (OSError, TypeError, ValueError) as exc:
        if isinstance(exc, LibraryError): raise
        raise LibraryError("output_parent_unavailable") from None


def _new_traversal():
    return {"walk_complete": True, "entries_seen": 0, "directories_opened": 1,
            "unvisited_scopes": [], "unvisited_scope_overflow": 0,
            "unvisited_entry_count": 0, "stop_reasons": []}


def _gap(traversal, path, reason):
    traversal["walk_complete"] = False
    traversal["unvisited_entry_count"] = None
    if reason not in traversal["stop_reasons"]:
        traversal["stop_reasons"].append(reason)
        traversal["stop_reasons"].sort()
    if len(traversal["unvisited_scopes"]) < 1024:
        traversal["unvisited_scopes"].append({"relative_path": path or ".", "reason": reason, "descendants_count": None})
    else:
        traversal["unvisited_scope_overflow"] += 1


def _probe(data):
    return {"offset": 0, "bytes_hex": data.hex(), "bytes": len(data)}


def _finish(record):
    probe = record["format_probe"]
    data = bytes.fromhex(probe["bytes_hex"]) if probe is not None else b""
    record["format_hints"] = format_hints(record["relative_path"], data)
    if "format_unknown" in record["format_hints"]:
        record["issues"].append("unsupported_format")
    if record["extension"] == ".pdf" and "html_like" in record["format_hints"]:
        record["issues"].append("extension_content_mismatch")
    record["issues"] = sorted(set(record["issues"]))
    return record


def _record(path, library_id, before):
    kind = "unavailable" if before is None else (
        "regular" if stat.S_ISREG(before.st_mode) else "symlink" if stat.S_ISLNK(before.st_mode) else "special")
    return {"file_id": file_id(library_id, path), "relative_path": path, "entry_kind": kind,
            "observed_size": before.st_size if before is not None else None,
            "observed_mtime_ns": before.st_mtime_ns if before is not None else None,
            "extension": extension(path), "hash_state": "error", "bytes_read": 0,
            "source_sha256": None, "prefix_sha256": None, "format_probe": None,
            "format_hints": [], "issues": [], "assignment_state": "unassigned"}


def _hash_file(parent_fd, name, path, library_id, before, policy, budget):
    record = _record(path, library_id, before)
    fd = None
    digest = hashlib.sha256()
    probe = bytearray()
    attempted = False
    eof = False
    reason = None
    try:
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
        except OSError:
            record["issues"] = ["open_error"]
            return _finish(record)
        try:
            first = _fstat(fd)
            if not stat.S_ISREG(first.st_mode) or _identity(first) != _identity(before):
                record["hash_state"] = "changed"; record["issues"] = ["source_changed"]
                return _finish(record)
        except OSError:
            record["issues"] = ["stat_error"]
            return _finish(record)
        while True:
            if time.monotonic() >= budget["deadline"]:
                reason = "deadline"; break
            remaining = policy["max_file_bytes"] - record["bytes_read"]
            total_remaining = policy["max_total_hash_bytes"] - budget["bytes"]
            if remaining <= 0:
                reason = "max_file_bytes"; break
            if total_remaining <= 0:
                reason = "max_total_hash_bytes"; break
            try:
                attempted = True
                chunk = _read(fd, min(CHUNK, remaining, total_remaining))
            except OSError:
                reason = "read_error"; break
            if not chunk:
                eof = True; break
            digest.update(chunk)
            record["bytes_read"] += len(chunk)
            budget["bytes"] += len(chunk)
            if len(probe) < 1024:
                probe.extend(chunk[:1024 - len(probe)])
        if attempted:
            record["format_probe"] = _probe(bytes(probe))
        try:
            after = _fstat(fd)
            path_after = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            stable = (_identity(first) == _identity(after) == _identity(path_after)
                      and stat.S_ISREG(path_after.st_mode))
        except OSError:
            record["issues"] = ["stat_error"]
            return _finish(record)
        if not stable:
            record["hash_state"] = "changed"; record["issues"] = ["source_changed"]
        elif reason == "read_error":
            record["issues"] = [reason]
        elif eof:
            record["hash_state"] = "complete"; record["source_sha256"] = digest.hexdigest()
        else:
            record["hash_state"] = "prefix"; record["prefix_sha256"] = digest.hexdigest()
            record["issues"] = [reason]
        return _finish(record)
    finally:
        if fd is not None:
            os.close(fd)


def _walk(root_fd, library_id, policy):
    traversal = _new_traversal()
    budget = {"bytes": 0, "deadline": time.monotonic() + policy["total_deadline_seconds"]}
    records = []
    stack = []
    try:
        try:
            stack.append((root_fd, "", 0, os.scandir(root_fd)))
        except OSError:
            _gap(traversal, "", "open_error")
            return records, traversal
        while stack:
            stop = None
            if time.monotonic() >= budget["deadline"]: stop = "deadline"
            elif len(records) >= policy["max_files"]: stop = "max_files"
            elif traversal["entries_seen"] >= policy["max_entries"]: stop = "max_entries"
            if stop:
                for _, pending_path, _, _ in stack:
                    _gap(traversal, pending_path, stop)
                break
            parent_fd, parent_path, depth, iterator = stack[-1]
            try:
                entry = next(iterator)
            except StopIteration:
                iterator.close()
                if parent_fd != root_fd: os.close(parent_fd)
                stack.pop()
                continue
            except OSError:
                _gap(traversal, parent_path, "read_error")
                iterator.close()
                if parent_fd != root_fd: os.close(parent_fd)
                stack.pop()
                continue
            traversal["entries_seen"] += 1
            path = (parent_path + "/" if parent_path else "") + entry.name
            valid_relative_path(path)
            try:
                before = os.stat(entry.name, dir_fd=parent_fd, follow_symlinks=False)
            except OSError:
                record = _record(path, library_id, None); record["issues"] = ["stat_error"]
                records.append(_finish(record))
                continue
            if stat.S_ISDIR(before.st_mode):
                if depth + 1 >= policy["max_depth"]:
                    _gap(traversal, path, "max_depth")
                    continue
                child_fd = None
                try:
                    child_fd = os.open(entry.name, _directory_flags(), dir_fd=parent_fd)
                    if _identity(before) != _identity(os.fstat(child_fd)):
                        _gap(traversal, path, "source_changed")
                        os.close(child_fd); child_fd = None
                        continue
                    child_iterator = os.scandir(child_fd)
                    stack.append((child_fd, path, depth + 1, child_iterator))
                    child_fd = None
                    traversal["directories_opened"] += 1
                except OSError:
                    _gap(traversal, path, "open_error")
                finally:
                    if child_fd is not None: os.close(child_fd)
            elif stat.S_ISREG(before.st_mode):
                records.append(_hash_file(parent_fd, entry.name, path, library_id, before, policy, budget))
            else:
                record = _record(path, library_id, before)
                record["hash_state"] = "skipped"
                record["issues"] = ["symlink_not_followed" if record["entry_kind"] == "symlink" else "special_not_read"]
                records.append(_finish(record))
        return sorted(records, key=lambda r: r["relative_path"]), traversal
    finally:
        for fd, _, _, iterator in reversed(stack):
            iterator.close()
            if fd != root_fd: os.close(fd)


def _json_depth(text):
    depth = 0
    quoted = False
    escaped = False
    for char in text:
        if quoted:
            if escaped: escaped = False
            elif char == "\\": escaped = True
            elif char == '"': quoted = False
        elif char == '"': quoted = True
        elif char in "[{":
            depth += 1
            require(depth <= JSON_DEPTH_LIMIT, "json_depth_exceeded")
        elif char in "]}": depth -= 1


def _strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate_json_key")
            result[key] = value
        return result
    def invalid_constant(value):
        raise LibraryError("nonfinite_json_number")
    try:
        text = data.decode("utf-8", errors="strict")
        _json_depth(text)
        return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid_constant)
    except (ValueError, UnicodeError, RecursionError) as exc:
        if isinstance(exc, LibraryError): raise
        raise LibraryError("invalid_json") from None


def _write_json(path, value, limit):
    """Stream tokens with the exact same byte cap as the reader."""
    digest = hashlib.sha256()
    count = 0
    encoder = json.JSONEncoder(ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
    try:
        with open(path, "xb") as stream:
            for token in encoder.iterencode(value):
                data = token.encode("ascii")
                require(count + len(data) <= limit, "json_size_limit_exceeded")
                stream.write(data); digest.update(data); count += len(data)
            require(count + 1 <= limit, "json_size_limit_exceeded")
            stream.write(b"\n"); digest.update(b"\n"); count += 1
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        if isinstance(exc, LibraryError): raise
        raise LibraryError("invalid_json") from None
    return {"sha256": digest.hexdigest(), "bytes": count}


def _read_json(fd, name, limit):
    file_fd = None
    try:
        file_fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        before = os.fstat(file_fd)
        require(stat.S_ISREG(before.st_mode), "artifact_not_regular")
        require(before.st_size <= limit, "json_size_limit_exceeded")
        data = bytearray()
        while True:
            chunk = os.read(file_fd, min(CHUNK, limit + 1 - len(data)))
            if not chunk: break
            data.extend(chunk)
            require(len(data) <= limit, "json_size_limit_exceeded")
        require(_identity(before) == _identity(os.fstat(file_fd)), "artifact_changed")
        require(_identity(before) == _identity(os.stat(name, dir_fd=fd, follow_symlinks=False)), "artifact_changed")
        raw = bytes(data)
        return _strict_json(raw), raw
    except OSError:
        raise LibraryError("artifact_unavailable") from None
    finally:
        if file_fd is not None: os.close(file_fd)


def _metadata(inventory_dir, expected_sha256):
    _, fd = _root(inventory_dir)
    try:
        with os.scandir(fd) as entries:
            names = []
            for entry in entries:
                names.append(entry.name)
                require(len(names) <= 2, "invalid_artifact_closure")
        require(sorted(names) == ["files.json", "inventory.json"], "invalid_artifact_closure")
        inventory, raw = _read_json(fd, "inventory.json", INVENTORY_JSON_LIMIT)
        if expected_sha256 is not None:
            require(is_sha(expected_sha256), "invalid_expected_sha256")
            require(hashlib.sha256(raw).hexdigest() == expected_sha256, "inventory_anchor_mismatch")
        exact_keys(inventory, INVENTORY_FIELDS)
        require(inventory["schema_version"] == "local-library/1", "unknown_inventory_schema")
        library_id = valid_library_id(inventory["library_id"])
        require(inventory["acquisition_method"] == "user_supplied_local")
        require(inventory["declared_search_history"] is None)
        require(inventory["human_reviewed"] is False and inventory["analysis_ready"] is False)
        require(type(inventory["captured_at"]) is str)
        try:
            captured = datetime.fromisoformat(inventory["captured_at"])
            require(captured.tzinfo is not None and captured.utcoffset().total_seconds() == 0)
        except (ValueError, TypeError, OverflowError):
            raise LibraryError("invalid_captured_at") from None
        policy = validate_policy(inventory["policy"])
        pin = inventory["files_pin"]
        exact_keys(pin, ("path", "sha256", "bytes"))
        require(pin["path"] == "files.json" and is_sha(pin["sha256"]))
        integer(pin["bytes"], 0, FILES_JSON_LIMIT)
        files, files_raw = _read_json(fd, "files.json", FILES_JSON_LIMIT)
        require(len(files_raw) == pin["bytes"] and hashlib.sha256(files_raw).hexdigest() == pin["sha256"], "files_pin_mismatch")
        exact_keys(files, ("schema_version", "records"))
        require(files["schema_version"] == "local-library-files/1", "unknown_files_schema")
        records = files["records"]
        require(type(records) is list and len(records) <= policy["max_files"])
        for record in records: validate_record(record, library_id, policy)
        paths = [r["relative_path"] for r in records]
        require(paths == sorted(set(paths)))
        require(len({r["file_id"] for r in records}) == len(records))
        validate_traversal(inventory["traversal"], records, policy)
        derived = summarize(records, inventory["traversal"])
        for key, value in derived.items():
            require(canonical_json(inventory[key]) == canonical_json(value), "derived_metadata_mismatch")
        require(derived["coverage"]["bytes_hashed"] <= policy["max_total_hash_bytes"])
        return inventory, records, raw
    except OSError:
        raise LibraryError("artifact_unavailable") from None
    finally:
        os.close(fd)


def _cleanup_files(fd, owned):
    for name, identity in owned.items():
        try:
            observed = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if (observed.st_dev, observed.st_ino) == identity:
                os.unlink(name, dir_fd=fd)
        except OSError:
            pass


def _publish(out, records, inventory):
    stage = None
    stage_fd = None
    out_fd = None
    out_created = False
    out_node = None
    published = {}
    staged = {}
    success = False
    try:
        stage = Path(tempfile.mkdtemp(prefix=".local-library-", dir=out.parent))
        stage_fd = os.open(stage, _directory_flags())
        try:
            pin = _write_json(stage / "files.json", {"schema_version": "local-library-files/1", "records": records}, FILES_JSON_LIMIT)
        finally:
            if os.path.lexists(stage / "files.json"):
                s = os.stat("files.json", dir_fd=stage_fd, follow_symlinks=False)
                staged["files.json"] = (s.st_dev, s.st_ino)
        inventory["files_pin"] = dict(pin, path="files.json")
        try:
            receipt_pin = _write_json(stage / "inventory.json", inventory, INVENTORY_JSON_LIMIT)
        finally:
            if os.path.lexists(stage / "inventory.json"):
                s = os.stat("inventory.json", dir_fd=stage_fd, follow_symlinks=False)
                staged["inventory.json"] = (s.st_dev, s.st_ino)
        _metadata(stage, receipt_pin["sha256"])
        os.mkdir(out)
        out_created = True
        # Capture ownership before open/fstat, so either failure can still roll
        # back this empty directory without removing a later replacement.
        out_node = os.lstat(out)
        out_fd = os.open(out, _directory_flags())
        require(_same_node(out_node, os.fstat(out_fd)), "output_concurrently_modified")
        for name in ("files.json", "inventory.json"):
            # link is atomic no-clobber: a concurrent leaf makes it fail rather
            # than overwriting bytes between a separate check and a rename.
            # Staging and destination share a parent/filesystem. Keep the owned
            # staging links through rollback; inventory is always linked last.
            os.link(name, name, src_dir_fd=stage_fd, dst_dir_fd=out_fd, follow_symlinks=False)
            published[name] = staged[name]
        require(_same_node(os.lstat(out), out_node), "output_concurrently_modified")
        _metadata(out, receipt_pin["sha256"])
        success = True
        return {"inventory_sha256": receipt_pin["sha256"], "inventory_bytes": receipt_pin["bytes"],
                "scan_status": inventory["scan_status"], "human_reviewed": False, "analysis_ready": False}
    except OSError:
        raise LibraryError("output_publish_failed") from None
    except (LibraryError, ValueError):
        raise
    finally:
        # Only known owned regular files are cleaned; unknown concurrent entries survive.
        if out_fd is not None:
            if not success:
                _cleanup_files(out_fd, published)
            os.close(out_fd)
        if out_created and not success:
            try:
                if out_node is not None and _same_node(os.lstat(out), out_node): os.rmdir(out)
            except OSError: pass
        if stage_fd is not None:
            _cleanup_files(stage_fd, staged)
            os.close(stage_fd)
        if stage is not None:
            try: os.rmdir(stage)
            except OSError: pass


def scan_library(root, library_id, out, policy=None):
    valid_library_id(library_id)
    policy = validate_policy(default_policy() if policy is None else policy)
    real_root, root_fd = _root(root)
    try:
        target = _output(out, real_root)
        records, traversal = _walk(root_fd, library_id, policy)
        inventory = {"schema_version": "local-library/1", "library_id": library_id,
                     "acquisition_method": "user_supplied_local", "captured_at": datetime.now(timezone.utc).isoformat(),
                     "declared_search_history": None, "policy": policy, "traversal": traversal,
                     "human_reviewed": False, "analysis_ready": False}
        inventory.update(summarize(records, traversal))
        return _publish(target, records, inventory)
    except OSError:
        raise LibraryError("source_operation_failed") from None
    finally:
        os.close(root_fd)


def _verify_record(root_fd, record, library_id, policy, budget):
    parts = record["relative_path"].split("/")
    opened = []
    parent_fd = root_fd
    try:
        for part in parts[:-1]:
            parent_fd = os.open(part, _directory_flags(), dir_fd=parent_fd)
            opened.append(parent_fd)
        before = os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False)
        require(stat.S_ISREG(before.st_mode), "source_unavailable_or_unverified")
        observed = _hash_file(parent_fd, parts[-1], record["relative_path"], library_id, before, policy, budget)
        if observed["hash_state"] == "prefix":
            raise LibraryError("verification_budget_exhausted")
        require(observed["hash_state"] == "complete", "source_unavailable_or_unverified")
        for key in ("source_sha256", "observed_size", "format_probe", "format_hints"):
            require(observed[key] == record[key], "source_content_mismatch")
    except OSError:
        raise LibraryError("source_unavailable_or_unverified") from None
    finally:
        for fd in reversed(opened): os.close(fd)


def validate_library(inventory_dir, source_root=None, expected_sha256=None):
    inventory, records, raw = _metadata(inventory_dir, expected_sha256)
    result = {"metadata_integrity": "valid", "source_integrity": "not_checked",
              "inventory_sha256": hashlib.sha256(raw).hexdigest(), "inventory_bytes": len(raw),
              "scan_status": inventory["scan_status"], "human_reviewed": False, "analysis_ready": False,
              "traversal_evidence": "captured_declarations_with_bounds"}
    if source_root is None:
        return result
    _, root_fd = _root(source_root)
    try:
        policy = inventory["policy"]
        budget = {"bytes": 0, "deadline": time.monotonic() + policy["total_deadline_seconds"]}
        for record in records:
            if record["hash_state"] == "complete":
                _verify_record(root_fd, record, inventory["library_id"], policy, budget)
        count = sum(r["hash_state"] != "complete" for r in records)
        result.update(source_integrity="checked" if inventory["scan_status"] == "complete" else "partial_checked",
                      source_scope="inventoried_files", verified_file_count=len(records) - count,
                      unverified_file_count=count, unverified_reasons=sorted(set(
                          [r["hash_state"] for r in records if r["hash_state"] != "complete"]
                          + inventory["traversal"]["stop_reasons"])),
                      unvisited_entry_count=inventory["traversal"]["unvisited_entry_count"])
        return result
    finally:
        os.close(root_fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="inventory an explicitly selected source directory")
    scan.add_argument("--root", required=True)
    scan.add_argument("--library-id", required=True)
    scan.add_argument("--out", required=True)
    for key, value in default_policy().items(): scan.add_argument("--" + key.replace("_", "-"), type=int, default=value)
    validate = commands.add_parser("validate", help="validate metadata and optional actual source bytes")
    validate.add_argument("inventory_dir")
    validate.add_argument("--source-root")
    validate.add_argument("--expected-sha256")
    args = parser.parse_args(argv)
    try:
        if args.command == "scan":
            result = scan_library(args.root, args.library_id, args.out, {key: getattr(args, key) for key in default_policy()})
            code = 0 if result["scan_status"] == "complete" else 3
        else:
            result = validate_library(args.inventory_dir, args.source_root, args.expected_sha256)
            code = 3 if result["source_integrity"] == "partial_checked" else 0
        sys.stdout.write(canonical_json(result).decode("ascii"))
        return code
    except LibraryError as exc:
        sys.stderr.write("error: " + str(exc) + "\n")
        return 2
    except OSError:
        sys.stderr.write("error: filesystem_operation_failed\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
