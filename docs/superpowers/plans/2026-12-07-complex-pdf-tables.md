# Source-bound PDF table cells

Second item of the approved seven-part plan. Base main `ad9d02f`; separate branch `codex/skill-complex-tables`, then verified local integration without push.

## Design

Use original PDF page coordinates and retained text fragments, rather than flattened text, for explicitly selected table cells. A native Poppler route preserves font/geometry and source text. An explicit OCR route preserves rendered image, OCR tokens/confidence and the fact that its values are estimates. The controller authors a bounded recipe from the question and original page; scientists are not asked to write JSON. Header/group/time/unit/statistic/n correspondence is explicit and source-bound, not inferred from column order or template aliases. Unknown meanings remain unknown; no conversions, effects, source-role promotion or analysis readiness.

The real regression material is the previously exposed silver-maple article, official version1 PDF acquired from the current PMC Cloud service. Source SHA256 `9e64c69dbfeeb5d30362b2289578b76952231e6add59f97708b42fe453161628`; acquisition receipt and original rendered page7 are in ignored main `work/iteration-20261207/table-inputs/`. The flat reader joins SD1.8 and its superscript1 into1.81. Excluded annotations therefore require explicit fragment identity plus source-supported rationale/evidence; do not strip all small text or all trailing digits. Separate native zero-salt controls remain separate.

## Implementation and acceptance

- [x] Write failing tests for native coordinates/font fragments, unambiguous cell selection, explicit annotations, source-bound context, unresolved OCR tokens, tamper/overlap/invalid geometry and no-overwrite behavior.
- [x] Add a small stdlib coordinator in `research_pipeline/pdf_tables.py`, using installed Poppler/Tesseract only when requested. Bound source/pages/regions/process output/time; capture tool paths/bytes/versions and original source hashes. No global installs/configuration.
- [x] Preserve raw readings and candidate values separately from interpretations. Publish closed packages with immutable-by-policy outputs, explicit lineage and independently replayable retained inputs. Recomputing interpretations from frozen readings is distinct from rerunning external extraction tools.
- [x] Exercise actual PDF page7; source/visual check the full72 dry-mass mean/SD pairs against retained HTML source records. Keep any initial failures. Exercise OCR on an explicitly rasterized representation of the same page; this is format regression, not another published scan or new blind case. Unknowns/mismatches remain visible.
- [x] Add direct task routing for native Word summaries and PDF/OCR table cells, an operational guide and exact portable resources. Version reviewed extraction instruction pins without weakening historical authority.
- [x] Run meaningful targeted regressions, actual external tools, portable replay and independent SPEC/QUALITY review. Prepare the reviewed feature commit for the requested immediate local integration; retain the actual integration receipt externally.
