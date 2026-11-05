# /goal：可追溯文献检索与大规模提取复核

启动：2026-11-05；更新：2026-11-06。原生 goal：**active**。起点 `80347b9`；当前隔离分支 `codex/research-scale`。用户授权最近几轮方案合并规划并开始实施，按批开发、测试、独立审查和本地 commit，同步 README。

目标：从冻结研究/检索协议、保存原始分页/导入、文献去重与筛选审计，到有界批次提取、首稿封存/复核、恢复和工程规模/行为验证。1000 条合成任务用来验证工程，实际研究规模和科学质量另列证据。

| 批次 | 状态与出口 |
|---|---|
| P0 | 完成：设计、总计划、S0 具体计划、当前 GOAL/README/路线/日志；旧目标原字节归档，独立 SPEC/QUALITY PASS |
| S0 | 工程完成：严格协议/规范 CSV、来源定位和可移动核验；24专项/583全量与独立SPEC/QUALITY PASS，见验收 |
| S1a | 工程完成：有界Europe PMC、原始响应/失败/截断/离线重放，39专项/622全量/双审与真实小试跑通过；不宣称检索充分 |
| S1b | 后续：受限RIS/独立检索SKILL注册/发布接入，在本地优先批次后继续 |
| L0a | 工程完成：只读清点/预算/来源核验与迁根；43专项/665全量/双审通过；不是全文解析 |
| L0b | 工程完成：显式配对/缺件冲突/独立包迁根，33专项/698全量及独立双审通过；1000独立合成文件只验证清点配对 |
| K0 | 工程完成：完整前驱登记及原件保护，8+33-S+7-S专项/706全量、独立双审、四实物迁根/23当前child通过；未新增reader |
| L1a/L1b/L2 | L1a已提交e5ad4e8；L1b A+B1及B2工程验收通过，B2为804普通/804无site（46可选skip）、真实PDF合成ZIP包装、迁根及独立双审；本地提交及快进以B2外置收据为准。L2a工程验收已通过：修复后828双模式、1真实候选2provisional字段、独立AI复核和导出/迁根/双审；继续L2b，整体L2尚未完成 |
| S2 | 待实施：非破坏重复候选、独立筛选决定/计数、到现有提取输入的显式桥接 |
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
