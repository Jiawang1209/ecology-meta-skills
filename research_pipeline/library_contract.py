"""The portable, metadata-only contract for local-library/1."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import PurePosixPath


class LibraryError(ValueError):
    """Safe, path-free diagnostic for an invalid input or unavailable operation."""


_DEFAULTS = dict(max_files=10000, max_entries=100000, max_depth=16,
                 max_file_bytes=268435456, max_total_hash_bytes=21474836480,
                 total_deadline_seconds=600)
HARD_LIMITS = dict(max_files=100000, max_entries=1000000, max_depth=64,
                   max_file_bytes=1073741824, max_total_hash_bytes=1099511627776,
                   total_deadline_seconds=3600)
RESOURCE_CODES = frozenset(("max_files", "max_entries", "max_depth", "max_file_bytes",
                            "max_total_hash_bytes", "deadline"))
SCOPE_CODES = frozenset(("max_files", "max_entries", "max_depth", "deadline",
                         "stat_error", "open_error", "read_error", "source_changed"))
CODES = RESOURCE_CODES | frozenset(("symlink_not_followed", "special_not_read", "stat_error",
                                   "open_error", "read_error", "source_changed",
                                   "unsupported_format", "extension_content_mismatch"))
PATH_LIMIT = 32768
RECORD_FIELDS = frozenset(("file_id", "relative_path", "entry_kind", "observed_size",
    "observed_mtime_ns", "extension", "hash_state", "bytes_read", "source_sha256",
    "prefix_sha256", "format_probe", "format_hints", "issues", "assignment_state"))
TRAVERSAL_FIELDS = frozenset(("walk_complete", "entries_seen", "directories_opened",
    "unvisited_scopes", "unvisited_scope_overflow", "unvisited_entry_count", "stop_reasons"))
INVENTORY_FIELDS = frozenset(("schema_version", "library_id", "acquisition_method", "captured_at",
    "declared_search_history", "policy", "traversal", "scan_status", "coverage", "issue_counts",
    "duplicate_groups", "files_pin", "human_reviewed", "analysis_ready"))


def require(condition, message="invalid_metadata"):
    if not condition:
        raise LibraryError(message)


def exact_keys(value, keys):
    require(type(value) is dict and set(value) == set(keys))


def integer(value, minimum=0, maximum=None):
    require(type(value) is int and (minimum is None or value >= minimum)
            and (maximum is None or value <= maximum))


def default_policy():
    return dict(_DEFAULTS)


def validate_policy(policy):
    require(type(policy) is dict and set(policy) == set(_DEFAULTS), "invalid_policy_keys")
    for key, value in policy.items():
        require(type(value) is int and 1 <= value <= HARD_LIMITS[key], "invalid_policy_value")
    return dict(policy)


def canonical_json(value):
    try:
        return (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                           allow_nan=False) + "\n").encode("ascii")
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise LibraryError("invalid_json") from None


def valid_library_id(value):
    require(type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value) is not None,
            "invalid_library_id")
    return value


def valid_relative_path(value):
    require(type(value) is str and value and not value.startswith("/") and "\0" not in value,
            "invalid_relative_path")
    require(all(p not in ("", ".", "..") for p in value.split("/")), "invalid_relative_path")
    try:
        require(len(value.encode("utf-8")) <= PATH_LIMIT, "relative_path_too_long")
    except UnicodeError:
        raise LibraryError("invalid_relative_path_encoding") from None
    return value


def file_id(library_id, relative_path):
    valid_library_id(library_id)
    valid_relative_path(relative_path)
    return "file-" + hashlib.sha256(canonical_json([library_id, relative_path])).hexdigest()


def extension(path):
    return PurePosixPath(path).suffix.casefold()


def format_hints(relative_path, probe):
    """Extension and at most the first 1024 bytes: never format certification."""
    ext = extension(relative_path)
    names = {".pdf": "pdf", ".docx": "docx", ".xlsx": "xlsx", ".csv": "csv", ".tsv": "tsv",
             ".txt": "txt", ".xml": "xml", ".zip": "zip"}
    family = names.get(ext, "image" if ext in (".png", ".jpg", ".jpeg", ".gif", ".tif", ".tiff", ".bmp", ".webp") else "other")
    hints = {"extension_" + family}
    probe = probe[:1024]
    if b"%PDF-" in probe: hints.add("pdf_header")
    if probe.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")): hints.add("zip_signature")
    text = probe
    if text.startswith(b"\xef\xbb\xbf"): text = text[3:]
    if text.lstrip().lower().startswith((b"<!doctype html", b"<html", b"<head")): hints.add("html_like")
    if probe.startswith(b"\x89PNG\r\n\x1a\n"): hints.add("png_magic")
    if probe.startswith(b"\xff\xd8\xff"): hints.add("jpeg_magic")
    if probe.startswith((b"GIF87a", b"GIF89a")): hints.add("gif_magic")
    if probe.startswith((b"II*\0", b"MM\0*")): hints.add("tiff_magic")
    if family == "other" and len(hints) == 1: hints.add("format_unknown")
    return sorted(hints)


def summarize(records, traversal):
    states = Counter(r["hash_state"] for r in records)
    issues = Counter(code for r in records for code in r["issues"])
    # A scope is an observed traversal gap, not a guessed count of missing entries.
    issues.update(s["reason"] for s in traversal["unvisited_scopes"])
    groups = defaultdict(list)
    for record in records:
        if record["hash_state"] == "complete":
            groups[record["source_sha256"]].append(record["file_id"])
    coverage = {"record_count": len(records), "bytes_hashed": sum(r["bytes_read"] for r in records),
                "unassigned_file_count": len(records),
                "unsupported_file_count": sum("unsupported_format" in r["issues"] for r in records)}
    for state in ("complete", "prefix", "error", "changed", "skipped"):
        coverage[state + "_file_count"] = states[state]
    all_codes = set(issues) | set(traversal["stop_reasons"])
    status = "bounded" if all_codes & RESOURCE_CODES else (
        "partial" if states["error"] or states["changed"] or states["skipped"] or not traversal["walk_complete"] else "complete")
    return {"coverage": coverage, "issue_counts": dict(sorted(issues.items())), "scan_status": status,
            "duplicate_groups": [{"sha256": sha, "file_ids": sorted(ids)} for sha, ids in sorted(groups.items()) if len(ids) >= 2]}


def is_sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def sorted_codes(value):
    require(type(value) is list and all(type(x) is str and x in CODES for x in value))
    require(value == sorted(set(value)))


def validate_record(record, library_id, policy):
    exact_keys(record, RECORD_FIELDS)
    path = valid_relative_path(record["relative_path"])
    require(len(path.split("/")) <= policy["max_depth"])
    require(record["file_id"] == file_id(library_id, path))
    require(record["extension"] == extension(path) and record["assignment_state"] == "unassigned")
    kind, state = record["entry_kind"], record["hash_state"]
    require(kind in ("regular", "symlink", "special", "unavailable"))
    require(state in ("complete", "prefix", "error", "changed", "skipped"))
    size, mtime, count = record["observed_size"], record["observed_mtime_ns"], record["bytes_read"]
    integer(count, 0, policy["max_file_bytes"])
    if kind == "unavailable":
        require(size is None and mtime is None and state == "error" and count == 0)
    else:
        integer(size); integer(mtime, None)
    sorted_codes(record["issues"])
    issues = set(record["issues"])
    full, prefix = record["source_sha256"], record["prefix_sha256"]
    probe = record["format_probe"]
    if probe is None:
        require(count == 0 and state != "complete")
        data = b""
    else:
        exact_keys(probe, ("offset", "bytes_hex", "bytes"))
        integer(probe["offset"], 0, 0); integer(probe["bytes"], 0, min(count, 1024))
        require(probe["bytes"] == min(count, 1024))
        require(type(probe["bytes_hex"]) is str and re.fullmatch(r"[0-9a-f]*", probe["bytes_hex"]) is not None)
        require(len(probe["bytes_hex"]) == 2 * probe["bytes"])
        data = bytes.fromhex(probe["bytes_hex"])
    require(record["format_hints"] == format_hints(path, data))
    require(("unsupported_format" in issues) == ("format_unknown" in record["format_hints"]))
    require(("extension_content_mismatch" in issues) == (extension(path) == ".pdf" and "html_like" in record["format_hints"]))
    informational = {"unsupported_format", "extension_content_mismatch"}
    if state == "complete":
        require(kind == "regular" and is_sha(full) and prefix is None and count == size)
        require(not (issues - informational))
        if count <= 1024: require(hashlib.sha256(data).hexdigest() == full)
    elif state == "prefix":
        require(kind == "regular" and full is None and is_sha(prefix))
        require(bool(issues & {"max_file_bytes", "max_total_hash_bytes", "deadline"}))
        require(not (issues - informational - {"max_file_bytes", "max_total_hash_bytes", "deadline"}))
        require(count <= size)
        if "max_file_bytes" in issues:
            require(count == policy["max_file_bytes"])
        if count <= 1024: require(hashlib.sha256(data).hexdigest() == prefix)
    else:
        require(full is None and prefix is None)
        if state == "skipped":
            require(kind in ("symlink", "special") and count == 0 and probe is None)
            expected = "symlink_not_followed" if kind == "symlink" else "special_not_read"
            require(issues - informational == {expected})
        elif state == "changed":
            require(kind == "regular" and issues - informational == {"source_changed"})
        else:
            require(kind in ("regular", "unavailable") and bool(issues & {"stat_error", "open_error", "read_error"}))
            require(not (issues - informational - {"stat_error", "open_error", "read_error"}))
            require(len(issues - informational) == 1)
            if kind == "unavailable": require(issues - informational == {"stat_error"} and probe is None)
            if "open_error" in issues: require(count == 0 and probe is None)


def validate_traversal(traversal, records, policy):
    exact_keys(traversal, TRAVERSAL_FIELDS)
    require(type(traversal["walk_complete"]) is bool)
    integer(traversal["entries_seen"], len(records), policy["max_entries"])
    integer(traversal["directories_opened"], 1, traversal["entries_seen"] + 1)
    require(traversal["directories_opened"] + len(records) <= traversal["entries_seen"] + 1)
    # Every observed entry in a finished walk is either a recorded leaf or an
    # opened directory. In unfinished walks, unopenable/unvisited directories
    # may account for the difference and cannot be counted from these fields.
    if traversal["walk_complete"]:
        require(traversal["directories_opened"] + len(records) == traversal["entries_seen"] + 1)
    if any("max_total_hash_bytes" in r["issues"] for r in records):
        require(sum(r["bytes_read"] for r in records) == policy["max_total_hash_bytes"])
    integer(traversal["unvisited_scope_overflow"])
    scopes = traversal["unvisited_scopes"]
    require(type(scopes) is list and len(scopes) <= 1024)
    require(not traversal["unvisited_scope_overflow"] or len(scopes) == 1024)
    for scope in scopes:
        exact_keys(scope, ("relative_path", "reason", "descendants_count"))
        if scope["relative_path"] != ".":
            valid_relative_path(scope["relative_path"])
            require(len(scope["relative_path"].split("/")) <= policy["max_depth"])
        require(type(scope["reason"]) is str and scope["reason"] in SCOPE_CODES and scope["descendants_count"] is None)
        if scope["reason"] == "max_depth":
            require(scope["relative_path"] != "." and len(scope["relative_path"].split("/")) == policy["max_depth"])
    sorted_codes(traversal["stop_reasons"])
    require(set(traversal["stop_reasons"]) <= SCOPE_CODES)
    if "max_files" in traversal["stop_reasons"]:
        require(len(records) == policy["max_files"])
    if "max_entries" in traversal["stop_reasons"]:
        require(traversal["entries_seen"] == policy["max_entries"])
    require(all(s["reason"] in traversal["stop_reasons"] for s in scopes))
    if not traversal["unvisited_scope_overflow"]:
        require(set(traversal["stop_reasons"]) == {s["reason"] for s in scopes})
    has_gap = bool(scopes or traversal["unvisited_scope_overflow"])
    require(traversal["walk_complete"] == (not has_gap))
    require((type(traversal["unvisited_entry_count"]) is int and traversal["unvisited_entry_count"] == 0)
            if not has_gap else traversal["unvisited_entry_count"] is None)
    require(not traversal["stop_reasons"] if not has_gap else bool(traversal["stop_reasons"]))
