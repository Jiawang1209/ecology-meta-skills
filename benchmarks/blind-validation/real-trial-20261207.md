# Two fresh-report source readings, including a scope-negative case

The question and original HTML bytes were pinned at `2026-12-07T12:53:24.759949+00:00`, before the fresh source-only reference, extraction and independent reading. [Source manifest](source-manifest.json) retains exact report/source identities and anchors. DOI/title novelty was checked against retained benchmark enrollment metadata; experimental-family novelty remains **unverified**. These sources are now exposed regression materials, not future blind tests.

Sources: [silver maple salinity experiment](https://pmc.ncbi.nlm.nih.gov/articles/PMC6309728/) and [Salvadora hydroponic salinity experiment](https://pmc.ncbi.nlm.nih.gov/articles/PMC4801874/). Frozen scope: all author-reported dry-mass means in native body tables, across actual groups, organs and times. Fresh mass, non-mass outcomes and figures were excluded before reading. Sources were acquired as complete PMC HTML after Europe PMC XML attempts timed out; one alternative biomedical endpoint returned HTTP429. No failed response was treated as a paper.

## Retained sequence

1. A fresh independent-AI reference reader sealed the original readings at `12:55:04.421756+00:00`.
2. Fresh extractor and independent reviewer contexts began after that seal and stopped at `12:57:53.930077+00:00` and `12:57:44.085452Z`. Neither saw reference answers or the other first draft. Each role read both sources; this was not a fresh context per paper.
3. Both first drafts contained 72 table records for PMC6309728 and zero for PMC4801874. A separate source-only adjudicator checked originals and both sealed readings, then sealed at `13:01:53.074591+00:00`, before reference disclosure.
4. The zero-target paper has dry biomass in figures, outside the frozen table scope. It remains enrolled as a negative case. Explicit scorer opt-in counts invented rows as false positives with zero agreement denominators; it supplies no numeric/semantic sensitivity or synthesis validation.
5. Original sources, first drafts, reference, adjudication, exact protocols, external anchors and replay archives remain under the local ignored `work/iteration-20261207/blind-validation/` directory. The Git receipt contains counts and hashes, not papers or full private readings.

## What the run found

The nonempty source has 72 dry-mass source cells. All 216 retained mean/SD/n values agreed with the independent-AI reference, both before and after adjudication. No analysis effects, study-count declarations or analysis adoptions were requested or generated. These numerical agreements are bounded source checks, not scientific accuracy estimates.

Both readers followed a shared template normalization that labelled separate zero-salt arms `control`. The original methods instead describe 12 groups and two distinct native zero-salt controls; the table reports different statistics for them. Source-only adjudication preserved all 12 groups, 24 group-by-harvest identities and four control-arm-by-harvest identities. Original numbers and first drafts remain unchanged. These are source-grounded grouping labels, not independently certified plant IDs, paired observations or independent experiments.

This exposed a shared-instruction failure despite complete reader agreement. The extraction skill now explicitly states that template aliases cannot establish a common biological cohort/control, and separately reported zero-dose controls stay separate without supporting evidence. A fresh forward test using the updated skill and original source retained 12 zero-control dry-mass records and separate native control identities. Its initial locator error and corrected second version are both retained; it is a regression/forward check, not a new held-out paper.

## Reference limitations are preserved

Exact-string reference agreement for the 17 nonnumeric fields was **1212/1224 before** and **936/1224 after**. The scorer reports 12 corrected, 288 introduced and 72 unchanged reference-relative error atoms. These raw counts are retained in [latest-results.json](latest-results.json); they are not relabelled or optimized to make the adjudication appear better.

The 12 corrected field atoms are native zero-control group labels. The 288 new literal mismatches are 72 each for `canonical_experiment_id`, `cohort`, `control_id` and `compatibility_id`: the frozen reference uses protocol-derived identity aliases, whereas the source adjudication retains separately described groups and explicitly derived design/compatibility labels. These mismatches do not establish 288 scientific regressions. The brief also defined `eligible` as extractable within the table scope while explicitly requiring `adopted=false`; those flags do not establish scientific analysis eligibility. All 72 unchanged atoms are `missed_adoption`, a task/evaluator meaning mismatch, not failed authorized analysis adoption. Do not interpret total error atoms as independent scientific mistakes or the raw review delta as a causal reviewer effect.

Future acceptance should preserve native arm identity in neutral instructions and distinguish source facts from derived label conventions before freezing the reference. This run keeps its original denominator, reference and failed conventions rather than retrospectively revising the reference or dropping the negative paper. It supports the enrollment/replay infrastructure, numerical source coverage and demonstrated alias correction; it does not certify broad semantic accuracy, family-level generalization, formal review completion or statistical synthesis.

## Reproduce retained checks

From the complete checkout, validate the independently anchored enrollment, then aggregate the retained evaluator archives with `benchmarks/blind_validation.py`. Commands and schemas are in [README.md](README.md). The external enrollment anchor is `7928f8acbf4ec9d87e528fa3826c3ae29d2d272a8cc4e170cfe4f1308d1dc21b`; per-case protocol anchors are in the public receipt and separately retained locally. Aggregation recomputes scores using trusted source code and archived inputs; it does not trust a supplied results file or execute archived code.

Reacquiring a changed webpage or reading a new source requires a new pinned enrollment. Reading these now-exposed reports again can verify regressions but cannot restore an unseen-paper claim. Hashes, declared role identities and timestamps document consistency and the observed workflow; they do not authenticate context isolation or turn AI references into human gold.
