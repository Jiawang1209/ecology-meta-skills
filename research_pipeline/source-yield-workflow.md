# Recovering raw values and legacy attachment figures

Use this optional complete-bundle workflow when supplied paper attachments contain raw spreadsheet observations or legacy Word figures. Keep original files/old outputs untouched and use a new directory. It supplements the existing source extraction/review, not author-reported statistics or scientific acceptance.

## Raw spreadsheet values

```sh
python3 -B -m research_pipeline.raw_summaries inspect /data/source.xlsx --out /results/raw-cells-001
python3 -B -m research_pipeline.raw_summaries summarize /data/recipe.json --out /results/derived-001
python3 -B -m research_pipeline.raw_summaries validate /results/derived-001/summary.json
```

First inspect actual sheet IDs, physical headers/row labels, stored cell types and reader warnings. Have the agent construct an explicit recipe from the actual research target and sources, not from old answers or a filename. The recipe version is `raw-summary-recipe@1`. It contains source_id/path/SHA256 source pins and groups with unique group_id, context, source_id, sheet_id, value_cells, binding_cells, value_role, evidence, independence and dependency_context. Source hashes and cell selectors are prepared by the agent, not hand-entered by the researcher.

Context declares study, treatment, time, outcome, original unit/normalization and scope (`target` or related information). Every selected row must have exact physical group/time bindings, and the selected value column must have an actual header binding. One numerical column per group prevents mixing SOC/TN or different enzymes. Sources/evidence establish the retained declarations, not automatic semantic approval. Do not invent a raw plot ID, change the metric to create a match, or silently assume dry/fresh mass normalization.

Minimal **synthetic** recipe shape (replace all identifiers, cells, labels and hash using actual inspection; this example is not paper evidence):

```json
{
  "schema_version": "raw-summary-recipe@1",
  "sources": [{"source_id": "raw", "path": "source.xlsx", "sha256": "REPLACE_WITH_ACTUAL_SHA256"}],
  "groups": [{
    "group_id": "example-soc-control",
    "context": {"study": "Example", "treatment": "Control", "time": "Harvest", "outcome": "SOC", "unit": "g/kg", "normalization": "not established", "scope": "target"},
    "source_id": "raw", "sheet_id": "1", "value_cells": ["C2", "C3"],
    "binding_cells": [
      {"role": "header", "cell": "C1", "text": "SOC"},
      {"role": "group", "cell": "A2", "text": "Control"},
      {"role": "time", "cell": "B2", "text": "Harvest"},
      {"role": "group", "cell": "A3", "text": "Control"},
      {"role": "time", "cell": "B3", "text": "Harvest"}
    ],
    "value_role": "raw_replicate",
    "evidence": [{"source_id": "raw", "locator": {"kind": "xlsx_cell", "sheet_id": "1", "cell": "C1"}, "quote": "SOC", "page": null}],
    "independence": {"mode": "unresolved", "rationale": "No row-to-plot identifiers", "evidence": []},
    "dependency_context": "Check repeated samples, blocks and shared controls in the paper."
  }]
}
```

Only original stored numeric lexemes are eligible. Formula/cache values, date, percent/scaled/custom formats and ambiguous row/column style inheritance are not evaluated or normalized. Ordinary General/0.00 numeric storage can be used without rounding, while original reader flags remain in the output. The old XLSX reader's eligibility is unchanged.

Descriptive mean and sample SD are **researcher-derived** values. `observation_count` counts selected raw rows, not independent plots. `conditional_se` is produced only under the explicit `assumed_independent_rows` assessment, with evidence and rationale; `analysed_n` remains null. With `unresolved` independence no SE is supplied. A singleton has no sample SD/SE. Unknown row pairing, blocks, repeated samples/shared controls and denominators must remain visible. These outputs never overwrite V1 author means/errors or convert generic PHOS into acid phosphatase.

The result retains original/rebased recipe, source copies, physical readings, exact raw memberships and derived values. Validate before moving or reviewing; move the whole result. Source/header/value changes invalidate it. Compare author and derived summaries separately. A source discrepancy, such as different SOC SE, stays open rather than being repaired by selecting a preferred number.

## Legacy Word attachments

```sh
python3 -B -m research_pipeline.legacy_assets recover /data/appendix.doc --out /results/appendix-001 --converter /absolute/soffice --timeout 60
python3 -B -m research_pipeline.legacy_assets validate /results/appendix-001/legacy.json
```

Read the recovery status, not just validation exit0: a valid retained backend-unavailable or failed-conversion report is still a material gap. Recovery itself returns nonzero on failure and keeps the source/logs. Static DOCX inspection uses the standard library. Actual office conversion requires an installed `soffice`; retained PDFs also require a current installed `pdfinfo` to verify their readability during recovery and replay. Missing dependencies remain explicit failures rather than successful recovery. No dependency is installed automatically.

Read the legacy-assets command help for the explicit installed converter route. No converter is bundled or installed. Original `.doc` is retained, and conversion must use a new disposable profile, copied source and bounded process. DOCX/PDF and recovered media are **derived assets**, with converter/command/options and source/output hashes. Converted PDF page numbers are not original Word pagination. Macro and link-update settings belong only to that disposable profile.

Media identity follows actual bytes: an `.wmf` filename may contain EMF. Read static recovered graphics alongside their captions and actual DOCX tables/body; embedded OLE programs are not executed. Missing/failed conversion or unsupported media remains a material gap, not evidence that the target was never measured. Validation of retained assets does not rerun a saved historical converter or certify rendering fidelity; inspect actual derived pages for the paper in question.

Recovering a graphic or table does not establish that it contains the requested outcome or group summaries. Check its actual axes, caption, rows and statistic role. Do not relabel PLFA, a model coefficient or a significance P value as a target concentration or mean. Record related content separately and preserve actual target gaps.

Keep missingness scoped: `not_reported` means not found in the stated inspected material, not proof of absence from every possible source. An unread embedded object is a separate package-access uncertainty; it does not establish that every missing target field is located inside that object. Use `not_accessible` for an actual unavailable source/scope, explain its connection to the target, and keep unresolved package contents in an issue without inventing their contents.

## Deliver and count actual gains

Report separately: original author raw numeric cells, new author group summaries, researcher-derived summaries (including their assumptions), separate figure estimates, overlaps with earlier data, related-only outcomes and unresolved fields. Count duplicate MBC columns/borrowed controls once. A newly readable attachment or a repeated estimate is not a new target observation.

Use the [review workflow](review-workflow.md) for human questions and the existing candidate/correction process when an actual supported source value changes. Do not inject calculated raw means/SD/conditional SE into author-direct fields. Neither AI source checks nor a matching calculation establishes human confirmation, study eligibility or analysis readiness.
