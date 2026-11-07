# Adaptive Multi-Paper Dual Reading Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development with fresh implementation/review contexts and source-only scientific workers. Commit each reviewed batch locally; no push.

**Goal:** Implement approved per-paper dual reading, adaptive host dispatch, durable recovery, and separate synthetic/real validation.

**Architecture:** A small new coordinator stores project stages and immutable attempts. Existing dual_agent_review validates/seals/compares/resolves paper artifacts. Native host tools actually launch/observe agents; their normalized capacity and returned handles are recorded. Old B1 schemas stay strict.

**Tech Stack:** Python3.9+ standard library, existing V1/geometry validators and optional Pillow/Poppler, host subagents.

## Frozen implementation boundaries

- Parent `ada8010`, ignored worktree `work/adaptive-dual-20261107/worktree`, branch `codex/adaptive-dual-scheduler`. Baseline dual/compatibility/router tests retained.
- New `research_pipeline/adaptive_project.py`: project/attempt lifecycle, append-only durable events, rebuildable state/checkpoint, actual dual artifact intake and readable summaries.
- New `research_pipeline/adaptive_dispatch.py`: pure capacity/admission and age/pairing/fairness policy; host pull protocol, not a model SDK.
- Tests `tests/test_adaptive_project.py`, `tests/test_adaptive_dispatch.py` and an explicit synthetic stress driver. If module size forces a store helper, keep it narrow and update the exact bundle allowlist.
- New skill reference `references/adaptive-batch.md`; update main route and all conflicting fixed-three operational instructions. Explicit instruction-profile version registration preserves existing closures.
- Reuse original source-only isolation, canonical replay and AI flags; do not change scientific extraction algorithms, OCR, effect-size code or old B1 artifact enums.

## Agreed coordinator interface

Project input `schema_version: adaptive-dual-project@1`, `project_id`, `papers: [{paper_id, plan_path, material_gaps}]`, `policy`. Each plan is an existing dual-agent-plan@1 and creates a distinct per-paper frozen session. Plans may contain supplied local sources without DOI. Policy includes configured max_in_flight (null means host-bound auto), max_agent_calls, max_attempts_per_stage (initial1 by default), max_adjudications_per_paper(default1), and optional known resource slots. All booleans/numbers/IDs validated strictly.

Public functions, with the actual final signatures confirmed by the owner before use:

```python
init_project(spec_path, out)                    # creates project; no overwrite
status(project, deep=False)                    # compact persisted state, active counts, ready actions
reserve(project, task_id, capacity)            # atomic global admission, exclusive attempt/payload
bind(project, attempt_id, handle)              # real host-returned identity; never invented
observe(project, attempt_id, observation)      # actual running/stopped/unknown host evidence
submit(project, attempt_id, result_path)       # stopped/current attempt, own dir, validate and seal
advance(project, paper_id=None)                # program compare/resolve, no model invocation
recover(project, attempt_id, observation, reason)
retry(project, task_id, reason_code, reason)   # policy-limited new attempt, not scientific guessing
checkpoint(project)                           # rebuildable state, event prefix binding
```

Normalized capacity is a child-agent limit already excluding controller, plus explicit external_active, configured/resource limits, source and observed_at. Count all reserved/running/launch_unknown attempts project-wide; no new admission on shrink until within limit. Invalid/unknown host state does not silently free a slot. An unknown capacity uses a declared configuration or honest sequential fallback.

Initial E/R tasks become ready together. A is created once per paper only after stopped, valid sealed E/R and actual compare; agreed_unknown remains explicitly unknown and can complete without forced adjudication. One-sided/both-missing/metadata/reading conflicts may need A, with unresolved end state after the bounded round. Material gaps and unresolved science are separate flags, not inferred from pending-selection count alone.

Worker payload includes only its paper's source session, neutral protocol, trusted instructions/tool paths and exclusive output directory. Submission actor/role/session must bind the actual host handle/attempt; source_only is a declaration supported by actual dispatch records. The controller alone mutates shared state.

Each mutation uses an exclusive writer and crash-safe atomic event publication. Do not expire a lock/attempt merely by age. Event sequence/hash chain and legal transitions are checked; checkpoints are derived and never override events. Fast status avoids rehashing all prior PDFs/typed packages; deep/final checks revalidate the artifact closure. File/directory fsync and the actual platform durability/locking scope are explicit. A dispatch intent that may have launched remains counted until actual host reconciliation. A stale attempt cannot import/overwrite a newer one. Repeated exact returns are idempotent; changed returns reject.

## S0 — lifecycle and real helper bridge

- [x] Retain45baseline; write failing lifecycle/ownership/typed intake tests before code.
- [x] Implement init/status/reserve/bind/observe/submit/advance for two real synthetic papers and per-paper source copies. Reserve validates capacity centrally; S1 adds policy selection rather than replacing safety.
- [x] Test distinct per-role inputs, simultaneous independent readiness, own-attempt return paths, actor/session mismatches, stopped-before-intake, atomic publication, exact replay and no scientific promotion;19coretests pass using actual V1/geometry helpers.
- [x] Independent SPEC then QUALITY review; fix illegal completion replay and incomplete runtime closure with retained RED. S0/S1 coupled interfaces reviewed together and saved in one stable commit; no S2 completion claim.

## S1 — adaptive dispatch

- [x] Test-first pure `effective_capacity` and `choose_next` over actual project state. Tests use child capacities1/2/4/8/16, external occupancy, configured/resource ceilings; no fixed role pools.
- [x] Prefer started-paper counterparts, bound open papers and give aged adjudications/new pairs service. Actual slow-reviewer tests exposed idle slots with half-sized paper window; window now equals effective slot limit, retaining fairness and bounded openings.
- [x] Integrate `reserve_next`/host pull payload and compact progress.22dispatch tests and fresh independent41combined checks PASS; no actual native capacity16 claim.

## S2 — recovery and budgets

- [x] Test first fault windows: reserved/no-launch, launch-without-handle, bound/running, stopped-before-return, artifact-published-before-event, event-before-checkpoint, repeated/late return, changed sources.
- [x] Implement explicit reconciliation, finite categorized retry, call-budget accounting, progress/checkpoint restore. Confirm stopped production before retry; old attempt dirs retained.
- [x] Test budget boundaries and absence/semantic conflict not auto-retried, no rerun of valid stages, source revisions isolated. Exercise subprocess restart and actual writer-lock release/unknown producer evidence; review and commit.

## S3 — delivery, stress and real pilot

- [ ] Add reviewed files to exact complete-bundle inventory and help routes. Update skill progressively, remove operational fixed3 instructions, quick-validate and run fresh skill routing/behavior probe. Register only explicit current instruction and previous closure metadata, preserving old science data/runtime behavior.
- [ ] Run500synthetic papers/approximately1000E/R tasks, actual current coordinator transitions and typed artifact checks. Measure event/checkpoint time/disk and max slots; simulate larger host caps honestly.
- [ ] Freeze10real paper scopes before scientific workers run; actual per-paper E/R fresh actors via host tools, count concurrent development/review agents as external occupancy. On a capacity-limited host, demonstrate only its actual available slots.
- [ ] Confirm seals before comparison; adjudicate actual disagreements once per paper or retain unresolved. Report covered/missing rows, author values vs figure estimates, unknowns, actual phase timings and unavailable token metrics.
- [ ] Retain A01/A02 and prior H03–H05 artifacts as regression inputs; source-bound replay/protection and original-byte checks. Move complete actual project outputs and verify without original paths/PDF tools.
- [ ] Final scoped tests, independent review, README/validation/log and local commit; guarded expected-parent fast-forward, root CLI smoke and private integration receipt before goal completion.

## Self-review

The design maps to S0paper isolation, S1global adaptive admission, S2recoverable execution, S3portable/real proof. Native model calls remain host operations; simulation is explicitly distinguished. Slot count is project-global, unknown tasks are counted, return paths are fenced, and science/material completion flags remain independent. The driver does not release an active task on timeout or call an AI-selected unknown analysis-ready.
