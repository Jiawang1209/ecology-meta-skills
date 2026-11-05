# L1b B2 selected PDF leaves — focused implementation plan

> **For agentic workers:** Use superpowers:subagent-driven-development with one source/test owner, root-owned shared docs and concrete evidence, independent SPEC, then fresh QUALITY. Steps use checkboxes. This plan delta is root-promoted after independent plan/capture review001 READY. It retains the already approved B2 architecture; implementation is authorized under the recorded GO. Existing user authorization persists; the evidence GO gate below is required before mutation, without another user approval request.

**Goal:** Complete mandatory L1b selected PDF archive leaves while preserving the accepted A+B1 ZIP contract, L1a PDF binding and every required historical route.

**Architecture:** Apply the accepted committed plan `/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree/docs/superpowers/plans/2026-11-05-local-library-archive.md`, especially sections 3–7, 8, 11–12 and 18. Add the one shallow trusted PDF projection and use it for combined per-job admission plus runtime capture/check. Existing temporary leaf callback passes the actual runtime into the existing PDF adapter; the ZIP helper adds PDF channel accounting without new artifact handlers or scientific inference.

**Tech stack:** Python 3.9+ standard library, current `local_zip_reader`, unchanged accepted `direct_pdf_reader`, owned fixed-Git producer export, current trusted CLI replay. No installation, network, model fallback, author-code execution, push or release.

## 0. Fixed parent and plan-only evidence

- W: `/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree`
- R: `/Users/liuyue/Desktop/Github_repos/meta-skills`
- RP: `/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105`
- Literal `PARENT=b5a924639a66d27e4f9b1a49629c2bd0ce439c46`; both `git rev-parse HEAD` and `git rev-parse PARENT^{commit}` were observed equal in W; `git status --short` was empty during plan authoring.
- Existing A+B1 delivery evidence: `RP/l1b-archive-implementation-001/commit-receipt-v001.json` and `main-integration-v001.json` (root-owned). A+B1 is partial L1b. The previous 775 normal / 775 no-site (46 optional Pillow skips) are A+B1 evidence, not B2 validation.
- `RP/l1b-pdf-parent-preflight-001/parent.json` SHA256 `119dc644830de2d0627fe989a33bde34faea6ee07b6e509f0a6be0296ff4a1cd` is metadata only. Plan author independently compared all 97 source rows' SHA256, size and blob OID with literal-PARENT Git objects. AST/data-only extraction, without importing the registry, independently confirmed 924 historical pin rows, 108 allowed pairs, 7 creator pairs and 13 instruction pins.
- Measured whole parent closures: runtime 48, collection 35, predictions 36 = 119 rows / 49 distinct SHA256s. Normalized inventory SHA256: runtime `a9b6c8dba8000976b22097f1186e882fb43e96d2ba3d107ae7cbcbdbaac04500`; collection `5494d9831990cf0f31aed500558b0c032100268542409c3658a6aec65899faa4`; predictions `0c3e7691ac3785ea4bda436bdca1c5d6796d095b178ceeb5e0b73c50decfe3d8`.
- No producer, archive/PDF parser, tests, installation, network or Git mutation was run to author this plan. Only this new external plan is written. Metadata does not prove any producer output or replay success.

## 1. Ownership and invariant boundary

| Owner | Files and purpose |
|---|---|
| One implementation owner | `skills/ecology-meta-extraction/scripts/file_readings.py`: structural validation split, pure projection, selected PDF admission/locators |
| Same owner | `skills/ecology-meta-extraction/scripts/batch_jobs.py`: approved B2 change to runtime capture/check sites; it is no longer protected as in A+B1 |
| Same owner | `skills/ecology-meta-extraction/scripts/local_zip_reader.py`: enable exact selected PDF contract and count physical page/line channels |
| Same owner | `skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py`: finite whole-parent profile/pair/creator additions only |
| Same owner, only if required by concrete closure evidence | `tools/build_skill_bundle.py`: existing helper is already included; do not change just to churn it |
| Scoped tests | `tests/test_local_zip_reader.py`, `tests/test_file_readings.py`, `tests/test_batch_jobs.py`, `tests/test_batch_collection.py`, `tests/test_skill_bundle.py`, `tests/test_l1_zip_compatibility.py`, and new `tests/test_l1b_pdf_zip_compatibility.py` for the b5 parent; keep preceding tests' parent expectations meaningful |
| Root only | All six shared project documents, both owned instruction Markdown files and final current instruction-pin refresh, actual/capture/replay harnesses and evidence, README updates, final staging/commit/integration |

`direct_pdf_reader.py`, `bounded_zip.py`, `content_inventory.py`, `attachment_readers.py`, `batch_hostworker.py`, `benchmarks/evaluate_extraction.py`, typed candidate and review schemas remain byte-identical to PARENT. `batch_collection.py` already projects archive summaries/pointers; change only upon a concrete observed impossibility, reported to root before widening ownership. The same rule applies to every protected file. Do not preemptively refactor.

Keep `local-archive-members@1`, current ZIP schema/options/limits, graph/selection/error/output ledgers and old non-PDF raw outputs. Legacy unsupported ZIP/PDF plans and raw dictionaries remain exact. All free strings in the selected PDF path stay strict UTF-8; malformed selection rejects before init and before any PDF tool invocation. No artifact-controlled executable/import path is introduced.

## 2. Task A0 — genuine prechange capture, then independent GO

**Root owns an exclusive new evidence directory**, proposed `RP/l1b-pdf-zip-implementation-001`. Never overwrite older evidence or label a later producer result as parent output.

- [x] Record clean W/PARENT, resolved interpreter path/hash/version, exact Git command records and parent metadata hash. Export exactly the 97 source blobs from literal PARENT to an owned `parent-producer` outside W. Validate path regularity, exact whole membership, every SHA/size/blob OID, normalized 48/35/36 closures and 924/108/7/13 authority using AST/data only. Do not import historical registry to measure authority.
- [x] Keep this fixed-Git export separate from artifact `run/runtime`, archive `toolchain` and report `implementation`. Only the verified fixed-Git export may execute as the historical producer for this capture. Use owned temporary roots, `-B -S`, explicit trusted source import root, no network, and retain actual argv/interpreter/import roots/exit/stdout/stderr.
- [x] Build a small disclosed controlled ZIP containing a TXT numerical lexeme. Using the PARENT producer and its current `reader_plan(..., archive_selections=...)`, genuinely create selected-non-PDF ZIP raw package, source-bound AI-unreviewed notes, finalized/recorded B1 terminal result and B3 collection. Use actual APIs `batch.init_jobs(manifest_path, out, input_root=..., runtime={'reader_options': {'file_readings': {job_id: plan}}})`, claim, current host payload, `read_files`, `write_semantic_notes`, finalize/record and collect. Freeze original source/protocol/manifest/selection and external whole membership/SHA/size receipts. This is the parent archive-supported output, not the e5ad unsupported-ZIP output.
- [x] Genuinely exercise unsupported selected-PDF rejection on PARENT: one attempt through `reader_plan` with an explicit PDF selection; a separate direct `init_jobs` attempt with a fully populated declared selected-PDF plan so rejection cannot be attributed solely to plan-builder convenience. Instrument the actual trusted PDF capture/process boundary; record zero Poppler/capture invocation and no published run/head. Save exact exception, command/exit, selection/input pins and output absence. A mere PDF file in an unselected ZIP is a different zero-tool case and must not substitute for explicit-selection rejection.
- [x] Produce a fresh genuine PARENT V1 report and receipt from the verified export/known trusted fixture route, preserving whole 36-file prediction creator closure, original labels, own input profile names and outer receipt. Do not relabel current child output or execute a saved artifact's report implementation.
- [x] Seal parent source and artifact whole receipts, source bytes/mtime before/after, original raw/notes/coverage/head/labels, captured V1 receipt and every first failure. Rename the producer path to a preserved unavailable-for-replay path only after capture; later current replay must use current trusted validator, never the export or artifact-owned implementation.
- [x] Independent capture reviewer checks the actual export/producer commands/outputs, 97 rows, parent full authority, selected non-PDF artifact+notes/B1/B3, explicit PDF pre-init zero-tool rejection, V1 creator/report/receipt, source invariance and path unavailability. Publish a concrete PASS/READY receipt. Root records GO after that review. **No B2 source, tests or the two instruction Markdown mutations before these two records.** This is an evidence gate, not a renewed user approval step.

No old full suite rerun is needed to author this plan or substitute for genuine capture.

## 3. Task B2.1 — RED, pure shallow projection, exact admission

Current code locations at PARENT: `file_readings.reader_plan:57`, `validate_plan:86`, `_zip_leaf_reader:234`; `batch_jobs._runtime:342`, `_check_runtime:516`, `_validate_frozen_plan:553`; `local_zip_reader._leaf_config:144`, `validate_selections:208`, `read_zip:508`. Line numbers are navigation aids for PARENT.

- [x] First RED adds selected-PDF plan acceptance plus pre-init binding capture assertions; PARENT must fail at unsupported selected reader, not malformed fixture/import. Preserve this first failure.
- [x] In `file_readings`, split current `validate_plan` into `_validate_plan_entries(plan, source_pins)` for all current exact structural/source/selection schemas, followed by `pdf_entries_validated(plan)`, followed by combined aggregate limits. Keep `reader_plan` and structural validation free of calls back into the projection. `_validate_plan_entries` may retain the current known base-plan comparison; it must not call public `validate_plan` or create projection recursion.
- [x] Implement `pdf_entries_validated(plan)` as a pure known-format shallow projection: top-level entries only when exact format/reader is PDF; ZIP entries only when exact format/reader is ZIP, then that ZIP's explicit `options['selected_members']` list only. No archive opening, arbitrary metadata walk, nested dict search, runtime probing, executable resolution or `validate_plan/reader_plan` call. Return each top-level PDF entry and each selected PDF's generated safe leaf plan once per logical occurrence, without SHA deduplication.

The selected leaf projection must match the existing callback and helper metadata exactly:

```python
name = 'L' + format(index, '05d') + '.' + request['format']
pin = dict(path='inputs/' + name, sha256=request['sha256'], bytes=request['bytes'])
for key in ('source_role', 'source_version'):
    if key in root_entry['source_pin']:
        pin[key] = root_entry['source_pin'][key]
leaf = dict(source_pin=pin, **{k: copy.deepcopy(request[k])
                            for k in ('format', 'format_reader', 'options', 'limits')})
```

`index` is `enumerate(selected_members, 1)` per ZIP, including preceding non-PDF selected occurrences, matching `_selected_metadata` and `_zip_leaf_reader`; it is not a PDF-only counter. Root member identity remains independently checked before callback; safe basename is never the author member display name.

- [x] Extend helper `_leaf_config(request, pdf_allowed)` with the exact `pdf-layout-lines@1` reader and unchanged `direct_pdf_reader.reader_options(..., snapshot=True)` / `reader_limits(..., snapshot=True)` contract. The existing dormant `pdf_allowed` argument can be enabled in the trusted B2 selection validation/read path; no user/artifact option is added. Current ZIP option keys and reader ID stay unchanged. PDFs remain rejected where the call explicitly disables them.
- [x] Public `validate_plan` calls structural validation, then projection, then `count <= 32`, sum of projected source bytes `<= 536870912`, sum of projected `wall_timeout_ms <= 3600000` **per job**. Selected leaf bytes must already obey both existing archive max-member and PDF max-bytes limits. Test exact boundary and one-over for each independent aggregate.
- [x] Cover top-level PDF + PDF leaves in multiple ZIP roots, repeated SHA in different member chains/roots, mixed DOCX/PDF selection and empty selection. Every occurrence counts, even equal bytes. Count33 rejects; bytes and wall tests isolate their respective bounds while keeping count/all other limits legal. Nested selection chain is one explicit leaf occurrence, not recursive metadata traversal.

Focused commands after GO, from W: `python3 -B -S -m unittest discover -s tests -p 'test_l1b_pdf_zip_compatibility.py' -v`; then the same focused new/modified modules normal and `-S` as changes warrant. Save actual argv/exit/count/skips and RED/GREEN source hashes; commands here are future steps, not executed plan evidence.

## 4. Task B2.2 — runtime before init/claim; critical errors

- [x] Replace only the top-level-only `direct_pdf_reader.has_pdf(options)` decisions at `_runtime` and `_check_runtime` with the trusted projection. At each site, walk only the known `options['file_readings']` job-plan mapping; structurally validate each plan against its explicit source pins using `_validate_plan_entries`, then call the projection. `init_jobs` already validates against actual manifest job pins before `_new_output`; `_validate_frozen_plan` continues actual-job comparison. Use public `validate_plan` where combined per-job bounds are required; do not aggregate the whole multi-job run as a single job.
- [x] `_runtime` captures existing `direct_pdf_reader.capture_execution()` when any validated plan has PDF, and retains exact existing `external_readers` projection. Capture occurs before initialization publication/claim. No selected PDF means no Poppler probe, regardless of unselected archive content.
- [x] `_check_runtime` uses the same projection for missing-binding detection and current binding verification. Keep existing protection for a present `direct_pdf_execution` even if a tampered plan attempts to erase PDF need. Missing/deleted/re-pinned binding, fake PATH A→B, binary/version/interpreter mismatch and source/selection mismatch reject before claim/head advance. No revise/retry/recover route can bypass the frozen plan/binding checks.
- [x] Preserve `_zip_leaf_reader`'s actual trusted runtime closure and controlled regular temporary file. After root+all selected occurrence identities have passed the helper's complete precheck, existing `parse_file` dispatches selected PDF outside its legacy broad read-error catch to unchanged L1a adapter. Source pin is exact leaf SHA/bytes with root source-role/version projection.
- [x] Prove unchanged `PdfBindingError` and `PdfCleanupError` propagation through callback → helper → ZIP `parse_file` → `read_files`, internal B1 replay and standalone CLI. Helper may catch only its own stable `LocalZipReadError`; never turn critical PDF errors into root/leaf `read_error` or accepted B1 terminal result. Verify no output publication, no head advance and no recovery bypass on critical failure. Keep exception type/code evidence where boundary is in-process and CLI nonzero/no-output evidence out-of-process.
- [x] Reuse owned L1a fake executables and existing process contracts for tests, including real owned PATH/version/hash/interpreter mismatch. Do not modify `direct_pdf_reader.py` for fixture convenience. Mere PDF presence, empty/non-PDF selection and invalid selection must show zero Poppler process calls; declared PDF with mismatched actual bytes is budget-admitted but fails root/selection precheck before callback.

## 5. Task B2.3 — PDF channel caps, raw replay and notes

- [x] Add PDF `pages`/`lines` as a known branch to helper `physical_channels`, returning exact trusted locators `{kind: 'pdf_page_line', physical_page: page['physical_page'], line_number: line['line_number']}` plus original line text for statuses `read`/`partial`. Include blank physical pages, retained empty lines, Unicode and terminal-form-feed rules from unchanged L1a. No arbitrary recursive channel discovery.
- [x] Existing selected parse-byte, channel-count, UTF-8 text-byte and final raw caps must now include every PDF physical line occurrence, including equal-byte repeated leaves and empty lines. Test boundary/one-over with multibyte text and combined formats. Existing root error envelope remains atomic with no leaked partial graph/text; stable dependency_missing/read_error/partial semantics remain exact.
- [x] Keep current canonical JSON equality for PDF and ZIP raw trusted replay; bool/int/float tampering must reject. No global canonicalization or strictness changes to old TXT or other legacy readers.
- [x] ZIP member note locators remain root-source-path + node-id + format plus flat `leaf__` keys. For trusted PDF channels require exact trusted member PDF key shape and exact positive `int` values for `leaf__physical_page` and `leaf__line_number`, chosen by trusted channel kind. Enforce before candidate comparison; candidate kind or leaf kind relabeling cannot select legacy matching. Existing top-level PDF positive-exact-int rule remains. Preserve old TXT bool/int equality semantics.
- [x] Test whole numeric lexeme quotation, root SHA/chain/node binding, duplicate same-SHA leaves/roots, detached-member raw, tampered quote/token/source/root/node, bool/float/nonpositive PDF locators, free-string lone surrogates and attacker kind relabeling. Coverage locators use the same trusted matching rule.
- [x] B3 asserts existing exact row/queue whitelists for PDF alongside DOCX/TXT/CSV/XLSX: summary counts, statuses, immutable pointers only; no `nodes`, `selected_documents`, raw PDF pages/lines or physical text copied through physical_document/artifact_metadata/review queues. Legitimate note quotations remain. After true move pointers must resolve to the original raw payload. Scientific role/unit/n/group inference remains unknown; typed candidate count stays zero.

## 6. Task B2.4 — finite whole-parent compatibility only

- [x] Add only `legacy-l1b-b2-pre-runtime`, `legacy-l1b-b2-pre-collection`, `legacy-l1b-b2-pre-predictions`, each literal `source_commit=PARENT` with measured whole pins: 48/35/36 and normalized hashes in section 0. Preserve every preceding profile literal/matcher, 924 old pin rows, 108 pairs and seven creator entries exactly.
- [x] Add the exact 22 tuples from metadata below and one creator pair `('legacy-l1b-b2-pre-runtime', 'legacy-l1b-b2-pre-predictions')`. Final historical authority is 1043 pin rows, 130 allowed pairs and eight creators. No aliases for intermediate current runs; old A+B1 B001 was not registered. Do not construct metadata-only recursive freeze commits.

```python
('legacy-a0-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-a0-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-b4a008-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-b4a008-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-b4b1-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-b4b1-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-b4b2-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-b4b2-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-c423-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-c423-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-f7-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-f7-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-k0-pre-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-k0-pre-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-l1-pre-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-l1-pre-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-l1b-b2-pre-runtime', 'current-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-l1b-b2-pre-runtime', 'current-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-l1b-b2-pre-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-l1b-b2-pre-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
('legacy-l1b-pre-runtime', 'legacy-l1b-b2-pre-collection', 'batch-collection/1', 'b3-replay-index/1')
('legacy-l1b-pre-runtime', 'legacy-l1b-b2-pre-predictions', 'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1')
```

- [x] Add `test_l1b_pdf_zip_compatibility.py` checks against fixed Git and data-only AST reconstruction, including whole119/49 parent closure, exact hashes, unchanged old profiles/pairs/creators and exact22 additions. Historical registry imports are not used to derive the expected parent authority. Keep earlier parent compatibility tests testing their own historical checkpoint rather than rewriting expectations to a new total; where a previous test compared entire current authority, assert its preceding exact subset plus only the recognized new cohort.
- [x] Keep current runtime closure based on actual source. Root freezes the two owned instruction MDs before final 13-pin instruction literal. Bundle source count/pin changes are measured from the frozen current checkout; do not hardcode the old A+B1 112-file/54-child figures as B2 outcomes.

## 7. Task B2.5 — mandatory actual real PDF in disclosed synthetic wrapper

The exact existing authorized source is:

`RP/l1a-pdf-implementation-001/actual-b-source-copies/soil-supplement.pdf`

Original read-only source:

`R/work/v3-finish-20261104/review-positive-scout/soil-10-779-2024-supplement.pdf`

Prior source manifest: `RP/l1a-pdf-implementation-001/actual-b-source-manifest.json`. Expected unchanged leaf SHA256 `69b8b3f49b419f6c970563bd0c1f0e0733839cca3d19d11f1c597da7bcec1f31`, 768435 bytes; prior physical count9 is historical evidence to verify during actual B2, not a new parse claim. Existing manifest discloses page8/TableS4 grouping risk. Plan author also read the owned source as bytes only and confirmed it is a non-symlink regular-path copy with the expected SHA256/768435 size; no PDF parser was invoked.

- [x] Before parsing, root independently verifies original/copy regular bytes/SHA/size/mtime and creates a new owned copy. Create a controller-generated ZIP around the unchanged real PDF bytes. Wrapper is explicitly **SYNTHETIC**, not the author's supplement archive; disclose mixed real-PDF/synthetic-wrapper evidence in source manifest and protocol. No pure synthetic PDF substitutes for this gate; synthetic PDF fixtures remain tests only.
- [x] Freeze source/wrapper-selection manifest with actual wrapper SHA/bytes, real leaf SHA/bytes, origin `user_supplied_local`, synthetic wrapper method, preserved source lineage, paper identity without guessed DOI/study/group, and human_reviewed=false/analysis_ready=false. Run current A inventory on the owned wrapper and choose explicit PDF member chain/hash/bytes from actual A nodes. Freeze full selection and exact reader options/limits **before init/claim**.
- [x] Capture current accepted L1a binding during init before claim; record actual tools/interpreter paths/hash/version. Physically parse the selected PDF via ZIP callback and unchanged L1a adapter, then source-bound notes, finalized/recorded B1 and B3. Root source SHA is wrapper SHA; raw leaf source SHA is unchanged PDF SHA; note locator retains wrapper root occurrence/node and PDF physical page/line.
- [x] Specific engineering lexical spotcheck may use TableS4 physical page8 line5 token `1118.60` only if current actual output resolves it exactly. Recompute exact quote/token spans from the actual line; do not invent or copy stale offsets. Role/unit/n/group remain unknown with unresolved questions. This is lexical provenance evidence, not table interpretation, numeric extraction accuracy or scientific validation; typed0, analysis_ready=false, H pending.
- [x] Keep known physical blank-page/structure risks and all first failures. Test mixed PDF/DOCX selection in scoped owned fixtures; do not imply the real synthetic wrapper is an original mixed author archive.

## 8. Task B2.6 — copy/move, bundle, required routes, freeze/reviews/local commit

- [x] Root snapshots whole source/receipt membership/hash/size before owned copy and after true move for A inventory, B1 run, B3 collection and full delivered bundle. Old paths/producer exports/network/site are unavailable under current trusted CLI guards. Record actual child argv/import root/interpreter/exit; guard is instrumentation, not an OS sandbox. No import/execute from W/Git, saved runtime/toolchain/report implementation or author code during moved validation.
- [x] Replay genuine b5 parent selected-non-PDF raw/notes/B1/B3 and V1 creator receipt plus required old unsupported ZIP/PDF/V3 and earlier accepted legacy routes, using owned/moved copies and current trusted validators. Preserve original labels/head/coverage/source and external receipts. Derive actual replay child counts from concrete route evidence; do not invent counts from tests or repeat old54/14 as new results.
- [x] Freeze all B2 source/tests/root docs/two instruction MDs/current pins and record allowlist/pre/post hashes for protected files. Run once full normal and once full no-site from this frozen source: `python3 -B -m unittest discover -s tests -p 'test_*.py' -v` and `python3 -B -S -m unittest discover -s tests -p 'test_*.py' -v`. Save commands, source pins, totals, optional skips, exit0 and first failures. Repeat only affected checks if new changes/failures require them, then refreeze.
- [x] Independent SPEC validates this focused delta against the accepted architecture, actual source/capture/replay evidence, protected-byte invariance and unchanged scientific limits. Only after SPEC PASS, fresh QUALITY gets frozen source and concrete artifacts, writes new adversarial probes and reports failures/probes/counts independently. No reused prior A+B1 review is a B2 PASS. Fix material issues under same ownership, preserve failures and renew affected evidence/reviews.
- [x] Root alone updates six shared docs and README with measured final evidence and marks L1b complete only after actual B2/regression/dual reviews/local commit. Root stages an exact allowlist, makes local commit and, if already authorized, local fast-forward integration with receipts; no push/release. Do not create a partial intermediate alias just to make tests green.
- [x] Completion report distinguishes full L1b engineering acceptance from pending L2 typed/review/export, search/scaling/remaining goal batches and external scientific H. Continuous larger user goal remains active.

## 9. Immediate next capture checklist

1. Root creates exclusive B2 evidence root and records pre-mutation clean b5 state.
2. Export/verify97 fixed-Git source blobs, whole48/35/36 normalized pins and924/108/7/13 authority.
3. Produce real parent selected-TXT ZIP raw+notes+B1+B3, explicit unsupported selected-PDF pre-init rejection with zero PDF tools, and fresh parent V1 report/receipt.
4. Seal all whole/source receipts and first failures; make producer original path unavailable for later current replay.
5. Independent capture review → root GO receipt → source/test owner may begin scoped RED.

**API blocker assessment:** None found by current source/data inspection. Dormant helper `pdf_allowed` exists, runtime already flows through the controlled leaf callback, ZIP/PDF dispatch already sits outside the legacy catch and evaluator already keys PDF requirements from binding presence. Required work is the approved shallow admission/detector/channel/strict-locator delta plus measured finite compatibility, not a replacement architecture.

## 10. Root promotion and genuine prechange gate

Root promoted immutable draft001 (28874B/SHA2560f9488ff11784f10bdf4a2975f823d53956c6c582a6a33fb702e12fc99ab94c7) after independent review001 READY (13683B/SHA2568efe4fc75d05a89acec76b7faa1746a4c4b3441b31a84bee3ad64edb1f9e43f7). Root actualTaskA0 records are `work/research-scale-20261105/l1b-b2-implementation-001/prechange/summary.json` and `prechange-root-verification-v001.json`:97 whole b5 Git source blobs;119 parent inventory pins/49 unique SHA;selected-non-PDF run108/B3149;PDF-selection factory and main-init reject before run creation with0 capture/0 PDF parse/0 subprocess;V1report247 files, receiptSHA85f2b6d8608c7c49ae8d9333d29c6b87acd6130b4312c3774de4e75100f48f8e/116476B. Trusted producer original path is unavailable; preserved export remains inert for later replay. The first root-verifier Path-versus-POSIX-string ordering failure is preserved and corrected only in derived file-inventory ordering; all membership/bytes were unchanged and producer was not rerun. Independent review verified all97 blobs, complete graphs/notes/heads/receipts, three runtime/worker closures, exactfinite22 pairs and original/owned realPDF invariance without executing saved code or parsers.

TaskA0 and its independent GO prerequisite are now fulfilled. Source/test implementation may start after root writes its GO receipt; all other B2 implementation/actual/full-test/SPEC/QUALITY/commit gates remain pending. These original drafts and review reports remain external and unchanged. FullL1b/L2/search/scaling/behavior and externalH are not completed by this promotion.

## 11. Concrete B2 scope addendum001

Source-owner valid RED `owner-record-red-008` establishes that current record_attempt catches PdfBindingError as ValueError, writes a rejected event and advances head. Root authorizes a narrow PdfBindingError rethrow before the existing ordinary rejection catch in the already owned batch_jobs.py. A controlled actual-child RED must also test whether _file_replay loses PdfBindingError/PdfCleanupError through nonzero exit into generic BatchError; if confirmed, root authorizes only a fixed trusted-child private envelope/reserved exit with strict parent critical-class reconstruction, preserving ordinary legacy error behavior and successful/public schemas. Never infer critical state from arbitrary error text or execute saved artifact code.

Existing tests/test_l1_pdf_compatibility.py and tests/test_v1_creator_compatibility.py need only the second exact legacy-l1b-b2-pre prefix exclusion for their preserved808-row historical assertion; complete1043/130/8 tests still forbid extra/mixed authority. This is the only scoped-test ownership extension; protected source files and all other contract/actual/final-review gates remain unchanged. Root external receipt `root-scope-addendum-001.json` preserves justification/limits. These routine concrete fixes stay within existing user authorization, with no extra permission or metadata-only commit loop.

## L1b B2 最终工程验收（2026-11-05）

B2从已提交的`b5a924639a66d27e4f9b1a49629c2bd0ce439c46`开发，修改前实际产出选定非PDF ZIP run108/B3149、选定PDF前置拒绝及247文件V1报告；完整前驱来源和外置receipt保持不变。当前只增加前驱119 pin、22精确组合和1 creator，历史权限为1043/130/8，旧对象及matcher函数不变。

显式选择的ZIP内PDF现在与直接PDF共用claim前的工具身份绑定、每任务PDF数量/字节/总时限预算。物理页/行、严格整数定位及UTF-8输入均校验。工具身份或清理异常通过受信子进程的私有74状态保留为阻断，不发布拒绝事件或推进head；未知/畸形74也阻断，普通非保留失败沿用旧行为。未改既有PDF引擎、hostworker或评价器。

| 门槛 | 最终证据 |
|---|---|
| 冻结 | 113份完整测试输入、49运行资源、13指令pins，测试及复核前后相同 |
| 普通全量 | 804项，677.077s，0skip，exit0 |
| 无site全量 | 804项，607.307s，46项可选Pillow skip，exit0 |
| 真实来源试跑 | 未改动SOIL附件PDF的9物理页/153行；外层ZIP明确为controller合成包装，不是作者原始ZIP；无新下载 |
| 原文定位 | rootZIP SHA+成员node+PDF物理8页5行，词面1118.60及实际quote/token spans；role/unit/n/group未知，TableS4列对齐待复核 |
| 迁根 | source-only A4文件/0child；B002 run108及B3149各1当前受信child，整个来源图字节不变 |
| 完整发布包 | 修正后的bundle002：54文件/53payload；迁根后屏蔽W、B002原件、旧输入及网络，重放A/B1/B3通过 |
| 历史兼容 | 19历史路线/38验证child；合计25有效guarded CLI/42验证child；原16完整图及61外置receipt不变，native PDF进程另计 |
| 独立SPEC | PASS，16435B，SHA3202b4d9cad8def2afd959c31bb9099fe137d001f7eb2122f31c4d2d8e4e78e7 |
| fresh QUALITY | PASS，12414B，SHAd4073a0d8ca3a52f2b53c507d9ce7a5a45d8b75c1394c29f97bca988d787ab58；5组自建探针及混合阈值、canonical/raw和B3指针补充核验通过 |

两组全量并行且各自独立TMPDIR，不作为性能对照。实物试跑证明物理读取/词面来源链：抽查一条AI未审note，extraction仍partial，0typed/0canonical、analysis_ready=false，不能据此声称科学取数准确率或完整目标搜索。原真实十篇结果仍为9partial/1needs_input、815 AI notes、0typed/0canonical；H人工方案/标签/独立性待完成。

实际B001首稿把披露字段放入不支持的protocol顶层，产品正确拒绝；改为既有target内容及外置manifest后新建B002，未放宽schema。独立SPEC发现bundle001外置guard遗漏B002原目录，首次无原件声明无效且不计最终验收；保留首稿后修正外置脚本，新建完整bundle002通过。所有首失败、源码RED、notes UTF-8及深层74帧回归记录保留。

外置证据根为`work/research-scale-20261105/l1b-b2-implementation-001/`：`root-final-matrix-v001.json`、两份独立报告、`root-historical-invariance-v001.json`及各actual/legacy/bundle记录。双审只允许更新六份共享状态文档，113输入及两份指令继续保持冻结；按17文件allowlist执行本地提交，提交后Git树和主工作区快进由`commit-receipt-v001.json`及`main-integration-v001.json`记录，不为提交编号再造状态提交。

完整L1b工程门槛已通过，实际本地交付以这些Git收据为准。接下来是L2a直接本地PDF/TXT/DOCX typed候选→独立复核→新版本导出；ZIP/表格typed留L2b。L2整体、RIS/筛选、千篇调度、skill入口精简、行为评测及其余目标批次仍未完成，原生goal active；H保持外部pending。
