# Source-bound review forms and scoped checks

Use this optional host workflow after source-first extraction or after creating an existing candidate decision ledger. It requires the complete repository/portable bundle and Python 3.9+, with no global installation. Run module commands from that complete bundle root. Core forms use the standard library; PDF quote matching needs existing Poppler, and explicit figure configurations need optional Pillow. Missing readers remain visible.

## Direct extraction: make questions inspectable

```sh
python3 -B -S -m research_pipeline.review_workspace build /data/extraction.json --out /results/review-001
```

Start with `review.md`, then `answers.csv`. The workspace retains validated source copies, a relocated extraction snapshot, original input SHA, `checks.json`, full `questions.json` and an immutable `template.csv`. The overview shows at most 80 questions and links local sources; all questions/evidence remain in JSON/CSV. No original file is changed. A moved complete workspace remains usable.

Checks separate unknown central identity, error identity, original units/denominators, analysed n, explicit conflicting fields, missing target values and original open issues. Definition hints retain their own field, quote and source and have scope `not_established`; a mean/SD sentence from another table never fills a field. A missing target row is not a successful numeric extraction. A design count or technical repeat never supplies analysis n.

Optional repeated `--figure /data/digitization.json` accepts only configurations that the existing converter validates. The complete source/page/panel assets are copied, with original geometry preserved. A missing mean remains null; digitized values stay separate from author reports. There is no automatic scientific figure-to-observation association.

## Fill and return the CSV

Keep every row and all fixed columns unchanged, even when leaving an action blank. Row order may change. Edit only:

| Column | Meaning |
|---|---|
| action | Direct: `confirm_transcription`, `reject`, `defer`, `propose_correction`. Ledger: existing `accept`, `reject`, `defer`, `propose_correction`. |
| reason | Actual decision reason, required for every nonblank action. |
| evidence_ids_json | JSON list of evidence IDs shown in that question, e.g. `["E1"]`. Required for direct transcription confirmation and every ledger event. |
| actor_kind / actor_id | Actual `ai` or `human` and reviewer identity. AI agreement must remain AI. |
| reference | Nonempty actual AI source-check reference; blank for human. |
| record_path / record_sha256 | For a real human declaration only: external scoped researcher record path (relative to returned CSV or absolute) and SHA. The assisting agent computes metadata from the actual supplied record; researchers need not calculate hashes manually. |
| proposal_json | Only for a correction proposal: JSON object with nonempty `description`; optional proposed value remains unapplied. |

Blank actions have all editable columns blank and stay pending. Do not type `accept` into a direct extraction form: `confirm_transcription` confirms only the displayed original claim, not its unknown statistic identity, eligibility or analysis readiness. A reason such as “mean confirmed” cannot turn a null/unknown field into a mean.

For direct human declarations the actual external JSON must match `actor_id`, `workspace_fingerprint`, `question_id`, `action`, `reason`, `evidence_ids` and `proposal`. Ledger declarations follow the existing subject/action/reason record contract; correction ledger1.1 also requires its actual `input_fingerprint`. These records are declarations, not a mechanism authenticating a person. An agent must never manufacture a researcher decision because development was authorized. Synthetic records belong only in labelled tests, never real-paper acceptance.

Save a new returned CSV. Do not overwrite template.csv, questions.json or original sources.

```sh
python3 -B -S -m research_pipeline.review_workspace import /results/review-001/workspace.json --answers /data/returned.csv --out /results/replies-001
python3 -B -S -m research_pipeline.review_workspace validate /results/replies-001/result.json
python3 -B -S -m research_pipeline.review_workspace status /results/replies-001/result.json
```

Readback checks exact source pins, complete row IDs, immutable cells, head and evidence/record scope. A bad later row publishes no partial result. Original answers and rebased answers, copied human declarations and the whole parent workspace accompany the new receipt. Moving the entire result preserves replay; a bare CSV does not preserve evidence. Changed scientific inputs require a new workspace, not a refreshed old approval.

Direct results retain decisions and pending counts only; rejected/deferred/proposed items remain visible and no data values change. All source issues remain scientific blockers even after a transcription is confirmed. For an actual new value or a newly established mean/SE/n identity, prepare source-backed candidates and use the existing explicit correction/decision pipeline; do not edit the original extraction or materialize annotations as author reports.

## Existing candidate ledger: continue the data-version pipeline

```sh
python3 -B -S -m research_pipeline.review_workspace build-ledger /data/review.json --out /results/ledger-form-001
python3 -B -S -m research_pipeline.review_workspace import /results/ledger-form-001/workspace.json --answers /data/ledger-returned.csv --out /results/ledger-replies-001
python3 -B -S skills/ecology-meta-extraction/scripts/reviewed_dataset.py materialize /results/ledger-replies-001/ledger-final/review.json --out /results/dataset-001
python3 -B -S skills/ecology-meta-extraction/scripts/reviewed_dataset.py export /results/dataset-001/reviewed.json --format csv --mode provisional --out /results/export-001
```

The adapter calls the existing `record_decision`, preserving expected head, same-subject supersedes, source-pinned inputs, field/mapping separation and independent actor scope. It does not introduce another acceptance engine. Use a new form from the actual final ledger for the next round. Existing role/numeric/correction gates may reject a seemingly filled CSV; failure leaves the original ledger intact. See [decision contract](../skills/ecology-meta-extraction/references/review-decisions.md) and [dataset/correction guide](../skills/ecology-meta-extraction/references/reviewed-datasets.md).

## Explicit alternative claims

```sh
python3 -B -S -m research_pipeline.review_checks /data/extraction.json --claims /data/claims.json --out /results/checks-001
```

Use alternatives only after reading actual sources. The claim JSON has exact keys `claims_version: "review-claims/1"`, `extraction_sha256` and `claims`. Each claim has `claim_id`, `observation_id`, `field`, finite numeric/nonempty text `value`, `context_sha256` and nonempty `evidence` with existing source_id/quote/locator and optional actual page or supported structural ref. `context_sha256` comes from `review_checks.context_fingerprint(observation)`; the assisting agent calculates it from this exact observation. Context includes actual study/comparison/group/time plus original nonstatistic fields. No cross-group/depth/time/denominator alias or unit conversion is inferred.

Different claims under the same declared binding, including a single alternative versus an existing reported field, raise a review difference. Physical quotation checks report matching/unsupported/visual-review states and never prove that the quote supports the declared value or applies to the target. Do not treat matching text or two agreeing agents as scientific resolution. This is a bounded evidence-backed comparison, not automatic discovery of every contradiction in a PDF.

## Validation boundary

The original ten papers are now exposed regression examples, not heldout accuracy evidence. Keep numerical recovery, correct unknowns, question counts and actual researcher workload separate. No human reference has been supplied by these workflows. All whole-package `analysis_ready` and `human_reviewed` flags remain false. Effect sizes, statistic conversions, raw-replicate aggregation, new OCR and large-scale scheduling remain outside this extension.
