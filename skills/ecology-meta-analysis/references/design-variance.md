# Primary adoption and complete-block variance

Read this for a new primary-use decision or a blocked treatment/control design. Use the existing [v2 input](analysis-input-v2.md) and commands. This is an optional v2 extension; old inputs replay unchanged. Keep `design_variance.py` with prepare.py and the existing companions. No arbitrary user-supplied V, incomplete-block reconstruction or repeated-time joint covariance is accepted.

## Adoption is a recorded scientific interpretation

For newly prepared primary comparisons, record a comparison `adoption` object:

```json
{
  "role": "primary",
  "basis": "Positive source evidence connects the intended biological treatment replicates with the group statistic.",
  "source_design": "Actual design as reported, including any nested or block wording.",
  "interpretation": "The particular treatment and control units adopted for this comparison.",
  "evidence": {"source_id": "paper", "locator": "Methods and target table", "quote": "Supporting original statement"},
  "assumptions": ["Unresolved but defensible unit interpretation, stated explicitly."],
  "risks": ["Remaining allocation, interference, measurement and missingness concerns."],
  "known_invalid_replication": false
}
```

All fields are required when the object is supplied; evidence uses the existing source pin. Role is primary, sensitivity or exclude. A primary scenario cannot select a sensitivity/exclude decision. Primary-eligible comparisons may be reused in a sensitivity scenario. Known invalid replication is refused in **any** selected sampling-variance analysis; descriptive source values can still be retained outside that analysis.

Base the decision on positive evidence for the biological treatment unit, matching mean/error/n cohort, compatible outcome/basis/background and result-independent time/depth/dose choices. Distinguish author statements from the analyst's interpretation. An unreported detail or the word “nested” alone is not proof of pseudoreplication. Conversely, multiple samples within one known fertilized area do not create treatment replication. Do not infer matching blocks from row order or repeated sample labels. An author reply is optional evidence, never the entry requirement.

Primary adoption does not require every uncertainty to disappear. H06 C2016 illustrates a defensible interpretation from three physically described replicate plots per treatment, random placement and matching table n=3. Its independently fertilized plot interpretation and risks remain visible; the source n is unchanged. Conditional adopted **numbers** still follow the existing sensitivity-only n contract. Legacy inputs without this record retain historical behavior and are not retroactively certified.

A primary data set may contain one experiment with several dose effects. It supplies primary eligible effects, not a cross-study pooled estimate. Replace a whole repeated-year cohort for time sensitivity; do not count each year or dose as a new experiment.

## Two finite sampling designs

Set affected comparison `design` to `blocked_groups`. Each scenario adds `sampling_designs`, one record per affected selected study. Keep the existing shared-control `dependence` declaration for multiple doses. Every design record requires exact study_id, time, depth, selected arm_ids, rationale and source evidence; it must describe one common control and distinct treatment arms at the same time/depth.

Example assumed-correlation record:

```json
{
  "type": "assumed_block_correlation", "study_id": "trialA",
  "time": "latest", "depth": "0-10 cm",
  "arm_ids": ["A_C", "A_low", "A_high"],
  "rho": 0.5,
  "rationale": "Hypothetical complete shared blocks; correlation not supplied by the source.",
  "evidence": {"source_id": "paper", "locator": "Experimental design", "quote": "Source design statement"}
}
```

This type is **sensitivity-only**, including rho=0. All arms require equal biological n and an explicit complete common-block interpretation. For a arms, rho must be strictly between -1/(a-1) and1. This is an equicorrelation of arm means within the complete design, not a source estimate or a random-effects correlation parameter. A grid such as0/.25/.5/.75 explores assumptions; it does not establish that the true correlation lies in that range. D05 additionally lacks confirmation that its two sampled plots per arm represent the same sampled blocks. H02 lacks plot-level SOC/block mapping. Neither becomes empirically corrected because a grid runs.

For verified raw blocks, use type `matched_blocks`, replace rho with `unit` and `blocks`:

```json
"unit": "g/kg",
"blocks": [
  {"id": "B1", "values": {"A_C": 9, "A_low": 11, "A_high": 14},
   "evidence": {"source_id": "raw", "locator": "Block B1 plot means", "quote": "Supporting raw row identifiers"}}
]
```

The fragment illustrates one row; at least two blocks are required. Each row has one biological plot mean per selected arm, complete unique block IDs and source evidence for the matching. Unit must equal the analysis unit. If transformed, retain native source values/units and record the transformation; do not silently rescale raw rows. Input group mean/SD must match those raw-derived summaries to the finite1e-10 absolute tolerance; group biological n must be source-reported and equal the block count. Use raw-derived input statistics rather than forcing rounded author summaries to agree; preserve the original author table separately. Counts of wells, cores or spreadsheet rows do not establish biological blocks.

## Computation and audit

Let S be covariance of the arm means. For matched blocks, S is the sample covariance of the block-level arm values divided by B. For the assumed method, Sii=SDi²/n and Sij=rho×sqrt(Sii×Sjj). For ROM, each contrast Jacobian row has +1/meanT and -1/meanC; for MD it has +1 and -1. All contrast variances and covariances are computed as **V=J S J'**. T–C and T–T covariance affect the diagonal and off-diagonal; retaining only a common-control contribution is insufficient for correlated arms.

Original marginal mean/error/n remain in input and effect columns. Adjusted vi and full V are derived analysis quantities, not new author SD. New sampling records add `design-audit.json` and config `design_audit_file`: ordered arm/effect IDs, source arm statistics, S, J, V, method, rho or raw block membership, and evidence. All derivatives are pinned and deterministically rederived. Invalid, zero or numerically unresolved variances and singular V are refused without diagonal repair. Two raw blocks with multiple dose effects may be rank-deficient; a predeclared single comparison may remain possible.

R still verifies point effects against metafor. For new designs it independently reconstructs raw S or assumed S and J, then verifies J S J' against V before any model, including single-study cases. It does not require a blocked vi to equal the independent-arm escalc variance. Whole-study deletion uses the corresponding validated V submatrix. Old inputs retain their existing numerical results. Source validation and matrix arithmetic do not certify the truth of the declared biological unit.

Method references: [sampling-error dependence and V](https://wviechtb.github.io/metafor/reference/vcalc.html), [models consuming full V](https://wviechtb.github.io/metafor/reference/rma.mv.html). Within-block raw matching, assumed correlations and between-study random effects are different quantities; a more complex model does not recover unreported block information.
