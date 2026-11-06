"""Derived advisory triage over real synthetic byte inventories; no parsing."""
import importlib.util
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from research_pipeline.library_contract import LibraryError, canonical_json, default_policy
from research_pipeline.local_library import scan_library, validate_library

ROOT = Path(__file__).resolve().parents[1]


class LibraryTriageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        self.index = self.base / "inventory"

    def scan(self, entries=None, **limits):
        for name, data in (entries or {"paper.pdf": b"%PDF-1.4\nsynthetic"}).items():
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        policy = default_policy()
        policy.update(limits)
        self.receipt = scan_library(self.source, "triage-synthetic", self.index, policy)
        self.inventory = json.loads((self.index / "inventory.json").read_bytes())
        self.records = json.loads((self.index / "files.json").read_bytes())["records"]

    def triage(self, **kwargs):
        self.assertIsNotNone(importlib.util.find_spec("research_pipeline.library_triage"),
                             "missing derived local-material triage capability")
        from research_pipeline.library_triage import triage_library
        return triage_library(self.index, **kwargs)

    def snapshot(self):
        return {str(p.relative_to(self.base)): (p.read_bytes(), p.stat().st_mtime_ns)
                for directory in (self.source, self.index) for p in directory.rglob("*") if p.is_file()}

    def command(self, *args):
        return subprocess.run([sys.executable, "-B", "-S", "-m", "research_pipeline.library_triage",
                               *map(str, args)], cwd=ROOT, capture_output=True, text=True, timeout=30)

    def test_retains_hidden_unknown_and_system_records_with_conserved_denominator(self):
        self.scan({".DS_Store": b"\0\0\0\1Bud1metadata", "Thumbs.db": b"thumbnail cache",
                   "desktop.ini": b"[.ShellClassInfo]\n", "._resource": b"\0\x05\x16\x07resource",
                   "paper.pdf": b"%PDF-1.4\n", "supp.docx": b"PK\x03\x04synthetic",
                   ".hidden.pdf": b"%PDF-1.4\n", "._paper.pdf": b"%PDF-1.4\n",
                   "unknown.data": b"measurement values"})
        before = self.snapshot()
        result = self.triage()
        self.assertEqual(result["schema_version"], "local-library-triage/1")
        self.assertFalse(result["human_reviewed"])
        self.assertFalse(result["analysis_ready"])
        self.assertEqual(result["view_status"], "advisory")
        self.assertEqual(result["counts"], {"total_record_count": 9, "system_metadata_file_count": 4,
                         "candidate_file_count": 5, "candidate_material_file_count": 4,
                         "needs_review_file_count": 1, "unsupported_or_unknown_file_count": 1})
        by_path = {r["relative_path"]: r for r in result["records"]}
        for name in (".hidden.pdf", "._paper.pdf", "paper.pdf", "supp.docx"):
            self.assertEqual(by_path[name]["category"], "candidate_material")
        self.assertEqual(by_path["unknown.data"]["category"], "needs_review")
        self.assertEqual(len(by_path), len(self.records))
        for original in self.records:
            item = by_path[original["relative_path"]]
            for key in ("file_id", "relative_path", "source_sha256", "prefix_sha256", "hash_state", "assignment_state"):
                self.assertEqual(item[key], original[key])
            self.assertTrue(item["basis"])
            self.assertEqual(item["source_verification"], "not_checked")
        self.assertEqual(self.snapshot(), before)

    def test_document_signatures_in_system_names_or_wrong_extensions_require_review(self):
        self.scan({".DS_Store": b"%PDF-1.4\n", "Thumbs.db": b"PK\x03\x04content",
                   "desktop.ini": b"\x89PNG\r\n\x1a\n", "fake.pdf": b"PK\x03\x04content",
                   "fake.docx": b"%PDF-1.4\n", "fake.txt": b"%PDF-1.4\n",
                   "fake.zip": b"%PDF-1.4\n", "html.pdf": b"<html>error</html>",
                   "._mixed": b"\0\x05\x16\x07%PDF-1.4\n"})
        result = self.triage()
        self.assertEqual(result["counts"]["system_metadata_file_count"], 0)
        self.assertEqual(result["counts"]["candidate_file_count"], 9)
        for row in result["records"]:
            self.assertEqual(row["category"], "needs_review", row)
            self.assertIn("name_content_conflict", row["basis"])

    def test_appledouble_prefix_without_magic_is_never_excluded(self):
        self.scan({"._data": b"ordinary values", "._doc.pdf": b"%PDF-1.4\n", ".hidden.txt": b"values"})
        result = self.triage()
        self.assertEqual(result["counts"]["system_metadata_file_count"], 0)
        self.assertEqual(result["counts"]["candidate_file_count"], 3)

    def test_unsupported_image_formats_are_counted_from_derived_basis(self):
        self.scan({"figure.bmp": b"BMsynthetic bitmap", "figure.webp": b"RIFFsyntheticWEBP"})
        before = self.snapshot()
        result = self.triage()
        self.assertEqual(result["counts"]["unsupported_or_unknown_file_count"], 2)
        self.assertEqual(result["counts"]["candidate_file_count"], 2)
        self.assertEqual(result["counts"]["needs_review_file_count"], 2)
        for original, derived in zip(self.records, result["records"]):
            self.assertNotIn("unsupported_format", original["issues"])
            self.assertEqual(derived["category"], "needs_review")
            self.assertEqual(derived["basis"], ["unsupported_or_unknown_format"])
            self.assertEqual(derived["issues"], original["issues"])
        self.assertEqual(self.snapshot(), before)

    def test_metadata_only_scope_is_distinct_from_actual_hash_verification(self):
        self.scan()
        metadata = self.triage(expected_sha256=self.receipt["inventory_sha256"])
        self.assertEqual(metadata["verification"]["source_integrity"], "not_checked")
        self.assertEqual(metadata["records"][0]["source_verification"], "not_checked")
        checked = self.triage(source_root=self.source, expected_sha256=self.receipt["inventory_sha256"])
        self.assertEqual(checked["verification"]["source_scope"], "inventoried_files")
        self.assertEqual(checked["verification"]["verified_file_count"], 1)
        self.assertEqual(checked["records"][0]["source_verification"], "verified")
        self.assertEqual(checked["inventory_pin"]["files_pin"], self.inventory["files_pin"])

    def test_incomplete_and_nonregular_entries_remain_candidates_needing_review(self):
        (self.source / "linked.pdf").symlink_to("outside")
        self.scan({"paper.pdf": b"%PDF-1.4\nlarge file", ".DS_Store": b"metadata-long"}, max_file_bytes=10)
        result = self.triage(source_root=self.source)
        self.assertEqual(result["counts"]["candidate_file_count"], 3)
        self.assertEqual(result["counts"]["needs_review_file_count"], 3)
        self.assertEqual(result["verification"]["source_integrity"], "partial_checked")
        self.assertTrue(all(r["source_verification"] == "not_verified" for r in result["records"]))

    def test_tampered_files_and_anchor_are_rejected(self):
        self.scan()
        with self.assertRaisesRegex(LibraryError, "inventory_anchor_mismatch"):
            self.triage(expected_sha256="0" * 64)
        (self.index / "files.json").write_bytes((self.index / "files.json").read_bytes() + b" ")
        with self.assertRaisesRegex(LibraryError, "files_pin_mismatch"):
            self.triage()

    def test_changed_source_is_rejected_only_when_requested(self):
        self.scan()
        (self.source / "paper.pdf").write_bytes(b"%PDF-1.4\nchanged")
        self.assertEqual(self.triage()["verification"]["source_integrity"], "not_checked")
        with self.assertRaisesRegex(LibraryError, "source_content_mismatch"):
            self.triage(source_root=self.source)

    def test_legacy_mapping_derivation_is_identical_and_unassigned(self):
        from research_pipeline.library_mapping import freeze_mapping, validate_mapping
        from research_pipeline.mapping_contract import derive_mapping
        self.scan({"paper.pdf": b"%PDF-1.4\n", ".DS_Store": b"metadata"})
        value = {"papers": [], "bindings": [], "proposed": []}
        before = derive_mapping(value, self.inventory, self.records)
        raw = (self.index / "inventory.json").read_bytes()
        mapping_input = self.base / "mapping-input.json"
        mapping_input.write_bytes(canonical_json({
            "schema_version": "local-library-map-input/1",
            "inventory_pin": {"library_id": self.inventory["library_id"],
                              "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                              "files_pin": self.inventory["files_pin"]},
            "papers": [], "bindings": [], "proposed": [], "declarations": []}))
        mapping = self.base / "frozen-map"
        freeze_mapping(self.index, self.receipt["inventory_sha256"], mapping_input, mapping)
        frozen_before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns)
                         for p in mapping.iterdir() if p.is_file()}
        mapping_before = validate_mapping(mapping, source_root=self.source)
        self.triage(source_root=self.source)
        after_inventory = json.loads((self.index / "inventory.json").read_bytes())
        after_records = json.loads((self.index / "files.json").read_bytes())["records"]
        self.assertEqual(derive_mapping(value, after_inventory, after_records), before)
        self.assertEqual(before["coverage"]["unassigned_file_count"], 2)
        self.assertEqual(validate_library(self.index)["metadata_integrity"], "valid")
        self.assertEqual(validate_mapping(mapping, source_root=self.source), mapping_before)
        self.assertEqual({p.name: (p.read_bytes(), p.stat().st_mtime_ns)
                          for p in mapping.iterdir() if p.is_file()}, frozen_before)

    def test_cli_creates_advisory_report_without_input_mutation(self):
        self.scan({"paper.pdf": b"%PDF-1.4\n", "unknown.data": b"values"})
        before = self.snapshot()
        out = self.base / "triage"
        run = self.command(self.index, "--out", out, "--source-root", self.source,
                           "--expected-sha256", self.receipt["inventory_sha256"])
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["review.md", "triage.json"])
        result = json.loads((out / "triage.json").read_bytes())
        self.assertEqual(result["counts"]["candidate_file_count"], 2)
        report = (out / "review.md").read_text()
        for text in ("advisory", "not a paper count", "needs_review", "inventoried_files", "unknown.data"):
            self.assertIn(text, report)
        self.assertEqual(self.snapshot(), before)

    def test_cli_refuses_existing_output_and_input_descendants(self):
        self.scan()
        existing = self.base / "existing"
        existing.mkdir()
        (existing / "sentinel").write_bytes(b"keep")
        for out in (existing, self.index / "triage", self.source / "triage"):
            args = [self.index, "--out", out, "--source-root", self.source]
            run = self.command(*args)
            self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual((existing / "sentinel").read_bytes(), b"keep")
        self.assertFalse((self.index / "triage").exists())
        self.assertFalse((self.source / "triage").exists())

    def test_cli_refuses_dangling_symlink_output(self):
        self.scan()
        out = self.base / "dangling"
        out.symlink_to(self.base / "missing")
        run = self.command(self.index, "--out", out)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertTrue(out.is_symlink())

    def test_metadata_closure_is_still_strict(self):
        self.scan()
        (self.index / "extra.json").write_bytes(b"{}")
        with self.assertRaisesRegex(LibraryError, "invalid_artifact_closure"):
            self.triage()

    def test_report_escapes_literal_filename_markup_and_newlines(self):
        name = "```\n<script>literal</script>.pdf".replace("/", "-")
        self.scan({name: b"%PDF-1.4\n"})
        out = self.base / "escaped"
        run = self.command(self.index, "--out", out)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = (out / "review.md").read_text()
        self.assertEqual(report.count("```"), 2)
        self.assertNotIn("<script>", report)
        self.assertEqual(json.loads((out / "triage.json").read_bytes())["records"][0]["relative_path"], name)

    def test_failed_publication_removes_owned_links_but_keeps_concurrent_leaf(self):
        from research_pipeline import library_triage
        self.scan()
        before = self.snapshot()
        out = self.base / "failed-out"
        original = library_triage.os.mkdir
        def concurrent(path, *args, **kwargs):
            result = original(path, *args, **kwargs)
            if Path(path).resolve() == out.resolve():
                (out / "review.md").write_bytes(b"concurrent")
            return result
        with mock.patch.object(library_triage.os, "mkdir", side_effect=concurrent):
            with self.assertRaisesRegex(LibraryError, "output_publish_failed"):
                library_triage._publish(out, self.triage(), self.index, self.source)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["review.md"])
        self.assertEqual((out / "review.md").read_bytes(), b"concurrent")
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(list(self.base.glob(".library-triage-*")))


if __name__ == "__main__":
    unittest.main()
