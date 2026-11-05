---
name: ecology-literature-search
description: Prepare ecological literature-search protocols, import canonical CSV or RIS bibliographies, and record bounded Europe PMC metadata queries. Use for search planning or bibliographic records; route supplied full-text extraction to ecology-meta-extraction.
---

# Ecology Literature Search

Keep the research question, exact search strategy, original records and unresolved
coverage together. This skill records bibliographic evidence; it does not decide
which studies are eligible for a meta-analysis.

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
This version does not deduplicate, perform title/abstract or full-text screening,
produce PRISMA counts, or dispatch a thousand-paper extraction queue. Preserve
occurrence provenance for those later stages.

Researcher strategy approval, eligibility, experimental independence and human
reference data remain external decisions. AI drafts and source checks stay
labelled AI; tool validation and permission to develop software do not create
human approval, scientific accuracy or analysis-ready data.
