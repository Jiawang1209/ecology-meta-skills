"""Independent arithmetic and integrity checks for the portable analysis boundary."""
import copy
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/ecology-meta-analysis/scripts/prepare.py"
SPEC = importlib.util.spec_from_file_location("analysis_prepare", SCRIPT)
PREPARE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PREPARE)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = self.root / "synthetic.txt"
        source.write_text("SYNTHETIC ONLY. Independent plots: treatment 12, control 10; SD 2; biological n 4.\n")
        ev = {"source_id": "synthetic", "locator": "line 1", "quote": "Independent plots: treatment 12, control 10; SD 2; biological n 4."}
        def group(label, mean):
            return {"label": label, "cohort": {"id": label, "statement": "Mean, error and biological n refer to these same independent plots."},
                    "mean": {"value": mean, "evidence": ev},
                    "error": {"value": 2, "type": "SD", "evidence": ev},
                    "n": {"status": "reported", "report_n": 4, "biological_n": 4, "adopted_n": None, "evidence": ev}}
        comparison = {"id": "a", "study_id": "s1", "design": "independent_groups", "outcome": "SOC", "unit": "g/kg", "unit_evidence": ev,
                      "treatment": group("N", 12), "control": group("control", 10)}
        self.data = {"schema_version": 1, "question": {"text": "Synthetic N vs control", "outcome": "SOC", "unit": "g/kg", "measure": "ROM"},
                     "sources": [{"id": "synthetic", "path": source.name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}],
                     "comparisons": [comparison], "scenarios": [{"id": "primary", "kind": "primary", "comparison_ids": ["a"], "rationale": "Latest time and lowest N, fixed before results."}]}

    def run_prepare(self, data=None, out="prepared", ok=True):
        inp = self.root / "input.json"
        inp.write_text(json.dumps(self.data if data is None else data), encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), str(inp), "--out", str(self.root / out)], text=True, capture_output=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertNotIn("can't open file", result.stderr, "missing program is not a meaningful rejection")
            self.assertFalse((self.root / out).exists(), "invalid input must leave no output")
        return result

    def effects(self, name="prepared"):
        with (self.root / name / "effects.csv").open() as stream:
            return list(csv.DictReader(stream))

    def test_rom_hand_calculation_and_immutable_inputs(self):
        self.run_prepare()
        row = self.effects()[0]
        self.assertAlmostEqual(float(row["yi"]), math.log(1.2), places=14)
        self.assertAlmostEqual(float(row["vi"]), 1 / 144 + 1 / 100, places=14)
        self.assertEqual((self.root / "input.json").read_bytes(), (self.root / "prepared/input.json").read_bytes())
        self.assertEqual(row["treatment_n"], "4")
        self.assertTrue((self.root / "prepared/sources/synthetic.txt").is_file())

    def test_md_and_se_conversion(self):
        self.data["question"]["measure"] = "MD"
        for group in (self.data["comparisons"][0]["treatment"], self.data["comparisons"][0]["control"]):
            group["error"].update(type="SE", value=1)
        self.run_prepare()
        row = self.effects()[0]
        self.assertEqual(float(row["yi"]), 2)
        self.assertEqual(float(row["vi"]), 2)
        self.assertEqual(float(row["treatment_sd"]), 2)

    def test_invalid_numbers_and_missing_evidence_reject(self):
        cases = []
        for value in (None, True, "2", float("nan"), float("inf"), -1):
            d = copy.deepcopy(self.data)
            d["comparisons"][0]["treatment"]["error"]["value"] = value
            cases.append(d)
        for value in (0, -2):
            d = copy.deepcopy(self.data)
            d["comparisons"][0]["treatment"]["mean"]["value"] = value
            cases.append(d)
        d = copy.deepcopy(self.data)
        del d["comparisons"][0]["treatment"]["mean"]["evidence"]
        cases.append(d)
        for d in cases:
            with self.subTest(data=d):
                self.run_prepare(d, ok=False)

    def test_bad_source_hash_and_unknown_source_reference_reject(self):
        valid = copy.deepcopy(self.data)
        self.data["sources"][0]["sha256"] = "0" * 64
        self.run_prepare(ok=False)
        valid["comparisons"][0]["unit_evidence"]["source_id"] = "absent"
        self.run_prepare(valid, ok=False)

    def test_source_quotes_required_and_context_preserved(self):
        d = copy.deepcopy(self.data)
        del d["comparisons"][0]["unit_evidence"]["quote"]
        self.run_prepare(d, ok=False)
        self.data["comparisons"][0].update(time="last sampling", depth="0-10 cm", assumptions=["Same cohort"], risks=["Synthetic"],
            transformations=[{"field": "mean", "original_unit": "%", "original_value": 1.2, "operation": "multiply by 10 to g/kg"}],
            source_class="synthetic", selection_reason="Frozen protocol")
        self.run_prepare()
        saved = json.loads((self.root / "prepared/input.json").read_bytes())
        self.assertEqual(saved, self.data)

    def test_biological_n_and_cohort_required(self):
        for field, value in (("biological_n", None), ("biological_n", 1), ("biological_n", 2.5), ("adopted_n", 4)):
            d = copy.deepcopy(self.data)
            d["comparisons"][0]["control"]["n"][field] = value
            self.run_prepare(d, ok=False)
        d = copy.deepcopy(self.data)
        d["comparisons"][0]["control"]["cohort"]["statement"] = ""
        self.run_prepare(d, ok=False)

    def test_conditional_n_sensitivity_only_and_original_flags_preserved(self):
        group = self.data["comparisons"][0]["treatment"]
        group["n"].update(status="conditional", report_n=8, biological_n=None, adopted_n=4,
                           basis="Four plots per group interpreted from allocation", assumptions=["Plots independent"], risks=["Allocation is ambiguous"])
        group["human_reviewed"] = False
        self.run_prepare(ok=False)
        self.data["scenarios"][0].update(kind="sensitivity", id="assumed_n")
        for field in ("basis", "assumptions", "risks"):
            d = copy.deepcopy(self.data)
            del d["comparisons"][0]["treatment"]["n"][field]
            self.run_prepare(d, ok=False)
        self.run_prepare()
        row = self.effects()[0]
        self.assertEqual(row["treatment_report_n"], "8")
        self.assertEqual(row["treatment_n"], "4")
        original = json.loads((self.root / "prepared/input.json").read_text())
        self.assertFalse(original["comparisons"][0]["treatment"]["human_reviewed"])
        self.assertIsNone(original["comparisons"][0]["treatment"]["n"]["biological_n"])

    def test_duplicate_study_per_scenario_rejects_but_alternative_scenario_works(self):
        alternative = copy.deepcopy(self.data["comparisons"][0])
        alternative["id"] = "earlier_time"
        self.data["comparisons"].append(alternative)
        self.data["scenarios"][0]["comparison_ids"].append("earlier_time")
        self.run_prepare(ok=False)
        self.data["scenarios"][0]["comparison_ids"] = ["a"]
        self.data["scenarios"].append({"id": "early", "kind": "sensitivity", "comparison_ids": ["earlier_time"], "rationale": "Predefined alternative time"})
        self.run_prepare()
        self.assertEqual(len(self.effects()), 2)

    def test_shared_controls_design_and_mixed_units_reject(self):
        for field, value in (("design", "shared_control"), ("unit", "%"), ("outcome", "TN")):
            d = copy.deepcopy(self.data)
            d["comparisons"][0][field] = value
            self.run_prepare(d, ok=False)

    def test_same_biological_cohort_cannot_be_both_independent_arms(self):
        self.data["comparisons"][0]["control"]["cohort"]["id"] = self.data["comparisons"][0]["treatment"]["cohort"]["id"]
        self.run_prepare(ok=False)

    def test_nonfinite_exponent_in_excluded_record_rejects(self):
        self.data["comparisons"].append({"id": "missing", "study_id": "s2", "design": "paired", "exclude_reason": "unsupported", "report_n": "EXPONENT"})
        inp = self.root / "input.json"
        inp.write_text(json.dumps(self.data).replace('"EXPONENT"', "1e999"))
        result = subprocess.run([sys.executable, str(SCRIPT), str(inp), "--out", str(self.root / "prepared")], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "prepared").exists())

    def test_missing_source_file_and_zero_sampling_variance_reject(self):
        d = copy.deepcopy(self.data)
        for arm in ("treatment", "control"):
            d["comparisons"][0][arm]["error"]["value"] = 0
        self.run_prepare(d, ok=False)
        (self.root / "synthetic.txt").unlink()
        self.run_prepare(ok=False)

    def test_excluded_dependent_p02_is_retained_without_calculation(self):
        self.data["comparisons"].append({"id": "P02", "study_id": "P02", "design": "repeated_measures_shared_control", "exclude_reason": "Dependent grouped design; adopted n cannot establish independence", "report_n": 12, "adopted_n": 4, "human_reviewed": False})
        self.run_prepare()
        with (self.root / "prepared/decisions.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        p02 = next(r for r in rows if r["comparison_id"] == "P02")
        self.assertEqual(p02["status"], "excluded")
        self.assertIn("Dependent", p02["reason"])
        self.assertEqual(len(self.effects()), 1)

    def test_portable_replay_exact_inventory_hash_and_recompute(self):
        self.run_prepare()
        moved = self.root / "relocated"
        shutil.move(self.root / "prepared", moved)
        (self.root / "synthetic.txt").unlink()
        command = [sys.executable, str(SCRIPT), "validate", str(moved)]
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        (moved / "extra.txt").write_text("unlisted")
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
        (moved / "extra.txt").unlink()
        effect = moved / "effects.csv"
        rows = self.effects("relocated")
        rows[0]["yi"] = "9.1823215567939546"
        with effect.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
        manifest_file = moved / "manifest.json"
        manifest = json.loads(manifest_file.read_text())
        manifest["files"]["effects.csv"] = hashlib.sha256(effect.read_bytes()).hexdigest()
        manifest_file.write_text(json.dumps(manifest))
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0, "rehashing altered effects must not defeat recomputation")

    def test_existing_directory_is_never_overwritten(self):
        self.run_prepare()
        before = (self.root / "prepared/manifest.json").read_bytes()
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.root / "input.json"), "--out", str(self.root / "prepared")], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, (self.root / "prepared/manifest.json").read_bytes())

    def test_failed_publication_cleans_only_new_output_and_retry_succeeds(self):
        inp = self.root / "input.json"
        inp.write_text(json.dumps(self.data))
        source = self.root / "synthetic.txt"
        original_input, original_source = inp.read_bytes(), source.read_bytes()
        destination = self.root / "prepared"
        real_move = shutil.move
        moves = 0
        def failing_second_move(*args, **kwargs):
            nonlocal moves
            moves += 1
            if moves == 2:
                raise OSError("injected publication failure")
            return real_move(*args, **kwargs)
        with mock.patch.object(PREPARE.shutil, "move", side_effect=failing_second_move):
            with self.assertRaisesRegex(OSError, "injected publication failure"):
                PREPARE.prepare(inp, destination)
        self.assertFalse(destination.exists(), "failed publication must not leave a canonical directory")
        self.assertEqual(list(self.root.glob(".meta-prepare-*")), [])
        self.assertEqual(inp.read_bytes(), original_input)
        self.assertEqual(source.read_bytes(), original_source)
        PREPARE.prepare(inp, destination)
        PREPARE.validate_prepared(destination)

    def test_concurrent_existing_destination_is_preserved(self):
        inp = self.root / "input.json"
        inp.write_text(json.dumps(self.data))
        destination = self.root / "prepared"
        marker = destination / "someone-elses-file.txt"
        real_mkdir = Path.mkdir
        def concurrent_mkdir(path, *args, **kwargs):
            if path == destination:
                real_mkdir(path)
                marker.write_text("preserve")
                raise FileExistsError("destination created concurrently")
            return real_mkdir(path, *args, **kwargs)
        with mock.patch.object(Path, "mkdir", concurrent_mkdir):
            with self.assertRaises(FileExistsError):
                PREPARE.prepare(inp, destination)
        self.assertEqual(marker.read_text(), "preserve")
        self.assertEqual(list(self.root.glob(".meta-prepare-*")), [])

    def test_huge_integer_is_documented_input_error_without_traceback(self):
        for section, field in (("mean", "value"), ("n", "biological_n")):
            with self.subTest(section=section):
                data = copy.deepcopy(self.data)
                data["comparisons"][0]["treatment"][section][field] = 10 ** 400
                result = self.run_prepare(data, ok=False)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
                with self.assertRaises(PREPARE.InputError):
                    PREPARE.derive(data)


if __name__ == "__main__":
    unittest.main()
