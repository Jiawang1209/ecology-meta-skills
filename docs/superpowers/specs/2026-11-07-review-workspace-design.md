# Source-bound review workspace and scoped checks

User approved the two recommended priorities and implementation on 2026-11-07. This is a finite extension to existing extraction/review, not a new statistics engine or human scientific acceptance.

## Design decisions

Use a small standard-library extension in `research_pipeline`, exposed through the delivered `skills/README.md` task router. Preserve the frozen extraction skill instructions and all existing runtime closures byte-for-byte. Extend the explicit portable resource list rather than registering another historical compatibility epoch merely for an optional host workflow.

Two inputs have distinct capabilities. Direct V1 extraction records produce source-pinned question/field forms and versioned review receipts; returned answers annotate exact original claims only. They cannot change values or define an unknown mean/SE/n. A correction remains a proposal requiring new source evidence and the existing candidate/correction pipeline. Existing candidate `review.json` inputs produce a field/mapping form whose returned answers append events using `review_decisions.record_decision`; existing materialize/export commands remain authoritative. Do not create another scientific acceptance ledger.

Each workspace copies only validated source assets or the existing validated ledger snapshot, pins immutable files, and supplies a separate editable CSV. Readback checks schema, IDs, immutable cells, original input head, original value/evidence, actor kind, reason, evidence references and external human-record pins. Blank actions remain pending. Source changes invalidate readback; no in-place overwrites. Parse actual CSV fields with a separate JSON payload per field where needed; reversible formula escaping applies only to display cells. Writes use a staging directory and publish only after full validation. A malformed later row must leave no partially published result.

Direct actions are `confirm_transcription`, `reject`, `defer`, `propose_correction`. Confirming transcription does not assert mean/error identity, completeness, study eligibility or analysis readiness. Each selected action requires a signed-in-the-protocol declaration (AI source reference or external researcher record matching workspace fingerprint, question, action, reason). No runtime authenticates human identity. Existing ledger actions and separate field/mapping acceptance are unchanged.

## Scoped check limits

Generate deterministic risk questions from existing fields, explicit conflicts, issues and optional validated V2 inputs. Central/error roles, denominator/unit and analysed n are separate. Preserve every original evidence quote and physical locator. Group exact duplicate questions only when their field value/status/evidence/reason and scientific context match; keep all affected observation IDs. No automatic cross-paper merge.

An optional pinned claim file explicitly binds each alternative claim to one observation/field, its complete context fingerprint and own registered-study source evidence. Compare alternatives only within that exact binding and same field. Match quoted text where the existing reader supports it; missing or failed physical matches are disclosed. Physical match and a declared scope do not certify semantic applicability. Alternate values are review candidates, never accepted field values. Cross-group/depth/time/outcome/unit aliases are not guessed. Hints for mean/SD/SE/CI appear only beside their own quote and never fill a field or scope another object automatically.

## Verification and exclusions

Test blank, partial, stale, duplicate, extra, reordered, formula-like, tampered and moved forms; AI versus researcher declaration; unknown statistics; separate field/mapping gates; corrections and atomic failure. Verify known failures and negative controls: unrelated caption/statistical definition, shared control, distinct seasons/depths, generic versus acid AP and original denominators.

Use all ten previous selected raw-source deliveries without overwriting originals. These papers are now exposed regression cases, not a fresh heldout or human gold set. Produce new workspaces and a per-case gap/conflict report; re-read selected original source locations for known high-risk findings. Exercise actual CSV readback with explicitly labelled AI defer/proposal actions and retain zero human confirmations. Validate existing-ledger human import using synthetic researcher records only, clearly labelled. Retain unknown/error/n/access gaps. Do not claim more numerical recovery merely because a question is categorized.

Out of scope: effect sizes, statistic conversions, raw-data aggregation, new PDF/OCR/graph algorithms, attachment bypass, UI server, thousand-paper scheduler, push, global installation and scientific approval.
