"""Pure explicit relationship contract, with no source reading or identity claims.

Inventory/records passed to the pure APIs must already have been validated from
the same captured bytes by the public local-library validator. Raw inventory
pins are checked by library_mapping, not reconstructed from parsed JSON here.
"""
import copy
import json
import math
import re
from collections import defaultdict

from .library_contract import LibraryError, canonical_json, is_sha

JSON_BYTE_LIMIT = 32 * 1024 * 1024
JSON_DEPTH_LIMIT = 32
ARRAY_LIMIT = 100000
ATTACHMENT_LIMIT = 1024
EVIDENCE_LIMIT = 16
STRING_BYTE_LIMIT = 4096
LOCATOR_LIMIT = 2147483647
INVENTORY_BYTE_LIMIT = 4 * 1024 * 1024
FILES_BYTE_LIMIT = 256 * 1024 * 1024
INPUT_SCHEMA = "local-library-map-input/1"
OUTPUT_SCHEMA = "local-library-map/1"
INPUT_FIELDS = frozenset(("schema_version", "inventory_pin", "papers", "declarations", "bindings", "proposed"))
DERIVED_FIELDS = frozenset(("coverage", "issues", "mapping_status", "human_reviewed", "analysis_ready"))
OUTPUT_FIELDS = INPUT_FIELDS | DERIVED_FIELDS


class MappingError(ValueError):
    """Path-free, bounded diagnostic for an invalid mapping or operation."""


def _require(condition, message="invalid_mapping"):
    if not condition:
        raise MappingError(message)


def _keys(value, names):
    _require(type(value) is dict and set(value) == set(names))


def _int(value, maximum, minimum=0):
    _require(type(value) is int and minimum <= value <= maximum)


def _id(value):
    _require(type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value) is not None)


def _text(value):
    _require(type(value) is str and bool(value))
    try:
        _require(len(value.encode("utf-8")) <= STRING_BYTE_LIMIT, "string_limit_exceeded")
    except UnicodeError:
        raise MappingError("invalid_unicode") from None


def _array(value, limit=ARRAY_LIMIT):
    _require(type(value) is list and len(value) <= limit, "array_limit_exceeded")


def strict_json(data, byte_limit):
    """Decode bounded JSON without duplicate keys, nonfinite numbers or surrogates."""
    _require(type(data) is bytes and len(data) <= byte_limit, "json_size_limit_exceeded")
    try:
        text = data.decode("utf-8")
        depth = 0; quoted = False; escaped = False
        for char in text:
            if quoted:
                if escaped: escaped = False
                elif char == "\\": escaped = True
                elif char == '"': quoted = False
            elif char == '"': quoted = True
            elif char in "[{":
                depth += 1
                _require(depth <= JSON_DEPTH_LIMIT, "json_depth_exceeded")
            elif char in "]}": depth -= 1
        def pairs(items):
            result = {}
            for key, value in items:
                _require(key not in result, "duplicate_json_key")
                result[key] = value
            return result
        def invalid(_):
            raise MappingError("nonfinite_json_number")
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)
        def check(item):
            if isinstance(item, str): item.encode("utf-8")
            elif isinstance(item, float): _require(math.isfinite(item), "nonfinite_json_number")
            elif isinstance(item, dict):
                for key, child in item.items(): check(key); check(child)
            elif isinstance(item, list):
                for child in item: check(child)
        check(value)
        return value
    except (UnicodeError, ValueError, RecursionError, OverflowError) as exc:
        if isinstance(exc, MappingError): raise
        raise MappingError("invalid_json") from None


def _actor(value):
    _keys(value, ("kind", "id")); _id(value["id"])
    _require(value["kind"] in ("human", "ai"))


def _file(value, records):
    _require(type(value) is str and value in records, "unknown_file")
    return records[value]


def _source_pin(value, record, maximum):
    _keys(value, ("sha256", "bytes"))
    _require(is_sha(value["sha256"])); _int(value["bytes"], maximum)
    _require(record["entry_kind"] == "regular" and record["hash_state"] == "complete", "incomplete_source")
    _require(value["sha256"] == record["source_sha256"] and value["bytes"] == record["observed_size"], "source_pin_mismatch")


def _locator(value):
    _require(type(value) is dict)
    if value.get("kind") == "file": _keys(value, ("kind",))
    else:
        _keys(value, ("kind", "first", "last"))
        _require(value["kind"] in ("page", "line"))
        _int(value["first"], LOCATOR_LIMIT, 1); _int(value["last"], LOCATOR_LIMIT, value["first"])


def validate_input(value, inventory, records):
    """Validate and return an independent canonical ordering of explicit input."""
    try:
        strict_json(canonical_json(value), JSON_BYTE_LIMIT)
    except LibraryError:
        raise MappingError("invalid_mapping_json") from None
    _keys(value, INPUT_FIELDS); _require(value["schema_version"] == INPUT_SCHEMA, "unknown_mapping_schema")
    value = copy.deepcopy(value)
    pin = value["inventory_pin"]
    _keys(pin, ("library_id", "sha256", "bytes", "files_pin"))
    _id(pin["library_id"]); _require(is_sha(pin["sha256"]))
    _int(pin["bytes"], INVENTORY_BYTE_LIMIT)
    fp = pin["files_pin"]; _keys(fp, ("path", "sha256", "bytes"))
    _require(fp["path"] == "files.json" and is_sha(fp["sha256"]))
    _int(fp["bytes"], FILES_BYTE_LIMIT)
    _require(pin["library_id"] == inventory["library_id"] and fp == inventory["files_pin"], "inventory_pin_mismatch")
    for key in ("papers", "declarations", "bindings", "proposed"):
        _array(value[key], ARRAY_LIMIT)
    papers = {}; declarations = {}
    for paper in value["papers"]:
        _keys(paper, ("paper_id", "expects_article", "required_attachment_ids"))
        _id(paper["paper_id"]); _require(type(paper["expects_article"]) is bool)
        attachments = paper["required_attachment_ids"]; _array(attachments, ATTACHMENT_LIMIT)
        for item in attachments: _id(item)
        _require(len(set(attachments)) == len(attachments), "duplicate_attachment")
        _require(paper["paper_id"] not in papers, "duplicate_paper")
        paper["required_attachment_ids"] = sorted(attachments)
        papers[paper["paper_id"]] = paper
    for declaration in value["declarations"]:
        _keys(declaration, ("declaration_id", "actor", "text"))
        _id(declaration["declaration_id"]); _actor(declaration["actor"]); _text(declaration["text"])
        _require(declaration["actor"]["kind"] == "human")
        _require(declaration["declaration_id"] not in declarations, "duplicate_declaration")
        declarations[declaration["declaration_id"]] = declaration
    by_file = {record["file_id"]: record for record in records}
    maximum = inventory["policy"]["max_file_bytes"]
    seen_ids = set(); seen_bindings = set()
    for binding in value["bindings"]:
        _keys(binding, ("binding_id", "file_id", "source_pin", "paper_id", "role", "attachment_id", "actor", "basis"))
        _id(binding["binding_id"]); _id(binding["paper_id"])
        _require(binding["binding_id"] not in seen_ids, "duplicate_binding_id"); seen_ids.add(binding["binding_id"])
        record = _file(binding["file_id"], by_file); _source_pin(binding["source_pin"], record, maximum)
        _require(binding["paper_id"] in papers, "unknown_paper")
        _require(binding["role"] in ("article", "attachment"))
        aid = binding["attachment_id"]
        if aid is not None:
            _id(aid)
            _require(binding["role"] == "attachment" and aid in papers[binding["paper_id"]]["required_attachment_ids"])
        key = (binding["file_id"], binding["paper_id"], binding["role"], aid)
        _require(key not in seen_bindings, "duplicate_binding"); seen_bindings.add(key)
        _actor(binding["actor"])
        basis = binding["basis"]; _require(type(basis) is dict)
        if basis.get("kind") == "user_declared_layout":
            _keys(basis, ("kind", "declaration_id")); _id(basis["declaration_id"])
            _require(basis["declaration_id"] in declarations, "unknown_declaration")
        else:
            _keys(basis, ("kind", "evidence"))
            _require(basis["kind"] == "ai_source_checked" and binding["actor"]["kind"] == "ai")
            evidence = basis["evidence"]; _array(evidence, EVIDENCE_LIMIT); _require(bool(evidence))
            seen = set()
            for entry in evidence:
                _keys(entry, ("file_id", "source_pin", "locator", "statement"))
                source = _file(entry["file_id"], by_file); _source_pin(entry["source_pin"], source, maximum)
                _locator(entry["locator"]); _text(entry["statement"])
                key = (entry["file_id"], canonical_json(entry["locator"]), entry["statement"])
                _require(key not in seen, "duplicate_evidence"); seen.add(key)
            evidence.sort(key=lambda e: (e["file_id"], canonical_json(e["locator"]), e["statement"]))
    proposed_seen = set()
    for proposed in value["proposed"]:
        _keys(proposed, ("file_id", "paper_id", "role", "reason"))
        _file(proposed["file_id"], by_file); _id(proposed["paper_id"]); _text(proposed["reason"])
        _require(proposed["paper_id"] in papers and proposed["role"] in ("article", "attachment"))
        key = (proposed["file_id"], proposed["paper_id"], proposed["role"])
        _require(key not in proposed_seen, "duplicate_proposed"); proposed_seen.add(key)
    value["papers"].sort(key=lambda p: p["paper_id"])
    value["declarations"].sort(key=lambda d: d["declaration_id"])
    value["bindings"].sort(key=lambda b: b["binding_id"])
    value["proposed"].sort(key=lambda p: (p["file_id"], p["paper_id"], p["role"]))
    return value


def derive_mapping(value, inventory, records):
    """Derive coverage/conflicts without erasing the explicitly bound portion."""
    by_file = defaultdict(list); by_paper = defaultdict(list)
    for binding in value["bindings"]:
        by_file[binding["file_id"]].append(binding)
        by_paper[binding["paper_id"]].append(binding)
    issues = {}
    def issue(code, papers=(), files=(), attachment=None):
        item = {"code": code, "paper_ids": sorted(set(papers)), "file_ids": sorted(set(files)), "attachment_id": attachment}
        issues[canonical_json(item)] = item
    for record in records:
        fid = record["file_id"]
        if not by_file[fid]: issue("unassigned_file", files=[fid])
        if record["hash_state"] != "complete": issue("source_incomplete", files=[fid])
    for proposed in value["proposed"]:
        issue("proposed_binding", [proposed["paper_id"]], [proposed["file_id"]])
    for paper in value["papers"]:
        pid = paper["paper_id"]; bindings = by_paper[pid]
        articles = [b for b in bindings if b["role"] == "article"]
        if paper["expects_article"] and not articles: issue("missing_article", [pid])
        if len(articles) > 1: issue("multiple_articles", [pid], [b["file_id"] for b in articles])
        attachments = {b["attachment_id"] for b in bindings if b["role"] == "attachment"}
        for aid in paper["required_attachment_ids"]:
            if aid not in attachments: issue("missing_attachment", [pid], attachment=aid)
    for fid, bindings in by_file.items():
        articles = {b["paper_id"] for b in bindings if b["role"] == "article"}
        attachments = {b["paper_id"] for b in bindings if b["role"] == "attachment"}
        if len(articles) > 1: issue("shared_article", articles, [fid])
        if len(attachments) > 1: issue("shared_attachment", attachments, [fid])
        if articles and attachments: issue("conflicting_roles", articles | attachments, [fid])
    if inventory["scan_status"] != "complete": issue("capture_incomplete")
    ordered = sorted(issues.values(), key=lambda i: (i["code"], i["paper_ids"], i["file_ids"], i["attachment_id"] or ""))
    blocking = [i for i in ordered if i["code"] != "shared_attachment"]
    assigned = sum(bool(by_file[r["file_id"]]) for r in records)
    return {"coverage": {"file_count": len(records), "binding_count": len(value["bindings"]),
                         "paper_count": len(value["papers"]), "assigned_file_count": assigned,
                         "unassigned_file_count": len(records) - assigned,
                         "source_incomplete_file_count": sum(r["hash_state"] != "complete" for r in records),
                         "proposed_count": len(value["proposed"]),
                         "unresolved_paper_count": len({p for i in blocking for p in i["paper_ids"]})},
            "issues": ordered, "mapping_status": "unresolved" if blocking else "resolved"}
