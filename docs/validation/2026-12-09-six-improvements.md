# 六项改进实际验收（2026-12-09）

本轮实际开发与运行日期为2026-12-09；用户要求Git author/committer 日期设为2026-12-08 +0800。源码、材料读取及验收时间不因此改写。所有合并仅本地main，无远端写入。

## 1. 评测语义分区

显式 `assessment_scope: extraction_only` 增加独立 assessment，区分来源事实、四类派生身份与采用决定；历史before/after/review及其错误原样保留。只有新 requested-task 诊断不计未请求的 missed_adoption；错误/无据采用、错误组别、身份差异、虚构负例、效应与计数错误仍可见。不把字面标签不一致自动当科学错误，也不自动合并别名。

父流程实际运行：`PYTHONPATH=tests python3 -B -S -m unittest test_scientific_behavior test_blind_validation -q`，80项通过。实现者另完成38项portable、5项盲测指令兼容检查；历史HEAD scorer生成的归档由新代码重放，完整结果及结果字节一致。该检查不代表新材料科学准确率。

实际R基线：显式 `/usr/local/bin/Rscript` 和既有项目 `work/end-to-end-meta-20261109/r-library`，`test_meta_smd_r` 5项通过；没有安装或修改全局R库。

独立SPEC审查发现合法目标ID末尾恰为 `:missed_adoption` 时，后缀过滤会误删不兼容pool错误。新增实际协议回归先失败，再改为只匹配完整生成的target错误身份，80项复测通过。

独立QUALITY复查完整身份修复及历史重放，118项（53科学行为、27盲测、38portable）通过，无阻断问题。

其余阶段的实际结果随实现追加。

## 2. CI必须实际执行集成

`tools/run_required_tests.py` 显式加载所选仓库测试，任何skip、空选择、空模块、零执行、加载错误或失败返回非零，并显示被跳过的测试身份。CI的R作业纳入SMD两套测试；新PDF/OCR作业安装实际Poppler、Tesseract和Pillow。纯标准库/可选依赖矩阵保留。

父流程实际运行 `python3 -B -S tools/run_required_tests.py test_run_required_tests test_pdf_tables`：24项通过、零skip，含真实Tesseract OCR、reader重跑、移位后无工具重放和重新封存的篡改拒绝。显式本地R与项目库运行 `test_meta_smd test_meta_smd_r`：12项通过、零skip。实现者还用缺工具PATH模拟，入口非零并列出OCR skip身份；这是失败守卫验证，不是扫描论文的普遍准确率。GitHub-hosted CI未执行。

补充：第二项合并后在本机按CI专用R作业的完整模块选择执行，202项通过、零skip（117.473秒），包含实际R与输入/设计/图表检查；不能把202项都称为独立实际R模型测试。日志保留在忽略目录 `work/iteration-20261209/evidence/required-r.log`。

## 3. 来源范围与统计身份

新增显式 `summary-table-recipe@2`，保留v1输出/重放。单位、中心/误差身份与三类计数绑定到实际行列及outcome/treatment/time/background范围；不从邻组、邻时间或数字片段借统计身份。有限的mean/SD/SE原文词面及S.E./S.E.M./Standard Error of Mean等明确形式受完整词边界和冲突检查。连续原文摘录不能切掉负号或从meanwhile等词内制造字段。

`design_n`、`sampled_n`、`analysed_n`分别保留count_provenance，n仅别名analysed_n；缺设计/采样计数不会否定已成套的分析统计，但缺分析n仍未知。不乘月份或数据行数，也不认证计数角色或生物独立性。所有analysis_ready/human_reviewed仍false。

最终实现、父流程和独立QUALITY复测50项summary测试通过，含完整填充的v1全包字节与ee5f08d基线一致、v2搬移后无site包重放。SPEC曾发现Day 1标签可从Day 10子串伪造且重封包可通过；先复现失败，再修复所有四维标签的完整来源匹配。

父流程对12月1日两份已暴露DOCX原件（warming16组、drought52组）构建新v2输出：68组中心值/误差与本轮v1投影逐项相同、analysed_n均未知；移动后的package.json重放通过。初次v2真实试跑拒绝作者明确S.E.和Standard Error of Mean形式，保留失败配方并以有限别名修复；一次验收调用误用了manifest.json锚点，改为原生package.json后通过，非产品失败。材料与所有失败/新版本位于 `work/iteration-20261209/context-old-sources/`，原件未改写。

四维范围仍是来源绑定的解释声明；同指标不同单位基准保持独立物理行/列，未自动证明分母或跨格式科学语义。该适配器仍限原生Word汇总表及既有PDF上下文证据，不声称任意扫描表已支持。

QUALITY进一步复现Day 1.5、Control-2等复合标签前缀仍可伪造来源身份。最终v2原生四维标签必须保留整个原单元格，文档上下文/范围匹配区分小数和连字符延续；七类伪标签均拒绝，完整Day 1.5/Control-2仍可重放。最终复查无阻断问题；两份真实源的68组移位包再次重放通过。

## 4. 新材料的源读与重放

三篇新登记材料围绕干旱与土壤微生物量碳，实际获取的是网页工具文本及原始工具响应；命令行HTML/XML下载失败记录保留，未取得原始HTML/PDF。冻存协议后使用隔离上下文的参考、提取者、独立读者并行源读，再由不见参考答案的源读裁决。时间和身份声明不认证隔离，参考未在提取前封存，因此没有套用盲测harness，也不称人工金标准或家族留出泛化。

[完整试跑](../../benchmarks/fresh-statistics-20261209/README.md)及[来源收据](../../benchmarks/fresh-statistics-20261209/source-manifest.json)保留17个输入的精确SHA/字节数。参考92行，E/R/最终各72行（60/4/8）；20个Proportion BC-C百分比目标是范围分歧，仍保留原参考92分母。匹配位置上72个中心值和70个误差值一致，只有12格统计身份明确为mean+SE/SD；不可将142个原始数值全部称为Mean/SD。重复归一化表达和重复时间不增加独立研究/样本数。

独立读者把两处“No replicates”解作n=1，原提取者/参考保留null；源读裁决拒绝该推断，未改写首稿。E到最终没有中心/误差/统计身份/n变化，不宣称复核带来因果提质。其余n的字面一致也不证明分析样本量或生物独立性。

新增只读stdlib重放，逐一验字节和协议/角色/显式物理行列映射，不按数值或行次猜匹配；保留未知参考、缺目标、标签约定和作用域分歧。9个合成工程测试先RED后GREEN；相关118项检查通过、零skip。真实17文件包复制并改名到临时目录，在审计钩子拒绝原目录读入时仍输出28947字节相同结果，前后原包和副本哈希不变。原材料/读数在忽略目录 `work/iteration-20261209/fresh-sources/`，不随Git发布。

验证范围仍是一个明确研究问题、三篇网页文本来源；不同问题、原生PDF/真实扫描表和更大独立家族样本尚待扩展，不能把本轮当成广泛科研准确率或完整综述验收。

## 5. 项目产物的机器来源链

`review_project.status`新增三条只读检查：准备包是否被运行包保留、运行包是否被派生报告保留、准备包是否被报告保留。比较原生manifest精确SHA并重验canonical闭包/锚点，按契约类型分开祖先，拒绝越界和符号链接的保留路径。不按相同ID、数值、文件名或mtime拼接。

`matched`仅证明保留的精确输入/来源包关联；`not_found`表示未发现该精确祖先，可能是尚未采用或替代准备包，不据此宣布项目/科学无效；缺失、失效或不支持的路径为`not_assessed`。适配器/Excel/科学身份仍单列未评估，项目workflow_complete/requested_inference_fulfilled仍null。

实现者92项相关检查、38项portable通过；父流程85项project/lineage/delivery/run检查通过。独立SPEC及QUALITY分别复跑新9项与既有17项项目检查，均通过。覆盖正常原生链、同ID不同字节、相同字节但类型不同的路径名、损坏依赖不抹除其他视图、内部整包迁移、无写入/无子进程和原生仍允许但lineage不支持的../保留路径。

父流程用前轮明确封存的真实 `stage7-real/delivery-real-v003`（外部manifest SHA 28c25dd1b6af50a2043ae0603306b9fdb12fa560efe028764793fcf4c8a75238）创建新的指针，三条来源链均matched。报告包75文件前后SHA相同，初始研究问题仍null，未重跑R或修改旧源。实际结果在 `work/iteration-20261209/project-lineage-real/actual-status.json`。该验证复用已暴露两试验pilot，不增加独立研究数。

## 6. 四入口与历史导航

首页收敛为四个入口、最小启动、材料到交付、支持边界和最新验收。skills导航补充有限SMD、summary v2、PDF候选与项目三条来源链；科学判断需来源及归属记录，授权内AI可自主执行，不新增统一人工批准门槛。v2的n别名和未支持方法明确限定，不改变旧v1。

整理前README在 `docs/history/README-before-2026-12-09.md` 原字节归档，与5446777:README.md一致：32319字节，SHA256 243751a488e5e82221bcda9c2a0d0ad3db82e67ef5604379f20454769b86f60b。历史相对路径仍按根目录解释，未改写历史语句。

当前三份文档119个本地链接、6个锚点通过；12项导航与38项便携包测试（共50项）通过。临时完整包178文件，29份skills Markdown的183链接检查通过，仅沿用既有1项历史计划链接省略；skills导航28链接均可用。未修改SKILL、运行时或打包库存。独立SPEC与最终QUALITY均通过；最终QUALITY另独立执行50项新功能聚焦检查，零skip，无重要集成问题。

## 全量回归发现与CI补充修复

第一次在5446777功能代码上执行全仓 `python3 -B -S -m unittest discover -s tests -q`，2252项、1263.260秒，结果2个失败/12个错误/90个skip，原始日志保留为 `work/iteration-20261209/evidence/full-no-site-initial.log`。逐项追溯均因-S隐藏Pillow：共享图形fixture的10个调用者没有依赖检查；两项图像语义正例及一个包含两格式的解码负例也缺可选检查。不是将所有错误归为未知。

对026c30e原始代码导出快照，figure_context18项复现相同的2失败/2错误；受影响生产与测试代码在本轮此前未改变。已有普通Python3.9环境可用Pillow，无安装；不带-S的原三个模块69项全部通过。根因为历史测试的可选依赖边界遗漏，未通过弱化图像读取行为来修复。

CI补充提交ddbe5c0只改两个测试文件：fixture在创建目录前明确SkipTest，三个实际解码用例单独检查Pillow；新增两项始终执行的回归，验证skip传播和两种读者都不能封存未解码图像。相关四模块81项在有Pillow环境全部通过、零skip；无site环境81项通过、23skip（13项受本次修复影响，另10项既有图形类）。必跑入口选同一图像用例在-S返回1并显示skip身份，有Pillow返回0，未隐藏必跑覆盖缺口。独立复查另运行Context19项、图形/双读/项目/发现100项的两种环境，均符合预期。所有日志保留，生产代码未改。

## 最终整仓与集成检查

在已存在Pillow的正常Python环境，显式 `/usr/local/bin/Rscript` 和原项目R库运行 `python3 -B -m unittest discover -s tests -q`：**2252项全部通过、零skip，1333.902秒**。完整日志保留为 `work/iteration-20261209/evidence/full-with-pillow.log`。该轮发现开始于5446777功能代码；运行期间补充的ddbe5c0只改测试依赖检查，其新增两项已在上述81项专项/独立复查中单独运行，并不伪计进2252。未再次运行整仓-S，纯标准库的受影响路径由81项有/无Pillow专项覆盖；首次-S失败记录原样保留。

此前202项CI专用R选择（含实际R与纯Python）、24项必跑PDF/OCR/入口、真实Word68组重放、新材料17文件重放及原报告75文件来源链检查分别保留，不与2252累加为独立测试总数。工程全绿不认证未见材料准确率、扫描表普适能力、人工金标准、检索充分性或正式综述结论。远程GitHub CI、Windows/网络文件系统、原生Excel和更大独立来源验证仍未执行。

六项按独立分支推进并本地fast-forward，另有一项CI测试环境补充修复；本轮共七个新提交。所有新提交的Git author/committer日期按要求设为2026-12-08 +0800，实际材料与验证日期为2026-12-09。无push、远程发布、全局依赖安装或配置替换；旧原件、首稿、参考、失败及历史包保留。
