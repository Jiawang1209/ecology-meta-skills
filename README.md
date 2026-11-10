# ecology-meta-skills

面向生态学 meta 分析的三个并列 Agent Skills：从研究问题、论文与附件出发，完成检索登记、独立取数复核，以及有来源依据的效应量与分析。已有本地论文可直接取数，无须先检索或补造 DOI、下载历史。

**先交付一份可直接阅读的研究主表 Excel。** 按研究目标或样表保留指标、单位、实际组别、时间/土层、Mean/SD/SE/n、未知项及来源；同一工作簿附采用说明和分析结果。结构化文件、封存首稿与审计记录供追查，研究者无须手写 JSON，也无须先完成人工录数或审查才能启动。

[三个入口](#三个-skill) · [工作流](#工作流) · [启动模板](#新论文批次启动模板) · [当前能力与边界](#当前能力与边界) · [验证与进展](#当前验证与进展) · [完整导航](skills/README.md)

## 三个 skill

| 入口 | 适用任务 | 交付 |
|---|---|---|
| [ecology-literature-search](skills/ecology-literature-search/SKILL.md) | 研究/检索协议、Europe PMC 有界检索、CSV/RIS 导入、登记显式筛选决定和报告→研究身份 | 可追溯书目、原始捕获与筛选/待补材料记录 |
| [ecology-meta-extraction](skills/ecology-meta-extraction/SKILL.md) | 读取正文、表格、附件和支持的线性图；按篇独立双读、比较覆盖并回查分歧 | 研究主表、简明缺项、原值/来源及双方封存首稿 |
| [ecology-meta-analysis](skills/ecology-meta-analysis/SKILL.md) | 对有依据的采用数据计算 ROM/MD、方差、有限依赖结构、R 模型和敏感性 | 同一工作簿中的效应/模型结果、代码生成图表与复现输入/代码 |

三个入口可独立使用，也可按阶段衔接。科学纳入按研究协议判断；取得书目不等于取得全文，付费正文、缺失附件和不可读材料保留为访问/读取缺口，不能据此推断应排除论文。

## 工作流

```mermaid
flowchart TB
    Q["研究问题、目标表与纳入规则"] --> D{"需要检索或书目登记？"}
    D -->|需要| S["ecology-literature-search<br/>协议、书目、筛选与研究身份"]
    D -->|已有本地论文| L["清点正文与附件<br/>核验材料关系和访问缺口"]
    S --> L
    L --> E["ecology-meta-extraction<br/>同原件独立双读，封存后比较<br/>回查分歧与完整目标覆盖"]
    E --> T["一份研究主表 Excel<br/>指标、单位、实际分组、未知项与来源"]
    T --> A["ecology-meta-analysis<br/>采用资格、兼容池与设计方差检查<br/>ROM/MD、R 模型和预设敏感性"]
    A --> O["工作簿结果、代码图表<br/>完整来源包与可复现代码"]
```

Agent 根据实际宿主能力安排独立读者与并发，首稿先封存再交换；不能实际独立派发时如实标记串行或辅助复核。AI 一致不等于人工金标准，AI 复核不自动变成人工确认。

## 新论文批次启动模板

把以下内容复制给 Agent，并填写路径和范围即可：

```text
使用本项目的三个 skill，处理一批生态学论文。
研究问题及纳入/排除规则：……
正文与附件目录：……；目标 Excel/样表或指标清单：……
已有书目/已知论文（可选）：……；首批范围与资源预算：……

先核对材料、报告与独立实验身份；已有本地论文直接取数。
保留全部目标组合、实际组别、时间/土层、原指标与单位分母。
按篇安排从相同原件出发的独立提取和独立复核，双方首稿封存后
再比较漏项、数值和统计含义，分歧回查原件并保留依据与未知项。
保留同一组/队列的 Mean、SD/SE/CI 与来源 n，另列分析采用和假设，
不跨来源拼统计组，不把技术重复、采样芯数或描述行数当生物 n。
先交一份可读主表 Excel，附简明缺项、采用说明、原值与来源。
再按支持范围判断主分析、敏感性或暂不采用，事先确定比较选择与兼容池；
数据支持时实际运行效应量、模型、预设敏感性和整研究剔除，
交付代码生成图表、简明结果与完整可复现包；单试验只描述，不跨研究合并。
作者回复不是前置条件；访问缺口、科学未知与未完成任务分别说明。
保留原件、独立首稿与历史版本。保存后回读、重算、渲染 Excel，
检查来源链接和整包移动后的复现，说明实际执行和未验证范围。
```

只需取数时直接说明“本批只交研究主表，不做分析”。中断续跑时提供既有运行目录和剩余范围，先核对真实任务状态，再沿用已验收阶段；不要覆盖原件或重复派发未终止任务。[多篇调度与恢复](skills/ecology-meta-extraction/references/adaptive-batch.md)

## 当前能力与边界

- **来源与采用分开。** 作者统计、图形估值、原始行描述汇总和分析派生值分别标明。原文报告的设计/采样/生物 n 与分析采用 n 分列，来源 n 未知时保持未知；有依据的条件采用须保留依据、同队列假设、风险和用途，不能写回作者值。条件采用 n 默认用于敏感性；原文明报的生物 n 照常使用，已知技术重复不能靠改 n 补救。作者回复是可选证据。
- **主分析资格与合并资格分开。** 来源支持的生物单位、统计成套性与明确采用说明可支持主分析比较；同一实验的多剂量、多时点或多篇报告不会增加独立研究数。一项实验即使有合格主效应，也不生成跨研究合并估计。
- **v1 独立组。** 支持 ROM（lnRR）/MD、明确的 SE→SD，每情景每独立研究一个比较；R 路径有共同效应、REML＋Knapp–Hartung、预设替代比较及逐研究剔除。
- **v2 有限转换与共享对照。** 支持同一指标/质量基准的乘法浓度单位换算，以及统计身份、分布、置信水平和必要自由度明确的原尺度均值 CI→SE。支持同时间、同土层的共享对照及完整抽样协方差矩阵 V；GLS/REML 多层工作模型使用研究层 t 自由度，该方法不是 Knapp–Hartung 或 CR2。
- **有限区组方差。** 有真实完整匹配生物区组的原始地块均值时，可计算均值协方差 S，再由 ROM/MD 的 J 得到 V=JSJ′。区组匹配或相关性未知时，只允许预先声明的 rho 敏感性，不称经验区组校正；来源 SD/SE/n 不随假设改写。
- **仍不支持。** 缺失区组、任意外部 V/相关结构、重复时间联合方差和其他未适配依赖设计，以及 Hedges g、Meta 回归与自动偏倚结论。多层模型不能补救错误抽样方差。复杂表格、非线性/断轴/旋转图、遮挡或未知误差身份需另行处理，不猜隐藏值。

[主表交付与统计成套规则](skills/ecology-meta-extraction/references/real-paper-review.md#source-sets-and-delivery-acceptance) · [来源与条件采用](research_pipeline/source-yield-workflow.md#conditional-analyst-adoption) · [v1 输入](skills/ecology-meta-analysis/references/analysis-input.md) · [v2 单位/CI/共享对照](skills/ecology-meta-analysis/references/analysis-input-v2.md) · [采用与设计方差](skills/ecology-meta-analysis/references/design-variance.md)

## 当前验证与进展

2026-11-10完成[新SOC批次验证](docs/validation/2026-11-10-fresh-soc-primary.md)：6篇新报告、冻结的12个SOC目标组，作者Mean6个＋图估Mean2个；未定中心/误差和箱线图点仍单列，不补造统计身份。

- **主表与完整分析。** 三页Excel包含12来源行、36情景效应、23模型及完整V；主分析为2项独立试验，实际REML＋Knapp–Hartung，95%CI很宽。严格数表情景仅1项，不合并；条件n、未知区组rho和整套替代图读数仅敏感性。这是链路验证，尚不能形成稳定总体结论。
- **实际修复与核验。** 澄清严格交接/有限旧包兼容；修复模型显示标签、跨论文条件n说明及采样n标题。85项相关检查及31项实际R检查通过，无跳过；真实结果JSON保持不变，整包在仓库外实际重跑。另有2项历史ZIP断言失败在原父版复现，未改成通过；不声称全仓全绿。
- **重复评价。** [固定行为评测](benchmarks/fresh-soc-20261110/README.md)分别记录覆盖、语义、读数差异和可得耗时；AI双读一致不等于准确率，已暴露材料只作以后回归。原生Excel和远程CI未执行。

本机交付在 `work/real-primary-20261110/outputs/新批次_SOC_主分析验证_v001/`，首先打开其中Excel，需追查时保留整包。原件、首稿与旧交付保持。此前[主分析采用与区组方差](docs/validation/2026-11-09-primary-adoption-block-design.md)保留独立范围。[本轮设计](docs/superpowers/specs/2026-11-10-fresh-soc-primary-design.md) · [分批计划](docs/superpowers/plans/2026-11-10-fresh-soc-primary.md)

此前[12 篇新候选双读](docs/validation/2026-11-09-real-batch-dependent.md)、[首条取数到模型流程](docs/validation/2026-11-09-end-to-end-meta.md)及[多篇调度验证](docs/validation/2026-11-07-adaptive-dual-agent-scheduler.md)分别保留其范围与失败。500 篇调度是合成任务、无真实模型调用，不代表 500 篇真实论文准确率、耗时或系统检索充分性；两篇试跑和 AI 双读一致也不能证明稳定总体生态结论。

## 技术复现与便携包

使用宿主 Agent 读取相应 `SKILL.md`。Python 3.9+ 负责记录、校验和调度；图像处理按需使用 Pillow，PDF 阅读/渲染需要 Poppler，Excel 生成/重算/渲染需要宿主表格运行时。模型、视觉和独立子任务由实际宿主提供，Python 调度器不调用模型 SDK。

R 是外部依赖，模型需 `metafor`、`jsonlite`，t 型 CI 分位数使用 base R。依赖安装到项目专用库，显式记录 R/Python 与库路径，使用 `Rscript --vanilla`；不自动改全局环境。分析命令见上方 v1/v2 指南。

```bash
python3 -B tools/build_skill_bundle.py --out /absolute/new-portable-bundle
```

保留完整目录及 `PORTABLE.md`；整包包含三个 skill、工具和合成例，不携带 R 环境或真实论文。移动/分享结果也须保留完整来源与代码包，单独发送 XLSX 不能携带外部来源文件。自适应协调器使用本地 POSIX 锁；Windows、网络文件系统持久性与远程 CI 未验收。不自动全局安装 skill 或修改 Agent 配置。

## 详细导航与历史

[全部任务入口](skills/README.md) · [当前开发目标](GOAL.md) · [路线图](docs/roadmap.md) · [开发日志](docs/development-log.md)

[2026-11-10 前 README 全文](docs/history/README-before-2026-11-10.md)是原样历史快照，内部相对路径以仓库根目录为准；其中“当前”“待实现”和数量均按当时阶段理解。
