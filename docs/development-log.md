# 开发日志

## 2026-12-07 — 从既有方法包派生研究交付

在 `codex/skill-research-delivery`（基于 `c1b74dc`）新增标准库报告包装器：保留完整方法闭包，复用现有受信验证器，生成可编辑报告、独立计数、原生筛选分区、实际模型/留一记录与复现说明。缺失筛选和偏离声明保持未知；方法/主推断不支持的原判断不升级。执行资产须与已有结果精确SHA绑定，仅作数据保留，不执行其中代码。

测试先记录缺失API，以及绝对路径冷启动、数值CSV负数、JSON溢出、未选比较计数和无引文偏离声明的失败，再逐项修复；SPEC又推动修正缺失留一效应分母误作0。24项新交付检查、38项便携、17项入口、29项方法和35项原运行合同通过，独立SPEC/QUALITY通过。整体入口和分析技能仅添加条件交付链接，提取技能与权限档案保持。精确便携清单新增模块和指南；项目独立交付视图不评估初始问题是否满足。

真实D-v002试跑分别保留4来源、58效应、2声明试验和2模型，检索/筛选/偏离缺失仍未知，原方法及主推断不支持判断不升级。实际R复算两模型数值与原记录差0；176文件整包、实际闭包和内部项目指针仓库外移动，10条无site/实际R命令通过，模型JSON移位前后相同，51原方法文件和12执行资产均未改。最终跨功能复核验证整包hash、help和有/无分析移位重放。[分项验证与边界](validation/2026-12-07-research-delivery.md)保留精确证据；实际本地整合收据在提交后写入，不推送。

## 2026-12-07 — 独立组 Hedges g 的有限分析扩展

从main `e90c082` 创建 `codex/skill-analysis-extension`。v1新增SMD：合并SD、精确gamma偏倚修正和metafor LS方差，方向为处理减对照，保留原单位并明确无量纲SD单位；贯通来源封存、实际R、模型表、图轴和报告。每研究每情景一对比、相同原生指标/单位和生物学n护栏保持；成对/重复/聚类/共享对照/区组及v2 SMD拒绝，旧ROM/MD方法保留。

先保留prepare拒绝SMD和R错误correct=FALSE的失败，再实现与验证。最终完整meta矩阵114项（含实际R）、便携包38项通过，无跳过；203项历史兼容/authority检查通过。独立目视发现SMD敏感性图轴标题与底部说明重叠，新增PDF边界RED后仅调整SMD留白。独立质量复核又复现n2000的跨库log-gamma抵消差异，保留精确公式，仅SMD增加有上限的比较精度预算与可审计容差，超预算及超容差扰动仍拒绝；7项Python及5项实际R专门测试通过。完整包外移、删除示例路径、无site准备和R内校验、两次结果一致及来源字节不变。独立R参考先封存且实现者首版前不可见；20个数值变体最大差3.77e-15，3个无效域拒绝，三研究REML/KH与参考相符。另以100位Decimal/整数中心二项式核对较大n的数值误差，不把R双精度当精确金标准。已暴露真实PDF单对比仅敏感性/描述结果g=-0.517949、k=1，不制造主池或科学准确率。独立QUALITY最终无待修阻塞；新增合成示例/按需指南/精确便携资源，其他三个入口和原authority字节不变。[验收](validation/2026-12-07-analysis-extension.md)保留实际范围和后续整合记录，未提交或推送。

## 2026-12-07 — 有界检索续跑与来源版本更新

从main `f9dd563` 创建 `codex/skill-search-update`。Europe PMC续跑保留原捕获与原始尝试前缀，只接受可重放的显式累计额度扩展；真实分段时钟与模拟来源分别标记。新增包装器复用原生registry/screening：核验并封存当前来源字节，保留旧报告和决定，对变化的全文、题录、成员归属或协议撤销适用决定，不制造纳排或研究身份。精确便携清单新增四份资源。

22项续跑、39项既有检索、29项方法、16项更新、16项既有筛选及37项便携检查通过；独立SPEC/QUALITY分别复测。实际移动测试补出合法失败包校验退出码问题，保留RED并修复；并发增长/同长度篡改的有界读取也有失败复现。多次真实超时全部保留，次数封顶的后续实测取得第二页：2页2书目、状态仍为bounded，不称检索穷尽。真实PDF隔离副本检验仅全文决定失效，原件和旧检查点未变。171文件整包与成功捕获、原生registry及更新包仓库外两次位置的6条`-B -S`校验通过。[验收](validation/2026-12-07-search-update.md)保留完整范围、失败和限制；未推送。

## 2026-12-07 — 研究问题入口与独立阶段状态

从main `d146be7` 创建 `codex/skill-project-entry`。新增薄编排入口 `ecology-meta-review` 与标准库init/status/link：只保存问题说明、可选有界本地盘点、显式能力探测快照和既有契约链接；不生成研究身份、取数、采用或完整研究协议。恢复使用指定版本及原adaptive运行/预算，源文和三个原技能指令保持。独立链接不自动关联科学问题，项目推断为null，运行收据自己的结果单独保留。

17项入口检查、35项原运行合同和37项完整便携包检查通过；兼容性203项运行、202过、1跳过。移位无site实跑发现V2导入缺口，复用既有受信加载器修复。独立SPEC和不同QUALITY通过，推动修复内部软链接和畸形事件破坏其它状态视图，保留RED与首轮失败。仓库外167文件包执行8条冷启动/盘点/V2链接/再次移位状态命令，工程来源字节不变、状态对象一致。父控制器另以6份真实PDF/元数据文件检查只读盘点，并链接保留合成出处的已有证据Excel；不称新的科学验证。[验收与限制](validation/2026-12-07-project-entry.md)记录精确范围。父控制器续办最终提交和本地整合，未推送。

## 2026-12-07 — 环境自检与无Node基础XLSX

从main `44a3b20` 创建 `codex/skill-portable-runtime`，新增只读能力自检及标准库值表XLSX；既有证据导出器默认无宿主配置时使用basic，显式artifact配置失败仍报错。新包记录@2后端/渲染/重算出处，旧@1保留原字面回读合同；独立QUALITY复现并推动修复旧OOXML外观文本的兼容性差异。指令仅更新两份按需指南，旧认证函数与全部注册表字节保留，新增有限指纹。完整便携包也明确带入来源绑定盲测工具与公开元数据。

实际宿主导入发现OPC前缀兼容失败，单变量诊断后修复，原失败v1保留。独立核对最终v3的1193单元格、161来源链接和26包文件；32窗口覆盖8表目视通过，calcPr单独修正不改内容/样式。真实R发现并修复多余--args导致的库参数误读，正确识别显式库的jsonlite和缺失metafor，未安装/修改全局环境。59项当前检查及37项便携检查通过；[验收](validation/2026-12-07-portable-runtime.md)区分宿主PNG显示限制、原生Excel未测和值表未执行重算。源码、失败、脚本与收据均保留；未推送远端。

## 2026-12-07 — 原生PDF片段、显式OCR候选与物理上下文

从main `ad9d02f` 创建 `codex/skill-complex-tables`，新增有界物理单元格与上下文配方、原生字体/坐标片段、显式OCR估读、原件/reader/crop闭合包及可移位重放。原生Word汇总表和PDF/OCR在SKILL中直达。仅追加精确旧指令指纹与有限配对，旧注册表全字节前缀和认证函数不改。

独立SPEC/QUALITY推动补齐中性centre命名、禁止执行包内声明的工具、严格JSON/生成上限、运行中联合输出/时限守卫、完整reader元数据和全72项来源核对。实际PDF以官方云服务取得并匹配元数据校验和；72格144个中心/SD值与已保留HTML逐项一致。OCR72格不完整几何明确拒绝，首格漏±保持未知，不用原生答案修复。15项PDF、7项新兼容、5项旧盲测兼容及35项便携检查通过，最终独立29项相关复测通过；[验收与限制](validation/2026-12-07-complex-pdf-tables.md)保留失败和修复证据。未推送远端。

## 2026-12-07 — 新材料盲测登记、负例与对照身份保护

按用户“每项独立分支、验证后合入本地main”的要求，从 `59cbad9` 创建 `codex/skill-blind-validation`。新增来源绑定登记、留出污染检查和可信归档重放；显式支持范围内零目标的负例。独立SPEC/QUALITY发现并推动修复参考封存时序、输出嵌套、资源边界及相对路径重绑定问题。两份指令更新通过有限旧版本指纹登记保持可重放，旧认证函数与注册表完整前缀保留。

两篇新报告材料先固定问题/来源，再分别封存AI参考、提取、独立阅读与来源裁决。72组表格统计的216项Mean/SD/n与AI参考一致，另一篇表格范围内零目标。共同模板把不同零盐对照写成同一别名；来源裁决保留12组、24组别×收获层次及4个对照×收获身份，新增skill规则并实际前向复核。原参考自身包含派生标签限制，故完整保留较低的后续字面一致数、288新增参考差异与72条任务禁止采用造成的计分差异；不称科学准确率或复核因果效果。家族新颖性仍未验证。

26项盲测、44项计分、5项新兼容和33项便携检查通过。扩大189项历史兼容运行中的两项旧版断言修正后，当前对应7项复跑通过，另有1项R库未配置跳过；不把组合证据说成全套一次通过。详见[验收](validation/2026-12-07-blind-validation.md)与[真实试跑](../benchmarks/blind-validation/real-trial-20261207.md)。

## 2026-12-01 — 原生Word合并统计表与统计成套对应

main `736c4c3` 上创建 `codex/complex-summary-tables`，规划 `a19b786`、实现 `555baed`、修复 `ddcb96f`。复用物理读取器，新增按需适配器和指南；旧typed/raw合同、SKILL固定指令和统计引擎保持。支持连续多层表头、实际跨度与纵向合并链、完整组合数字、分开的统计身份/单位/n证据及新闭合来源包。配方由Agent生成，原件、未知和分析采用分开。

SPEC001以合成反例发现计数前缀误取、竞争队列借n和外表文字充当单位，先保留HOLD/RED，再收紧完整计数、有限同队列范围和完整指标(单位)标签；SPEC002与不同QUALITY001通过。26项新检查加49项旧相关检查75项通过；扩大115项回归最初114过/1旧失败，在未修改父版复现。独立核实注册表与完整736基线字节一致，修复仅测试中的过时计数/尾部位置断言，改为固定Git基线SHA与所有定义字节核对；最终115项67.092秒通过，无跳过，原注册表和授权pin未改。

两篇历史已暴露材料作真实回归，源文参考先独立封存，首稿与失败不覆盖。68组Mean/SE与AI参考的数值/指标/处理/原表时间/背景一致；与旧来源主表相同物理格8组，新增结构化来源记录60组。单位复核修正ER叙述括号与不充分每株分母绑定，保留v001失败、v002/v003及v004修正版，原数值不变。适配器直接绑定46格单位，18格另列AI复核补充，主表64格有单位、4格未知；n均未知，新增完整统计组/主分析效应均0。155条参考引文实际定位核对；不称人工金标准或未见论文准确率。

153文件完整包与两个v004来源包在仓库外、禁止访问原仓库、无site环境下重放，18数据文件不变。原main754文件、提取首稿18文件、独立参考11文件及历史原件/工作簿保护通过。先交三页可编辑研究工作簿，保留实际单位、队列解释、未知及来源；完整过程和限制见[本轮验收](validation/2026-12-01-complex-summary-tables.md)。

用户最后指定保留四个提交：前三个日期12月1日不改，最终整合提交的作者/提交者日期均设置为 `2026-11-30T12:00:00+08:00`，说明使用用户给定的“data: 2026-11-30，记录11月30日下载批次”。实际开发/验收日期仍为12月1日，Git日期不改写原件取得史。收尾后本地快进main保留全部四条，不Squash、不push；最终提交号、日期表与回执保留在本机本轮evidence中。

最终总体独立审查PASS，无未解决项；另独立回放两个v004包并对全部68条交付字段核对，工作簿说明和保存值均复核。主表68个数值Mean/68个SE、136原小数格式、68原始组合词面和204个来源链接通过回读，三页九处渲染检查通过。原件和测试记录保留，分支/工作树不清理；本地合并后的定点结果由合并回执另记，不与原115项相加。

## 2026-11-29 — 调度性能合入本地main

用户追加授权合并并保留开发/测试记录后，main从 `6bc62fa` 快进到 `e3031dd`，保留规划 `b7f41a6`、实现 `126c0aa`、性能验收 `e3031dd` 三个原提交。合并后在main执行117项调度/恢复/压力与打包检查，58.481秒通过，无跳过；此耗时是正确性检查，不是新的性能对照。

合并前登记本轮开发目录70892个文件哈希，合并后全部一致；历史原件/参考/首稿/工作簿/旧批次保护检查通过。保留 `codex/adaptive-runtime-performance` 分支、隔离工作树、完整两版代码包、各次测试和大小批次测量产物。仅追加本次合并记录，原三对小批次及单对500基本任务＋10裁决的性能结果不变；未push。合并回执、日志和保护清单在本机 `work/iteration-20261129-merge-main/`。

## 2026-11-29 — 调度性能：复用校验视图与减少复制

从干净main `6bc62fa` 创建隔离分支 `codex/adaptive-runtime-performance`；规划 `b7f41a6`、实现 `126c0aa`。30份合成材料剖析定位重复状态读取与深拷贝；只增加共享选任务辅助函数和私有建议视图、字节完全相同缓存的一次复制返回，不新增数据库、队列或科研规则。实际预约仍锁内重读，来源/运行版本/预算/容量/围栏与最终报告、截止检查保持。旧项目使用原完整代码包，禁止自动改写指纹迁移。

新增6项、加强1项测试；定点7项先5处预期RED，再7项GREEN。84项调度恢复压力回归及33项便携包检查通过；独立SPEC另重跑84项并作历史变化/默认接口探针，不同QUALITY另8项通过，无修正项。全部执行留存，重叠测试不累计成独立数量。

冻结两版151文件包，三对顺序交替运行，每轮30份合成材料、E30/R30/A3、285事件：driver中位数28.195584→25.400630秒，减少9.91%。另单对250份材料、E250/R250/A10、2300事件：driver709.588668→559.919697秒，减少21.09%；均最终活动0/模拟预留峰值8。全部读者字段（路径归一）、所选观察、派发/事件顺序、任务/文件数、未知用量一致，代码包字节不变；不拿旧697秒重叠负载长测作速度基线。[性能验收](validation/2026-11-29-runtime-performance.md)保存协议、逐次时间和范围；单对规模确认不作稳定速度保证。本轮没有新增科研数据或R拟合，也不认证真实论文准确率、模型调用速度或正式无人监督能力。

最终总体独立审查PASS，无修正项；后续仅勾选计划、记录收尾及提交。再次剖析同任务确认status575→448次、项目加载891→764次；751个原main文件及原件/参考/首稿/历史成品保护通过，README65个本地文件链接、代码围栏和原流程图核对通过。分支与隔离工作树本地保留，本轮不合并main、不push；最终提交号与完整回执记在本机closeout记录。

## 2026-11-28 — 五项能力最终本地验收

五个功能提交已按顺序本地合入main：A c8f9042、B 6c9784f、C 323c4ff、D 8d7b21a、E 8d1f7d4；规划5ec4626与最终验收元数据另记。每项独立分支、SPEC后不同QUALITY，原首稿、失败反例和历史版本保留，未push或安装依赖。

联合239项检查含实际R通过（139.183秒，无跳过），合并后的main另51项通过（35.518秒）。新的总体独立审查PASS：另17项跨阶段检查含实际R通过，无跳过；151文件/150清单项的当前代码包在原仓库/原件不可读及无关cwd/PATH下-B-S回放，97文件不变。7份冻结E代码绑定联合测试；全部36份功能变更在总体审查时与stage5现行树一致，后续收尾仅改本段、README状态和计划勾选。

保护检查覆盖9321旧文件及本轮原件、读者首稿、独立参考、四版C来源包、两版工作簿、D与E首轮/最终/归档产物，全部通过。最终准确提交号、测试与保护摘要留在本机final-integration.json；分支/工作树保留。仍不把两项真实试验或500个合成基本任务当作500篇真实论文科学准确率、正式综述充分性或原生Excel/远程CI的验证。

## 2026-11-28 — 正式分析能力E：原项目预算与有据续跑

D合并8d7b21a后创建codex/batch-runtime-assurance，薄守卫复用原协调器/选择/锁/恢复协议。起点、累计预约与派发历史、绝对截止时间保留；未知宿主状态和未登记的孤立意图阻止新派发，缺失用量为null，补报不重复累加。显式新策略不重置历史，不新增队列或提供方SDK，也不改变提取指令/原项目格式。

真实进程测试覆盖预算争抢、同inode锁释放、跨截止时间与控制器中断。SPEC实际复现孤立尝试被误报完整零用量，保留HOLD/旧代码与中断前长测；仅修复3个报告表达式，重新冻结并跑完整新长测。最新51项定点/打包和-B-S成套移位通过；root239项联合检查含实际R全部通过，无跳过。独立SPEC003与不同QUALITY001均PASS，分别核对全部2300事件、最终deep与所有23047文件；本地提交/快进另存回执。

新长测实际E250/R250/A10，共510个合成任务、2300事件、最终活动0、模拟预留峰值8；23047文件/64180630字节。外层697.07秒、driver696.971秒、原协调器668.897秒，重叠联合回归不作隔离性能对比；全部510用量未知、真实模型调用0，不冒充500篇真实科学验证。[E验收](validation/2026-11-28-E-batch-runtime.md)记录适用边界。README主表/启动模板/工作流在前，历史验证归档在后，保留三个skill入口。

## 2026-11-28 — 正式分析能力D：复用来源记录的方法检查

C合并323c4ff后创建codex/review-methods-assurance。薄assess/validate复用已评估run、原生检索/筛选、identity重建与A资格；明确报告→实际源SHA和目标→评价对应。未知不默认低风险，不以付费墙作科学排除；已阅读但未报告的细节可保留明确假设的采用。多目标只评价相关论文，已排除或未选择的身份未知留在审计；跨库本地q1通过明确SHA边对应不同总协议ID，原始策略/编号不改写。

初始144项相关回归通过；SPEC发现未引用资格/空目录闭合P2后保留HOLD并修复；别名过严的真实双库反例亦留存。QUALITY再发现身份包同名清单遗漏后保留HOLD并修复通用库存函数的上下文；最新29项D/32项bundle共61项通过，SPEC004完成最终独立复核；不同QUALITY002亦PASS，独立5项定点测试、3项身份闭合拒绝与真实外移重放通过；保护检查通过，本地提交/快进另存回执。没有新公式或重新拟合R。

真实D-v002复用C的58比较：A来源资格true、独立试验2，D记账true但正式方法/主推断false，缺少评价与全面方法不误报成原统计失败。51文件外移以当前代码-B-S/外部SHA验证不变，旧v001与C793文件不覆盖。[D验收](validation/2026-11-28-D-review-methods.md)列出声明边界；科研主表仍优先交付。

## 2026-11-28 — 正式分析能力C：两试验真实来源与完整交付

B合并6c9784f后独立分支codex/real-multistudy-validation。冻结问题与原件，source-only独立E/R、源裁决和单独AI参考依次封存；新增Chen与已暴露Lozano各一试验，94组Mean/SD、758成员、78唯一比较，lnRR/MD共156效应，6套58效应/k2情景、12实际模型及12独立R复拟合。196个raw/prepared科学文件和完整V逐项核对；不同土壤情景与重复Lozano不增加独立k。4个对照候选标记的交付修正在打开参考后进行，数值/选择不变；不声称全新两论文盲测或人工金标准。

v001森林图重叠P1先保留失败证据；通用分页仅改变布局，4项新布局和102相关实际R/公式检查通过，真实6幅各40+18行，共12PNG。v002 QUALITY又发现案例顶层原件未与协议/内部快照再次绑定P2；原HOLD、v001/v002/v003不覆盖，v004以共享机械校验绑定原件、成员/数值、分组、单位、配方和B选择账本，10项针对反例/正例通过，全部科学值/CODE保持不变。最终独立SPEC004 17项与不同QUALITY002 9项自有检查通过，无遗留P0/P1/P2；原地84.926秒、禁止17个原路径的外移重建89.530秒均通过22包及全部科学数值检查。root保护检查通过，本地提交/快进回执另存。

先交四表Excel94/156/12/758行，原g/mg、分母、作者模型n未知、用途和风险可见，188转换公式、1114相邻core来源链接、全表回读与6处渲染通过，未测原生Excel。两项试验的REML区间宽且跨0，不构成正式系统综述/可靠总体结论或千篇无人监督科学能力。[C验收](validation/2026-11-28-C-real-multistudy.md)与[真实复现包说明](../benchmarks/formal-readiness-20261128/README.md)记录完整边界。

## 2026-11-28 — 正式分析能力B：完整原始表到设计方差

A合并c8f9042后独立分支codex/raw-design-routing。薄版本路由保留@1实际父creator字节，@2明确分层/处理子集/所有未选组、原生区组逐成员对应或调用方rho敏感性；完整raw→A资格→实际R/结果包闭合，可移位重放，原统计引擎/读取器不变。实现182项、SPEC115+36探针通过；QUALITY发现实际R CI浅历史缺父提交，原HOLD和可复现RED保留，仅增完整历史检出。SPEC002 18项、QUALITY002 138回归/30独立探针/17修复项通过，root16项实际R通过，无遗留P0/P1/P2、无远程CI声称。

已有小麦160行和64组Mean/SD逐项不变；48唯一比较×4个明确rho给出192敏感性行，16次受约束R/64情景均k1且无合并、无主分析。独立核对576完整V元素，三表Excel64/192/160行、416本机绝对链接与全表保存后回读通过；未测原生Excel，移动表不会自动重定位链接。区组身份、盆内算法和作者模型n未知保留，新增原始均值/主分析比较均0。[B验收](validation/2026-11-28-B-raw-design-routing.md)及本机2013文件冻结/首失败均留存。

## 2026-11-28 — 正式分析能力A：分阶段资格

用户授权继续提升科学判断衔接、设计方差、真实多研究验证、综述方法和长批次恢复。main2cf2cdf上创建codex/scientific-readiness，规划5ec4626；冻结726tracked/9321旧科学资料和上一轮成果，109基线检查通过。新增薄资格包/阶段清单和受约束现有R入口，原统计引擎/读取器不改；两个ID不能替代实验独立证据，作者模型n未知不自动阻断，技术重复与区组方差不能靠ready标记通过。[A验收](validation/2026-11-28-A-scientific-readiness.md)保留合成/真实边界和审查记录。新Chen原始CSV/PDF已取得；其他材料的单位/分母、处理版本或依赖未知单列，未当成合格新研究。

## 2026-11-27 — 五项迭代第5项：科学行为与真实原件

第4项d843108合并后创建codex/scientific-behavior-evaluation。新增标准库离线评测器，20字段、外部协议锚、独立参考/首稿、明确目标全集与错误采用/重复/错并/复核变化；不新增产品运行时或skill。SPEC001与QUALITY001首失败保留，修复物理自对比、协议链接读取顺序、超大n和原路径resolve依赖，最终40项及20个合成文件字节再生成通过，SPEC002/QUALITY002 PASS。root五项联合249测试含实际R，无跳过；[验收](validation/2026-11-27-item5-scientific-behavior.md)区分工程与科研。

五个实际功能提交53a71f8、a2f5d80、66dd94e、d843108、92b2557已依次合入本地main，之后主目录117项关键复跑通过；最终总体独立审查亦PASS。规划与验收元数据另行提交，完整实际整合号与旧资料保护检查在本机final-integration.json；不push、保留全部分支/工作树。

新原件两位source-only读者封存37/26文件，裁决先于打开独立AI参考。160原始行、64组Mean/SD，192数值断言与来源参考一致；原图轴每株分母由未知补齐64行，数值不变。一个实验、48描述性比较、0正式分析效应，保留RCBD/盆内算法/作者模型n未知，不等作者回复、不强行跑模型。先交两表Excel64/160行、128链接，保存/重算/渲染/独立回读核对通过；原生Excel未测。完整包142文件，真实评测仓库外-S拒绝旧路径访问后逐字节重放。旧资料/参考/读稿及各轮首失败保留，本地依次五分支提交合并、不push；实际hash由本机progress登记。

## 2026-11-27 — 五项迭代第4项：有界来源缺口恢复

第3项66dd94e合并后创建codex/evidence-recovery-policy。新增小的冻结来源/目标字段/项目预算及实际回调尝试记录；中断、不可用、模拟、失败、未知和原文未报告分开，不覆盖原件或既有尝试。补读缺成员的证据仍保留原缺项和analysis_adopted=false，完整性须重新经过旧raw资格检查。主入口沿既有来源发现指南按需路由，避免扩大固定指令闭包或增设调度器。[验收](validation/2026-11-27-item4-evidence-recovery.md)记录实际测试、便携和独立审查，不把调用完成当数据正确或真实模型调用。

## 2026-11-27 — 五项迭代第3项：科学兼容性与原值投影

第2项a2f5d80合并后创建codex/analysis-compatibility。新增问题驱动的九维来源解释、compatible/incompatible/pending门槛、原生统计保留及有限mg/g/kg投影，旧batch@1字节与统计引擎保持。显式鲜干/按株按面积反例不能用别名绕过；同实验的原时间/深度冲突不能靠去重隐藏。另允许通过旧数字格式守卫的XLSX普通数值分组代码，保留原词面，不推断剂量。测试、独立审查、实际R与移位情况见[验收](validation/2026-11-27-item3-analysis-compatibility.md)，不声称科学解释准确率或新真实多研究主分析完成。

## 2026-11-27 — 五项迭代第2项：实验身份与批次组装

在第1项53a71f8合并后新建codex/experiment-batch-linkage。新增source-backed实验注册表、显式选择、局部ID映射、按物理成员去重及可重放现有v2分析组装；报告数与独立k分离，待定/冲突不进入选定pool。合成两实验四效应已实际R，20新测试/153相关检查无skip，当前完整包138文件；[验收](validation/2026-11-27-item2-experiment-batch.md)记录边界、审查与首失败。旧统计引擎未改，不宣称已完成新的真实多研究主分析。实际feature提交/守卫本地合并由本机progress登记，不push；科学兼容性仍按下一项独立分支开发。

## 2026-11-27 — 五项迭代第1项：原生表格单位适配

规划80f8079；独立codex/raw-tabular-units分支，raw-unit-recipe@2复用既有XLSX/CSV读取及统计/采用/完整V。显式选中sheet，原生物理定位/来源及证据重放保留，旧DOCX v1产物全字节一致。123基线、132项-S相关回归、43项root普通模式和合成CSV实际R接口通过；当前完整包136文件，实际移位CLI通过。独立SPEC后fresh QUALITY，具体实际结果与限制见[验收](validation/2026-11-27-item1-tabular-units.md)及本机work/iteration-20261127/evidence。新真实材料访问缺口/鲜干与再分析限制保留，未宣称科学准确率或新多研究pool已验证。功能commit、main守卫式本地合并与保护结果据实记录，不push；后四项从合并main依次开分支。

## 2026-11-15 — 原始实验单位采用与共享对照V

新增一个薄DOCX raw_units适配与按需指南，旧raw描述和统计引擎不改。A0 2dcaec0、B1 6249f83、B2 c76bc60分批本地提交；[验收记录](validation/2026-11-15-raw-unit-primary-adoption.md)保留SPEC/QUALITY首失败、TDD修复和科学边界。23新测试，选定160项normal/-S分别通过，既有27实际R通过。135文件包和324成品真正外移，禁止旧case读取后重放raw/六分析及一次R；历史6920和本轮26原件/首审无变化。

Lozano 2021现有350完整成员、49组×3结局=147条汇总，均值/SD与旧描述一致；正面设计证据支持逐盆生物n7/14、作者实际模型n未知。144 lnRR主资格和144 MD尺度敏感性、6个48×48全V及单实验描述R已核验，无pool。主表Excel五表、来源/未知/AI采用分列、1252有效链接；六幅可读代码图。既有材料采用验证，无人工金标准或未见准确率主张，不等于千篇正式无人监督验证。最终根目录守卫/复验/本地整合和goal终态见本机evidence/local-integration.json，不push。

## 2026-11-14 — 来源发现 F本地整合

设计3e094f0、B1 eb68048、B2 b85dac5、进度08a0269、CI fe985be、真实验收24ca9f0已守卫52e父main、clean及668旧tracked/2446科学文件后本地快进；根21发现层＋43总体绑定/旧协议＋5精确兼容＋1移位包共70项复验通过，无跳过。统计引擎5文件不变，source/readers/封存/原参考/Excel字节未改；源代码和元数据各有本地提交，最终回执记录main与feature tree一致及保护结果。分支、工作树和全部首稿保留，无push/PR/发布。长期正式无人监督能力和498待定科学记录未被标成已完成；仅关闭本轮开发/验收目标。

## 2026-11-14 — 来源发现 C/F真实验收

6篇新报告覆盖干旱/微塑料/增温，2D/4H先按元数据冻结，H首读冻结b85版；4个fresh E/R上下文、独立原件参考、显式配对和whole-record回源裁决，保留所有早期首稿和完整像素/成员。最终597数值主表、3250来源、1219唯一目标，498待定及89范围外保留。Mean383仅249raw描述与134组均值视图，差值/median/未知不填Mean；未把原始行数变生物n，无完整自动主分析候选，未新跑统计模型。

真实拦住共享假校验tick、误锚轴、box中线、鲜干/单位/分母/时刻及安装cohort混用、pooled下传和技术重复n。来源SCI仍保留不确定性；H参考曾只枚举E/R文件名、未读内容，边界事件及后续参考修订都未掩盖。最终SPEC/QUALITY均通过，不当human gold或漏提率金标准。新增shared guide澄清全指标名、中心estimand、真实刻度即使一致也查源、主表/缺项去重及sidecar保存，未加新统计方法。

167相关代码检查无跳过；当前133文件包于真正temp以-B-S-E-s/PATH空、禁止旧repo/case/网络/外部进程回放六包，5拒绝探针通过且实际0禁用访问。JSON重投影字节相同；D457 raw/H100 raw及480成员、336字段、4闭合重算通过。私有辅助脚本有路径/输出adapter，原脚本字节保留，不声称无adapter直接portable。最终xlsx同SHA、158442单元格值/类型/公式和5663链接一致；原生Excel与R重拟合/跨平台未测。旧2446、91source、1390 stopped与整个readers/sealed/adjudication等保护零差异。本地整合/根smoke结果见上方F条目；实际回执位于work/source-discovery-20261114/evidence。

## 2026-11-14 — 来源发现 B3

发现已声明confidence_level摘要错误查找geometry单点行，而实际权威水平在完整报告顶层。先以95/90百分数合法摘要生成RED，再作5行最小对应修复；严格精确匹配CI报告，不把0.95改成95、不默认95，unknown null不变。未新增统计方法或图形类型。21发现层、30双读、21几何检查及独立SPEC后fresh QUALITY通过；控制者最终167项相关合成/兼容/便携/提取检查通过，无跳过。H首读仍保留冻结b85版与原首稿，修复不重写真实数值，后续以同一真实包新旧回放核查。

## 2026-11-14 — 来源发现 B2

B1 eb68048 后，b85dac5将三个入口经现有共享指南路由到source-first，不新增第四skill。可选discovery_required绑定真实resolution、问题、完整来源字节集合和显式目标对应；未知单位不伪造，旧无binding receipt不变。SPEC发现额外checked来源可跳过独立清点，保留RED后修成字节全集相等；相同字节的不同ID仍合法。映射是分析者声明，不宣称统计数值或实验独立回放。

新增2项明确便携资源，共133文件；52e精确57/41/42旧闭包及56有限配对，未知repin拒绝、旧creator与移位-S回放均保留。独立SPEC复验及fresh QUALITY通过，控制者77项相关合成/兼容/便携检查通过，无跳过。冻结b85dac5及包/protocol哈希后才启动4H数值首读；D已封存并另行回源裁决。未声称全仓库/远程CI或真实准确率提升。

## 2026-11-14 — 来源发现 B1

父main52e0752，隔离codex/source-discovery-loop；设计3e094f0。新增薄source_discovery：问题/原件冻结、各自材料/实际目标首读、显式来源配对、全集比较和whole-record回源处置；保留typed未知、完整首稿及geometry，V1只投影ID/引用/覆盖/路径。无案例指标/时间/剂量/数量默认。SPEC先发现四项反例（未知身份成套误计、未知geometry摘要过严、issue引用未投影、study语义冲突漏比），保留RED后修复；明确count_basis而非生物单位词白名单。独立SPEC复验及fresh QUALITY通过，控制者实际重跑71项（20新/51旧），无跳过。

跨问题元数据先冻结3问题/6新报告、2D/4H；取得91源文件、57规范可读原件、35原图与12已声明附件，两篇正文PDF受访问限制但全文XML/原图可用。D独立首读已停止封存；H尚未数值首读。此提交只完成工程B1，不宣称科学完整性、读数准确率或正式长期目标完成。旧原件/首稿保护，未push。

## 2026-11-11 — 通用自主协议 F本地整合

26f1504设计、a4978b1协议/范围闭环、83bf0bc三入口/精确兼容、f9f1174受控行为/验收已守卫f665父版快进到本地codex/v3-completion；整合后根35协议＋5兼容＋1移位包＋4实际R标签共45项通过，无跳过。630个差异外旧tracked、2201科学原件/首稿/旧交付不变；统计引擎5文件未改。最终代码和配对工件各自SPEC后QUALITY通过。三任务前后各28比较核心均通过，仅记录窄计划差异；没有真实论文准确率/正式长期目标完成声明。131文件便携包、移位实际R结果字节相同。全部工作树保留、无push；最后提交和保护/测试/范围回执见本机work/autonomous-general-20261111/evidence/local-integration.json。

## 2026-11-11 — 通用自主研究协议 B1/B2

用户明确长期目标：无人监督完成正式meta分析，研究问题/项目协议决定范围，既有论文只作案例。设计26f1504，代码a4978b1，入口/精确兼容83bf0bc；隔离父f6654b3，保护648tracked及2201原件/首稿/旧交付文件。三个入口共享按需自主工作流，授权内AI分析决定有依据/版本，未知来源事实和真实人审身份保留，条件数值n统一为当前可执行的敏感性分支。

新增薄的run_contract冻结项目协议与来源目标全集、处理状态、实际prepared/results身份：工作闭环与推断满足分开；不默认SOC、末次、最低剂量、二组或固定论文数；不修改旧search/V1/analysis格式。独立SPEC发现跨情景改时间的别名漏洞，先RED并保留HOLD，再按跨包/情景一致来源比较身份修复，克隆/乱序/改名反例与合法复用正例通过。独立SPEC及QUALITY代码阶段PASS，基线75、最终选定Python196、实际R31无跳过；两项历史ZIP断言失败不掩盖。

新非SOC实际R合成集成：雪覆盖对冬季土温，负摄氏均值按MD，效应2/4、vi均2、k=2、REML值3；移出仓库复制131文件便携包/闭合receipt后重新实际R拟合，完整results.json字节相同。不是新增真实论文取数或科学准确率。三类fresh计划行为试验前后配对记录另存本机behavior/；基线核心要求本来均通过，不虚构准确率提升。最终配对、整合及根复验见当前验收和本机evidence/。

## 2026-11-10 — 新SOC批次 F：本地整合完成

分批计划9989159、入口3a5833d、交接1e5efa5、模型标签e6ae270、固定评测8cb987b、验收文档3db6761，守卫父0851b77和干净状态后本地ff-only。根路径5项精确兼容＋4项实际R方法标签共9项通过（无跳过）；830payload＋清单共831文件验收，961个历史交付哈希保持，差异外627个旧tracked文件不变。最终模型/工作簿双审、公开评测双审和独立清单复核均通过。工作树、首稿、旧交付全部保留，不推送；最终提交和原生goal关闭回执见本机evidence/local-integration.json。

## 2026-11-10 — 新SOC批次 B/C：真实双读、分析与主表

完成6新报告、12预设SOC组独立双读，3D/3H先冻结；H逐篇新上下文，D01/D03各角色共读两篇，早期XML稿和补PDF版保留。作者Mean6/SD4/SE2、图Mean2；另2组中心±、2组中性图点身份未定。4个不同比较中H02/H03两独立试验主分析，实际REML＋KH且区间宽；D01条件n、D03未知区组rho及R整套图读数替代仅敏感性。没有人工金标准或500篇真实能力结论。[完整验收与限制](validation/2026-11-10-fresh-soc-primary.md)。

B1 `1e5efa5`明确5键交接/严格证据定位与精确旧包兼容，85检查通过、独立双审；C `e6ae270`按实际拟合分支修正报告/图标签，31实际R检查无跳过，两套真实结果JSON及合成12数字文件不变。公开固定评测保留未测token/费用/触发率为未知。有限扩大兼容检查发现的两旧ZIP断言已在父0851复现，不改旧断言。

成品三页Excel12来源/36公式效应/23模型/118V；输入响应与重新导入重算、109文件钉住、232相对链接及8预览独立审查。校验期间修正D01说明误继承及采样n标题，不改作者值。实际外移后prepare＋R重现，最终SCIENCE/SPEC与QUALITY回执、本地整合及保护961旧文件记录保存在本机 `work/real-primary-20261110/evidence/`。无远程CI或原生Excel运行，不push。

## 2026-11-10 — 新 SOC 批次 A0/A1：启动与入口整理

用户已批准先精简入口、同步现有能力，再以6–8篇新 SOC 论文验证完整取数和多独立研究主分析；父版本0851b77，隔离codex/real-primary-validation。A0范围为保护既有跟踪/交付文件、冻结研究与采用协议和分批计划；相关基线与保护结果以本机回执为准。这是启动时状态，后续完成结果见本日志上方B/C及验收记录。见[设计](superpowers/specs/2026-11-10-fresh-soc-primary-design.md)与[计划](superpowers/plans/2026-11-10-fresh-soc-primary.md)。

A1仅整理README、原样历史归档、路线图和本日志。新入口以三个并列skill、一份可读主表Excel、流程图和可复制批次模板为主；区分来源与采用、来源n与分析n、主分析资格与跨研究合并，明确有限v1/v2/区组能力及未知rho仅敏感性。旧README从父Git对象按原字节归档，不改历史事实；历史相对路径沿用原仓库根目录语境。未改skill、代码、统计方法或科学交付。本次文档检查与独立复核另留本机case/evidence，不将既有116选定/24根检查误报成本次重跑。

最近已完成的科学/工程结果仍以[2026-11-09验收](validation/2026-11-09-primary-adoption-block-design.md)为准：H06三个主分析比较仍属一实验、不合并；新增作者数值0，42来源组、14不同比较、18情景。作者回复不前置，访问缺口不当作科学排除，500合成调度不当作真实论文准确率。

## 2026-11-09 — 有条件采用 B3 本地整合

本轮B0 c62df0a、B1 121c36f、B2 4296735已在根codex/v3-completion本地ff-only整合；根71项（raw45/bundle19/新兼容7）及Python -S真实raw20组/3来源复验通过。交付XLSX与128文件完整ZIP保留；原文生物n未知，14条件采用n3不计新作者统计。2项旧ZIP断言失败仍披露，未跑远程CI或原生Excel；不push、不删除工作树。最终源码差异白名单、323科学文件、608跟踪文件与输出哈希等以本机evidence/local-integration.json真实回执为准；原生goal仅在回执完成后关闭。

## 2026-11-09 — 有条件采用 B2

P02新双读14土壤组/42原格与旧派生值一致，保留来源Repeat3、设计4、生物n未知；控制器单独采用14个n3，默认敏感性。原20Mean/20SD未新增/改数，原86列/172表头和40来源n空保留。同一第一页采用区直接显示依据、同单位/队列假设、风险、用途及AI身份。独立SPEC初103项、QUALITY发现可见N+P资格/浓度可比性遗漏后补B11/N列；最终SPEC108、QUALITY通过，无剩余P0/P1/P2。XLSX49,707B，SHA1c64d8fa…cfccc261；323链接、100旧payload、21新首封产物与128文件外移/当前工具-S回放均通过。原生Excel未跑，长Decimal预览限制与完整文件词面保留。科学原件/历史表未改，完整ZIP已核验；本地整合尚待B3。

## 2026-11-09 — 有条件采用 B1

入口短规则＋现有raw/target指南明确来源重复、未知生物n与研究者采用n；作者回复不前置，默认敏感性，明确技术重复反例不得采用。新受信前版本57/41/42精确清单、43旧authority/598pairs不变，新增50finite pairs和1creator；无新schema/parser/统计模块。新7测试先5FAIL/2PASS后全绿；控制器96选定正常/-S通过。旧三情景fresh首答2符合新合同、1缺采用分支；更新后3符合，正常来源n与技术反例不回退。独立SPEC/QUALITY无P0/P1/P2；完整兼容149/151，两原有ZIP断言在原根002ddd8复现且不改。B2新P02双读14组42格计算吻合，主表验收中。

## 2026-11-09 — 有条件采用 B0

用户批准把公开证据支持的有条件采用写入skill，不以作者回复为前提。父002ddd8，隔离codex/conditional-adoption；603个tracked和323个科学文件已冻结，原raw45项通过。旧skill三情景fresh首封：未定义生物单位的RepeatN3只交付描述与空n，没有形成分析采用记录；技术重复反例拒绝、明确生物n正常使用。旧版已没有要求作者回复，不能把这一点虚报成新修复。计划采用入口短规则与现有指南；一指令hash有限兼容，不新增schema或统计模块。P02新版主表尚未生成。

## 2026-11-08 — 全覆盖与酶身份 B4

新版v002沿用86列顺序/12实际组，按用户确认只改9个目标表头/单位元数据格，原模板/源EC/数字不改。主表114Mean/30描述SD/36n共180结果格，上轮72格，增加54Mean/30SD/24n。54新入主表Mean含36本轮首次结构化（12作者NO3-N/NH4-N、18AG/BC/BX原始描述、6MBN图估）与18历史已有首次入表（BG/NAG原始12、MBC图估6），不相加重计源组。72作者/12图估/30原始描述分开；原始描述n空，SE不转SD，LAP/PHOS及Chen24中性酶对不提升为可比Mean。

独立原件/高精度原始算术/保存成品终审PASS。200来源行、312原始tokens、40覆盖行、261相对链接、9原件哈希/字节及4完整几何包重放通过。v001的144数值格和全部原值字段不变，v002另36格由两项明确用户答复解锁；审批定义不作数值人工接受。修复v001平铺几何JSON只是审计副本的交付限制，v002保留完整原包；未新增公共工具。154选定检查、独立小范围skill试用、回读/重算/XML及渲染通过；PNG对数值样式文本的缩略不作精确token依据，存储/回读核对完整。未实测原生Excel点击、未做统计综合就绪或模型准确率证明。[验收](validation/2026-11-08-coverage-enzyme.md)。保护595跟踪/2419历史和旧工作树；最终B4提交/根目录验证与goal关闭回执另存本机，不推送。

## 2026-11-08 — 全覆盖与酶身份 B3

真实阻塞均可用现有读取/原始汇总/几何/双读工具完成，没有新增Python模块、依赖或schema。只澄清按需目标表指南：从原始目标字典补完整覆盖；源事实和项目对应分开；同一显示统计组不跨作者/图形/原始队列借Mean/SD/n；重复列与旧数据不重复算增量。独立小范围skill试用从原PDF保留PHOS名称、底物、EC和已知单位，目标酸/碱映射单独待定；非行为准确率基准。

来源裁决发现首稿将部分“匹配用户目标”的AI判断写进reported字段。四份首稿和selection保留，在新呈现输入v002中隔离42个Ullah与96个Chen项目断言到mapping-notes，保留原声明和证据且全部来源字段/数值不变，改变条目重置未审。对原记录的选择不等于作者作过这些项目判断。

选定测试154项通过（目标21、raw28、dual30、delivery13、geometry13、原提取18、路由12、完整包19），不是全仓/远程CI；113载荷完整包重建。旧42与新78原始队列共同42的mean/sampleSD逐值相同，新36队列与新增12作者Mean有12组重叠。用户随后确认N质量基准与NAG名称/底物定义，原始源EC/数字不改，新定义和9个显示表头/单位元数据格改动另记，v001及初始待定计数保留，v002按确认纳入候选。成品与最终增量待B4核验。

## 2026-11-08 — 全覆盖与酶身份 B2

Chen两名新读者从相同PDF8页与整个DOCX独立读取后封存，48酶指标覆盖全部保留；BG/LAP/NAG/AP24组中性中心和24括号数逐值一致，AG/CBH/XYL/Urease24请求槽在所供材料未见实测。独立来源裁决复查全文及S1：S1无适用mean/SD/SE定义；Table1土壤性质mean/SE及S3向量mean/SD不能跨表继承。每gSOC不能直接写每g土，边际组也不借用交叉设计n。酶Mean新增0，原48个土壤性质Mean保持，中心/括号原数仍可查看。

原文NAG EC3.2.1.50与β酶名称、模板3.2.1.14分别保留；原文AP明确acid EC3.1.3.2，模板3.1.3.1及宽泛acid/alkaline名称不能覆盖。双方封存后查[IUBMB 3.2.1.14](https://iubmb.qmul.ac.uk/enzyme/EC3/2/1/14.html)：该码是chitinase；Ullah的旧[3.2.1.30](https://iubmb.qmul.ac.uk/enzyme/EC3/2/1/30.html)已并入3.2.1.52，而Chen的[3.2.1.50](https://iubmb.qmul.ac.uk/enzyme/EC3/2/1/50.html)为alpha酶，不能机械把所有EC差异当同一种问题。外部分类不回写原作者声明或补统计身份；此时NAG目标定义待用户选择（后续确认见B3）。机器引文审计的换行/字形视觉项保留，独立原页语义复审完成。无新运行时功能。

## 2026-11-08 — 全覆盖与酶身份 B1

两名Ullah读者分别读取19页PDF、3DOCX、2JPG与XLSX4张表，先停读封存再比较；120个目标组合全部保留。作者文本Mean/SE24组（SOC/TN/NO3-N/NH4-N），此前12组；13分析物×6处理季节有78组原始队列/312唯一数值成员，此前42组/168成员，新36队列中包含与新作者值重叠的12组，不相加虚增。48个MBN/MBC重复单元格只保留一套；E/R选择不同重复列但原始token与数值完全相同，独立ZIP/XML/有理数复算通过。正文Table1为测定元数据，不能当取数表；实验前availableP不能复制到6处理季节。

Figure1明确mean/SE/n4，完整两套独立取点32可见标记统一原页后最大坐标差<2px；按来源分辨率选择E完整两包，隐藏端点保留。Figure2对照活动中心身份未定，且LAP对照季节与原表冲突；不反推处理值、不交换标签。原始行身份/独立性未知，描述mean/sampleSD不借用图n。N基准与NAG定义已发具体研究问题，未答复先保留候选。无新增运行时模块，补充按需对应指南防止部分覆盖被当全文缺失、已知单位被映射不明抹掉及跨来源混配。原目标21、raw28、dual30、delivery13、geometry13相关回归通过（105项选定，非全量）。新主表成品与实际入表增量在B4验收。

## 2026-11-08 — 全覆盖与酶身份 B0

用户批准先补Ullah2019其余指标的实际覆盖，再对Chen2019酶名/EC/测定、单位分母及中心/误差身份进行独立双读，原生goal开启。父2633b5f，隔离codex/coverage-enzyme；595跟踪文件与前轮2419个历史文件冻结，Ullah7/Chen2原件副本逐字节核验。复用现有完整工具包，不强行新增模块；当前原件读取与增量结论均待验证。[计划](superpowers/plans/2026-11-08-coverage-enzyme.md)。

## 2026-11-08 — 研究对应 B4

Chen/Ullah从原PDF核验报告身份、研究范围与目标原表。复用既有V1数值，Chen48Mean、Ullah12Mean/12SE/12n按当前目标对应；新Excel保持人工86列/双表头，主表12行/60Mean+12n，全部SD空；原值页保留408投影格。新增Mean0，不称新盲提取。原模板Urease单位未知和未纳入本轮的Ullah其他指标范围明确；四个真实错误映射保留空值和原因。

177项选定测试通过，独立规格/质量发现已修复；两个入口快速校验与113载荷、真实外移回放通过。独立原件终审核对全部主表及原SE/n，Excel存储/回读重算、413相对链接/3源哈希和预览检查通过；未测Excel应用交互。终审另发现首DOI试跑协议残留示例字段，保留原捕获/Excel v001，用真实新协议实际再查2条、生成recall-doi-v003和Excel v002，独立重核通过；主表XML/数值与v001不变。各次失败及全部版本留存，不用2/2定向查找宣称主题检索召回提升。[验收与限制](validation/2026-11-08-research-alignment.md)。最终B4文档提交、本地守卫快进、根检查和goal关闭见本机evidence/local-integration.json，不推送。

## 2026-11-08 — 研究对应 B3

新命令/按需参考进入原有两个skill导航与完整便携包，无新增skill、服务、producer或信任注册表。新增路由/移包测试与精确四文件清单，实际114文件/113载荷逐项核验，原58个提取skill文件及41Python不变。路由12项与完整包19项通过，两个原计数断言109/110按四新增资源改为113/114，原失败保留。实际两种召回/身份结果及两篇目标表包共4包，复制到仓库外，-S/无PATH工具/无PYTHONPATH离线回放；两种审计输出逐字节相同。首个外移试跑因macOS /var符号链接被拒，改用真实/private/var路径通过，未放松来源路径限制。两入口快速校验通过。最终真实主表与源页/成品复审由B4记录，不把便携检查当科学准确率。

## 2026-11-08 — 研究对应 B2

新增目标表工具，来源V1逐格核对四元组、汇总层级、指标、统计键和单位；保留全部请求行列、原始候选、单位等价声明理由及可重放相对来源。SE不转SD、TDN不作DON、边际不填联合；分析n用n显示并保留count_unit/scope。真实Urease目标单位未定触发null支持，保持空列不造单位。独立审查发现负数CSV转文本、n误用指标单位和大证据导致自身回放超限，均保存RED并修复；JSON/CSV统一32MiB发布前限制，超限不发布。21项新测试、18项原提取回归及独立规格/质量复查通过。Chen360格保留48Mean，Ullah48格保留12Mean/12SE/12n；4个明确错误映射留空。数值来自既有来源数据，新增Mean为0，来源抽查及最终Excel另在B4验收。[操作](../research_pipeline/target-table-workflow.md)。

## 2026-11-08 — 研究对应 B1

新增search_audit离线召回/身份检查，复用CSV/RIS/EPMC原捕获回放，保留实际失败/截断与外部回执。显式报告/研究多对多、possible/unresolved和来源副本，不按DOI自动认定实验。19项新测试及CSV24/RIS25/EPMC39既有回归通过，独立规格与质量审查无开放阻断。真实60条历史有界结果中两篇未收到；一次定向DOI查询2条命中仅作元数据见证，不宣称主题检索充分。真实题名末尾单个句点曾触发两处误冲突，保留初稿并TDD修复为0冲突；原题名不变。旧producer与历史产物不改。[操作](../skills/ecology-literature-search/references/search-audit.md)。

## 2026-11-08 — 研究对应 B0

用户批准能力提案第一阶段并要求原生goal、分批开发/测试/提交及真实材料验证。起点76f0a47，独立codex/research-alignment工作树，冻结587跟踪文件与前次Chen716文件哈希。现有search_records24项基线通过，计划限定两个小工具与现有skill按需接入，不改旧producer/信任表、不增加统计模型。[分批计划](superpowers/plans/2026-11-08-research-alignment.md)。尚无本轮新数值或检索充分性结论。

## 2026-11-08 — Scholar Harness 全流程能力盘点（提案）

按用户补充方向查看官网并对照本地包和现有两个 skill，形成[能力整合提案](superpowers/specs/2026-11-08-scholar-research-integration-design.md)，覆盖检索、研究身份、取数、复核、偏倚/可比性、效应量、统计综合及报告；高阶 Meta、文献计量和语义检索按需纳入。区分方法规则、依赖 DSH 的业务代码和未验证产品介绍，保留当前主表优先与独立双读。README 明确当前能力与后续规划；本次仅文档盘点，无新功能、新原生 goal 或新论文取数，不修改既有运行产物。

## 2026-11-08 — 有范围的数据整理 B3

Chen原文/附件两位新读者独立封存后对照，54对正文Mean/SE及24对S1中心/括号相同；48个边际主表Mean与上版逐项相同，新增可用Mean为0，仍94原始中心。共享背景实际只改6条描述、280条不变，错组/冲突/批量SD三负例拒绝，未改科学数值。160条设计n分歧按原始3重复/9采样单位分别解释；新稿全部分析n未知，上版40条联合理化分析n=9不再推定，采样数保留，主表n上版本就空白。

旧点位固定回归新增两处各1px窄柱建议；新原件双读3个AVP标记差3px，回原图选择2个提取者完整图组与14个复核者图组。最终13个中心全精度变化含独立校准差异，不能归因算法或提升Mean数量；TP最大约0.00605g/kg、AVP约0.0565mg/kg。图/S1身份和隐藏端点继续未知。新Excel保持86列/3视图，172表头单位格、48公式缓存、94原值、96链接及回读重算/渲染通过，独立成品审查无发现。原581跟踪/526历史文件哈希保持；代码/规则经210项聚焦测试和独立审查，完整包109载荷核对通过。B0计划14b4d2a、B1 f057f01、B2 8f9f500已提交；B3文档及守卫整合/根目录回执保留本机，不推送。[验收与限制](validation/2026-11-08-scoped-group-extraction.md)。

## 2026-11-08 — 有范围的数据整理 B2

现有figure_pick_assist增加窄柱内侧2–3px支撑的保守退路，原宽支撑优先、多线/冲突不可覆盖，误差帽和未知端点行为不变，无新schema/模块/依赖。两方向窄柱带中轴线和部分宽臂支持均有实际RED；15辅助取点、10点位复核、13几何、8图包专项通过，独立规格/质量复审通过。旧Chen16中心开发回归仅TP/AVP的J05新增各1px建议，未作科学采用，旧包哈希不改。当前全部210项选定检查通过（59.333秒），包括本轮共享/图形、既有双读/Excel、有限版本及完整包；非全量测试。B3两名原件读者运行，尚无新数值成果结论。

## 2026-11-08 — 有范围的数据整理 B1

在现有extraction.py增加apply-shared：显式四元组目标、注册来源证据、同值保留、冲突整批拒绝、改变后重置未审，输出新V1并记录protocol分配理由。只增加现有入口，不建新schema/模块；原先结构校验的来源路径在检查前规范化，使新输出目录的相对路径可预校验。任务边界与数据对应补入两份现有指令，历史保护/独立双读不变。22项新测试有实际RED，功能及旧提取/V1.1/交付62项通过；有限兼容38通过，精确父版57/41/42及46对关系登记，旧33authority值不改，独立规格/质量复审通过。完整包17检查通过；后续说明文字更新随最终聚焦批次再验。

一次额外广兼容尝试触发了既有测试中历史producer的合成临时夹具执行，偏离本轮限定检查，被中断并保留日志，不计为全绿。原581跟踪及526历史文件哈希再次核对未变。本轮不需要该广泛测试路线。B2窄柱专项与B3原文验证分别记录，不提前声明科学增量。

## 2026-11-08 — 有范围的数据整理 B0

用户批准最小范围借鉴与Chen验证，原生goal开启。隔离自d16df8b，冻结581个跟踪文件和上次Chen运行526个文件；原件/旧稿保持。现有提取、V1.1、辅助取点和完整包52项基线通过。仅规划显式共享描述字段入口、任务/数据对应规则和窄柱建议；不扩展统计、OCR、调度或通用导出。[计划](superpowers/plans/2026-11-08-scoped-group-extraction.md)。B1/B2开发中，尚无本轮数值增量结论。

## 2026-11-08 — 人工表结构与主表优先交付

将沿用项目模板、指标/单位/分组整理、未知统计保留和主表优先交付写入取数 skill、真实材料指南、双读交付及 README。现有八表导出保留为证据视图；没有新增取数、统计、调度或通用模板映射功能。三份固定说明改动只触发精确前驱兼容登记和当前指纹断言刷新，旧 authority 不变。新旧上下文交付探针保留，31兼容及77现有流程检查通过，共108项聚焦工程测试，非全量或远程CI。

Chen2019的PDF8页和DOCX三表由两名新读者独立读取封存，再与人工表145–152行比较。54对正文Mean/SE一致，48个目标Mean按6真实边际组整理到86列人工结构；6TDN、24S1未定中心、16图形中性柱顶另存，合计94原始中心记录。边际不套联合组、SE不作SD、TDN不作DON、gSOC不作g土；分析n留空。原比较的302个metadata_conflict保留，另作字段/坐标核对，不称准确率。独立成品审查指出横向滚动组名不便，Reference加组名附注后保留全部原列，并修正图形距离显示精度。三个读者视图、172模板格、48公式缓存、96原生链接及原材料哈希检查通过，实际重导入并在内存中验证重算，独立成品复审无未解决发现；原始资料/历史版本不改。本地提交与守卫快进回执保存在忽略的工作目录，不推送。[验收及限制](validation/2026-11-08-table-first-delivery.md)。

## 2026-11-08 — 图像与文本双路图形证据 C0–C4

新增 PDF/DOCX 来源包与独立 visual/text 语义首读封存、覆盖/字段比较；原编码媒体、解码图、全页渲染、物理文本位置分开。9份来源包含98页、51个内嵌候选对象和2,668块文本，A01/A02原六图包及旧10篇Excel保持。原生图片、派生DOC输入和出版方原图不混称；没有新增作者统计或效应量。

真实首轮暴露控制字符、图片独有标签缺少文本锚点和A/a面板假缺项，分别通过显式替换诊断、独立视觉证据与有记录的可选大小写匹配解决。独立合成探针再关闭头部有效但不可解码图像的漏洞，视觉证据条件使用Pillow完整解码。来源16/上下文18/有限兼容6/完整包17通过，旧几何21/附件20/双读30回归通过；完整包109载荷/110文件。广兼容矩阵旧两项失败仍单列。

前两篇共享21正文面板、保留8项仅补图图注，双读另存后分别增加5/8个图像支持语义字段，作为修复回归。另篇终验双方发现5图9面板，字段13一致/5字面冲突/2单方未知/25共同未知；图注/轴标矛盾与2处裁剪过窄仍需保留说明。已整包迁往仓库外，来源/比较及801交付文件通过无原仓访问、无子进程/网络的Python审计回放（11117文件事件），视觉证据使用实际Pillow。原件、首稿及历史字节不改；已守卫本地快进0ea1b55，根目录expected-ID9面板回放、skill校验和109载荷核验通过。最终文档SHA与原生goal状态以回执为准，不推送。详见[验收记录](validation/2026-11-08-figure-context.md)。


## 2026-11-08 — 统一 Excel 交付与 10 篇验证

完成从封存选择生成八表 Excel，保留原件相对链接、未知与分歧、双方逐字段原稿。10 篇交付为 36 行作者统计、7 行图形估值、225 行未知说明、528 行字段分歧（覆盖原 43 个差异记录）、2,232 行字段稿和 3,080 行证据；12,253 个原生链接核对通过。16 条作者分析 n、3 个未知中心身份、7 个遮挡端点仍未知。原项目 2,431 文件逐字节未变，没有重复取数或统计综合。

最终 23 项 Excel/兼容检查、15 项完整包检查通过；既有 66 自适应和 33 双读回归通过。独立 SPEC/QUALITY 复审通过，八表预览已检查；整包迁往仓库外，禁止原仓访问/子进程/网络后实际校验 10 篇通过。完整包现为 106 载荷/107 文件，XLSX 生成的宿主 Node/artifact-tool 依赖明确列出，不自动安装。已分批提交计划、功能及 skill/兼容/交付变更；最终文档提交后守卫本地整合，实际回执见本机 local-integration.json。没有 push；广兼容矩阵父版本的两项失败仍单列。详见[验收记录](validation/2026-11-08-unified-excel-export.md)。

## 2026-11-07 adaptive S0–S3 — verified local integration

Independent finalSPEC/QUALITY artifactPASS retained in code-review/S3-final-artifacts-review.md. Clean rootcodex/v3-completion atada801097e98de903bb776bd421a59da3e059fcc andcleanisolatedworktree verified, actualfastforward tob32069f1b9bec0b3156c47b4b11d8a79b5ef469c. RootcurrentCLI deepvalidates externalwhole10paperproject at140events,0active; quickskillvalidatorPASS,163testedPython exact. Stage1receipt saved. This finaldocumentationrollup changesnoPython/skillinstructions; finalguardedFF,rootCLI andnativegoalclosure are recorded in local-integration.json afteractualexecution. No push/globalinstall/deletion/statisticalexpansion.

## 2026-11-07 adaptive S3 — terminal500 scale checkpoint

Finalbundle driver actualexit0:500completed,1000E/R+20injectedA=1020simulatedhandles,4600events,peak16fixturecapacity,25scientificunknownn retained,0materialgaps/0realmodel/0PDF.1951.604s/32.527min;46,084files/127,856,918bytes before summary. RealV1/artifact/compare/selection transitions/deep replay ran. Syntheticbudget and throughput do not establish native16modelconcurrency or scientificaccuracy; actual10papers remain separatelymeasured30calls/peak3. Fileevent/revalidationcost scales visibly; initial100probe is a different pre-fixepoch and concurrentload, not a strictperformance ratio. Independent terminalscale SPEC/QUALITY artifactreview PASS: deep500 replay,54runtime/instructionpins equal currentbundle/realpilot,1020capacity/stop transitions,475completed+25unresolved and exactdisk/eventcounts verified. Fresh final45/494/163/104protectioncheck has0mismatches. A review-helper initial assertion expected synthetic: instead of actual simulation:; only helper corrected, deep replay had alreadypassed and retainedlogs disclose it. Guardedlocalintegration follows; no push/install/sourcecleanup.

## 2026-11-07 adaptive S3 — actual ten-paper and offline replay checkpoint

Fresh source-only20readers +10assistedA,30unique bound nativehandles/actual stopped returns;140events, hostpeak3 (actual4includingcontroller),1380.551s firstclaim→lastadvance includinghost/control latency. Both36/36rows;29mean/14SD/12SE/20numeric analysed_n pairs same. Q08sampled_n4differences6vs1 also differ in scope; sourcechoice retains perplot1, notautomatic analysed_n.7graphcentres/4knownmean/3unknowncentre,14commonvisiblemarks13within2px,one3px Q09CKlower retained withRchoice;7visible/7hiddenendpoints.0pending choices but16analysed_nnull,7completed_with_unresolved/3completed, allhuman/analysisfalse. All10papers triggerA largely due literalmetadata; not10numericalcorrections or goldaccuracy.

Four readableCSVs/summary/index created. Independent artifact review verifies30firstseals848files,50originalreturncopies, exact36+7+10CSVrows/21marks and calibrations;494historical/45runtime/163testedPython/104bundle hashesPASS. Wholeproject2431files and completebundle105files copiedoutsidecheckout; root+independent audit-hook replay10papers/140events/38194filesystemevents/0oldroot,subprocess,network attemptsPASS with PATHnonexistent. PythonIOproof, notOSsandbox.500synthetic stillrunning; finalacceptance/integration pending, no sourceactor repeated or olddraft rewritten.

## 2026-11-07 adaptive S3 — portable instruction and compatibility checkpoint

Final two ambiguous oldB1 routes corrected before native sources. Current16instruction epoch10f120da92e68ef2b45c228de8f86c762220aa9c359a89b606d4bad3f1ef6212; registrydcbe386d6fdff9d6c7206179efd3f64d09fc7572975b4d58d4cbe90fdf49e03b. Immutable predecessor56runtime/41collection/42prediction pins and finite38pairs registered separately; historical authorities unchanged. Independent profile/routing addendum PASS; six scenario read-only routing audit and56focused tests/2external route regressions/quickvalidator PASS. Stable complete bundle104payloads/105files,15tests PASS24.306s; core/dispatch/stress entrypoints delivered.500paper simulation is running in final bundle; actual source-only fresh native E/R queue started with known3child hostslots, external development occupancy initially2 then0, not a universal cap. Actual firstoutputs not yet scientifically compared; no fullacceptance claim.

## 2026-11-07 adaptive S2 — independently reviewed recovery checkpoint

Three retained independent RED probes now reject/resolve correctly. Orphan cancellation replays retained intent without admitting a new producer or using stale global counts; direct reserve and legal event replay honor authoritative paper failures; outcomes derive from all current failed stages, including exhausted never-launched attempts. Additional full-capacity/call-budget orphan and peer-failure tests retained. Final66adaptive/33dual PASS; independent stable66 and direct CLI retry/stale fencing PASS, SPEC/QUALITY PASS.22dispatch and2typed-stress tests also PASS without site packages. Only core/project tests in this runtime batch; S3 skill/profile/bundle changes remain for their own acceptance. Native500 simulation and actual10 source readings remain separately pending.

## 2026-11-07 adaptive S2/S3 — implementation and first independent checks

S2 first stopped epoch61adaptive/33existingdual PASS; tests exercise actual killed writer/restart, lost launch, finite dispatch/execution attempts, source/output fencing and byte-verified metadata cache. Fresh review found three public-API defects despite green tests: intervening reservations invalidate orphan intent's old global counter; direct reserve bypasses a paper-level needs_materials guard; retry on one side can clear the peer's failure. RED probes retained and fixes in progress; not accepted as S2 completion. S3 exact profile review preserves old authorities and adds finite38 predecessor pairs;6new/26scoped PASS. Broad compatibility109/111 with two identical failures independently reproduced on cleanada8010; not a clean full-suite claim. Complete bundle15PASS. Frozen initialS2 synthetic100paper/204role/920event probe108.793s,25.61MB/9220files, no model calls; final500 and actual10paper runs pending. Historical fixture-producer execution in one reviewer-selected compatibility test disclosed separately; product replay never executes archived producer code.

## 2026-11-07 adaptive dual-agent scheduler — approved kickoff

用户批准开启原生goal并开始S0–S3；父提交ada8010，独立工作树codex/adaptive-dual-scheduler。先冻结按篇E/R/A生命周期与真实宿主接口，旧B1封闭产物合同不放宽；新比较产物复用dual_agent_review。接口审计确认停止证据/自身attempt路径/actor/session fencing需要协调层补充，原子发布不等于fsync持久性，0pending selection不代表无科学未知。独立材料选择者冻结10篇范围且不记录答案。基线、计划、测试和后续每批真实结果保留在work/adaptive-dual-20261107；不推送或全局安装。

## 2026-11-07 adaptive S0/S1 — stable lifecycle and dispatch checkpoint

Per-paper sessions and fresh E/R attempts, actual handle/stop observations, own-input/output fences, immutable typed seals and grouped comparison/A readiness. Durable POSIX fcntl writer and fsync events; checkpoints derived, fast status metadata-only, deep replays sources/typed closures. Capacity is normalized global child slots, subtracts external occupancy, includes reserved/running/unknown, and never hard-codes3. Pure policy pairs readers and bounds agedA/new-pair starvation. RED cap2/3 slowR utilization cases corrected the overly small paper window;19core+22dispatch tests pass, actual processes prove atomic admission. Independent review reproduced forged completion accepted by deep and unnoticed geometry dependency drift; new transition/deep science checks plus explicit38Python dependency closure reject both. Fresh independent41PASS. S0/S1 interfaces saved together; S2recover/retry still explicitly unimplemented. 500/real-paper acceptance not claimed. Ten new originals/36scoped targets frozen before science workers.

## 2026-11-07 adaptive dual-agent scheduler — design proposal

用户要求先综合500篇处理、灵活派发subagent及取消固定3并发，设计后再开发。审阅b29f570现有双读和旧B1claim/retry/recover：旧B1闭合产物枚举不接收新geometry/dual artifacts，不能直接改名复用。保存设计提案，推荐按篇session＋轻量持久协调层＋真实宿主执行器；额度全局准入、配对优先、公平调度、启动窗口恢复、来源判读有界和AI/人审分开。提出S0–S3批次、500合成/10真实分别验收；没有运行这些未来测试。此批只改设计/README/日志，未新建原生goal、修改runtime/skill、派发真实论文或推送。

## 2026-11-07 dual-agent review D0

User-approved source-first two-reader workflow; native goal created, parent6c07176, isolated codex/dual-agent-review. Baseline23 geometry/review checks pass. A fresh old-skill natural-language extraction used one serial AI, preserving a draft seal but no independent reader; baseline behavior retained. Three held-out original PDF scopes selected before implementation (H03 Table1 MBC, H04 Fig4 Annual, H05 Fig3 MBC). Design/plan and local material-selection receipts define bounded coverage. No human approval is fabricated; no push, installation or broad scheduler/OCR work.

## 2026-11-07 dual-agent review D1

Default entry now routes source-first independent two-reader extraction and separates controller/worker duties. Adds current horizontal/neutral geometry and raw/legacy recovery routes, with complete-package dependency disclosed. New no-history controller performed the same synthetic task with two actual fresh workers, sequentially to fit host slots. Both stopped/sealed before answer exposure, 26 compared fields consistent; observed wall258.63s. This is behavior evidence, not scientific accuracy or a timing comparison with baseline. Concurrent skill edits, unavailable earlier skill hash and late persisted synthetic target declaration are explicitly retained in process.json. Quick validator,24local routes and12router checks pass. Bundle test caught the existing fixed current-instruction profile gate; D3 will explicitly register the new instruction version and preserve old replays rather than weaken that check.

## 2026-11-07 dual-agent review D2

Five host commands retain sources and exact original V1/geometry drafts, compare coverage/field/mark differences, and export an immutable whole-observation/group AI selection view. Reuses legacy validators; no model dispatch or scientific interpretation in Python. RED/GREEN tests cover missing/extra groups, source/session binding, unknown roles, frame/crop comparisons, source-evidenced decisions, atomic publication and moved replay. Independent SPEC review found wrong-outcome and related-scope false agreement plus unknown units; independent QUALITY found Python equality accepting Boolean true in place of original numeric1 after repinning. All repaired with retained public-workflow regressions and strict canonical replay. Final30focused tests plus fresh independent repros PASS; no scientific parameter tuned on the pilot. Original V1/geometry artifacts are retained, no human acceptance fabricated.

## 2026-11-07 dual-agent review D3 — portable/current instruction compatibility

Retained bundle RED exposed current-instruction pins, then three current-closure expectation failures; no unknown-runtime checks were removed. Explicit current15 instruction pins and separate pre-dual55runtime/41collection/42prediction whole profiles use immutable parent6c07176 bytes. Original legacy registries, allowed304pairs and14creator profiles remain unchanged; only finite existing outer-boundary projections admit the new named family. Independent reviewer verified old authority values and every archived Git byte. One metadata/profile-registration script changed;40other legacy Python scripts and all existing geometry algorithms remain unchanged. Full portable100payloads/101files, extraction skill57resources/41Python. Final134focused,20compatibility,14bundle checks pass, actual exit0;36no-site stdlib cases pass with image cases explicitly excluded. This is scoped validation, not a full-suite run. Old first failures remain. Both new-paper first drafts stopped and sealed before comparison; scientific adjudication follows separately.

## 2026-11-07 dual-agent review D3 — actual three-paper closure

Frozen H03/H04/H05 original scopes read by two actual no-history actors, first60/58file seals verified unchanged. Twelve target observations and8figure groups present on both sides, eight author values equal,20joint visible marks differ at most1px. Top20metadata flags reflect text/count/calibration differences, not20scientific errors. Third source-first reader sealed21files before viewing alternatives; chose12reviewer observations and8extractor geometry groups, with source reasons. Controller corrected the assisted first edition's false claim that H03optional types were mandatory; assisted-v002 retains same whole-record choices but classifies4optional enrichments and8noncanonical-name consistency findings honestly. Prior27source/assisted files and all prior seals retained. Analysisn8unknown and4hidden ends remain blank. Final complete-bundle comparison bytes match first comparison; final selectionv002 and moved copy replay without old-input reads/PDF tools/network via audit hooks, not OS sandboxing. Readable12rowCSV and scripts are private under work/dual-agent-20261107/delivery. Final168normal scoped +36no-site selected PASS; no full-suite claim, human approval or push. Guarded integration/root smoke receipt stays outside Git.

## 本轮终点调整（2026-11-06，用户最新要求）

完成 S2b 和 S2c 的实现、测试、独立审查、本地提交及集成后暂停。Q0–Q2、B/C、D/F 保留在路线图，暂停期间不自动继续。用户将在阶段结束后提供真实数据，无需现在提供。旧批次记录中的“全路线继续”属于历史安排，以本节为准。S2b 采用显式报告归组、供给筛选决定、冲突提示和可追溯计数；延后任意多代自动裁决与跨模块共享预算改造，复用已验收公开接口并说明各阶段限额。真实科学准确率仍待真实材料与人工参考检验。


## 2026-11-04 B0：审核历史并建立持续goal

- 起点：干净的`codex/v3-supplements`，HEAD `e52eea3`；主工作分支切到`codex/v3.1-supplement-content`。
- 用户授权：创建/优化原生goal、使用subagents编排独立任务，按批开发→测试→commit，保留记录。
- 已核对六份历史plan、六份spec、八份阶段验收、README及关键汇总；完整索引见[路线](roadmap.md)。
- 原生goal已创建，范围与[GOAL.md](../GOAL.md)一致；统计综合等后续模块不自动扩入。
- 已并行完成历史审计和DOCX预读；PDF/嵌套ZIP预读发现实际包含可读PDF而非Excel。
- 初步科学边界：SOC相关系数不是SOC均值；森林土壤性质表不是Shannon表；S5中不明±不自动定SE；不要求五篇都有目标数据。
- 私有证据：work/v3.1-20261104/history-audit/、docx-scout/、pdf-zip-scout/。原V3.0文件不变。
- B0只改计划/路线/日志，验证本地链接、范围一致性、Git空白；生产回归基线在B1独立worktree重新运行。
- 本批提交主题：`docs: define V3.1 goal and batch development workflow`。
- 独立历史审查通过；本地Markdown链接检查无断链，`git diff --check`通过。

后续每批在此追加：基线/owner/文件范围、red→green证据、真实案例结果、审查发现与解决、未决限制及提交主题。
实际提交哈希通过该批Git记录及后续批次入口记录核对，不在尚未形成的提交中伪造自身哈希。

## 2026-11-04 B1：有界清单与来源重放

- 入口：B0 `e090d41`；唯一owner `b1_implementer`，独立worktree `codex/v31-b1-contents`；主流程按固定3文件集成。
- 新增 content_inventory.py、supplement_contents.py、test_content_inventory.py；V3.0登记保持unparsed，不改原文件。
- RED：21项因缺模块失败，另保存根归档未按哈希命名的失败；GREEN：26项新增测试通过。
- 主流程集成全回归：146 tests OK，46.080s，证据 work/v3.1-20261104/b1-integration.log。
- 5份真实清单共11节点：三篇ZIP→DOCX、一篇ZIP→PDF、一篇ZIP→ZIP→PDF；原V3的50个登记/资产文件哈希不变。
- 5份final及5份moved-check均离线重放通过，复制的registry/asset逐字节相同；失败测试覆盖路径、重复、加密、symlink、CRC、篡改、预算、深度和拒绝覆盖。
- 规格审查 b1_spec_review、随后代码审查 b1_quality_review 均通过；审查文件哈希与最终owner版本一致。
- 证据：work/v3.1-20261104/b1-report.md、b1-spec-review.md、b1-quality-review.md、b1-trials-final-summary.json。初轮/失败输出保留。
- 限额约束内容检查/归档扩展，不是整个进程内存或V3来源快照大小上限；原V3 validate会先读取源资产。原子发布支持macOS/Linux；登记资产须为内部相对路径，旧包中跨目录asset引用不能直接作为inventory输入。
- 尚未读科学内容；B2继续。提交主题：`feat: inventory supplement contents with bounded provenance replay`。

## 2026-11-04 B2：物理定位读取

- 入口：B1 `fafe171`；唯一owner `b2_implementer`，worktree `codex/v31-b2-readers`；集成新reader、CLI两分支和测试共3文件。
- RED：11项缺实现失败；增加content-types/Office预算等边界测试先失败再修复。GREEN：15项新增测试；主流程集成161 tests OK，46.100s。
- 规格审查 b2_spec_review、随后质量审查 b2_quality_review 均通过；额外篡改/依赖/进程/输出上限探针通过，root/owner文件哈希相同。
- 5篇final读取均源重放通过，实际移走原输出路径后再验证通过；原内容/登记/源文件不改。PDF共18物理页，DOCX共7个物理表。
- 自包含readings/contents链保留版本、源SHA、物理页/行或body/table/row/cell。PDF仅布局文本，无自动表格/OCR；DOCX仅直接body结构，图/修订/其他story等如实partial。
- 证据：work/v3.1-20261104/b2-implementation-report.md、b2-case-summary.json、b2-spec-review.md、b2-quality-review.md、b2-integration.log；初轮与最终输出分开保留。
- 后端缺失/读取错误/版本变化不报validated=true；必须看逐节点replay_verified，不能只看到命令生成文件便认定读取成功。

下表是交付后的AI来源核对结论，不是reader自动科学分类；完整原稿保留在docx-scout/、pdf-zip-scout/。图内数值不在本批读取范围。

| PMCID | B2读取 | 目标适用性（B3继续结构化） |
|---|---|---|
| PMC9606763 | DOCX，1×1布局表及7×8表 | SOC出现在Mantel相关系数列，不是SOC均值表 |
| PMC12196170 | PDF 12页，S5物理p5 | 2016 Shannon六组打印中心数±误差数可读；表内mean/SD/SE/n身份未定 |
| PMC9226683 | DOCX，19/25/11行；S1为11物理格，声明grid12 | S1有土壤性质mean±SE但无Shannon；TC不能当SOC |
| PMC5770617 | PDF 6页 | ANCOVA/PCA表不提供20°C total PLFA目标组均值 |
| PMC9944454 | DOCX，8×3及4×2表 | 引物/序列表及DNA图说明不提供MBC目标数值表 |

- 新独立读者 independent_s5_s3_check 在不看旧转录下读18 cells；交付后中心/误差/字母均一致。12个S3原单元格有小数跨行，原始字符串不同；明确拼接后相同，保留初次严格比较和两份原稿，不用通用去空白规则“修正”数字。
- 证据：work/v3.1-20261104/independent-121/independent-first-draft.json、cross-reader-comparison.json、cross-reader-comparison-with-wraps.json。这是模型交叉核对，不是human gold。
- B3将独立录入候选及角色/映射，不改原19观测。提交主题：`feat: read pinned supplement text with physical locators`。

## 2026-11-04 B3：来源约束候选与显式对照

- 入口：B2 `687d195`；唯一生产owner b3_implementer，worktree codex/v31-b3-candidates。另由b3_real_case_curator只写work下的独立curation脚本/版本目录。
- 新增supplement_candidates.py及测试；init/validate/compare使用自包含B2来源、精确物理quote和numeric slices。程序只验证声明及字面出处，不证明统计角色/语义。
- typed mean/SD/SE需要local角色证据，中心数和±独立存储；n只兼容analysed_n；显式组/时点/单位/分层不符拒绝，未知则不可比；图形右值保留estimated身份和逐侧误差，不做平均/转换。
- 对照对象固定target_content_sha256：仅去除extraction.sources[].path后的canonical内容指纹。避免新增附件绑定导致整份linkage哈希循环；数据/问题/复核状态改变仍失效。报告另外保留实际文件哈希。
- RED→GREEN：初轮13项，补齐typed pair内部一致性、source DOI、V2真实端点键与estimated标记、双向分层未知、未知图单位、未映射候选等。
- 规格审查发现反向分层未知及未知图单位仍被比较，已修复复查；质量审查抓到短quote可将10裁成1的P1及指数/Unicode负号变体，暂停提交，改为完整物理来源span检查后复查通过。初审、旧模块、探针和失败日志全部保留。
- 最终28项新增测试；主流程全回归189 tests OK，59.478s（b3-integration-source-boundary.log）。此前174/184/185等运行仅作历史证据，不冒称最终版验收。
- 最终module SHA d208f64214265289ac7a116a80c3662f8d4e7f3a084d82eb30f7f034772fd7dd；规格再验和质量复查均绑定此版本，28focused与5份实际artifact均通过。
- 五篇真实artifact：work/v3.1-20261104/b3-curation/v2-final/<PMCID>/candidates.json。共11节点覆盖；121含18候选：S5六条center/±unknown、6 unresolved，S3十二条mean±SE为非旧Shannon目标、12 excluded；所有n层级null。其余4篇无目标数字摘要表，图未digitize、不能排除图中数字。
- v2原生成报告对应旧实现哈希，最终实现重验另存b3-spec-final-validation-source-boundary.json、b3-quality-final-validation.json、b3-real-source-boundary.report；不回写旧curation原稿或伪造原运行版本。
- 真实checks=0，不能说新旧统计数值一致；模拟正例实际验证equal/different/missing/incomparable及图形端点路径。18 cells的独立模型转录一致也不等于人工金标准。
- 83个输入及v1固定90文件SHA不变；最终候选SHA不变。原19观测/图形估计/引文审计未写回，B4继续打包核验。
- 证据：b3-implementation.report、b3-spec-review.md、b3-quality-review.md、b3-curation/CURATION-REPORT.md及相关初稿/RED日志（均在work/v3.1-20261104/）。
- 提交主题：`feat: validate source-bound supplement candidates and crosschecks`。

## 2026-11-04 B4：接入可移动包与关闭有限goal

- 入口：B3 `eba7219`；唯一生产owner b4_implementer，worktree codex/v31-b4-bundles；主流程同步skill/指南/示例与验收记录。
- 新增supplement_content_bundle.py，扩展review_bundle.py/supplement_bundle.py及7项集成测试。初次RED为缺失add-candidates；最后加强负例隔离和实际错误断言，未复用受篡改输入。
- 可选candidate_artifact仅接入已有同论文/source/study绑定；按verified allowlist复制源链，深层字节/hash不变，portable linkage保存后重算crosscheck。旧manifest无optional field不触发内容读取依赖。
- b4_spec_review、b4_quality_review独立通过。另有orphan association、越界study、仅更新文件SHA掩盖科学内容修改和symlink负例，均拒绝且不发布输出。
- 五篇owner v1-initial及根工作区v2-root-integration/v3-final分别保存；根最终五案构建、真实移根后包内离线重建全部成功。检查Python socket连接禁用，不宣称OS网络隔离；工具/Poppler仍为本地外部依赖。
- 最终根全量196 tests OK，56.197s，无跳过；无site-packages 196项OK，28.636s，执行150/跳过46图像依赖项。日志b4-final-tests.log、b4-final-no-site-tests.log。
- 根最终v3-final：五包228文件项/63本地Markdown链接有效；原197文件SHA不变；19observations、9estimates、21open/6blocking、10quote未决均保持，全部analysis_ready=false。11节点coverage/18候选/6未知±/12非目标，真实checks=0。
- 独立v31_skill_forward_test不读tests/旧转录，按新入口完成普通DOCX→候选→显式临时映射→包→移根离线重建；输入7文件哈希、28移动文件字节保留。10checks equal3/missing5/incomparable2；旧模拟protocol/target差异和4组引文失败如实保留，非人工金标准。
- 行为试跑19命令中两非零均保留：自建socket封装器失败（另存修正版后成功）、预期strict audit exit1；没有skill CLI意外失败。完整报告forward-test-output/report.md。
- 据实测摩擦补完整模拟候选/映射JSON、未分层原计数保留说明；仅有sidecar的新首页明确旧unparsed是V3.0历史快照。旧无sidecar呈现不变，质量增量复核通过；最终review_bundle.py SHA550cc8d133119f7ca9ac2852ac4290f802f97d2e972af368902da357b1e0aadb。
- skill静态验证、示例JSON/本地链接及Git空白检查通过。公开验收及机器汇总在docs/validation/2026-11-04-v3.1-supplement-content.md、v31-20261104/summary.json；原论文/失败/初稿/各版包均留work。
- 本批提交主题：`feat: package supplement candidates in portable reviews`。最终提交后将原生goal标complete；后续人工参考集/统计综合不自动继续，不push/部署/全局安装。

## 2026-11-04 P0：V3.2–V3.4规划goal

- 新用户指令：为复核闭环/真实正例、结构化附件、批量及人工参考评价开goal并详细规划。本轮终点是规划，不自动开始生产实现。
- 干净基线73d2569，规划分支codex/next-development-plan；V3.1历史goal归档到docs/goals/2026-11-04-v3.1-completed.md（仅调整相对链接，原始SHA与Git来源在文件头）。
- 两个独立只读subagent审计现契约，输出work/planning-20261104/review-plan-audit.md、formats-batch-audit.md；没有读取人工参考或修改论文/现数据。
- 识别并写入设计：Decimal字符串与V1有限数值差异；review/issues改变target pin；未知±不能靠accept升级；新格式需冻结旧1.0回放；真实Codex工具与Python队列分层。
- 交付总设计及R/D/B-H三个阶段蓝图，明确模块/API、每批RED-GREEN/审查/commit、真实材料准入与未满足时pending条件。研究者解释不伪装作者reported，软件完成不冒充人工gold。
- 本次仅文档/规划，196项仅引用V3.1既有验收，不宣称本次运行了实现回归。规划审查、JSON/本地链接/差异范围与提交结论在完成后追加。
- 独立next_plan_review及最后增量复核PASS；核对8份规划/记录文档、37个本地链接、1个JSON示例；历史goal反向重定位后与73d2569原文/原SHA一致。最终机器检查另存work/planning-20261104/planning-verification.json。
- 审查后进一步明确：human_confirmed是字段范围，完整快照保留未审状态；只对linked既有观测物化；独立数值参考缺失时保留missing/numeric gate pending，不用自身结果自比造真实正例。
- 仅8个Markdown文件变化，skills/tests/benchmarks实现与73d2569无差异；原V3.1保护清单197项仍无变化。不运行与本次文档改动无关的196项实现回归，不将规划勾选冒充软件实现。
- 提交主题：`docs: plan review closure tabular inputs and batch evaluation`。P0规划goal在本批提交后完成，R/D/B/H均未实施；首个执行入口R0–R1。

## 2026-11-04 G0/R0：启动连续V3工程goal

- 用户明确要求连续V3.2→V3.3→V3.4，各阶段开发/测试/提交后直接继续；新原生goal与GOAL.md覆盖旧“只规划/逐阶段另开goal”的停止条件。
- 起点64b09a0，分支codex/v3-completion；规划goal另存历史。work/v3-finish-20261104/为本轮工作根，原923个登记/包/候选文件保存SHA保护清单。
- 根基线实际运行196 tests OK，53.573s；证据baseline-tests.log。本次未安装依赖或修改全局配置。
- R0新增review-decisions 1.0契约/词汇fixture，明确不可变head/events、field与mapping审批分开、unknown±/human边界和R2物化规则；不提交失败代码测试。
- 两材料scout分别寻找真实CSV/XLSX/十篇工程面板及两篇typed mean/error正例，来源和失败保留各自目录，不互读答案；人工H仍pending。
- R0独立契约审查、静态检查及提交结论在门槛完成后续记，下一批R1生产owner在独立worktree执行。
- R0审查r0_contract_review PASS，JSON fixture/示例与本地链接/空白检查通过。提交主题`docs: start continuous V3 engineering goal and review contract`，提交后直接R1，不停在目标编写阶段。

## 2026-11-04 R1：不可变决定账本

- 基线ecb27cd；owner r1_implementer，独立worktree codex/v3-r1-review-decisions；仅新增review_decisions.py与test_review_decisions.py。
- RED先覆盖17项缺模块、后补history前缀/路径及未来事件文件碰撞；最终23新增focused GREEN。主流程219 tests OK，66.643s；no-site219 OK，36.782s、46图依赖跳过。
- r1_spec_review与r1_quality_review分别PASS；补探针检查跨candidate范围、连续模拟human声明、原ledger字节及真实并发发布冲突。不将模拟human当实际确认。
- manifest带完整candidate/target snapshots、输入fingerprint、不可变events/history/head；field与mapping独立accept/defer/reject/proposal。source或target变更stale，不自动repin，human仅外部声明格式/作用范围验证而非身份认证。
- 实际PMC12196170未知±作AI defer；init→record→真实移根重放成功，42个原文件hash不变，mean/SE/n仍null、humanfalse、analysisreadyfalse。证据r1-trials/first-pass/summary.json。
- 本批code SHA d1c7745813c442c8b697e850770c329030deff69bf2bc3afa667af8ebd3eac4e。验证/审查/RED日志在work/v3-finish-20261104/r1-*；原923个保护文件继续保留。
- 提交主题`feat: record immutable source-bound review decisions`；提交后直接开发R2，不关闭连续goal。R2/API供给validate报告及copy_review_snapshot，必须检查inputs_verified，不只看CLI退出0。

## 2026-11-04 R2：新数据版本与独立导出

- 基线068209e；owner r2_implementer、独立worktree codex/v3-r2-reviewed-dataset；只新增reviewed_dataset.py/test_reviewed_dataset.py。
- 首轮10 focused RED→GREEN，后补Decimal长token、1.0/1.1 n、JSON数值类型与PDF page投影等。最终17新增tests；主流程236 tests OK77.478s；no-site236 OK55.057s，46图依赖跳过。r2-integration-final*.log为最终hash证据。
- r2_spec_review最终PASS。质量发现schema1.0兼容n可绕过analysed_n的研究者解释origin，暂停提交，12组合source-backed RED→GREEN修复，r2_quality_review原probe复验PASS；原BLOCKED报告保留。
- 最终code ed8da604e51cd36adc356cef6c6c26883d958e915d76ef63a845b6f9f9420bee；input review完整复制并重放，派生值/类型/来源/lineage由源决定重算，不信自填sidecar hash。
- provisional仅应用明确linked且field+mapping双accept的直接作者统计建议；未知context和未审状态保留。解释/图估计不写V1 reported，Decimal不可保值则blocked，旧schema n不迁移；human视图只有字段级声明，不给整obs人审/放行。
- 两真实case6候选应用12字段，24条新PDF证据page逐条匹配B3ref.page；原token精度单独保存、base stats原null不改、60比较incomparable，human0/analysisfalse。
- positive-curation/r2-demo-v1/run-002由90c97版生成；最终ed8da604只读复验20份JSON/CSV/移动副本全部valid，2643受保护文件未改。明确记录生成/复验不同hash，旧f6产物缺page失败保留，不改旧版本伪造通过。
- 提交主题`feat: materialize versioned reviewed datasets and field exports`；随后R3/R4工程交付与科学pending分开记录，再直接V3.3，不关闭连续goal。

## 2026-11-04 R3/R4：V3.2工程交付与真实使用

- 基线7ed6cb6；R34 owner r34_acceptance_driver，worktree codex/v3-r34-review-acceptance。新增工程验证CLI与6项测试，RED→GREEN；r34_spec_review和独立b1_quality_review均PASS。code SHA4c2e148e，完整hash在公开summary。
- 根集成242 tests OK83.656s；no-site242 OK50.979s，46图依赖跳过。源链/派生值实际复算，报告不接受手填期望计数、重复case/dataset或越界路径，不把自填pin当验证。
- 两篇真实不同目标case（MBC/SOC）重放102字段/12 applied/90 proposed/H0；60对原目标比较incomparable。实际源及AI双读完整，但缺独立数值参考、统一获批protocol及人类决定，原R3科学正例gate保留pending，不能称同目标科学验证或准确率。
- 独立r4_skill_forward不看tests/他人稿件，仅核SOIL C1 mean/SD后AI accept、mapping保守defer；得到0 applied/2 blocked，符合不强补上下文的边界。111输入SHA不变；3完整产物真实move共153文件未变，禁socket/拒读原输入路径后重放通过。
- 保留首轮record缺parent_head失败；指南补显式当前head，准确列record仅自动补ID/时间/input fingerprint/空supersedes。无真人记录、无自动分析放行。
- 完成SKILL、指南、README、路线、公开验收与仅元信息/计数/hash的summary；原923保护文件SHA未变。完整原文/失败/初稿留work，不把第三方论文内容提交公开仓库。
- 本批提交主题`feat: validate and document portable review closure`；V3.2工程完成后直接V3.3 D0，不关闭连续goal。人工科学H/独立数值not_evaluable单独保留。

## 2026-11-04 D0：冻结旧读取与显式新版本

- 根基线23f7b7f；d0_implementer隔离树从7ed6cb6实现5文件，root仅集成指定文件。默认API/CLI仍reading1.0；旧dispatch、六键limits和DOCX/PDF backend原样，真实两篇重新生成与原快照逐字节一致。
- 显式reading1.1保存每格式backend ID及完整reader options；D0 CSV/TSV/XLSX固定unimplemented@1.0。后续新增实际reader ID，不改变已生成的unsupported快照；新预算也按backend记录，不扩旧完整limits。
- 7新增tests含版本/options/缓存变更/移根/CLI等RED→GREEN。发现candidate1.0会因底层扩大支持而静默消费1.1，补先失败测试和显式版本guard；D3才实现candidate1.1。
- b4_spec_review与随后b4_quality_review独立PASS。根249 tests OK80.815s；owner基线243 OK87.984s及no-site243 OK54.121s skip46，不将owner基线数量当root全量。reader SHA d6f61182a46d0fddf5e3eb6d489061e6986e4ba2ffa8bbd9f22956d315b37e24。
- 两篇实际新快照移根重放成功、55原输入未变；根原923保护文件未变、5文件hash与owner/双审一致。CSV/XLSX在本批仍未读取，不推断科学含义。
- 日志/审查/真实字节对比为work/v3-finish-20261104/d0-*。本批主题`feat: version attachment reading without changing legacy replay`；提交后直接D1实际CSV/TSV读取。

## 2026-11-04 D1：有界CSV/TSV原文读取

- 基线baf0a13；d1_implementer独占worktree。新增delimited_reader.py及12项必要RED→GREEN测试；reader ID delimited@1.0，旧unimplemented ID/1.0输出均保留，actual backend完整limits另存，不扩旧六键limits。
- byte lexer保留record/cell raw spans、物理行、引号/CRLF/BOM、空串/NA/NaN/0/001；不推断header/类型/科学角色，不使用进程全局csv.field_size_limit。严格损坏引号/编码/预算失败不发布伪完整记录；JSON保留原公式样式字符串，本批不输出电子表格文本。
- d1_spec_review、随后d1_quality_review均PASS：真实git archive baf0a13历史CLI生成1.0字节一致，D0 1.1无mock重放；spec500随机合法输入、root150随机输入/6564 raw spans及quality针对quote/Unicode/CLI探针通过。
- 根261 tests OK73.956s，owner261 OK74.305s；六文件SHA同审查/owner，新增模块92bef4ce65751b680176988653628c8a65c350bcb7cd4f68a27a668fc5bc494f。原923保护文件未变。
- 真实DEV CSV standalone读取：2202 records、136524cells、宽62、complete=true，0.513s；原SHA1bef835b…未变。它是Zenodo19208180论文引用的二次文献汇编，不伪造V3 registry或当primary统计正例；没有quoted newline，此特征仅synthetic测试覆盖。完整原JSON/实际code SHA在d1-real-csv-run01。
- d-format-scout与fork_turns=none第二读者封存后比较：10实际重叠定位/50格式字段无差异；原稿措辞修正单列，不能当human gold。两个真实格式的语义正例仍未确立。
- 本批主题`feat: read delimited supplements with exact byte locators`。随后先处理真实PLOS来源兼容缺口（新版本保留旧登记），再D2 XLSX；连续goal不停止。

## 2026-11-04 D1.5：真实PLOS来源的显式版本修复

- 基线a04ab1c；实际DEV来源试跑发现nested审稿DOI混入主身份、无扩展名PLOS下载端点仅判landing，旧流程0下载/0节点。保留这些真实失败及先前独立GET，不能把独立GET假装registry下载。
- systematic-debugging定位边界后，d15_source_implementer在隔离树新增小adapter。默认/历史supplement_version1.0及原parser/pmc_ids不改；显式1.1及CLI固定新规则，fetch不升级。1.1主article/front/article-meta DOI/PMCID为主身份，冲突主ID拒绝；strict PLOS ONE已观察端点匹配主DOI后才作附件，不猜filename（null）或扩展名，不泛化普通landing/仓库。
- 12新增tests先RED（5实际行为断言失败）再GREEN，owner273 full通过；d15_spec_review和独立d15_quality_review均PASS。根273 tests OK78.661s；adapter SHA c95ef189d7c439fa5588c3cf4bcea426b7af0e7bb3d0ef32b73bdc6ff1896f46，完整5文件hash保持一致。
- 新真实run-v11-001：原JATS+HTML→13records→动态R008→一次正式fresh GET HTTP200、S0004/XLSX27035bytes、SHA ebe2ec94…→B1 N00001 unread。其他12记录未下载/跳过。真正move后CLI与禁网络API重放成功；旧1.0两ledger/空inventory仍通过，原6来源/10旧文件未变。
- 根独立重放移动后inventory1.0 pin的registry1.1成功，923历史文件SHA未变。source工作成功不表示XLSX单元格读取或科学语义验证；D2从这个实际unread节点继续，不改旧0-node产物。
- 证据d15-root-full-initial.log、d15-root-verification.json、d15-spec/quality-review.md、d4-publisher-source/run-v11-001；ownerRED/full/hash在worktrees/d15/work/d15-evidence。新plan记录必要增量范围，公开指南同步。
- 本批主题`fix: version source discovery for nested identities and PLOS files`；提交后直接D2，不关闭连续goal，不增加网络账户/安装配置。

## 2026-11-04 D2：受限XLSX读取与严格压缩流修复

- 基线e978ec7；d2_implementer独占worktree。新xlsx@1.0按实际sheetId/relationship/part/A1读取稀疏原格、storage/raw lexeme、shared/inline/rich text、formula/cache、date/style、merge和hidden；不填格、不执行公式宏/外联、不换算或汇总原始样本。
- TDD首轮11组RED；后补共享字符串逐次展开预算、row/col/xfId style保守资格等。真实customXml UTF16最初因过度解析失败（v001保留），后按必要core XML读取、其他member仅完整性/预算/CRC并明确未读scope。
- 初轮288 tests通过后，独立d2_quality_review抓到P1：ZipExtFile按伪file_size截断并只核前缀CRC；实际2152B可伪报152B绕1000B预算。暂停提交，原BLOCKED/两个before probe及旧spec PASS均保留并标superseded。
- 严格修复新增bounded_zip.StrictZipReader：限制STORED/DEFLATED与非ZIP64，核local结构/descriptor/overlap、raw stream EOF/无额外stream、真实size/CRC/增量member-total-ratio预算，包括noncore二进制。未改旧inventory1.0 helper；父归档同根因将在显式D2.5 content1.1接入，旧版本不冒称strict。
- 最终7 helper+16 XLSX新增tests；owner296 tests OK71.853s；根296 tests OK74.766s。增量spec与最终quality均PASS，原攻击/独立19流边界/200000B跨chunk/篡改负例闭环。九文件hash匹配strict manifest；helper c5872099、xlsx ece77819，完整hash留证据。
- 真实PLOS XLSX v003原生成JSON保持SHA9174523e944b3edad8d411da77284600b9bdb43ba23743edfcb4a5e97c2337b6，严格最终代码只读复验仍通过；3sheets/366实际格、源SHA ebe2ec94…未变。初稿生成与严格复验是不同code hash，不回写原报告。样本仍raw plots/unreviewed，无真实summarycandidate。
- D0/D1实际git archive四份旧1.0/1.1快照重放通过，旧默认1.0字节一致；原923历史文件未变。core UTF8限制、未知样式、未读customXML/图表等边界明确，合成日期/公式/隐藏/合并不冒称真实文件都有。
- 证据d2-strict-freeze-sha256.json、d2-root-strict-full.log、d2-root-strict-verification.json、d2-spec-review-incremental.md、d2-quality-review.md/initial及各版真实报告。旧288项运行不能代替最终296项严格版证据。
- 本批主题 feat: read typed XLSX cells with strict bounded ZIP integrity；附D2.5必要父链版本计划后直接实施，再回D3/D4/B，连续goal保持active。

## 2026-11-04 D2.5：版本化父归档完整流校验

- 基线5bf3741；d25_implementer隔离owner。content_version1.1显式固定zip-stream@1.0，CLI --content-version1.1；旧1.0默认、limits、成员helper与合法输出不变，不把旧登记认证成strict1.1。
- 复用StrictZipReader覆盖普通ZIP/Office全部成员（含opaque未解析部分）；按每次inflate前的全局剩余限制root/sibling/recursive累计budget，reader只改自己limits副本。任何格式/预算/结构失败原子拒绝，不发布半成品。
- 7新content tests RED→GREEN。规格额外抓到archive-level ZIP64 EOCD漏拒，补共享helper尾结构锚定门禁与1项回归，payload/comment含相同字节的正例保留；不全局扫签名。旧freeze/303项初轮留史，最终6文件绑定新freeze。
- d25_spec_review及独立d25_quality_review PASS；8helper/7content focused、双根/嵌套Office/目录/兄弟的实际remaining计数与max_files/bytes边界通过。owner304 tests OK68.691s；根304 tests OK70.867s。
- 六真实case：五篇精确取V3.1 b4-trials/v3-final包内原registry，加PLOS原registry；原limits重建新strict1.1，nodes/objects/records/usage与旧一致，git archive5bf3741旧1.0与当前default整目录字节一致。最终新helper再生成与v001同字节，真move后禁网络/拒读原树重放inventory及reading1.1全通过。
- 根独立复验六个strict inventory+六个reading通过，共12节点；923历史文件SHA未变，6code/test文件匹配freeze。旧D2 v003 reading SHA9174523e…和整个原树不变/新helper重放成功。
- source node仅是物理来源/读取，unknown ±/n及原科学状态不改。严格ZIP64/压缩方法等范围不支持就拒绝，科学H仍pending。
- 证据d25-freeze-zip64-sha256.json、d25-full-zip64-final.log、d25-root-full.log、d25-root-verification.json、d25-real-final-v002、双审报告。inventory SHA b1be843c…，shared helper最终1311a764…。
- 本批主题 feat: add explicit strict integrity version for source archives；随后直接D3候选1.1/复核接入、D4真实格式交付，再B0–B5，原生goal保持active。

## 2026-11-04 D3：显式表格candidate1.1与来源复核链

- 基线202d815；d3_implementer唯一生产owner、隔离worktree。新增candidate_locations.py与test_tabular_candidates.py；候选显式1.1/CLI分发、strict content1.1父链门禁，旧candidate1.0默认/位置/token保留。
- resolver按真实record/cell及sheet_id/A1/value_source返回完整物理上下文与numeric资格；公式/缓存/日期/未知style/非n存储/merge非anchor/CSV NA及公式样文本不可numeric，不填格、不做显示/单位/数字转换。新表格scalar不裁lexeme、不跨格或重复slice拼数；local限定同document/worksheet。
- 新reported numeric必须显式canonical value_origin；mean/SD/SE与analysed_n/n要求group_summary和独立local role evidence。raw/model行不提升分析n，不自动汇总。R1/R2既有adapter已能保留表格locator且不伪造page；新版本验证先阻断legacy origin缺省，R2派生版本未改。
- 初始304 tests通过；9项新RED及追加cross-worksheet/包版本、同格重复slice RED保留；最终16 focused通过，最终全量见d3-evidence/full-v002.txt。新增边界含cache/internalflags、options/limits/version重pin、field origin侧车、跨格与完整lexeme。
- finite workflows三case：明确synthetic CSV/XLSX mean/SD/n走AI field+mapping独立accept→R2/export→真move及bundle移根重建；真实DEV PMC10550152 sheet3/C2=8.9仅raw_observation central转录，excluded mapping，实际0 applied。全部human字段0/analysis_ready=false，原始保护差异0；实际source/失败登记保留，无heldout读取。
- 证据d3-workflows-v001/report.json、d3-evidence/RED/focused/full/no-site及freeze SHA；[验收边界](validation/2026-11-04-v3.3-d3-tabular-candidates.md)。独立spec→quality→root集成另由主流程核freeze记录，本owner不commit/install/push。
- 真实typed summary gate及人工H pending，不把raw或合成工程正例称真实科学精度。D3集成后继续D4/B，连续goal不关闭。
- 主流程D3集成验收：d3_spec_review PASS（84 focused/R/legacy、18 probes、旧1.0报告/default字节及三case移根重建）；随后d3_quality_review PASS（16 focused/13 targeted probes），绑定同9文件freeze。
- 根fresh320 tests OK76.227s；6份三case dataset/移动export独立重放通过，真实PLOS仍0 applied/H0，原923文件SHA不变。owner320/74.512s与root320分开记录；根证据d3-root-full.log、d3-root-verification.json，code/test与freeze匹配，随后仅追加本段集成日志。
- 本批提交主题 feat: validate versioned tabular candidates through review exports；D4真实格式/skill使用验收后直接B，不关闭连续goal。

## 2026-11-04 D4：真实格式重放包与V3.3工程交付

- 基线2bb53ef；d4_implementer独占worktree，新增benchmark/test/reference三文件。严格raw_format manifest、完整reader config/source pins、实际格targets；全量reader及summary从copied bytes重算，canonical JSON保类型，外部aggregate SHA可锚定特定包。
- 真实CSV/XLSX两case与此前完整reader输出一致；CSV为Zenodo19208180二次汇编，XLSX为PLOS raw plots，不造CSV V3登记或primary summary。安全14副本/24原源SHA不变；21文件raw-format包真move后禁socket/拒原数据路径重放，repo/runtime代码明确依赖。私有strict B2另验，不假装safe包含完整HTTP来源链或人类金标准。
- 规格抓absence locator越Excel grid，RED后复用原xlsx地址上限；质量/root抓发布前exists+Path.rename竞态会替换空目标目录，暂停提交，RED后复用no-replace _publish。原grid/329/330报告、CHANGES_REQUIRED及before探针全留史；原空目录inode保持/拒绝发布/stage0通过独立复验。
- 最终11 focused/owner331 tests OK85.179s；d4_spec_review增量及d4_quality_review最终PASS。根331 tests OK88.682s；no-site331 OK67.055s skip46（实际执行285）；不拿旧freeze330当最终。
- 最终CLI SHA c60d69f2106f24a4d90194fb2c48b9ea960ddd7368409834f0fb878b19a1dee9，test706497a5…、ref7281c4e1…；根三SHA匹配并再次对actual moved包核外部anchor92517668bf118536ab2af06fd464de789a0a5f05663635433b842f4ab1db57cf，原923历史文件未变。
- 独立d4_skill_forward只看skill/本篇原树，选择DATA真实sheet_id3、part sheet2.xml/G8原始forb richness，5项AI决定后0applied/4blocked/13proposed、human0；201文件/11391308bytes真move，8离线重放通过，源8文件不变。V1 audit5exact/4not_found/3source_unreadable如实保留；bootstrap/child操作日志有披露缺口，不称完整留痕或gold。
- 文档增量独立PASS，68本地链接/机器JSON合法；“sheet3”歧义已明确为sheet_id3而非第三sheet/part。公开V3.3验收/summary只保留元信息/计数/hash，原论文及失败/各版包在work。raw-format工程passed，primary typed summary/H/scientific accuracy pending。
- 本批主题 feat: deliver reproducible tabular format validation；V3.3工程完成后直接V3.4 B0–B5，连续goal active，不push/部署/全局安装/统计综合。

## 2026-11-04 V3.4 B0：工程协议、输入投影与job/评价合同

- 基线94c6772；b0_contract_owner独占worktree，仅新增batch-workflow/reference-contract与明确synthetic词汇fixture，B1队列尚未实现。合同约束expected head/单写者/immutable attempt与结果、完整依赖pins/重放缓存、真实host subagent与串行回退、namespace/不自动合并、无human reference指标null。
- 10篇不同DOI、5dev/5heldout，每篇沿用既有不同工程目标；未读heldout正文/表格/数值或参考。B0正式protocol/数值批准为pending_H，family_unknown不签发独立实验/无泄漏证明。数值规则在prediction前冻结Decimal exact、无舍入/alias/容差/转换/聚合，不能看heldout预测后放宽。
- 原b0-material-audit五缺口落实：main-only全panel/audit/旧版本/原路径不进worker；真正logical inputs投影，runtime/attempt unknown未派发；missing分48项declared_unacquired与2×401，target relevance未知，publication completeness unknown。
- 初版v1仍有5dev嵌套target.source_evidence.path旧路径，root/spec发现后保原v1/seal/失败报告，另v2显式映射own inputs/source01.xml。main audit保完整原target/原新hash及可逆path relocation，description/flags/locations不变，递归path检查仅own allowlist。
- 最终v2实际冻结UTC2026-11-04T10:47:44，33file seal SHA3a4224b02f371d283f57d43117981ebc5d7850708bbf2645af852d85678ec9f9。20source pins、145原准备/source/seal保护0diff；root又核33seal/923历史文件无变化。
- b0_spec_review及b0_quality_review独立静态PASS；3内容SHA、投影/目标/5相对链接/JSON均核。原94c实现脚本/单元测试无变化，本批不运行331实现tests冒充B1完成，仅作合同静态检查。
- 材料在work/v3-finish-20261104/b0-frozen-v002，旧b0-frozen保留；队列/runtime/派发由B1实际绑定，当前not_dispatched/attemptnull/metricsnull。B0第一项experiment-family科学部分未勾选，工程冻结部分完成。
- 本批主题 docs: freeze batch contracts and isolated worker protocols；随后直接B1生产队列，连续goal active，不算科学H通过。

## 2026-11-04 V3.4 B1：不可变批量队列与显式恢复

- 基线73a3288；v34_b1_implementer隔离worktree独占实现batch_jobs.py及26项必要RED→GREEN测试。init/claim/record/status/validate/resume/retry/recover/revise与工程snapshot collect均有标准库API/CLI；没有Python假subagent调用，B2实际提取尚未派发。
- 单写者锁、expected head CAS、原子no-replace发布、不可变history/attempt/result/revision；跨job head前进不夺取合法claim。失败进程可保留零有效artifact和部分字节诊断；拒收写独立审计，不伪造有效failed result。resume只读；重试/中断恢复/修订均需显式原因，不无限重跑。陈旧writer lock需检查，未做自动抢锁。
- actual source/protocol/split/rules、候选/决定present或absent、代码/reader/options/skill闭包及实际claim执行身份均进fingerprint；unknown模型禁止跨run预测缓存。只有完整typed graph全重放的原attempt可作为frozen artifact replay，不把pin当真实性/科学证明。logical panel ID与旧PMCID通过同DOI+原article SHA桥接，不改旧registry。
- Root发现整skill references复制给worker会带跨论文验收示例，先RED后改为仅stage可信Python脚本；payload runtime也只投影script pins，完整实际代码/指令closure留main，controller回填完整claim runtime。输入/协议实体副本，输出独占，拒绝跨job/链接/extra/半写及终态后新增文件。
- 初轮spec发现DOI、job投影target hash未绑定及协议顶层可夹带global examples；质量再发现split/groups、材料/缺项/family/publication/数值规则重复声明冲突、畸形typed registry裸异常漏拒收审计。均保留初轮报告/350或353旧测试与探针，最小修复后新freeze复审通过；不把旧绿色测试当最终验收。recognized groups核每job paper ID/DOI/split，minimal无groups仅byte pin，不签发科学分组证书。
- 最终脚本SHA2ba8e0f69cd9d6d1e32ded22dc938da3d148af8b6bdff9fd9cd85d1b3c4f62a6；test5469ac07…、ref0fc1e8da…。owner357 tests OK111.741s；root fresh357 OK100.493s、no-site focused26 OK7.830s；spec增量26/10.519s及quality26/7.438s+16独立探针PASS，均绑定相同freeze。
- actual10仅hash/copy初始化，20来源SHA不变、48 declared_unacquired与2实际401保留、10queued/0claims；root新包真实move后禁socket/拒原source与冻结目录读取重放成功。heldout正文/数值仍未解释，publication unknown、family/H pending、analysis_ready=false。923历史文件、33冻结文件及145准备/来源保护记录均0diff，三类计数不当作去重总数。
- 明确synthetic三job中断恢复保留failed recovery与旧字节，状态succeeded/needs_input/succeeded、attempts1/1/2；它是工程恢复证据，不伪装真实论文提取或人工参考。证据work/v3-finish-20261104/b1-*和owner work/v34-b1-evidence-002至005均留存，初轮BLOCKED/CHANGES_REQUIRED不覆盖。
- 本批主题 feat: add immutable batch jobs and explicit recovery；直接继续B2真实宿主worker/串行路径与本地原文件读取，再B3/B4/B5及最终验收。连续goal保持active，不push/部署/安装/统计综合。

## 2026-11-04 V3.4 B2a：给定本地文件读取与worker工具基础

- 基线bb5ee14；v34_b2_implementer隔离owner。新增file_readings.py、batch_hostworker.py及35项测试，接入B1与skill短路由。直接本地文件使用source/protocol/job/runtime绑定，不伪造HTTP registry；既有registered reading/candidate/reviewed链保留。
- CSV/TSV/XLSX复用既有算法；DOCX全部member严格流校验后用旧parser；TXT byte/line、JATS有界physical channels。外DOCTYPE不解析/联网，内部subset及未知实体拒绝。初轮spec发现属性未知实体静默丢失，保留端到端错误成功证据后按真实start-tag byte范围修复，合法引用/comments/CDATA/PI/DOCTYPE literal保留。
- raw package不变，未审notes独立根pin完整raw图；quote/locator/完整数值lexeme和unknown状态核查不证明语义。窄file_reading可成功；原extraction默认candidates不能由raw/notes满足。错误图可重放而all_sources_read=false/needs_input，H pending、analysis_ready=false。
- worker仅自身计划/可信脚本，完整main runtime与其他job不外发。主控finalize/record，不虚构Python agent API。active output剪枝防并发写入假orphan，accept/终态仍严格查extra/source/runtime。quality发现不兼容frozen reader plan仍可revision/claim，修为发布前reader_plan门禁/new linked run；旧B1、compatible B2 revision及历史只读保持。
- 最终六文件freeze SHA e1f18bf5190a6de03045d5c11630538a54aab1e23dcd63c2c0dacfef86089020。owner392 tests OK143.409s；root392 OK137.492s、no-site35 OK46.451s，quick_validate/diff通过；增量spec与quality最终PASS。旧385/388/BLOCKED、首稿/各版hash及日志在work/v3-finish-20261104/b2-*和owner三个evidence目录保留，不拿旧通过代替最终版。
- 旧skill独立synthetic基线能AI转录摘要，raw CSV仅原文件/笔记；入口未指向已存在B1 queue，原绝对“无queue”措辞已追加澄清。118原产物+5输入未变，没有人类参考。新路由引导实际worker工具，详细API留reference。
- 实际DEV panel-dev02窄XML+XLSX读取完成read/finalize/record，无notes/原extraction未完成；实体修复版93文件真move、原路径消失/哈希不变，拦原数据和网（含2个validator子进程）重放通过。初次测试用function替换socket类打坏SSL，三case定位后仅改test harness为subclass；失败留史，未改生产，instrumentation不是OS隔离。证据b2-real-smoke-v002/move-offline-report.json。
- 实际四任务/host演示和十篇corpus仍待执行。本批仅提交软件基础：notes定位去重4000/8000/16000格实测约0.293/1.185/5.098秒，存在列表查重二次增长热点；真实136524格处理前另批优化，证据b2-notes-scaling-probe-initial.json。性能补丁及真实host完成后才勾B2，不把小fixture通过当大表验收。
- 本批主题 feat: add source-bound local file worker tools；连续goal active，随后性能/真实worker、B3汇总、B4评价、B5最终验收。科学H另列，未push/安装/部署/统计综合。

## 2026-11-04 B2性能：去除通道去重的二次增长

- 基线0697d42；同owner隔离树仅交reader/tests两文件delta，其他四基础文件逐byte等于该基线。每source SHA辅助set按完整locator/text去重，原列表仍按首见顺序；同locator不同text不吞并，重复字节source及不同note context保持，schema/数值/未知/出处规则未变。
- 计数式RED为1024独特channels产生523776次locator equality，超过8192工作量上界；改后0次。新增四项覆盖工作量、重复源、首见顺序和歧义；当前六种格式实际tiny parse确认locator值扁平可hash，不为未来格式扩通用框架。
- Owner39 focused/39 no-site通过；独立spec39与五差分、quality39与八差分PASS，核同六SHA/仅两文件变。Root396 tests OK123.973s，no-site四新增测试OK0.346s；完整35项基础no-site在前批已验。
- 合成bounded CSV同输入owner16k索引7.135s变0.0327s；root复测4k/8k/16k/136524格约0.0034/0.0067/0.0292/0.5672s，最大档parse另0.5135s。这是source-channel索引和空notes校验，不是实际论文/AI端到端或科学准确率。
- Reader SHA6c2d407fa0ce682ac6ef9708ca74a21c668020e3909afb19554632949560806d；test8e12ee6c…；freeze e60e16aa910f8fd9f8655ab07055e5d49c69c2303a6d9abe4a28935d531f0029。root b2-root-performance-*、b2-perf-spec/quality-review及owner notes-performance目录保留RED/旧慢版/差分/脚本/机器报告，未读取真实paper值。
- 本批主题 perf: index physical note channels without quadratic deduplication；实际三paper host加独立串行窄任务随后执行，B2/连续goal尚未关闭，H与全部后续门槛不提升。

## 2026-11-04 B2实际：三宿主worker与串行窄任务

- 基线f073b8f，未改生产算法。实际spawn_agent三个fork_none握手后claim、再followup各自独占payload，live list曾同时三running；主控另对dev02窄XML/XLSX任务串行read/finalize/record，其余三仍running时登记success。真实agent identity按工具返回，model exact unknown，非Python伪并行。
- dev01/dev04/dev03原目标分别封存38/15/17条AI未审notes，共70字段/声明而非样本；来源10项/四篇。全DAG/source/runtime重放后登记partial/partial/needs_input，窄任务succeeded。原请求candidates未完成，0原extraction success；source spans通过不提升语义、人审、publication或analysis状态。
- 首稿先pin后main检查，所有worker/raw首稿与accepted快照保持字节；245文件193142658bytes真move，原run消失，四validator子进程也加原数据/socket guard后重放成功。又对字节相同副本持久化245项before/after，move后from/run消失，保留原包被guard封禁，清单和所有SHA完全一致；不冒称OS沙箱/依赖免安装。
- 实际缺口保留：dev01正文/README常数冲突与secondary/model身份；dev04两actual401材料；dev03分隔符方案不符。DEV诊断comma为101records364cells/70widthwarnings，semicolon为101records909cells/0warnings，263逗号小数lexemes不变；旧源/原稿/数字规则不改，下一newlinkedrun显式配置。一次超大raw查看截断已披露，未声称逐命令bootstrap日志完整。
- 单列synthetic typed两job恢复闭包162文件：同一toy paper，注入recovery后旧attempt failed/newattempt succeeded，原test临时根删除后可重放；不是实际论文或自然进程崩溃，不混真实corpus计数。来源为既有test_two_job_plan_projection_and_synthetic_interruption_recovery，记录和源副本留work。
- b2_actual_evidence_review独立PASS：当前245全部SHA、source/首稿、history head5/6/7/8外锚、payload无其他paper、synthetic recovery及923+33+145保护均无差异；审查只核guard记录，不冒称重施guard或科学数值审稿。公开元信息见validation/2026-11-04-v3.4-b2-host-workers.md及v34-b2-20261104/summary.json，原文不提交Git。
- 私有证据b2-real-demo-v001、b2-synthetic-recovery-v001和b2-actual-evidence-review保留所有版本/诊断；B2工程完成并提交，本批主题 test: validate actual host workers and portable batch returns。核心十篇、B3/B4/B5与H未完成，连续goal保持active，直接继续B3。

## 2026-11-04 V3.4 B3：汇总软件和四任务迁移

- 独占owner隔离worktree，新增batch_collection.py及17项必要测试；五文件冻结与root集成一致。可逆namespace/当前历史分离/七类typed adapters、重复仅提示、未知family/身份/未审状态保留，无数值汇总或科学放行。
- reviewed_dataset合法相对来源与review-root路径在B1通用path猜测下被误拒；保存RED后改为显式manifest/ledger闭包，仍冻结validator重放并核own sources。绝对/逃逸/链接/别paper负例及新旧reviewed正例通过。
- owner413全量通过；root fresh413 OK137.746s、17 no-site OK16.610s。独立规格17项+四组探针、质量17项+五组探针PASS；此前失败/中间尝试保留。
- 实际取B2原四任务，无重写首稿：95索引记录含70 AI未审notes、0 observation，96复核队列、0 duplicate hints。281文件真move，before/after全SHA一致；冻结outer toolchain -B -S -I重放通过，原B2/source/prep/frozen路径及socket受guard，四个validator子进程均受同guard且0退出。不是OS沙箱/免依赖分发，不是十篇已完成。
- root历史923、冻结33、准备来源145、B3准备六项均0差异，计数交叠不合计。实际证据与双审、日志、初稿留私有work，公开只提交代码和去内容摘要。
- R/D完成度审计发现旧correction仅验证延期/不覆盖，无新值版本完整接受导出。保留旧报告并复开原R2合并项，新增显式review1.1补项设计，先完成后再绑定十篇实际runtime；人审H和独立数值gate仍pending。
- 本批主题 feat: collect immutable batch outputs with portable review indexes；核心十篇、B4评价工具、B5/F未完成，连续goal active，不push/安装/统计综合。

## 2026-11-04 R补项：review1.1更正全生命周期

- B3后完成度审计复开R缺口，隔离owner新增专用review_corrections helper、显式init API/CLI；默认1.0严格形状和输出字节保留。固定前驱闭包/16级预算/同逻辑对象/实际物理变化，新accept显式本地与跨版supersedes，新mapping另接受，1.1人工receipt绑定当前inputfp，不继承批准。
- R2 correction字段/lineage重派生；更正仅指定mapping，不能借fresh第二mapping改另一观测。metadata/ID改名不算科学revision。B1/B3生产未改，旧源+新源显式own-job pins、仅当前candidate索引及base/provisional视图保留。
- 合成source→reading→candidate mean10→12，保留old/proposal0/field-only0/new/JSON/CSV/human空视图七产品，root新实现重放并独立核10/12。H0/analysisfalse；未制造真实论文错误或人类批准。
- 首轮20测试/433全量/spec PASS后，quality独立发现ref额外标签noop bypass与真实第二quote occurrence误拒。保留CHANGES_REQUIRED/原冻结/失败；只helper/test最小修复，用resolver真实键+实际quote offsets，新增反向控制。最终22新增、owner435 OK192.340s；root435 OK192.870s、22-S OK30.477s无skip，skill检查通过。
- 独立spec fixed22+五新增探针PASS，quality fixed22+两原缺陷+五corner PASS；两次冻结/报告不覆盖。八file在最终验证窗口一致，root仅任务进度文档更新；923历史/33冻结/145原准备来源/六项十篇准备streamSHA无差异。
- 本批主题 feat: close correction lifecycle with scoped revision provenance；工程R补项关闭，连续goal仍active。接十篇实际source-first jobs，再B4分批预测冻结/评价器/材料包及B5/F；正式H/独立数值参考pending，不push/install/统计综合。

## 2026-11-05 V3.4 B3：十篇实际宿主任务与迁移

- 延续Nov4工作根，跨本地午夜执行但不重命名旧pins。代码固定a0d7eef，十fresh fork-none实际identity握手后claim；初波留存3 running观测，后续主控调度2reader+隔离B4Aowner。未结claim峰值5包含已交付待主控验收，不能作runningreader计数。
- 保持原5dev/5heldout/20sources、targets/protocols/split/numeric，只DEV03在newrun冻结已校准分号。十attempt+十result/head20，9partial/1needs_input；815AI未审notes/20coverage，typedcandidate0/canonicalobs0，无人审/科学准确率。
- 10XML/6XLSX/2CSV/TXT/DOCX，19complete+1DOCXpartial(revision_properties_not_read)。有限语义选录、raw/secondary/model区分；48declared_unacquired+2历史401/family/publication unknown原样，不自动汇总或推n。
- hostreports保留各自scope/commands/timings/截断：一例宽搜同文件refs/审稿子文后排除、写前SyntaxError、两次数字crop被拒后才首有效发布。所有首稿全output pins、accepted和collection副本一致；主控已见heldout01部分numeric进度，确切UTC未知但顺序/区间已记，不冒称正式盲测。
- collection592files/271113089B；全包真move、durable592before/afterSHA一致，原run存在但guard拒读。Frozenoutertoolchain-B-S-I验证，十已知Python validator子进程guard+return0；非OSsandbox/外部runtime仍需兼容。根原run549pins采集前后不变。
- 独立actual证据审查123/123PASS，2283唯一文件流hash、20原source mapping、923/33/145/6/5保护集、28py Gita0d7eef外锚及首稿链核查通过。仅metadata/hash/静态harness，未重复guard/435，未认证平台身份/科学语义；root并发声明与可核范围分开。
- 本批无生产算法变化，沿用435软件基线+已有B3/R规格质量审查，实际流程/移根及独立证据为新增验证。主题 test: validate ten actual source-first jobs and portable collection；随后B4A/B/C和B5/F，goal active，不push/部署/安装/统计模型。

## 2026-11-05 V3.4 B4A：预测冻结与lossless当前断言视图

- 唯一owner隔离tree basea0d7eef；新增evaluate_extraction.py archive-only API/CLI和27项测试，外部immutable PredictionReceipt保留原manifest身份，完整B1闭包/历史/protocol index/当前claim view复验，native no-replace/锁/active拒/当前槽位不回退旧结果。
- 当前字段单位保留未接受/unknown/blocked；只精确lineage alias或同content重复引用合表示并保留全部pointers，不把rawcells/base/history当新科学预测；R1.1单mapping scope先于innercandidate展开。source_reported/legacyorigin/labels不变作者直接值/科学身份；此批无评价器/参考加载/人工包。
- 005/006/007失败和绿色旧窗口保留。spec发现malformed runtime/history非JSON异常和重复notes覆盖pointer；quality发现head/sidepin Python等值bool/float越界、..//与Mac case真实目录alias自复制。008只B4局部结构/canonical、limited legacy error envelope、pointer union、rawsymlink-first+norm+physical samefile containment修复，无B1/B3/R暗改。
- 最终owner462 OK207.074s/-S27 OK43.273s，root462 OK217.860s/-S27 OK52.659s无skip，69source稳定/6交付SHA匹配/skill和diff检查通过；spec独立27-S46.163及路径/旧probesPASS，quality独立原5probes再次PASS，不伪称重复全量。
- 实际十篇原549文件不变，815 selected notes(19 distinct evidence SHA vs20protocol source pins)，581files/269692262B真move，externalreceipt SHA/bytes不变；-B-S-I guard命令调用public API，10knownPythonchildren0。另root独立审查后实际CLI validate通过19.143s，未另施guard；scope分开。
- v001库publish后root包装未asdict导致serialize TypeError，空receipt/包/失败保留，不补造旧anchor；独立v002 corrected asdict freeze+validate成功。actual证据审查90PASS/2248unique streamSHA+原statement pointer一致，未重施guard/CLI，也不认证科学数据。
- 发现继承B1普通child-output和B3..alias selfcopy，安全probe恢复源且无publish；后B4B0边界与已审历史profile兼容单独修复。当前normal actualcore/source/package均hash不变。B4B1还需可公开API验证的source-bound canonical-context overlay(不能只造matcher内部字典)，及评价/后B4C kits/B5F。
- 本批主题 feat: freeze replayable batch predictions with source-bound field views；目标持续active/Hpending，不push/部署/全局安装/统计模型。

## 2026-11-05 — B4B0 trusted compatibility and collector containment

- Shared pre-mutation raw-path/physical identity guards close B1/B3 self-staging aliases; B3 head and pin types remain strict.
- Four finite whole-inventory legacy profiles from A0/final008 Git anchors, deliberate allowed tuples, current trusted child dispatch and current instruction bootstrap preserve old bytes without executing supplied code for self-authentication.
- Root474 PASS250.855s;39 no-site PASS88.926s; owner474 PASS252.930s. Final spec13-S and quality9 targeted PASS;139 Git entries and13 instruction pins independently match.
- Actual581 prediction/592 collection files remain identical after current replay;20 current-trusted guarded children returned0. Original923/33/145/6/5 seals unchanged (1112 unique). Guard is Python instrumentation, not OS isolation.
- Preserve window002 malformed-runtime failures and classified baseline/harness attempts;003 restores preflight. Quality records P2 prediction-flat B3 producer safe rejection, to be fixed FIRST in B4B1 before final acceptance. No source migration, actual human reference or scientific accuracy claim. [Validation](validation/2026-11-05-v3.4-b4b0-compatibility.md).
- Next: P2/context/reference evaluator, two annotation kits, independent forward/final gates; continuous goal active. No push/install/deploy.

## 2026-11-05 — B4B1 source-bound field evaluator

- Closed copied-input EvaluationReceipt reports, current-trusted rederivation/CLI, strict18-key defaults and pre-reference/None graph/context/rules validation; external reference scope/actors/exposure recorded without fabricating people or labels.
- Public source-backed DOCX1.1/unaccepted-review/B1/freeze/context/synthetic-reference flow reaches one mean1/1 numeric/P/R software evidence; real science stays null. Field-token source scope, predicted-unknown denominators, partial-role support and explicit countN_A fixes retain their RED/GREEN evidence. Different-byte declared-family overlap is blocking, not automatically independent.
- Root final003506PASS298.795s;31 no-sitePASS72.880s; owner002506PASS287.778s plus fixture-only00316/32 retests. Final11 SHA stable; spec/quality PASS withP3 helpdefer;139 old Git entries and13 current instructions match.
- Actual no-reference617file/273499209B report trueMOVE/guarded argparse/current10 children0; original581 freeze and report pins unchanged.9partial/1needs_input,815 review-required assertions,3040 scientific metrics null. Preservation1112unique (923/33/145/6/5 overlapping seals) passes. [Validation](validation/2026-11-05-v3.4-b4b1-evaluator.md).
- Next B4B2 closes a confirmed ENGINEERING graph-positive public-route gap using existing digitize and a bounded current candidate/supporting-file consumer; actual rule2 branch implemented while authentic H remains external. P3 module CLI description fixed there. ThenC kits/B5/F; continuousgoalactive, no push/install/deploy.


2026-11-05 B4B2：公开raster/categorical-X/linear-Y mean图形评价、严格actual规则/point-bound参考/混合provenance gate及P3帮助完成；root512 PASS369.279s、6-S PASS39.802s，最终规格/质量PASS。实际旧617文件报告兼容、新618文件273570149B报告真move/current10子进程重放、原581预测pins及1112 unique保护通过。先前规格三问题和质量synthetic-run问题已修复，失败窗口保留；actual H正例未运行，不伪造身份/批准/标签。见[验收](validation/2026-11-05-v3.4-b4b2-graph.md)。继续C标注包/B5/F，goal active。


2026-11-05 B4C工程验收：public kits/validate-kit、外置controller、两套独立闭合空白材料包、有限元数据/pin防泄漏和B1 split绑定通过。root537 OK404.962s无skip；全量-S537 OK344.835s/46Pillow skips；final005规格/质量及独立实物证据PASS。真实source-first36files4314924B、assisted617files274131725B，分别20原始来源/10协议，真move/currentCLI0+10children0，旧618报告10children0；4722原始+材料包paths哈希不变。保留SPEC两轮/QUALITY pin泄漏失败与修复、审计脚本路径/环境错误；实际H未造，原9partial/1needs_input/815未审notes/0typed不变。新增356有限Git记录+13当前instruction核对通过。见[验收](validation/2026-11-05-v3.4-b4c-kits.md)。接着B5独立使用/F，连续goal active，不push/install/deploy。


2026-11-05 B4C.1：真实独立合成forward首轮19+15未审notes/B3/freeze/None-eval通过，kits因B1有效pending别名不兼容失败；原部分结果/804移根文件/848完整树未改。新增严格四字段pending/absence兼容，拒绝审批/任意JSON升级；新增C423 whole113/47blob、old356不变=469、13当前指令及12显式tuple。root542 OK407.226s0skip，542-S OK347.149s/46Pillow skips；规格/质量/最终源码P2复审PASS。原200文件freeze直接生成12/212双包并真move/guardedcurrentCLI0+2children0；5852保护paths不变。见[验收](validation/2026-11-05-v3.4-b4c1-pending-gates.md)。继续版本化独立B5续跑/F最终证据，不冒充首轮即全通过/科学H通过；goal active。


2026-11-05 B4C.2：v002双材料包12/212交付通过，原V1评价报告因creator-local current名称变legacyC423而重放失败；两轮部分结果/848+255树/首稿原样保留。新增完整已注册创建者+物理文件闭包+对应输入身份授权的有限V1别名，未知/混合/错误创建者拒绝，普通无别名inert历史语义/V2不变；onlyvalidate_evaluation AST变，8guards不变。F7whole113/47blob、old469不变=582/13当前pin/14显式tuple核验。root552 OK473.693s0skip；552-S OK414.121s46Pillow skip，SPEC/QUALITY/最终源码PASS。原同SHA238文件报告当前guardedCLI2children通过；旧581/592/617/618最终代码重放及6154保护paths不变。见[验收](validation/2026-11-05-v3.4-b4c2-v1-replay.md)。继续v003只读独立验收及F最终证据/记录/提交；goal active/Hpending，不改首稿/报告骗过测试，不push/install/deploy。


2026-11-05 V3工程终验完成：实现cdddfe21，R0–R4/review1.1、D0–D4/D1.5/D2.5、B0–B5及F全部工程证据通过。552全量OK473.693s0skip；552-S OK414.121s46Pillow skips；最终独立SOURCE/EVIDENCE PASS，无已知源码/运行缺口。B5v003六条当前CLI/10可信子进程通过，原238文件报告同SHA/120988B、两轮部分结果/首稿/12+212空白kits未改；34scopes6219paths保护零差异。真实十篇9partial/1needs_input/815未审notes/0typed/0canonical/Hpending保留，软件通过不升级科学准确性。见[最终验收](validation/2026-11-05-v3-final-engineering.md)及[B5](validation/2026-11-05-v3.4-b5-independent-use.md)。最终记录本地提交后关闭native工程goal；不push/install/deploy/外部发送/统计综合。


## 2026-11-05 V3 后续 A：可移动完整包、CI 与使用文档

- 起点 `3e99d50`，新隔离分支 `codex/v35-delivery`；旧 V3 工程 GOAL 已完成，不重新标 active。用户认可发布→入口→行为评测→真实候选/人工基准分批顺序，允许 subagent 和本地测试/commit，并要求 README 及时更新。
- 单一实现 owner `delivery_implementer` 负责构建器、7 项测试和 CI；主流程维护 README/路线/设计/计划/验收。随后独立 `delivery_spec_review`、`delivery_quality_review` 顺序审查，两者最终 PASS。
- RED：初始 7 项因构建器缺失失败，加入目录外操作契约/合成词表后补充 RED。首轮移根 B1 的直接 `-I` 启动无法导入同目录模块，保留失败并改用其实际支持的 `-E -s -S`；不修改冻结运行时。普通与无 site-packages GREEN 均通过。
- 主流程全量 559 tests OK 470.620s / 0 skip；主流程最终 7 项 `-S` OK 4.240s。审查额外验证读取/写入/manifest 后异常及 KeyboardInterrupt 清理、目标目录竞争保留对方哨兵。CI 原 7 分钟草稿按历史全量耗时改为 20 分钟，标准库项显式用 `-S`；只验证本地命令和 YAML，远程 Actions 未执行。
- 新构建器采用确切白名单；52 文件（含 47 个原 skill 文件、B4 评价器、操作契约、合成词表、PORTABLE 和 manifest）。无 Git/原仓库依赖的移根运行完成 extraction、B1、B4 freeze/validate 及 current profile 重放。相同源构建的 payload/manifest 字节一致；未知代码后缀私有哨兵不会进入包。
- 独立规格审查根据原 SKILL.md:61 确认 raw-format 开发验收 CLI 为完整仓库专用，不扩大运行时范围；PORTABLE/README 明示其排除及历史开发清单链接边界。完整包覆盖提取/读取/批处理/B4，必须保留整个相对布局。
- 实际包 `work/v35-delivery-20261105/portable-v1/`，52 文件；manifest SHA256 `7763472cbd5677f1623db6994db8484bdeb4e451dac2cd53822c37852beb149d`。逐条文件 SHA/大小零差异，外置 receipt/失败/审查/测试记录在同批 evidence 目录。
- README 更新 V3.4 工程终验、真实十篇限制、完整包和研究者用法：提取→封存→复核可跨论文并行；assisted 与 source-first 独立二次提取分开，原稿独占，主端单写者，AI 不提升为实际人工身份。本批没有自动复核调度器，也未精简原 skill 入口或新增行为 harness；B/C/D 计划单列。
- 现有 skills、benchmarks、tests/fixtures 对起点无改动，旧真实工作产物不在本批写入范围；9partial/1needs_input/815 AI notes/0typed/0canonical/Hpending 不变。没有 push、Release、全局安装或人工标签。验收：[A 交付](validation/2026-11-05-v35-delivery.md)。
- 本批本地提交主题：`feat: add portable skill bundle and CI with current usage docs`；主工作目录以同一提交快进，保留隔离工作区和证据。实际提交哈希以 Git 为准。


## 2026-11-05 新持续目标 P0：检索与大规模提取复核

- 起点 `80347b9`，当前原生 goal 初查为空后按用户明确 `/goal` 请求新建 active。新隔离分支 `codex/research-scale`，工作区在 ignored `work/research-scale-20261105/worktree`；旧 V3 完成目标原字节归档，不篡改其完成证据。
- 用户要求合并近期关于发布/渐进加载/行为评测/真实候选、百篇千篇调度、提取封存后复核及科研检索的讨论，写 plan 后直接实施。设计与总台账、S0 可执行计划已写，README/路线/GOAL 同步。
- 两个独立只读 agent 分别做检索规范/API 与旧 B1/B3 规模架构审查。检索侧依据 PRISMA-S/Europe PMC 官方资料，区分报告充分与检索充分、末页游标与预算截断；调度侧核实旧状态/领取/接收会全图重放、B3 不支持 active 生产者，建议外层 20/50 有界批次而非直接放宽旧核验。
- 读取性访问保留证据：PMC 正文入口遇验证页，改用原论文出版社开放页；Europe PMC 当前 REST 指南在不同访问端可能403，文档/团队公告用于契约，实际行为仍须 S1 小流量验证。不把索引条数或单一公开来源当作生态学检索召回保证。
- 基线包 7 项通过 3.865s；前批完整 559 项结果保留为历史基线，本 P0 仅改文档，不重复全量慢测。S0 之后按相关代码变化运行回归。
- 全阶段单一生产 owner，独立 SPEC→QUALITY 后本地提交；真实论文/附件、首稿和失败记录保留，正式研究者/H 门槛 pending。原 9partial/1needs_input/815未审notes/0typed/0canonical 不升级。不 push/install/deploy/改账号或网络配置。
- 本 P0 提交主题：`docs: plan reproducible search and thousand-paper workflow goal`。原生 goal 持续 active，接着 S0 先测试 RED 后实现。

P0 审查收尾：初次 SPEC 发现 S0 严格协议漏概念/同义词、日期角色、限制理由和冻结资源预算字段；在生产实现前补齐具体 schema、低预算约束和非空正反例。原 FAIL 与最终 SPEC PASS、独立 QUALITY PASS 分别保存，87 个文档链接与归档原字节核验通过。P0 只暂存八份文档，S0 owner 的未完成代码不混入。单次公开 API 形状探针已保存原始 11111B 响应/请求：PRISMA-S DOI 查询 HTTP200/1记录/无 nextCursorMark，仅证明该小请求行为，不当作 S1 客户端验收或正式生态学检索。


## 2026-11-05 S0：冻结检索协议与离线记录核心

- 起点 P0 `bd97f8d`，单一 owner `s0_search_records_owner` 只新增 search_records.py/search_contract.py/test_search_records.py；主端补明确合成 examples/search-records 与 README/验收/路线/GOAL，未注册新 SKILL.md 或改 A bundle。
- RED18tests/25缺实现失败，补完整协议字段后RED20/29；24项边界测试另发现表头被低字段预算误限、JSON1e999溢出traceback，原失败保留后修复。最终24 normal 7.455s、24-S 7.587s、旧bundle7项4.077s通过。
- 主流程全量583 OK477.180s/0skip；独立SPEC专项normal/-S各24及语义/定位/预算/receipt探针通过，独立QUALITY-S24和68/68实际CLI畸形JSON/重填哈希/路径等边界通过；冻结源码hash与最终审查一致。
- 主端三条合成CSV实例：重复源ID、DOI候选、无DOI/摘要、Unicode和第4–5行引号内换行保留，声明命中1000而实收3、searched_at unknown、coverage unknown不变。四文件数据包1739B capture receipt SHA645de9734691a456531ae9029109fa0ed463a1b316efa9ea432a88d9290d79c0，实际移动/独立两脚本/-S/无外部PATH与PYTHONPATH核验通过。
- 新SKILL之前的独立baseline只给协议/CSV/可用工具，正确完成登记并说明1000/3未对齐、日期未知、检索与筛选未完成。该场景baseline没有失败，只作为dev证据；不声称后续技能已测提升或held-out/科学正确率。
- 原始RED/失败/GREEN/完整回归/双审/探针位于 work/research-scale-20261105/s0-evidence，实例s0-example-001、baseline行为behavior-baseline-001；均保留。旧extraction skill/evaluator/trusted profiles和真实研究历史无变动。
- 本批工程不含API/RIS/筛选/千篇调度，正式研究者/H门槛pending。S1a有界API计划已准备并经独立只读方法审查，明确拒绝自动重定向、跨所有attempt预算和状态优先级，后续再测试实现。无push/Release/安装/网络配置改动。
- 验收：[S0](validation/2026-11-05-search-records.md)。本地提交主题：`feat: freeze search protocols and replay canonical bibliography imports`；整体原生goal保持active，直接继续S1a。

S0提交收尾修正：59853f7 中合成CSV采用CRLF，暂存检查输出4处行尾空白，但同一shell继续执行commit，检查没有阻止提交。保留该提交/首版输入和s0-example-001/原baseline；只把合成示例行尾改LF，另开s0-example-002重放/移根通过（3条/物理行2、3、4–5/日期unknown仍然成立），新capture SHA86aa65c9fb84ff356e6e03f8f19155ae5d32f8c71ca545f4ee47c52718be2dbe。生产代码无改，不重复583慢测；后续检查单独确认exit后commit。补正提交主题：`fix: normalize synthetic search example line endings`。


## 2026-11-05 S1a 计划就绪：有界 Europe PMC 客户端

- 起点 S0 928708a；S1拆成API客户端S1a与RIS/检索SKILL/发布S1b，避免一次塞入多个子系统。新计划固定 endpoint/core/json/synonym=false及明确wire/回显类型，不改S0协议或旧提取核心。
- 独立检索方法审查提出3点：关闭urllib自动重定向、所有attempt共同计预算和间隔、deadline/截断/异常/Retry-After同时命中的状态优先级。计划已逐项具体化；原始body在解析前持久保存，网络失败不使用S0异常rmtree包装删证据；不可预期中断保留incomplete数据，不当封存成功。
- 下一步单一owner新增epmc_search.py/test_epmc_search.py，先模拟状态机RED再实现，随后独立SPEC/QUALITY及<=3页/30条生态学query与单末页实际验收。前置11111B单DOI探针只作为形状证据，不能替代本客户端验收。整体goal active，不push/install/改网络配置。


## 2026-11-05 用户场景补充：本地文献库优先

- 用户明确许多正文/附件需依期刊权限自行下载，实际典型输入是本地大量论文/附件。保持当前active goal和已完成P0/S0，不重置；S1a按已授权范围收尾后优先L0→K0→L1→L2，再继续S1b/S2/Q/B/C/D/F。在线搜索仅为并列发现/缺件入口，本地无需先API/DOI/下载历史。
- 独立源码审计确认：现有 direct file_readings 的READERS和channels无PDF；旧附件read_pdf保留页/行但不是OCR，旧候选链依赖真实网络registry。本地必须有显式provenance，不能填假HTTP200/URL/下载尝试，也不能把外层PDF原型或notes当批处理候选。
- 新增本地库设计，更新GOAL/总计划/README/路线：原目录只读，输出独立；平铺/子目录/映射，filename/同SHA只给提示，不自动合paper/study；缺件/不支持/未分配/统计身份未知保留，H独立pending。
- L0做目录清点/配对，K0前移完整旧实现兼容登记，L1接direct PDF和本地附件链，L2要求实际typed候选→复核→新版本/导出，不只交索引。没有用户库路径时先合成目录/既有允许来源工程验收，不声称已读用户真实库。
- 当前S1a初稿24 tests虽通过，独立SPEC实测4处deadline/计数/严格pin缺口，FAIL与probe保存；同一owner正在新增RED/修复，不跳过审查发布。新优先级不扩大其API范围，也不因改计划丢弃已授权工作。

本地优先设计复核收尾：独立只读review提出完整传递模块/资源/解释器/外部reader身份绑定和两处旧顺序措辞；均修正后final PASS，原审查保留。七份本地优先文档链接通过，单独检查diff退出0后只暂存这些文档；S1a未完成源码/预算补项不混入。本地提交主题：`docs: prioritize user-supplied local paper libraries`。


## 2026-11-05 S1a：有界Europe PMC真实检索与留证

- 起点9aa7f3f，期间用户本地优先要求另提交ea73400；单一owner只新增epmc_search.py/test_epmc_search.py，S0 helper/旧提取core/registry不变。原始RED和每轮失败/修复都保留。
- 首24项虽通过，SPEC实际发现解析后deadline、EOF边界、累计unique>hitCount和float pin四缺口；RED014后28通过。SPECv002又发现失败/异常状态丢最终deadline次诊断，RED023后30通过，v003PASS。
- QUALITYv001用984350B协议/18页有效输入实测：raw17.7MB但attempts35.4MB超过自身reader32MiB，client错误封存exhausted。原坏包/SHA/repro保留；共享预请求metadata预留、header4096前缀声明、精确array计账修复后在第17请求前bounded/attempt_metadata_budget，16记录与31473455B台账可重放。进一步writer/reader同限流式JSON，超表示上限留原件/有界prefix/incomplete诊断不封存成功。
- 最终39 normal3.317s/-S3.820s、SPECv004和QUALITYv002独立39+原复现/headers/前缀等探针PASS。早期611全量481.394s作为baseline保留；最后代码另跑622全量OK468.577s/0skip，不把旧数字冒充新版本。
- live001(先前1f60837b)与live002(最终b743ec30)各4次实际请求：DOI终页1条，生态关键词报告1006/实收3页30条，bounded/max_pages。两轮12+12文件由当前三脚本副本/-S/无Git/PYTHONPATH/外部PATH迁根离线重放0，首轮原件/receipt不改。元数据不等全文、检索充分或人工确认。
- 最终脚本SHA b743ec3089fad51cfcea2c01013a0e74737894ff22e6200a9d02e57bc4578151；测试SHA346794bd5bac95092d19e6041ff041bbd26c5a77f431edf5854695fb5cc99492。s1a-evidence/001–039及spec/quality全部保留，原始网络metadata放s1a-live-001/002，不入Git。
- README/GOAL/路线/plan/验收及工程协议示例同步。S1a仍为CLI，RIS/检索SKILL注册与A发布包接入未交付；按本地优先继续L0a→配对/K0/PDF/本地typed闭环。L0a四文件实施计划已写，独立readiness READY，补齐重新核验预算耗尽退出2的明确语义；不要求用户搜索历史或逐文件人工批准。
- 验收：[S1a](validation/2026-11-05-epmc-search.md)。本地提交主题：`feat: capture bounded Europe PMC searches with offline replay`；不push/远程CI/安装/配置改动，整体goal active。


## 2026-11-05 L0a：本地目录清点实施与审查

- 起点 `f841257`，单一 owner 只新增 research_pipeline 三个实现文件及 test_local_library.py；根负责四个合成示例/说明、README及验收/计划记录。无需搜索协议、DOI、URL或网络登记；未改旧 extraction runtime/可信历史。
- 初稿 35 项通过后，独立 SPEC 合成探针仍发现完整遍历条目不守恒、触限原因与数量/配额/深度矛盾。原 FAIL 保留；RED09 八个子场景复现，修复后普通/-S各38项通过，SPECv002独立正反例PASS。没有将测试数当作安全或科学正确性的证明。
- QUALITYv001 又复现发布 stat/replace 间并发同名文件被覆盖、根打开后 fstat 错误泄漏 fd、mkdir 后 open 失败残留自身空输出目录。报告/脚本/首轮探针保留。同一 owner RED13/14 后用原子no-clobber hardlink发布并补fd/早期out所有权清理，最终43普通/-S通过；SPECv003/QUALITYv002独立正反例和真实新link边界PASS。最终严格冻结全量665项/476.552s/0skip通过，源码与审查hash一致。
- 根合成四文件试跑核对 unassigned/重复字节提示/not_checked与实际来源核验/迁根；两篇既有允许的正文和附件共4个PDF、21154949B只清点字节/文件头，不宣称解析。原始来源SHA保持；独立运行时三文件副本在无Git/PYTHONPATH、-E -s -S -B/无外部PATH环境实际迁根核验4来源通过。root smoke首个helper误用3.9不存在的file_digest，CLI前失败已保留，改流式SHA另建目录试跑成功。
- 中间root-full-001为660项/521.686s通过，但跨修复窗口仅作中间记录。最终源码严格冻结的新root-full-002为665项/476.552s/0skip通过；当前状态见[L0a验收记录](validation/2026-11-05-local-library-inventory.md)。L0b显式配对仍未实现，后续依次K0/L1/L2，整体goal active。

L0a收尾：最终runtime004三文件副本无Git/PYTHONPATH/-E -s -S -B/无外部PATH，真移动source/index后核验4个PDF来源成功；原四PDF SHA/大小最终重查一致。最终合成示例005为4unassigned/1重复字节组，原输入SHA/size/mtime不变。所有旧source/profile/evaluator/fixtures与80347b9无差异。独立L0b计划审查发现ID唯一性、raw-pin纯函数边界和issue payload三处规划歧义，draft003修正后review002 READY；001/002/003草稿与失败审查保留，root在L0a验收后提升正式计划。README/GOAL/路线/计划/验收同步，本地提交主题`feat: inventory local paper libraries without search prerequisites`；不push/安装/远程CI，整体goal active，下一批L0b尚未实现。


## 2026-11-05 L0b：显式本地配对实施

- 起点 `36c53f7`，上一goal turn为有效开发/提交进展；当前原生goal仍active，按已审定L0b计划直接实施。单一owner仅新增mapping_contract.py/library_mapping.py/test_library_mapping.py，root负责README/示例/验收/计划与提交，独立只读K0准备审计并行进行。
- owner-v001–v015保留RED、fixture修正、首轮失败及各版GREEN。初稿普通33项/1.520s、-S33项/1.519s通过，已冻结三SHA进入SPEC；独立SPECv001为55项合成探针+256关系组合PASS，QUALITYv001独立14组故障/资源/CLI探针PASS，最终698全量479.625s/0skip通过，不拿前批665项当新验收。
- 根字面执行新四文件合成示例：4files/2papers/4bindings、metadata-only not_checked/fresh checked；实际迁移包并移走原index，五py独立副本/-E -s -S -B/无Git/PYTHONPATH与外部PATH重放成功，来源SHA/size/mtime不变。mapping2573B、SHA ff89ec97d2c17a0a930135daa644ee2f22b8e03e55a6b8b1d9b0ce46b8752971，证据l0b-example-001。
- 独立根规模试跑l0b-scale-001：1000独立合成TXT/41000B、1000明确toy paper/正文绑定，全部assigned、1000来源核验、无冲突；scan0.188s、freeze含来源0.542s、validate含来源0.243s，来源不变。这是清点/配对工程，不是1000论文解析/worker调度或科学提取；owner另有1个附件共用给1000身份的关系测试，两个规模场景明确分开。
- 根缺件CLI试跑l0b-missing-001：只有3合成来源，checked不冒充材料齐全；退出3/unresolved/唯一paper-B的missing_attachment(supp-B)，paper-A两完整关系保留，未解决paper1。
- K0只读审计实测当前46runtime/33collection/34prediction共113pins/47独立对象与80347b9/cdddfe21同字节；原582pins/13instruction不变，现有legacy未覆盖今天整体。拟下一批完整注册113pins/16有限组合/1完整creator alias；registry自身变化采用已提交parent库存随下次core改动同行登记，不求自指固定点。K0尚未实现，不改旧core或执行保存代码。
- 当前验收记录：[L0b](validation/2026-11-05-local-library-mapping.md)。不push/安装/改配置；PDF/实际typed候选/复核闭环仍待K0/L1/L2，整体goal不缩围。

L0b收尾：初稿三SHA在SPEC/QUALITY/最终full窗口相同，无源码修复后重跑；55独立SPEC checks+256关系组合、14独立QUALITY故障/资源探针通过。普通33/-S33与最终698全量479.625s/0skip通过；四文件例子、独立五py运行时迁根、三文件缺件CLI和1000独立合成小文件工程试跑通过。L0a原四文件、旧skill/evaluator/fixtures/builder不变。README/GOAL/路线/计划/验收同步；本地提交主题`feat: freeze explicit local paper and supplement mappings`。整体goal active，K0草稿002已独立READY但须等本L0b提交后正式登记，不提前改core；无push/安装/远程CI/配置修改，科学H仍pending。


## 2026-11-05 K0 计划正式交接

L0b已以57c6c9c本地提交、698全量/双审验收后，root提升K0 draft002为[正式计划](superpowers/plans/2026-11-05-local-library-compatibility.md)。独立planreview001提前发现ignored外置基线依赖、C423测试scope及F7历史14被新边污染；修正为可信固定Git producer自包含单测、registry+三tests四文件、历史projection与新16分开，review002 READY。原582/54/4与新增113/16/1、13instruction、TaskA先捕获原始V1、TaskD四条真迁根/currentchild/原件保护等门保留。

矩阵为一次正常full、受影响compatibility/bundle的-S及四条guarded-S；生产若超literal-only须按实际风险扩验。K0尚未生成前置报告或修改core，先TaskA再放行owner。此批只更新6份计划/索引/记录，代码保持57c6c9c测试版本，不重复698慢测。首个root计划提升helper在执行前因stdin编码SyntaxError失败，工作树仍clean；失败另存l0b-evidence/root-plan-promotion-failure-001.log，改ASCII helper及apply_patch后成功，不改已提交代码。提交主题`docs: hand off reviewed whole-profile compatibility plan`；整体goal active，不push。


## 2026-11-05 K0：有限完整前驱兼容实施

- 起点30063d4，上一goal turn为有效开发/提交进展。root先执行TaskA：完整46runtime+evaluator对80347原字节核验后，当前受信fixture实际生成239文件合成V1，外置receipt SHA5653cc06639cbe707b833189034ecfa4871b9dd82272d4d9551f023cd239f997/114124B。清理原case后currentCLI0/1typedchild，原包与source不变；没有事后重造“变更前”基线。
- 单一owner只改registry literal及三tests；582/54/4逐值保留，新增113/16/1成695/70/5，13instructions、其余32script、evaluator及所有imports/functions AST不变。root掌握shared docs/实物harness/提交，独立审查不改源。
- 首RED的owned fixture目录冲突、有效RED后新增negative误用F7 registry组成合法完整F7的失败均保留；改为真实C423混合，未改生产。中间v006跨修正窗口exit99不当最终证据。最终v009 normal8 PASS35.743s、v010-S compatibility33 PASS120.443s、v011-S bundle7 PASS，均0skip/exit0/final4SHA一致，冻结v012/汇总v013。
- root四条实物路线均ownedcopy→真正move：617真实V1/592collection/238原始合成V1/239preK0，当前CLI -B-S-I与每child-S，10/10/2/1共23个当前W验证child，网与旧源Pythonguard启用。原六source scopes/receipts完整pins前后一致；581/618只保护不称单独重放，原labels/SHA/bytes不重写。真实十篇科学状态不变。
- 独立SPEC从Git/literal重导出、whole registry AST移除且仅移除本批metadata后与80347完整相同、15个有限行为probe、实物证据/最终4SHA均PASS。fresh QUALITY独立980组合/15完整库存负例、unknown inert端到端、23child与六原root/五外置receipt live pins全部PASS；探针自身失败版本不覆盖。root最终706全量525.310s/0skip通过，最终四SHA一致。验收：[K0记录](validation/2026-11-05-local-library-compatibility.md)。全部原始/首稿/失败保留，整体goal active，无push/安装/改网络配置。

K0收尾：README/GOAL/路线/计划/验收同步，只stage唯一registry生产文件、三tests及root文档。本地提交主题`fix: preserve pre-local-reader whole artifact profiles`。L1a独立静态准备已指出旧unsupported PDF reader-plan兼容、固定二进制实际执行绑定及累积预算、新flat helper的bundle白名单、K0 parent同行冻结等约束；尚未执行PDF或reader改动。L1b本地ZIP与L2实际typed候选/复核仍必做，不把本批兼容成功提升为科学提取完成。


## 2026-11-05 用户询问现成PDF解析器/skills

保持原active goal与f4b0436已完成K0进度。核对Docling、MinerU、GROBID、pdfplumber及MinerU/Anthropic公开PDF skill的官方GitHub资料，记录[复用评估](research/2026-11-05-pdf-backends.md)并同步README。后续PDF组件定位为已有引擎的预算/身份/定位适配，复杂版面优先比较Docling/MinerU，不开发新PDF/OCR模型；当前没有它们在本库的对照结果，不把功能宣称当准确率。

Root使用pdf skill做独立本机预检：stdlib生成1481B真实合成PDF，SHA24d784b8ea7e787da432f30c3f45d5d71d9f0681d259628e779c218e2a533e62，3物理页但打印标签i/7；实际绝对路径执行pdfinfo/pdftotext/pdftoppm -v均25.09.1，布局行数7/10/1，Café及空页符合预期，三张PNG已视觉检查。原来源不变，所有工具pins/argv/原始stdout与stderr保留在l1a-pdf-preflight-001。未安装/全局修改/模型下载/论文上传；这不是新direct reader工程通过，生产代码仍f4b0436。L1a精确计划继续外置编写，审查前不实施；L1b/L2/检索/规模/行为等总范围不缩减。

本轮只更新4份调研/索引/记录，85个本地链接与空白检查通过，生产/测试/工具对f4b0436无差异，不重复706慢测。外置L1a draft001保留原SHA，draft002仅把Poppler定位为轻量候选并将后端对照置于promote之前；均未实施。提交主题`docs: evaluate existing PDF parsers and skills before backend selection`；active goal继续，不push。

## 2026-11-05 E0：成熟PDF后端同批实跑

入口f2f3e7b。root仅在ignored外置E目录安装独立Python3.12环境、固定模型并执行同批5文件/47页；提交范围仅计划/研究/README/GOAL/验收/日志。Poppler、Docling native/标准、MinerU Flash/Standard共25次最终成功运行；合成机械检查、页号集合和原件pin保持通过，不等同完整内容准确率。另对Table S4默认分组错误做两次有界强制OCR诊断，MinerU改善、Docling未改善；无人工金标准或analysis_ready声明。

所有首次失败与修正保留：jieba wheel-only条件、root多进程入口、MinerU停滞下载转HTTP、校验器错误要求非选定元数据；重试不换版本/省略依赖/伪造marker，均受原阶段预算限制。耗时采用time -l命令real，RSS不是独立聚合进程树/GPU内存，原harness预算扫描开销不当解析速度。逻辑路径字节约6.48GiB，原Python3.12全局环境仍未安装Docling/MinerU/Torch。详见[E0验收](validation/2026-11-05-pdf-backend-evaluation.md)。

生产代码对f4b0436无差异，不重复706慢测；独立SPEC/fresh QUALITY均PASS，审查报告及pins见验收。91本地链接、空白、原始数据/失败保全与57已终止attempt核对通过；阶段累计1153.658秒，不把其当命令性能。L1a固定工具/预算/定位适配、L1b本地ZIP、L2候选闭环及完整goal继续；提交主题`docs: record same-cohort PDF backend evaluation`，不push。

## 2026-11-05 L1a：有界 direct PDF 工程验收

最终状态为freeze006/normal750/750-S（46可选Pillow skip）与独立SPEC004/QUALITY005 PASS；以下为按阶段保留的过程记录，最后收尾记录见本节末。

E0 文档提交 c3f05f4 后，独立计划审查 001/002 通过，提升[实施计划](superpowers/plans/2026-11-05-local-library-pdf.md)。任何入口/生产修改前，root 已从固定前驱 f4b0436 的 91 个 Git blob 封存 113 项/47 唯一 SHA 和完整旧权限表，并实际生成旧 unsupported PDF 的 108 文件 run、147 文件 collection 及 239 文件 V1。原 producer 移至保留目录；后续只运行当前受信验证器。七条旧路线的副本与真迁根准备完成，原件和 receipts 未变。

唯一 source/test owner 负责 stdlib 薄适配、固定 resolver/版本身份、累计预算/进程组清理、旧 PDF unsupported 原字节兼容及 bundle 闭包；root 负责入口、共享文档和真实 A/B 接入。专项测试记录保留在 l1a-pdf-implementation-001；偶发版本探测超时仍在定位，尚未冻结最终源码。EPERM 或未证实进程组终止必须 critical 阻断封存，不降级成已接受文档错误。真实接入、最终 normal/full-S、独立 SPEC→fresh QUALITY 及本地 commit 尚待完成，不能将开发中记为验收通过。L1b/L2/检索/规模/行为等总目标保持 active。

后续进展：owner 完成 121 项 no-site 专项并冻结 source/tests；root 实际 A002 受控 3 页 PDF 保持 7/10/1 行、Unicode 和空页 partial，B001 真实 SOIL 正文/附件 16/9 页文本 read，未审原文 note 与 B1 partial/needs_input 保留科学缺口。两者贯通 B1/B3 真迁根，七旧路线 26 当前 child、完整 53 文件包重放新 A/B 的 4 child，共 34 child 实际记录和全闭包核验通过。root owner 标识与 guard 换行脚本首失败保留后修正，不重造已封存首稿；原 PDF 和旧 receipts 不变。

normal full 为 738/567.232s/0skip/exit0，109 项输入前后一致；随后 full-S 为 738/562.100s/46 Pillow skip/1 ERROR/exit1，同样输入未变。唯一 ERROR 是 file_readings PDF 消费测试初始化时 pdfinfo tool_probe_failed，缺底层 runner 首因，不能沿用早期 dyld 诊断。root 保持生产/测试冻结，恢复 owner 只做外置有界诊断；不放宽预算、不盲重跑、不将错误跳过。独立 SPEC 已核 Git/AST/闭包和实际证据，仍因最终矩阵失败保持 PENDING，QUALITY/commit 未开始。详见[当前验收记录](validation/2026-11-05-local-library-pdf.md)。入口通过 host skill-creator 基础校验，五份索引/计划/验收的 91 个本地链接通过；这不是行为或科学准确率证明。

并行只读准备下一批 L1b：readiness 与 draft001 已保留，独立计划审查指出真实 central-record 预检、同 SHA 根 occurrence、独立账本/输出上限、B3 精确投影及真实 PDF 实物门五项阻断；作者另写 draft002，尚未实施。A+B1 非 PDF 只是 partial checkpoint，B2 claim 前明确选定 PDF 并绑定 L1a 是整项 L1b 必做。实际 parent commit 须在 L1a 双审及本地提交后固定，不预造；原生 goal 范围保持 active。

继续收尾：测试分层方案v002经独立review002 READY后，只改3份授权tests，8生产/入口pins保持；首轮test-delta预审另发现真实timeout/父已退出分支缺口，补强后的helper25正常/-S均PASS，消费者90的函数AST和双模式证据不变。freeze003、coverage003及handoff另存，preflight002 READY，root复核151项pin后以独占TMPDIR并行启动最终normal002/nosite002；均在运行，尚未主SPEC终判、QUALITY或commit。并行回归不作性能比较。L1b draft003已修清metadata error envelope边界并获有条件结构READY，仍等待实际L1a前驱提交，不提前实施。


L1a最终收尾：保留cold启动、EPERM与全部首失败，分别修复固定capture整数literal、Q1八字段UTF8稳定拒绝、Q2新PDF raw/evidence/coverage类型别名；旧格式/unsupported及mixed同SHA TXT路径保持。最新file_readings SHA110c36e85cac4f8433684945128ea4a1c011c39f21aee7e3b05e97f51dc490d3/33508B，helper SHA958bfb3cfa5dd0d15ae309a22cc60707da68155a69e51b158b510e86c3fb6c09/21165B，runtime/collection/prediction47/34/35、48unique，原695/70/5保留成808/88/6；13指令与保护生产文件不变。

最终full005 normal750/570.106s/0skip/exit0，no-site750/512.239s/46可选Pillow skip/exit0；109 full输入各before/after/current相同，owner151记录独立匹配（去重109但路径集合不同，union113）。真实新A005/B004原页/行/quote/span及partial/needs_input保持，七oldroute004与53文件bundle004真迁根重放共34current child匹配182Popen，原PDF/旧报告/外置receipts前后不变。SPEC004与fresh QUALITY005最终PASS，先前所有NEEDS_REVISION/PENDING原字节保留；无剩余本批工程阻断。见[最终验收](validation/2026-11-05-local-library-pdf.md)。

root同步8份共享文档、两入口和源码/测试，在独立终判后按本批唯一提交主题 feat: integrate bounded direct PDF physical readings 本地交付；HEAD、Git tree与tested-source字节对应在外置receipt记录，不push。后续L1b draft003仅结构READY，须以本批实际已提交parent补齐来源/TaskA0再promote；L2、检索/规模/精简/行为与H pending仍保留，原生goal active。

## 2026-11-05 L1b：固定已提交前驱与修改前兼容样本

L1a实际提交为`e5ad4e86f799d797a223bc1714dbb2d60d87bdd3`，主工作区已本地快进，双方干净。L1b从此固定Git重新导出94个受信blob，runtime/collection/prediction为47/34/35项、48唯一SHA；静态重建完整旧权限，不执行历史包内软件。计划draft004及独立审查外置进行，尚未修改生产、tests或两份skill指令。

任何L1b源码修改前，实际生成原版unsupported ZIP的110文件run、150文件collection和243文件V1评价；完整pins、外置receipt及root复核保存在`work/research-scale-20261105/l1b-archive-implementation-001/`。V1报告SHA`797f21f92c8bac8c0a9a763f950696c9c5000a6473a7d8e4a6c14669426bab00`/115333B；受信producer移至保留目录，不供后续重放。首轮harness在运行producer之前因来源清单与artifact清单的路径/字段规范不同而断言失败，保留`capture-attempt001`，只修正expected规范后成功；未放宽产品校验。

真实PMC9944454 DOCX-ZIP原件与自有副本SHA/bytes/mtime一致，尚未解压。A+B1非PDF只是部分检查点，B2明确选定PDF成员并在claim前绑定仍为L1b必做；L2、检索、千篇调度、入口/行为评测及科学H保持待完成。

L1b计划draft004经独立review004 READY后提升为[正式计划](superpowers/plans/2026-11-05-local-library-archive.md)。源码agent连续502/DNS/EOF终止，仅留下新tests首稿；root核对终止状态后接手同一owner范围，未改网络/客户端配置。缺模块5项RED后实现helper，扩展12项通过；一次新增测试插入位置错误造成NameError，首稿与诊断保留后仅修测试位置。ZIP默认/旧unsupported、完整前驱20项权限增加和B3排除重复raw均有对应RED→GREEN。中间focused-matrix-001的12+5+8+5项-S通过、source前后一致；bundle两个历史数量断言53/47分别更新为实际54/48，首失败保留。

独立helper预审复现R1结束标记歧义（预扫描1项但ZipFile分配3/3项）和R2已知元数据超限仍调用reader。root先补两个有效失败，再修“admitted EOCD必须与ZipFile最后签名一致”和完整已知metadata/选定wrapper的调用前预算；普通comment及精确metadata阈值保留。15项-S通过，独立review-002重现root/nested/Office零越界构造、1000B无回调和2973/2974/2975阈值后关闭R1/R2；这不是最终SPEC/QUALITY。

真实A001：PMC9944454原ZIP只读副本、2个公开节点、40实际文件项/3559537检查字节，清点包完整真迁根通过。真实B001：明确选定Data_Sheet_1.docx后才init/claim，读取103物理通道、绑定一个来源不明统计角色的词面1.5；脚注/尾注/OLE/绘图/替代内容等缺口保留，根partial、extraction needs_input、0typed/0canonical/无人审。108文件run/149文件collection自有复制→真迁根后由当前trusted CLI在原件/旧路径/网络不可用的instrumentation下各1个当前child重放通过，原ZIP/副本/SHA/bytes/mtime与源码前后未变。源码/helper最后快照和真实完整bundle/历史兼容/全量双模式及最终双审仍需继续；不提交半验收批次。详见[开发验收](validation/2026-11-05-local-library-archive.md)。

收尾准备审查又发现未选中非法UTF8 XML误报整个ZIP损坏，以及混合格式B3队列/指针测试缺口。分别保留有效RED、只修改固定XMLfallback、补齐TXT/CSV/XLSX/DOCX与partial/unsupported/unselected的精确row/queue白名单、artifact_metadata无物理文本复制、真迁根指针解析；独立preparation002闭环。新增fixture缺json import的首错误也保留，未改产品来通过测试。

最终freeze001 helper SHA48b4667534e3bd44fc1fe4d21ed9acf88f39bf32cae0daa5b7e03df1ea0b3752，112完整测试输入及119 current inventory项/49唯一SHA；两指令固定。用此版本重生真实B002，0typed/0canonical/needs_input保留；54文件/53payload整bundle搬走后重放A清点与B002 run/B3通过。独立14历史路线/33验证child（另74 native PDF进程）、16原图/61外置receipt前后相同。历史AST inspection初次不识别符号POLICY的外置harness错误保留后修正，不改W或重跑CLI。

最终全量normal001为775/595.977s/0skip/exit0，nosite001为775/533.612s/46可选Pillow skip/exit0，112输入各before/after/current等于freeze001；进程handle均terminal。两模式并行不是性能对照。最终SPEC静态部分已核，仍须终判→fresh QUALITY→文档终态/本地提交；整体goal和L1b B2/L2/检索/规模/行为/H不提前完成。

最终SPEC001与fresh QUALITY001均PASS。SPEC独立核112冻结输入、完整权限和19 guarded CLI/37 child；QUALITY新增26对抗探针通过，再核13指令/32保护源/54文件bundle与108/149运行图。QUALITY自有probe初次混入故意symlink样本的输出放置错误、静态审计的child argv/footer skip两个格式假设均保留首稿/失败，再修外置harness，不改产品源码或重跑已绿全量。

双审允许root仅更新六份共享状态/计划/日志，112输入与两指令保持freeze001。A+B1按18文件唯一allowlist及提交主题`feat: preserve local archive lineage and selected document readings`本地交付；提交后的HEAD、Git树与测试字节核对、主工作区快进分别记外置receipt，不push。完整L1b须另完成B2真实PDF成员；本地typed、检索、规模、入口/行为及H仍pending，原生goal active。

## 2026-11-05 L1b B2：在claim前绑定PDF成员

A+B1实际提交`b5a924639a66d27e4f9b1a49629c2bd0ce439c46`，112测试输入/六状态文档Git树核验后主工作区快进，双方干净，未push。B2从固定b5重取97 Git blob、48/35/36=119项/49唯一SHA；完整旧权限924/108/7/13，下一批只增加119前驱pin/22精确组合/一个creator为1043/130/8，不动态信任保存包内代码。

任何B2生产/tests/两指令修改前，root实际受信导出并执行一次parent producer，保存选定TXT ZIP raw/notes/108文件run/149文件B3，以及选定PDF的factory与main-init前置拒绝（0capture/0PDFparse/0Popen、无run/head）。另存247文件V1，receiptSHA`85f2b6d8608c7c49ae8d9333d29c6b87acd6130b4312c3774de4e75100f48f8e`/116476B。导出原路径移走后只保留作字节证据。root文件清单核验首轮误用Path组件顺序，与producer相对POSIX字符串顺序不同；108/149/247全部成员/字节均一致，保留首失败后只修派生排序，不重跑producer、不改旧pins或图。

独立plan/capture review001 READY核验全部97来源、实际图/notes/head/creator/外置receipt、明确PDF拒绝及真实PDF原件/副本不变；提升[具体计划](superpowers/plans/2026-11-05-local-library-archive-pdf.md)，记录GO后交唯一source/test owner按TDD开发。两指令由root预先冻结13pins，source owner只改已审定runtime/projection/helper/profile及测试范围，不改既有PDF引擎/hostworker/evaluator。

真实SOIL附件PDF仍为SHA69b8b3f49b419f6c970563bd0c1f0e0733839cca3d19d11f1c597da7bcec1f31/768435B；root已只读复制并制作明确controller合成的ZIP包装SHA3e80757a85e06e0b7814038c0082ca42c04f382b7ba026f31fa870e3bb3fbc27/618994B，保存选择前manifest，原PDF/副本SHA/bytes/mtime未变，尚未做本批真实PDF解析。它不是作者原始ZIP，也不是纯合成PDF科学基准。后续真实接入、源码冻结、完整迁根/发布包/历史回放、双模式全量、SPEC→freshQUALITY及本地提交仍待完成；整个goal/H不提前闭合。

## L1b B2 最终工程验收（2026-11-05）

B2从已提交的`b5a924639a66d27e4f9b1a49629c2bd0ce439c46`开发，修改前实际产出选定非PDF ZIP run108/B3149、选定PDF前置拒绝及247文件V1报告；完整前驱来源和外置receipt保持不变。当前只增加前驱119 pin、22精确组合和1 creator，历史权限为1043/130/8，旧对象及matcher函数不变。

显式选择的ZIP内PDF现在与直接PDF共用claim前的工具身份绑定、每任务PDF数量/字节/总时限预算。物理页/行、严格整数定位及UTF-8输入均校验。工具身份或清理异常通过受信子进程的私有74状态保留为阻断，不发布拒绝事件或推进head；未知/畸形74也阻断，普通非保留失败沿用旧行为。未改既有PDF引擎、hostworker或评价器。

| 门槛 | 最终证据 |
|---|---|
| 冻结 | 113份完整测试输入、49运行资源、13指令pins，测试及复核前后相同 |
| 普通全量 | 804项，677.077s，0skip，exit0 |
| 无site全量 | 804项，607.307s，46项可选Pillow skip，exit0 |
| 真实来源试跑 | 未改动SOIL附件PDF的9物理页/153行；外层ZIP明确为controller合成包装，不是作者原始ZIP；无新下载 |
| 原文定位 | rootZIP SHA+成员node+PDF物理8页5行，词面1118.60及实际quote/token spans；role/unit/n/group未知，TableS4列对齐待复核 |
| 迁根 | source-only A4文件/0child；B002 run108及B3149各1当前受信child，整个来源图字节不变 |
| 完整发布包 | 修正后的bundle002：54文件/53payload；迁根后屏蔽W、B002原件、旧输入及网络，重放A/B1/B3通过 |
| 历史兼容 | 19历史路线/38验证child；合计25有效guarded CLI/42验证child；原16完整图及61外置receipt不变，native PDF进程另计 |
| 独立SPEC | PASS，16435B，SHA3202b4d9cad8def2afd959c31bb9099fe137d001f7eb2122f31c4d2d8e4e78e7 |
| fresh QUALITY | PASS，12414B，SHAd4073a0d8ca3a52f2b53c507d9ce7a5a45d8b75c1394c29f97bca988d787ab58；5组自建探针及混合阈值、canonical/raw和B3指针补充核验通过 |

两组全量并行且各自独立TMPDIR，不作为性能对照。实物试跑证明物理读取/词面来源链：抽查一条AI未审note，extraction仍partial，0typed/0canonical、analysis_ready=false，不能据此声称科学取数准确率或完整目标搜索。原真实十篇结果仍为9partial/1needs_input、815 AI notes、0typed/0canonical；H人工方案/标签/独立性待完成。

实际B001首稿把披露字段放入不支持的protocol顶层，产品正确拒绝；改为既有target内容及外置manifest后新建B002，未放宽schema。独立SPEC发现bundle001外置guard遗漏B002原目录，首次无原件声明无效且不计最终验收；保留首稿后修正外置脚本，新建完整bundle002通过。所有首失败、源码RED、notes UTF-8及深层74帧回归记录保留。

外置证据根为`work/research-scale-20261105/l1b-b2-implementation-001/`：`root-final-matrix-v001.json`、两份独立报告、`root-historical-invariance-v001.json`及各actual/legacy/bundle记录。双审只允许更新六份共享状态文档，113输入及两份指令继续保持冻结；按17文件allowlist执行本地提交，提交后Git树和主工作区快进由`commit-receipt-v001.json`及`main-integration-v001.json`记录，不为提交编号再造状态提交。

完整L1b工程门槛已通过，实际本地交付以这些Git收据为准。接下来是L2a直接本地PDF/TXT/DOCX typed候选→独立复核→新版本导出；ZIP/表格typed留L2b。L2整体、RIS/筛选、千篇调度、skill入口精简、行为评测及其余目标批次仍未完成，原生goal active；H保持外部pending。

## 2026-11-05 L2a：直接本地候选、复核和导出接入

B2已本地提交6fcef0c06a9081c0c370d93732dfd3cc3924598e，R受控快进后双方干净，113测试输入与六状态文档Git树核对通过。L2外置draft001/002及独立review001/002保留；去掉不必要的upstream/audit新契约和runtime包复制，收紧新本地analysed-count原文规则及equalSHA来源角色冲突，保留单reviewed根与原finalize接口。

修改前捕获98Git来源、119完整资源pin、1043/130/8旧权限和24精确新增组合；实际第四次受信producer产出TXT run108/B3149，同一B1 prediction147/evaluation187（receipt60a98459b4bf172c8664040a5a75f9cec45d6351fc344bfcfaa274ba84fa9d5b/62192B），18旧candidate/review/correction/export来源图及直接raw到旧candidate的真实拒绝。全部actor为合成AI，无人工参考。前三次控制器平台探针/TMPDIR失败完整保留，只修外置harness。生产者原路径移走后保持惰性。独立capture001 PASS核验全部Git/当前/保存来源、完整版本链、B2旧图和外置receipt；root提升计划并冻结13指令后单一source/test owner开始TDD。此时尚未实现/验收新功能，原生goal active，H pending。

## 2026-11-06 L2a修正后最终工程验收

## 新行为和信任边界

每个来源保留完整逻辑path/SHA/bytes/role/version及出现身份；相同字节的不同路径/角色不合并。一个显式article、既有冻结target/linkage及完整main-owned claim/runtime确定归属。主端在源解析前验证新候选内raw的实际claim/runtime；叶验证器明确不重新验证原本地库mapping。沿用既有main admission审计，旧格式不变。

新本地数值只接收单片段、完整原文词面和严格物理定位。mean/SD/SE保留角色证据，analysed_n/n必须由原文支持的分析/最终纳入计数条款及同一token/unit/scope证明；设计、采样、裸n和邻近其他数字不能替代。单位/范围字面大小写和条款分隔符严格核对。无SD/SE换算、单位转换、行数当n或效应量计算。

候选首稿先封存，再保留独立source-first AI记录和后续assisted决定。字段与显式mapping均接受后才进入新provisional版本；AI不变成人工。article不被重标attachment，实际来源文件、SHA、role、PDF物理page/ref及DOCX/TXT原定位进入导出。一个reviewed根完整保留candidate/raw/protocol/source/decisions；不删除首稿来满足output闭包。本地review1.1 correction在本批明确拒绝，旧correction路径继续兼容。PDF身份/清理critical异常保留阻断类别，不误写普通拒绝或推进head。

## 最终实测

| 门槛 | 修正后v002证据 |
|---|---|
| 冻结 | 116份完整输入、50运行资源、13指令pins；97份其余前驱完整输入与Git字节相同 |
| 普通全量 | 828项，666.093s，0skip，exit0 |
| 无site全量 | 828项，602.431s，46项可选Pillow skip，exit0 |
| 前驱兼容 | 完整旧1043/130/8保留，追加真实前驱119 pin/24精确组合/1creator，成为1162/154/9；matcher函数不变 |
| 历史重放 | 43条路线、44验证child；复用真实此前owned-copy/true-move，不把重放说成重新移动；所有源图/receipt不变 |
| 真实本地目标 | SOIL-10-779-2024正文+附件两份真实PDF，无合成包装/新下载；1候选、2已应用数值字段、1provisional观察 |
| 独立读取 | 首稿封存后fresh无继承上下文AI读取，独立渲染物理5页TableS1，核对2021 N+PK/SOC列；和assisted决定分开 |
| 数值与限制 | mean21.08、SD1.82 g kg-1；精确Decimal及物理5页14行/局部图例保留，analysed_n/n未知；eligibility/独立性/人工H待定 |
| 迁根 | raw4/candidate5/run176/B3218/JSON36/CSV37，6个当前CLI/2验证child；另source-first9文件随同复制/真移动且全字节相同 |
| 完整发布包 | 55文件/54payload，新增local_candidates；同六类数据移根后6CLI/2child通过，W/新旧原件/输入/producer/network屏蔽 |
| 合计 | 55有效guarded CLI/48验证child；native PDF进程另计；原16完整图/61外置receipt不变 |
| 最终SPEC002 | PASS，9661B，SHA00e396a36e486ed91086203e612bae72ccdea125ad1299415fafe4a9f1ca4230 |
| 最终QUALITY002 | PASS，9317B，SHA6ce943f4206c2f2df2f42bf611637fc2d0e2bd55676f76eb97bcdb5e98533a6c |

两组全量使用各自TMPDIR并行运行，不是性能比较或千篇吞吐验证。job_status=succeeded表示本次显式请求的工程artifact/物理读取流程完成；scientific_status仍pending_human，analysis_ready=false。root已接触旧scout，独立AI读取按新任务排除draft/scout/history，但不构成人工数值金标准、无先验暴露证明或科学准确率。精确模型版本未由工具提供，记录unknown。两轮是同一来源/目标的工程重试，不增加独立实验数。

原真实十篇仍保持9partial/1needs_input、815 AI notes、0typed/0canonical；本批单独新增的有界真实目标不回改其历史结果。B2的1118.60词面note也原样保持unknown/0typed。

## 首失败与修正

修改前封存98Git来源、同TXT B1run108/B3149及prediction147/evaluation187、18旧candidate1.0/1.1/review1.0/correction1.1/JSON/CSV根。外置receipt及版本链独立核验后才GO。前三次控制器平台探针/TMPDIR问题仅修外置harness，所有来源和失败保留，producer原路径移走后不执行保存代码。

初始实现的独立预检发现非法Unicode可通过候选校验却在导出失败，收紧了仅新本地schema的canonical/UTF8入口。随后修复本地样本量tier误用、unit/scope大小写、review bool/int别名及计数分隔符；旧1.1和物理readers保持原行为。

第一冻结轮825双模式、真实试跑及SPEC001通过后，fresh QUALITY001发现Q1：连续注释12.50abc可被截成12.50并进入review/export。QUALITY001 FAIL及完整公共API重现保留。只改local_candidates.py和test_local_candidates.py的原物理端点检查及回归；完整12.50abc仍按既有TOKEN语法解码12.50，截掉字母则拒绝。%属于单位上下文，保留原文/单位，不做百分数和比例换算。69受影响normal/-S检查、独立17例Q1复查及SPEC002自建14例通过，再以新冻结重跑828全量和整个真实/迁根/发布包链。未添加dirty中间运行时alias；v001首稿、源图、报告、FAIL与第一轮产物保持惰性原样，不作为最终代码验收的替代。

真实harness还保留了exclusive-write写入已有空模板、事件UTC时间戳未用Z被产品正确拒绝的记录。原raw/空模板/坏事件/init均未删除，续接原claim时使用新候选包或合法新事件；未放宽产品schema。第二轮真实试跑使用新run、重新封存首稿、fresh source-first读取，原资料SHA/bytes/mtime不变。

## 记录和交付

证据根：`work/research-scale-20261105/l2a-implementation-001/`。最终来源为`root-source-freeze-v002.json`、`root-final-matrix-v002.json`、`actual-pilot-002/`、`actual-move-002/`、`legacy-replay-002/`、`bundle-actual-002/`、SPEC002/QUALITY002；第一轮和所有失败另存，不覆盖。guard为instrumentation，不是OS sandbox；未运行远程CI或跨平台实验。

双审允许root仅更新六份共享状态文档，116输入和13指令仍完全冻结；按25文件allowlist执行本地提交并核对Git树，再受控快进主工作区。实际Git动作由外置`commit-receipt-v001.json`和`main-integration-v001.json`证明，不为提交编号再造状态提交；不push/Release/全局安装。

L2a工程出口已满足，本地交付以Git收据为准。继续L2b和S1b/S2/Q0–Q2/B/C/D/F等完整目标；1000合成调度及有界多论文host流水线尚未验收。H研究者方案、人工参考/裁决及实验独立性继续external pending。

## 2026-11-06 L2b修改前基线与实施启动

L2a本地提交b85ad3f1daa67857f6d5e814aecea2d408505eee并受控快进，双方干净。L2b draft001–004和独立review001/004保留；逐步修正依赖事件顺序、父子时钟、传输硬上限、ZIP article叶字节、一次inventory与完整canonical重放，以及纯重包装不构成数据修正。

修改前封存101Git来源、122完整资源pin/50不同SHA；1162/154/9/13旧权限保留，26精确新增组合对应1284/180/10。实际capture002产出local1 raw3/candidate4/复核/JSONCSV/run170/B3212及完整suffix验证；真实retry→claim保留旧raw绑定，重接入拒绝且head不变；local correction拒绝原样保存。18legacy来源图与correction受保护前驱完整，V1正例来自独立legacy1.1/evaluation251，不是新本地候选。

capture001暴露真实产品缺口：新本地候选B1虽成功，评价器_field_view拒绝候选版本。仅批准已知local1/local2输入识别适配，不改变评分、选择、容差或本地canonical-context证明；无人工reference依旧not_evaluable。metadata第一AST求值失败也保留，仅修外置受限数据读取器。保存的Git导出移到惰性路径，不再执行。

L2a最终v002真实资料的原图/迁根/发布包及source-first共21根和12收据独立哈希复核，不重新解析PDF。Root数据核验PASS；独立capture143项PASS，planreview004条件READY满足，提升本批计划并冻结13指令后单source/test owner实施。当前尚未完成L2b工程出口；整体goal active，H外部pending。证据根work/research-scale-20261105/l2b-implementation-001，原件/失败/首稿均保留；不push/install。

指令应用review001发现current claim被措辞误要求先accepted；root澄清active-current与原accepted-ancestor并明确local不得合并/重pin旧raw，13pin v002冻结及review002三场景PASS。v001和首次RED保留，期间无runtime产物。[本批验收台账](validation/2026-11-06-local-library-typed-closure.md)仍标in progress；不能把修改前捕获或指令核验当作L2b功能通过。

L2b Gate1普通6/无site6、旧local1回归22及独立补充28通过；Gate2修复root发现的Mean/model中间表头误借用、独立SPEC发现的bounded count header整组范围/单位/作用域绕过，最终11normal/11-S及独立38+3通过。原RED和修复版本保留；reviewer一次range-result覆盖事故及无原字节hash的恢复转录限制已写入验收台账，未隐藏。当前旧parent212文件collection用可信CLI重放通过，无默认admission_basis派生字段回写；完整1284/180/10权限由修改前数据追加。单次公开reviewed验证重复ZIP inventory6次的测量已交owner优化到operation-local证明共享。Gate3仍在开发，未做最终验收/commit。

L2b v003最后专项：来源10normal/10-S、接入16normal/16-S通过。210项shared首轮两模式均3fail，保留全部日志：两处旧inventory计数未随三个批准helper更新，另有真实metadata-only B3离线CLI因new admission eager imports触发urllib/ssl失败。单owner修新helper按需加载，不削弱offline socket guard、不改protected reader；root继续等待复测，不启动finalfreeze/fullmatrix。27组新parent数据整包复制后真移动、1456文件和70组旧/新source-moved图数据pin核对完成，尚非CLI验收；76路线driver已备好，旧v001排序差异准备稿保留，v002仅规范控制器pin行顺序、不归一化artifact内容。

Root froze126 complete test inputs/53 runtime+evaluator pins after owner handoff. Fullnormal/nosite child76075/76074 use sessions60176/29626; source remains unchanged until both terminal. First historical replay collection592 fails: old provenance-only parent metadata is misread as accepted-parent authority. Keep failure and old graphs; no external metadata paths may be followed. Sourcev002 renewal required after fix. Actual ZIP draftv001 sealed before fresh source-first AI: mean/SD match; the AI labelled bare n=3 analysed_n. Preserve original AI report, record assisted disagreement and keep n unknown under frozen rules/Hpending. This v001 attempt is not final validation.


## L2b final review checkpoint: source epoch v002 and narrow repair

Source v002 completed 876 normal tests (747.341s, no skips) and 876 no-site tests (687.696s, 46 optional Pillow skips), all passing. Actual current-code validation completed 76 historical routes/49 validator children, six real-target moved routes/two children and six current-bundle routes/two children. A separate six-case synthetic pilot completed CSV/XLSX/XML, unchanged reuse, same-run correction and linked changed-article correction, including 30 moved current-code CLI replays. These are engineering observations for v002, not a final L2b acceptance or a scientific accuracy estimate. The real target repeats the same SOIL paper; no new independent experiments. Independent source-first AI retained n=3 as an observed literal with unknown unit/tier; analysed_n remains unknown and H pending.

Final SPEC001 FAIL: a bounded group-means caption could override explicit non-summary Row type cells. The first narrow repair rejects original same-header-row cases but independent prefreeze probes still accept Raw observations and an unknown row kind with a split header (Mean row1, Row type row2, values row3). All first failures, source epochs, reports and positive controls are preserved. The sole source owner is repairing the recognized active header scope with RED-to-GREEN CSV/TSV/XLSX tests. Formal v003 freeze, renewed full matrix, actual/synthetic workflows, moves/bundle, SPEC002, fresh QUALITY and local commit/guarded fast-forward remain pending. No new runtime alias is added for a dirty intermediate epoch. Full goal stays active; H remains external pending.


Candidate-v004 independent prefreeze recheck passed 33/33 real CSV/TSV/XLSX cases (12 conflicting-kind negatives and 21 positive controls). Root froze formal source epoch v003:127 test inputs/53 runtime+evaluator resources. Renewed normal/no-site full suites and76 historical current-code replay routes started with all W source/test/instruction bytes frozen. Real-draft controller v004 first failed before claim/raw/numeric work because root orchestration replaced three historical L2a source directory references too broadly. The complete partial actual-pilot-003 and error receipt are preserved; new controller v005 restores those immutable source paths and writes exclusively to actual-pilot-004. Product source did not change; no earlier output is overwritten. Six-case synthetic pilot renewal is harness-only under synthetic-pilot-002. All final acceptance gates remain pending; goal active/H pending.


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


## S1b G0 accepted and G1/G2 started - 2026-11-06

Actual accepted parent is b5a330a97b7c8c99b8f64223fa406fc3644284b2 (L2b local commit,guarded integration,current-R smoke PASS). Complete precapture was performed before any W mutation:449 Git/current files,415 inert unique blobs,443 protected files except six named existing paths; whole authority1284rows/180pairs/10creators/13instructions and all37 evaluator definitions captured without importing historical code. Actual parent builder58whole/57payload retained as DATAONLY.

Independent G0 report PASS:10326bytes/SHAffdfc05003d88b836688f0d378ef77b656f33c70938497c4149340defcefcb39. It independently verified exact source/authority/capture/move/receipt/primary-fixture/promotion boundaries; report is readiness only, not S1b functional acceptance. Selected final32 CLI gates include builder1,historicalsearch12,currentCSV5 and localtyped/B1/B3/evaluator14, with21 owned true moves. Ten sealed historical packets validate,including honestly synthetic failed/anomalous states; two unsealed packets correctly reject. Current CSV creation retains three synthetic occurrences and unknown searched_at; new actual captured_at differs, records/protocol/raw bytes match original LF capture without timestamp normalization or old repinning. Local evaluator uses the same real SOIL target withNone reference:metrics not_evaluable,Hpending,no new independent experiment.

Official Zotero source is pinned/inert; exact line2191 JS data literal2073bytes decodes to2050byte RIS,SHAcab54d8d77e130347ff66cd4a7375893b048cdc2180732776dd87623cc580e43. Root and independent reviewer directly checked source spans/quotedliteral/decodedbytes/unindented T1 continuation. This is upstream regression INPUT,not actual application-created export or normative standard. Actual vendor-export and liveAPI-failure coverage remain unknown/pending; no invented provenance.

Preserved first controller/probe failures: metadata001 setserialization partialJSON before newtaggedmetadata002; historicalsearch001 six successful CLIs then externalSHA-string-versus-pin assumption before new002; rootprimaryprobe wrong expected line corrected separately from observed source; reviewer supplemental traversal of intentionally absent pre-move receipt path corrected with exactly two explicit moved targets. None mutated original/product files or rewrote receipts. Selected32 final gates exclude those failed attempts; all attempts remain available.

Promoted plan+required companion are docs/superpowers/plans/2026-11-06-ris-search-skill.md and2026-11-06-ris-source-contract.md. Exact promoted delta only binds actual parent/companionlink/strict six-existing-file boundary and capture appendix; old S0/S1a tests stay protected. Root GO:work/research-scale-20261105/s1b-implementation-001/root-go-v001.json. Sole source/test owner /root/s1b_source_owner creates three RIS modules and two tests; builder/testbundle changes wait G4. Root owns new searchSKILL/metadata/references/router/examples and shared docs. G1/G2 use real RED then bounded lossless parser/metadata/capture/replay/IO-fault tests, focused normal/-S and oldsearch regressions; owner stops at handoff before root G3/G4 review.

RIS APIs/schemas are being frozen by first RED tests; no functional acceptance/CLI-use claim yet. New instruction resources/examples are not yet written,forward tests/bundle/fullmatrix/SPEC/freshQUALITY/localcommit remain pending. Future full-test input freeze includes examples and .ris. The wider active goal retains S2/Q0-Q2/B/C/D/F and H external pending. No push/release/globalinstallation/config/account/network changes.


EarlyG1/G2 checkpoint: meaningful missingrecipe RED19run/1failure/18skips retained; initial20 then23newRIS tests passed (not finalhandoff/fullacceptance). Setup/fixture mistakes remain separate firstfail logs. BOM semanticrecord[3,33)/separateprefix[0,3) clarified from independentbyteoracle, with its own RED before productionfix. Newunreleased derived records use exactcanonical producerbytes for boundedreplay; rawRIS/protocol fidelity unchanged. Publicclock removed; rootG2 actualhistoricalreplay retained after ownerhandoff. No G3/G4 instruction/builder change yet; protected443 independently rehashed unchanged.


G1/G2focusedhandoff:25RIS+24CSV+39EPMC eachnormal/-S=176executions,all0/skips0. IndependentprecheckPASS10164B/SHA708af2a8e7adbeff54cf750f623f924a2b1c4ba12b320db12e46c3d596880992,25-S+10supplementalprobes; reviewerfirstoffsetoracleerrorpreservedseparately. RootG2currenthistoricalpreservation27CLIall expected, no newproducer/move/oldrepin; source4/protected443/G4pair exact. Intentionalsymlink/FIFOnegativeevidence underg1g2-review-probes-001/closure-* must be inventoriedwithlstatonly,notblindreads. G3GOonlynewtest_search_skill firstnegative resource/link/anchor/metadata tests; rootnewinstructions/exampleswaitactualRED. Core4staysfrozen,builderG4pending,fullsuite/finalSPEC/freshQUALITY/commitpending.


## S1b G3/G4 actual checkpoint - 2026-11-06

G3 resources and synthetic examples now exist; official metadata generation/quick validation and 12 structural tests in each normal/-S mode pass. Fresh no-history worker sealed its first import/response before controls. Two synthetic RIS occurrences preserve 17 ordinary entries, duplicated authors, blank abstract continuation, literal backslash-n, ambiguous singleton fields and month/year date precision. Same-output retry and malformed input reject; fresh directory rerun preserves records/protocol/raw exactly, with only actual imported_at differing. An independent raw/protocol source-first AI draft was sealed before output exposure; root subsequently compared all17 ordered entries/selected source spans and metadata with produced records. Both original drafts and all seals remain unchanged. This is bounded AI engineering verification, not human reference data or scientific accuracy. Source-first standalone command evidence includes descriptive summaries and actual fragments; complete verbatim prior tool export is unavailable, and root comparison does not retrofit that trace.

G4 scoped independent precheck PASS:6438B/SHA7c2d0c6cdcfb1eff626ebab608064c26e7ff8414756fbb3e05488ea4c199e62d. Old53 extraction resources/old56 source bytes remain exact; additive16 resources produce72 source/73 payload/74 whole files. Retained final bundle10+10 and structural12+12 logs verify44 executions/no skips. Root then actually built and renamed the whole bundle and data outside BOTH R and W, used unrelated cwd, and ran38 current public CLI routes: builder1/search25/local12, including CSV/RIS/upstream regression import/reruns, retained successful/bounded/synthetic failed/anomalous EPMC replay and expected unsealed rejects, old raw/candidate/B1/B3/export/evaluator replay and negative gates. Guarded offline runs deny original/former checkouts and network; validator children use only current delivered scripts. Instrumentation is not an OS sandbox. Payloads/source/input/original bytes remained unchanged. Tested outputs are retained as inert data under g4-moved-bundle-001; saved artifact code is never executed.

Upstream RIS is the pinned Zotero regression INPUT, not an actual application-created export. Vendor-export coverage and actual live API failure remain pending/unknown. Separate source-bound G5 probe and final normal/-S full suites are in progress. The final freeze now explicitly includes examples and .ris, plus skills/tests/benchmarks/research_pipeline/tools. No final SPEC/QUALITY/commit yet. Next S2/Q/B/C/D/F remain active-goal work; H remains external pending.


G5 upstream source-bound probe is now sealed: two actual public imports and two anchored validations, each exit0,1 occurrence/19 ordinary entries/20 segments. Direct raw-byte checks cover unindented title continuation, year-only Y1=1996, missing DOI/ID, and final ER without newline. Rerun records SHAfde88320d65075e843566e55e61e3cbd4884495c64d82251a9685a88804441de matches exactly; capture differs only imported_at. Four import/validate calls used macOS sandbox-exec with network and inert primary-source reads denied; preliminary help was unsandboxed and separately recorded. This enforcement is separate from the instrumented G4 controller. All40 sealed evidence files verified by root; report SHA0251cf956c377b84a9101e9455e66203e96bd838d561277f113d22d65f51f7a7. First evidence-packaging quoting failure remains preserved; no CLI rerun or output rewrite. Earlier blind draft remains immutable; this later probe has produced-output exposure. Actual vendor-export coverage stays pending. Final full suites and SPEC/QUALITY/commit still pending.


S1b final full-suite checkpoint: normal919/782.039s/0skip/exit0; no-site919/719.584s/46optionalPillow skips/exit0 (873passes). Both180 selected-suffix input manifests are unchanged, including examples/.ris; complete443 protected parent files and root7 resources were rehashed exact after BOTH suites. Exactsource scope464 with authorized21 paths (6existing+15new). This describes selected input freeze plus protected preservation, not all extensions under six roots. SPEC/freshQUALITY/localcommit still pending. Future S2 plan004 splits a/b/c; independent conditional planningPASS002 requires actual S1b integration/freshG0 plus ancestry-layout and source_namespace field freeze. It grants no implementation GO or runtime alias; allgoal remains active/Hpending.


## S1b final engineering acceptance - 2026-11-06

Final SPEC001 PASS SHA113051f8e5cbde5e544e6fa4248c9322d71d260ebeffc8bc069b996a9a6c54e6; fresh independent QUALITY001 PASS SHA6d303aa8f140067aef36618de647f9e141af7916c2770783f38e7b5b5c2711ec. Root read complete reports and verified all12 SPEC/all6 QUALITY seal entries. Ordinary919/782.039s/0skip and no-site919/719.584s/46optionalPillow skips both exit0; actual no-site passes873. Protected443 plus root7/testsource remain exact; fullsource464 and authorized21 only. Actual moved complete bundle74/73payload/38CLI and upstream regression4sandboxedCLI are engineering evidence, not vendor export/scientific accuracy/1000-task claims. Review-only Git-read constraint deviation and harness-only failures remain disclosed in validation; root HEAD/staged/scope independent check passes. Earlier historical overwritten Gate2 range JSON limitation remains (separate transcript recovery is not original bytes), without rewriting L2b history.

Root final local record is work/research-scale-20261105/s1b-implementation-001/root-final-local-record-v001.json, with actual acceptance/commit/guardedFF/current-R smoke receipts and source pins; only those receipts establish Git/integration outcomes. Final ROOT document append does not change frozen code/tests/operational instructions/examples, so no repeated suite is warranted. S1b closes only its engineering scope. Next S2a plan draft001/review001 is conditionally ready after actual S1b integration and fresh independent G0, then S2b/c; no source GO from planning. Its pure additive two modules/test use meaningful targeted regressions110 per mode plus new suite/preservation/moves; broad matrix again at S2c or concrete earlier changed seam/failure. Q0-Q2/B/C/D/F stay in active goal; H external pending. No push/release/global installation/cleanup.


## S2a actual-parent G0 capture complete; independent readiness pending

Actual accepted/integrated S1b parent ba0d26ce39658bff898653002dfef7ab397487fe, final local acceptance/FF/current-R2CLI PASS. Before any W mutation:464 Git/currentR/W files,430 inert unique blobs,460 protected old paths (except ROOT4docs), complete1284authorityrows/180pairs/10creators/13extractioninstructions,37evaluator definitions, accepted search16resources/6AST/API observations and actual parentbundle74whole/73payload captured. Saved code/bundles remain inert.

Bounded current prechange replay13CLI all expected exits:5searchpositive/2searchnegative/4localpositive/2localnegative,3guarded current validation children. Twelve whole owned packages truly moved (9positive+3negative); original/copied/moved SHA+bytes and actual original timestamps unchanged. First preparatory rename failed before anyCLI because owned RIS copy root retained0555; only disposable copied root changed0555->0755, original current root0555 and bytes unchanged. Independent pre-copy original-mode snapshot was not recorded, so do not claim a byte/mode complete before-after oracle. First failure/initial seal preserved; final seal0021048files SHA f2b77ac1fef131ed9a926b38a13f1f36cfbe78341325109a4b847c71d847343b independently verified by root. Failed EPMC evidence is honestly synthetic; actual live-failure origin unknown. Instrumented guards are not an OS sandbox.

Independent G0 review is underway; sourceGO false. New owner only screening_contract.py/screening_registry.py/test_screening_registry.py, no old code/builder/instructions change. ROOT only four existing docs+new plan/validation, exact future9 paths/469source. Repository-only experimental registry until S2c. No eligibility/dedup removals/report-study identity/H approval or1000task evidence. Targeted110existing tests per mode+newregistry/fault/move/preservation/historical gates, broad matrix at S2c or concrete earlierchangedseam/failure. Full goal S2a/b/c,Q0-Q2,B/C,D/F remains active; H externalpending. No push/release/install/config/cleanup.


S2a independent G0 readiness PASS: report11394B SHAc13a5311faa3879110dd8a70a50a2ffb3cbf2dede6b5afbedb3de47681db4b6f; root read full report and verified report/probe seal plus protected460/finalROOT6. Complete metadata/baseline and authorized doc promotion accepted. G0 reviewer first local-terminal filename inspection error and concurrent ROOT-doc-promotion observation remain preserved in versioned probes; no product source or replay change. Root first source GO is ONLY new test_screening_registry.py handwritten RED and exact new-schema/API/budget/closure proposal; two production modules wait contract handoff/root G1 GO. No registry functionality yet. Source owner exclusive3newpaths, root sole docs/commit owner; no old code/tests/builder/instruction mutation. Entire goal remains active/Hpending.


S2a G1 contract review001 HOLD before production: temporary accepted-module reader guards were not isolated; JSON pre-load string/key/node gates incomplete; helper-internal hash/serialization/materialization costs unclosed; old CSV/EPMC os.walk could bypass finite inventory. Root read/seal-verified report9770B/SHA7ad82748c1d568ba43dd568a00f9bbc713fc3d10371158dca0854b0bc3e5859e. Choose bounded fresh-interpreter current-code helper design with no parent/shared module mutation, plus exact lexical preflight/work/inventory revisions. This is proposed test/contract work, not a shipped-code defect/fix or functional acceptance. Production2 still absent. Original11/refined14 REDs, contracts001/002 and reviewer evidence preserved. New test fixture clocks are explicitly synthetic only; actual source captures/timestamps untouched. Independent raw-first oracle sealed before production; root hash-only verified, report content not read or shared with owner. Whole goal remains active/Hpending.


S2a G1 review002 retained HOLD on inheritedquery_id omission: opaque EPMC emptyrecord document300080B exceeds claimedD208896; fixQ term beforeproduction. Root also proved defaultv003 cannotadmit even ordinary1000CSVrows (minimumtwoGRANT1476034560>1Gi), independently verified by arithmetic supplement. Root revision002 separates requesteddataI/O1GiB from conservativeworkunits64Gi-units (notRAM/CPU claim), nonexchangeable/no-refund ledgers and both-endpoint/module-source accounting; other data/output/node/deadline caps unchanged. Actual synthetic1000xabout2KiB metadata build/replay becomes required sanity check AFTER GREEN, not Q1000queue or scientificaccuracy. Numbered v004 contract/test revision only authorized; production2 stillabsent. Completegoal active; Hexternalpending.


## S2a root G1 implementation GO - 2026-11-06

Independent v004 delta review003 PASS11703B/SHAf4c89bac320f339b483aefe50d16441ad9bf62f8ae9019af47fd663d8691c482. Root read complete report and verified seal/probes, all66 handoff-v004 artifacts, current protected460/latestROOT6 and newtest63633B/SHAf423e1b8829cf669457011147e2173f03e46082dc4905390f96c966b74c82aba. Frozen v004 contractJSON38600B/SHA7d966e58ae9e02e2c22eb0c597ba664136c01f6335104c2dabd5d9cc9b0b475f andMD23996B/SHAbe46d994ebc49ded09dd8743e8a75b923a2266a696193bb2747b5a08f6df8b4a now authorized for implementation by exclusive source owner. PriorHOLDs and witnesses remain preserved. Approval is design readiness, not implemented correctness.

Current RED26 eachnormal/-S:5old-sourcefixturepasses,1explicitfeatureabsencefailure,20dependent skips/0errors. Actual1000syntheticmetadata oldCSVproducer+anchoredvalidation and whole-path dual-ledger arithmetic passed; NEW registry API/CLI/helper behavior has not run yet. Expected build upperIO142333744/work25308572384 andvalidateIO68277581/work19852950253 are planned upper reservations, not observations. Actual defaults/admission/fault/lifecycle/copy/inventory/cost/1000 tests remain mandatory before functional acceptance. DataIO1GiB andwork64Gi-units are nonexchangeable/no-refund; work is notRAM/CPU. Private fresh-current-code helpers must preserve parent bindings and old source bytes, withRuntimeAbort outsidelegacyanomaly catches. Root finalG1 GO receipt is root-go-G1-implementation-v001.json under s2a-implementation-001.

Owner only adds screening_contract.py/screening_registry.py and evolves its newtest; ROOT6 docs stay root-owned, old460/builder/examples/instructions/oldtests/source APIs untouched. First source-first oracle is sealed before implementation, root hash-only receipt/noanswerexposure; actual metadata output seal precedes later assisted source comparison. Targetednew+unchanged110 tests per mode, rootactual source/registry true moves, currenthistorical checks, final SPEC/freshQUALITY/localcommit/guardedFF remain. S2a-only experimentalrepository CLI, S2b/c,Q/B/C/D/F continue; Hexternalpending/no scientificaccuracy orQ1000jobclaim. No push/release/install/config/cleanup.


## S2a implementation checkpoint and ROOT6 epoch002 - 2026-11-06

The two additive modules exist; incremental actual first26 returned25pass/1old-API fixture expectation failure (corrected using old source/API, not new projection). First newAPI1000 synthetic metadata build/validation passed; separate6fix/8fault groups passed. Further closure/transport/default-envelope checks plus final new+unchanged110 normal/no-site remain. No functional acceptance or newS2a commit. Root current builder74whole exact and current historical6CLI (4positive/2negative,3guarded current children) passed with protected460 unchanged. Historical routes run protected OLD code independently of the new-file writer; complete460 will be checked again at finalfreeze, so no duplicate unchanged route run is required. Python guards are instrumentation, not OSsandbox. Source/registry real moves and independent newCLI1000 remain mandatory.

Source owner explicitly acknowledged ROOT6-only epoch update while private-closure-v009 live (no doc consumers/checks); root preserved all6 previous bytes/pins under s2a-implementation-001/root-doc-epoch-v002.before, corrected stale current README S0 no-skill/no-bundle wording contradicted by acceptedS1b, and synchronized current primary status. New epoch pins root-doc-epoch-v002.json supersede only ROOT6 pins from root-G1-GO, not owner3/source contract/protected460. No test restarted or runtime source changed by root. Future S2b external draft001 is static preparation only with UNKNOWN acceptedS2a parent; no S2b GO. Full S2a/b/c,Q0-Q2,B/C/D/F goal active; Hpending. No push/release/globalinstall/config/account/network changes or original/firstfailure deletion.


## S2a frozen020 engineering checks complete; final reviews pending - 2026-11-06

Actual parent ba0d26ce39658bff898653002dfef7ab397487fe; source3 frozen020, old460 bytes exact, exact9path scope/future469. Owner handoffv021 pins78 artifacts plus norm2, no live runtime; root independently verified both raw suites. Ordinary176/211.719s and-S176/210.803s each have0failures/errors/skips (66new+110old), separateTMPDIR/actualargv/PIDs/UTC/streams, no source edits. First171 no-opnegative remains with actual null->null byteequal proof; meaningful labelled correction passed. Independent interimSPEC malformed-key/deadlineP2s retained, REDv018/GREENv0198tests and original-witness replay020 confirm both concrete fixes, with source/opaque semantics and defaultcaps unchanged.

Revised current rootCLI6/39Python helpers passed:6captures38occurrences, two whole external moves/denied original+former inputs, deterministicrepeat and complete payload+receipt equality with original015. Independent synthetic1000CLI build55.139s/validate53.133s/zero groups; local concurrent timing, not1000PDF/Qjobs/scientific accuracy. Original source-firstAI witness and firstpre-exposureseal unchanged; separate assisted87checks/30selectedwirepositions reused through completebyteequality. Owner/tests received no oracleanswers. Earlier root builder74/historicalCLI6 remain valid with completeold460 reverified.

All actual root outcomes are pinned in root-G3-results-v002.json/root-G4-matrix-verification-v001.json and owner implementation-handoff-v021.json under work/research-scale-20261105/s2a-implementation-001. ROOT6 epoch003 archives previous6bytes and syncs README/currentGOAL/finalvalidation+plans/log without runtime changes. Current final modes match Git entries; baseline has no full prechangePOSIXmode/inode snapshot, so no universal modehistory claim. First failures/earlier reports remain intact. FinalSPEC and differentfreshQUALITY must finish before root localcommit/guardedFF/currentR2CLI; those outcomes are not claimed now. FullgoalS2b/c,Q/B/C/D/F active,Hpending; no push/release/install/config/originalcleanup.


## S2a root engineering acceptance after final independent reviews - 2026-11-06

Final SPEC001 PASS13986B/SHAfbb8ddcfb1dfccf8fd5aa2ad9ed6381690887916c4ef5eb5fb67b4b3c83ed509 by /root/s2a_final_spec; differentfreshQUALITY001 PASS15663B/SHA591bc6e96836f45b17e7112397f8a7a2e54c92e4623ca246e5d584ce911f33ce by /root/s2a_final_quality, no actionableP0/P1/P2. Root readbothcomplete and verified SPEC51E+17bindings/QUALITY47E+17bindings, source020/current8/ROOT6epoch003. QUALITY's fresh10inventedrecordprojectionprobe passed, no producthelpers/no source-oracleanswers. Firstinterim and bothP2failure/fix witnesses remain retained. Root manifest-inspection prefix/descriptive-decision errors are preserved separately as rooterrors, not product/report mismatches; allbindings latercheckedexact.

Both176normal/no-site runs and revisedcurrentCLI6/default1000/roottruewholemoves/determinism/sourceproof are complete as recorded above. Root finalepoch004 changes only current status/outcome references in sixrootdocuments, archives all6 priorreviewedbytes, and adds this acceptance record; source3/tests/operationalinstructions/examples remain exact, so no repeated runtime suite is warranted. Git/local integration is a separate actual action: root-final-local-record-v001.json under work/research-scale-20261105/s2a-implementation-001 plus its command/PID/terminal receipts establish actual commit/guardedFF/currentR2CLI outcomes. This paragraph written beforeGit does not invent those outcomes or a self-referential commit hash.

S2a closes ONLY its engineering scope (9paths,469source,460protected), experimentalrepositoryCLI untilS2c. Alloriginals/firstfailures/reports/worktrees/branches remain, no push/release/globalinstall/cleanup. FullgoalACTIVE: nextS2b actualaccepted-parentG0/reportassociation/screening/counts, thenS2c sourceverifiedB1/delivery;Q0-Q2 persistentboundedqueues/recovery/1000syntheticjobs+boundedrealhost,B/C progressiveentry/examples/behavior,D/F actualcandidate/export/finalaudit remain. H researcherapproval/labels/adjudication/experimentalindependence remain externalpending; no humanaccuracy or1000realPDF/Qjob claim.


## S2b actual-parent G0 and scope promotion - 2026-11-06

S2a is actually accepted at b2a261f0845abbe8b2a752892063a8d70f3af879 (local commit/guarded FF/current-R2CLI, both checkouts clean before this promotion). Fresh S2b G0 captured469 Git/current files,435 inert Git blobs, actual pre-change POSIX modes/identities/mtime/ctime, authority1284/180pairs/10creators/13instructions, evaluator37, API8/resources16 and current builder74/73. Four current CLI baselines passed expected exits0/0/2/2, with helper counts1/6/0/1, two true whole external moves and a meaningful internally repinned boolean-count negative. Original/source snapshots remain exact. Baseline seal pins100 payloads.

Independent plan review001 conditionally passes preparation; independent G0 review001 PASS G0 ONLY. Root read both full reports and verified G0's1724 file pins plus938 physical source records. The exact proposed ten paths are now promoted for contract preparation: implementation owner4 (new decisions/newtest plus modified existing screening_contract/registry), root6 documents. Parent469 -> future473, oldprotected463. Current root-only doc promotion gives471 files; no implementation/test source has changed and firstRED/productionGO remain FALSE. The seven semantic closures, supported consumer/error/deadline/launch ownership and source-derived whole-call resource envelope must be reviewed first. External contract-proposal001 is not approved; its conditional1000 arithmetic is explicitly unproven, not runtime evidence.

Root preserved previous four document bytes and the first two new document authoring drafts, then updated current README/GOAL, this log/general plan, and new screening-decisions plan/validation. G0 source/baseline/authority/report receipts remain immutable under work/research-scale-20261105/s2b-implementation-001. No old tests, builder, profile, instruction, adapter, extraction or evaluator change. Full goal S2b/c,Q0-Q2,B/C,D/F stays active; H approval/labels/adjudication/independence external pending. No push/release/global installation/configuration/original/worktree cleanup.

## S2b 简化实现与验证进度（2026-11-06）

已新增显式报告/筛选checkpoint：保留全部检索原件和未归属记录，重叠归属标冲突；AI/人工及synthetic/actual分开，题摘/全文分别计数，全文只接收同view题摘include，五种结果互斥，排除理由唯一分桶。本地来源只是声明，供给全文阅读证据不是已验证的科学结论。更正生成新checkpoint，不覆盖旧包。无自动多代裁决图/共享消费者改造。

当前冻结v003新代码/测试，16项专项在normal及-S均通过。独立SPEC001发现validate输入大小上限遗漏，已用RED18补测并修复；实现自检另修复路径深度上限。旧失败/001报告保留。最终SPEC复核、新QUALITY、现有S2a/search矩阵、最终源码实际CLI仍待完成，不能据此提前宣称S2b验收/提交。证据：work/research-scale-20261105/s2b-implementation-001/minimal-implementation-001/。首轮5条CLI/36手算检查/1000条显式合成report工程试跑通过；修复后在独立root-actual-pilot-002重跑，不混用源码版本的结果。

S2c只做显式报告/本地文件到既有B1的交接与完整交付，之后按用户要求暂停。真实研究数据由用户在阶段结束后提供。

## S2b 工程验收（2026-11-06）

v003新16项、既有S2a66项、search_records/search_skill36项，normal/-S各118项全部通过，无失败/错误/跳过。主端核对6份终态日志、冻结源码和465旧文件。最终源码实际5CLI通过；36项独立手算比较、整包外移、错误anchor拒绝及1000显式合成报告通过，build28.362s/validate14.848s。0PDF/0Qjobs，不代表科研准确率。

独立SPEC002和不同fresh QUALITY001通过，无可执行P0/P1/P2；保留SPEC001的输入上限缺陷、RED和修复记录。证据位于work/research-scale-20261105/s2b-implementation-001/。后续本地提交、guardedFF和当前R复验由root-final-local-record-v001.json记录，不在此预造Git结果。

S2a代码不改。当前为仓库CLI；接下来S2c接现有B1并纳入完整包，然后按用户要求暂停。Q/B/C/D/F暂缓，真实材料随后提供。

## S2c 工程验收与阶段暂停（2026-11-06）

S2b 已在 2e87d00 本地提交/集成。本批完成显式 report→job→local source 绑定、不可变筛选交接包和单独 B1 初始化：交接包只证明筛选/供给准备信息，B1 实际冻结并校验正文/附件及协议等依赖。精确核对 manifest job/source 集合、所选 view 的全文 include、来源 SHA/字节，并比较 B1 实际准备内容与封存 manifest；不推断独立 study，不提升 AI/人工标签。

最终冻结源码全量：normal 1016 项通过、0跳过；-S 1016 项中 970 项通过、46 项可选 Pillow 跳过；两模式均无失败/错误。主端核对终态日志、PID/退出、源码/模式和464旧文件保护，所有受测15路径在两轮运行前后不变。最终仅六份ROOT状态文档更新，代码、测试、操作说明、示例不再变化。

独立 SPEC001 与不同 fresh QUALITY001 均 PASS，无可执行P0/P1/P2。实际11条CLI按预期退出：交接build/validate、错误anchor拒绝、实际B1初始化/直接校验、未选job拒绝、80文件完整包（79 payload）构建、整包/交接包/B1 run真正移出仓库、异地当前交付代码验证、完整示例实际B1以及独立run副本claim。Worker仅含本篇protocol/payload/input与39个逐字节核对的可信脚本，无全局筛选/manifest/audit map或原准备目录路径；只领取任务，未调用模型。

保留首失败：availability-only RED不伪称执行了实质语义测试；供给路径限制、子进程关闭流后wait超时、实际B1 manifest临时替换关联错误均有独立RED/修复。初轮双37项各1个旧指南参数解析失败，修复后受影响2项双模式通过，最终全量覆盖全部。主端首轮worker文件名检查把可信evidence_audit.py误判为全局审计，所有11CLI本身通过；精确allowlist/39脚本字节复核纠正，原记录保留。未为抹去失败重写历史证据。

证据：work/research-scale-20261105/s2c-implementation-001/；root-final-matrix-v001.json、minimal-spec-review-001.md、minimal-quality-review-001.md、root-actual-pilot-001/summary.json、worker-isolation-v002.json。后续本地commit/guardedFF/当前R复验见root-final-local-record-v001.json，不在本段预造提交哈希。

S2c结束后按用户要求暂停原生goal；Q0–Q2、B/C、D/F保留规划但不自动继续，用户会在阶段结束后提供真实数据。真实科学准确率、研究者审核、人工参考、实验独立性仍未由本批证明；不是1000篇PDF或1000个B1任务验证。不push、发布、全局安装或删除原资料。


## 2026-11-07 review-workspace P0

Native goal active; user approved review closure and scoped checks. Parent8951b16, isolated codex/review-closure. Baseline concise review11 passed. Design/plan recorded. Original raw/drafts/retests and extraction runtime remain protected. Direct transcription receipts do not replace candidate acceptance/correction. Initial controller stdin encoding failure retained as operational failure, not a product test; docs completed with patch. No push.

## 2026-11-07 review-workspace P1

New optional review_support/review_checks modules. RED9 missing-feature assertions, GREEN9; explicit contradictory mean/median RED1/12 then final12PASS. Existing summary11/delivery13PASS. Checks expose central/error identity, units, analysis n, explicit field conflicts, original issues and quote-local definition hints. Optional source alternatives require exact extraction/context/observation/field/source pins; numerical equality avoids false conflict, physical quote matching never certifies semantics. No original extraction skill files changed. CLI prints report generation, never scientific acceptance. Logs outside Git in work/review-closure-20261107/evidence/P1*. No push.

## 2026-11-07 review-workspace P2

Direct workspace creates pinned source snapshot/checks/questions/readable review and separate immutable template/editable answers. Readback validates complete row IDs/fixed cells, scoped evidence, actions/reasons/actor and external researcher declarations; publishes only new receipts with source values unchanged. Correction values remain proposals, not applied fields. Final12PASS normal and checker12PASS no-site. Missing-feature RED10 retained; later nested-output/reader-index regression RED2 then GREEN12 retained. Reordered rows supported; missing/extra/duplicate/tampered/stale rows, nested/symlink outputs and malformed later decisions rejected. Human tests use explicit synthetic external records; no actual human confirmation performed. Actual moved receipt validates after original workspace removal. No push.

## 2026-11-07 review-workspace P3

Existing candidate ledger snapshot/catalog now generates its own CSV. Import delegates every event to record_decision with exact current head, same-subject supersedes, own evidence and external declared researcher records; final ledger replays and continues through unchanged materializer. Field-only acceptance leaves mapping unreviewed. Mid-batch later proposal gate failure leaves no published result or original event mutation. Blank adds no event; moved result self-contained. RED5 missing adapter, GREEN5; human field-scope receipt flag RED1/6 then final6PASS. Existing decisions23/dataset17/corrections22 and direct no-site12PASS. Human tests explicitly synthetic; whole dataset analysis_ready/human_reviewed false. Independent read-only audit dispatched under requesting-code-review skill; packaging work continues separately. No push.

## 2026-11-07 independent audit corrections

Independent reviewer retained actual probes: a valid review1.1 corrected-field acceptance failed because the adapter omitted the pinned cross-version reference; CI-only identity questions omitted triggering endpoint evidence. Added retained RED regressions, fixed exact corrected-subject ref forwarding/replay and CI bounds evidence. Checker14PASS; ledger7PASS including actual new12 versus original10 materialization. Also compare a single scoped alternate with the existing field, not just alternatives with each other. Independent final recheck requested. Whole-package human/analysis flags unchanged. Original scientific runtime unchanged.

## 2026-11-07 review-workspace P4

Explicit complete-bundle allowlist adds only3review modules and1workflow reference; protected extraction inventory remains56files/41Python. New complete payload90pins/91files. No-site bundle13PASS including actual moved build/import/validate with no Git/external-program PATH; router/link12PASS; skill quick validator PASS. Initial expected missing-resource RED retained; guide command parser initially mistook -m for a filename, fixed by resolving the actual module .py and reran successfully. No external dependency or UI server added. Actual data stay outside Git. Scientific unknowns and external human-record scope documented. No push.

## 2026-11-07 exact claim precision

Independent followup found Decimal.normalize rounded distinct valid29digit integers under the default context, suppressing an alternative-value difference. Retained failing15th checker test, switched to exact Decimal equality without normalize, all15PASS no-site. The in-progress full suite was intentionally interrupted with actual exit130 and its partial log retained; a fresh full suite starts only after this final code change. Neither interrupted run nor old full1100 is counted as this release's full result. Ten-paper outputs will use the final exact comparison implementation.

## 2026-11-07 actual figure-path regression

First actual ten-paper workspace attempt stopped on A01 before publication: new checker passed figures positionally to the existing keyword-only summary API. Independent source reviewer reproduced it. Added actual image positive/null-mean and copied-asset/moved-result regressions: both fail before the one-keyword fix; final checker16/direct13PASS with Pillow. Original mean50 remains separate; null stays null. Two incomplete full-suite runs are retained with actual exit130 and not accepted. First partial campaign directory retained; complete ten-paper retry uses results-v002. Full final suite will run only after all ten real workflows pass this code.


## 2026-11-07 review-workspace P5 real regression

Ten selected original-source deliveries replay through new workspaces and returned forms under results-v002.746rows/51means/93untyped/16graphmeans/36nullgraphcentres unchanged;10AI-only readbacks(8defer/2unapplied proposals),0human/0numeric changes.3528granular rows=2527transcription+600no-direct-centre+74existingissues+327other risk rows; not independent errors or measured minutes. Five high-risk source rereads independently confirm actual raw PDF/XLSX/DOCX ambiguities. Actual movedA05reply validates using current full bundle with instrumented denial of original roots/network. First incomplete results retained. Public metadata/procedure and detailed validation written; final full test still pending.

## 2026-11-07 review-workspace final engineering acceptance

Final normal full1137PASS963.438s, actual exit0, zero skips;139Python file pins unchanged. Focused no-site checker16/1skip, workspace13/1skip, ledger7 and portable13PASS; no full-S or remoteCI claim. Independent final artifact review replays20workspace/result manifests and confirms source observations/issues/studies/protocol and exact figures unchanged; public projection matches. Integrity1059protected files/oldskill56/newpayload90/result310/independentreview36, zero mismatches. ReceiptSHA7131b07b1a9363fff09cda6a68da29dda90c9191207541a14df424c167ea6521. Final operational guide link check initially used a relative root unsupported by the test helper, corrected caller to absolute root and both links pass; no product source change. Final docs and local expected-parent integration complete this finite engineering goal; scientific human decisions remain pending, no push or original cleanup.


## 2026-11-07 A01/A02 yield Y0

Native finite goal active; clean58c8085/isolated branch,249protected files. Baseline XLSX16PASS. Two independent raw-only audits: A01 stored raw cells and36target descriptive group summaries possible, no plot/block IDs; conditional independence only and source SOC SE conflicts retained. A02 all four legacy DOCs converted/read,3vector images recovered; PLFA/PCA/RDA/ANOVA add0requested target group summaries. Original7+5source hashes unchanged. Design/plan recorded before code. No installs/push/human promotion.

## 2026-11-07 yield Y1

raw_summaries explicit original-cell/row/column/label recipes and source snapshots; stored General/0.00 lexemes without formula/cache/style conversion; Decimal mean/sampleSD and explicitly conditional SE, analysed_nnull. Replayed JSON/CSV/readme and moved outputs.28normal+28-S/oldXLSX16PASS; independent SPEC PASS then QUALITY PASS including precision, CSV, original/rebased tamper and cleanup probes. Source-only original A01preflight42groups(36target+6genericPHOSrelated); MBC duplicates excluded, cross-season row↔plot identities unproven, original SOC SE discrepancies retained. No V1 author-value promotion. Raw rerun/final count stillpending. No push.

## 2026-11-07 yield Y2

Optional legacy_assets installed-soffice recovery uses copied CFB source, private disposable macro/link-disabled profile, bounded subprocess group and source/tool/version/argv/output pins. Static DOCX body/tables and actual WMF/EMF signatures retained; embedded OLE stays inert. Current pdfinfo checks retained PDFs; replay never executes saved converters. Missing dependencies/conversion failures remain explicit, not successful reads. Final20normal/20-S PASS; actual4DOC recoveries and moved replays PASS,3media hashes match independent original-stream controls.

Initial SPEC exposed marker-only fake PDF, invalid content-types XML and missing successful tool.version; retained RED probes fixed with current pdfinfo/strict XML and metadata. QUALITY then exposed corrupt-DEFLATE zlib.error losing failure artifacts; two-line product fix and one regression now preserve source/logs/conversion_failed and replay. Final SPEC and independent QUALITY v3 PASS. First full-suite attempt intentionally interrupted with actual exit130 and retained; final frozen-code full suite restarted, not yet counted as complete. Source-only A01/A02 fresh workers are active; no numerical or human acceptance claimed. No installs/push/original cleanup.

## 2026-11-07 yield Y3

Complete-bundle explicit allowlist adds only raw_summaries.py, legacy_assets.py and source-yield-workflow.md; exact old extraction56files/41Python inventory unchanged. Synthetic moved raw-summary summarize/validate works with no Git/site packages/Office or external-program PATH; legacy help imports without converter. Final14package PASS19.766s,12router PASS,skill validator PASS. Final frozen-bundle-v00293payload pins/94files; manifest SHA d77d312755a2f859f0126c5c2cc1fdbf9a90bb413c1651d5d7187bb6498b916e. Source-yield guide contains a synthetic recipe and explicit raw/derived/author/graph distinctions. Static DOCX is stdlib; conversion requires installed soffice and current pdfinfo for PDF recovery/replay. No global activation/install or core runtime aliases. Fresh A01 used byte-identical raw/core modules fromv001; A02 reruns actual recovery withv002 before seal. Final source verdict/counts remain pending.

## 2026-11-07 yield Y4 final source and engineering acceptance

Fresh source-only A01/A02 first drafts sealed110/179files before baseline comparison. Two independent original-source reviewers read actual PDFs/converted graphics and originalXLSX XML.42/42raw mean/sampleSD and168members correct;24duplicatedMBC excluded. A01target144cells→36derivedgroups,18BG/NAG/LAP new unique numeric target combinations; other18overlap author/graph. RelatedPHOS24cells/6groups separate. A02fourvisibleDOC/5pages/3vectors recovered,0supplementary targetgain; sixoldgraphmeanlabels withdrawn because onlySE/n explicit, mean identity unresolved. Baseline16author mean/SE tuples unchanged; no effects or value promotion.

Review corrections separate immutable versions: A01canonical123evidencebindings+42rawunit sidecar annotations; A0238×8missing statuses scoped to inspected material,64sampling/depth evidences,OLE package issue distinct. No field.value/analysisn/numeric changes, raw/figure bytes unchanged. New seals82/49files, independent final source rechecksPASS. Generic source-yield guide clarifies unreadOLE does not prove every target inaccessible; v003Python identicalv002,14package regression18.707sPASS. Finalbundle93pins manifest8dcb0deb7cdbd6dee5f00e61e03c4b57337cf78e77c99aaf747eed6f31a43bb1.

Final ordinary full1186PASS1021.631s/actualexit0/no skips;145Python pins unchanged. Focused28raw/20legacy no-site,14portable/12router andskill check alreadyPASS; no full-S or remoteCI claim. Finalintegrity249protected/56oldcore/93payloads/420sealedfiles/55source-reviewfiles exact. Initial full exit130 retained; final audit script first expectedOK at file end despite later bufferedstdout, corrected parser to actualRan/OK lines+exit0, no product change.

Delivered actual4tabExcel and4CSVs;420typednumeric/330blank cells and168exactrawtokens verified, alltabs plus newtarget/unknownfigures/inputs visually inspected. Originalnumeric-looking text rendered with shortened display, so exactlexemes shown inside explicit quote marks; storedXML verified exact. Allhuman answer columns blank, noactualhumanacceptance. Builder/verification/source-review/failedattempt records retained outsideGit; validation report and metadata counts committed, expected-parent localintegration recorded externally. No push, install, original cleanup or paused-scope expansion.

## 2026-11-07 figure geometry F0/F1

User approved native goal and batched local changes. Isolated at 6ba1762; 498 original, old output and core pins recorded. Design/plan commit 1b981de. Legacy baseline31PASS. Optional stdlib calculator evaluates horizontal/vertical or reversed axes with separate check ticks, explicit reader marks, numeric ordering and independent missing sides. Unknown centres never populate means. SE/SD distance estimates require source identity; CI keeps endpoints and percent evidence. Retained RED and signed precision/order regression; final13normal/13no-site/31old PASS. Independent SPEC/QUALITY PASS, core history unchanged.

## 2026-11-07 figure geometry F2

Optional prepare/convert/validate retain the source, page, actual crop, selections, replayable numeric/CSV results and overlay. Move without Git or renderer, keep Pillow for image replay. No output replacement or partial publication. Retained RED caught CSV columns missing late uncapped style evidence, oversized prepared PNGs, and re-pinned corrupt overlay. Fixed column union, size checks before publish, PNG format/dimension verification; point semantics remain independently reviewed. 8 scoped IO tests, 14 full-bundle and 12 router tests pass; independent SPEC/QUALITY PASS. Bundle96pins/97files; old56 extraction files unchanged. Actual source reruns use final bundle-v002; retained first epoch's 54 result-package files are byte-identical.

## 2026-11-07 figure geometry F3

Two independent original-PDF selections sealed before baseline comparison. Six packages/21 rows, actual prepare A02 p5 reproduced pixels, and moved A02 B validated without PDF tools. Independent AI source replay of originals and all crops; 45 visible marks max1px, ticks max0.5px, math/CSV agree. A01 6 target Control x-axis values (existing raw groups),2related PHOS,1related CI example; old vertical6mean/10ends/2occluded. A02 6neutral centres and12absolute endpoints/12SE distances, no new mean. Full normal module-disjoint 301/302/300/304=1207PASS, actual exit0 each, no skips. 498 original/old pins,56 legacy,149 tested Python,96 bundle and54 package files checked. Private CSV/overlays/seals and independent proof retained. No human acceptance/effect computation. Actual local integration recorded outside Git; no push.
## 2026-11-07 local chart pick assistance

Continued the figure workflow from 1c426f7. Optional source-pinned suggestions only; narrow profiles on both sides of a coarse visible bar tip/cap, along the value axis. Preserve old packages; skip weak, multiple, invisible, clipped or unsupported marks and conflicting row order. Retained TDD RED and subpixel threshold regression. On six source-checked panels, 80/90 fixed ±4px perturbations return within2px (A01 44/54; A02 36/36); original45 stay within2px; no hidden coordinates. No new scientific values, no elapsed manual-work claim. Focused86PASS; portable97payloads/98files. Local integration receipt outside Git.
## 2026-11-07 figure review G0/G1

Native goal, frozen design/plan commit4f5f44c. Two previously unused original PDFs,4 new panels, separate rough/reference agents; A01/A02 remain regression. Optional source-pinned review workspace, exact CSV/XLSX fixed cells, per-point adopt/keep/defer, atomic export/replay. Scientific flags remain false. Initial RED/GREEN plus filtered rows and repinned blank-overlay probes retained; opaque proposal marker pixels now replay, excluding footer font. Final10 focused/39figure PASS and independent SPEC/QUALITY PASS. Actor identity remains an explicit declaration. Real authored workbook verification in G2.

## 2026-11-07 figure review G2

Optional review command ships in the complete portable bundle (98 payloads/99 files). Blank researcher XLSX: 42 native dropdowns, 84 source/overlay links; fixed cells verified against the template. The first authored file failed the frozen reader's workbook MIME check. Added the explicit workbook content type to the authored artifact, leaving other ZIP members and the reader intact. A separate test XLSX exports 1 adopted, 1 kept and 40 pending; the blank sheet is rejected without publishing. The moved result replays using the complete bundle without PDF tools. 14 bundle, 12 router, 31 legacy, 13 old review and 16 XLSX reader tests pass. Native workbook storage and CLI exercised; Excel desktop UI was not exercised. Private artifacts and retained failure/verification logs are under `work/figure-review-20261107`.

## 2026-11-07 figure review G3

After G2 `7fff39a`, verified the independently sealed rough and reference inputs and actual comparison/export. 42/42 within 2 px before assistance, with all suggestions and after blind AI review. Value-axis mean deviation 0.286 → 0.310 → 0.262 px. One adoption, two keeps and 39 pending in AI replay. Timed scopes in the [validation report](validation/2026-11-07-figure-review-loop.md) do not establish human time savings. A01/A02 regression summary byte-identical; 498 historical pins, 56 legacy core paths and 54 prior package files intact. 125 focused tests, no full-suite rerun. User workbook blank; actor provenance and analysis status retained. Scripts and receipts remain under `work/figure-review-20261107/`. Local integration receipt lives outside Git.


## 2026-11-08 B0 — 统一默认工作流

用户批准统一skill入口、来源成套和交付验收，并以未参与开发论文验证。新分支codex/workflow-delivery自35bd5d9创建，旧材料/Excel冻结；[计划](superpowers/plans/2026-11-08-workflow-delivery.md)规定B0–B3，当前仅完成基线/计划。选择任务与兼容审计由独立subagent处理，代码TDD另设所有权；无新框架或推送。


## 2026-11-08 B1 — 统一默认路线与成套统计检查

核心入口统一研究主表流程，目标表/raw路线可直接发现，纠正typed candidate禁聚合与独立原始描述汇总的边界；验收细则集中real-paper-review，core15660字节（父15663），没有新增运行时模块/schema/依赖。旧入口独立探查本来能找到原始汇总与主表路线，故此轮不宣称新解析能力。

目标表在逐格准入后检查同显示行/指标的观测ID：混用的可填Mean/SD/SE/n整套留空，保留原候选和证据；已拒绝候选不污染同源可填组，同ID跨表/方法来源仍允许，科学cohort需另核。TDD25项通过，RED/旧合法字节回放/旧混组只读拒绝均保留。独立SPEC与fresh QUALITY/入口复核无P0/P1/P2。

核心说明变更只增加有限WORKFLOW_PRE兼容epoch（57/41/42、48pairs），38旧authority/107旧定义字节不变，无旧producer执行；静态normal/-S各55、current bundle各19通过。受影响目标/原始/双读/交付/图形/提取/路由/完整包选定矩阵158项全部通过（不是全量或科研准确率）。3篇真实论文已冻结120目标槽位/10原件，当前读者实际执行，B2/B3尚未完成。


## 2026-11-08 B2 — 三篇未开发论文的真实首轮结果

[验证记录](validation/2026-11-08-workflow-delivery.md)保留选样、6份独立首稿、10原件、120目标及失败。新增Mean/SD/数值SE/图估/raw summary均0，10图注n字段可保留；P02 32组390格与原件全同（186格可对应目标）仍不能经现有raw工具汇总，P03 10中心/±身份和单位未知。来源复核纠正潜在另深度unit展示，保留E whole observations而非拼字段。

控制器未统一comparisonID造成120metadata标记，不等同科学错误；reader submission额外counts/路径以及控制器自封格式假定均有真实失败与保留后的适配记录。只在README/目标指南澄清四ID和精确交接，不加parser/framework，原首封不改，不将这3篇重复称新测试。当前新target360cell中10n可填、350空格；原Chen/Ullah四目标包41文件只读回放成功且SHA不变。B3成品与整合尚未完成。


## 2026-11-08 B3 — 主表成品与可移动来源验收

最终三表工作簿83,003B，SHA a03a1a9d41a81b4c49084a611c21e885537d46607d33408388018731d58e3b12；86列/6实际组、0Mean/0SD/10适用n、120缺项，10中性原数对和390raw格原词面保留。展示改普通中文但数字/源串不变，旧文案检查和14预览保留21文件；单一builder/一次mark，无新产品模块。fresh回读/重算/OOXML、172表头/540链接、独立SPEC22/QUALITY通过；source未定身份不因一致转Mean，native Excel未测。

current113payload包对真正外移的400常规文件输出执行3target+3selection+6V1共12重放通过，开发依赖链接不属载荷；原输出/旧966case/6读者271文件SHA不变。修订指南的fresh纯准备探针找到共享四ID与精确交接，但不算第四篇或重做未见科学测试。本批没有完整mean/error/n组，护栏收益不能从3篇推准确率；186目标raw格仍待后续针对性增强。最终文档/本地整合与goal关闭实际回执在work/workflow-delivery-20261108/evidence/local-integration.json。


## 2026-11-08 P02 raw恢复 B0

用户批准优先解决186目标格未能汇总的问题，分组/时间显式来源绑定和普通格式识别最小扩展，保留全局xlsx读取器。原生goal已开；原600 tracked/1411历史文件冻结，隔离worktree自ca5073b，旧raw28项通过。来源独读/接口只读审计并行，尚无新统计产出或产品代码。设计与计划已落盘，保持86列主表优先。


## 2026-11-08 P02 raw恢复 B1

仅既有raw模块/测试/按需指南：可选多锚块与有物理位置的文档时间，custom零占位+alignment空格严格fullmatch且本地apply=1。旧28测试未删改，新17、normal/-S各45无skip；source type缓存混淆新增RED后显式format守卫解决。150选定矩阵通过，独立SPEC23额外probes、fresh QUALITY11额外probes通过，无P0/P1/P2。旧synthetic当前重产9文件字节完全同，旧Ullah4真实包当前validate/文件SHA不变。源码owner未看P02科学oracle，无新模块/依赖/核心指令或legacy注册变更。


## 2026-11-08 P02 raw恢复 B2

20组186格由两份fresh原件读取/独立算术及current producer核对，成员词面无差，mean/SD相对容差1e-45一致；新增20描述均值/20样本SD，非作者报告，analysisn/SE未供。方法p5实际时间行精确匹配，单位header与原DOCX酶assay逐cell保留；NAG EC差异/干鲜分母/酶3×8层级/年份未知不覆盖。source evidence v002加强而数值和成员不变，首次AP子串误匹配LAP的控制器断言保留并精确token修复，无产品数字错误。新P02主表制作中，尚未claimB3/native Excel。


## 2026-11-08 P02 raw恢复 B3

新三表Excel46,193B/SHA e21fdccb161f94fb680fe3266c12d7a43f10c4beaa89486eeb6b13d32631b8ae；172header、20mean+20raw-row SD、40n空、40全精度字符串/186词面、254文件+40内部链接核对通过，独立成品308SPEC+7QUALITY通过。独立90位重算相对误差最高6.39e-50，不当科学精度；主表说明可读、n/SE无依据不供。一次mark/单builder，PNG文本精度限制记录，酶nheader预览用独立Nodefresh实例恢复，文件数据未改；native Excel未跑。

完整103文件输出真实外移，用current113payload包-S重放raw-v00220组，双方首封hash匹配，原输出字节不变；旧case1411与本轮reader76保护。原作者均值0新增，描述派生20+20；数据此前已发现，新增的是正确绑定/可复算汇总，不计186新均值。根目录本地整合/复验和goal关闭实际回执见work/p02-raw-recovery-20261108/evidence/local-integration.json。
