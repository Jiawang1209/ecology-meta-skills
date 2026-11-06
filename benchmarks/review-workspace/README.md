# Review-workspace ten-paper regression

This is an exposed workflow regression over the ten frozen cases in [previous enrollment](../ten-paper-reliability/cases.json), not a new heldout extraction or a human reference set. `latest-results.json` contains only DOI/provenance hashes and engineering counts, no papers or scientific source values. Earlier first attempts and A03/A05 retests remain immutable.

## Reproduce with locally retained materials

1. Verify the canonical extraction and seal SHA for each case against latest-results.json. The prior campaign summary selects A03-r01/A05-r01 and the other eight first attempts; do not select outputs by a directory named final.
2. From the full current repository/bundle, run `python3 -B -m research_pipeline.review_workspace build EXTRACTION --out NEW_WORKSPACE` for each. Supply the exact registered original configs using repeated `--figure` for A01/A02/A03/A05; these need optional Pillow. Keep all sources and prepared images intact. An empty/no-reader route is not image regression.
3. Optional A03/B01 alternatives are explicitly prepared from already exposed conflicting source evidence, with original extraction/context/source pins. They are declared review claims, not an autonomous semantic discovery. Compare both alternatives and existing reported values; leave physical XLSX quote-reader limitations visible.
4. Import a complete returned CSV with all rows retained. The actual engineering run has one explicitly AI defer per eight cases and one AI correction proposal per A03/B01; no source selected or numeric change applied. Blank rows stay pending. Use no human declarations unless a researcher actually supplies them.
5. Validate each result with the current CLI, compare all observation fields/issues and supported graph outputs to the original, and verify original source/seal SHA unchanged. Copy an actual A05 result to a disposable location and validate using the relocated current bundle while denying reads from original sources/outputs and denying network via Python audit instrumentation. That guard is not an OS sandbox.
6. Independently re-read high-risk actual sources: A03 PDFp1/p4, B01 PDFp3 and actual XLSX Table1B3/C3, B03 S3DOCX caption/cells/note, B04 Table1 and adjacent enzyme paragraph, A05 Table3 and Fig6/7. Distinguish surfacing prior structured flags from discovering contradictions in raw text.

The exact controller script and retained failed/complete outputs are local ignored artifacts under `work/review-closure-20261107/`; its invocation is:

```sh
python3 -B work/review-closure-20261107/run_ten_review.py --repo /absolute/current-repo --campaign /absolute/ten-paper-hardening-20261107 --out /absolute/new-output
```

This local helper is not distributed as a paper-containing test fixture. The public commands and metadata above define the reproducible protocol when the scientific materials are available; automatic CI cannot claim a real-paper pass without them.

## Meaning of the result

746 canonical rows, 51 confirmed author mean records, 93 untyped centres and 16 separate graph means remain unchanged; 36 registered graph centres remain null. Of 3528 granular form rows, 2527 are reported-field transcription checks, 600 are no-direct-centre target slots, 74 preserve previous open issues. Repeated contexts create many rows; counts are not independent errors, successful statistics, required researcher clicks or measured minutes.

Other question codes include 93 central-identity,94 error-identity,102 unknown-analysis-n,15 unknown-unit,10 explicitly conflicting-field,10 declared-alternative-difference and3 unresolved-figure-config entries. A03's one printed-dose unit discrepancy repeats across eight target slots; B01 has two actual TN conflicts. A05's three configs cover36unknown centres. Duplicate representations are not extra scientific conflicts. No unknown role is promoted, no inaccessible material is called complete, and no synthetic researcher record enters the real-paper artifacts.

Authoritative complete results are the new per-case workspace/questions/returned CSV/result plus prior sealed original inputs. The summary JSON is navigation/counting only. Human eligibility/independence/statistical identity decisions remain pending.
