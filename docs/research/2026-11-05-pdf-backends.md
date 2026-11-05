# PDF 解析器与现成 skills：复用评估

核对日期：2026-11-05。用户补充询问：解析论文是否已有GitHub仓库或skills。结论是优先复用成熟解析引擎，项目负责研究目标、来源闭包、字段语义及复核；不开发新的PDF/OCR模型。以下为官方仓库/文档核对，不是本项目准确率实测。

## 候选工具

| 项目 | 官方说明支持的主要能力 | 本项目候选用途 |
| --- | --- | --- |
| [Docling](https://github.com/docling-project/docling) | PDF版面、阅读顺序、表格结构、OCR，统一文档对象及Markdown/JSON等输出；可本地执行 | 正文/多栏/表格结构后端的优先评测候选 |
| [MinerU](https://github.com/opendatalab/MinerU) | 本地文档解析、OCR/模型解析、表格/公式、多种结构化输出及按页/块继续读取 | 复杂版面、扫描页和补充PDF的优先评测候选 |
| [GROBID](https://github.com/grobidOrg/grobid) | 科研PDF转结构化XML/TEI，标题/作者/摘要、正文结构、参考文献和引文关联 | 论文结构与书目信息通道；不预设其已验证生态学数值 |
| [pdfplumber](https://github.com/jsvine/pdfplumber) | 字符/线条/坐标、文本和表格、可视化调试；官方说明更适合机器生成PDF | 文本型PDF与表格局部复核候选 |

来源：[Docling README](https://github.com/docling-project/docling/blob/main/README.md)、[MinerU README](https://github.com/opendatalab/MinerU/blob/master/README.md)、[GROBID README](https://github.com/grobidOrg/grobid/blob/master/Readme.md)、[pdfplumber README](https://github.com/jsvine/pdfplumber/blob/stable/README.md)。项目宣称支持某功能不等于在本库样本上已证明数值正确。

## 现成 skill

- [MinerU官方mineru skill](https://github.com/opendatalab/MinerU/blob/master/skills/mineru/SKILL.md)：提供文档读取、分页/分块继续、搜索与引用定位等agent工作流。它调用实际工具，不替代生态学研究协议和字段复核。
- [Anthropic PDF skill](https://github.com/anthropics/skills/blob/main/skills/pdf/SKILL.md)：通用PDF操作指南，包含调用pypdf、pdfplumber及OCR工具的流程，可参考入口组织和工具编排。

静态调研轮仅阅读公开资料；后续E0已在隔离环境安装解析器并下载模型做本地对照，见[实测结果](../validation/2026-11-05-pdf-backend-evaluation.md)。未安装上游skill或复制打包其指令，也未启动解析服务。外部仓库中的自动安装、全局偏好或memory要求不改变本项目授权边界。

## 接入建议与现有工作的定位

采用可替换的解析后端：本地清点/显式配对 → 已有解析器 → 统一来源定位 → 研究目标字段提取 → 封存复核/新版本。底层输出的文本和表格仍需识别均值、SD/SE/CI、实际样本量与实验单位；图中误差线及来源关系也要保留专门核对。

当前Poppler路线是轻量文本通道；拟开发的direct PDF组件只负责现有工具调用、累计预算、版本/实际执行身份和页行证据接入，不是自行实现PDF解析或表格/OCR模型。Docling/MinerU的模型输出需作为明确标识的解析结果，不能静默覆盖已有原文或冒充人工核验。

重型后端先用同一批获准本地正文与附件比较，再决定默认或升级策略。E0已对Docling/MinerU/Poppler做同批工程对照，GROBID/pdfplumber尚未实测；没有独立人工正确率，不能从功能列表或本轮少量样本选定“最准确”。比较至少记录：

1. 实际读到的页数、空页/缺页、阅读顺序与遗漏；
2. 表头/合并格、负号/小数/上下标、单位和脚注；
3. 可回查的物理页/块/单元格位置和原图；
4. 实际耗时、内存或可观测资源、依赖/模型与配置；
5. 对研究目标字段的影响，以及需要人工核对的项。

初步沿用已登记且实际可用的正文/附件开发样本，缺件单列；这些是开发数据，不称盲测或人工金标准。不要以Markdown长度、工具自报成功或表格行数作为科学正确率。

## 工程接入时须固定的事实

Docling当前README要求Python3.10+，MinerU当前README要求Python>=3.10,<3.15；本项目标准库核心仍兼容Python3.9。重型后端可采用独立环境/外部worker，不通过全局升级改变旧运行时。E0已按此使用隔离Python3.12环境；生产接入尚未实现。

实际评测前另核对官方PyPI发布元数据：当前固定Docling/docling-slim 2.147.0要求Python>=3.10,<4；[MinerU 4.1.7](https://pypi.org/project/mineru/4.1.7/)要求Python>=3.11,<3.15，比README概述更严格。原始JSON及SHA在pdf-backend-eval-001/metadata保存，运行以固定发布版的实际依赖为准。

MinerU当前[CLI文档](https://github.com/opendatalab/MinerU/blob/master/docs/en/usage/cli_tools.md)区分`mineru parse`的默认前10页、stdout读取窗口、文件导出与异步等待；完整文献必须显式请求全页并检查覆盖，不能把首次stdout当全文。这些默认随版本变化，接入时应固定实际版本和命令配置。

Root已做独立Poppler预检：3页有效合成PDF（封面/正文/空页），实测pdfinfo/pdftotext/pdftoppm均25.09.1，文本行数7/10/1，Unicode与空页符合预期，三页渲染已视觉检查；原SHA/size/mtime不变。证据在`work/research-scale-20261105/l1a-pdf-preflight-001/`。这只证明本机工具与fixture可用，不是新direct reader/B1/B3或其他后端已通过。

L1a计划审定时须纳入此复用与对照方向；L1b本地ZIP父子链、L2实际typed候选/复核/导出仍必做，整体goal保持active。

E0实测支持分级复用：轻量文本/结构预读，发现复杂表分组错误后再显式升级OCR并核对；默认模型运行成功不等于表格关系正确。详见[评测及证据索引](../validation/2026-11-05-pdf-backend-evaluation.md)，实际科学H仍pending。
