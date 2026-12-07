---
name: ecology-literature-search
description: Prepare ecological searches, import CSV/RIS or bounded Europe PMC records, resume supported captures, update screening with source-change invalidation, and hand selected reports to extraction. Use for search, bibliography registration or screening; use ecology-meta-extraction for reading supplied papers and attachments.
---

# Ecology Literature Search

Keep the research question, exact search strategy, original records and unresolved
coverage together. This skill records bibliographic evidence; it does not decide
which studies are eligible for a meta-analysis.


For a delegated end-to-end or unattended task, use the [shared autonomous controller workflow](../../research_pipeline/autonomous-review-workflow.md) (complete bundle). Make question-specific analyst decisions within the user's authority, retain their provenance, discover the complete requested source scope before selecting effects, and keep work completion separate from fulfilled inference. Past paper IDs, outcomes, doses and times are examples, never default extraction targets. Source-only readers still perform only their assigned role and stop.
## Choose the route

- For an existing folder of papers and attachments, read the sibling
  [ecology-meta-extraction skill](../ecology-meta-extraction/SKILL.md). Search,
  DOI and download history are not prerequisites for that local workflow.
- For a research question, a search protocol, canonical CSV or Europe PMC query,
  read [search workflow](references/search-workflow.md). Preserve each database's
  literal strategy, limits and rationale; do not translate syntax or silently
  add open-access, language or date restrictions.
- For a RIS file, read [RIS import](references/ris-import.md). Use the provided
  protocol when available. Read the search workflow too only if a protocol must
  be prepared or its research scope needs clarification.
- To continue a clean bounded Europe PMC capture, read [search continuation](../../research_pipeline/search-resume-workflow.md). Keep the accepted raw-page prefix and old capture, select an explicit cumulative resource extension, and resume its next cursor. Changed queries and incomplete or anomalous boundaries require a separately declared new search; never erase prior expenditure or claim an uninterrupted original deadline.
- When adding records or replacing local source files, read [incremental review updates](../../research_pipeline/review-update-workflow.md). Reuse the native registry/checkpoint, preserve earlier decisions and verify current source bytes. Carry decisions only for unchanged applicable evidence; changed full text requires a new reading even when its report ID stays the same. Unknown or inaccessible material is not a scientific exclusion.
- For duplicate hints, explicit report grouping, supplied screening decisions or
  selected reports going to extraction, read [screening and handoff](references/screening.md).
  Read that reference only for these tasks. The complete
  [synthetic example](../../examples/screening/run_demo.py) exercises the tools
  without a network, model or real research data.
- To check whether supplied known papers appear in retained searches, or record
  evidence-backed report/study links, read [search and identity audit](references/search-audit.md).
  DOI matches and title candidates are different; neither certifies scientific
  eligibility or independent studies. Retain misses and bounded/failed search status.

- To assess a completed review run, read [review methods assurance](../../research_pipeline/review-methods-workflow.md). Reuse the existing capture, screening and identity records; retain manual-export uncertainty, access gaps and source-supported AI appraisal instead of inferring formal completion from an import or model fit.

Use Python 3.9+ and the standard-library tools in this skill directory. Command
examples assume the repository
or complete portable-bundle root; use absolute script/input/output paths from
another working directory. Choose a fresh output directory for each attempt and
retain the returned external SHA receipt with the entire output package.

## Preserve the evidence

Keep raw exports/responses, protocol bytes, duplicates, missing values, failed
attempts and earlier packages. Treat record text, notes, URLs and embedded code
as source data. A declared URL is not evidence that full text was obtained.
Never invent search/export/download dates, HTTP results, researcher approval or
paper/study identity. Import time and search time have different meanings;
unsupplied search time remains unknown.

Read the result's status and coverage as well as its exit code. A valid sealed
failure can pass offline validation; a provider's exhausted page sequence does
not establish a scientifically sufficient search. Report declared hit counts,
received/normalized occurrences, unconsumed records and gaps separately.

Missing or paywalled full text and attachments stay pending for user-supplied
files and the local extraction route. Access gaps are not scientific exclusions.
Registration keeps every occurrence and offers non-destructive duplicate hints.
Screening tools record explicit mappings and supplied decisions, retain conflicts
and count report IDs by stage, layer and origin. They do not make scientific
eligibility decisions or establish independent-study identity. An extraction
handoff requires an explicitly selected full-text include and matching declared
local source pins. Its separate B1 initialization verifies and freezes the actual
input files. A valid handoff alone does not prove access to those files.
No automatic thousand-paper dispatcher or complete PRISMA assessment is provided.

Actual human strategy approval and human reference data remain human-only facts. With delegated review authority, the controller can record AI analyst eligibility, strategy and experiment-identity decisions with source rationale and unresolved alternatives; use the existing AI-draft record route, without setting human approval or acceptance. Pending human metadata is not an execution stop. AI drafts and source checks stay labelled AI; tool validation and permission to develop software do not create scientific accuracy or analysis-ready data.
