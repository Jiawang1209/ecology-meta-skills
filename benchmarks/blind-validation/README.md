# Blind validation enrollment and aggregation

`../blind_validation.py` is a stdlib-only enrollment and archive aggregation layer around the checked-out `scientific_behavior.py`. It does not run readers, create references, authenticate isolation, or prove scientific accuracy. Public synthetic fixtures remain regressions, not blind scientific validation.

## Before reading values

Acquire exact report files, record prior report/family exposure, and enroll their hashes before reference/extraction/review contexts receive the material. Keep copyrighted sources and private readings outside Git. An enrollment input is:

```json
{
  "schema_version": "blind-validation-enrollment@1",
  "question": "Prespecified scientific question shared by these cases",
  "frozen_at": "2026-12-07T12:00:00+08:00",
  "numeric_tolerance": {"absolute": 0.0, "relative": 0.0},
  "known_exposed": {"report_ids": ["previous-report"], "family_ids": ["previous-family"]},
  "families": [
    {"family_id": "family-A", "novelty": "unverified", "rationale": "No known overlap in the recorded inventory; family identity not independently established"}
  ],
  "cases": [
    {
      "case_id": "case-A", "report_id": "doi:report-A", "family_ids": ["family-A"], "split": "holdout",
      "sources": [{"source_id": "article", "path": "/absolute/private/article.pdf", "sha256": "REPLACE_WITH_EXACT_LOWERCASE_SHA256"}]
    }
  ]
}
```

Source paths may initially be relative to the input JSON. Enrollment freezes their absolute lexical paths and copies the verified bytes. Report IDs are globally unique; case IDs and family declarations are unique; source IDs are unique within each case. Repeated source paths or identical source bytes across cases are rejected to avoid duplicating denominators. Multiple supplementary sources can belong to one report/case.

`split` is `dev` or `holdout`. A holdout cannot use a known exposed report/family or share any declared family with another case, including another holdout. Different aliases cannot prove distinct underlying experiments: the registry and family rationale must capture known relationships. `novelty: "verified"` additionally requires a nonempty `verification_evidence` string identifying the supplied audit evidence. The program retains that declaration; it does not independently authenticate it. Unverified novelty remains explicitly unverified.

```sh
python3 -B -S benchmarks/blind_validation.py enroll --spec /private/enrollment-input.json --out /private/new-enrollment
```

Retain the printed `enrollment_sha256` in an independent record **outside** this writable directory before readers begin. The hash cannot prove when enrollment actually occurred. `frozen_at` must include a timezone; chronology remains declared. Enrollment is immutable by policy: every command that writes requires a new output directory. It does not install OS write protection.

## Validate a moved enrollment

```sh
python3 -B -S benchmarks/blind_validation.py validate --enrollment /private/moved-enrollment --enrollment-sha256 EXTERNALLY_RETAINED_ENROLLMENT_SHA256
```

Validation reads only `enrollment.json` and its retained source copies, so original source files may be unavailable. It rejects changed manifest/source bytes, duplicate identities, unsafe paths and archive symlinks. Never derive an expected anchor from an untrusted received bundle.

## Score, then aggregate

Create source-pinned evaluator protocols and archive each original independently frozen reference, extraction, reviewer reading and adjudication with `scientific_behavior.py`. The scorer enforces reference/extraction/review chronology, distinct declared roles, source-byte pins, explicit target mappings and fixed reference denominators. Retain each protocol SHA256 externally before evaluating it. Reference targets must not be silently redefined after seeing extraction results.

The submissions file is a JSON list, with exactly one entry for every enrolled case:

```json
[
  {"case_id": "case-A", "archive": "/private/evaluator-case-A", "protocol_sha256": "EXTERNALLY_RETAINED_CASE_PROTOCOL_SHA256"}
]
```

Archive paths may be relative to this submissions file. Supply the independently retained protocol anchors; an archive's own `pins.json` is not a trust anchor. Protocols are created after reading and therefore are not pre-enrollment answer pins. Their question, numeric tolerance and exact original source ID/path/SHA256 sets must match the enrollment. Every protocol source path must be absolute, so its original path is bound by the independently retained protocol hash. Aggregation compares the lexically normalized absolute path from those pinned protocol bytes; it never uses mutable archive `protocol_base` or `original_path` metadata to establish the enrolled source identity. The standalone scorer retains its backward-compatible relative-path replay, which is insufficient for this stronger enrollment binding. The reference's declared seal and first extractor's declared start must both be strictly later than enrollment. The reference schema does not record its reading start, so this does not establish that reference reading began after enrollment. Existing evaluator validation handles the other chronology/role boundaries.

```sh
python3 -B -S benchmarks/blind_validation.py aggregate --enrollment /private/new-enrollment --enrollment-sha256 EXTERNALLY_RETAINED_ENROLLMENT_SHA256 --submissions /private/submissions.json --out /private/new-aggregate
```

Aggregation imports the trusted checked-out scorer and replays every archive from its retained inputs. It ignores supplied `results.json` and never executes bundled evaluator code. New replay archives and a validated enrollment copy are retained in the aggregate directory; no original input paths are read during replay. It rejects output paths overlapping the enrollment or evaluator archive packages before creating temporary/output files. It refuses missing/extra/duplicate cases, substitutions that change enrollment bindings, changed pinned inputs, existing output directories and symlinked archive inputs. A relocated source file with identical bytes still changes the original path binding; retain and reuse the original archived source identity.

## Reading the output

`results.json` preserves each complete per-case scorer result, actual reference attribution/kind, family declaration status, split and protocol anchor. `totals` and `groups` sum counts rather than averaging percentages:

- Target coverage retains the full attributed-reference denominator, including missed targets.
- Numeric agreement covers mean, SD and n. Semantic agreement covers the other 17 contract fields; unknown reference fields remain explicitly excluded. This is reference agreement, not scientific accuracy.
- Wrong adoption (reference says ineligible) and unsupported adoption (reference eligibility unknown) stay separate.
- Review counts include corrected, introduced and unchanged reference-relative error identities. They do not establish a causal reviewer effect.
- Reference kinds (`synthetic`, `independent_ai`, `human_reference`) remain explicit, including when mixed.

Groups include `dev`, report-level `holdout`, `verified_family_holdout`, and `unverified_family_holdout`. The two family groups partition holdout cases; a case enters the verified group only if **every** declared family has supplied verification evidence. Unverified cases contribute zero to the verified group. Declared verification is not an independent scientific generalization certificate.

This harness cannot detect undeclared prior exposure, report aliases, concealed family overlap, invented timestamps, shared model context, altered independently retained anchors, or a biased reference. Hashes establish consistency with supplied anchors, not authorship, isolation or truth. A separately frozen reference controls the target denominator; enrollment alone does not establish exhaustive targets. Interpret independent-AI agreement accordingly and retain unresolved uncertainty/adjudication separately.

## Extraction-only task diagnosis

A case scorer protocol can explicitly set `"assessment_scope": "extraction_only"` (the only supported scope value). Omitting it preserves historical adoption scoring and result structure. The trusted scorer adds per-phase `assessment.before.domains` / `assessment.after.domains` partitions for source facts, derived identity (`canonical_experiment_id`, `cohort`, `control_id`, `compatibility_id`) and adoption, with separate known-reference field agreement and errors. Only missed adoption is excluded from the new `requested_task_errors`; raw case scores and aggregate totals retain every historical error. Wrong/unsupported actual adoption, wrong groups, identity mismatches and collisions remain visible, with no automatic alias matching. Unknown reference fields remain excluded from agreement denominators.

Aggregation preserves these diagnostics in each complete case result and its replay archive; `totals` and `groups` continue to summarize the historical raw scores. Inspect each case's `assessment.review.domains` for corrected, introduced and unchanged errors, including the corresponding requested-task deltas. These changes are reference-relative and do not establish causal review improvement. See the [scorer contract](../scientific-behavior/README.md#requested-extraction-scope-and-diagnostic-partitions) for exact domain assignments and scope semantics. Assessment scope is pinned by each external protocol anchor; enrollment does not separately freeze or authenticate that task declaration.

## Empty in-scope references are explicit negative cases

Keep every enrolled case even when its independently frozen reference finds no targets in the prespecified scope. Do not expand the scope or drop the case after seeing that result. The evaluator ordinarily rejects empty reference targets. A source-pinned evaluator protocol can opt in with the optional field:

```json
"empty_reference_policy": "score_false_positives"
```

This policy is accepted **only** for an empty reference; using it for a nonempty reference or using another policy is rejected. The crosswalk must remain empty. Source pins, prediction field structure, roles, artifacts and chronology still pass the ordinary scorer checks. Empty predictions are permitted. Every predicted record is retained in `false_positive_records` with a record-specific error, every declared effect is invalid, and experiment-count declarations are unsupported. Missing/malformed record or effect identities remain structural errors rather than being accepted as valid data.

The target, numeric and semantic denominators stay zero. The optional per-case `empty_scope` object explicitly sets `agreement_evaluable`, `sensitivity_evaluable` and `synthesis_validated` to false. No percentage or accuracy/completeness success is inferred from producing zero records. A negative case can detect invented out-of-scope records; it cannot establish sensitivity, numerical extraction accuracy or valid scientific synthesis.

Aggregate summaries retain `empty_scope_cases` and before/after `false_positive_records` counts (zero by default for ordinary cases). Such cases stay in all applicable case/reference/split/family counts and review-error deltas, while adding zero to positive target/agreement denominators. Inspect these counts alongside positive-scope cases instead of treating an empty denominator as successful accuracy.

## Regression checks

```sh
python3 -B -m unittest discover -s tests -p test_blind_validation.py
python3 -B -m unittest discover -s tests -p test_scientific_behavior.py
```

Tests use synthetic source readings and exercise enrollment relocation, known/family contamination, frozen bindings, duplicates, source/archive tampering, reference kind, unverified/verified grouping, result substitution, trusted replay, CLI operation without site packages, and overwrite refusal. These software checks do not substitute for a new source-only reader exercise.

Local resource bounds are 8 MiB per JSON input, 64 MiB per source or original artifact, 256 MiB total enrolled source bytes or aggregate archived inputs, 100 cases, 16 source files per case, and 64 retained input entries per evaluator archive. File sizes and regular-file status are checked before reading where practical; bounded reads also catch files that grow during enrollment validation. These are local harness limits, not a sandbox for hostile concurrent filesystem mutation. Source IDs are explicitly scoped to their case; report IDs and case IDs are globally unique.
