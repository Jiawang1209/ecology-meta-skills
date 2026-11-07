# Figure Review Loop Implementation Plan

> For agentic workers: use isolated parallel source annotators for rough and independent reference measurements, and TDD plus independent review for code.

**Goal:** Measure the actual effect on fresh rough selections and let a researcher approve coordinates without editing JSON.
**Architecture:** Freeze existing figure and suggestion behavior. Add a source-pinned review/export host module; a real XLSX presents the same rows as the portable CSV. Compare paired original and assisted coordinates in the same frame.
**Tech Stack:** Python 3.9+, existing Pillow/Poppler/xlsx_reader and artifact-tool for workbook authoring.

- [x] G0: freeze four new panels, A01/A02 regressions, baseline, design and native goal; commit plan.
- [x] G1: implement source-pinned workspace and new version. RED/GREEN for decisions, stale/altered rows, geometry conflicts, atomic publication, moved replay and synthetic XLSX. Independent SPEC/QUALITY PASS after repinned-overlay RED/repair; 10 focused/39 figure tests. README and commit.
- [x] G2: add portable allowlist/router/usage and actual 42-row dropdown XLSX. Bundle/router/legacy and import checks pass; a test-labelled workbook exports and replays from a moved directory without PDF tools, and the blank workbook is rejected as a decision submission. README and commit.
- [x] G3: compare 42 sealed real coarse/reference points and timed phases; A01/A02 regression summary is byte-identical. Replay AI and test exports separately, verify the actual moved workbook result and protected history, and deliver the blank researcher workbook plus [validation record](../../validation/2026-11-07-figure-review-loop.md). The local integration receipt and native goal track final handoff.
