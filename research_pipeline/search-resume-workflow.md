# Continue a bounded Europe PMC capture

A continuation resumes the saved opaque cursor at an accepted page boundary. It
keeps the original capture byte for byte in `parent/`, and writes a new native
`search-run/1` in `capture/`. The new capture contains every previous attempt and
raw response, followed by new attempts. Original page/attempt numbers, provider
identities, hit-count history, observed bytes and active elapsed time accumulate.
Nothing is screened, deduplicated, merged into studies, or made analysis ready.

## Prepare the expanded cumulative policy

Keep an externally retained SHA-256 receipt for the original `search-run.json`
(or a previous wrapper's `continuation.json`). Copy its protocol to a new path.
Explicitly increase the cumulative API limit that stopped the parent, and any
other cumulative limit needed for the next bounded segment:

- `max_pages`
- `max_records`
- `total_byte_budget`
- `total_deadline_seconds`

All four values are totals for the entire capture history, not allowances for
the next segment. Values may never decrease. At least one must increase, and the
expanded policy must actually permit continuation. Every other protocol field
must remain exactly equal: scientific question, query text, query ID, database,
date declarations, approval declarations, other queries, page size, per-request
timeout, per-response cap, retry limit, interval and import limits.

The entire original attempt prefix must also replay unchanged under the new
policy. For example, increasing `max_records` after the old last request was
shortened to the remaining record count can change its requested `pageSize`;
that incompatible expansion is rejected before output reservation or network
access. An old deadline-shortened request timeout can likewise make a deadline
expansion incompatible. Such captures remain preserved and inspectable; the
implementation does not rewrite their original request metadata.

## Run and validate

From the repository root, substitute actual paths and the retained receipt:

```sh
python3 skills/ecology-literature-search/scripts/epmc_resume.py resume \
  --parent /absolute/path/capture-first-v001 \
  --expected-parent-sha256 ORIGINAL_SEARCH_RUN_SHA256 \
  --protocol /absolute/path/expanded-protocol.json \
  --out /absolute/path/continuation-v001
```

`epmc_search.py resume` accepts the same arguments. There is no implicit budget
expansion, cursor reset, output overwrite, or automatic unbounded retry.

```sh
python3 skills/ecology-literature-search/scripts/epmc_resume.py validate \
  /absolute/path/continuation-v001 --expected-sha256 CONTINUATION_SHA256
python3 skills/ecology-literature-search/scripts/epmc_search.py validate \
  /absolute/path/continuation-v001/capture --expected-sha256 NEW_SEARCH_RUN_SHA256
```

The returned `continuation` pin anchors the complete ancestry wrapper. The
returned `search_run` pin identifies the combined native capture. Use only the
`capture/` directory with the existing screening-registry `epmc` adapter and the
new `search_run.sha256` receipt. Do not supply both the ancestor and combined
successor as independent new captures unless intentionally reviewing repeated
occurrences. The native validator, registry import and registry validator still
apply their existing contracts and limits.

`resume` exits 1 for a retained failed/anomalous search. `validate` exits 0 when
that sealed package is internally valid, while preserving its failed/anomalous
`status` in JSON. Successful validation is not successful retrieval.

A further continuation takes the whole wrapper as `--parent` and its
`continuation.sha256` as the parent receipt. The next `parent/` preserves that
entire wrapper, including its earlier ancestor. Paths inside wrappers are
relative and data only. A relocated wrapper validates offline without the
original source directory, network access, or capture-provided executable code.

## Eligible boundaries and stopped runs

The parent must be sealed and natively valid, with a fully consumed HTTP 200
last page and an unused next cursor. Supported clean stops are `max_pages`,
`max_records`, `total_bytes`, and `deadline`. Deadline or byte stops qualify only
when the response is complete and accepted; partial response bodies do not.
The clean-stop rule requires the sole diagnostic to be that resource stop.
Parents with earlier retry/anomaly diagnostics, exhausted searches, unconsumed
records, truncation, incomplete output, repeated cursors, or tampered pins are
rejected. No pending response suffix or partially consumed page is resumed.

New duplicate provider identities, cursor cycles and reported hit-count changes
are detected against the complete inherited history. The resulting anomalous
capture and raw responses are retained as evidence; continuation does not skip
those records or restart the query. Failed or interrupted output also remains
at the newly reserved path. Select a fresh output path for any later attempt.
The original parent is never rewritten.

Ancestry is limited to eight validation levels (including the original native
leaf), 20,000 total files/directories, and 512 MiB for the wrapper tree. Selected
paths and closure entries cannot contain symlinks or nonregular files. Copying
uses the previously enumerated file set and a strict read bound per file;
changed bytes must still pass the retained parent receipt before any request.
These checks do not promise immunity to concurrent filesystem writers.

## Timing and origin

A continuation made entirely with the real transport and real clock uses
`transport_mode: urllib_live` and `timing_mode: actual_segmented_monotonic`.
`elapsed_seconds` and attempt elapsed fields are cumulative active monotonic
seconds. The pause between segments is excluded; the original `started_at` and
final wall-clock `ended_at` include that pause. This is not an uninterrupted
original deadline or a continuous wall-clock runtime measurement.

Any inherited or newly injected transport keeps aggregate transport synthetic;
any inherited or newly injected clock/sleeper keeps aggregate timing synthetic.
The wrapper validator rejects upgrading an injected ancestry to live or actual
labels. Tool-recorded origin/timing and editable self-pins are not independently
authenticated; retain the external wrapper receipt. Native exhaustion still
does not establish scientific search sufficiency or independent accuracy.

## Verification scope

`tests/test_epmc_resume.py` uses invented responses and includes native registry
build/validation, cumulative boundaries, exact attempt/raw ancestry, offline
relocation, rejected policy/science changes, origin propagation, and bounded
copying. Its patched live-labelled branch tests timing-label decisions only;
it is not an actual network pilot. Keep actual HTTP success/failure receipts and
supported transport evidence separately from these synthetic fixtures.
