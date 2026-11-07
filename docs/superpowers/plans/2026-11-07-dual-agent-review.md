# Dual-Agent Review Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development for isolated implementation and source-only readers. Each batch ends with evidence review, tests and a local commit.

**Goal:** Deliver the approved two-reader skill workflow, source-bound comparison/selection views and a three-paper real pilot.

**Architecture:** Existing V1 and geometry retain their meaning. A host helper snapshots the sources/drafts and reports their differences; instructions perform actual model dispatch and source adjudication.

**Tech Stack:** Python standard library, optional existing Pillow/Poppler, existing extraction/geometry validators, host subagents.

## D0 — freeze baseline and scope

- [x] Create ignored isolated worktree `work/dual-agent-20261107/worktree`, branch `codex/dual-agent-review`, parent `6c07176`; create native goal.
- [x] Run `PYTHONPATH=tests python3 -B -m unittest -q test_figure_pick_review test_figure_geometry`: 23 pass.
- [x] Run old-skill synthetic behavior in a fresh worker. Inspect `baseline/result/process.json`: single AI source check, no independent reader; preserve all outputs.
- [x] Freeze spec plus three unused paper scopes and selection evidence; commit plan/README/goal before product edits.

## D1 — default skill and independent behavior

**Files:** `skills/ecology-meta-extraction/SKILL.md`, new `references/dual-agent-review.md`, `skills/README.md`; existing figure reference may link the optional current geometry route.

- [x] Write the shortest default two-reader route; link instructions for actual no-history dispatch, independent full-scope reading, seals, source adjudication and honest fallback.
- [x] Link horizontal/unknown-centre geometry and raw/legacy attachment workflows; explain complete-package requirement.
- [x] Run a new no-history worker with the identical synthetic natural-language task and updated skill. Two fresh source-only workers sealed before controller exposure, 26 matching fields. Observe actual behavior and timing; concurrent instruction epochs/late coverage declaration remain disclosed.
- [x] Quick-validate skill; inspect 24 local links; 12 router checks pass. Update README/GOAL/log and commit.

## D2 — sealed comparison and new selection view

**Files:** new `research_pipeline/dual_agent_review.py`, `tests/test_dual_agent_review.py`; optional compact internal adapter only if independently necessary.

- [x] Test-first API: `freeze(plan_path,out)`, `seal(session,submission,out)`, `compare(extractor,reviewer,out)`, `resolve(comparison,decisions,out)`, `validate(path)`. Preserve retained RED logs.
- [x] Add source/typed validation and portable snapshots. Unit fixtures use real synthetic V1 and geometry validators, not mocks of the comparison.
- [x] Cover one-sided and both-missing coverage, untyped roles, metadata/value disagreement, incomparable frames, exact source/session binding, distinct declared actors, altered snapshot/replay, duplicate/stale decisions and atomic no-overwrite.
- [x] CLI examples use `python3 -B -m research_pipeline.dual_agent_review --help` and the explicit new output directory. No automatic external model invocation.
- [x] Independent spec review then quality review; fix wrong-outcome/related-scope/unknown-unit agreement and type-confused replay. Final 30 tests and fresh independent repros PASS. Update guide/README and commit.

## D3 — portable delivery and actual three-paper run

**Files:** `tools/build_skill_bundle.py`, `tests/test_skill_bundle.py`, validation report, README/GOAL/log/this plan.

Required integration discovered by the retained bundle failure: `skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py` needs the exact new instruction pins plus a separate pre-dual profile family. Add `tests/test_dual_agent_compatibility.py`; update current-closure expectations in the three existing compatibility tests while retaining historical hashes and authority assertions. Do not relax unknown-runtime rejection or execute saved code.

- [x] Add only explicit reference/helper files to allowlists; 134 focused +20 compatibility +14 bundle checks pass, and36 no-site direct-contract/router checks pass (image tests excluded).
- [x] Dispatch two fresh independent workers on frozen H03/H04/H05 sources using current skill; share only original sources, research question and neutral scope keys. Source-only first seals60/58 files verified unchanged before comparing.
- [x] Compare coverage/fields/marks; third source-first seal then assisted adjudication. No target-row omissions or author numeric errors; metadata/axis/visibility differences handled against originals. Correct four optional-field false reports in newv002.
- [x] Export AI selection view with unresolved fields visible; move and replay actual complete result without original run paths, network or PDF tools under instrumented Python IO checks.
- [x] Publish [aggregate measured results](../../validation/2026-11-07-dual-agent-review.md) and timing boundaries, keep original sources/full values private. Verify496protected historical files/44unchanged runtime+geometry/54old package files and all first seals; current profile registration is the explicit legacy-code exception.
- [x] Final report/README and local commit prepared; guarded clean expected-parent integration, root CLI smoke and final native goal status are recorded by the local integration receipt. No push or global install.
