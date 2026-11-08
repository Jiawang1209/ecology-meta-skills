# Supplied papers: concise extraction and review

Use this route for a local folder of papers/attachments and a researcher who needs a short, inspectable result. It composes existing inventory, V1/V2 extraction and evidence auditing. It does not replace typed candidate acceptance, calculate effect sizes or repair a historical reference dataset.

Before starting, record the agreed question, supplied material scope, intended table/row identity, required units/statistics, preservation boundary and completion criteria in a short task brief. Reuse prior decisions still in force; do not restart a finished phase or expand tools merely to fill unsupported cells. Report source reading, structural checks and scientific comparability separately.

## 1. Inventory and decide what belongs to each paper

From the full repository or complete portable bundle, choose new output paths outside the source directory:

```sh
python3 -B -S -m research_pipeline.local_library scan --root /data/papers --library-id pilot --out /results/inventory
python3 -B -S -m research_pipeline.library_triage /results/inventory --source-root /data/papers --out /results/triage
```

The original inventory retains every observed entry. The separate advisory triage distinguishes known system metadata, material hints and needs-review records. A hidden PDF is not discarded; an unknown format is not automatically a system file. Name/content conflicts remain unresolved. Candidate file count is not a paper count or publication completeness. Existing unassigned mapping states do not disappear.

Check title/DOI/design in the actual source and match attachment captions/content. A single paper can use source-bound V1/V2 extraction directly. For multiple papers with independent readers, durable stages or restart, freeze each paper's own sources and targets using the [adaptive workflow](adaptive-batch.md). Explicit legacy B1 physical-reading/candidate jobs retain the [batch workflow](batch-workflow.md) contract. The agent prepares hashes and declarations; do not ask a researcher to hand-enter hash values. Never silently use every directory entry as a scientific source or infer attachment ownership from a filename alone. Do not add queue machinery to a simple single-paper task unless the requested artifact requires it.

## 2. Extract source-first and preserve scientific types

Use the [data contract](data-contract.md) and existing V1/V2 routes. For new deliveries, declare protocol.coverage from the research targets and actual groups/timepoints before transcribing numerical values. Keep every declared combination as a canonical V1 observation, including null/status/reason for unavailable or unreported values; an external missing ledger or issue alone does not preserve export coverage. Use canonical error_type and central_statistic/central_statistic_type keys, never substitute custom aliases. Distinguish numerical values from missing coverage slots. Retain original unit/denominator, sampling time, experimental unit, SD/SE/CI and all three n tiers. Cores, wells and pooled subsamples do not automatically supply analysed_n.

For DOCX, use a direct body paragraph or physical-cell ref. Physical cell index is not a merged visual column. Preserve partial reading and unsupported story parts; a table caption in one cell cannot authenticate the meaning of another cell's number without separate evidence. Undeclared parentheses or central-statistic identity stays unknown.

For graphs, retain original, calibration, picks, visible endpoints and overlay. Estimates stay in the V2 ledger; invisible endpoints remain null. Unsupported geometry or an unclear error type is a reason to retain a gap, not to guess. TIFF may be viewed/rendered by the host, but the physical batch text reader does not perform OCR on it.

Before sealing, perform the source-only semantic check from [counts and evidence](counts-and-evidence.md): check actual treatment/material per group and the support role of every outcome-identity quote; inspect the source rather than treating a literal audit match as approval. Keep the check record and unresolved findings alongside the draft.

Each fresh-context extraction worker reads its own sources/target only, then seals first outputs before reference access. The controller can use a separate reviewer while another paper is being read, but it must not send historical numbers or corrections back into an unsealed source-first draft. AI verification is not human review.

## 3. Deliver a research table before audit views

### Define the visible table and row identity

The controller uses the research question and supplied blank template to record target indicator code/name, definition or assay, target unit/denominator, required statistics and row identity. Preserve supplied column order and unit rows unless the user requests a change; template EC codes and field labels are targets, not author evidence. Another project may use different indicators or a long table. Keep study/site, actual treatment/stratum, sampling time/depth and **summary level** distinguishable. Marginal lithology, marginal land-use and joint groups are different rows, not interchangeable versions of the same group. Shared-control contrast copies need an explicit link to one source control, not extra independent observations.

Give independent readers the blank field definitions, originals and scope. Keep historical filled values/formulas out of their first readings. Do not begin a second search, batch queue or new parser merely to organize a supplied single paper.

### Map without changing scientific meaning

- Bind each project indicator to the actual source name, assay and compartment. Preserve an alias decision; similar acronyms, total versus organic analytes, plant versus soil values, or acid versus alkaline assays do not automatically merge. New source outcomes outside the template can remain visible in the original-value view.
- Keep original value/unit and a separate target-unit value with factor/formula, source inputs and scope. Apply only supported dimensional conversions on the same analyte, denominator and sampling basis. SOC-normalized activity cannot be relabelled per gram soil; unmatched aggregate SOC means do not automatically authorize that conversion. Unresolved mappings stay blank in the target cells, with their raw values visible.
- A known unit does not identify a mean or error. Do not put an unknown centre into Mean, an undefined parenthesis into SD, or SE into SD. A requested deterministic SE-to-SD calculation needs supported SE, corresponding analysed n and an explicit project rule; it remains a labelled derived value outside canonical reported fields. No default imputation or effect calculation is introduced here.
- Keep known design/sampling counts visible even when analysis n is unknown. Do not use cores, assay wells, marginal sample totals or historical n to fill a different outcome/group's analysed n.

### Shared descriptions with explicit targets

Distinguish a source report from the experiment it describes; related reports may share a study, while one report can contain multiple studies. Reuse existing explicit identities rather than equating DOI count with independent study count. Compare values only after indicator/assay, denominator, actual group/summary level, time/depth and statistic match; do not force an automatic equivalence key from similar labels.

When a controller needs to materialize a common descriptive field, enumerate the actual observations it applies to. Region/soil background may be common; treatment, dose and sampling time require their own scope evidence. A study-wide mention does not establish that every arm received it. Reopen source exceptions before selecting targets. Keep already complete fields as they are.

The existing V1 CLI can create a separate draft from explicit assignments:

```sh
python3 skills/ecology-meta-extraction/scripts/extraction.py apply-shared extraction.json assignments.json --out new-draft/extraction.json
```

The agent prepares this small assignment input, not the researcher:

```json
{"actor":"actual-controller","assignments":[{
  "field":"metadata_Region",
  "field_value":{"value":"Northwest Guangxi","status":"reported","evidence":[{"source_id":"S_MAIN","page":2,"locator":"PDF p2 section 2.1","quote":"northwest of Guangxi"}]},
  "reason":"Source background applies to this explicitly selected observation.",
  "targets":[{"observation_id":"O_C01_M01","study_id":"CHEN_STUDY","group_id":"M01","timepoint_id":"T01"}]
}]}
```

Use actual IDs and a source-checked continuous quote from the current material. Each assignment is confined to one study with explicit four-part target identities. Empty/duplicate/mismatched targets, conflicting or unresolved existing values and protected statistic/count/group/outcome/unit fields are rejected. Same known values retain their original evidence; new descriptions require valid registered evidence. The tool mechanically checks contracts and source bytes, not whether an arbitrary custom field or quote is scientifically appropriate. Never broadcast statistics through a renamed custom field.

The command prevalidates the whole batch, preserves input and existing output, rebases source paths and records actor/reason/targets in protocol.shared_assignments. Changed observations become unreviewed, never inherited human approval. This is source-backed draft assembly, not a correction of sealed records or an accepted dataset. Use the existing correction/review route for disputed values, and retain the original draft. Source-only readers still seal and stop before the controller combines readings.

### Assemble a readable project workbook

Use available host spreadsheet authoring to organize retained source-bound records. The complete-bundle [explicit V1 target tool](../../../research_pipeline/target-table-workflow.md) can check an Agent-prepared correspondence plan and produce portable CSV/JSON; it does not generate an arbitrary template XLSX. Keep author/graph/raw packages in their respective routes. One workbook will usually contain:

1. **Research table first**: the requested headers/units, readable group labels and actual values. Verified author statistics, source-checked graph mean estimates and explicitly labelled raw descriptive summaries may share a derived table when origin, uncertainty, membership and source association remain inspectable. Mark raw-row sample SD as descriptive; independence and analysed_n can remain unknown. This never rewrites canonical V1/V2 values or promotes acceptance. Unidentified centres remain in the original-value view, not falsely labelled Mean.
2. **Concise gaps/comparison**: missing targets, unsupported or unread material, incompatible units/groups, source conflicts and pending statistics, with specific reasons. Keep requested unknown rows/cells visible, or explicitly enumerate why requested combinations are outside the displayed source-group table; never silently filter them. Historical comparisons require matching row identity, denominator and statistic role. Repeated controls and non-comparable records are explained separately.
3. **Original values and sources**: literal reported values, raw undefined centres/dispersion, graph estimates and precision, source unit, any adopted conversion, page/table/figure/cell and usable links. Source-only drafts, rejected alternatives and long audit JSON remain available behind this concise view, not as the researcher's starting point.

These are roles, not a mandatory three-tab format. Preserve user layouts, keep numbers numeric and unknowns blank rather than zero, freeze useful identifiers/headers, and show precision appropriate to the source. If original values and normalized values differ, make both and the reason easy to find. A standard eight-tab evidence export alone is insufficient when a project research table is requested.

Before delivery, reopen the saved workbook: verify headers/unit rows, actual group levels, indicator and denominator mappings, mean/SD/SE/n roles, missingness, formulas, numeric types and source links; inspect the rendered primary and explanation views. Report how many source-supported target values were organized, which were estimates/derived, what was not comparable and what remains to do. A complete read with honest gaps is different from a complete numeric dataset. Tool tests, agreement and file counts are not scientific accuracy or proof of reduced manual work.

### Source sets and delivery acceptance

Before reading, freeze the agreed full target dictionary, actual group/time/depth scope and materials. Do not carry a previous partial run's omissions forward as the new inventory. Readers inspect the scoped material independently; compare target coverage first, then numbers and meaning. A complete reading with absent author summaries is different from uninspected material. An available source with unknown mapping still retains its known name, assay and unit.

For each displayed group × outcome × time/depth, select a coherent set: centre, uncertainty and analysed_n must refer to the same statistic, cohort, sample basis and processing. Keep author sets, graph estimates and raw descriptive sets separately traceable. A mean in one table and n in methods can belong together when applicability is supported; a shared filename or observation ID alone proves nothing scientific. Do not borrow graph n for raw rows, combine raw SD with another author mean or relabel conflicting groups. Do not impose a universal table/graph/raw precedence. Judge applicability, completeness, precision and source conflicts; preserve alternatives and the selection reason. Unresolved conflicts remain blank/pending.

The V1 target tool mechanically blanks otherwise admissible cells when one displayed row/outcome selects multiple observation IDs (`statistic_set_mismatch`), retaining their raw candidates and evidence. It does not certify the scientific consistency of a single record or join author/graph/raw records. If a legitimate split report is source-verified, create a separate explicit observation draft with complete scope/lineage using existing rules; do not edit first seals or invent an override merely to pass the check.

Finish with this short checklist, saving a new version rather than repairing an older sealed delivery:

- **Coverage and identity:** every requested combination appears or has an explicit out-of-scope reason; DOI/report/study, indicator/assay, group level, time/depth and dependencies are clear. Shared descriptions have explicit applicable targets.
- **Meaning and use:** source class, unit/denominator/basis, centre/error role and n counting scope are visible. State whether a number is usable for descriptive comparison, only a candidate, or blocked for the intended meta-analysis. A known unit/definition approval is not numeric human acceptance.
- **Sources and conflicts:** main values trace to originals and locators; known original values survive unresolved target mapping; alternatives, duplicates and source disputes remain available. Move complete geometry/raw/source packages together and validate them after moving. Do not deliver a flattened JSON as a replayable package.
- **Saved workbook:** reopen and check numeric types/precision, blanks versus zero, ordered headers/units, group labels, formulas and usable links; recalculate with the actual engine, render and visually inspect the main and explanation views. Record what was actually tested, including native Excel limitations.
- **Honest results:** count author statistics, graph estimates and raw descriptive summaries separately; distinguish first discovery, historical values first displayed and repeated exports. State remaining material/meaning/review blockers; never count coverage rows, agreement or file totals as extraction accuracy.

### Supporting audit views

```sh
python3 skills/ecology-meta-extraction/scripts/extraction.py validate /results/paper/extraction.json --check-files
python3 skills/ecology-meta-extraction/scripts/delivery_check.py /results/paper/extraction.json --out /results/delivery-check
python3 skills/ecology-meta-extraction/scripts/extraction.py audit-evidence /results/paper/extraction.json --out /results/audit
python3 skills/ecology-meta-extraction/scripts/review_summary.py /results/paper/extraction.json --out /results/review
```

If an existing digitization is relevant, explicitly add `--figure /results/figure/digitization.json`; repeat for additional figures. This validates the existing figure sources/assets and recalculates its recorded geometry through the existing converter. It needs optional Pillow. Ordinary V1-only views use Python's standard library with no PDF program or network call.

The view checks registered source byte hashes, not their scientific interpretation. It lists figures separately with `linkage_status=not_assessed`; matching observation IDs or list positions do not establish study/group/timepoint association. For an actual explicit connection, use the existing [review bundle](review-bundle.md) linkage, not this display view.

Before sealing, inspect delivery-check.json/coverage.csv alongside observations.csv and review.csv: all declared targets, including missing combinations, must remain present with the same identifiers and target labels. Resolve contract findings from own sources, retaining earlier attempts. Unknown error identities remain valid unknowns; do not fill them to reduce question counts.

Supporting records:

- `coverage.csv` from delivery_check: one row per declared target, including missing author statistics; `target_outcome` is the requested label, not an author-reported value. Keep the canonical extraction and its protocol.coverage with all other views.

- `review.md`: numerical coverage and grouped review questions, plus open issues and pending protocol decisions.
- `review.csv`: one row per V1 group/outcome/timepoint with original values, states, error identity and n counting scope. Numeric records and coverage-only rows remain distinguishable.
- `summary.json`: input SHA/byte receipts, exact record IDs, evidence locations, source/review states and question reasons. Keep the original extraction and sources for full quotations; the summary is not a self-contained accepted dataset.
- `figure-estimates.csv`, when supplied: separate approximate values and one-sided geometry, never copied into V1 reported means or SD/SE.

Keep these view files behind the primary workbook; retain the detailed ledgers, evidence audits, raw reads and immutable originals for drill-down. Do not turn a large work directory file count into a success count. The view adds no accepted decisions; creating a new accepted/provisional scientific data version still uses the existing [reviewed-dataset workflow](reviewed-datasets.md).

## 4. Compare only after scope is clear

Before using a historical Excel as a reference, verify paper identity, group/stratum, outcome, original unit, timepoint, uncertainty identity and n scope. Marginal lithology summaries cannot fill lithology-by-land-use joint summaries. TDN and DON are different outcomes unless a documented source/processing rule establishes the intended transformation. SOC-normalized activity and dry-soil-normalized activity are different denominators.

Keep author values, graph estimates and historical aggregation/conversion/imputation separate. A formula cache is not a direct author measurement. Repeated controls may be valid contrast rows; preserve their shared identity rather than count them as independent groups. Preserve source-only first drafts and write corrections/comparison in a new version.

Report confirmed matches, source discrepancies, graph agreement and non-comparable records separately. A failure to recover statistics not published in the supplied files is a material gap, not automatically a parsing failure. Missing SD/SE identity or analysed_n requires a research decision; neither hand calculation nor a script can resolve unsupported input assumptions. Effect-size selection and calculation belong to the downstream research analysis.
