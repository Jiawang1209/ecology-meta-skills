# Stage 6 — finite independent-group Hedges' g

## Scope and retained boundary

Branch `codex/skill-analysis-extension`, base local main `e90c082`. Add one
measure, v1 independent-group Hedges' g (`SMD`), through source-pinned preparation,
actual R checks/models, PNG/PDF plots, model tables and report. Exact gamma J(df),
pooled SD, treatment minus control, `vtype="LS"`, and `correct=TRUE` are fixed.
The original unit is retained beside dimensionless SD units. One source-defined
native outcome/unit and one contrast per independent study per scenario remain
required. No generic cross-scale construct equivalence, raw-adapter expansion,
paired/repeated/clustered/shared-control/block or v2 SMD is added.

The official [escalc manual](https://wviechtb.github.io/metafor/reference/escalc.html)
and [implementation](https://github.com/wviechtb/metafor/blob/master/R/escalc.r)
were read before production changes. In LS, only the last variance term uses g²;
J² does not multiply the entire variance. Unequal source SDs or one zero SD are
computable with positive pooled SD, but do not establish the assumed normal,
homoscedastic populations. Both zero SDs, n<2 and nonrepresentable results fail.
The exact expression is evaluated in floating point, with an independent R
agreement check before result publication; arbitrary extreme magnitudes/counts
are not promised.

## Test-first evidence and execution

Before implementation, the new SMD preparation suite failed at the original
`measure must be ROM or MD` guard; the old derived-byte test already passed.
The first actual R test then failed at `Effect sizes disagree with metafor`,
showing the old unconditional `correct=FALSE` could not check corrected g.
After conditional correction and method labels, actual R tests passed. The new
portable SMD example test first failed because the resource was absent, then
passed after explicit guide/example inventory additions.

`tests/test_meta_smd.py` covers exact gamma versus the approximate J, LS versus
LS2, unequal n/SD, negative and zero means/effects, one zero SD, invalid pooled
SD, finite arithmetic, same-group SE conversion and source replay, unsupported
designs, mixed native outcomes/units, repeated-study selections and v2 rejection.
The ROM/MD test pins SHA256 values captured from pre-edit base behavior for
`effects.csv`, `decisions.csv` and `analysis.json`. Existing v2 byte regression
and real R covariance/design tests remain in the broader meta test matrix.

`tests/test_meta_smd_r.py` runs real metafor and checks FE by independent weighted
arithmetic, descriptive one-study output, method/unit/correction metadata,
source-code identity, session/package records, and Hedges' g axes extracted from
actual PDFs. Its cold test builds the complete portable bundle outside Git,
moves the bundle, prepares the synthetic example with `python -B -S`, deletes
example paths, relocates the prepared package and runs R twice through a
no-site Python validation wrapper. Result JSON matches exactly; all prepared
bytes remain unchanged. `test_skill_bundle.py` adds a no-site moved-example
replay and extends the independently specified exact delivery inventory by
three resources. No installation or global configuration was performed.

Reproduction commands (project library is read-only and pre-existing):

```sh
ECOLOGY_META_RSCRIPT=/usr/local/bin/Rscript ECOLOGY_META_R_LIBRARY=/Users/liuyue/Desktop/Github_repos/meta-skills/work/end-to-end-meta-20261109/r-library python3 -m unittest discover -s tests -p 'test_meta*.py' -v
python3 -m unittest discover -s tests -p test_skill_bundle.py -v
ECOLOGY_META_RSCRIPT=/usr/local/bin/Rscript ECOLOGY_META_R_LIBRARY=/Users/liuyue/Desktop/Github_repos/meta-skills/work/end-to-end-meta-20261109/r-library python3 -m unittest discover -s tests -p 'test_*compatibility.py' -v
python3 /Users/liuyue/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/ecology-meta-analysis
```

The initial dedicated SMD suites passed 6 Python and 3 actual R tests. After
the precision regression was added, 7 Python and 5 actual R tests passed,
without skips.
The final implementation passed the complete meta matrix: **114 tests in
86.777 seconds**, no skips, including real ROM/MD and SMD R models, shared-control
and block covariance, method labels, forest pagination and source replay. The
complete portable bundle suite passed **38 tests in 42.719 seconds** at the final
code pins. Historical compatibility passed **203 tests in 217.524 seconds**,
no skips, covering current and inert prior profiles, authority definitions,
analysis compatibility and moved no-site replay. The compatibility run overlapped
implementation/review but did not depend on the new SMD fields; the full final
meta and bundle suites were rerun after both fixes. These overlapping wall times
are test execution records, not performance benchmarks.

The analysis skill validator and `git diff --check` passed. The three other
skill entrypoints and `trusted_artifact_profiles.py` are byte-identical to base
`e90c082`; no authority profile was added or weakened. The complete delivery has
173 explicit source resources plus PORTABLE.md, 174 manifest-pinned files and
175 total files including the manifest.

## Independently frozen numerical reference

The parent controller froze an R-only reference before the implementation and
withheld its files until the first implementation/test result. It then sealed
comparison receipts before disclosing reference data to the implementer. This
is an independent numerical implementation check, not ecological validation.

Retained outside Git under main's `work/iteration-20261207/stage6-reference` and
`stage6-real/numeric-v001/root-reference-receipt.json`, with the preserved driver
`check_independent_reference.py`. The oracle SHA256 is
`0ce42b08e645f0288a4dca5387dd5922f141d88be66c09b740e29ef616a1539a`.
Five eligible cases each had original, two scale and swapped-arm variants:
20 numerical comparisons passed, maximum absolute difference
`3.774758283725532e-15`; three invalid cases (both zero SD, one n=1, both n=1)
were rejected. The three-study REML/Knapp-Hartung estimate differed by
`7.077671781985373e-16`; SE, both CI bounds and tau² matched the reference.

Actual runtime: `/usr/local/bin/Rscript`, R 4.6.1 (2026-06-24), metafor 5.2.1,
jsonlite 2.0.0, with the explicit project library above. First sealed v001 implementation pins (before plot/precision refinements):
`prepare.py` SHA256 `685b1956fd17100fef2d9c99a9f9cd9ad67163b39090a5c5ec711084f80868ad`,
`analyze.R` SHA256 `903d7cc7f89bca8acc98c1f0fbe355d18703ece69ab59c76b2b0c7b6cdc293da`.

## Exposed real-PDF regression

The controller froze `stage6-real/input-v001.json` and original PDF hash before
implementation. This is a previously exposed source regression, not a new
holdout. Patykowski 2018 silver-maple root, 180 days, selected NaCl 10
versus its native control: means 60.3 versus 62.7 mg plant^-1, source SD 5.4 versus 1.8,
analysis n=4 per group. It remains sensitivity-only and one contrast, with no
primary inference or cross-study pool.

Actual result: g=`-0.517948885614023`, SE=`0.718865036364129`, pointwise 95% CI
`[-1.92689846663279, 0.891000695404745]`; the only model has method `none`,
`single_study_descriptive`, k=1, and null pooled p-value/tau²/df. The no-primary
warning is retained. Maximum metafor discrepancy is `4.44089209850063e-16`.
PDF and original input bytes stayed unchanged. See ignored receipt
`stage6-real/real-pdf-v001/root-real-pilot-receipt.json`.

The root controller inspected actual synthetic and real PDF/PNG figures. It
found the SMD sensitivity axis title overlapping the method footer. A new
PDF bounding-box test reproduced a -1.028 point gap in both individual and
pooled plots. The SMD-only bottom margin/footer spacing was adjusted; both
now pass the minimum 6 point separation check with the footer retained inside
the PDF page. Old ROM/MD layout values stay unchanged. The failed v001 renders
and original results remain retained.

At final code pins, the controller re-prepared fresh `numeric-v002` and
`real-pdf-v002` packages and ran actual R again. The 20 reference variants and
three invalid-domain rejections retained their previous results. The real model
is exactly the same as v001, including g, SE, interval, descriptive status and
null pooled fields; source PDF and frozen input hashes stayed unchanged. Its
numerical audit records B=`4.48909566473596e-15`, maximum yi comparison allowance
`1.00232512209696e-12`, maximum vi allowance `1.00015053679988e-12`, and actual
maximum discrepancy `4.44089209850063e-16`. See ignored v002 receipts under
`stage6-real/numeric-v002` and `stage6-real/real-pdf-v002`.

Fresh rasterization of all four final PDFs was retained. The controller
visually inspected the two final sensitivity PDF rasters: axis titles and
method footers are clearly separated, with real k=1 descriptive and synthetic
model labels retained. Both forest rasters are byte-identical to their
previously inspected v001 versions; the final forest judgment reuses that
verified raster equality, not a claim of a second manual forest inspection.
See `stage6-real/rendered-v002/root-visual-review.json`.

An independent skill baseline/forward exercise retained all three cases:
independent g follows the finite v1 route, dependent g stays unsupported, and
standardization does not establish construct/unit compatibility. These were
read-only instruction exercises. SPEC independently passed six Python tests;
its default-environment R tests skipped for an unset library. The separate
QUALITY recheck below used the explicit project library without skips.

The root additionally moved the complete 174-manifest-pinned-file bundle,
real prepared package and synthetic prepared package outside Git and moved
them again. Eight absolute-script validation/actual-R commands ran from `/tmp`,
using a no-site Python wrapper and the explicit existing R library. Both
prepared packages stayed byte-identical, and both model result JSON files were
identical across movement. No dependency was installed or bundled implicitly.
Receipt: `stage6-real/moved-final-v002.json`. Local integration is recorded
separately after the reviewed commit.

## Numerical precision regression and independent quality recheck

Independent quality review reproduced an ordinary finite-count failure:
mean_t=1, mean_c=0, both SD=1, n=2000 per group passed preparation but failed
R agreement by `1.81866e-12`. Both programs evaluated exact J; log-gamma
subtraction cancellation differed across runtimes. New tests first reproduced
the n2000/4000/5000 failure and the missing precision-budget rejection.

The SMD-only remedy keeps the exact estimand and LS variance, declares a
size-aware comparison allowance from the log-gamma operand magnitudes, and
rejects precision budget B>1e-8 in both preparation and R. It does not claim
a rigorous universal libm error bound. Results/report record actual differences,
maximum allowances and the budget; these are not statistical uncertainty.
ROM/MD retain their original fixed comparison rule. The [guide](../../skills/ecology-meta-analysis/references/hedges-g.md)
records the complete formula and cap.

The parent controller independently evaluated J using 100-digit Decimal and
integer central-binomial arithmetic, with no new third-party dependency. At
n2000, Python/R absolute J errors were about `3.95e-13` / `2.21e-12`; n4000:
`5.81e-12` / `2.17e-12`; n5000: `2.07e-13` / `1.43e-11`. This demonstrates
why the R double-precision result is not a high-precision oracle at larger n.
Retained diagnostic files are under ignored `stage6-real/gamma-precision/`.

Independent quality recheck of prepare SHA256
`ba647a36d4d6353ed36100b3bb0e678f64ab2a7188b5f6ccce48d407f0a08eda` and R SHA256
`cc2500250a6a29e93bc753372f09480a59c0acb7279f0da926b0d315219aaeea`
passed all 12 targeted SMD tests with the intended actual R/library and no
skips. It separately recreated source-pinned n2000/4000/5000 inputs and checked
recorded discrepancies/allowances, descriptive status and source/prepared byte
preservation. Preparation n=10^9 rejects the precision budget before output;
a deliberately perturbed independent library g by 1e-5 still causes R failure
before publication. Existing ROM/MD byte pins passed. No remaining actionable
quality blocker was reported.

## Remaining limits

Only the finite v1 route is expanded. Sample sizes and independence remain
source-backed analyst declarations; source hashes do not certify them. This
does not establish homogeneous populations, scientific equivalence, unbiased
selection, completeness of searches, publication readiness or ecological
accuracy. R/metafor/jsonlite are external dependencies. Windows, native office
apps, remote CI and other R/package versions were not exercised by this stage.
No push, global skill installation or package installation is authorized or
performed. Local integration is handled separately by the parent controller.
