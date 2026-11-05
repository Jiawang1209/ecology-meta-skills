# E0：成熟 PDF 后端同批评测计划

起点 `f2f3e7b`。原goal active，不重开目标。用户询问现成仓库后，先做复用对照，再审定L1a接入范围；Poppler候选草稿仍未实施。该批为实际工程评测，不开发新解析模型，不把解析成功当科学准确率。

## 范围与文件责任

root唯一写评测harness/环境/结果，均在`work/research-scale-20261105/pdf-backend-eval-001/`（E）。独立agent只查官方运行要求及评审证据。源码核心、旧skill、tests和全局配置不改；最终仅提交计划、研究结果、README/GOAL/开发日志。全部原始输入、首次失败及各版输出保留。

软件仅安装到E的独立venv，缓存/模型/临时文件显式指向E；复用现有Python3.12，不下载/替换系统Python，不全局安装，不启动文档库常驻服务，不向远端上传PDF。只能使用本地stateless转换路径；远程模型服务或外部LLM后处理不启用。

## 输入与固定版本

- [x] 首先逐字节核对并复制已有获准的两篇正文/附件对：`review-positive-scout/{1063027,soil-10-779-2024}-{article,supplement}.pdf`，保留原绝对路径、SHA/size/mtime及role声明依据。文件名只作为已知来源定位，不自动推断新的论文关系。
- [x] 加入1481B合成cover/body/blank PDF（SHA24d784b8ea7e787da432f30c3f45d5d71d9f0681d259628e779c218e2a533e62），它是机械预期fixture，不是科学数据或人工参考。
- [x] 对每份副本实际运行既有绝对路径pdfinfo确定页数、加密/可读状态；保留源SHA/完整stdout与stderr，原件不变。预定5份文件，任何缺源/不可读单列，不伪造完成。
- [x] 官方PyPI原始元数据已存E/metadata，当前固定候选Docling及docling-slim=2.147.0、MinerU=4.1.7；后者requires_python>=3.11,<3.15。发布版元数据优先于未同步README，最终依赖及轮子/模型hash另冻结。

## 预算和执行顺序

1. 创建两个独立venv，先dry-run解析依赖，记录精确版本；再在E内安装。uv/pip缓存隔离，不使用system/user安装选项，不移除既有包。不因ARM限制盲加全部extra。
2. 模型/软件总目标预算10GiB，保留安装/模型清单、实际逻辑字节与磁盘观察，二者不混称；开始每个新大下载前核对上游大小及剩余额度。超过预算先停止该mode并记录未执行原因，不能偷换轻量mode冒称完整能力。
3. 冷启动/模型获取与解析耗时分开。每个安装或模型阶段上限15分钟；每文档初始300秒，单个明确冷启动可用600秒并单列。工具超时后核对当前任务句柄，终止owned process group并保留partial；不把客户端wait超时直接当后台任务终止。
   每个stage/document/mode默认一次，最多一次有具体修正理由的重试，使用新attempt并计入同一阶段预算；观察超时不自动重启。整个E0批次累计执行墙钟上限120分钟，达到上限停止未完成mode并如实列pending，不用换目录伪装无限重试或宣称全部通过。
4. 一次只运行一个解析后端，尽量固定CPU/线程设置；若上游模式只能采用不同加速方案，记录实际设备，不声称归一化硬件对比。可观测peak RSS注明测量方法/范围，无法测则null和原因，不捏造。
5. 原始版本和失败不覆盖。每个`backend/mode/document/attempt`独占新目录，保存argv、SDK脚本、源pin、配置、runtime版本/依赖、模型文件及revision、完整stdout/stderr、exit和耗时；command与data分开，不执行PDF内代码。

## 两类模式与不可混淆的结论

- [x] 轻量对照：既有Poppler文本；Docling native PDF；MinerU Flash显式文本层模式。明确各自没有执行的layout/table/OCR能力，不能以轻量结果评价模型表格质量。
- [x] 结构化对照：Docling本地标准PDF layout/table/OCR（配置明确）；MinerU本地Standard（small/VLM后端明确，关闭remote服务与LLM后处理）。在资源/平台约束内实际运行；模型缺失/安装失败也是可追溯结果，不能登记为解析成功。
- [x] 两工具同一文件请求全部物理页，并导出完整结构化结果。MinerU library CLI的默认前10页/stdout窗口不用于完整导出；优先官方stateless mineru-kit，保存middle_json/structured content/图片与完整Markdown（以当前版本实际接口为准）。Docling同时保留文档JSON及provenance，不能只存Markdown。

## 核对矩阵

1. 覆盖：原PDF物理页数、输出涉及页、空页/缺页/错误范围；首段stdout不是全文。合成页的物理1/2与打印i/7分开，Café按字符保真，空页不可凭空产生统计数据。
2. 内容：标题/段落阅读顺序，原数字的小数、负号、上标和单位；表头、合并格、脚注和数据列关联。表格数量/输出长度不当准确率。
3. 可追溯：页/块/bbox/单元格/图片能否回指源PDF，输入源与模型转写身份是否分明；原文和模型输出不混记。
4. 工程：安装/模型体积、耗时、可观察内存、失败/超时/依赖状态、离线重用能力；不外推为1000论文吞吐量。
5. 科学：真实样本只做明确标记的AI来源核对，非独立人工金标准。SD/SE/CI、n与实验单位未确认则未知；不因解析器输出而给analysis_ready/human_reviewed。

## 出口与评审

- [x] 保存同批可重放的源/配置/输出清单；所有原件SHA/size/mtime前后相同，核心/全局环境未被评测修改。
- [x] 给出每mode实际完成与未完成项目，区分工具能力宣称、实测结构表现和未验证科学语义。两后端有界尝试均需有证据，不以只读README代替实测。
- [x] 基于实际结果提出主通道/补充通道/待选建议；数据弱时明确不定“最准确”。L1a正式计划以此为输入，严格版本化接入已有B1/B3来源链，不直接把上游Markdown当已完成meta数据。
- [x] 独立规格核对运行条件/覆盖/原件，独立质量核对证据与选择理由均PASS；root同步README/GOAL/研究记录并以文档检查后本地commit作为本批出口，不push。无生产代码变化不重跑706慢测，改到生产则按对应批计划验证。
- [x] L1b本地ZIP/附件父子链、L2实际typed候选与复核导出、后续检索/规模/行为工程及H外部科学门槛全部保留，整体goal不缩围。

## 观察失败后的一次有界诊断

25次主比较完成后，针对SOIL附件物理页8 Table S4已观察到的分组/拼行错误，分别对同一完整9页附件运行一次MinerU强制OCR及Docling全页OCR；每次300秒，同模型/来源/其余参数，不下载新模型、不额外重试。两次诊断单列，不混入同批五文件比较或外推准确率。MinerU恢复两组rowspan=4；Docling未解决拼行。最终结果与预算/失败见[验收](../../validation/2026-11-05-pdf-backend-evaluation.md)，独立双审已PASS。
