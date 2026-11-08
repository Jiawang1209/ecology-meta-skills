---
name: ecology-meta-analysis
description: Prepare ecological treatment-control data for ROM or MD effect sizes and sampling variances, run reproducible R meta-analysis and sensitivity scenarios, and deliver research tables, plots and a methods summary. Use after source extraction or with an existing evidence-backed table.
---

# Ecology Meta Analysis

Turn evidence-backed ecological comparisons into an explicit analysis, preserving original statistics and analyst decisions. For new papers, first use the sibling ecology-meta-extraction skill to read sources independently; for a bibliography/search task use ecology-literature-search. Do not repeat extraction merely to calculate an already supported comparison.

## Begin with the research table

Reuse the user's question, eligibility and sample table. Keep outcome definitions, native units/denominators, groups, time/depth, statistic identity, n counting units and source locations visible. Supply the readable research workbook first, followed by effect/model results and reproducible code; JSON/logs are supporting material. Follow an explicit request for tables/plots without Excel instead of creating an unwanted workbook. Do not require the researcher to author JSON. Use host spreadsheet tools for the workbook, preserving source values and formulas separately from derived analysis fields.

Choose a compatible pool and result-independent comparison-selection rule before calculation. Explain whether this is a systematic review, an existing-materials pilot or an update. Report the actual search coverage, independent studies and effects separately. A completed pipeline on two purposeful studies is not evidence of a comprehensive or reliable overall ecological conclusion.

## Prepare comparisons

Read [analysis input and commands](references/analysis-input.md) for the finite input contract. Record source pins, field evidence, exact cohort, biological n, design and primary/sensitivity/excluded decisions. Each named scenario permits one comparison per independent study; keep other arms/times as explicit alternatives, not extra studies. A study ID is a declaration that must be checked against the original experiment.

This version supports independent-group continuous ROM (ln response ratio) and MD with SD or an explicitly identified SE. Do not reinterpret unknown ± as SE/SD or use total carbon/SOM as SOC. ROM requires positive means and a meaningful ratio scale; MD requires a shared measurement scale. SE-to-SD is an analyst transformation using the matching group's n, never a new author SD. Keep original units; any valid conversion must be documented and applied coherently to mean and error. The preparation tool does not infer conversions.

Keep original report n and analysed/adopted n separate. Reported biological n may be used normally. A conditional adopted n needs source basis, assumptions, risks and a sensitivity scenario; author response is optional evidence. Same-unit/cohort SD and n are required. Do not rescue technical replicates, pooled subsamples or an SD from another measurement level by changing n.

Paired, clustered, repeated-measure and joint shared-control analyses need design-specific sampling variances/covariances and are not supported by this first runner. Preserve them as excluded with reasons or select a genuinely independent contrast supported by the design. Merely choosing a random/multilevel model cannot repair the wrong sampling variance. Do not automatically assume unknown correlations are zero.

## Run and inspect

Use the existing scripts and a fresh output directory; never overwrite originals, source-only readings or previous analysis versions. Read [methods and interpretation](references/methods.md) for formulas, model choices, small-study limitations and official references. The R runtime and packages are external dependencies; report their versions and actual failures. Installation belongs in a project-specific library, never an automatic global change.

Check derived effects against the retained means/SD/n and metafor. Run the declared primary and sensitivity selections; disclose exclusions, fit warnings, missing scenarios and one-study cases. Save executed R code, exact inputs, effect CSV, model/sensitivity tables, session information and code-generated plots. Plot pointwise study intervals and pooled intervals distinctly. Interpret estimates and intervals rather than selecting analyses for significance.

For multiple arms/seasons in this version, run predeclared alternative selections; never concatenate them as independent evidence. Leave out whole studies, not single rows of a dependent study. Small k limits inference; absence of a significant result does not establish no effect. Do not run bias tests or moderator searches merely because the software offers them.

## Deliver

The research workbook shows source statistics and units; analysis results show transformations, effect direction, formulas, assumptions, included comparisons and sensitivity changes. Link actual local originals and save the whole source/code/output package so it can be relocated and rerun. A manifest checks consistency, not scientific authenticity. AI extraction/review remains labelled AI; software use does not set human_reviewed or certify scientific readiness. State what actually ran and which designs/methods remain unsupported.
