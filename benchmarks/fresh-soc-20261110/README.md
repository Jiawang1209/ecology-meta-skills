# Six-report SOC behavior assessment

This small, repeatable profile checks source-reading behavior through the existing ecology-meta-extraction skill and dual-agent helper. It adds no evaluation service, model runner or validator. `cases.json` contains report identities, DOI hashes, source pins, fixed control/N-minimum targets and blank field requirements. `latest-results.json` reports the retained run; it contains counts, not author SOC answers. Papers and private reading artifacts are not distributed here.

The question is final surface-mineral-soil SOC concentration after at least one year of field nitrogen-only addition in forest (including plantation) or grassland, using the lowest positive N dose against control on ambient other-factor background. The scope is exactly two group rows per report; other indicators, doses, depths and nonfinal times are outside scope.

Development is D01–D03; the first report-heldout set was H01–H03. All six are now exposed regression cases. H01 may share annual-treatment plots with previous H03 (DOI `10.1002/ece3.70329`), so experiment-family-heldout status is unestablished. D02 shares a site with previous D04 (`10.3390/microorganisms8030326`) but differs in design, dates and fertilizer; neither automatic merging nor certified independence follows. DOI novelty is bounded to two inspected prior inventories.

To repeat, ask the controller to “run the fresh SOC profile on my original-source directory into a new run directory.” The user need not hand-write JSON. The controller performs the following work using existing contracts:

1. Read this profile and the supplied original directory. Obtain sources using each case's article/XML links and declared attachment links; check the recorded formats/hashes. D02 needs its publisher supplement PDF. H03's retained material is publisher web-extracted text, not PDF/raw HTML. Changed bytes or unavailable attachments require a declared new revision or explicit gap, not silent replacement.
2. Construct a frozen plan using only the question, that report's two neutral targets, time/depth, its original files and trusted tool/skill paths. Project **only these blank instructions and own originals** to each reader. Do not send `latest-results.json`, source-semantic notes, prior readings, selected values, another reader's crop/coordinates or expected results.
3. Dispatch fresh extractor/reviewer contexts without inherited answers, each into a separate output directory. Prefer a new pair for each paper. If dispatch is unavailable, label the run single-agent/assisted; the CLI does not call a model. Record actual role/context boundaries rather than claiming independence from file hashes alone.
4. Each reader inspects the full target table/panel, captions, axes/legend and relevant methods; writes V1 coverage/author fields plus separate geometry packages; records source status, applicable quotes/locators, visibility, count units and actual available usage in a sidecar. Unknowns remain explicit. Stop both readers and seal first predictions before sharing either answer set or prior readings.
5. Compare coverage before values. Review original field roles and source context, then coordinates in a common native page frame. Resolve whole observations/geometry groups against the source, retaining alternatives and unknowns. Preserve initial attempts; revisions use new directories. Validate the resulting selections with the existing helper.
6. Derive the same counters below from the new retained records. For a fresh acceptance claim, enroll and freeze new reports/families before exposure; these six can establish regression behavior only.

The complete-bundle command sequence is already provided by `research_pipeline.dual_agent_review`:

```sh
python3 -B -m research_pipeline.dual_agent_review freeze plan.json --out session
python3 -B -m research_pipeline.dual_agent_review seal session/manifest.json extractor/submission.json --out extractor-sealed
python3 -B -m research_pipeline.dual_agent_review seal session/manifest.json reviewer/submission.json --out reviewer-sealed
python3 -B -m research_pipeline.dual_agent_review compare extractor-sealed/manifest.json reviewer-sealed/manifest.json --out comparison
python3 -B -m research_pipeline.dual_agent_review resolve comparison/manifest.json decisions.json --out selection
python3 -B -m research_pipeline.dual_agent_review validate selection/manifest.json
```

Submission has exactly `role`, `actor`, `source_only`, `extraction_path`, `figures`; timing/review metadata belongs in a sidecar. Decision evidence has exactly `source_id`, `locator`, `quote`; preserve physical page information in its locator and retain richer original V1 evidence. A controller projection must retain/hash the original and record its reason. See [the existing dual-agent contract](../../skills/ecology-meta-extraction/references/dual-agent-review.md).

The retained run used two fresh role contexts that each read D01 and D03, followed by two fresh D02 contexts. D01/D03 initial XML drafts and expanded PDF v002 readings remain retained; the initial partial material was not relabeled as a full-source test. H01–H03 used six fresh per-paper source-only actors after engine commit `1e5efa5` / 129-file bundle freeze. This does not claim all development readings had fresh per-paper contexts. Later report-label work is after H exposure.

Measured counters from actual records:

| Measure | Result | Interpretation |
|---|---:|---|
| Frozen targets present, per role | 12/12 | No missing/extra scoped group rows |
| Author numeric Mean / SD / SE, per role | 6 / 4 / 2 | Figure estimates and untyped values excluded |
| Source analysed n known / unknown, per role | 6 / 6 | Design/sample n known for 12; not substituted |
| Typed Mean/dispersion/n numeric pairs | 18/18 equal | AI transcription concordance; no accuracy claim |
| D02 untyped centre/± pairs | 4/4 equal | Does not establish Mean, SD or SE identity |
| Raw comparison statuses | 16 metadata conflicts | Includes free-text/context/labels; not 16 numeric errors |
| H01 visible comparable marks | 5 | Max L∞ 0.5 px; Euclidean 0.7071 px |
| H02 visible comparable marks | 4 | Max L∞ 1 px; Euclidean 1.1180 px |
| Existing selection validation | 6/6 exit zero | Contract/artifact consistency only |

Coordinate comparison restores crop origins to the same unscaled JPEG page. Compare centre/upper/lower separately only when both are visible and numeric; L∞ is `max(abs(dx),abs(dy))`. H01 control lower status is obscured versus uncertain; H02 lower endpoints are obscured in both readings. Fixed-anchor point-picking allowances are not total measurement uncertainty or biological confidence intervals. H01 dots/whiskers remain neutral unknown-statistic marks despite global mean-SE wording. H02 means and upper SE distances remain digitized estimates, with source n; author numeric Mean/SE remains blank. D03 P denotes precipitation. Original and analyst-adopted n stay separate.

The observed handoff failure was extra metadata in original reviewer submissions and richer decision evidence. Originals and controller projections were retained; the subsequent fresh D02 pair sealed directly using five-key submissions and sidecars. The retained compatibility suite passed 85 targeted tests; two legacy ZIP tests also failed independently on baseline and remain separately logged. This is a small behavioral before/after example, not a causal precision estimate or measured automatic skill-trigger coverage.

The actual R analysis contains 11 core scenarios over four scientific comparisons and one whole-reviewer H02 graph-reading alternative. The primary H02/H03 branch uses REML/Knapp–Hartung at k=2; leave-one-out leaves a single study, and fixed effects are sensitivity only. A whole-reviewer replacement is the same experiment, not added replication. D01's conditional n and D03's block-correlation hypotheses remain sensitivity assumptions. These are analysis-path checks, not accepted scientific conclusions.

Only recorded clock intervals are reported; mixed D01/D03 timings are not allocated per paper. Tokens, cost and complete per-paper walltime are unavailable/null. The first workbook projection also repeated a D01-specific n note on every source row; per-paper notes were corrected in v002 metadata with numerical/model objects unchanged. This was a post-source presentation correction, not an extraction-value error. The actual v003 workbook, PDFs/PNGs and reports passed independent SCIENCE/SPEC inspection: notes and the sampled-composite-n header are corrected; pooled labels identify REML/Knapp–Hartung and fixed effects identify common-effect sensitivity. Source/model numbers are unchanged. Separate independent final QUALITY also passed actual native formulas/links and current plot visuals; the close sensitivity xlabel/footer remains materially readable. AI source references are not human gold; scientific conclusions require separate verification.

Current delivery is v003, using runtime commit `e6ae27075fd929e24ed021e845edec799e9be173`. Full final workbook/input/script SHA256 pins are in `latest-results.json` under `current_artifact_version`; the first H engine freeze remains `1e5efa5`. Retained verification reports 85 selected compatibility tests and 31 actual-R tests passing with zero R skips; two broader legacy compatibility failures were independently present on baseline. Later display corrections use already exposed H data and establish display regression behavior only.
