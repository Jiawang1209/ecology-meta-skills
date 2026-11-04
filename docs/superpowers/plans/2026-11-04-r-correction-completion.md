# R correction lifecycle completion implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans, with TDD and independent spec then quality review. Root integrates and commits; no owner commits.

**Goal:** Close the original R1/R2 requirement with a new candidate value, explicit old-decision supersession, fresh acceptance, new materialization/export and portable complete provenance.

**Architecture:** Keep default review1.0 strict keys and bytes frozen. Add explicit correction review1.1 containing one corrected logical field and an immutable predecessor snapshot. Reduce only current-version events; derive R2 correction lineage only for1.1. Existing candidate/reading versions remain supported.

**Tech Stack:** Python standard library; existing immutable review, candidate/linkage and reviewed dataset validators; unittest synthetic fixtures. No actual reference or heldout reading.

## Contract

`init_review(candidates, linkage, out)` stays1.0. Add `init_correction_review(candidates, linkage, predecessor_review, correction, out)` and explicit CLI `init-correction`. Existing record/validate/status dispatch by saved version. One field per correction ledger is the documented scope; same pinned article, paper/DOI, field and logical observation/context, independently replayed old/new source revisions. Article replacement/automatic identity migration is outside this entry point.

1.1 inputs add `correction` to the existing five fields. It contains predecessor `{path: predecessor/review.json, sha256, head_sha256, input_fingerprint}`, old_claim `{decision_id,event_sha256,subject,mapping_id}` and new_claim `{subject,mapping_id}`. Inputs.files contains the exact prefixed parent manifest plus `_snapshot_pins` closure. Hash the complete inputs; max16 predecessor depth and no repeated ancestor fingerprints, symlinks or external path references. Old snapshot bytes never change.

Validate parent current accepted field event and old/new linked mappings, not caller logical labels. Require same paper/article/DOI, field, bound study/observation/comparison/timepoint/group and declared context/strata values/status. New candidate artifact SHA must differ and claimed value/token/evidence/source must actually change. No implicit aliases, unit conversion or context repair. Reject wrong/noncurrent event, cross-object claim, unchanged artifact and status-only revision.

Corrected subject starts unreviewed; first field event must `propose_correction`, with exact `{description,old_decision,new_candidate}`. `old_decision` fully binds predecessor and old claim; `new_candidate` binds new candidate SHA, current input fingerprint and new claim. It remains deferred. New field accept must explicitly supersede current same-subject local event and carry exact `supersedes_decision_ref` to parent claim. Direct accept bypass fails. Defer/reject may intervene only with a valid earlier same-subject correction proposal. Unrelated fields cannot borrow the ref. Fresh mapping accept is separately required; no actor/approval/confirmation inheritance. The corrected candidate+field acceptance applies only to new_claim.mapping_id. Other mappings remain blocked for this corrected field even if freshly accepted, and do not carry its correction ref; unrelated fields retain the original workflow.

For1.1 human confirmations, require the actual external record to bind current `input_fingerprint` as well as subject/action/reason/actor; old receipt with same candidate ID cannot authorize new value. Keep1.0 semantics unchanged. Tests may use clearly synthetic receipt fixtures, never describe them as real humans/reference.

R2 derives new values solely from new candidate, through existing dual-accept and author-direct/role/precision gates. For1.1 only, fields/lineage retain actual new accept ID, old-decision ref and new candidate pin. R2 rederives and compares these. Keep1.0 output shapes and bytes unchanged. Predecessor is provenance, never another current candidate/observation. B1 typed reviewed closure must require explicitly pinned old+new consumed sources; B3 retains correction lineage without doubling observations or elevating H.

## Tasks and verification

Files: modify `skills/ecology-meta-extraction/scripts/review_decisions.py`, `reviewed_dataset.py` with a bounded `review_corrections.py` helper if needed; create `tests/test_review_corrections.py`; update `references/review-decisions.md`, `references/reviewed-datasets.md` and skill route as necessary. Do not restructure unrelated modules. B1/B3 changes only if a demonstrated integration gap requires them.

- [x] Write and run RED for full lifecycle, missing refs/bypass and fixed-input legacy byte compatibility. Use isolated synthetic article plus attachment v1 mean10 and attachment v2 mean12; retain both source versions, separate reading/candidate artifacts and explicit mappings. Baseline old accept+mapping materializes10. New ledger starts unreviewed, proposal0 applied, field-only accept0, fresh mapping accept materializes12 and exports JSON/CSV. Assert old10 bytes unchanged, new accept explicit ref, lineage pins, H0 and analysis_ready false.
- [x] Implement strict saved-version dispatch, new init, exact predecessor closure/replay, same-object checks, proposal/supersedes refs and no approval inheritance. Run `python3 -B -m unittest discover -s tests -p test_review_corrections.py`; new tests must become GREEN without weakening1.0 tests.
- [x] Add negative matrix: incorrect/missing parent head/input/event/candidate refs, noncurrent old decision, direct accept, wrong local supersedes, other paper/field/group/time/context/nonlinked mapping, unchanged candidate/status-only change, old human receipt reused across new fingerprint. 该receipt负例保持candidate ID及subject/action/reason/actor相同，仅input_fingerprint不匹配，避免因subject提前失败而未验证新绑定。 Validate no output publication on rejection.
- [x] Add R2 derivation/exports and exact ref lineage, tamper/stale/restore checks for parent and new sources, missing parent/event/source closure, unknown versions and wrong paths. No manual edits of saved snapshots to create positives.
- [x] True move complete graph with durable before/after pins; original roots unavailable and network instrumented, including validator children. Replay review and reviewed/export; missing predecessor source fails. Instrumentation is not an OS sandbox and matching external runtime is required.
- [x] Synthetic B1/B3 integration: require old+new source pins, reject foreign/omitted source, preserve ref in collection, count only current candidate/canonical observation views. Compare fixed timestamps/IDs1.0 init/record/reduce/materialize/export against baseline code/output, not just a new implementation self-comparison.
- [x] Run focused new/old review/dataset/batch tests, full `python3 -B -m unittest discover -s tests`, no-site focused suite and `git diff --check`. Freeze changed files with byte counts/SHA and preserve RED, failures and final evidence. Independent spec review then quality review; fix findings and repeat affected checks. Root verifies integrated exact files, existing source protection, public docs and commits locally, then resumes actual core10 without a new goal or user permission.

Scientific H stays pending. The complete positive is synthetic engineering evidence, not a claim that a real paper contained an error or that AI decisions are human approval.

验收：22新增synthetic tests；root435全量及22 no-site、独立规格/质量增量复审通过，原quality Q1/Q2及失败保留；[报告](../../validation/2026-11-04-r-correction-lifecycle.md)。任务状态标记为root最终文档更新，生产代码/skill/references七文件保持owner002冻结字节。
