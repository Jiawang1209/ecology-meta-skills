#!/usr/bin/env python3
"""Prepare and replay source-pinned independent-group ROM/MD/Hedges g inputs (stdlib only)."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile


class InputError(ValueError):
    """Invalid or unsupported analysis input; nothing may be inferred to repair it."""


EFFECT_FIELDS = (
    "scenario_id scenario_kind comparison_id study_id measure outcome unit "
    "treatment_label control_label treatment_mean control_mean treatment_error control_error "
    "treatment_error_type control_error_type treatment_sd control_sd treatment_n control_n "
    "treatment_report_n control_report_n treatment_n_status control_n_status yi vi"
).split()
DECISION_FIELDS = "scenario_id comparison_id study_id status reason".split()


def require(condition, message):
    if not condition:
        raise InputError(message)


def text(value, name):
    require(isinstance(value, str) and bool(value.strip()), name + " must be nonempty text")
    return value


def identifier(value, name):
    text(value, name)
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value) is not None,
            name + " must be a portable identifier (letters, digits, underscore, hyphen)")
    return value


def obj(value, name, allowed, required):
    require(isinstance(value, dict), name + " must be an object")
    require(not (set(value) - set(allowed)), name + " contains unsupported fields: " + str(sorted(set(value) - set(allowed))))
    require(not (set(required) - set(value)), name + " missing fields: " + str(sorted(set(required) - set(value))))
    return value


def number(value, name, minimum=None, integer=False):
    finite = False
    if type(value) in (int, float):
        try:
            finite = math.isfinite(value)
        except OverflowError:
            pass  # A mathematical integer may exceed finite machine arithmetic.
    require(finite, name + " must be a representable finite number, not bool/string/null")
    require(minimum is None or value >= minimum, name + " below minimum " + str(minimum))
    require(not integer or int(value) == value, name + " must be an integer biological replicate count")
    return int(value) if integer else value


def load_json(raw):
    def invalid_constant(value):
        raise InputError("Nonfinite JSON constant: " + value)
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "Duplicate JSON key: " + key)
            result[key] = value
        return result
    def finite_float(token):
        value = float(token)
        require(math.isfinite(value), "Nonfinite JSON number: " + token)
        return value
    return json.loads(raw, parse_constant=invalid_constant, parse_float=finite_float, object_pairs_hook=unique_keys)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def evidence(value, source_ids, name):
    obj(value, name, ("source_id", "locator", "quote"), ("source_id", "locator", "quote"))
    require(value["source_id"] in source_ids, name + " references unknown source")
    text(value["locator"], name + ".locator")
    text(value["quote"], name + ".quote")


def group_values(group, source_ids, scenario_kind, name):
    obj(group, name, ("label", "cohort", "mean", "error", "n", "human_reviewed"), ("label", "cohort", "mean", "error", "n"))
    text(group["label"], name + ".label")
    if "human_reviewed" in group:
        require(type(group["human_reviewed"]) is bool, name + ".human_reviewed must be boolean")
    cohort = obj(group["cohort"], name + ".cohort", ("id", "statement"), ("id", "statement"))
    identifier(cohort["id"], name + ".cohort.id")
    text(cohort["statement"], name + ".cohort.statement")
    for field in ("mean", "error"):
        allowed = ("value", "evidence") if field == "mean" else ("value", "type", "evidence")
        obj(group[field], name + "." + field, allowed, allowed)
        evidence(group[field]["evidence"], source_ids, name + "." + field + ".evidence")
    mean = number(group["mean"]["value"], name + ".mean")
    error = number(group["error"]["value"], name + ".error", minimum=0)
    error_type = group["error"]["type"]
    require(error_type in ("SD", "SE"), name + " only SD and SE are supported")
    n = obj(group["n"], name + ".n", ("status", "report_n", "biological_n", "adopted_n", "evidence", "basis", "assumptions", "risks"),
            ("status", "report_n", "biological_n", "adopted_n", "evidence"))
    evidence(n["evidence"], source_ids, name + ".n.evidence")
    if n["report_n"] is not None:
        number(n["report_n"], name + ".report_n", minimum=1, integer=True)
    require(n["status"] in ("reported", "conditional"), name + " unknown n status")
    if n["status"] == "reported":
        require(n["adopted_n"] is None, name + " reported n cannot contain adopted_n")
        analysis_n = number(n["biological_n"], name + ".biological_n", minimum=2, integer=True)
    else:
        require(scenario_kind == "sensitivity", name + " conditional adopted n allowed only in sensitivity")
        require(n["biological_n"] is None, name + " conditional n must not overwrite canonical biological_n")
        analysis_n = number(n["adopted_n"], name + ".adopted_n", minimum=2, integer=True)
        text(n.get("basis"), name + ".basis")
        for field in ("assumptions", "risks"):
            require(isinstance(n.get(field), list) and len(n[field]) > 0, name + "." + field + " must be a nonempty list")
            for item in n[field]:
                text(item, name + "." + field)
    sd = error if error_type == "SD" else error * math.sqrt(analysis_n)
    require(math.isfinite(sd), name + " SD conversion overflow")
    return {"label": group["label"], "mean": mean, "error": error, "error_type": error_type,
            "sd": sd, "n": analysis_n, "report_n": n["report_n"], "n_status": n["status"]}


def source_mapping(data):
    sources = data["sources"]
    require(isinstance(sources, list) and len(sources) > 0, "sources must be a nonempty list")
    mapped = {}
    for source in sources:
        obj(source, "source", ("id", "path", "sha256"), ("id", "path", "sha256"))
        sid = identifier(source["id"], "source.id")
        require(sid.casefold() not in {key.casefold() for key in mapped}, "duplicate/case-colliding source id: " + sid)
        path = text(source["path"], "source.path")
        require(isinstance(source["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", source["sha256"]), "source sha256 must be lowercase SHA256")
        suffix = Path(path).suffix.lower()
        if not re.fullmatch(r"\.[a-z0-9]{1,10}", suffix):
            suffix = ".bin"
        mapped[sid] = {"path": "sources/" + sid + suffix, "sha256": source["sha256"]}
    return mapped


def csv_bytes(fields, rows):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def hedges_g(mt, mc, st, sc, nt, nc):
    """Pooled-SD exact gamma correction; metafor SMD, correct=TRUE, vtype=LS.

    Scale the pooled SD before squaring to avoid avoidable overflow/underflow.
    Source SDs remain untouched. This model assumes normal, homoscedastic
    populations; computability is not evidence that those assumptions hold.
    """
    total = nt + nc
    df = total - 2
    scale = max(st, sc)
    require(scale > 0, "SMD requires positive pooled SD")
    pooled_scaled = math.sqrt((nt-1)/df*(st/scale)**2 + (nc-1)/df*(sc/scale)**2)
    require(pooled_scaled > 0, "SMD requires positive pooled SD")
    log_numerator = math.lgamma(df/2)
    log_denominator = math.lgamma((df-1)/2)
    log_scale = .5*math.log(df/2)
    # A declared comparison precision budget for cross-lib lgamma cancellation,
    # not a proven bound on every platform's libm. Do not accept arbitrarily
    # imprecise exact-gamma evaluations merely because the results are finite.
    precision_budget = 8*sys.float_info.epsilon*(1+abs(log_numerator)+abs(log_denominator)+abs(log_scale))
    require(precision_budget <= 1e-8, "SMD exact gamma evaluation precision budget exceeds supported limit")
    correction = math.exp(log_numerator - log_scale - log_denominator)
    require(math.isfinite(correction) and 0 < correction <= 1, "SMD exact gamma correction is not representable")
    delta = mt - mc
    standardized = (delta/scale if math.isfinite(delta) else mt/scale-mc/scale)/pooled_scaled
    yi = correction * standardized
    vi = 1/nt + 1/nc + (yi / math.sqrt(2*total))**2
    return yi, vi


def _derive_v1(data):
    """Validate finite input schema and return deterministic derived file bytes + pins."""
    obj(data, "input", ("schema_version", "question", "sources", "comparisons", "scenarios"),
        ("schema_version", "question", "sources", "comparisons", "scenarios"))
    require(type(data["schema_version"]) is int and data["schema_version"] == 1, "unsupported schema_version")
    question = obj(data["question"], "question", ("text", "outcome", "unit", "measure"), ("text", "outcome", "unit", "measure"))
    for field in ("text", "outcome", "unit"):
        text(question[field], "question." + field)
    require(question["measure"] in ("ROM", "MD", "SMD"), "measure must be ROM, MD or SMD (Hedges' g)")
    pins = source_mapping(data)
    require(isinstance(data["comparisons"], list) and len(data["comparisons"]) > 0, "comparisons must be nonempty list")
    comparisons = {}
    for comparison in data["comparisons"]:
        require(isinstance(comparison, dict), "comparison must be an object")
        cid = identifier(comparison.get("id"), "comparison.id")
        require(cid not in comparisons, "duplicate comparison id: " + cid)
        identifier(comparison.get("study_id"), "comparison.study_id")
        text(comparison.get("design"), "comparison.design")
        if "exclude_reason" in comparison:
            text(comparison["exclude_reason"], "comparison.exclude_reason")
        comparisons[cid] = comparison
    require(isinstance(data["scenarios"], list) and len(data["scenarios"]) > 0, "scenarios must be nonempty list")
    scenario_ids, primary_count, effects, decisions = set(), 0, [], []
    for scenario in data["scenarios"]:
        obj(scenario, "scenario", ("id", "kind", "comparison_ids", "rationale"), ("id", "kind", "comparison_ids", "rationale"))
        sid = identifier(scenario["id"], "scenario.id")
        require(sid not in scenario_ids, "duplicate scenario id: " + sid)
        scenario_ids.add(sid)
        require(scenario["kind"] in ("primary", "sensitivity"), "scenario.kind must be primary or sensitivity")
        primary_count += scenario["kind"] == "primary"
        text(scenario["rationale"], "scenario.rationale")
        selected = scenario["comparison_ids"]
        require(isinstance(selected, list) and len(selected) > 0, "scenario comparison_ids must be nonempty list")
        require(all(isinstance(cid, str) for cid in selected), "comparison_ids must be strings")
        require(len(set(selected)) == len(selected), "duplicate comparison in scenario")
        require(all(cid in comparisons for cid in selected), "scenario references unknown comparison")
        studies = set()
        for cid in selected:
            comparison = comparisons[cid]
            require("exclude_reason" not in comparison, "excluded comparison cannot be selected: " + cid)
            obj(comparison, "comparison " + cid,
                ("id", "study_id", "design", "outcome", "unit", "unit_evidence", "treatment", "control", "human_reviewed",
                 "time", "depth", "assumptions", "risks", "transformations", "source_class", "selection_reason"),
                ("id", "study_id", "design", "outcome", "unit", "unit_evidence", "treatment", "control"))
            require(comparison["design"] == "independent_groups", "unsupported dependent design: " + comparison["design"])
            require(comparison["study_id"] not in studies, "one comparison per study per scenario; shared controls/time points cannot be pooled")
            studies.add(comparison["study_id"])
            require(comparison["outcome"] == question["outcome"] and comparison["unit"] == question["unit"], "mixed outcomes or units")
            evidence(comparison["unit_evidence"], pins, cid + ".unit_evidence")
            treatment = group_values(comparison["treatment"], pins, scenario["kind"], cid + ".treatment")
            control = group_values(comparison["control"], pins, scenario["kind"], cid + ".control")
            require(comparison["treatment"]["cohort"]["id"] != comparison["control"]["cohort"]["id"],
                    "independent treatment/control arms must not identify the same biological cohort")
            row = {"scenario_id": sid, "scenario_kind": scenario["kind"], "comparison_id": cid,
                   "study_id": comparison["study_id"], "measure": question["measure"], "outcome": question["outcome"], "unit": question["unit"]}
            for prefix, group in (("treatment", treatment), ("control", control)):
                row.update({prefix + "_" + key: value for key, value in group.items()})
            mt, mc, st, sc, nt, nc = (treatment["mean"], control["mean"], treatment["sd"], control["sd"], treatment["n"], control["n"])
            try:
                if question["measure"] == "ROM":
                    require(mt > 0 and mc > 0, "ROM requires positive means")
                    row["yi"] = math.log(mt) - math.log(mc)
                    row["vi"] = (st / mt) ** 2 / nt + (sc / mc) ** 2 / nc
                elif question["measure"] == "SMD":
                    row["yi"], row["vi"] = hedges_g(mt, mc, st, sc, nt, nc)
                    row["effect_unit"] = "dimensionless SD units"
                else:
                    row["yi"] = mt - mc
                    row["vi"] = st ** 2 / nt + sc ** 2 / nc
            except (OverflowError, ZeroDivisionError) as exc:
                raise InputError("effect calculation overflow/underflow") from exc
            require(math.isfinite(row["yi"]) and math.isfinite(row["vi"]) and row["vi"] > 0, "effect and positive sampling variance must be finite")
            effects.append(row)
        for cid, comparison in comparisons.items():
            chosen = cid in selected
            decisions.append({"scenario_id": sid, "comparison_id": cid, "study_id": comparison["study_id"],
                              "status": "selected" if chosen else "excluded",
                              "reason": scenario["rationale"] if chosen else comparison.get("exclude_reason", "Not selected by this scenario: " + scenario["rationale"])})
    require(primary_count <= 1, "at most one primary scenario")
    analysis = {"schema_version": 1, "question": question, "scenarios": data["scenarios"],
                "input_file": "input.json", "effects_file": "effects.csv", "decisions_file": "decisions.csv", "sources": pins,
                "variance_method": "LS", "supported_design": "independent_groups",
                "source_identity": "Hashes and locators establish internal consistency only; original-paper scientific identity requires human review."}
    fields = EFFECT_FIELDS
    if question["measure"] == "SMD":
        fields = EFFECT_FIELDS + ["effect_unit"]
        analysis["effect_method"] = {"name": "Hedges' g", "correction": "exact_gamma",
            "standardizer": "pooled SD", "variance": "LS", "effect_unit": "dimensionless SD units",
            "native_unit": question["unit"], "direction": "treatment_minus_control",
            "model_assumptions": "Independent groups with normal outcomes and homoscedastic population variances; not established by arithmetic",
            "gamma_evaluation": "log gamma; declared cross-library comparison precision budget, not a rigorous libm error bound",
            "gamma_comparison_budget_limit": 1e-8}
    return {"effects.csv": csv_bytes(fields, effects), "decisions.csv": csv_bytes(DECISION_FIELDS, decisions),
            "analysis.json": json_bytes(analysis)}, pins


def derive(data):
    """Version 1 remains byte-compatible; version 2 requires its bounded companions."""
    if isinstance(data, dict) and type(data.get('schema_version')) is int and data['schema_version'] == 2:
        require(not isinstance(data.get('question'), dict) or data['question'].get('measure') != 'SMD',
                'SMD (Hedges g) supports v1 independent groups only; v2 shared-control/block covariance is unsupported')
        try:
            from shared_control import derive_v2
            return derive_v2(data)
        except ImportError as exc:
            raise InputError('Version 2 requires shared_control.py, conversions.py and design_variance.py beside prepare.py') from exc
        except ValueError as exc:
            raise InputError(str(exc)) from exc
    return _derive_v1(data)


def prepare(input_path, output_dir):
    """Create a new immutable-by-contract snapshot; refuse any existing destination."""
    input_path, output_dir = Path(input_path), Path(output_dir)
    require(not output_dir.exists() and not output_dir.is_symlink(), "output directory already exists")
    raw = input_path.read_bytes()
    data = load_json(raw)
    files, pins = derive(data)
    files["input.json"] = raw
    for source in data["sources"]:
        original = Path(source["path"])
        if not original.is_absolute():
            original = input_path.parent / original
        require(original.is_file(), "source missing: " + str(original))
        content = original.read_bytes()
        require(digest(content) == source["sha256"], "source hash mismatch: " + source["id"])
        files[pins[source["id"]]["path"]] = content
    manifest = {"schema_version": 1, "files": {path: digest(content) for path, content in sorted(files.items())}, "sources": pins}
    # A sibling staging directory avoids leaving a half-written canonical result.
    require(output_dir.parent.is_dir(), "output parent directory does not exist")
    staging = Path(tempfile.mkdtemp(prefix=".meta-prepare-", dir=output_dir.parent))
    created_identity = None
    try:
        for name, content in files.items():
            target = staging / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        (staging / "manifest.json").write_bytes(json_bytes(manifest))
        # mkdir is exclusive: a concurrent writer cannot be replaced by rename.
        output_dir.mkdir()
        created = output_dir.lstat()
        created_identity = (created.st_dev, created.st_ino)
        for target in staging.iterdir():
            shutil.move(str(target), output_dir / target.name)
    except BaseException:
        if created_identity is not None:
            try:
                current = output_dir.lstat()
            except FileNotFoundError:
                pass
            else:
                # Never remove an existing or concurrently replaced destination.
                if (current.st_dev, current.st_ino) == created_identity:
                    shutil.rmtree(output_dir)
        raise
    finally:
        shutil.rmtree(staging)
    return output_dir


def validate_prepared(directory):
    """Rehash the exact portable inventory and recompute all derived output bytes."""
    directory = Path(directory)
    require(directory.is_dir() and not directory.is_symlink(), "prepared directory missing or symlink")
    manifest = load_json((directory / "manifest.json").read_bytes())
    obj(manifest, "manifest", ("schema_version", "files", "sources"), ("schema_version", "files", "sources"))
    require(type(manifest["schema_version"]) is int and manifest["schema_version"] == 1, "unsupported manifest schema")
    require(isinstance(manifest["files"], dict), "manifest.files must be an object")
    inventory = set()
    for path in directory.rglob("*"):
        require(not path.is_symlink(), "snapshot symlink forbidden")
        if path.is_file():
            inventory.add(path.relative_to(directory).as_posix())
        else:
            require(path.relative_to(directory).as_posix() == "sources", "unexpected snapshot directory")
    require(inventory == set(manifest["files"]) | {"manifest.json"}, "snapshot file inventory mismatch")
    for name, checksum in manifest["files"].items():
        require(digest((directory / name).read_bytes()) == checksum, "snapshot hash mismatch: " + name)
    data = load_json((directory / "input.json").read_bytes())
    derived, pins = derive(data)
    require(manifest["sources"] == pins, "source pin mapping mismatch")
    expected_files = set(derived) | {"input.json"} | {p["path"] for p in pins.values()}
    require(set(manifest["files"]) == expected_files, "unexpected or missing canonical snapshot file")
    for pin in pins.values():
        require(digest((directory / pin["path"]).read_bytes()) == pin["sha256"], "source pin hash mismatch")
    for name, content in derived.items():
        require((directory / name).read_bytes() == content, "recomputed output mismatch: " + name)
    return data


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__)
    if args and args[0] == "validate":
        parser.add_argument("command", choices=["validate"])
        parser.add_argument("prepared_dir")
        parsed = parser.parse_args(args)
        operation = lambda: validate_prepared(parsed.prepared_dir)
        success = "Validated portable snapshot"
    else:
        parser.add_argument("input_json")
        parser.add_argument("--out", required=True)
        parsed = parser.parse_args(args)
        operation = lambda: prepare(parsed.input_json, parsed.out)
        success = "Prepared portable snapshot"
    try:
        operation()
    except (InputError, OSError, ValueError, TypeError, KeyError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 2
    print(success)
    return 0


if __name__ == "__main__":
    sys.exit(main())
