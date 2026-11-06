# Real-paper Usability Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development for independently owned modules or superpowers:executing-plans for sequential integration. Track each batch below; the user's authorization is to implement this bounded improvement, not restart the broad roadmap.

**Goal:** Improve material triage, DOCX quotation auditing and concise review delivery using the observed two-paper failures, retaining all original scientific uncertainty.

**Architecture:** Reuse the current local inventory and attachment readers. Add derived views rather than change frozen local-library/mapping or reader semantics; add structural DOCX evidence references and a concise provisional review view on existing V1/V2 artifacts. Register exact pre-change toolchain compatibility before changing skill modules.

**Tech Stack:** Python 3.9+ standard library; existing optional Poppler/Pillow only for PDF/image operations; unittest and existing portable bundle builder.

**Workspace:** Isolated `work/real-paper-improvements-20261106/worktree`, branch `codex/real-paper-usability`. Originals and fixed regression inputs remain outside that worktree under the original ignored pilot directory. No downloaded papers/Excel enter commits.

## R0 — Baseline and compatibility prerequisite

- [x] Attempt the full baseline before changes and retain its log. Historical replay made it expensive; controller interrupted it without claiming success. Run the directly affected baseline modules instead: 133 tests passed in 8.992 seconds. Full normal/`-S` suites remain final integration gates.
- [ ] Capture exact pre-change skill/runtime/archive pins from commit `d87df3a8774b320a9bcab0437c3253c85bf74324`; register only a finite reviewed cohort in `scripts/trusted_artifact_profiles.py`. Add compatibility regression tests and keep existing cohort literals intact.
- [ ] Verify the supplied pilot's existing physical-run/collection still validate after changes. Do not execute their saved Python.
- [x] Record goal, design and implementation order; planning committed as `35b46f4` separately from functional changes.

## R1 — Derived local-material triage

**Files:** `research_pipeline/library_triage.py` (new); `tests/test_library_triage.py` (new); README and validation record owned by main process.

- [ ] Write synthetic tests using `local_library.scan_library`: `.DS_Store`, `Thumbs.db`, ordinary PDF/DOCX, unknown data, hidden PDF and `._paper.pdf` without AppleDouble magic. Before implementation, run the new tests and save the expected missing-behavior failures.
- [ ] Add `triage_library(inventory_dir, *, source_root=None, expected_sha256=None)` and module CLI. Validate the existing inventory, retain all record identifiers and actual verification scope; derive system-metadata/candidate/needs-review categories with basis. `.DS_Store` with PDF magic is a conflict, not automatically ignored; AppleDouble identification requires its observed header. Do not change `format_hints`, `summarize`, `derive_mapping` or frozen source pins.
- [ ] Keep output a derived advisory view: total count, known system count, candidate count and unresolved/unsupported count; never describe candidates as accepted papers. CLI supports new `--out` and refuses replacement, emits JSON and concise text; no source mutation or format parsing.
- [ ] Test source/inventory hashes unchanged; verify hidden/unknown preservation, conflict classification, count conservation, tampered input rejection and old inventory/mapping replay. Run local-library, mapping and new module tests.
- [ ] Update README and batch record, review diff and make one local commit for R1.

## R2 — DOCX structured quotation auditing

**Files:** `skills/ecology-meta-extraction/scripts/evidence_audit.py`, `extraction.py`; `tests/test_evidence_audit.py`, `tests/test_v11.py`; `references/data-contract.md` and `SKILL.md` updated only by main.

- [ ] Add tests with a tiny standard-library DOCX ZIP. A supported claim is `ref={"kind":"docx_cell","table":1,"row":2,"physical_cell":2}` or `ref={"kind":"docx_block","body_child_index":1}`. Cover exact/normalized match, repeated identical quote with wrong ref, wrong index/type/bool/zero, cross-cell quote, missing scope, partial notes, unsupported page claim, corrupt document and unchanged input/review states. Confirm new failures first.
- [ ] Implement a DOCX adapter over existing `attachment_readers.read_docx` without changing reader output. Match a single actual paragraph/cell, include actual XML locator and scope warnings, and include the structural ref in audit grouping. Optional ref is validated exactly; legacy free-text DOCX claims stay explicitly unscoped unless recognized by a narrow documented grammar.
- [ ] Keep ordinary PDF/TXT audit statuses unchanged. A matching body quote in a partial DOCX does not make the whole document fully read or scientifically accepted.
- [ ] Run new audit/field-validation tests plus existing attachment, audit, bundle and compatibility tests. Run both relevant modes without site packages. Update exact current instruction pins only after the final instruction text is fixed, preserving the previous literal pins as historical authority.
- [ ] Update README/validation record; review and locally commit R2.

## R3 — Concise review and comparability checklist

**Files:** `skills/ecology-meta-extraction/scripts/review_summary.py` (new); `tests/test_review_summary.py` (new); `references/real-paper-review.md` (new); `tools/build_skill_bundle.py`, bundle tests and README integration owned by main.

- [ ] First write behavior tests over a small valid V1 draft with a reported mean, an unknown central statistic and missing group records. Assert distinct counts and preserved n tiers/unit/error identity. A fixture containing identical values under different group/unit labels must never be described as numerically verified against each other.
- [ ] Implement a standalone summary CLI over `extraction.checked` and existing validated digitization inputs when explicitly supplied. Produce `summary.json`, a small review table CSV and `review.md` in a new directory. Include exact input receipts, origin/status/review states and actionable field/issue locations; report numeric records separately from coverage-only slots. Preserve figure values in a separate origin, and require existing explicit identity association rather than order-based joining.
- [ ] Summarize comparability blockers (group/stratum, outcome, original unit, uncertainty identity and n scope) as a checklist; do not infer conversion, rename TDN to DON or fill joint groups. This is a provisional view, not a new accepted dataset or comparison accuracy evaluator.
- [ ] Update the existing skill's short task route and add the focused guide. Clearly document agent-driven reading, unsupported image conditions and the separate future effect-size stage. Avoid a new large default instruction block.
- [ ] Explicitly include new required files in the portable allowlist. Verify summary CLI and DOCX auditing from a moved complete bundle with `-B -S` and unrelated cwd; no global installs, network or repository-only dependency fallback.
- [ ] Run relevant tests, inspect outputs, update README/development record and make R3 local commit.

## R4 — Versioned real regression and final integration

- [ ] Use a new ignored directory, never overwrite `work/real-paper-pilot-20261106/runs/actual-001`. Recompute original file and first-draft seal hashes before/after.
- [ ] Scan/triage the two supplied material directories; show seven document candidates and two retained system records, without fabricating publication completeness or DOI provenance.
- [ ] Audit sealed V1 records with the new adapter; when old DOCX prose locations cannot be parsed, create an explicitly labeled new evidence-ref revision based on actual source cells rather than silently changing the sealed first draft. Preserve old audit outputs and distinguish improved scope from changed numeric data.
- [ ] Generate concise review outputs for both papers. Preserve all known missing/unclear values and compare observed number counts, locators, audit statuses and reviewer workload, not an invented correctness score.
- [ ] Independent spec/quality review and a fresh agent usage check of the new workflow using minimum synthetic materials. The known two papers are regression cases, not a new blind scientific evaluation.
- [ ] Run the complete ordinary and `-S` suites, portable replay checks and old pilot replay once integration is final. Retain first failure evidence if any, then rerun affected checks after a justified fix.
- [ ] Write public validation report without raw copyrighted papers or private Excel data; update roadmap/README with exact verified scope, observed improvements and remaining scientific gates. Commit R4.
- [ ] If original checkout remains clean at the base, fast-forward the local checkout to these reviewed commits; do not push. Record final status and mark the new goal complete only when all required work above is finished.
