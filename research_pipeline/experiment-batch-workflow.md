# Source-backed report / experiment batches

This optional stdlib adapter combines **validated `raw_units` summary packages**
(raw-unit recipe v1 DOCX and v2 XLSX/CSV). It does not accept descriptive
`raw_summaries` packages. It keeps report count separate from independent
experiment count. A source quote can support an analyst's interpretation of
identity or independence; matching that quote does not certify the interpretation
as literal scientific truth. Different titles, DOIs, author IDs or file hashes
never establish independent experiments automatically.

The callable interfaces are `assemble(registry, spec, out) -> Path` and
`validate(manifest) -> dict`. Outputs are new directories, never replacements.
From the complete repository or portable bundle root:

```sh
python3 -B -S -m research_pipeline.experiment_batch assemble registry.json batch-spec.json --out batch
python3 -B -S -m research_pipeline.experiment_batch validate batch/manifest.json
```

Always validate the **outer** manifest before using its prepared child. The
existing analysis engine and formulas are unchanged. Optional actual R use:

```sh
/usr/local/bin/Rscript --vanilla skills/ecology-meta-analysis/scripts/analyze.R batch/prepared models --python python3 --library /explicit/existing/project/r-library
```

No library is installed. One independent experiment remains descriptive even
with several arms/reports. Two independent experiments are eligible for the
existing engine, with an explicit few-experiment caveat; eligibility is not a
claim of reliable heterogeneity or generalization.

## Exact registry schema

Every object has exactly the listed keys. IDs are portable ASCII letters,
digits, `_` or `-`, begin with a letter/digit and contain at most 80 characters.
Report/experiment IDs are unique without case collisions. Paths resolve relative
to the registry file unless absolute. Original paths are retained as provenance
but are never opened during relocated output validation.

```json
{
  "schema_version": "experiment-registry@1",
  "decision": {"actor_type": "AI", "actor": "analyst identifier", "date": "2026-11-27", "version": "1"},
  "reports": [
    {"id": "report_A", "summary": "raw_A/summary.json", "experiment_id": "experiment_A", "status": "linked", "rationale": "Explain why this report maps to this experiment", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text"}]},
    {"id": "report_B", "summary": "raw_B/summary.json", "experiment_id": "experiment_B", "status": "linked", "rationale": "Explain the second mapping", "evidence": [{"report_id": "report_B", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text"}]}
  ],
  "experiments": [
    {"id": "experiment_A", "rationale": "Canonical experimental identity and source applicability", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text"}]},
    {"id": "experiment_B", "rationale": "Canonical second identity", "evidence": [{"report_id": "report_B", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text"}]}
  ],
  "relations": [
    {"experiment_ids": ["experiment_A", "experiment_B"], "status": "independent", "rationale": "Explain biological allocations and why source evidence supports independence", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text"}, {"report_id": "report_B", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text"}]}
  ]
}
```

The strings above are illustrative placeholders, not source claims. All rationales,
actor/date/version strings and quotes must be nonempty; actor type is `AI` or
`human`. Report status is `linked`, `pending` or `excluded`. `experiment_id` may
be null for pending/excluded reports; linked reports require an existing canonical
experiment. Every report mapping needs physical evidence from that same report.
Each canonical experiment needs evidence from an associated report. A relation
contains exactly two different existing experiments and status `independent` or
`pending`; it needs physical evidence covering both experiments. Duplicate pair
relations are rejected. Every pair of **selected** distinct experiments requires
an explicit supported `independent` relation. A pending relation blocks pooling
those experiments. Assign reports known to describe the same experiment to the
same canonical ID; never create a second ID merely for a new report. An unclear
same-experiment relationship stays pending; names/DOIs do not resolve it.

Each evidence record adds `report_id` to the existing raw-unit physical evidence
shape `{source_id, locator, quote}`. Supported native locators are `docx_block`,
`pdf_lines`, `xlsx_cell`, and `delimited_cell`, with exactly the fields described
in the raw-unit guide. Source ID must exist in that report package; the physical
reader must match the quote. Unlocated `document` statements cannot support a
registry decision. The cited evidence's scope and interpretation remain the
attributed analyst's responsibility. Unselected pending/excluded reports remain
in the closed package with their dispositions and never increase k.

Limits: 1–100 reports, 1–100 canonical experiments, at most one relation per pair,
1–100 physical evidence records per decision. Existing raw-unit/member/source and
JSON/byte limits also apply. This is a finite explicit batch, not a search,
record-linkage classifier, database or automatic study-identity resolver.

## Exact batch selection schema

```json
{
  "schema_version": "experiment-batch-spec@1",
  "question": "Explicit common outcome and target contrast",
  "measure": "ROM",
  "kind": "primary",
  "rationale": "Explain the selected outcome, control and treatment arms",
  "selections": [
    {"report_id": "report_A", "outcome_id": "total", "control_group_id": "G001", "control_arm_id": "control", "treatments": [{"group_id": "G002", "arm_id": "low", "comparison_id": "low_vs_control"}]},
    {"report_id": "report_B", "outcome_id": "total", "control_group_id": "G001", "control_arm_id": "control", "treatments": [{"group_id": "G002", "arm_id": "low", "comparison_id": "low_vs_control"}]}
  ]
}
```

`measure` is `ROM` or `MD`; `kind` is `primary` or `sensitivity`. Question and
rationale are nonempty. There are 1–100 selections, at most one per report, with
1–1000 explicitly selected treatments. Outcome/group IDs must exist in that raw
package. Control and treatments must be distinct; no repeated group, canonical
arm or canonical comparison within a report selection. There is no default dose
or implicit choice of all treatments. All raw groups/outcomes/members remain
retained, and unselected groups get explicit dispositions.

`control_arm_id`, treatment `arm_id` and `comparison_id` are canonical **within
one experiment**, not globally. Two independent experiments may use the same
local and canonical IDs. Reports of the same experiment must map equivalent
arms/contrasts to the same canonical keys. Selecting a pending/excluded report,
unready biological-unit adoption, unknown identities, contradictory membership
or unsupported overlap raises an error and publishes no partial output. Even a
sensitivity batch cannot make unknown experimental identity independent.

The unchanged `experiment-batch-spec@1` path applies a deliberately strict native compatibility gate: exact outcome
label, unit, normalization, same-unit operation, ordered component source header /
unit / normalization, time and depth. Analyst component/outcome IDs need not
match. There is no unit conversion or semantic equivalence inference here. These
structured original fields remain in mapping. For the optional `experiment-batch-spec@2` inline compatibility policy, exact schema and supported scale projection, see [analysis-compatibility-workflow.md](analysis-compatibility-workflow.md). The @1 output path remains byte-compatible with its original creator; @2 produces `experiment-batch@2` manifests and retains every compatibility decision and native statistic.
Equivalent names/units alone do not establish a common scientific estimand;
users must make and evidence that selection themselves.

## Identity, deduplication and output closure

Physical member identity is source SHA plus the **native row locator**: DOCX part
and physical body/table/row path, XLSX native sheet ID and row, or CSV record.
Exact observation signatures additionally include selected native component
cells, derived member values and existing Decimal mean/SD/n. Invented table IDs,
source aliases, local row IDs and equal numeric values are not identity proof.
One XLSX SHA can contain distinct experiments in distinct native sheets. Source
SHA alone never deduplicates those sheets. Conversely, aliases of the same native
sheet/cells cannot create new physical members.

For the same canonical arm, reports must replay exactly matching physical
observations and statistics; differing source members, conflicting values or
unclear cross-file correspondence reject the batch. Identical statistics from
different physical records do not establish duplication. A physical member cannot
belong to different canonical arms/experiments in the selected batch. Exact
repeated comparisons are included once and retained as `duplicate` dispositions,
including comparison-key aliases that resolve to the same canonical arms and
physical observations. The supplied comparison key remains in the disposition;
its batch comparison ID points to the first included contrast. Different explicit disjoint treatment arms may be contributed by
multiple reports when their complete shared control is the same canonical roster.
Cross-file duplication that lacks a physical correspondence is intentionally
unsupported; do not guess correspondence to obtain a pooled result.

Generated bounded IDs (`r0001_s0001`, `e0001_a0001`, `e0001_c0001`, etc.) namespace
sources, cohorts, comparisons and studies. Reports and experiments are sorted to
assign their prefix; selected canonical arm/comparison suffixes follow explicit
spec order. The same registry/spec regenerates the same IDs. Original report,
study, source, group, outcome and member IDs, native source metadata and canonical
mappings remain in `mapping.json` and the retained registry/raw packages. Source
labels are projected through the existing CSV-safe display mechanism only.

The outer directory contains exactly:

- `registry.original.json`, rebased `registry.json`, `analysis-spec.json`;
- `packages/rNNNN/` complete raw summary packages, copied with all original sources;
- replayed `mapping.json`, `dispositions.json`, original-schema v2 `input.json`;
- strict `prepared/` child and outer `manifest.json` with exact byte inventories.

The existing raw-unit Decimal summaries, v2 adapter and shared-control engine
produce the effects and sampling V. Each experiment has one canonical complete
control; distinct treatments retain their own biological n. V retains all
within-experiment common-control covariance and zero cross-experiment covariance
only after all selected pairwise independence declarations pass. No statistical
formula or analysis engine is replaced.

Outer validation rereads every copied source, validates/replays every raw package,
checks original-to-rebased registry mapping, regenerates input, mapping and all
dispositions, compares the prepared child's input, then runs strict prepared
closure replay. Rehashing edited output is insufficient. Extra files/directories
and symlinks are rejected. The full outer package moves without original source
paths, optional site packages, network calls or a writer tool. Consistent edits
to all originals/declarations can create a different internally valid package:
these pins are replay checks, not signatures or external truth certification.
