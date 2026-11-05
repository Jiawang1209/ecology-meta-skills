# L1b Local Archive and Selected Member Readings Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development with one source/test owner, root-owned shared docs and concrete evidence, then independent SPEC and fresh QUALITY. Steps use checkboxes. **Root-promoted after independent review004 READY.** Accepted L1a parent and genuine prechange capture are independently verified below; A+B1 implementation is authorized. B2 and full L1b completion remain later gates. User authorization for batch implementation, subagents, independent reviews, validation and local commits persists; this draft does not request renewed permission.

**Current checkpoint:** A+B1 engineering acceptance is PASS (775 normal / 775 no-site with46 optional Pillow skips, independent SPEC then fresh QUALITY). B2 remains mandatory and pending; draft/promotion notes below retain their historical state. Section18 records the current exit, and external post-commit receipts prove Git delivery.

**Goal:** Read a user-supplied local ZIP through a complete, bounded archive lineage graph and explicitly selected leaf readers, preserve source-bound notes, and close the graph through B1/B3 and moved portable replay without requiring invented download provenance.

**Architecture:** Reuse `file-readings/1` and `semantic-notes/1` as the accepted graph; add one versioned direct ZIP reader/raw schema, a separate source-only archive inventory CLI for controller selection, and flat member locators. First checkpoint A+B1 supports archive integrity plus selected non-PDF leaves; checkpoint B2 adds claim-before-execution selected PDF leaves using the exact accepted L1a binding. **L1b as a whole completes only after both checkpoints**, genuine DOCX-ZIP and selected-PDF-wrapper pilots, B1/B3/full-bundle migration and dual review; A-only or non-PDF-only is explicitly partial L1b.

**Tech stack:** Python3.9+ standard library, existing `bounded_zip.StrictZipReader`, current direct DOCX/CSV/TSV/XLSX/TXT/XML readers, and accepted L1a Poppler adapter for explicit B2 PDF leaves. No new model, network retrieval, author-code execution, global installation or external Python closure.

## 0. Approval and immutable parent gates

Accepted L1a predecessor is the actual committed **`e5ad4e86f799d797a223bc1714dbb2d60d87bdd3`**. Both main checkout and W were independently observed clean at this commit while drafting. Root supplied completed L1a acceptance; this draft independently binds the committed bytes and authority, and does not rerun or invent L1a tests. For checkpoint A+B1, `PARENT` means only that exact literal; verify `git rev-parse e5ad4e86f799d797a223bc1714dbb2d60d87bdd3^{commit}` equals it. PARENT is never artifact-controlled. Checkpoint B2 must bind its own actual accepted A+B1 commit and repeat prechange capture before its mutation; that later commit is not yet available. Two checkpoint commits are sufficient; do not create a metadata-only recursive freeze commit.

The existing `l1b-parent-preflight-001/parent.json` (SHA256 `dcc39822ca3c42f28dc2fe2f172094fc2b7eb6620171c63c0050949172ae7a42`) is **Git-derived metadata only, not producer or replay evidence**. All its94 repository source rows were independently rechecked against the e5ad Git object, size and SHA256. Source roots are exactly `skills/ecology-meta-extraction`, `benchmarks/evaluate_extraction.py`, and `tests`; each tracked source is regular100644/blob. Do not execute this metadata, a historical registry, or saved artifact code. The fixed-Git export in Task A0 is the only historical producer allowed to execute for capture, after whole export verification; it is a trusted source export, never `run/runtime`, archive `toolchain`, report `implementation` or another artifact-owned implementation.

### 0.1 Repository source inventory versus artifact profile inventory

The preflight inventory rows retain repository-relative `path` plus `git_blob,bytes,sha256`. They are **not canonical artifact-profile rows**. Construct artifact rows with exactly `{path,sha256,bytes}`, never `git_blob`; runtime logical path is `runtime/skill/` plus the suffix after `skills/ecology-meta-extraction/`; collection/prediction path is `toolchain/` plus basename. Runtime includes the accepted skill's `.py/.md/.json` closure; collection includes its Python closure; predictions includes that closure plus `benchmarks/evaluate_extraction.py`. Sort each normalized inventory by logical path; canonical JSON is section4's exact no-newline encoding. No source row can escape its fixed root, collide after normalization, be omitted or be supplemented by filesystem discovery outside this committed set.

| Committed e5ad closure | Entries | Canonical normalized JSON bytes | Canonical normalized SHA256 |
| --- | ---: | ---: | --- |
| Runtime |47|6716|`0381a531a9988f3a4c0320ef021b25f7332469b02be64d001248fcf29d20d63c`|
| Collection |34|4443|`e1f31dd0d1a31217c970da73750e2aeab374f5e2c3e52ae017973593f9be406c`|
| Prediction / whole V1 creator implementation |35|4577|`7289ac0452664442f65c86fffc36e022dfaacc5bd7183927ff9e01b971925701`|

These are116 inventory entries and48 distinct source SHA256 values; overlapping inventories deliberately repeat pins. Whole creator includes the complete35-file prediction toolchain, not just evaluator. Evaluator itself is76945 bytes / SHA256 `57422e3b40577301c4c093c6d1c5e8fe001138d47c17b9661fc08713633d2817`. Profile registry itself is174670 bytes / SHA256 `7f8a98fdb99bb1ea74f26db09f81f5825f39d7661e9bed324e72df880451c4f5` / Git blob `f492bf8f3c2a9d4709155d4ceee164f07928e010`. Preserve these whole parent values as new historical profiles; never replace old historical objects with current subsets.

### 0.2 Final literal authority and finite compatibility

Counts below are reconstructed from **every** top-level literal assignment and subsequent literal subscript insertion/finite union in the e5ad registry AST. Do not import/execute that registry to infer authority. Preflight's `literal_authority_counts` describes initial assignments only (e.g.2 runtimes/2 archives) and is not the final authority count.

| Final committed authority | Exact count/boundary |
| --- | --- |
| `LEGACY_RUNTIMES` |8 whole profiles: a0, b4a008, b4b1, b4b2, c423, f7, k0-pre, l1-pre |
| `LEGACY_ARCHIVES` |14 whole profiles: a0 collection, b4a008 predictions, and both kinds for b4b1/b4b2/c423/f7/k0-pre/l1-pre |
| Historical pin rows |808 across those8 runtime +14 archive inventories |
| `CONTRACTS` |2 exact objects, collection and predictions; unchanged |
| `CURRENT_INSTRUCTION_PINS` |13 exact committed pins; freeze final two edited instruction MDs before producing replacement current literal |
| `ALLOWED_PAIRS` |88 exact tuples; sorted tuple-list canonical SHA256 `8e61ac3e86aa989a7a7b0cb5335c6b6dfb30059fb403a6d83d4f9fb994fe2ee0` |
| `V1_CREATOR_PROFILES` |6 ordered whole pairs: b4b1, b4b2, c423, f7, k0-pre, l1-pre; no a0 or b4a008 creator alias |

In the exact matrix below, row tokens name runtime `legacy-<token>-runtime` (current means `current-runtime`); column tokens name `legacy-<token>-collection` / `legacy-<token>-predictions` (current means `current-collection` / `current-predictions`). Each listed collection pair uses policy `batch-collection/1`, contract `b3-replay-index/1`; each prediction pair uses policy `current_attempt_field_assertions/1`, contract `b4a-current-attempt-assertions/1`. No other tuple is admitted. Thus44 tuples of each archive kind =88, not a cross-product of every profile.

| Runtime | Collection columns | Prediction columns |
| --- | --- | --- |
| a0 | a0,b4b1,b4b2,c423,f7,k0-pre,l1-pre,current | b4a008,b4b1,b4b2,c423,f7,k0-pre,l1-pre,current |
| b4a008 | a0,b4b1,b4b2,c423,f7,k0-pre,l1-pre,current | b4a008,b4b1,b4b2,c423,f7,k0-pre,l1-pre,current |
| b4b1 | b4b1,b4b2,c423,f7,k0-pre,l1-pre,current | b4b1,b4b2,c423,f7,k0-pre,l1-pre,current |
| b4b2 | b4b2,c423,f7,k0-pre,l1-pre,current | b4b2,c423,f7,k0-pre,l1-pre,current |
| c423 | c423,f7,k0-pre,l1-pre,current | c423,f7,k0-pre,l1-pre,current |
| f7 | f7,k0-pre,l1-pre,current | f7,k0-pre,l1-pre,current |
| k0-pre | k0-pre,l1-pre,current | k0-pre,l1-pre,current |
| l1-pre | l1-pre,current | l1-pre,current |
| current | current | current |

For A+B1 add exactly `legacy-l1b-pre-runtime`, `legacy-l1b-pre-collection`, and `legacy-l1b-pre-predictions`, each with source_commit e5ad and the full normalized inventories above. Preserve all808 old pin rows byte/value-exact and add116 =>924 historical pin rows across9 runtimes/16 archives. Preserve the88 tuples unchanged. Let R be exactly the9 rows above and let `historical(r)` replace only current-runtime with legacy-l1b-pre-runtime. For **each exact old tuple whose archive is current-collection/current-predictions**, add only `(historical(r), legacy-l1b-pre-<kind>, same_policy, same_contract)`; there are18 such tuples. Add only the2 tuples from legacy-l1b-pre-runtime to current-collection/current-predictions with their existing policy/contracts. These20 additions are disjoint from the88, making exactly108. Append only `('legacy-l1b-pre-runtime','legacy-l1b-pre-predictions')` to the6 creator pairs, making7. Do not admit current-runtime -> legacy-l1b-pre archive, reverse-time cohorts, new policy/contracts, mixed/subset/extra inventories, or unknown creator aliases. Pure saved labels are never authority. Historical tests project the unchanged old cohort plus this exact20-set; they never weaken historical quantities or switch equality to subset membership.

For B2 use the same finite rule on its **actual accepted A+B1 Git parent** with distinct `legacy-l1b-b2-pre-*` profile IDs. Derive that whole closure and exact source membership from the actual commit, preserving all preceding literals. The fixed rule adds22 tuples (the then10 runtime rows each to each new frozen archive, plus new frozen runtime -> current two), making130 allowed pairs; creator pairs become8. The new B2 parent pin quantities/hashes must be measured from that real commit and are not guessed here. No extra recursion or intermediate profile is required.

- [x] Root rechecked actual accepted e5ad HEAD/clean state for the prechange capture; live mutation still requires expected-head/allowlist checks.
- [x] Root completed genuine Task A0 capture in exclusive external `l1b-archive-implementation-001` before any L1b production/test/two-instruction-MD mutation. Records are `prechange/summary.json` and `prechange-root-verification-v001.json`: unsupported run110 files, B3 collection150 files, V1 report243 files; V1 receipt at `prechange/v1/evaluation/evaluation.json`, SHA256 `797f21f92c8bac8c0a9a763f950696c9c5000a6473a7d8e4a6c14669426bab00`,115333 bytes. Root verified original source bytes/mtime unchanged, legacy ZIP unsupported, producer original path unavailable and no saved artifact replay execution. The exported source is retained as `parent-producer-preserved-not-for-replay`. `capture-attempt001/failure.json` preserves the pre-producer expected-profile normalization harness failure; corrected normalization preceded producer execution. This draft inspected those records; independent capture verification remains pending.
- [x] Root promotes this bound plan after independent verification of the concrete Task A0 evidence. Draft003's structurally READY review remains evidence for unchanged architecture/limits/schema; review only new parent binding/invariants where needed, without restarting resolved design loops. Preserve earlier drafts/reviews.

## 1. Design choice and boundaries

Three approaches considered: (i) fake a V3 registry to call `content_inventory.inventory` (rejected: requires false downloaded/HTTP history); (ii) flatten ZIP members to ordinary independent sources (rejected: loses parent ancestry and can accept detached/reparented equal bytes); (iii) new strict ZIP raw reader under the existing file-readings graph (selected: root source/claim/runtime are already bound, new raw parse remains a known trusted replay result).

The separate A inventory is for bounded controller inspection and explicit selection, not a scientific artifact or implicit authorization of every member. Final B parsing replays the actual root ZIP and verifies selected leaf identities again. No dependency on an absolute A directory survives in accepted B artifacts. The immutable original root ZIP contains every source byte needed for replay; final B does not need to copy all inflated objects again. A can materialize hash-named objects for controller inspection, and its own closed package retains root and exact object closure.

L1b does not add typed candidates or scientific role inference. A/B1/B2 notes remain `ai_unreviewed`, `analysis_ready=false`; publication completeness and target absence stay unknown. L2 must later implement local typed candidates, review decisions/new versions/exports. S1b/S2/Q0–Q2/B/C/D/F and H retain the full current goal.

## 2. Exact file ownership

One owner per checkpoint, only these production paths (all relative W):

| File | Allowed responsibility |
| --- | --- |
| new `skills/ecology-meta-extraction/scripts/local_zip_reader.py` | strict local ZIP graph, source-only inventory/validate CLI, selection/raw schemas, internal bounded member replay; stdlib + existing trusted bounded_zip/content_inventory helpers |
| `skills/ecology-meta-extraction/scripts/file_readings.py` | ZIP explicit plan/legacy variant, trusted leaf callback, flat member channels, raw-package closure; retain existing top-level schemas |
| `skills/ecology-meta-extraction/scripts/batch_jobs.py` | B2 only: detect explicit selected PDF leaf plans before capture/claim; apply existing PDF aggregate budget/binding checks to top-level + selected PDF entries |
| `skills/ecology-meta-extraction/scripts/batch_collection.py` | ZIP physical-document metadata projection excluding raw member payload; add pointer-only member metadata/review-gap rows |
| `skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py` | exact whole accepted parent inventories/finite pairs/creator literal; final current instruction pins |
| `tools/build_skill_bundle.py` | mandatory explicit new helper resource and actual portable boundary text |

Tests: new `tests/test_local_zip_reader.py`, new `tests/test_l1_zip_compatibility.py`, existing `tests/test_file_readings.py`, `tests/test_batch_jobs.py`, `tests/test_batch_collection.py`, `tests/test_skill_bundle.py`, and exact parent-history projections in `tests/test_k0_compatibility.py`, `tests/test_l1_pdf_compatibility.py`, `tests/test_v1_creator_compatibility.py` only when actual global cohort additions require them. Retain original historical quantities/negative behavior; never replace exact expected projections with subset tests.

Root alone owns `skills/ecology-meta-extraction/SKILL.md`, `skills/ecology-meta-extraction/references/batch-workflow.md`, README/GOAL/design/plan/validation/development log and external capture/actual/replay evidence. The source/test owner modifies only the exact listed source/test paths for its checkpoint; independent reviewers do not mutate owner paths. Freeze two instruction MDs before owner emits current literal. Source owners never commit; root commits only final reviewed staged allowlist. `bounded_zip.py`, legacy `content_inventory.py`, `supplement_registry.py`, `attachment_readers.py`, `direct_pdf_reader.py`, `batch_hostworker.py`, `benchmarks/evaluate_extraction.py` and candidate/review production schemas stay byte-identical. If implementation cannot satisfy scope, report concrete need before expanding scope; do not quietly import research_pipeline into the flat skill closure.

## 3. New reader plan: explicit selected members

`READERS` adds `zip: 'local-archive-members@1'`. Existing `reader_plan(source_pins)` defaults a new ZIP entry to the fixed options plus **empty selections**. New API:

```python
reader_plan(source_pins, *, archive_selections=None) -> list
```

`archive_selections` is an optional dict keyed by exact ZIP source pin path; each value is the complete selected-member list below. Unknown root path, non-ZIP root, duplicate key or malformed selections reject before init. Empty selection means inventory-only with no leaf parser invocation. Explicit selection must be frozen before `init_jobs`/claim; changing it creates a new linked run. `validate_plan` validates persisted exact entries rather than regenerating today's default and forcing an upgrade.

ZIP entry retains exact current five fields `source_pin,format,format_reader,options,limits`. Options exact keys:

```json
{
  "acquisition_method": "user_supplied_local",
  "declared_search_history": null,
  "integrity_backend": "zip-stream@1.0",
  "archive_rule": "expand ZIP containers; integrity-check Office packages as opaque document leaves",
  "selection_rule": "explicit root-relative member chain and expected leaf bytes before claim",
  "selected_members": []
}
```

No URLs, HTTP status, retrieval time or registry path is required or fabricated. Existing job source pin role and outer binding paper_id bind this root's role/paper. Content identity (root SHA/bytes) and source occurrence identity (the exact bound source_pin.path) remain separate; every new ZIP channel also carries that trusted relative pin path as specified in section6. If controller derives the job from L0 mapping, it must validate `validate_mapping(..., source_root=...)` and retain its real external receipt, but this new reader does not claim to verify L0 metadata it does not contain. A standalone explicit own-source job is legitimate. `paper_id != study_id`.

Each selected member exact keys:

```json
{
  "member_chain": ["supplement.zip", "tables/results.docx"],
  "sha256": "64 lowercase hex from actual A member bytes",
  "bytes": 578099,
  "format": "docx",
  "format_reader": "docx-strict-wrapper@1",
  "options": {"complete expanded current leaf options": "schema illustration only"},
  "limits": {"complete expanded current leaf limits": "schema illustration only"}
}
```

The options/limits values in the illustration are not literal accepted data: actual leaves use **the exact existing per-format expanded dict** returned/validated by `file_readings.reader_plan` for that format, including DOCX office/attachment limits. The helper must not add a new guessed DOCX schema. Outer selected-member keys are exact. `member_chain` is a nonempty list, each element a validated original member path for one archive level; it is not split on `/` inside an element. Each parent of the last is an actual ZIP node, last must be a non-directory non-ZIP document leaf. Chain length <= archive max_depth. Duplicate chains reject; sort selections lexicographically by tuple(chain) for canonical plan. Expected SHA/bytes must match actual selected node before any leaf parser starts. Same bytes under different chains remain distinct selected occurrences and consume limits independently.

Format identity is derived by the new helper's fixed `_detect_format` wrapper and compared with the explicit request. The wrapper first performs the section5 bounded actual-central-record scan for any PK body, before calling unchanged `content_inventory._format` (which otherwise constructs ZipFile too early). Only when that detector returns unsupported, a fixed `.xml` suffix plus strict UTF-8-sig decoding may yield xml; the selected existing direct JATS parser still decides XML validity. No other generic XML or extension fallback is added. No extension-only executable routing. A+B1 allowed selections: DOCX, CSV, TSV, XLSX, TXT, XML; XML only if its current JATS reader independently validates it. PDFs remain graph nodes with explicit unread/pending-PDF gap and any PDF selection rejects at plan validation/claim. B2 adds PDF by the exact current L1a format_reader/options/limits contract. Selection of ZIP/directory/unsupported/legacy DOC/XLS/image/author code is rejected; such nodes remain explicit unselected/unread objects in the tree.

Legacy ZIP compatibility: exactly suffix.lower()=='.zip', format='unsupported', format_reader='unsupported@1', options={}, limits={'max_bytes': positive nonbool int <=134217728} remains valid with its original unsupported raw dict. No other format fallback becomes legal. Existing unsupported errors/shape and old source ordering remain unchanged; current default must never rewrite old artifacts.

## 4. Per-phase limits, accounting and output bounds

New ZIP limits exact top-level keys: `max_bytes`, `archive`, `inventory_wall_timeout_ms`, `max_selected_members`, `max_selected_declared_bytes`, `max_metadata_json_bytes`, `max_selected_parse_json_bytes`, `max_raw_parse_json_bytes`, `max_selected_channels`, `max_channel_text_bytes`.

| Key | Default | Hard |
| --- | ---: | ---: |
| max_bytes | 33554432 | 134217728 |
| inventory_wall_timeout_ms | 30000 | 300000 |
| max_selected_members | 8 | 32 |
| max_selected_declared_bytes | 134217728 | 536870912 |
| max_metadata_json_bytes | 8388608 | 33554432 |
| max_selected_parse_json_bytes | 33554432 | 134217728 |
| max_raw_parse_json_bytes | 67108864 | 201326592 |
| max_selected_channels | 200000 | 1000000 |
| max_channel_text_bytes | 16777216 | 67108864 |

`archive` is the complete exact existing content_inventory DEFAULT_LIMITS/HARD_LIMITS five-key dict: member32MiB/128MiB, total128MiB/512MiB, files200/10000, depth3/16, ratio200/10000. Only archive.max_depth accepts zero. All other limits require `type(v) is int`, 1<=v<=hard; unknown/missing keys, bool/float/nonfinite reject. Require max_metadata_json_bytes<=max_raw_parse_json_bytes and max_selected_parse_json_bytes<=max_raw_parse_json_bytes; lower total cap may still reject a concrete output. Limits are frozen, not widened during replay. Select the separate-success-metadata rule: max_metadata_json_bytes applies only to a successful A manifest and a B completed-inventory result (status read or partial with inventory_complete=true). A root-level B error (status read_error, inventory_complete=false) is **exempt from that success-metadata cap**, including when it retains frozen options/limits larger than max_metadata_json_bytes; it is not completed-inventory metadata. It remains strictly subject to the exact root-error schema and max_raw_parse_json_bytes below. Failed A still publishes no manifest of any kind. Before accepting a ZIP configuration, build the fixed empty root-error envelope for each allowed code/stage using these exact options/limits and require max_raw_parse_json_bytes >= the largest canonical error-envelope length. Too-low max_raw_parse_json_bytes is a configuration rejection before init. No minimum error-envelope floor is imposed on max_metadata_json_bytes: a positive value such as1 is legal and can cause a bounded B metadata_limit error; success-metadata limits never widen at runtime. All root-error retained fields and accounting are fixed in section6.

Numeric data rules: selected.bytes is a nonbool int, 0<=bytes<=min(archive.max_member_bytes, selected leaf limits.max_bytes); empty text leaves are permitted when the selected reader permits them. Selected SHA uses the existing lowercase64hex contract. Every node.bytes is a nonbool int in 0..archive.max_member_bytes; root.bytes additionally must be <=max_bytes (therefore <=min(max_bytes,archive.max_member_bytes)); directories have bytes0. Node.depth is a nonbool int in 0..archive.max_depth and must equal len(member_chain). Node IDs/order/parent/chain/hash/format are exact replay-derived values. Completed usage.files_checked is a nonbool int in 1..archive.max_files (root counted); completed usage.bytes_checked is a nonbool int in 0..archive.max_total_bytes. For the new ZIP schema equality is canonical JSON/type-sensitive, not Python bool==int equality. Preserve existing non-ZIP TXT and other legacy raw equality semantics; do not globally canonicalize old readers to obtain a new ZIP assertion. Root selection count and declared-byte sum are checked before init and again against actual nodes before any callback. B2 adds every selected PDF occurrence to existing L1a combined per-job PDF count/bytes/sum-wall admission alongside top-level PDFs.

### Phase I: one inventory traversal invocation

Charge the root container once, each actually inflated member occurrence once, and each opaque Office internal occurrence once in **that inventory pass**. Directories count as files and carry zero bytes. Repeated equal-byte occurrences are charged independently. Nested ZIP bytes are charged when inflated as a member; its own child members are charged on their inflation, without charging the same nested container a second time just because it becomes a traversal root. Office internal entries are inspected/charged but do not become public graph child nodes. The classic central-record scan/probe/hash/copy/readback work consumes the inventory deadline but is not additional inflated-byte/file usage.

`usage={files_checked,bytes_checked}` reports only this completed inventory invocation. Root hash/copy rereads, A output copies, later direct-reader passes and every later trusted replay are separate work. The inventory max_total_bytes is **not** an end-to-end IO/parse/copy or peak-memory cap. Immutable root source bytes, inflated payloads, ZipInfo metadata and serialized output may coexist within their separate finite bounds; do not describe total inflation as process RSS.

Use one absolute monotonic deadline from source verification through complete archive validation/tree derivation and final source verification. Check before/after bounded root/member reads, every central-record scan iteration, graph emission, format probe and strict reader call; wrap the archive fp seek/read so StrictZipReader compressed reads check it. The deadline does not preempt one zlib or blocking OS call. Public completed usage is returned only after full pass success. Partial counters remain external diagnostics, never a completed public usage claim.

### Phase II: explicitly selected direct readers

Preserve the exact independent existing leaf budgets. In particular DOCX currently has its own strict Office pass followed by attachment_readers.read_docx's independent Office/XML pass; XLSX owns its own strict reader/budget. Those calls do not receive the inventory ledger, so neither combine their bytes into usage nor claim a single shared inflation account. Each selected occurrence repeats its direct-reader work and consumes that reader's limits even when another occurrence has equal SHA. PDF leaves retain all accepted L1a per-document source/probe/info/page/cleanup budgets.

The finite work envelope is one inventory pass plus frozen count/declared bytes and the independent selected-reader budgets. Inventory wall_timeout does not include all selected parses; Q0-Q2 must later impose any project/pipeline deadline. No new global hard scheduler deadline is claimed here.

### Phase III: deterministic selected-output and metadata gates

Define `canonical_bytes(value)` by the **exact current batch.canonical rules**: UTF-8, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False, no trailing newline. The new helper may implement the identical stdlib serialization locally to avoid importing batch_jobs/file_readings cyclically; tests compare byte-for-byte with current batch.canonical. Every new/free binding string must successfully encode with strict UTF-8; reject unpaired high/low surrogates rather than using replacement, surrogatepass or a lossy normalization. Preserve accepted L1a strict validation of interpreter absolute_path/implementation/version/cache_tag and every available tool absolute_path/version. Keys, enum values, hashes and source/member paths also retain their exact existing schema restrictions; strict UTF-8 is additional admission, not permission to widen them.

For every selected occurrence, compute `n=len(canonical_bytes(raw_leaf))` immediately after its fixed reader returns and before appending its raw_parse to the retained selected_documents list. The running **sum** of n must be <=max_selected_parse_json_bytes. Only raw_leaf objects count in this ledger; selected wrappers, source pins/plans/root metadata do not. Duplicate equal-byte/identical-output occurrences are charged each time. This is an additional **post-reader output** gate, not a promise that an unchanged legacy parser cannot first allocate its independently bounded result.

Count selected channels before source/text deduplication: flatten only each trusted selected leaf's existing channels, then for every occurrence increment one channel and `len(text.encode('utf-8'))` in the **aggregate** text ledger. max_selected_channels bounds count; max_channel_text_bytes bounds the aggregate decoded-channel UTF-8 bytes across all occurrences, not a per-channel byte limit. Empty channels count one and zero bytes. Existing leaf-specific line/cell bounds remain. These gates apply before retaining that additional channel for the public projection; no identity/text dedup can evade them.

Completed-inventory metadata limit: a successful A local-archive.json must equal canonical_bytes(manifest) with no newline and be <=saved max_metadata_json_bytes; materialized source/objects are not metadata bytes. B **completed-inventory** metadata (only status read/partial, inventory_complete=true) is canonical_bytes(raw_zip with each selected_documents entry's raw_parse removed but all its other fields kept); it includes complete options/limits/source/graph/usage/warnings/scope/plans/wrappers and must fit max_metadata_json_bytes. Check prospective private graph/selected-wrapper metadata before retaining each addition and again before emitting the completed-inventory result. An overflow discards that candidate and produces the fixed atomic B metadata_limit root error; that error uses section6's separate root_error_json_bytes ledger and is exempt from max_metadata_json_bytes. It is not measured, reported or validated as successful A/B inventory metadata. Do not label an otherwise supported document permanently unsupported because one requested cap is too low. Preserve the limit reason and require a new explicit plan if a larger allowed success-metadata budget is desired; never widen the frozen limit during replay.

Full-raw gate applies to **both** result classes: len(canonical_bytes(full_raw_zip))<=max_raw_parse_json_bytes for completed-inventory results and the exact root_error_json_bytes<=max_raw_parse_json_bytes for root-level errors. For completed-inventory output, wrapper metadata and selected output count once as part of the actual final object; this cap is separate from the sum raw_leaf ledger. For root errors, all retained fields count once under the fixed section6 envelope and its pre-init floor; the success-metadata cap and selected-leaf/channel output gates do not apply to the cleared error object. The helper emits nothing until the gates applicable to its result class pass. Failed A never emits an error manifest. No hidden exception to the full-raw cap, schema or frozen-budget rule is allowed.

New A input JSON read: reject symlinks/special/nonregular files, stream at most HARD.max_metadata_json_bytes+1 (33554433) bytes before UTF-8 decode/JSON parse, then reject one-over before decoding. Reject duplicate keys, nonfinite constants and structural depth>64 using a bounded predecode nesting scan that respects quoted strings/escapes. After decoding/strict limits validation, require actual raw length<=saved max_metadata_json_bytes and exact canonical encoding. No `batch.load`/unbounded read for this new manifest. Metadata bytes hard cap does not purport to retrofit old B1 outer JSON loading; emitted new ZIP raw is separately bounded as above and exact replay still checks it.

## 5. Helper APIs and strict graph

New flat helper APIs (no artifact-selected imports/callbacks): `LocalZipReadError(Exception)` carries code/stage from the fixed root enums; `LocalZipBindingError(ValueError)` carries the fixed binding code. They are distinct classes; neither derives from the other.

```python
reader_options(selected_members=None, *, snapshot=False) -> dict
reader_limits(limits=None, *, snapshot=False) -> dict
validate_selections(options, limits, *, pdf_allowed=False) -> list
_preflight_central(fp, *, file_bytes, remaining_files, budget) -> dict
_detect_format(body, name, *, remaining_files, budget) -> str
inspect_archive(path, limits, source_pin) -> dict
inventory_local_zip(path, source_pin, out, *, limits=None) -> Path
validate_local_zip_inventory(path, *, expected_manifest_sha256=None) -> dict
read_zip(path, options, limits, source_pin, *, leaf_reader) -> dict
```

`inspect_archive` returns complete deterministic metadata plus a private in-memory payload map used only by trusted controller/read_zip code. Public raw/A JSON must never serialize Python bytes or dynamic paths. `leaf_reader` is a callable supplied only by current trusted `file_readings._zip_leaf_reader`; it is not accepted in options/CLI/artifact metadata. Helper never imports file_readings, avoiding a cycle. The fixed callback accepts `(body: bytes, leaf_request: dict, occurrence_index: int) -> dict` and calls current existing reader code using an owned temporary regular file with controlled basename `L00001.<known-format>`, never the member display name. That leaf's source pin has generated safe path, exact SHA/bytes and the existing root source_role/source_version where applicable. PDF B2 passes the actual parent runtime to existing parse_file. No reader invocation for unselected leaves.

`inspect_archive` return public portion exact keys `root_source, limits, usage, nodes, inventory_complete`. Its root_source and usage are non-null only on complete success; source/graph failure raises the precise local read/binding exception and publishes no partial inspect result. `root_source` is SHA/bytes only, matching supplied source_pin and actual regular no-follow root bytes before/after. Private key `_payloads` maps node_id to immutable byte strings and is excluded before serialization. `inventory_complete` true only after complete replay, never prefix success. Phase-specific accounting and completed-inventory metadata caps, with the separate bounded B root-error envelope, are section4; private payloads cannot be serialized into A or B JSON.

Node exact keys:

```json
{
  "node_id": "N00001",
  "parent_id": null,
  "member_name": null,
  "member_chain": [],
  "depth": 0,
  "format": "zip",
  "sha256": "actual full hash",
  "bytes": 569957,
  "object_path": "objects/<actual-sha>.zip",
  "status": "container"
}
```

Root is N00001, parent/member null, chain[], depth0, formatzip. Nodes assigned depth-first in actual central-directory order. Child chain appends its original entry.filename; child parent_id points to that exact parent occurrence. Directory nodes have object_path=null and status=directory. Other node statuses: container for ZIP, leaf_unread for supported document/PDF, unsupported for unsupported/doc/xls/image. Equal SHA may share object_path but retain separate node IDs/parents/chains. An Office document leaf has no public child nodes for internal OOXML parts, yet every internal entry is safety/integrity/budget checked. Root must actually be a ZIP container, not an Office package renamed .zip. Format detector includes XML text only by explicit current direct suffix/decoding checks; scientific XML validity remains leaf reader's responsibility. No macros/code execute.

Inventory package exact members: `local-archive.json`, `source/root.zip`, and the unique non-directory `objects/<SHA>.<known-format-or-bin>` files declared by the exact graph. `local-archive.json` exact keys: schema_version='local-archive/1', acquisition_method='user_supplied_local', declared_search_history=null, source={path:'source/root.zip',sha256,bytes}, limits, usage, nodes, inventory_complete=true, scientific_contents_parsed=false, human_reviewed=false, analysis_ready=false. No paper/study claim is made by standalone A. Save external receipt SHA/bytes; expected_manifest_sha256 optional validation anchor.

A validator checks exact schema, bounded JSON, closed physical membership, source pin and every materialized object, then replays source/root.zip with current trusted helper/StrictZipReader and compares the **entire** tree/usage/metadata. Extra, missing, detached, reparented, reordered or duplicate-path entries reject. A coordinated replacement of all input bytes and all metadata is not cryptographic authenticity; preserve an external trusted receipt.

### Bounded central-record admission before any format probe

`_preflight_central` is a new-helper-only admission scan, not a replacement ZIP inflater. Before the **first** ZipFile construction for root/nested ZIP/Office format detection (including inside unchanged content_inventory._format), parse the EOF-anchored end record through the inventory checking fp. Require classic EOCD signature, no ZIP64 record/locator, disk_number=disk_start=0, entries_this_disk==entries_total, classic sizes/offsets below 0xffffffff, exact comment/end-record span ending at actual file EOF. Compute the same effective central start as current ZipFile (`concat=eocd_location-size_cd-offset_cd`, start=offset_cd+concat), reject negative concat/start, and require start+size_cd==eocd_location with bounded actual-file ranges. Central records and all their variable spans must lie strictly inside that exact central range.

Walk that range using one 46-byte fixed central header at a time (`zipfile.structCentralDir`/sizeCentralDir), require central signature, obtain nlen/xlen/clen and disk_start from fixed header. Require disk_start=0 and non-sentinel classic sizes/offsets/extraction version; walk bounded extra-field TLVs and reject ZIP64 extra ID1. Check full `46+nlen+xlen+clen` span before reading/skipping variable bytes; every actual record increments the real count and checks `actual_count<=remaining_files` **immediately**, regardless of EOCD claimed count. No ZipInfo, full directory bytes, member bodies or per-record retained list is created by this scan. Check deadline every header/TLV/read iteration. Exact range consumption and actual_count==EOCD entries_total are mandatory at end. The scan result is only actual_count/central_start/central_bytes for the trusted caller; malformed or resource violations fail before ZipFile can allocate its list. Honest large EOCD counts may reject early, but false-small counts never bypass the actual walk.

Call `_preflight_central` before every helper-controlled ZipFile/probe construction, using the current remaining inventory file budget. Then unchanged _entries + StrictZipReader verify names/types/local structure/actual inflation. A stable immutable bytes body may be inspected repeatedly, but each probe consumes deadline and does not charge an inflation it did not perform. Leaf DOCX/XLSX parsing happens only after this inventory pass has already admitted and integrity-checked those exact Office bytes; its existing independently bounded passes remain unchanged. Fixed XML wrapper behavior is section3; it does not mutate legacy _format.

Both A and B reject traversal/absolute/drive/backslash/NUL/empty/. /.. path components, duplicate member names, symlink/special/encrypted entries and unsupported ZIP structures through existing exact checks. The root input rejects symlinks/special files; hash is streaming no-follow with pre/post file identity and source SHA/bytes verification. New root source must be a regular immutable owned copy for B. Publication uses existing atomic no-replace staging; never merge output directories or write under the original source root.

## 6. B raw schema and member channels

`read_zip` strict raw_parse top-level keys:

```json
{
  "format": "zip",
  "format_reader": "local-archive-members@1",
  "status": "partial",
  "complete": false,
  "options": "exact expanded ZIP options dict",
  "limits": "exact expanded ZIP limits dict",
  "backend": {"reader":"local_zip_reader","version":"1.0","integrity_backend":"zip-stream@1.0"},
  "root_source": {"sha256":"actual root SHA","bytes":569957},
  "inventory_complete": true,
  "usage": "exact archive usage dict",
  "nodes": "complete graph node list from section5",
  "selected_documents": [],
  "scope": [],
  "warnings": [],
  "error": null,
  "review": {"status":"unreviewed","human_reviewed":false},
  "scientific_classification": "not_performed"
}
```

Illustrative string placeholders above are type labels in the plan, not accepted JSON values. Implementation requires actual dict/list values exactly as defined in their sections. `usage` is exactly the completed inventory-only ledger in section4; no elapsed/PID/random host path. On any root-level read_error, root_source and usage are JSON null as defined below; it is a cleared root-error envelope exempt from the successful-inventory metadata cap but strictly bounded by max_raw_parse_json_bytes and its pre-init floor; the outer copied source pin is still independently verified by file_readings, not relabeled as completed ZIP parsing. `selected_documents` entries exact `{node_id,member_chain,source:{sha256,bytes},reader_plan,raw_parse}`. reader_plan is the expanded leaf entry with generated safe source_pin path `inputs/L00001.<format>` and exact selected SHA/bytes; order is canonical selected_members order. raw_parse is exact current direct leaf output, not normalized/table-corrected text. Root ZIP source SHA stays the evidence source SHA for notes; exact bound root source_pin.path additionally distinguishes source occurrences in every ZIP channel locator; leaf SHA is retained independently in the selected-document graph. No cached A output authorizes skipping root replay.

Status/complete:

- Archive succeeds but selection is empty: partial/false; nodes complete; scope says inventory-only, no member text read. Never report read just because all ZIP members inflated.
- Nonempty selection, every selected leaf returns read/complete and **every non-directory non-ZIP document leaf is selected**: read/true within declared physical reading scope only. This is not scientific completeness or target absence.
- Any unselected/unsupported leaf, selected partial/dependency_missing/read_error: partial/false; full safe inventory remains, per-leaf raw status/error kept. No selected raw error promoted to read. Parent scope/warnings enumerate each node gap; PDFs left unselected in A+B1 remain explicit pending B2.
- Root unsafe/corrupt/source-unavailable/archive/output/deadline failure: read_error/false, inventory_complete=false, root_source=null, usage=null, nodes/selected_documents/scope/warnings=[], error exactly `{code,stage}` with fixed string enums; no partial graph/channels consumable. This exact cleared B error is exempt from max_metadata_json_bytes, never completed-inventory metadata, and still must satisfy the full-raw cap/pre-init error-envelope floor. Preserve no arbitrary exception text, paths, tool stdout or elapsed values in error.
- Source pin mismatch or selection SHA/bytes/format mismatch raises `LocalZipBindingError(ValueError)` and blocks publication; it is not a stable document read_error. Configuration/selection schema mismatch rejects before parser execution. B2 `PdfBindingError` and `PdfCleanupError` propagate unchanged through callback/helper/parse/read_files/internal replay/standalone; no broad catch converting them to ZIP read_error. Cleanup failure never becomes accepted B1 terminal result.

Root error code enum: source_unavailable, source_bytes_limit, invalid_archive, inventory_limit, inventory_timeout, metadata_limit, selected_parse_limit, selected_channel_limit, raw_output_limit. Stage enum: source, inventory, selected_output. source_unavailable/source_bytes_limit use source; invalid_archive/inventory_limit/inventory_timeout/metadata_limit use inventory (metadata_limit during final B metadata emission still maps inventory); selected_parse_limit/selected_channel_limit/raw_output_limit use selected_output. Error has no message/details/partial counters. All root errors clear complete/inventory_complete to false, root_source/usage to null, and nodes/selected_documents/scope/warnings to []; options, limits, backend and fixed review/scientific_classification remain. No partial root metadata or selected channel is consumable, including when a post-reader output gate failed after a successful private inventory. These cleared B errors follow the separate full-raw-bounded envelope rule; max_metadata_json_bytes applies only to the successful A/completed-inventory B classes and is not re-applied to this error. Expected corrupt/archive/resource exceptions are translated at their precise boundary; do not catch all ValueError around leaf callbacks or all Exception. Specifically, root stat/open/read OSError maps source_unavailable; helper-owned count/byte/depth/ratio admission/ledger failures map inventory_limit; helper deadline maps inventory_timeout; scoped ZipFile/unchanged _entries/StrictZipReader failures (BadZipFile/LargeZipFile/ZipIntegrityError/zlib/EOF/unsupported structure) map invalid_archive without string-matching exception text. Resource conditions detected by the helper retain inventory_limit, while integrity-reader rejection of a false declared size/ratio remains invalid_archive. Callback invocation lies outside that scoped archive exception catcher; only the explicit local PhaseIII output-gate errors may clear its returned raw as selected_output failure. Do not catch unrelated programmer/runtime errors as valid document errors. `LocalZipBindingError` codes: source_identity_mismatch, selected_member_missing, selected_member_identity_mismatch, selected_member_format_mismatch. Stable messages contain code only. Failed A publishes nothing, retains external diagnostics; A metadata overflow is a local read error code metadata_limit and publishes no manifest; B metadata overflow produces only the section6 cleared, max_raw-bounded root error, exempt from the successful-inventory metadata cap. Successful A has no error fields at all. B stable read_error may be integrity-valid only if exact replay returns the same raw, with all_sources_read=false. Transient timeout that does not reproduce must fail exact validation, not be normalized away.

### Exact root-error JSON and accounting (separate from completed-inventory metadata)

The root error uses the same strict ZIP raw top-level key set from section6 and **exactly** these values:

```python
error_raw = {
    'format': 'zip', 'format_reader': 'local-archive-members@1',
    'status': 'read_error', 'complete': False,
    'options': exact_frozen_options, 'limits': exact_frozen_limits,
    'backend': {'reader': 'local_zip_reader', 'version': '1.0',
                'integrity_backend': 'zip-stream@1.0'},
    'root_source': None, 'inventory_complete': False, 'usage': None,
    'nodes': [], 'selected_documents': [], 'scope': [], 'warnings': [],
    'error': {'code': one_fixed_allowed_code, 'stage': its_fixed_mapped_stage},
    'review': {'status': 'unreviewed', 'human_reviewed': False},
    'scientific_classification': 'not_performed',
}
```

`exact_frozen_options`/`exact_frozen_limits` denote the already validated immutable plan dicts, and code/stage are the exact fixed enum/mapping above; there is no arbitrary message/details or additional JSON field. `root_error_json_bytes = len(canonical_bytes(error_raw))` counts **every retained field exactly once**, including options/limits and the actual fixed code/stage. Require root_error_json_bytes<=max_raw_parse_json_bytes before return/emission; the pre-init largest-envelope floor guarantees every allowed error shape fits. This is the only serialized error-size ledger. No root_error_json_bytes field is added to raw or falsely labeled success metadata. The success-metadata cap does not apply to error_raw. Cleared nodes/selected_documents mean there is no public selected output/channel to charge; consumed private reader/inventory work is not refunded, shared with another attempt or reported as completed usage. No automatic retry occurs. Standalone and B1 trusted replay must apply this same result-class rule after checking exact raw equality.

A has **no** root-error manifest: the same failure is a local exception/diagnostic outside its output directory, with no publication. The new A validator's hard+1 bounded read and saved successful-manifest metadata cap remain unchanged. A failed root can never be smuggled in as an A inventory with false completed counters.

Physical channel projection uses `_channels` only for selected raw leaves and current trusted known formats. Each locator is a flat scalar dict:

```json
{"kind":"zip_member","root_source_path":"inputs/A.zip","node_id":"N00002","format":"docx","leaf__part":"word/document.xml","leaf__element_path":"/document/body/tbl[1]/tr[2]/tc[1]"}
```

Algorithm: extend `_channels(parsed, *, source_pin=None)` with optional trusted document context. `_validate_notes` always passes each already validated document.source_pin into `_channels`; ZIP requires that pin and exact path/SHA/bytes correspondence with its validated root. Legacy non-ZIP projections ignore this optional argument and remain byte/shape identical. Start ZIP locators with exact keys kind/root_source_path/node_id/format, deriving root_source_path only from that verified bound source_pin.path (portable relative inputs path, never absolute host/A path or caller label), then prefix **every** existing leaf locator key with `leaf__`, preserve scalar str/int values. Reject non-scalar/unknown leaf locators under the selected reader contract; no arbitrary recursive text search. No invented page/bbox/table coordinates. Same text in two nodes or two equal-byte ZIP root occurrences yields distinct locators. Effective resolution is root SHA + exact bound root source path + node_id + prefixed trusted leaf locator; SHA alone proves content, not occurrence. Evidence quote/token spans remain decoded-character spans in one physical leaf channel; full numeric lexemes and n rules remain existing `_validate_notes` behavior. `source_sha256` is root ZIP SHA, so changing the root occurrence path, member/body/node correspondence or selection cannot create a valid channel unless that exact occurrence actually selected and replayed it. An explicitly cited B occurrence that is validly selected is a different valid source location; validator does not infer an unstated intention to cite A. Semantic coverage preserves the existing one-record-per-root-SHA rule for compatibility, with searched_locators carrying root_source_path to distinguish every selected occurrence explicitly; archive inflation does not imply semantic search of all members.

Raw package remains file-readings/1's exact schema and file map: protocol.json + root sources copied under current safe basename rule + file-readings.json. ZIP member raw parses live inside the ZIP document raw_parse, and all underlying bytes replay from the pinned root ZIP. No new saved executable, absolute A path, undeclared object, auxiliary lineage file or arbitrary artifact type is admitted. Existing unique-source-basename contract still applies to jobs; controller uses unique safe root filenames, original local relative paths stay in its L0 receipt.

B1 known handler stays `_file_replay -> current batch_hostworker.replay_artifact -> validate_file_readings/validate_semantic_notes`. Expected outer binding/runtime from actual main claim is unchanged. Existing hostworker all_sources_read consumes root ZIP read/complete; exact status rules above prevent inventory-only from succeeding. Extraction still requests candidates and remains partial even after physically complete ZIP notes. No new requested-artifact enum or altered result shape.

B raw scope/warnings are fixed: for successful inventory with empty selection, scope is exactly `['complete bounded root archive integrity; inventory only; no member text reading or target search']`; with nonempty selection, scope is `['complete bounded root archive integrity and explicitly selected physical member readings; no target search, OCR upgrade or scientific completeness claim']` for a successful inventory. Root warnings are a list of exact `{code,node_id}` entries in public node order: unsupported leaf -> code unsupported_leaf; supported but unselected leaf -> unselected_leaf; selected raw not read/complete -> selected_leaf_incomplete. Directory/ZIP containers produce no leaf warning. Codes fixed strings, node_id an exact graph node ID; no text excerpt in these warnings. Empty archive/empty selection remains partial even if warnings empty. Root read_error clears this scope/warnings per the atomic rule above and is validated only as the separately bounded error envelope, not successful-inventory metadata.

### Exact B3 metadata/pointer projection

Use existing `entity/add` namespaces and full artifact/source path/pointer context, never node_id/SHA alone globally. All rows retain outer job/paper/revision/attempt/scientific-null identity behavior. New ZIP projection is only selected when the trusted raw reader ID is local-archive-members@1; legacy non-ZIP projection remains unchanged.

1. Existing `physical_document` row record exact keys: source_pin, copied_source_path, raw_parse. Its ZIP raw_parse is the whitelist `{format,format_reader,status,complete,options,limits,backend,root_source,inventory_complete,usage,scope,warnings,error,review,scientific_classification}` only. Exclude nodes and selected_documents entirely, not merely their leaf raw_parse. The row's existing lineage points to `/documents/I` in the accepted raw file. Its physical_reading_only queue record is exactly this projected metadata, never the original whole doc.
2. New entity_type `archive_member`, original_id=node_id. Record exact keys `{root_source_path,root_source_sha256,node_id,parent_id,member_name,member_chain,depth,format,sha256,bytes,status}`; root_source_path comes from this doc.source_pin.path and root_source_sha256 from doc.source_pin.sha256. Copy the remaining node fields by explicit whitelist. **Omit object_path**; it remains only in the original raw node reached by lineage `/documents/I/raw_parse/nodes/J`. No virtual object marker or new supporting file path. Ask queue kind archive_member_gap only for unsupported/unselected/incomplete leaf nodes, record exactly `{root_source_path,node_id,code}` matching the fixed corresponding root warning. Container/directory rows remain metadata, no scientific completeness approval.
3. New entity_type `selected_archive_document`, original_id=node_id. Record exact keys `{root_source_path,node_id,member_chain,source,reader_plan,parse_summary}`. source is exact leaf SHA/bytes; reader_plan is the already validated explicit safe leaf plan. parse_summary exact keys `{format,status,complete,backend_name,backend_version,execution_binding_sha256,scope,warning_codes,error_code,missing_dependencies,review_status,human_reviewed}`. format/status/complete are exact raw fields (complete bool defaults false only if the existing supported reader lacks it). backend_name/backend_version copy only backend.reader/backend.version, absent=>null; execution_binding_sha256 copies that one backend key when present, absent=>null. scope copies the trusted raw scope string list, absent=>[]; warning_codes is only each warnings entry's string code in original order, absent=>[]; error_code copies only raw.error.code, absent=>null; missing_dependencies copies that known reader's string-name list, absent=>[]; review_status copies raw.review.status, absent=>null; human_reviewed is false for all accepted physical readers. Do not copy warning details/messages, arbitrary backend fields, raw error text, node arrays or line/record/sheet/block/table/page/channel/cell text. Lineage `/documents/I/raw_parse/selected_documents/K` reaches the original full selected entry. Ask kind selected_archive_document_gap only if incomplete, queue record exactly `{root_source_path,node_id,status,error_code,warning_codes}`.

The generic artifact_metadata row already excludes top-level documents; preserve that exclusion and do not add raw ZIP node/selected arrays through an alternative metadata path. Root options contain only strict frozen selection/config metadata, not source content. Queue routines receive the projected records above, not a reference to whole raw. Source-bound AI note quotations are legitimate semantic-note content and remain allowed; these exclusions concern duplicated physical parses. Full raw and root source exist once under accepted run/, reachable by original lineage pointers after move.

## 7. B2 selected PDF binding before claim

A+B1 is a locally committed partial checkpoint. It explicitly rejects selecting PDF leaves and cannot claim full L1b acceptance. B2 is mandatory for L1b complete.

Add one trusted `file_readings.pdf_entries_validated(plan)` projection (defined in file_readings, no arbitrary recursion): accept an already structurally validated plan; return top-level new PDF entries and explicit ZIP selected_members with format='pdf' and the current exact L1a reader ID. For selected PDF, construct the same generated safe leaf plan described in section6. It is a nonrecursive pure metadata projection; no archive is opened and no executable is selected. Split validation into `_validate_plan_entries(plan, source_pins)` (all exact entry/selection leaf schemas, no aggregate projection) -> `pdf_entries_validated(plan)` (known shallow top-level + selected-member walk, never calls validate_plan/reader_plan) -> aggregate PDF bounds. Public validate_plan invokes those in order. Batch runtime helpers validate expanded known file_readings plans with that same first layer before applying projection; this avoids validate_plan -> pdf_entries -> validate_plan recursion. Batch calls this trusted projection at the existing `_runtime` and `_check_runtime` has_pdf decision sites; direct_pdf_reader.has_pdf itself remains byte-stable. A ZIP selection declared PDF contributes before claim even if the actual bytes later mismatch and block reading.

- `_runtime` captures direct_pdf_execution when this projection is nonempty, using existing `direct_pdf_reader.capture_execution()` and exact external_readers projection.
- `_validate_frozen_plan/_check_runtime` use the same known projection for missing-binding detection and budget checks. Deleting/repinning binding while keeping explicit selected PDF must reject before claiming/head advance. Unknown ZIP with empty/non-PDF selection never starts PDF tools, even if its inventoried graph reveals PDFs.
- The existing aggregate count/bytes/sum-wall hard limits apply to combined projection, including repeated equal-byte occurrences across roots. No selected PDF budget escapes by hiding under ZIP options.
- `file_readings._zip_leaf_reader` closes over the actual trusted runtime and passes it unchanged into existing parse_file for selected PDF; L1a verifies the temporary leaf file SHA/bytes against the frozen selected member before fixed resolver execution. Parser receives matching actual leaf source_pin; root/member correspondence is independently replayed before callback.
- Existing exact binding path/version/hash/interpreter identity, all free-string strict UTF-8 validation/rejection of unpaired surrogates, and critical cleanup behavior remain. PDF trusted raw replay uses canonical JSON equality (int/float/bool distinct), not Python dict equality. Existing PDF note page/line candidates must have exact `type(v) is int` and v>0, selected by the **trusted physical channel kind**, never attacker-provided locator.kind. Selected PDF ZIP locators preserve this at trusted `leaf__kind=pdf_page_line` and `leaf__physical_page`/`leaf__line_number`: require exact trusted leaf-key shape and positive strict ints before comparison. Relabeling candidate.kind/leaf__kind cannot select a weaker matching route; no generalized strictness change to legacy TXT locators/equality or unsupported readers is authorized. A model fallback/OCR/Docling/MinerU is not introduced under local-archive-members@1 or pdf-layout-lines@1.
- `benchmarks._runtime_requirements` already detects direct_pdf_execution presence and calls current_requirements; it has no top-level-only plan detector. Leave evaluator entirely byte-identical. Any later accepted-parent API conflict is an explicit scope-revision gate, not implicit permission to edit evaluator.

## 8. Task A0 — actual parent/prechange capture before mutation

- [x] Use literal PARENT=`e5ad4e86f799d797a223bc1714dbb2d60d87bdd3`; root records actual HEAD/status/Python identity and the94-source/47+34+35 normalized closures in section0. Recheck final8/14/808/13/88/6 authority via data-only AST extraction (including subscript additions and unions), not registry execution; source-row canonical JSON and artifact-profile canonical JSON are different contracts.
- [x] Root writes exclusive `l1b-archive-implementation-001` evidence directory, exports required fixed Git producer closure and verifies every path/SHA/bytes/Git blob before executing trusted producer fixtures. Saved artifact implementations remain inert.
- [x] Create genuine prechange unsupported ZIP file-readings run + notes + B1 recorded terminal result + B3 collection using a small controlled valid ZIP source and the exact e5ad parent default unsupported reader. Save root source, raw graph, original full pins/outer receipts and command/exit. Also create genuine parent V1 report/receipt from existing trusted fixtures. Keep producer path unavailable for later current replay.
- [x] Before any L1b production/test/instruction mutation, root verifies unsupported ZIP remains format=unsupported/unsupported@1 with its exact original raw, source coverage/head/labels unchanged, complete B1/B3 closures and external receipts. Parent unsupported ZIP invokes no ZIP member inflation or PDF tools. Capture V1 creator original receipt/labels and whole35-file creator implementation. Seal original whole-path/SHA/bytes receipts, then make owned replay/moved copies; do not validate a future new-reader artifact and relabel it parent output. Keep all failed capture attempts and explain harness-only normalization errors separately from producer failures. This is separate from later unit-generated parent fixtures and from Git-only metadata.
- [x] Freeze real DOCX-ZIP source manifest from existing authorized PMC9944454 candidate below; original remains read-only. This does not parse members yet.

For B2, repeat prechange capture from actual accepted A+B1 parent: genuine non-PDF local ZIP artifact + genuine unsupported-PDF-selection rejection evidence, complete whole parent authority and V1 receipt before any B2 source/MD changes. Do not pretend old unsupported ZIP was produced by the later B2 code.

## 9. Task A1 — strict source-only archive graph (RED -> GREEN)

Files: new helper/new test_local_zip_reader, fixed parent compatibility test/literals; no existing online reader mutation.

- [x] Write self-contained fixture tests with owned temp ZIPs. Example initial RED:

```python
options = local_zip.reader_options()
assert options['selected_members'] == []
info = local_zip.inspect_archive(source, local_zip.reader_limits(), source_pin)
assert info['root_source'] == {'sha256': actual_sha, 'bytes': source.stat().st_size}
assert info['nodes'][1]['parent_id'] == 'N00001'
assert info['nodes'][1]['member_chain'] == ['Data_Sheet_1.docx']
```

Run `python3 -B -S -m unittest discover -s tests -p test_local_zip_reader.py -v`; retain valid missing-feature RED, not broken import/fixture evidence.

- [x] Implement strict options/limits/source inspection/node tree and A inventory/validate CLI per sections3–5; reuse StrictZipReader. Implement the actual-central-record scan exactly in section5 **before any ZipFile/_format construction**, not an EOCD count-only check. A forged-small EOCD with over-limit actual central records must reject before a patched constructor/probe can run, on root, nested ZIP and Office identification routes. Preserve ordinary strict integrity checks and exact count/range agreement.
- [x] Tests cover plain/nested archive; duplicate bytes/different occurrence IDs; complete roots/Office leaves; exact strict expected tree; A object dedup vs logical nodes; explicit source-only null history; full no-replace closure/move validation and trusted external receipt mismatch.
- [x] Negatives: unsafe names, duplicates, encryption, symlink/special, ZIP64/method flags, local/central/header/span/descriptor differences, CRC/size/truncated/trailing stream; actual inflation/member/total/files/depth/ratio; source mutation/regular no-follow input; classic actual-record-count gate including false-small EOCD; metadata cap boundary/one-over and bounded decode/duplicate keys/depth; bool/negative/float selected/node/usage metadata; exact materialized object/whole graph extra/missing/reparented/reordered. Add repeated equal-byte Office occurrences at inventory file/byte boundary, followed by independently limited selected passes; assert public usage counts only completed inventory. Root failure output must have null root_source/usage and no graph/channels. Add the R3 result-class RED matrix with an independently sufficient frozen max_raw cap: max_metadata_json_bytes=1 is legal configuration and a nonempty valid inventory returns the exact metadata_limit B root error despite that envelope exceeding1 byte; A publishes no manifest. For the same fixed selection/options, test metadata cap one byte below, exactly at and one above the computed largest allowed error-envelope length (compute the envelope under each exact frozen limit dict); all configurations remain legal if max_raw fits, and a completed inventory larger than those caps returns the same class of cleared, max_raw-bounded error. None invokes a runtime cap increase. Separately test the real completed-metadata length threshold: one below fails as metadata_limit, exactly at and one above allow the completed-inventory result when other gates pass. For the raw-envelope-floor cases, independently satisfy every other cross-limit first (for example freeze max_metadata_json_bytes=1 and max_selected_parse_json_bytes=1, then compute the envelope using each exact candidate max_raw value). Test max_raw one below its independently computed envelope floor rejects configuration before init, and exactly at/one above that floor accepts configuration; the failure must isolate the envelope floor rather than metadata/selected-cap ordering. A later completed-output overflow still returns the fitting atomic error. Canonical selected-output byte and aggregate-channel-text boundary/one-over tests use multibyte text and repeated occurrences before dedup. Keep first failures and bounded evidence.
- [x] Run new module normal/-S only as required by changed source hash; record actual argv/source pins/exit/test and skip counts. No real ZIP parser runs yet.

## 10. Task B1 — non-PDF selected leaf bridge and existing B1/B3

Files: file_readings, batch_collection, helper/bundle/literals and scoped tests. batch_jobs/hostworker need no new artifact handler for this checkpoint.

- [x] Add failing exact legacy ZIP vs new default/selection tests; persisted old unsupported must replay the original dict. Example:

```python
plan = readings.reader_plan([root_pin], archive_selections={root_pin['path']: [selected_docx]})
assert plan[0]['format_reader'] == 'local-archive-members@1'
with self.assertRaises(ValueError):
    readings.reader_plan([root_pin], archive_selections={root_pin['path']: [selected_pdf]})
```

- [x] Implement ZIP dispatch **outside** the legacy broad catch, current fixed callback and exact ZIP raw statuses. Test root source mismatch/selection mismatch propagates binding failure; stable unsafe root read_error exact replay; partial leaf/unsupported/unselected gap; no callback before complete inventory/selected identity precheck.
- [x] Test archive span notes resolve only correct root/node/leaf locator and one full numeric token. Reparented same-SHA and same text in two nodes/root occurrences cannot alias. Test identical-byte inputs/A.zip and inputs/B.zip, both-selected and only-one-selected variants; locators differ by exact bound root_source_path. A locator cannot resolve through B if A did not select the leaf. Citing selected B explicitly is valid B evidence. Tampered quote/token/root path/node/raw-root correspondence/missing coverage rejects. PDF selection rejects pre-init; merely containing PDF starts no Poppler child.
- [x] B1 actual fixture: source-only job with no DOI/history, raw -> AI note -> finalize_return/record -> B3 collect. Root inventory-only cannot mark succeeded. Textful selected DOCX-only archive can satisfy physical file_reading; extraction remains partial requested candidates. Archive gaps remain review queue.
- [x] B3 tests assert exact row/queue whitelists in section6 for DOCX and TXT/CSV/XLSX, plus PDF in B2; repeated node IDs under different doc/root occurrences retain full namespaces. After move every pointer resolves to original raw, while no nodes/selected_documents or leaf physical payload is copied through physical_document, artifact_metadata or review queue. Legitimate note quotations remain. No study/group IDs certified. Full supporting_file closure remains existing known validated graph.
- [x] Bundle explicit new helper mandatory; moved no-Git/-S helper/API/replay tests. Add only section0 exact e5ad116-pin whole parent metadata and20 tuples (88->108), one whole creator pair (6->7), and924 historical pin rows (808+116), preserving old literal objects/matchers. Root freezes the two owned instruction MDs before the final current13-pin literal. Add exact tests of normalized parent hashes/47+34+35 quantities and data-only authority reconstruction; retain historical projections/negative routes, not guessed current cohort counts.

## 11. Task B2 — explicit PDF leaves (mandatory later checkpoint)

Files: existing B1 helper/file_readings, batch_jobs, exact historical metadata/bundle and tests; evaluator and direct_pdf_reader remain unchanged.

- [x] From accepted B1 commit, first run A0 prechange capture. Then tests prove selected PDF known before init and actual runtime direct_pdf_execution exists; missing/deleted/re-pinned binding rejects at claim with no head or Poppler advance. Empty/non-PDF ZIP selection containing a PDF never invokes Poppler.
- [x] Implement known `pdf_entries_validated` projection and combined top-level/selected PDF budget check. Test count33/byte/sum-wall overflow across multiple ZIPs plus top-level, repeated SHA occurrences counted separately. Parent source/selection options are exact frozen literals, never child-selected executable paths.
- [x] Test real owned fake tools PATH A->B/hash/version/interpreter mismatch through selected leaf route, same-source selection mismatch before execution, and unchanged critical PdfCleanupError through read_zip/callback/parse/read_files/internal replay/standalone/no-publish. Reuse existing L1a fake process contracts; do not relax cleanup or modify direct_pdf_reader just for fixture convenience.
- [x] Test selected PDF physical pages/empty page/Unicode/line channels under member-prefixed locators; partial remains root partial. Reuse L1a adversarial cases: unpaired-surrogate values in every free execution binding string reject without probe/claim; canonical raw bool/int/float changes reject; trusted PDF page/line and member-prefixed page/line accept only positive exact ints; attacker kind relabeling cannot fall through to legacy matching. Existing top-level TXT bool/int-equality behavior and old unsupported ZIP/PDF outputs remain unchanged, confirmed by compatibility replay. PDF raw source is leaf SHA/bytes but note root SHA+node chain prevents detached member provenance. DOCX and PDF selected together share runtime binding but each retains exact existing reader contract.

## 12. Actual gates, regression, reviews and commits

Actual A+B1 source (existing authorized bytes, freeze new owned copies before parsing):

`/Users/liuyue/Desktop/Github_repos/meta-skills/work/v3-finish-20261104/d25-real-final-v002/different-root/PMC9944454/sources/registry/assets/S0009.zip`

SHA `b3732ee7a3b57e088c74e701e8f76f9ea1d0ea808db2bc8fc27a4cc0e35e0937`, bytes569957. Read-only previous central-directory inspection declared one Data_Sheet_1.docx/578099B; this is not yet current inflation/CRC or scientific correctness. Existing same-folder supplements.json declares paper PMC9944454 / DOI10.3389/fmicb.2023.1120466 and actual archive record R009. For the new local pilot use origin=user_supplied_local, historical registry only as source/pair evidence; do not copy its old retrieved_at as a new event. Actual A derives the real member SHA/bytes, controller freezes selection before B1 init, and actual B rereads root bytes independently.

- [x] Root actual A uses current new inventory CLI on owned copy; external receipt pins entire new graph/objects. Select DOCX based on actual node and a bounded source reading task, not file-name scientific inference.
- [x] Root actual B1 uses current direct ZIP plan + actual source/protocol; parse real DOCX leaf, choose one exact printed numeric lexeme/source channel, seal AI-unreviewed note/coverage, B1 record/B3 collect. Unknown role/unit/n/study remain questions. If no numeric token exists, report actual limitation and select a different existing authorized source with evidence; do not manufacture one from metadata.
- [x] Synthetic nested fixture explicitly labeled synthetic tests nested traversal, duplicate same-byte occurrence and unsupported leaf gaps. Optional existing nested real PMC12196170 root can add evidence, but is not necessary if it widens scope/resources; no fictional nested real claim.
- [x] Own-copy -> true-move complete A inventory, B1 run, B3 collection and whole delivered bundle. Current trusted CLI replay with guarded originals/old paths/network/site unavailable, actual child argv/importroot recorded; compare full before/after membership/SHA/bytes and original source SHA/bytes/mtime. Guard is instrumentation, not OS sandbox. Run from moved bundle must not import W/Git or saved package code.

Actual B2: make an explicitly **synthetic ZIP wrapper around an existing authorized real PDF copy**; if no such authorized real source is available, this actual gate remains unmet and L1b cannot be declared complete; preserve PDF unchanged and state wrapper is controller-generated, not author's original supplement. The mandatory leaf must use unchanged bytes of an existing authorized **real PDF**, preferably the already owned SOIL supplement. A purely synthetic PDF may be an additional fixture only; it cannot substitute for the mandatory actual B2 exit. Freeze wrapper ZIP SHA/bytes, leaf SHA/bytes and plan before claim. Current A inspection -> explicit PDF selection -> actual L1a binding captured before init/claim -> actual physical member parsing -> exact source-bound note -> B1/B3 -> true-move and full bundle. Preserve blank-page/known structure risks, no OCR/table/scientific accuracy claim. A real DOCX ZIP and a synthetic wrapper containing a real PDF are distinct evidence categories.

For each checkpoint (the marked common gates below are completed for A+B1; B2 must repeat them against its own actual accepted parent):

- [x] A+B1: Parent legacy unsupported/current artifacts and required earlier compatibility routes replay from owned/moved copies with current trusted validators; old labels/receipts/source bytes unchanged. For A+B1 exact e5ad authority/routes are section0; each actual child argv/import root/count still derives from genuine captured artifacts and receipts. For B2 derive whole authority and required routes from its actual accepted A+B1 commit; do not guess actual replay child counts from unit fixtures.
- [x] A+B1: Freeze source/tests/skill instruction literal. Once normal full and once full-S with exact commands `python3 -B -m unittest discover -s tests -p 'test_*.py' -v` and `python3 -B -S -m unittest discover -s tests -p 'test_*.py' -v`, exit/log/duration/test/skip/Python/source pins; source change invalidates affected final evidence and triggers scoped or full rerun as needed.
- [x] A+B1: Independent SPEC rederives fixed Git parent whole authority/new finite combinations, exact schema/limits/tree/legacy/binding/coverage/allowlist and actual sources. Fresh QUALITY after SPEC independently probes detached/reparented member/repinned plan, strict inflation and preclaim selected PDF behavior, process cleanup propagation, complete current bundle and moved graph. No owner self-review substitutes.
- Root updates README/GOAL/validation/devlog to actual checkpoint status and limits, stages exact reviewed allowlist, `git diff --cached --check`, local commit. Suggested checkpoint subjects: `feat: preserve local archive lineage and selected document readings`; then `feat: bind selected archive PDF readings before claims`. No push/release/global installation.
- [x] Only after B2 actual/regression/reviews/commit root marks L1b complete. L2 typed/review/export and all remaining goal batches stay pending; H human scientific approval/reference/independence stays external pending.

## 13. Draft self-review and decisions still requiring root/independent approval

This draft fixes one architecture and exact accepted graph; it does not leave artifact routing to implementation guesswork. The accepted e5ad parent/inventory/finite authority is now bound in section0. Task A0 capture/receipts now exist as recorded above; remaining concrete **external gates** are independent capture verification/root promotion before mutation, then actual A+B1 acceptance/commit and its own prechange capture for B2; Git metadata does not satisfy those producer gates. Actual real member SHA is measured from A before controller selects/final init, never fabricated now.

Root/plan-review decisions are approval of this now-fixed contract, not open implementation field choices: two checkpoint sequencing, explicit all-leaves-selected physical read status, first checkpoint partial L1b and mandatory real-PDF B2, fixed XML wrapper, bounded metadata/output ledgers and exact B3 whitelists. Implementers must not invent a replacement field/enum/callback boundary. If a concrete implementation impossibility changes the frozen contract, report that need to root and preserve this draft before a new numbered revision. Routine coding choices and a resolved parent measurement do not require another design loop. Neither source-owner action nor passing unit tests supplies root promotion or full L1b acceptance. The cited Task A0 records are root capture evidence; this draft does not claim independent replay verification or L1b test results.

No current source/tests/shared docs were changed for this draft; no archive member inflated, no parser/test run, no network/install. Whole final goal unchanged.


## 14. Review001 correction map and immutable inputs

This revision is specification-only. It does not run archive/member inflation, real parser/tests, install anything or change W. Readiness001, draft001/draft002 and independent review001/review002 remain byte-identical. Current draft reader ID is the plain fixed literal `local-archive-members@1` consistently; no placeholder/alias is admitted as a runtime identity.

| Review | Exact correction and required proof |
| --- | --- |
| R1 | Sections5/9 actual 46-byte central-record walk before every ZipFile/_format; count actual records, compare EOCD/ranges, stop at remaining bound; forged-small-count root/nested/Office RED before constructor |
| R2 | Sections3/6/10 root_source_path from trusted validated source_pin; optional _channels context preserves old non-ZIP projection; equal-SHA A/B selected/only-one-selected tests and no inferred-intent rejection |
| R3 | Section4 complete per-pass inventory ledger, independent unchanged DOCX/XLSX direct passes, canonical raw_leaf sum and before-dedup aggregate UTF-8 channel accounting, 8/32MiB metadata and 64/192MiB full-raw caps, bounded hard+1/depth64 duplicate-safe A read; section6 exact null/clearing/error values; boundary/type/error tests in section9 |
| R4 | Section6 exact physical_document/archive_member/selected_archive_document and queue keys; omit object_path and all raw physical payload from indexes, use full existing entity namespace and original raw pointers; section10 exact move/projection tests |
| R5 | Section12 actual B2 must wrap an unchanged authorized real PDF; missing real source is unmet gate, pure synthetic PDF is extra test only; wrapper clearly synthetic, real DOCX archive separate |

Nonblocking fixes adopted: init_jobs actual API, shallow nonrecursive PDF projection and known `_runtime/_check_runtime` call sites, unchanged evaluator, fixed new-helper XML suffix/UTF-8-sig fallback before existing JATS validity, byte-stable legacy ZIP/PDF/V3/core admission and full portable closure. Full goal and mandatory B2 scope unchanged.


## 15. Preserved draft003 review002 R3 correction map (historical context)

Draft003 changed only the successful-inventory metadata versus root-error cap contract and the corresponding gates/error schema/planned tests. That reviewed correction remains unchanged in draft004. The parent-pending statements in its historical review describe the then-current state; section0 now binds accepted e5ad. No Task A0 outcome, L1b test result, future B2 source hash or implementation acceptance is fabricated.

Chosen rule is review002 option2: max_metadata_json_bytes applies to **successful A manifests and completed-inventory B results**; a cleared B root error is exempt from that cap, but its entire exact JSON remains bounded by max_raw_parse_json_bytes and the unchanged pre-init largest-envelope floor. Failed A never emits a manifest. No runtime widening, unbounded exception, new error schema field or alternate reader is introduced.

| Input issue | draft003 exact change |
| --- | --- |
| review001 R1/R2/R4/R5 resolved in review002 | Sections3/5/6/7/9/10/12 keep actual central-record preflight, root-source occurrence locators, exact B3 pointer projections and mandatory genuine real-PDF wrapper exit; no scope or algorithm expansion |
| review001 R3 broad accounting/cap/error requirements | Section4 retains inventory-only usage, independent fixed leaf budgets, canonical selected-output and aggregate UTF-8 channels, bounded successful A JSON read; section6 retains null/empty atomic root-error schema |
| review002 sole blocker: metadata cap also applied to error larger than cap | Section4 configuration/PhaseIII explicitly select result classes, limit successful metadata only, and impose full-raw cap on both; section6 root-error form/accounting/null table and scope use the same exemption; section9 adds tiny/exact/boundary metadata and raw-floor RED cases |
| root-error fixed fields/size | Section6 exact error_raw literal field set and null/empty values; root_error_json_bytes counts full actual canonical envelope, never a successful-metadata claim or new serialized counter |
| parent/promotion | Draft003 structurally READY review is retained; draft004 section0 binds actual accepted e5ad/full authority. Task A0 is captured; independent verification and root promotion remain before mutation; metadata is not producer evidence |

Immutable inputs verified before writing draft003:
- `l1b-readiness-001.md`: 16394 bytes, SHA256 `c4cb8893b19b1f714f2feb159125d06e27cfdfbfd8ebb0acb71afe9837ab98ae`.
- `l1b-plan-draft001.md`: 41797 bytes, SHA256 `45a0f77282cd4bd16469048409a00160c472108d580c46f418c654d04e684e79`.
- `l1b-plan-review-001.md`: 18548 bytes, SHA256 `0ed74f705ac54200b07ff8bed0491532831ca74b7243be07a90f814062ef4067`.
- `l1b-plan-draft002.md`: 63357 bytes, SHA256 `14765a19945d78efee1e365d1e3b53890902f88530898e146064fe7b52e4eb45`.
- `l1b-plan-review-002.md`: 12479 bytes, SHA256 `a8c29f27446dfe7684cdfbe55db69ed3876843e6b9720364cdf1e078aeaa108f`.

The draft003 SHA is reported in the handoff, not embedded into its own bytes. No W/shared docs/source/tests change, archive/member inflation, parser/test execution, network access or installation occurred.

## 16. Draft004 delta and completion boundary

Changes from immutable draft003 are limited to section0 actual e5ad/full authority/finite20-pair binding and normalized inventory distinction; sections2/8/10 exact ownership and captured Task A0 status; sections4/7/11 accepted strict UTF-8/PDF raw/locator invariants with old TXT/unsupported compatibility; and sections12/13/15 corrected gates. Architecture, helper/node/manifest/raw/error schema, limits/accounting, central-record preflight, B3 whitelist, actual-source/first-failure/move/full-bundle gates and required real-PDF B2 remain unchanged. Root capture evidence exists; independent capture verification/promotion and all L1b implementation/validation/review/commit gates remain pending. A+B1 alone remains partial L1b.

Creating this file used only local file/Git reads, static AST literal reconstruction, hashes and text checks; no production/test/skill-MD mutation, ZIP inflation, source parser/test suite, network/install or commit. Scientific interpretation/typed extraction/review/export and H human approval/reference independence remain pending as previously scoped.

## 17. Root promotion record

Root promoted immutable draft004 after independent review004 READY (8695B, SHA256 e325a27d44c5c09473833456fca92b4bbffd9e9d4098cab794efe47ccf16cc66). Original draft004 remains external at85012B/SHA256 b8c00c4e41d9b57e535459cc997811b36e94ac175741782bce348eb5d25a9abb. Reviewer independently verified TaskA0 whole sources/authority/closed pins/receipts and finite20 additions; no saved code was executed for its review. Section0/8 independent capture verification and root-promotion gates are fulfilled by that report; all source/actual/regression/SPEC/QUALITY/commit checkboxes remain pending until their own evidence. Root may proceed with the authorized A+B1 checkpoint in the existing isolated worktree; no renewed user permission or metadata-only commit is needed.

## 18. A+B1 accepted engineering checkpoint

Final source freeze001 is112 test/runtime inputs, current runtime48/collection35/prediction36=119 pins/49 unique SHA,13 instruction pins, with32 protected Python files parent-identical. Final normal775/595.977s/0skip and no-site775/533.612s/46 optional Pillow skips both exit0; before/after/current pins match. Final actualB002 retains real DOCX-ZIP partial/needs_input,103 channels,one unclassified lexical note and0typed/canonical/human approvals. Complete54-file bundle and14 historical moved routes pass current replay;19 guarded CLIs/37 validation children preserve original inputs/receipts.

Independent SPEC001 PASS (SHA34c78774e2609789420cec6687d230abe2a3f417bba7831f870bf1bd64521b76) then fresh QUALITY001 PASS (SHA207592a05d923666450f42fa873082f0c91a714d5942d61bd4e32f263cc3e514), including26 new independent adversarial probes. All first failures/drafts remain external. Root may finalize only the six reviewed status/checklist/log documents while all112 inputs/two instruction MDs remain unchanged, then stage the exact18-path allowlist, check staged whitespace, and locally commit `feat: preserve local archive lineage and selected document readings`. Post-commit receipts verify the actual commit/tree/clean state and main-checkout fast-forward; no self-referential status-only commit or push is required. See [checkpoint validation](../../validation/2026-11-05-local-library-archive.md).

This is partial L1b only. Section11 B2 selected PDF support and its real-PDF synthetic-wrapper gate require the actual accepted A+B1 commit and a fresh prechange capture. Full L1b/L2/search/scaling/behavior gates remain unfulfilled; scientific H remains external pending.

## 19. B2最终验收状态

B2最终804双模式、真实PDF合成包装、修正bundle002、19历史路线及SPEC/fresh QUALITY均PASS。全套实测、首失败与本地Git交付收据见[验收](../../validation/2026-11-05-local-library-archive.md)的B2末节。A+B1的部分L1b状态保留为历史；完整L1b交付后继续L2及其余原生goal，H pending。
