# B4A prediction freeze implementation

Scope: `freeze_predictions(B1_path, out)`, strict external `PredictionReceipt`
validation, per-revision protocol index and lossless current-field assertion view.
No reference reading, matching, metrics, annotation kits, aggregation, model API,
download, scientific labels or approval. B4B/B4C and H remain separate work.

Implementation is isolated from the active ten-paper run. All development
fixtures are generated synthetic software artifacts; no actual paper, prediction,
heldout value or reference is used to implement or test B4A.

## Contract

- Hold B1's existing writer lock and reject active producers. Copy every closed
  B1 file except the owned root lock, revalidate source/copy and stable pins/head,
  then publish atomically without replacement.
- Return external absolute manifest path/SHA/bytes. Internally pin every other
  file without a self hash. Validate receipt/schema, then closed paths/pins, then
  authenticated full B1 typed/history replay, then canonical rederivation.
- Preserve original source/runtime/options/claim/identity/rules/protocol/split
  and failed/rejected/recovered/revision history. Queued retry/revision slots
  never borrow an old success. Every saved revision gets its own protocol row.
- Bind rules as `integrity_bound` / `not_evaluated_by_freezer`. B4B must implement
  supported-policy rejection before absent-reference branches; generic legacy
  synthetic rules do not implicitly become scientific policy.
- Adapt only current attempt explicit typed roots. Candidate units include
  artifact SHA/candidate/field/mapping and job/paper/revision/attempt; ordinary
  multi-maps are separate association claims, no linked map gives one unbound
  selected assertion. Unknown/missing/unaccepted assertions remain selected.
- Proven same-ledger exact projections share one selected claim while retaining
  every source pointer. Complete validator rows survive empty human exports.
  Baselines/raw cells are context only; equal values/DOI/labels never deduplicate.
- Review 1.1 correction scope is applied before any inner candidate expansion.
  Only the bound mapping selects the corrected field; other maps remain visible
  and out of scope. Suppress only exact verified old supersession, never unrelated
  current fields. Unsupported competing review heads list roots and fail.
- Keep lexical/status/origin/basis/role/±/unit/n tiers/count unit/scope/evidence,
  original IDs/schema/pointers and unresolved context/questions. No implicit
  source truth, author origin, canonical identity, N/A, sample n or independence.
- Authenticate validator version before executing frozen code. Whole-package
  relocation needs the external anchor and compatible runtime; binaries are not
  vendored. Python audit instrumentation is not an OS sandbox.

## Verification and review handoff

Baseline: 26 B1 tests. New RED/GREEN and relevant B1/file/candidate/review
regressions precede a fresh full unittest discovery, a focused `-S` run, diff and
skill validation. Evidence is versioned under this isolated tree's ignored
`work/b4a-evidence-001/`, including failed runs and persistent before/after moved
file pins. No root source or active run is modified and no commit/push/install is
performed by the implementation owner. Root performs fresh spec/quality review,
integration checks and any authorized local commit after this owner freezes.
