# Registration, screening and extraction handoff

Use this route when you have bibliographic captures or supplied screening
decisions. For a folder already containing papers and attachments, start with
the sibling extraction skill; online search and screening history are optional.

## Run the engineering example

From the repository or complete portable bundle:

```sh
python3 -B -S examples/screening/run_demo.py --out /absolute/new-demo
```

The [example script](../../../examples/screening/run_demo.py) creates invented
CSV/text inputs, imports the bibliography, builds a registry and a screening
checkpoint, freezes an explicit handoff, and initializes/validates a B1 run.
It performs no model invocation. Its supplied synthetic decisions and
`metadata_inventory` job test admission and provenance, not numeric extraction,
human review or scientific correctness. Keep the generated inputs, outputs and
external receipts together. Use a fresh output root on each attempt.

## Register without deleting occurrences

[`screening_registry.py`](../scripts/screening_registry.py) accepts
`screening-registry-input/1`: `captures` contains each capture's `adapter`
(`csv`, `ris` or `epmc`), `directory`, external `receipt_sha256` and nullable
`source_namespace`; `parent` is null or a supplied receipt/reason declaration.
Relative source paths resolve from the input JSON; existing absolute source
paths are also supported. Preserve exact capture receipts. The supporting
[registry validation contract](../scripts/screening_contract.py) is included
for replay; it is not a separate command to run.

```sh
python3 -B -S skills/ecology-literature-search/scripts/screening_registry.py build --input registry-input.json --out NEW_REGISTRY
python3 -B -S skills/ecology-literature-search/scripts/screening_registry.py validate NEW_REGISTRY --expected-sha256 EXTERNAL_SHA
```

Keep the entire registry. Duplicate candidates are hints, including exact DOI
and literal-title agreements. They never delete records or prove that reports
describe the same experiment. Preserve raw exports/responses, missing values,
coverage, failed requests and unassigned occurrences.

## Record explicit screening checkpoints

[`screening_decisions.py`](../scripts/screening_decisions.py) uses the generated
example input as a complete, editable schema example. Its top-level keys are
`schema_version: screening-input/1`, `registry`, `parent`, `protocol`, `reports`,
`decisions` and `views`. Each new checkpoint is complete; a correction creates
a new output and retains its predecessor. Parent receipts are declarations;
the tool does not verify ancestry or resolve competing checkpoint histories.

- `registry` supplies its directory and external receipt SHA. Report `members`
  reference exact `{capture_sha256, occurrence_id}` pairs. `local_sources`
  declare source IDs, SHA256 and byte counts; no actual file is read here.
  Overlapping report membership stays conflicted, and local-only reports have
  their own counts. Report grouping does not assign independent-study identity.
- `protocol` supplies ID, positive version, stage-specific criteria/priorities
  and `approval_status`. `supplied_declared` records a statement, not
  authenticated researcher approval.
- Each decision identifies its report, stage (`title_abstract` or `fulltext`),
  actor, layer (`ai_draft` or `human_supplied`), origin (`synthetic` or
  `actual_supplied`), outcome, reason and evidence. Evidence source ID, locator
  and read scope are supplied declarations. Settled decisions require relevant
  reading scope; an exclusion also needs that stage's criterion IDs. Missing
  full text, paywalls, unread/failed parsing and missing material remain pending.
- Each view selects one layer, one origin and explicit required actors. The
  tool never substitutes AI for a human, or synthetic decisions for actual
  research records. Duplicate same-actor decisions and disagreements remain
  conflicted. Missing reviewers prevent settlement.

```sh
python3 -B -S skills/ecology-literature-search/scripts/screening_decisions.py build --input screening-input.json --out NEW_SCREENING
python3 -B -S skills/ecology-literature-search/scripts/screening_decisions.py validate NEW_SCREENING --expected-sha256 EXTERNAL_SHA
```

Inspect `reports.json`, `decisions.json` and `counts.json`, not only exit status.
Every denominator and result carries report IDs. Include/exclude/pending/
unassessed/conflicted partition each denominator; an excluded report has one
primary criterion bucket. Full-text denominators contain only the same view's
title/abstract includes; downstream decisions outside that set remain retained
but inapplicable. These are report counts with explicit gaps, not complete
PRISMA coverage or independent-study counts. Keep the nested registry and all
receipts when moving the package.

## Hand selected reports to the existing B1 tools

Prepare a B1 manifest/protocol using the existing
[batch workflow](../../ecology-meta-extraction/references/batch-workflow.md).
The bridge does not invent a research target, split, reader plan or worker
protocol. PDF/file-reading jobs still need their actual matching reader plan.

[`screening_bridge.py`](../scripts/screening_bridge.py) accepts
`screening-handoff-input/1` with `screening` (directory/external receipt),
`manifest` (path/SHA256/bytes), `view_id`, and `bindings`. Each binding explicitly
names `job_id`, `report_id`, and `sources` entries `{path, source_id}`: path is
the job's logical source-pin path, and source ID is the report's declared local
source. The manifest job set and each job's source set must match exactly.
Selected reports must be full-text includes in the selected view; each mapped
source SHA/bytes must match its report declaration. No fuzzy matching or job
filtering is performed.

```sh
python3 -B -S skills/ecology-literature-search/scripts/screening_bridge.py build --input handoff-input.json --out NEW_HANDOFF
python3 -B -S skills/ecology-literature-search/scripts/screening_bridge.py validate NEW_HANDOFF --expected-sha256 EXTERNAL_SHA
python3 -B -S skills/ecology-literature-search/scripts/screening_bridge.py init NEW_HANDOFF --expected-sha256 EXTERNAL_SHA --input-root PREPARED_INPUT_ROOT --out NEW_B1_RUN
```

The immutable handoff contains screening, supplied manifest and binding evidence.
It does **not** contain all B1 input dependencies or verify absent originals.
The separate `init` uses that sealed manifest and the existing B1 initializer to
verify/copy actual dependencies, then runs B1 validation. Optional `--audit-map`
and `--runtime` are explicit initialization inputs, not authenticated by the
handoff receipt. An audit map relocates source pins only; protocol/split/numeric
and other dependencies remain relative to the explicit input root.

Keep successful initialization output as main-process audit. Screening and its
global decisions are not worker inputs. Continue with existing B1 claim/record/
collect tools; the bridge dispatches no model. Handoff and B1 run are separate
outputs: failure during B1 initialization preserves the handoff and is not an
overall success. Their creation is not a two-directory atomic transaction.
Move and validate the whole handoff and the whole initialized B1 run separately.
Reinitialization still requires the original prepared dependencies.

All hashes require a retained external receipt; self-hashes do not authenticate
scientific judgments. Public validators apply separate bounded stages, without
a shared aggregate resource-budget promise. Passing validation does not create
human review, scientific accuracy, experimental independence or analysis readiness.
