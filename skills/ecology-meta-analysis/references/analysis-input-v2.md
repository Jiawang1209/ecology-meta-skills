# V2: native statistics and same-time shared controls

Optional comparison adoption and complete-block sampling-design fields are specified in [adoption and design variance](design-variance.md). Those fields require the design_variance.py companion. Without them this original v2 contract and derived output bytes remain unchanged; broad unsupported designs do not become supported merely by changing a label.

Read [v1](analysis-input.md) for unchanged source pins, evidence objects, biological/conditional n, cohort rules, publication safety, commands and portable validation. V1 remains byte-compatible. V2 uses the same CLI and root fields, with `schema_version: 2`; keep current-version `prepare.py`, `shared_control.py`, `conversions.py` and `design_variance.py` together. A moved prepared package also needs these scripts for revalidation. Do not mix companion versions. No original value or source is edited.

## Native groups and normalization

Selected comparisons still have `design: "independent_groups"`: the treatment and control themselves must be independent. Comparison/question units are the declared target unit. Each treatment/control adds:

```json
{
  "unit": "%",
  "unit_evidence": {"source_id": "paper", "locator": "Table 1 heading", "quote": "SOC (%)"},
  "normalization": {
    "source_basis": "dry soil mass",
    "target_basis": "dry soil mass",
    "rationale": "Same denominator; percent times ten gives g/kg soil."
  }
}
```

This extends the usual `label,cohort,mean,error,n` group; it is not a complete group. `unit_evidence` is required even for unchanged units. For a different unit, the normalization declaration and identical source/target basis strings are required. Accepted exact mass-concentration aliases: `%`, `g/kg soil`, `g/kg`, `g kg-1`, `mg/kg soil`, `mg/kg`, `mg/g`. They scale to g/kg by factors 10,1,1,1,.001,.001,1 respectively. Identity units may be any identical nonempty string. No dry/fresh conversion, SOC-normalized denominator change, concentration↔stock, SOM↔SOC or element/compound conversion is inferred. A declaration does not prove the denominator scientifically correct.

Scale both mean and SD/SE. SE→SD still uses the same group's biological or explicitly conditional n. Unknown ± stays unknown. CI may replace the SD/SE error object only in this finite form:

```json
{
  "type": "CI", "lower": 8, "upper": 12, "level": 95,
  "distribution": "t", "df": 9,
  "statistic": "mean", "scale": "raw",
  "method_basis": "Methods explicitly states a two-sided Student t interval for this group mean, df=9.",
  "evidence": {"source_id": "paper", "locator": "Methods / Table 1", "quote": "Exact supporting source text"}
}
```

Level is a **percent**, strictly between 0 and 100. A normal CI uses `distribution:"normal"` and omits df. T requires explicit integer df ≥ 1; it is not inferred as n−1. Mean must be inside an ordered, symmetric interval. Optional `rounding_tolerance` is a justified maximum endpoint rounding error in source units, smaller than the halfwidth. Do not use it to excuse a transformed/asymmetric interval. Bootstrap/profile, prediction, effect-size, log-scale and unidentified CIs are unsupported. No silent 1.96 fallback.

`SE=(upper-lower)/(2q)` where q is the declared normal or t quantile, then unit scaling; SD is derived using the matching n. T uses a fixed `stats::qt` template in base R, via `ECOLOGY_META_RSCRIPT` or PATH (the R runner supplies its own executable). It does not evaluate source text. This command can therefore require R even before model fitting. Record source method, df, q, n, formula and original versus derived roles.

## Multiple effects sharing a control

A scenario with multiple effects from one experiment additionally requires:

```json
"dependence": {
  "type": "shared_control",
  "rationale": "Distinct independent treatment plots share this exact same control at one time and depth.",
  "evidence": {"source_id": "paper", "locator": "Experimental design", "quote": "Exact supporting source text"}
}
```

Within each study, all selected contrasts must have explicit identical `time` and `depth`, distinct treatment cohort IDs and one identical common control cohort. Reused cohort IDs must agree globally in study/time/depth and native mean/error/n/unit/basis records. Selecting a cohort twice or changing the common control's statistics is rejected. Distinct study IDs declare independence; verify report families and actual experiment identity from sources before assigning them. Different ID strings are not proof of independent sites/plots.

Diagonal V entries equal the ordinary independent-arm variance. For two contrasts sharing C, the off-diagonal is `SD_C²/(n_C*mean_C²)` for ROM or `SD_C²/n_C` for MD. Across declared independent experiments it is 0. No other correlation or partial sample overlap is inferred. ROM is uncorrected log ratio with LS variance (`correct=FALSE,vtype="LS"` in metafor). Only finite, positive definite, numerically usable V is accepted; no diagonal repair is applied. Conditional n remains sensitivity-only and cannot establish independence or repair known pseudoreplication.

V2 adds `treatment_cohort_id,control_cohort_id` to effects.csv, full keyed `covariance.csv` (`scenario_id,row_id,col_id,covariance,basis`) and `conversions.json` with native/target statistics and transformation audit. All are pinned and rederived during validation; rehashing a tampered derivative is insufficient. Original `input.json` and sources remain byte-identical. Copy the entire prepared directory when moving it.

## Actual models and interpretation

For scenarios with multiple effects per study, R reconstructs and orders V by comparison IDs, checks it, and fits GLS common effect plus REML `rma.mv` with study and nested comparison random intercepts. The working t reference uses **independent-study count−1** df, saved explicitly. This is neither KH nor cluster-robust CR2 and provides no general small-sample guarantee. Both numbers of effects and studies are reported. Variance components are saved; univariate I²/tau² labels are not fabricated. A single independent study with several doses gets descriptive effects, no pooled inference. Whole-study LOO removes every row and its V submatrix. If a remaining scenario has one effect/study, the existing univariate model applies.

Without the optional [complete-block extension](design-variance.md), paired/block-adjusted and correlated-arm variances are not supported. Repeated-time joint, multivariate outcomes and arbitrary user-supplied V remain unsupported. Different times/depths are predeclared alternative scenarios, not extra independent studies. The simple shared-control working model does not resolve a confounded field design. Keep original design, analysis assumptions and risks in the main table and results. Conditional adopted n and hypothetical rho stay sensitivity-only; a source-supported design interpretation may be adopted for primary with its explicit record, without turning assumptions into author statements.

Portable synthetic example: `examples/meta-analysis/shared-input.json` with its own invented source. It demonstrates 4 effects / 3 studies, same-basis percent scaling, explicit common-control V, source SE and code-generated plots. Use the same prepare/validate/analyze commands as v1. CI conversion is separately exercised against base R quantiles. Neither test fixtures nor AI agreement are human scientific ground truth.

Method references: [metafor V construction](https://wviechtb.github.io/metafor/reference/vcalc.html), [rma.mv and inference options](https://wviechtb.github.io/metafor/reference/rma.mv.html), [R t distribution](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/TDist.html).
