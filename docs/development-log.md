# 开发日志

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
