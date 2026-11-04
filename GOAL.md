# /goal：连续完成V3工程收尾

日期：2026-11-04；状态：active；基线64b09a0（V3.1实现73d2569）。
用户明确授权V3.2开发/测试/提交后自动继续V3.3、V3.4，直到本范围的V3工程全部验收完成，不按版本中途结束。
此前规划已完成，归档于[规划goal](docs/goals/2026-11-04-v3.2-v3.4-planning-completed.md)；[V3.1历史](docs/goals/2026-11-04-v3.1-completed.md)保留。

## 连续执行范围

| 阶段 | 交付 | 当前状态 |
|---|---|---|
| R0 | 复核契约、保护基线和初始门槛 | 完成 ecb27cd |
| V3.2 R1–R4 | 决定ledger、新reviewed版本/导出、真实流程/包、文档 | R1完成068209e；R2完成7ed6cb6；R3/R4交付23f7b7f；更正补项review1.1闭环工程通过，科学gate pending |
| V3.3 D0–D4 | 版本化CSV/TSV/XLSX读取、候选locator、真实格式与旧版本兼容 | D0–D4工程完成（含D1.5/D2.5）；D3 2bb53ef；D4完成94c6772 |
| V3.4 B0–B5 | jobs/恢复、真实subagent与串行路径、汇总、参考评价工具/材料包 | B0/B1/B2工程完成（含0697d42、f073b8f及实际四任务）；B3十篇实际run/592文件迁移、更正补项通过；B4A冻结/实际十篇重放通过；B4B0兼容/B4B1字段评价验收通过（P2已修复）；B4B2图形评价通过；B4C双材料包/独立CLI/真实十篇迁移通过（537全量、537-S含46依赖skip、规格/质量/实物证据审查）；B5首轮独立使用发现pending门控互操作缺口；C.1严格兼容补项通过（542全量/542-S含46skip、双审及原始冻结重放）；v002材料包续跑通过并发现V1评价身份标签兼容缺口；C.2创建者全清单约束重放补项通过（552全量/552-S含46skip、双审及原始报告不变重放）；v003只读验收及F继续 |
| F | 全流程真实运行、移根离线重建、缺依赖、独立使用/终审、记录与最终commit | 待实施 |
| H | 实际人工参考和科学准确性 | 外部输入门槛；无标签则pending_human/not_evaluable |

## 工程完成标准

- R/D/B全部计划软件功能实际实现，保留原observations/候选/资料，新增不可变版本与逐字段lineage。
- 每批必要RED→GREEN、focused/兼容/全量、独立规格和质量审查、日志、本地commit；通过直接进入下一批/版本。
- 旧reading/candidate版本重放不改变；未知±/单位/n保留，研究者解释与作者直接值/图估计区分。
- 实际公开材料读取/来源可核：CSV/XLSX不是模拟改后缀；10篇真实job各有可追溯结果或明确失败，dev/heldout标签不伪造。
- 真实流程、pins失效/恢复、包迁移、评价器缺人工reference行为及独立skill使用实际验证；原文件SHA保护通过。
- 最终文档、失败/初稿/审查与全部阶段commits齐备才关闭本goal；不以V3.2/V3.3完成冒充整体完成。

工程完成与科学H分开。找不到独立数值参考时numeric gate pending，不填答案凑数；不把AI一致率称human gold。
这些外部缺口不阻止继续其他工程批次，最终报告明确尚未通过的科学门槛；不宣称已完成正式meta科学验收。

## 协作和保护

最多3个subagent并行独立材料阅读/审查；一次一个生产code owner，独立worktree，主流程负责共享契约与集成。
已有约定继续使用被忽略的work目录；本轮根为work/v3-finish-20261104/，所有尝试和版本保存，不覆盖旧输出。
预测worker不读reference/其他初稿；交付冻结后才核对。Python负责job状态，不伪造宿主subagent API。
不伪造人审/批准，不自动汇总原始样本/换算SD-SE，不做效应量/模型，不push/部署/全局安装。
只有不能独立解决的实际外部输入/硬阻塞才请求具体资料；不为正常版本推进重复询问许可。

执行蓝图：[R](docs/superpowers/plans/2026-11-04-v3.2-review-closure.md)、[D](docs/superpowers/plans/2026-11-04-v3.3-tabular-attachments.md)、[B/H](docs/superpowers/plans/2026-11-04-v3.4-batch-evaluation.md)。
[总设计](docs/superpowers/specs/2026-11-04-next-development-design.md)及[日志](docs/development-log.md)继续更新；本次用户指令取代旧“每阶段另开goal/只规划”的停止条件。

真实PLOS试跑触发[D1.5来源兼容修复](docs/superpowers/plans/2026-11-04-d15-source-compatibility.md)：采用显式新登记版本，原1.0失败/landing快照保留且按旧规则重放，不手改ledger凑下载。

D2质量审查触发[D2.5父归档严格校验](docs/superpowers/plans/2026-11-04-d25-strict-source-integrity.md)：D2修叶文档后，新content1.1复用完整流校验覆盖父链；旧content1.0按旧规则保留，不自动升级。

完成度审计补项：[更正闭环](docs/superpowers/plans/2026-11-04-r-correction-completion.md)。原更正测试只验证提议延期/不覆盖；此次显式review1.1补齐新候选数值→新accept旧决定引用→新物化/导出，22新增/435全量及增量双审通过，原失败保留。见[更正验收](docs/validation/2026-11-04-r-correction-lifecycle.md)。

B3软件验收见[汇总报告](docs/validation/2026-11-04-v3.4-b3-collection.md)：413全量、17 no-site及双审；实际四任务281文件真move/离线重放通过，核心十篇仍pending。

十篇实际工程验收：[报告](docs/validation/2026-11-05-v3.4-b3-core-ten.md)。10个真实host job、9partial/1needs_input、815未审notes、0typed candidate/0canonical observation；不是科学提取全成功。592文件真move/offline及123项独立证据核查通过，H仍pending；继续B4A/B/C与B5/F直到工程完成。

B4A验收：[预测冻结](docs/validation/2026-11-05-v3.4-b4a-freeze.md)。462全量/27 no-site及最终双审、实际815 claims/581文件移根与独立90项证据核查通过。B4A仅archive API，不计算科学指标；B4B0修已确认旧collector包含边界并加入明确历史工具链兼容，后B4B1 context/evaluator、B4C材料包和B5/F；goal仍active。

B4B0主要路径验收：[兼容报告](docs/validation/2026-11-05-v3.4-b4b0-compatibility.md)。root474全量/39 no-site、最终双审及实际581/592旧产物current-trusted重放通过，20子进程和原pins不变。安全拒绝的prediction-flat→B3生产入口P2需B4B1首项修复后才能最终验收；context/evaluator、kits、B5/F继续，goal active。

B4B1字段评价验收：[报告](docs/validation/2026-11-05-v3.4-b4b1-evaluator.md)。root506全量/31-S、双审和实际617文件报告迁移/guarded CLI通过；815待复核记录不变，3040科学指标null。B4B2需补齐公开graph prediction consumer及严格actual规则分支（真实H外部），修P3帮助说明；随后C/B5/F，不能把工程图形缺口仅归因H。
