#!/usr/bin/env python3
"""Conservative v2 native-unit and mean-CI normalization (stdlib and base R only).

This module never chooses biological n or infers an interval's sampling method.
The caller validates source membership and biological-n status with group_values.
"""
import copy
import math
import os
import shutil
import statistics
import subprocess


class ConversionError(ValueError):
    """An unsupported or insufficiently evidenced normalization request."""


# Each exact alias is expressed in g/kg. No chemical/basis interpretation occurs.
_MASS_UNITS = {"%": 10.0, "g/kg soil": 1.0, "g/kg": 1.0, "g kg-1": 1.0,
               "mg/kg soil": .001, "mg/kg": .001, "mg/g": 1.0}
_T_QUANTILE = """args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) == 2L)
p <- as.numeric(args[[1L]])
df <- as.numeric(args[[2L]])
stopifnot(is.finite(p), p > 0.5, p < 1, is.finite(df), df > 0)
cat(sprintf('%.17g', stats::qt(p, df=df)))
"""


def _require(condition, message):
    if not condition:
        raise ConversionError(message)


def _number(value, name, minimum=None, integer=False):
    valid = False
    if type(value) in (int, float):
        try:
            valid = math.isfinite(value)
        except OverflowError:
            pass
    _require(valid, name + " must be a representable finite number, not bool/string/null")
    _require(minimum is None or value >= minimum, name + " below minimum")
    _require(not integer or int(value) == value, name + " must be an integer")
    return value


def _text(value, name):
    _require(isinstance(value, str) and bool(value.strip()), name + " must be nonempty text")
    return value


def _object(value, name, required, optional=()):
    _require(isinstance(value, dict), name + " must be an object")
    _require(not (set(required) - set(value)), name + " missing required fields")
    _require(not (set(value) - set(required) - set(optional)), name + " contains unsupported fields")
    return value


def _evidence(value, name):
    _object(value, name, ("source_id", "locator", "quote"))
    for field in ("source_id", "locator", "quote"):
        _text(value[field], name + "." + field)


def _t_quantile(probability, df, rscript):
    executable = rscript if rscript is not None else os.environ.get("ECOLOGY_META_RSCRIPT") or shutil.which("Rscript")
    _require(isinstance(executable, (str, os.PathLike)) and bool(str(executable).strip()),
             "t CI requires an available Rscript (argument, ECOLOGY_META_RSCRIPT, or PATH)")
    # Only numeric parameters are passed as trailing arguments; source prose is never evaluated.
    try:
        result = subprocess.run([str(executable), "--vanilla", "-e", _T_QUANTILE,
                                 format(probability, ".17g"), format(df, ".17g")],
                                capture_output=True, text=True, timeout=30, check=False)
        _require(result.returncode == 0, "base R t quantile failed")
        quantile = float(result.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ConversionError("base R t quantile unavailable or invalid") from exc
    _number(quantile, "t quantile", minimum=0)
    _require(quantile > 0, "t quantile must be positive")
    return quantile


def normalize_group(group, target_unit, n_used, rscript=None):
    """Return (v1-compatible deep copy, audit notes), refusing scientific guesses.

    A rounding_tolerance, when present, is the largest endpoint rounding error
    in source units. It must be smaller than the CI halfwidth, and the midpoint
    may differ from the reported mean by at most this allowance. Without it,
    only small floating-point error is accepted. No n is derived or overwritten.
    """
    _require(isinstance(group, dict), "group must be an object")
    _number(n_used, "n_used", minimum=2, integer=True)
    source_unit = _text(group.get("unit"), "unit")
    _text(target_unit, "target_unit")
    _evidence(group.get("unit_evidence"), "unit_evidence")
    mean = _object(group.get("mean"), "mean", ("value", "evidence"))
    mean_value = _number(mean["value"], "mean.value")
    _evidence(mean["evidence"], "mean.evidence")
    error = group.get("error")
    _require(isinstance(error, dict), "error must be an object")
    normalization = group.get("normalization")
    if normalization is not None:
        _object(normalization, "normalization", ("source_basis", "target_basis", "rationale"))
        for field in ("source_basis", "target_basis", "rationale"):
            _text(normalization[field], "normalization." + field)
        _require(normalization["source_basis"] == normalization["target_basis"],
                 "normalization requires the same explicit source and target basis")
    if source_unit == target_unit:
        factor = 1.0
        rule = "identity unit"
    else:
        _require(source_unit in _MASS_UNITS and target_unit in _MASS_UNITS,
                 "unsupported mass-concentration unit conversion")
        _require(normalization is not None, "unit conversion requires an explicit same-basis declaration")
        factor = _MASS_UNITS[source_unit] / _MASS_UNITS[target_unit]
        rule = "exact same-basis mass-concentration scaling"
    _require(math.isfinite(factor) and factor > 0, "conversion factor must be finite and positive")
    out = copy.deepcopy(group)
    notes = {"original_mean": copy.deepcopy(mean), "original_error": copy.deepcopy(error),
             "original_unit": source_unit, "unit_evidence": copy.deepcopy(group["unit_evidence"]),
             "target_unit": target_unit, "factor": factor, "rule": rule,
             "normalization": copy.deepcopy(normalization), "n_used": n_used}
    error_type = error.get("type")
    if error_type in ("SD", "SE"):
        _object(error, "error", ("type", "value", "evidence"))
        error_value = _number(error["value"], "error.value", minimum=0)
        _evidence(error["evidence"], "error.evidence")
        notes.update(derived_role=error_type, formula="target mean = source mean * factor; target uncertainty = source uncertainty * factor")
    elif error_type == "CI":
        _object(error, "error", ("type", "lower", "upper", "level", "distribution", "statistic", "scale", "method_basis", "evidence"),
                ("df", "rounding_tolerance"))
        _evidence(error["evidence"], "error.evidence")
        _text(error["method_basis"], "error.method_basis")
        _require(error["statistic"] == "mean" and error["scale"] == "raw", "only raw-scale mean CIs can yield SE")
        _require(error["distribution"] in ("normal", "t"), "CI distribution must be explicitly normal or t")
        lower = _number(error["lower"], "CI lower")
        upper = _number(error["upper"], "CI upper")
        _require(lower < mean_value < upper, "CI must be ordered with mean strictly inside")
        width = upper - lower
        _number(width, "CI width", minimum=0)
        halfwidth = width / 2
        allowance = _number(error.get("rounding_tolerance", 0), "rounding_tolerance", minimum=0)
        _require(allowance < halfwidth, "rounding allowance must be smaller than the interval halfwidth")
        # Baseline ULPs alone can dwarf a narrow CI. Cap automatic arithmetic
        # noise at a tiny fraction of its halfwidth; unresolved centering needs
        # explicit source-rounding evidence rather than invented precision.
        epsilon = min(32 * max(math.ulp(float(mean_value)), math.ulp(float(lower)), math.ulp(float(upper))),
                      halfwidth * 1e-12)
        _require(abs((mean_value - lower) - (upper - mean_value)) <= 2 * allowance + epsilon,
                 "CI is asymmetric about its mean without adequate source rounding allowance")
        level = _number(error["level"], "CI level")
        _require(0 < level < 100, "CI level must be a percent strictly between 0 and 100")
        probability = .5 + level / 200
        _require(.5 < probability < 1, "CI level is outside representable quantile range")
        df = None
        if error["distribution"] == "t":
            df = _number(error.get("df"), "CI df", minimum=1, integer=True)
            quantile = _t_quantile(probability, df, rscript)
        else:
            _require("df" not in error, "normal CI must not supply t df")
            quantile = statistics.NormalDist().inv_cdf(probability)
        error_value = halfwidth / quantile
        error_type = "SE"
        out["error"] = {"type": "SE", "value": error_value, "evidence": copy.deepcopy(error["evidence"])}
        notes.update(confidence_level=level, distribution=error["distribution"], df=df, q=quantile,
                     rounding_tolerance=allowance, method_basis=error["method_basis"], derived_role="SE",
                     formula="source SE = (upper - lower) / (2 * q); target SE = source SE * factor; target mean = source mean * factor")
    else:
        raise ConversionError("error.type must be SD, SE or identified CI")
    target_mean = _number(mean_value * factor, "target mean")
    target_error = _number(error_value * factor, "target uncertainty", minimum=0)
    out["mean"]["value"] = target_mean
    out["error"]["value"] = target_error
    for field in ("unit", "unit_evidence", "normalization"):
        out.pop(field, None)
    notes.update(target_mean=copy.deepcopy(out["mean"]), target_error=copy.deepcopy(out["error"]))
    return out, notes
