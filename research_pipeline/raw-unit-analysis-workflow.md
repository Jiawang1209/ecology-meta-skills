# Complete raw biological units to analysis inputs

This optional host workflow connects an explicitly selected, complete direct DOCX, XLSX or CSV record table to the existing analysis v2 interface. It adds no paper, organism, outcome, dose, arm-count, unit-name or n defaults. Existing XLSX raw summaries, old output bytes, analysis formulas and prepared-package validation stay unchanged.

Use it only after reviewing the experimental design and deciding what one physical row represents. A physical row, an analyst-generated ID or equal-looking values cannot establish biological independence. The adapter validates physical bindings and quote locations; the scientific interpretation and its applicability remain attributed decisions. An AI decision is retained as AI, and outputs always have `human_reviewed=false`.

A raw summary's `analysis_ready=true` means that its declared biological-unit adoption and complete-table contract passed. It does not certify a known measurement denominator, correct block covariance, scientific compatibility or a valid final model. Check those separately before preparation. For factorial tables, keep cultivar/background/time strata and control membership explicit; the direct bridge's one-control/all-other-groups route must not turn different strata into treatments against one control. Use supported explicit batch selections or retain descriptive results when the required design is unsupported. A caption and its figure may occur on different physical pages: inspect the actual original figure/axes for units and denominators, rather than declaring them absent after reading the caption or an adjacent blank page.

From the complete repository or portable bundle root:

```sh
python3 -B -m research_pipeline.raw_units summarize recipe.json --out NEW_RAW_DIR
python3 -B -m research_pipeline.raw_units validate NEW_RAW_DIR/summary.json
python3 -B -m research_pipeline.raw_units prepare NEW_RAW_DIR/summary.json analysis-spec.json --out NEW_ANALYSIS_DIR
python3 -B -m research_pipeline.raw_units validate NEW_ANALYSIS_DIR/manifest.json
```

All commands also work with `python3 -B -S -m ...`. Destinations must be new directories with existing parents; failures publish no partial result. Move the complete result directory for replay. Copy the complete delivery for the implementation; copying `raw_units.py` alone is insufficient. The analysis companions are loaded only from the delivery's `skills/ecology-meta-analysis/scripts` directory; a foreign already-loaded module is refused.

## Exact recipe shape

All keys shown below are required, with no extra keys. JSON duplicate keys and nonfinite constants are refused. No input contains expected derived means or SDs. `null` means unknown, never an invitation to fill a value.

```json
{
  "schema_version": "raw-unit-recipe@1",
  "sources": [{"source_id": "raw", "path": "records.docx", "sha256": "<64 lowercase hexadecimal characters>"}],
  "experiment": {"study_id": "experiment", "time": "source-supported sampling time", "depth": "source-supported depth or explicit not applicable", "normalization": "per biological unit"},
  "table": {
    "source_id": "raw", "table_id": "T1", "body_child_index": 2,
    "header_row": 1, "first_record_row": 2, "last_record_row": 8,
    "group_columns": [{"cell_index": 1, "header": "arm"}],
    "components": [
      {"component_id": "a", "cell_index": 2, "header": "part A mg", "unit": "mg", "normalization": "per biological unit"},
      {"component_id": "b", "cell_index": 3, "header": "part B mg", "unit": "mg", "normalization": "per biological unit"}
    ]
  },
  "members": [{"unit_id": "locator_row2", "row_index": 2, "group_id": "control", "group_values": ["control source token"]}],
  "groups": [{
    "group_id": "control", "label": "analysis label", "group_values": ["control source token"],
    "source_reported_design_n": null, "author_model_analysed_n": null,
    "author_reported_statistics": null
  }],
  "outcomes": [{"outcome_id": "total", "label": "total mass", "component_ids": ["a", "b"], "operation": "sum_components", "unit": "mg", "normalization": "per biological unit"}],
  "adoption": {
    "status": "source_supported_independent", "role": "primary",
    "basis": "Complete published biological records at the supported measurement level",
    "source_design": "Explain the design from source text",
    "counting_unit": "Name the independently replicated biological unit",
    "measurement_level": "Name the level of each raw measurement",
    "interpretation": "Explain row-to-unit and same-row component interpretation; identify generated locator IDs",
    "evidence": [{"source_id": "raw", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "exact source passage supporting the interpretation"}],
    "assumptions": ["Explicit applicability assumptions"], "risks": ["Known unresolved design details"],
    "known_invalid_replication": false,
    "decision_actor_type": "AI", "decision_actor": "Named analyst or system",
    "date": "2026-11-15", "version": "1"
  }
}
```

This is a shape illustration, not a runnable selection: supply every real member and every group. The roster must cover every physical record row exactly once; each group needs at least two members. Headers and group tokens match exact physical cell text without whitespace cleaning, filling merged labels or numeric deduplication. Analyst `unit_id` values are reference keys, explicitly marked `analyst_locator_not_author_unit_id`; canonical member identity is source SHA plus table/body and physical row. Distinct source IDs with identical SHA are refused.

The selected table has one header row followed by the entire record domain through its physical last row. It has a declared grid with 1–100 columns, no merged cells, grid omissions, nested tables, revisions or unresolved reader warnings. Other direct tables in the document are not automatically selected. Physical cell indices are accepted only when they equal unmerged grid columns. Group and component binding objects must have the exact schema of their containing list; a component-shaped binding in `group_columns` or a group-shaped binding in `components` is refused even when no outcome uses that column. Group/component columns are distinct, and every component header and each member's ordered group-column values are verified. All components belong to the same physical member row. Cross-table joins, row-order zipping, implicit omissions, unit conversion and inferred experimental blocks are unsupported.

`operation=single` requires exactly one component; `sum_components` requires at least two distinct components. Each named component must exist. Components selected for an outcome must have exactly its unit and normalization, and normalization must match the experiment. Values are narrow decimal tokens: optional sign, decimal mantissa and optional exponent, with no surrounding whitespace, thousand separators, intervals, missing markers or mixed text. Tokens are retained verbatim; exponent notation is allowed. Arithmetic uses the existing guarded Decimal `_statistics`: sum components within each member, then compute the mean and n−1 sample SD of those member values. SDs are never added. Different outcomes remain separate analyses, including a component outcome and a total from those same units.

`source_reported_design_n` is a positive integer or null. A nonnull design n must equal that group's complete observed member count; this bounded version refuses a mismatch. `author_model_analysed_n` is a positive integer or null, retained separately and never substituted into the raw-derived analysis. Leave it null unless the source establishes the author's actual model n. There is no requirement for author contact before a source-supported analysis decision.

Optional values occupy required nullable fields: `author_reported_statistics` is null or a list of exact `{outcome_id,mean,sd,evidence}` objects. Its mean/SD are decimal strings, SD is nonnegative, outcome IDs are distinct and registered, and evidence uses the shape below. These source-reported summaries remain separate from every derived mean/SD; they never override computations. Their scientific applicability is also an analyst declaration.

## Evidence and adoption

Evidence objects have exactly `source_id`, `locator`, `quote`. Every source ID must be retained and pinned. Physical locators are one of:

- `{kind:"docx_block",body_child_index:positive_integer}`: a direct body paragraph, with normalized quote matching within that physical paragraph.
- `{kind:"pdf_lines",physical_page:positive_integer,first_line:positive_integer,last_line:positive_integer}`: an existing physical page and consecutive line span of at most 40 lines, with normalized quote matching inside that span. This uses the existing bounded PDF reader and its installed backend.
- `{kind:"document",location:nonempty_text}`: a retained-source declaration whose text location is not mechanically replayed. It is labelled by its locator kind and cannot supply the positive evidence required for independent primary adoption.

`source_supported_independent` requires `role=primary`, nonempty physical evidence, nonempty design/counting-unit/measurement-level/basis/interpretation, and `known_invalid_replication=false`. All evidence references are checked at their declared physical locations. This is source-supported scientific interpretation, not automated semantic certification. Applicability, independence and statistical-level arguments must be reviewed alongside the literal matches, assumptions, risks and any counterevidence. The adapter does not decide independence by recognizing an organism or unit name.

`unresolved` requires `role=exclude`; `known_technical` additionally requires `known_invalid_replication=true`. These can be summarized with `analysis_adopted_n=null` but cannot enter this bridge, including its sensitivity mode. Known invalid replication is also excluded. Numerical n assumptions continue to use the old conditional/sensitivity workflow, not this source-supported route. Actor type is exactly `AI`, `analyst` or `human`; actor, date and version are nonempty attribution strings. Assumptions and risks are text lists (possibly empty), never implicit software defaults.

Sources may include other retained attachment formats for provenance; only referenced physical DOCX/PDF sources are parsed. Unreferenced attachments are copied and checked by SHA, not interpreted. The v1 raw data table requires DOCX; v2 uses the explicit native XLSX/CSV route described below. Existing PDF reader/backend metadata and options are retained in readings. PDF backend availability is required when replaying physical PDF evidence.

## Native tabular recipe v2

`raw-unit-recipe@2` uses the same required top-level keys, experiment, members, groups, outcomes and adoption schemas as v1. Only `table` changes. It has exactly the following common fields:

```json
{"format":"csv","source_id":"raw","table_id":"selected_records","reader_options":{"encoding":"utf-8-sig","delimiter":","},"header_row":1,"first_record_row":2,"last_record_row":8,"group_columns":[{"cell_index":1,"header":"arm"}],"components":[{"component_id":"a","cell_index":2,"header":"mass","unit":"mg","normalization":"per biological unit"}]}
```

This shape is illustrative; declare the actual complete record domain and every group/member. CSV requires both reader options explicitly: `encoding="utf-8-sig"` (strict UTF-8, optional BOM) and a valid single-character `delimiter`. The existing reader's quoted-field grammar is fixed; quotes, byte spans and physical line spans remain in readings. No encoding, delimiter, header or numeric type is guessed. Retained CSV source bytes use the existing source allowlist's `.bin` suffix; `table.format="csv"` controls replay and native `delimited_record`/`delimited_cell` locators remain unchanged.

For XLSX, set `format="xlsx"`, replace `reader_options` with exactly `{"encoding":"utf-8","formulas":"preserve_only","external_relationships":"record_only"}`, and add required `sheet_id` and `sheet_name` strings matching the native workbook. The recipe selects exactly one sheet; other workbook sheets remain in native readings but are not claimed as scientifically discovered or included. Warning-free reading is still required for the retained workbook. `table_id` is an analyst reference key; actual identity is the pinned source plus native sheet/row/cell coordinates. V2 has no `body_child_index`, never constructs a fictitious DOCX source, and retains the complete native reader result. XLSX members carry `source_format`, `sheet_id` and `sheet_name`; CSV members carry `source_format`. Their physical locators are `xlsx_row` or `delimited_record`, and component locators are native `xlsx_cell` or `delimited_cell`.

Both formats require one complete rectangular header-and-record domain starting at row/record 1, with contiguous columns and no blank, missing, duplicate or omitted roster records. Every header and group token must match its binding exactly. XLSX headers must be stored text. Group cells may be stored text or actual stored numeric cells passing the unchanged `_numeric` numeric-format guard, supporting explicit numeric group codes/doses. Numeric `group_values` remain strings and must match the exact native lexeme (`"1"`, `"1.00"`, and `"+1E+0"` are distinct bindings); no display conversion, numeric equivalence or group inference is applied. Selected components must be actual stored numeric cells passing the same unchanged protection. Formulas and caches are refused, including numerically plausible caches. Date, scaling, percent, unresolved/unknown numeric styles, merges, sparse rows/cells and unresolved reader warnings cannot enter this route. Stored numeric components reuse the existing `_numeric` guard; the stricter warning-free table gate currently permits ordinary built-in formats 0, 1 and 2, while custom formats with reader warnings remain unsupported. CSV components must be narrow decimal strings exactly as in v1, while arbitrary text remains text and is protected on CSV export. Source rows do not establish independence or supply biological n by themselves.

Physical methods evidence can remain a separate DOCX paragraph or PDF line span. Native table cells also support physical evidence with exact locator shapes: `{kind:"xlsx_cell",sheet_id:"42",cell:"A1",value_source:"resolved_text"}` (all fields must match the reader locator) or `{kind:"delimited_cell",record:1,physical_cell:1}`. Quotes are checked within that actual cell; formulas/caches cannot support evidence. A matching quote certifies only its physical presence. The scientific claim connecting records to independent units must still be explicit and attributed. Author statistics, unresolved/technical exclusions, all four n fields, same-unit component sums and per-outcome analysis selection retain v1 semantics.

Summary/bridge manifest versions and CLI APIs stay unchanged: recipe version selects the replay route. V2 derivation evidence carries `source_format`, exact native member/component locators and the existing outcome/group/column/row fields, without a DOCX body index. The unchanged analysis engine supplies each ROM/MD full covariance matrix. Source retention, exact closure and byte replay include native readings, raw tokens, scientific decisions and bridge input; rehashing changed output cannot bypass recomputation. Existing DOCX v1 output and legacy raw-summary behavior remain unchanged.

## Analysis bridge and counts

The analysis spec has exactly:

```json
{"schema_version":"raw-unit-analysis-spec@1","outcome_id":"total","measure":"ROM","kind":"primary","question":"Prespecified scientific question","control_group_id":"control","treatment_group_ids":["treatment1","treatment2"],"rationale":"Prespecified complete arm selection and shared-control justification"}
```

`measure` is `ROM` or `MD`; `kind` is `primary` or `sensitivity`. The control is one registered canonical group; treatments are distinct and cover every other registered group exactly once. Each group retains its canonical raw member roster. Study, time and depth come from the single recipe experiment. The bridge creates no new studies, cloned controls or inferred blocks. Each outcome/measure gets its own result directory and covariance matrix. One experiment provides descriptive comparisons and V; the workflow does not create a cross-study pooled estimate.

Each output summary separates:

| Field | Meaning |
| --- | --- |
| `source_reported_design_n` | Source design count, or unknown null |
| `observed_member_count` | Complete unique physical member count |
| `analysis_adopted_n` | Source-supported biological member count, or null for excluded/unresolved records |
| `author_model_analysed_n` | Author's actual model n if established, otherwise null |

The existing v2 interface receives `n.status=reported`, `biological_n=analysis_adopted_n`, `adopted_n=null`, and `report_n=source_reported_design_n`. Here `reported` represents a source-supported complete biological count, not an assumed numerical n. It does **not** mean the author reported these derived group means/SDs or that the author's actual fitted-model n is known. The explicit n basis, raw adoption and four output counts retain that distinction.

V2 mean/error/n evidence contains a serialized `raw_unit_derivation` locator: original source table/body/header, exact arm-member rows, selected component columns, outcome/group keys and `derived_artifact=../raw/derived.json` relative to the prepared child. Its quote begins `Derivation note, not author quotation:`. Literal original tokens and cell element paths remain in raw readings and members. Adoption evidence retains actual source quotations. The comparison identifies `source_supported_raw_unit_derived` and lists same-unit operation, sample SD and Decimal-to-float conversion. Source scientific attribution remains in `raw/recipe.json` and `raw/derived.json`, including actor/date/version.

The bridge projects group display labels, outcome labels, unit display text and scenario rationale through CSV text protection before passing them to the unchanged engine. This covers arbitrary text reaching `effects.csv` and the `decisions.csv` reason field, including leading `=`, `+`, `-`, `@`, tab, CR or LF. Native group/outcome/unit strings stay unchanged in raw recipe/derived JSON; the original analysis spec retains its original rationale. Question/comparison/arm units and outcome labels use one consistent display projection. Only when a display value changes does the transformation list add `CSV-safe analysis display labels; source labels retained`. Ordinary display text, numeric fields, biological n and canonical shared-control objects retain their existing behavior. For CSV/display text, every leading or embedded CR, LF and tab becomes a visible literal `\r`, `\n` or `\t` respectively, so the LF-terminated legacy writer cannot split records at an unquoted CR. Formula protection is applied to that display string, with an apostrophe also retained for originally leading controls. Native recipe/derived JSON and original-spec text remain verbatim. The adapter performs this bounded display projection locally without changing old-engine or shared-helper behavior.

The unchanged engine calculates ROM `ln(mt/mc)` with diagonal `st²/(nt mt²)+sc²/(nc mc²)` and shared-control off-diagonal `sc²/(nc mc²)`; MD uses `mt−mc`, diagonal `st²/nt+sc²/nc` and off-diagonal `sc²/nc`. ROM requires positive means. V remains the existing uncorrected large-sample approximation with positive-definiteness checks; the bridge neither repairs V nor divides the shared control's n among contrasts. Decimal strings convert to finite binary floats only at this boundary. Overflow, nonzero underflow and subnormal values are refused; ordinary binary rounding is explicitly retained as a transformation.

## Replay package and bounds

CSV mean/SD, counts, physical row indices and raw numeric tokens retain their validated numeric strings, including leading minus or plus signs and exponent notation. Arbitrary text columns retain spreadsheet formula protection; text labels beginning with `=`, `+`, `-`, `@`, tab, CR or LF are protected, and leading or embedded tab/CR/LF controls are displayed as literal `\t`/`\r`/`\n` strings. Numeric-column validation is repeated before serialization, so a formula string cannot bypass that protection by occupying a numeric field.

A raw package contains exactly `summary.json`, `recipe.original.json`, rebased `recipe.json`, `sources/`, `readings.json`, `derived.json`, `derived.csv`, `raw-values.csv` and `review.md`. It retains original recipe bytes and exact source bytes; the rebased recipe changes only source paths. Validation checks the exact closure and pins, parses retained sources again, rechecks bindings and evidence, and recomputes **every** derived JSON, CSV and review file byte. Rehashing a modified artifact cannot pass replay.

An analysis package contains exactly `manifest.json`, `analysis-spec.json`, `input.json`, the complete `raw/` package and the original engine's strict `prepared/` package. It replays raw sources, regenerates analysis input and requires byte identity with both outer and prepared inputs, then calls unchanged `validate_prepared`. The prepared child retains its original exact file closure; raw sidecars are outside it. Move the whole outer directory to preserve the chain. Direct old-engine validation of the prepared child alone certifies its existing input/effect closure, not the raw source chain.

Limits: each JSON/source file 32 MiB, all sources 128 MiB, 1–100 sources, 1–1000 groups, 2–10000 total members, 1–16 group columns, 1–16 components and 1–32 outcomes. Each group has at least two members. Text-list sizes are bounded at 1000 entries; evidence lists at 1000; numeric tokens have at most 1100 characters, 1000 significant digits and adjusted exponent magnitude 1000. Positive coordinates/counts are bounded at 10000. Portable IDs use `[A-Za-z0-9][A-Za-z0-9_-]{0,79}`; source IDs are also unique case-insensitively. Registered source hashes cannot alias. Symlinks and unexpected files/directories are rejected. Existing reader ZIP/XML/PDF resource limits also apply.

Pins and replay prove local internal consistency and explainable transformations. They cannot authenticate an attacker replacing all original bytes, recipe declarations and pins together, nor certify biological independence or scientific source applicability by computation. Scientific review must assess the retained design evidence and interpretation.
