# Bounded evidence-gap recovery

This optional helper consumes explicit source inventory and gap statuses; it does
not replace `source_discovery` or the host admission/scheduler in
`adaptive_project`. It imports no model SDK, starts no shell command of its own,
and never adopts a statistic into analysis. Existing physical PDF readers may
use their existing bounded local reader backends. Author replies are optional,
never a prerequisite. An unavailable or failed action leaves a descriptive gap;
continue other eligible items without waiting for approval.

## Freeze an explicit plan

`python3 -B -S -m research_pipeline.evidence_recovery freeze plan.json new-ledger`
creates a new directory and refuses an existing output. `freeze` starts a new
research session, **not** a retry/resume shortcut. Resume by retaining/moving the
whole existing ledger and calling `validate` / `attempt` on its manifest. Keep
previous versions and original sources. Do not create a fresh ledger to erase
attempt history or exhausted budgets.

The exact `evidence-recovery-plan@1` object has these keys:

```json
{
  "schema_version": "evidence-recovery-plan@1",
  "question": "What does the source establish about this error statistic?",
  "policy": {"max_total_attempts": 3, "max_attempts_per_item": 2},
  "handlers": [{"handler_id": "context-reader", "authorized": true, "available": true}],
  "sources": [{"source_id": "paper", "path": "paper.txt"}],
  "items": [{
    "item_id": "error-definition",
    "status": "unclear_statistic",
    "source_ids": ["paper"],
    "requested_fields": ["error_type"],
    "rationale": "The first reading retains an unknown error type",
    "evidence": [],
    "alternatives": [],
    "replication": "unknown",
    "membership": {"status": "not_applicable", "missing_members": [], "missing_components": []}
  }]
}
```

The numbers above are illustrative, not defaults. Both policy limits are
mandatory positive integers (total ≤1000, per item ≤100). Available sources use
`source_id,path`; an unavailable source uses exactly
`source_id,status:"unavailable",reason`. Source copies preserve their suffix,
are bounded to 32 MiB each, and are hash checked on every validation and before
and after dispatch. Paths in the frozen original plan are provenance only; replay
uses the frozen copies and needs no originals. IDs use portable alphanumeric,
underscore and hyphen characters, starting with an alphanumeric (≤80 chars).

Each item explicitly lists `requested_fields` using existing discovery field
names. An empty list is allowed for general unread inventory; unclear unit or
statistic gaps require an explicit request. A resolved whole reading must cover
every requested field, so a known mean cannot resolve an unknown error type.
Every item retains its original status, alternatives, rationale, replication
basis and membership. `replication` is `biological`, `technical` or `unknown`.
`membership.status` is `not_applicable`, `complete`, `incomplete` or `unknown`;
incomplete requires explicit missing member/component labels. Complete cannot
carry missing labels. No expected n is substituted, and no rows are counted as
biological n. Technical replication remains ineligible. Incomplete or unknown
raw membership may still receive a bounded source reading/review. Its original
missing lists/status are retained and `eligibility_note` remains
`blocked_membership_requires_existing_raw_unit_validation`, including after a
resolved source-gap candidate. This helper never repairs scientific eligibility.
Use a separately source-verified complete raw-unit package through the existing
raw-unit workflow for any later biological analysis.

| Original gap | Bounded action |
| --- | --- |
| `not_read` or existing discovery `unread` | `bounded_read` |
| `unreadable` | `alternative_read` using an explicitly available source/backend |
| `unclear_unit`, `unclear_statistic`, `conflicting`, `unknown` | targeted `context_review` |
| `not_reported` | `document_gap`; no callback or repeated fetch |

An unreadable original can be inventoried as unavailable with an available
alternative listed in the item's `source_ids`. The callback chooses among only
those frozen inputs and authorized locally available methods; missing backends
stay unavailable. No automatic network retrieval or OCR is provided. An initial
`not_reported`, technical-replication or incomplete-membership claim requires
source evidence; an unavailable source cannot establish inspected absence.

## Local callback boundary and receipts

```python
from research_pipeline import evidence_recovery as recovery

receipt = recovery.attempt(
    "new-ledger/manifest.json", "error-definition", "attempt-1", "context-reader",
    {"context-reader": actual_local_reader},
)
state = recovery.validate("new-ledger/manifest.json")
```

The explicitly supplied callable receives `item`, `action`, `attempt_id`,
`handler_id`, and `sources` containing frozen absolute `path`, `source_id` and
`sha256`. It returns exactly `outcome`, `reason`, `attribution`, `readings`.
Attribution has `actor,method`; outcomes are `resolved`, `unknown`, `not_reported`,
`conflicting`, `failed`. Whole readings have `reading_id,fields,evidence`:

```json
{
  "outcome": "unknown",
  "reason": "Source leaves the error type undefined",
  "attribution": {"actor": "actual-local-reader", "method": "targeted source context review"},
  "readings": [{
    "reading_id": "whole-reading-1",
    "fields": {"error_type": {"status": "unknown", "value": null}},
    "evidence": [{"source_id": "paper", "locator": {"kind": "txt_line", "line": 1}, "quote": "error type unknown"}]
  }]
}
```

Fields use the existing discovery identity/statistics names and typed
`status,value` (`reported`, `unknown`, `not_reported`, `not_applicable`), with the
existing optional scope/count metadata. Unknown/unreported values remain null.
A resolved count requires explicit biological count basis; it does not establish
independence or eligibility. Preserve coherent **whole-record alternatives** in
`readings` and the plan's `alternatives`; never synthesize a record by taking SD
from one conflicting reading and n/mean from another. The helper retains them
verbatim and does no field mixing, imputation, conversion, voting or consensus.
It cannot detect a callback that has itself invented a scientifically false
interpretation. Unknown ± is never converted to SD by this helper.

Evidence objects have `source_id,locator,quote`. Native TXT/DOCX/CSV/TSV/XLSX/XML
locators are verified with the existing bounded `file_readings` physical channels.
PDF uses the existing `raw_units` bounded reader and `pdf_lines` locator. For an
unsupported source use `{kind:"document",location:"declared location"}`: this
is explicitly a **self-attested locator/quote**, not physical quote proof. A
`resolved` result must contain physically matched source evidence and attribution;
each whole reading must establish a reported field and may contain no unknown or
not-reported fields. Successful reading of unknown values remains `unknown`;
`not_reported` must contain a source-backed reading. Even physically matched
quotations prove provenance, not statistical meaning. The guide's example numbers
and actor text do not certify actual model calls or scientific accuracy.

The ledger has pinned frozen `plan.original.json` and source inventory,
`journal.json`, and sequential `attempts/000000/reservation.json` plus optional
`result.json`. Reservations/results are exclusive, self-digested receipts; all
writes flush/fsync before proceeding. A short exclusive reservation lock protects
the shared budget. The journal is atomically replaced only after the reservation
is durable. A reservation consumes budget before invoking the callback, including
failed, unavailable and simulated attempts. Results record `called`, `unavailable`
or `simulated`, and an execution reason. A failed post-reservation source preflight
records `not_called` with a framework-only failed/error receipt and no source
readings; its reservation still consumes budget. Only actual callback entry is
marked `called`, including callback exceptions. The initial plan is only a planned action.
`simulate=True` never calls a callback or supplies a scientific outcome.

The same attempt ID and binding returns its saved receipt without another call.
Changing its item/handler/simulation binding is rejected. Repeated unavailable
attempts, callback exceptions and invalid returns consume budget. Each new ID is
permitted only within the original per-item and total limits. Exhausted,
documented-gap, technical and uncertain states return
`not_called` with a disposition. `resolved` is only a source-backed candidate;
`analysis_adopted` always stays false. Existing review/adoption rules remain the
only route to analysis. `failed`/`unknown`/`conflicting` preserve the gap and allow
another bounded attempt; a source-backed `not_reported` ends recovery for that
item. Other items can continue independently.

An interrupted invocation (reservation with no result, including a propagated
`KeyboardInterrupt`/process exit) is **uncertain**, consumes budget, and cannot be
automatically rerun with the same or a fresh ID. It is not automatically completed
or labelled successful. `validate` never calls a handler. A crash while publishing
a reservation/journal or writing a result can leave a stale lock, extra partial
file or corrupt receipt: validation fails closed. Preserve the directory for
inspection; do not delete the reservation, clear budgets or blindly replay the
callback. The helper provides no automatic crash repair. Ordinary exceptions
produce a retained failed receipt. Source changes during a callback are recorded
as failed and subsequent validation fails until the immutable-source discrepancy
is addressed; they never become resolved evidence.

The callback boundary is a local execution receipt, **not an OS sandbox**. A
callable can run arbitrary host code; the caller must supply an authorized
bounded reader. The helper cannot enforce model identity, callback honesty,
network isolation, time/token limits or quote semantics. The budget bounds
callback admission counts, not execution duration. Hashes detect ordinary
corruption and bind replay, not malicious re-signing/authenticity. Retain trusted
external hashes if adversarial modification or deletion matters.

`python3 -B -S -m research_pipeline.evidence_recovery validate new-ledger/manifest.json`
replays the ledger read-only. Keep the complete portable bundle next to the
ledger, or move both intact; no third-party Python dependency is introduced.
