# Research-table-first delivery implementation plan

> Execute the approved narrow scope in this session. Use fresh source-only readers for the paper and independent review of the finished instructions/artifact. No unrelated feature work.

**Goal:** Make a readable project research table the default handoff, preserving source semantics and the user's supplied layout; validate on Chen et al. 2019 and its supplied attachment.

**Architecture:** Instruction changes route the controller to existing readers, canonical records and optional host spreadsheet authoring. No new extraction algorithm, schema, statistical imputation, generic exporter or scheduler. The existing eight-sheet export remains an engineering evidence view. Source-only workers still stop after their sealed reading. Maintain only the version registration required when pinned instructions change.

**Files:** `skills/ecology-meta-extraction/SKILL.md`, `references/real-paper-review.md`, `references/dual-agent-review.md`; `README.md`; portable prose in `tools/build_skill_bundle.py`; exact instruction-version data in `scripts/trusted_artifact_profiles.py`; its focused compatibility test and current digest assertion; validation record and development log. Paths under the skill above are relative to its directory.

## 1. Baseline and failure

- [x] Freeze parent `ca8b7b2`, original materials/manual workbook, and old instructions under ignored `work/table-first-20261108/`.
- [x] Run quick validation and the existing complete-bundle tests (17 passed). Capture the six existing figure-context compatibility checks before edits.
- [x] Run a fresh old-instruction behavior probe. It prioritizes the eight-tab audit export and explicitly defers a template-first view: retained as the delivery failure, not a numeric accuracy result.
- [x] Capture an actual failing test for missing exact instruction predecessor registration before changing the registry.

## 2. Minimal rules

- [x] Define the visible result first: template headers/units, metric dictionary, row identity and group summary level. Share only blank headers/definitions with source-first readers; historical numbers remain withheld.
- [x] Require source-supported units, denominators, statistic roles and n. Preserve raw values and transformations; do not conflate total/organic analytes, marginal/joint groups, or SOC/soil denominators.
- [x] Require one primary research table plus concise gaps/comparison and raw-source views; internal logs are drill-down. Keep requested unknown combinations visible and distinguish source absence from unread/unsupported/unmapped records.
- [x] Update README's first workflow, startup request and handoff section. Clarify that this is controller orchestration, not a newly implemented automatic table exporter.
- [x] Freeze the three changed instruction files, refresh current pins, and register only the exact prior closures without changing earlier authorities or admitting arbitrary profiles.

## 3. Chen actual-source validation

- [x] Freeze its supplied PDF/DOCX and target headers; run two fresh independent readings with the changed skill. Seal before cross-comparison or historical values are exposed. Inspect full paper, attachment tables and relevant figures.
- [x] Resolve by source; preserve unknowns and semantic mismatches. Author one workbook using the manual column/unit structure and clearly labelled actual source group levels. Retain raw readings and link to originals; do not force numerical matching.
- [x] Compare historical rows only at matching indicator, denominator, group level, time/depth and statistic role. Report legitimately comparable fields and reasons for non-comparability.
- [x] Inspect saved numeric types, blanks, formula caches, source links and all visible sheets; render key ranges. Retain first drafts and preserve original sources/manual workbook.

## 4. Verify and commit

- [x] Repeat the delivery behavior scenario with the changed instructions in a fresh context.
- [x] Run `quick_validate.py`, focused compatibility, complete-bundle, delivery-check, dual-reading and Excel regressions; use existing tests, not textual mirror tests.
- [x] Obtain independent scoped review, resolve findings, and record actual outcomes and limits in `docs/validation/2026-11-08-table-first-delivery.md` and `docs/development-log.md`.
- [x] Confirm exact diff and protected bytes, then make a local commit. Fast-forward the clean original checkout after verification; do not push, release, install or clean up old worktrees.

No step treats readable delivery or AI agreement as scientific gold accuracy, human acceptance, or full statistical-analysis readiness.
