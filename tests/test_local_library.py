"""Synthetic, owned fixtures only: a byte inventory is not scientific extraction."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class LocalLibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        self.out = self.base / "index"

    def command(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "research_pipeline.local_library", *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True, timeout=20,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def scan(self, **overrides):
        from research_pipeline.local_library import scan_library
        from research_pipeline.library_contract import default_policy
        policy = default_policy()
        policy.update(overrides)
        receipt = scan_library(self.source, "synthetic", self.out, policy)
        return receipt, self.read("inventory.json"), self.read("files.json")["records"]

    def read(self, name):
        return json.loads((self.out / name).read_bytes())

    def repin(self, records=None, alter=None):
        from research_pipeline.library_contract import canonical_json
        if records is not None:
            (self.out / "files.json").write_bytes(canonical_json({"schema_version": "local-library-files/1", "records": records}))
        inv = self.read("inventory.json")
        data = (self.out / "files.json").read_bytes()
        inv["files_pin"] = {"path": "files.json", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
        if alter:
            alter(inv)
        (self.out / "inventory.json").write_bytes(canonical_json(inv))

    def test_default_policy_strict_types_and_caps(self):
        from research_pipeline.library_contract import LibraryError, default_policy, validate_policy, HARD_LIMITS
        original = default_policy()
        self.assertEqual(original["max_files"], 10000)
        for key, cap in HARD_LIMITS.items():
            for value in (1, original[key], cap):
                p = default_policy(); p[key] = value
                self.assertEqual(validate_policy(p)[key], value)
            for value in (0, -1, cap + 1, True, 1.0, float("inf"), "1"):
                p = default_policy(); p[key] = value
                with self.subTest(key=key, value=value), self.assertRaises(LibraryError):
                    validate_policy(p)
        for p in ({}, dict(original, unknown=1)):
            with self.assertRaises(LibraryError): validate_policy(p)
        original["max_files"] = 1
        self.assertEqual(default_policy()["max_files"], 10000)

    def test_identity_paths_and_canonical_json(self):
        from research_pipeline.library_contract import LibraryError, canonical_json, file_id
        self.assertEqual(canonical_json({"中": 1}), b'{"\\u4e2d":1}\n')
        for path in ("中/line\n.txt", "a\\b.txt", "a/x.txt", "b/x.txt"):
            expected = "file-" + hashlib.sha256(canonical_json(["lib", path])).hexdigest()
            self.assertEqual(file_id("lib", path), expected)
            self.assertNotEqual(file_id("lib2", path), expected)
        for path in ("", "/x", "a//b", "a/../b", "./x", "a/", "x\0"):
            with self.assertRaises(LibraryError): file_id("lib", path)
        for lib in ("", ".x", "中", "a" * 129, "a b"):
            with self.assertRaises(LibraryError): file_id(lib, "x")
        with self.assertRaises(LibraryError): canonical_json(float("nan"))

    def test_help_and_required_args(self):
        p = self.command("scan", "--help")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("--root", p.stdout)
        p = self.command("scan")
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, "")

    def test_single_file_round_trip_and_receipt(self):
        from research_pipeline.local_library import validate_library
        (self.source / "article.txt").write_bytes(b"synthetic, no scientific evidence\n")
        p = self.command("scan", "--root", self.source, "--library-id", "synthetic", "--out", self.out)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        receipt = json.loads(p.stdout)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["files.json", "inventory.json"])
        inv = self.read("inventory.json")
        self.assertFalse(inv["analysis_ready"]); self.assertFalse(inv["human_reviewed"])
        self.assertNotIn(str(self.source), json.dumps(inv))
        self.assertIsNone(inv["declared_search_history"])
        self.assertEqual(receipt["inventory_sha256"], hashlib.sha256((self.out / "inventory.json").read_bytes()).hexdigest())
        result = validate_library(self.out, expected_sha256=receipt["inventory_sha256"])
        self.assertEqual(result["metadata_integrity"], "valid")
        self.assertEqual(result["source_integrity"], "not_checked")
        result = validate_library(self.out, source_root=self.source)
        self.assertEqual(result["source_integrity"], "checked")
        self.assertEqual(result["source_scope"], "inventoried_files")

    def test_empty_library_and_empty_file(self):
        _, inv, records = self.scan()
        self.assertEqual(inv["scan_status"], "complete"); self.assertEqual(records, [])
        shutil.rmtree(self.out)
        (self.source / "empty").touch()
        _, _, records = self.scan()
        r = records[0]
        self.assertEqual(r["source_sha256"], hashlib.sha256(b"").hexdigest())
        self.assertEqual(r["format_probe"], {"offset": 0, "bytes_hex": "", "bytes": 0})

    def test_nested_real_paths_duplicates_and_unassigned(self):
        names = ("中/line\n.txt", "a/x.txt", "b/x.txt", "a\\b.txt")
        for i, name in enumerate(names):
            p = self.source / name; p.parent.mkdir(exist_ok=True); p.write_bytes(b"same" if i < 3 else b"other")
        _, inv, records = self.scan()
        self.assertEqual([r["relative_path"] for r in records], sorted(names))
        self.assertTrue(all(r["assignment_state"] == "unassigned" for r in records))
        self.assertEqual(len(inv["duplicate_groups"]), 1)
        self.assertEqual(len(inv["duplicate_groups"][0]["file_ids"]), 3)
        for r in records:
            self.assertEqual(r["source_sha256"], hashlib.sha256((self.source / r["relative_path"]).read_bytes()).hexdigest())

    def test_format_hints_without_parsing(self):
        from research_pipeline.library_contract import format_hints
        cases = [("x.pdf", b"junk%PDF-1.7", "pdf_header"), ("x.pdf", b"\xef\xbb\xbf \n<HTML>", "html_like"),
                 ("x.docx", b"PK\x03\x04", "zip_signature"), ("x.xlsx", b"PK\x05\x06", "extension_xlsx"),
                 ("x.png", b"\x89PNG\r\n\x1a\n", "png_magic"), ("x.jpg", b"\xff\xd8\xff", "jpeg_magic"),
                 ("x.gif", b"GIF89a", "gif_magic"), ("x.tif", b"II*\0", "tiff_magic"),
                 ("x.csv", b"a,b\n", "extension_csv"), ("x.tsv", b"a\tb", "extension_tsv"),
                 ("x.xml", b"<x>", "extension_xml"), ("x", b"", "format_unknown")]
        for name, data, hint in cases:
            with self.subTest(name=name): self.assertIn(hint, format_hints(name, data))
            (self.source / name).write_bytes(data)
        _, inv, records = self.scan()
        pdf = next(r for r in records if r["relative_path"] == "x.pdf")
        self.assertIn("extension_content_mismatch", pdf["issues"])
        self.assertEqual(inv["scan_status"], "complete")
        self.assertIn("unsupported_format", next(r for r in records if r["relative_path"] == "x")["issues"])

    def test_symlink_fifo_never_read_and_external_sentinel_unchanged(self):
        sentinel = self.base / "sentinel"; sentinel.write_bytes(b"private synthetic")
        (self.source / "link").symlink_to(sentinel)
        (self.source / "dirlink").symlink_to(self.source, target_is_directory=True)
        os.mkfifo(self.source / "pipe")
        before = sentinel.stat()
        p = self.command("scan", "--root", self.source, "--library-id", "lib", "--out", self.out)
        self.assertEqual(p.returncode, 3, p.stderr)
        records = self.read("files.json")["records"]
        self.assertEqual(len(records), 3)
        self.assertTrue(all(r["hash_state"] == "skipped" and r["bytes_read"] == 0 and r["format_probe"] is None for r in records))
        self.assertEqual(sentinel.read_bytes(), b"private synthetic")
        self.assertEqual(sentinel.stat().st_mtime_ns, before.st_mtime_ns)

    def test_output_and_root_boundaries_preserve_existing(self):
        from research_pipeline.local_library import scan_library
        from research_pipeline.library_contract import LibraryError
        self.out.mkdir(); (self.out / "sentinel").write_bytes(b"keep")
        for out in (self.out, self.source, self.source / "inside"):
            with self.assertRaises(LibraryError): scan_library(self.source, "lib", out)
        self.assertEqual((self.out / "sentinel").read_bytes(), b"keep")
        alias = self.base / "alias"; alias.symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(LibraryError): scan_library(alias, "lib", self.base / "new")
        with self.assertRaises(LibraryError): scan_library(self.source, "lib", alias / "inside")
        leaf = self.base / "leaf"; leaf.symlink_to(self.base / "missing")
        with self.assertRaises(LibraryError): scan_library(self.source, "lib", leaf)
        p = self.command("scan", "--root", alias, "--library-id", "lib", "--out", self.base / "new")
        self.assertEqual(p.returncode, 2); self.assertNotIn(str(self.base), p.stderr); self.assertNotIn("Traceback", p.stderr)

    def test_file_entry_and_depth_bounds(self):
        from research_pipeline.local_library import validate_library
        for name in ("a.txt", "b.txt", "c.txt"): (self.source / name).write_bytes(b"data")
        for policy in ({"max_files": 1}, {"max_entries": 1}):
            _, inv, records = self.scan(**policy)
            self.assertEqual(inv["scan_status"], "bounded")
            self.assertLessEqual(len(records), 1)
            self.assertFalse(inv["traversal"]["walk_complete"])
            self.assertIsNone(inv["traversal"]["unvisited_entry_count"])
            self.assertEqual(validate_library(self.out)["source_integrity"], "not_checked")
            shutil.rmtree(self.out)
        (self.source / "nested").mkdir(); (self.source / "nested" / "deep.txt").write_bytes(b"deep")
        _, inv, records = self.scan(max_depth=1)
        self.assertEqual(inv["scan_status"], "bounded")
        self.assertNotIn("nested/deep.txt", [r["relative_path"] for r in records])
        self.assertIn("max_depth", inv["traversal"]["stop_reasons"])

    def test_byte_caps_no_sentinel_read_no_prefix_duplicates(self):
        for name in ("a.txt", "b.txt"): (self.source / name).write_bytes(b"abcd")
        _, inv, records = self.scan(max_file_bytes=4)
        self.assertEqual(inv["scan_status"], "bounded")
        self.assertTrue(inv["traversal"]["walk_complete"])
        self.assertTrue(all(r["hash_state"] == "prefix" and r["bytes_read"] == 4 and r["source_sha256"] is None for r in records))
        self.assertEqual(inv["duplicate_groups"], [])
        shutil.rmtree(self.out)
        _, inv, records = self.scan(max_total_hash_bytes=4)
        self.assertEqual(inv["coverage"]["bytes_hashed"], 4)
        self.assertEqual(len(records), 2)
        self.assertEqual(sorted(r["bytes_read"] for r in records), [0, 4])

    def test_deadline_without_sleep(self):
        (self.source / "a.txt").write_bytes(b"data")
        with mock.patch("research_pipeline.local_library.time.monotonic", side_effect=[0, 2, 2, 2, 2, 2, 2]):
            _, inv, _ = self.scan(total_deadline_seconds=1)
        self.assertEqual(inv["scan_status"], "bounded")
        self.assertIn("deadline", inv["traversal"]["stop_reasons"])

    def test_changed_descriptor_clears_hash_but_counts_reads(self):
        import research_pipeline.local_library as ll
        (self.source / "a.txt").write_bytes(b"data")
        original = ll._fstat
        calls = [0]
        def altered(fd):
            s = original(fd)
            if os.path.isfile(self.source / "a.txt") and s.st_size == 4:
                calls[0] += 1
                if calls[0] == 2:
                    values = list(s); values[6] += 1
                    return os.stat_result(values)
            return s
        with mock.patch.object(ll, "_fstat", side_effect=altered):
            _, inv, records = self.scan()
        self.assertEqual(records[0]["hash_state"], "changed")
        self.assertIsNone(records[0]["source_sha256"]); self.assertIsNone(records[0]["prefix_sha256"])
        self.assertEqual(inv["coverage"]["bytes_hashed"], 4)

    def test_open_and_read_error_are_safe_partial(self):
        import research_pipeline.local_library as ll
        (self.source / "a.txt").write_bytes(b"data")
        with mock.patch.object(ll, "_read", side_effect=PermissionError("synthetic /private/path")):
            _, inv, records = self.scan()
        self.assertEqual(records[0]["hash_state"], "error")
        self.assertIn("read_error", records[0]["issues"])
        self.assertEqual(inv["scan_status"], "partial")
        self.assertNotIn("/private/path", (self.out / "files.json").read_text())

    def test_copy_move_source_verification_and_no_new_file_claim(self):
        from research_pipeline.local_library import validate_library
        (self.source / "a.txt").write_bytes(b"data")
        self.scan()
        copied = self.base / "copy"; shutil.copytree(self.source, copied)
        shutil.rmtree(self.source)
        moved = self.base / "moved"; self.out.rename(moved)
        (copied / "new.txt").write_bytes(b"new")
        r = validate_library(moved, copied)
        self.assertEqual(r["source_integrity"], "checked")
        self.assertEqual(r["source_scope"], "inventoried_files")

    def test_source_mismatch_missing_and_symlink_rejected(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError
        p = self.source / "a.txt"; p.write_bytes(b"data"); self.scan()
        p.write_bytes(b"fake")
        with self.assertRaises(LibraryError): validate_library(self.out, self.source)
        p.unlink()
        with self.assertRaises(LibraryError): validate_library(self.out, self.source)
        elsewhere = self.base / "real"; elsewhere.write_bytes(b"data"); p.symlink_to(elsewhere)
        with self.assertRaises(LibraryError): validate_library(self.out, self.source)

    def test_partial_checked_and_verification_budget_exhaustion(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError
        (self.source / "a.txt").write_bytes(b"abcdef")
        self.scan(max_file_bytes=3)
        self.assertEqual(validate_library(self.out, self.source)["source_integrity"], "partial_checked")
        shutil.rmtree(self.out)
        self.scan(total_deadline_seconds=1)
        with mock.patch("research_pipeline.local_library.time.monotonic", side_effect=[0, 2, 2, 2, 2, 2]):
            with self.assertRaisesRegex(LibraryError, "verification_budget_exhausted"):
                validate_library(self.out, self.source)

    def test_closure_and_strict_json_rejections(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError
        self.scan()
        raw = (self.out / "inventory.json").read_bytes()
        for bad in (b'{"x":1,"x":2}', b'{"x":NaN}', b'[' * 34 + b'0' + b']' * 34, b'\xff'):
            (self.out / "inventory.json").write_bytes(bad)
            with self.assertRaises(LibraryError): validate_library(self.out)
        (self.out / "inventory.json").write_bytes(raw)
        (self.out / "extra").touch()
        with self.assertRaises(LibraryError): validate_library(self.out)
        (self.out / "extra").unlink()
        saved = self.base / "saved"; (self.out / "files.json").rename(saved)
        (self.out / "files.json").symlink_to(saved)
        with self.assertRaises(LibraryError): validate_library(self.out)

    def test_repinned_forged_records_and_summary_rejected(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError
        (self.source / "a.txt").write_bytes(b"data")
        self.scan()
        original_files = (self.out / "files.json").read_bytes()
        original_inv = (self.out / "inventory.json").read_bytes()
        for key, value in (("file_id", "file-" + "0" * 64), ("relative_path", "../x"), ("bytes_read", True),
                           ("format_hints", ["extension_pdf"]), ("format_probe", {"offset": 0, "bytes_hex": "00", "bytes": 4}),
                           ("hash_state", "skipped"), ("assignment_state", "approved")):
            records = json.loads(original_files)["records"]; records[0][key] = value
            self.repin(records)
            with self.subTest(key=key), self.assertRaises(LibraryError): validate_library(self.out)
            (self.out / "files.json").write_bytes(original_files); (self.out / "inventory.json").write_bytes(original_inv)
        for alter in (lambda i: i["coverage"].update(record_count=2), lambda i: i["traversal"].update(entries_seen=True),
                      lambda i: i.update(duplicate_groups=[{"sha256": "0" * 64, "file_ids": []}]),
                      lambda i: i.update(schema_version="unknown")):
            self.repin(alter=alter)
            with self.assertRaises(LibraryError): validate_library(self.out)
            (self.out / "inventory.json").write_bytes(original_inv)

    def test_external_anchor_and_source_not_self_authenticating(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError
        (self.source / "a.txt").write_bytes(b"data")
        receipt, _, records = self.scan()
        records[0]["observed_mtime_ns"] = -100
        self.repin(records)
        self.assertEqual(validate_library(self.out)["source_integrity"], "not_checked")
        with self.assertRaises(LibraryError): validate_library(self.out, expected_sha256=receipt["inventory_sha256"])

    def test_readonly_source_snapshot_and_stable_id(self):
        from research_pipeline.local_library import validate_library
        p = self.source / "x.txt"; p.write_bytes(b"synthetic")
        def snapshot():
            return (p.read_bytes(), p.stat().st_size, p.stat().st_mtime_ns)
        before = snapshot(); _, _, records = self.scan()
        validate_library(self.out); validate_library(self.out, self.source)
        self.assertEqual(snapshot(), before)
        oldid = records[0]["file_id"]; shutil.rmtree(self.out); p.write_bytes(b"new")
        self.assertEqual(self.scan()[2][0]["file_id"], oldid)

    def test_writer_reader_same_caps_and_no_successful_publish(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        (self.source / "x.txt").write_bytes(b"synthetic")
        with mock.patch.object(ll, "FILES_JSON_LIMIT", 50):
            with self.assertRaises(LibraryError): self.scan()
        self.assertFalse(self.out.exists())
        self.scan()
        with mock.patch.object(ll, "FILES_JSON_LIMIT", 50):
            with self.assertRaises(LibraryError): ll.validate_library(self.out)

    def test_synthetic_thousand_files_engineering_conservation(self):
        from research_pipeline.local_library import validate_library
        expected = 0
        for n in range(1000):
            data = ("synthetic-%04d" % n).encode(); expected += len(data)
            (self.source / ("f%04d.txt" % n)).write_bytes(data)
        started = time.monotonic(); _, inv, records = self.scan()
        self.assertEqual(len(records), 1000)
        self.assertEqual(inv["coverage"]["bytes_hashed"], expected)
        self.assertEqual(inv["duplicate_groups"], [])
        validate_library(self.out, self.source)
        print("synthetic_1000_files_seconds=%.6f bytes=%d" % (time.monotonic() - started, expected))
        shutil.rmtree(self.out)
        _, inv, records = self.scan(max_files=20)
        self.assertEqual(len(records), 20); self.assertEqual(inv["scan_status"], "bounded")

    def test_open_error_and_initial_stat_failure_preserve_records(self):
        import research_pipeline.local_library as ll
        (self.source / "a.txt").write_bytes(b"data")
        real_open = os.open
        def denied(name, flags, *args, **kwargs):
            if name == "a.txt": raise PermissionError("synthetic")
            return real_open(name, flags, *args, **kwargs)
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "open", side_effect=denied):
            _, inv, records = self.scan()
        self.assertEqual(records[0]["issues"], ["open_error"])
        self.assertEqual(inv["scan_status"], "partial")
        shutil.rmtree(self.out)
        real_stat = os.stat
        def unavailable(name, *args, **kwargs):
            if name == "a.txt": raise FileNotFoundError("synthetic")
            return real_stat(name, *args, **kwargs)
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "stat", side_effect=unavailable):
            _, _, records = self.scan()
        self.assertEqual(records[0]["entry_kind"], "unavailable")
        self.assertIsNone(records[0]["observed_size"])
        self.assertEqual(records[0]["issues"], ["stat_error"])

    def test_post_read_stat_failure_clears_hash_as_error(self):
        import research_pipeline.local_library as ll
        (self.source / "a.txt").write_bytes(b"data")
        real_stat = os.stat; calls = [0]
        def lost_stat(name, *args, **kwargs):
            if name == "a.txt":
                calls[0] += 1
                if calls[0] == 2: raise PermissionError("synthetic")
            return real_stat(name, *args, **kwargs)
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "stat", side_effect=lost_stat):
            _, inv, records = self.scan()
        self.assertEqual(records[0]["hash_state"], "error")
        self.assertEqual(records[0]["issues"], ["stat_error"])
        self.assertEqual(inv["coverage"]["bytes_hashed"], 4)

    def test_regular_replaced_by_fifo_or_symlink_before_open_does_not_read(self):
        import research_pipeline.local_library as ll
        for replacement in ("fifo", "symlink"):
            p = self.source / "a.txt"; p.write_bytes(b"data")
            sentinel = self.base / "outside"; sentinel.write_bytes(b"outside")
            real_open = os.open; replaced = [False]
            def swap(name, flags, *args, **kwargs):
                if name == "a.txt" and not replaced[0]:
                    replaced[0] = True; p.unlink()
                    if replacement == "fifo": os.mkfifo(p)
                    else: p.symlink_to(sentinel)
                return real_open(name, flags, *args, **kwargs)
            with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "open", side_effect=swap), mock.patch.object(ll, "_read", side_effect=AssertionError("must not read")):
                _, _, records = self.scan()
            self.assertIn(records[0]["hash_state"], ("changed", "error"))
            self.assertIsNone(records[0]["source_sha256"])
            self.assertEqual(sentinel.read_bytes(), b"outside")
            p.unlink(); shutil.rmtree(self.out)

    def test_directory_open_failure_and_scope_overflow(self):
        import research_pipeline.local_library as ll
        nested = self.source / "nested"; nested.mkdir(); (nested / "a").write_bytes(b"x")
        real_scan = os.scandir; inode = nested.stat().st_ino
        def denied(fd):
            if type(fd) is int and os.fstat(fd).st_ino == inode: raise PermissionError("synthetic")
            return real_scan(fd)
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "scandir", side_effect=denied):
            _, inv, records = self.scan()
        self.assertEqual(records, []); self.assertEqual(inv["scan_status"], "partial")
        self.assertEqual(inv["traversal"]["unvisited_scopes"][0]["reason"], "open_error")
        shutil.rmtree(self.out); shutil.rmtree(nested)
        for n in range(1030): (self.source / ("d%04d" % n)).mkdir()
        _, inv, _ = self.scan(max_depth=1)
        self.assertEqual(len(inv["traversal"]["unvisited_scopes"]), 1024)
        self.assertEqual(inv["traversal"]["unvisited_scope_overflow"], 6)

    def test_publish_failure_preserves_unknown_concurrent_entries(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        (self.source / "a.txt").write_bytes(b"data")
        real_link = os.link; calls = [0]
        def interrupted(src, dst, *args, **kwargs):
            calls[0] += 1
            if calls[0] == 2:
                (self.out / "concurrent").write_bytes(b"keep")
                raise OSError("synthetic /private/error")
            return real_link(src, dst, *args, **kwargs)
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "link", side_effect=interrupted):
            with self.assertRaises(LibraryError): self.scan()
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["concurrent"])
        self.assertEqual((self.out / "concurrent").read_bytes(), b"keep")
        with self.assertRaises(LibraryError): ll.validate_library(self.out)

    def test_publish_failure_after_both_moves_rolls_back_owned_files(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        (self.source / "a.txt").write_bytes(b"data")
        original = ll._same_node
        def reject_final(a, b):
            if self.out.exists() and (self.out / "inventory.json").exists(): return False
            return original(a, b)
        with mock.patch.object(ll, "_same_node", side_effect=reject_final):
            with self.assertRaises(LibraryError): self.scan()
        self.assertFalse((self.out / "inventory.json").exists())

    def test_inventory_cap_and_strict_traversal_states(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError, summarize
        with mock.patch.object(ll, "INVENTORY_JSON_LIMIT", 20):
            with self.assertRaises(LibraryError): self.scan()
        self.assertFalse(self.out.exists())
        self.scan(); original = (self.out / "inventory.json").read_bytes()
        changes = [lambda t: t.update(walk_complete=False),
                   lambda t: t.update(unvisited_scope_overflow=1, walk_complete=False, unvisited_entry_count=None, stop_reasons=["max_depth"]),
                   lambda t: t.update(walk_complete=False, unvisited_entry_count=None, stop_reasons=["unsupported_format"],
                       unvisited_scopes=[{"relative_path": ".", "reason": "unsupported_format", "descendants_count": None}])]
        for change in changes:
            def alter(i):
                change(i["traversal"])
                i.update(summarize([], i["traversal"]))
            self.repin(alter=alter)
            with self.assertRaises(LibraryError): ll.validate_library(self.out)
            (self.out / "inventory.json").write_bytes(original)

    def test_cli_bounded_validate_exit_codes_and_safe_errors(self):
        (self.source / "a.txt").write_bytes(b"longer than four")
        p = self.command("scan", "--root", self.source, "--library-id", "lib", "--out", self.out, "--max-file-bytes", 4)
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(json.loads(p.stdout)["scan_status"], "bounded")
        self.assertEqual(self.command("validate", self.out).returncode, 0)
        p = self.command("validate", self.out, "--source-root", self.source)
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(json.loads(p.stdout)["source_integrity"], "partial_checked")
        p = self.command("validate", self.out, "--source-root", self.base / "private-missing-root")
        self.assertEqual(p.returncode, 2); self.assertEqual(p.stdout, "")
        self.assertNotIn(str(self.base), p.stderr); self.assertNotIn("Traceback", p.stderr)
        for key in ("max-files", "max-entries", "max-depth", "max-file-bytes", "max-total-hash-bytes", "total-deadline-seconds"):
            p = self.command("scan", "--root", self.source, "--library-id", "lib", "--out", self.base / "new", "--" + key, 0)
            self.assertEqual(p.returncode, 2); self.assertEqual(p.stdout, "")

    def test_stream_probe_and_actual_bytes_conservation_after_read_error(self):
        import research_pipeline.local_library as ll
        data = b"%PDF-" + b"x" * (2 * 1024 * 1024)
        (self.source / "stream.pdf").write_bytes(data)
        real_read = ll._read; requests = []
        def bounded(fd, n):
            requests.append(n)
            return real_read(fd, n)
        with mock.patch.object(ll, "_read", side_effect=bounded):
            _, inv, records = self.scan(max_file_bytes=len(data) + 1)
        self.assertTrue(all(0 < n <= 1024 * 1024 for n in requests))
        self.assertEqual(inv["coverage"]["bytes_hashed"], len(data))
        self.assertEqual(records[0]["format_probe"]["bytes_hex"], data[:1024].hex())
        self.assertEqual(records[0]["source_sha256"], hashlib.sha256(data).hexdigest())
        shutil.rmtree(self.out); requests.clear()
        def failed_after_one(fd, n):
            requests.append(n)
            if len(requests) == 2: raise OSError("synthetic")
            return real_read(fd, n)
        with mock.patch.object(ll, "_read", side_effect=failed_after_one):
            _, inv, records = self.scan()
        self.assertEqual(inv["coverage"]["bytes_hashed"], 1024 * 1024)
        self.assertEqual(records[0]["hash_state"], "error")
        self.assertIsNone(records[0]["source_sha256"]); self.assertIsNone(records[0]["prefix_sha256"])

    def test_identity_change_during_read_is_unusable(self):
        import research_pipeline.local_library as ll
        p = self.source / "a.txt"; p.write_bytes(b"data")
        real_read = ll._read; changed = [False]
        def mutating(fd, count):
            chunk = real_read(fd, count)
            if not changed[0]: changed[0] = True; p.write_bytes(b"changed bytes")
            return chunk
        with mock.patch.object(ll, "_read", side_effect=mutating):
            _, inv, records = self.scan()
        self.assertEqual(records[0]["hash_state"], "changed")
        self.assertIsNone(records[0]["source_sha256"])
        self.assertEqual(inv["coverage"]["bytes_hashed"], records[0]["bytes_read"])

    def test_final_output_closure_is_checked_before_success(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        real_link = os.link; calls = [0]
        def contaminated(src, dst, *args, **kwargs):
            result = real_link(src, dst, *args, **kwargs)
            calls[0] += 1
            if calls[0] == 2: (self.out / "concurrent").write_bytes(b"keep")
            return result
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "link", side_effect=contaminated):
            with self.assertRaises(LibraryError): self.scan()
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["concurrent"])

    def test_record_depth_and_unavailable_state_strict_even_when_repinned(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError, file_id, summarize
        (self.source / "a.txt").write_bytes(b"data")
        self.scan(max_depth=1)
        records = self.read("files.json")["records"]
        records[0]["relative_path"] = "deeper/a.txt"
        records[0]["file_id"] = file_id("synthetic", "deeper/a.txt")
        self.repin(records)
        with self.assertRaises(LibraryError): validate_library(self.out)
        records[0].update(relative_path="a.txt", file_id=file_id("synthetic", "a.txt"), entry_kind="unavailable",
                          observed_size=None, observed_mtime_ns=None, hash_state="error", bytes_read=0,
                          source_sha256=None, prefix_sha256=None, format_probe=None, issues=["read_error"])
        self.repin(records, alter=lambda i: i.update(summarize(records, i["traversal"])))
        with self.assertRaises(LibraryError): validate_library(self.out)

    def test_completed_traversal_rejects_unaccounted_entries_after_repin(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError
        (self.source / "a.txt").write_bytes(b"synthetic")
        self.scan()
        self.repin(alter=lambda i: i["traversal"].update(entries_seen=2))
        for source_root in (None, self.source):
            with self.subTest(source_root=source_root), self.assertRaises(LibraryError):
                validate_library(self.out, source_root)

    def test_repinned_resource_reasons_must_match_quota_facts(self):
        from research_pipeline.local_library import validate_library
        from research_pipeline.library_contract import LibraryError, summarize
        (self.source / "a.txt").write_bytes(b"synthetic")
        self.scan()
        files_raw = (self.out / "files.json").read_bytes()
        inventory_raw = (self.out / "inventory.json").read_bytes()
        for reason in ("max_file_bytes", "max_total_hash_bytes"):
            records = json.loads(files_raw)["records"]
            records[0].update(hash_state="prefix", prefix_sha256=records[0]["source_sha256"],
                              source_sha256=None, issues=[reason])
            self.repin(records, alter=lambda i: i.update(summarize(records, i["traversal"])))
            with self.subTest(reason=reason), self.assertRaises(LibraryError): validate_library(self.out)
            (self.out / "files.json").write_bytes(files_raw)
            (self.out / "inventory.json").write_bytes(inventory_raw)
        for reason, relative_path in (("max_files", "."), ("max_entries", "."), ("max_depth", "."), ("max_depth", "too-shallow")):
            def alter(inventory):
                traversal = inventory["traversal"]
                traversal.update(walk_complete=False, unvisited_entry_count=None, stop_reasons=[reason],
                    unvisited_scopes=[{"relative_path": relative_path, "reason": reason, "descendants_count": None}])
                inventory.update(summarize(json.loads(files_raw)["records"], traversal))
            self.repin(alter=alter)
            with self.subTest(reason=reason, path=relative_path), self.assertRaises(LibraryError): validate_library(self.out)
            (self.out / "inventory.json").write_bytes(inventory_raw)

    def test_resource_consistency_retains_partial_error_changed_and_zero_prefix(self):
        import research_pipeline.local_library as ll
        # A directory that was observed but could not be opened accounts for an
        # entry without either a file record or a successfully opened directory.
        nested = self.source / "nested"; nested.mkdir()
        real_open = os.open
        def denied(name, flags, *args, **kwargs):
            if name == "nested": raise PermissionError("synthetic")
            return real_open(name, flags, *args, **kwargs)
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "open", side_effect=denied):
            _, inv, _ = self.scan()
        self.assertEqual(inv["scan_status"], "partial")
        self.assertEqual(inv["traversal"]["entries_seen"], 1)
        self.assertEqual(inv["traversal"]["directories_opened"], 1)
        self.assertEqual(ll.validate_library(self.out)["metadata_integrity"], "valid")
        shutil.rmtree(self.out); nested.rmdir()
        for name in ("a.txt", "b.txt"): (self.source / name).write_bytes(b"abcdef")
        _, _, records = self.scan(max_total_hash_bytes=4)
        self.assertEqual(sorted(r["bytes_read"] for r in records), [0, 4])
        self.assertTrue(all(r["hash_state"] == "prefix" for r in records))
        self.assertEqual(ll.validate_library(self.out, self.source)["source_integrity"], "partial_checked")
        shutil.rmtree(self.out)
        real_read = ll._read; calls = [0]
        def read_then_error(fd, count):
            calls[0] += 1
            if calls[0] == 2: raise OSError("synthetic")
            return real_read(fd, min(count, 2))
        with mock.patch.object(ll, "_read", side_effect=read_then_error):
            _, inv, records = self.scan()
        self.assertTrue(inv["traversal"]["walk_complete"])
        self.assertEqual(inv["scan_status"], "partial")
        self.assertIn("error", [r["hash_state"] for r in records])
        self.assertEqual(ll.validate_library(self.out)["metadata_integrity"], "valid")

    def test_publication_atomically_preserves_concurrent_fixed_leaf(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        (self.source / "a.txt").write_bytes(b"synthetic")
        real_replace, real_link, real_open = os.replace, os.link, os.open
        injected = [False]
        def boundary(operation):
            def perform(src, dst, *args, **kwargs):
                if not injected[0]:
                    injected[0] = True
                    fd = real_open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=kwargs["dst_dir_fd"])
                    try: os.write(fd, b"CONCURRENT: preserve")
                    finally: os.close(fd)
                return operation(src, dst, *args, **kwargs)
            return perform
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "replace", side_effect=boundary(real_replace)), mock.patch.object(ll.os, "link", side_effect=boundary(real_link)):
            with self.assertRaises(LibraryError): self.scan()
        self.assertTrue(injected[0])
        self.assertEqual((self.out / "files.json").read_bytes(), b"CONCURRENT: preserve")
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["files.json"])

    def test_root_fstat_failure_closes_owned_descriptor(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        real_open, real_fstat = os.open, os.fstat
        captured = []
        def opened(*args, **kwargs):
            fd = real_open(*args, **kwargs); captured.append(fd); return fd
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "open", side_effect=opened), mock.patch.object(ll.os, "fstat", side_effect=OSError("synthetic")):
            with self.assertRaises(LibraryError): ll._root(self.source)
        self.assertEqual(len(captured), 1)
        try:
            real_fstat(captured[0]); closed = False
        except OSError:
            closed = True
        finally:
            if not closed: os.close(captured[0])
        self.assertTrue(closed, "owned root descriptor leaked after fstat failure")

    def test_new_output_open_or_fstat_failure_removes_owned_empty_directory(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        real_open, real_fstat = os.open, os.fstat
        for failure in ("open", "fstat"):
            output_fd = [None]
            def opened(path, *args, **kwargs):
                if os.path.realpath(path) == os.path.realpath(self.out):
                    if failure == "open": raise PermissionError("synthetic")
                    output_fd[0] = real_open(path, *args, **kwargs)
                    return output_fd[0]
                return real_open(path, *args, **kwargs)
            def stated(fd):
                if fd == output_fd[0]: raise OSError("synthetic")
                return real_fstat(fd)
            with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "open", side_effect=opened), mock.patch.object(ll.os, "fstat", side_effect=stated):
                with self.assertRaises(LibraryError): self.scan()
            with self.subTest(failure=failure):
                self.assertFalse(self.out.exists(), failure + " left owned empty output")
                self.scan()  # An unchanged retry must work.
            shutil.rmtree(self.out)

    def test_early_output_open_failure_preserves_concurrent_replacement(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        real_open = os.open
        moved = self.base / "owned-moved"
        def replaced(path, *args, **kwargs):
            if os.path.realpath(path) == os.path.realpath(self.out):
                self.out.rename(moved)
                self.out.mkdir(); (self.out / "sentinel").write_bytes(b"preserve")
                raise PermissionError("synthetic")
            return real_open(path, *args, **kwargs)
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "open", side_effect=replaced):
            with self.assertRaises(LibraryError): self.scan()
        self.assertEqual((self.out / "sentinel").read_bytes(), b"preserve")
        self.assertTrue(moved.is_dir())

    def test_publication_rollback_preserves_replaced_published_leaf(self):
        import research_pipeline.local_library as ll
        from research_pipeline.library_contract import LibraryError
        real_replace, real_link = os.replace, os.link
        calls = [0]
        def boundary(operation):
            def perform(src, dst, *args, **kwargs):
                calls[0] += 1
                if calls[0] == 2:
                    (self.out / "files.json").unlink()
                    (self.out / "files.json").write_bytes(b"replacement")
                    (self.out / "sentinel").write_bytes(b"preserve")
                    raise OSError("synthetic")
                return operation(src, dst, *args, **kwargs)
            return perform
        with mock.patch.object(ll, "_platform"), mock.patch.object(ll.os, "replace", side_effect=boundary(real_replace)), mock.patch.object(ll.os, "link", side_effect=boundary(real_link)):
            with self.assertRaises(LibraryError): self.scan()
        self.assertEqual((self.out / "files.json").read_bytes(), b"replacement")
        self.assertEqual((self.out / "sentinel").read_bytes(), b"preserve")
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["files.json", "sentinel"])


if __name__ == "__main__":
    unittest.main()
