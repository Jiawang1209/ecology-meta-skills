# 检索与千篇提取复核 Implementation Plan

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
