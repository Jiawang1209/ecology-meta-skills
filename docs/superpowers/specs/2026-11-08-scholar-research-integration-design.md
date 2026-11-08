# Scholar Harness 研究能力整合提案

日期：2026-11-08。性质：能力盘点与分阶段提案；不是已实现功能清单，也不启动新的开发 goal。

后续执行记录：用户已批准第一阶段，实施与当前验证见[分批计划](../plans/2026-11-08-research-alignment.md)和[真实材料验收](../../validation/2026-11-08-research-alignment.md)。下表仍保留提案时点的现状与整合方向，不代表全部能力已经实现。

## 用户目标与交付方向

把 Scholar Harness 中适用于生态学论文检索、证据整理和 Meta 分析的方法纳入本项目的学习与整合范围，保持 skill 集合形态，不开发插件。研究者从研究问题、目标表头或本地论文文件夹开始，最终得到可读研究主表，并在后续分析阶段获得有来源、可复算的效应量、统计结果和报告。

“全部相关能力纳入规划”不表示同时实现全部功能。仍按具体研究任务选取必要步骤，不要求每次取数都完成检索、文献计量或统计建模。

## 查看了什么，能证明什么

- [官网](https://scholarharness.com/)介绍从 PDF 与目标表头，经研究设计/图表识别和复核，到效应量、统计及结果输出的产品流程。网页介绍不证明本项目或该产品的科学准确率。
- 本机只读查看 `/Users/liuyue/Downloads/scholarharness_package`，包标识为 `dsh-scholar` v0.2.156。下文区分 skill 方法规则与依赖 DSH 的业务代码；没有安装或运行该插件。
- 对照当前两个 skill、已有 CLI 和[最近 Chen 验证](../../validation/2026-11-08-scoped-group-extraction.md)。这些已有测试不构成未来检索充分性、效应量或统计综合的验证。

## 能力对照与取舍

| 能力 | 值得学习的本地材料 | 本项目现状 | 整合方向与可见交付 |
|---|---|---|---|
| 研究问题、资格与字段定义 | literature-review；higher-order-meta-analysis 的协议/数据契约；evidence-bounded-execution | 已有研究/检索协议和提取任务简报，仍需按研究问题确认字段 | 问题、纳排标准、指标/单位、行身份及目标比较先明确，交付简明协议和空白目标表 |
| 可追溯文献检索 | literature-review；citation-management；在线检索业务代码 | Europe PMC 有界查询、CSV/RIS 导入和原始响应留存；不是完整多库检索服务 | 按学科与可用权限选择数据库；保存原式、日期、限制、报告命中数与实际记录数；接受用户导出与已知论文召回核对 |
| 书目核验与筛选 | citation-management；higher-order-meta-analysis 的 report/study 区分 | 重复提示、显式分组与筛选决定登记、全文交接已有；不自动保证研究独立性 | DOI/题名/作者/年份核验与同研究多报告识别分开；保留不确定对应及排除理由；不把 DOI 可解析当作引文支持结论 |
| 本地文献与证据定位 | research-mission；本地全文检索和引用证据业务代码 | 本地清点/配对、PDF/DOCX/表格读取、页与单元格证据已有 | 优先提高目标定位与覆盖；有实际规模需要时再评估全文搜索。语义检索是定位辅助手段，最终核验回到原件 |
| 正文、附件、表格与图形取数 | Meta 的表头、行布局、单元格、单位与检查业务代码；diagnostic-runner | 已有作者值、原始观测、线性图、图文双路、单位与分组约束 | 按真实失败补能力，以目标主表中的新增可用值和错误减少验收；图形读数与统计身份分别判断 |
| 独立复核、分歧与覆盖 | rigor-reviewer；scientific-critical-thinking；Meta 冲突/恢复业务代码 | 独立双读、封存后比较、来源判读、缺项与 Excel 已有 | 保持独立首读；复核来源是否真的支持指标、组别、单位、统计量与计数范围；未解决项仍可见 |
| 研究设计、偏倚和可合并性 | scientific-critical-thinking；higher-order-meta-analysis 的评价/依赖说明 | 已保留实验单位、共享对照和统计身份；未形成完整评价与证据分级流程 | 采用适合生态学设计的评价方法，区分报告完整性、研究偏倚与证据确定性；输出不可比与待判定原因 |
| 效应量和采样方差 | higher-order-meta-analysis 的 statistical-decisions；官网分析流程 | **未实现**；原始提取与条件性原始观测汇总不等于效应量分析 | 后续独立分析入口保留原报告值，另存计算值、公式、必要条件、方向、方差和依赖；缺 SD/n 等条件时明确不能计算 |
| 统计综合与敏感性 | higher-order-meta-analysis 的统计/依赖原则 | **未实现** | 依据具体研究问题确定模型与依赖处理，保存分析代码、参数、诊断、敏感性与未纳入原因；不以显著性选模型 |
| 方法与结果报告 | establish-paper-core-argument；scientific-writing；publication-figure-sizing | 研究主表与来源交付已有；完整统计报告未实现 | 从实际检索日志、数据和分析生成可追溯方法/结果，图表由代码生成；区分结果、解释和未证实推断 |
| 综述再综合/高阶 Meta | higher-order-meta-analysis | **未实现，可选** | 仅适用于综述作为证据单元的任务，另核对原始研究重叠与版本；不是普通多层模型或原始论文 Meta 的默认路线 |
| 文献计量与领域探索 | bibliometric-analysis-v2 | **未实现，可选** | 可用于领域结构与检索探索；保存原始导出和清洗映射，不以被引次数替代研究质量或效应量综合 |

## 组织方式

推荐：统一使用流程、按任务加载能力。当前继续维护 `ecology-literature-search` 和 `ecology-meta-extraction`；统计方案明确且有可验收数据后，再增加独立分析 skill。方法报告、图件规范等先作为相应阶段的参考，不为每项方法都新增 skill。

比较过的两种替代方向：把全部内容塞进取数入口会增加默认上下文并模糊原始值与派生分析的边界；移植平台运行时会引入本任务不需要的宿主和服务依赖。上述推荐方案沿用现有工程，新增内容必须服务于可见交付。

```mermaid
flowchart LR
    Q[研究问题与目标表] --> S[检索与筛选登记：已有，继续完善]
    S --> L[本地正文和附件]
    Q --> L
    L --> E[取数、独立复核、研究主表：已有]
    E --> G{分析条件与可比性检查：待补}
    G -->|满足| A[效应量与统计综合：规划]
    G -->|不满足| U[明确缺项、不可比或待判定]
    A --> R[结果图表与方法报告：规划]
```

## 建议分批顺序与验收

1. **检索与研究身份、目标表对齐。** 先选一个实际研究问题，补齐所需数据库策略/导入、已知论文召回检查、同研究多报告对应；同时保留本地文件直接进入路径。交付可重放检索清单、待补材料与明确指标/单位/组别的主表。自动检索不是每个数据库的必选实现方式。
2. **分析输入检查和一种效应量的完整闭环。** 由实际目标决定先支持哪种效应量。实现前核对权威方法与所选计算库；用独立人工计算例、缺失/不兼容例、共享对照例检验。每条计算能追到输入和条件，不把设计重复数自动当分析 n。
3. **统计综合与结果报告。** 在可用数据和已确认分析方案上扩展模型、依赖、敏感性及代码生成图表。与独立参考实现核对估计和不确定性，报告真实失败与排除范围。
4. **可选研究模式。** 出现明确需求后接入高阶 Meta、文献计量或本地语义检索；不作为普通取数项目的强制前置。

每一批在具体实现前形成有限计划，开发、针对性测试、真实材料验证、README 更新与本地提交。保留 Chen 回归；新增能力另选未参与开发的材料验证。科学验收记录可用值、单位/分组对应、来源正确性、漏项与未解决问题，工程测试数量另列。上次 Chen 的新增主表 Mean 为 0，说明流程完善不能替代取数收益；后续继续据实报告。

## 来源索引与适配限制

以下路径相对于本地包根目录，仅作为本次盘点索引，不成为安装依赖：

- `research/skill-packs/open-science-academic/skills/writing/{literature-review,citation-management,scientific-writing}/SKILL.md`
- `research/skill-packs/open-science-academic/skills/research/scientific-critical-thinking/SKILL.md`
- `research/skill-packs/higher-order-meta-analysis/skills/higher-order-meta-analysis/SKILL.md` 及其 `references/`
- `research/skill-packs/orchestra-ai-research/vendor/22-agent-native-research-artifact/rigor-reviewer/SKILL.md`
- `research/skill-packs/bibliometric-analysis-v2/skills/bibliometric-analysis-v2/SKILL.md`
- `research/skill-packs/publication-figure-sizing/skills/publication-figure-sizing/SKILL.md`
- `research/skill-packs/scholar-harness-core/skills/{execution/evidence-bounded-execution,writing/establish-paper-core-argument}/SKILL.md`
- `research/skill-packs/agent-problem-solving/skills/{problem-solving-protocol,diagnostic-runner}/SKILL.md`
- `research/skills/research-mission/SKILL.md`
- 业务代码：`lib/meta-result-assembly.mjs`、`lib/meta-native-agent.mjs`，以及 `research/dist/src/` 下的检索与 Meta 工具。部分仅做目录/接口盘点，未逐项执行或完整验证。

文献检索、引文、高阶 Meta、任务边界与图形诊断等重点规则已静态阅读；写作类的盘点深度不同，后续采用前仍需逐项核对。`research-mission` 的 DSH 调用不能直接当独立 skill 的现成能力；同一 Agent 的续跑不能替代本项目的独立复核。

不照搬固定数据库数量、临床专用评价、强制 AI 科研配图或自动清理科研证据的默认规则。模型训练、邮件、OAuth、主题和插件构建等不属于本项目本次整合范围。

本地 `NOTICE.md` 明确本包尚未声明公共开源许可证，第三方许可分别保留。本项目学习方法并独立实现；若需复制具体文本、代码或素材，先逐项确认授权与归属，不整包复制。
