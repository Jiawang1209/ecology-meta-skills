# 有条件采用规则与P02验证（2026-11-09）

用户批准[设计](../superpowers/specs/2026-11-09-conditional-adoption-design.md)及[分批计划](../superpowers/plans/2026-11-09-conditional-adoption.md)。父002ddd8，B0=c62df0a、B1=121c36f。B1规则/兼容/行为和B2主表验收完成；本地整合状态见本机evidence/local-integration.json回执。

## B1 改动与边界

入口短规则及现有source-yield/target-table指南区分来源重复声明、设计/采样/生物分析n和研究者条件采用n。作者回复仅作补充证据；有依据时控制器可单独作采用判断。同一主工作簿中另列实际组/指标/时点/队列、执行者/版本、来源依据、同单位/同队列假设、风险和用途。默认敏感性；统一协议、依赖处理及敏感性检查满足时可条件主分析。

V1/raw/strict target的未知生物n仍未知，不自动SE或接受标记；明确技术重复不得变成生物重复，原文明报生物n正常提取。没有新增schema、解析器、统计模块或CLI。只有入口一个受信指令变化，已有按需指南本已属于完整发布包。

有限兼容保留父002ddd8的58份Git原字节及57/41/42清单；43旧authority和598旧pairs不变，精确新增50 pairs与1 creator。新7测试先5FAIL/2PASS（缺前版本支持），最小实现后正常/-S各7通过。不执行保存的历史代码；三个历史测试只维护追加CURRENT定义计数和前版本锚。

## 行为基线与更新结果

[三固定合成情景](../../benchmarks/source-yield/conditional-adoption-cases.json)使用不同fresh上下文，先封存再比较；新读者不收旧答案或rubric。

|情景|旧skill首答|更新skill首答|
|---|---|---|
|来源Repeat3但生物单位未全明|来源n空、描述用途；无单独采用n|来源n仍空；另列条件采用n3、同单位/队列假设与风险、默认敏感性|
|明确单混样的技术三重复|拒绝技术3当生物n3|仍拒绝，保留技术SD与来源事实|
|明确生物n3及地块间SD|正常作者Mean/SD/n|正常提取，不强加条件采用|

旧首答已经不要求作者回复，不能虚报为本次实际观察到的修复。新增的是可执行的分析采用分支。三小情景不代表真实取数准确率或大规模评测。

## 检查记录

- 控制器当前raw45、target25、bundle19、新兼容7，共96项，正常与-S各通过，约36秒/次。
- 实现者完整兼容正常/-S各151项：149通过，2个未改的旧ZIP断言失败。控制器在尚未整合的原根002ddd8重现同两失败：一项期望当前55文件但父已57，另一项要求函数AST等于更早版本但父已变化。未放宽/删除，不声称全仓或全兼容绿。
- 独立SPEC通过；fresh QUALITY独跑新7、维护历史21、bundle19，逐11,466种身份组合验证仅接受旧598＋新50，另测路径/完整profile反例。无P0/P1/P2。
- skill-creator quick_validate通过。首次bundled Python缺PyYAML，改用已有PyYAML6的本机python3重跑成功；产品未增加依赖。

本机证据在work/conditional-adoption-20261109：baseline/green首封、evidence/rules-owner、b1-spec-review.md、b1-quality-review.md、root-selected-normal/nosite.log及原根两旧失败日志。未实测原生Excel，未运行远程CI。

## B2 当前真实复验

两名新source-only读者只收同一8原件和更新skill快照，不看旧表/旧评估。14土壤组/42格成员与原串一致；独立Decimal重算与既有raw-v002相对差小于1e-60。这是计算复核，不代表科学精度。来源Repeat3、design4、未知生物n分开；推断9月20不作已报告日期。

控制器另记14项条件采用n3，默认敏感性，酶层级不提升。没有新增测定、作者Mean/SD/n或新计算统计。新表保留86列/172表头、20Mean/20SD及40来源空n，同一第一页另列14行采用依据/假设/风险和来源。

## B2 成品与实际增量

最终本机主表为`work/conditional-adoption-20261109/outputs/p02-conditional-adoption-v002/P02_有条件采用_研究主表_v002.xlsx`，49,707B，SHA256 `1c64d8fad032b7d8816c82f078360c4dd5ed209b3da174996194f202cfccc261`。仍为研究主表、简明增量与缺项、原值与来源三页。原86列/172表头/两组数值保留，第一表A17:Q33新增14项采用区，来源Repeat3、未知生物n及采用n3分列。完整40个Decimal字符串、186原串和100个旧来源/证据文件保全。

本轮增量是14个有边界的分析采用判断。新增测定、作者n、作者Mean/SD及原始行均值/SD均0。三行是不同母地块子区样本的假设、4→3原因未报、配对与干鲜基准未知均直接显示；默认敏感性。没有自动SE、效应量、人工或分析就绪标记提升；NAG/LAP/AP没有采用n3。

宿主artifact-tool单builder、一次create mark生成；保存文件fresh回读，原来源矩阵与原值页值/类型不变。宿主作者API未提供的原生超链接通过OOXML数据保留，仅处理hyperlink/relationship块，不声称sheetData字节级前后相同。294旧链接＋29新链接=323（282相对外部、41页内）全部可解析。另有128文件逐字节核验的完整ZIP；移动需保留目录布局。

独立SPEC初103项通过；fresh QUALITY发现1项P2：N+P处理资格和浓度可比性只在采用记录，未显示于主表采用点。补B11对比身份及N20:N33条件，不改原矩阵、n或Mean/SD；独立SPEC复核108/108、QUALITY复核通过，无剩余P0/P1/P2。旧报告和最终报告分别保留。原生Excel未运行；原值页PNG纯数字长文本仍有显示位数限制，文件内完整词面已验证。

完整128文件复制后真实移到仓库外，使用当前113payload完整工具包、Python -S和无repo PYTHONPATH运行raw-v002：20组/3来源；323链接、21份新首封产物与14采用记录重核，原/移动副本字节集合不变。初次和P2修正后的移动证据分别保留，临时目录由上下文清理。

控制器构建前置断言曾拒绝项目DOC/来源DC键差异及错误假定模板指标列连续；按原文保留DC→DOC身份说明、按实际Mean_<指标>表头绑定后通过。这是展示控制器修正，不是新解析能力，未改原件/首封/数值。科学比较最大相对数值差约2.26e-76，仅反映高精度重算一致。

本机证据：p02-reader-comparison.json、workbook-spec/review-p2-corrected.md、workbook-quality-p2-recheck.md、moved-delivery-check.json、archive-check.json及完整读稿。本轮323个科学原件/旧表/首封均受保护；源码最终保全和本地根复验见整合回执。不宣称未见论文、大批次准确率或远程CI通过，不push。

## B3 本地整合

原根HEAD确认仍为002ddd8且干净后，已ff-only整合B0–B2。根目录raw45/bundle19/新兼容7共71项通过（约31秒）；Python -S真实raw20组/3来源验证通过。最终提交及严格源码白名单、608跟踪文件/323科学文件和输出字节保全以本机evidence/local-integration.json实际回执为准。工作树、旧首封和旧主表保留，原生goal在收尾完成后关闭。
