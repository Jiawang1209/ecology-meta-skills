# L1b A+B1工程验收：本地ZIP与选定非PDF成员

本批**A+B1工程验收通过，L1b整体尚未完成**。L1a已提交`e5ad4e8`；本批只增加本地ZIP来源链和显式非PDF成员读取，PDF成员B2仍为完成L1b的必做后续检查点。L2、检索、千篇调度、入口/行为评测和科学H继续待完成。本批按下述主题本地交付，实际提交/树/主工作区状态由提交后的外置回执记录；不生成自指的提交哈希。

[计划](../superpowers/plans/2026-11-05-local-library-archive.md)由外置draft004和独立review004 READY提升。所有外置记录位于`work/research-scale-20261105/l1b-archive-implementation-001/`，原稿、失败和旧报告保留；不push、发布、全局安装或改网络/账号配置。

## 已有证据

| 项目 | 实际结果 | 范围 |
| --- | --- | --- |
| 修改前捕获A0 | 固定e5ad的94 Git blob；47/34/35规范化pins，116项/48唯一SHA；unsupported ZIP run110、collection150及V1报告243文件 | 原件/完整闭包/外置receipt和20项新增兼容组合由独立review004核验；不执行保存包内的软件 |
| 新helper初步测试 | 5项缺模块RED，首轮5项GREEN，扩展12项-S通过 | 有界目录、嵌套/重复出现、Office内部预算、原子输出和迁根；不是完整测试集 |
| 中间专项矩阵001 | helper12、bridge5、bundle8、旧PDF兼容5，均-S通过；10份输入源码/测试前后相同 | 位于预审修复之前，不能作为修复后的最终矩阵 |
| helper独立预审 | review001发现R1/R2；有效回归RED后修复，review002关闭 | 该预审快照helper SHA`6c3473babd19218a3ac653c57e621e66a40e38111f44d550fb9be232ba831aed`，15项-S及独立合成复现通过；仅限两问题闭环 |
| 真实清点A001 | 569957B真实DOCX-ZIP，2公开节点、40检查文件项/3559537字节；整体真迁根校验通过 | 首producer为修复前helper；新helper对这一清点包的最终重放仍须登记。文件内容未作科学解析 |
| 真实选定读取B001 | 当前修复后helper；DOCX103物理通道；一个词面note `1.5` 来源绑定与字符span通过 | 根partial/extraction needs_input；0typed/0canonical/human=false/analysis=false |
| B001中间CLI迁根 | run108文件、collection149文件；自有复制后移去旧路径，各1当时current child重放通过，完整pins未变 | 中间证据保留，未增加whole profile别名；最终实际图与bundle采用B002 |
| 后续准备审查002 | XML非法UTF8误报修复及混合格式B3白名单/queue/迁根指针闭环；独立3项-S及4个XML探针通过 | 保留001问题与测试fixture首失败；不是最终SPEC |
| 最终源码冻结001 | helper SHA`48b4667534e3bd44fc1fe4d21ed9acf88f39bf32cae0daa5b7e03df1ea0b3752`；完整测试输入112；current runtime/collection/prediction48/35/36=119项/49唯一SHA | 13指令与32受保护Python来源对应既定范围；冻结后未改源码/测试/指令 |
| 最终实际B002 | 使用冻结源码重新生成真实DOCX-ZIP图，仍103通道/词面1.5/partial及needs_input；108/149文件真迁根、2当前child通过 | B001为中间版，未登记中间whole profile别名；最终证据只取B002 |
| 最终whole bundle001 | 54完整文件/53 payload；搬走整个bundle后，在W/原件/旧路径/网络不可用时校验清点A及B002的run/collection | A清点4文件0child，run108/collection149各1child；全bundle和产物pins不变，非OS沙箱 |
| 最终历史重放001 | 14条实际历史路线、33当前验证child及74次独立记录的native PDF进程；16原图/61外置receipt文件保持 | 7旧路线、4已验收L1a PDF路线、3本批前驱ZIP/V1；不执行保存包内软件 |
| 最终普通全量001 | 775项/595.977s/0skip/exit0 | 112输入before/after/current均等于freeze001 |
| 最终无site全量001 | 775项/533.612s/46可选Pillow skip/exit0 | 112输入before/after/current均等于freeze001；46为测试skip行，不把footer重复算入 |
| 最终独立SPEC001 | PASS，16335B，SHA`34c78774e2609789420cec6687d230abe2a3f417bba7831f870bf1bd64521b76` | 冻结112、19实际guarded CLI/37 child、完整权限及全量结果核验；只限A+B1工程 |
| 最终fresh QUALITY001 | PASS，12831B，SHA`207592a05d923666450f42fa873082f0c91a714d5942d61bd4e32f263cc3e514`，26/26独立对抗探针 | 再核112/13指令/32保护源/整bundle及运行图/全量日志；无产品阻断。probe与静态审计的首harness失败保留后修正，不改W |

普通/no-site两组使用各自TMPDIR并行运行，不作性能对照。最终14历史+2实际B002+3bundle调用共19个guarded CLI/37验证child；native PDF进程和API生产阶段进程分开记录，不重复当作验证child。完整测试、实物迁根和静态skill quick_validate只证明各自工程范围，未产生人工科学参考或准确率。

前驱V1外置receipt为SHA`797f21f92c8bac8c0a9a763f950696c9c5000a6473a7d8e4a6c14669426bab00`、115333B。新登记保留旧808历史pin/88组合/6创建者，增加前驱116pin、20精确组合和1 whole creator，成为924/108/7；未改matcher函数或启用任意历史代码。

真实根ZIP SHA`b3732ee7a3b57e088c74e701e8f76f9ea1d0ea808db2bc8fc27a4cc0e35e0937`，选定`Data_Sheet_1.docx` SHA`372996c59fc7f89610b77eee3947f13736dcbc1ca49467ad82b0a2770c828b16`/578099B。使用本地提供来源，不伪造新下载、HTTP或研究身份；paper ID是controller显式本地关联，study、统计角色、单位和n仍未知。

实际DOCX只覆盖word/document.xml的直接段落/表格；脚注、尾注、OLE对象、部分绘图和替代内容未读，均保留警告。AI只抽查一个词面通道，未宣称完整目标搜索、目标缺失或论文完整性。原ZIP和自有副本SHA/bytes/mtime前后一致。主运行的needs_input是保留这些缺口的实际结果，不能改标成成功取数。

## 保留的失败与当前限制

源码子代理两次服务502/DNS/EOF终止，root核对残留后接手；无网络/客户端配置修改。测试首稿和takeover记录在`root-source-takeover-001/`。harness初次误用了repository路径/Git字段来计算artifact清单SHA，在producer执行前断言失败，修正规范化后成功，见`capture-attempt001/`。新增测试位置错误和bundle旧数量断言失败分别保留，不隐去为始终绿色。

R1合成ZIP在合法comment中加入另一组目录与未对齐EOF的伪EOCD：原预扫描与ZipFile选取不同结束记录。当前在任何ZipFile构造前拒绝歧义结束标记；原始样本和构造器记录保留。R2已知完整metadata超限仍会先调用leaf reader：现在先检查全量已知metadata/选定wrapper的下界，再检查真实最终输出；最短成功状态避免误拒恰好达到预算的完整读取。metadata=1时清空root error仍只适用full-raw上限，不放宽冻结预算。

helper预审002关闭不替代最终完整矩阵；后续XML边界和混合TXT/CSV/XLSX/DOCX、未选中及partial gap测试已加入冻结775项。B3明确白名单、queue字段、artifact_metadata排除原始物理文本及迁根后的JSON指针均有测试。所选PDF仍在本检查点前置拒绝，B2要以A+B1真实提交为前驱重新绑定和捕获；不可跳过B2便勾完L1b。

## 本检查点结果与后续门

- [x] 补齐本检查点边界测试与各支持格式/B3精确白名单，冻结源码与两份指令。
- [x] 当前版本重放A清点、真实B、完整可移动发布包及所需历史路线，原件/首稿/receipts不变。
- [x] 最终普通全量及无site全量，记录实际tests/skips/exit/耗时和输入前后pins。
- [x] 独立SPEC，随后fresh QUALITY；所有已发现阻断修复并复核。
- root只同步已审查的六份状态/计划/日志文档，112份测试/运行输入与两指令不变；按唯一18文件allowlist检查暂存并以`feat: preserve local archive lineage and selected document readings`本地提交，提交后核对Git树/状态并快进主工作区，外置收据保留，不push。该Git动作由实际收据证明，避免为状态再造递归commit。
- [ ] B2显式选定PDF成员与真实PDF合成包装试跑，独立验收/本地提交后才完成L1b。
