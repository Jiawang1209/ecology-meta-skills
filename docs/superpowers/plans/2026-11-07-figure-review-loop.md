# Figure Review Loop Implementation Plan

> For agentic workers: use isolated parallel source annotators for rough and independent reference measurements, and TDD plus independent review for code.

**Goal:** Measure the actual effect on fresh rough selections and let a researcher approve coordinates without editing JSON.
**Architecture:** Freeze existing figure and suggestion behavior. Add a source-pinned review/export host module; a real XLSX presents the same rows as the portable CSV. Compare paired original and assisted coordinates in the same frame.
**Tech Stack:** Python 3.9+, existing Pillow/Poppler/xlsx_reader and artifact-tool for workbook authoring.

- [x] G0: freeze four new panels, A01/A02 regressions, baseline, design and native goal; commit plan.
- [ ] G1: implement research_pipeline/figure_pick_review.py and tests/test_figure_pick_review.py. RED then GREEN for adopt/keep/defer/blank, stale and edited fixed values, invalid adoption, geometry conflicts, atomic publication, moved replay and actual XLSX round trip. Independently review scope, update README, commit.
- [ ] G2: add portable allowlist/router/usage and actual dropdown XLSX. Run bundle/router/old figure regressions, verify exported workbook rows/values and dropdown import, retain only blank real researcher decisions. README and commit.
- [ ] G3: verify sealed real coarse/reference outputs, compare paired effectiveness and timed phases; rerun A01/A02. Trial the review/export on actual papers using explicitly test-labelled decisions and validate moved outputs. Deliver results/workbook/protection evidence, final tests/README/commit and local integration; close goal.
