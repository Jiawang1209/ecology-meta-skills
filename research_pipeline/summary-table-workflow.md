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

## Opt-in context recipe v2

Existing `summary-table-recipe@1` recipes retain their original interpretation,
outputs and replay. Choose `schema_version: "summary-table-recipe@2"` explicitly
for the bounded checks below; packages retain `summary-tables@1` as their envelope
version and replay the retained recipe version. There is no automatic upgrade.

V2 keeps the same sources, table selection and physical geometry. Bindings for
`unit`, `centre_kind`, `error_kind`, `design_n`, `sampled_n` and `analysed_n` add
exactly one `scope` object with all four keys:

```json
{"outcome": ["Biomass"], "treatment": ["Control", "Treatment"],
 "time": ["Day 1", "Day 2"], "background": ["Soil A"]}
```

Each dimension is a nonempty list of exact source labels already bound in the
recipe, or explicit `null` when the selected context truly remains unknown.
Omitting a dimension is invalid. Every selected physical row/column must match
every dimension. Source quotes mentioning a known competing outcome, group,
time or background are refused even when the declared allowed list is broad.
Whole-label boundaries distinguish `Day 1` from `Day 10`. This is a finite
correspondence check, not a general interpretation of prose. The four dimension
bindings themselves must also match whole source labels. For native row/header
cells, the dimension `source_text` must equal the entire original cell label
(ignoring surrounding whitespace), including any annotations or compound label;
an excerpt cannot turn a composite cell into a simpler label. Thus `Day 1` cannot
be supported by native `Day 10`, `Day 1.5`, or `Day 1 (morning)` and then trusted
by a count scope. Document context and scope-mention checks treat decimal/dotted
numeric suffixes and contiguous ASCII hyphen identifiers as label continuations:
`Control-2` and `Biomass-C` do not mention `Control` and `Biomass`. Sentence-final
periods remain delimiters. More general label parsing is not supported.

For mean, `source_text` must be a whole lexical token `mean`, `means`, `average`
or `averages`. SD permits `SD`, `S.D.`, `standard deviation` or `standard deviations`;
SE permits `SE`, `SEM`, `S.E.`, `S.E.M.`, `standard error`, `standard errors`, and
the explicit phrase `standard error of mean` or `standard error of the mean`
(including plural `errors`; case insensitive). These are finite aliases,
including observed source spellings, without fuzzy abbreviation inference.
The selected source wording must occur exactly in the quote with token
boundaries. Numeric text cannot establish SD; median cannot establish mean.
Quotes containing both SD and SE (or both mean and median) are refused. `other`
and `unknown` remain attributed as such; no identity is inferred automatically.

V2 allows `evidence.quote` to be a continuous exact excerpt of its located
paragraph, cell or PDF line range, so the Agent can explicitly narrow a caption
to its applicable clause. Invented joins, ellipses and paraphrases do not match.
Keep the actual locator and explain applicability in `rationale`. Cross-table
unit evidence still requires the **entire native cell** to be the literal
`outcome (unit)` label; excerpting arbitrary prose cannot bypass that rule.
Units and their denominators preserve exact source wording and explicit physical
selection. V2 has no additional basis dimension or equivalence classifier: two
MBC assays per soil mass and per SOC mass must retain their distinct unit strings
and selections. Denominator equivalence beyond declared scope requires source
and semantic review.

V2 refuses an input `n` binding. Instead each of `design_n` (design count),
`sampled_n` (sampled count), and `analysed_n` (analysed count) may have its own
binding with `counting_unit` and the four-dimension `scope` above. Each value and
`source_text` must be the same original positive unsigned integer token, and the
counting-unit phrase must be a whole source token/phrase in that binding's exact
quote. A table-wide count may have an explicitly attributed multi-label scope;
this does not prove the scientific applicability of that scope. Competing labels
actually mentioned in a quote must be resolved by a narrower physical excerpt.
Counts remain attributed source counts, not certified independent replication.
`No replicates` does not supply an analysed count of 1.

JSON rows expose all three nullable count fields and `count_provenance`, keyed by
each present count field, retaining `binding_index`, `counting_unit`, `scope` and
exact `evidence`. The complete original bindings also replay with the package.
CSV adds the three count columns. Output `n`, `n_counting_unit`, and `n_cohort`
alias only `analysed_n` and its provenance; a design count of 6 never fills missing
analysed n. Missing counts each have a visible gap; missing design/sampled counts
do not prevent `source_bundle_complete` when the required ordinary context and
analysed count are supported. Repeated months/table rows never multiply any
count. No conversion or adoption occurs. Both
`analysis_ready` and `human_reviewed` remain false; source and semantic review
remain necessary to assess scientific correctness.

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
