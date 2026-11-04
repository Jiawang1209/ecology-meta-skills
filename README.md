# ecology-meta-skills

面向生态学 meta 分析的 Agent Skills：根据研究目标解析论文，逐步支持正文、表格、图表和补充材料的数据提取，保留可回查的证据。

GitHub Description：

> Agent skills for ecological meta-analysis: research-guided paper parsing, traceable data extraction from text, tables, figures, and supplementary materials.

以上简介描述建设方向，当前能力以此表为准：

| 阶段 | 内容 | 状态 |
|---|---|---|
| V1.1 | 正文/可读表格提取、三层样本量、字段证据、逐页引文核验与复核记录 | 在V1基础上补强；真实试测与限制见验证记录 |
| V2.1 | 线性图裁切、读者取点、坐标换算、QA；逐侧可见性判定及CI百分数核对 | 已修复并用新模拟图复测；估计值与作者报告值分开 |
| V2.2 | 显式关联研究/处理/时点/分层，复制来源的统一复核包 | 已实现；5篇真实论文流程验证，数值金标准及未决项见验收 |
| V3.0 | 公开附件发现、下载登记及复核包接入；仓库入口分开保留 | 已实现并跑通5篇；档案包只核验目录，内容未解析 |
| V3.1 | 有界归档来源链、DOCX/PDF定位读取、独立候选与显式核对 | 已实现；196项测试、五篇迁移重建及使用性试跑，统计语义仍需复核 |
| V3.2 | 不可变复核决定、新数据版本及字段导出 | 工程已实现；两篇真实流程、人工/独立数值门槛待完成 |
| V3.3 | 有界CSV/TSV、受限XLSX、实际格候选及严格父来源链 | 工程已实现；真实格式与迁移通过，科学角色/人工门槛另列 |
| 后续 | 效应量换算及统计综合 | 未实现 |

## 使用首版 skill

入口：[skills/ecology-meta-extraction/SKILL.md](skills/ecology-meta-extraction/SKILL.md)。
整个 ecology-meta-extraction 目录可放到支持 SKILL.md 的 agent 环境中；具体自动发现目录
以所用客户端为准。也可以直接让 agent 阅读仓库内的入口及其引用文件。
本仓库不会自动安装全局 skill、下载模型或修改 agent 配置。

示例请求：

```text
请阅读 skills/ecology-meta-extraction/SKILL.md，按这个 skill 提取我提供的论文。
研究问题：氮添加对草地土壤微生物量碳的影响是什么？
目标指标：微生物量碳。限定野外操纵实验，排除室内培养和盆栽。
请保留原报告均值、SD/SE、实际样本量与实验单位，不做统计量换算。
每个字段给出来源位置和原文证据；缺失的图表、附件和不明信息单独列出。
将工作文件存入 work/nitrogen-review/。
```

V1 依赖 agent 所在环境实际可用的 PDF/文本/表格阅读能力。
内置 CLI 只管理、校验、导出提取记录，不是 PDF 解析器，也不是自动 meta 分析引擎。
如果全文不可读，必须说明读到的范围。

V2图像工具另提供PDF页面渲染/图片裁切与线性取点换算，依赖可选Pillow、Poppler；取点由AI或研究者阅读图像完成，
当前不提供全自动图形识别。用法及范围见[图表取数指南](skills/ecology-meta-extraction/references/figure-digitization.md)。

新图像记录使用1.1：每侧保留可见性判定，遮挡/不确定端点为空；CI水平采用percent（90%写90）。
旧1.0仍可读取并提示未记录的可见性；新检查不会自动判断遮挡，也不会自动修正旧错误值。

可直接试跑已完成取点的[已知值测试图](examples/linear-figure/chart.png)：

```bash
python3 skills/ecology-meta-extraction/scripts/digitize.py convert \
  examples/linear-figure/digitization.json --out work/figure-demo
```

输出数字化估计CSV、校准/取点JSON和叠加检查PNG。该配置来自独立读图试跑，测试图明确为非真实研究。
图像工具需要Pillow；它不改变原有V1记录，也不自动将几何误差长度写成单个SD/SE。

## 正文与图形的统一复核包

按[关联指南](skills/ecology-meta-extraction/references/review-bundle.md)创建显式清单，确认研究、比较、时点、组别、指标、单位及土层/温度，
再构建包含正文值、独立图形估计、源文件、字段/链接证据和QA的可移动包。没有自动按组名连接，也不会覆盖正文统计量。

可重放已填写的[模拟关联示例](examples/review-bundle/linkage.json)：

```bash
python3 skills/ecology-meta-extraction/scripts/review_bundle.py build \
  examples/review-bundle/linkage.json --out work/review-demo
```

先查看生成的review.md，再核对reported/与figures/。包始终analysis_ready=false；未知值、阻断问题和未关联组保持可见。
省略图形的正文包不依赖Pillow；带图包需要现有图像工具依赖。完整真实论文包默认保留在work/，不自动提交。

## 公开附件登记

按[附件指南](skills/ecology-meta-extraction/references/supplements.md)准备原论文、DOI及实际JATS/HTML/文本来源，
运行supplements.py discover/fetch/validate。发现来源、访问失败、仓库入口与真实文件分别登记，拒绝把HTTP200验证码页当作附件。
可显式使用有主来源文档和PMCID依据的Europe PMC补充材料档案包接口，不猜出版方文件地址。

review_bundle.py add-supplements将登记表绑定到明确的正文来源/研究，再build生成含证据和文件的可移动包。
V3.0登记快照保持unparsed，不会写入mean/sd/se/n，也不会自动解决已有科学问题。ZIP目录名匹配不等于成员内容解析。
本次5篇的直接PMC文件链接返回验证页，实际取得的是5个Europe PMC档案包；详见V3.0验收。

## 附件实际读取与候选

按[V3.1指南](skills/ecology-meta-extraction/references/supplement-contents.md)，从已校验的retrieval登记建立新目录：

```bash
python3 skills/ecology-meta-extraction/scripts/supplement_contents.py inventory \
  work/supplement-retrieval/supplements.json --out work/contents
python3 skills/ecology-meta-extraction/scripts/supplement_contents.py read \
  work/contents/contents.json --out work/readings
python3 skills/ecology-meta-extraction/scripts/supplement_candidates.py init \
  work/readings/readings.json --out work/candidates
```

ZIP按源字节重放并保留父子链；DOCX保留物理表/行/格，PDF保留物理页和布局行。PDF需已有Poppler，
DOCX用标准库；原子防覆盖发布支持macOS/Linux。图片、复杂Word结构和其他格式保留未读范围，不自动OCR或猜数据。
读者据原文填写候选、精确证据/数字片段及显式映射，再validate/compare；init成功只说明空草稿已生成。
不明中心数和±保留原样，不能自动变mean/SE；跨行数字须明确视觉拼接。候选独立于旧观测，
add-candidates将其接入已有论文/研究附件绑定，build生成可移动复核包和派生对照，仍analysis_ready=false。

当前五篇的内容清单已确认是3份DOCX和2份PDF（其中一篇嵌套ZIP）。附件目标数字不是每篇都有；
S5六组Shannon中心数/±的统计身份仍未定，S3十二条mean±SE不属于旧Shannon目标。人工科学复核仍未完成。

## 数据工具快速试用

Python 3.9+，仅使用标准库，无需安装额外 Python 包。

```bash
python3 skills/ecology-meta-extraction/scripts/extraction.py init work/demo/extraction.json \
  --question '氮添加对土壤微生物量碳有什么影响？'
python3 skills/ecology-meta-extraction/scripts/extraction.py register-source \
  work/demo/extraction.json tests/fixtures/synthetic-paper.txt --id S1 --access full_text
```

随后由 agent 按[数据契约](skills/ecology-meta-extraction/references/data-contract.md)填写
protocol、studies、observations、issues，再运行：

```bash
python3 skills/ecology-meta-extraction/scripts/extraction.py validate work/demo/extraction.json --check-files
python3 skills/ecology-meta-extraction/scripts/extraction.py audit-evidence work/demo/extraction.json --out work/demo/audit
python3 skills/ecology-meta-extraction/scripts/extraction.py export work/demo/extraction.json --out work/demo/export
```

已经完成的[模拟提取示例](examples/synthetic/extraction.json)及其
[待复核报告](examples/synthetic/export/review.md)可直接查看。
新增[1.1计数分级示例](examples/v11-synthetic/extraction.json)，其中表格明确报告n=3，可用于试跑strict引文核验；原1.0示例保持不变。

init 是空草稿；结构通过并不意味着完成提取。export 拒绝覆盖已有目录。
输出包括 JSON 主记录、观测表 CSV、字段证据 CSV 和待复核报告。
原始来源文件不会被复制进导出目录，移动/分享输出前需同步保留来源并核查路径。
论文、真实提取记录与导出建议放在被 Git 忽略的 work/，不自动提交研究材料。

新记录使用schema 1.1，保留design_n、sampled_n、analysed_n及其计数单位/范围；n只兼容analysed_n。
已有1.0数据仍能校验和导出，不会被自动改写。
audit-evidence输出引文/页码检查报告，PDF依赖可选pdftotext（Poppler）。普通退出0只表示报告已生成，
加--strict则在有未解决引文时返回1。它不证明科学语义正确，也不会自动确认人工复核。
详见[样本量与证据指南](skills/ecology-meta-extraction/references/counts-and-evidence.md)。

## 质量边界

- 报告值、缺失值和未知信息明确区分，不补造 SD、样本量、坐标、附件地址或图中数值。
- 保存论文与独立实验的关系、共享对照、区组/配对、时间点及子样本信息。
- 字段的 source_checked 与实际 human_reviewed 分开，程序不会自动提升复核状态。
- 结构校验、文件哈希与模拟示例无法证明真实文献的语义准确性。
- 开始正式研究前，用约 10–20 篇有代表性的真实论文建立人工标注集，评估字段遗漏、
  数值误差、出处正确性及需复核比例。

## 开发与验证

```bash
python3 -m unittest discover -s tests -v
```

设计和实施计划位于 [docs/superpowers](docs/superpowers)。
当前有限目标与并行规则见[GOAL.md](GOAL.md)，完整阶段见[开发路线](docs/roadmap.md)，逐批测试/审查/提交见[开发日志](docs/development-log.md)。
相关工具选型见 [GitHub 调研记录](docs/related-projects.md)。
首版检查及限制见 [验证记录](docs/validation/2026-11-02-v1.md)。
真实PDF的数值核对、边界和未决问题见 [3篇论文试测](docs/validation/2026-11-02-real-paper-pilot.md)。
样本量分级、逐页引文核验及新版复测见 [V1.1验收](docs/validation/2026-11-02-v1.1.md)。
线性图取数、已知值误差测试及真实Figure 2C试跑见 [V2.0验收](docs/validation/2026-11-02-v2-linear-digitization.md)。
图像变化、遮挡失败、独立读图与本机耗时/内存见 [V2.0性能测试](docs/validation/2026-11-02-v2-performance.md)。
遮挡端点/CI百分数修复及4张新图复测见 [V2.1验收](docs/validation/2026-11-03-v2.1-endpoint-ci.md)。
正文/图形关联、可移动包与5篇真实论文验证见 [V2.2验收](docs/validation/2026-11-03-v2.2-review-bundle.md)。
附件发现、公开获取与登记接入见 [V3.0验收](docs/validation/2026-11-03-v3-supplements.md)。
附件内容/候选、五篇离线迁移、独立试跑及保留边界见 [V3.1验收](docs/validation/2026-11-04-v3.1-supplement-content.md)。
测试文献明确为模拟材料，不存在 DOI，不得用于科学结论。

V3.2 的复核决定、新版本与导出用法见[指南](skills/ecology-meta-extraction/references/reviewed-datasets.md)，工程与科学边界见[验收](docs/validation/2026-11-04-v3.2-review-closure.md)。

CSV/XLSX支持范围、严格版本和真实验收见[V3.3记录](docs/validation/2026-11-04-v3.3-tabular-attachments.md)；完整仓库另提供[raw-format验证工具](skills/ecology-meta-extraction/references/tabular-validation.md)。
