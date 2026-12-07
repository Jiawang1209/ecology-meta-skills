---
name: ecology-meta-review
description: Use when starting an ecological Meta project from a research question or supplied materials, coordinating an end-to-end review, or resuming an existing review across search, extraction and analysis. For a single search, extraction or model task, use its focused skill directly.
---

# Ecology Meta Review

Coordinate the existing search, extraction and analysis skills around the user's question and actual materials. Keep a short brief and explicit links to their canonical outputs; this entry does not add a study registry or infer scientific facts.

## Start or resume

Reuse the question, materials, protected originals, requested table and current authorization already supplied. With only a question, create a brief and route to question-specific protocol/search planning; a source directory, invented study IDs or a complete run protocol are not initialization prerequisites. For a bounded pilot or local corpus, retain that scope rather than automatically calling it a systematic review.

Use [project init/status](../../research_pipeline/review-project-workflow.md) for a new project pointer or a read-only view of an explicitly named existing manifest. Inventory files only when a source directory is supplied. Optional executable probes require `--probe-capabilities`; missing readers remain unknown/pending, not a reason to install tools or invent readings.

On resume, inspect the exact project/package specified by the user. `review_project.status` accepts only an explicit review pointer. For an existing adaptive project without one, use its original trusted runtime with `adaptive_project.status(deep=True)` and `batch_runtime.status(deep=True)`; retain that queue and budget before optionally linking it. Run status and canonical replay before continuing; never select a newer run by mtime, recreate a queue, reset budgets or overwrite old outputs. An unregistered prior artifact can be linked explicitly into a new project-manifest version after its own validation. Missing/tampered artifacts stay unavailable/invalid. External paths may no longer exist after movement.

## Route progressively

Read only the next relevant skill and its task-specific references:

| Current need | Read next |
| --- | --- |
| Question and no local sources; protocol, bounded searches, bibliography or screening | [Ecology literature search](../ecology-literature-search/SKILL.md) |
| Supplied papers, folders, tables, figures or attachments; research-table delivery | [Ecology Meta extraction](../ecology-meta-extraction/SKILL.md) |
| Source-backed effects, supported design/full V, R models and sensitivities | [Ecology Meta analysis](../ecology-meta-analysis/SKILL.md) |
| Final editable report from an existing validated methods package | [Research delivery](../../research_pipeline/research-delivery-workflow.md) |

Supplied papers go directly to extraction without fabricated search, DOI or download history. Before analysis, preserve biological-unit identity, author statistics versus estimates/adoptions, eligible comparisons, uncertainty and supported design. Do not infer independent studies from files or promote unknown n to analysed_n. The focused skills own these contracts.

For authorized end-to-end work, follow the [existing autonomous controller](../../research_pipeline/autonomous-review-workflow.md): question-specific decisions with provenance, complete agreed source/target discovery, independent source-only readings, comparison, coherent selection and research-table acceptance, then supported analyses and delivery. Actual host readers and methods remain explicit; assigned source-only workers perform their role and stop. Do not require fresh approval for decisions already within the user's delegated authority.

## Report actual progress

Keep file inventory, validated reading status, run-goal fulfillment, prepared analysis, actual model execution and research reporting separate. Project status calls their existing validators but does not scientifically join independently linked records. A linked run's fulfilled inference belongs only to its own protocol; the brief's inference remains unassessed. Valid JSON, file presence, completed queue, an evidence workbook or AI agreement alone never means the research question is fulfilled or human-reviewed.

Deliver the requested readable research table and supported results with concise remaining gaps and exact reproducible paths. Preserve sources, first readings, versions and existing queue/budget history. Do not stop at this orchestration manifest when the user requested the underlying research work.

When a final research report is requested and a validated review-methods package exists, use the [derived delivery workflow](../../research_pipeline/research-delivery-workflow.md). Retain actual native count partitions, unsupported claims, source/analyst assumptions and missing deviations. Report generation does not approve methods or inference; preserve unknown screening denominators and do not infer independent k from files, effects, scenarios or model rows.
