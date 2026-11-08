# 有条件采用规则与P02验证（2026-11-09）

用户批准[设计](../superpowers/specs/2026-11-09-conditional-adoption-design.md)及[分批计划](../superpowers/plans/2026-11-09-conditional-adoption.md)。父002ddd8，B0=c62df0a。B1规则/兼容/行为审查完成，B2主表正在验收；最终交付与整合以本文后续记录和本机回执为准。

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

控制器另记14项条件采用n3，默认敏感性，酶层级不提升。没有新增测定、作者Mean/SD/n或新计算统计。新表保留86列/172表头、20Mean/20SD及40来源空n，同一第一页另列14行采用依据/假设/风险和来源。成品审查尚未完成。
