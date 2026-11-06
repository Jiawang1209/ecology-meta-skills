# 检索与千篇提取复核 Implementation Plan

## 本轮终点调整（2026-11-06，用户最新要求）

完成 S2b 和 S2c 的实现、测试、独立审查、本地提交及集成后暂停。Q0–Q2、B/C、D/F 保留在路线图，暂停期间不自动继续。用户将在阶段结束后提供真实数据，无需现在提供。旧批次记录中的“全路线继续”属于历史安排，以本节为准。S2b 采用显式报告归组、供给筛选决定、冲突提示和可追溯计数；延后任意多代自动裁决与跨模块共享预算改造，复用已验收公开接口并说明各阶段限额。真实科学准确率仍待真实材料与人工参考检验。


> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement each batch. Steps use checkbox (`- [ ]`) tracking. Root coordinates and commits; one production owner per batch.

**Goal:** 交付可追溯检索、持久分批提取/封存复核及工程规模/行为验证，保持科学人工门槛独立。

**Architecture:** 新检索组件与外层调度先放在旧 extraction runtime 之外，通过固定协议、来源 pins、B1/B3 和不可变 receipts 连接。S0/S1a 后优先本地 L0/K0/L1/L2，再继续检索导入/筛选及规模队列；本地入口不依赖搜索。L1/L2 对旧核心的必要扩展先登记兼容及完整传递闭包，之后 Q0 复用该已验收契约；最后精简入口、行为与真实示例。

**Tech Stack:** Python 3.9+ 标准库 JSON/CSV/urllib/hashlib/sqlite3/unittest，实际宿主 subagent 工具；沿用 macOS/Linux 和可选 Pillow/Poppler 范围。不强绑模型 API、云队列、Docker 或 Kubernetes。

---

## 执行约束与分批台账

优先级更新：当前 S1a 按原范围收尾，随后优先 L0→K0→L1→L2，S1b/RIS/独立检索入口和 S2 保留。见[本地库设计](../specs/2026-11-05-local-library-design.md)。用户不需要先搜索才能解析已下载文件，也不假造网络来源链。

[设计](../specs/2026-11-05-research-scale-design.md)是总范围；S0 的可执行细节见[首批计划](2026-11-05-search-records.md)。后续各批在依赖冻结后补写同目录的独立具体计划再写代码，不在总计划中预造尚未验证的内部 API。

每批工作流固定为：记录起点/owner/文件边界 → 新测试 RED → 实现 GREEN/必要回归 → 独立 SPEC → 独立 QUALITY → 验收/README/日志 → 本地 commit。失败日志和首稿保留，追加修复记录。原生 goal 在所有工程项结束前保持 active，不因单批完成而关闭。

- [x] P0：旧 GOAL 原字节归档，新 GOAL/README/路线/开发记录、设计及计划；基线 80347b9，独立检索/规模只读审查，新工作区已有 7 项包基线通过。S0 契约漏项经独立规格审查修复并复审，P0 SPEC/QUALITY PASS；整体 goal active。
- [x] S0：严格协议/CSV 导入/原始字节与字段定位/可移动完整核验；未知检索日期/报告数不猜，保存完整 occurrence。583全量/24专项、独立SPEC/QUALITY与3条合成示例移根通过，详见[S0验收](../../validation/2026-11-05-search-records.md)。
- [x] S1a：有界Europe PMC/失败与原始页面、预算/共享replay，39专项/622全量/独立双审、两轮真实1+30条metadata与移动重放通过。详见[S1a验收](../../validation/2026-11-05-epmc-search.md)。
- [ ] S1b：受限RIS、独立检索skill/forward验证、完整发布包接入；在本地优先批次后继续。
- [x] L0a：本地明确根只读清点/预算/格式线索与来源核验/迁根，43专项/665全量及独立双审通过，见[验收](../../validation/2026-11-05-local-library-inventory.md)。
- [x] L0b：显式文件/paper/角色配对，保留未分配/缺件/冲突，原文件不改；33专项/698全量、独立双审/迁根/缺件CLI与1000合成来源配对通过，见[验收](../../validation/2026-11-05-local-library-mapping.md)。
- [x] K0：完整runtime/creator/archive兼容登记，原582/54/4保留，新增113/16/1；8+33-S+7-S、706全量、独立双审和四条实际迁根通过，见[验收](../../validation/2026-11-05-local-library-compatibility.md)。
- [x] L1a：最终normal750/-S750（46可选skip）、新actual/旧路线/完整包迁根及独立SPEC/QUALITY PASS；Q1/Q2关闭，按本批本地提交交付，见[验收](../../validation/2026-11-05-local-library-pdf.md)。
- [x] L1b：A+B1及必做PDF成员B2已本地提交并验收（B2提交6fcef0c）。804普通/804无site（46可选Pillow skip）、真实PDF合成ZIP包装、完整包/迁根/19历史路线及独立SPEC→freshQUALITY PASS；本地来源不伪装HTTP下载。见[验收](../../validation/2026-11-05-local-library-archive.md)。
- [ ] L2：本地候选provenance/严格数字与统计身份/映射/复核/新数据版/导出；必须有实际typed闭环，notes不能改名冒充候选，人工H独立待完成。 L2a[具体计划](2026-11-05-local-library-candidates.md)已完成工程验收：修复后828双模式、1真实候选2provisional数值字段、独立AI复核/JSON及CSV/当前包迁根、SPEC002及QUALITY002 PASS，见[验收](../../validation/2026-11-05-local-library-candidates.md)；L2b ZIP/表格typed和跨claim接入保留后续，不提前完成整项。
- [ ] S2：重复分组只输出候选与冲突，不删源；独立题摘/全文决定/更正/计数；显式选定 report+来源文件到 B1 的桥接，不自动按题目归并 study。
- [ ] Q0：全局冻结 project/registry/protocol/split/规则与来源 pin；有界 B1 批次，验证全局 split 在单批的合法子集绑定，错配/跨批身份变化拒绝。
- [ ] Q1：持久调度、独占领取、预算预留、复核积压与字节上限、停止 producer 后恢复、封存包和复核差异记录。SQLite 如用，删除/损坏可从权威记录重建；缓存不能替代来源真实性。
- [ ] Q2：1000 明确 synthetic 的任务/故障/恢复/计数守恒/内存和磁盘测试；20/50 批次对比，实际小 host 并发证据与串行/并行指标分开，不从执行模拟推断模型吞吐。
- [ ] B：先冻结当前完整 runtime/creator inventories，再缩短入口/拆分批量、评价、人工包参考；既有 V1/V2 可信重放、bundle 资源白名单、入口与示例独立使用全部回归。
- [ ] C：固定正/负触发、路由、来源/未知值、模式、任务完成、恢复行为案例；保存 JSONL trace/实际输出；token 不可得写 unknown；评测集 dev/held-out 与实际暴露分开。
- [ ] D：真实来源/研究目标明确的有界 typed 候选→决定→导出示例；材料不支持时保留缺口另选可支持案例，不把 notes 改名为 typed 候选，不伪造 H。
- [ ] F：完整回归/必要无 site-packages 检查、关键历史实际包重放、发布包与 CLI 移动、最终独立源码/证据审查；README/GOAL/路线/日志同步，本地提交，工程满足后才 complete 原生 goal。

## 全阶段必守验收

- 查询/纳排/协议和来源版本固定，后续修改有新版本和理由；不能看完结果再悄悄删除困难论文或重写 split。
- 每个请求/导入/任务和失败可追溯；新建输出拒绝覆盖；未读/部分/失败、未审、待人工与成功按原语义保留。
- 单写者与当前宿主最多三个实际子 agent；没有工具时诚实串行，不能用 Python 脚本模拟并行后声称实际 host 运行。
- 工程输出不自动 analysis_ready；实际人工/科学 H 独立 pending。原始论文/附件、旧 V3 历史及首稿不改不删，不自动 push/install/deploy。

L2b实施入口：[已审定具体计划](2026-11-06-local-library-typed-closure.md)。前驱b85ad3f；真实修改前基线及独立143项核验PASS，单owner开始RED→GREEN。当前不标L2完成，所有后续检索/调度/行为工程项继续。


## L2b final review checkpoint: source epoch v002 and narrow repair

Source v002 completed 876 normal tests (747.341s, no skips) and 876 no-site tests (687.696s, 46 optional Pillow skips), all passing. Actual current-code validation completed 76 historical routes/49 validator children, six real-target moved routes/two children and six current-bundle routes/two children. A separate six-case synthetic pilot completed CSV/XLSX/XML, unchanged reuse, same-run correction and linked changed-article correction, including 30 moved current-code CLI replays. These are engineering observations for v002, not a final L2b acceptance or a scientific accuracy estimate. The real target repeats the same SOIL paper; no new independent experiments. Independent source-first AI retained n=3 as an observed literal with unknown unit/tier; analysed_n remains unknown and H pending.

Final SPEC001 FAIL: a bounded group-means caption could override explicit non-summary Row type cells. The first narrow repair rejects original same-header-row cases but independent prefreeze probes still accept Raw observations and an unknown row kind with a split header (Mean row1, Row type row2, values row3). All first failures, source epochs, reports and positive controls are preserved. The sole source owner is repairing the recognized active header scope with RED-to-GREEN CSV/TSV/XLSX tests. Formal v003 freeze, renewed full matrix, actual/synthetic workflows, moves/bundle, SPEC002, fresh QUALITY and local commit/guarded fast-forward remain pending. No new runtime alias is added for a dirty intermediate epoch. Full goal stays active; H remains external pending.


## L2b source v003: final engineering gates, review pending

The row-kind/header-band repair passed the independent 33-case check. Original SPEC001 FAIL and delta001 FAIL remain unchanged. Formal freeze-v003 has127 complete test inputs/53 runtime+evaluator files; only the helper and its tests changed fromv002. Protected27, instruction13 and36 other evaluator AST definitions remain exact.

| Actual v003 gate | Result |
|---|---|
| Normal full suite | 880 tests,751.316s,0skip,exit0 |
| No-site full suite | 880 tests,693.525s,46optionalPillow skips,exit0 |
| Historical current-code replay | 76CLI/49validator children,PASS; genuine prior moves reused, not new moves |
| New real-target true move and complete bundle | Each6CLI/2children,PASS; bundle58members/57payload |
| Six synthetic complete workflows | 9accepted public flows including3lineage baselines,6true moves,30current-W no-site CLI,PASS;14,438files individually verified |

Both actual full-suite tool handles reached terminal0 and test PIDs disappeared. Before/after/current127 pins equal the freeze. Parallel mode timings are not a performance comparison. Synthetic scripted AI-labelled fixtures are not actual multi-model or scientific accuracy evidence.

Real actual-pilot-004 repeats the same SOIL PDFs in a disclosed synthetic ZIP. First draft SHA d0242913f0ade19d952d0cfa6d5c97bf9fed00b9e471951e617e395125ecfd5a was sealed before fresh source-first AI. Immutable report SHA33a2d44c367def062fde110863db09ec8aac9fdd4722d983000384e6a447ed33 agrees on mean21.08/SD1.82; bare n=3 remains an observed literal with unknown tier/unit and analysed_n=null. Outputs:1provisional observation/2fields,JSON37/CSV38files,run182/B3collection227. No new independent experiment; root prior exposure is explicit. H,eligibility and experimental independence remain pending.

Evidence root: work/research-scale-20261105/l2b-implementation-001/. Final inputs are root-source-freeze-v003,root-final-matrix-v003,root-main-actual-gates-v003,root-synthetic-verification-v003,actual-pilot-004,actual-move-003,bundle-actual-003,legacy-replay-003 andsynthetic-pilot-002. Failed actual-pilot-003 is retained; its controller-path correction changed no product code. The earlier Gate2 range-file overwrite limitation remains: original file bytes were not preserved; recovered tool transcription is not claimed byte-exact. A later root document-controller encoding failure occurred before execution and changed no files; receipt retained, apply_patch/ASCII-only controllers used afterward.

Final SPEC002 is in progress; a different fresh QUALITY, local commit and guarded integration remain pending. Full goal stays active with S1b/S2/Q0-Q2/B/C/D/F scope intact and H external pending.


Final SPEC002 PASS at sourcev003, report21007bytes/SHA7a39b36d91976001f7ce60ed8643c9c057e86e548d96515351e105f8efecee7a; source127exact after review. Fresh no-history QUALITY reviewer /root/l2b_quality_final_v003 now active. Local acceptance/commit/integration remain pending; goalactive/Hpending.


## Root final L2b engineering acceptance - 2026-11-06

Formal sourcev003 engineering gates are accepted. Final SPEC002 PASS (21007bytes/SHA7a39b36d91976001f7ce60ed8643c9c057e86e548d96515351e105f8efecee7a) is followed by fresh different-agent QUALITY001 PASS (15436bytes/SHA5efaf487def524e2672bfbb7c0d61b0e89ea64dad7f88c468ac5c91664f2be9d), with no actionable unresolved engineering defect. Source127/runtime53, protected27/instruction13/evaluator36 and exact historical authority remain independently verified. Both full880 suites and all actual/synthetic/legacy/move/bundle gates above refer to this exact final source, not the rejected v001/v002.

L2a+L2b now close the local engineering extraction/review/versioned-export stage: explicit local v2 occurrence/article-leaf binding, ZIP/table/XML narrative candidates, accepted cross-claim reuse/corrections, passive bounded transport and current-code compatibility. This does not establish unrestricted PDF/OCR/XML-table support, science accuracy, eligibility, experimental independence, human H or1000-task capacity. The original real-ten record is unchanged; repeated SOIL pilots remain versions with zero new independent experiments. All stated first-failure/preservation limitations, including the Gate2 overwritten range JSON, remain part of the acceptance record.

Root will commit exactly35 allowlisted files (owner27,root2instructions,root6docs), then guarded local fast-forward and focused current-R public validation of moved data. The external immutable receipts are the authority for these subsequent transitions: work/research-scale-20261105/l2b-implementation-001/root-final-acceptance-v003.json,commit-receipt-v001.json,integration-receipt-v001.json,post-integration-smoke-001/summary.json and root-final-local-record-v001.json. Do not infer a completed Git action from this precommit paragraph alone; consult those observed receipts. No source or instruction changes occur after the tested/reviewed freeze; final doc updates only record this acceptance.

Whole goal remains ACTIVE. Next implementation batch is S1b bounded RIS/import/search-skill/portable-delivery, using the actually accepted integrated L2b parent and fresh G0 capture. S2 dedup/screening, Q0-Q2 durable bounded queues/recovery/1000 synthetic plus bounded real host, B/C progressive loading/examples/behavior, D/F real evidence/final audits remain. Future S1b draft003/companion003/review002 have static preparation only, and future S2 planning is external only: neither is an implementation GO. H remains external pending; no fabricated human labels or scientific accuracy. No push/release/global installation/worktree cleanup is performed.


## S1b G0 accepted and G1/G2 started - 2026-11-06

Actual accepted parent is b5a330a97b7c8c99b8f64223fa406fc3644284b2 (L2b local commit,guarded integration,current-R smoke PASS). Complete precapture was performed before any W mutation:449 Git/current files,415 inert unique blobs,443 protected files except six named existing paths; whole authority1284rows/180pairs/10creators/13instructions and all37 evaluator definitions captured without importing historical code. Actual parent builder58whole/57payload retained as DATAONLY.

Independent G0 report PASS:10326bytes/SHAffdfc05003d88b836688f0d378ef77b656f33c70938497c4149340defcefcb39. It independently verified exact source/authority/capture/move/receipt/primary-fixture/promotion boundaries; report is readiness only, not S1b functional acceptance. Selected final32 CLI gates include builder1,historicalsearch12,currentCSV5 and localtyped/B1/B3/evaluator14, with21 owned true moves. Ten sealed historical packets validate,including honestly synthetic failed/anomalous states; two unsealed packets correctly reject. Current CSV creation retains three synthetic occurrences and unknown searched_at; new actual captured_at differs, records/protocol/raw bytes match original LF capture without timestamp normalization or old repinning. Local evaluator uses the same real SOIL target withNone reference:metrics not_evaluable,Hpending,no new independent experiment.

Official Zotero source is pinned/inert; exact line2191 JS data literal2073bytes decodes to2050byte RIS,SHAcab54d8d77e130347ff66cd4a7375893b048cdc2180732776dd87623cc580e43. Root and independent reviewer directly checked source spans/quotedliteral/decodedbytes/unindented T1 continuation. This is upstream regression INPUT,not actual application-created export or normative standard. Actual vendor-export and liveAPI-failure coverage remain unknown/pending; no invented provenance.

Preserved first controller/probe failures: metadata001 setserialization partialJSON before newtaggedmetadata002; historicalsearch001 six successful CLIs then externalSHA-string-versus-pin assumption before new002; rootprimaryprobe wrong expected line corrected separately from observed source; reviewer supplemental traversal of intentionally absent pre-move receipt path corrected with exactly two explicit moved targets. None mutated original/product files or rewrote receipts. Selected32 final gates exclude those failed attempts; all attempts remain available.

Promoted plan+required companion are docs/superpowers/plans/2026-11-06-ris-search-skill.md and2026-11-06-ris-source-contract.md. Exact promoted delta only binds actual parent/companionlink/strict six-existing-file boundary and capture appendix; old S0/S1a tests stay protected. Root GO:work/research-scale-20261105/s1b-implementation-001/root-go-v001.json. Sole source/test owner /root/s1b_source_owner creates three RIS modules and two tests; builder/testbundle changes wait G4. Root owns new searchSKILL/metadata/references/router/examples and shared docs. G1/G2 use real RED then bounded lossless parser/metadata/capture/replay/IO-fault tests, focused normal/-S and oldsearch regressions; owner stops at handoff before root G3/G4 review.

RIS APIs/schemas are being frozen by first RED tests; no functional acceptance/CLI-use claim yet. New instruction resources/examples are not yet written,forward tests/bundle/fullmatrix/SPEC/freshQUALITY/localcommit remain pending. Future full-test input freeze includes examples and .ris. The wider active goal retains S2/Q0-Q2/B/C/D/F and H external pending. No push/release/globalinstallation/config/account/network changes.


## S1b G3/G4 actual checkpoint - 2026-11-06

G3 resources and synthetic examples now exist; official metadata generation/quick validation and 12 structural tests in each normal/-S mode pass. Fresh no-history worker sealed its first import/response before controls. Two synthetic RIS occurrences preserve 17 ordinary entries, duplicated authors, blank abstract continuation, literal backslash-n, ambiguous singleton fields and month/year date precision. Same-output retry and malformed input reject; fresh directory rerun preserves records/protocol/raw exactly, with only actual imported_at differing. An independent raw/protocol source-first AI draft was sealed before output exposure; root subsequently compared all17 ordered entries/selected source spans and metadata with produced records. Both original drafts and all seals remain unchanged. This is bounded AI engineering verification, not human reference data or scientific accuracy. Source-first standalone command evidence includes descriptive summaries and actual fragments; complete verbatim prior tool export is unavailable, and root comparison does not retrofit that trace.

G4 scoped independent precheck PASS:6438B/SHA7c2d0c6cdcfb1eff626ebab608064c26e7ff8414756fbb3e05488ea4c199e62d. Old53 extraction resources/old56 source bytes remain exact; additive16 resources produce72 source/73 payload/74 whole files. Retained final bundle10+10 and structural12+12 logs verify44 executions/no skips. Root then actually built and renamed the whole bundle and data outside BOTH R and W, used unrelated cwd, and ran38 current public CLI routes: builder1/search25/local12, including CSV/RIS/upstream regression import/reruns, retained successful/bounded/synthetic failed/anomalous EPMC replay and expected unsealed rejects, old raw/candidate/B1/B3/export/evaluator replay and negative gates. Guarded offline runs deny original/former checkouts and network; validator children use only current delivered scripts. Instrumentation is not an OS sandbox. Payloads/source/input/original bytes remained unchanged. Tested outputs are retained as inert data under g4-moved-bundle-001; saved artifact code is never executed.

Upstream RIS is the pinned Zotero regression INPUT, not an actual application-created export. Vendor-export coverage and actual live API failure remain pending/unknown. Separate source-bound G5 probe and final normal/-S full suites are in progress. The final freeze now explicitly includes examples and .ris, plus skills/tests/benchmarks/research_pipeline/tools. No final SPEC/QUALITY/commit yet. Next S2/Q/B/C/D/F remain active-goal work; H remains external pending.


S1b final full-suite checkpoint: normal919/782.039s/0skip/exit0; no-site919/719.584s/46optionalPillow skips/exit0 (873passes). Both180 selected-suffix input manifests are unchanged, including examples/.ris; complete443 protected parent files and root7 resources were rehashed exact after BOTH suites. Exactsource scope464 with authorized21 paths (6existing+15new). This describes selected input freeze plus protected preservation, not all extensions under six roots. SPEC/freshQUALITY/localcommit still pending. Future S2 plan004 splits a/b/c; independent conditional planningPASS002 requires actual S1b integration/freshG0 plus ancestry-layout and source_namespace field freeze. It grants no implementation GO or runtime alias; allgoal remains active/Hpending.


## S1b final engineering acceptance - 2026-11-06

Final SPEC001 PASS SHA113051f8e5cbde5e544e6fa4248c9322d71d260ebeffc8bc069b996a9a6c54e6; fresh independent QUALITY001 PASS SHA6d303aa8f140067aef36618de647f9e141af7916c2770783f38e7b5b5c2711ec. Root read complete reports and verified all12 SPEC/all6 QUALITY seal entries. Ordinary919/782.039s/0skip and no-site919/719.584s/46optionalPillow skips both exit0; actual no-site passes873. Protected443 plus root7/testsource remain exact; fullsource464 and authorized21 only. Actual moved complete bundle74/73payload/38CLI and upstream regression4sandboxedCLI are engineering evidence, not vendor export/scientific accuracy/1000-task claims. Review-only Git-read constraint deviation and harness-only failures remain disclosed in validation; root HEAD/staged/scope independent check passes. Earlier historical overwritten Gate2 range JSON limitation remains (separate transcript recovery is not original bytes), without rewriting L2b history.

Root final local record is work/research-scale-20261105/s1b-implementation-001/root-final-local-record-v001.json, with actual acceptance/commit/guardedFF/current-R smoke receipts and source pins; only those receipts establish Git/integration outcomes. Final ROOT document append does not change frozen code/tests/operational instructions/examples, so no repeated suite is warranted. S1b closes only its engineering scope. Next S2a plan draft001/review001 is conditionally ready after actual S1b integration and fresh independent G0, then S2b/c; no source GO from planning. Its pure additive two modules/test use meaningful targeted regressions110 per mode plus new suite/preservation/moves; broad matrix again at S2c or concrete earlier changed seam/failure. Q0-Q2/B/C/D/F stay in active goal; H external pending. No push/release/global installation/cleanup.


## S2a actual-parent G0 capture complete; independent readiness pending

Actual accepted/integrated S1b parent ba0d26ce39658bff898653002dfef7ab397487fe, final local acceptance/FF/current-R2CLI PASS. Before any W mutation:464 Git/currentR/W files,430 inert unique blobs,460 protected old paths (except ROOT4docs), complete1284authorityrows/180pairs/10creators/13extractioninstructions,37evaluator definitions, accepted search16resources/6AST/API observations and actual parentbundle74whole/73payload captured. Saved code/bundles remain inert.

Bounded current prechange replay13CLI all expected exits:5searchpositive/2searchnegative/4localpositive/2localnegative,3guarded current validation children. Twelve whole owned packages truly moved (9positive+3negative); original/copied/moved SHA+bytes and actual original timestamps unchanged. First preparatory rename failed before anyCLI because owned RIS copy root retained0555; only disposable copied root changed0555->0755, original current root0555 and bytes unchanged. Independent pre-copy original-mode snapshot was not recorded, so do not claim a byte/mode complete before-after oracle. First failure/initial seal preserved; final seal0021048files SHA f2b77ac1fef131ed9a926b38a13f1f36cfbe78341325109a4b847c71d847343b independently verified by root. Failed EPMC evidence is honestly synthetic; actual live-failure origin unknown. Instrumented guards are not an OS sandbox.

Independent G0 review is underway; sourceGO false. New owner only screening_contract.py/screening_registry.py/test_screening_registry.py, no old code/builder/instructions change. ROOT only four existing docs+new plan/validation, exact future9 paths/469source. Repository-only experimental registry until S2c. No eligibility/dedup removals/report-study identity/H approval or1000task evidence. Targeted110existing tests per mode+newregistry/fault/move/preservation/historical gates, broad matrix at S2c or concrete earlierchangedseam/failure. Full goal S2a/b/c,Q0-Q2,B/C,D/F remains active; H externalpending. No push/release/install/config/cleanup.


S2a independent G0 readiness PASS: report11394B SHAc13a5311faa3879110dd8a70a50a2ffb3cbf2dede6b5afbedb3de47681db4b6f; root read full report and verified report/probe seal plus protected460/finalROOT6. Complete metadata/baseline and authorized doc promotion accepted. G0 reviewer first local-terminal filename inspection error and concurrent ROOT-doc-promotion observation remain preserved in versioned probes; no product source or replay change. Root first source GO is ONLY new test_screening_registry.py handwritten RED and exact new-schema/API/budget/closure proposal; two production modules wait contract handoff/root G1 GO. No registry functionality yet. Source owner exclusive3newpaths, root sole docs/commit owner; no old code/tests/builder/instruction mutation. Entire goal remains active/Hpending.


S2a G1 contract review001 HOLD before production: temporary accepted-module reader guards were not isolated; JSON pre-load string/key/node gates incomplete; helper-internal hash/serialization/materialization costs unclosed; old CSV/EPMC os.walk could bypass finite inventory. Root read/seal-verified report9770B/SHA7ad82748c1d568ba43dd568a00f9bbc713fc3d10371158dca0854b0bc3e5859e. Choose bounded fresh-interpreter current-code helper design with no parent/shared module mutation, plus exact lexical preflight/work/inventory revisions. This is proposed test/contract work, not a shipped-code defect/fix or functional acceptance. Production2 still absent. Original11/refined14 REDs, contracts001/002 and reviewer evidence preserved. New test fixture clocks are explicitly synthetic only; actual source captures/timestamps untouched. Independent raw-first oracle sealed before production; root hash-only verified, report content not read or shared with owner. Whole goal remains active/Hpending.


S2a G1 review002 retained HOLD on inheritedquery_id omission: opaque EPMC emptyrecord document300080B exceeds claimedD208896; fixQ term beforeproduction. Root also proved defaultv003 cannotadmit even ordinary1000CSVrows (minimumtwoGRANT1476034560>1Gi), independently verified by arithmetic supplement. Root revision002 separates requesteddataI/O1GiB from conservativeworkunits64Gi-units (notRAM/CPU claim), nonexchangeable/no-refund ledgers and both-endpoint/module-source accounting; other data/output/node/deadline caps unchanged. Actual synthetic1000xabout2KiB metadata build/replay becomes required sanity check AFTER GREEN, not Q1000queue or scientificaccuracy. Numbered v004 contract/test revision only authorized; production2 stillabsent. Completegoal active; Hexternalpending.


## S2a root G1 implementation GO - 2026-11-06

Independent v004 delta review003 PASS11703B/SHAf4c89bac320f339b483aefe50d16441ad9bf62f8ae9019af47fd663d8691c482. Root read complete report and verified seal/probes, all66 handoff-v004 artifacts, current protected460/latestROOT6 and newtest63633B/SHAf423e1b8829cf669457011147e2173f03e46082dc4905390f96c966b74c82aba. Frozen v004 contractJSON38600B/SHA7d966e58ae9e02e2c22eb0c597ba664136c01f6335104c2dabd5d9cc9b0b475f andMD23996B/SHAbe46d994ebc49ded09dd8743e8a75b923a2266a696193bb2747b5a08f6df8b4a now authorized for implementation by exclusive source owner. PriorHOLDs and witnesses remain preserved. Approval is design readiness, not implemented correctness.

Current RED26 eachnormal/-S:5old-sourcefixturepasses,1explicitfeatureabsencefailure,20dependent skips/0errors. Actual1000syntheticmetadata oldCSVproducer+anchoredvalidation and whole-path dual-ledger arithmetic passed; NEW registry API/CLI/helper behavior has not run yet. Expected build upperIO142333744/work25308572384 andvalidateIO68277581/work19852950253 are planned upper reservations, not observations. Actual defaults/admission/fault/lifecycle/copy/inventory/cost/1000 tests remain mandatory before functional acceptance. DataIO1GiB andwork64Gi-units are nonexchangeable/no-refund; work is notRAM/CPU. Private fresh-current-code helpers must preserve parent bindings and old source bytes, withRuntimeAbort outsidelegacyanomaly catches. Root finalG1 GO receipt is root-go-G1-implementation-v001.json under s2a-implementation-001.

Owner only adds screening_contract.py/screening_registry.py and evolves its newtest; ROOT6 docs stay root-owned, old460/builder/examples/instructions/oldtests/source APIs untouched. First source-first oracle is sealed before implementation, root hash-only receipt/noanswerexposure; actual metadata output seal precedes later assisted source comparison. Targetednew+unchanged110 tests per mode, rootactual source/registry true moves, currenthistorical checks, final SPEC/freshQUALITY/localcommit/guardedFF remain. S2a-only experimentalrepository CLI, S2b/c,Q/B/C/D/F continue; Hexternalpending/no scientificaccuracy orQ1000jobclaim. No push/release/install/config/cleanup.


## S2a implementation checkpoint and ROOT6 epoch002 - 2026-11-06

The two additive modules exist; incremental actual first26 returned25pass/1old-API fixture expectation failure (corrected using old source/API, not new projection). First newAPI1000 synthetic metadata build/validation passed; separate6fix/8fault groups passed. Further closure/transport/default-envelope checks plus final new+unchanged110 normal/no-site remain. No functional acceptance or newS2a commit. Root current builder74whole exact and current historical6CLI (4positive/2negative,3guarded current children) passed with protected460 unchanged. Historical routes run protected OLD code independently of the new-file writer; complete460 will be checked again at finalfreeze, so no duplicate unchanged route run is required. Python guards are instrumentation, not OSsandbox. Source/registry real moves and independent newCLI1000 remain mandatory.

Source owner explicitly acknowledged ROOT6-only epoch update while private-closure-v009 live (no doc consumers/checks); root preserved all6 previous bytes/pins under s2a-implementation-001/root-doc-epoch-v002.before, corrected stale current README S0 no-skill/no-bundle wording contradicted by acceptedS1b, and synchronized current primary status. New epoch pins root-doc-epoch-v002.json supersede only ROOT6 pins from root-G1-GO, not owner3/source contract/protected460. No test restarted or runtime source changed by root. Future S2b external draft001 is static preparation only with UNKNOWN acceptedS2a parent; no S2b GO. Full S2a/b/c,Q0-Q2,B/C/D/F goal active; Hpending. No push/release/globalinstall/config/account/network changes or original/firstfailure deletion.


## S2a frozen020 engineering checks complete; final reviews pending - 2026-11-06

Actual parent ba0d26ce39658bff898653002dfef7ab397487fe; source3 frozen020, old460 bytes exact, exact9path scope/future469. Owner handoffv021 pins78 artifacts plus norm2, no live runtime; root independently verified both raw suites. Ordinary176/211.719s and-S176/210.803s each have0failures/errors/skips (66new+110old), separateTMPDIR/actualargv/PIDs/UTC/streams, no source edits. First171 no-opnegative remains with actual null->null byteequal proof; meaningful labelled correction passed. Independent interimSPEC malformed-key/deadlineP2s retained, REDv018/GREENv0198tests and original-witness replay020 confirm both concrete fixes, with source/opaque semantics and defaultcaps unchanged.

Revised current rootCLI6/39Python helpers passed:6captures38occurrences, two whole external moves/denied original+former inputs, deterministicrepeat and complete payload+receipt equality with original015. Independent synthetic1000CLI build55.139s/validate53.133s/zero groups; local concurrent timing, not1000PDF/Qjobs/scientific accuracy. Original source-firstAI witness and firstpre-exposureseal unchanged; separate assisted87checks/30selectedwirepositions reused through completebyteequality. Owner/tests received no oracleanswers. Earlier root builder74/historicalCLI6 remain valid with completeold460 reverified.

All actual root outcomes are pinned in root-G3-results-v002.json/root-G4-matrix-verification-v001.json and owner implementation-handoff-v021.json under work/research-scale-20261105/s2a-implementation-001. ROOT6 epoch003 archives previous6bytes and syncs README/currentGOAL/finalvalidation+plans/log without runtime changes. Current final modes match Git entries; baseline has no full prechangePOSIXmode/inode snapshot, so no universal modehistory claim. First failures/earlier reports remain intact. FinalSPEC and differentfreshQUALITY must finish before root localcommit/guardedFF/currentR2CLI; those outcomes are not claimed now. FullgoalS2b/c,Q/B/C/D/F active,Hpending; no push/release/install/config/originalcleanup.


## S2a root engineering acceptance after final independent reviews - 2026-11-06

Final SPEC001 PASS13986B/SHAfbb8ddcfb1dfccf8fd5aa2ad9ed6381690887916c4ef5eb5fb67b4b3c83ed509 by /root/s2a_final_spec; differentfreshQUALITY001 PASS15663B/SHA591bc6e96836f45b17e7112397f8a7a2e54c92e4623ca246e5d584ce911f33ce by /root/s2a_final_quality, no actionableP0/P1/P2. Root readbothcomplete and verified SPEC51E+17bindings/QUALITY47E+17bindings, source020/current8/ROOT6epoch003. QUALITY's fresh10inventedrecordprojectionprobe passed, no producthelpers/no source-oracleanswers. Firstinterim and bothP2failure/fix witnesses remain retained. Root manifest-inspection prefix/descriptive-decision errors are preserved separately as rooterrors, not product/report mismatches; allbindings latercheckedexact.

Both176normal/no-site runs and revisedcurrentCLI6/default1000/roottruewholemoves/determinism/sourceproof are complete as recorded above. Root finalepoch004 changes only current status/outcome references in sixrootdocuments, archives all6 priorreviewedbytes, and adds this acceptance record; source3/tests/operationalinstructions/examples remain exact, so no repeated runtime suite is warranted. Git/local integration is a separate actual action: root-final-local-record-v001.json under work/research-scale-20261105/s2a-implementation-001 plus its command/PID/terminal receipts establish actual commit/guardedFF/currentR2CLI outcomes. This paragraph written beforeGit does not invent those outcomes or a self-referential commit hash.

S2a closes ONLY its engineering scope (9paths,469source,460protected), experimentalrepositoryCLI untilS2c. Alloriginals/firstfailures/reports/worktrees/branches remain, no push/release/globalinstall/cleanup. FullgoalACTIVE: nextS2b actualaccepted-parentG0/reportassociation/screening/counts, thenS2c sourceverifiedB1/delivery;Q0-Q2 persistentboundedqueues/recovery/1000syntheticjobs+boundedrealhost,B/C progressiveentry/examples/behavior,D/F actualcandidate/export/finalaudit remain. H researcherapproval/labels/adjudication/experimentalindependence remain externalpending; no humanaccuracy or1000realPDF/Qjob claim.


## S2b actual-parent G0 and scope promotion - 2026-11-06

S2a is actually accepted at b2a261f0845abbe8b2a752892063a8d70f3af879 (local commit/guarded FF/current-R2CLI, both checkouts clean before this promotion). Fresh S2b G0 captured469 Git/current files,435 inert Git blobs, actual pre-change POSIX modes/identities/mtime/ctime, authority1284/180pairs/10creators/13instructions, evaluator37, API8/resources16 and current builder74/73. Four current CLI baselines passed expected exits0/0/2/2, with helper counts1/6/0/1, two true whole external moves and a meaningful internally repinned boolean-count negative. Original/source snapshots remain exact. Baseline seal pins100 payloads.

Independent plan review001 conditionally passes preparation; independent G0 review001 PASS G0 ONLY. Root read both full reports and verified G0's1724 file pins plus938 physical source records. The exact proposed ten paths are now promoted for contract preparation: implementation owner4 (new decisions/newtest plus modified existing screening_contract/registry), root6 documents. Parent469 -> future473, oldprotected463. Current root-only doc promotion gives471 files; no implementation/test source has changed and firstRED/productionGO remain FALSE. The seven semantic closures, supported consumer/error/deadline/launch ownership and source-derived whole-call resource envelope must be reviewed first. External contract-proposal001 is not approved; its conditional1000 arithmetic is explicitly unproven, not runtime evidence.

Root preserved previous four document bytes and the first two new document authoring drafts, then updated current README/GOAL, this log/general plan, and new screening-decisions plan/validation. G0 source/baseline/authority/report receipts remain immutable under work/research-scale-20261105/s2b-implementation-001. No old tests, builder, profile, instruction, adapter, extraction or evaluator change. Full goal S2b/c,Q0-Q2,B/C,D/F stays active; H approval/labels/adjudication/independence external pending. No push/release/global installation/configuration/original/worktree cleanup.

## S2b 简化实现与验证进度（2026-11-06）

已新增显式报告/筛选checkpoint：保留全部检索原件和未归属记录，重叠归属标冲突；AI/人工及synthetic/actual分开，题摘/全文分别计数，全文只接收同view题摘include，五种结果互斥，排除理由唯一分桶。本地来源只是声明，供给全文阅读证据不是已验证的科学结论。更正生成新checkpoint，不覆盖旧包。无自动多代裁决图/共享消费者改造。

当前冻结v003新代码/测试，16项专项在normal及-S均通过。独立SPEC001发现validate输入大小上限遗漏，已用RED18补测并修复；实现自检另修复路径深度上限。旧失败/001报告保留。最终SPEC复核、新QUALITY、现有S2a/search矩阵、最终源码实际CLI仍待完成，不能据此提前宣称S2b验收/提交。证据：work/research-scale-20261105/s2b-implementation-001/minimal-implementation-001/。首轮5条CLI/36手算检查/1000条显式合成report工程试跑通过；修复后在独立root-actual-pilot-002重跑，不混用源码版本的结果。

S2c只做显式报告/本地文件到既有B1的交接与完整交付，之后按用户要求暂停。真实研究数据由用户在阶段结束后提供。

## S2b 工程验收（2026-11-06）

v003新16项、既有S2a66项、search_records/search_skill36项，normal/-S各118项全部通过，无失败/错误/跳过。主端核对6份终态日志、冻结源码和465旧文件。最终源码实际5CLI通过；36项独立手算比较、整包外移、错误anchor拒绝及1000显式合成报告通过，build28.362s/validate14.848s。0PDF/0Qjobs，不代表科研准确率。

独立SPEC002和不同fresh QUALITY001通过，无可执行P0/P1/P2；保留SPEC001的输入上限缺陷、RED和修复记录。证据位于work/research-scale-20261105/s2b-implementation-001/。后续本地提交、guardedFF和当前R复验由root-final-local-record-v001.json记录，不在此预造Git结果。

S2a代码不改。当前为仓库CLI；接下来S2c接现有B1并纳入完整包，然后按用户要求暂停。Q/B/C/D/F暂缓，真实材料随后提供。

## S2c 工程验收与阶段暂停（2026-11-06）

S2b 已在 2e87d00 本地提交/集成。本批完成显式 report→job→local source 绑定、不可变筛选交接包和单独 B1 初始化：交接包只证明筛选/供给准备信息，B1 实际冻结并校验正文/附件及协议等依赖。精确核对 manifest job/source 集合、所选 view 的全文 include、来源 SHA/字节，并比较 B1 实际准备内容与封存 manifest；不推断独立 study，不提升 AI/人工标签。

最终冻结源码全量：normal 1016 项通过、0跳过；-S 1016 项中 970 项通过、46 项可选 Pillow 跳过；两模式均无失败/错误。主端核对终态日志、PID/退出、源码/模式和464旧文件保护，所有受测15路径在两轮运行前后不变。最终仅六份ROOT状态文档更新，代码、测试、操作说明、示例不再变化。

独立 SPEC001 与不同 fresh QUALITY001 均 PASS，无可执行P0/P1/P2。实际11条CLI按预期退出：交接build/validate、错误anchor拒绝、实际B1初始化/直接校验、未选job拒绝、80文件完整包（79 payload）构建、整包/交接包/B1 run真正移出仓库、异地当前交付代码验证、完整示例实际B1以及独立run副本claim。Worker仅含本篇protocol/payload/input与39个逐字节核对的可信脚本，无全局筛选/manifest/audit map或原准备目录路径；只领取任务，未调用模型。

保留首失败：availability-only RED不伪称执行了实质语义测试；供给路径限制、子进程关闭流后wait超时、实际B1 manifest临时替换关联错误均有独立RED/修复。初轮双37项各1个旧指南参数解析失败，修复后受影响2项双模式通过，最终全量覆盖全部。主端首轮worker文件名检查把可信evidence_audit.py误判为全局审计，所有11CLI本身通过；精确allowlist/39脚本字节复核纠正，原记录保留。未为抹去失败重写历史证据。

证据：work/research-scale-20261105/s2c-implementation-001/；root-final-matrix-v001.json、minimal-spec-review-001.md、minimal-quality-review-001.md、root-actual-pilot-001/summary.json、worker-isolation-v002.json。后续本地commit/guardedFF/当前R复验见root-final-local-record-v001.json，不在本段预造提交哈希。

S2c结束后按用户要求暂停原生goal；Q0–Q2、B/C、D/F保留规划但不自动继续，用户会在阶段结束后提供真实数据。真实科学准确率、研究者审核、人工参考、实验独立性仍未由本批证明；不是1000篇PDF或1000个B1任务验证。不push、发布、全局安装或删除原资料。
