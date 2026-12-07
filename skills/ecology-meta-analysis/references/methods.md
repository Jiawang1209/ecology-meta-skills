# Methods for the first continuous-outcome analysis

This page retains the independent-study v1 methods. [V2](analysis-input-v2.md) adds finite same-time shared-control V, same-basis mass-concentration scaling and identified raw-scale mean CIs. Its multilevel working t inference uses independent-study df, not KH or CR2; other dependencies remain unsupported.

The [complete-block extension](design-variance.md) additionally derives V from verified block arm means or explicitly hypothetical equal correlations. R checks S and J independently. This optional finite route does not reconstruct missing block membership or certify declared treatment units.

## Estimand and finite support

ROM = ln(mean_t / mean_c). Positive means and ratio interpretation are required. For independent groups, the explicit large-sample approximation is var = SD_t²/(n_t mean_t²) + SD_c²/(n_c mean_c²). MD = mean_t - mean_c with var = SD_t²/n_t + SD_c²/n_c. Define direction as treatment minus/control or treatment/control; positive is not automatically beneficial. Use `metafor::escalc(measure="ROM" or "MD", vtype="LS", correct=FALSE, ...)` as the independent library check; do not silently substitute a bias-corrected estimator. Small n/high CV can make this approximation fragile and must be discussed. For v1 independent-group Hedges' g (`SMD`), read the [exact correction and LS definition](hedges-g.md). Paired-effect variance remains unsupported.

A source SE may be converted via SD = SE * sqrt(n) only for that same group/cohort and supported biological n. Original SE and derived SD remain distinct. Unknown CI/SD/SE, technical replicates and sample-level pooling cannot be repaired through arithmetic. Do not silently impute missing error or use a means-only bootstrap as a substitute for unknown experimental identity.

ROM is invariant to a common positive multiplicative unit factor within a contrast; it does not establish equivalent scientific constructs or equal dry/fresh factors. Record the native denominator and any analyst transformation. MD needs comparable units across the pool. The script requires one declared outcome/unit/measure per input and does not perform generic unit harmonization.

## Main model and sensitivity

For the selected independent-study contrasts, use REML random effects with Knapp-Hartung t inference. Save method/test, independent k, tau², Q, I², estimate/SE/CI, and actual fit warnings. A common-effect fit is a sensitivity analysis with a different assumption, not the default truth. Exponentiate ROM estimates/intervals for ratios or 100*(exp(yi)-1) for percent response; do not relabel log units as percentages.

Two-study models are executable exploratory calculations with very limited degrees of freedom. One remaining study in a leave-one-study analysis is a descriptive individual estimate, not a newly fitted pooled effect. Keep its pointwise interval distinctly labelled. Prediction intervals and moderator/bias analyses are omitted when unsupported by this finite pilot. Do not report precision from the number of alternative rows as if it were independent-study count.

Derive the estimand and comparison/time/stratum selection from the research question before examining effect directions. Discover and retain all requested outcomes and actual combinations first; any restricted selection requires prospective scientific rationale, with remaining evidence retained. There is no default final time or lowest dose. The v1 route permits at most one contrast per independent experiment per scenario; v2 can retain supported same-time shared-control contrasts with the full V. Alternative times and shared-control arms never increase independent k. Compare the estimate and uncertainty across scenarios, not merely whether P crosses a threshold. A more complete future dependent-effect route needs the actual sampling covariance V and defensible model assumptions; it is not supplied by a study random intercept alone.

## Scientific scope and appraisal

State whether eligible studies differ in ecosystem, intervention duration, dose, sampling stratum, outcome assay, measurement basis and design. Document randomization/replication, missingness, selective reporting and potential cointerventions with source support; a software validator does not assess all risk of bias. Keep uncertain interpretation and source quality beside the analysis. An existing-materials test is not an exhaustive search or a new publishable systematic review.

## Primary documentation

- [Effect sizes and sampling variances: metafor escalc](https://wviechtb.github.io/metafor/reference/escalc.html)
- [Random/mixed-effects models and inference: rma.uni](https://wviechtb.github.io/metafor/reference/rma.uni.html)
- [Multivariate models and sampling V: rma.mv](https://wviechtb.github.io/metafor/reference/rma.mv.html)
- [Leave-one-out diagnostics](https://wviechtb.github.io/metafor/reference/leave1out.html)

Read the applicable official methods before expanding support. These references describe methods, not evidence that a particular dataset meets their assumptions.
