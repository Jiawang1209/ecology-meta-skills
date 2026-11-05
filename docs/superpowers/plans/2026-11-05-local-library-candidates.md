# L2a direct local typed candidates Implementation Plan — draft002

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans for implementation. Root assigns one code/test owner, independent SPEC then QUALITY reviewers, and remains sole shared-doc/commit owner. This document authorizes no implementation by its author. Draft001 is preserved unchanged; draft002 incorporates independent read-only design review.

**Goal:** Add one small direct-PDF/TXT/DOCX vertical slice from already trusted local `file-readings/1` to explicitly typed, source-replayed research-target candidates, independent review decisions, a new provisional data snapshot and portable exports.

**Architecture:** Introduce an explicit local candidate schema handled by a small new module, dispatch it through existing candidate/review/B1/B3 boundaries, and reuse strict candidate-1.1 statistic/token rules. Keep local-library inventory/mapping validation and original audit evidence in main-process admission; worker and portable scientific leaf validators authenticate their own full source/protocol/claim binding without importing `research_pipeline` or claiming L0 mapping revalidation. Do not manufacture a supplement download registry.

**Tech Stack:** Existing Python 3.9+ standard library and current trusted readers; existing Poppler binding for PDFs; unittest synthetic fixtures. No new dependencies, network, OCR, parser, pooling or scheduler.

---

## 1. State and precise scope

Read-only inspection used W=`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree`; RP=`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105`. W HEAD was `b5a924639a66d27e4f9b1a49629c2bd0ce439c46` with root/owner B2 changes present. The B2 final commit is not yet known to this draft. Root must name that accepted immutable commit as **PARENT** and perform section 3 before any L2 production/doc changes. This draft is external to W and changes no W files.

L2a supports only sources whose *existing direct* reader plans are PDF `pdf-layout-lines@1`, TXT, or DOCX `docx-strict-wrapper@1`. A new L2a run uses explicit `source_role='article'|'attachment'`, one unique article occurrence, and an explicit existing V1/V2 target/linkage snapshot. It does not create a study, group, observation or count from file names, source rows or paper IDs. Missing target/schema context remains pending; a deliberately blank, protocol-frozen target observation may be populated only by reviewed source-supported fields.

L2a does not auto-extract every number. The host/model supplies explicit candidate records and mapping assertions for the frozen research target. The bridge validates literal evidence and declared roles, rather than introducing another extraction engine.

L2b remains required for ZIP-member and tabular typed candidates, safely defined local correction/re-admission semantics across claims, and any broader research-target scope. Existing raw/notes ZIP/CSV/TSV/XLSX/XML readers and all legacy candidate paths continue working. A ZIP candidate request in L2a receives an explicit unsupported-typed-scope failure, never conversion to a direct PDF candidate. **Completing L2a does not complete L2 or the active goal.** Queue/1000-job work remains Q0–Q2.

The existing actual B2 evidence is a negative control, not the positive typed demonstration:

- RP/l1b-b2-implementation-001/actual-b-002/raw-summary.json records one `1118.60` token at root ZIP SHA `3e80757a85e06e0b7814038c0082ca42c04f382b7ba026f31fa870e3bb3fbc27`, node N00002, physical page 8/layout line 5; real leaf SHA `69b8b3f49b419f6c970563bd0c1f0e0733839cca3d19d11f1c597da7bcec1f31`.
- Role, unit, n, outcome/group/timepoint and study identity remain unknown; Table S4 column alignment is unresolved. The wrapper is disclosed synthetic ZIP around a real PDF. It has 0 typed candidates/0 canonical observations/no human reference.
- Preserve those bytes and classifications. Do not turn the token into factual mean, SD, SE, n or analysis-ready data; do not rerun saved producers or parsers to inspect it while planning.

## 2. Concrete source facts and the necessary bridge

Current `supplement_candidates.init_candidates/_reading/_paper/validate_candidates` requires `attachment_readers` → contents → supplement registry. It cannot consume `file-readings/1`; this is the missing bridge. `_candidate/_token` already enforce full numeric lexemes, exact fragments, explicit mean/SD/SE role words and `n == analysed_n`; candidate 1.1 requires explicit consistent `value_origin` and local role evidence. Existing count-role checking is weaker than L2a needs: COUNT_FIELDS checks at supplement_candidates.py:337–341 only require nonempty count_unit/scope; the role regex at :356–359 accepts bare n or sample size, and :366–371 only checks the n/analysed_n alias. Therefore legacy 1.1 validation alone does not establish an analysed count. Reuse legacy rules with an additional local-only count guard specified below; preserve old 1.1 behavior.

`file_readings.validate_file_readings` already replays source bytes and current trusted parser with optional actual claim/runtime expectations; `_channels` explicitly enumerates physical channels. No generic recursive JSON text search is needed. A raw reading binding includes job/revision/attempt/paper/protocol/target/source/dependency identity. Same SHA alone is insufficient to select a source occurrence.

`review_decisions._candidate_files` currently assumes `readings/readings.json` plus contents snapshot. `_catalog`, event validation, reduction and append-only heads are mostly candidate-shape agnostic and can stay as they are.

`reviewed_dataset._derive` unconditionally opens `readings/contents/contents.json`, then creates `ATT-*` sources and labels every applied source `attachment`. A direct article candidate would either crash or be falsely relabeled. This is a concrete export identity gap: body PDF source P with field evidence on physical page 2 must remain source P (actual path/SHA and article role), not become a fabricated attachment merely because it entered a candidate sidecar. An attachment with identical SHA to another local occurrence must keep its own occurrence identity and local role as well.

`batch_jobs._typed_replay` currently requires at least one supplement registry. `_file_replay` already carries the actual main-owned expected binding/runtime through a trusted child and preserves critical PDF exceptions. Route the explicit local family through that boundary; do not weaken registry requirements for legacy types and do not swallow PDF critical failures into ordinary rejection.

`batch_collection._derive` assumes a candidates root contains legacy readings. It needs one explicit local dispatch. Its original JSON pointers, namespacing and unresolved scientific identities can stay unchanged.

## 3. PARENT capture and finite compatibility before changing bytes

Root owns new RP/l2a-implementation-001/prechange, or another exclusive new directory recorded in the promoted plan. No plan author or implementation owner runs saved code.

- [x] Name accepted B2 PARENT by full Git commit after its final shared instructions/resources are settled. Record W tree/status, exact whole source allowlist and Git blobs, and all bytes/SHA/size. A dirty later tree is not a substitute for PARENT.
- [x] Before modifying runtime/creator/doc files, run the *current trusted PARENT checkout/export* to produce a bounded source-backed direct non-PDF B1 run, B3 collection and V1 prediction/evaluation fixture, preserving their external receipts, full membership and whole runtime/collection/predictions inventories. Record commands, interpreter, children and true source pins. Close and make the producer unavailable; preserved producer is inert afterwards.
- [x] Capture whole accepted B2 current runtime, collection and predictions/creator closures and actual finite legal pairs. Do not estimate counts from b5, copy only changed-module hashes, infer a Cartesian product, or silently add all old→new combinations.
- [x] Keep every existing `trusted_artifact_profiles` inventory, allowed pair and creator tuple byte-identical as data; append explicit PARENT profiles and only the measured new legal combinations. Existing reports remain original. New module changes current complete closures; exact unknown mixtures must still fail.
- [x] Preserve a source-backed B2 PDF-ZIP accepted run/collection and its current trusted-CLI migration receipts as historical positive raw/notes evidence. L2a does not execute its saved runtime/toolchain or upgrade it to a local candidate.
- [x] Capture old candidate 1.0 and 1.1, review 1.0/1.1 corrections, reviewed export and current finite V1 creator acceptance routes before changing shared validators. Later replay uses current trusted code only.

No `research_pipeline` runtime dependency is necessary for L2a. A five-file package-copy approach was considered and rejected for this slice: all scientific evidence can be authenticated against the already admitted full job/source/protocol, and upstream metadata validation belongs to main. Adding that package would otherwise require real changes to runtime, flat toolchain, evaluator archive and portable resource copying, not merely an import.

## 4. Existing main admission; no new mapping/audit contract

Root/controller uses existing `research_pipeline.library_mapping.validate_mapping(mapping_dir, source_root, expected_mapping_sha256)` before preparing a new run when it claims L0-backed local admission. Save the immutable mapping/library metadata and actual validation receipt as separate external main-process evidence. Freeze the explicitly admitted paper, logical source paths, source_role, bytes/SHA, worker protocol and research target using the **existing** B1 manifest/audit-map staging.

No new `local_library` audit member, mapping-ID leaf metadata, pin-summary schema or research_pipeline runtime import is required. Current B1 `_stage_job` (batch_jobs.py:409–418) checks each logical source mapping's SHA/bytes against its original pin and copies the source to the frozen job. Init reads existing main audit data at :457–468, preserves it at :474, and pins the entire init state at :484. Keep the actual complete existing main-audit-map and init receipt as main-process evidence; do not invent a new receipt format. Workers still receive only their own sources/protocol/trusted scripts. Original paths, full library inventory, map and other papers remain main-only.

The local leaf validator authenticates actual retained scientific source bytes and its full raw job/revision/attempt/paper/protocol/target/source/dependency binding with the current expected runtime. It makes **no L0 inventory/mapping revalidation or map-ID claim**. Candidate provenance records only `kind='user_supplied_local'`, while actual source identity/role remains in the frozen full source pins. Its report explicitly says `local_library_mapping_validation='not_performed'`.

Replacing an external mapping ID alone changes no admitted source bytes, path, role, paper, protocol or target, and this leaf makes no assertion about that ID. A changed scientific source/path/role/protocol/target or claim does matter and must fail the existing full binding check. B1 compares local candidates and reviewed nested raw against the actual main-owned full expected binding/runtime, rather than accepting a worker's self-repinned declaration. This removes the need to compare new map-summary metadata at the leaf. Root may claim a complete L0→L2 example only when its separate actual main mapping-validation evidence supports that claim.

## 5. Proposed APIs, artifact shape and literal rules

Create `skills/ecology-meta-extraction/scripts/local_candidates.py`. Proposed public APIs:

```python
init_candidates(raw_path, out)
validate_candidates(path, *, expected_binding=None, expected_runtime=None)
snapshot_files(path)
source_document(path, node_id)
```

`init_candidates` returns NEW_DIR/candidates.json, validates raw with current trusted code first, copies exactly its validated reachable files under `readings/`, and publishes atomically without overwrite. `snapshot_files` returns the exact `(portable_name, verified_path, sha256)` allowlist used by review copying; it performs full validation. `source_document` returns only a verified document/source view, never a caller-controlled path to execute. Private helpers may share one validation pass internally; do not replay PDF once per field.

Local candidate top-level exact keys:

```text
candidate_version = 'local-file-readings/1'
readings = {path:'readings/file-readings.json', sha256:SHA}
provenance = {kind:'user_supplied_local'}
paper_id, article_sha256, doi
coverage, candidates, mappings
review = {status:'ai_unreviewed', human_reviewed:false}
analysis_ready = false
```

`paper_id` and nullable `doi` derive from the raw binding. `article_sha256` derives from the one *explicit* article source occurrence, not a filename or any convenient body. Every admitted source must have a supported direct plan and role; reject ZIP/tabular/XML/unknown plans for this new family before copying output. Legacy readers are unaffected.

Document identity is deterministic and source-occurrence specific:

```python
node_id = 'D-' + batch.fingerprint(source_pin)  # full 64 hex, not SHA-only
reading_id = batch.fingerprint({'raw_sha256': digest(raw_path), 'source_pin': source_pin})
document_sha256 = source_pin['sha256']
```

Full source_pin includes logical path, SHA, bytes and frozen source_role/source_version. Equal bytes at different logical paths do not collapse. Coverage has one explicit entry per actual direct source occurrence, using existing coverage states/reasons/review. Candidate/mapping IDs retain existing per-artifact uniqueness rules.

Candidate bodies/fields/mappings retain the current strict candidate-1.1 shapes: context `(outcome,group,timepoint,unit)+linkage.STRATA`; numeric `central,plus_minus,mean,sd,se,n,design_n,sampled_n,analysed_n`; explicit role/summary_kind/dispersion_kind; literal raw_text/evidence; original numeric tokens and explicit `value_origin`. AI candidate/mapping reviews are `unreviewed`; top-level creation remains explicitly AI. No inherited human confirmation.

Evidence retains the existing evidence_id/node_id/document_sha256/reading_id/scope/ref/quote/optional quote_start convention. For the local family, `ref` is exactly the trusted `_channels` locator for one direct source, including PDF `pdf_page_line` with exact positive-int physical_page and line_number. Match locator using canonical JSON with actual types; `True`, `1.0`, unknown keys and stringified page numbers never alias page 1. DOCX uses physical body/table coordinates and never invented pages. TXT uses original direct line channel, not a PDF-shaped synthetic ref.

Add keyword-only `resolve_evidence=None` to shared `_candidate` and `_evidence`. Legacy calls keep the original resolver. Local resolver returns the same private verified text/context/eligibility structure expected by the strict 1.1 validator, derived from raw source replay. Call shared validation with strict 1.1 semantics internally; do not expose local artifacts as legacy reading/candidate 1.1. Public dispatch remains `candidate_version='local-file-readings/1'`.

For this slice numeric evidence is direct PDF/DOCX/TXT only; all reported numeric tokens use one contiguous fragment and exact complete printed lexemes. Reject multi-fragment joins in the new family; old reviewed joins remain intact. Numeric booleans/nonfinite values, cropped signs/decimals/exponents/suffixes and mismatched values are rejected. Preserve unknown central/± separately; mean/SD/SE still require explicit same-document local role words. Group summary counts require strict explicit role evidence, positive integer, count_unit and scope. n only aliases analysed_n. The new local-only count guard below is mandatory; the generic legacy1.1 n regex is insufficient. No arithmetic, SD/SE conversion, aggregation, row-count n or guessed scientific identity.

### Local-only analysed-count guard

Static counterexample from independent review: source `Design n 3 plots per group.` plus replayed token3, host-declared group_summary, paired analysed_n=n=3, count_unit='plots' and scope='per group' can satisfy existing 1.1 checks. `_worksheet` is None for direct text, so same-document bare n role evidence passes. No code or tests were executed to establish this static counterexample. L2a must reject its analysed_n/n claims even if an AI accepts both decisions. Source design_n may be retained when its explicit design meaning is supported; it must not populate analysed_n/n.

Keep this guard inside `local_candidates.py` after shared strict1.1 validation, before publishing any local package. Do **not** change the generic legacy1.1 count regex or historical candidate acceptance. For each local reported analysed_n or n:

- Resolve the actual single numeric token span and role_evidence through the same source-occurrence/physical-channel resolver; a role statement about another number or source cannot qualify this count.
- Require source-explicit analysed/analysis/final-included count wording tied to this exact count token, with explicit literal counting-unit and scope in the same supported clause. For the deliberately narrow first slice, accept dedicated direct physical clauses of the form `[Analysed n|Analyzed n|Analysis sample size|Final included n|Final included sample size] [optional '=' or ':'] TOKEN COUNT_UNIT SCOPE`. Labels are matched case-insensitively, TOKEN must be the actual exact scalar lexeme/coordinate, and COUNT_UNIT and SCOPE must each match the field's nonempty literal source text. Use source-provided 'plots', for example; do not silently singularize or convert it to 'plot'.
- Determine clause boundaries from the **full replayed physical channel**, not a cropped quote that could hide `Design`, `not` or another count. Only channel start or an explicit semicolon boundary may start this narrow supported clause; sentence/prose/layout cases outside that grammar remain pending for this slice. Reject a conflicting design/sampled label, negation, intervening other count, ambiguous repeated count, or role proof that describes a different physical count. Do not rely merely on finding an analysed word anywhere in a long quote. Multiline/complex tables and plural normalization are outside this initial count guard.
- Bare `n=3`, `sample size=3`, `Design n 3 plots per group`, sampled-only counts, or analysed count without source unit/scope cannot become reported analysed_n/n. Preserve the lexical value as a raw note/pending field and its explicit unresolved question; an accept event cannot make an unreported field eligible. A source-supported mean-only candidate remains useful when n is pending.
- n and analysed_n must point to the same eligible count proof/token/unit/scope, as well as satisfy the existing alias-value/status checks. A separately reported design_n/sample count is kept in its own tier. New local count validation is still a bounded literal guard, not authentication of experimental independence; semantic/human review remains pending.

Required positive local fixture: a dedicated physical line `Analysed n = 3 plots per group` with exact token3, count_unit='plots', scope='per group', and role evidence covering that actual same clause. Required negative fixtures include design n, bare n, sample size, missing unit/scope, swapped nearby design/analysed tokens, negated analysed wording and a cropped quote hiding the design label. A positive mean-only fixture with unknown n must still validate and export its supported mean without inventing n.

For an explicit target, freeze `target_frozen_from_manifest` as the same scientific-content snapshot used by `target_content_sha256` (omit only registered source paths), and set protocol/job target_canonical_json_sha256 to that exact canonical hash. Local compare checks the actual linkage's target scientific-content hash against raw binding before `_bind`; missing target pin is a needs-input failure for this family, not a guessed target. Preserve existing `_bind` source SHA, paper/DOI, observation/group/context and unknown/alias checks. A declaration is still not proof of experimental independence.

## 6. Existing adapters and return contract

### Shared candidate/review/export dispatch

- `supplement_candidates.validate_candidates`: recognize the local version first and delegate; keep legacy 1.0/1.1 validation literally selected by its existing branches. Do not make `init_candidates` silently accept local raw input; the new explicit module/API is required.
- `supplement_candidates.compare_candidates`: use common validation output; local branch verifies raw target pin, then existing `_bind` and comparisons. A local snapshot source helper supplies article identity without a supplement registry.
- `review_decisions._candidate_files`: dispatch the local version to `local_candidates.snapshot_files`. Keep immutable candidate bytes, exact evidence subject catalog, input fingerprint, decision heads and source snapshots. Existing `init_review`, `record_decision`, `validate_review`, `reduce_decisions` APIs and event schemas remain unchanged.
- `reviewed_dataset._derive`: dispatch source resolution instead of unconditionally opening contents. For local candidate fields export the actual copied root source file SHA and a locator preserving the direct physical ref. Record `local_source_pin`/source role in fields and lineage. For article evidence reuse the explicitly mapped existing article source ID only after the full local source occurrence/role has been resolved and the registered target SHA matches; retain its actual relative retained source path. `_bind` at supplement_candidates.py:470–472 checks mapped source membership/SHA but does not prove article role. Explicit conflicting target source_type/source_role (for example attachment against the actual article occurrence) must fail even when bytes have the same SHA. An absent legacy target role remains declaration-only and carries the verified local_source_pin provenance; do not infer an attachment or claim authenticated original target role. Do not label body evidence attachment. For attachment evidence create an occurrence-specific stable source ID derived from the full source pin, set source_type='attachment', and retain the actual source bytes. If an ID collides with a different role/identity, fail. Preserve source_role='article' on local body source metadata; its source_type may be explicitly 'article' rather than an invented attachment.
- Export physical PDF page to the V1 evidence page field; keep locator JSON as well. DOCX/TXT evidence retains locator and quote without inventing a page. Immutable base target, old values, candidate first draft and prior decisions stay byte-identical.
- Only accepted field AND its explicitly accepted mapping may enter a new provisional extraction; existing precision/origin/count/blocker rules remain. A context blocker stays visible even when existing materializer permits a provisional field. `analysis_ready=false`, observation review, issue lists and human-pending remain unchanged.
- Local review 1.1 correction entry is explicitly rejected with a clear unsupported-local-correction error in L2a before output publication; old correction behavior is unchanged. New independent review/output versions and ordinary decision supersession remain available. Do not accidentally route local candidates through `review_corrections._logical`'s legacy contents resolver.

### B1/B3 dispatch without relaxed trust

Extend `batch_hostworker.replay_artifact(path, *, expected_binding=None, expected_runtime=None)` with explicit local candidate schema dispatch and a schema-aware reviewed root dispatch. For local reviewed roots inspect only the existing fixed reviewed manifest → review inputs candidate path, resolve its raw root safely, and validate actual expected binding/runtime **before any source parser replay**, then validate the reviewed derivation. Never choose a validator from artifact metadata. Return an explicit artifact_type (`candidates` or `reviewed_dataset`), exact reachable_files and existing source coverage/all_sources_read derived from physical raw reads. Enumerate the reviewed snapshot with the same fixed manifest/review input/event/confirmation closure already used by B1's reviewed branch, not arbitrary nested path prose. Candidate existence does not prove exhaustive target absence; keep target_data_presence unknown in L2a.

In `batch_jobs._result_check`, explicit local candidate/reviewed roots use the trusted file-replay child boundary; legacy roots retain `_typed_replay` registry enforcement. B1 uses its existing full main-owned expected binding/runtime. Nested local raw binding must equal the actual active claim, including source path/SHA/role, protocol, paper, revision, attempt and dependency fingerprint. Ordinary local mismatch rejects; PDF binding/cleanup critical failures preserve B2's current no-publication/no-head-advance rules. No blanket graph walker or metadata-selected validator.

Keep the existing `batch_hostworker.finalize_return(run, job_id, artifact_path, *, job_status=None, failures=None)` signature. Its current blocker is concrete: the schema→kind map admits only `file-readings/1` and `semantic-notes/1`, and `replay_artifact` has the same two-schema guard. Extend that **known schema dispatch**, not the coordinator API. The existing function already pins all output files and B1 already checks all supporting files against a reachable typed closure.

One final local reviewed root is enough. Its retained review snapshot reaches candidates → raw/protocol/source bytes. Set the new job's explicit requested_artifact_types to `['reviewed_dataset']`; otherwise the old default extraction request `['candidates']` would correctly remain unsatisfied by a root whose artifact_type is reviewed_dataset. Do not add an implicit contained-kind success rule just to bypass that contract. Derive source_coverage/all_sources_read from the nested raw root; all source processing can succeed while scientific status stays pending_human. Unknown field/context coverage never becomes a claim of target absence or scientific completion.

Use existing explicit output APIs to keep intermediate first drafts outside the final worker return directory:

```python
raw = file_readings.read_files(payload_path, external_stage / 'raw')
cp = local_candidates.init_candidates(raw, external_stage / 'candidates')
rp = review_decisions.init_review(cp, target_linkage, external_stage / 'review-v001')
# Independent decisions use existing record_decision(..., out=NEW_REVIEW_DIR).
reviewed = reviewed_dataset.materialize_reviewed(final_review, worker / 'output/reviewed')
result = batch_hostworker.finalize_return(run, job_id, reviewed)
```

Here `external_stage` is a new, explicit, host-owned RP evidence directory outside W sources and the actual user library; the controller owns it. `read_files(payload_path, out)` already accepts an explicit output path and validates the own-source payload. The convenience `run_payload` always writes output/raw, so do not use that convenience for this staging flow and then leave an unrelated intermediate root in worker/output. Intermediate raw/candidate/decision bytes stay sealed in external evidence, and the final reviewed root contains their complete verified snapshots. Never remove first drafts merely to satisfy result membership.

Keep the original extraction claim open across this sealed draft → independent AI decisions → final materialized snapshot flow, then accept only the final reviewed root and B3 collect. This authenticates the nested raw against the same actual claim. JSON/CSV exports are new self-contained external snapshots from the accepted reviewed root. After closure, further append-only review/materialize/export snapshots may be created externally; admitting them as a *new* B1 claim requires an explicit later cross-claim contract, not a repin workaround. No new multiple-root API is required.

B3 `candidates` adapter checks the local version and adapts its actual nested raw as `file_readings`; records candidate/mapping/coverage with original pointers, pins and review state. Preserve unresolved scientific identity and namespaced records. Local reviewed roots adapt the same retained local candidate path. No inference that shared source hash/paper means shared study, independent replication or cross-paper identity.

Add the new module to exact portable `tools/build_skill_bundle.py` resources; update complete current instruction profile only after root finalizes instruction docs. No `research_pipeline` files need to be copied into runtime/toolchain for L2a.

## 7. Ownership and staged tasks

Proposed implementation boundary for root to refine during promotion; this draft assigns no ownership and requests no approval:

- Create `skills/ecology-meta-extraction/scripts/local_candidates.py`, `tests/test_local_candidates.py` and `tests/test_l2_local_compatibility.py`.
- Narrow modifications: `supplement_candidates.py`, `review_decisions.py`, `reviewed_dataset.py`, `batch_hostworker.py`, `batch_jobs.py`, `batch_collection.py`, `trusted_artifact_profiles.py`, `review_corrections.py` (local guard only), `tools/build_skill_bundle.py`, and directly corresponding tests when a specific assertion genuinely needs extension.
- Protected: physical readers (`file_readings.py`, `attachment_readers.py`, `direct_pdf_reader.py`, `local_zip_reader.py`, DOCX/TXT parser logic), L0 `research_pipeline`, old fixtures/real10/actual B2 bytes, scoring/evaluation rules, scientific source files. A demonstrated impossibility must be reported to root before widening.
- Root owns GOAL/README/SKILL.md/reference docs/promoted plan/validation/development log and all commits. Changing instruction docs changes runtime identity: settle them before final complete profile measurements.

Tasks, in dependency order:

- [x] Root completes section 3 PARENT capture and validates its external receipts independently.
- [x] Owner adds the direct local fixture and schema/token/location/identity tests below; save RED output before module implementation.
- [x] Implement local raw-to-candidate package plus narrow shared evidence callback; run candidate/location tests GREEN.
- [x] Add actual full binding/runtime checks and B1 explicit local single-root return dispatch; save real mismatch RED first, then GREEN.
- [x] Add review snapshot allowlist/source resolver/export identity, preserving field/mapping rules; run review/export RED→GREEN.
- [x] Add B3 local adaptation and current portable resource/profile changes after root finalizes instruction docs; validate only finite historical routes.
- [x] Root executes the bounded real direct-source demonstration only after synthetic tests pass and sources/target are frozen. Implementation author does not choose scientific labels solely to produce a green output.
- [x] Independent SPEC and QUALITY reviews inspect source plus evidence separately. Root resolves findings, reruns affected checks, then owns acceptance/docs/local commit. No push or installation.

## 8. Meaningful RED/GREEN tests and evidence

Run only approved focused suites during implementation; full regression belongs to root's final acceptance window. These are proposed commands, not tests executed by this planning author:

```sh
python3 -B -m unittest discover -s tests -p test_local_candidates.py -v
python3 -B -m unittest discover -s tests -p test_supplement_candidates.py -v
python3 -B -m unittest discover -s tests -p test_review_decisions.py -v
python3 -B -m unittest discover -s tests -p test_reviewed_dataset.py -v
python3 -B -m unittest discover -s tests -p test_batch_jobs.py -v
python3 -B -m unittest discover -s tests -p test_batch_collection.py -v
python3 -B -m unittest discover -s tests -p test_l2_local_compatibility.py -v
```

Repeat the focused family with `-S` and record optional dependency skips honestly. Do not run tests from preserved runtime, archive toolchain, saved implementation or producer.

Required fixture: a synthetic direct article TXT/DOCX or fake-bound PDF reading with explicit literal context and role lines, for example `Control final response; unit mg/kg; mean 10; SD 2` plus a dedicated line `Analysed n = 3 plots per group`. Freeze an existing explicit target with unknown mean/SD/n before candidate creation. Use existing fake PDF tools for page/type/critical-error unit tests; fake-tool successes do not count as real PDF evidence. Each numeric token is an exact source span. All actor declarations in tests are explicitly synthetic.

| Test / actual behavior to establish | RED and expected GREEN |
| --- | --- |
| init_direct_local_without_registry | New API initially absent; GREEN creates self-contained direct package with zero URL/search/download fields, unreviewed candidate state, exact raw source closure and no supplement registry. |
| explicit_typed_summary_then_versioned_export | Initial local dispatcher/contents assumptions fail. GREEN retains exact mean/SD/analysed_n/n tokens and role proof; no field applies until both field and mapping are accepted; a new provisional extraction/JSON+CSV export validates, base/draft/old ledger unchanged. |
| body_and_attachment_export_role_and_occurrence | Current materializer falsely assumes attachment. GREEN article keeps mapped article source identity and real source bytes; attachment gets distinct role/ID; equal SHA at different paths and roles never selects the wrong source; exported locators retain actual page/line or DOCX/TXT ref. |
| unknown_pair_never_promoted | A literal `1118.60±71.84` without role/group/unit/n proof may retain central/plus_minus or pending evidence; attempts to assign mean/SD/SE/count without direct role evidence fail, and AI accept events cannot synthesize missing fields. Use an independent synthetic text fixture for runtime tests; B2 actual remains unchanged inert negative evidence. |
| lexical_and_location_mutations | Crop `-1.20e-3` to `1.20`, omit exponent/sign, shift quote occurrence, change page/line/cell to bool/float/string, substitute source path with equal SHA, or mutate raw text and repin editable JSON: all reject from trusted physical source identity. Source bytes and B1 heads compared before/after. |
| target_and_claim_mutations | Wrong target hash, paper, role, source occurrence, protocol SHA, revision, attempt, runtime or dependency fingerprint rejects despite internally repinned candidate; full actual claim must match. |
| existing_main_admission_without_new_leaf_map_claim | Existing main audit/init closure remains pinned separately. Leaf candidate has no mapping-ID or inventory-pin schema and reports local_library_mapping_validation=not_performed. Changing actual source path/role/paper/protocol/target/attempt with repinned output fails full expected binding/runtime. An external map-ID rename alone is not scientific-source mutation and is outside leaf claims. Old audit maps/runs remain accepted unchanged. |
| local_count_wording_tied_to_actual_token_unit_scope | Legacy1.1 static Design n3 counterexample is rejected only in the new local family; bare n/sample-size, missing unit/scope, wrong adjacent count, negated label and cropped quote fail analysed_n/n even after AI accepts. Explicit same-channel Analysed n = 3 plots per group succeeds; a mean-only candidate with n pending remains valid. Historical1.1 acceptance is unchanged. |
| count_tiers_and_numeric_origins | design_n/sample rows never become n; n without analysed_n or differing token/proof/unit/scope fails; raw observations/correlation/model stats cannot become group summary; researcher_interpretation/digitized_estimate are not author_direct reported V1 data. |
| review_ai_not_human | Actual first slice AI decisions retain ai actor and empty human-confirmed scientific view; human declaration unit fixtures stay marked synthetic. Old review heads stay fixed and stale inputs fail rather than repin. |
| explicit_deferred_formats_and_corrections | ZIP/tabular/XML new local typed requests and local correction-1.1 entry fail before publication; their existing raw/notes/legacy candidate/correction routes continue passing. |
| pdf_critical_replay_boundary | Binding/tool/interpreter identity changes and cleanup errors during nested local candidates/reviewed replay preserve existing B2 exception class and no accepted directory/head mutation, including trusted child transport. |
| one_reviewed_root_has_full_reachable_closure | Existing finalize signature accepts only final reviewed root; nested candidate/raw/protocol/source/event/confirmation closure is fully pinned and replayed. An extra unrelated raw directory, secret file, missing source, symlink, overwrite or partial copy rejects. The original external draft remains intact; no output deletion is used as a test fix. |
| true_move_and_finite_compatibility | Move complete new B1 run/B3 collection/reviewed export/portable bundle, make original sources/worktree/producer unavailable, use current trusted CLI under no-site/no-network guards, and verify pins/types/lineage. Known whole PARENT profiles pass; missing/helper/mixed/new unknown profile and fabricated creator tuple fail. |

Evidence logs save every initial RED/failure and repair separately. Record before/after source and old artifact SHA/size/identity; do not update old golden data or baselines to hide regressions. Count semantic field assertions separately from physical parsing coverage and accepted artifact counts.

## 9. Bounded actual direct-PDF demonstration and acceptance labels

Root selects one already authorized real local article/attachment copy with genuinely explicit target-relevant role/context evidence. Freeze source manifest, local mapping/inventory pins, target and reader limits before init/claim. A direct real PDF text token with explicit role wording is enough to test a typed field; SD/n are not mandatory if unsupported. Never choose an ambiguous token and label it mean just to satisfy a count. If the current authorized soil PDF cannot support any unambiguous typed field, retain that failure/gap and use another already permitted bounded source or a clearly synthetic engineering example; actual real typed acceptance then remains pending rather than fabricated.

The engineering example must preserve:

1. Real parser/current runtime/tool identities and original source invariance; zero downloads or global installs.
2. A first draft sealed before independent review; source spans and research target are visible; one independent source-first AI read kept separate from assisted review where exercised. No human identity or accuracy manufactured.
3. At least one actual local typed field accepted by existing rule/evidence checks, an explicit target mapping, append-only field/mapping decisions, a new provisional extraction plus exact Decimal sidecar, JSON/CSV exports and lineage back to the original target/draft/decision head/source pins.
4. B1 acceptance, B3 records/review queue, complete portable closure and true-move current-trusted replay, with sources and producer exports unavailable at old locations. Guards are instrumentation, not an OS sandbox.
5. All unsupported/unknown fields and unresolved group/unit/count/context questions retained. No aggregate absence, independence, comprehensive extraction, analysis_ready or scientific accuracy claim.

**Engineering L2a acceptance:** narrow direct local source→typed candidate→independent AI decision→new provisional version/export is source-replayed, B1/B3-admitted and portable, with legacy finite compatibility maintained and independent SPEC/QUALITY PASS. If only synthetic typed evidence exists, explicitly label `synthetic_typed_engineering_pass; actual_real_typed_pending`.

**Scientific/human status:** formal study protocol/eligibility, actual researcher review and independent human reference/accuracy, Table S4 alignment and experiment independence remain H pending unless separately supplied and validated. AI review does not close H. Real10 remains 9partial/1needs_input/815 AI notes/0typed/0canonical. Existing B2 remains its original partial lexical-note evidence.

## 10. Remaining decisions and genuine blockers

- **Pre-implementation blocker:** root must finish B2 and freeze the final accepted immutable PARENT before L2 code/instruction changes and compatibility capture. This is sequencing, not a request for user approval.
- **Real scientific evidence blocker:** this read-only plan does not establish a source-supported real typed target. Selecting/checking actual direct-source evidence is a bounded later root task. Lack of human reference remains H pending, not an engineering excuse to invent values.
- **Proposed resolved design:** use existing main admission/full B1 init/audit provenance and actual expected binding/runtime, with no new audit/upstream schema or research_pipeline runtime copying; require explicit direct source role/target and a local-only analysed-count/unit/scope guard; preserve actual article source identities and reject explicit target-role conflicts; use one original active claim for first vertical slice; defer local cross-claim correction/re-admission to L2b.
- **Root promotion note:** freeze the target scientific-content snapshot and narrow local count grammar above with accepted B2 PARENT. This is continuation within current authorization; no code owner is assigned here and no approval request is made. If existing code makes a proposed boundary impossible, report the exact failing call/test and narrow alternative before expanding the eventual implementation scope.

## 11. Root promotion — actual immutable PARENT and completed prechange gate

Root binds literal PARENT=`6fcef0c06a9081c0c370d93732dfd3cc3924598e`, the accepted B2 local commit; R and W were clean at it. This supersedes the draft-authoring b5/pending-parent context in section1 without altering preserved external draft002. Independent design review002 is READY; capture review001 is PASS/READY (10150B/SHA0fb842517416cc7128d00604f762fde89c4d60e0e857b3a68b0915042769f24e). Root actual evidence is `work/research-scale-20261105/l2a-implementation-001/`.

Before any L2a production/tests/instruction mutation, root exported and verified all98 literal Git blobs and whole parent closures48/35/36=119rows49uniqueSHA. Normalized runtime/collection/predictions SHA are0b32f470ce2c0dfc892fc67f81e56263cf5cfb9ae4a6dc5609d468b267c418a9 /783c6250720be6e17ac7de932a16618b10a1997a4c8825e555177a0fa08c2a76 /143c74f3b007f70a5352df1257fa15f7ce5006acb0edfc1125055062d39bde4d. Complete oldauthority1043/130/8/13 remains unchanged; exact24disjoint newpairs and one parent creator produce1162historical rows/154pairs/9creators. Whole inventories and pairs are data in prechange; no guessed Cartesian authority.

Accepted capture-attempt004/production contains source-backed synthetic directTXT raw+notes/B1run108/B3149; sameB1-derivedprediction147/evaluation187. Evaluation externalreceipt is SHA60a98459b4bf172c8664040a5a75f9cec45d6351fc344bfcfaa274ba84fa9d5b/62192B, no reference/human/scientificaccuracy. The legacy factory genuinely rejects direct raw with no output. Eighteen actually constructed candidate1.0/1.1, ordinaryreview1.0, correctionreview1.1/proposal/accepted, materialized and JSON/CSV roots preserve source chains and all-AI synthetic actors. Correction predecessor sources/heads/products remain immutable. Original trusted export path is absent; preserved export is inert. Earlier attempts001(uname guard),002(existingTMPDIR beforeproducer),003(file guard) remain, with failed source/logs/reasons; only root harness changed, no product change. Corrected fourth capture records Python-S, network auditing and legitimate stdlib platform probes; instrumentation is not an OS sandbox.

Root and independent reviewer verified all98 current/export/Git bytes, complete graphs/receipts, exact authority and source versions without executing preserved code. `prechange/b2-accepted-reference.json` retains unchanged accepted B2 realPDF/syntheticZIP raw/notes run108/B3149 and historical current-CLI receipts; B2 remains0typed/partial, with no new PDF parse. `root-prechange-verification-v001.json` and `prechange/capture-summary.json` record the actual completed gate.

Root GO is a separate external receipt written after promotion/instruction freeze. Source/test owner is `/root/l2a_source_owner`; root alone owns shared docs, two instruction MDs and commits. Allowed existing code is the nine files in section7 plus new local_candidates.py and the two named focused tests; minimal directly affected existing tests may project their preserved historical cohorts or update measured bundle resource counts, while new whole-authority tests enforce1162/154/9 exactly. All physical readers including file_readings.py, evaluator/scoring, research_pipeline and source bytes remain protected. Owner preflight identified review_decisions' broad ValueError handler as a possible local PdfBindingError swallow: preserve an actual scoped RED first, then only a narrow critical rethrow inside the owned dispatcher if confirmed. This grants no protected-engine expansion.

Root settles13 current instruction pins before implementation/profile synchronization. Implementation follows the reviewed architecture and ordinary choices under existing user authorization; no additional user approval is needed. L2a actual/full regression/SPEC/freshQUALITY/localcommit gates remain unfulfilled by this promotion. L2b and the larger goal remain active; H remains externalpending.

## 12. Final QUALITY Q1 and renewed source version

Final QUALITY001 found a concrete local-only gap after the first frozen825/full/actual round: a contiguous printed annotation such as12.50abc could be selected as12.50 and accepted through review/export. Report001 FAIL and its exact public-API reproduction remain immutable. Root authorizes a narrow local full-supported-token endpoint guard and regressions, preserving shared legacy1.1 behavior and all physical readers. Complete annotation tokens12.50a/abc remain supported under the existing numeric-plus-ASCII-letter TOKEN grammar. Percent is unit context outside that annotation grammar: preserve% in source quote/unit evidence, never silently rescale percentage/proportion; general unit semantics remain reviewer assertions. No shared TOKEN/parser or percent behavior change is authorized.

Owner suffix-handoff002 records only local_candidates.py and test_local_candidates.py changed,69 affected normal and69-S (one optionalPillow skip) green. Root must renew sourcefreeze/full/actual/current migrations/bundle/SPEC/QUALITY against v002 without registering a dirty intermediate alias. The previous frozen artifacts, first draft/source-first report, review/export and all failure evidence stay untouched and are not substituted for renewed final-source evidence. All13 instruction pins stay unchanged. Sourcev001/v002 represent engineering retries on the same paper/target, never additional independent experiments.

## 13. 最终工程出口

v002最终828双模式、重新封存真实候选/独立source-firstAI/复核导出、43历史路线及当前完整包55文件迁根均通过；SPEC002与QUALITY002 PASS。第一轮Q1 FAIL和全部旧数据保留，不注册中间alias。详细实测、限制及本地Git收据见[验收](../../validation/2026-11-05-local-library-candidates.md)。L2a交付后继续L2b，整体goal/H不提前完成。
