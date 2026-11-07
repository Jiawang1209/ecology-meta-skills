# Supplied papers: concise extraction and review

Use this route for a local folder of papers/attachments and a researcher who needs a short, inspectable result. It composes existing inventory, V1/V2 extraction and evidence auditing. It does not replace typed candidate acceptance, calculate effect sizes or repair a historical reference dataset.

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

## 3. Audit and prepare one concise view

```sh
python3 skills/ecology-meta-extraction/scripts/extraction.py validate /results/paper/extraction.json --check-files
python3 skills/ecology-meta-extraction/scripts/delivery_check.py /results/paper/extraction.json --out /results/delivery-check
python3 skills/ecology-meta-extraction/scripts/extraction.py audit-evidence /results/paper/extraction.json --out /results/audit
python3 skills/ecology-meta-extraction/scripts/review_summary.py /results/paper/extraction.json --out /results/review
```

If an existing digitization is relevant, explicitly add `--figure /results/figure/digitization.json`; repeat for additional figures. This validates the existing figure sources/assets and recalculates its recorded geometry through the existing converter. It needs optional Pillow. Ordinary V1-only views use Python's standard library with no PDF program or network call.

The view checks registered source byte hashes, not their scientific interpretation. It lists figures separately with `linkage_status=not_assessed`; matching observation IDs or list positions do not establish study/group/timepoint association. For an actual explicit connection, use the existing [review bundle](review-bundle.md) linkage, not this display view.

Before sealing, inspect delivery-check.json/coverage.csv alongside observations.csv and review.csv: all declared targets, including missing combinations, must remain present with the same identifiers and target labels. Resolve contract findings from own sources, retaining earlier attempts. Unknown error identities remain valid unknowns; do not fill them to reduce question counts.

Default handoff:

- `coverage.csv` from delivery_check: one row per declared target, including missing author statistics; `target_outcome` is the requested label, not an author-reported value. Keep the canonical extraction and its protocol.coverage with all other views.

- `review.md`: numerical coverage and grouped review questions, plus open issues and pending protocol decisions.
- `review.csv`: one row per V1 group/outcome/timepoint with original values, states, error identity and n counting scope. Numeric records and coverage-only rows remain distinguishable.
- `summary.json`: input SHA/byte receipts, exact record IDs, evidence locations, source/review states and question reasons. Keep the original extraction and sources for full quotations; the summary is not a self-contained accepted dataset.
- `figure-estimates.csv`, when supplied: separate approximate values and one-sided geometry, never copied into V1 reported means or SD/SE.

Show these view files first; retain the detailed ledgers, evidence audits, raw reads and immutable originals for drill-down. Do not turn a large work directory file count into a success count. The view adds no accepted decisions; creating a new accepted/provisional scientific data version still uses the existing [reviewed-dataset workflow](reviewed-datasets.md).

## 4. Compare only after scope is clear

Before using a historical Excel as a reference, verify paper identity, group/stratum, outcome, original unit, timepoint, uncertainty identity and n scope. Marginal lithology summaries cannot fill lithology-by-land-use joint summaries. TDN and DON are different outcomes unless a documented source/processing rule establishes the intended transformation. SOC-normalized activity and dry-soil-normalized activity are different denominators.

Keep author values, graph estimates and historical aggregation/conversion/imputation separate. A formula cache is not a direct author measurement. Repeated controls may be valid contrast rows; preserve their shared identity rather than count them as independent groups. Preserve source-only first drafts and write corrections/comparison in a new version.

Report confirmed matches, source discrepancies, graph agreement and non-comparable records separately. A failure to recover statistics not published in the supplied files is a material gap, not automatically a parsing failure. Missing SD/SE identity or analysed_n requires a research decision; neither hand calculation nor a script can resolve unsupported input assumptions. Effect-size selection and calculation belong to the downstream research analysis.
