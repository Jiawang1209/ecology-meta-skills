# Independent-group Hedges' g (v1 only)

Use `question.measure: "SMD"` in the [v1 input](analysis-input.md) for one
source-defined continuous outcome and native unit, one comparison per declared
independent study per scenario. The analyst checks experiment identity and
statistic/cohort compatibility against original sources. Study count is never
inferred from DOI or rows. SMD is optional; choose the estimand from the question
before looking at effect directions.

The finite implementation is **Hedges' g**, using pooled SD under the independent
normal-group, homoscedastic population model. It is not Cohen's d, Glass' delta,
SMDH, an approximate correction, LS2 or a dependency-adjusted effect:

```
N = n_t + n_c; df = N - 2
s_p = sqrt(((n_t-1) SD_t^2 + (n_c-1) SD_c^2) / df)
J(df) = Gamma(df/2) / (sqrt(df/2) Gamma((df-1)/2))
g = J(df) (mean_t - mean_c) / s_p
var_LS(g) = 1/n_t + 1/n_c + g^2/(2 N)
```

The library check is exactly
`metafor::escalc(measure="SMD", vtype="LS", correct=TRUE, ...)`.
The LS variance uses corrected g in the last term; multiplying the entire
variance by J² would implement a different method. The preparation evaluates
the gamma expression through log gamma and scales the pooled SD before
squaring; nonrepresentable results are rejected. The actual R check must pass
before any model output is published. This is a finite floating-point workflow,
not a promise for arbitrary extreme magnitudes or replicate counts.

At larger finite n, cross-library log-gamma cancellation can exceed a fixed
1e-12 comparison threshold even though both use the same exact formula. SMD
uses a declared comparison precision budget
`B = 8 epsilon (1 + abs(lgamma(df/2)) + abs(lgamma((df-1)/2)) + abs(0.5 log(df/2)))`.
Both preparation and R reject B > 1e-8 before publishing. The usual yi/vi
comparison allowance `1e-12 max(1, abs(value))` is augmented by `abs(g) B`
for yi and `(g/sqrt(N)) B (g/sqrt(N))` for vi. This is a conservative,
size-aware cross-library comparison allowance, not a rigorous universal libm
error bound, a new estimator, or statistical uncertainty. `results.json` and
the report save maximum actual differences, allowances and precision budgets.
ROM/MD retain their original fixed 1e-12 comparison rule.

Each biological n must be an integer ≥2. Source SD/SE must be nonnegative and
the pooled SD strictly positive. One arm SD may be zero if the other is positive;
this is computable but does not establish homoscedasticity. Both SDs zero are
rejected. Means may be zero or negative, and g=0 is valid. Same-group
`SD = SE sqrt(n)` remains the only v1 error conversion; retain the original
SE, its identity, its evidence and the supported biological n. Unknown error,
technical replicates, a different measurement level's SD or another group's n
cannot supply a valid effect. Conditional n remains sensitivity-only.

Positive g means treatment greater than control; it is not automatically a
benefit. Source/native `unit` remains in input and effect rows. `effect_unit`
is explicitly **dimensionless SD units**, and `analysis.json`/`results.json`
retain correction, variance, direction and population assumptions. Model tables,
report text and both plot axes say Hedges' g. Do not exponentiate g, label it a
native-unit mean difference, or infer ecological importance from a universal
small/medium/large label.

Dimensionless values do not establish that different instruments, outcomes,
organs or denominators measure the same construct. This first SMD route still
rejects mixed native outcomes/units; it performs no automatic cross-scale
construct harmonization. It does not expand raw-unit/batch adapters or v2.
Paired, repeated, clustered, shared-control and block SMD are explicitly
unsupported, including in v2. A random intercept cannot replace their missing
sampling covariance. Old v2 ROM/MD shared-control and block methods remain
available under their existing contracts.

REML/Knapp-Hartung and common-effect sensitivity retain the existing independent
study model rules. One study is descriptive with a pointwise approximate
interval and no pooled p-value. Alternative selections do not increase k.
Small n and few studies require caution even when all calculations pass.

## Reproducible synthetic exercise

`examples/meta-analysis/smd-input.json` and `smd-source.txt` contain invented
numbers only, explicitly tagged synthetic and sensitivity-only. They are not
field results or a validation of the population model. Run from the complete
portable layout, using fresh output paths and your existing project R library:

```sh
python3 -B -S skills/ecology-meta-analysis/scripts/prepare.py examples/meta-analysis/smd-input.json --out /absolute/new-smd-prepared
python3 -B -S skills/ecology-meta-analysis/scripts/prepare.py validate /absolute/new-smd-prepared
/path/to/Rscript --vanilla skills/ecology-meta-analysis/scripts/analyze.R /absolute/new-smd-prepared /absolute/new-smd-results --library /absolute/existing-r-library --python /path/to/python3
```

Keep the complete skill, prepared package with copied source pins, executed R,
model outputs and `sessionInfo.txt`. The output preserves the exact R code used;
R/metafor/jsonlite remain external dependencies, never installed automatically.
Moving the entire bundle/prepared package supports offline source replay.

## Method sources

- [Official metafor escalc documentation](https://wviechtb.github.io/metafor/reference/escalc.html): SMD pooled SD, correction and LS options.
- [Official escalc implementation](https://github.com/wviechtb/metafor/blob/master/R/escalc.r): corrected yi and LS denominator `2*(n1i+n2i)`.

Consult the actual installed package version recorded in the run. These sources
specify arithmetic; source evidence must justify a dataset's scientific use.
