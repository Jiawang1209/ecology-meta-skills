---
name: ecology-meta-extraction
description: Use when extracting ecological study designs, context, treatment statistics or meta-analysis inputs from papers and tables, auditing provenance, or digitizing means and visible error endpoints on clear vertical linear plots. Supports supplied text, tables and calibrated figure selections; not log/broken axes, automatic overlapping-curve recovery, supplement retrieval or statistical synthesis.
---

# Ecology Meta Extraction

Turn supplied papers into research-guided data whose values can be checked against their sources. Text/table extraction uses schema 1.1 (1.0 remains supported). V2 figure digitization produces a separate estimate ledger; never store those values as author-reported facts. Neither mode calculates missing statistics or effect sizes.

## Figure tasks (V2)

For a clear linear mean/error-bar plot, read [figure digitization](references/figure-digitization.md), then use `scripts/digitize.py prepare` and `convert`. The reader selects the correct panel, known ticks, groups, means and visible error endpoints; the script validates coordinates and performs deterministic conversion. Keep original source, panel, calibration, selected pixels, estimates and QA overlay. New image records use version 1.1 with per-side visibility assessments. Preserve unseen or ambiguous endpoints as null: a shaft cut off beneath lettering is not evidence of the true endpoint. Genuine uncapped endpoints need clear style evidence. Statistical error identity requires caption/method evidence; unknown identity remains unknown. CI confidence levels use percent units (90 for 90%, not 0.9), with an explicit level quote; otherwise leave null. A pixel-picking allowance is not a statistical confidence interval. Do not digitize log/broken/rotated axes or hidden overlapping points with this mode. Recheck the unmarked original and overlay, and disclose approximate values and unresolved scientific context. Consistency checks do not detect occlusion automatically.

## Start with the research question

Capture the question, target outcomes, inclusion/exclusion criteria and unresolved choices. Ask only for choices that affect the current extraction; continue independent work. Record provisional criteria as `decisions_pending` rather than treating them as researcher-approved. Use the researcher's language for narrative outputs.

Read [the data contract](references/data-contract.md) before producing JSON. Consult [ecology coding](references/ecology-coding.md) for experimental units or dependencies, and [sample counts and evidence checks](references/counts-and-evidence.md) for count tiers and audit statuses.

## Read and extract

1. Create a working draft with `scripts/extraction.py init`. Register each supplied source file with `register-source`. Registration hashes bytes; it does not parse or confirm readability. Record actual access scope. Use an available PDF/text/table reader; if none can read the source, report that limitation and request readable text. For PDFs, preserve physical page numbers and visually check ambiguous table alignment. For extracted text, state that it is the source actually checked.
2. Identify independent experiments separately from papers. Keep distinct study, comparison, group and timepoint IDs. Record design, experimental unit, blocking/pairing, ecological context, treatment dose/duration and sampling depth when reported. Never equate cores, sequencing reads or repeated observations with independent experimental replicates.
3. Extract one group × outcome × timepoint per observation. Keep original means, medians, SD, SE, CI and units distinct; leave unreported SD null. Record design_n, sampled_n and analysed_n separately, each with its counting unit, scope and evidence. Methods may explicitly support collected samples without proving every sample entered every outcome analysis. Preserve such sampled_n; do not leave all count information hidden just because analysed_n is unknown. The compatibility n field must copy analysed_n's value/status, never another tier.
4. Every populated field needs a source, precise locator and short supporting quote. For PDF or form-feed-paginated text, add integer page using physical PDF/text-page order; retain table/panel/row/column in locator. Prefer short continuous quotes; split distant headers/notes into separate evidence entries. For missing, unreadable, unclear or conflicting values use null/status/reason; preserve conflicting evidence. Create issues for target gaps or dependencies. Route figure geometry to V2; supplement retrieval is outside this version.

## Check and deliver

When figures must be connected to text/table observations, read [review bundles](references/review-bundle.md). Use `scripts/review_bundle.py init/build` for a pinned explicit linkage manifest and portable package. Confirm study, comparison, timepoint, treatment, outcome, units and relevant layer/temperature evidence; never join by group label or list order alone. Preserve unresolved groups, unknown counts and independent review states. Figure estimates stay separate from reported statistics; copied sources and relative paths support review and replay, not automatic scientific approval.

Run `python3 <skill-dir>/scripts/extraction.py validate <extraction.json> --check-files`, then `audit-evidence <extraction.json> --out <new-audit-directory>` and `export <extraction.json> --out <new-export-directory>`. Use `--help`. Audit --strict exits 1 for unresolved quotes/pages; default 0 only means the report was generated. Inspect page_mismatch, needs_visual_review, not_found and source_unreadable instead of treating them all as fabricated quotes or passed evidence. Read unavailable PDF text visually when possible and record what was actually checked; never rewrite a quote or page solely to pass a matcher. Fix structural errors without filling scientific gaps.

Deliver JSON, observation/evidence CSVs and the generated review report; explain coverage and next material needed. An agent may mark a record `source_checked` after checking its evidence, with the agent identified. Only record `human_reviewed` after an actual human review. CLI success, a file hash or this synthetic example does not establish semantic accuracy, analysis readiness, or real-paper performance.
