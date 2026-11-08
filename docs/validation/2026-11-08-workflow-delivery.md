# 统一入口、来源成套与新论文实际验证（2026-11-08）

## 本轮范围与状态

按[分批计划](../superpowers/plans/2026-11-08-workflow-delivery.md)统一现有取数入口、同组统计来源检查和主表验收。父35bd5d9；B0计划3a99c44、B1实现1c36648。没有新解析器、调度框架、schema、依赖或统计综合；不push。B0–B3科学整理、工程检查与成品验收已完成。本地最终提交/快进与原生goal状态由本机evidence/local-integration.json记录，不在本文预造提交hash。

## 改了什么

核心入口明确默认顺序：目标与实际组→完整目标覆盖与原件→独立双读首封→先漏项后数值/语义→选择来源成套→主表及保存后验收。core15660字节（父15663），详细验收集中real-paper-review，目标表和raw路线可直接发现。typed candidate不能隐式聚合与独立描述汇总路线不再冲突。旧入口探查本就能到达raw和主表，故这不是新增解析能力。

目标表逐格准入后，若同显示行/指标的可填Mean/SD/SE/n来自多个observation_id，整套留空并给statistic_set_mismatch；保留所有候选/证据。不合格cell不污染合法set，不同指标/显示行互不影响，同观测表均值＋方法n仍允许。ID一致不证明样本相同，作者/图形/raw三类仍需来源判读。本工具V1对应输出CSV/JSON，不是通用XLSX映射器。

## 未开发论文与实际材料

选样在科学首读前按方法/材料可得性冻结，保守历史索引8221 DOI均未命中三篇；这只是有限仓库元数据/文本扫描，不能证明模型所有历史上下文都没见过。没有按结果方向选样或因结果不理想替换。

| ID/论文 | 冻结科学范围 | 实际原件与限制 |
|---|---|---|
| P01 [Effects of Nitrogen Forms on Soil Enzyme Activities in a Saline-Alkaline Grassland](https://doi.org/10.1002/ece3.70501) | CK/ON，2022年6月中旬，0–10cm，两组×20目标 | 全文XML；PDF、图像、已声明Dryad未取得，保留403/404等实际失败，不能断言不存在或都是付费限制 |
| P02 [Short-time response of soil ecological stoichiometry…](https://doi.org/10.1371/journal.pone.0326265) | El.N单播No-Fert/Fert，最终土壤收获，0–10cm；绝对年份未明确 | XML＋PDF＋全部6附件（酶表、4比例图、raw XLSX） |
| P03 [Response of soil extracellular enzyme activity and stoichiometry…](https://doi.org/10.7717/peerj.16227) | P0/WP0，2022-08-25，0–15cm，两组×20目标 | 全文XML；PDF、7图图像及4附件未取得，不能把图注可读称图像已读 |

共10原件、120目标组合。6名fresh fork_turns=none读者，各见本篇原件、空白表头定义和范围；不见历史Excel、旧值或另一读者答案。实际宿主root＋最多3个子任务，两波完成E/R；角色不意味着每篇固定3名Agent。首封文件/输入SHA核对后，控制器才作typed seal/比较；之后一名辅助来源复核者读两稿与原件（不是第三次独立首读）。

## 实际取数：不能写成“成功增加均值”

| 篇目 | 可填目标Mean/SD/SE数值 | 已知分析n字段 | 保留原数 | 主要阻塞 |
|---|---|---:|---|---|
| P01 | 0/0/0 | 0 | 非目标pH/SWC、另深度urease独立保留 | 6个N/urease目标组合缺图，34个在本XML范围未报告；不能用0–40cm数值/单位填0–10cm |
| P02 | 0/0/0 | 0 | 32原始series、390唯一物理格 | 连续块标签/缺时间列、酶格式、3×8层级及源指标命名冲突；不是原文没有数据 |
| P03 | 0/0/0 | 10条均为4 | Table1的10中心＋10个±原数 | 本表没有适用单位、mean/±身份/n定义；图2/3 n4只对应MBC/MBN/MBP/BG/ALP，不能借给本表 |

三篇本轮**新增可用Mean=0、SD=0、数值SE=0、图估=0、工具支持raw summary=0**。10个n字段不是10个独立样本群，更不能总和成独立n40；没有一套完整mean/error/n可直接计算效应量。P03图3B是LAP+NAG合并量，Table1 AN是NH4+NO3，均不能拆分。

P02逐原始XLSX XML格核验：E/R相同32组/390格/390个stored lexemes，原件0 mismatch。其内可对应目标20组186格，身份待定8组108格（DN/DP/AG/BX），相关非目标POD/CAT4组96格。54soil格原始格式可读，336enzyme格format181=0.00_被保守读取器标numeric_eligible=false，词面仍保留。group只在首行，续行物理空白，三sheet无merge，无time列；现有raw_summaries真实报Header/group/time bindings required。没有为通过而加标签、改格式或用行数补analysisn。

## 真正差异、交接失败与处理

- 三篇都因控制器没有预先统一comparison_id产生metadata_conflict，共120条顶层标记；另有58条目标源名/模板名标记。它们不是120/58处科学取数错误。数字mean/SD/SE/analysisn及中性中心/±没有E/R数值分歧；同义表述、空值状态和扩展字段仍保留。
- P01两条urease的R unit=mg g−1带0–40cm作用范围注记；E在目标0–10cm保持unit未知，扁平展示更安全。本轮选择全部120条E whole observation作为派生展示基础、保留R和所有未知，来源复核有逐篇/逐格依据，不按多数票或数值接近修复。
- 第一typed seal实测拒绝reader submission的额外counts；一个相对路径也错指重复output-v001。控制器另存严格五键submission并指向已核验的封存extraction；counts及原submission/首封SHA保留，科学字段未改。控制器最初假定所有自封清单为同键list也失败，后按实际list/dict结构核对；这是本轮交接问题，不称科学取数bug或新parser修复。
- 启动模板/目标表指南已明确派发前共享四个ID，comparison_id放brief而非擅加coverage第六键；helper submission只保留五键，计数另存。三篇的首读和原冲突不改、不重新称作修订指令的未见验证。后续展示基于明确来源选择，属于封存后辅助处理。

## 工程与回归证据（已执行）

- target TDD原21＋新4=25通过；原混组RED、合法旧包全字节相同、旧混组只读拒绝及新混组全空保留候选均保存。独立SPEC和fresh QUALITY通过。
- 受影响矩阵158通过：target25/raw28/dual30/delivery13/geometry13/extraction18/search-route12/bundle19；不是全量或科研准确率。
- 核心说明只增加有限WORKFLOW_PRE epoch（57runtime/41collection/42prediction、48pairs）。38项旧authority、107段旧定义字节不变；静态普通/-S各55，current bundle各19通过，无旧producer执行。
- Chen旧目标包48个可填格、Ullah旧目标包36个可填格，以及两个错单位/错层级负例（0格）由当前target validate回放成功，四包41文件前后SHA不变。上一轮114Mean主表及966个历史case文件哈希保留，未拿旧数值给新读者。
- 三个新target包共360目标统计cell：10个n可填、350空格留原因。全部120原观测与备选仍在dual selection。未做人类金标准、native Excel或500篇真实吞吐评测。

## 本机证据

工作区`work/workflow-delivery-20261108/`保存selection查询/失败/排除索引、frozen-inputs、6 first seals、controller各篇typed seals/comparison/selection/target、source-resolution-v001及evidence内RED/GREEN/静态兼容/矩阵/旧包回放。私有论文/大中间件不提交Git，公开文档不替代本机完整证据。B3成品检查见上节；Git和goal最终实际状态见本机local-integration.json。

## B3 最终主表与交付验收（已执行）

本机首交付为`work/workflow-delivery-20261108/outputs/三篇新论文_工作流验证_v001.xlsx`，83,003B，SHA256 `a03a1a9d41a81b4c49084a611c21e885537d46607d33408388018731d58e3b12`。三表分别为研究主表、简明缺项与说明、原值与来源。原86列/172表头单位格、6实际组保持；0Mean/0SD/10个整数n4。第一表另区明确显示P03的10个中性中心/±及未定身份、单位、analysisn，未混入Mean区域。原值400行保留10对中性原数与390个raw格，120缺项逐条可查。

说明文案经科研可读性检查改为普通中文，保留原表头、计量术语与必要来源定位；修改前的检查/预览21文件归档，全部科学数字/原串不变。第一次mark只执行一次。单一builder保存；artifact-tool导出、fresh import/recalculate、所有相关矩阵回读和OOXML类型检查通过，540原生相对链接目标存在且无越界，10原件/397保全文件SHA核对。原始长数字文本在PNG渲染中约显示10位，但保存XLSX字符串及全部390个原词面与原件精确一致；不为预览改数。

主端亲看主表/数值/n/说明/原值多个区域；新的独立成品复核逐源检查，SPEC22/22与QUALITY通过、P0/P1/P2=0，997个固定保护文件前后不变。没有实际启动native Excel；回读/重算/渲染不能替代该项。

完整输出400个常规文件复制到临时目录后实际整包移动；用最新113payload完整工具包、Python -S、无repo PYTHONPATH执行3target＋3selection＋6V1来源校验共12条，均通过，移动前后及原输出SHA不变。开发用node_modules链接不属于科研证据载荷，未打入副本。原件、六份reader input/output、完整selection/target按布局保留，不能单独移动XLSX后期待来源文件仍在。

最后新增的纯任务准备行为探针只读当前skill入口/按需参考，正确共享四ID、保留coverage五键与submission五键、把未提供定义留待绑定，4段JSON可解析；没有读新论文或发模型读者，不算第四篇真实验证。本文三篇仍是首次试读＋封存后辅助选择，不重称修订指导的未见重测。

当前3篇没有一套真实mean/error/n数值组，未触发科学完整组的实际拼接反例；护栏收益由手写RED/GREEN与旧真实合法包保持证明，不能从本批推算降低错误率。图像未供也未实测其图形取数能力。当前最明确取数缺口仍是P02可对应目标186格的来源绑定/保守格式/条件汇总，以及其余原数的统计身份、单位与材料获取；本轮没有扩展这些能力。

最后保全核对：上一轮966个case文件（含114Mean旧主表SHA `0e38f3604f5ac8f41822a9d73347abbd41266ba8f27e849c70ea63636a19d918`）和本轮六读者271个文件均不变。没有重写首封、旧Excel或历史工作树，也没有push/安装。
