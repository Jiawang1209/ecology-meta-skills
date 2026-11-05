# E0：同批本地 PDF 后端工程评测

状态：实际运行与来源核对、独立SPEC及fresh QUALITY均PASS。起点 `f2f3e7b`，生产代码仍为 K0 `f4b0436`；本批只提交文档，不代表 direct-file PDF worker 已接入。

## 输入与实际运行

固定同一批5份本地副本：1063027正文13页/附件6页、SOIL正文16页/附件9页，以及封面/正文/空页合成PDF3页，共47个物理页。前四份沿用既有获准开发材料，不是独立人工金标准；合成数字不是科学结果。原件及副本SHA256/size/mtime核对相同。

主比较为5种模式×5份文件，25次最终成功运行。每种模式输出页号集合均与pdfinfo物理页数一致；这只证明页索引覆盖，不证明每个字、数字或图都已正确识别。合成样本的Café、受控数字、物理页1/2与打印i/7区分、第三空白页检查均通过。

| 模式 | 4份真实文件的单次命令墙钟范围 | 5份文件中最大报告RSS | 输出定位/结构 |
| --- | --- | --- | --- |
| Poppler 25.09.1 layout文本 | 0.02–0.07秒 | 约0.014 GiB | FF物理分页与布局行，无推理表格 |
| Docling native 2.147.0 | 2.37–3.36秒 | 约1.03 GiB | 页/文本bbox；本模式不运行表格/OCR模型 |
| MinerU Flash TXT 4.1.7 | 3.07–6.06秒 | 约0.40 GiB | 页/块bbox、图片与部分表格表示 |
| Docling标准CPU 2.147.0 | 18.39–22.01秒 | 约3.55 GiB | 布局、表格/单元格、按需OCR及provenance |
| MinerU Standard AUTO 4.1.7 | 16.76–44.00秒 | 约4.10 GiB | 本地布局/OCR/VLM、完整middle/structured/图片输出 |

这些是同机有界开发运行，不是统计基准、吞吐量保证或准确率排名。每份文件为新进程，后续进程可能受系统文件缓存影响；Docling native首个合成进程40.15秒，两个标准模式首个合成进程分别37.03/34.75秒，不能把它们藏进“热启动速度”。

耗时取原始`/usr/bin/time -l`的real，不取包含目录预算扫描开销的harness elapsed。RSS按本机getrusage手册为bytes，是该工具报告值，未独立聚合进程树峰值或GPU内存。Docling明确CPU/4线程；MinerU小模型日志确认CPUExecutionProvider，VLM日志为llama.cpp native/platform policy，未独立确认Metal实际激活。因此不声称同等计算设备下的速度优劣。软件/模型下载与解析分阶段计时；Docling前几次解析期间，另一个进程仍在下载MinerU模型，未同时运行第二个解析后端，但不属于静默独占机器的性能基准。部分模型下载与元数据封存也并行，不作为下载性能排名。

## 真实失败与针对性诊断

SOIL附件物理第8页Table S4，原页有四个空间列、表头及八条处理行，Fungi/Bacteria各覆盖四行。原页脚注说明means ± SD、n=3；该观察来自AI视觉核对，实际实验单位仍需研究者确认。

- MinerU Flash及默认Standard：数字字符串保留，但HTML只有三列，Fungi/Bacteria被放成独立空值行。Standard把脚注关联为table_footnote；Flash把脚注保留为单独文本块。
- Docling标准：推断为5×4网格，把多个处理与数值行拼进同一单元格，分组跨度失真。
- 单独诊断1：同一9页附件、同一MinerU Standard模型，仅改为`--ocr-mode ocr`。42.17秒命令墙钟，输出恢复四列、八条处理行和两个`rowspan=4`分组；选定数字与原页AI视觉抽查相符，脚注保留。
- 单独诊断2：同一9页附件、同一Docling CPU模型，仅设`force_full_page_ocr=True`。26.78秒命令墙钟，仍为4×4推断网格，拼行问题未解决。

两次诊断不混入25次主比较，也不外推为“强制OCR总是更准”。没有把表格数、运行exit=0、页面集合或AI核对当人工科学正确率。H仍pending，所有这些观察均非human_reviewed、非analysis_ready；未生成或替换canonical meta数据。

## 环境、模型与失败保全

全部后端使用E内隔离Python3.12.13 venv，原Python3.9核心不变。Docling native冻结46个包、标准模式81个包，MinerU124个包；保留实际requirements、发行文件哈希锁和已安装RECORD。模型/缓存/tmp显式指向E，不全局安装、不启动文档库服务，不启用remote解析/server_url或外部LLM后处理。解析时设置离线变量并加Python socket连接guard；这不是操作系统级网络审计。

Docling布局/TableFormer按固定HF revision下载，RapidOCR3.10.0三份ONNX与官方注册表SHA256相同。MinerU官方下载接口没有revision参数：指定HF后下载，再将13个官方registry-required小模型文件和完整GGUF仓库逐文件与目标revision元数据核对。LFS比较SHA256，普通文件比较含Git blob header的SHA1；没有手工伪造完成marker。两后端真实PDF解析前及全部运行后的模型字节核验一致；首个Docling标准合成运行早于首次显式hash核验，不能将其列作独立pre/post hash案例。

首次失败与修正均保留：

- MinerU wheel-only解析因jieba无wheel失败；唯一一次有理由重试允许隔离源码构建，固定版本和完整依赖未省略。
- root首次CLI包装缺少`__main__`保护，4份真实PDF的渲染子进程失败；v002修正入口后整批重跑，首次输出未覆盖。
- 首次MinerU模型下载在同一partial字节数停留超过3分钟；确认owned group存活后明确取消，确认无活跃成员，再在原900秒总阶段预算内改HTTP传输。第一尝试311.799秒，第二155.913秒；未因观察wait超时启动重复任务，旧partial保留。
- 首版小模型校验错误地要求官方下载未选择的README/manifest；v002从固定上游registry AST取得全部13个必需路径，要求全部存在并核对每个字节，完整GGUF校验不放宽。首版失败保留。
- harness v002减少冗余目录扫描；所有性能数字使用原始time日志，不把预算扫描当解析耗时。

最终E逻辑路径字节约6.48 GiB，含全部失败/partial；`du -sk`另记录为7165112 KiB量级，不能把逻辑路径累计、硬链接和APFS物理占用混称。均在10 GiB目标预算内。解析/安装阶段总预算120分钟，单次阶段/文档预算及最多一次有理由重试均记录在request/result。

## 接入决策

采用分级复用路线：Poppler保留轻量文本入口；需要块/表格结构时使用成熟引擎，MinerU Flash作为结构预读候选；遇到合并单元格、分组或列关系异常时，显式选择并记录更高成本的局部/指定页OCR，保留前后结果，MinerU Standard强制OCR作为本案例有证据支持的升级候选。该选择在既定研究任务/预算内编排，不要求逐篇再次向用户确认。Docling保留可选独立视图，不能把其结构化单元格自动当正确行。局部/指定页策略尚未由本轮全附件诊断交付为生产能力。

这里是工程接入建议，不是生产自动路由已经实现，也不是一个引擎对所有论文最优。L1a后续先完成固定工具/预算/物理定位的来源链适配；后端选择、原始输出、模型/软件配置、转换后的定位必须可追溯。Docling表bbox和cell bbox可分别为BOTTOMLEFT/TOPLEFT，MinerU为归一化bbox；不得丢掉坐标原点、物理页及页尺寸后混用。复杂结构需复核，效应量/统计综合仍不自动扩围。

L1b本地ZIP/附件父子链、L2真实typed候选与复核导出、检索/去重/筛选、规模队列、入口精简及固定行为评测继续保留；整体goal active。生产代码对f4b0436无差异，本批不重复706慢测；实际后端运行与来源检查才是本批验证。

## 证据索引

E为`work/research-scale-20261105/pdf-backend-eval-001/`，原始论文、环境、模型、首次失败和完整输出保留在本地ignored证据目录，不随Git分发。

- `cohort/manifest.json`：五源pin、原始pdfinfo及标签依据。
- `stages/*/{request,result}.json`及stdout/stderr：完整argv、环境白名单、句柄、预算、退出、time资源。
- `outputs/`：各次Docling JSON/Markdown/runtime及MinerU原始ZIP/middle/structured/images；失败目录也保留。
- `locks/{docling-native,docling-standard,mineru}/`：实际依赖及哈希锁/RECORD。
- `metadata/models-v001/`、`model-verification-*-after-v001.json`：上游固定元数据与运行后模型核验。
- `evaluation-v002.json`：25次比较及全部输出pin，SHA256 `e328715f1973ef88a20bb98058d16624c86faae6c9f8df51861f10404752ab39`。
- `synthetic-exact-v001.json`：五模式各七项逐页完整标签/值/单位检查，非仅数字子串命中。
- `diagnostics-v001.json`：两次单独诊断，SHA256 `3f2c6e606968a37724876c8205429e850d3bfdbb65dbafb88e075b2aa824ffea`。
- `visual-v001/observations-v004.json`：AI视觉核对及边界，SHA256 `91f13f72f77b7918e6398f6e3fb5e7a6ff579ec85b0a610f9e0e931a43a11c6f`；原页8渲染SHA256 `cb6eaadd2efe0b4cf24ca6fbbed1bdf04f609b1399458a69a746178d2ab53971`。
- `resource-after-v001.txt`及本机time/getrusage手册快照：磁盘/RSS口径。

独立SPEC报告`work/research-scale-20261105/pdf-backend-eval-spec-001.md`，SHA256 `dff58b94c907dd34a5d516d0f31acdf9570f5b5c74b54f42eee98bb7038f0f80`；fresh QUALITY报告同目录`pdf-backend-eval-quality-001.md`，SHA256 `c13e484cb4e7af2cab028a93e79d8b4c6bf6a47896c42b577a589881e5e62bbd`，均PASS。独立重算来源、77输出pin、25主结果、33模型文件及57attempt；报告保留其余限制与首次探针疑点。提交前仅补审查状态、证据索引及局部OCR仍属后续策略的文字边界，原始结果未改。提交主题`docs: record same-cohort PDF backend evaluation`；不push或发布。
