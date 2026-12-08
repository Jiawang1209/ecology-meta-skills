# ecology-meta-skills

面向生态学 Meta 分析的四个 Agent Skills：从研究问题或已有材料启动，完成来源登记、独立取数复核、受支持的统计分析及可追溯交付。已有本地论文可直接取数，无须先检索或补造 DOI、下载历史。

**先交一份可阅读的研究主表 Excel。** 保留实际组别、指标、单位、时间/土层、中心值、误差、不同角色的样本量、未知项及来源。Agent 在授权范围内准备配方和执行步骤；研究者不必手写 JSON。科学采用与研究独立性需要有来源支持、记录判断者及依据的评估；授权内可由AI分析者自主决定，只有实际人类审查才能标为人工审查。分析结果与采用说明随表交付，完整来源和版本包供追查。

## 选择入口

| 当前任务 | Skill |
| --- | --- |
| 从问题启动、协调完整流程或恢复指定项目 | [ecology-meta-review](skills/ecology-meta-review/SKILL.md) |
| 研究协议、文献检索、书目导入、筛选与报告/研究身份 | [ecology-literature-search](skills/ecology-literature-search/SKILL.md) |
| 读取本地论文、表格、图和附件，独立双读与主表交付 | [ecology-meta-extraction](skills/ecology-meta-extraction/SKILL.md) |
| 来源支持的效应量、设计方差、R模型与敏感性 | [ecology-meta-analysis](skills/ecology-meta-analysis/SKILL.md) |

[按任务查找详细指南](skills/README.md)。四个入口按需选用，阶段之间复用原生契约；宿主 Agent 负责实际阅读和独立任务，Python 工具负责记录、校验及调度，不自行调用模型 SDK。

## 最小启动

将研究问题、已有材料位置、目标表或样表，以及希望得到的交付告诉宿主 Agent，然后加载对应 Skill。不要把 SOC、末次时间、最低剂量或固定论文数当成通用默认范围。

在完整仓库或便携包根目录，用 Python 3.9+ 检查环境：

```sh
python3 -B -S -m research_pipeline.doctor --json
```

从问题建立一个新的项目指针（输出父目录须已存在）：

```sh
python3 -B -S -m research_pipeline.review_project init --question "放牧是否改变土壤碳？" --brief "按约定范围保留未知与来源" --out /existing/parent/new-review
python3 -B -S -m research_pipeline.review_project status /existing/parent/new-review/project.json
```

这只建立简短说明和状态入口，不代替论文阅读、研究协议或分析。恢复时使用用户明确指定的项目及其可信运行时，保留既有队列、预算和版本。[项目指南](research_pipeline/review-project-workflow.md)

## 从材料到交付

1. 按研究问题明确目标和范围，清点真实正文与附件；缺失、付费或不可读材料保留为访问缺口。
2. 独立读者先从同一原件发现目标并封存首稿，再比较遗漏、统计身份、组别与来源分歧。
3. 先生成研究主表，原文统计与图估值分开，设计数、采样数和分析数分开；未知项保留原因。
4. 对有来源依据的采用数据选择受支持的方法，执行实际 R，交付模型、代码生成图表和复现输入。
5. 保留原件、首稿及版本；报告项目剩余缺口。队列完成、AI一致或校验通过均不等于科学结论成立。

[自主工作流](research_pipeline/autonomous-review-workflow.md) · [来源发现](research_pipeline/source-discovery-workflow.md) · [汇总表与统计范围](research_pipeline/summary-table-workflow.md) · [研究报告](research_pipeline/research-delivery-workflow.md)

## 当前支持与边界

| 能力 | 已有支持 | 仍需明确的边界 |
| --- | --- | --- |
| 检索与更新 | Europe PMC有界分页续跑、CSV/RIS、显式筛选与身份登记、来源变化后决定失效 | 有界取得记录不证明系统检索充分；书目不等于全文 |
| 表格取数 | 原生Word合并汇总表及显式v2统计/计数范围；有限CSV/XLSX原始记录；显式PDF/OCR单元格及上下文 | 任意复杂/扫描表未普遍验证；统计身份、单位分母和n不能靠读到数字推断 |
| 图取数 | 受支持的线性图坐标、可见端点、来源图与独立复核 | 非线性、断轴、旋转或遮挡需另行处理；估读不进入原文统计字段 |
| 效应与模型 | ROM/MD、有限独立组Hedges g；明确共享对照和完整匹配区组的受限完整V；实际R模型与敏感性 | 任意依赖结构、成对/重复/聚类/共享对照/区组SMD、v2 SMD、Meta回归等未支持；多层模型不补救错误方差 |
| 项目与报告 | 原生产物校验、三条精确保留祖先关联、可编辑派生报告与分列计数 | 哈希一致不认证科学身份、研究独立性或初始问题已完成 |
| 便携复现 | 标准库元数据和纯值XLSX；整包搬移、无site包的支持路线 | 宿主渲染、原生Excel、Windows/网络文件系统和远程CI须分别验收 |

环境工具按需使用 Poppler、Tesseract、Pillow；R 分析使用 `metafor`、`jsonlite` 和显式项目库。缺失能力不自动安装，不修改全局环境。[环境与Excel指南](research_pipeline/portable-runtime-workflow.md)

## 最新开发与验证

2026-12-09完成本轮六项改进：评测语义分区、必须实际执行的R/PDF/OCR检查、统计与计数范围绑定、新材料源读重放、项目产物关系检查和入口文档整理。Git提交日期按用户要求设为2026-12-08；材料读取和验收日期保持实际时间。

[本轮完整验收](docs/validation/2026-12-09-six-improvements.md)区分软件测试、实际R、已有来源回归、新来源阅读和未验证范围。测试集合存在交叠，不累加为独立测试总数。

[三篇新材料试跑](benchmarks/fresh-statistics-20261209/README.md)保留独立AI参考、两个首稿、裁决、范围分歧及下载失败。原件HTML/PDF未取得，保留的是网页工具文本；它不证明扫描表能力、人工金标准或正式综述准确率。所有已阅读材料以后只作暴露回归。

[评测范围与原始评分](benchmarks/scientific-behavior/README.md) · [盲测登记与重放契约](benchmarks/blind-validation/README.md) · [此前两试验完整链路](benchmarks/formal-readiness-20261128/README.md)

## 打包与更多资料

```sh
python3 -B tools/build_skill_bundle.py --out /absolute/new-portable-bundle
```

保留完整目录及 `PORTABLE.md`。包中包括四个Skill、明确列入的工具与合成示例，不携带真实论文、私有读数或R环境；不自动安装Skill或修改Agent配置。研究结果移动或分享时也要保留其完整来源和代码包，单独发送XLSX不携带外部来源文件。

[完整任务导航](skills/README.md) · [路线图](docs/roadmap.md) · [开发日志](docs/development-log.md) · [历史目标记录](GOAL.md)

[本轮整理前的README全文](docs/history/README-before-2026-12-09.md)保留此前全部能力与验收经过；历史文件里的“当前”、数量和待办均按当时阶段理解，相对路径以仓库根目录为准。
