# Scientific behavior evaluation

`../scientific_behavior.py` is a standalone Python 3.9+ standard-library evaluator. It scores explicit statistical targets against a frozen, attributed reference. It is a benchmark tool, not a new extraction runtime, analysis engine, source reader or scientific certification service.

The two public cases are **engineered synthetic counterexamples**. Their reference answers, timestamps, actors and reviewer documents were generated together. They test software behavior; they are not independent model calls, human gold, held-out studies or evidence of scientific accuracy. The `biomass` case concerns leaf biomass per plant; `nutrient` concerns chamber-level nitrogen concentration per dry mass. No real-paper values or defaults are included.

## Run and retain the external anchor

From the repository root:

```sh
python3 -B -S benchmarks/scientific_behavior.py \
  --protocol benchmarks/scientific-behavior/cases/biomass/protocol.json \
  --protocol-sha256 EXTERNALLY_RETAINED_PROTOCOL_SHA256 \
  --out /absolute/path/to/NEW-results
```

The fixture's `protocol.sha256` provides its public expected hash. In an actual trial, the controller must retain the expected protocol hash outside the writable input/output bundle, together with the original reader/reference seals. Calculating a fresh hash from a received bundle is not authentication. Hash pins authenticate bytes against the supplied anchor; they cannot authenticate the actor, model, chronological clock, independence, isolation or the correctness of the source interpretation.

`evaluate(protocol_path, out_dir, *, protocol_sha256)` returns the result and writes a **new** directory containing:

- `results.json`: reference attribution, declared boundaries, per-phase metrics, error deltas and limitations.
- `pins.json`: original paths, SHA256 values and archived input paths, plus the external protocol anchor and evaluator hash.
- `inputs/`: exact verified byte copies of the protocol, sources, reference, normalized before/after readings, original draft/final documents, optional original reference/reviewer documents and explicit crosswalk.
- `evaluator.py`: an informational copy of the evaluator used. Only run code from a trusted installation; a copy supplied by another party is not trusted merely because it carries its own hash.

Use the trusted evaluator to reproduce results after moving the archive and deleting original paths:

```sh
python3 -B -S benchmarks/scientific_behavior.py \
  --replay /absolute/path/to/moved-results \
  --protocol-sha256 EXTERNALLY_RETAINED_PROTOCOL_SHA256 \
  --out /absolute/path/to/ANOTHER-NEW-results
```

Replay recomputes the scores from input copies, verifying the original external protocol anchor and every pin. It rejects symlinks in the archive root, its ancestors, the pins file, and every input copy or ancestor before reading those bytes; pass the canonical archive path (including canonical system temporary-directory prefixes). It does not trust the saved `results.json` as an answer, import code from the archive, or read original source paths. Historical `original_path` identities are logical absolute paths normalized without resolving the original filesystem. Replay neither resolves nor stats those historical paths; their later deletion, permission changes or replacement by symlinks cannot change an intact archive. Output files are immutable by policy, not protected by filesystem permissions. An existing output directory, including an empty directory, is refused.

## Exact v1 JSON contract

All inputs are UTF-8 JSON. Duplicate keys, nonfinite floats, duplicate IDs, unknown keys, malformed typed fields, inconsistent source sets, mismatched physical source/locator bindings and incomplete crosswalks are rejected. No row-order alignment, name similarity, fuzzy identity matching or source semantics are inferred.

All pins are `{ "path": "relative-to-protocol-directory-or-absolute", "sha256": "64 lowercase hex digits" }`. The protocol example is in `cases/biomass/protocol.json`.

| Document | Required contents |
| --- | --- |
| Protocol, `scientific-behavior-protocol@1` | `question`; `roles` with distinct nonempty `reference`, `extractor`, `reviewer` IDs; `sources` with `source_id` and pin; `reference`, `before`, `after`, `crosswalk` pins; `numeric_tolerance` with nonnegative finite `absolute` and `relative` |
| Reference, `scientific-behavior-reference@1` | `reference_kind` = `synthetic`, `independent_ai` or `human_reference`; `attribution`; `actor_id`; timezone-aware `frozen_at`; exact `sources` ID list; nonempty `targets` |
| Before/after, `scientific-behavior-prediction@1` | `actor_id`; timezone-aware `started_at`, `sealed_at`; `records`, `effects`, `counted_experiments` lists (empty lists allowed) |
| Crosswalk, `scientific-behavior-crosswalk@1` | `mappings` list of `{phase: "before" or "after", record_id, target_id}`; exactly one mapping per prediction record, all IDs explicit |

The `before` and `after` pins **also require** `artifact: {path, sha256}` pointing at the original first draft and the adjudicated final scientific output. Normalizing a sealed draft must create a separate file and preserve the original bytes. `reference` may likewise carry an optional `artifact` pin for the original independently frozen reference. An optional protocol `reviewer_artifact` is `{actor_id, path, sha256}`; its actor must equal the declared reviewer. Reference actor must match its role; before actor must match extractor. After actor identifies the actual adjudicator and must differ from reference.

The evaluator checks the declared chronology:

```text
reference.frozen_at < before.started_at <= before.sealed_at
                   <= after.started_at <= after.sealed_at
```

If original readings are normalized later, `frozen_at` denotes the declared seal time of the retained original reference, and before/after timestamps denote the original scientific drafts, not the later adapter creation time. Keep the original reference in `reference.artifact` and original drafts in their artifact pins. The adapter is a separate representation of an already sealed reading; it does not establish a newly frozen independent reference or human gold. Preserve unknown provisional eligibility/compatibility rather than upgrading it using the final extraction.

These timestamps are declarations, not host-authenticated events. Preserve launch receipts and actual seals separately. Original extraction, independent source reading and final source-only adjudication must be sealed before exposing reference answers. An independent reader's first reading alone is not an adjudicated correction. Even retaining a reviewer artifact establishes no causal review effect.

Each reference target has exactly `target_id`, `source_id`, `locator` and `fields`. `locator` is an explicit physical target string, such as a sheet/cell range plus source-defined group/statistic. Distinct targets must have distinct `(source_id, locator)` pairs. Preserve source-defined original group, time, organ/material, unit, basis, cohort and statistical meaning rather than replacing these with display labels. When the source cannot establish a field, preserve its gap state.

Each prediction record has exactly `record_id`, `source_id`, `locator`, `fields`, and boolean `adopted`, `resolved`, `complete`. Its physical source/locator must equal the explicitly crosswalked target's binding. Multiple records may map to the same target; this is reported as duplicate coverage and never increases the denominator or validated bundle count. Omitted targets require no fake prediction: they remain in the denominator as missed targets.

`fields` contains **exactly these 20 keys**:

```text
group, time, organ, unit, basis, cohort, outcome,
mean, sd, n, n_type, canonical_experiment_id, control_id, eligible, compatibility_id,
central_statistic_type, error_type, measurement_level, counting_unit, denominator
```

Every field is either `{status: "known", value: VALUE}` or `{status: GAP, value: null}`. GAP is `unknown`, `not_reported`, `unreadable`, `unavailable` or `not_read`; these remain distinct. Known mean/SD are finite representable numbers, SD nonnegative; n is a positive JSON integer within the finite numeric range (astronomical integers are explicitly rejected rather than overflowing); eligibility is a boolean; all other known values are nonempty exact strings. Reference labels are not automatically promoted to scientific truth.

A reported biological Mean/SD/n bundle requires every statistical/identity field known (all except `eligible` and `compatibility_id`), `n_type="biological"`, `central_statistic_type="mean"`, `error_type="sd"` and n >= 2. A **correct eligible** bundle additionally requires reference eligibility true, all 20 reference fields known and all candidate rows agreeing with the reference. This is a conservative, fully verified completeness count. Unknown reference fields do not become wrong numeric answers; they prevent claiming fully verified completeness. A `complete` or `resolved` flag cannot override these checks.

Effects are explicit `{effect_id, treatment_record_id, control_record_id, pool_id}` objects with distinct existing record IDs. If those IDs map to the same physical target, the reported effect is classified as invalid: duplicating a record cannot create a treatment/control contrast. Count declarations are `{count_id, canonical_experiment_id, effect_ids: [...]}` with nonempty unique existing effect IDs. Neither a numeric row, a report nor an effect automatically counts as an independent experiment. Canonical IDs must be explicitly established in the reference; unknown reference identity remains unsupported. The evaluator does not estimate effect sizes, sampling covariances or statistical models.

## Metrics and interpretation

### Requested extraction scope and diagnostic partitions

Omitting `assessment_scope` retains the historical adoption semantics and exact result structure. A protocol may explicitly declare `"assessment_scope": "extraction_only"`; this is the only accepted value. This adds `assessment` with `scope`, `before`, `after` and `review`. Raw top-level before/after metrics, `errors` and review deltas remain unchanged, including `missed_adoption`. Existing externally pinned archives replay with their original result structure; changing an archived scope requires a new external protocol anchor.

Each assessment phase has `domains` and `requested_task_errors`. Every raw error belongs to exactly one domain:

- `source_facts`: all statistical/source fields except the four identity fields and `eligible`; missing targets, duplicate records and negative-case false positives. Structural errors remain visible here.
- `derived_identity`: exact `canonical_experiment_id`, `cohort`, `control_id`, `compatibility_id` fields and count/experiment declaration errors, including identity mismatches and duplicate canonical counts.
- `adoption`: `eligible`, wrong/unsupported/missed adoption, effect and pool errors, and `complete`/`resolved` assertion errors. These last two are conservative whole-record assertions; this partition does not infer which underlying fact caused them.

Each domain reports `field_agreement` over its fields (denominator, correct and excluded unknown-reference counts), its raw `errors`, and `requested_task_errors`. The three field denominators sum to the historical full field denominator. Unknown reference fields remain excluded; no label aliases or inferred equivalence are introduced. Only `missed_adoption` is excluded from the new requested-task diagnosis for extraction-only work. Wrong or unsupported actual adoption, group mistakes, identity mismatches/collisions, false completeness/resolution claims and invalid synthesis declarations remain visible. Scope does not validate an effect or an independent experiment count.

`assessment.review.domains` reports `corrected_errors`, `introduced_errors`, `unchanged_errors` and their `requested_task_` counterparts for each domain. Review presence/attribution remains declared and `causal_review_effect_established` is false. These are reference-relative before/after changes, not evidence that a reviewer caused an improvement. `assessment` is additive only for an explicitly scoped protocol and is recomputed by trusted archive replay.

### Explicit empty-scope negative cases

The default requires a nonempty reference target list. A protocol may explicitly set `empty_reference_policy: "score_false_positives"` only when its independently retained reference has zero targets under the frozen scope. Crosswalk mappings must then be empty. Every predicted record is a `false_positive_records` error; effects are invalid and experiment-count declarations unsupported. Target, numeric and semantic agreement denominators remain zero, with `empty_scope` flags stating that agreement, sensitivity and synthesis validity cannot be evaluated. An empty result is not 100% agreement or evidence of scientific accuracy. The [blind-validation harness](../blind-validation/README.md) retains these cases alongside positive-scope cases without dropping them from enrollment. Missing, uninspected or inaccessible material does not itself justify a zero-target reference.

| Output | Meaning |
| --- | --- |
| `target_coverage` | Fixed reference target denominator, unique covered targets and explicit missed IDs; independent of prediction count |
| `reported_prediction_count` | Number of submitted numeric/statistical records; never an effect or study count |
| `numeric_agreement` | Known reference mean/SD/n cells, correct cells and excluded unknown-reference cells; missing targets remain incorrect in the fixed known denominator. Mean/SD use declared tolerance; n is always exact |
| `field_agreement` | Same accounting over all 20 fields, including semantic/statistical identity; unknown-reference fields excluded. All duplicate candidate rows must agree for a target field to count correct |
| `complete_bundles` | Reported biological bundles versus unique fully correct eligible bundles; flags cannot inflate either count |
| `inclusion` | Known eligible target denominator and fully verified correctly adopted target IDs |
| `wrong_adoptions` | Adopted targets independently established in the reference as ineligible |
| `unsupported_adoptions` | Adopted targets whose reference eligibility is unknown; separate from known wrong adoption |
| `duplicate_target_records` | Multiple records mapped to one physical target |
| `effect_count` | Explicit **reported** effect count, with invalid/unsupported effect IDs separately; not a certified independent-effects count |
| `reported_independent_experiment_count` | Number of submitted count declarations |
| `independent_experiment_count` | Unique known reference canonical experiments represented by single-experiment declarations whose referenced effects are neither invalid nor unsupported; still a reference-based count, not an inference of statistical independence |
| `duplicate_canonical_experiment_counts` | Multiple count declarations referring to one reference canonical experiment, including renamed declarations; shared controls never create independent k |
| `mismatched_experiment_counts`, `unsupported_experiment_counts`, `invalid_experiment_counts` | Wrong claimed canonical IDs/mixed experiments; unknown reference identity or unsupported effects; declarations referencing invalid effects. Invalid/unsupported declarations cannot increase the supported independent-experiment count |
| `shared_control_effect_groups` | Effects reusing a reference control, scoped by canonical experiment so coincident local control labels across independent experiments are not conflated |
| `incompatible_pool_errors` | Pairs of physical targets placed in one claimed pool with conflicting known compatibility IDs or known organ, basis, outcome, time, denominator, measurement level, counting unit or statistic types |
| `unknown_pool_pairs` | Reference cannot establish compatibility; not counted as known incompatible |
| `false_complete_flags`, `false_resolved_flags` | Flags unsupported by complete/reference-consistent fields; unknown reference semantics cannot establish full resolution |
| `review` | Reference-relative corrected, introduced and unchanged error atoms from the same before/after target denominator. `review_observed=false` without a retained reviewer artifact, attributed only as an unassigned before/after delta. Even with one, `causal_review_effect_established=false` |

The `errors` lists are stable set-comparison atoms, not counts of independent scientific mistakes; one missed target can produce a missing-target atom and several field atoms. Shared controls can induce covariance even when there is no duplicate experiment count; these outputs do not replace the existing full-V analysis workflow. Numeric agreement and AI consensus must never be labeled scientific accuracy. `reference_kind` and attribution remain attached to every result, with `scientific_truth_certified=false`.

## Reproduce the engineered fixtures and tests

```sh
python3 -B -S benchmarks/scientific-behavior/generate_synthetic.py --out /absolute/path/to/NEW-cases
python3 -B -S -m unittest discover -s tests -p test_scientific_behavior.py
```

Generation requires a new directory and uses only Python's standard library. Tests cover explicit source/ID mismatches, wrong n/SD, missing unit/cohort, Mean/Median and SD/SE, measurement level/denominator, biological versus technical n, missing targets, unknown reference/gap states, duplicate records, renamed experiment counts, independent experiments with identical local control names, incompatible organ/fresh-dry pools, review-introduced errors, source/protocol tampering, portable archive replay, physical self-contrast rejection, invalid-count exclusion, pre-read symlink/containment checks, replay with original paths removed/inaccessible/replaced by symlinks, astronomical n rejection and no-overwrite behavior. All public expected answers are visible; these are regression checks, not blinded scientific evaluations.
