# A01/A02 原始取数增强实测

2026-11-07。用户授权有限增强、分批测试/本地提交及原文重跑。起点58c8085，分支codex/source-yield-a01-a02。**有限工程验收完成：最终1186项普通测试全部通过，1021.631秒/实际exit0，无skip；数值来源复核及两篇不可变勘误版均通过。** 本地集成以文末外置收据为实际依据，人工科学确认仍pending。

## 实际新增了什么

每组指处理×时间×指标，不是独立论文、样地或效应量。原作者统计、图估读、原始单元格和研究者派生统计分开存储。

| 项目 | 旧封存稿 | 本次原文/附件重跑 | 含义 |
|---|---:|---:|---|
| A01作者直接mean/SE组 | 12 | 12 | 原值保留，未用派生值覆盖 |
| A01 MBC图均值估读 | 6 | 6 | 独立重取；两个遮挡下端仍null |
| A01目标原始数值侧表 | 0 | 144 cells | 六指标×六条件×四原始行；不是144独立实验 |
| A01目标派生mean/sampleSD | 0 | 36组 | SOC/TN/MBC/BG/NAG/LAP；SE与原始行analysed_n均null |
| A01有数值的独有目标组合 | 18 | 36组 | **真正新增18组BG/NAG/LAP**；另18组与作者/图数据重叠 |
| A01相关PHOS | 0 | 24 cells / 6组 | 不能改名为酸性磷酸酶，不计目标增量 |
| A02作者直接mean/SE组 | 4 | 4 | 正文SOC值保留 |
| A02作为mean交付的图估值 | 6 | 0 | 旧六个mean标签撤回；SE明示不等于中心mean明示 |
| A02 DOC可视附件恢复 | 0 | 4份 / 5派生页 | 恢复正文、表格、三幅WMF/EMF缓存图 |
| A02新增附件目标数值 | 0 | 0组 | 可见F/P、PLFA、PCA、RDA均不冒充目标均值 |
| A02请求覆盖 | 34 | 48行 | 补早期实际C/N范围的缺失记录，不是新增测定 |

A01 DOI10.1371/journal.pone.0223026；A02 DOI10.1371/journal.pone.0061188。A01全部7份、A02全部5份所供原件hash固定。正文/可见补充内容已查，不宣称所有隐藏对象或未提供材料都已解析。

## 能力与边界

- `research_pipeline.raw_summaries`：按原始sheet/cell/表头/每行处理与时间绑定精确数字词；描述性mean/sampleSD，假设明确时才可单列conditional SE。原始行数不是独立样地n，analysed_n始终null；公式/cache/date/scaled格式不提升为原始值。A01同值MBC副本24cells排除，跨季地块配对仍未知。
- `research_pipeline.legacy_assets`：已安装soffice的隔离临时profile转换；来源/工具/版本/命令/派生字节留痕，WMF/EMF由实际签名识别。当前pdfinfo验证派生PDF及重放；不执行保存的历史converter。缺依赖/损坏转换明确失败，保留来源/日志。静态DOCX路线stdlib；未全局安装软件或改正常Office profile。
- 新能力从完整仓库或完整93payload pins/94文件包运行，入口见[指南](../../research_pipeline/source-yield-workflow.md)。原提取skill56文件/41Python与历史运行时不变，单独复制旧skill子目录不包含新host模块。

## 新上下文和来源复核

两个worker只获各自原件、target和冻结bundle，不读旧稿、基准Excel、controller基线、材料审计或预制recipe；各自封存后才比较。A01首稿110文件seal7afead8158c57974dee30d9657b4d02d7f1f4380bc8a6a73f7bcf44b34aa2edf；A02首稿179文件seal2dd04c6194f6ab0bc07f9ccb12ed19665a85416f7bda6dddd65f62ba0480596d。

独立AI复核重新从A01原XLSX XML分组/计算：42/42组mean/sampleSD、168成员、24重复MBC及所有物理绑定一致；12对作者SOC/TN mean/SE与图形检查未发现数值错误。A02独立查看原文及全部五页可视附件，确认四对SOC值、SOM分母和真实六个处理×时间范围。未发现Figure2明示mean的局部或全局定义，故不借Table2/Figure4或SE定义补mean。六个中心不是实验0值，尚待研究者决定是否允许推定。

复核发现的材料表达问题另建勘误版，首稿不回写：A01补123个canonical字段引用及42组raw单位旁表、修正审计文字计数；A02把38行×8字段的笼统not_accessible改成明确“已读范围未找到”，OLE内部未知仍为独立包级issue，另补32个sampled_n及32个去凋落物证据绑定。这些是重复上下文中的字段改动数量，不是165/368个独立科学错误。数值、指标、单位、n值和图像不改。两篇勘误版各经独立有限终审PASS。

A01勘误版82文件seal cde38e986ad22966236d62ab4b61dd44ab1188dc164ee29a18469b06d5766f58；A02勘误版49文件seal46b53aa6d96d46247a9fcb2fa5d031b69b2263727d28e1ddac6fd15e1d0ecebd。最终逐篇阅读入口为corrected-runs/A01-v002及A02-v002/handoff.md，source-reviews各自final-correction-review.md为独立结论。

## 尚需实际研究者判断

1. A01四原始行是否对应四独立样地，块/地块ID与跨季配对缺失；派生SD不能不加判断就作为分析输入。
2. A01正文两个Control SOC均值与原始汇总的末位差异保留，未选择来源；作者SE与派生sampleSD不同统计身份，不直接比作同一种误差。最终干/鲜重分母仍未建立。
3. Generic PHOS不自动等于酸性磷酸酶；DON未在实际已读内容找到。未知不是0。
4. A02六MBC图中心身份、SOM分母的纳入适用性和重复时间依赖；未解析S2内嵌OLE，不等于整幅缓存图未读，也不证明所有缺失目标都在OLE里。

所有AI source_checked与实际人工确认分开；human_reviewed/analysis_ready均false。没有人工金标准准确率、人工工时减少、效应量/综合分析或千篇科学能力声明。

## 工程验证和记录

Y1：28normal/28no-site、原XLSX16通过，独立SPEC/QUALITY通过。Y2最终：20normal/20no-site、四真实DOC恢复/移动重放、最终SPEC/QUALITY通过。Y3：14完整包及12入口通过，skill检查通过；v003只增加缺失范围说明，14包回归18.707秒通过，全部Python与v002相同。

保留初始失败：伪PDF/非法DOCX XML/缺失成功版本记录，以及损坏DEFLATE异常未留失败包；分别通过RED→GREEN修正。首次全量在独立质量发现最后问题后主动SIGINT，实际exit130，日志保留不计验收。最终冻结145Python正常模式1186tests/1021.631s/OK/实际exit0/0skip；不是旧1137结果。未运行本轮无site全量或远端CI。最终v003包93载荷pins/94文件，manifest SHA8dcb0deb7cdbd6dee5f00e61e03c4b57337cf78e77c99aaf747eed6f31a43bb1；相对v002只补缺失范围说明，全部Python相同，14包测试另回归通过。

最终完整性：249保护原件/旧产物、56旧skill文件、145受测Python、93包载荷、四版420封存文件及55来源复核文件hash/bytes核验通过。两篇勘误中852/880个观测field.value分别逐项与首稿相同；旧稿16对作者mean/SE数值集合与本次一致。初次终验脚本误把buffered stdout排在OK之后当作无footer，已按实际完整日志中Ran/OK行及exit0修正读取方式；未改受测产品代码，未把该脚本错误算产品失败。

真实Excel含4页：12行增量、42组派生、28行作者/图及168原始cell。逐项核验420个typed numeric cells、330个空数据cell和168原始精确数字词；所有人类答案为空。Artifact Tool导出、错误扫描和全部页/新酶/未知图/填写列实际渲染查看通过，未声称在本机Excel App交互测试；高精度JSON/CSV和完整脚本保留。Excel SHA2024a6b7c3eea71f9d62be060ae54f815bda4c6d9b3a5d79a8fdb55e2c4af138。

私有实物及可复用脚本在`work/a01-a02-yield-20261107/`：`fresh-runs/`、`source-reviews/`、`corrected-runs/`、`delivery/`、`outputs/`和`evidence/`。原件/科学数值不进Git；已提交Y0计划3da48be、Y1 e844c3c、Y2 6771cfa、Y3 9910504，最终验收文档另批提交。实际本地快进/根目录smoke结果见`evidence/local-integration.json`；集成前后受测Python相同。仅本地提交，不push，不删除历史工作树。此前暂停的千篇调度/OCR/统计综合不自动继续。
