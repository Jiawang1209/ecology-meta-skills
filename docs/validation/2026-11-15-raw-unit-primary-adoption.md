# 原始实验单位到主分析效应：2026-11-15验证

父main3961e5e；隔离分支codex/raw-unit-primary-adoption。[设计](../superpowers/specs/2026-11-15-raw-unit-primary-adoption-design.md)、[计划](../superpowers/plans/2026-11-15-raw-unit-primary-adoption.md)。本轮是既有原件采用验证，不是未见论文准确率或人工金标准试验。未联系作者、未push、未全局安装，原件/首稿/旧结果不覆盖。

## 实现与边界

一个新raw_units模块、一个指南，复用既有DOCX物理读取、Decimal统计和原分析prepare/shared_control/R引擎。完整直接DOCX表、单一实验、明确成员和组绑定、single或同单位sum；source_supported_independent采用需要物理证据和明确科学解释。未知/技术重复不能进入该桥接，条件数值n仍属旧敏感性路线。既有XLSX raw描述及旧输出不升级或改写。

外层原件→成员→统计→v2输入→prepared重放，子prepared保持旧严格闭包。分列设计n、公开成员数、分析采用n、作者实际模型n。派生均值/SD不伪装作者汇总；AI不标human_reviewed。共享对照采用既有ROM/MD全V，不推断区组或跨结局独立性。字节/引文定位验证不代替实验独立性科学判断。

## 原件与采用

9原件复制核SHA。独立原件审查和另一名科学SPEC分别读取DOCX/XML/PDF；实现者及代码审查者未读取真实数值/gold。350成员，48实际材料×剂量组各7盆及一个14盆对照；每盆单独配土/处理，每盆一株，移栽后4周收获，60°C干燥72h，原单位mg。shoot/root均完整；total逐盆求和再算SD，包含实际器官间协变。

原表Control浓度token0.4原样保留；依据无塑料对照方法，分析浓度0为单列采用解释。附件总说明n=7与正文/图注特定对照n=14的差异保留。没有作者盆ID或逐行单位声明；行→盆、同株器官配对是原文设计与完整成员共同支持的AI解释。作者实际模型逐组n继续null。未报告分配序列/盲法，根回收损失未知，单温室/土源/时刻限制外推；作者回复不是采用前提。

效应计算前固定全部实际处理、三结局分开、ROM主资格/MD尺度敏感性；旧原始描述已见，不声称结果盲法预注册。49组×3结局=147条汇总均值/SD与旧描述绝对差<1e-12；未新增原始数值。新增147个来源支持的分析n记录、144个ROM主资格比较及144个MD敏感性比较、6个48×48 V（13,824条矩阵元素）。只1个独立实验，R明确single_study_correlated_effects，无跨研究pooled估计。

## 实际测试

- 基线：选定既有Python120通过；实际R27通过，无跳过。R为/usr/local/bin/Rscript，4.6.1；现有项目只读库metafor5.2.1/jsonlite2.0.0，无全局安装。
- 最终代码：23新测试，完整选定160项normal/-S分别通过、无跳过；进程内实际no_site=0/1和7文件前后SHA记录在verified-test-matrix.json，避免只按命令文字认定模式。
- 合成覆盖不同单位名/不等n、同单位sum手算SD、数值相等成员保留、物理行/SHA别名重复、漏行、错组/合并、组件/格式/n冲突、无证据/技术重复、ROM/MD对角/非对角、重hash篡改和移位重放；无论文/n/指标白名单。
- 六条真实原件→analysis CLI和六次R实际运行；独立R从原始成员统计，经metafor escalc(correct=FALSE,vtype=LS)核yi/vi，并经J diag(SD²/n) J′核全部V，最大绝对差<7e-12，全部对称正定。使用未偏差校正的大样本近似，保留小n风险。
- 135文件完整包、324个成品文件真正外移；禁止Python打开原case或将其路径传给后端，重放raw及六个分析包均通过，原件/成品/代码字节不变；移动后原R runner再实际运行一次，无pool。PDF证据重放仍需已安装Poppler，R需外部项目库，不声称跨平台无依赖。
- Excel由host artifact-tool创建；5表、350原始成员/700原词面、147条组别×指标汇总、288效应、3336公式/缓存与1252相对链接保存回读。独立成品审查从原DOCX/分析CSV核全部统计、效应及V，六图和各表预览可读，未知作者模型n留空。未测试原生Excel应用。
- 6920个历史/科学文件和本轮26个原件/首审文件SHA无差异。

## 独立审查与保留失败

原件科学SPEC002、代码SPEC004后不同fresh QUALITY002、成品QUALITY002均无剩余P0/P1/P2。001等首轮报告与RED日志保留：负数CSV误加apostrophe、按字段猜组件schema、分析CSV显示防护丢失及CR拆行均以反例复现后修复；原生JSON/spec/数字不变，显示控制符用可见转义。案例figure ID按原文件g001–g006纠正，旧协议/首轮分析保留；成品“147组”改为49组×3结局，13936个存储单元格仅该文本变化。

另保留root案例标签对应首失败（旧total含说明后缀）及独立R核算提前读取尚未生成的total-MD文件失败；分别修正case标签adapter及等待依赖完成，再成功运行，不当作生产数值错误。并行首轮两模式日志内容相同，保留且用单一driver逐进程记录实际flags复验，未据相同日志猜测模式。

本机证据根：work/lozano-adoption-20261115/evidence。重点：source-statistics-comparison.json、scientific-spec-002.md、code-spec-004.md、code-quality-002.md、independent-R-check.json、verified-test-matrix.json、portable-check-v002.json、delivery-quality-002.md、preservation-check.json。主表SHA256：c9a918fc7de2ba3d2316a134b0db6b4f771ba4feae37e6c8d7ab2b09bb2ba3f8。完整已执行脚本、版本和矩阵位于本机case，不把私有论文加入Git。

## 本地批次

A0 2dcaec0，B1 6249f83，B2 c76bc60。最终文档提交、守卫式本地快进、根目录复验及原生goal终态由本机evidence/local-integration.json据实登记，不预填未来hash。保留分支/工作树/原件，未push。主分析资格效应可供相容研究问题采用；本单篇验证不证明500篇无人监督正式meta已完成。
