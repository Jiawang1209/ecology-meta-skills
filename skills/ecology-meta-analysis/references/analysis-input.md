# Independent-group analysis input v1

This reference describes schema1; existing ROM/MD derived layouts remain unchanged. For native unit/identified mean-CI conversion or explicitly evidenced same-time shared-control effects, use [schema2](analysis-input-v2.md); its companion modules must accompany prepare.py.

`prepare.py` is a self-contained Python 3 standard-library program. It performs
no search, source extraction, unit conversion, model fitting, or automatic
scientific identity certification. All numbers in `examples/meta-analysis/`
are synthetic. An analyst must establish compatible outcomes, units, biological
cohorts and independence from the original sources before selecting comparisons.

```sh
python3 /path/to/prepare.py /path/to/input.json --out /path/to/NEW_DIR
python3 /path/to/prepare.py validate /path/to/NEW_DIR
```

The output parent must exist. The output directory must not exist, including an
empty directory or symlink. A validation failure before writing leaves no output.
If publication fails, the newly created output is removed so preparation can be
retried; an existing or concurrently created destination is preserved.
The input and original sources are read only. There is no overwrite mode.
Python callers may use `prepare(input_path, output_dir) -> pathlib.Path` and
`validate_prepared(directory) -> dict` (the unchanged parsed original input).
`InputError` subclasses `ValueError`; CLI failures return exit code 2.

## Finite JSON schema

The root has exactly `schema_version: 1`, `question`, `sources`, `comparisons`
and `scenarios`. JSON duplicate keys, nonfinite constants/exponents, numeric
strings and booleans in numeric fields are invalid. No embedded commands,
formulas or code are evaluated. Identifiers contain 1–80 ASCII letters, digits,
underscores or hyphens, beginning with a letter/digit. Paths are input data,
never executable instructions.

`question` has four required strings: `text`, `outcome`, `unit`, and `measure`.
`measure` is `ROM` (uncorrected natural-log response ratio), `MD` (treatment
minus control), or `SMD` ([independent-group Hedges' g](hedges-g.md), exact gamma
correction and LS variance). One input represents one compatible outcome/unit pool; selected
comparison `outcome` and `unit` must match the question exactly.

`sources` is a nonempty list of `{id, path, sha256}`. Paths can be absolute or
relative to the original input file. The required lowercase SHA256 pins the
entire original file. IDs are unique, including case-insensitive uniqueness for
portable source filenames. Every source must exist and match its pin before
preparation. Sources are copied to `sources/{id}{lowercase_suffix}`; missing or
unusual suffixes become `.bin`. Explicit IDs make references deterministic.

`comparisons` is a nonempty list. A selected comparison has these required fields:

| Field | Meaning |
| --- | --- |
| `id`, `study_id` | Stable comparison and study identities; do not assign different study IDs to evade dependence checks |
| `design` | Exactly `independent_groups` for computation |
| `outcome`, `unit` | Compatible normalized analysis outcome and unit |
| `unit_evidence` | Source evidence supporting the units; conversions require explicit retained notes |
| `treatment`, `control` | Group objects described below |

Optional comparison fields are `human_reviewed`, `time`, `depth`, `assumptions`,
`risks`, `transformations`, `source_class` and `selection_reason`. These context
fields are preserved as supplied, without evaluating or certifying their content.
In particular, `transformations` may record original values/unit and an exact
upstream conversion such as percent × 10 to g/kg. The program does not perform
that conversion or verify its scientific appropriateness.

Each group has `label`, `cohort`, `mean`, `error`, `n`, and optional boolean
`human_reviewed`:

```json
{
  "label": "N addition",
  "cohort": {
    "id": "studyA_N_last",
    "statement": "Mean, SD and biological n refer to the same independent plots at the same sampling time/depth."
  },
  "mean": {"value": 12, "evidence": {"source_id": "synthetic", "locator": "line 7", "quote": "treatment mean 12, SD 2, n 4"}},
  "error": {"value": 2, "type": "SD", "evidence": {"source_id": "synthetic", "locator": "line 7", "quote": "treatment mean 12, SD 2, n 4"}},
  "n": {
    "status": "reported", "report_n": 4, "biological_n": 4, "adopted_n": null,
    "evidence": {"source_id": "synthetic", "locator": "line 7", "quote": "treatment mean 12, SD 2, n 4"}
  },
  "human_reviewed": false
}
```

Every evidence object requires nonempty `source_id`, `locator` and short original
supporting `quote`; the source ID must be declared. This applies separately to
mean, error, n and units. Quotes and cohort statements are analyst assertions:
hash/structure validation does not verify their semantic truth or mark a row
human reviewed. A cohort statement must explicitly establish that mean, error
and biological n refer to the same group/time/depth/statistical population.
Treatment and control must have distinct cohort IDs; identical cohort IDs are
incompatible with an independent-groups declaration.

Mean/error values must be finite numeric values representable in machine
arithmetic; arbitrarily large Python/JSON integers are rejected as input errors.
Errors must be nonnegative and
typed `SD` or `SE`; CI, pooled error, unspecified error and paired/clustered
designs are unsupported. ROM additionally requires strictly positive means.
Analysis n must be an integer ≥ 2. Zero/nonfinite computed sampling variance is
rejected. `report_n` remains a distinct author-reported count (integer ≥ 1 or
null), and may refer to a different reported aggregation only when the analyst's
source evidence and cohort interpretation explain it.

For `n.status: "reported"`, `biological_n` is required and `adopted_n` must be
null. For `n.status: "conditional"`, `biological_n` must remain null and
`adopted_n` supplies the sensitivity-only analysis count. Conditional n also
requires a nonempty `basis` string, nonempty `assumptions` list and nonempty
`risks` list, each containing nonempty strings. It cannot be selected in a
primary scenario. Neither condition changes `report_n`, canonical
`biological_n`, original values, or `human_reviewed` flags. Conditional n does
not establish independence or resolve repeated measures/shared controls.

Unsupported/missing comparisons can be retained as excluded rows. Their minimum
fields are `id`, `study_id`, `design` and a nonempty `exclude_reason`; remaining
source/context/original fields are preserved in the input. Such records need
not invent missing means/errors/n, and cannot be selected by any scenario.

`scenarios` is a nonempty list of `{id, kind, comparison_ids, rationale}`. `kind`
is `primary` or `sensitivity`; at most one primary is allowed. A sensitivity-only
package is allowed. IDs and rationale must be explicit and comparison lists
nonempty. Each scenario selects at most one comparison per study, without
duplicates. Different scenarios may reuse the same comparison, and may select
an alternative time/dose from a study. A single-study scenario is allowed for
effect presentation; model software must suppress pooled inference for k=1.
The rationale should freeze selection independently of effect sign or p value.

## Computation and R interface

`SD = SE × sqrt(analysis_n)` for SE inputs; SD inputs are unchanged. With
independent groups t and c, the exact formulas are:

```text
ROM yi = ln(mean_t) - ln(mean_c)
ROM vi = SD_t²/(n_t × mean_t²) + SD_c²/(n_c × mean_c²)
MD  yi = mean_t - mean_c
MD  vi = SD_t²/n_t + SD_c²/n_c
```

These are large-sample (`LS`) sampling variances, with **no bias correction of
ROM yi**. For these ROM/MD definitions the matching metafor call explicitly uses
`vtype="LS"` and `correct=FALSE`; package defaults can bias-correct ROM yi.
SMD instead uses the [exact Hedges' g correction](hedges-g.md), `correct=TRUE`. No optimizer is
implemented here. Independence is a required design assertion, not something
random effects can repair.

The new directory contains exactly:

| File | Interface |
| --- | --- |
| `input.json` | Byte-identical original input, including original paths, author values, annotations and flags |
| `sources/*` | Byte-identical originals with deterministic portable names |
| `effects.csv` | One selected comparison row per scenario, schema below |
| `decisions.csv` | Every comparison × scenario: `scenario_id,comparison_id,study_id,status,reason`; unselected rows have explicit exclusion/selection reasons |
| `analysis.json` | Schema version, question/scenarios, relative `input_file`, `effects_file`, `decisions_file`, source map, `variance_method:"LS"`, `supported_design:"independent_groups"`, and identity limitation |
| `manifest.json` | `schema_version:1`, `files` mapping every other relative filename to SHA256, and `sources` map `{id:{path,sha256}}` |

`effects.csv` columns, in order:

```text
scenario_id,scenario_kind,comparison_id,study_id,measure,outcome,unit,
treatment_label,control_label,treatment_mean,control_mean,
treatment_error,control_error,treatment_error_type,control_error_type,
treatment_sd,control_sd,treatment_n,control_n,
treatment_report_n,control_report_n,treatment_n_status,control_n_status,yi,vi
```

Means/errors are the supplied analysis values. `_sd` is derived SD; `_n` is the
selected reported biological or conditional adopted analysis n. Empty
`_report_n` means null. Numeric CSV cells use finite decimal representations.
All source-field detail remains in `input.json`; it must accompany the CSV.

For SMD only, `effects.csv` adds `effect_unit` (dimensionless SD units), retaining
`unit` as the native measurement unit. `analysis.json` adds `effect_method` with
the exact correction, LS variance, native/effect units, direction and assumptions.
ROM/MD derived bytes retain their existing schema unchanged.

The R runner must call the Python `validate` CLI before reading effects, then
recompute each selected row using the raw means/SD/n and metafor. It must write
its results to a separate new directory, preserving this canonical inventory.

Portable validation ignores stale original paths and uses copied source pins.
It checks exact filenames (including no extras/symlinks), all SHA256 hashes,
source mapping, and deterministic recomputation of effects/decisions/analysis.
Moving the whole directory is supported. Rehashing a changed CSV in the manifest
cannot defeat recomputation. This is an internal-consistency snapshot, not a
signature or protection against coordinated replacement of input and evidence.
Treat prepared outputs as immutable; create a new directory for revisions.

## Actual model execution

After preparation, run the companion script with an existing R environment:

```sh
Rscript --vanilla /path/to/skill/scripts/analyze.R /path/to/PREPARED /path/to/NEW_MODEL_OUTPUT --library /path/to/project-r-library --python /path/to/python3
```

`metafor` and `jsonlite` are required. `--library` adds an existing project library; it does not install or modify packages. Use the intended R executable explicitly when several R installations exist. `--python` selects the interpreter for validation of the complete prepared package. The runner checks the package and recalculates effects with `metafor::escalc(vtype="LS", correct=TRUE)` for SMD and `correct=FALSE` for ROM/MD before publishing any result. It never edits the prepared data.

Outputs are `results.json`, `models.csv`, `leave-one-study.csv`, `report.md`, `sessionInfo.txt`, `analysis-executed.R` and PNG/PDF forest and sensitivity plots. Actual REML models use Knapp-Hartung inference and save residual df; common-effect fits are separate sensitivity results. Each declared scenario has at most one comparison per study. A single study receives one `method:none`, `single_study_descriptive` record with an individual approximate interval, not a pooled model. Zero remaining studies receive `not_estimable` and an explicit reason. Fit failures and warnings remain visible. Declared per-comparison assumptions and risks also travel into the result JSON and readable report. Inputs explicitly tagged `source_class:"synthetic"` for all selected comparisons receive synthetic labels on both plots. No file is overwritten.

Keep the entire analysis skill directory, prepared package, model outputs and project library/version record available for reruns. R packages are external dependencies, not included in the portable skill bundle. The standalone synthetic example can test installation without research data; its invented numbers are not empirical results.
