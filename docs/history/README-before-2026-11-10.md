# ecology-meta-skills

本轮新增：**主分析采用与设计方差分开审核。** H06完整植被C2016三个剂量比较，在保留随机放置重复地块、混合取芯、原文n=3及施氮单位解释的依据和风险后，可按已声明规则进入主分析数据集；仍只有一项独立试验，不生成跨研究合并结果。原作者数值新增0。D05、H02现有材料没有可验证的跨处理区组匹配，继续作明确相关性假设的敏感性分析，不以作者回复作为前提。[本轮验证](docs/validation/2026-11-09-primary-adoption-block-design.md) · [有限方差规则](skills/ecology-meta-analysis/references/design-variance.md)。

本轮116项选定检查通过（67项Python、27项实际R、22项便携包检查，无跳过），独立规格、质量复验通过；既有健康输入完整输出不变。新三表Excel保留42组来源记录、14个不同比较及18个情景；294个公式另经独立重算，98个相对来源链接有效，整包移位实际R重跑一致。便携包129文件，三个skill入口保持不变。支持两种有限区组路径：完整匹配生物区组的原始地块均值可计算均值协方差S，再由ROM/MD的J计算V=JSJ′；区组对应或相关性未知时，只允许预先声明的rho敏感性。来源SD/SE/n不随方差假设改写。已知伪重复不能靠采用声明补救，配对/重复时间、缺失区组及任意相关结构仍需另行适配。未运行远程CI或原生Excel应用。

新批次首轮已完成：**12篇候选，6篇开发、6篇在版本冻结后独立双读验收。** 共182个目标槽位：64个作者均值（58有明确数值SD/SE）、12个图估均值、4个中性图中心、12个未定作者中心、90个缺值位置。新恢复附件增加24个作者Mean/SE；候选数、数据行数均不代表独立研究数。原件与AI首稿保留，三表Excel已通过独立成品规格与质量复核，主表优先交付。[验证和本机成品](docs/validation/2026-11-09-real-batch-dependent.md) · [计划](docs/superpowers/plans/2026-11-09-real-batch-dependent.md)。

分析输入v2已加入有来源声明的同时间、同土层共享对照：显式实验/队列身份、完整抽样协方差矩阵V及转换审计。12项共享对照检查和18项旧版输入回归通过；奇异或病态V会拒绝，条件采用n仍限敏感性分析。它不推断实验独立性；本轮有限完整匹配区组扩展见顶部，其他配对或重复时间联合方差仍不支持。

共享对照的实际R路径已通过4项新集成检查、9项既有R回归及独立数值/质量复核：完整V的GLS与REML多层工作模型、按独立研究数计算的t自由度、整研究剔除、单研究不合并和分剂量森林图。该t方法不是Knapp–Hartung或CR2；本轮真实材料的采用限制见下方及验收记录。

**前一轮冻结交付的严格自动主分析采用为0；17个不同剂量比较只作明确假设下的敏感性/描述。** 后续H06三个比较的有依据采用另留新版本，旧交付不改。 D03来源n未知，条件采用5；D05来源n2但区组协方差未报；H06直接报告n3，施氮分配单位解释仍保留；H02两个小对照误差棒存在可见性分歧，另两个升温背景只作匹配敏感性。两个开发/验收探索池各2试验、5效应，自由度1，不构成稳定总体结论。D06尺度冲突不改倍数，D01与旧Ullah2019强疑同试验家族。全部敏感性情景另用冻结runner显式完成8个整研究删除子情景，剩余单研究不合并。

前一阶段完成：**从原文取数到效应量、模型和图表的首条完整流程。** 新的 `ecology-meta-analysis` 支持独立组 ROM（lnRR）/MD、明确的 SE→SD、REML＋Knapp–Hartung、共同效应与替代时点/剂量敏感性、逐研究剔除和代码生成图表。真实SOC试跑来自两项已有试验：10组原Mean/SE/n、5个候选比较，主情景2研究，三表Excel优先交付；宽区间与质量基准/区组协方差假设明确保留。165项选定本地检查、独立代码/科学成品复核及整包移位实际R重跑通过；远程CI与原生Excel应用未运行。[验证与本机成品位置](docs/validation/2026-11-09-end-to-end-meta.md)。

此前P02阶段：**原文报告与分析采用分开，不把作者回复作为前提。** P02七项土壤指标×两处理在v002主表同页另列14个条件采用N=3，保留来源生物n未知及依据、假设、风险和用途。默认敏感性；N+P资格、浓度可比性及地块内依赖满足统一协议时才可条件主分析。原20Mean/20SD不变，新作者n/统计新增0，酶n不提升。三情景行为、96项选定正常/-S、独立成品108项和整包移动验证完成；2项原有ZIP断言失败仍如实保留。见[验证与本机交付路径](docs/validation/2026-11-09-conditional-adoption.md)及[规则](research_pipeline/source-yield-workflow.md#conditional-analyst-adoption)。

面向生态学 meta 分析的 **Agent Skills 集合**：把研究问题转化为可执行的文献检索、论文取数与独立复核流程，保留每个数值的来源、统计含义和未解决问题。

主要场景是：**你已有一批论文和附件，希望 Agent 按研究目标提取数据，并安排另一名 Agent 从原件独立复核。** 也可以先使用检索 skill 整理书目，再补齐全文和附件，进入同一取数流程。

**主要交付是一张能直接检查的研究数据主表。** 有人工样表时沿用列顺序、指标和单位行；研究者确认的定义澄清另留版本。根据原文整理实际分组、Mean/SD/SE/n及背景信息，标明作者值、图形估计或原始行描述汇总，附简明缺项、差异和来源。原始行的描述性SD不自动成为已确认独立分析样本的SD，来源n未知不补；有依据的分析采用n在明确标记的同页区域另列。按篇双读、图形估读、调度与版本记录服务于这张表，内部日志不作为阅读起点。结果属于 AI 复核稿；有明确分析方案时继续调用分析 skill，派生计算与作者值分开。

[三个 skill 的分工](#三个-skill-的分工) · [整体工作流](#整体工作流) · [双-agent-取数与复核](#双-agent-取数与复核) · [图像与文本双路核对](#图像与文本双路核对) · [skill-起到什么作用](#skill-起到什么作用) · [新论文批次启动模板](#新论文批次启动模板) · [大批次与中断恢复](#大批次与中断恢复) · [当前验证与边界](#当前验证与边界)

## 三个 skill 的分工

上一轮完成：[P02原始行描述汇总恢复](docs/validation/2026-11-08-p02-raw-recovery.md)。同一批186目标原格现已生成**20个描述均值＋20个原始行样本SD**，原86列/两实际组主表已交付；作者报告统计新增0，分析n和SE仍未知。两份独立读稿、独立计算、当前producer及保存Excel逐项核对一致，150项相关测试与独立规格/质量/成品验收通过。

只扩展现有raw汇总模块：真实草种/处理锚点界定数据块，用正文实际页行/段落绑定时间，窄识别普通小数及对齐留白格式；原文件、空标签和读取器警示不改。42格原普通数字、144格安全格式识别，完整精度与来源保留。**这些SD描述原始测量行，尚不能直接当作生物重复SD用于meta分析**；24行中的三轮1–8、独立n、干鲜基准与年份仍待核。操作见[原始数据汇总指南](research_pipeline/source-yield-workflow.md)。

前一阶段完成：[统一入口、来源成套与主表交付验收](docs/validation/2026-11-08-workflow-delivery.md)。目标表会整套留空由不同观测记录拼接的可填统计，保留原候选；启动模板明确共享四ID。158项相关检查、有限兼容与3篇新论文的6份独立首读及成品复核完成，仍以研究主表为首交付。

**上述三篇首次试跑没有新增可用Mean；本轮P02恢复增量见本节顶部。** 新主表保留86列/6实际组/120目标，只有10个适用图注n=4；P03的10对中心/±身份和单位未明，另区展示。P02的390原始格已逐格核对，其中186格可对应目标，但仍受分组/时间绑定、格式和重复层级限制而未汇总。当时只改善流程与防误填，没有增加均值产出。最终XLSX回读/重算/渲染及540来源链接检查通过，完整包外移12项重放通过，native Excel未实测。

此前数据覆盖基线：[Ullah全指标覆盖与Chen酶指标双读](docs/validation/2026-11-08-coverage-enzyme.md)。四名无历史读者先各自封存，再比较来源；现有工具足够，没有新增运行时模块。新主表86列/12行，114Mean、30描述性SD、36n。相对上轮主表增加54Mean，其中36组本轮首次结构化、18组历史值首次入表；114Mean按72作者值、12图估值、30原始描述汇总分别标明，不称全部统计综合就绪。

用户已确认NO₃⁻-N/NH₄⁺-N按原文N质量保留，β-NAG按名称/底物对应且单列EC差异；v002只改9格目标表头/单位元数据并保留原模板/原作者声明。Chen24组酶中心/括号仍无适用统计身份、单位为每g SOC，酶Mean0新增；LAP季节来源冲突、PHOS类型、原始行独立性和干/鲜基准仍明确待定。154项选定检查、独立来源/成品复核通过，最终本地整合与goal关闭见[当前GOAL](GOAL.md)及本机回执。

仓库目前包含三个**并列、各自有入口的 skill**。`ecology-meta-extraction` 是负责取数的核心 skill；它与检索 skill 按任务衔接。仓库名 `ecology-meta-skills` 表示整个集合。

| Skill | 什么时候使用 | 负责什么 | 主要交付 |
|---|---|---|---|
| [ecology-literature-search](skills/ecology-literature-search/SKILL.md) | 准备检索方案、获取或导入书目、登记筛选决定 | 保存研究与检索协议；Europe PMC 有界检索；CSV/RIS 导入；重复提示、显式筛选记录和提取交接 | 检索与书目记录、原始导出/响应、筛选及待补材料记录 |
| [ecology-meta-extraction](skills/ecology-meta-extraction/SKILL.md) | 已有正文、附件或图表，需要提取与核对数据 | 按目标读取正文/表格/附件；清晰线性图取数；字段证据、独立双读、分歧判读与多篇调度 | 研究主表、简明对照/缺项、原始值和来源；后台保留作者/图形记录与版本 |
| [ecology-meta-analysis](skills/ecology-meta-analysis/SKILL.md) | 已有带来源的提取数据，需要计算和分析 | ROM/MD、单位及已知均值CI转换、有限共享对照V、R模型/敏感性和图表 | 研究主表、效应量/分析结果、森林图与敏感性图、输入和实际执行代码 |

检索 skill 记录显式提供的筛选决定，研究纳入资格仍按研究协议判断。已有本地论文可以直接使用取数 skill，无须补造 DOI、检索记录或下载历史。[完整入口导航](skills/README.md)

## Scholar Harness 能力整合方向（规划）

此前[研究对应阶段](docs/validation/2026-11-08-research-alignment.md)已完成检索召回核对、报告/研究身份和目标表工具及验收；之后本轮继续补真实数据覆盖，最新数量以顶部记录为准。此前统计综合属于规划；本轮的有限独立组分析支持见顶部及下方分析入口。

项目后续目标覆盖**研究问题 → 文献检索与筛选 → 论文/附件取数 → 独立复核与研究主表 → 效应量与统计综合 → 结果报告**。[Scholar Harness 官网](https://scholarharness.com/)介绍的从 PDF 与目标表头到复核、分析和作图的流程，作为产品方向参考；本地包中的相关方法按生态学任务适配，保持 skill 集合形态。

**当前有检索、取数和分析三个入口。** v1支持每情景每研究一个独立组ROM/MD比较；v2增加有依据的同时间、同土层共享对照和完整V。除本轮有限完整匹配区组外的配对/重复时间联合方差、任意相关效应、Hedges g、Meta回归和自动偏倚结论仍未支持。具体借鉴项和后续方法须按研究问题验收，见[能力整合提案](docs/superpowers/specs/2026-11-08-scholar-research-integration-design.md)。

## 从研究主表继续到分析

先明确一个指标、比较和兼容池。v1每情景每研究选一个比较；v2可按明确证据合用同时间、同土层共享对照的独立处理组，以完整V处理相关性，研究数不会随剂量行增加。保留其他组/时点，事先定义替代情景，不按效应方向挑选。分析输入由Agent根据主表与来源准备，用户无须手写JSON。

```text
使用本项目的检索、取数和分析 skill。
研究问题：……；正文和附件目录：……；目标表/指标：……
先独立取数与复核，交付有指标、单位、实际分组和来源的研究主表。
再判断哪些比较用于主分析、敏感性或暂不采用；记录理由和分析假设。
对支持的独立组数据计算效应量和方差，实际运行模型与敏感性分析，
交付森林图、敏感性图、简明结果和完整可复现代码。
材料不支持时保留缺项，不拼凑n、误差或独立研究。
```

技术复现使用[v1分析输入指南](skills/ecology-meta-analysis/references/analysis-input.md)或[v2单位/CI及共享对照指南](skills/ecology-meta-analysis/references/analysis-input-v2.md)。Python准备工具为标准库；t型CI还需base R计算分位数，模型需要R、metafor和jsonlite。依赖放在项目库中，使用`Rscript --vanilla`及明确的库路径。完整便携包携带三个skill和两个合成例，不携带R环境或真实论文。

首个SOC试跑使用Ullah2019与Liu2013，仅验证已有材料的完整链路：两研究生态系统、土层、施氮时长/剂量不同，SOC干鲜基准未明，区组协方差未报。主要计算显式采用独立组方差近似；另列剔除区组试验后的一研究描述结果。两研究可以运行模型，不能据此宣称充分系统检索或稳定总体结论。

## 检索、研究身份与目标表对应

你提供研究问题、已知论文或本地文件，以及希望得到的表格；Agent 准备检查配置，**无需你手写 JSON**。

- **检查已知论文是否收到**：对已有 CSV/RIS/Europe PMC 捕获包离线核对 DOI 命中、题名候选、元数据冲突和未命中，保留原检索式、实际状态、截断与失败。已知集合的命中情况不等于系统综述的总体召回率。
- **区分报告和研究**：用原文依据显式登记报告与研究的一对多/多对一关系；可能关系和未分配继续保留。同 DOI 不自动合并为实验，不同季节也不自动变成独立研究。
- **按目标表逐格对应**：核对研究/比较/组别/时间、汇总层级、指标、统计键和单位。SE 不填 SD，TDN 不填 DON，边际不填联合组。允许有理由的单位等价写法声明，不自动换算；目标单位未定时保留列和空格。分析 n 显示为 n，同时保留实际计数单位和范围。

结果先看研究主表，再看简明缺项和来源。新工具生成有序 CSV/JSON 与可重放来源包，Excel 由 Agent 沿用现有表格交付流程整理；它不是任意模板一键生成器，也不替代原文语义核对。已有本地材料可直接从目标表对应开始。[检索/身份操作](skills/ecology-literature-search/references/search-audit.md) · [目标表操作（完整包）](research_pipeline/target-table-workflow.md)

**此前对应工具的对照试跑（保留历史基线）**：Chen 2019与Ullah 2019主表60Mean/12n、SD空，新增提取Mean0；177项选定检查与独立复审通过，非准确率基准。历史60条有界记录未收到这两篇，另行DOI查找确认2篇，不代表主题召回提高。[当时结果](docs/validation/2026-11-08-research-alignment.md)。本轮补全覆盖后的114Mean见顶部最新验证，两轮数量不混用。

可直接复制给 Agent：

```text
使用本项目的检索和取数 skill。研究问题是：……
原文与附件目录：……；目标 Excel/空白表头：……
已知应检到的论文（可选，DOI或题名）：……
已有检索导出/原始捕获包（可选）：……
先核验报告与研究的对应，再按实际指标、单位、组别和时间整理主表。
标出未命中、可能属于同研究、单位未定、不可比和未能对应的单元格，
保留原值和来源。主表优先交付；不要计算效应量，不要为了填满而猜值。
```

## 整体工作流

```mermaid
flowchart TB
    Q["研究问题与提取目标<br/>纳入与排除标准"] --> D{"需要检索<br/>或登记书目？"}
    D -->|需要| S["ecology-literature-search<br/>检索协议、书目<br/>与筛选决定登记"]
    S --> F["收集正文与附件<br/>权限不足或材料缺失<br/>由用户补充"]
    D -->|本地材料直接取数| L["只读清点本地目录<br/>核验正文与附件关系"]
    F --> L
    L --> E["ecology-meta-extraction<br/>读取正文、表格<br/>图形与附件"]
    E --> O["研究数据主表<br/>指标、单位与实际分组<br/>附简明缺项、差异和原值来源"]
    O --> I["ecology-meta-analysis<br/>分析输入、用途与设计检查"]
    I --> A["ROM/MD、抽样方差与共享对照V<br/>适配设计的R模型、敏感性和代码图表"]
    classDef default fill:#f8fafc,stroke:#94a3b8,color:#0f172a;
    classDef skill fill:#eef2ff,stroke:#6366f1,color:#1e1b4b;
    class S,E,I skill;
```

三个 skill 可以按阶段衔接，也可以单独使用。书目记录不代表已获得全文；付费正文、缺失附件和无法读取的结构会保留为待补或未读范围，不据此推断论文应被排除。

已有本地正文与附件时，完整流程如下。人工审查可以随后进行，无需先完成手工录数才能启动。

| 步骤 | Agent 执行什么 | 阶段结果 |
|---|---|---|
| 1. 明确研究范围和成品 | 按研究问题或样表确定指标定义、目标单位、统计量、处理/汇总层级和时间/土层；未定选择单独记录 | 本批次提取协议、字段说明和主表结构 |
| 2. 清点并配对材料 | 从实际内容核验论文身份、正文与附件关系，登记重复线索、缺失和不可读材料 | 论文清单、材料对应关系与待补材料 |
| 3. 按篇独立双读 | 提取者与复核者分别读取相同原件，各自封存首稿后才交换结果 | 两份独立读数、来源记录与封存版本 |
| 4. 保存各类取数结果 | 读取正文、表格、附件；在支持范围内独立图形估读；明确区分作者统计、原始数据、派生汇总和图形估值 | 带页/表/图/单元格位置的分类数据 |
| 5. 比较覆盖与内容 | 检查漏组、漏变量、数值、单位、SD/SE/CI、样本量与引文归属 | 一致、单方缺项、共同未知和来源冲突清单 |
| 6. 回查来源处理分歧 | 按需安排来源判读，保留备选、选择理由和证据；无依据的选择继续待定 | 新选择版本与未解决问题，双方首稿不覆盖 |
| 7. 整理主表并核对 | 将可对应的数据按项目表格展示；检查指标、单位、分组层级、统计量和来源，明确缺项及不可比项 | 研究主表优先的 Excel，附简明对照、原值和来源；详细记录保留在后台 |
| 8. 准备分析采用 | 根据统一协议分主分析、敏感性和不采用；保留原值、单位/CI转换、分析n和假设；有依据才建立共享对照V | 带来源的效应量/抽样方差与V；未知独立性不自动补零 |
| 9. 实际运行和交付 | 用适用的R模型、替代情景和整研究删除核验；区分研究数与效应数，单研究不拟合总体合并 | 分析页、代码图表与可复现包；不支持的设计和科学判断明确保留 |

每条作者统计按组别 × 指标 × 时间点记录，保留原单位与范围。`design_n`、`sampled_n`、`analysed_n` 分开；图形身份未知不改成作者均值，不可见端点不补造。双 Agent 一致仍属于 AI 复核结果，不自动成为人工确认或统计分析就绪的数据。

## 双 Agent 取数与复核

每篇论文分别建立读取范围、输入副本和输出目录。提取者与复核者都从原件开始，**双方首稿封存后才比较**；复核者不会先拿到提取者的答案。

```mermaid
flowchart TB
    P["本篇原件<br/>已冻结的提取范围"] --> C["主 Agent 准备本篇任务"]
    C --> E["提取 Agent<br/>独立读取本篇原件"]
    C --> R["复核 Agent<br/>独立读取相同原件"]
    E --> ES["封存提取首稿"]
    R --> RS["封存复核首稿"]
    ES --> X["双方封存后比较<br/>目标覆盖、数值与统计语义"]
    RS --> X
    X --> D{"存在需要<br/>来源判读的差异？"}
    D -->|有| J["按需安排来源判读<br/>回查原文<br/>选择备选或保留待定"]
    D -->|一致或共同未知| V["另存 AI 复核视图<br/>保留来源与未知项<br/>保留两份首稿"]
    J --> V
    classDef default fill:#f8fafc,stroke:#94a3b8,color:#0f172a;
    classDef reader fill:#ecfdf5,stroke:#059669,color:#064e3b;
    class E,R reader;
```

来源判读者会看到已封存的备选，属于辅助判读；没有证据支持的选择继续待定。共同未知的样本量、统计身份和遮挡端点不靠反复调用 Agent 填全。人工复核可以随后进行，无需作为启动 AI 双读的前置条件。

**多篇论文共享一套全局并发额度。** 主 Agent 根据宿主可用名额、资源和调用预算派发任务；角色分工不代表固定启动几个 Agent。预留、运行中和派发状态未知的任务均占额度，已验收阶段可在重启后继续沿用。只有宿主支持实际子任务派发时才称为多 Agent 执行；能力不足时明确说明串行或辅助读取方式。[多论文调度指南](skills/ecology-meta-extraction/references/adaptive-batch.md) · [单篇双读指南](skills/ecology-meta-extraction/references/dual-agent-review.md)

### 图像与文本双路核对

正文或附件中的图形可以先建立同源证据包，再并行检查图像和文本。两条路线可以由既有独立提取/复核任务分别执行，不要求每篇固定再增加两名 Agent。

```mermaid
flowchart TB
    S["同一正文与附件<br/>冻结来源和读取范围"] --> V["图像路线<br/>可得内嵌对象、完整页渲染<br/>图例、面板与可见标记"]
    S --> T["文本路线<br/>图注、正文引用与方法<br/>物理页或段落/单元格锚点"]
    V --> C["首稿封存后核对<br/>图形覆盖、组别顺序<br/>指标、单位、中心及误差身份"]
    T --> C
    C --> R["回查来源并保留分歧/未知<br/>有依据后继续现有几何取数与双读交付"]
```

- **PDF 正文与附件**：提取可得栅格对象，保留物理页、对象号、完整页渲染和带边界的文本。JPEG/JP2原编码、解码导出的位图与页面渲染分别标注；对象可能只是标志、蒙版或图的一部分，不能都称为出版方原图。矢量图依靠完整页保留。
- **DOCX 附件**：保留实际媒体字节、内部关系以及正文段落/表格/单元格位置；不编造 Word 页码，不获取外链图像。旧 DOC 沿用已有恢复流程，明确记录转换后的派生输入和原件关系。
- **语义对应**：Agent 根据图注、图例与方法提交有精确文本跨度或已解码图像区域的声明；工具比较双方发现的面板、组别顺序、指标、单位、中心及误差身份。单方发现、共同未知和冲突分别保留，位置相近不自动认定对应。

在完整仓库或便携包根目录可准备材料：

```bash
python3 -B -m research_pipeline.figure_sources prepare /absolute/inputs/article.pdf \
  --pages 3,4,5 --dpi 200 --out /absolute/results/new-source-package
python3 -B -m research_pipeline.figure_sources prepare /absolute/inputs/supplement.docx \
  --out /absolute/results/new-supplement-package
python3 -B -m research_pipeline.figure_sources validate /absolute/results/new-source-package/manifest.json
```

Agent 按[双路图形指南](research_pipeline/figure-context-workflow.md)填写并封存来源限定的读数，再用 `figure_context` 比较，输出独立 JSON、CSV 和 Markdown 报告；研究者无需手工准备这些内部文件。该报告辅助后续图形取数，不会仅因抽出了图像就自动增加作者统计行或改写统一 Excel。

PDF 准备使用实际安装的 Poppler；本来源包工具无需 Pillow，视觉语义证据的实际图像解码校验与后续几何取数需要 Pillow。首版不含 OCR 或 XLSX/PPTX 内嵌图专项提取。无内嵌图不等于无图，无文本可能需要视觉回查；PDF 非法 XML 控制字符在原始提取文件中保留，解析文本显式标为替换字符并登记所在页，不能据此猜测数值。两路一致不代表科学金标准，未解决身份和端点继续未知。读者说明随交付保留来源内部矛盾；现有字段比较不会自动把自由文本说明转成冲突行。图像区域的结构合法也不保证完整覆盖标签，应同时回看整页。

## Skill 起到什么作用

**Skill 把研究流程中的长期规则变成 Agent 每次执行时可读取的操作规范。** 它告诉 Agent 如何选择流程、组织数据、保留证据、处理未知和安排复核，并指向对应工具。Skill、执行任务的 Agent 与 Python 工具各有分工。

```mermaid
flowchart LR
    S["Skill<br/>任务路由、数据契约<br/>来源与复核规则"] -.->|指导执行| A["Agent / Subagent<br/>阅读原文、识图<br/>判断统计语义"]
    A --> R["有来源的结构化读数<br/>或独立图形取点"]
    R --> T["Python 工具<br/>结构校验、坐标换算<br/>封存与版本保存"]
    S -.->|规定交付格式与边界| T
    T --> O["可追溯交付<br/>数据表、证据<br/>分歧与历史版本"]
    classDef default fill:#f8fafc,stroke:#94a3b8,color:#0f172a;
    classDef skill fill:#eef2ff,stroke:#6366f1,color:#1e1b4b;
    class S skill;
```

| 组成 | 关键作用 |
|---|---|
| 研究者与本次任务 | 提供研究目标、纳排范围、待提字段和资源设置，决定研究中的科学取舍 |
| Skill | 固定来源追溯、统计字段、未知值、首稿封存和复核规则；按任务加载相关指南 |
| Agent / Subagent | 使用实际可用的阅读、视觉与文件工具执行任务；独立提取、复核或来源判读 |
| Python 工具 | 校验结构与来源引用，执行坐标换算，保存状态、比较和版本；不替代科学语义判断 |

例如，skill 要求把 `design_n`、`sampled_n` 和 `analysed_n` 分开记录，避免把采样数量直接当成分析样本量；图中中心身份不明时，可以保留坐标估值，但不会因此生成“作者均值”。作者报告值与图形估值始终分开。

## 快速开始

保留整个仓库布局，或使用[完整便携包说明](#完整便携包说明)。可以直接让 Agent 阅读仓库中的 `SKILL.md` 及其按需引用文件；自动发现与安装方式取决于所用客户端。单独复制一个 skill 目录不包含全部跨目录工具。

### 材料准备

你只需提供研究目标和实际材料，不必手工准备内部 JSON、哈希或调度文件；这些由 Agent 按 skill 组织。

开工先用简短说明确认本轮研究问题、实际材料、主表行含义、目标指标/单位及完成标准。论文、实验、组别/汇总层级、时间/土层和统计身份分别核对；共同地点等背景只分配给明确适用的观测，不默认继承到全部处理组。已有记录完整时直接沿用，不重复增加步骤。

1. **正文与附件目录**：建议每篇一个子文件夹，正文与附件放在一起，保留原文件名。材料已经混放也可先清点；文件名只是线索，归属仍要核对内容。
2. **研究范围、字段与样表**：给出研究问题、纳排标准、目标变量及处理组、时间点、土层等要求；有人工样表可一并提供。先把空表头、单位和字段定义交给源文读者，历史数值和公式留到首稿封存后比较。没有样表时，按研究问题组织简洁主表，不固定套用其他项目的20项指标或86列。
3. **输出目录与批次**：提供位于原始材料目录之外的新输出路径。建议先试跑 10 篇，检查字段与交付是否符合研究需要，再扩展到整批。

历史 Excel、人工答案和旧取数结果请单独保存，双方首稿封存后再提供用于比较；不要混入独立读者的输入目录。缺失正文或附件可以随后补充，当前未读取的范围会保留说明。

### 新论文批次启动模板

在完整仓库或便携包根目录向 Agent 发送下面的请求，把方括号替换为你的内容。若从其他目录启动，同时提供仓库或便携包的完整路径。实际 skill 入口见 [ecology-meta-extraction](skills/ecology-meta-extraction/SKILL.md)。

```text
请阅读本仓库中的 skills/ecology-meta-extraction/SKILL.md，
按现有 skill 处理这批本地论文与附件，本次不开发新功能。

研究问题：[填写研究问题]
纳入与排除范围：[填写；尚未确定的部分标为待定]
正文与附件目录：[填写完整路径；不混入旧答案或历史校对表]
输出目录：[填写原始材料目录之外的新完整路径]
首批论文：[提供明确清单；未指定时请清点后记录前10篇的具体名单]
参考样表：[可选，填写完整路径；只取列、单位和字段定义给首读者]

先按研究问题和样表组织可直接查看的主表，保留原列顺序与单位行。
明确原文指标、单位分母、实际分组/汇总层级和统计量身份；
不把边际组填成联合组，不按样表标签推定Mean/SD/n，不强行换算未知单位。
作者统计、图估和原始描述汇总分别标明，同组中心/误差/n保持来源成套。
最终先交研究主表，附简明对照/缺项和原值来源；内部JSON与审计表留作追查。

目标变量：[填写变量名称，以及组别、时间点、土层等范围]
同时提取：处理与对照、原单位、均值/中位数、SD/SE/CI及其身份，
design_n、sampled_n、analysed_n，并保留计数单位、适用范围和来源。

先清点全部材料，从内容核验论文身份与正文/附件关系，
列出缺失和不可读范围，明确首批每篇的完整目标与实际组/时间范围后试跑。
由控制器统一study_id、comparison_id、group_id、timepoint_id，双方使用相同编码；
comparison_id放在任务简表，不向五键coverage擅加字段。
按篇安排全新上下文的独立提取和独立复核，各自从原件读取；
双方首稿封存后再比较，检查漏项、数值和统计语义。
分歧回查原件，保留双方备选与选择依据；没有证据的继续未知或待定。

根据宿主实际可用名额、资源与调用预算动态并行，保存进度以便恢复。
核验实际阅读、图形处理和Excel生成依赖；缺少能力时明确说明。
如不能实际派发独立子任务，请如实标记串行或辅助复核方式。

最终先交研究主表Excel，附简明对照/缺项和原值来源；
后台保留结构化JSON、双方首稿、图形估值、分歧及选择理由。
保存后回读、重算并渲染主表，核验完整来源包与链接，汇报指标/单位/分组是否对齐、
实际整理了哪些目标值、哪些不可比或未知、哪些材料未读。
首批完成后先交付结果和限制，待我确认范围后再扩到剩余论文。
原始材料保持不变，不计算效应量，不标记为人工确认或分析就绪。
```

例如，研究问题可以是“氮添加对草地土壤微生物量碳的影响”，范围可以限定为野外操纵实验、排除室内培养与盆栽。字段应按自己的研究问题调整，不要求所有论文都具有全部统计量。

### 大批次与中断恢复

几百篇论文沿用同一流程，由主 Agent 维护按篇队列与阶段记录。提取、复核和来源判读共享实际可用的并发额度，不固定为三个 subagent，也不会把整批原文发给每位读者。每位读者只取得本篇材料、研究目标和自己的输出位置。

中断后先核对已记录任务是否仍在运行，再沿用已验收阶段；超时不等于任务已停止。科学未知与缺少材料单独保留，不能靠反复调用直到一致来完成。本项目已做 10 篇真实限定双读和 500 篇合成调度验证，后者不代表 500 篇真实论文的准确率或耗时。

首批范围确认后，可复制下面的继续处理模板。源文件或研究协议有变化时，应建立明确的新版本。

```text
请继续使用 ecology-meta-extraction 处理这批论文，不开发新功能。
已有项目/运行记录：[填写完整路径]
本次范围：[填写剩余论文名单、数量或分批要求]
本次资源或调用预算：[填写；未指定时先报告实际可用额度]
研究协议和源文件：[确认沿用原版本；如有变化，请明确列出]

先读取已有进度、核对真实任务状态，沿用已验收阶段，避免重复派发。
按原独立双读与来源判读规则继续；保留原件、首稿和历史版本。
结束或达到预算时汇报完成、未完成、缺材料和科学未知的论文。
全部完成后统一导出并校验Excel；如果只交付部分，明确选择已完成
论文的封存版本导出，列明范围，不将未完成的整批表述为完成。
```

### 先检索或整理书目

```text
请阅读 skills/ecology-literature-search/SKILL.md。
研究主题：氮添加与草地土壤微生物量碳。
先整理研究与检索协议；在已确定的范围内使用 Europe PMC，
或登记我提供的 CSV/RIS 导出，保留原样检索式和原始记录。
说明实际取得的记录、覆盖限制和待补全文/附件。
后续登记我提供的筛选决定，将已选定且有本地文件的报告交接给取数流程。
```

在线通道目前包括 Europe PMC；其他平台可通过支持的 CSV/RIS 导出登记。检索覆盖、科学纳入和全文供给分别记录。

### 交付内容

**作者不回复时仍可完成判断与交付。** 原文的重复数、计数单位/范围、设计n及未知生物分析n保留；公开材料支持可辩护解释时，控制器可在同一主表另列“研究者有条件采用n”，同时写明适用组/指标/时点/队列、执行者/版本、依据、同单位同队列假设、风险与用途。默认敏感性；统一协议允许并正确处理依赖、报告敏感性结果时可条件主分析。明确技术重复不得套用此路径；原文明报的生物n照常使用。采用数不写进来源V1/raw/strict target的n，不自动SE或接受标记。见[条件采用规则](research_pipeline/source-yield-workflow.md#conditional-analyst-adoption)。

先打开研究主表。通常同一 Excel 再附“对照说明”和“原文数值”，页数与名称按项目需要决定。表格保留数值类型，列出指标、单位、实际组别/汇总层级和时间/土层；作者统计、明确标注的图估值与有条件的原始行描述汇总可共同展示，后台记录继续分开；原始行的描述性SD不自动代表独立分析样本的SD。未知项保持空白并说明原因，不能仅为填满样表改写指标、单位、统计量或分组。

| 交付 | 查看什么 |
|---|---|
| 研究主表 | 按目标或样表整理的指标、单位、实际分组、数值和背景；样表的列名不能代替原文定义 |
| 简明对照和缺项 | 与人工表可比的字段、不能对应的组别/分母、未报告/未读取/未确定的内容及原因 |
| 原值与来源 | 作者值、图估值及精度、已采用的单位换算或编码、页/表/图/单元格和来源链接 |
| 后台证据与版本 | 两份独立首稿、保留的备选、完整引文和审计记录，按需追查 |

**单位和分组对齐有科学边界。** 保留原值/原单位和目标值/换算依据；只有同一指标、分母及采样基准上有依据的换算才采用。按SOC归一化的酶活性不能直接改成每克土；总溶解氮不能仅因样表列名而变成溶解性有机氮；边际组不能复制成岩性×土地利用联合组。已知设计/采样n仍展示，分析n未知时不据此补SD。详情见[主表交付规则](skills/ecology-meta-extraction/references/real-paper-review.md#3-deliver-a-research-table-before-audit-views)。

报告重点是实际整理了哪些目标值、单位/指标/分组是否正确、哪些不可比及还需多少后续处理。覆盖槽位、分歧条目和文件数量不等于可用观测数。

**交付前再核对一组数据是否成套。** 同一组/指标/时间的中心值、误差和分析n应适用于相同样本与处理，不能用作者Mean、另一来源原始SD及图中的n拼成一组；有来源支持的“表中均值＋方法n”可以共同记录。保留作者统计、图估和原始描述汇总的整套备选，按适用范围与证据选择，不规定普遍的表格优先顺序。目标表工具会将同一显示行/指标中来自不同观测ID的可填统计整套留空，给出`statistic_set_mismatch`及原候选；同一ID仍需来源语义复核。

验收时对照完整目标字典检查漏项，区分未读、材料受限、已读未报告、语义未定和范围外。保存后重新打开Excel，检查数字/空格/单位行、实际分组和公式，重算、渲染并核验来源链接；完整图形/原始汇总包随目录移动后再校验。报告“可描述比较”“待定候选”或“缺少分析条件”的用途限制。详细步骤统一维护在[主表交付验收](skills/ecology-meta-extraction/references/real-paper-review.md#source-sets-and-delivery-acceptance)。

需要物化共享背景时，Agent可用现有入口 `extraction.py apply-shared INPUT ASSIGNMENTS --out NEW_FILE`，显式指定观测、研究、组别和时点。它只创建新稿：已知值冲突、未解值、重复或身份不符会拒绝；相同值保留原证据，改变的观察恢复为未审状态。统计量、样本量和核心指标/分组身份不能批量填充。分配表由Agent准备，研究者仍先看主表；结构检查不替代引文适用性判断。[具体规则](skills/ecology-meta-extraction/references/real-paper-review.md#shared-descriptions-with-explicit-targets)。

来源链接指向同包原件或保留证据。**移动或分享时请保留整个输出目录**；单独发送 XLSX 无法携带外部来源文件。主表是派生展示，不能覆盖封存首稿或把图估值改成作者报告值；AI复核不自动赋予 `human_reviewed` 或 `analysis_ready`。

<details>
<summary>按需生成八工作表工程证据视图</summary>

现有 `research_pipeline.excel_export` 仍生成总览、作者统计、图形估值、未知与缺失、分歧记录、逐字段原稿、原文证据和来源索引。它不自动映射样表，也不能单独替代研究主表；Agent使用宿主表格工具据保留记录组织项目主表。本次没有新增通用模板导出器。

已完成的自适应项目可在仓库根目录执行：

```bash
python3 -B -m research_pipeline.excel_export export \
  --project /absolute/completed-project --out /absolute/new-excel-delivery \
  --node /absolute/node --modules /absolute/node_modules --previews
python3 -B -m research_pipeline.excel_export validate /absolute/new-excel-delivery
```

生成 `results.xlsx`、`projection.json`、`manifest.json`、`evidence/`、`sources/` 和可选预览。也可用多个 `--selection PAPER_ID=/absolute/selection/manifest.json` 明确选择已封存版本。未完成项目会报错，避免静默漏掉论文；已封存版本内的待定记录仍保留。Excel 为导出视图，直接编辑工作簿不等同于完成复核闭环，校验会拒绝与证据不一致的修改。

生成 XLSX 需要宿主实际提供 Node 与 `@oai/artifact-tool`，通过上面的两个路径显式指定；便携包不内置、不自动安装该运行时。缺少依赖时会明确失败。校验不需要 Node；含图形的证据沿用 Pillow 依赖。详见[统一 Excel 交付规范](skills/ecology-meta-extraction/references/dual-agent-review.md#unified-excel-delivery)。

</details>

## 当前验证与边界

以下保留历史验证，不代表当前最新批次。此前[有范围的数据整理与图形取数改进](docs/validation/2026-11-08-scoped-group-extraction.md)：任务/数据对应规则、共享描述显式分组和现有窄柱取点改进已完成，210项聚焦检查及独立代码/成品审查通过。窄柱建议只在宽支撑不足、内侧两臂一致且不与已有边缘冲突时启用，仍需原页复核。没有新增运行时模块、schema家族、依赖或统计功能。

**Chen et al. 2019 的正文和附件已由两名新读者独立重读、封存后比较。** 新主表仍为原人工结构86列、6个实际边际组、48个目标Mean，和上一版逐项相同，新增可用Mean为0。共享背景实测仅改变指定6条观察，另外280条不变，错组/冲突/批量SD均被拒绝。3个图形标记的3px分歧经原页判读，仍不补未知统计身份或隐藏端点。上版40条联合理化记录填为9的分析n本轮保留未知，采样9点仍明确记录；48个边际主表的n原本就未知。酶分母、TDN/DON及人工表8联合组的来源问题继续保留。主表优先交付的上一轮记录见[人工表结构验证](docs/validation/2026-11-08-table-first-delivery.md)。

以下是历史阶段的主表与工具验证，不把历史行数当作本轮新提取成果：

| 验证 | 实际结果 | 能说明什么 |
|---|---|---|
| 历史共享/图形及Chen验证 | 210项聚焦测试通过；实际6条共享背景/280条不变、3负例拒绝；新双读54对正文及24对附件数值一致；主表48Mean不变 | 增强约束和局部取点，没有新增可用Mean；图形/计数差异保留并回源判读，不声称科学金标准 |
| 上一轮 Chen 人工表结构复现 | 两名新读者从原文独立封存；54 对正文 Mean/SE 逐项相同，其中 48 个目标 Mean 进入主表，6 个 TDN 独立保留；24 个附件中心值和 16 个图形柱顶身份未明，保留原值；172 个模板表头/单位格、96 个原生来源链接核对通过 | 此案例能按目标表交付并保留单位/分组/统计差异；不是 94 个可用 Mean，也不证明所有论文或重复批次的准确率 |
| 上一轮主表指令/兼容回归 | 31 项有限兼容、17 项完整包、13 项交付、30 项双读、17 项 Excel 检查通过；新旧指令行为探针保留 | 共 108 项聚焦工程检查；版本登记保持旧封存结果可回读，不等于全量测试或科学金标准 |
| 10 篇真实论文的限定范围双读 | 36 个目标组合均有两份记录；29 对作者均值一致；另保留 7 个图形中心估值，其中 3 个身份未知；16 条分析 n 未知 | 取数、复核、分歧处理和版本保留已在真实材料中运行；未建立人工金标准准确率 |
| 500 篇显式合成调度 | 1,000 个 E/R 加 20 个判读任务，全部完成；模拟峰值 16，耗时 32.53 分钟；0 真实模型调用 | 验证持久队列、额度与数据校验流程；不代表 500 篇真实 PDF 的吞吐或准确率 |
| 10 篇统一 Excel 导出 | 36 行作者统计、7 行图形估值、225 行未知/缺失说明；43 个原始差异记录展开为 528 行字段/标记差异；2,232 行逐字段稿、3,080 行证据、10 个来源 | 完整保留现有记录并检查原生单元格与链接；这些行数不是新增可用观测或错误数量 |
| 双路来源获取 | 9 份 PDF/DOCX 材料、98 个页面渲染、51 个内嵌候选对象、2,668 个文本块；非法控制字符 3 处显式标记；A01/A02 旧 6 图包回放不变 | 原编码、解码图、页面渲染及派生 DOC 输入分开；对象数不等于完整图数或新增统计量 |
| 前两篇真实双路迭代 | 21 个正文面板双方发现，另保留 8 个仅有补图图注的发现；视觉/文本读者分别新增 5 / 8 个图像支持的语义字段 | 这些论文用于发现格式与匹配问题，最终结果是回归证据；分歧与未知继续保留 |
| 另篇终验 | 冻结语义实现后另选一篇，双方均发现 5 图 / 9 面板；45 个字段比较中 13 一致、5 字面冲突、2 单方未知、25 共同未知 | 图注/轴标矛盾及 2 个裁剪过窄的证据区仍在说明中；不作为科学准确率 |
| 上一轮双路工程与交付检查 | 16 来源、18 上下文、6 有限兼容、17 完整包检查通过；既有 21 几何、20 旧附件、30 双读回归通过；完整包 109 载荷 / 110 文件 | 旧 10 篇 Excel 与整包异地回放通过；广兼容矩阵父版本的 2 项已知失败仍单列 |

[双路图形验收与限制](docs/validation/2026-11-08-figure-context.md) · [Excel 验收与限制](docs/validation/2026-11-08-unified-excel-export.md) · [自适应双读验收](docs/validation/2026-11-07-adaptive-dual-agent-scheduler.md) · [开发日志](docs/development-log.md) · [开发目标](GOAL.md) · [路线图](docs/roadmap.md)

当前适合先在明确研究范围内做真实批次应用。复杂表格、不可读附件、非线性/断轴/旋转图和未能消解的重叠仍需单独处理；不猜测隐藏端点、误差身份或独立实验单位。纯命名差异可能增加来源判读次数，大队列文件事件与校验也存在实测开销。 自适应协调器目前使用本地 POSIX 锁；Windows、网络文件系统持久性及远程 CI 未验收。

## 完整便携包说明

完整仓库包含三个 skill 和配套工具；可以构建保持相对布局的便携包：

```bash
python3 -B tools/build_skill_bundle.py --out /absolute/new-portable-bundle
```

保留整包及其 `PORTABLE.md`。Python 3.9+ 用于记录、校验和调度；图像操作需要可选 Pillow，PDF 阅读/渲染需要实际安装的 Poppler 工具；Excel 生成另需上述宿主 Node/artifact-tool 运行时。宿主 Agent 提供模型、视觉和子任务能力，Python 调度器不调用模型 SDK。本仓库不自动安装全局 skill、模型或修改 Agent 配置。

## 历史开发与详细操作记录

下面折叠保留历次开发结果、验证口径和命令示例。涉及“当前”“待开发”或包文件数量时，请按对应阶段理解；最新能力与入口以上方介绍和最新验收为准。

<details>
<summary>展开历次开发记录与详细操作说明</summary>

> 2026-11-07 [双 Agent 提取与独立复核](docs/validation/2026-11-07-dual-agent-review.md) 完成。默认从同一原件独立读取、首稿先封存，再比较覆盖与读数；无需等待人工审查，AI 状态与人工确认分开。

已按[多论文自适应双读编排设计](docs/superpowers/specs/2026-11-07-adaptive-dual-agent-scheduler-design.md)与[分批计划](docs/superpowers/plans/2026-11-07-adaptive-dual-agent-scheduler.md)完成S0–S3工程与分开验证。S0按篇任务和S1动态派发已提交；S2恢复/预算及三个独立审查发现的崩溃/失败状态边界已修复，66项自适应和33项既有双读回归通过，独立复审通过。S3新指令与完整包15项检查通过；10篇真实限定双读和整包异地离线回放已完成（36目标行、29对作者均值一致、7图形中心估值，16条分析n仍未知）；500篇合成/1020阶段任务全部完成，模拟峰值16、耗时32.53分钟、0真实模型调用。[当前实测记录](docs/validation/2026-11-07-adaptive-dual-agent-scheduler.md)。当前skill已取消通用固定3规则，实际并发仍受宿主额度约束。 已完成本地整合和根目录CLI复验；未推送。

默认入口已接入[双读工作流](skills/ecology-meta-extraction/references/dual-agent-review.md)，并区分控制者与单个取数 worker。小型合成任务中，两名新上下文读者分别封存后再比较，26 项字段一致；该试跑只验证行为，不代表真实论文准确率。

新增 `research_pipeline.dual_agent_review`：冻结原件和目标、封存两份 typed 读数、比较遗漏及字段/图形差异，再按来源支持的选择输出独立 AI 复核视图。未知字段与未决分歧不自动通过。上一批完整包为100载荷/101文件，168项普通模式聚焦检查和36项无site选定检查、独立规格/质量复审通过。当前自适应版本交付包为104载荷/105文件；10篇真实双读和500篇显式合成调度均完成，分别报告，不等同500篇真实PDF准确率。

三篇新论文限定试跑：12个目标组合无整行漏项，8个作者数值相同，20个共同可见标记最大差1px。来源判读后12条正文选复核稿、8个图形组保留提取稿；分析n未知8条、不可见下端4个仍空。8条统计字段命名差异得到统一；首轮误报的4项可选字段另版纠正。AI选择版本可移位回放，本机可读结果在 `work/dual-agent-20261107/delivery/`。这些是本组一致性与流程结果，不是人工金标准准确率。

上一阶段[真实粗选对照与逐点复核](docs/validation/2026-11-07-figure-review-loop.md)已完成。A01/A02 回归结果一致；另用两篇新论文的四个原图面板实测。

逐点复核已接入[完整便携包](skills/README.md)和[使用指南](research_pipeline/figure-geometry-workflow.md)。可在 Excel 或 CSV 逐点选择采用、保留或待定；导出带来源和决策的可回放新版本。42 点的实际 Excel 已验证回读和移位重放，空表不会导出。原图包、未决定点及统计身份保留。

新面板的 42 个原页粗选点均在独立 AI 参照 2 px 内。程序提出 3 项建议，1 项更接近、2 项略偏离；逐点盲审后采用 1 项。实测没有证明批量采用能提高精度，或减少人工耗时。实际人工决定仍待填写；125 项聚焦测试通过。

## 上一阶段：粗选点的局部精定位建议

新增可选的[选点辅助](research_pipeline/figure-geometry-workflow.md)：Agent 先粗选可见条顶或端帽，程序沿数值轴检查两侧笔画，另存候选坐标、理由和叠加图。小于1px的调整不提示；遮挡、冲突、低对比或不支持的标记保留原状。建议经核对后可用于新配方，原结果和统计身份不变。

在A01/A02六个已核对的原图包上，以每个可见点的±4px固定扰动做90次试验：80次回到独立参考点的2px内，10次保留粗选待核；A01为44/54，A02为36/36。45个原选点均保持在容差内。86项图形、旧版和完整包/入口测试通过。[验证与边界](docs/validation/2026-11-07-figure-pick-assist.md)。

## 上一阶段：横向图、未知身份中心和误差端点取数完成

2026-11-07，按[分批计划](docs/superpowers/plans/2026-11-07-figure-geometry.md)新增[图形取数工作流](research_pipeline/figure-geometry-workflow.md)。线性横/纵轴均可校准；中心身份未知时保留柱顶/点位估计而不生成均值；上下端点分别保留，可见侧按原文误差身份报告。支持可移动的原件、裁剪、叠加图、CSV和数值回放，完整包96载荷/97文件。旧提取运行时和作者值不变。

**A01/A02原图复测：** A01新增6个目标横向中心与2个相关PHOS中心；6个目标组合已有原始表候选，不新增独立观测。A02新增6个MBC几何中心及12个可见端点和对应SE距离，单位mg/g SOM，均值仍空。A01旧竖图6个均值、10个端点复测；2个遮挡端点仍空。另有1个相关横向95% CI示例，未换算SE或计算新效应。[实测报告](docs/validation/2026-11-07-figure-geometry.md)

独立AI复测45个可见标记，最大差1px；全部六图包通过回放。**全量1207项通过、0跳过**（4个互不重复分片）；独立规格和质量审查通过。498个原件/旧产物及旧技能文件逐字节核验。实际数值、对照CSV及叠加图见本机`work/figure-yield-20261107/delivery/`。本次仍是读者选点，中心身份、单位与纳入需研究者确认；不推送。

## 上一阶段：A01/A02取数增强及原文重跑完成

2026-11-07，按[本轮计划](docs/superpowers/plans/2026-11-07-a01-a02-yield.md)分批实现原始XLSX取数/派生汇总和旧DOC可视内容恢复，再由两个全新上下文从各自原文/附件重跑，封存后独立来源复核。**最终1186项普通测试全部通过，1021.631秒；仅本地提交，不push。** 详见[结果与限制](docs/validation/2026-11-07-source-yield-a01-a02.md)。

| 论文 | 实际取数结果 | 相对旧稿的目标数值增量 |
|---|---|---|
| A01 | 144个目标原始cell→36组派生mean/sampleSD；另24个PHOS相关cell→6组 | **18组BG/NAG/LAP为新增数值组合**；另18组与已有SOC/TN作者值和MBC图估读重叠 |
| A02 | 四份DOC可视表图恢复，三幅WMF/EMF缓存图可读 | **0组新增目标数值**；未把F/P、PLFA/PCA/RDA冒充目标均值 |

两篇原16对作者mean/SE保持；A01六MBC图均值重取，两个遮挡下端仍空。A02旧六个图mean标签因原文未明示中心身份而撤回，保留SE/n与未知中心；请求覆盖由34行补至48行，不算新增测定。A01同值MBC副本24cells排除。**派生统计不是新增作者汇总或独立实验，原始行数不等于分析n**；本次raw analysed_n与conditional SE均null，原作者值未被覆盖。

新增[取数增强指南](research_pipeline/source-yield-workflow.md)，从完整仓库/完整可移动包运行。完整包93载荷pins/94文件；原提取skill56文件及历史运行时均不变，单独复制旧skill子目录不含新模块。旧DOC转换需要已安装LibreOffice与当前pdfinfo；缺依赖/损坏失败保留，不自动安装或执行保存的历史转换器。

独立从原XLSX XML重算42/42组一致；两篇引用补齐及缺失范围勘误另建新版本并独立复核通过，封存首稿保留。A02未解析OLE只是包级未知，不再扩散为38个目标都不可访。最终核验249保护文件、145受测Python、93包载荷、420个四版封存文件及55份来源复核文件。原件/实际数值不进Git；本机Excel、CSV、逐篇交接在`work/a01-a02-yield-20261107/`。

实际人工确认0、analysis_ready=false。仍需研究者判断原始行独立性/跨季配对、干鲜或SOM分母、正文与原始汇总差异、PHOS身份、A02图中心身份及OLE访问；不宣称人工金标准准确率，不扩展效应量或千篇调度。

> **上一轮工程完成：** 人工复核闭环和有范围约束的统计身份/来源冲突检查已实现，既有10篇流程回归及独立审查通过；该轮普通模式 **1137项全部通过，963.438秒**。见[本轮目标](GOAL.md)、[计划](docs/superpowers/plans/2026-11-07-review-workspace.md)和[验收记录](docs/validation/2026-11-07-review-workspace.md)。实际人工科学确认仍待完成。

新增[复核表使用指南](research_pipeline/review-workflow.md)：

- **直接提取记录**：生成含原件副本、证据位置、问题和 `answers.csv` 的复核包；回读形成新版本回执。确认转录不改变统计身份，数值更正保留为建议，并沿用现有候选/更正流程。
- **既有候选账本**：复核表回写原决定账本，继续现有物化/导出；字段与关联、AI与实际研究者确认分开。
- **检查**：提示中心值/误差身份、单位、分析n、显式冲突和带完整范围的替代主张；定义提示只保留在自己的引文上下文，不跨表或跨指标继承。

```sh
python3 -B -m research_pipeline.review_workspace build /data/extraction.json --out /results/review-001
python3 -B -m research_pipeline.review_workspace import /results/review-001/workspace.json --answers /data/returned.csv --out /results/replies-001
python3 -B -m research_pipeline.review_workspace validate /results/replies-001/result.json
```

使用完整仓库或完整可移动包，并从包根运行。实际人工记录应由研究者提供，Agent可整理来源与元数据，不能代造决定。新工作流是 `research_pipeline` 中的可选补充；旧提取skill的56个文件和历史运行时保持不变。新完整包90个载荷pins/91文件，已通过无site迁移测试。

**10篇验证的含义：** 746条覆盖记录、51条作者均值、93条身份未定中心值、16条独立图估值及36个图中心空值均未改变。10次回读均明确标为AI：8次延期、2次未应用的更正建议，实际人工确认0。3528个细粒度条目包含大量重复上下文和转录检查，不是独立错误数量；尚未测量人工工时减少。[公开工程结果](benchmarks/review-workspace/latest-results.json)及[复现说明](benchmarks/review-workspace/README.md)不含论文原件或作者科学数值。

本机交付在 `work/review-closure-20261107/results-v002/`：先读 `REVIEW_PRIORITY.md` 与 `README.md`，再查看各篇空白填写表。原数值、统计未知、缺失附件、来源冲突和科学判断继续保留，不自动生成可直接分析的数据集。

最终来源核验：1059个受保护文件、56个旧提取skill文件、90个新包载荷pins、310个新结果文件及36个独立审查文件，未发现哈希不一致。专项无site检查16项/跳过1、直接复核13项/跳过1、账本7项和完整包13项通过；本轮未运行无site全量或远端CI。全部原稿、失败和重跑记录保留，仅本地提交，不推送。

## 历史项目总览

## 历史阶段：10篇新论文稳定性试测已完成

已自动取得并核验10篇新论文PDF及22个实际补充文件，按预先固定的5篇开发/5篇独立验收分批试跑；每篇均完成源文稿封存与独立AI来源复核。开发组发现并修正两类问题：PDF串栏引文、未知图形中心被输出为均值；两篇分别用新上下文从原文重跑，原失败稿保留。后5篇使用锁定修正版，未发现新增实质性提取错误。全量工程测试**1100项通过**；详见[实测报告与限制](docs/validation/2026-11-07-ten-paper-hardening.md)。

最终记录含746个声明/覆盖行、51个作者均值记录、93个身份未定中心记录，共保留290个作者统计数值单元；16个图均值估计另存。**覆盖完整不等于统计数据齐全，未定原数不是已确认均值。** 附件访问缺口、超大XLSX拒读、源文冲突、未知n/单位/误差身份仍保留，人工基准待核对。验收组没有合适的目标均值图正例，图像正例泛化仍需更多独立数据验证。

[10篇案例与DOI](benchmarks/ten-paper-reliability/cases.json) · [复现实验流程](benchmarks/ten-paper-reliability/README.md) · [已发现问题及修复](benchmarks/ten-paper-reliability/failure-register.json) · [结果统计](benchmarks/ten-paper-reliability/latest-results.json)。本机逐篇交接和CSV汇总保留在work/ten-paper-hardening-20261107/results/，论文/科学数据未加入Git或发布包。

### 上一轮：三项交付修复及两篇原文重跑已完成


按[本轮计划](docs/superpowers/plans/2026-11-06-field-delivery-contract.md)，补强引文归属、标准字段和完整缺失覆盖，并用两个全新上下文agent从原文重提取006，封存后独立对比005。新稿62个有来源支持的指标身份字段/68处身份引文未发现方法引用挂错字段；76条记录均使用标准error_type，Du原20条已知SE误报消失；Du28/Chen48行全部进入主记录、自动coverage.csv、导出和review，8个SOC/TN及6个DON缺失组合保留。

**数值与科学边界：** 两版各92个作者数值单元均与独立原文核读一致；24组附件统计量身份、实际分析n及图中16个下端点仍未知。图像估读仍有取点波动；这是两篇已知论文的定向AI来源检查，不是通用准确率或人工接受。coverage.csv提供请求目标标签；普通review.csv的未报告outcome仍为null，通过稳定ID关联标签。

新交付增加[交付检查](skills/ecology-meta-extraction/references/data-contract.md)：针对显式protocol.coverage检查命名/覆盖一致性，缺失行不再只存外部表，不自动补值或认证科学语义。13项新交付测试及96项兼容性、12项完整包测试通过；相关提取/审计专项和独立审查通过，本轮未重跑全库测试。完整包87文件/86payload pins。详见[本轮结果与限制](docs/validation/2026-11-06-field-delivery-contract.md)。

### 上一轮005的结果与剩余问题

按[本轮计划](docs/superpowers/plans/2026-11-06-group-evidence-semantics.md)，补强组级实际处理与逐条引文支持规则，再让两个全新上下文agent从原文独立提取，封存后对比004/005。新版5条保留的Du Control记录均为不加N/水；Chen原先18处无关AP定义错配未再出现。两版92个作者数值单元均与独立来源核读一致；图像估读仍有取点波动。这是两篇已知论文的定向验证，不能当成通用准确率。

**还不能判为全面通过：** 18个指标字段仍附带24段较弱的方法引文；Du自定义dispersion_type替代标准error_type，导致20条多余复核问题；8个SOC/TN缺失组合移到外部覆盖表，需随交付携带；部分描述性背景/方法细节也未稳定保留。科学未知仍保持未知。相关专项测试和独立审查通过，全量1070项是上一批历史结果，本轮未重复全量。详见[本轮结果与限制](docs/validation/2026-11-06-group-evidence-semantics.md)。

### 已完成的上一批工程改进

S2b/S2c 已完成工程开发与验收。2026-11-06 两篇真实论文试跑后，[本轮 goal](docs/goals/2026-11-06-real-paper-usability.md)的R1–R4已完成：材料杂项提示、DOCX证据审计衔接、简明复核交付及版本化真实回归，分批测试、独立审查并本地提交。该批历史暂停安排保留。当前多论文双读走顶部的新自适应协调流程；新OCR、效应量和统计综合仍不属于本轮开发范围。

最终普通模式**1070项全部通过**；无site模式**1022项通过、48项可选Pillow跳过**。固定两篇回归中，Chen的59组DOCX引文/441次引用从不可读变为精确物理位置匹配，partial范围仍保留；统计身份和样本量未自动补齐。科学原件、Excel和130个封存产物保留，系统元数据历史变化单独记录。详见[本轮验收与限制](docs/validation/2026-11-06-real-paper-usability.md)。这不是新的AI盲提取准确率或千篇性能证明。

可先跑不联网、不调用模型的完整工程示例：

```bash
python3 -B -S examples/screening/run_demo.py --out /absolute/new-demo
```

示例仅使用自造 CSV/TXT 和合成筛选决定，验证检索登记 → 筛选记录 → 显式文件绑定 → B1 初始化/校验，不代表真实科研提取准确率。见[筛选与交接指南](skills/ecology-literature-search/references/screening.md)。

主要场景包括**本地已经下载好的论文和附件**：本地输入不要求先在线搜索或具备下载历史。
在线检索用于发现文献和登记待补材料，用户补齐文件后进入同一本地处理路径。

面向生态学 meta 分析的 Agent Skills：根据研究目标解析论文，逐步支持正文、表格、图表和补充材料的数据提取，保留可回查的证据。

GitHub Description：

> Agent skills for ecological meta-analysis: research-guided paper parsing, traceable data extraction from text, tables, figures, and supplementary materials.

以上简介描述建设方向，当前能力以此表为准：

| 阶段 | 内容 | 状态 |
|---|---|---|
| V1.1 | 正文/可读表格提取、三层样本量、字段证据、逐页引文核验与复核记录 | 在V1基础上补强；真实试测与限制见验证记录 |
| V2.1 | 线性图裁切、读者取点、坐标换算、QA；逐侧可见性判定及CI百分数核对 | 已修复并用新模拟图复测；估计值与作者报告值分开 |
| V2.2 | 显式关联研究/处理/时点/分层，复制来源的统一复核包 | 已实现；5篇真实论文流程验证，数值金标准及未决项见验收 |
| V3.0 | 公开附件发现、下载登记及复核包接入；仓库入口分开保留 | 已实现并跑通5篇；档案包只核验目录，内容未解析 |
| V3.1 | 有界归档来源链、DOCX/PDF定位读取、独立候选与显式核对 | 已实现；五篇迁移重建及使用性试跑，统计语义仍需复核 |
| V3.2 | 不可变复核决定、新数据版本及字段导出 | 工程已实现；两篇真实流程、人工/独立数值门槛待完成 |
| V3.3 | 有界CSV/TSV、受限XLSX、实际格候选及严格父来源链 | 工程已实现；真实格式与迁移通过，科学角色/人工门槛另列 |
| V3.4 | 多论文独占 worker、不可变 attempt/恢复、汇总、预测冻结、字段/线性图评价和两类空白标注包 | 工程终验完成；独立使用与移根重放通过，实际人工科学门槛 H 待完成 |
| 后续 A | 完整可移动发布包与 CI | 已实现；559 项全量与 7 项无 site-packages 包测试通过，独立双审通过；远程 CI 未运行 |
| 历史 R1–R4 | 真实试跑后的提取/复核改进 | R1–R4工程与固定两篇回归完成；1070项普通通过，无site1022通过/48跳过；千篇调度及实际人工科学门槛另列 |
| 当前自适应双读 | 按篇E/R独立首稿、动态全局名额、有限来源判读与持久恢复 | S0–S3工程与10篇限定真实双读/异地回放完成；500篇合成/1020阶段任务通过；未实测500篇完整PDF科学准确率；见顶部最新记录 |
| S0 | 冻结检索协议、规范 CSV 导入与来源离线重放 | 实验 CLI 已验收；24 项专项/无 site-packages、583 项全量及独立双审通过；S1a补齐API，S1b补齐RIS/独立skill入口 |
| S1a | Europe PMC 有界分页、原始响应/失败留存、预算与离线重放 | 已验收；39专项/622全量、独立双审和两轮真实小试跑通过；RIS/独立skill入口已由S1b补齐 |
| S1b | 有界RIS导入、独立检索skill入口与完整交付 | 工程验收通过：普通919项全通过；无site919项中873通过/46可选Pillow跳过；独立试用/来源核对、74文件完整包外移38条CLI及最终SPEC/独立QUALITY通过；本地提交/集成见验收收据 |
| S2a | 文献登记与非破坏重复提示 | 工程验收通过；模块已由S2c纳入完整交付包，保留全部原始occurrence |
| S2b | 显式报告归组、供给筛选记录与计数 | 已验收/本地提交2e87d00；冲突、缺全文和未分配记录保留，AI/人工与来源分开 |
| S2c | 筛选交接、现有B1初始化与完整交付 | 1016项全量通过；80文件包外移及11条实际CLI通过，科学准确率待真实数据检验 |
| 本地库扩展 | 大目录清点、正文/附件显式配对、PDF/ZIP、本地候选和规模处理 | L0a/L0b、L1a/L1b及L2a/L2b工程验收通过；文献导入和筛选交接已完成；按篇双读调度见当前自适应行，千篇原文实测另列 |
| K0 | 完整历史运行时/归档/创建者兼容登记 | 已验收：706全量、独立双审与四条实际迁根通过；尚未增加PDF读取器 |
| L1a | 本地正文/附件 PDF 的物理页与行读取、工具身份和预算绑定 | 工程验收通过：750普通全量/750无site全量（46可选Pillow skip）、新版实际迁根及独立SPEC/QUALITY PASS；见验收记录 |
| L1b | 本地ZIP来源链、显式附件选择及PDF成员接入 | A+B1及B2工程验收通过：804普通全量/804无site（46可选Pillow skip）、真实PDF合成ZIP包装试跑、迁根及独立双审；typed接入见L2a/L2b |
| L2a | 直接本地PDF/TXT/DOCX候选、独立AI复核和版本化导出 | 工程验收通过：修复后828普通/828无site（46可选Pillow skip）、1真实候选2provisional数值字段、JSON/CSV/完整包迁根及独立双审；ZIP等扩展见L2b |
| L2b | ZIP成员、表格/XML typed与跨轮次复用/修正 | 工程验收通过：修复后880普通/880无site（46可选skip）、真实ZIP闭环、6组合成流程、76历史重放、完整包迁根及SPEC002/独立QUALITY001均通过；本地提交/集成收据见验收记录 |
| 独立分析流程 | 效应量换算及统计综合 | 不属于当前提取skill范围，由研究者后续分析负责 |

V3 工程终验（2026-11-05）记录了 **552 项测试通过**；这是该版本的历史验收，不是每次运行的实时结果。
真实十篇批量试跑为 **9 partial / 1 needs_input、815 条 AI 未审 notes、0 typed candidates、0 canonical observations**。
这说明批处理和证据交付链已运行，尚未证明真实论文能稳定产出符合研究目标的数值数据；实际研究者参考与裁决仍为 H pending。
新L2a的单篇真实试跑另外产出1个来源绑定候选和2个provisional字段（mean/SD），并经过独立AI读取及版本导出；n、研究资格、实验独立性和人工H仍pending。此结果不改写原十篇记录，也不是科学准确率或千篇规模证明。见[本地候选验收](docs/validation/2026-11-05-local-library-candidates.md)。
详见[工程终验](docs/validation/2026-11-05-v3-final-engineering.md)和[独立使用验收](docs/validation/2026-11-05-v3.4-b5-independent-use.md)。

## 使用 skill

按任务选择[三个 skill 入口](skills/README.md)：已有论文和附件使用[ecology-meta-extraction](skills/ecology-meta-extraction/SKILL.md)；研究/检索协议、Europe PMC 或 CSV/RIS 书目登记使用[ecology-literature-search](skills/ecology-literature-search/SKILL.md)。新检索入口已完成本批工程验收。

RIS 导入保留原文件、重复字段和字节/行位置，输出来源绑定的登记包；未知检索时间及命中数保持未知。它不下载全文，也不自动认定去重、研究资格或实验独立性。付费或缺失全文保留待补材料；本地已有论文无需先补检索历史。操作与合成示例见[RIS 指南](skills/ecology-literature-search/references/ris-import.md)，本批证据与限制见[S1b 验证记录](docs/validation/2026-11-06-ris-search-skill.md)。
可以直接让 agent 阅读仓库内的入口及其引用文件。具体自动发现目录以所用客户端为准。
单独复制 ecology-meta-extraction 目录可使用目录内工具，但不含仓库外的 B4 评价器；
需要完整能力时保留整个仓库布局，或使用下述完整发布包。
本仓库不会自动安装全局 skill、下载模型或修改 agent 配置。

示例请求：

```text
请阅读 skills/ecology-meta-extraction/SKILL.md，按这个 skill 提取我提供的论文。
研究问题：氮添加对草地土壤微生物量碳的影响是什么？
目标指标：微生物量碳。限定野外操纵实验，排除室内培养和盆栽。
请保留原报告均值、SD/SE、实际样本量与实验单位，不做统计量换算。
每个字段给出来源位置和原文证据；缺失的图表、附件和不明信息单独列出。
将工作文件存入 work/nitrogen-review/。
```

V1 依赖 agent 所在环境实际可用的 PDF/文本/表格阅读能力。
`extraction.py` 管理、校验、导出提取记录；direct-file 批任务的 PDF 文本读取由 L1a 接入 Poppler，保留物理页/行与原文证据。
如果全文不可读，必须说明读到的范围。

本轮R2已将现有DOCX物理段落/单元格读取接入`extraction.py audit-evidence`。可用严格结构`ref`定位，错误单元格、跨格拼接、Word页码和未读注释不能因其他位置命中而获认证；partial范围仍保留。见[字段契约](skills/ecology-meta-extraction/references/data-contract.md)及[本轮验收](docs/validation/2026-11-06-real-paper-usability.md)。

R3增加[真实材料与简明复核指南](skills/ecology-meta-extraction/references/real-paper-review.md)，单篇可直接走V1/V2，不因输入是本地文件就强制增加队列；多篇隔离/恢复和正式候选仍走各自完整合同。已有提取JSON时可生成优先交给研究者查看的摘要：

```bash
python3 skills/ecology-meta-extraction/scripts/review_summary.py /absolute/extraction.json \
  --out /absolute/new-review
```

输出`review.md`、`review.csv`和`summary.json`，区分明确作者均值、独立中心数字、覆盖空槽和三层n；显式`--figure /absolute/digitization.json`另列经过现有converter复验的估读值。图值不自动关联或覆盖正文值；摘要不产生accepted/human_reviewed，不计算效应量，也不自动对齐历史Excel。

本地库目标流程：**只读清点 → 确认正文/附件关系 → 逐篇解析 → 目标取数 → 封存复核 → 新版本导出**。
原目录保持不变，结果写到独立工作目录；无 DOI/检索历史时保留未知字段，不伪造来源 URL、HTTP 状态或下载时间。
现有 V1 可借实际 PDF/视觉工具读取正文，附件 PDF 也有既有读取路径；L1a direct-file PDF worker已通过新版真实接入、最终两full和独立双审。
本地路径依[本地库设计](docs/superpowers/specs/2026-11-05-local-library-design.md)已完成ZIP父子链、直接PDF/TXT/DOCX及显式ZIP/表格/XML narrative typed复核导出，支持经核验的跨claim复用/修正；千篇规模调度和真实自动取数质量仍待后续验证。
ZIP分批实现见[计划](docs/superpowers/plans/2026-11-05-local-library-archive.md)与[开发验收记录](docs/validation/2026-11-05-local-library-archive.md)。
PDF成员的[具体接入计划](docs/superpowers/plans/2026-11-05-local-library-archive-pdf.md)已完成工程验收，修改前产物/拒绝行为保留；真实试跑使用明确标注的controller合成ZIP包装，内部真实PDF未改动。
真实DOCX-ZIP已能保留成员链并生成来源绑定的AI词面note，但脚注、嵌入对象及部分绘图仍未读，结果诚实保持`needs_input`，不是完整科学取数。

PDF底层优先复用成熟引擎：当前Poppler作为轻量文本通道，Docling/MinerU作为版面、表格和OCR后端的优先评测候选，
GROBID可补论文结构/书目信息，pdfplumber可补文本型表格复核。项目自己的skill负责研究协议、来源定位、统计字段与复核。
已核对的官方仓库和现成PDF skills、版本约束及比较标准见[解析后端评估](docs/research/2026-11-05-pdf-backends.md)；已完成5份本地文件/47页、25次主模式运行和2次强制OCR诊断，见[E0工程评测](docs/validation/2026-11-05-pdf-backend-evaluation.md)。
默认完整模式仍可能错分复杂表格；Table S4中MinerU强制OCR恢复了分组，而Docling强制OCR未解决拼行。采用文本预读→结构检查→有理由升级OCR→复核的接入方向，尚未实现生产自动路由；L1a仅接入文本物理读取，见[当前验收记录](docs/validation/2026-11-05-local-library-pdf.md)。

### 本地目录只读清点（L0a）

本地入口不要求搜索记录或 DOI。新 CLI 登记相对路径、来源 SHA、格式线索、未处理项和重复字节提示；
原目录只读，全部文件先保持 `unassigned`，不会凭目录名自动认定正文与附件关系。
可用四个明确合成的[示例文件](examples/local-library.md)试跑：

```bash
mkdir -p work/local-demo
python3 -S -B -m research_pipeline.local_library scan \
  --root examples/local-library --library-id synthetic-library --out work/local-demo/index
python3 -S -B -m research_pipeline.local_library validate work/local-demo/index
python3 -S -B -m research_pipeline.local_library validate work/local-demo/index \
  --source-root examples/local-library
```

输出目录必须是来源之外的新目录。保存 scan 返回的 `inventory_sha256`，验证时可加 `--expected-sha256` 固定版本。
不带 source-root 只校验元数据，明确返回 `not_checked`；指定新根后重新核验索引内完整文件，可迁移目录。
预算触限或文件问题保留 `bounded/partial`，scan退出3；验证来源缺失/不符退出2，不能当成完整成功。
软链/特殊文件不跟随，ZIP不展开，PDF只登记文件头线索；本批不解析正文或提取数值。

R1新增派生材料提示，保留全部条目，并将已知系统元数据（例如`.DS_Store`）与候选材料分开显示：

```bash
python3 -B -S -m research_pipeline.library_triage work/local-demo/index \
  --source-root examples/local-library --out work/local-demo/triage
```

`triage.json`和`review.md`是advisory视图，不修改原清点或配对结果。隐藏论文不一概排除，名称/内容冲突及未知文件继续待复核；候选文件数不是论文数或已确认科学材料数。旧配对包中的未分配系统文件也不被静默改为已解决。验收见[真实使用改进记录](docs/validation/2026-11-06-real-paper-usability.md)。

清点与triage已纳入本轮完整可移动包；模块命令从仓库/包根目录运行。独立配对模块仍仅在仓库提供。历史L0a验收见[L0a验收](docs/validation/2026-11-05-local-library-inventory.md)；
配对用法见下节及[实施计划](docs/superpowers/plans/2026-11-05-local-library-mapping.md)。

### 正文与附件显式配对（L0b）

配对输入把 `file_id`、来源版本、`paper_id` 和正文/附件角色绑定。
可以让 agent 根据你明确给出的目录规则或文件内关系证据准备 JSON；文件名相似只能保留为建议，
不要求你逐文件手填哈希，也不会自动认定同一篇论文或同一项研究。
完整四文件演示及输入生成步骤见[配对示例](examples/local-library-mapping.md)。

```bash
python3 -S -B -m research_pipeline.library_mapping freeze \
  --inventory INDEX_DIR --expected-inventory-sha256 INVENTORY_SHA \
  --input EXPLICIT_JSON --source-root SOURCE --out NEW_MAP_DIR
python3 -S -B -m research_pipeline.library_mapping validate NEW_MAP_DIR
python3 -S -B -m research_pipeline.library_mapping validate NEW_MAP_DIR --source-root SOURCE
```

缺正文、缺必需附件、多正文、角色冲突及未分配文件保留为未解决项；明确的其他关系继续保留。
明确共用的附件可关联多篇论文，不合并论文身份。AI依据是可追溯声明，不代表脚本已认证PDF中的关系语义。
输出仅包含映射及两份清点元数据；原 index 可以移走，实际来源仍须保留并重新指定根核验。
不带 source-root 仍为 `not_checked`，不会继承之前的来源检查。有效但未解决返回3，来源缺失/变动或验证失败返回2。
该批尚不解析 PDF 或产生候选数据，也未加入已有可移动发布包。见[L0b验收](docs/validation/2026-11-05-local-library-mapping.md)。

## 完整可移动发布包

构建方式如下，测试与状态见[交付验收](docs/validation/2026-11-05-v35-delivery.md)：

```bash
python3 tools/build_skill_bundle.py --out work/release-demo
```

输出目录保留 `skills/ecology-meta-extraction/` 和 `benchmarks/evaluate_extraction.py` 的相对关系，
并附 `PORTABLE.md`、逐文件 SHA256/大小的 `bundle-manifest.json`。移动整个目录后可让 agent 阅读其中的 SKILL.md，
从包内路径运行 CLI；输出目录必须是新目录。**完整功能需要保留整个包**，不是只复制内层 skill 文件夹。
此包另带 B4 操作契约和一份明确合成的 JSON 词表示例，不包含 Git 历史、测试套件、真实论文、工作产物或解释器；
无需原仓库或 Git 即可运行提取、读取、批处理和 B4 评价工具。
仓库专用的 raw-format 开发验收脚本不随包提供；该工具和历史开发清单链接的可用范围在 PORTABLE.md 中说明。

依赖：Python 3.9+；大部分工具使用标准库。图像处理需要可选 Pillow，PDF 阅读/渲染需要系统可用的 Poppler。
原子防覆盖发布支持 macOS/Linux。构建不联网、不安装依赖，也不自动上传 GitHub Release。

## 科研检索：协议与离线记录（S0，已接入检索 skill）

S0 可以冻结研究问题、概念/同义词、原样检索式、数据库/平台、限制及理由、日期角色和资源预算，
导入固定八列的规范 CSV，保留原始协议/CSV、每条 occurrence 和物理行位置，生成带 SHA/大小清单的可移动数据包。
检索日期未提供时保持 unknown；导入时间另外记录。报告命中数与实际收到数分开，不自动去重、筛选或宣称检索完整。

可用明确合成的[协议](examples/search-records/protocol.json)和[CSV](examples/search-records/export.csv)试跑：

```bash
mkdir -p work/search-demo
python3 skills/ecology-literature-search/scripts/search_records.py freeze-protocol \
  examples/search-records/protocol.json --out work/search-demo/protocol
python3 skills/ecology-literature-search/scripts/search_records.py import-csv \
  --protocol work/search-demo/protocol/protocol.json --query-id q1 \
  --source examples/search-records/export.csv --reported-hits 1000 --out work/search-demo/capture
python3 skills/ecology-literature-search/scripts/search_records.py validate work/search-demo/capture
```

示例实际只有 3 条合成记录，1000 是演示中的声明命中数；重复源 ID、缺 DOI 和引号内换行均保留。
输出 protocol.json、raw/export.csv、records.json、capture.json；保留 CLI 返回的 capture SHA，
移动后可用 `validate NEW_DIRECTORY --expected-sha256 EXTERNAL_CAPTURE_SHA` 锚定该版本。
哈希和结构重放不认证科学来源或人工身份；human_reviewed/analysis_ready 始终 false。

CSV 列为 `record_id,title,doi,year,authors,journal,abstract,url`，不声称兼容任意 WoS/Scopus 导出。
当前硬限额为 CSV 16 MiB/10000 条/每字段 1 Mi 字符，并遵守冻结协议的更低限额；超限清晰报错。
输出目录必须新建，重复试跑请换目录；选择实际路径，拒绝软链路径。
CSV 记录核心已由 S1b 纳入[独立检索 skill](skills/ecology-literature-search/SKILL.md)和[完整可移动包](#完整可移动发布包)；Europe PMC 查询见 S1a，RIS 导入见[RIS 指南](skills/ecology-literature-search/references/ris-import.md)。新 S2a 登记模块仍在仓库内开发，筛选和规模调度按后续批次推进。
详见[S0 验收](docs/validation/2026-11-05-search-records.md)。

### 有界 Europe PMC 查询（S1a）

以下为会联网的工程演示，[协议](examples/epmc-search/protocol.json)限定每次最多3页/30条、单次请求20秒/总120秒。
正式研究需替换研究问题和各来源完整检索策略；本例不代表研究者批准或生态学检索充分。

```bash
python3 skills/ecology-literature-search/scripts/epmc_search.py search \
  --protocol examples/epmc-search/protocol.json --query-id ecology-bounded --out work/epmc-demo
python3 skills/ecology-literature-search/scripts/epmc_search.py validate work/epmc-demo
```

实际试跑中 provider 报告1006条，预算只取得30条，结果正确保持 bounded；单 DOI 查询取得1条并记录终页。
数字是2026-11-05该次查询观察，不是恒定数据库条数。每页/失败体/请求/游标/计数保留，validate不联网。
HTTP/结构失败与预算截断分开；search退出0表示有效exhausted/bounded，退出1仍保存可验证failed/anomalous包，退出2为输入/未封存错误。
白名单响应头只保留最多4096字符前缀并标明截断，参数台账32MiB；过长查询/游标不静默裁切。
衍生JSON writer/replay同限，超出当前表示上限保留原件及incomplete诊断，不返回成功receipt。
这种transport exhausted不等于科学检索完整，也不代表已取得正文/附件。见[S1a验收](docs/validation/2026-11-05-epmc-search.md)。

### 多批次文献登记与重复候选（S2a，仓库实验 CLI）

将已封存的 CSV、RIS 或 Europe PMC 记录包汇总为一份文献登记包，保留每次导入事件、每条原始记录、定位信息和完整输入副本。
重复候选按已有 DOI 规范化、标题、明确命名空间下的源 ID 或相同留存输入分别分组；不会自动删除记录、合并研究或判断纳入资格。
无 DOI、重复字段、失败和截断状态仍保留。`whole_input_complete` 仅指留存输入字节完整，不代表检索全面或请求成功。

沿用前面的 `work/search-demo/capture`，将下面内容保存为 `work/registry-input.json`，把 `CAPTURE_SHA256` 换成 `import-csv` 返回的实际 `sha256`：

```json
{
  "schema_version": "screening-registry-input/1",
  "parent": null,
  "captures": [{
    "adapter": "csv",
    "directory": "search-demo/capture",
    "receipt_sha256": "CAPTURE_SHA256",
    "source_namespace": "my-export-catalog"
  }]
}
```

`directory` 相对这个 JSON 所在目录解析。来自同一导出库且源 ID 含义一致时才复用同一命名空间；不确定时填 `null`，关闭该类手工源 ID 提示，其他候选规则仍可用。

```bash
python3 skills/ecology-literature-search/scripts/screening_registry.py build \
  --input work/registry-input.json --out work/registry-demo
python3 skills/ecology-literature-search/scripts/screening_registry.py validate \
  work/registry-demo --expected-sha256 REGISTRY_RECEIPT_SHA256
```

第二条的 `REGISTRY_RECEIPT_SHA256` 使用第一条返回的实际 `sha256`。输出目录必须不存在；输出含 `registry.json`、`candidates.json`、`receipt.json` 和 `captures/`。
整体移动数据包后，可用当前仓库代码在新路径离线核验。输入和命名空间不变时，重复建库的输出字节一致；输入文件、原包和旧版本不会被改写。
普通和无 site-packages 模式各176项测试通过；实际六来源包保留38条 occurrence，独立1000条合成书目也完成建库与锚定校验。
这些是书目工程验证，不代表千篇PDF提取或人工科学评价。显式筛选与计数已由S2b实现，S2a/S2b与交接工具已由S2c纳入80文件完整包。见[S2a验证](docs/validation/2026-11-06-screening-registry.md)、[筛选记录](docs/validation/2026-11-06-screening-decisions.md)和[S2c验收](docs/validation/2026-11-06-screening-bridge.md)。

## 按篇独立双读，按宿主额度动态派发

多篇任务使用[自适应编排工作流](skills/ecology-meta-extraction/references/adaptive-batch.md)：每篇一个session，提取者与复核者可同时从相同原件独立读取，双方封存后才对照。少量单篇仍可直接使用双读工具。协调者保存阶段/attempt，宿主实际派发Agent；脚本不调用虚构的模型SDK。

| 角色 | 输入与输出 | 边界 |
|---|---|---|
| 提取者 | 本篇原始材料、冻结的研究协议；独占目录内的候选/证据/未知项 | 首稿先封存，不查看他人答案后冒充独立提取 |
| 独立复核者 | 相同原件与协议；独占目录内独立读数 | 不提前给首稿、参考答案或另一侧选点，双方封存后再比较 |
| 来源判读者（按需assisted） | 本篇原件与已封存的两份备选；来源支持的选择/待定 | 看过备选后不再称独立首读，不靠投票补统计身份 |
| 主 agent | 持久领取、真实handle、停止后校验、汇总和版本写入 | 共享状态单写者；AI 一致不自动成为 human_reviewed |

**把长期规则写进 skill，把本次研究要求放进任务并冻结为 protocol。**
来源、统计身份、未知值、不可变首稿、并发目录、AI/人工身份属于长期规则；
研究问题、纳排标准、目标指标、允许格式、资源/并发上限属于本次研究设置。
主 agent 根据这些约束安排子任务，脚本校验结构、来源哈希和状态。自然语言约束需要执行证据和校验配合。

可使用下面的任务说明：

```text
使用 ecology-meta-extraction，把研究目标和纳排范围冻结为 protocol，每篇单独登记原件。
为每篇派发新上下文的提取者和独立复核者；只读本篇来源，不共享首稿/选点。
从宿主实际额度、项目配置和资源预算计算全局名额，计入预留/未知派发及外部占用。
双方停止并封存后对照，按需把同篇分歧交来源判读，另存AI选择版本。
中断后核对真实handle与阶段记录继续；未知n/身份、缺材料与不可见点明确保留。
AI阶段不等待人工表，AI核对不标成人工确认；记录实际并发、耗时及可得的用量。
```

旧V3.4 B1仍保留其独占worker/产物合同，见[批处理指南](skills/ecology-meta-extraction/references/batch-workflow.md)。新协调层通过宿主拉取任务/返回实际handle运行，旧B1与新geometry/dual产物不混用。当前开发/验收状态见本文顶部，不以指令文字或合成任务量代替实际宿主运行证据。

V2图像工具另提供PDF页面渲染/图片裁切与线性取点换算，依赖可选Pillow、Poppler；取点由AI或研究者阅读图像完成，
当前不提供全自动图形识别。用法及范围见[图表取数指南](skills/ecology-meta-extraction/references/figure-digitization.md)。

新图像记录使用1.1：每侧保留可见性判定，遮挡/不确定端点为空；CI水平采用percent（90%写90）。
旧1.0仍可读取并提示未记录的可见性；新检查不会自动判断遮挡，也不会自动修正旧错误值。

可直接试跑已完成取点的[已知值测试图](examples/linear-figure/chart.png)：

```bash
python3 skills/ecology-meta-extraction/scripts/digitize.py convert \
  examples/linear-figure/digitization.json --out work/figure-demo
```

输出数字化估计CSV、校准/取点JSON和叠加检查PNG。该配置来自独立读图试跑，测试图明确为非真实研究。
图像工具需要Pillow；它不改变原有V1记录，也不自动将几何误差长度写成单个SD/SE。

## 正文与图形的统一复核包

按[关联指南](skills/ecology-meta-extraction/references/review-bundle.md)创建显式清单，确认研究、比较、时点、组别、指标、单位及土层/温度，
再构建包含正文值、独立图形估计、源文件、字段/链接证据和QA的可移动包。没有自动按组名连接，也不会覆盖正文统计量。

可重放已填写的[模拟关联示例](examples/review-bundle/linkage.json)：

```bash
python3 skills/ecology-meta-extraction/scripts/review_bundle.py build \
  examples/review-bundle/linkage.json --out work/review-demo
```

先查看生成的review.md，再核对reported/与figures/。包始终analysis_ready=false；未知值、阻断问题和未关联组保持可见。
省略图形的正文包不依赖Pillow；带图包需要现有图像工具依赖。完整真实论文包默认保留在work/，不自动提交。

## 公开附件登记

按[附件指南](skills/ecology-meta-extraction/references/supplements.md)准备原论文、DOI及实际JATS/HTML/文本来源，
运行supplements.py discover/fetch/validate。发现来源、访问失败、仓库入口与真实文件分别登记，拒绝把HTTP200验证码页当作附件。
可显式使用有主来源文档和PMCID依据的Europe PMC补充材料档案包接口，不猜出版方文件地址。

review_bundle.py add-supplements将登记表绑定到明确的正文来源/研究，再build生成含证据和文件的可移动包。
V3.0登记快照保持unparsed，不会写入mean/sd/se/n，也不会自动解决已有科学问题。ZIP目录名匹配不等于成员内容解析。
本次5篇的直接PMC文件链接返回验证页，实际取得的是5个Europe PMC档案包；详见V3.0验收。

## 附件实际读取与候选

按[V3.1指南](skills/ecology-meta-extraction/references/supplement-contents.md)，从已校验的retrieval登记建立新目录：

```bash
python3 skills/ecology-meta-extraction/scripts/supplement_contents.py inventory \
  work/supplement-retrieval/supplements.json --out work/contents
python3 skills/ecology-meta-extraction/scripts/supplement_contents.py read \
  work/contents/contents.json --out work/readings
python3 skills/ecology-meta-extraction/scripts/supplement_candidates.py init \
  work/readings/readings.json --out work/candidates
```

ZIP按源字节重放并保留父子链；DOCX保留物理表/行/格，PDF保留物理页和布局行。PDF需已有Poppler，
DOCX用标准库；原子防覆盖发布支持macOS/Linux。图片、复杂Word结构和其他格式保留未读范围，不自动OCR或猜数据。
读者据原文填写候选、精确证据/数字片段及显式映射，再validate/compare；init成功只说明空草稿已生成。
不明中心数和±保留原样，不能自动变mean/SE；跨行数字须明确视觉拼接。候选独立于旧观测，
add-candidates将其接入已有论文/研究附件绑定，build生成可移动复核包和派生对照，仍analysis_ready=false。

V3.1 五篇试跑的内容清单确认为3份DOCX和2份PDF（其中一篇嵌套ZIP）。附件目标数字不是每篇都有；
S5六组Shannon中心数/±的统计身份仍未定，S3十二条mean±SE不属于旧Shannon目标。人工科学复核仍未完成。

## 数据工具快速试用

Python 3.9+，仅使用标准库，无需安装额外 Python 包。

```bash
python3 skills/ecology-meta-extraction/scripts/extraction.py init work/demo/extraction.json \
  --question '氮添加对土壤微生物量碳有什么影响？'
python3 skills/ecology-meta-extraction/scripts/extraction.py register-source \
  work/demo/extraction.json tests/fixtures/synthetic-paper.txt --id S1 --access full_text
```

随后由 agent 按[数据契约](skills/ecology-meta-extraction/references/data-contract.md)填写
protocol、studies、observations、issues，再运行：

```bash
python3 skills/ecology-meta-extraction/scripts/extraction.py validate work/demo/extraction.json --check-files
python3 skills/ecology-meta-extraction/scripts/extraction.py audit-evidence work/demo/extraction.json --out work/demo/audit
python3 skills/ecology-meta-extraction/scripts/extraction.py export work/demo/extraction.json --out work/demo/export
```

已经完成的[模拟提取示例](examples/synthetic/extraction.json)及其
[待复核报告](examples/synthetic/export/review.md)可直接查看。
新增[1.1计数分级示例](examples/v11-synthetic/extraction.json)，其中表格明确报告n=3，可用于试跑strict引文核验；原1.0示例保持不变。

init 是空草稿；结构通过并不意味着完成提取。export 拒绝覆盖已有目录。
输出包括 JSON 主记录、观测表 CSV、字段证据 CSV 和待复核报告。
原始来源文件不会被复制进导出目录，移动/分享输出前需同步保留来源并核查路径。
论文、真实提取记录与导出建议放在被 Git 忽略的 work/，不自动提交研究材料。

新记录使用schema 1.1，保留design_n、sampled_n、analysed_n及其计数单位/范围；n只兼容analysed_n。
已有1.0数据仍能校验和导出，不会被自动改写。
audit-evidence输出引文/页码检查报告，PDF依赖可选pdftotext（Poppler）。普通退出0只表示报告已生成，
加--strict则在有未解决引文时返回1。它不证明科学语义正确，也不会自动确认人工复核。
详见[样本量与证据指南](skills/ecology-meta-extraction/references/counts-and-evidence.md)。

## 质量边界

- 报告值、缺失值和未知信息明确区分，不补造 SD、样本量、坐标、附件地址或图中数值。
- 保存论文与独立实验的关系、共享对照、区组/配对、时间点及子样本信息。
- 字段的 source_checked 与实际 human_reviewed 分开，程序不会自动提升复核状态。
- 结构校验、文件哈希与模拟示例无法证明真实文献的语义准确性。
- 开始正式研究前，用约 10–20 篇有代表性的真实论文建立人工标注集，评估字段遗漏、
  数值误差、出处正确性及需复核比例。

## 开发与验证

```bash
python3 -m unittest discover -s tests -v
```

CI 定义见[GitHub Actions 工作流](.github/workflows/ci.yml)：覆盖 Linux/macOS、标准库与可选 Pillow 环境，
保留历史兼容测试所需的 Git 历史，并运行发布包移根测试。本地提交不会触发远程 Actions；远程结果需实际运行后确认。

以下是2026-11-05/06路线的历史暂停边界：A与本地清点/解析/typed闭环、检索登记/筛选交接已验收，旧Q方案、B入口重构、C完整行为评测和D/F后续示例/审计保留。2026-11-07新授权的按篇双读协调单列于顶部；它复用既有取数工具，未恢复这些其他扩展。
行为评测会检查触发/不触发、模式选择、任务结果、证据与未知值处理，并记录实际耗时、token 和人工复核负担；
现有独立试跑保留为历史证据，不能替代可重复的发布级评测集。
入口按任务路由、相关参考按需读取，符合 [OpenAI 渐进加载说明](https://learn.chatgpt.com/docs/build-skills)；
行为评测设计参考 [OpenAI 技能评测方法](https://developers.openai.com/blog/eval-skills)。
具体范围和验收见[后续设计](docs/superpowers/specs/2026-11-05-v35-delivery-design.md)。

2026-11-05 补充授权：将**科研检索和百篇/千篇处理**纳入持续工程目标，先建立检索协议、原始分页/导入、非破坏去重和筛选审计，再建设有界分批、持久队列及封存复核；B/C/D 继续保留。
检索记录须保留原样查询、数据库/平台、时间、报告数/实际取得数、原始字节/哈希、分页/截断/错误；导入时间不能代替未知的检索时间。
1000 条检索记录、1000 篇纳入论文和 1000 个独立实验分别统计。规模先做明确合成压测和小流量实际运行，人工科学门槛独立保留。
见[新总计划](docs/superpowers/plans/2026-11-05-research-scale.md)、[设计](docs/superpowers/specs/2026-11-05-research-scale-design.md)和[当前 GOAL](GOAL.md)。

用户补充的本地库入口优先执行 L0→K0→L1→L2：S1a、L0a/L0b及K0已验收，L1a见[PDF验收](docs/validation/2026-11-05-local-library-pdf.md)。随后L1b本地ZIP/附件父子链、L2实际候选复核；搜索不是本地取数前置。

设计和实施计划位于 [docs/superpowers](docs/superpowers)。
当前有限目标与并行规则见[GOAL.md](GOAL.md)，完整阶段见[开发路线](docs/roadmap.md)，逐批测试/审查/提交见[开发日志](docs/development-log.md)。
相关工具选型见 [GitHub 调研记录](docs/related-projects.md)。
首版检查及限制见 [验证记录](docs/validation/2026-11-02-v1.md)。
真实PDF的数值核对、边界和未决问题见 [3篇论文试测](docs/validation/2026-11-02-real-paper-pilot.md)。
样本量分级、逐页引文核验及新版复测见 [V1.1验收](docs/validation/2026-11-02-v1.1.md)。
线性图取数、已知值误差测试及真实Figure 2C试跑见 [V2.0验收](docs/validation/2026-11-02-v2-linear-digitization.md)。
图像变化、遮挡失败、独立读图与本机耗时/内存见 [V2.0性能测试](docs/validation/2026-11-02-v2-performance.md)。
遮挡端点/CI百分数修复及4张新图复测见 [V2.1验收](docs/validation/2026-11-03-v2.1-endpoint-ci.md)。
正文/图形关联、可移动包与5篇真实论文验证见 [V2.2验收](docs/validation/2026-11-03-v2.2-review-bundle.md)。
附件发现、公开获取与登记接入见 [V3.0验收](docs/validation/2026-11-03-v3-supplements.md)。
附件内容/候选、五篇离线迁移、独立试跑及保留边界见 [V3.1验收](docs/validation/2026-11-04-v3.1-supplement-content.md)。
测试文献明确为模拟材料，不存在 DOI，不得用于科学结论。

V3.2 的复核决定、新版本与导出用法见[指南](skills/ecology-meta-extraction/references/reviewed-datasets.md)，工程与科学边界见[验收](docs/validation/2026-11-04-v3.2-review-closure.md)。

CSV/XLSX支持范围、严格版本和真实验收见[V3.3记录](docs/validation/2026-11-04-v3.3-tabular-attachments.md)；完整仓库另提供[raw-format验证工具](skills/ecology-meta-extraction/references/tabular-validation.md)。

L2b工程验收通过：选定ZIP成员/表格/XML narrative的显式typed候选、历史绑定保留的复用和修正，以及本地候选评价输入适配；880双模式全量（无site有46项可选Pillow skip）、真实ZIP流程和独立SPEC/QUALITY均通过。前驱为L2a `b85ad3f`；本地提交与集成以[验收记录](docs/validation/2026-11-06-local-library-typed-closure.md)列出的外置Git收据为准。见[本批计划](docs/superpowers/plans/2026-11-06-local-library-typed-closure.md)。


## 本阶段验证

全量测试：普通模式 1016 项通过；无 site 模式 970 项通过、46 项可选 Pillow 跳过；均无失败/错误。80 文件完整包、11 条实际 CLI、迁移/worker 隔离和独立双审通过。本地提交与复验收据见 [S2c 验收记录](docs/validation/2026-11-06-screening-bridge.md)。这些是工程验证，真实科研取数效果将在用户提供材料后检验。

</details>
