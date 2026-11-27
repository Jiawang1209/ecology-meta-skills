---
name: ecology-meta-analysis
description: Prepare ecological treatment-control data for ROM or MD effect sizes and sampling variances, run reproducible R meta-analysis and sensitivity scenarios, and deliver research tables, plots and a methods summary. Use after source extraction or with an existing evidence-backed table.
---

# Ecology Meta Analysis

Turn evidence-backed ecological comparisons into an explicit analysis, preserving original statistics and analyst decisions. For new papers, first use the sibling ecology-meta-extraction skill to read sources independently; for a bibliography/search task use ecology-literature-search. Do not repeat extraction merely to calculate an already supported comparison.


For a delegated end-to-end or unattended task, use the [shared autonomous controller workflow](../../research_pipeline/autonomous-review-workflow.md) (complete bundle). Make question-specific analyst decisions within the user's authority, retain their provenance, discover the complete requested source scope before selecting effects, and keep work completion separate from fulfilled inference. Past paper IDs, outcomes, doses and times are examples, never default extraction targets. Source-only readers still perform only their assigned role and stop.
## Begin with the research table

Reuse the user's question, eligibility and sample table. Keep outcome definitions, native units/denominators, groups, time/depth, statistic identity, n counting units and source locations visible. Supply the readable research workbook first, followed by effect/model results and reproducible code; JSON/logs are supporting material. Follow an explicit request for tables/plots without Excel instead of creating an unwanted workbook. Do not require the researcher to author JSON. Use host spreadsheet tools for the workbook, preserving source values and formulas separately from derived analysis fields.

Choose a compatible pool and result-independent comparison-selection rule before calculation. Explain whether this is a systematic review, an existing-materials pilot or an update. Report the actual search coverage, independent studies and effects separately. A completed pipeline on two purposeful studies is not evidence of a comprehensive or reliable overall ecological conclusion.

## Prepare comparisons

Read [v1 input and commands](references/analysis-input.md) for independent contrasts, or [v2 normalization and shared controls](references/analysis-input-v2.md) when preserving native units/mean CIs or combining same-time doses. For a new primary-use decision or blocked design, read [adoption and design variance](references/design-variance.md). Record source pins, field evidence, exact cohort, biological n, design and primary/sensitivity/excluded decisions. V1 permits one comparison per independent study; v2 permits same-time/depth shared controls and finite complete-block covariance. A study ID is a declaration that must be checked against the original experiment.

This version supports independent-group continuous ROM (ln response ratio) and MD with SD or explicitly identified SE. V2 adds same-basis multiplicative mass-concentration units and raw-scale mean CI→SE only with explicit distribution, confidence level, method and t degrees of freedom where applicable. Do not reinterpret unknown ± as SE/SD or use total carbon/SOM as SOC. ROM requires positive means and a meaningful ratio scale; MD requires a shared measurement scale. Transformations using the matching group's n remain analyst-derived, never new author statistics. Preserve native units/intervals alongside normalized values. The tool does not infer scientific equivalence or mass basis.

Keep original report n and analysed/adopted n separate. Reported biological n may be used normally. A conditional adopted n needs source basis, assumptions, risks and a sensitivity scenario; author response is optional evidence. Same-unit/cohort SD and n are required. Do not rescue technical replicates, pooled subsamples or an SD from another measurement level by changing n.

For a complete published raw-unit table, use the optional [raw-unit analysis workflow](../../research_pipeline/raw-unit-analysis-workflow.md). First establish the experimental unit and complete cohort from methods plus physical records, then derive same-unit statistics and retain a separate adoption decision. Design n, observed members, analysis n and author-model n are distinct; missing author-model n is not an automatic author-contact gate. This bounded adapter supports direct DOCX tables and explicitly selected XLSX sheets or CSV records, with native physical locators and single-component or same-unit sums. Unknown independence and known technical replication cannot enter primary by relabelling rows; shared controls require the full V. Old raw-summary descriptions remain unchanged and never automatically become analysis-ready.

For new primary comparisons, use source-supported biological units and coherent statistic/n/background/time scope, with an explicit adoption basis, evidence, source design, interpretation, assumptions and risks. Primary adoption can include defensible assumptions; an unknown detail or “nested” alone does not establish pseudoreplication. Known technical subsamples or a single fertilized area cannot supply independent biological n. An author reply is optional evidence. Primary eligibility and cross-study pooling are separate: one experiment can supply eligible primary effects without a pooled meta-estimate.

The finite block route supports verified complete matched biological block means and a separate assumed-correlation sensitivity route. Both compute the full V=J S J' including treatment–control and treatment–treatment covariance; leave source SD/SE/n unchanged. Missing block IDs cannot be repaired from row order or repeated sample labels. Assumed rho is sensitivity-only and is never relabelled empirical block correction. Incomplete blocks, arbitrary external V, repeated-time joint and other clustered/overlapping designs remain unsupported. Merely choosing a multilevel model cannot repair the wrong sampling variance.

Before pooling, retain the question, eligibility, actual searches/access gaps, one source-backed report→experiment mapping, result-independent time/depth/dose selection and domain-level appraisal. Check allocation/cointerventions, biological units/dependence, measurement, missingness/reporting and relevance. Unknown evidence is distinct from observed bias. Record AI roles honestly; do not invent a quality sum, human approval or independence from a DOI alone. Reuse the sibling search and extraction records instead of building a second registry.

## Run and inspect

Use the existing scripts and a fresh output directory; never overwrite originals, source-only readings or previous analysis versions. Read [methods and interpretation](references/methods.md) for formulas, model choices, small-study limitations and official references. The R runtime and packages are external dependencies; report their versions and actual failures. Installation belongs in a project-specific library, never an automatic global change.

Check derived effects against the retained means/SD/n and metafor. Run the declared primary and sensitivity selections; disclose exclusions, fit warnings, missing scenarios and one-study cases. Save executed R code, exact inputs, effect CSV, model/sensitivity tables, session information and code-generated plots. Plot pointwise study intervals and pooled intervals distinctly. Interpret estimates and intervals rather than selecting analyses for significance.

For multiple times or unsupported arms, run predeclared alternative selections. V2 shared controls use the full sampling V and covariance-aware GLS/REML; effects and independent studies are counted separately. Its study-level t reference df is an explicit working-model choice, not Knapp–Hartung or CR2. One independent study yields descriptive effects only. Leave out whole studies with their V submatrices. Small k limits inference; absence of significance does not establish no effect. Do not run bias tests or moderator searches merely because the software offers them.

## Deliver

The research workbook shows source statistics and units; analysis results show transformations, effect direction, formulas, assumptions, included comparisons and sensitivity changes. Link actual local originals and save the whole source/code/output package so it can be relocated and rerun. A manifest checks consistency, not scientific authenticity. AI extraction/review remains labelled AI; software use does not set human_reviewed or certify scientific readiness. State what actually ran and which designs/methods remain unsupported.
