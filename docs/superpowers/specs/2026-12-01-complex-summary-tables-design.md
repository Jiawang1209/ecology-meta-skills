# Complex summary tables and statistic binding

Date: 2026-12-01. Baseline: `736c4c3`. The user authorized continuing the previously proposed complex-table and statistic-bundling improvement. This first working increment targets native Word tables, where real retained sources demonstrate multi-row merged headers, vertically merged grouping cells and combined mean/error cells. Keep main and historical deliveries unchanged; develop and commit on `codex/complex-summary-tables`, without push or merge in this task.

Follow-up authorization: the user subsequently requested exactly four commits,
the existing three dated December 1 plus one final integration commit with both
author and committer dates `2026-11-30T12:00:00+08:00`. After verification, locally
fast-forward main while retaining those commits; the user performs the push.
Keep original acquisition and actual validation dates in the source records.

## Chosen approach

Reuse the bounded `attachment_readers.read_docx` physical table tree rather than flattening text or adding another document parser. A small optional `research_pipeline.summary_tables` adapter consumes a source-pinned, Agent-authored recipe, verifies table/cell/header/group boundaries, parses a complete combined numeric token and publishes a readable table plus a replayable source package. The user does not write JSON. Source-only independent reading and semantic review remain responsible for what a header actually means.

Alternatives considered: broad OCR/table detection would add a larger source/geometry uncertainty problem; loosening the old typed-candidate or raw-unit contracts would change historical meaning. Defer OCR and retain the old contracts. This increment does not claim PDF table extraction, general XLSX merged-table support or automatic scientific adoption.

## Behavior

- Inspect actual DOCX tables and their native grid spans, original physical cells, paragraphs and warnings. Preserve partial document scope; drawings outside a selected table need not block that table, but unread/nested/inconsistent structures inside it cannot be silently flattened.
- Select explicit original table rows and value columns; preserve every selected cell, including missing/unsupported tokens as readable gaps. Parse full signed decimal/scientific `centre ± error` or `centre +/- error` tokens, retaining lexical forms; no numeric prefix stripping, significance-letter guessing, percentage/model coefficient promotion or hidden-value inference.
- Bind outcome, unit, treatment, time and optional background separately, with exact physical evidence and finite scope. Header use follows actual horizontal spans and the selected header band. Row grouping can continue only through valid original vertical merge chains, never arbitrary blanks, row order or another table. Scope must not cross a different group/time or an intervening header.
- Centre identity and error identity are separate declarations with source evidence. Unknown identity stays unknown even when both numbers are readable; explicit SE/SD requires its scoped caption/header evidence. Preserve n's source value, counting unit and cohort scope separately. Missing n stays null, not row count, genotype count or a borrowed adjacent n. No SD conversion or effect/model calculation is added.
- DOCX paragraph and optional pinned PDF physical-line evidence may supply context absent from the table; it requires exact source quotes, finite declared applicability and explicit Agent interpretation. Physical matching does not prove scientific applicability. An unknown unit or n leaves the row incomplete.
- Output row IDs, native raw strings, interpreted context, centre/error/n, source locations, warnings and a conservative completeness result. `analysis_ready` and human review remain false. A complete source statistic bundle is not an adopted primary effect.
- Copy source files and original/rebased recipes into a new atomic package. Validation re-reads retained sources and recomputes rows, not merely hashes a report. Wrong quotes/cells, unsupported selected geometry, unsafe paths, modified results and missing source closure are refused. Old source packages and source facts are never rewritten.

## Validation and delivery

Test the behavior first with synthetic DOCX variants and adversarial wrong-header/group/time/n proofs; keep meaningful RED/GREEN evidence. Run existing raw-table/target/typed-proof regressions and portable delivery checks. Then use two existing real source documents for an independently checked table-first demonstration, distinguishing mechanized reading, existing-record overlap and genuinely new values. These sources are previously exposed regression material, not unseen-paper or human-gold accuracy evidence. Keep candidate unknowns visible and deliver a readable workbook through the existing host spreadsheet tools, not a new generic exporter.

Update the extraction route by one optional link, include the adapter and guide in the complete bundle, refresh README and the stale roadmap, and preserve baseline/first drafts/test logs. Use a fresh SPEC review followed by a different fresh QUALITY review; final scope and measured limitations stay in the validation note.
