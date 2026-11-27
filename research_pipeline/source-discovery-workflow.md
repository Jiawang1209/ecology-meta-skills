# Source-first discovery and independent reading

Use this route when the user supplies a question and originals, rather than a source-verified target inventory. It is the discovery stage of the existing extraction/controller workflow, not a fourth skill or a scientific search engine. The controller writes the records; the researcher does not need to write JSON. A worker already assigned a source-only role performs that reading and stops.

## Start with the question and real bytes

Record the question, outcome definitions, eligibility, intended table, resource/revisit budget and actual source scope. Acquire/verify available body, figure and attachment originals; retain URL, format, hash, report association and access failures. An XML full text is an alternate publication representation, not a downloaded PDF. ZIPs are provenance containers; inspect actual safe leaf contents. Missing materials, unread materials, inspected absence, scientific exclusion and unsupported structures are different states. Bibliographic/source discovery outside the supplied corpus still uses the search skill; a finite local corpus is not an exhaustive systematic review.

Follow the body data-availability statement, figure/table captions and supplement/repository declarations as part of source discovery. If a reader discovers another declared original, retain its exact pointer and access evidence; the controller uses the existing search/supplement tools to acquire it or records unavailability. A new source amends the question/source session in a new directory and receives independent source-only reading; preserve earlier sessions and first drafts. Do not claim the initial file list was complete merely because it was frozen.

Freeze only neutral definitions and source bytes. Do not give readers an expected row count, selected treatment/time, known values, previous Excel or the other reader's discovered panels. Neither a title nor a DOI establishes experimental independence. No paper's indicator, shape, dose, final time or cohort count is a default for another question.

```sh
python3 -B -S -m research_pipeline.source_discovery freeze question-and-sources.json --out source-session
```

The exact plan is `schema_version: source-discovery-plan@1`, `question` (text), `scope` (object, optional `outcomes`, `inclusion`, `exclusion`, `research_unit`, each text or list of text), and `sources` (list). Each source has `source_id` and `path`, or `source_id`, `status: unavailable`, and `reason`. Relative paths resolve beside the plan. No expected scientific targets belong in this plan.

## Two independent first readings

Use fresh source-only extractor and reviewer contexts from identical originals, under actual host capacity. Assign per paper, attachment or panel only when scope can be preserved. Worker count is a resource decision, not a universal three-agent rule. Preserve real dispatch/start/stop observations when available; a sidecar cannot authenticate actor identity or reconstruct an earlier adaptive run.

Each reader inventories actual native tables, figures, captions, methods and attachment components. Discover all eligible combinations that exist; do not generate a Cartesian product. Record native outcome/assay, group/background, time, stratum, unit/denominator, central/error statistic and design/sampled/analysed n separately. Extract actual values, not just a coverage checklist. Read captions/methods with the marks; do not call boxplot medians or model predictions arithmetic means. Preserve fresh/dry and mass-basis distinctions, source conflicts and unknowns.

Prefer author tables/raw supplements where applicable, and inspect original figures independently when necessary. Use existing full geometry packages for supported axes; retain coordinates, calibration, original image and visible/hidden endpoints. An estimated mark and picking allowance are not a reported mean and sampling CI. Raw-observation summaries retain membership/formula/independence limitations and remain derived descriptions; row count is not biological n. Do not stop at framework files while readable relevant numbers remain unattempted. If a component truly cannot be read, keep that explicit gap.

When an unresolved gap needs bounded local rereading or context review, use the optional [evidence recovery workflow](evidence-recovery-workflow.md). Keep unread, unreadable, unreported and scientifically unclear states distinct; record actual authorized attempts and remaining budget. Recovery results are additional attributed evidence, not automatic analysis adoption. Use the existing host scheduler for agent admission; this helper does not dispatch models.

The submission is `source-discovery-submission@1`, with `role` (`extractor|reviewer`), real `actor`, `source_only: true`, `materials`, `targets`, `extraction_path` (V1 JSON or null), and `figures` (reader-local panel ID to full geometry manifest path). Use `python3 -B -S -m research_pipeline.source_discovery seal --help`. The exact shape is illustrated by `tests/test_source_discovery.py`; it is an Agent interface, not researcher homework.

Each material has `material_id, source_id, kind, locator, status, evidence`. Status is `read|read_no_targets|unread|unavailable|unreadable|out_of_scope`. Every source needs census coverage. Each target has `target_id, material_id, value_origin, identity, statistics, evidence, extraction_observation_id, geometry`. Origins are `author_reported|digitized_estimate|raw_description`. Identity fields are `study, group, outcome, assay, timepoint, stratum, unit, denominator, central_statistic_type, error_type`. Each is `{status, value}`; statuses are `reported|unknown|not_reported|not_applicable`, with null for non-reported values. Statistics use the same typed representation; numeric fields are finite numbers, counts positive integers, not numeric strings. Allowed fields: `mean, median, sd, se, q1, q3, ci_lower, ci_upper, error_value, n, analysed_n, sampled_n, design_n, confidence_level`; optional count `scope`, `count_unit`, and `count_basis` (`biological|technical|unknown`, default unknown) preserve the count's actual meaning. Evidence is `{source_id, locator, quote}`. `geometry` is null or `{panel_id, group_id}`; `extraction_observation_id` is null or an ID in the supplied V1. Paths resolve beside the submission. All fields retain source readings; contextual AI interpretations and analysis adoption need separate reasons, rather than being presented as literal author labels.

```sh
python3 -B -S -m research_pipeline.source_discovery seal source-session/manifest.json first-reading.json --out extractor-seal
python3 -B -S -m research_pipeline.source_discovery seal source-session/manifest.json independent-reading.json --out reviewer-seal
```

Stop workers before sharing outputs. Original submissions are preserved byte-for-byte; corrections create a new version. Every supplied V1 observation and geometry point must be mapped, and linked summaries cannot contradict canonical statistics. Unknown fields must not be replaced by placeholder units or invented n just to satisfy a downstream schema.

## Compare the discovered union, then revisit originals

The controller explicitly pairs equivalent material/target IDs with source evidence. Do not join by row order, numerical closeness, ID coincidence or fuzzy labels. Pairings have `extractor_seal_id, reviewer_seal_id, actor, pairs`; each pair has `kind` (`material|target`), `extractor_id, reviewer_id, evidence`. Unpaired entries remain one-sided candidates. Compare omissions before values, identity before numerical tolerance. Same numbers with incompatible units, groups, time or statistic roles are a conflict.

```sh
python3 -B -S -m research_pipeline.source_discovery compare extractor-seal/manifest.json reviewer-seal/manifest.json --pairings pairings.json --out discovery-comparison
python3 -B -S -m research_pipeline.source_discovery resolve discovery-comparison/manifest.json decisions.json --out discovery-resolution
python3 -B -S -m research_pipeline.source_discovery validate discovery-resolution/manifest.json
```

Decisions have `comparison_id, actor, decisions`; each decision has `record_id, choice` (`extractor|reviewer|pending|out_of_scope`), `reason, evidence`. Reinspect original evidence before selecting a one-sided/conflicting record. Select coherent whole source records, not a synthetic mixture of two readings. Explicit unknowns can be disposed with evidence, but stay unknown; unread/unavailable/unreadable materials remain gaps. Bounded unresolved work is delivered with the gap, never silently deleted or relabeled as completed extraction. Author response is not a prerequisite.

Check physical calibration ticks and source statistic meaning even when both readers agree. Two readers can share an invented check tick, a wrong axis or a statistic interpretation. The geometry route's check tick must be an actual visible axis tick, never an interpolated value or an unlabelled frame edge. Preserve unconverted pixels and a gap when the available axis cannot satisfy the supported calibration; do not manufacture a third tick. Use targeted independent source reinspection under the actual resource budget, not a fixed universal third worker.

The resolution retains complete declared first readings and source packages, a coverage union, alternatives, unknowns and optional V1 ID/coverage/path-only handoff. Geometry is retained as full referenced packages. Retain supporting raw-member recipes, unconverted picks and reader notes in the final source delivery with their own hashes; a seal does not automatically ingest undeclared sidecars. This is a replayable **declared independent census**, not proof that both readers found everything. Actor declarations and hashes are not host authentication or scientific truth. `human_reviewed` and `analysis_ready` remain false. Statistical-set counts are candidate completeness checks; adoption, design independence and analysis compatibility still need their existing checks.

## Main table first and downstream closure

Deliver one readable Excel main table for the question, with native/mapped indicator, unit/basis, actual group/time/stratum, mean or actual central statistic, SD/SE/CI, n by role, origin, source location and visible unknowns. Keep original values, graphic estimates, raw-derived descriptions and analysis adoption distinct. Retain disagreements and source links beside an appropriate supporting view. Do not make JSON receipts the researcher's primary deliverable. Re-read/recalculate/render the saved workbook and check links. Do not pool different questions merely to demonstrate an end-to-end model.

Use full mapped indicator names while preserving native abbreviations and time labels in the source view. Before filling Mean, establish the value's estimand and role: a geometry `mean` centre can still be a mean difference rather than an original group mean. Display contrasts, model estimates, medians and unknown centres in their own appropriate fields. Label raw-derived means/sample SD as descriptions, not reported biological statistics. A concise main view may put selected numerical records first and move missing-only, pending and excluded records to a complete supporting view; retain every target, both alternatives and the actual missing fields, without duplicating targets or narrowing the scientific scope.

For a full autonomous run, optionally set `scope.discovery_required: true` in the separate run protocol and bind a real resolved package in run evidence as `source_discovery: {manifest: {path, sha256}, mappings: [...]}`. Each mapping has `record_id, target_id, reason`; explicitly account for the whole selected target union and every run inventory target. Several group rows may support one declared comparison. Matching requires exact source bytes and outcome/unit; mappings remain analyst declarations, not numeric/design verification. Unknown outcome/unit uses `target_id: null`, cannot fabricate a target and prevents fulfilled inference. Pending discovery prevents closure. The helper copies the full resolution for portable replay. Legacy runs without this optional mode keep their declared-inventory basis.

Use existing dual/adaptive/source-yield/analysis contracts where needed; do not fabricate sessions retrospectively or call a declared inventory automatic full-text discovery. Future unknown graphs/methods need explicit limits, not paper-specific defaults or unsupported conversion guesses.
