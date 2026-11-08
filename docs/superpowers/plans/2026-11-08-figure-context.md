# Figure source and semantic context implementation plan

> For agentic workers: use superpowers:subagent-driven-development for disjoint module owners and independent SPEC then QUALITY reviews. Execute each checkbox with actual evidence and local commits; user already authorizes execution.

**Goal:** Preserve image and text routes from local scientific sources, then compare scoped figure discovery and semantics without promoting unknowns or altering old readings.

**Architecture:** A bounded source package copies PDF/DOCX, media and physical text locations. Independent source-first visual/text declarations seal against those packages, then a deterministic comparison surfaces coverage and semantic differences. Existing geometry/dual/Excel modules remain unchanged scientific backends.

**Tech Stack:** Python3.9+ standard library, existing Pillow and Poppler, bounded Office reader; no new installs or remote service.

## C0 — Freeze and baseline

Files: this plan; docs/superpowers/specs/2026-11-08-figure-context-design.md; GOAL.md. Evidence root work/figure-context-20261108/evidence, isolated worktree branch codex/figure-context, immutable parent ebacba4.

- [x] Save tracked-byte inventory, old A01/A02 package and source pins. Keep existing readme templates via independent parent commit.
- [x] Run existing figure geometry/io, legacy assets and dual comparison focused tests. Save commands and outputs; inherited broad compatibility failures remain disclosed.
- [x] Self-review spec/plan, commit only planning records.

## C1 — Source-bound images and physical text

Files: create research_pipeline/figure_sources.py and tests/test_figure_sources.py.

- [x] Write fixture-driven tests calling prepare(source,out,pages=None,dpi=200), validate(manifest). Observe assertion failure for missing module first. Include real optional Poppler integration fixture, vector-only page, JPEG/native and decoded assets, masks/page context, DOCX relationships/paragraph/table positions, missing backend, no overwrite, corrupt/duplicate ZIP, source/output nesting, tampered/rehashed inventory and moved replay without source.
- [x] Implement bounded source copy and atomic stage. Use actual installed Poppler executable paths/version/hashes for preparation; never execute retained tools on validation. Scope is explicit, max32 selected PDF pages, max200 media, max16M pixels/image, max64MiB source, finite timeouts/output budgets; reject rather than silently claiming completion.
- [x] Use manifest source/kind/scope/pages/assets/blocks/hints/limitations/files as public interface; pin source and every retained asset/text; physical block IDs unique. Native media versus decoded/page render labels remain explicit. File/relationship mappings are structural, not figure caption acceptance.
- [x] Run python3 -B -m unittest discover -s tests -p test_figure_sources.py -v, expected all applicable tests pass; missing optional actual tools skip explicitly.
- [x] Independent SPEC/QUALITY review, fix blockers with RED/GREEN, local feature commit.

## C2 — Independent semantic readings and cross-route report

Files: create research_pipeline/figure_context.py and tests/test_figure_context.py. Public producer from C1 is the dependency; own temporary fixture/source packages for tests.

- [x] First test unimplemented seal/compare APIs. Typed readings declare visual/text role, actual actor, material source IDs and scoped page/block/asset IDs; panel key is source+figure+panel. Fields include group order,outcome,unit,centre_statistic,error_type with explicit value/status/evidence references.
- [x] Validate exact quotes in actual referenced blocks, all source/asset/page IDs, finite fields/types, unique panels and false approval flags; reject unsupported claims, duplicate identities and bad quotes. Coverage must retain one-sided/unknown/incomparable cases. Literal evidence match is not proof of applicability.
- [x] Seal role outputs separately with source packages retained, then compare deterministic panels/fields to JSON/CSV/Markdown. Preserve both complete drafts, no guessing, no automatic geometry rewrite or effect calculation. Add adversarial repin/move tests.
- [x] Run python3 -B -m unittest discover -s tests -p test_figure_context.py -v plus existing dual/geometry focused regression; independent review and local commit.

## C3 — Skill, finite compatibility and complete portable bundle

Files: research_pipeline/figure-context-workflow.md; minimal routing in SKILL.md and references/dual-agent-review.md; trusted_artifact_profiles.py only finite predecessor registration; tools/build_skill_bundle.py; independent inventory tests/current instruction digest expectations.

- [x] Document prepare/seal/compare/validate CLI with actual implemented schema, source-only worker roles, original-vs-rendered limits, legacy DOC derived scope, unsupported XLSX image extraction and two-route unknown handling.
- [x] Freeze final instruction bytes before finite profile registration; old authority groups unchanged. Keep historical code inert. Test missing/unknown/mixed/repinned profiles with real immutable parent blobs, not saved script execution.
- [x] Update explicit bundle allowlist for2Python+1guide; add moved CLI test and exact inventory. Run skill quick validator, relevant link/current compatibility tests and complete bundle tests.
- [x] Independent SPEC/QUALITY review and local commit; no global install/push.

## C4 — Real evidence, regression, delivery and integration

Files: README.md; docs/development-log.md; docs/validation/2026-11-08-figure-context.md; GOAL.md status, this plan progress. Actual runs remain ignored.

- [x] Freeze real A01/A02 originals and old6geometry packages, then run new source preparation on bounded body/attachment scopes. Replay old geometry unchanged and distinguish derived DOC assets.
- [x] Freeze two other paper scopes not used in C1/C2 development and dispatch source-only visual/text readers separately. Start without prior extraction answers. Record actual handles/times/scope and seal before exposing alternatives.
- [x] Compare discovered panels, field semantics and anchored citations; inspect page renders and embedded objects, retain conflict and missingness; do not call cross-reader agreement gold accuracy or claim new author statistics.
- [x] Move complete source/context packages and final portable tools outside checkout; validate without original paths, network or subprocess, using Python audit hooks. Record limits.
- [x] Run changed-module tests, required old regression and independent final review; verify original/source pins and protected runtime. README includes capability, copied commands and real acceptance counts/limits. Commit docs.
- [x] Guard root expected parent/clean state, fast-forward locally, root CLI/skill smoke and clean status. Only then mark native goal complete with actual receipt; no push.

## C2b — Actual-source visual-evidence correction before final closure

Files: research_pipeline/figure_context.py; tests/test_figure_context.py; guide/bundle rebuild; actual reader immutable revisions.

- [x] First observe a RED test requiring image-only semantic field evidence without fabricated text. Extend evidence validation with the closed image shape source_id,asset_id,crop,note; require supported raster/page asset and scoped finite region. Keep original text-span validation and old text-only receipts unchanged.
- [x] Include invalid/opaque/unscoped image/region negative cases, readable source-image/region links and deterministic moved replay. Run focused context/producer/bundle regressions and independent delta review; local fix commit.
- [x] Retain actualv001 first readings/comparison; both original readers produce own source-onlyv002 after generic format update, without viewing counterpart. Compare before/after counts of reported semantic fields, conflicts and unknowns, not fabricated numeric observations. Then finish C4 integration.

- [x] C2c: explicitly opt in to panel-letter casefold only, pin matching.json, retain raw identities and reject collisions; default comparison receipts stay unchanged. Real first-pair false one-sided keys inform this correction, so that pair's final results are regression evidence.
- [x] C2d: require bounded actual PNG/JPEG decoding with conditional Pillow for image semantic evidence; header inventory alone is insufficient. Preserve source/text-only no-Pillow operation. Reviewer synthetic truncated-media probe is the regression, not a holdout-paper answer.
- [x] Freeze one additional Q06/H04 original after C2bc, run two fresh independent route readers. Record decoder-only synthetic correction separately; no semantic code repair is based on this paper. Preserve real internal source ambiguities and report agreement without gold accuracy claims.

Acceptance: C0-C4 complete. Final source16/context18/profile6/bundle17 checks pass; old geometry21/legacy20/dual30 regressions and old10Excel replay pass. Independent final SPEC/QUALITY PASS for bundle-v005-final. Outside-checkout replay9sourcepackages/2comparisons/801deliveryfiles/11117filesystemevents/0forbiddenattempts. Root guarded fast-forward0ea1b55 and expected-ID9panel replay/skill validator/bundle109payload bytes verified before this closure-only commit. Final documentation SHA and native goal completion remain recorded in evidence/local-integration.json. No push.
