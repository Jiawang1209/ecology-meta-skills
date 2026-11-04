# Portable raw-format validation

`benchmarks/validate_tabular_attachments.py` reads pinned CSV/TSV/XLSX bytes with
the existing bounded format readers. It does not register repository files as
supplement 1.0, interpret scientific roles, calculate summaries or authenticate
HTTP history. All output remains `analysis_ready=false`, with primary typed
summary and H gates pending.

```sh
python3 benchmarks/validate_tabular_attachments.py --manifest /absolute/input/manifest.json --out /absolute/new-package
python3 benchmarks/validate_tabular_attachments.py --validate-bundle /absolute/moved-package
python3 benchmarks/validate_tabular_attachments.py --validate-bundle /absolute/moved-package --expected-sha256 TRUSTED_BUNDLE_SHA256
```

The Python API is `run_benchmark(manifest_path, out) -> summary_path` and
`validate_bundle(folder, expected_sha256=None) -> replay_result`. No network or
optional external dependency is used. Existing outputs, symlink paths, unknown
keys/versions, duplicate JSON keys/cases/targets, invalid limits and failed reads
are rejected. Use canonical filesystem paths on systems with `/tmp` or `/var`
symlink aliases. Input files are read-only; completed output is published only
after recomputation succeeds. Failures leave no published package.

The strict manifest 1.0 contains exactly:

- `manifest_version`: `"1.0"`; `scope`: `"raw_format"`.
- `evidence`: a list of exact file pins (`path`, `bytes`, lowercase `sha256`).
  Use safe, allowlisted receipts, source relationship evidence and sealed reader
  records only. Evidence is retained and byte-pinned, not interpreted as an
  independently authenticated provenance database. Never include private signed
  redirect ledgers, cookies or authorization headers.
- `cases`: nonempty list; each case has exactly `id`, `format`, `classification`,
  `source`, `reader_options`, `reader_limits`, `targets`, `paper_doi`,
  `scientific_role`. `id` uses ASCII letters, digits, underscore or hyphen;
  `format` is `csv`, `tsv` or `xlsx`; `classification` is `real_format` or
  `synthetic`. The classification and scientific role are input declarations,
  not facts established by the parser. A real-format case requires a paper DOI;
  a synthetic case may use null.

`source` has the same exact pin schema as evidence. Paths are relative to the
manifest directory and must name regular files without traversal or symlinks.
All options and limits must be explicit and match the reader contract. CSV/TSV
options are `encoding="utf-8-sig"` and the chosen single-character `delimiter`;
XLSX options are `encoding="utf-8"`, `formulas="preserve_only"`,
`external_relationships="record_only"`. Limits are the complete maps accepted
by `delimited_reader.reader_limits(..., snapshot=True)` or
`xlsx_reader.reader_limits(..., snapshot=True)`; there are no guessed defaults
in stored manifests. Backend implementations are fixed to delimited@1.0 or
xlsx@1.0, using the reading 1.1 locator contract.

Targets are exact `delimited_cell` locators (`kind`, positive integer `record`,
positive integer `physical_cell`) or `xlsx_cell` locators (`kind`, actual string
`sheet_id`, uppercase `cell`, `value_source`). XLSX value sources are
`stored_numeric`, `resolved_text`, `formula`, `cached_value` and the benchmark
inspection-only `absent`. An absent target requires an existing sheet and a
nonexistent physical cell; it never becomes a numerical candidate. Other
targets use the existing candidate locator resolver. A wrong physical location
or storage source fails validation. Target values, lexical forms, byte spans,
sheet names/parts and numerical eligibility are recomputed, never entered as
expected values. Absent-target and numeric-eligibility results do not establish
scientific roles or primary-summary semantics.

Each package contains normalized relative source/evidence pins, exact source
copies, full reader JSON, manifest, derived summary and a file inventory.
Replay reads only files inside the package. It recomputes full readings, target
resolution, counts, feature presence, sheet identities and summary from copied
bytes, then compares canonical JSON with type sensitivity (`true` is not `1`).
Changing an inventory hash to match a changed report does not bypass semantic
recomputation. The printed aggregate `bundle_sha256` covers the complete file
set including the inventory; retain it outside the package if authentication of
a particular frozen package is needed. A fully rewritten coherent package
cannot authenticate itself from editable hashes. `--expected-sha256` requires
an externally trusted aggregate pin and rejects changes against that anchor.

`real_csv_xlsx_format_workflow=passed` requires at least one declared real CSV
and one declared real XLSX, both successfully replayed. Synthetic features are
reported in their own cases. Absence of formulas, dates, merges, hidden cells or
quoted multiline records in real materials is not real coverage of those
features. Scientific accuracy, author-direct summary meaning, independence,
sample size and human reference validation remain pending.

The safe format package is explicitly not a self-contained strict B2 package.
An external strict chain can be validated separately in its original protected
location; that does not turn this format package into strict provenance, and
moving this package must never require access to that external location.
