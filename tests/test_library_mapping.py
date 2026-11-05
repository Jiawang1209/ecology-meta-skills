"""Synthetic explicit mappings; no network, PDF semantics, or human review claims."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from research_pipeline.library_contract import canonical_json, default_policy
from research_pipeline.local_library import scan_library, validate_library

ROOT = Path(__file__).resolve().parents[1]


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "a.txt").write_bytes(b"article")
        (self.source / "s.csv").write_bytes(b"x,y\n")
        self.index = self.base / "index"
        self.out = self.base / "map"
        self.input = self.base / "input.json"
        self.scan()

    def scan(self, **limits):
        policy = default_policy(); policy.update(limits)
        scan_library(self.source, "synthetic", self.index, policy)
        validate_library(self.index)
        self.inventory = json.loads((self.index / "inventory.json").read_bytes())
        self.records = json.loads((self.index / "files.json").read_bytes())["records"]
        self.raw = (self.index / "inventory.json").read_bytes()
        self.sha = hashlib.sha256(self.raw).hexdigest()

    def pin(self, record):
        return {"sha256": record["source_sha256"], "bytes": record["observed_size"]}

    def value(self):
        return {"schema_version": "local-library-map-input/1",
                "inventory_pin": {"library_id": "synthetic", "sha256": self.sha,
                                  "bytes": len(self.raw), "files_pin": copy.deepcopy(self.inventory["files_pin"])},
                "papers": [{"paper_id": "paper-A", "expects_article": True,
                            "required_attachment_ids": ["supp"]}],
                "declarations": [{"declaration_id": "D", "actor": {"kind": "human", "id": "user"},
                                  "text": "正文 a.txt；附件 s.csv。"}],
                "bindings": [self.binding(r, role, bid, aid) for r, (role, bid, aid) in zip(
                    self.records, [("article", "b1", None), ("attachment", "b2", "supp")])],
                "proposed": []}

    def binding(self, record, role, bid, attachment=None, paper="paper-A"):
        return {"binding_id": bid, "file_id": record["file_id"], "source_pin": self.pin(record),
                "paper_id": paper, "role": role, "attachment_id": attachment,
                "actor": {"kind": "ai", "id": "agent"},
                "basis": {"kind": "user_declared_layout", "declaration_id": "D"}}

    def save(self, value=None):
        self.input.write_bytes(canonical_json(self.value() if value is None else value))

    def command(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "research_pipeline.library_mapping", *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True, timeout=30)

    def test_validate_explicit_flat_map_returns_canonical_input(self):
        from research_pipeline.mapping_contract import validate_input
        value = self.value(); original = copy.deepcopy(value)
        value["bindings"].reverse()
        result = validate_input(value, self.inventory, self.records)
        self.assertEqual(result, original)
        self.assertEqual(value["bindings"], list(reversed(original["bindings"])))
        self.assertEqual(result["bindings"][0]["actor"]["kind"], "ai")

    def test_actor_cannot_be_upgraded(self):
        from research_pipeline.mapping_contract import MappingError, validate_input
        value = self.value()
        value["bindings"][0]["basis"] = {"kind": "ai_source_checked", "evidence": [
            {"file_id": self.records[0]["file_id"], "source_pin": self.pin(self.records[0]),
             "locator": {"kind": "file"}, "statement": "实际来源中明确关系。\n保留原文"}]}
        self.assertEqual(validate_input(value, self.inventory, self.records), value)
        value["bindings"][0]["actor"]["kind"] = "human"
        with self.assertRaises(MappingError): validate_input(value, self.inventory, self.records)

    def test_input_rejection_matrix(self):
        from research_pipeline.mapping_contract import MappingError, validate_input
        def at(path, item):
            value = self.value(); target = value
            for key in path[:-1]: target = target[key]
            target[path[-1]] = item
            return value
        invalid = [at(["schema_version"], "unknown"), at(["inventory_pin", "bytes"], True),
                   at(["inventory_pin", "sha256"], "A" * 64), at(["inventory_pin", "library_id"], "other"),
                   at(["inventory_pin", "files_pin", "bytes"], 0), at(["inventory_pin", "extra"], 1),
                   at(["papers", 0, "paper_id"], "x" * 129), at(["papers", 0, "expects_article"], 1),
                   at(["papers", 0, "required_attachment_ids"], ["supp", "supp"]),
                   at(["declarations", 0, "actor", "kind"], "ai"), at(["declarations", 0, "text"], ""),
                   at(["declarations", 0, "text"], "\ud800"),
                   at(["bindings", 0, "paper_id"], "unknown"), at(["bindings", 0, "file_id"], "a.txt"),
                   at(["bindings", 0, "source_pin", "sha256"], "0" * 64),
                   at(["bindings", 0, "source_pin", "bytes"], True),
                   at(["bindings", 0, "attachment_id"], "supp"),
                   at(["bindings", 1, "attachment_id"], "unknown"),
                   at(["bindings", 0, "basis", "declaration_id"], "unknown"),
                   at(["bindings", 0, "basis"], {"kind": "ai_source_checked", "evidence": []}),
                   at(["bindings", 1, "binding_id"], "b1"),
                   at(["proposed"], [{"file_id": "unknown", "paper_id": "paper-A", "role": "article", "reason": "x"}])]
        for collection in ("papers", "declarations"):
            for conflicting in (False, True):
                value = self.value(); extra = copy.deepcopy(value[collection][0])
                if conflicting: extra["expects_article" if collection == "papers" else "text"] = False if collection == "papers" else "other"
                value[collection].append(extra); invalid.append(value)
        value = self.value(); duplicate = copy.deepcopy(value["bindings"][0]); duplicate["binding_id"] = "new"
        value["bindings"].append(duplicate); invalid.append(value)
        for key in self.value():
            value = self.value(); del value[key]; invalid.append(value)
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(MappingError):
                validate_input(value, self.inventory, self.records)

    def test_evidence_locators_and_duplicates(self):
        from research_pipeline.mapping_contract import MappingError, validate_input
        record = self.records[1]
        evidence = {"file_id": record["file_id"], "source_pin": self.pin(record),
                    "locator": {"kind": "line", "first": 1, "last": 2}, "statement": "原文\n关系"}
        value = self.value(); value["bindings"][0]["basis"] = {"kind": "ai_source_checked", "evidence": [evidence]}
        self.assertEqual(validate_input(value, self.inventory, self.records), value)
        for locator in ({"kind": "page", "first": 0, "last": 1}, {"kind": "line", "first": 2, "last": 1},
                        {"kind": "file", "first": 1}, {"kind": "url"}, {"kind": "page", "first": True, "last": 1},
                        {"kind": "line", "first": 1, "last": 2147483648}):
            bad = copy.deepcopy(value); bad["bindings"][0]["basis"]["evidence"][0]["locator"] = locator
            with self.subTest(locator=locator), self.assertRaises(MappingError): validate_input(bad, self.inventory, self.records)
        value["bindings"][0]["basis"]["evidence"].append(copy.deepcopy(evidence))
        with self.assertRaises(MappingError): validate_input(value, self.inventory, self.records)

    def test_strict_json_rejects_duplicate_nonfinite_unicode_and_limits(self):
        from research_pipeline import mapping_contract as c
        self.assertEqual(c.strict_json(b'{"x": [1]}', 100), {"x": [1]})
        for data in (b'{"x":1,"x":2}', b'NaN', b'Infinity', b'1e999', b'"\xff"', b'"\\ud800"', b'{} trailing'):
            with self.subTest(data=data), self.assertRaises(c.MappingError): c.strict_json(data, 100)
        with self.assertRaises(c.MappingError): c.strict_json(b'{}', 1)
        with mock.patch.object(c, "JSON_DEPTH_LIMIT", 2):
            with self.assertRaises(c.MappingError): c.strict_json(b'[[[]]]', 100)
        for constant, limit in (("ARRAY_LIMIT", 1), ("STRING_BYTE_LIMIT", 2), ("ATTACHMENT_LIMIT", 0), ("JSON_BYTE_LIMIT", 1)):
            with mock.patch.object(c, constant, limit), self.assertRaises(c.MappingError):
                c.validate_input(self.value(), self.inventory, self.records)

    def test_incomplete_source_cannot_be_assigned_but_can_be_proposed(self):
        from research_pipeline.mapping_contract import MappingError, validate_input
        shutil.rmtree(self.index); self.scan(max_file_bytes=5)
        value = self.value()
        with self.assertRaises(MappingError): validate_input(value, self.inventory, self.records)
        value["bindings"] = []
        value["proposed"] = [{"file_id": self.records[0]["file_id"], "paper_id": "paper-A", "role": "article", "reason": "待核验"}]
        self.assertEqual(validate_input(value, self.inventory, self.records), value)

    def derive(self, value):
        from research_pipeline.mapping_contract import derive_mapping, validate_input
        return derive_mapping(validate_input(value, self.inventory, self.records), self.inventory, self.records)

    def issue(self, code, papers=(), files=(), attachment=None):
        return {"code": code, "paper_ids": sorted(set(papers)), "file_ids": sorted(set(files)), "attachment_id": attachment}

    def test_resolved_coverage_and_order_independent_derivation(self):
        value = self.value(); original = copy.deepcopy(value)
        result = self.derive(value)
        self.assertEqual(result, {"mapping_status": "resolved", "issues": [], "coverage": {
            "file_count": 2, "binding_count": 2, "paper_count": 1, "assigned_file_count": 2,
            "unassigned_file_count": 0, "source_incomplete_file_count": 0, "proposed_count": 0,
            "unresolved_paper_count": 0}})
        value["bindings"].reverse(); value["papers"].reverse()
        self.assertEqual(self.derive(value), result)
        self.assertEqual(original["bindings"], list(reversed(value["bindings"])))

    def test_missing_and_conflict_matrix(self):
        a, s = [r["file_id"] for r in self.records]
        cases = []
        value = self.value(); value["bindings"] = []
        cases.append((value, [self.issue("missing_article", ["paper-A"]), self.issue("missing_attachment", ["paper-A"], attachment="supp"),
                              self.issue("unassigned_file", files=[a]), self.issue("unassigned_file", files=[s])], 1))
        value = self.value(); value["bindings"][1].update(role="article", attachment_id=None)
        cases.append((value, [self.issue("multiple_articles", ["paper-A"], [a, s]),
                              self.issue("missing_attachment", ["paper-A"], attachment="supp")], 1))
        value = self.value(); value["papers"].append({"paper_id": "paper-B", "expects_article": True, "required_attachment_ids": []})
        value["bindings"].append(self.binding(self.records[0], "article", "b3", paper="paper-B"))
        cases.append((value, [self.issue("shared_article", ["paper-A", "paper-B"], [a])], 2))
        value = self.value(); value["bindings"].append(self.binding(self.records[0], "attachment", "b3", "supp"))
        cases.append((value, [self.issue("conflicting_roles", ["paper-A"], [a])], 1))
        value = self.value(); value["proposed"] = [
            {"file_id": a, "paper_id": "paper-A", "role": "article", "reason": "尚未确定"},
            {"file_id": a, "paper_id": "paper-A", "role": "attachment", "reason": "另一建议"}]
        cases.append((value, [self.issue("proposed_binding", ["paper-A"], [a])], 1))
        for value, issues, unresolved_count in cases:
            expected = sorted(issues, key=lambda i: (i["code"], i["paper_ids"], i["file_ids"], i["attachment_id"] or ""))
            with self.subTest(expected=expected):
                result = self.derive(value)
                self.assertEqual(result["issues"], expected)
                self.assertEqual(result["mapping_status"], "unresolved")
                self.assertEqual(result["coverage"]["unresolved_paper_count"], unresolved_count)
                self.assertEqual(result["coverage"]["assigned_file_count"], len({b["file_id"] for b in value["bindings"]}))

    def test_shared_attachment_is_only_nonblocking_issue(self):
        (self.source / "a.txt").unlink(); shutil.rmtree(self.index); self.scan()
        value = self.value(); value["papers"] = [
            {"paper_id": "paper-A", "expects_article": False, "required_attachment_ids": ["supp-A"]},
            {"paper_id": "paper-B", "expects_article": False, "required_attachment_ids": ["data-B"]}]
        value["bindings"] = [self.binding(self.records[0], "attachment", "bind-A", "supp-A"),
                             self.binding(self.records[0], "attachment", "bind-B", "data-B", "paper-B")]
        result = self.derive(value)
        self.assertEqual(result["issues"], [self.issue("shared_attachment", ["paper-A", "paper-B"], [self.records[0]["file_id"]])])
        self.assertEqual(result["mapping_status"], "resolved")
        self.assertEqual(result["coverage"], {"file_count": 1, "binding_count": 2, "paper_count": 2,
                         "assigned_file_count": 1, "unassigned_file_count": 0, "source_incomplete_file_count": 0,
                         "proposed_count": 0, "unresolved_paper_count": 0})

    def test_partial_mapping_keeps_explicit_paper_and_unknown_capture(self):
        shutil.rmtree(self.index); self.scan(max_file_bytes=5)
        value = self.value(); value["bindings"] = [self.binding(self.records[1], "article", "b2")]
        value["papers"][0]["required_attachment_ids"] = []
        value["proposed"] = [{"file_id": self.records[0]["file_id"], "paper_id": "paper-A", "role": "article", "reason": "待完整来源"}]
        result = self.derive(value)
        self.assertEqual(result["issues"], [self.issue("capture_incomplete"),
             self.issue("proposed_binding", ["paper-A"], [self.records[0]["file_id"]]),
             self.issue("source_incomplete", files=[self.records[0]["file_id"]]),
             self.issue("unassigned_file", files=[self.records[0]["file_id"]])])
        self.assertEqual(result["coverage"]["binding_count"], 1)
        value["papers"].append({"paper_id": "paper-B", "expects_article": True, "required_attachment_ids": ["missing"]})
        result = self.derive(value)
        self.assertIn(self.issue("missing_attachment", ["paper-B"], attachment="missing"), result["issues"])
        self.assertEqual(result["coverage"]["binding_count"], 1)

    def test_empty_mapping_and_empty_library_resolved(self):
        for p in self.source.iterdir(): p.unlink()
        shutil.rmtree(self.index); self.scan()
        value = self.value(); value.update(papers=[], bindings=[], declarations=[])
        result = self.derive(value)
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["mapping_status"], "resolved")
        self.assertEqual(set(result["coverage"].values()), {0})

    def freeze(self, value=None, source=None):
        from research_pipeline.library_mapping import freeze_mapping
        self.save(value)
        return freeze_mapping(self.index, self.sha, self.input, self.out, source)

    def test_freeze_then_metadata_validate(self):
        from research_pipeline.library_mapping import validate_mapping
        receipt = self.freeze()
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["library", "mapping.json"])
        self.assertEqual(sorted(p.name for p in (self.out / "library").iterdir()), ["files.json", "inventory.json"])
        for name in ("inventory.json", "files.json"):
            self.assertEqual((self.index / name).read_bytes(), (self.out / "library" / name).read_bytes())
        raw = (self.out / "mapping.json").read_bytes()
        self.assertEqual(receipt["mapping_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(receipt["mapping_bytes"], len(raw))
        self.assertEqual(receipt["inventory_sha256"], self.sha)
        self.assertEqual(receipt["inventory_bytes"], len(self.raw))
        self.assertEqual(receipt, validate_mapping(self.out))
        self.assertEqual(set(receipt), {"mapping_sha256", "mapping_bytes", "inventory_sha256", "inventory_bytes",
                         "metadata_integrity", "mapping_status", "source_integrity", "source_scope", "verified_file_count",
                         "unverified_file_count", "unverified_reasons", "unvisited_entry_count", "human_reviewed", "analysis_ready"})
        self.assertEqual(receipt["source_integrity"], "not_checked")
        for key in ("source_scope", "verified_file_count", "unverified_file_count", "unvisited_entry_count"):
            self.assertIsNone(receipt[key])
        self.assertEqual(receipt["unverified_reasons"], [])
        self.assertFalse(receipt["human_reviewed"]); self.assertFalse(receipt["analysis_ready"])
        shutil.rmtree(self.index); shutil.rmtree(self.source)
        self.assertEqual(validate_mapping(self.out), receipt)
        self.assertEqual(raw, canonical_json(json.loads(raw)))

    def test_cli_exit_resolved_unresolved_and_missing_args(self):
        self.save()
        for args, expected in [((), 2), (("freeze",), 2), (("validate",), 2), (("--help",), 0), (("freeze", "--help"), 0)]:
            p = self.command(*args); self.assertEqual(p.returncode, expected, p.stderr)
            if expected == 2: self.assertEqual(p.stdout, "")
        args = ("freeze", "--inventory", self.index, "--expected-inventory-sha256", self.sha, "--input", self.input, "--out", self.out)
        p = self.command(*args); self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["source_integrity"], "not_checked")
        p = self.command("validate", self.out); self.assertEqual(p.returncode, 0, p.stderr)
        shutil.rmtree(self.out)
        value = self.value(); value["bindings"] = []; self.save(value)
        p = self.command(*args); self.assertEqual(p.returncode, 3, p.stderr)
        p = self.command("validate", self.out); self.assertEqual(p.returncode, 3, p.stderr)

    def test_strict_package_closure_and_types(self):
        from research_pipeline.library_mapping import validate_mapping
        from research_pipeline.mapping_contract import MappingError
        self.freeze()
        for relative in ("extra", "library/extra"):
            path = self.out / relative; path.write_bytes(b"sentinel")
            with self.subTest(relative=relative), self.assertRaises(MappingError): validate_mapping(self.out)
            path.unlink()
        for relative in ("mapping.json", "library/inventory.json", "library/files.json", "library"):
            path = self.out / relative; moved = self.base / "moved"; path.rename(moved)
            with self.subTest(relative=relative), self.assertRaises(MappingError): validate_mapping(self.out)
            path.symlink_to(moved, target_is_directory=moved.is_dir())
            with self.assertRaises(MappingError): validate_mapping(self.out)
            path.unlink(); moved.rename(path)
        self.assertEqual(validate_mapping(self.out)["metadata_integrity"], "valid")

    def test_input_fifo_and_symlink_fail_without_hanging(self):
        from research_pipeline.library_mapping import freeze_mapping
        from research_pipeline.mapping_contract import MappingError
        self.save(); original = self.base / "original"; self.input.rename(original)
        self.input.symlink_to(original)
        with self.assertRaises(MappingError): freeze_mapping(self.index, self.sha, self.input, self.out)
        self.input.unlink(); os.mkfifo(self.input)
        p = self.command("freeze", "--inventory", self.index, "--expected-inventory-sha256", self.sha, "--input", self.input, "--out", self.out)
        self.assertEqual(p.returncode, 2); self.assertEqual(p.stdout, ""); self.assertNotIn(str(self.base), p.stderr)
        self.assertFalse(self.out.exists())

    def test_valid_noncanonical_inventory_is_pinned_as_original_bytes(self):
        from research_pipeline.library_mapping import freeze_mapping, validate_mapping
        from research_pipeline.mapping_contract import MappingError
        raw = json.dumps(self.inventory, ensure_ascii=False, indent=2).encode("utf-8")
        (self.index / "inventory.json").write_bytes(raw); self.raw = raw; self.sha = hashlib.sha256(raw).hexdigest()
        self.freeze()
        self.assertEqual((self.out / "library/inventory.json").read_bytes(), raw)
        self.assertEqual(validate_mapping(self.out)["inventory_sha256"], self.sha)
        canonical = canonical_json(self.inventory)
        value = self.value(); value["inventory_pin"].update(sha256=hashlib.sha256(canonical).hexdigest(), bytes=len(canonical))
        self.save(value)
        with self.assertRaises(MappingError): freeze_mapping(self.index, self.sha, self.input, self.base / "bad")
        mapping = json.loads((self.out / "mapping.json").read_bytes()); mapping["inventory_pin"] = value["inventory_pin"]
        (self.out / "mapping.json").write_bytes(canonical_json(mapping))
        with self.assertRaises(MappingError): validate_mapping(self.out)

    def test_forged_derived_fields_and_invalid_library_rejected(self):
        from research_pipeline.library_mapping import validate_mapping
        from research_pipeline.mapping_contract import MappingError
        self.freeze(); path = self.out / "mapping.json"; original = path.read_bytes()
        value = json.loads(original)
        for key, bad in (("coverage", {}), ("issues", []), ("mapping_status", "unresolved"), ("human_reviewed", True), ("analysis_ready", True)):
            altered = copy.deepcopy(value); altered[key] = bad
            if key == "issues": altered[key] = [self.issue("capture_incomplete")]
            raw = canonical_json(altered); path.write_bytes(raw)
            with self.subTest(key=key), self.assertRaises(MappingError):
                validate_mapping(self.out, expected_mapping_sha256=hashlib.sha256(raw).hexdigest())
        path.write_bytes(original)
        files = self.out / "library/files.json"; data = json.loads(files.read_bytes())
        data["records"][0]["observed_size"] += 1; raw = canonical_json(data); files.write_bytes(raw)
        inv = copy.deepcopy(self.inventory); inv["files_pin"].update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
        raw = canonical_json(inv); (self.out / "library/inventory.json").write_bytes(raw)
        value["inventory_pin"].update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), files_pin=inv["files_pin"])
        path.write_bytes(canonical_json(value))
        with self.assertRaises((MappingError, ValueError)): validate_mapping(self.out)

    def test_source_relocation_fresh_verification_and_stale_pin(self):
        from research_pipeline.library_mapping import validate_mapping
        receipt = self.freeze(source=self.source)
        self.assertEqual(receipt["source_integrity"], "checked")
        self.assertEqual(receipt["verified_file_count"], 2)
        relocated = self.base / "relocated"; shutil.copytree(self.source, relocated)
        os.utime(relocated / "a.txt", ns=(100, 100))
        moved = self.base / "moved-map"; self.out.rename(moved)
        shutil.rmtree(self.source); shutil.rmtree(self.index)
        self.assertEqual(validate_mapping(moved)["source_integrity"], "not_checked")
        self.assertEqual(validate_mapping(moved, relocated)["source_integrity"], "checked")
        for action in ("change", "missing", "symlink"):
            path = relocated / "a.txt"
            if path.exists() or path.is_symlink(): path.unlink()
            if action == "change": path.write_bytes(b"changed")
            if action == "symlink": path.symlink_to(relocated / "s.csv")
            p = self.command("validate", moved, "--source-root", relocated)
            self.assertEqual(p.returncode, 2, p.stderr); self.assertEqual(p.stdout, "")
        self.assertNotIn("source_integrity", json.loads((moved / "mapping.json").read_bytes()))

    def test_partial_source_checks_complete_files_and_preserves_counts(self):
        from research_pipeline.library_mapping import validate_mapping
        shutil.rmtree(self.index); self.scan(max_file_bytes=5)
        value = self.value(); value["bindings"] = [self.binding(self.records[1], "article", "b")]
        value["papers"][0]["required_attachment_ids"] = []
        receipt = self.freeze(value, self.source)
        self.assertEqual(receipt["source_integrity"], "partial_checked")
        self.assertEqual(receipt["verified_file_count"], 1); self.assertEqual(receipt["unverified_file_count"], 1)
        self.assertEqual(receipt["unverified_reasons"], ["prefix"])
        (self.source / "a.txt").write_bytes(b"incomplete intentionally unchecked")
        self.assertEqual(validate_mapping(self.out, self.source)["source_integrity"], "partial_checked")
        (self.source / "s.csv").write_bytes(b"fail")
        p = self.command("validate", self.out, "--source-root", self.source)
        self.assertEqual(p.returncode, 2); self.assertEqual(p.stdout, "")

    def test_public_validator_uses_owned_original_bytes_and_propagates_failure(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.library_contract import LibraryError
        observed = []
        def validator(path, source_root=None, expected_sha256=None):
            self.assertNotEqual(Path(path), self.index)
            self.assertEqual((Path(path) / "inventory.json").read_bytes(), self.raw)
            self.assertEqual(expected_sha256, self.sha)
            self.assertIn(source_root, (self.source.resolve(), None))
            observed.append(Path(path))
            return validate_library(path, source_root, expected_sha256)
        with mock.patch.object(m, "validate_library", side_effect=validator): self.freeze(source=self.source)
        self.assertTrue(observed); self.assertTrue(all(not p.exists() for p in observed))
        for message in ("verification_budget_exhausted", "source_changed", "source_unavailable"):
            with mock.patch.object(m, "validate_library", side_effect=LibraryError(message)), self.assertRaises(ValueError):
                m.validate_mapping(self.out, self.source)

    def test_new_inventory_does_not_rebind_old_source_pins(self):
        from research_pipeline.library_mapping import freeze_mapping, validate_mapping
        from research_pipeline.mapping_contract import MappingError
        receipt = self.freeze(); old = self.value(); old_file = self.records[0]["file_id"]
        (self.source / "a.txt").write_bytes(b"article newer")
        shutil.rmtree(self.index); self.scan(); self.assertEqual(self.records[0]["file_id"], old_file)
        self.save(old)
        with self.assertRaises(MappingError): freeze_mapping(self.index, self.sha, self.input, self.base / "new-map")
        altered = json.loads((self.out / "mapping.json").read_bytes())
        altered["declarations"][0]["text"] = "不同但自洽的声明"
        (self.out / "mapping.json").write_bytes(canonical_json(altered))
        self.assertEqual(validate_mapping(self.out)["metadata_integrity"], "valid")
        with self.assertRaises(MappingError): validate_mapping(self.out, expected_mapping_sha256=receipt["mapping_sha256"])

    def test_known_source_and_index_output_boundaries_and_scratch_before_creation(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.mapping_contract import MappingError
        self.save()
        for output, source in ((self.input, None), (self.index / "map", None),
                               (self.source / "map", self.source), (self.base / "outer-map", self.base)):
            before = set(self.base.rglob("*"))
            with self.subTest(output=output), mock.patch.object(m.tempfile, "TemporaryDirectory", side_effect=AssertionError("scratch created")), self.assertRaises(MappingError):
                m.freeze_mapping(self.index, self.sha, self.input, output, source)
            self.assertEqual(set(self.base.rglob("*")), before)
        self.freeze()
        nested = self.source / "map"; shutil.copytree(self.out, nested)
        before = set(self.base.rglob("*"))
        with mock.patch.object(m.tempfile, "TemporaryDirectory", side_effect=AssertionError("scratch created")), self.assertRaises(MappingError):
            m.validate_mapping(nested, self.source)
        self.assertEqual(set(self.base.rglob("*")), before)

    def test_read_only_inputs_and_unknown_metadata_source_is_not_invented(self):
        def snapshot(root):
            return {str(p.relative_to(root)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_size, p.stat().st_mtime_ns)
                    for p in root.rglob("*") if p.is_file()}
        self.save(); before = snapshot(self.source), snapshot(self.index), self.input.read_bytes(), self.input.stat().st_mtime_ns
        from research_pipeline.library_mapping import freeze_mapping, validate_mapping
        freeze_mapping(self.index, self.sha, self.input, self.out)
        validate_mapping(self.out, self.source)
        self.assertEqual(before, (snapshot(self.source), snapshot(self.index), self.input.read_bytes(), self.input.stat().st_mtime_ns))
        self.assertNotIn(str(self.base), (self.out / "mapping.json").read_text())

    def test_existing_output_and_dangling_symlink_are_preserved(self):
        from research_pipeline.library_mapping import freeze_mapping
        from research_pipeline.mapping_contract import MappingError
        self.save(); self.out.mkdir(); sentinel = self.out / "sentinel"; sentinel.write_bytes(b"keep")
        with self.assertRaises(MappingError): freeze_mapping(self.index, self.sha, self.input, self.out)
        self.assertEqual(sentinel.read_bytes(), b"keep")
        shutil.rmtree(self.out); self.out.symlink_to(self.base / "missing")
        with self.assertRaises(MappingError): freeze_mapping(self.index, self.sha, self.input, self.out)
        self.assertTrue(self.out.is_symlink())

    def test_shared_limits_writer_and_reader_reject_without_partial_package(self):
        from research_pipeline import library_mapping as m, mapping_contract as c
        self.freeze()
        for constant, limit in (("JSON_BYTE_LIMIT", 20), ("ARRAY_LIMIT", 1), ("STRING_BYTE_LIMIT", 2),
                                ("ATTACHMENT_LIMIT", 0), ("JSON_DEPTH_LIMIT", 2)):
            with self.subTest(constant=constant), mock.patch.object(c, constant, limit):
                with self.assertRaises(c.MappingError): m.validate_mapping(self.out)
                new = self.base / ("bad-" + constant)
                with self.assertRaises(c.MappingError): m.freeze_mapping(self.index, self.sha, self.input, new)
                self.assertFalse(new.exists())

    def test_capture_replacement_is_rejected(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.mapping_contract import MappingError
        self.save(); original_read = os.read; changed = []; input_node = self.input.stat().st_ino
        def replace(fd, count):
            raw = original_read(fd, count)
            if raw and not changed and os.fstat(fd).st_ino == input_node:
                changed.append(True)
                # Replacing the input after its fd was opened must not silently
                # validate different bytes by rereading the path later.
                replacement = self.base / "replacement"; replacement.write_bytes(self.input.read_bytes())
                replacement.replace(self.input)
            return raw
        with mock.patch.object(m.os, "read", side_effect=replace), self.assertRaises(MappingError):
            m.freeze_mapping(self.index, self.sha, self.input, self.out)
        self.assertFalse(self.out.exists())

    def test_publish_no_clobber_mapping_marker_last_and_unknown_sentinel_survives(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.mapping_contract import MappingError
        original_link = m._link; names = []
        def link(name, src_fd, dst_fd):
            names.append(name)
            if name == "mapping.json":
                # Concurrent leaf is preserved; the marker must never overwrite it.
                fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=dst_fd)
                os.write(fd, b"unknown sentinel"); os.close(fd)
            return original_link(name, src_fd, dst_fd)
        with mock.patch.object(m, "_link", side_effect=link), self.assertRaises(MappingError): self.freeze()
        self.assertEqual(names, ["inventory.json", "files.json", "mapping.json"])
        self.assertEqual((self.out / "mapping.json").read_bytes(), b"unknown sentinel")
        self.assertFalse((self.out / "library").exists())

    def test_replaced_output_directory_is_not_reopened_for_writes(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.mapping_contract import MappingError
        original_link = m._link; changed = []
        moved = self.base / "displaced"
        def link(name, src_fd, dst_fd):
            if not changed:
                changed.append(True); self.out.rename(moved); self.out.mkdir()
                (self.out / "sentinel").write_bytes(b"keep replacement")
            return original_link(name, src_fd, dst_fd)
        with mock.patch.object(m, "_link", side_effect=link), self.assertRaises(MappingError): self.freeze()
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["sentinel"])
        self.assertEqual((self.out / "sentinel").read_bytes(), b"keep replacement")
        self.assertEqual(list(moved.iterdir()), [])

    def test_initial_root_fstat_failure_closes_descriptor(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.mapping_contract import MappingError
        original_open = os.open; opened = []
        def opening(*args, **kwargs):
            fd = original_open(*args, **kwargs); opened.append(fd); return fd
        with mock.patch.object(m, "_open", side_effect=opening), mock.patch.object(m, "_fstat", side_effect=OSError("synthetic")), self.assertRaises(MappingError):
            m._open_root(self.index)
        self.assertEqual(len(opened), 1)
        with self.assertRaises(OSError): os.fstat(opened[0])

    def test_early_output_open_or_fstat_failure_cleans_owned_nodes_and_fds(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.mapping_contract import MappingError
        original_open = os.open; original_fstat = os.fstat
        for failure in ("open", "fstat", "unknown"):
            output_fd = []; failed = []
            def opening(path, *args, **kwargs):
                if path == self.out.name and "dir_fd" in kwargs:
                    if failure in ("open", "unknown"):
                        failed.append(True)
                        if failure == "unknown": (self.out / "sentinel").write_bytes(b"keep")
                        raise OSError("synthetic open")
                    fd = original_open(path, *args, **kwargs); output_fd.append(fd); return fd
                return original_open(path, *args, **kwargs)
            def fstat(fd):
                if output_fd and fd == output_fd[0] and not failed:
                    failed.append(True); raise OSError("synthetic fstat")
                return original_fstat(fd)
            with self.subTest(failure=failure), mock.patch.object(m, "_open", side_effect=opening), mock.patch.object(m, "_fstat", side_effect=fstat), self.assertRaises(MappingError):
                self.freeze()
            self.assertTrue(failed)
            self.assertFalse(any(p.name.startswith(".mapping-") for p in self.base.iterdir()))
            if failure == "unknown":
                self.assertEqual((self.out / "sentinel").read_bytes(), b"keep"); shutil.rmtree(self.out)
            else: self.assertFalse(self.out.exists())
            if output_fd:
                with self.assertRaises(OSError): original_fstat(output_fd[0])
        self.assertEqual(self.freeze()["metadata_integrity"], "valid")

    def test_concurrent_library_replacement_and_leaf_preserve_unknown_entries(self):
        from research_pipeline import library_mapping as m
        from research_pipeline.mapping_contract import MappingError
        original = m._link
        for replace_directory in (False, True):
            changed = []; moved = self.base / "displaced-library"
            def link(name, src, dst):
                if not changed:
                    changed.append(True)
                    if replace_directory:
                        (self.out / "library").rename(moved); (self.out / "library").mkdir()
                        (self.out / "library/sentinel").write_bytes(b"keep")
                    else:
                        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=dst)
                        os.write(fd, b"keep"); os.close(fd)
                return original(name, src, dst)
            with mock.patch.object(m, "_link", side_effect=link), self.assertRaises(MappingError): self.freeze()
            if replace_directory:
                self.assertEqual(list(moved.iterdir()), [])
                self.assertEqual((self.out / "library/sentinel").read_bytes(), b"keep")
                moved.rmdir()
            else: self.assertEqual((self.out / "library/inventory.json").read_bytes(), b"keep")
            self.assertFalse((self.out / "mapping.json").exists())
            shutil.rmtree(self.out)

    def test_same_basename_and_same_sha_do_not_merge_relationships(self):
        for path in self.source.iterdir(): path.unlink()
        for folder in ("a", "b"):
            (self.source / folder).mkdir(); (self.source / folder / "same.txt").write_bytes(b"identical")
        shutil.rmtree(self.index); self.scan()
        self.assertEqual(self.records[0]["source_sha256"], self.records[1]["source_sha256"])
        self.assertNotEqual(self.records[0]["file_id"], self.records[1]["file_id"])
        result = self.derive(self.value())
        self.assertEqual(result["coverage"]["assigned_file_count"], 2)
        self.assertEqual(result["issues"], [])

    def test_1000_explicit_bindings_engineering_smoke(self):
        from research_pipeline.library_mapping import validate_mapping
        (self.source / "a.txt").unlink(); shutil.rmtree(self.index); self.scan()
        value = self.value(); value.update(papers=[], bindings=[])
        for number in range(1000):
            pid = "paper-%04d" % number
            value["papers"].append({"paper_id": pid, "expects_article": False, "required_attachment_ids": ["data"]})
            value["bindings"].append(self.binding(self.records[0], "attachment", "bind-%04d" % number, "data", pid))
        receipt = self.freeze(value, self.source)
        self.assertEqual(receipt["mapping_status"], "resolved")
        self.assertEqual(receipt["verified_file_count"], 1)
        mapping = json.loads((self.out / "mapping.json").read_bytes())
        self.assertEqual(mapping["coverage"]["binding_count"], 1000)
        self.assertEqual(mapping["coverage"]["paper_count"], 1000)
        self.assertEqual(len(mapping["issues"]), 1)
        self.assertEqual(mapping["issues"][0]["code"], "shared_attachment")
        self.assertEqual(validate_mapping(self.out, self.source), receipt)


if __name__ == "__main__":
    unittest.main()
