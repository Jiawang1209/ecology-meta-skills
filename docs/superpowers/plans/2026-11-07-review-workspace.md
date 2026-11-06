# Review Workspace Implementation Plan

> **For agentic workers:** Execute sequentially using superpowers:executing-plans. User already authorized this design direction and batched implementation. Keep prior source packages immutable.

**Goal:** Source-bound review forms that round-trip into versioned direct receipts or the existing decision ledger, plus scoped identity/conflict questions, verified on the existing ten papers.

**Architecture:** Add optional standard-library modules outside the protected skill runtime. Reuse extraction validation, quotation readers, review snapshot/events and materialization. Exact source/head/row pins guard readback; machine checks never authenticate human identity or scientific meaning.

**Tech Stack:** Python 3.9+, unittest, CSV/JSON, existing Poppler for PDF quote checks, existing optional Pillow for V2 validation.

## P0 — freeze and design
- [x] Clean parent `8951b16`, isolated `codex/review-closure`, baseline 11 concise-review tests pass.
- [x] Read existing contracts, record bounded design, native goal and this plan; update GOAL/README/log and local commit.

## P1 — deterministic scoped check engine
Files: create `research_pipeline/review_support.py`, `research_pipeline/review_checks.py`, `tests/test_review_checks.py`.
- [ ] RED: call the proposed checker through importlib and assert numeric unknown-role questions, complete evidence/context, no mutation and no conversion. Run `python3 -B -m unittest discover -s tests -p test_review_checks.py -v` and retain the expected missing-feature failure.
- [ ] Implement strict JSON/pinning/transaction helpers and risk checks for reported centres, identity, n, unit, conflicting fields, existing issues and declared coverage. Optional alternative claims require exact extraction SHA, context fingerprint and registered-study source. Reuse physical quote reading and return status rather than semantic acceptance.
- [ ] GREEN: same command; add negative tests for unrelated quote roles, cross-group/context substitution, duplicate alternatives, invalid evidence and changed inputs. Run old concise-review/delivery tests; update README/log and commit.

## P2 — direct source-pinned review forms
Files: create `research_pipeline/review_workspace.py`, `tests/test_review_workspace.py`.
- [ ] RED: test build → blank import → partial AI defer/proposal → new review receipt → validate/move. Require zero automatic human/accepted value promotion and source bytes unchanged.
- [ ] Implement `build`, `validate`, `import`, `status`: copy validated original extraction and source allowlist, generate immutable question JSON plus editable UTF-8 CSV, pin form identity and guard immutable cells. Readback requires complete template IDs even if actions blank, with per-action evidence/reason/actor attestations. New receipts retain parent form and answer CSV; corrections stay proposals.
- [ ] GREEN: tests for reordered rows, extra/missing/duplicate IDs, stale/tampered cells, CSV formula values, external human-record mismatch, unsafe paths, unknown actions, atomic rollback and original-input preservation. Update README/log and commit.

## P3 — existing ledger round trip
Files: extend workspace and tests; create `tests/test_review_ledger_form.py`.
- [ ] RED: prepare a form from the existing synthetic candidate review fixture; import field and mapping decisions through existing APIs, materialize and export; independently accepting a field must not accept mapping or human status.
- [ ] Implement `build-ledger` and ledger import with the exact expected head, evidence catalog, per-row existing supersedes, AI source checks or independently supplied researcher record. Preserve candidate role/numeric gates and existing correction semantics. Stage all row events before publishing.
- [ ] GREEN: synthetic human records explicitly labelled, wrong head/record/evidence and later-row failure reject atomically; existing review/correction/dataset tests pass. Update README/log and commit.

## P4 — portable delivery and operational guide
Files: `research_pipeline/review-workflow.md`, `skills/README.md`, `tools/build_skill_bundle.py`, `tests/test_skill_bundle.py`, `README.md`.
- [ ] RED: delivered bundle must include exact new modules/reference; execute actual new commands after moving bundle with no Git/site packages. Keep frozen extraction resource bytes unchanged.
- [ ] Add exact resources and route/guide, update independently expected payload counts; GREEN portable+search tests, quick skill validator and old compatibility replay. Document JSON/CSV immutable/editable columns, human record declaration, direct-vs-ledger limits and downstream correction route. Update log and commit.

## P5 — ten-paper regression and final acceptance
Files: new `benchmarks/review-workspace/` metadata/procedure; `docs/validation/2026-11-07-review-workspace.md`; README/GOAL/log/plan.
- [ ] Pin 32 raw inputs and 12 original/retest seals before use. Read the ten selected canonical extractions from prior handoffs, not a filename containing final. Generate new workspaces/checks and explicit AI-only defer/proposal readbacks for each; preserve all unknowns and original source values.
- [ ] Validate known TN/unit conflicts and statistical-identity gaps against actual source locations; source role assertion is explicit, not a discovered semantic theorem. Include unrelated object/denominator/time/depth negative controls. Retain machine quote failures and visual review needs.
- [ ] Compare old/new counts and question burden honestly, including missed conflict semantics and exposed-case bias. Validate moved workspace and delivered CLI; run full normal unittest once after final code, relevant no-site checks; self-review schema/evidence/atomicity and scope.
- [ ] Commit final records and README. Fast-forward original clean branch only after expected-parent/status check, verify raw/seal hashes and protected scientific runtime bytes; no push. Mark native goal complete only after engineering conditions pass; real human records remain pending.
