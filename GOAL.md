# /goal：可追溯文献检索与大规模提取复核

日期：2026-11-05。原生 goal：**active**。起点 `80347b9`；当前隔离分支 `codex/research-scale`。用户授权最近几轮方案合并规划并开始实施，按批开发、测试、独立审查和本地 commit，同步 README。

目标：从冻结研究/检索协议、保存原始分页/导入、文献去重与筛选审计，到有界批次提取、首稿封存/复核、恢复和工程规模/行为验证。1000 条合成任务用来验证工程，实际研究规模和科学质量另列证据。

| 批次 | 状态与出口 |
|---|---|
| P0 | 完成：设计、总计划、S0 具体计划、当前 GOAL/README/路线/日志；旧目标原字节归档，独立 SPEC/QUALITY PASS |
| S0 | 工程完成：严格协议/规范 CSV、来源定位和可移动核验；24专项/583全量与独立SPEC/QUALITY PASS，见验收 |
| S1 | 接着实施：先有界 Europe PMC 分页/错误/截断，再受限 RIS/独立检索 skill；尚未宣称正式检索充分 |
| L0/K0/L1/L2 | 新增并优先：本地清点/显式配对、完整历史兼容、direct PDF/本地附件链、真实本地候选和复核导出；尚未实现 |
| S2 | 待实施：非破坏重复候选、独立筛选决定/计数、到现有提取输入的显式桥接 |
| Q0–Q2 | 待实施：项目/有界批次、持久队列/预算/积压/恢复/封存复核，1000 合成规模与有界实际 host 演示 |
| B/C | 待实施：精简入口/按需加载、完整示例与历史兼容、可重复行为评测 |
| D/F | 待实施：真实 typed 候选/复核导出工程示例、最终回归/独立审查/本地记录 |
| H | 外部科学门槛：实际研究者方案/检索策略确认、人工参考/裁决和实验独立性；pending，不造标签或准确率 |

[总设计](docs/superpowers/specs/2026-11-05-research-scale-design.md) · [实施台账](docs/superpowers/plans/2026-11-05-research-scale.md) · [首批 S0](docs/superpowers/plans/2026-11-05-search-records.md) · [开发日志](docs/development-log.md)。

最新优先场景：**本地已有正文和附件文件夹**无需在线检索/DOI/下载历史即可进入只读清点、配对、解析、提取和复核；未知来源字段不伪造。S1a 收尾后优先 L0→K0→L1→L2，见[本地库设计](docs/superpowers/specs/2026-11-05-local-library-design.md)。保持当前 active goal，不重置已完成进度。

S0 结果：[验收](docs/validation/2026-11-05-search-records.md)，完整583项通过477.180s/0skip。接着按[S1a计划](docs/superpowers/plans/2026-11-05-epmc-search.md)开发有界真实分页；S0代码59853f7/示例换行补正928708a均保留，整体 goal 不在 S0 完成时关闭。

规则：最多三个实际子 agent、独占目录/干净上下文、主端单写者；来源/协议固定，首稿封存后核对，assisted 与 source-first 独立读取分开。AI 不变成人工；无工具则诚实串行。保存检索失败、截断、未读、partial/needs_input 及全部旧产物。每批 RED→GREEN→SPEC→QUALITY→记录→本地 commit；不 push、Release、全局安装、改账号/网络配置或删除原研究资料。

旧 V3 工程目标已完成，见[原字节归档](docs/goals/2026-11-05-v3-engineering-completed.md)和[工程终验](docs/validation/2026-11-05-v3-final-engineering.md)。该快照的原样相对链接以仓库根为基准，当前索引在本 GOAL 中提供。A 发布批次已完成，见[交付验收](docs/validation/2026-11-05-v35-delivery.md)。这些历史结果不因新 goal 重开。原真实十篇仍为9partial/1needs_input/815 AI notes/0typed/0canonical/Hpending；本阶段不得把旧结果重新标成已完成的科学提取。
