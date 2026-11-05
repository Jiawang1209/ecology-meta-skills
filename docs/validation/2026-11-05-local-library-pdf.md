# L1a：direct PDF 物理读取接入验收

日期：2026-11-05。起点 c3f05f4，完整前驱 f4b04365905b79454e320b96ad3d0dde55d940fb，隔离分支 codex/research-scale。
当前状态：**L1a工程验收通过，Q1/Q2关闭；v006实际门、最终两full005、独立SPEC004与fresh QUALITY005均PASS**。按本批本地提交交付，完整原生goal保持active，L1b/L2尚未实现。

## 交付范围

新增标准库薄适配 pdf-layout-lines@1，复用已安装的Poppler。保存含封面的物理页、布局文本和保留尾空行的行号，原PDF复制入封闭来源图。固定resolver仅解析pdfinfo/pdftotext及当前解释器，实际路径/bytes/hash/presence先核验，再以同一resolved path探测版本和执行；身份变化要求新linked run。

冻结11项文档限额、固定capture整数配置和单job预算预检；版本探测、info、逐页stdout/stderr共同计入文档时间与输出账本。有限终止/回收并确认owned进程组不存在后才可返回普通结果；EPERM或未确认清理抛critical并阻断封存。空页保留partial。没有OCR、表格格子/分组推断、bbox或图片提取；read/complete只表示文本物理范围，不认证科学含义或研究目标搜索完整。

raw→source-bound AI notes→B1→B3保留原文位置、未知统计身份与复核缺口；无typed候选的提取任务仍partial。analysis_ready=false，人类参考及科学H pending。完整合同见[实施计划](../superpowers/plans/2026-11-05-local-library-pdf.md)。

## 最终源码与测试

外置证据根 work/research-scale-20261105/l1a-pdf-implementation-001（E）。它保存开发证据，不是runtime或发布包依赖；早期根文档保存于root-docs-before-final-001。

| 证据 | 最终结果 |
| --- | --- |
| owner-final-freeze-v006.json | SHA83d101409900fef2b83ddda5d1cf7a828e66a1065b0184993471efc934c4acb9，48561B；96 Python/47项runtime资源/8生产入口记录共151项pin实物一致 |
| 当前helper | SHA958bfb3cfa5dd0d15ae309a22cc60707da68155a69e51b158b510e86c3fb6c09，21165B |
| 当前file_readings | SHA110c36e85cac4f8433684945128ea4a1c011c39f21aee7e3b05e97f51dc490d3，33508B |
| 最终full-normal-005 | 750项/570.106s/0skip/OK/exit0；controller wall570.551869417s |
| 最终full-nosite-005 | 750项/512.239s/46可选Pillow skip/0failure/OK/exit0；controller wall512.548814333s |
| 历史v005 full-normal-004/full-nosite-004 | 747/642.746s/0skip与747/572.524s/46skip，均exit0；不代v006 |
| 历史v004 full-normal-003 | 746项，624.002s，0skip，OK/exit0；不代当前v005 |
| 历史v004 full-nosite-003 | 746项，550.525s，46skip，0failure，OK/exit0；不代当前v005 |
| 未变helper专项 | c033-S27/17.064s、c034正常27/18.083s，均0skip/exit0 |
| 当前file_readings专项 | c038-S46/62.235s、c039正常46/60.948s，均0skip/exit0 |
| 当前边界专项 | c040新兼容5+bundle8+B1三项+B3一项，共17-S/28.053s/exit0 |

实际全量命令为 python3 -B -m unittest discover -s tests -p 'test_*.py' -v，以及加-S的同命令。两模式独立临时根并行执行，不将耗时作性能比较；各自109项input before/after/current全等。owner151记录去重也为109路径，但不是同一集合：full额外包括reference-contract/openai.yaml/两fixture；owner额外覆盖search三py与examples生成器，两组并集113。分别核验见root-final-matrix-verification-v006，未因计数相同误写集合全等。46个skip为31个digitization、14个figure-linkage及1个Pillow不可用用例；result.skip_lines额外含汇总footer，不能误计47个skip。实际CommandLineTools Python3.9身份和TMPDIR记录在started.json，未全局安装依赖。

## 实际新PDF、B1/B3及完整包

| 最终路线 | 物理/语义结果 | 封闭图与迁根 |
| --- | --- | --- |
| A005受控PDF | 1481B，3物理页，7/10/1行；打印i/7、Café、SD/n标签及空页九项检查通过；raw partial、job needs_input | first/moved run106文件、collection146文件，全闭包等；当前CLI各1 child通过 |
| B004真实正文+附件 | SOIL正文16页/附件9页，raw read/complete只限文本；附件物理8页5行1118.60的token span为[75,82]，role/unit/n未知、AI未审；job partial/0typed | first/moved run110文件、collection150文件，全闭包等；当前CLI各1 child通过 |
| bundle004 | 52payload/53总文件，包含新helper；整个包移动后再验证A005/B004四图 | 包内受信脚本4 child通过，全部包文件及四图前后相等 |

受控PDF SHA为24d784b8ea7e787da432f30c3f45d5d71d9f0681d259628e779c218e2a533e62。真实pair在新reader实际执行前固定到actual-b-source-manifest.json，依据既有已准关系及正文/附件封面内容；paper_id为local-soil-development，DOI/study_id/download history未知。正文SHAf4991aba214df59df8132afc26591ad46d32f3ca992388e5c2017546c3c96ab2/3306797B；附件SHA69b8b3f49b419f6c970563bd0c1f0e0733839cca3d19d11f1c597da7bcec1f31/768435B。original/E0copy/ownedcopy的SHA、bytes、mtime前后相同。未伪造网络取得史，未从E0 OCR结果反填文本。

只AI抽查选定词面行，正文完整目标语义搜索未做；Table S4的Fungi/Bacteria分组和表头关系进入coverage/questions。没有根据read=true消除结构复核缺口或生成统计角色。受控空页未删除来凑succeeded。

当前实际根actual-a-005、actual-b-004、bundle-actual-004保存runtime-binding、原文notes、source-before/after、first/moved全pins及实际命令/child/Popen。解释器和工具不vendored，迁根不会静默重绑定；不同机器/软件身份需明确处理。Python guard禁止旧源/repo/网络访问，子进程实录-S/-I/current importroot；这是instrumentation，不是通用OS沙箱。

## 前驱与旧产物兼容

Task A在任何生产或入口修改前从固定Git导出91个普通blob，逐项核验；runtime46+collection33+prediction34共113pins/47unique。受信producer实际生成旧unsupported PDF的108文件run、147文件collection和239文件V1后移至保留目录；后续不执行保存实现。V1原外置receipt及完整闭包保存在prechange，root重新核验见prechange-root-verification-v001。

registry保持原695/70/5全部对象及匹配函数，新增113项/18有限pair/1creator，最终808/88/6。当前runtime/collection/prediction为47/34/35，合计116pins/48unique，13指令资源实测匹配。attachment_readers、batch_hostworker、batch_collection、supplement_registry字节不变；evaluator仅_runtime_requirements函数变化，V1 emitter/形状不变。

legacy-replay-004以当前源码验证同一批真正迁根且旧路径不存在的副本：

| 原产物 | 文件 | 当前child |
| --- | ---: | ---: |
| 真实V1 evaluation | 617 | 10 |
| 真实B3 collection | 592 | 10 |
| 原合成V1 | 238 | 2 |
| pre-K0 V1 | 239 | 1 |
| pre-L1 V1 | 239 | 1 |
| pre-L1 unsupported B1 | 108 | 1 |
| pre-L1 unsupported B3 | 147 | 1 |

共26 child通过，原件和外置receipts不变；581 prediction/618 evaluation只保护，不冒称本批单独重放。PDF旧unsupported tuple/原字节语义保留，其他已支持格式没有新增unsupported fallback。加新A/B的4 child及包的4 child，总34 child与182条实际Popen交叉匹配；15份命令stdout实际validated=true。root和独立审查者已重核整个闭包，见root-final-source-and-actual-verification-v006。

## 首失败与修复证据

- root实际脚本首次owner标识不合法，随后guard换行转义SyntaxError，记录于actual-a-001/002及root-harness-draft001；修正后继续验证同一份封存产物，首稿未重造。最终A003/B002按新helper重新创建验证图，旧实际图保留。
- full001普通738通过，no-site版本探测ERROR未记录底层首因。c012/c013/c018有界诊断看到cold脚本在2s仍活、0输出/pipe EAGAIN，sample在dyld；采样可能扰动，不能反推原ERROR具体原因或归因site。未提高生产预算、加retry或把ERROR改skip。
- test方案经独立review后，仅精确owned -v/controller固定bytes做确定性transport并真实计费；info/page/identity/validator不因此mock。短计时及纯账本negative用SimulatedTransport跑生产runner/Budget；真实未mock版本transport和ready父退出/孙持pipe/trigger/armed后的输出fault、process_timeout、实际kill/reap/ESRCH或严格EPERMcritical均保留。缺真实timeout/parent-exited证据的preflight001保留，补强后preflight002通过。
- full002普通745通过，no-site纯账本negative在document_output_limit后killpg(SIGKILL)返回EPERM，正确覆盖成critical。计数断言转可控host边界，没有放宽_cleanup或接受任意错误集合。
- 独立补充发现固定capture六字段接受等值float。c025首测试上下文错误、c026有效六float RED、c027 GREEN均保留；仅validate_execution_binding增加dict/精确keys/严格int/固定值校验。34个独立非法变体全拒绝。helper SHA变化后新A/B、旧route和完整包均重验，未拿旧8pins未变的结论覆盖新候选。
- fresh QUALITY001发现8个自由str未统一保证UTF8可编码，合法JSON孤立surrogate造成不稳定UnicodeEncodeError。仅validator加strict UTF8 guard，不normalize/replace；c031有效RED48fail/0error、c032GREEN，48拒绝/16合法Unicode正例和原162schema负例均通过。QUALITY002独立关闭Q1但保持最终矩阵pending；新A004/B003/route003/bundle003都重新绑定005，旧04实际图保留。
- QUALITY003在owned副本standalone复现新PDF raw页号true、note/coverage页行float仍verified。v006仅file_readings的两个验证函数加newPDF canonical回放与按trusted channel.kind的strict flat正整数匹配；旧格式及同SHA的TXT通道不升级。c036有效32别名RED/0error、c037三新test GREEN；QUALITY004独立端到端关闭Q2，合法int与legacy mixed正例保持。新A005/B004/route004/bundle004均重绑006。

全部冻结001–006、方案与审查首稿、模型/论文原件和失败日志保留。当前受信代码验证历史数据，不执行保存实现。

## 独立审查与后续

最终SPEC004为PASS，12128B/SHAa977f6e9229b69b6748adc48a3a4b9bd87932dacaf26556e5906848a7567736b；fresh QUALITY005为PASS，12221B/SHA9e956250f32567d648758b63e7d875b3095e5e8b1dd8f37de4acf66624d3f580，两者均绑定006和最后实际/两full。SPEC003因修复窗口未签，旧SPEC001 PENDING及SPEC002绑定004的PASS保持。QUALITY001/002记录Q1与关闭、QUALITY003/004记录Q2与关闭；不拿历史PASS替代当前候选。root按本批Git提交及E内receipt记录最后HEAD和tested-source/tree字节对应，不push。

L1b本地ZIP/附件父子链、L2实际typed候选→决定→新版本→导出，以及完整goal的检索导入/筛选、规模队列、入口精简和行为评测继续。H研究者方案/人工参考/实验独立性与科学准确率pending。本批不push、发布、全局安装、改账号/网络配置或删除原始资料。
