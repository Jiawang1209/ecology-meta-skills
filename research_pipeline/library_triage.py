"""Derived advisory local-material triage; no parsing, assignment or approval."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile

from . import local_library
from .library_contract import LibraryError, canonical_json, require


_SYSTEM_NAMES = frozenset((".ds_store", "thumbs.db", "desktop.ini"))
_SIGNATURES = frozenset(("pdf_header", "zip_signature", "png_magic", "jpeg_magic",
                         "gif_magic", "tiff_magic", "html_like"))
_EXPECTED = {".pdf": {"pdf_header"}, ".docx": {"zip_signature"}, ".xlsx": {"zip_signature"},
             ".zip": {"zip_signature"}, ".png": {"png_magic"}, ".jpg": {"jpeg_magic"},
             ".jpeg": {"jpeg_magic"}, ".gif": {"gif_magic"}, ".tif": {"tiff_magic"},
             ".tiff": {"tiff_magic"}, ".html": {"html_like"}, ".htm": {"html_like"}}
_TEXT_EXTENSIONS = frozenset((".txt", ".csv", ".tsv", ".xml"))


def _category(record):
    """Use captured name/prefix evidence only; a candidate is not certified format."""
    name = PurePosixPath(record["relative_path"]).name
    hints = set(record["format_hints"])
    signatures = hints & _SIGNATURES
    probe = record["format_probe"]
    prefix = bytes.fromhex(probe["bytes_hex"]) if probe is not None else b""
    appledouble = prefix.startswith(b"\x00\x05\x16\x07")
    system_name = name.casefold() in _SYSTEM_NAMES
    if record["entry_kind"] != "regular" or record["hash_state"] != "complete":
        return "needs_review", ["source_entry_incomplete_or_unread"]
    if (system_name or appledouble) and signatures:
        return "needs_review", ["name_content_conflict"]
    if appledouble:
        return "system_metadata", ["appledouble_magic_observed"]
    if system_name:
        return "system_metadata", ["known_system_basename_no_document_signature_observed"]
    ext = record["extension"]
    expected = _EXPECTED.get(ext, set())
    if signatures and (not expected or not signatures <= expected):
        return "needs_review", ["name_content_conflict"]
    if expected:
        if not signatures:
            return "needs_review", ["expected_format_signature_not_observed"]
        return "candidate_material", ["extension_and_prefix_hint_only"]
    if ext in _TEXT_EXTENSIONS:
        return "candidate_material", ["extension_hint_only"]
    return "needs_review", ["unsupported_or_unknown_format"]


def triage_library(inventory_dir, *, source_root=None, expected_sha256=None):
    """Retain all strict local-library/1 records in a separate advisory projection.

    Metadata integrity never implies that current source bytes were checked.
    Optional source checks use the existing validator and its bounded scope.
    """
    inventory, records, raw = local_library._metadata(inventory_dir, expected_sha256)
    anchor = hashlib.sha256(raw).hexdigest()
    verification = local_library.validate_library(inventory_dir, source_root, anchor)
    # Pin both classification and source verification to the same captured index.
    local_library._metadata(inventory_dir, anchor)
    rows = []
    for record in records:
        category, basis = _category(record)
        row = {key: record[key] for key in ("file_id", "relative_path", "entry_kind", "observed_size",
               "source_sha256", "prefix_sha256", "hash_state", "format_hints", "issues", "assignment_state")}
        row.update(category=category, basis=basis,
                   source_verification=("not_checked" if source_root is None else
                                        "verified" if record["hash_state"] == "complete" else "not_verified"))
        rows.append(row)
    system = sum(r["category"] == "system_metadata" for r in rows)
    candidate = sum(r["category"] == "candidate_material" for r in rows)
    needs_review = sum(r["category"] == "needs_review" for r in rows)
    return {"schema_version": "local-library-triage/1", "view_status": "advisory",
            "human_reviewed": False, "analysis_ready": False,
            "inventory_pin": {"library_id": inventory["library_id"], "sha256": anchor, "bytes": len(raw),
                              "files_pin": dict(inventory["files_pin"])},
            "verification": verification,
            "traversal": inventory["traversal"],
            "candidate_denominator": "inventoried records excluding identified system metadata; not a paper count",
            "counts": {"total_record_count": len(rows), "system_metadata_file_count": system,
                       "candidate_file_count": len(rows) - system, "candidate_material_file_count": candidate,
                       "needs_review_file_count": needs_review,
                       "unsupported_or_unknown_file_count": sum(
                           "unsupported_or_unknown_format" in r["basis"] for r in rows)},
            "limitations": ["advisory classification from captured names and at most 1024 prefix bytes",
                            "candidate files are not accepted papers or confirmed scientific materials",
                            "system-name rules are hints; no files are removed or assigned",
                            "no PDF/Office parsing, network access or scientific validation",
                            "source verification covers inventoried complete hashes only; no new-file discovery"],
            "records": rows}


def _review(result):
    """Escape arbitrary filenames as JSON strings rather than Markdown markup."""
    counts = result["counts"]
    lines = ["# Local material review", "", "Status: advisory; human_reviewed=false; analysis_ready=false.", "",
             result["candidate_denominator"], "",
             "Total records: {total_record_count}; system metadata: {system_metadata_file_count}; "
             "candidate files: {candidate_file_count}; candidate material hints: {candidate_material_file_count}; "
             "needs_review: {needs_review_file_count}; unsupported/unknown needing review: "
             "{unsupported_or_unknown_file_count}.".format(**counts), "",
             "Verification: " + json.dumps(result["verification"], sort_keys=True, ensure_ascii=True), "",
             "Inventory anchor: " + result["inventory_pin"]["sha256"], "",
             *["- " + text for text in result["limitations"]], "", "## All retained records", "",
             "Paths and fields below are JSON-escaped literal data.", "", "```jsonl"]
    for row in result["records"]:
        # JSON encoding escapes controls; escape <, > and backticks so hostile
        # filenames cannot close this report's fence or form HTML markup.
        text = json.dumps(row, sort_keys=True, ensure_ascii=True)
        lines.append(text.replace("`", "\\u0060").replace("<", "\\u003c").replace(">", "\\u003e"))
    lines.extend(["```", ""])
    return "\n".join(lines).encode("utf-8")


def _publish(out, result, inventory_dir, source_root):
    """Publish two files into a new directory, never replacing existing leaves."""
    real_index, fd = local_library._root(inventory_dir)
    os.close(fd)
    target = local_library._output(out, real_index)
    if source_root is not None:
        real_source, fd = local_library._root(source_root)
        os.close(fd)
        local_library._output(out, real_source)
    stage = None
    stage_fd = None
    out_fd = None
    node = None
    staged = {}
    published = {}
    success = False
    try:
        stage = Path(tempfile.mkdtemp(prefix=".library-triage-", dir=target.parent))
        stage_fd = os.open(stage, local_library._directory_flags())
        for name, data in (("triage.json", canonical_json(result)), ("review.md", _review(result))):
            with open(stage / name, "xb") as stream:
                observed = os.fstat(stream.fileno())
                staged[name] = (observed.st_dev, observed.st_ino)
                stream.write(data)
        os.mkdir(target)
        node = os.lstat(target)
        out_fd = os.open(target, local_library._directory_flags())
        require(local_library._same_node(node, os.fstat(out_fd)), "output_concurrently_modified")
        for name in staged:
            os.link(name, name, src_dir_fd=stage_fd, dst_dir_fd=out_fd, follow_symlinks=False)
            published[name] = staged[name]
        require(local_library._same_node(node, os.lstat(target)), "output_concurrently_modified")
        success = True
    except OSError:
        raise LibraryError("output_publish_failed") from None
    finally:
        if out_fd is not None:
            if not success:
                local_library._cleanup_files(out_fd, published)
            os.close(out_fd)
        if node is not None and not success:
            try:
                if local_library._same_node(node, os.lstat(target)):
                    os.rmdir(target)
            except OSError:
                pass
        if stage_fd is not None:
            local_library._cleanup_files(stage_fd, staged)
            os.close(stage_fd)
        if stage is not None:
            try:
                os.rmdir(stage)
            except OSError:
                pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory_dir")
    parser.add_argument("--out", required=True, help="new directory outside the inventory and selected source")
    parser.add_argument("--source-root")
    parser.add_argument("--expected-sha256")
    args = parser.parse_args(argv)
    try:
        result = triage_library(args.inventory_dir, source_root=args.source_root, expected_sha256=args.expected_sha256)
        _publish(args.out, result, args.inventory_dir, args.source_root)
        sys.stdout.write(canonical_json({"view_status": "advisory", "counts": result["counts"],
                                        "verification": result["verification"]}).decode("ascii"))
        return 0
    except LibraryError as exc:
        sys.stderr.write("error: " + str(exc) + "\n")
        return 2
    except OSError:
        sys.stderr.write("error: filesystem_operation_failed\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
