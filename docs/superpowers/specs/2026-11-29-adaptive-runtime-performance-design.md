# Adaptive runtime performance

Date: 2026-11-29. Baseline: `6bc62fa`. User authorized a focused iteration on a new branch; local commit, no push or main merge in this task.

## Problem and choice

The existing 500-base-task stress run overlapped regression tests, so its approximately 697 seconds is not a controlled speed baseline. A new cProfile run with 30 synthetic papers, capacity 8 and a dispute every 10 papers completed 63 E/R/A tasks. Profiled wall time was 40.071 seconds, including profiling overhead: 575 project status reads, 891 project loads, 233743 `posix.open` calls and 8.927 cumulative seconds in `deepcopy`. Cumulative times overlap and must not be added.

Choose two small changes: reuse the guard's freshly verified status for advisory dispatch selection; avoid replacing the in-memory cache with another identical deep copy when all manifest and event bytes match. Parsed-document caches have broader source invalidation requirements, and a database or journal rewrite would introduce unnecessary migration and format complexity. Defer both.

## Invariants

- Every load still reads and hashes the actual manifest and every event; no mtime/size shortcut. Deep and process-restart reads replay the legal chain.
- Each returned state remains isolated from the in-memory cache and subsequent callers. New-event, changed-prefix, deleted, reordered and symlink histories retain validation.
- A reused snapshot selects a candidate only. The atomic project reservation re-reads authoritative state under its writer lock and enforces readiness, capacity, cumulative call budget, runtime/source pins and fencing.
- Existing two-argument public dispatch callers retain fresh selection. Fairness uses one shared implementation. Guard still checks the deadline after reservation and obtains a fresh final report.
- No changes to scientific numbers, eligibility, units, grouping, variance, extraction rules, schemas or provider dependencies. No paper-specific defaults.
- Code fingerprints change: existing pinned projects continue with their original complete bundle. Do not repin or migrate historical projects implicitly.

## Acceptance

Meaningful failing tests must precede implementation: one fewer redundant status read on guarded admission and one isolated top-level copy on a byte-identical cache hit. Add mutation isolation and stale-selection admission coverage, retaining real multi-process, crash/orphan, deadline, byte mutation and restart regressions.

Compare frozen baseline/candidate code using the same stress driver, paper count, capacity and dispute interval. Run paired repetitions without simultaneous test workloads. Report median, spread, stage counts and normalized task order; preserve all attempts. Separate profiled and unprofiled timings. A synthetic controller speedup does not establish actual model throughput, scientific accuracy, or unattended formal meta-analysis readiness.

## Delivery

Main table and scientific deliveries remain unchanged. Deliver a focused code/test commit and measured validation note; update README and development log with the scope, compatibility rule and measured limitation. Keep original materials, old outputs and main untouched.
