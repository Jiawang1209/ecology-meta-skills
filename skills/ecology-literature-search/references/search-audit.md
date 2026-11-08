# Known-report recall and report/study identity

Use [search_audit.py](../scripts/search_audit.py) with Python 3, offline. Both commands create a **new directory**; an existing file, directory or symlink is refused. They do not change the capture, source evidence, screening register, or protocol. Local papers can be supplied to identity without inventing a search history. A missed known report is a search gap to inspect; it does not trigger broader searches or downloads. Identity doubts are recorded and do not automatically exclude a report.

```sh
python3 -B skills/ecology-literature-search/scripts/search_audit.py recall --input recall-input.json --out new-recall
python3 -B skills/ecology-literature-search/scripts/search_audit.py identity --input identity-input.json --out new-identity
```

## Recall input

Exactly these keys are accepted. Paths are relative to the input JSON file (absolute paths also work). `receipt_sha256` must be the lowercase SHA256 from a separately retained capture receipt: CSV/RIS `capture.json`, EPMC `search-run.json`. Obtain it when the capture is created; deriving a new hash from an untrusted package provides no independent assurance.

```json
{
  "captures": [
    {"adapter": "csv", "directory": "captures/export-1", "receipt_sha256": "REPLACE_WITH_64_LOWERCASE_HEX_CHARACTERS"}
  ],
  "known_reports": [
    {"report_id": "known-1", "doi": "10.1234/example", "title": "Declared known title"},
    {"report_id": "known-2", "doi": "", "title": "Title with no DOI"}
  ]
}
```

Adapters are `csv`, `ris` and `epmc`. The tool calls their existing current validation/replay APIs with the required external receipt. It rejects corrupt, unsealed/incomplete packages and any unexpected package entry. A sealed EPMC run can validly have `bounded`, `failed` or `anomalous` status; its actual status, termination reason, diagnostics, unconsumed responses, count limits, capture limitations and injected/live modes remain visible in `recall.json` under `captures`. Such a run is not called complete. Manual export coverage remains `manual_export_unknown`.

`known_reports` has unique declared `report_id` values. `doi` is an empty string or a single lexically valid DOI; `title` is a string. At least one must be nonempty. The exact input is retained. DOI matching uses the established normalizer (case folding and removal of a leading `doi:` or DOI resolver URL); DOI punctuation is preserved. This is an identifier match, not authentication of the title, paper or scientific eligibility.

Each report lists `identifier_matches`, `title_candidates` and `conflicts` separately. Title comparison uses collapsed whitespace, case folding, and removal of at most one terminal ASCII full stop (`.`), with trailing whitespace trimmed after that removal. Original title strings remain unchanged in results and copied sources. Internal punctuation and any additional terminal punctuation remain significant; no fuzzy matching or general punctuation stripping is performed. They never count as identifier matches. A matching title with two different nonempty normalized DOIs is a `title_doi_conflict`, outside the candidate list. A matching DOI with different nonempty normalized titles stays an identifier match and also carries a `doi_title_conflict`. With no such items the status is `not_matched`. Empty DOI stays a title candidate, without an automatic merge.

The summary denominator is `known_report_count`. `identifier_match_count` counts known report IDs with at least one identifier match; repeated occurrences across captures do not enlarge that denominator or count the report more than once. It is not a systematic-review recall estimate. Duplicate known report IDs are rejected; distinct IDs sharing a DOI remain separate declared reports and are not silently deduplicated.

## Identity input

```json
{
  "reports": [
    {
      "report_id": "report-1",
      "doi": "10.1234/example",
      "title": "Declared title",
      "study_links": [
        {
          "study_id": "study-1",
          "status": "confirmed",
          "reason": "AI/user declaration based on the cited methods",
          "evidence": [
            {"path": "papers/paper.pdf", "sha256": "REPLACE_WITH_64_LOWERCASE_HEX_CHARACTERS", "locator": "Methods, printed page 2", "quote": "Exact declared supporting passage"}
          ]
        }
      ]
    }
  ]
}
```

Only explicit `confirmed` and `possible` links are accepted. Every link needs a nonempty reason and at least one evidence file with a matching SHA256, a nonempty locator and a nonempty quote. The file is copied byte for byte. The tool verifies presence and bytes; it does **not** authenticate that the quote occurs at the locator, that the claim follows from it, or that two experiments are statistically independent. A `confirmed` link is a source-backed AI/user declaration and still requires appropriate scientific review.

A report may have several study IDs, and several reports may share a study ID. The `studies` list and `confirmed_study_id_count` contain only explicitly confirmed study IDs, not inferred experimental counts. `possible` links remain visible in reports/CSV and `possible_link_count`, without creating confirmed groups. An empty `study_links` list yields `unresolved`; it does not create a separate experiment. Repeating a report ID, or repeating a report/study pair with either the same or different status, is an error.

Same-DOI multiple reports and different-DOI reports sharing any declared study ID generate warnings and preserve the declarations. The tool also flags a report assigned to multiple confirmed study IDs for review. No DOI relation changes the explicit links. None of these warnings establishes an error in the scientific interpretation or automatically changes screening decisions.

## Output and portable evidence

Each command creates:

- `original-input.json`: an exact byte copy of the selected original input, including its original declared paths.
- `input.json`: a portable replay input with source paths rewritten relative to the new package.
- `recall.json`/`recall.csv` or `identity.json`/`identity.csv`: structured results and readable rows.
- `source-manifest.json`: SHA256/byte pins for copied sources and the original input.
- `captures/capture-NNN/` or `evidence/source-NNNNN.bin`: retained original source bytes. Evidence binary filenames do not imply a file format; locate their declared quote/locator through the result JSON.

Move the whole output directory together; run the command again using its `input.json` to revalidate from the copied sources. The original path strings in `original-input.json` are historical records, not replay dependencies. CSV text that starts with a spreadsheet formula marker after whitespace is prefixed with an apostrophe for viewing; exact text remains in JSON.

Inputs reject duplicate JSON keys, nonfinite numbers, unknown keys/adapters/statuses, invalid nonempty DOIs, missing evidence, symlinks in any selected path component, and nonregular files. Default hard limits: 4 MiB input, 16 captures, 96 MiB per capture, 256 MiB total copied source bytes, 10,000 reports, 10,000 total identity links/evidence references, 16 MiB per evidence file, 100 evidence files per link, 100,000 total report-occurrence match entries, 64 MiB per derived JSON/CSV output. These audit limits may reject an otherwise valid larger capture. A bounded capture directory preflight precedes existing validators. Validation and output errors use a clean `error:` diagnostic; a caught publication error cleans only the new output owned by that invocation. Abrupt process termination and filesystem durability are not covered by that cleanup guarantee.

Search and identity fields remain declared scientific metadata. Hash validity alone establishes neither research identity nor evidence sufficiency, independent study count, eligibility, fulltext access, or analysis readiness.
