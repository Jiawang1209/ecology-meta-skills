# Fresh source statistics replay (2026-12-09)

This stdlib replay recomputes agreement from three retained source captures, a frozen reading protocol, four original sealed AI readings, and an explicit physical-cell crosswalk. The public [source receipt](source-manifest.json) pins all 17 private files by exact basename, SHA256 and byte size. [latest-results.json](latest-results.json) is deterministic output, not an input or a scientific accuracy certificate. Private papers and full answer rows are not distributed by this receipt.

Run from any working directory, with the trusted checkout available:

```sh
python3 -B -S /path/to/meta-skills/benchmarks/fresh_statistics.py \
  --packet /private/fresh-sources > /tmp/replayed-results.json
cmp /tmp/replayed-results.json /path/to/meta-skills/benchmarks/fresh-statistics-20261209/latest-results.json
```

Move or copy the **whole packet unchanged**, preserving all receipt-listed basenames. Historical absolute paths remain in the sealed protocol/readings as provenance strings. The replay never opens those paths; it opens only receipt-listed bounded regular children of `--packet`, rejects symlinks and unsafe names, rehashes every input, validates protocol/source/role/crosswalk bindings, and imports only trusted checkout code. Unlisted supplied results or bundled scripts are ignored. It writes only stdout. A separately trusted API caller can use `replay(packet, receipt=trusted_receipt_dict)` for other receipts or synthetic testing; replacing the receipt changes the trust anchor. The CLI always uses this committed receipt.

The crosswalk was made from source lines and native value columns, including time, treatment, and year headers. It does not join on numeric values or row order. Every sealed row maps exactly once by source-local row index and literal locator; physical keys must be unique within each phase. Identical numbers in different cells remain different targets. Native column widths in the trusted receipt bound the permitted physical keys. Hashes authenticate consistency with these retained bytes, not the substantive correctness of manually assigned mappings or readings.

| Comparison against original reference | Reference targets | Matched | Reference-only targets | Raw reference-relative count |
| --- | ---: | ---: | ---: | ---: |
| Extractor | 92 | 72 | 20 | 20 |
| Reviewer | 92 | 72 | 20 | 22 |
| Adjudication | 92 | 72 | 20 | 20 |

The 20 reference-only rows are Proportion BC-C percentages, excluded by extractor/reviewer and the retained source-scope adjudication from total MBC scope. They stay in the **92-target original reference denominator**. The replay separately lists this source-scope disagreement; it does not rewrite the reference to improve a score. Raw counts count one missing/extra target plus one differing known field or assertion against an unknown field. This is a diagnostic count, not an accuracy score. Literal label differences (group, time, outcome, unit, n counting unit/scope) are separately reported and are not classified as scientific errors.

On the 72 matched targets, all readings agree on 72 raw centers and 70 reported numeric errors. Only 12 cells explicitly identify mean with SE or SD; 60 matched cells in PMC5931515 have unresolved central/error statistic identity. Null reference fields are excluded from known-reference agreement denominators, with unknown retention/assertions counted separately. Known-reference totals still include fields on unmatched reference targets. Final row counts are 60/4/8 by source. Thirty of the first source's expressions are alternate normalization expressions, not independent biological observations.

The reviewer's two inferred `n=1` values differ from reference/extractor nulls; the final adjudication rejects that inference. Literal agreement on the other reported `n` values does not certify analyzed or independent sample size. Design/replicate counts of 3 or 6, repeated months and averaging hierarchies need source-aware interpretation. E/R/final pairwise comparisons remain visible; no causal reviewer-effect claim is made.

Reference, extractor and reviewer were **parallel cold readings**, followed by adjudication. The independent AI reference was not sealed before extraction; this packet is not authenticated blind enrollment and has not passed the existing chronology-enforcing blind harness. The coordinator saw search snippets, report novelty was checked only against repository records, and family novelty is unverified. Roles and timestamps are declarations, not independent proof of isolation.

All three sources are **web-tool text captures**, with retained raw tool JSON. Original HTML/PDF downloads failed; pinned `access-failures.json` and `acquisition.json` preserve that limitation. Line completeness does not establish lossless extraction. There is no real scanned-table/OCR generalization result, human gold, effects/pooled inference, adoption decision, or scientific accuracy claim.

Synthetic software checks:

```sh
python3 -B -S tools/run_required_tests.py test_fresh_statistics
```
