# ecology-meta-skills

面向生态学 meta 分析的三个并列 Agent Skills：从研究问题、论文与附件出发，完成检索登记、独立取数复核，以及有来源依据的效应量与分析。已有本地论文可直接取数，无须先检索或补造 DOI、下载历史。

**先交付一份可直接阅读的研究主表 Excel。** 按研究目标或样表保留指标、单位、实际组别、时间/土层、Mean/SD/SE/n、未知项及来源；同一工作簿附采用说明和分析结果。结构化文件、封存首稿与审计记录供追查，研究者无须手写 JSON，也无须先完成人工录数或审查才能启动。

[三个入口](#三个-skill) · [工作流](#工作流) · [启动模板](#新论文批次启动模板) · [当前能力与边界](#当前能力与边界) · [验证与进展](#当前验证与进展) · [完整导航](skills/README.md)

## 本轮五类能力

五项功能已按[分批计划](docs/superpowers/plans/2026-11-28-formal-readiness.md)逐项开发、测试、独立复核并合入本地main；总体复核通过，完整验收与科学边界分别留存。

| 能力 | 解决的问题 | 指南与验收 |
| --- | --- | --- |
| 科学就绪判断 | 分开检查来源定义、分母、计数、设计、选择与推断，合格后受约束运行R | [工作流](research_pipeline/scientific-readiness-workflow.md) · [A验收](docs/validation/2026-11-28-A-scientific-readiness.md) |
| 原始记录与设计方差 | 保留完整成员和未选组，明确背景与对照；有据区组匹配，假设相关仅作敏感性 | [工作流](research_pipeline/raw-design-routing-workflow.md) · [B验收](docs/validation/2026-11-28-B-raw-design-routing.md) |
| 真实跨试验验证 | 两试验从原件、主表到完整V、模型、分页图及外移重放；不把同试验多背景计为新研究 | [真实试跑](benchmarks/formal-readiness-20261128/README.md) · [C验收](docs/validation/2026-11-28-C-real-multistudy.md) |
| 综述方法检查 | 检索、纳排、身份与目标相关评价复用原记录；来源资格与采用分开，未知不默认低风险 | [工作流](research_pipeline/review-methods-workflow.md) · [D验收](docs/validation/2026-11-28-D-review-methods.md) |
| 长批次运行守卫 | 原adaptive项目累计预算、截止时间与真实状态续跑；不明尝试占位，用量缺失保留null | [工作流](research_pipeline/batch-runtime-workflow.md) · [E验收](docs/validation/2026-11-28-E-batch-runtime.md) |

真实主表验证包括94组来源统计、156条唯一效应、12个模型结果和758个原始成员。只有两项试验（一项新来源、一项已暴露回归），试跑不等于正式系统综述或大批量科研准确率；先查看验收中的采用范围与未完成工作。

运行守卫实测250份合成材料、500个E/R基本任务加10个裁决，最终活动0，外层约11分37秒；239项联合检查含实际R全部通过。合成调度测试不代表500篇真实论文的科学处理已验证。

目标是通用、无人监督的正式meta分析。已授权完整研究时，Agent按[通用自主工作流](research_pipeline/autonomous-review-workflow.md)制定问题驱动的协议、完整发现目标、自主分析决策及独立复核，不逐项等待人工批准；AI决定和未知来源事实分别保留。具体论文只是测试案例，SOC、最后时间、最低剂量和固定论文数均不是默认取数范围。当前方法与验证边界仍以下文实测为准。

从问题和原件冷启动时，按[来源发现闭环](research_pipeline/source-discovery-workflow.md)先让两个读者独立清点实际材料和目标，再比较双方合集。上一阶段来源发现、总体 required 绑定、133文件便携及CI水平衔接经独立SPEC后QUALITY，167项相关检查通过；完整包包含原始单位、批次、兼容性、有界补读、科学资格、设计路由与方法/运行守卫按需资源；实际文件清单以打包输出为准。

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
    Q["研究问题、目标表与纳入规则"] --> P["通用自主协议<br/>目标全集、选择依据与执行边界"]
    P --> D{"需要检索或书目登记？"}
    D -->|需要| S["ecology-literature-search<br/>协议、书目、筛选与研究身份"]
    D -->|已有本地论文| L["清点正文与附件<br/>核验材料关系和访问缺口"]
    S --> L
    L --> B["并行执行边界<br/>累计预算、绝对截止时间与真实任务状态"]
    B --> E["ecology-meta-extraction<br/>同原件独立双读，封存后比较<br/>回查分歧与完整目标覆盖"]
    E --> T["一份研究主表 Excel<br/>指标、单位、实际分组、未知项与来源"]
    T --> A["ecology-meta-analysis<br/>采用资格、兼容池与设计方差检查<br/>ROM/MD、R 模型和预设敏感性"]
    A --> M["方法依据与请求结论检查<br/>检索、纳排、身份、评价与缺口"]
    M --> O["工作簿结果、代码图表<br/>完整来源包与可复现代码"]
```

Agent 根据实际宿主能力安排独立读者与并发，首稿先封存再交换；不能实际独立派发时如实标记串行或辅助复核。AI 一致不等于人工金标准，AI 复核不自动变成人工确认。

## 新论文批次启动模板

把以下内容复制给 Agent，并填写路径和范围即可：

```text
使用本项目的三个 skill，处理一批生态学论文。
研究问题及纳入/排除规则：……
正文与附件目录：……；目标 Excel/样表或指标清单：……
已有书目/已知论文（可选）：……；首批范围与资源预算：……
累计调用/派发预算与绝对截止时间：……；已报告用量阈值（可选）：……

本批授权 Agent 在上述研究范围内自主制定并冻结分析协议，记录 AI 决定及依据，
不逐项等待人工批准。先核对材料、报告与独立实验身份；已有本地论文直接取数。
长批次由控制器对adaptive项目使用运行守卫；先行检索/发现单列实际调用，
续跑沿用原项目起点、累计预算和真实事件，
不重复派发状态不明的任务，不把缺失的token/费用填成0。
先发现研究问题涉及的全部实际目标组合；抽取范围和合并选择分开。
保留实际组别、时间/土层、原指标与单位分母；不默认只取末次或最低剂量。
按篇安排从相同原件出发的独立提取和独立复核，双方首稿封存后
再比较漏项、数值和统计含义，分歧回查原件并保留依据与未知项。
保留同一组/队列的 Mean、SD/SE/CI 与来源 n，另列分析采用和假设，
不跨来源拼统计组，不把技术重复、采样芯数或描述行数当生物 n。
先交一份可读主表 Excel，附简明缺项、采用说明、原值与来源。
再按支持范围判断主分析、敏感性或暂不采用，事先确定比较选择与兼容池；
数据支持时实际运行效应量、模型、预设敏感性和整研究剔除，
交付代码生成图表、简明结果与完整可复现包；单试验只描述，不跨研究合并。
在声明正式综述或主推断前，核对实际检索覆盖、纳排、身份与目标相关评价，
分开说明原始输入资格、分析采用和仍未满足的方法依据。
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

2026-11-11新增[通用自主协议与范围验收](docs/validation/2026-11-11-autonomous-general-protocol.md)：三个入口共享自主工作流；单独协议绑定研究问题、目标/维度、效应量、模型和资料范围，不修改旧数据格式。新增薄的批次检查将“已做完有界工作”与“满足所求统计推断”分开；漏掉目标、把晚期替代早期、以敏感性替代主分析、复用错误来源/模型均不能因此通过。196项选定Python及31项实际R检查通过；[三类不同任务](benchmarks/autonomous-protocol-20261111/README.md)前后都保留全部28比较，仅有计划路线差异，不是准确率提升。它核对声明的来源清点和实际文件，不自动发现全部论文数据，也不认证正式综述充分性。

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

## 开发记录与历史验证

2026-11-27五项迭代按独立分支开发、测试、审查和本地合并推进，保持三个skill、主表优先与原件不变。[执行计划](docs/superpowers/plans/2026-11-27-five-upgrades.md)

| 能力 | 本轮增量 | 指南与验收 |
| --- | --- | --- |
| 原始表取数 | 明确选定的XLSX表或UTF-8分隔记录接入完整实验单位、Mean/SD/n与既有ROM/MD；保留原生位置，不猜公式缓存或补成员 | [工作流](research_pipeline/raw-unit-analysis-workflow.md) · [验收](docs/validation/2026-11-27-item1-tabular-units.md) |
| 报告与实验身份 | 显式来源关系、局部ID隔离与物理成员查重；同一实验多篇报告不增加独立k | [工作流](research_pipeline/experiment-batch-workflow.md) · [验收](docs/validation/2026-11-27-item2-experiment-batch.md) |
| 科学兼容性 | 指标、器官、基准、分母、层级、单位及时间等逐项记录；未知待定，有限同基准mg/g/kg换算 | [工作流](research_pipeline/analysis-compatibility-workflow.md) · [验收](docs/validation/2026-11-27-item3-analysis-compatibility.md) |
| 有界补读 | 区分未读、不可读、含义未定与未报告；保留预算、实际调用及中断，恢复证据不自动采用 | [工作流](research_pipeline/evidence-recovery-workflow.md) · [验收](docs/validation/2026-11-27-item4-evidence-recovery.md) |
| 科学行为评测 | 按独立参考检查漏提、成套统计、错误采用、重复实验、错并和复核变化；未知参考与AI归属保留 | [评测方法](benchmarks/scientific-behavior/README.md) · [真实验收](docs/validation/2026-11-27-item5-scientific-behavior.md) |

2026-11-27小麦试跑取得64组Mean和样本SD；独立复核从原图轴补齐64组每株分母，数值不变。两篇报告属于同一实验，当轮48个比较因区组对应/协方差未定仍为描述性候选，没有新增正式主分析效应。249项相关Python与实际R检查通过，不等于科学准确率或千篇正式无人监督能力。独立AI参考、源读首稿及最终裁决分开封存；[实际结果与限制](benchmarks/scientific-behavior/real-source-trial.md)保留方法细节。

本机新原件主表和来源包位于 `work/iteration-20261127/outputs/wheat-source-trial-v001/`；主表直接列指标、g/plant、实际分组、Mean/SD、实录/设计/采用n及未知项。原件、完整首稿和真实数据不随Git分发。小样本lnRR校正属于另一个方法增量，本轮不混入五项。

本轮已通过原件与工程验收（2026-11-15）：补齐完整原始实验单位→来源支持的n采用→效应量/共享对照完整V。保持三个skill，旧统计引擎与描述结果不变；[分批计划](docs/superpowers/plans/2026-11-15-raw-unit-primary-adoption.md)和[实际验证记录](docs/validation/2026-11-15-raw-unit-primary-adoption.md)分别保存。

### 完整原始记录如何进入分析

附件存在完整的DOCX原始记录表、明确选定的XLSX工作表或CSV记录时，按[原始实验单位工作流](research_pipeline/raw-unit-analysis-workflow.md)检查方法中的实验单位、完整成员、组/时间/计量基准及独立性。Agent从原件制作选择和采用记录，研究者无需手写JSON。逐单位合成组件后再算样本SD，分别记录原文设计n、完整成员数、分析采用n和作者实际模型n；作者实际n未报告可继续保持未知，不要求先等作者回复。仅有行数或不同ID不足以证明独立性。

这条有限适配要求完整成员与组件；XLSX仅支持选定的完整矩形表，CSV显式声明分隔符，均不自动填缺失或公式缓存。旧描述路线继续保留。对原件支持的完整独立生物单位，衔接现有v2 ROM/MD；每个结局单独生成效应和完整共享对照V，保留同一规范对照，不拆分n。独立性未知、技术重复或统计层级不匹配不能借改标签进入主分析。AI来源判断仍标AI，验证manifest不等于自动认证科学事实。

本轮用Lozano 2021已有原件验证，结果如下；论文、指标、剂量、组数和n只在私有案例协议中，不成为通用默认：

|环节|实际结果|
|---|---|
|原件与统计|350条完整盆/株记录；48处理组和1共同对照，共49组×3生物量结局=147条汇总。与旧描述均值/SD差异均小于1e-12，没有新增原始数值。|
|n采用|方法中的逐盆准备、每盆一株及完整记录共同支持处理n=7/对照n=14；原文设计、公开成员、分析采用和作者模型实际n分列，后者未知。|
|效应与方差|144个lnRR比较有主分析采用依据；另144个MD比较用于尺度敏感性。三结局分开，共6个48×48完整V。共享对照未复制为新研究。|
|R核算|R4.6.1/metafor5.2.1实际运行；独立escalc与J diag(SD²/n) J′核验全部288效应及V，V最大绝对差小于7e-12。仅1个独立实验，无pooled估计。|
|可读交付|一个Excel，含研究主表、效应与方差、来源与采用、V索引和原始成员；完整矩阵及代码生成的可读效应图通过相对链接打开。|
|工程验证|23项新反例/正例测试；选定160项normal与-S分别通过、无跳过；既有27项实际R测试通过。135文件包与324个成品文件真正外移，禁止读原案例后重放7个原件/分析包及1次R运行。|

本机结果：`work/lozano-adoption-20261115/outputs/lozano-primary-v001/Lozano2021_研究主表与效应方差.xlsx`，不随Git分发私有论文或结果。保留风险包括无作者盆号、同株同行配对的来源解释、分配算法/盲法/根回收未报告及小n近似；对照原始浓度编码0.4与分析无塑料对照0分开显示。工程测试与AI独立复核不冒充人工金标准，原生Excel应用行为未测试。一般格式、复杂依赖和千篇正式科学处理能力仍以实际验证边界为准。

最新[跨问题真实验证](docs/validation/2026-11-14-source-discovery-loop.md)使用6篇新报告（2D/4H），覆盖干旱、微塑料与增温：交付597条数值主表记录、完整来源及1219个目标的缺项/分歧，498条待定未采用。组均值、raw描述、差值和中位数分开；这些记录不能直接当作597个可主分析效应。当前版整包移位和工作簿链接已验证，仍不宣称正式meta分析已完全无人监督或千篇规模已经验证。
