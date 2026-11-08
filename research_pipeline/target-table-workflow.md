# Explicit target table correspondence

Use a V1 extraction plus an explicit plan to create a separate, portable table package. This is a projection of already recorded source claims, not extraction, imputation, unit conversion, effect-size calculation, or scientific validation. `analysis_ready` always remains `false`; originals are never modified.

```sh
python3 -B -m research_pipeline.target_table build --dataset extraction.json --plan target-plan.json --out new-target-package
python3 -B -m research_pipeline.target_table validate new-target-package
```

The output directory must not exist. Invalid plans and invalid/source-damaged V1 records fail before publication. V1 validation is reused with `check_files=True`; warnings remain visible. Missing mappings and incompatible cells are successful blank cells, with explanations, rather than package errors.

## Freeze identities before dispatch

The controller assigns shared `study_id`, `comparison_id`, `group_id` and `timepoint_id` codes to the agreed source scope and gives the same codes to both source-only readers. The five-key V1 `protocol.coverage` does not carry `comparison_id`; include that code in the separate task brief rather than inventing a sixth coverage key. Codes express the declared scope, not proof of an independent study. Different arbitrary comparison codes can trigger metadata conflicts even when the source readings agree.

If this was missed, preserve both first drafts and the original conflict report. Verify the actual contrast from the originals and document an explicit project correspondence/selection; do not rewrite the first seals or count the naming difference as a numeric transcription error. Keep the exact helper submission limited to `role`, `actor`, `source_only`, `extraction_path`, `figures`; put counts in a separate report. A controller may bind those fields to a verified sealed extraction in a new submission, recording the original hash and discarded extra metadata, without altering scientific values or claiming a new independent reading.

## Plan

```json
{
  "rows": [{
    "row_id": "R1", "label": "Control, final timepoint",
    "study_id": "E1", "comparison_id": "C1", "group_id": "control",
    "timepoint_id": "final", "summary_level": "marginal"
  }],
  "columns": [{
    "column_id": "M", "label": "Reported mean",
    "outcome": "Microbial biomass carbon", "statistic": "mean",
    "unit": "mg C kg-1 dry soil"
  }],
  "mappings": [{"row_id": "R1", "column_id": "M", "observation_id": "O1"}]
}
```

Keys and types are strict. A column may use `"unit": null` when its target unit is unresolved: keep the column, render its CSV unit cell blank, and leave every target cell blank with `target_unit_unknown`; raw reported values remain available. Other unit values must be nonempty text. Rows and columns keep their requested order, including empty rows and columns. IDs must be unique; duplicate cell mappings and unknown mapping IDs fail. The same observation may explicitly supply different statistics or explicitly repeated rows; this does not imply independent replicates. `row_id` and `label` are reserved column IDs. Limits are 2,000 rows, 100 columns, 10,000 cells/mappings, 4,000 characters per plan string, and 100 unit aliases per column. Dataset collections have a 10,000-record limit; each retained candidate field is limited to 16 KiB. Input JSON files have the existing 32 MiB review IO limit. Every serialized package JSON and CSV file also has a 32 MiB limit; repeated evidence can exceed this even when the plan is within row/cell limits. Oversized builds fail before publication and remove their staged files. Copied source originals are not subject to this JSON/CSV limit. Duplicate JSON keys and nonfinite JSON constants fail.

Each mapped cell must match all four IDs. The observation must have a reported, evidence-backed `fields.group_summary_level` exactly equal to the requested `summary_level`, and a reported, evidence-backed outcome exactly equal to the configured outcome. A marginal group cannot fill a joint group. Matching structure does not establish that the scientific interpretation is correct. Within a displayed row and configured outcome, otherwise fillable statistics must select one observation ID. Multiple IDs blank that whole fillable set with `statistic_set_mismatch`, preserving all raw candidates/evidence; a cell already rejected for units or unknown role does not contaminate a coherent remaining set. Different outcomes/rows are checked separately. Different evidence source files inside one observation are allowed: a methods n and table mean may belong together after source review. A single ID is a structural condition, not proof of the same scientific cohort. Old legal packages replay unchanged; an old mixed-ID package is rejected without modification.

`statistic` is one of `mean`, `sd`, `se`, `median`, `central_statistic`, `analysed_n`. The exact field must be reported, evidence-backed and a finite JSON number. SE never fills SD. An unknown central value never fills mean or median. A requested `central_statistic` additionally needs reported, evidence-backed `central_statistic_type` equal to `mean` or `median`; unknown type stays blank while the raw value is retained. `analysed_n` needs its own positive integral value, `count_unit` and `scope`; its known target display unit must be `n`, with no aliases (`null` retains an unresolved blank count column). The underlying outcome concentration unit is not compared to the count display unit. `source_unit` retains the counting unit and `count_scope` retains the source count scope. Legacy `n`, `design_n` and `sampled_n` never substitute for it. Count scope and counting unit remain in raw candidate records for review; the plan does not establish scope equivalence or scientific independence.

An **analyst-adopted conditional n** belongs to a separate clearly labelled research presentation/decision note in the same primary workbook; see [conditional analyst adoption](source-yield-workflow.md#conditional-analyst-adoption). This strict V1 projection accepts only source-backed `analysed_n` as defined above. Keep unknown source n blank; never insert an adopted count into V1 reported/target fields, add plan keys/statistic choices, or set acceptance flags to make the tool populate it. Optional author correspondence does not change that boundary.

## Units

For statistics other than `analysed_n`, `fields.unit` must be reported, evidence-backed and exactly equal to the column unit. There is no inferred unit equivalence or conversion. For source-checked spelling differences only, a column may include:

```json
"unit_aliases": [{
  "source_unit": "g kg−1",
  "reason": "Source checked: identical mass and denominator basis; spelling only."
}]
```

This is an explicit declaration by the plan author; the software cannot prove dimensional or denominator equivalence. It must never be used to change a scale, analyte, dry/wet basis, or denominator. No factors are accepted. For example, `g SOC/g soil` cannot fill `g/kg` without a scientifically justified conversion, which this tool does not implement. Cells retain `source_unit`, `target_unit`, `unit_alias_reason`, and unchanged raw source values. Unconfigured mismatches remain blank. The main table's unit line uses requested units.

## Output and replay

- `table.csv`: `row_id`, `label`, then requested column labels; second line contains units. Duplicate labels remain separate ordered columns. Column IDs and full identities are retained in JSON and evidence. CSV strings have formula-prefix protection; JSON preserves their original values.
- `table.json`: ordered rows, columns and numeric/null matrix, every cell's disposition, separate raw candidate fields, source links, evidence, warnings and limitations. Summary counts mapped, populated and blank cells only.
- `gaps.csv`: one row per blank cell, with reason, raw candidate fields (including unavailable alternative statistics), original-source links and evidence. Missing mappings remain visible.
- `evidence.csv`: source/evidence details for every target cell, including accepted cells.
- `input/plan.json`, `input/dataset.json`, `input/sources/`: copied plan and complete V1 with only source paths rewritten to local relative paths; copied source bytes are checked against registered SHA-256. All source fields and scientific identities remain unchanged.
- `manifest.json`: hashes and sizes of all package files, with `analysis_ready: false`.

Links in table/gaps/evidence are relative to the package root; V1 source paths are relative to `input/dataset.json`. Move the entire directory together. `validate` checks file pins, local source paths, V1 source integrity and recomputes JSON plus all three CSV outputs against the saved dataset and plan. This detects outputs altered independently of inputs, including re-pinned output values. It is not a signature, provenance authority, or protection against coherently replacing both inputs and outputs. It is read-only and needs neither original input paths nor network access.

No Excel workbook is generated here. The existing spreadsheet delivery workflow can use the validated JSON matrix while keeping blanks and source values separate.

## Complete coverage and unresolved mappings

When expanding a previous partial run, return to the agreed outcome dictionary and original materials. An old two-outcome table is not the remaining-outcome inventory. Record each requested outcome's actual groups, inspected text/tables/figures/attachments, source value class and remaining gap; distinguish outside-the-run coverage, absent author summaries, raw observations, figure estimates and unavailable material. A baseline site measurement does not fill every treatment/harvest row.

Keep source facts separate from project mapping decisions. A known generic phosphatase name, substrate, EC or unit stays available even if its mapping to a requested acid/alkaline column is unresolved. A source-native N-mass concentration does not silently become ion-mass concentration. Compare enzyme name, substrate/assay and EC separately; an obsolete code, contradictory target definition and genuine assay mismatch require different explanations. Preserve source declarations and external classification evidence separately; do not rewrite the paper to match a template.

An Agent's claim that a source matches the user's template is a project mapping decision, not an author-reported field. Keep such claims in the project plan or a labelled mapping note with actor, reason and source evidence. If a reader mixed them into reported fields, retain that sealed draft and quarantine those assertions in a separate new presentation draft; preserve every source value and record the change. A matching EC quote alone cannot prove that the authors endorsed the user's target definition.

Choose a coherent numerical source per displayed group/outcome. Keep author means/SE, graph means/visible-endpoint SE estimates, and raw-row descriptive mean/sample SD separate. Do not attach a graph's n to raw rows, mix raw SD with a different author mean, replace unknown figure statistics with raw roles, or repair cross-source season conflicts by swapping labels. Count same-source duplicate columns and historical values only once. Report newly found data separately from old values first displayed in the main table, and disclose which values remain unsuitable for statistical synthesis.
