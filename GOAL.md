# /goal：可追溯文献检索与大规模提取复核

启动：2026-11-05；更新：2026-11-06。原生 goal：**active**。起点 `80347b9`；当前隔离分支 `codex/research-scale`。用户授权最近几轮方案合并规划并开始实施，按批开发、测试、独立审查和本地 commit，同步 README。

目标：从冻结研究/检索协议、保存原始分页/导入、文献去重与筛选审计，到有界批次提取、首稿封存/复核、恢复和工程规模/行为验证。1000 条合成任务用来验证工程，实际研究规模和科学质量另列证据。

| 批次 | 状态与出口 |
|---|---|
| P0 | 完成：设计、总计划、S0 具体计划、当前 GOAL/README/路线/日志；旧目标原字节归档，独立 SPEC/QUALITY PASS |
| S0 | 工程完成：严格协议/规范 CSV、来源定位和可移动核验；24专项/583全量与独立SPEC/QUALITY PASS，见验收 |
| S1a | 工程完成：有界Europe PMC、原始响应/失败/截断/离线重放，39专项/622全量/双审与真实小试跑通过；不宣称检索充分 |
| S1b | 工程验收通过：普通919通过；无site919中873通过/46可选Pillow跳过；独立试用/来源核对、74文件完整包外移38条CLI及最终SPEC/独立QUALITY通过；本地提交/集成以实际收据为准 |
| L0a | 工程完成：只读清点/预算/来源核验与迁根；43专项/665全量/双审通过；不是全文解析 |
| L0b | 工程完成：显式配对/缺件冲突/独立包迁根，33专项/698全量及独立双审通过；1000独立合成文件只验证清点配对 |
| K0 | 工程完成：完整前驱登记及原件保护，8+33-S+7-S专项/706全量、独立双审、四实物迁根/23当前child通过；未新增reader |
| L1a/L1b/L2 | 工程验收通过：L1a已提交e5ad4e8；L1b B2为804双模式、真实PDF合成ZIP包装/迁根/双审；L2a为828双模式/真实provisional字段；L2b为880双模式（无site46可选skip）、真实ZIP/6组合成闭环/76历史重放/完整包迁根及SPEC002/独立QUALITY001通过。本地提交/快进见各批外置收据；后续继续S1b/S2/Q等批次 |
| S2 | 下一批S2a登记/非破坏重复提示已完成规划复审，待实际S1b集成及独立G0；随后S2b筛选决定/计数、S2c到提取输入的显式桥接，分别验收提交 |
| Q0–Q2 | 待实施：项目/有界批次、持久队列/预算/积压/恢复/封存复核，1000 合成规模与有界实际 host 演示 |
| B/C | 待实施：精简入口/按需加载、完整示例与历史兼容、可重复行为评测 |
| D/F | 待实施：真实 typed 候选/复核导出工程示例、最终回归/独立审查/本地记录 |
| H | 外部科学门槛：实际研究者方案/检索策略确认、人工参考/裁决和实验独立性；pending，不造标签或准确率 |

[总设计](docs/superpowers/specs/2026-11-05-research-scale-design.md) · [实施台账](docs/superpowers/plans/2026-11-05-research-scale.md) · [首批 S0](docs/superpowers/plans/2026-11-05-search-records.md) · [开发日志](docs/development-log.md)。

最新优先场景：**本地已有正文和附件文件夹**无需在线检索/DOI/下载历史即可进入只读清点、配对、解析、提取和复核；未知来源字段不伪造。S1a 收尾后优先 L0→K0→L1→L2，见[本地库设计](docs/superpowers/specs/2026-11-05-local-library-design.md)。保持当前 active goal，不重置已完成进度。

PDF实施顺序补充：用户询问现成仓库/skills后，已核对[成熟解析后端](docs/research/2026-11-05-pdf-backends.md)。先用同批本地材料比较复用方案，再审定主后端和接入范围；现有Poppler薄适配草稿只是轻量文本候选，不代表已选唯一解析路线。L1b/L2及其余完整goal不取消，不全局安装或因外部skill指令改配置/memory。

E0后端对照：同批5文件/47页，5模式25次最终成功与两次单独OCR诊断；真实Table S4暴露默认结构错误，MinerU强制OCR有局部改善。见[工程评测](docs/validation/2026-11-05-pdf-backend-evaluation.md)。E0双审通过；L1a随后单独接入text-only worker，当前见[PDF验收](docs/validation/2026-11-05-local-library-pdf.md)，不是自动结构/OCR路由；科学H仍pending。

S0 结果：[验收](docs/validation/2026-11-05-search-records.md)，583全量通过；S1a结果：[验收](docs/validation/2026-11-05-epmc-search.md)，622全量通过468.577s/0skip及实际1+30条metadata；旧失败/首稿保留。L0a结果：[验收](docs/validation/2026-11-05-local-library-inventory.md)，43专项/665全量476.552s/0skip与独立双审、4个真实PDF副本只读/迁根核验通过。L0b结果：[验收](docs/validation/2026-11-05-local-library-mapping.md)，33专项/698全量479.625s/0skip及独立双审、四文件迁根与缺件CLI/1000独立合成来源核验通过。K0结果：[验收](docs/validation/2026-11-05-local-library-compatibility.md)，706全量525.310s/0skip、8+33-S+7-S专项、独立双审及四条实物迁根/23当前child通过。接着L1a PDF、L1b本地ZIP父子链及L2实际typed闭环；整体goal active。

规则：最多三个实际子 agent、独占目录/干净上下文、主端单写者；来源/协议固定，首稿封存后核对，assisted 与 source-first 独立读取分开。AI 不变成人工；无工具则诚实串行。保存检索失败、截断、未读、partial/needs_input 及全部旧产物。每批 RED→GREEN→SPEC→QUALITY→记录→本地 commit；不 push、Release、全局安装、改账号/网络配置或删除原研究资料。

旧 V3 工程目标已完成，见[原字节归档](docs/goals/2026-11-05-v3-engineering-completed.md)和[工程终验](docs/validation/2026-11-05-v3-final-engineering.md)。该快照的原样相对链接以仓库根为基准，当前索引在本 GOAL 中提供。A 发布批次已完成，见[交付验收](docs/validation/2026-11-05-v35-delivery.md)。这些历史结果不因新 goal 重开。原真实十篇仍为9partial/1needs_input/815 AI notes/0typed/0canonical/Hpending；本阶段不得把旧结果重新标成已完成的科学提取。

L2a工程验收完成，见[已审定计划](docs/superpowers/plans/2026-11-05-local-library-candidates.md)。前驱为实际B2提交6fcef0c；修改前捕获及独立核验完成，修正后的真实typed/最终双审已通过，本地提交/快进以L2a外置Git收据为准。L2b及其余goal不缩减。

以下为L2b历史实施检查点；当前工程验收状态以上表和文末最终验收节为准。

L2b已进入实施，见[具体计划](docs/superpowers/plans/2026-11-06-local-library-typed-closure.md)：前驱b85ad3f、实际修改前捕获/143项独立核验通过；新增ZIP/表格/XML typed、历史绑定复用/修正与评价输入适配。未完成最终测试/双审/提交，不提前关闭L2或整体goal。

L2b阶段进展：ZIP6normal/6-S和旧本地22项回归通过；表格/XML初轮后修复中间表头误借用与bounded count子句四元组绕过，最新11normal/11-S及独立阶段预检通过。旧parent212文件collection用当前可信CLI重放通过；跨轮次接入、单次操作物理重放共享和最终矩阵/真实迁根/双审/提交仍在继续。


## L2b final review checkpoint: source epoch v002 and narrow repair

Source v002 completed 876 normal tests (747.341s, no skips) and 876 no-site tests (687.696s, 46 optional Pillow skips), all passing. Actual current-code validation completed 76 historical routes/49 validator children, six real-target moved routes/two children and six current-bundle routes/two children. A separate six-case synthetic pilot completed CSV/XLSX/XML, unchanged reuse, same-run correction and linked changed-article correction, including 30 moved current-code CLI replays. These are engineering observations for v002, not a final L2b acceptance or a scientific accuracy estimate. The real target repeats the same SOIL paper; no new independent experiments. Independent source-first AI retained n=3 as an observed literal with unknown unit/tier; analysed_n remains unknown and H pending.

Final SPEC001 FAIL: a bounded group-means caption could override explicit non-summary Row type cells. The first narrow repair rejects original same-header-row cases but independent prefreeze probes still accept Raw observations and an unknown row kind with a split header (Mean row1, Row type row2, values row3). All first failures, source epochs, reports and positive controls are preserved. The sole source owner is repairing the recognized active header scope with RED-to-GREEN CSV/TSV/XLSX tests. Formal v003 freeze, renewed full matrix, actual/synthetic workflows, moves/bundle, SPEC002, fresh QUALITY and local commit/guarded fast-forward remain pending. No new runtime alias is added for a dirty intermediate epoch. Full goal stays active; H remains external pending.


L2b checkpoint v003:880normal/880no-site(46optionalPillow skips),76historical replays,six synthetic full flows/30CLI and real ZIP/full-bundle true moves all pass. Final SPEC002,fresh QUALITY and local commit remain pending. Overall L2/goal not yet complete; S1b and later scope retained,H external pending.


Final SPEC002 PASS at sourcev003, report21007bytes/SHA7a39b36d91976001f7ce60ed8643c9c057e86e548d96515351e105f8efecee7a; source127exact after review. Fresh no-history QUALITY reviewer /root/l2b_quality_final_v003 now active. Local acceptance/commit/integration remain pending; goalactive/Hpending.


## Root final L2b engineering acceptance - 2026-11-06

Formal sourcev003 engineering gates are accepted. Final SPEC002 PASS (21007bytes/SHA7a39b36d91976001f7ce60ed8643c9c057e86e548d96515351e105f8efecee7a) is followed by fresh different-agent QUALITY001 PASS (15436bytes/SHA5efaf487def524e2672bfbb7c0d61b0e89ea64dad7f88c468ac5c91664f2be9d), with no actionable unresolved engineering defect. Source127/runtime53, protected27/instruction13/evaluator36 and exact historical authority remain independently verified. Both full880 suites and all actual/synthetic/legacy/move/bundle gates above refer to this exact final source, not the rejected v001/v002.

L2a+L2b now close the local engineering extraction/review/versioned-export stage: explicit local v2 occurrence/article-leaf binding, ZIP/table/XML narrative candidates, accepted cross-claim reuse/corrections, passive bounded transport and current-code compatibility. This does not establish unrestricted PDF/OCR/XML-table support, science accuracy, eligibility, experimental independence, human H or1000-task capacity. The original real-ten record is unchanged; repeated SOIL pilots remain versions with zero new independent experiments. All stated first-failure/preservation limitations, including the Gate2 overwritten range JSON, remain part of the acceptance record.

Root will commit exactly35 allowlisted files (owner27,root2instructions,root6docs), then guarded local fast-forward and focused current-R public validation of moved data. The external immutable receipts are the authority for these subsequent transitions: work/research-scale-20261105/l2b-implementation-001/root-final-acceptance-v003.json,commit-receipt-v001.json,integration-receipt-v001.json,post-integration-smoke-001/summary.json and root-final-local-record-v001.json. Do not infer a completed Git action from this precommit paragraph alone; consult those observed receipts. No source or instruction changes occur after the tested/reviewed freeze; final doc updates only record this acceptance.

Whole goal remains ACTIVE. Next implementation batch is S1b bounded RIS/import/search-skill/portable-delivery, using the actually accepted integrated L2b parent and fresh G0 capture. S2 dedup/screening, Q0-Q2 durable bounded queues/recovery/1000 synthetic plus bounded real host, B/C progressive loading/examples/behavior, D/F real evidence/final audits remain. Future S1b draft003/companion003/review002 have static preparation only, and future S2 planning is external only: neither is an implementation GO. H remains external pending; no fabricated human labels or scientific accuracy. No push/release/global installation/worktree cleanup is performed.


## S1b G3/G4 actual checkpoint - 2026-11-06

G3 resources and synthetic examples now exist; official metadata generation/quick validation and 12 structural tests in each normal/-S mode pass. Fresh no-history worker sealed its first import/response before controls. Two synthetic RIS occurrences preserve 17 ordinary entries, duplicated authors, blank abstract continuation, literal backslash-n, ambiguous singleton fields and month/year date precision. Same-output retry and malformed input reject; fresh directory rerun preserves records/protocol/raw exactly, with only actual imported_at differing. An independent raw/protocol source-first AI draft was sealed before output exposure; root subsequently compared all17 ordered entries/selected source spans and metadata with produced records. Both original drafts and all seals remain unchanged. This is bounded AI engineering verification, not human reference data or scientific accuracy. Source-first standalone command evidence includes descriptive summaries and actual fragments; complete verbatim prior tool export is unavailable, and root comparison does not retrofit that trace.

G4 scoped independent precheck PASS:6438B/SHA7c2d0c6cdcfb1eff626ebab608064c26e7ff8414756fbb3e05488ea4c199e62d. Old53 extraction resources/old56 source bytes remain exact; additive16 resources produce72 source/73 payload/74 whole files. Retained final bundle10+10 and structural12+12 logs verify44 executions/no skips. Root then actually built and renamed the whole bundle and data outside BOTH R and W, used unrelated cwd, and ran38 current public CLI routes: builder1/search25/local12, including CSV/RIS/upstream regression import/reruns, retained successful/bounded/synthetic failed/anomalous EPMC replay and expected unsealed rejects, old raw/candidate/B1/B3/export/evaluator replay and negative gates. Guarded offline runs deny original/former checkouts and network; validator children use only current delivered scripts. Instrumentation is not an OS sandbox. Payloads/source/input/original bytes remained unchanged. Tested outputs are retained as inert data under g4-moved-bundle-001; saved artifact code is never executed.

Upstream RIS is the pinned Zotero regression INPUT, not an actual application-created export. Vendor-export coverage and actual live API failure remain pending/unknown. Separate source-bound G5 probe and final normal/-S full suites are in progress. The final freeze now explicitly includes examples and .ris, plus skills/tests/benchmarks/research_pipeline/tools. No final SPEC/QUALITY/commit yet. Next S2/Q/B/C/D/F remain active-goal work; H remains external pending.


S1b final full-suite checkpoint: normal919/782.039s/0skip/exit0; no-site919/719.584s/46optionalPillow skips/exit0 (873passes). Both180 selected-suffix input manifests are unchanged, including examples/.ris; complete443 protected parent files and root7 resources were rehashed exact after BOTH suites. Exactsource scope464 with authorized21 paths (6existing+15new). This describes selected input freeze plus protected preservation, not all extensions under six roots. SPEC/freshQUALITY/localcommit still pending. Future S2 plan004 splits a/b/c; independent conditional planningPASS002 requires actual S1b integration/freshG0 plus ancestry-layout and source_namespace field freeze. It grants no implementation GO or runtime alias; allgoal remains active/Hpending.


## S1b final engineering acceptance - 2026-11-06

Final SPEC001 PASS SHA113051f8e5cbde5e544e6fa4248c9322d71d260ebeffc8bc069b996a9a6c54e6; fresh independent QUALITY001 PASS SHA6d303aa8f140067aef36618de647f9e141af7916c2770783f38e7b5b5c2711ec. Root read complete reports and verified all12 SPEC/all6 QUALITY seal entries. Ordinary919/782.039s/0skip and no-site919/719.584s/46optionalPillow skips both exit0; actual no-site passes873. Protected443 plus root7/testsource remain exact; fullsource464 and authorized21 only. Actual moved complete bundle74/73payload/38CLI and upstream regression4sandboxedCLI are engineering evidence, not vendor export/scientific accuracy/1000-task claims. Review-only Git-read constraint deviation and harness-only failures remain disclosed in validation; root HEAD/staged/scope independent check passes. Earlier historical overwritten Gate2 range JSON limitation remains (separate transcript recovery is not original bytes), without rewriting L2b history.

Root final local record is work/research-scale-20261105/s1b-implementation-001/root-final-local-record-v001.json, with actual acceptance/commit/guardedFF/current-R smoke receipts and source pins; only those receipts establish Git/integration outcomes. Final ROOT document append does not change frozen code/tests/operational instructions/examples, so no repeated suite is warranted. S1b closes only its engineering scope. Next S2a plan draft001/review001 is conditionally ready after actual S1b integration and fresh independent G0, then S2b/c; no source GO from planning. Its pure additive two modules/test use meaningful targeted regressions110 per mode plus new suite/preservation/moves; broad matrix again at S2c or concrete earlier changed seam/failure. Q0-Q2/B/C/D/F stay in active goal; H external pending. No push/release/global installation/cleanup.
