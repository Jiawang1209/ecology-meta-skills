---
name: ecology-meta-extraction
description: Use when extracting ecological study context and statistics, auditing paper evidence, digitizing clear vertical linear mean/error plots, reading DOCX/PDF or supplied ZIP supplements, or recording source-bound review decisions and versioned field exports. Keeps author values, estimates and uncertain claims separate; does not perform effect-size conversion or statistical synthesis.
---

# Ecology Meta Extraction

Extract research-guided ecological data that can be checked against supplied sources. Keep author-reported values, graph estimates and historical processing separate. Unknown statistics, units, grouping and sample counts stay unknown. This skill does not calculate effect sizes or statistical synthesis.

## Choose the task

Read only the references needed for the current task; follow their detailed contracts before creating that artifact.

| Task | Read next |
| --- | --- |
| Local folder of papers/attachments; concise researcher handoff; historical Excel comparison | [Real-paper review](references/real-paper-review.md) |
| Multiple papers, isolated workers, resumable queues or explicit direct-file physical-reading jobs | [Batch workflow](references/batch-workflow.md) |
| V1 text/table observations | [Data contract](references/data-contract.md), then [counts and evidence](references/counts-and-evidence.md) |
| Clear linear vertical mean/error graph | [Figure digitization](references/figure-digitization.md) |
| Discover/download/register supplements | [Supplement discovery](references/supplements.md) |
| Read supplied/downloaded attachments; create cell-bound candidates | [Supplement contents](references/supplement-contents.md) |
| Explicitly associate original observations and figure estimates | [Review bundles](references/review-bundle.md) |
| Review/correct candidates; accepted/provisional data versions | [Reviewed datasets](references/reviewed-datasets.md) |

For ecological design, experimental units, shared controls or repeated observations, consult [ecology coding](references/ecology-coding.md). Search/screening tasks use the separate ecology-literature-search skill; supplied local papers need no fabricated search/download history.

A single paper can use the source-bound V1/V2 route directly; a queue is not required merely because its PDF or attachment is local. For supplied ZIP lineage/leaf selection, use the local-archive sections of the batch reference. An explicitly requested batch or typed-candidate workflow still follows its full contracts.

## Extract from the research question

Capture the target outcomes, groups, timepoints and eligibility criteria. Preserve unresolved choices in protocol.decisions_pending; continue clearly scoped extraction without inventing researcher approval.

1. Use scripts/extraction.py init and register-source to create a V1 draft and bind actual readable sources. Verify paper identity from its contents, not author/year or directory name alone. Registration and hashes establish byte identity, not successful parsing or publication completeness.
2. Read sources with available text/table/visual tools. Record one group × outcome × timepoint per observation. Retain original units, assay, soil compartment/depth, treatment dose, design and experimental unit. Group-level treatment/material fields describe what that group actually received; do not inherit the study-wide intervention into controls or other arms without source support. See [ecology coding](references/ecology-coding.md) for group versus study scope. Record physical PDF pages, table/figure/panel/row/column and short continuous quotes. Do not combine distant text into a fabricated quote.
3. For new V1 deliveries, use the standard statistical keys and complete protocol.coverage declaration from the [data contract](references/data-contract.md). Missing targets stay as null/status/reason observations in the canonical file and its exports, not only in a side ledger. Preserve mean/median and SD/SE/CI identities. Unknown parentheses or a raw central statistic does not authorize a mean/SD interpretation. Use null plus not_reported, not_accessible, unclear or conflicting with an honest reason; absence from a historical Excel is not source absence.
4. Keep design_n, sampled_n and analysed_n separate, with counting unit, scope and evidence. The schema 1.1 n alias must equal analysed_n, not design or sampling counts. Cores, wells and pooled subsamples are not automatically independent analysis units. Keep shared controls and sample dependencies explicit.
5. Put image-derived values in the separate V2 ledger, not V1 reported fields. Preserve first source-only outputs before reference access or cross-checking. New corrections/reviews use new outputs and retain previous versions.

### Multiple papers and physical readings

Freeze each paper's sources, protocol and complete reader plan before B1 init/claim. Use actual host subagents with fork_turns=none, at most three, or honestly labeled serial execution. A worker receives only its own payload/protocol/inputs and trusted scripts; no other paper or manual-reference answers.

batch_hostworker.py read produces physical readings; the AI writes separate source-bound unreviewed notes. The controller finalizes, replays and records the closed graph. Raw readings/notes cannot complete an extraction job requesting typed candidates. Python does not invoke agents or interpret science. Candidate input, field-role evidence and independent field/mapping decisions follow the batch reference; do not substitute free-form JSON or notes for accepted typed artifacts.

After producers stop, collect and validate the complete run. Advanced evaluation, archived-runtime compatibility, scoped prediction freezes and blank annotation kits are documented in the batch reference; do not load those modes for an ordinary paper extraction. These tools require the repository or complete trusted bundle. Saved historical code remains inert, and runtime/source/options changes cannot silently rebind old runs.

### Attachments

Use actual contents and captions to establish association; filenames and HTTP200 responses alone are insufficient. Preserve unavailable materials and observed failures. Inventory/read attachment scope before creating candidates. Images and unsupported Word structures remain explicit gaps, even when direct body tables are readable.

CSV/TSV/XLSX typed candidates require the explicit version 1.1 contents/reading/candidate chain and real cell locators described in the supplement reference. Formula/cache/text/date cells are not author numerical statistics. Do not aggregate rows, infer units or promote row counts into analysed_n. Keep candidate ledgers separate from original observations.

### Figures

Use digitize.py prepare/convert for a clear vertical linear graph. The reader selects panel, ticks, groups, means and visible error endpoints; the script converts coordinates and creates an overlay. Preserve the original image and recheck the overlay.

Do not use this mode for log/broken/rotated axes or unresolved overlaps. Record per-side visibility; a shaft obscured by lettering or a hidden lower endpoint stays null. Genuine uncapped endpoints require style evidence. Error identity needs caption/method evidence; unknown stays unknown. CI levels use percent units (90 for 90%, not 0.9) and an explicit level quote. Picking allowance is not a statistical confidence interval or total uncertainty.

## Check and hand off

Run:

```sh
python3 <skill-dir>/scripts/extraction.py validate extraction.json --check-files
python3 <skill-dir>/scripts/delivery_check.py extraction.json --out new-delivery-check
python3 <skill-dir>/scripts/extraction.py audit-evidence extraction.json --out new-audit
python3 <skill-dir>/scripts/extraction.py export extraction.json --out new-export
python3 <skill-dir>/scripts/review_summary.py extraction.json --out new-review
```

Use --help for arguments. DOCX evidence uses a physical paragraph/cell ref from the data contract; never invent Word page numbers or flatten table cells. Preserve partial scope. Audit --strict exits 1 for unresolved quotations/pages/locations; default 0 only means the report was generated. Inspect mismatched locations, unscoped matches, needs_visual_review, not_found and source_unreadable. A PDF glyph may require visual review; do not rewrite evidence merely to satisfy the matcher.

For new deliveries, resolve delivery_check findings and inspect its coverage.csv with the canonical export/review: all declared target rows must remain present, and standard error_type must carry known or explicitly unknown identity. This opt-in check does not change legacy validation or interpret science.

Before handoff or source-first sealing, check scientific support separately from literal matching: each attached quote must support its field at the claimed group/outcome/timepoint/statistic scope. A correct quote elsewhere does not excuse an unrelated extra quote. Put definitions/row labels on outcome, methods on assay/processing fields and units on unit; preserve related information without attaching generic methods/citation fragments as identity evidence. Reopen the source around group exceptions and outcome abbreviations; record the source-only semantic check and unresolved items as described in [counts and evidence](references/counts-and-evidence.md).

Present the concise review.md/review.csv first, with summary.json for record IDs, source locations, input receipts and unresolved reasons. Explicit --figure inputs add separate validated estimates without automatic scientific linkage. Keep detailed source/observation/evidence ledgers available. Counts of coverage rows or output files are not counts of successfully extracted statistics. A historical reference must match study, group/stratum, outcome, timepoint, unit, error type and n scope before numerical comparison; do not force a match by order or similar values.

V1/V2 validation and AI source checks do not confer human approval, scientific correctness or analysis readiness. An agent may declare source_checked with its identity; human_reviewed requires actual human review. Accepted fields, accepted mappings and source-backed corrections use the existing review-decision/dataset workflow with complete lineage and current-input-bound human records. New views never create acceptance.

Repository-only raw-format developer checks are described in [tabular validation](references/tabular-validation.md); their historical scope is not an operational prerequisite or a scientific benchmark.
