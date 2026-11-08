# P02 186目标原始格恢复验证（2026-11-08）

本轮按[设计](../superpowers/specs/2026-11-08-p02-raw-recovery-design.md)和[分批计划](../superpowers/plans/2026-11-08-p02-raw-recovery.md)完成现有raw adapter的组块/正文时间与普通格式支持。父ca5073b，B0=66c72de，B1=bd70a56。B0–B3的数据恢复、独立验证和主表验收已完成。最终本地提交/快进与原生goal状态以本机evidence/local-integration.json实际回执为准，不在本文预造提交hash。

来源：[Short-time response of soil ecological stoichiometry on aboveground biomass under fertilizer application of mixed grass pasture in the Northern Tibetan Plateau](https://doi.org/10.1371/journal.pone.0326265)。复用上轮已获取的正文PDF/XML和全部6附件；8原件不变，无新下载/新检索。不把该已开发论文的复验称未见论文测试。

## 实际新增与含义

从上轮186个“可对应目标但尚未汇总”的原始格，新增**20个原始行描述均值＋20个样本SD(ddof1)**。作者报告均值新增0、分析n新增0、SE新增0。原始格本来已发现，这次是首次计算这些目标行汇总，不是发现186个新均值。

两实际组为El.N单播I的No-Fert/Fert；7土壤指标各3行×2组=42普通数字格，NAG/LAP/碱性AP各24行×2组=144格，合计186。24行是1–8三轮，批次/技术/地块身份不明确，所有independence=unresolved。均值和SD只描述这些保留测量行，不能称已确认的生物重复均值/SD或直接替代meta分析的组标准差；3/8/24/设计4均不填analysisn。

以下数值仅为报告显示而四舍五入6位，完整Decimal、精确原词面和成员保存在结果包。

|目标|原单位|No-Fert描述均值|No-Fert样本SD|Fert描述均值|Fert样本SD|每组原始行数|
|---|---|---:|---:|---:|---:|---:|
|SOC|g/kg|9.886882|3.425239|11.076208|3.447488|3|
|TN|g/kg|0.955382|0.143680|2.159707|1.703591|3|
|TP|g/kg|0.262920|0.047940|0.450282|0.257345|3|
|DOC|mg/kg|184.442372|51.501156|197.460695|77.417689|3|
|MBC|mg/kg|147.741737|71.416831|192.388711|9.254985|3|
|MBN|mg/kg|36.520889|15.465166|38.527627|7.384265|3|
|MBP|mg/kg|1.750989|1.448714|10.415142|1.465864|3|
|NAG|nmol/g/h|0.340157|0.350730|0.995776|0.850945|24|
|LAP|nmol/g/h|11.129291|8.101124|11.939238|15.583290|24|
|AP|nmol/g/h|34.614586|7.843975|44.919941|17.872876|24|

## 完整来源绑定

控制器显式选择原始sheet1的SOC/TN/TP/DC/MBC/MBN/MBP和sheet3的NAG/LAP/AP。每组group_block同时给草种B列、施肥C列真实标签，允许Fert组的草种锚点来自其上方，但逐列扫描不得越入另一标签；没有把续行空白写成标签，没有把选择滑进另一草种/施肥区。

正文物理PDF p5的“last harvest”时间语句用实际有界Poppler page/line locator核对，context.time保留原文短语；日历年份未报告，9月20来自采样日程推断，不作已报告土壤日期。字面位置命中不能认证附件科学归属；两名独立读者另从正文/全部附件确认该scope、0–10cm和酶/单位/组关系。

144个目标酶格的custom `0.00_ `是普通小数＋对齐留白，由raw adapter的严格fullmatch、本地显式apply=1接收；原xlsx reader的numeric_eligible=false、needs_review、原mask和词面仍保存，新derived的numeric_adapter_acceptance逐格记录依据。其余42格按原普通数字模式。没有改全局reader或放行百分比/缩放/日期/公式/locale/条件格式。

v001先完成数学验证，随后v002仅补强实际单位header和原DOCX每个酶名/EC/底物cell证据；20均值/SD与186成员全同。两包都保留。控制器第一次用AP子串筛assay行误撞LAP，断言在写新recipe之前拒绝，改为完整缩写token后成功；首失败另存，不是生产算法或科学数值错误。

## 独立验证、未知与排除

两名fresh fork_turns=none source-only读者只看本篇8原件及空白目标，分别发现20组/186格、自己的Decimal计算和源位置；先封存再由控制器比。源码实现者没有见其实际数值/oracle，只按手写合成TDD实现。两份成员及原词面逐格与原XLSX相同；20均值和20SD在relative 1e-45以内一致，当前producer也逐组吻合。精度阈值是计算复核容差，不是科学精度或置信区间。

DC按正文明确dissolved organic carbon对应DOC，单位不换算。AP正文/附件明确alkaline；NAG按β-NAG名称与底物，保留原EC3.2.1.14和目标EC.52差异，遵循此前研究者定义而不改原作者声明。DN→DON、DP→有机/有效P以及AG/BX→BG/CBH/XYL仍不强配；POD/CAT保持相关非目标。另20目标组合仍有原因，不以0填数。

仍未知：分析样本n/独立地块对应、3×8的批次/技术含义、干鲜分母及精确采样年份。虽方法写用鲜土测酶，最终报告量是否作干鲜校正未明确，不默认为同一质量基准。没有SE、效应量/统计综合或human_reviewed/analysis_ready提升。

## 工程证据

原28 raw测试不删不改，新增17，normal/-S各45无skip；先RED后GREEN，缓存文档误用XLSX locator的异常先复现再改显式format守卫。真实合成PDF/DOCX CLI包含正确/错quote/迁移，旧synthetic9文件当前重产逐字节相同。独立SPEC（45双模式＋23额外probes）后fresh QUALITY（45＋11额外probes）均通过，无P0/P1/P2。

选定矩阵150通过：raw45、xlsx16、attachment15、bundle19、target25、dual30。旧真实Ullah两套summary和两inspection当前只读validate成功，24文件SHA前后不变。未执行封存producer；核心SKILL/全局xlsx reader/历史信任registry均未变，无新模块/依赖/schema家族。

本机证据：work/p02-raw-recovery-20261108下readers两首封、controller/reader-comparison-v001.json、recovery-recipe-v001/v002、project-mapping-v001、yield-summary-v001，results/raw-v001/v002及evidence中的RED/GREEN/SPEC/QUALITY/矩阵/旧包回放。科研原件和大中间产物不提交Git。成品检查见下节，本地整合/goal最终实际状态见evidence/local-integration.json。

## B3 研究主表与交付验收

最终本机首交付为`work/p02-raw-recovery-20261108/outputs/P02_原始数据恢复_研究主表_v001.xlsx`，46,193B，SHA256 `e21fdccb161f94fb680fe3266c12d7a43f10c4beaa89486eeb6b13d32631b8ae`。三个工作表：研究主表、简明增量与缺项、原值与来源。原86列/172表头单位格及两个实际组保留，20Mean+20SD数值类型正确，所有40个Sample size格空。另20目标组合保持明确缺项。

主表同页直接说明“原始行描述均值/样本SD（研究者派生）”，每组3/24行不是分析n，不能直接认作生物重复SD。原值页保存20组40个完整Decimal字符串、186完整词面、真实header/单位/组锚/时间和原文件链接；NAG原名/底物/EC差异及AP alkaline明确保留。

宿主artifact-tool生成、fresh import/recalculate、全矩阵回读、OOXML类型/172header/完整数字和源XLSX逐格检查通过。254原生相对文件链接＋40内部链接可解析且无越界，100白名单保全文件哈希核对，8原件与两reader input/output布局完整；raw-v002是完整11文件包，没有仅平铺JSON。单builder与一次create mark保留。

新的独立成品复核直接对原XLSX、物理PDF p5、S1 DOCX和保存工作簿核验：308项SPEC＋7项QUALITY=315项通过，无P0/P1/P2。自行90位Decimal重算20组，与E/R/producer最大相对误差6.39e-50；这是数值重算一致性，不是科学精度或人工准确率。主端另逐172表头/40数值/40空n回读及亲看多个主表/说明/绑定/assay预览。

完整输出103常规文件复制后真实整包移动，使用current完整工具包（113payload）、Python -S、移除repo PYTHONPATH重放raw-v002，得到20组/3保留来源；双方首封文件也核对，原输出与移动副本前后字节集合相同。此验收仍需现有Poppler PDF读取依赖，不声称工具包自带它。

原生Excel没有实际启动。PNG对纯数字文本约显示10位，但文件内40个完整Decimal字符串和186原词面逐字保持；酶表最初多次render漏绘重复Sample size/n，独立Node进程fresh import/recalculate已得到完整新预览，最终XLSX从未因此改表头/列宽/数值。保留旧预览与同字节新路径核验。

最后保护：上轮case1411文件全部不变，当前E/R 76文件首封及输入保留；旧3篇主表仍在，不用新派生值改旧首稿或作者报告。仅改现有raw模块/测试/按需指南和项目文档，核心skill/全局reader/历史信任profile未变，无新框架/模块/依赖/统计综合，不push。后续仍需解决生物重复对应、酶循环层级、干鲜基准/采样年份及其余指标对应，不能把本次恢复称完整meta就绪。
