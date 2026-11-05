# L2b local typed closure — implementation plan

> Root owns capture/docs/commits; one writer, independent SPEC/QUALITY. Planning only.

**Goal:** ZIP/tabular typed extraction, portable review/export and safe cross-claim corrections/reuse; preserve history/experiment uncertainty.

**Architecture:** Existing B1/readers plus adapters; no parser/coordinator/network/install.

## 1. Accepted parent, pending capture

W=`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree`; RP=W.parent. No imports/tests/product/parsers/Git/capture/W writes.

**PARENT=`b85ad3f1daa67857f6d5e814aecea2d408505eee`:** accepted L2a, source unchanged. **Capture pending**; metadata alone is insufficient. Verify Git blobs/whole inventories/finite pairs/creator routes/actual packages/receipts independently. No dirty alias; draft001–003 preserved.

**Actual RED:** root capture001 passes local `/1` candidate→AI review→materialize→B1→B3; freeze_predictions then raises `ValueError('Unsupported candidate version')` at evaluator:_field_view:269 (only1.0/1.1). Preserve RP/l2b-implementation-001/capture-attempt001/{producer.stderr,producer-request.json,production}. Product adapter gap; no local V1 freeze pass. Root captures this negative plus positive legacy-fixture V1; full capture pending.

Capture candidate/review/export/B1/B3/suffix; preserve legacy bytes/authority. Saved code inert; append measured whole profiles/finite pairs.

L2a stays direct PDF/TXT/DOCX + one active-claim root; L2b requires all gates. H remains pending. Reruns/corrections/sourcev001/v002 are versions, not independent samples.

## 2. Ownership

Owner: local_candidates; new local_candidate_sources/local_tabular_proofs/local_admission_transport; narrow supplement_candidates/review_decisions/review_corrections/reviewed_dataset/batch_jobs/batch_hostworker/batch_collection/trusted_artifact_profiles, tools/build_skill_bundle.py and §5a. Extend corresponding tests/test_l2_local_compatibility; new test_local_candidate_sources/test_local_tabular_proofs/test_local_readmission (.py). Root owns docs/commits.

Protect physical readers/research_pipeline/sources/old artifacts. Root permits only evaluator `_field_view` local input recognition/representation/necessary input helper (§5a); scoring/effects/tolerances/policies/metrics frozen. L0/main proof remains main-owned; no audit/runtime dependency; leaf mapping validation not_performed.

## 3. Frozen roles, occurrence identity and source bytes

Add candidate_version=local-file-readings/2; init version argument keeps its historical default. Preserve raw file-readings/1/physical metadata. Freeze worker-protocol/1.target.local_source_occurrences before init/claim:

```
{root_source_path, member_chain, sha256, bytes, source_role}
```

Root selects own pin; chain=[] means direct, otherwise exact selected frozen ZIP chain. Match SHA/bytes. Sorted unique entries cover all direct sources/selected leaves; exactly one article. Roles article/attachment; ZIP root container is never inherited scientifically. Direct roles agree with pins. Unselected/unsupported stay gaps. Main preclaim and `/2` replay validate this.

Article SHA is verified article **leaf** SHA, never root/first leaf/filename/equal-byte sibling. Occurrence=full root pin+chain+leaf SHA/bytes+role; node=`D-`+full fingerprint(occurrence), reading ID=fingerprint(raw SHA+occurrence). Retain root/node provenance; equal-byte occurrences stay distinct. Recompute `/2` views from raw/protocol.

**Before linkage/review:** main verifies inventory A against expected root/source pins and retains the selected article leaf in new target sources. Freeze source_id/leaf SHA+bytes/article role/full local_source_occurrence in target before claim. Match protocol occurrences to own pins **and frozen plan/selected chains**, with direct-role agreement. Actual article path must point to leaf bytes before linkage.assess/compare/init_review: extraction.validate hashes it; _bind requires article_sha256. Root bytes/leaf SHA reject.

After member retention, new target/linkage may relocate only source.path to the verified leaf, updating extraction pin while preserving target_content_sha256 (paths alone omitted); preserve original target. check_target compares mapped source_id/full occurrence/role/leaf SHA to trusted raw root+chain and actual target bytes. Equal SHA cannot substitute a sibling. Review-bundle physical dedup may share bytes, never source rows/occurrence metadata. Changed occurrence is not relocation.

**`/2` replay seam:** raw.validate_file_readings(replay=True) already inventories ZIPs without returning leaf bytes; never follow it with another inspect_archive. Enumerate all raw roots (§5); existing validate_file_readings(replay=False,expected_binding=...,expected_runtime=...) checks closed files/source hashes/headers/plans only. Compare binding/runtime/plan canonically to main expectations too. Header validated/replay_performed/raw_parse_verified remain false; stored all_sources_read/field claims are untrusted.

After **all** headers pass, `/2` replays every entry: direct uses unchanged file_readings.parse_file(source,entry,runtime=runtime); ZIP uses existing local_zip_reader.read_zip with capturing leaf_reader holding body/request/index, then unchanged file_readings._zip_leaf_reader(body,request,index,source_pin=root_pin,runtime=runtime). read_zip calls inspect_archive once/root and verifies all selections before callback. No physical edits/monkeypatch/new parser/second inventory. batch.canonical compares returned versus retained raw_parse for **every `/2` format**; never legacy structural== shortcuts.

After every comparison, create a separate `/2` proof with validated/replay_performed/raw_parse_verified=true; recompute all_sources_read from replayed status/complete. Never relabel header report. Preserve partial/read_error, PDF critical exceptions/budgets. If ZIP error drops selected_documents, discard tentative bodies; no views/copy/publication before full proof.

source_views(verified_context,candidate_root)/copy_member_sources(verified_context,stage) share this operation-local proof/captured bytes. Match root/chain/node/leaf SHA/bytes/format to replay; retain members/<occurrence-fingerprint>.<format> outside readings/. Recheck pins/allowlist/bytes before copy/publish. No per-field replay/persistent cache. Later operations replay/pay budgets afresh; test one inventory/root/pass. `/1` validation/report stays unchanged.

snapshot_files/review/export include members/. ZIP article export uses mapped article ID, verified leaf path/SHA/full local_source_occurrence; attachments use full occurrence IDs. Root bytes with leaf SHA reject. Raw/notes/candidate/target/review/events/history/confirmations/members/export remain portable.

## 4. Worksheet proofs and bounded XML typed scope

Adapt verified leaf records/sheets to candidate_locations. Worksheet=occurrence+actual sheet_id (XLSX) or occurrence+delimited-records marker (CSV/TSV). Exact typed cell refs only. Cross-sheet/root context cannot supply local numeric/role proof.

`/2` reported table fields require table_proof={value_evidence_id,role_header_evidence_id,row_kind_evidence_id,context_evidence_ids,count_unit_evidence_id,count_scope_evidence_id,region}. Count IDs null for non-counts. Region={first_record,last_record} (CSV/TSV) or {first_row,last_row} (XLSX): actual positive integer coordinates, same worksheet. Proof IDs reference actual evidence:

1. Value is in region; full header is above it in the same column, no conflicting header between. Freeze case-insensitive full labels Mean/SD/SE/Design n/Sampled n/Analysed n, never substring role words.
2. Row-kind is full literal Group summary in the same row, or full caption `Group means; rows <first>-<last>` with actual integer bounds matching region. Group/time/outcome/unit cells bind this row/mapping. Raw/model/correlation rows cannot borrow summary labels. Other grammar stays pending.
3. Unit/scope are complete literal cells in the same row, or complete same-column count header `Analysed n (<unit>; <scope>; rows <first>-<last>)` whose bounds match region. Design/Sampled retain separate labels. Strings must equal declared count_unit/scope exactly; this proves literal scope, not scientific unit meaning. Never row-count n. n/analysed_n share the exact proof with separate accepts.
4. CSV/TSV is exact scalar text. XLSX requires stored_numeric/numeric_eligible, excluding formula/cache/date/style ambiguity, boolean/error, absent/merged-nonanchor cells. No NA/display/suffix coercion; retain formula/cache/hidden/merge context.

Fixture columns Row type,Group,Timepoint,Outcome,Unit,Mean,SD,Analysed n,Count unit,Count scope; row Group summary,Control,Final,Response,mg/kg,10,2,3,plots,per group. Add Raw observation negative/two XLSX sheets with duplicate coordinates. Legacy1.1 stays fixed.

XML `/2`: existing jats-physical@1 narrative p channels, exact element_path/normalized text, direct role/context/prose count proof, retained XML bytes. Exclude p inside table/td/th or containing cell descendants. Raw lacks table geometry: typed XML tables remain unsupported gaps/notes. No parser/entity/DTD/network changes.

Keep full sign/exponent/ASCII annotations; cropped suffix rejects. Percent stays quote/unit without rescaling. Unknown ± stays central/plus_minus; raw/model/correlation/digitized values never become author_direct summaries. Keep count tiers and AI/human distinction.

## 5. Correction and cross-claim accepted dependencies

Reuse review1.1 predecessor/field subjects/accepted old event SHA/proposal-before-accept/supersedes/mapping/depth16/cycle/history rules. Add local `/1`+`/2` adapters; preserve legacy adapter semantics.

Logical identity compares paper/DOI and bound study/observation/comparison/group/time/outcome/unit/strata/source-role relationship; IDs/SHA alone cannot merge experiments. Keep logic separate from physical revision; full occurrence stays pinned in provenance.

**Physical revision** compares verified leaf SHA/bytes, leaf-local typed locator, Decimal/full token/fragments and role/count/context proof text/quote offsets. Normalize refs to physical coordinates/content, not evidence IDs. Exclude outer ZIP bytes/root pin/packaging/path/source_version/copied paths/claim/reading/evidence IDs/occurrence fingerprints. Identical leaf bytes+locator+token+proof after repack/root/chain/version rename **reject as no-op correction**; retain any needed provenance/linked-run version separately. Context/role must still pass logical identity; changed article leaf requires explicit linked source-version relation with unchanged experiment context.

Two distinct routes:

- Correction: current raw matches actual current binding/runtime; historical raw matches original accepted binding/runtime. Never repin old raw/protocol/heads/fields. Proposal/field-only acceptance applies nothing until mapping accepts.
- Unchanged re-admission: exact accepted reviewed root/closure, declared dependency, identical own occurrences/protocol/scientific target. Current trusted replay uses historical creator binding/runtime; result/claim stays current. B3 admission_basis=pinned_accepted_dependency. Reuse is not correction/new independent sample.

**Event-order authority, no replay recursion:** _read_state is structural history reconstruction, not an accepted-dependency oracle. Refactor _validated_state's result replay into generation order with a main-owned admission context. Check runtime/claim/dependency pins as today, then pass the already validated prefix context into _result_check→_file_replay. Neither function calls _validated_state to resolve dependencies. A result enters the eligible table only after its own trusted typed replay succeeds; rejected/failed/unchecked returns never enter it.

Retain result/claim/revision event generations explicitly (_read_state attempts omit them). **Within one run**, result generation must precede job init/revision admission and consuming claim strictly; same-run dependencies require a later revision, not init0. Linked-parent selectors use a separately validated parent prefix ending at its exact retained head, pinned in child init0; never compare generations across runs. Freeze eligible selectors at admission; retry adds none without revision. Context keys: run genesis/result event generation+SHA/job+revision+attempt/artifact path+SHA/review SHA+head+fingerprint/full reachable pins; historical job/claim/runtime supply expectations. record_attempt uses the same prefix/cutoff for worker/copied artifacts; only then append acceptance. No forward/self/worker-receipt authority.

**Transport:** flat inputs cannot retain nested ledger paths. decision_input pin inputs/predecessor-review.zip, version=accepted-review-snapshot/1, carries the exact original review closure. Main compares restored bytes to its selected accepted snapshot; no JSON rewriting/code execution. Worker gets only own-paper review. candidate_input may separately identify reused candidate. Transport is not scientific source/coverage.

**Linked run:** changed frozen plan needs a new run. Main-only parent_run shape: schema_version=accepted-parent/1, archive_pin, head={generation,event_sha256}, selected={job_id,revision,attempt_id,artifact_path,artifact_sha256,review_sha256,head_sha256,input_fingerprint}. Init retains the complete closed parent B1 snapshot, validates it with current trusted finite validators using the same event-order algorithm, then selects the exact accepted result/artifact/review at its pinned head. Pin complete proof in init closure before child claims. Workers get only review transport. Mobile replay rederives parent context; saved code remains inert. Loose paths/reports/self-consistent heads are insufficient. Bound parent ancestry to16 and reject cycles. This extends existing dependency semantics, no coordinator API/audit receipt.

**Passive transport:** adapt existing local_zip_reader._preflight_central/_CheckedIO, content_inventory._entries and bounded_zip.StrictZipReader; never recursive inspect_archive on proof entries. Cap bytes/count actual central entries before ZipFile allocation. Check exact file allowlist/path/type/case/traversal/symlink, local-central consistency, STORE/DEFLATE/no encryption/ZIP64, complete streams/CRC/actual bytes/ratio. Embedded source ZIP/Office stays opaque until scientific replay under its frozen plan.

Frozen transport caps: archive128MiB,member128MiB,actual expanded512MiB,10000 files,path depth16,ratio200,monotonic wall300000ms (within existing hard limits). Adapter checks path depth (_entries does not), exact entries/deadline-aware reads/copies. One admission shares expanded-byte/file/deadline counters across ancestor transports/repeated restore/copy passes; charge actual work. Physical reader budgets stay separate. Full parent proof must fit; overflow yields needs_input, no partial accepted proof/dependency promotion. No hard-limit increase. Q0–Q2 must plan bounded parent/batch closures (20/50 comparisons); no claim that one 1000-job archive fits or L2b proves 1000-task support.

**All-root preflight before any source parser:** private _file_replay transport is exact allowlist {raw_relative_path,raw_sha256,expected_binding,expected_runtime,creator_expectation,origin}; creator_expectation={runtime_profile_id,artifact_family}, origin=current_claim or exact accepted selector. Main derives expectations; artifact JSON cannot choose validators/profiles/bindings. Bounded fixed-schema header traversal covers current candidate/raw and all review1.1 ancestors, checks pins/paths/depth/cycles, then uses replay=False header checks in §3 for every binding/runtime/protocol/plan. Reject missing/extra/conflicting roots. No parser/tool probe/recursive review validator in this pass. Only after the **whole graph** passes may nested validators replay sources/derive data. Propagate operation-local preflight/replay context through review_decisions→review_corrections→candidate compare/validation→local_candidates and reviewed_dataset revalidations; reset it on errors. B1 local admission requires it; parent graphs use the same phases. Preserve old bindings/critical PDF no-head-mutation; standalone leaf validation claims no B1 authority.

### 5a. Evidenced evaluator input adapter exception

Only benchmarks/evaluate_extraction.py:_field_view gate/input representation may change: exact local-file-readings/1,/2 after trusted B1 replay; preserve1.0/1.1, reject unknown. Reuse field loops/pointers, never infer assertions from rows/notes. Freeze _context/_origin/current-slot/review/correction/suppression/mapping/claim-key/dedup/count/equivalence/scoring. Legacy derived bytes stay equivalent; measure new tool/profile receipts. evaluation_context._proof remains legacy DOCX-only/fail-closed: no local canonical_context_bindings extension/coverage claim. None-reference tests omit those declarations and retain unknown context/H pending.

RED→GREEN tests/test_extraction_evaluation.py: local `/1`,`/2` B1 reviewed roots→freeze_predictions→validate_predictions→evaluate_predictions(receipt,None,pinned_protocol_index,out)→validate_evaluation. Assert fields/tokens/review/mapping/counts/current-history/correction-reuse invariants/unknown rejection. Run test_reference_evaluation.py/test_v1_creator_compatibility.py; byte-compare deterministic parent legacy field/context/evaluation payloads, disclose timestamp/path/tool envelopes separately; never normalize away selection/scoring differences. Independent review before GO; no human/accuracy claim.

## 6. Stages, tests and actual exit

- [ ] Gate0/root: immutable PARENT/capture/independent review, instructions, owner.
- [ ] Gate1: RED→§3→GREEN: mixed-role ZIP/equal-byte occurrences/retained leaves/exact closure/article/budgets; `/1` unchanged.
- [ ] Gate2: RED→§4→GREEN: CSV/TSV quoting/multiline/blanks; XLSX two sheets/types/formulas/merges; XML narrative/rejected tables.
- [ ] Gate3: RED→§5→GREEN: attempt/revision/linked-parent/reuse; immutable old graphs/heads/products; no application before all accepts.
- [ ] Gate4: reviewed/B1/B3 closure plus §5a local `/1`+`/2` evaluator freeze/None-reference evaluation; exact resources/profiles/legacy-byte equivalence; unknown mixtures reject.
- [ ] Gate5/root: focused normal/no-site/full/actual/SPEC/fresh QUALITY; final freeze/true-move/bundle/receipts/local commit. Preserve failures; no push/install/cleanup.

Commands (current W only, not executed): python3 -B -m unittest discover -s tests -p '<file>' -v for test_local_candidate*.py, test_local_tabular_proofs.py, test_local_readmission.py, test_review_corrections.py, test_review_decisions.py, test_reviewed_dataset.py, test_batch_jobs.py, test_batch_collection.py, test_l2_local_compatibility.py/affected legacy suites. Repeat with -S; name skips.

Adversarial exits: wrong root/leaf/chain/role with equal SHA; duplicate article; target root-bytes/leaf-SHA/equal-byte wrong-chain before init_review; forged leaf; ZIP path/type/CRC/ratio/depth/byte/time/source-change; coordinate type aliases; cropped token/suffix; wrong header/sheet/row kind/count tier/unit/scope/row-count n; stale target/runtime/claim; fabricated/rejected/forward/self predecessor/wrong head/missing parent; historical binding/runtime mismatch (zero parser calls). Also prove replay=False alone cannot yield validated; one inventory/root/pass; all-format canonical type comparison; repack/root/chain/source_version renames with identical leaf/locator/token/proof reject as no-op; extras/symlinks/overwrite/cycles. Rejections never enter eligible history. Preserve failures/old bytes/heads.

Actual: authorized mapping/source/target; real L2a evidence in disclosed synthetic mixed ZIP. Reader→sealed typed draft→independent source-first AI→provisional JSON/CSV/Decimal→B1/B3→export. Synthetic table/XML/same-run/linked-parent correction/reuse follow full route. Real tables only if authorized; old Table S4/real10 fixed.

True move run/collection/review/export/bundle/parent proof; deny old paths/network. Current trusted no-site replay closes all bytes/ancestors. Instrumentation is not OS sandbox. Report coverage/typed/applied fields/artifacts/H separately.

## 7. Genuine blockers and full goal continuation

Capture pending. Implement/prove historical admission; never remove expected_binding. XML tables remain a gap; scientific roles/units/experiment evidence and human reference cannot be fabricated (H pending). Root reviews/promotes; no user approval loop.

Continue S1b RIS/search/release; S2 non-destructive dedup/screening/B1; Q0 project/protocol/split/source/batches; Q1 durable claims/budgets/backpressure/recovery/sealing; Q2 1000 synthetic fault/recovery/count/memory/disk,20/50 batches/real host; B/C entry/examples/compatibility/behavior; D/F real typed examples/regression/review/local records. No replacement/scientific-accuracy claim; H pending.

## Root promotion — 2026-11-06

This appendix supersedes the draft's capture-pending status only. Complete parent b85ad3f1daa67857f6d5e814aecea2d408505eee captured BEFORE mutations: 101 exact Git/current/inert-export blobs, 122 whole inventory rows/50 distinct SHA, preserved old authority1162/154/9/13 and26 exact disjoint tuples (next1284/180/10). Capture002 produced actual local `/1` typed candidate/review/provisional JSON/CSV/B1run170/B3collection212, full-suffix control, real retry/claim re-admission refusal with unchanged head, local correction refusal,18 legacy candidate/review/correction/export closures. Local evaluation freeze is genuinely unsupported at parent; positive legacy1.1 V1/evaluation251/receipt b36fab95ba71c13a385642795023d08d2a261b36a80e10cf5d4ad57e82109d68 is separate, not a local substitute.

Original export removed from its executable path; both preserved exports remain inert. Metadata AST-reader initial failure and capture001 evaluator failure remain unchanged. Prior accepted L2a source-v002 actual originals/moves/bundle (raw4/candidate5/run176/collection218/JSON36/CSV37/source-first9) and12 final receipts are data-pinned, no new PDF parse.

Root verification PASS; independent capture review001143checks PASS SHA50fb6a12861e0bab4b147cf58d9bb5771cd5d459741e883708ff7ccd15acafd7. Plan review004 READY SHA9eeb1601ff09258a63714147f8ea25612d134f1be753309f3d619cdbb68a80c2. Evidence in work/research-scale-20261105/l2b-implementation-001/. Gate0 completed after root instructions/pins and explicit root GO. No implementation/exit claim follows from capture alone.

Single source/test owner /root/l2b_source_owner; root alone owns two instruction Markdown files, shared status/docs, staging and commits. Owner starts RED tests, implements successive gates and reports exact changed files/source fingerprints. No independent source mutation by reviewers. Evaluator exception remains §5a input-only; physical readers/file_readings/research_pipeline/scoring/evaluation_context proof protected. Checkpoint focused tests before full freeze; then final actual/move/bundle/compatibility tests, SPEC, fresh QUALITY and local commit/guarded integration. Keep goal active and all S1b/S2/Q/B/C/D/F scope; H external pending.


## Root final L2b engineering acceptance - 2026-11-06

Formal sourcev003 engineering gates are accepted. Final SPEC002 PASS (21007bytes/SHA7a39b36d91976001f7ce60ed8643c9c057e86e548d96515351e105f8efecee7a) is followed by fresh different-agent QUALITY001 PASS (15436bytes/SHA5efaf487def524e2672bfbb7c0d61b0e89ea64dad7f88c468ac5c91664f2be9d), with no actionable unresolved engineering defect. Source127/runtime53, protected27/instruction13/evaluator36 and exact historical authority remain independently verified. Both full880 suites and all actual/synthetic/legacy/move/bundle gates above refer to this exact final source, not the rejected v001/v002.

L2a+L2b now close the local engineering extraction/review/versioned-export stage: explicit local v2 occurrence/article-leaf binding, ZIP/table/XML narrative candidates, accepted cross-claim reuse/corrections, passive bounded transport and current-code compatibility. This does not establish unrestricted PDF/OCR/XML-table support, science accuracy, eligibility, experimental independence, human H or1000-task capacity. The original real-ten record is unchanged; repeated SOIL pilots remain versions with zero new independent experiments. All stated first-failure/preservation limitations, including the Gate2 overwritten range JSON, remain part of the acceptance record.

Root will commit exactly35 allowlisted files (owner27,root2instructions,root6docs), then guarded local fast-forward and focused current-R public validation of moved data. The external immutable receipts are the authority for these subsequent transitions: work/research-scale-20261105/l2b-implementation-001/root-final-acceptance-v003.json,commit-receipt-v001.json,integration-receipt-v001.json,post-integration-smoke-001/summary.json and root-final-local-record-v001.json. Do not infer a completed Git action from this precommit paragraph alone; consult those observed receipts. No source or instruction changes occur after the tested/reviewed freeze; final doc updates only record this acceptance.

Whole goal remains ACTIVE. Next implementation batch is S1b bounded RIS/import/search-skill/portable-delivery, using the actually accepted integrated L2b parent and fresh G0 capture. S2 dedup/screening, Q0-Q2 durable bounded queues/recovery/1000 synthetic plus bounded real host, B/C progressive loading/examples/behavior, D/F real evidence/final audits remain. Future S1b draft003/companion003/review002 have static preparation only, and future S2 planning is external only: neither is an implementation GO. H remains external pending; no fabricated human labels or scientific accuracy. No push/release/global installation/worktree cleanup is performed.
