# Search continuation and incremental review validation — 2026-12-07

Branch `codex/skill-search-update` starts at local main `f9dd563`. This increment adds clean-boundary Europe PMC continuation and immutable native screening updates. It adds no new provider, study registry, automatic reading or eligibility decision. The source-only extraction authority/profile implementation is unchanged.

## Engineering verification

| Suite | Result | Evidence scope |
| --- | --- | --- |
| `test_epmc_resume.py` | 22 passed | Original attempt/raw prefix, cumulative policy/time, origin labels, native registry ingestion, nested/relocated closure, dirty boundaries, byte-growth/repin rejection and CLI failure-status distinction |
| `test_epmc_search.py` | 39 passed | Existing native search and data-only replay |
| `test_review_methods.py` | 29 passed | Existing methods gates, including honest segmented timing recognition |
| `test_review_update.py` | 16 passed | Actual canonical checkpoints; unchanged reuse, changed PDF/metadata/protocol/ownership, source removal, observed-byte recheck, semantic tamper and no-site movement |
| `test_screening_decisions.py` | 16 passed | Existing native screening contract |
| `test_skill_bundle.py` | 37 passed | Exact portable inventory and original operations |

The independent SPEC reviewer repeated continuation 20, update 16 and bundle 37 before the final small hardening fixes. Independent QUALITY repeated continuation 21, update 16 and bundle 37, then freshly repeated all 22 continuation tests after the CLI correction. These are overlapping engineering checks, not scientific sample counts. `git diff --check` passed.

Observed RED cases led to bounded enumerated parent copying, bounded/pin-checked seeded raw copying, and bounded/pin-checked comparison of both ancestry copies. A valid sealed failed/anomalous search now validates with exit 0 while preserving its failure status; executing such a search still exits 1. The actual first moved-package test exposed that CLI distinction, and its pre-fix package/log remain retained.

## Real HTTP continuation

The original native capture contains one actual HTTP 200 page for a fixed two-known-DOI engineering query, with `max_pages: 1` and an opaque next cursor. The new protocol changes only the cumulative page cap to 2. Several actual attempts timed out; a separately declared longer-timeout baseline also failed. Every failed capture, wrapper and diagnostic remains in `work/iteration-20261207/stage5-real/`. Independent curl and Python requests sometimes obtained the second page; a controlled parameter-order comparison later timed out for both orders, so no unsupported URL-order or user-agent fix was introduced.

A final explicitly capped validation series allowed at most four independent engineering branches and stopped after two: branch v003 failed, and v004 obtained the second HTTP 200 page. These are recorded validation forks with their own retained expenditure, not silent resumes of failed captures or erased attempts. The successful wrapper contains **two accepted pages and two real bibliographic records**, the byte-identical original capture and cumulative active time. Its state remains `bounded / max_pages`; this does not establish transport exhaustion or systematic search sufficiency.

The actual record IDs are `MED:30613440` and `MED:27047523`; they are reports, not independent experiments. Transport is `urllib_live`; timing is `actual_segmented_monotonic`, excluding the pause between segments. Tool-recorded origin and self-pins remain unauthenticated declarations.

Durable receipt: `work/iteration-20261207/stage5-real/live-success-native-moved-v003.json`. Wrapper SHA256: `5be5cdb4f05d456564ec67428a4b1d7c29ac475db17f7632238044090de1a3b8`. Combined native capture SHA256: `8486b5e16a473882d10f4246a1c39faa428fd9aa057f83fe4a7d01a3c9c12d2f`. The existing native registry consumed only the combined capture and validated successfully; no duplicated ancestor was counted as another new search.

## Real source bytes and relocation

An isolated copy of the retained `PMC6309728` PDF was used with explicitly synthetic bibliographic mappings and AI-draft screening decisions. Unchanged bytes carried title/abstract and full-text decisions. Appending an isolated engineering sentinel to another copy invalidated only full-text acceptance, preserved metadata-based title/abstract screening and left the new report unassessed. Original PDF and old checkpoint bytes stayed unchanged. This validates byte-version behavior, not scientific eligibility or a new source reading.

Receipt: `work/iteration-20261207/stage5-real/source-update-real-v001/root-pilot-receipt.json`. Prior native source pins remain labelled `declared_pins_only`; current bytes are bounded-read and retained. The wrapper proves its explicit previous-closure relation while native `parent_check` remains `supplied_not_checked`.

The final **171-payload-file** bundle, successful HTTP wrapper, actual native registry and real-PDF update package were copied outside Git and moved again. Six absolute-script `python -B -S` validation commands from `/tmp`, without `PYTHONPATH`, passed before/after movement. All paths, stdout/stderr, hashes and the retained package location are in the v003 receipt. A separate four-command moved test also passed for a valid failed wrapper, preserving its failed status.

The independent instruction baseline had no executable continuation or automatic invalidation route. The forward exercise found the new routes preserve budgets, source versions, provenance and unknown decisions. Its receipts are `behavior-baseline.json` and `behavior-forward.json`; this was read-only instruction inspection, not agent-service or scientific validation.

## Limits

Only compatible clean accepted-page boundaries can resume; all noncumulative protocol fields stay exact. Expanded policies must replay the old request prefix unchanged. Continuation ancestry has eight levels, 20,000 entries and a 512 MiB tree cap. Source updates have 64 MiB/file, 1,000 sources, 10,000 files and a 256 MiB closure cap. Protocol revisions conservatively invalidate all old decisions. New/invalidated decisions require actual reading through the existing workflow; old analyses remain evidence about their old source version, not automatically accepted for a replacement. No provider availability guarantee, filesystem race immunity, scientific authenticity, independence or complete review is certified. No push, installation or global configuration change occurred.
