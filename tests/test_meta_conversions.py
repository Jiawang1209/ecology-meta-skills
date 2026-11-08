"""Synthetic-only tests for auditable native units and identified mean CIs."""
import copy
import importlib.util
import math
import os
import shutil
from pathlib import Path
import statistics
import subprocess
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/ecology-meta-analysis/scripts/conversions.py"
SPEC = importlib.util.spec_from_file_location("meta_conversions", SCRIPT)
CONV = importlib.util.module_from_spec(SPEC)
# Existence is asserted as a behavior so the initial red run is explicit.
if SCRIPT.exists():
    SPEC.loader.exec_module(CONV)

EV = {"source_id": "synthetic", "locator": "Table S1", "quote": "Synthetic mean and uncertainty, independent plots."}
RSCRIPT = os.environ.get("ECOLOGY_META_RSCRIPT") or ("/usr/local/bin/Rscript" if Path("/usr/local/bin/Rscript").is_file() else shutil.which("Rscript"))


def group(unit="%", kind="SD"):
    return {"label": "synthetic", "cohort": {"id": "plots", "statement": "Same independent biological plots."},
            "mean": {"value": 2, "evidence": copy.deepcopy(EV)},
            "error": {"type": kind, "value": .3, "evidence": copy.deepcopy(EV)},
            "n": {"status": "reported", "report_n": 6, "biological_n": 6, "adopted_n": None, "evidence": copy.deepcopy(EV)},
            "human_reviewed": False, "unit": unit, "unit_evidence": copy.deepcopy(EV)}


def basis(g, source="dry soil", target="dry soil"):
    g["normalization"] = {"source_basis": source, "target_basis": target, "rationale": "Source explicitly reports this denominator."}
    return g


def ci(g=None, distribution="normal"):
    g = group() if g is None else g
    g["error"] = {"type": "CI", "lower": 1.5, "upper": 2.5, "level": 95,
                  "distribution": distribution, "statistic": "mean", "scale": "raw",
                  "method_basis": "Two-sided symmetric mean confidence interval, normal approximation.", "evidence": copy.deepcopy(EV)}
    if distribution == "t":
        g["error"].update(df=5, method_basis="Two-sided Student t mean interval, df explicitly reported as 5.")
    return g


class ConversionTests(unittest.TestCase):
    def normalize(self, g, target="%", n=6, **kwargs):
        self.assertTrue(SCRIPT.exists(), "native unit/CI normalization helper has not been implemented")
        return CONV.normalize_group(g, target, n, **kwargs)

    def reject(self, g, target="%", n=6, **kwargs):
        self.assertTrue(SCRIPT.exists(), "native unit/CI normalization helper has not been implemented")
        with self.assertRaises(CONV.ConversionError):
            CONV.normalize_group(g, target, n, **kwargs)

    def test_identity_preserves_source_roles_and_is_a_deep_copy(self):
        g = group("unusual but identical unit", "SE")
        original = copy.deepcopy(g)
        normalized, notes = self.normalize(g, g["unit"])
        self.assertEqual(g, original)
        self.assertEqual(normalized["error"]["type"], "SE")
        self.assertEqual(notes["factor"], 1)
        self.assertEqual(notes["original_error"], original["error"])
        self.assertNotIn("unit", normalized)
        self.assertNotIn("unit_evidence", normalized)
        normalized["cohort"]["statement"] = "changed"
        notes["original_error"]["evidence"]["quote"] = "changed"
        self.assertEqual(g, original)

    def test_percent_scales_mean_and_sd_and_audits_originals(self):
        g = basis(group())
        original = copy.deepcopy(g)
        out, notes = self.normalize(g, "g/kg soil")
        self.assertEqual(out["mean"]["value"], 20)
        self.assertEqual(out["error"]["value"], 3)
        self.assertEqual(out["n"], g["n"])
        self.assertFalse(out["human_reviewed"])
        self.assertNotIn("normalization", out)
        self.assertEqual(notes["original_mean"], original["mean"])
        self.assertEqual(notes["original_unit"], "%")
        self.assertEqual(notes["target_unit"], "g/kg soil")
        self.assertEqual(notes["normalization"], g["normalization"])
        self.assertTrue(notes["rule"])
        self.assertTrue(notes["formula"])
        self.assertEqual(g, original)

    def test_supported_exact_mass_aliases_scale_se(self):
        for source, target, factor in (("g/kg", "mg/kg", 1000), ("g kg-1", "mg/g", 1),
                                       ("mg/kg soil", "g/kg soil", .001), ("mg/g", "%", .1)):
            with self.subTest(source=source, target=target):
                out, notes = self.normalize(basis(group(source, "SE")), target)
                self.assertAlmostEqual(out["mean"]["value"], 2 * factor)
                self.assertAlmostEqual(out["error"]["value"], .3 * factor)
                self.assertEqual(out["error"]["type"], "SE")
                self.assertEqual(notes["factor"], factor)

    def test_conversion_requires_exact_explicit_same_basis(self):
        self.reject(group(), "g/kg")
        for source, target in (("dry soil", "fresh soil"), ("SOC", "soil"), ("dry soil", "dry Soil")):
            self.reject(basis(group(), source, target), "g/kg")
        for source, target in (("mol/kg", "g/kg"), ("mg/kg SOC", "mg/kg soil"), ("mg N/kg", "mg/kg"), ("percent", "g/kg")):
            self.reject(basis(group(source)), target)

    def test_normal_ci_derives_se_using_actual_confidence_level_then_scales(self):
        g = basis(ci())
        g["error"]["level"] = 90
        original = copy.deepcopy(g)
        out, notes = self.normalize(g, "g/kg")
        q = statistics.NormalDist().inv_cdf(.95)
        self.assertEqual(out["error"]["type"], "SE")
        self.assertAlmostEqual(out["error"]["value"], 5 / q, places=13)
        self.assertEqual(out["error"]["evidence"], EV)
        self.assertEqual(set(out["error"]), {"type", "value", "evidence"})
        self.assertEqual(notes["confidence_level"], 90)
        self.assertAlmostEqual(notes["q"], q, places=14)
        self.assertEqual(notes["derived_role"], "SE")
        self.assertEqual(notes["original_error"], original["error"])
        self.assertEqual(g, original)

    def test_normal_ci_rejects_unknown_methods_statistics_and_scales(self):
        for key, values in {"distribution": ["bootstrap", "unknown", "normal;system('x')"],
                            "statistic": ["median", "effect", "difference"], "scale": ["log", "transformed"],
                            "method_basis": ["", None], "level": [True, 0, 100, "95", float("nan")]}.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    g = ci()
                    g["error"][key] = value
                    self.reject(g)
        g = ci()
        g["error"]["df"] = 5
        self.reject(g)

    def test_ci_requires_complete_fields_and_valid_interval(self):
        for field in ("lower", "upper", "level", "distribution", "statistic", "scale", "method_basis", "evidence"):
            g = ci()
            del g["error"][field]
            self.reject(g)
        for lower, upper in ((2, 2), (3, 1), (2.1, 3), (float("inf"), 3), (True, 3), (1, "3")):
            g = ci()
            g["error"].update(lower=lower, upper=upper)
            self.reject(g)

    def test_ci_asymmetry_needs_explicit_defensible_rounding_allowance(self):
        g = ci()
        g["error"]["upper"] = 2.52
        self.reject(g)
        g["error"]["rounding_tolerance"] = .02
        out, notes = self.normalize(g)
        self.assertAlmostEqual(out["error"]["value"], 1.02 / (2 * notes["q"]))
        self.assertEqual(notes["rounding_tolerance"], .02)
        for allowance in (-1, True, float("inf"), .6):
            g["error"]["rounding_tolerance"] = allowance
            self.reject(g)

    def test_large_baseline_narrow_asymmetric_ci_cannot_hide_in_float_noise(self):
        for mean, lower, upper in ((10**16, 10**16 - 2, 10**16 + 20),
                                   (1e8, 1e8 - 1e-7, 1e8 + 5e-7)):
            with self.subTest(mean=mean):
                g = ci()
                g["mean"]["value"] = mean
                g["error"].update(lower=lower, upper=upper)
                self.reject(g)

    def test_ordinary_centered_decimal_ci_allows_only_arithmetic_noise(self):
        g = ci()
        g["mean"]["value"] = .3
        g["error"].update(lower=.1, upper=.5)
        out, notes = self.normalize(g)
        self.assertAlmostEqual(out["error"]["value"], .2 / notes["q"])
        self.assertEqual(notes["rounding_tolerance"], 0)

    def test_finite_numbers_boolean_n_and_scale_overflow_reject(self):
        for value in (True, "6", None, 0, 1, 2.1, float("inf"), 10**400):
            self.reject(group(), n=value)
        for field in ("mean", "error"):
            for value in (True, "2", None, float("nan"), float("inf"), 10**400):
                g = group()
                g[field]["value"] = value
                self.reject(g)
        g = group()
        g["error"]["value"] = -1
        self.reject(g)
        g = basis(group("g/kg"))
        g["mean"]["value"] = 1e308
        self.reject(g, "mg/kg")

    def test_evidence_and_group_metadata_validation(self):
        for field in ("unit", "unit_evidence"):
            g = group()
            del g[field]
            self.reject(g)
        for field in ("source_id", "locator", "quote"):
            g = group()
            del g["unit_evidence"][field]
            self.reject(g)
        g = basis(group())
        g["normalization"]["rationale"] = ""
        self.reject(g, "g/kg")
        g = ci()
        g["error"]["evidence"]["quote"] = ""
        self.reject(g)

    def test_n_remains_source_record_and_does_not_supply_t_df(self):
        g = ci(distribution="t")
        del g["error"]["df"]
        self.reject(g)
        for value in (True, 0, -1, 2.5, float("inf")):
            g["error"]["df"] = value
            self.reject(g)
        g = ci()
        out, _ = self.normalize(g, n=17)
        self.assertEqual(out["n"], g["n"])

    @unittest.skipUnless(RSCRIPT and Path(RSCRIPT).is_file(), "base R unavailable via explicit environment/local default/PATH")
    def test_t_quantile_matches_actual_base_r_and_never_uses_n_as_df(self):
        g = ci(distribution="t")
        raw = subprocess.run([RSCRIPT, "--vanilla", "-e", "cat(sprintf('%.17g', stats::qt(0.975, df=5)))"],
                             capture_output=True, text=True, check=True)
        q = float(raw.stdout)
        out, notes = self.normalize(g, n=29, rscript=RSCRIPT)
        self.assertAlmostEqual(notes["q"], q, places=14)
        self.assertAlmostEqual(out["error"]["value"], .5 / q, places=14)
        self.assertEqual(notes["df"], 5)
        self.assertEqual(out["n"], g["n"])

    def test_t_unavailable_execution_failures_and_bad_output_are_controlled(self):
        g = ci(distribution="t")
        self.reject(g, rscript="/does/not/exist/Rscript")
        with mock.patch.object(CONV.shutil, "which", return_value=None), mock.patch.dict(os.environ, {}, clear=True):
            self.reject(g)
        for output in ("bad", "nan", "-2", "0", "1 2"):
            with mock.patch.object(CONV.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, output, "")):
                self.reject(g, rscript="Rscript")
        with mock.patch.object(CONV.subprocess, "run", side_effect=subprocess.TimeoutExpired("Rscript", 30)):
            self.reject(g, rscript="Rscript")

    def test_t_uses_selected_executable_and_fixed_numeric_template(self):
        self.assertTrue(SCRIPT.exists(), "native unit/CI normalization helper has not been implemented")
        g = ci(distribution="t")
        with mock.patch.object(CONV.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "2.57", "")) as run:
            with mock.patch.dict(os.environ, {"ECOLOGY_META_RSCRIPT": "/configured/Rscript"}):
                self.normalize(g)
            args, kwargs = run.call_args
            self.assertEqual(args[0][0], "/configured/Rscript")
            self.assertIn("--vanilla", args[0])
            self.assertIn("stats::qt", " ".join(args[0]))
            self.assertNotIn(g["error"]["method_basis"], " ".join(args[0]))
            self.assertGreater(kwargs["timeout"], 0)
            self.assertFalse(kwargs.get("shell", False))


if __name__ == "__main__":
    unittest.main()
