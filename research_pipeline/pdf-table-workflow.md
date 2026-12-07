# Source-bound PDF table cells

Use this route for a bounded set of cells in a PDF table whose physical page and
context you can inspect. It retains native Poppler fragments, font metadata,
geometry, original reader text, full page images and selected region crops. It
produces **unreviewed cell candidates**. It does not find tables automatically,
infer statistics from typography, convert units, calculate effects, or adopt data.

Run the delivered module from the bundle root (Python standard library only):

```sh
python3 -m research_pipeline.pdf_tables prepare paper.pdf --pages 7 --out pdf-reading
```

`inspect` is an alias of `prepare`. Physical pages are one-based PDF pages,
independent of printed page labels. Read `observations.json`, the full-page PNG
and raw XML together. Native fragment boxes use `[left, top, right, bottom]` in PDF
points, with the origin at the top left. `-zoom 1` preserves the native point
scale. Fragment IDs are local to the retained reader output. Never reuse an ID
from another source/version/page.

Use the installed `pdftohtml` and `pdftoppm`. The explicit OCR alternative uses
installed `pdftoppm` and `tesseract` without installing software:

```sh
python3 -m research_pipeline.pdf_tables prepare paper.pdf --pages 7 --route ocr --out ocr-reading
```

OCR words and boxes are **estimates** derived from a 144 DPI raster. TSV confidence
is recognition confidence, not scientific accuracy or statistical certainty. The
OCR route uses page segmentation mode 6; complex or scanned tables can remain
unreadable, merged or misrecognized. Inspect the retained PNG and raw TSV; report
these failures. Never silently correct OCR with native or external reference
values. Select fewer cells or keep unresolved numeric/statistical fields unknown.

## Explicit controller recipe

Write a JSON recipe with `regions` (headers, row labels, time sections and notes)
and `cells`. Each selection requires a unique safe `id`, `page`, point `box`, and
**all** intersecting `fragments` in original reader order. The box must contain
each selected fragment completely. A partial glyph, omitted annotation, borrowed
neighbor or overlapping cell selection is rejected. A fragment containing several
physical columns cannot be split using guessed character offsets: inspect a more
precise source or retain the ambiguity.

For example, after inspecting the actual IDs and coordinates:

```json
{
  "regions": [
    {"id":"header","page":7,"box":[420,119,517,130],"fragments":["p7-f11","p7-f12","p7-f13","p7-f14"]},
    {"id":"note","page":7,"box":[48,513,472,525],"fragments":["p7-f636","p7-f637","p7-f638","p7-f639","p7-f640","p7-f641","p7-f642","p7-f643","p7-f644","p7-f645","p7-f646"]}
  ],
  "cells": [
    {
      "id":"selected_cell","page":7,"box":[369,162,420,174],
      "fragments":["p7-f35","p7-f36","p7-f37","p7-f38"],
      "bindings":{"header":["header"],"unit":["header"],"statistic":["note"]},
      "supplied":{"statistic_identity":"SD","unit":"mg plant^-1","count_scope":null},
      "exclusions":[{
        "fragment":"p7-f38","context":"note",
        "context_quote":"Values in each column with the same number are not significantly different at",
        "reason":"The selected superscript is a column significance number described by this note; inspect its retained font, baseline and crop."
      }]
    }
  ]
}
```

These numbers are illustrative source-specific selections, not a template to
apply to other papers. Bind both levels of a multi-header, the specific row arm,
and its time section using additional explicit regions. Identical `0` dose labels
from different salts or times remain distinct physical arms. Alias templates
cannot merge them. Header exponents such as `plant^-1` remain context tokens.

The reader never strips small fonts or trailing digits. An annotation exclusion
must name one exact fragment, cite a separate actual context region, retain an
exact quote from that region, and explain the annotation role. This checks the
physical support and preserves the controller's interpretation for review; it
does not prove the interpretation semantically. If the note/geometry does not
support a clean distinction, leave the marker and numeric result unresolved.

`supplied.statistic_identity`, `unit` and `count_scope` default to JSON `null`.
A non-null label requires an explicit binding named `statistic`, `unit`, or
`count_scope`, respectively. This preserves a supplied interpretation separately
from parsed numeric tokens. Binding text alone does not prove that SD versus SE,
experimental unit, analysed n or scope has been correctly interpreted. Do not
promote an unqualified `n=4` to a count scope. Other controller context bindings
can retain arbitrary named context, but do not infer scientific identities.

## Extraction and validation

```sh
python3 -m research_pipeline.pdf_tables extract pdf-reading recipe.json --out pdf-cells
python3 -m research_pipeline.pdf_tables validate pdf-cells
python3 -m research_pipeline.pdf_tables validate pdf-cells --rerun-reader --expected-source-sha256 ORIGINAL_SHA256
```

The package retains `reading/source.pdf`, raw reader output/page rasters,
`reading/reading.json` with source hash and reader paths/hashes/versions,
`recipe.json`, `crops/`, derived `rows.json`, and closure inventories. Relocating
the entire package preserves replay. Tool paths describe the original observation;
ordinary retained replay does not require those tools to remain installed. Shared receipt validation requires the exact v1 fields, 1..12 unique positive integer physical pages, declared 144 DPI, lowercase SHA256 values and exact route-specific tool identities (native: pdftoppm/pdftohtml; OCR: pdftoppm/tesseract), each with an absolute path and nonempty recorded version. Empty or malformed receipts fail before any replay or tool resolution.

Validation reparses retained raw XML/TSV, checks reconstructed observations,
replays the explicit recipe, and compares derived rows. Editing `rows.json` and
refreshing a file checksum cannot fabricate a valid replay. `--rerun-reader`
separately verifies recorded installed tool identities and reruns the tools on
the retained PDF. A closure inventory is an internal consistency check, not a
digital signature: a completely replaced source/raw/recipe package requires an
externally trusted source hash and/or reader rerun. Neither validation mode
establishes source-study accuracy, extraction completeness, OCR truth or primary
adoption.

Basic `centre ± error` tokens can yield `parsed.centre` and `parsed.error` strings.
Other formats, joined OCR digits or unresolved significance marks stay
`parsed: null`. Original tokens, fragment text, boxes and exclusions are always
retained. The neutral centre and error tokens remain separate from their supplied statistic identity; an unknown or median centre is never renamed a mean.

Every output directory must be new and must not overlap a source, reading or
recipe input. Limits are 100 MiB source, 12 selected pages, 20,000 fragments per
page, 1,000 selected cells/context regions each, 32 MiB reader/JSON output and
90 seconds per reader process. Process execution currently requires POSIX (macOS/Linux); unsupported platforms fail explicitly. JSON serialization enforces the same byte limit before creating the final file and rejects nonfinite values. Tool stdout/stderr are drained with an active combined byte cap; overflow or deadline kills and reaps the process group. Tool/source errors are explicit; failed operations
retain `failure.json` and available source/reader evidence in their new directory.
No global configuration or formal dataset is changed. The engine is
[research_pipeline/pdf_tables.py](pdf_tables.py).
