# Five ecological meta-analysis upgrades implementation plan

> REQUIRED: use superpowers:subagent-driven-development. Each item gets implementation, independent SPEC, different fresh QUALITY, local commit and guarded merge before the next item. User has approved all five items and local merges; no repeated permission needed.

**Goal:** Extend source-backed extraction into trustworthy, replayable multi-study analyses without paper-specific defaults.
**Architecture:** Reuse three skills, physical readers, raw-unit ledger and existing analysis engine. Add small format adapters, explicit identity/compatibility/recovery decisions and independent evaluation; no new platform.
**Stack:** Python stdlib, existing R/metafor, existing portable bundle; originals remain immutable.

## Preparation

- [x] Inspect main1da0218 and clean status; create ignored work/iteration-20261127 and stage1 worktree.
- [x] Snapshot tracked/original/history SHA and run selected baseline.
- [x] Commit this approved design/plan on first feature branch; implementation starts after context/contract review.

## Item 1 — XLSX/CSV raw units, codex/raw-tabular-units

Files: research_pipeline/raw_units.py; optional focused raw_unit_tables.py; tests/test_raw_units.py or new test_raw_unit_tables.py; raw-unit-analysis-workflow.md; tools/build_skill_bundle.py and test_skill_bundle.py if new resources; README.md, docs/development-log.md.

- [x] RED: synthetic DOCX/XLSX/CSV same observations and unequal groups produce equal mean/SD/n/ROM/MD/fullV. Include same-unit sum and signed numeric lexemes; source provenance stays native.
- [x] RED negatives: formulas/cached Excel numbers, date/scaled/unknown formats, merged cells, incomplete/sparse domain, duplicate source/row, wrong header/group, component missing, bad CSV dialect/field width, mixed numbers, unjustified independent n.
- [x] Add versioned tabular recipe and minimal normalization using existing readers, preserve v1 path exactly. Validate physical bindings and complete source replay; no extra package dependency or new scientific defaults.
- [x] Run `PYTHONPATH=tests python3 -B -S -m unittest test_raw_units test_raw_summaries test_meta_analysis test_meta_shared_control test_skill_bundle` plus new module tests. Move actual bundle/result and remove/forbid original paths; rehash-tamper must fail.
- [x] Independent SPEC → fresh QUALITY, fix/retest, update README/log, commit and merge main.

## Item 2 — Report/experiment linkage and batch assembly, codex/experiment-batch-linkage

Files: focused research_pipeline/experiment_batch.py + guide/test_experiment_batch.py; existing analysis v2 interfaces remain unchanged; bundle/docs integration.

- [x] RED: two independent experiments with same local IDs combine using namespaces and k=2; same experiment in two reports remains k=1; same source raw members relabelled cannot double-enter.
- [x] Define exact versioned decisions: report/source packages, canonical experiment identities, source evidence, selected comparison/membership and ambiguity status. Verify packages from sources and retain original-to-batch ID mapping.
- [x] Generate existing v2 input for one explicit outcome/measure using common control per experiment and zero cross-experiment sampling covariance only for declared supported independence. Preserve full per-experiment V; reject conflicting duplicates/unknown independence, do not erase unselected records.
- [x] Test rehash tampering, portable closed replay, source ID/cohort collisions, multi-report overlap, incompatible source-unit n; actual R on a supported compatible batch. SPEC→QUALITY, docs, commit, merge.

## Item 3 — Compatibility, codex/analysis-compatibility

Files: focused research_pipeline/analysis_compatibility.py + guide/test_analysis_compatibility.py, batch integration and bundle/docs.

- [x] RED: equivalent supported unit scales on identical measurement basis may share pool; fresh/dry, per-plant/per-area, root/shoot, different relevant times/strata or unknown definitions cannot silently share one pool.
- [x] Preserve source definitions and explicit analyst target/selection rationale. Emit compatible/incompatible/pending and field-level evidence, no semantic equivalence by name alone.
- [x] Gate batch assembly with recorded compatibility decisions; changes invalidate replay. Run generic and batch regression, SPEC→QUALITY, docs, commit, merge.

## Item 4 — Bounded evidence recovery, codex/evidence-recovery-policy

Files: research_pipeline/evidence_recovery.py + guide/test_evidence_recovery.py; reuse current source inventory/decision boundaries; bundle/docs.

- [x] RED: not_read requests bounded read; unreadable requests available alternative; unclear statistic requests context review; author-not-reported does not loop or inventSD/n; known technical replication stays excluded.
- [x] Model explicit attempt/result/budget state and authorized handler interface, recording actual invocation vs planned/unavailable. Choose source-backed dispositions and preserve conflicting alternatives; no automatic consensus-as-truth.
- [x] Check retry exhaustion/resumption, idempotency, corrupted receipts, source change, missing component membership and no silent n substitution. Actual local handler smoke plus generic fixtures; SPEC→QUALITY, docs, commit, merge.

## Item 5 — Scientific behavior evaluation, codex/scientific-behavior-evaluation

Files: benchmarks/scientific-behavior/ cases/reference/protocol/README and evaluator, test_scientific_behavior.py; wire existing workflows and bundle only if runtime resource needed.

- [ ] Freeze reference/reader boundaries before outputs; separate synthetic engineered errors, exposed regressions and new original-source applications. Verify reference availability and avoid feeding answers to extraction/review workers.
- [ ] Evaluate discovery denominators, complete eligible statistical bundles, erroneous adoption, duplicate study counts, incompatible pooling and independent-review error detection. Retain unknown/not-reported/unavailable separately; no raw numeric count as effect count.
- [ ] Run generic counterexamples and real-source trials, R where supported, source-independent rechecks and readable main-table-first results. Existing-material limitations disclosed; no invented human gold/held-out claims.
- [ ] Final SPEC→fresh QUALITY, full affected Python/R regression and relocated package; old source hashes unchanged, README/log actual results, fifth feature commit/merge, record main clean/local-only.

## Finish

- [ ] Verify all five feature branches each locally merged in order, actual commit hashes, current main resource equality and original preservation.
- [ ] Report actual functionality/tests/source evidence, remaining gaps and no push. No native /goal created: this user requested development/branches but did not explicitly request a new /goal.
