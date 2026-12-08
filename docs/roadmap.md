# ecology-meta-skills 开发路线

## 当前能力（2026-12-09）

本轮六项改进已完成，实际开发与验收日期为2026-12-09；Git author/committer日期按用户要求设为2026-12-08，不改写材料或运行时间。分项证据见[完整验收](validation/2026-12-09-six-improvements.md)：

1. [评测语义分区](validation/2026-12-09-six-improvements.md#1-评测语义分区)：来源事实、派生身份与采用判断分开，历史错误保留。
2. [必须实际执行的集成检查](validation/2026-12-09-six-improvements.md#2-ci必须实际执行集成)：R/PDF/OCR专用入口拒绝skip或零执行；远程CI未运行。
3. [来源范围与统计身份](../research_pipeline/summary-table-workflow.md#opt-in-context-recipe-v2)：显式v2绑定单位/统计身份及三类计数范围，v1重放不变；来源绑定不认证科学解释。
4. [三篇新材料源读重放](../benchmarks/fresh-statistics-20261209/README.md)：保留参考92目标分母、72匹配目标及20项范围分歧；网页工具文本不代表原始PDF、扫描表或人工金标准。
5. [项目产物来源链](../research_pipeline/review-project-workflow.md#explicit-canonical-links)：三条精确保留祖先边可检查；不从哈希相同推断研究独立性或初始问题完成。
6. [四入口文档整理](../README.md)：简明启动、任务导航与[原字节历史README](history/README-before-2026-12-09.md)并存；授权内自主判断不新增统一人工批准前置。

科学资格仍需有来源依据、记录判断者和理由的评估；仅实际人类工作标为人工审查。所有已读材料后续均为暴露回归，新来源试跑不等同广泛准确率验收。历史README内相对路径以仓库根目录为准。

新增[v1独立组Hedges g（SMD）](../skills/ecology-meta-analysis/references/hedges-g.md)：合并SD、精确gamma偏倚修正、LS方差、实际R及方法一致的报告/图表；保留原生单位与无量纲SD单位。仍限定同一原生指标/单位、每情景每独立研究一个比较；不推断跨量表构念等价，成对/重复/聚类/共享对照/区组和v2 SMD仍不支持。既有ROM/MD方法保持；下方2026-11-15历史快照中的Hedges g未实现状态不覆盖本次扩展。

新增[来源绑定盲测登记与负例](../benchmarks/blind-validation/README.md)，保留家族新颖性未知、参考标签局限和真实共享别名错误。新增[原生PDF/OCR单元格候选](../research_pipeline/pdf-table-workflow.md)：坐标/字体/上下文和显式注记对应、保留原件与实际reader、候选重放和可选完整重跑。一个已暴露表格的72格/144个中心-SD数值逐项来源核对通过；OCR整表几何失败和首格漏±保持未知，不称扫描表普遍解决。后续仍需扩大新材料与OCR结构覆盖。

12月1日增加[原生Word合并统计表](../research_pipeline/summary-table-workflow.md)，复用原物理读取器，明确表头跨度、分组/时间、同格数值、统计身份、单位和n的来源范围。两篇已知来源68组Mean/SE，相对旧主表60组新来源记录；独立n未知，完整可分析统计组与新增主效应均0。保留单位关联首次失败、独立AI复核和修正版，数值不改写；[验收](validation/2026-12-01-complex-summary-tables.md)分别报告工具绑定和AI补充单位。

11月28日五项科学资格/设计方差/跨试验/方法与运行守卫已完成；11月29日调度优化三对小批次耗时中位数减少9.91%、单对500基本任务＋10裁决减少21.09%。这些控制器测量和两项试验的完整链路分别保留其范围，不能外推千篇真实论文准确率。当前完整入口、主表优先模板与支持边界以[README](../README.md)为准。

下一阶段优先用真实材料扩展表格结构与统计对应，保持单位基准、汇总层级与实验n的来源判断。尚未适配的扫描表/PDF复杂结构、别名/跨单元格单位对应和裸n跨列计数单位仍是缺口；有界读取成功不自动完成科学采用。

## 历史快照（2026-11-15）

最新完成[原始实验单位到主分析效应验证](validation/2026-11-15-raw-unit-primary-adoption.md)：完整直接DOCX表经来源支持的单位解释、完整成员和四种n分列，衔接既有ROM/MD/fullV。Lozano 2021仅为案例，147条汇总数值未新增；144 lnRR有主分析依据，144 MD为尺度敏感性，单实验不pool。23新测试/160项normal及-S、实际R和135文件移位包验收通过；旧原件/描述不改。

本轮[来源发现及跨问题真实验证](validation/2026-11-14-source-discovery-loop.md)已完成：独立发现实际目标再比较合集，required总体绑定、无损衔接与133文件便携；167相关检查及独立双审通过。6篇新报告/3问题交付597数值记录、1219目标的来源/缺项，498待定未采用。原件/首稿保护、当前版整包移位和链接回读通过；未声称准确率、正式推断或千篇科学处理已验证。

下一步仍由真实失败决定：将本轮通用采用路线用于其他问题/格式的完整原始记录，验证单位与n解释能否迁移；复杂轴/遮挡、单侧误差和缺统计继续按原件证据处理。DOCX有限适配不代表所有附件格式已支持，单实验不代表正式综述闭环。保留案例做回归，新增验收使用不同问题的新材料；不把案例数字、处理数量、末次/最低剂量改成默认规则。作者回复不是前提，主表继续优先，不以增加平台或统计菜单代替取数质量。

三个并列入口现均已实现：[检索](../skills/ecology-literature-search/SKILL.md)负责协议、书目、显式筛选及研究身份；[取数](../skills/ecology-meta-extraction/SKILL.md)负责本地正文/附件、独立双读、完整目标覆盖与主表；[分析](../skills/ecology-meta-analysis/SKILL.md)负责有来源依据的采用、效应量、R 模型、敏感性与代码图表。研究主表 Excel 是首个阅读入口，本地论文不以检索、作者回复或事先人工审查为前置。

v1 支持每情景每研究一个独立组 ROM/MD、明确 SE→SD、REML＋Knapp–Hartung；v2 支持同基准浓度单位和已知均值 CI 转换、同时间/土层共享对照完整 V、GLS/REML 多层工作模型及整研究剔除。完整匹配生物区组原始均值可计算 S 与 V=JSJ′；未知匹配/相关性仅作预声明 rho 敏感性。来源 SD/SE/n 与分析采用分开，已知技术重复不能通过改 n 补救。

缺失区组、任意相关结构/外部 V、重复时间联合方差、Hedges g、Meta 回归及自动偏倚结论仍不支持。主分析资格不等于跨研究合并资格；单实验只描述。有限工作模型、质量基准与小研究数的限制随结果保留，AI 一致和工程测试不当作人工金标准。

最近完成[新SOC批次验证](validation/2026-11-10-fresh-soc-primary.md)：6篇报告/12目标组，6作者Mean＋2图Mean；2独立试验实际REML＋KH，区间很宽。未知统计身份不补、条件n/区组rho仅敏感性。三页主表、完整V、实际R和移位复现已核验；85相关检查＋31实际R通过，2项原有ZIP断言失败在父版复现。固定[行为评测](../benchmarks/fresh-soc-20261110/README.md)明确无人工金标准。

## 通用自主目标（2026-11-11）

用户明确目标为无人监督完成正式meta分析，所有规则由研究问题与项目协议驱动，案例不成为全局范围。本轮实现[共享自主工作流](../research_pipeline/autonomous-review-workflow.md)和独立项目协议/目标闭环，复用现有检索、双读、设计/方差与R；不新增skill或统计方法。AI可在授权内自主决策，条件数值n仍按可执行合同仅敏感性。阶段验收及尚未达到的长期能力见[验证](validation/2026-11-11-autonomous-general-protocol.md)。

## 本轮收敛与后续边界

[设计](superpowers/specs/2026-11-10-fresh-soc-primary-design.md)与[分批计划](superpowers/plans/2026-11-10-fresh-soc-primary.md)保留分批记录。README已收敛为三个入口与批次模板，真实失败驱动交接/标签最小修补。下一批按新研究问题冻结指标、质量基准、深度及设计；优先增加独立且成套的来源，不凭更多文件、相关效应数或模型数量宣称科学能力提升。没有本轮授权外的待自动开发平台。

## 历史记录说明

下文保留此前阶段事实和当时路线，“当前”“继续”“goal active”“尚未实现”等仅描述相应历史日期，不覆盖上方现状，也不重新开启旧目标。完整旧入口按父版本原字节保存在[历史 README](history/README-before-2026-11-10.md)，其内部相对路径以仓库根目录为准。

2026-11-08阶段进展：完成Ullah20指标覆盖与Chen酶指标独立双读，主表114Mean（72作者/12图估/30原始描述）、30描述SD、36n；与前表相比+54Mean，其中首次结构化36组。现有工具足够，仅澄清按需指南，见[验证与剩余问题](validation/2026-11-08-coverage-enzyme.md)。当时效应量/统计综合尚未实现；此历史状态已由上方当前能力更新。

前阶段检索、研究身份与目标表对应的工具/两篇基线验收见[计划](superpowers/plans/2026-11-08-research-alignment.md)与[验证](validation/2026-11-08-research-alignment.md)，该基线60Mean不作为最新成品数量。

以下历史基线核对日期为2026-11-06。状态来自Git及对应计划/验收，不把计划勾选等同于科学准确性证明。

## 历史：最近交付：真实材料提取与复核改进

新一轮有限[R1–R4 goal](goals/2026-11-06-real-paper-usability.md)完成：材料triage、DOCX结构引文审计、简明复核视图、入口按需加载和已知两篇的版本化回归。规划`35b46f4`，实现`150db3f`、`84ec1de`、`086b1a5`；最终普通1070项通过，无site1022通过/48可选Pillow跳过。完整86文件包、旧冻结产物可信重放和独立SPEC/QUALITY/终审通过；失败及修正保留。见[验收](validation/2026-11-06-real-paper-usability.md)。

原科学文件、Excel和封存首稿不改，图像估读/作者值/历史处理分开，未知n和统计身份继续待研究者确认。千篇调度/新OCR不恢复，效应量和统计综合属于下游独立分析。下文按时间保留的goal active语句是历史，不代表这些广泛目标重新开启。

| 阶段 | 已完成范围 | 提交 | 验收与边界 |
|---|---|---|---|
| 设计 | V1→V2→V3累加范围 | `7a8c4cf` | [原始设计](superpowers/specs/2026-11-02-ecology-meta-extraction-design.md) |
| V1 | 正文/表格字段、来源哈希、JSON/CSV和复核状态 | `a792374` | [V1](validation/2026-11-02-v1.md)，22项历史测试 |
| 真实试测 | 3篇、25观测，40个指定mean/SE单元格核对 | `b092b13` | [试测](validation/2026-11-02-real-paper-pilot.md)，AI参考而非人工金标准 |
| V1.1 | 设计/采样/分析n分级、逐页引文审计 | `89c4cce` | [验收](validation/2026-11-02-v1.1.md)，47项历史测试 |
| V2.0 | 线性坐标取点换算、裁切和QA | `9a70cdf` | [验收](validation/2026-11-02-v2-linear-digitization.md)，65项历史测试 |
| V2性能 | 独立图试跑与耗时；暴露遮挡/CI错误 | `0043796` | [性能](validation/2026-11-02-v2-performance.md)，失败证据保留 |
| V2.1 | 逐侧可见性、CI百分数与引文核对 | `c88efed` | [验收](validation/2026-11-03-v2.1-endpoint-ci.md)，78项历史测试，非自动视觉识别 |
| V2.2 | 显式正文/图形关联、可移动复核包 | `bd4eb85`、`f4ea26a` | [验收](validation/2026-11-03-v2.2-review-bundle.md)，96项历史测试 |
| V3.0 | 公开附件发现、下载登记与包接入 | `e52eea3` | [验收](validation/2026-11-03-v3-supplements.md)，120项历史测试；5份ZIP只读目录 |
| V3.1 | 附件实际读取、定位候选、显式核对及可移动包 | B0–B4逐批完成，提交见日志/Git | [验收](validation/2026-11-04-v3.1-supplement-content.md)，196项测试；18候选/6身份未知，非人工金标准 |
| V3.2 | 不可变复核决定、新数据版本、两篇真实流程case | R0–R4工程完成，科学门槛pending | [验收](validation/2026-11-04-v3.2-review-closure.md)；两篇不同指标/临时目标，不充当同目标科学正例 |
| V3.3 | CSV/TSV、受限XLSX与候选新版本 | D0–D4逐批完成，提交见日志/Git | [验收](validation/2026-11-04-v3.3-tabular-attachments.md)；331项/真实格式，科学primary summary待核 |
| V3.4 | 批量job/恢复/worker、汇总、预测冻结、字段/线性图评价及空白标注包 | B0–B5/F 工程完成 | [最终工程验收](validation/2026-11-05-v3-final-engineering.md)、[独立使用](validation/2026-11-05-v3.4-b5-independent-use.md)；人工H pending |

截至基线的5包共有19条观测、21个open问题、6个blocking问题及10组原引文未决，全部analysis_ready=false。
“后续V2/V3”等旧文档语句描述当时阶段，不是当前尚未做过这些功能。

## 历史：当前有限范围

本地已下载的论文/附件是一级入口，在线检索不是取数前置。L0清点/配对、K0兼容与L1a工程验收已完成；L1a最终两full各750、新版实际迁根与独立双审PASS，Q1/Q2关闭，见[验收](validation/2026-11-05-local-library-pdf.md)。随后L1b本地ZIP父子链和L2实际候选复核；检索/筛选/规模/行为计划保留，不伪造权限或网络取得史、不修改原始文件。

新授权（2026-11-05）：已创建“可追溯检索与大规模提取复核”原生 goal；[总计划](superpowers/plans/2026-11-05-research-scale.md)覆盖 S0–S2 检索/导入/筛选、Q0–Q2 有界批次/恢复/封存复核/1000 合成规模，以及原 B/C/D。先不改旧提取 runtime；真实研究者确认/人工科学 H 独立保留。首批从严格协议和离线记录核心实施，尚未宣称千篇真实能力。

S0 已完成：冻结完整检索协议、规范CSV、原始字节/定位/未知状态和闭合可移动重放；24专项/583全量、独立双审及移根实例通过。见[验收](validation/2026-11-05-search-records.md)。接着 S1a 有界 API；RIS/独立 SKILL 注册和完整检索仍待后续，goal active。

S1a 已完成：39最终专项/622全量0skip、独立SPEC/QUALITY及两轮小流量live/移根通过；实际query报告1006而预算30，保留bounded，不宣称充分检索。见[验收](validation/2026-11-05-epmc-search.md)。L0a只读清点已完成：43专项/665全量476.552s/0skip、独立双审、4个真实PDF副本迁根核验通过，见[验收](validation/2026-11-05-local-library-inventory.md)。L0b显式配对也已完成：33专项/698全量479.625s/0skip、独立双审、迁根/缺件及1000独立合成来源配对通过，见[验收](validation/2026-11-05-local-library-mapping.md)。K0完整兼容已验收：706全量525.310s/0skip、8+33-S+7-S专项/双审及四条实物迁根通过，见[验收](validation/2026-11-05-local-library-compatibility.md)。接着L1a direct PDF、L1b本地ZIP父子链及L2实际typed闭环，不因PDF首批完成而缩掉后两项。

截至 2026-11-05，连续 V3 工程目标已完成并关闭；下面按时间追加的“goal active/继续”语句保留为历史过程。
用户已认可新一轮分批范围：[交付与评测设计](superpowers/specs/2026-11-05-v35-delivery-design.md)。
本批 A 已交付完整可移动发布包、CI 定义、README；559 项全量/7 项无 site-packages 包测试与独立双审通过，远程 CI 尚未运行。见[验收](validation/2026-11-05-v35-delivery.md)。随后 B 入口路由/完整示例、C 可重复行为评测、D 真实候选/实际人工基准。
尚未实现自动提取→复核调度器；操作上可跨论文并行，但首稿必须封存，assisted 核对与 source-first 独立提取分开。
旧 GOAL 不重新标 active，科学 H 不随工程完成升级。

V3.1的B0–B4已按每批开发、测试、审查、记录、commit收敛并完成；[旧目标](goals/2026-11-04-v3.1-completed.md)保留。
P0规划已在64b09a0交付；研究者随后授权连续执行，当前[GOAL](../GOAL.md)覆盖R→D→B全部工程批次，不在V3.2或V3.3完成时停止。
[总设计](superpowers/specs/2026-11-04-next-development-design.md)规定依赖/门槛，首批从R0–R1开始，人工H单独记录。
当前已实现的格式支持由实际5篇材料驱动；
没有遇到或不支持的格式明确列出，不能声称已全面解析所有Office/PDF。
并行用于独立论文/文件阅读和审查；共享契约、集成及最终commit由主流程负责。

## 历史：连续执行与后续路线

- V3.2工程交付后直接执行CSV/XLSX与批量编排；科学未决保留，不自动提升为分析就绪。
- 首轮评价面板10篇（5 dev/5未见held-out），既有五篇单独历史回归；R/D已读材料只能进dev。按覆盖缺口再扩到20篇，不事后把已读样本当盲测。
- H需实际人类参考/裁决，缺失时科学指标not_evaluable；工程完成与科学验收分开。扫描表/复杂图另做基于真实需求的设计。
- 单独设计效应量和方差换算、相关效应/多层模型、敏感性与偏倚分析；不凭当前提取包自动进入统计综合。
- 根据真实需要增加其他格式/数据库连接和安装发布；不默认push、部署或修改全局skill。

2026-11-04当前执行：B3汇总软件413全量/17 no-site及双审通过，四任务汇总281文件真move/offline通过；[验收](validation/2026-11-04-v3.4-b3-collection.md)。R完成度审计发现更正全生命周期缺证据，先补[更正批次](superpowers/plans/2026-11-04-r-correction-completion.md)，再核心十篇、B4评价器和B5最终验收。连续goal active，H pending。

更正补项后续验收：review1.1同对象新候选→显式旧决定引用→新accept/mapping→物化/导出闭环工程通过；435全量/22 no-site及独立增量双审通过，原quality两缺陷和失败保留。见[验收](validation/2026-11-04-r-correction-lifecycle.md)。继续十篇实际run、B4、B5/F，不关闭连续goal。

2026-11-05十篇实际run工程验收通过：[报告](validation/2026-11-05-v3.4-b3-core-ten.md)。9partial/1needs_input，815 AI未审notes、typed candidate/观测0；19来源物理完整+1 DOCX scope partial。592文件真move/offline与独立证据核查通过。继续B4A预测冻结、B4B评价器、B4C材料包及B5/F，不当作科学H通过。

2026-11-05 B4A预测冻结/验证、异质协议索引与lossless当前断言视图工程通过：462全量/27-S、规格质量最终复审及实际581文件迁移通过，见[报告](validation/2026-11-05-v3.4-b4a-freeze.md)。B4B0继承collector/兼容、B4B1 context+评价、B4C人工包、B5/F继续，不把archive当科学评分。

- 2026-11-05 B4B0：root474/39-S及双审、两实际旧产物current-trusted重放通过；详见[报告](validation/2026-11-05-v3.4-b4b0-compatibility.md)。跨工具producer P2明确转B4B1首项；工程goal继续。

- 2026-11-05 B4B1字段评价/来源context、P2入口修复通过；root506/31-S及实际617文件报告重放见[验收](validation/2026-11-05-v3.4-b4b1-evaluator.md)。继续B4B2公开图形预测接入/actual规则工程、P3帮助、C/B5/F；科学H未提供。


2026-11-05 B4B2：公开raster/categorical-X/linear-Y mean图形评价、严格actual规则/point-bound参考/混合provenance gate及P3帮助完成；root512 PASS369.279s、6-S PASS39.802s，最终规格/质量PASS。实际旧617文件报告兼容、新618文件273570149B报告真move/current10子进程重放、原581预测pins及1112 unique保护通过。先前规格三问题和质量synthetic-run问题已修复，失败窗口保留；actual H正例未运行，不伪造身份/批准/标签。见[验收](validation/2026-11-05-v3.4-b4b2-graph.md)。继续C标注包/B5/F，goal active。


2026-11-05 B4C工程验收：public kits/validate-kit、外置controller、两套独立闭合空白材料包、有限元数据/pin防泄漏和B1 split绑定通过。root537 OK404.962s无skip；全量-S537 OK344.835s/46Pillow skips；final005规格/质量及独立实物证据PASS。真实source-first36files4314924B、assisted617files274131725B，分别20原始来源/10协议，真move/currentCLI0+10children0，旧618报告10children0；4722原始+材料包paths哈希不变。保留SPEC两轮/QUALITY pin泄漏失败与修复、审计脚本路径/环境错误；实际H未造，原9partial/1needs_input/815未审notes/0typed不变。新增356有限Git记录+13当前instruction核对通过。见[验收](validation/2026-11-05-v3.4-b4c-kits.md)。接着B5独立使用/F，连续goal active，不push/install/deploy。


2026-11-05 B4C.1：真实独立合成forward首轮19+15未审notes/B3/freeze/None-eval通过，kits因B1有效pending别名不兼容失败；原部分结果/804移根文件/848完整树未改。新增严格四字段pending/absence兼容，拒绝审批/任意JSON升级；新增C423 whole113/47blob、old356不变=469、13当前指令及12显式tuple。root542 OK407.226s0skip，542-S OK347.149s/46Pillow skips；规格/质量/最终源码P2复审PASS。原200文件freeze直接生成12/212双包并真move/guardedcurrentCLI0+2children0；5852保护paths不变。见[验收](validation/2026-11-05-v3.4-b4c1-pending-gates.md)。继续版本化独立B5续跑/F最终证据，不冒充首轮即全通过/科学H通过；goal active。


2026-11-05 B4C.2：v002双材料包12/212交付通过，原V1评价报告因creator-local current名称变legacyC423而重放失败；两轮部分结果/848+255树/首稿原样保留。新增完整已注册创建者+物理文件闭包+对应输入身份授权的有限V1别名，未知/混合/错误创建者拒绝，普通无别名inert历史语义/V2不变；onlyvalidate_evaluation AST变，8guards不变。F7whole113/47blob、old469不变=582/13当前pin/14显式tuple核验。root552 OK473.693s0skip；552-S OK414.121s46Pillow skip，SPEC/QUALITY/最终源码PASS。原同SHA238文件报告当前guardedCLI2children通过；旧581/592/617/618最终代码重放及6154保护paths不变。见[验收](validation/2026-11-05-v3.4-b4c2-v1-replay.md)。继续v003只读独立验收及F最终证据/记录/提交；goal active/Hpending，不改首稿/报告骗过测试，不push/install/deploy。


2026-11-05 V3工程终验完成：实现cdddfe21，R0–R4/review1.1、D0–D4/D1.5/D2.5、B0–B5及F全部工程证据通过。552全量OK473.693s0skip；552-S OK414.121s46Pillow skips；最终独立SOURCE/EVIDENCE PASS，无已知源码/运行缺口。B5v003六条当前CLI/10可信子进程通过，原238文件报告同SHA/120988B、两轮部分结果/首稿/12+212空白kits未改；34scopes6219paths保护零差异。真实十篇9partial/1needs_input/815未审notes/0typed/0canonical/Hpending保留，软件通过不升级科学准确性。见[最终验收](validation/2026-11-05-v3-final-engineering.md)及[B5](validation/2026-11-05-v3.4-b5-independent-use.md)。最终记录本地提交后关闭native工程goal；不push/install/deploy/外部发送/统计综合。
