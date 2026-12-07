# Portable runtime capability checks and basic XLSX

Third approved improvement. Base main `44a3b20`; branch `codex/skill-portable-runtime`. Complete checks and integrate locally without push.

## Design

Add a read-only capability doctor rather than installing dependencies or changing agent/global configuration. Record actual Python/reader/R paths and versions, optional image/OCR/Node tools, selected project R library and nullable host independent-reader capability. Missing optional features produce capability-specific reasons and supported fallback paths, not fabricated readiness.

Add a standard-library value-only XLSX backend for the existing source-bound Excel projection. This fallback was explicitly approved in the prior recommendation; external artifact-tool remains the explicit optional authoring/rendering backend. Preserve typed values, nulls, all source/evidence links, immutable scientific inputs and saved-workbook validation. Use the existing workbook style/layout. Do not introduce formulas, author statistics, human review or analysis readiness. Emit honest backend/visual-verification provenance and retain old export-package validation.

## Implementation and acceptance

- [x] Write failing tests for doctor missing/available tool boundaries, truthful host/R-library unknowns, bounded subprocesses, no filesystem mutation and nonzero optional capability reporting.
- [x] Implement `research_pipeline/doctor.py` with CLI text/JSON and a capability report; prefer explicit R environment/argument and intended `/usr/local/bin/Rscript`, no implicit global install.
- [x] Write failing value-only XLSX tests covering numbers, booleans, null/empty/text, Unicode, formula-looking strings, numeric precision, sheet identity, native relationships and source links.
- [x] Implement `research_pipeline/basic_xlsx.py`; integrate explicit/default backend selection with `excel_export.py`, preserve explicit bad-renderer failure and compatibility with old sealed exports. Basic output never claims external rendering/recalculation.
- [x] Add exact portable resources and moved no-site/no-Node checks. Ordinary basic export/replay must work without optional host tools.
- [x] Save/read back and independently render an actual basic workbook through the available optional host renderer; inspect all tabs and actual values/links. Rendering/native-Excel limitations remain separate.
- [x] Run appropriate tests and independent SPEC then QUALITY; fix findings and prepare the reviewed branch for requested local integration. Retain the actual observed main receipt separately.
