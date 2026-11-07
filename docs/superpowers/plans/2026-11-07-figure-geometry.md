# Figure geometry implementation plan

> For agentic workers: use test-driven development; independent original-PDF annotation tasks may run in parallel, and reviewers must see the sources and evidence.

**Goal:** Recover horizontal values and independent visible endpoints without inventing a statistic identity.
**Architecture:** Optional geometry calculator and portable reader workflow, preserving legacy V2/trusted profiles byte-for-byte.
**Tech stack:** Python 3.9 stdlib core, existing Pillow/Poppler for images and rendering.

- [x] F0: inspect source pages and legacy contracts, choose bounded route, open native goal and isolate from 6ba1762. Freeze originals/prior outputs and commit plan.
- [ ] F1: add research_pipeline/figure_geometry.py and tests/test_figure_geometry.py. Write RED tests for signed x/y calibrations, independent ticks, unknown centre with known SE, endpoint-only, invalid order/visibility, CI and no mean promotion. Implement evaluate; run normal/-S and old digitize regression, review, update README and commit.
- [ ] F2: add research_pipeline/figure_geometry_io.py, tests/test_figure_geometry_io.py, figure-geometry-workflow.md, router and exact bundle allowlist. RED tests for real image crop validation, tamper/replay/move, no overwrite and CSV numeric/text identities. Implement prepare/convert/validate and overlay; run focused/package tests and independent review; README and commit.
- [ ] F3: run new software on fresh source-only A01/A02 picks, visually and numerically review overlays against independent source measurements; compare counts and residual gaps in CSV/README/validation. Run full regression once on final code, verify prior originals and runtimes, commit evidence metadata and integrate locally. No push; close goal only after actual completion.
