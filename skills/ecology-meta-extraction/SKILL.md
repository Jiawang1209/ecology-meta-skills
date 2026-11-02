---
name: ecology-meta-extraction
description: Use when extracting study designs, ecological context, treatment/control statistics, or meta-analysis inputs from ecology papers and readable tables according to a research question. Also applies to auditing existing extractions for provenance. V1 covers supplied text and readable tables; figure digitization, supplement retrieval, and statistical synthesis are separate later capabilities.
---

# Ecology Meta Extraction

Turn supplied papers into a research-guided dataset whose values can be checked against their sources. V1 extracts reported facts; it does not calculate missing statistics or effect sizes.

## Start with the research question

Capture the question, target outcomes, inclusion/exclusion criteria and unresolved choices. Ask only for choices that affect the current extraction; continue independent work. Record provisional criteria as `decisions_pending` rather than treating them as researcher-approved. Use the researcher's language for narrative outputs.

Read [the data contract](references/data-contract.md) before producing JSON. Consult [ecology coding](references/ecology-coding.md) for experimental units, shared controls, repeated measurements or ambiguous statistics.

## Read and extract

1. Create a working draft with `scripts/extraction.py init`. Register each supplied source file with `register-source`. Registration hashes bytes; it does not parse or confirm readability. Record actual access scope. Use an available PDF/text/table reader; if none can read the source, report that limitation and request readable text. For PDFs, preserve physical page numbers and visually check ambiguous table alignment. For extracted text, state that it is the source actually checked.
2. Identify independent experiments separately from papers. Keep distinct study, comparison, group and timepoint IDs. Record design, experimental unit, blocking/pairing, ecological context, treatment dose/duration and sampling depth when reported. Never equate cores, sequencing reads or repeated observations with independent experimental replicates.
3. Extract one group × outcome × timepoint per observation. Keep means, medians, SD, SE, CI and their original units distinct. Preserve reported statistics; leave unreported SD null even when SE and n permit a later conversion. Outcome-specific n needs its own support; do not propagate design n to every outcome.
4. Every populated field needs a registered source, precise locator and short supporting quote. Include headers/caption evidence needed to interpret a number. For missing, unreadable, unclear or conflicting values use explicit null/status/reason; preserve conflicting evidence. Do not guess numbers from narrative descriptions. Create an issue for missing target data, source conflicts or unresolved dependencies. Missing figure images and supplements remain open issues; V1 does not digitize or fetch them.

## Check and deliver

Run `python3 <skill-dir>/scripts/extraction.py validate <extraction.json> --check-files`, then `export <extraction.json> --out <new-directory>`. Use `--help` for arguments. Fix structural errors without filling scientific gaps. Missing values and unreviewed records can pass structure checks and must remain disclosed.

Deliver JSON, observation/evidence CSVs and the generated review report; explain coverage and next material needed. An agent may mark a record `source_checked` after checking its evidence, with the agent identified. Only record `human_reviewed` after an actual human review. CLI success, a file hash or this synthetic example does not establish semantic accuracy, analysis readiness, or real-paper performance.
