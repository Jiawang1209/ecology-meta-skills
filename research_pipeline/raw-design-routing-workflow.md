# Explicit raw stratum selection and sampling design

This adapter wraps the existing complete native raw-unit and strict prepared-v2 engines. It adds no statistical formulas. `raw-unit-analysis-spec@1` keeps its exact all-other-groups behavior and bytes; `raw-unit-analysis-spec@2` explicitly selects one original experiment's arms. Keep using `raw-unit-recipe@1` for DOCX and `@2` for XLSX/CSV, with every original group/member and physical source row retained. See [raw-unit-analysis-workflow.md](raw-unit-analysis-workflow.md) for source, adoption and numeric restrictions.

## Versioned selection contract

The new analysis spec contains exactly the v1 keys plus `selection` and `sampling_design`:

```json
{
  "schema_version":"raw-unit-analysis-spec@2",
  "outcome_id":"mass","measure":"MD","kind":"primary",
  "question":"Explicit within-background contrast",
  "control_group_id":"control","treatment_group_ids":["treatment"],
  "rationale":"Prespecified target arms",
  "selection":{
    "stratum":[{"cell_index":1,"header":"background","value":"actual source token"}],
    "experimental_contrasts":[{"cell_index":2,"header":"arm","interpretation":"Explain this experimental contrast"}],
    "unselected":[{"group_id":"other","reason":"Explain its exclusion from this particular output"}]
  },
  "sampling_design":{
    "type":"independent_groups","rationale":"Source-supported design rationale",
    "interpretation":"Attributed scientific allocation interpretation",
    "evidence":[{"source_id":"methods","locator":{"kind":"docx_block","body_child_index":1},"quote":"Exact methods quotation"}]
  }
}
```

This illustrates the shape; it supplies no paper-specific defaults. Every selected group must be registered, distinct, and in each declared stratum value. Each `cell_index` and `header` must exactly match an actual recipe group column and hence its verified native header/cells. Stratum plus experimental contrast bindings partition every group column. Other source factors cannot silently disappear; a changing cultivar, soil or time factor must be an explicitly justified experimental contrast. `stratum=[]` is permitted for an unstratified selection when every group column is declared as a contrast; no background is invented. Unselected dispositions exactly cover every remaining original group once, including mixtures and other backgrounds.

The complete original raw summary retains every group, original member and original source byte. The output ledger records all members' selected/unselected dispositions and original experiment metadata. Every package from one original experiment retains its same `study_id`; outputs from different strata/outcomes/rho choices are not independent trials and must not be pooled as such. The adapter does not infer whether an analyst's factor interpretation is scientifically appropriate.

## Supported design routes

Every route requires exactly the four common `sampling_design` keys shown above. Evidence is a nonempty list of physically replayable raw evidence objects; a declared `document` location cannot establish the positive methods evidence. Literal quotation checks establish presence, not scientific meaning, applicability or independence. The raw recipe's attributed adoption remains mandatory: unresolved, technical or invalid replication cannot be rescued by this bridge.

`independent_groups` has no additional keys. It uses the unchanged shared canonical control variance. Choosing this route is an explicit source-design interpretation; later A qualification must still establish agreement between source design and variance method. No unknown route falls back to independent variance.

`matched_blocks` additionally requires exactly:

```json
"block_binding": {
  "cell_index":3,"header":"native block",
  "members":[{"unit_id":"row_locator_key","value":"actual native block code"}]
}
```

Supply every selected original biological member exactly once. The block column is a real distinct physical source column, separate from group/component columns. Its actual header and every listed member cell/token must match. XLSX codes use stored text or safe original numeric lexemes, without formulas/caches or display conversions; DOCX/CSV use exact physical text. A repeated integer or row position supplies no default pairing: the caller must bind it explicitly and supply physical methods evidence plus a scientific interpretation establishing the native code's applicability to matched biological units.

Each native code must have exactly one original member from every selected arm; at least two complete blocks are required, with biological n equal to block count. Duplicates, omitted members, incomplete blocks and unequal counts are refused. Each arm/block value comes directly from that original member's selected outcome value, including existing same-unit within-member component sums. The adapter never averages pots, adds SDs, creates missing members, or zips source row order. Generated `block1` keys and recipe `unit_id` keys are analyst locators, not attributed author biological identifiers; the ledger preserves each actual native code, original source cell and member value separately. The existing engine computes the entire V using its existing matched-block covariance/Jacobian path.

`assumed_block_correlation` adds exactly `rho_grid`, a nonempty caller-provided list of unique numbers within the existing strict complete-arm positive-definite bounds. The source must support complete common biological design with equal selected n; physical methods evidence and its attributed interpretation remain required. Unknown native links cannot be relabelled as empirical matching. All scenarios must have `kind="sensitivity"`, including rho=0. A grid may include zero or omit it with scientific justification; the software supplies no default rho. Marginal raw means/SDs/counts stay unchanged. Each declared rho becomes `rho1`, `rho2`, etc. in supplied order; these are sensitivity scenarios, not independent trials or new primary results.

An unsupported/unknown route reports a descriptive design gap and publishes no independent-V analysis. Keep its raw descriptive summary and resolve the gap or choose a justified supported route explicitly.

## Prepare, qualify, run, replay

```sh
python3 -B -S -m research_pipeline.raw_units prepare raw/summary.json selection.json --out bridge
python3 -B -S -m research_pipeline.raw_units validate bridge/manifest.json
python3 -B -S -m research_pipeline.raw_design qualify bridge/manifest.json decisions.json --out qualified
python3 -B -S -m research_pipeline.raw_design run qualified/manifest.json --out result --library /explicit/R/library --rscript /usr/local/bin/Rscript
python3 -B -S -m research_pipeline.raw_design validate result/manifest.json
```

`raw-unit-analysis@2` closes the full `raw/`, strict `prepared/`, original spec bytes, generated input, and `selection-design.json`. Replay re-reads original retained native sources, rechecks every scope/member/evidence binding and regenerates input/ledger before validating full engine effects/V. Repinning a changed derived artifact or ledger does not bypass recomputation.

`qualify` requires caller-provided [A scientific-readiness decisions](scientific-readiness-workflow.md). It invokes A rather than inventing known facts from field labels. It closes both the complete bridge and A qualification; replay also requires A's prepared child to be byte-identical to the source-bound bridge prepared package. Unknown definition, denominator, biological replication or source design stays unknown. For physical A evidence, follow A's current supported native methods locators; no new source-keyword classifier is introduced.

`run` validates the full raw/A chain and calls A's guarded existing R runner only when every requested scenario permits execution. It creates `raw-design-result@1` containing the entire qualified `workflow/`, actual R `models/`, and `execution.json` binding input, full covariance, qualification and results. Move the entire result package; original external paths are unnecessary. Validation replays raw+A+prepared computations, checks existing result scenario/contrast/study identities and checks returned design audit against prepared V. It tolerates only relative numeric JSON serialization loss at 1e-13 (zero remains exact). It does not refit R models, authenticate coordinated replacement of sources and all declarations, or certify biological source meaning; actual R execution evidence and source interpretation remain distinct.
