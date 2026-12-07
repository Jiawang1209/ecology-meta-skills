# Portable runtime capabilities and value-only XLSX

Run the inventory from the repository or a relocated portable bundle:

```sh
python3 -B -S -m research_pipeline.doctor
python3 -B -S -m research_pipeline.doctor --json
python3 -B -S -m research_pipeline.doctor --rscript /usr/local/bin/Rscript --r-library /absolute/existing/project-library --json
```

Python 3.9 or newer is the baseline. The doctor runs bounded, shell-free version
probes and reads package metadata. It does not install dependencies, create a
library, write configuration, modify source materials, or run an analysis.
Each capability is `available`, `missing`, or `unknown`. A missing executable or
selected-library package is `missing`; a timeout, nonzero probe, incomplete
response, or unselected project library is `unknown`. Missing optional tools do
not make the inventory command fail.

The PDF text capability requires Poppler `pdftotext` and `pdfinfo`. Native PDF
page/table workflows use the POSIX Poppler `pdftohtml`, `pdftoppm`, and `pdfinfo`
tools. OCR requires a POSIX runtime, Poppler `pdftoppm`, and optional `tesseract`. Optional Pillow is reported with its
installed distribution version. Optional Node/artifact-tool configuration is a
runtime/package version inventory, not a workbook rendering test.

The R binary precedence is `--rscript`, then `ECOLOGY_META_RSCRIPT`, then the
intended `/usr/local/bin/Rscript` when present, then PATH lookup. A PATH-selected
Miniforge R cannot override an existing intended binary. Library precedence is
`--r-library`, then `ECOLOGY_META_R_LIBRARY`. With no selected project library,
package status remains unknown. With a selected library, the doctor invokes
`Rscript --vanilla` and queries `metafor` and `jsonlite` only from that library,
reporting actual package versions and resolved package paths. It does not fall
back to a different global R package library.

Host independent-reader dispatch stays unknown unless the host explicitly
declares it. `--independent-reader available` or `missing` records a declaration
with `tested: false`; this CLI cannot prove that the host can launch a fresh,
independent context. The report does not assess scientific readiness.

## Basic Excel export

```sh
python3 -B -S -m research_pipeline.excel_export export --selection SYNTHETIC_PILOT=/absolute/selection/manifest.json --out /new/package
python3 -B -S -m research_pipeline.excel_export validate /new/package
```

`--backend auto` selects the standard-library `basic` backend when no optional
renderer paths are configured. `basic` exports the existing eight evidence
views with Arial 10, the existing dark header, wrapped text, column widths,
frozen headers/identifiers, and native filters. It does not introduce a new
analysis or change retained source records. Native relative hyperlinks preserve
source/evidence files inside the package and remain valid when the complete
package moves. The saved workbook is independently inspected against the
source-bound projection for cell values, types, sheet relationships, formulas,
and link targets.

The basic workbook is value-only and unrendered. It contains no formulas and
makes no recalculation or native Excel verification claim. Saved calculation
properties use Automatic except for data tables, with iteration enabled at
100 iterations and a 0.001 maximum change. These stored preferences do not
mean that a calculation engine executed. Nulls, zero,
booleans, empty text, Unicode, whitespace, carriage returns, and formula-looking
source strings retain their distinct types/values. Literal OOXML escape tokens
remain literal. Integers beyond the existing 15-digit projection limit,
nonfinite numbers, subnormal floats outside native Excel's numeric range,
invalid XML text, and colliding sheet names reject without silent rounding.
Finite ordinary floats use Python's round-trip representation and exact XML
readback under the existing projection contract. The optional host import normalizes explicit empty inline strings to null;
saved XML checks still distinguish empty text from blank cells. Native Excel
display precision and a native application's reopen behavior have not been
established by this check. Exact source JSON remains retained separately.

`--backend basic` explicitly requests this backend, even when renderer
environment variables are present. Combining it with explicit `--node` or
`--modules` rejects contradictory configuration. `--previews` rejects on basic;
it cannot silently claim successful rendering.

For the optional artifact-tool backend:

```sh
python3 -B -S -m research_pipeline.excel_export export --selection PAPER=/absolute/selection/manifest.json --out /new/rendered-package --backend artifact --node /absolute/node --modules /absolute/node_modules --previews
```

`--node` / `--modules` override `ECOLOGY_XLSX_NODE` /
`ECOLOGY_XLSX_MODULES`. Any configured runtime paths cause `auto` to select
artifact-tool. Missing or invalid explicit runtime paths, a requested artifact
backend, or a renderer failure remain errors; they never silently fall back.
No global Node packages or installed dependencies are changed.

## Package compatibility and provenance

The scientific `projection.json` remains `excel-review-export@1` so retained
source checks remain stable. New package manifests use `excel-review-export@2`
and add strict `backend`, `value_only`, `rendered`, and `recalculated` fields.
Basic exports record `backend: basic`, `value_only: true`, `rendered: false`, and
`recalculated: false`. Artifact exports record its actual engine recalculation
step; `rendered` is true only when previews were requested and retained.
Artifact engine recalculation does not assert native Excel recalculation.
Unknown manifest keys, invalid flag types, or contradictory render flags reject.
Sealed legacy `excel-review-export@1` packages still validate under their
original key and raw XML string-readback contract. This preserves old byte/value
validation, including raw OOXML-looking tokens written by the old serializer;
it does not certify their native Excel display. New `@2` packages always use
strict one-pass OOXML string decoding and cannot opt into the old semantics.

The package closure still includes every retained selection, comparison,
non-Excel source material, source copy, and evidence link. Export/replay cannot
promote `human_reviewed`, `analysis_ready`, author statistics, or scientific
acceptance. A rendering QA performed later on a separate copy is separate
validation evidence; it does not rewrite the package's original provenance.
