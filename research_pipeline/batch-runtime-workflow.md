# Optional persistent batch admission guard

Use `python3 -B -S -m research_pipeline.batch_runtime --help` from the trusted
complete delivery. This local POSIX wrapper calls the current adaptive dispatcher;
it launches no models and creates no second queue. Original project events,
reserved/observed calls, attempts and source/session/runtime pins remain authority.
A model call is not an R model fit. Technical completion is not scientific accuracy.

The controller supplies an explicit decision to `attach(project, decision)`:

```json
{"actor":"controller identity","reason":"bounded batch decision","deadline_at":"2027-01-01T00:00:00Z","max_reserved_calls":1000,"max_admissions":1100,"usage_stop":null}
```

Choose finite ceilings appropriate to the actual project; reserved calls cannot
exceed its existing call budget. `deadline_at` is an absolute offset timestamp.
These call ceilings count this project's host-Agent reservations, not provider
completion requests, other chats, upstream discovery/search calls or R fits.
Upstream source discovery can predate this project and needs its own receipts.
Original start always comes from the original project's `manifest.created_at`,
even for late attachment. `status`, `reserve_next` and restart reuse history and
never attach, extend deadlines or reset allowances. Calling `attach` again is an
explicit new attributed policy version; it retains original start, all attempts,
usage and earlier decisions. Lower ceilings stop future admission without erasing
history. The UTC clock must be trustworthy; local clock authenticity across reboot
is not guaranteed. No implicit elapsed-time reset or clock rollback recovery exists.

`reserve_next(project, capacity)` returns `{payload, admission_report}`; a null
payload grants nothing. `admission_report.can_admit` describes policy permission
for the **next** grant; readiness and host capacity still belong to the dispatcher.
The last allowed nonnull payload is valid even when its post-reservation report
shows `can_admit: false`. A null payload is not automatically completion; inspect
project state and the admission report, then await actual host progress or reconcile
the stated stop rather than spinning. Pass the existing normalized host capacity fields
`host_limit, external_active, configured_limit, resource_limit, source, observed_at`.
Bind actual host handles and use existing project observe/submit/advance/fail/retry/
recover APIs. Reserved, running and unknown launch attempts occupy slots/calls.
No age, PID, missing status or controller crash proves no launch. Reconcile with
actual host evidence. Explicit confirmed `not_launched` recovery refunds only a
reserved call, retaining dispatch/admission history and finite retry bounds.
Unreconciled orphan attempt directories stop guarded admissions until the existing
recovery protocol accounts for them. A crash can leave uncertain reservation state;
restart never auto-releases it. Deadlines stop new payload grants, not running work.
When project-lock waiting crosses the deadline, this live controller withholds its
never-exposed payload and records factual never-launched recovery; after a crash,
absence of an exposure acknowledgement is not such evidence.

`record_usage(project, report)` accepts the closed report fields `attempt_id`,
`handle`, `reported_at`, `source`, `actor`, `locator`, `receipt_path`, `total_tokens`,
`cost`. Retain a bounded regular raw host receipt at `receipt_path`; its opaque
bytes are copied, pinned and never executed. A token total is the host-reported
**final whole-attempt total for this single attempt**, not a sum of overlapping input/output/cache/
reasoning categories. Partial streaming counters must remain unknown until the final whole-attempt total
is available. Keep raw categories in the receipt. Missing tokens/cost are
JSON null, and reported zero is known zero. Cost is null or
`{"amount":"0.10","currency":"USD"}`: finite nonnegative decimal string and
explicit consistent uppercase three-letter currency, without conversion, token
prices or billing-authentication claims. Known metric values are immutable;
subsequent reports can fill null metrics, preserving every prior receipt. Include
already known values unchanged when filling another metric. Identical reports are
idempotent. A conflicting known value or currency is refused.

Optional `usage_stop` is
`{"reported_total_tokens":10000,"reported_cost":{"amount":"2.00","currency":"USD"}}`,
with either metric nullable. At least one threshold must be configured. These are
**reported-usage admission stops, not hard future provider spend caps**. Unknown
required usage for any current or historical non-never-launched reservation stops
new admission. Unreconciled orphan attempt directories can represent uncertain
launches without any registered project attempt. Their IDs also appear as unknown
usage obligations: complete totals remain null and possible in-flight overshoot
is true. This does not invent registered attempts, calls, active counters or a host
observation. Factual never-launched recovery through the existing protocol removes
that orphan uncertainty; an empty relevant set can then legitimately total zero.
In-flight usage can overshoot. Reports distinguish known subtotals
from complete totals, which stay null when any relevant attempt is unknown.
Unconfigured metrics can remain unknown without blocking. Pre-attachment attempts
remain relevant. Source/actor/locator attribution is not proof of provider billing.

One canonical project `.batch-runtime` sidecar contains a persistent `.guard.lock`,
chained immutable `policies/`, append-only `usage/` and retained `receipts/`.
Never unlink, replace or steal the lock. Wrapper flock precedes project locking;
project reserve acquires its own lock. Process death releases the same inode's
flock. Partial publication is refused, never reset. Each JSON/raw file is bounded
at 32 MiB, with at most 100000 records per stream and integer ceilings at 10^15.
Symlink receipts and unsafe sidecar entries are refused. Derived `snapshot.json`
and `summary.md`, if externally created, carry no authority. Hashes detect ordinary
tamper; coordinated repinning by a filesystem writer is not authentication.
Direct legacy admission bypasses the optional wrapper, outside this contract.

First attachment, first access after process restart, and `status(deep=True)`
validate the whole project scientific closure. Ordinary admissions hash actual
manifest/runtime/policy/ledger/receipt bytes and reuse the existing verified event
prefix; the existing reserve checks the selected frozen session/source. Shallow
status does not claim unrelated sources were checked. Relocation requires the
same trusted delivery plus complete project/sidecar/receipts. Historical absolute
payload paths are not replay authority. For final acceptance use deep status;
unsupported or uncertain states require the report's next safe action.

Within one guarded admission, the already verified project view may be reused
for advisory task selection. It never authorizes a reservation: the project
re-reads current state under its writer lock, and the guard still checks the
post-reservation deadline and reads a fresh final report. Every event's actual
bytes remain hashed on cache reads; an unchanged history needs only one isolated
state copy. Modifying a returned view cannot modify the cache. These optimizations
do not change scientific acceptance or source checks.

Runtime code and this guide are pinned. Keep an existing project with its original
complete trusted delivery; do not repin its manifest or sidecar to make a newer
runtime resume it. Use a separately versioned project for a new delivery and retain
the prior project's history and attributed results under the existing workflow.

The optional `benchmarks/batch_runtime_stress.py --out NEW_OUTPUT --papers 250
--capacity 8 --dispute-every 25` reuses the existing synthetic controller through
a reservation callback. This is 500 base E/R jobs plus 10 separate adjudications,
not 500 actual LLM calls or scientific paper readings. Missing telemetry remains
null. `elapsed_seconds` retains the existing controller timing scope;
`driver_elapsed_seconds` includes final guard deep validation and tree measurement.
File/byte totals exclude the final summary itself. Use separate finite stop/resume
checks for budget mechanics; a stopped partial batch is not complete.
