# Review methods assurance

Use this optional offline layer after an existing `run_contract.evaluate` run,
including an incomplete local corpus or pilot. It closes retained evidence and
replays bounded accounting, search coverage, screening, identity, question-specific
appraisals and optional scientific qualification separately. An Agent can produce
the decisions JSON; researchers need not author JSON or approve every decision.

```sh
python3 -B -S -m research_pipeline.review_methods assess evaluated-run decisions.json --out new-methods-package
python3 -B -S -m research_pipeline.review_methods validate new-methods-package/manifest.json --expected-sha256 EXTERNAL_MANIFEST_SHA256
```

`assess(evaluated_run_directory, decisions_path, new_out)` returns the new manifest
path. `validate(manifest, expected_sha256=None)` returns a freshly derived report.
Existing output is refused. The package retains `run/`, `decisions.json`, optional
`screening/`, a normalized trusted-rebuilt `identity/`, `qualifications/`, literal
`sources/`, `report.json`, `methods.md`, and `manifest.json`. Move the entire package
and use current trusted repository or portable-bundle code from an unrelated cwd.
No code inside evidence is loaded. Keep an external manifest hash for byte-change
checks; hashes cannot authenticate declarations or defeat coordinated repinning.

## Decisions

The exact top-level object has `schema_version: "review-methods-decisions/1"`,
`actor: {id, kind: "ai"|"human"}`, `run_manifest_sha256`, and these fields. All
listed fields are required; optional references use JSON null, arrays may be empty.
Paths resolve relative to the original decisions file and are rewritten on closure.
The question, review type, goals, queries and selection/missingness policies come
from the already frozen run protocol, rather than a second protocol engine.

- `screening`: null or `{directory, receipt_sha256, view_id}` pointing to an existing
  screening-decisions closure and its native capture registry. Preserve the chosen
  view's origin, local-only denominator, unassigned occurrences, ambiguities and
  pending decisions. Identity, if supplied with screening, covers the same report IDs.
- `identity_input`: null or `{path, sha256}` for the existing search-audit identity
  input `{reports: [...]}`. Existing report IDs and confirmed/possible study links
  are rebuilt using current `search_audit.identity`; there is no audit validate API.
  Excluded unresolved reports remain visible without becoming adopted studies.
- `report_sources`: `[{report_id, source_id, sha256}]`, unique existing-report to
  checked evaluated-run source edges. This is a foreign-key list, not a registry.
  Multiple sources per report and multiple trials per source are allowed. Exact
  selected prepared study IDs must resolve through confirmed links of bound reports.
  Extra unselected study links stay visible. DOI counts and labels never supply
  independent k; A's exact matching pairwise decisions remain authoritative.
- `query_bindings`: `[{query_id, capture_sha256, coverage_declaration}]`. The
  canonical run query ID and native capture SHA resolve through this explicit edge;
  native capture-local query IDs may differ and are retained unchanged. Run query
  text must equal native strategy literally. The declaration is null or `{status, rationale, evidence}`, where
  status is `complete_export|partial_export|unknown`. Evidence is the literal pin
  shape below. A sourced complete CSV/RIS export declaration can be an attributed
  assumption; native coverage stays `manual_export_unknown`. Equal hits/rows and
  whole-input completeness do not establish database coverage. Bounded, failed or
  anomalous EPMC captures cannot be upgraded by declaration. Injected transport or
  timing remains synthetic even when its native state is exhausted. Query metadata,
  search/import dates, limits, platform/database and origin are retained separately.
- `decision_reasons`: `[{decision_id, kind, rationale}]`, referencing existing
  selected-view decisions. Kind is `eligibility|access_gap|other`; annotate every
  exclusion or pending decision. An access gap cannot justify exclusion, and pending
  paywall/missing-fulltext/unread/parse-failure/missing-material stays an access gap.
  Reasons are explicit attributed types; prose is never semantically classified.
- `scope_assessment`: `{status, rationale, assumptions, gaps}`. Status is
  `supported|insufficient|unknown`; assumptions/gaps are text arrays. This is the
  actor's assessment of the frozen question and retained strategy, not a search
  sufficiency oracle or externally preregistered truth.
- `domains`: `[{domain_id, question, goal_ids}]` defines the question-relevant
  obligations. There is no clinical default tool or numeric quality sum. Goal,
  report and domain coverage is derived from existing inventory targets, report
  source edges and selected screening inclusion; unrelated outcomes do not acquire
  another goal's appraisal obligation.
- `appraisals`: `[{goal_id, report_id, domain_id, source, judgment, consequence}]`.
  `source` is `{state, statement, evidence}`: state is
  `reported|not_reported|unread|unavailable|conflicting`. Read states need evidence;
  conflicting needs at least two literal pins. Unread/unavailable carries no read
  evidence and remains a methods coverage gap. Literal evidence is
  `{path, sha256, locator, quote}` and must use a source bound to that report.
  `judgment` is `{risk, rationale, assumptions}` with risk
  `low|concern|high|unknown`. Unknown/nonreported evidence cannot become low risk;
  missing reporting is not automatically observed high bias. `consequence` is
  `{role, rationale}` with `primary|sensitivity|descriptive|exclude`. Unknown-risk
  primary adoption requires explicit assumptions and rationale and stays qualified.
  Read `not_reported` plus reasoned conditional primary use is representable without
  a fabricated known fact, author reply, or human approval prerequisite.
- `qualifications`: `[{goal_id, manifest: {path, sha256}, scenario_id}]` references
  existing A scientific-readiness packages. Exact prepared manifest, source pins,
  scenario bindings and selected study IDs must match the evaluated goal's package.
  A's `unknown`/`same_experiment` independence decisions cannot be replaced by report
  or DOI cardinality. Missing A evidence is an inference gap, not a search gap. `qualification.supported`
  retains matching A/source identity support; missing D appraisal/adoption is
  reported separately and does not relabel a ready A qualification as failed.
- `requested_claims`: `[{goal_id, kind}]`, where kind is
  `bounded_accounting_complete|systematic_methods_supported|primary_inference_supported`.
  These are requests, not success flags. Reported support and explicit gaps are
  derived. Declared accounting can finish without systematic methods or a pool.
  A qualified source effect in a pilot/local corpus remains conditional to those
  supplied materials. A systematic-review primary request additionally needs its
  methods gates; a known failed search cannot be hidden behind a qualified model.

Literal pins check bytes and retain declared locators/quotes. This layer does not
parse every PDF/DOCX quotation or prove semantic entailment; A's existing physical
checks remain separately reported. Scientific meanings and scope adequacy remain
attributed interpretations. Protocol freeze is not external preregistration.
[PRISMA 2020](https://www.prisma-statement.org/prisma-2020-statement) is a reporting
guideline; this tool does not certify PRISMA compliance or scientific truth.

## Bounds and limits

Decisions/ordinary JSON are limited to 32 MiB, retained files to 128 MiB each,
package closure to 8 GiB and 100,000 entries, and each decisions array to 10,000
rows. Existing native validators can impose stricter bounds. Oversized input is
refused; split independent bounded assessments deliberately rather than claiming
large-corpus completion. These are operational bounds, not measured capacity for
500–1000 scientific papers. No network, provider search, automatic screening,
semantic risk classification or independent numerical model refit is performed.
