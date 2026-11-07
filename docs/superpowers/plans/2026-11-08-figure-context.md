# Figure source and semantic context implementation plan

> For agentic workers: use superpowers:subagent-driven-development for disjoint module owners and independent SPEC then QUALITY reviews. Execute each checkbox with actual evidence and local commits; user already authorizes execution.

**Goal:** Preserve image and text routes from local scientific sources, then compare scoped figure discovery and semantics without promoting unknowns or altering old readings.

**Architecture:** A bounded source package copies PDF/DOCX, media and physical text locations. Independent source-first visual/text declarations seal against those packages, then a deterministic comparison surfaces coverage and semantic differences. Existing geometry/dual/Excel modules remain unchanged scientific backends.

**Tech Stack:** Python3.9+ standard library, existing Pillow and Poppler, bounded Office reader; no new installs or remote service.

## C0 — Freeze and baseline

Files: this plan; docs/superpowers/specs/2026-11-08-figure-context-design.md; GOAL.md. Evidence root work/figure-context-20261108/evidence, isolated worktree branch codex/figure-context, immutable parent ebacba4.

- [ ] Save tracked-byte inventory, old A01/A02 package and source pins. Keep existing readme templates via independent parent commit.
- [ ] Run existing figure geometry/io, legacy assets and dual comparison focused tests. Save commands and outputs; inherited broad compatibility failures remain disclosed.
- [ ] Self-review spec/plan, commit only planning records.

## C1 — Source-bound images and physical text

Files: create research_pipeline/figure_sources.py and tests/test_figure_sources.py.

- [ ] Write fixture-driven tests calling prepare(source,out,pages=None,dpi=200), validate(manifest). Observe assertion failure for missing module first. Include real optional Poppler integration fixture, vector-only page, JPEG/native and decoded assets, masks/page context, DOCX relationships/paragraph/table positions, missing backend, no overwrite, corrupt/duplicate ZIP, source/output nesting, tampered/rehashed inventory and moved replay without source.
- [ ] Implement bounded source copy and atomic stage. Use actual installed Poppler executable paths/version/hashes for preparation; never execute retained tools on validation. Scope is explicit, max32 selected PDF pages, max200 media, max16M pixels/image, max64MiB source, finite timeouts/output budgets; reject rather than silently claiming completion.
- [ ] Use manifest source/kind/scope/pages/assets/blocks/hints/limitations/files as public interface; pin source and every retained asset/text; physical block IDs unique. Native media versus decoded/page render labels remain explicit. File/relationship mappings are structural, not figure caption acceptance.
- [ ] Run python3 -B -m unittest discover -s tests -p test_figure_sources.py -v, expected all applicable tests pass; missing optional actual tools skip explicitly.
- [ ] Independent SPEC/QUALITY review, fix blockers with RED/GREEN, local feature commit.

## C2 — Independent semantic readings and cross-route report

Files: create research_pipeline/figure_context.py and tests/test_figure_context.py. Public producer from C1 is the dependency; own temporary fixture/source packages for tests.

- [ ] First test unimplemented seal/compare APIs. Typed readings declare visual/text role, actual actor, material source IDs and scoped page/block/asset IDs; panel key is source+figure+panel. Fields include group order,outcome,unit,centre_statistic,error_type with explicit value/status/evidence references.
- [ ] Validate exact quotes in actual referenced blocks, all source/asset/page IDs, finite fields/types, unique panels and false approval flags; reject unsupported claims, duplicate identities and bad quotes. Coverage must retain one-sided/unknown/incomparable cases. Literal evidence match is not proof of applicability.
- [ ] Seal role outputs separately with source packages retained, then compare deterministic panels/fields to JSON/CSV/Markdown. Preserve both complete drafts, no guessing, no automatic geometry rewrite or effect calculation. Add adversarial repin/move tests.
- [ ] Run python3 -B -m unittest discover -s tests -p test_figure_context.py -v plus existing dual/geometry focused regression; independent review and local commit.

## C3 — Skill, finite compatibility and complete portable bundle

Files: research_pipeline/figure-context-workflow.md; minimal routing in SKILL.md and references/dual-agent-review.md; trusted_artifact_profiles.py only finite predecessor registration; tools/build_skill_bundle.py; independent inventory tests/current instruction digest expectations.

- [ ] Document prepare/seal/compare/validate CLI with actual implemented schema, source-only worker roles, original-vs-rendered limits, legacy DOC derived scope, unsupported XLSX image extraction and two-route unknown handling.
- [ ] Freeze final instruction bytes before finite profile registration; old authority groups unchanged. Keep historical code inert. Test missing/unknown/mixed/repinned profiles with real immutable parent blobs, not saved script execution.
- [ ] Update explicit bundle allowlist for2Python+1guide; add moved CLI test and exact inventory. Run skill quick validator, relevant link/current compatibility tests and complete bundle tests.
- [ ] Independent SPEC/QUALITY review and local commit; no global install/push.

## C4 — Real evidence, regression, delivery and integration

Files: README.md; docs/development-log.md; docs/validation/2026-11-08-figure-context.md; GOAL.md status, this plan progress. Actual runs remain ignored.

- [ ] Freeze real A01/A02 originals and old6geometry packages, then run new source preparation on bounded body/attachment scopes. Replay old geometry unchanged and distinguish derived DOC assets.
- [ ] Freeze two other paper scopes not used in C1/C2 development and dispatch source-only visual/text readers separately. Start without prior extraction answers. Record actual handles/times/scope and seal before exposing alternatives.
- [ ] Compare discovered panels, field semantics and anchored citations; inspect page renders and embedded objects, retain conflict and missingness; do not call cross-reader agreement gold accuracy or claim new author statistics.
- [ ] Move complete source/context packages and final portable tools outside checkout; validate without original paths, network or subprocess, using Python audit hooks. Record limits.
- [ ] Run changed-module tests, required old regression and independent final review; verify original/source pins and protected runtime. README includes capability, copied commands and real acceptance counts/limits. Commit docs.
- [ ] Guard root expected parent/clean state, fast-forward locally, root CLI/skill smoke and clean status. Only then mark native goal complete with actual receipt; no push.
