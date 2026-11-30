# Native Word summary tables

Use this optional complete-bundle route for original Word tables with multi-row
headers, native merged grouping cells and combined centre/error values. Start
with the research question and a readable research table; the Agent prepares the
recipe. Users do not write JSON. Existing typed candidates and raw experimental
unit summaries keep their own contracts.

```sh
python3 -B -S -m research_pipeline.summary_tables inspect /data/supplement.docx --out /results/inspection-001
python3 -B -S -m research_pipeline.summary_tables extract /data/recipe.json --out /results/statistics-001
python3 -B -S -m research_pipeline.summary_tables validate /results/statistics-001/package.json
```

Outputs must be new directories. Keep the whole package when moving it. Its
source copies, original/rebased recipe, physical readings, rows and audit replay
together; a CSV alone is not an Excel workbook or a complete source package.

## Agent-authored recipe

The recipe has exactly `schema_version: "summary-table-recipe@1"`, `sources`,
`table`, and `bindings`. Each source has `source_id`, `path`, `sha256`. Use
inspected actual source bytes; retained filenames preserve `.docx` or `.pdf`.
PDFs are optional context evidence, not table extraction in this route.

`table` has `source_id`, actual `table_id`, `header_rows`, `data_rows`, and
`value_columns`. Rows and columns are explicit positive integer lists.
`value_columns` are native grid columns, not positions in a flattened text row;
the inspection's `grid_column_start` and `grid_span` establish that distinction.
Declare the complete continuous header band and every requested data row/column.
Selected nonblank header cells need bindings so an intervening label cannot be
silently skipped. Inspect neighbouring columns and captions before selecting a
region; selecting a region does not establish whole-paper completeness.

Each binding has exactly:

- `field`, `value`, finite selected `rows` and `columns`;
- `kind`: `header`, `row`, or `document`;
- `source_text`, `evidence: {source_id, locator, quote}`, and `rationale`.

Fields are `outcome`, `treatment`, `time`, `unit`, optional `background`,
`centre_kind`, `error_kind`, and optional `n`. Context values preserve literal
source text. Identity declarations are attributed interpretations: centre is
`mean`, `other`, or `unknown`; error is `SD`, `SE`, `other`, or `unknown`.
Use the corresponding source wording as `source_text`, without a universal
translation or a paper-specific keyword classifier. Exact matching proves
physical support, not the truth of the scientific interpretation.

Copy native cell locators (`part`, `element_path`) directly from the inspection.
Headers must belong to the selected table/header band and physically span the
value column. Row labels must be on that row or connected through the original
continuous vertical merge chain. An arbitrary blank never inherits a group.
Conflicting applicable bindings are rejected.

One narrow exception permits a `document` unit binding from a readable native
cell in another table of the same DOCX: its full label must be the current literal
`outcome (unit)` (with whitespace and supported footnote markers retained), not
arbitrary prose containing those words. Retain its actual unit and explain
the correspondence. This does not permit cross-table treatment, n, time or
statistic identity inheritance. An unclear equivalence stays unknown.

Document evidence uses `{kind: "docx_block", body_child_index: ...}` or
`{kind: "pdf_lines", physical_page: ..., first_line: ..., last_line: ...}`.
Quotes must match the retained physical paragraph/lines; `source_text` must occur
in that quote. Declare the finite target rows/columns and explain applicability.
Optional PDF context is restricted to unit/time/n and needs installed Poppler.
Never borrow a neighbouring assay's unit or another cohort's count because its
number matches. An unresolved application stays unknown.

An `n` binding additionally has `counting_unit` and
`cohort: {treatment, time, background}` matching the selected row context.
Use the original positive integer token and explain its counting unit; omit the
binding if applicability is uncertain. The counting-unit phrase must occur in
that exact source quote; separate bare n/count-unit cells are not joined by this
increment. Quotes containing known competing cohort labels need a separate
unambiguous proof; a multi-cohort paragraph cannot assign one group's n to another.
Source n is not analyst-adopted n, and
numbers of rows, genotypes, wells or observations are not inferred biological n.

## Readings and review

The adapter parses complete signed decimal/scientific `centre ± error` or
`centre +/- error` tokens. It preserves both lexical numbers; negative errors,
unexplained suffixes, percentages or mixed tokens are not salvaged by stripping
characters. Every selected cell remains a row, with a readable gap if parsing or
context is unresolved. A model coefficient can have an error too: its centre
identity remains `other`, not a group mean.

Centre identity and error identity need separate scoped evidence. A readable
number pair does not establish mean/SD, and unknown n or units remain null.
Audit counts distinguish parsed pairs, explicitly identified mean/error pairs
and complete source bundles. `source_bundle_complete` is a conservative
mechanical correspondence result; it does not establish biological independence,
eligible primary effects or appropriate covariance. `analysis_ready` and
`human_reviewed` remain false. No SE-to-SD conversion or statistical analysis is
performed here.

Retain source warnings and partial scope. Unread drawings outside a selected
table can coexist with usable table text; unread/nested/ambiguous structures in
the selected table cannot be flattened away. Scan-only tables, arbitrary PDF
table geometry, XLSX merges and OCR are outside this increment.

Seal independent source-only readings before comparing them with adapter output.
Review value, indicator, native unit, treatment, time/background, error identity
and counting level separately. Preserve disagreements and prior results. Use
existing host spreadsheet tools to deliver the research workbook first, with
native source links and visible gaps; do not add another generic exporter.
