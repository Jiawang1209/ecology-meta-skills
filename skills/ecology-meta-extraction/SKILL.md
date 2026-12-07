---
name: ecology-meta-extraction
description: Use when extracting or independently checking ecological paper data, reading local PDF/Word/spreadsheet supplements, digitizing clear linear figures, or reviewing source-bound values and missing coverage. Not for effect-size conversion or statistical synthesis.
---

# Ecology Meta Extraction

Extract research-guided ecological data that can be checked against supplied sources. Keep author-reported statistics, graph estimates, raw-observation descriptive summaries and historical processing distinct. Unknown statistics, units, grouping and sample counts stay unknown. This skill does not calculate effect sizes or statistical synthesis.

For ordinary extraction, follow the default sequence below and the [dual-agent workflow](references/dual-agent-review.md). Two fresh source-only readers seal scoped readings before comparison. Compare omissions and values, then resolve against originals. Human review is optional for AI delivery; AI agreement does not establish unknown roles or human approval. Disclose any serial/assisted fallback when fresh dispatch is unavailable.

When already assigned an extractor or independent-reader role, perform only that source-only reading and stop; the controller dispatches the other role and reconciles. Do not recursively create another reader pair.


For a delegated end-to-end or unattended task, use the [shared autonomous controller workflow](../../research_pipeline/autonomous-review-workflow.md) (complete bundle). Make question-specific analyst decisions within the user's authority, retain their provenance, discover the complete requested source scope before selecting effects, and keep work completion separate from fulfilled inference. Past paper IDs, outcomes, doses and times are examples, never default extraction targets. Source-only readers still perform only their assigned role and stop.
## Keep the current task bounded

Before reading, reuse the agreed question/materials and record a short brief: target table and row identity, required statistics/units, actual material scope, protected originals and observable completion criteria. Follow the latest approved scope; defer unrelated features. Add a new parser, conversion or retry only for a demonstrated need. A source-supported value, a structurally valid record and a scientifically comparable value are different checks.

Check paper/study identity, indicator/assay, denominator, group/summary level, time/depth and statistic before mapping values. A DOI does not establish an independent experiment. Shared descriptions need explicit applicable observations, not study-wide inheritance. Use the existing [shared-field rule and command](references/real-paper-review.md#shared-descriptions-with-explicit-targets) only when that materialization is needed; do not repeat it for already complete records.

Template aliases do not establish a common control or biological cohort. Preserve distinct native arms, including separately reported zero-dose controls, until source evidence supports a shared identity; retain the alias-to-source mapping. Independently recheck this even when both readers agree.

## Deliver the research table first

For a researcher-facing handoff, the controller starts from the research question and intended table. With a supplied template, preserve its column order, metric definitions and unit rows; share only blank headers/definitions with source-only readers, not historical values or formulas. Without a template, choose a concise table for the requested variables. Do not hardcode one project's indicators or row count into other projects.

The first visible result is a readable research table with explicit indicator, unit/denominator, actual group/summary level, time/depth, source class and statistic meaning. Author statistics, labelled graph estimates and supported raw descriptive summaries may share this **derived presentation** while their canonical records stay separate. A raw sample SD describes the retained rows; it does not establish analysed_n or independence. Unknown identities and incompatible mappings stay blank with reasons and retained original values. Template Mean/SD/n labels never establish source roles.

When explicit source repeats/counts exist but biological analysis n is unresolved, retain the source count, counting unit/scope, design_n and unknown verified analysed_n separately. The controller may document an **analyst-adopted conditional n** in a clearly labelled note/table in the same primary workbook, with actor/version, exact group/outcome/time/cohort, source rationale, assumptions, risks and use; author response is optional supplementary evidence, never a prerequisite or approval. Do not stop at a blank source n when a defensible conditional-adoption branch is requested. Follow [conditional analyst adoption](../../research_pipeline/source-yield-workflow.md#conditional-analyst-adoption) (complete bundle): the current executable analysis route permits conditional numerical n only in sensitivity; a prospective primary interpretation requires a separately supported method and is not implemented by this note. Never put adopted n into V1/raw analysed_n, strict target fields, conditional SE or acceptance flags. Explicit technical repetition/counterevidence cannot be rescued by a blanket assumption; clear author biological n follows normal extraction. No generic default n, design-n weighting of raw rows, row-number pairing or independent treatment of repeated outcomes.

Default sequence: **confirm targets and row identity → inventory originals and freeze coverage → independent readings and seals → compare omissions before numbers/meaning → select coherent source sets and map → reopen/render the research workbook and check delivery**. Read [research-table handoff and acceptance](references/real-paper-review.md#3-deliver-a-research-table-before-audit-views) for this common controller workflow. Source-only workers stop at their sealed reading. A JSON list or audit export alone does not complete researcher delivery.

## Choose the task

Read only the references needed for the current task; follow their detailed contracts before creating that artifact.

| Task | Read next |
| --- | --- |
| Many papers with durable independent reading, dynamic host concurrency or restart | [Adaptive per-paper workflow](references/adaptive-batch.md) (complete bundle) |
| Extract and independently check supplied papers; handle omissions or reading disagreements | [Dual-agent workflow](references/dual-agent-review.md) |
| Local papers, research template, coverage, source selection and delivery acceptance | [Real-paper review](references/real-paper-review.md), then [explicit V1 target correspondence](../../research_pipeline/target-table-workflow.md) when using that tool (complete bundle) |
| Explicit legacy B1 physical-reading/candidate jobs and their resumable queues | [Batch workflow](references/batch-workflow.md) |
| V1 text/table observations | [Data contract](references/data-contract.md), then [counts and evidence](references/counts-and-evidence.md) |
| Native Word summary tables with merged headers and centre/error cells | [Native summary tables](../../research_pipeline/summary-table-workflow.md) (complete bundle) |
| PDF table cells requiring physical header/context correspondence or explicit OCR estimates | [Source-bound PDF tables](../../research_pipeline/pdf-table-workflow.md) (complete bundle) |
| Missing local tools, capability diagnostics or value-only XLSX without a host renderer | [Portable runtime and basic XLSX](../../research_pipeline/portable-runtime-workflow.md) (complete bundle) |
| Clear linear vertical mean/error graph | [Figure digitization](references/figure-digitization.md) |
| Horizontal/vertical linear figures, unknown centre identity, visible endpoints or per-point review | [Current geometry workflow](../../research_pipeline/figure-geometry-workflow.md) (complete bundle) |
| Extract embedded images and anchored text from PDF/DOCX; compare figure discovery, legends and statistical semantics | [Image and text figure context](../../research_pipeline/figure-context-workflow.md) (complete bundle) |
| Raw spreadsheet summaries or legacy Word attachment graphics | [Source-yield workflow](../../research_pipeline/source-yield-workflow.md) (complete bundle) |
| Discover/download/register supplements | [Supplement discovery](references/supplements.md) |
| Read supplied/downloaded attachments; create cell-bound candidates | [Supplement contents](references/supplement-contents.md) |
| Explicitly associate original observations and figure estimates | [Review bundles](references/review-bundle.md) |
| Review/correct candidates; accepted/provisional data versions | [Reviewed datasets](references/reviewed-datasets.md) |

For ecological design, experimental units, shared controls or repeated observations, consult [ecology coding](references/ecology-coding.md). Search/screening tasks use the separate ecology-literature-search skill; supplied local papers need no fabricated search/download history.

A single paper can use the source-bound V1/V2 route directly; a queue is not required merely because its PDF or attachment is local. For supplied ZIP lineage/leaf selection, use the local-archive sections of the batch reference. An explicitly requested batch or typed-candidate workflow still follows its full contracts.

## Extract from the research question

Declare the complete agreed target dictionary and actual groups/time/depth before transcribing numbers; an old partial extraction is not the remaining-outcome inventory. Distinguish not inspected, unavailable, inspected but absent, unresolved meaning and out-of-scope. Capture eligibility criteria. Preserve unresolved choices in protocol.decisions_pending; continue clearly scoped extraction without inventing researcher approval.

1. Use scripts/extraction.py init and register-source to create a V1 draft and bind actual readable sources. Verify paper identity from its contents, not author/year or directory name alone. Registration and hashes establish byte identity, not successful parsing or publication completeness.
2. Read sources with available text/table/visual tools. Record one group × outcome × timepoint per observation. Retain original units, assay, soil compartment/depth, treatment dose, design and experimental unit. Group-level treatment/material fields describe what that group actually received; do not inherit the study-wide intervention into controls or other arms without source support. See [ecology coding](references/ecology-coding.md) for group versus study scope. Record physical PDF pages, table/figure/panel/row/column and short continuous quotes. Do not combine distant text into a fabricated quote.
3. For new V1 deliveries, use the standard statistical keys and complete protocol.coverage declaration from the [data contract](references/data-contract.md). Missing targets stay as null/status/reason observations in the canonical file and its exports, not only in a side ledger. Preserve mean/median and SD/SE/CI identities. Unknown parentheses or a raw central statistic does not authorize a mean/SD interpretation. Use null plus not_reported, not_accessible, unclear or conflicting with an honest reason; absence from a historical Excel is not source absence.
4. Keep design_n, sampled_n and analysed_n separate, with counting unit, scope and evidence. The schema 1.1 n alias must equal analysed_n, not design or sampling counts. Cores, wells and pooled subsamples are not automatically independent analysis units. Keep shared controls and sample dependencies explicit.
5. Put image-derived values in the separate V2 ledger, not V1 reported fields. Preserve first source-only outputs before reference access or cross-checking. New corrections/reviews use new outputs and retain previous versions.

### Multiple papers and physical readings

Freeze each paper's sources, protocol and reader scope before dispatch. For persistent per-paper E/R and adjudication use the adaptive workflow; explicit B1 jobs keep the batch reference contract. Use actual host subagents with fork_turns=none within normalized host/configured project limits, or honestly labelled serial execution. Count reservations, running and unknown launches plus external occupancy; no universal fixed worker count. A worker receives only its own payload/protocol/inputs and trusted scripts, never another paper's answers.

For explicit B1 physical-reading/candidate jobs, use the batch reference's typed chain, collection and replay; free-form notes cannot complete a typed job. Python helpers do not invoke agents or interpret science. Advanced evaluation/archived-runtime modes are not ordinary extraction prerequisites. Saved historical code remains inert; changed inputs/runtime never silently rebind old runs.

### Attachments

Use actual contents and captions to establish association; filenames and HTTP200 responses alone are insufficient. Preserve unavailable materials and observed failures. Inventory/read attachment scope before creating candidates. Images and unsupported Word structures remain explicit gaps, even when direct body tables are readable.

CSV/TSV/XLSX typed candidates require the explicit version 1.1 contents/reading/candidate chain and real cell locators described in the supplement reference. Formula/cache/text/date cells are not author numerical statistics. Do not aggregate rows **inside the typed-candidate route**, infer units or promote row counts into analysed_n. A separate, explicit [raw descriptive-summary route](../../research_pipeline/source-yield-workflow.md) may retain row membership, formulas, units and independence limitations; derived values do not become reported statistics. Keep candidate ledgers separate from original observations.

### Figures

Choose the current geometry workflow for horizontal/vertical linear graphs, neutral centres or independent point comparisons; keep its packages separate from legacy V2 mean-only configs. The older digitize.py prepare/convert remains available for clear vertical mean/error graphs. Readers select panel, ticks, groups and visible endpoints; scripts convert coordinates and create overlays. Preserve the original image and independently recheck the full panel, labels and caption.

Do not use this mode for log/broken/rotated axes or unresolved overlaps. Record per-side visibility; a shaft obscured by lettering or a hidden lower endpoint stays null. Genuine uncapped endpoints require style evidence. Error identity needs caption/method evidence; unknown stays unknown. CI levels use percent units (90 for 90%, not 0.9) and an explicit level quote. Picking allowance is not a statistical confidence interval or total uncertainty.

## Check and hand off

Finish the requested researcher delivery with the research table first and retain canonical records behind it. Read the [Excel export section](references/dual-agent-review.md#unified-excel-delivery) for the existing audit exporter, basic/optional host backends, checked source links and retained alternatives. Its eight-sheet projection is an evidence view, not an automatic template mapper. Use available host spreadsheet tools or the bundled value-only writer to organize the project table; do not add a new generic exporter just to finish one paper. Do not describe CSV files as an XLSX workbook or edit sealed source readings to populate it. Distinguish saved-value/link checks from actual rendering and native Excel verification.

Run:

```sh
python3 <skill-dir>/scripts/extraction.py validate extraction.json --check-files
python3 <skill-dir>/scripts/delivery_check.py extraction.json --out new-delivery-check
python3 <skill-dir>/scripts/extraction.py audit-evidence extraction.json --out new-audit
python3 <skill-dir>/scripts/extraction.py export extraction.json --out new-export
python3 <skill-dir>/scripts/review_summary.py extraction.json --out new-review
```

Use --help for arguments. DOCX evidence uses a physical paragraph/cell ref from the data contract; never invent Word page numbers or flatten table cells. Preserve partial scope. Audit --strict exits 1 for unresolved quotations/pages/locations; default 0 only means the report was generated. Inspect mismatched locations, unscoped matches, needs_visual_review, not_found and source_unreadable. A PDF glyph may require visual review; do not rewrite evidence merely to satisfy the matcher.

For new deliveries, resolve delivery_check findings and inspect coverage.csv with the canonical export/review: keep every declared target and a known or explicitly unknown error_type. This checks structure/declared coverage, not scientific completeness. Also apply the [source-set and delivery checklist](references/real-paper-review.md#source-sets-and-delivery-acceptance); automated V1 correspondence rejects mixed observation IDs within one displayed group/outcome, but no validator proves the true sampling cohort or cross-class compatibility.

Before sealing, use the [source-only semantic check](references/counts-and-evidence.md): every quote must support its field at the claimed group/outcome/time/statistic scope. Literal matching elsewhere is insufficient; source-only checks and unresolved issues stay beside the draft. Put labels on outcome, methods on assay fields and units on unit, not unrelated citation fragments on identity.

Present the primary workbook, usable value counts by source class and readable gaps first. Keep source/observation/evidence ledgers and immutable alternatives available. Explicit --figure inputs remain separate estimates without automatic scientific linkage. Historical comparisons must match study, actual group level, outcome, time, unit, error and n scope; similar values or row order do not establish a match.

V1/V2 validation and AI source checks do not confer human approval, scientific correctness or analysis readiness. An agent may declare source_checked with its identity; human_reviewed requires actual human review. Accepted fields, accepted mappings and source-backed corrections use the existing review-decision/dataset workflow with complete lineage and current-input-bound human records. New views never create acceptance.

Repository-only raw-format developer checks are described in [tabular validation](references/tabular-validation.md); their historical scope is not an operational prerequisite or a scientific benchmark.
