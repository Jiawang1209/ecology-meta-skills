# V1.1 数据契约（新记录 schema_version = "1.1"，兼容 "1.0"）

本契约面向 JSON 主记录；CSV 是派生视图。Python CLI 只验证结构、引用、
数值范围以及可选的本地文件完整性。audit-evidence 可核对引文出现位置，仍不验证引文是否支持数值或科学判断。
不要通过构造引文、改写原文或填写推测值来使校验通过。

## 顶层结构

| 键 | 类型及用途 |
|---|---|
| schema_version | `1.1`（新记录）；`1.0`（旧记录仍可校验/导出，不自动迁移） |
| protocol | question 非空字符串；inclusion_criteria、exclusion_criteria、outcomes、decisions_pending 均为字符串列表 |
| sources | 来源对象列表，可为空（仅草稿） |
| studies | 独立实验/研究对象列表，与论文不是一一对应关系 |
| observations | 组别 × 指标 × 时间点的报告统计量列表 |
| issues | 尚待处理或已经解决的问题列表 |

`init` 建立空草稿并保留研究方案确认事项。只有研究者确实提供或确认了标准，
才能移除对应 decisions_pending。已明确的目标可以先提取，方案未确认不等于
必须停止所有工作。空数据集通过结构检查不表示提取完成。

## 来源 sources

每项含 source_id（唯一非空字符串）、path（相对 extraction.json 的路径，或绝对路径）、
sha256（文件的 64 位小写十六进制 SHA-256）、access、notes。
access 为 `full_text`、`partial` 或 `abstract_only`，描述实际可读范围。
不要把只拿到摘要的材料标成全文。URL、DOI、title 可作为附加元数据保存，
必须经实际来源核实；不得编造。

使用 `register-source` 登记来源；如果只有 URL，先获取授权可访问的文件或
保存实际阅读的网页文本再登记。未获取的附件不进入 sources，只写 issue。
`validate --check-files` 检查本地文件存在且哈希一致。export 不复制来源文件；
它会调整快照的相对路径，保证导出位置改变后仍指向同一来源。

## 字段 Field

studies.fields 与 observations.fields 均为字段名到 Field 对象的映射。
Field 的 value 只允许一个字符串、有限数字或 null；复杂生态学属性拆成独立字段。

```json
{
  "value": 12,
  "status": "reported",
  "evidence": [
    {"source_id": "S1", "locator": "text page marker 2, Table 1, Control row, SE column",
     "quote": "Control | 210 | 12 | mg C kg-1 dry soil | 3"},
    {"source_id": "S1", "locator": "text page marker 2, Table 1 note",
     "quote": "SE is the standard error across the three independent plots per treatment."}
  ]
}
```

这个示例来自仓库的模拟文献，不是真实论文。

| status | value 与证据规则 |
|---|---|
| reported | 非空字符串或有限数字；至少一条 evidence，且每条都含 source_id、locator、quote |
| not_reported | null；reason 说明已读范围内未报告；evidence 可为空 |
| not_accessible | null；reason 说明正文/图像/附件未提供或不可读 |
| unclear | null；reason 说明单位、误差类型、时间点等含义不明，尽量提供相关原文 |
| conflicting | null；reason 描述冲突，至少两条 evidence 保存不同来源/位置的值 |

非 reported 状态必须包含非空 reason 和 evidence 列表。不能用 0、空字符串、
`NA` 或均值替代缺失值。原值与换算值不能混写，V1 不接受 derived 状态。
数字字段不能填写数字字符串，n 不能用 true/false；分散度非负，n 是正整数。

Evidence 可增加 page（正整数），表示物理PDF页或文本form-feed分页索引。不要使用期刊印刷页码替代物理页序。
1.1的PDF及分页文本证据应显式记录page；纯单页文本可不填。程序可为旧locator解析页码候选，但标注legacy_locator而非改写原记录。
table/panel/行/列名称仍写在locator中；引文匹配不验证表格单元格是否解释正确。

DOCX没有固定的渲染页序。引用直接正文段落或物理单元格时可额外提供结构`ref`，例如：

```json
{"source_id":"S2","locator":"DOCX Table 1, row 3, physical cell 2","quote":"1666b",
 "ref":{"kind":"docx_cell","table":1,"row":3,"physical_cell":2}}
```

正文段落使用`{"kind":"docx_block","body_child_index":3}`；索引均从1开始、必须为正整数，bool不接受。
`physical_cell`是该行实际XML单元格序号，不是合并后的视觉列号；不能传播合并格的值。
审计仅在指定段落或物理单元格内匹配，不跨格拼接；返回实际XML位置、读取范围及partial告警。
结构位置不同的引文分别检查。错误位置、Word页码声明或未读notes不能因其他位置出现相同文字而通过。
无结构位置的全文命中保持待复核。旧记录仅支持完整的窄语法
`DOCX word/document.xml physical Table 1, row 3, cell 2; no rendered page`
或`DOCX word/document.xml direct body child 3; no rendered page`，并明确标注legacy定位来源。
精确位置出现引文不代表该值的统计身份、科学含义或全文完整性已确认；不改变原review状态。

quote 保留足以支持字段的短原文。可保留换行；不要为凑“精确引文”拼写未出现的句子。
locators 对 PDF 使用物理页码 + 表/图号 + 行列；若阅读的是文字转录，明确标为文本页码标记，
并说明未回查 PDF。表头、脚注、单位和误差类型需要时分别补证据。

## 独立研究 studies

每项含：

- study_id：唯一标识；同一个实验发表多篇论文时共用它，只有确切证据才合并。
- source_ids：非空列表，引用已登记 sources，可包含同一研究的多篇报告。
- eligibility：`include`、`exclude`、`uncertain`；eligibility_reason 解释依据及位置。
- fields：必须包含 design、experimental_unit 两项 Field；其他生态学属性按研究问题增加。

eligibility 是相对于当前 protocol 的编码判断，不是作者原文。
例如生态系统、土层、处理剂量、区组设计和共享对照可分别编码为：
ecosystem、sampling_depth、treatment_dose、blocking、shared_control。
这些字段使用字符串描述时保留原单位；要拆分数字和单位，应分别提供证据。

## 观测 observations

每项有唯一 observation_id、study_id、comparison_id、group_id、timepoint_id、fields、review。
这些 ID 是编码标识，无须伪造原文引用；同一 comparison 内允许多个处理组共享一个对照，
对照本身只保留一条组记录，并在 study.fields/issue 说明关联。多个结果共享一组样本时
不要重复计算独立研究数；生物学实验单位、配对/区组关系也要记录。

fields 必须显式包含以下 Field，即使值为 null：

| 字段 | 含义 |
|---|---|
| outcome | 指标名称，保留指标定义或测定方法区别 |
| group | 组别名称，不依赖内部 group_id 表达科学含义 |
| unit | 原报告单位；确无量纲时需来源支撑，不能自动猜测 |
| timepoint | 此项结果的采样时点，而非笼统项目年限 |
| experimental_unit | 此项统计量对应的独立实验单位 |
| mean, sd, se | 分开保存报告均值、标准差、标准误 |
| design_n | 1.1必需：每组/时点的设计重复数量；不明确时为null |
| sampled_n | 1.1必需：实际采集数量，须明确计数单位和适用范围；不明确时为null |
| analysed_n | 1.1必需：进入此指标/时点实际分析的数量；不明确时为null |
| n | 兼容字段；在1.1中其value/status必须与analysed_n一致，不得填入design_n或sampled_n |

三个新增计数字段仍使用Field对象。非空时必须是正整数，并包含非空count_unit与scope。
例如count_unit="plot-level composite sample"、scope="per treatment in 2016, 0–20 cm"。
来源里明确的采样数量可以保存为sampled_n；没有分析样本排除/缺失说明并不自动证明analysed_n等于sampled_n。
对相同count_unit和scope，analysed_n大于sampled_n会发出复核提示，不改数值。
旧1.0的n不自动重标为analysed_n，也不自动推断原来自定义设计重复字段的含义。
具体例子与判断见[counts-and-evidence.md](counts-and-evidence.md)。

可选数字字段：median、q1、q3、ci_lower、ci_upper、error_value；
配合字符串字段 error_type、ci_level 说明误差和置信水平。若误差类型未知，
error_value 可保存图中明确标注的数值，但 sd 和 se 仍为 unclear/null。
不能从未提供的图片估计任何数值。其他字段名称可扩展，但均须符合 Field 契约。

review = {status, reviewer, notes}。status 为 unreviewed、source_checked、human_reviewed。
后两者要求非空 reviewer，例如 agent 名或实际研究者姓名。代理不可自行标注人工复核；
校验器只能检查声明格式，无法证明 reviewer 是人，也不会自动修改 review。

## 新交付的标准字段与完整覆盖

原有validate兼容旧V1；新的正文/附件交付另外运行delivery_check.py。它检查命名和声明覆盖的一致性，
不认证引文语义、不补数值、不自动迁移旧稿。先在原文中辨认目标组别/时点，再在读取数值前列出需要交付的
protocol.coverage；不要看到某个指标缺失就删掉其目标行，也不按组别笛卡尔积创造不存在的汇总。

protocol.coverage为非空列表，每项恰含以下五个非空字符串键：

```json
{"observation_id":"O_root_control","study_id":"S1","group_id":"Control",
 "timepoint_id":"T1","target_outcome":"root biomass"}
```

这是研究目标标签与编码范围声明，不是作者reported数据。observation_id及
(study_id,group_id,timepoint_id,target_outcome)组合分别唯一。每个声明都有对应的canonical observation，
其study/group/timepoint ID一致；所有交付observation也必须在声明中。目标标签不必与作者术语拼写相同，
但对应关系需要读者回查来源，程序不验证二者科学等同。

未报告、不可获取或身份不清的目标也保留observation：相关数值用null/status/reason，
不伪造来源引文。outcome本身无来源支持时可以null，目标名称保存在target_outcome中；
组别/采样范围有依据时仍保存，不把设计重复提升为分析n。缺失覆盖不能只写issue或外部JSON。
coverage.csv由本次主记录自动产生，每个声明一行，明确区分“有行但无作者中心值”和“整行缺失”。
后者令交付检查失败，不会由程序自动造一条观测。CSV为派生视图，主记录才是覆盖依据。

新交付明确使用以下标准键，即使身份未知也保留相应Field/null/status/reason：

| 内容 | 标准键 | 不要代替为 |
| --- | --- | --- |
| 误差身份 | error_type | dispersion_type |
| 未定身份的中心原数 | central_statistic、central_statistic_type | central、central_type |
| 明确均值与原分散度 | mean、sd、se；必要时error_value | 把SE或括号值静默改为SD |

每条observation都要有error_type；未报告或不能确定时仍是科学未知，允许且会在摘要中提出真实复核问题。
若原文已明确SE，直接保存error_type及证据，不仅放在自定义字段中。central_statistic有数值时
central_statistic_type也必须显式存在，即使是unclear/null。其他有必要的生态学扩展字段仍可使用。
脚本对已知别名报出具体字段路径，拒绝静默猜测/改名；修正发生在封存前，原尝试与修订原因保留。

```sh
python3 <skill-dir>/scripts/delivery_check.py extraction.json --out new-delivery-check
```

输出delivery-check.json及coverage.csv；退出0表示交付契约检查通过，1表示有命名/覆盖等finding，
2表示输入结构/文件不可用。旧validate退出0不代替这一步。检查通过也不表示指标语义正确、
人工接受或可直接分析。逐项核对coverage.csv、observations.csv、review.csv的组别/目标和缺失原因后再封存。

## 问题 issues

每项包含唯一 issue_id、study_id（允许 null）、observation_id（允许 null）、
field（允许 null）、severity（info/warning/blocking）、status（open/resolved）、
message、resolution。非空 study/observation ID 必须已存在。
resolved 必须有非空 resolution 描述已发生的解决行动。

缺失目标数据、未知统计量、缺图/缺附件及相关性问题都应记入 issues。
blocking 是对后续分析的风险标记；它不会阻止保存或交付一份诚实的不完整提取。
报告所有 open 事项，不能以结构校验通过宣称可直接合并分析。

## 导出与退出码

`export` 生成 extraction.json、observations.csv、evidence.csv、review.md，拒绝覆盖已有目录。
CSV 缺失值为空；其状态和原因以 JSON/evidence.csv 为准。以公式前缀开头的字符串会
加单引号，JSON 保留原文本。数值负号不受影响。
observations.csv 的科学字段列统一加 `value.` 前缀（例如 value.mean），避免与 study_id 等标识列重名。
新增计数字段同时导出count_unit.<字段>、scope.<字段>；evidence.csv也保留这些属性及page。
review.md按缺失字段类型和复核状态汇总，逐条原因仍保留在JSON/evidence.csv。

`audit-evidence <input> --out <new-directory>`先验证源文件哈希，再输出audit.json、evidence-audit.csv与review.md；
不改写输入、不提升review、不自动判定人工核验成功。同一来源/引文/页码及页码解析依据合并展示，保留每项引用。
默认退出0仅表示报告生成成功；加--strict时只要仍有未解决引文组就退出1。需视觉复核不是自动证明引文错误。
PDF依赖可选pdftotext，工具缺失时报告source_unreadable；不自动安装。匹配规则和状态见[counts-and-evidence.md](counts-and-evidence.md)。

退出码 0 表示命令成功/结构有效，1 表示文件或内容错误，2 表示命令行参数错误。
warnings 可与退出码 0 并存，特别是缺失值、尚无观测、未人工复核与 open issues。
