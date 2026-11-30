# Complex summary tables implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development and test-driven-development. Existing user authorization covers this bounded increment and routine choices; do not repeat approval questions.

**Goal:** Read source-bound combined statistics in native merged Word tables and retain correct context, identities and unknowns in a main-table-first delivery.

**Architecture:** One optional adapter around existing physical readers and IO helpers; original typed candidates/raw-unit contracts remain unchanged. Agent-authored recipes express physical scope and attributed semantic interpretation; deterministic code verifies bindings, parses tokens and replays the result.

**Tech stack:** Python 3.9 stdlib; existing bounded DOCX reader; installed Poppler only for optional PDF context. Existing host spreadsheet runtime for the private demonstration workbook; no dependency install.

**Follow-up delivery:** User later requested one final author/committer-dated
November 30 commit, retaining the existing three December 1 commits. Fast-forward
local main preserving all four; user pushes remotely. No amend, rebase or squash.

## Baseline

- [x] Confirm clean main `736c4c3`; create ignored isolated `codex/complex-summary-tables` worktree.
- [x] Record baseline tracked main hashes and identify real merged tables without modifying sources.
- [x] Run `PYTHONPATH=tests python3 -B -m unittest test_raw_unit_tables test_target_table test_local_tabular_proofs` and retain log (49 PASS).

## Task 1 — table adapter and regression tests

Files: create `research_pipeline/summary_tables.py`, `tests/test_summary_tables.py`. Root owns guides, routing, bundle inventory, README/roadmap and real output artifacts.

- [x] Agree on the smallest exact recipe schema and API (`inspect`, `extract`, `validate`); post schema/example before production coding.
- [x] Write a minimal full-source synthetic DOCX fixture with a spanning outcome header, two treatment columns, two time/background rows joined by actual vertical merge, a scoped caption and explicit centre/error evidence.
- [x] RED: `extract` returns parsed positive/negative/scientific centre/error strings and physical context; `validate` successfully replays a moved package. Run `PYTHONPATH=tests python3 -B -m unittest test_summary_tables` and save the missing-feature failure.
- [x] Implement the bounded adapter using the existing reader. Full-token parsing, cell geometry, explicit centre/error identity and null missing n must match the design.
- [x] Add RED/GREEN counterexamples for broken merge chains, arbitrary blank forward-fill, a wrong same-text header from another column/table, cross-time/context n reuse, wrong source/quote, unsupported token/significance suffix, result tampering and selected unread structure. Keep incomplete rows as readable gaps where source interpretation is simply unknown.
- [x] Run `PYTHONPATH=tests python3 -B -m unittest test_summary_tables test_raw_unit_tables test_target_table test_local_tabular_proofs`; self-review and commit only adapter/tests (75 PASS).
- [x] Fresh SPEC review, repair/review if needed, then different fresh QUALITY review (HOLD retained; SPEC002/QUALITY001 PASS).

## Task 2 — operational route and portable delivery

Files: new `research_pipeline/summary-table-workflow.md`; short optional route in `research_pipeline/source-yield-workflow.md`; explicit two-file additions in `tools/build_skill_bundle.py` and independently expected `tests/test_skill_bundle.py`. Preserve existing SKILL default instructions and all old reader modules.

- [x] Write concise schema/commands, merged-scope examples, partial/unknown and scientific-adoption limits; source semantics are Agent decisions, never keyword truth or paper defaults.
- [x] RED bundle-inventory expectation, then add adapter/guide to exact delivery inventory. Run new/related tests and `test_skill_bundle` under current code.
- [x] Build complete trusted bundle; run an extracted synthetic case and moved real package with `-B -S` from an unrelated cwd, preserving source hashes and requiring no original absolute paths (153-code-file bundle; two moved real packages, original-repository opens denied).

## Task 3 — real table-first check and records

- [x] Seal independent source-only review of the two retained real documents; do not supply the expected numbers or first reader answers.
- [x] Generate bounded recipes from actual table/caption structure, run from original copies and compare parsed rows, literal units, group/time, identities and unknowns against the independent reading. Report overlap with prior deliveries separately from new extraction (68 pairs, 8 same-cell overlaps, 60 new records, no new primary effects).
- [x] Deliver an editable workbook using host spreadsheet tools, with main data first, readable gaps/source links and validation notes. Read back and visually inspect; no new generic Excel exporter (136 numeric values/decimal formats; 204 hyperlinks; nine views).
- [x] Update README, roadmap, development log and public validation with actual numbers and limitations. Preserve originals, first drafts and baseline main.
- [x] Final whole-change review and administrative closeout: 115 checks passed; retain original failures and test-only frozen-authority repair. Final independent review PASS. Follow the user's later date/fast-forward instruction above, retain branch/worktree and all records; no remote push. Exact final dates and post-merge checks are recorded in the local closeout receipt.
