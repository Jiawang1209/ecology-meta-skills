---
name: ecology-meta-extraction
description: Use when extracting study designs, ecological context, treatment/control statistics, or meta-analysis inputs from ecology papers and readable tables according to a research question. Also applies to auditing existing extractions for provenance. V1 covers supplied text and readable tables; figure digitization, supplement retrieval, and statistical synthesis are separate later capabilities.
---

# Ecology Meta Extraction

Turn supplied papers into a research-guided dataset whose values can be checked against their sources. V1.1 extracts reported facts; it does not calculate missing statistics or effect sizes. New records use schema 1.1; existing 1.0 records remain supported.

## Start with the research question

Capture the question, target outcomes, inclusion/exclusion criteria and unresolved choices. Ask only for choices that affect the current extraction; continue independent work. Record provisional criteria as `decisions_pending` rather than treating them as researcher-approved. Use the researcher's language for narrative outputs.

Read [the data contract](references/data-contract.md) before producing JSON. Consult [ecology coding](references/ecology-coding.md) for experimental units or dependencies, and [sample counts and evidence checks](references/counts-and-evidence.md) for count tiers and audit statuses.

## Read and extract

1. Create a working draft with `scripts/extraction.py init`. Register each supplied source file with `register-source`. Registration hashes bytes; it does not parse or confirm readability. Record actual access scope. Use an available PDF/text/table reader; if none can read the source, report that limitation and request readable text. For PDFs, preserve physical page numbers and visually check ambiguous table alignment. For extracted text, state that it is the source actually checked.
2. Identify independent experiments separately from papers. Keep distinct study, comparison, group and timepoint IDs. Record design, experimental unit, blocking/pairing, ecological context, treatment dose/duration and sampling depth when reported. Never equate cores, sequencing reads or repeated observations with independent experimental replicates.
3. Extract one group × outcome × timepoint per observation. Keep original means, medians, SD, SE, CI and units distinct; leave unreported SD null. Record design_n, sampled_n and analysed_n separately, each with its counting unit, scope and evidence. Methods may explicitly support collected samples without proving every sample entered every outcome analysis. Preserve such sampled_n; do not leave all count information hidden just because analysed_n is unknown. The compatibility n field must copy analysed_n's value/status, never another tier.
4. Every populated field needs a source, precise locator and short supporting quote. For PDF or form-feed-paginated text, add integer page using physical PDF/text-page order; retain table/panel/row/column in locator. Prefer short continuous quotes; split distant headers/notes into separate evidence entries. For missing, unreadable, unclear or conflicting values use null/status/reason; preserve conflicting evidence. Create issues for target gaps or dependencies. V1 does not digitize figures or retrieve supplements.

## Check and deliver

Run `python3 <skill-dir>/scripts/extraction.py validate <extraction.json> --check-files`, then `audit-evidence <extraction.json> --out <new-audit-directory>` and `export <extraction.json> --out <new-export-directory>`. Use `--help`. Audit --strict exits 1 for unresolved quotes/pages; default 0 only means the report was generated. Inspect page_mismatch, needs_visual_review, not_found and source_unreadable instead of treating them all as fabricated quotes or passed evidence. Read unavailable PDF text visually when possible and record what was actually checked; never rewrite a quote or page solely to pass a matcher. Fix structural errors without filling scientific gaps.

Deliver JSON, observation/evidence CSVs and the generated review report; explain coverage and next material needed. An agent may mark a record `source_checked` after checking its evidence, with the agent identified. Only record `human_reviewed` after an actual human review. CLI success, a file hash or this synthetic example does not establish semantic accuracy, analysis readiness, or real-paper performance.
