# Scoped group extraction implementation plan

> Execute the approved design task by task with source-only scientific readers and independent code/artifact review. Do not add unrelated capability.

**Goal:** Enforce explicit shared-field scope, simplify task/data mapping instructions and improve narrow-bar pick assistance, then validate Chen in the existing research-table workflow.

**Architecture:** One new command in existing extraction.py; a bounded fallback in existing figure_pick_assist.py; current V1 and figure packages remain. No new runtime module, service, schema family or statistics.

**Tech Stack:** Existing Python stdlib/Pillow/Poppler and host spreadsheet tools.

## B0 Freeze and plan

- [x] Create ignored work/scope-groups-20261108/worktree on codex/scoped-group-extraction from d16df8b; retain current root unchanged.
- [x] Capture 581 tracked and 526 prior-run files; existing extraction/V1.1/pick/bundle baseline:52 passed.
- [x] Commit design, plan, current GOAL entry and README progress as B0.

## B1 Explicit shared descriptions and current task contract

Files: skills/ecology-meta-extraction/scripts/extraction.py; tests/test_shared_fields.py; three existing skill entry/review guides; README and development log. Version data/tests are finalized in B2 after instructions are frozen.

- [x] Write CLI tests using existing V1 fixtures: target one treatment from two observations; explicit four-part selector required; blank/duplicate/mismatched selectors fail; conflicting later assignment leaves no output; author statistics/counts and group/outcome/unit cannot be broadcast; same-value source evidence preserved; unregistered evidence source rejected; original and existing output byte preservation; output source paths work from a new folder; changed human status resets.
- [x] Run new tests and retain actual RED before implementation.
- [x] Add apply-shared command with complete prevalidation and copy-on-write V1 output, using existing validate/save_new/source_reference. Keep record of actor/reason/targets in protocol, no new artifact framework.
- [x] Add a short task boundary and shared/data-scope rule to existing SKILL.md and real-paper-review.md, link it from dual-agent review only as necessary. Historical Excel values remain withheld before seals.
- [x] Run new tests plus test_extraction.py, test_v11.py and test_delivery_check.py; inspect diff; update README/log and make B1 local commit.

## B2 Narrow-bar assistance and version preservation

Files: research_pipeline/figure_pick_assist.py; tests/test_figure_pick_assist.py; existing geometry workflow; trusted_artifact_profiles.py and exact predecessor/current-epoch test assertions.

- [x] Reproduce a narrow visible bar tip missed by the existing wide support arms; add horizontal/vertical, stem/neighbor/weak/multiple-stroke and unchanged seed/source cases. Retain RED.
- [x] Add a bounded narrow support fallback without changing geometry schema or promoting unknown roles; original wide-arm path wins when supported. Test existing helper/review/geometry regressions.
- [x] Freeze final instruction files once. Capture exact d16df8b runtime/archive closures as data, preserve all older authorities, register finite predecessor pairs, and update only current digest assertions. Test rejection of changed/mixed/subset/extra closures.
- [x] Independent SPEC then QUALITY review of code/rules and negative cases; repair concrete findings; rerun affected checks, update README/log and commit B2.

## B3 Chen source validation and delivery

- [x] Two fresh no-history readers receive only own original PDF/DOCX, blank target definitions and current tools. Inspect full source/attachments and TP/AVP figures, seal then stop.
- [x] Controller reopens originals, resolves actual differences and tests shared backgrounds on explicitly selected groups in a separate draft; retain old records and counterexamples. Never infer the 8 joint groups from 6 marginal columns.
- [x] Compare previous source version only after seals. Independently test proposals against source pages; record adopted/retained/pending marks, numeric changes and unknowns. No promised usable-value gain.
- [x] Create one 86-column primary research workbook plus concise comparison/raw-source views using existing host tools; numeric types, blank SD/n, full requested coverage explanation, links, saved-file readback and visual checks.
- [x] Record actual numeric result, coverage gaps, tests and limitations in docs/validation/2026-11-08-scoped-group-extraction.md; update README/development log/GOAL.
- [x] Final independent artifact review, meaningful scoped regressions and exact source/history protection checks; commit B3, fast-forward clean original checkout, root smoke and native goal completion. No push or worktree cleanup.
