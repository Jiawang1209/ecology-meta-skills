# V1 数据契约（schema_version = "1.0"）

本契约面向 JSON 主记录；CSV 是派生视图。Python CLI 只验证结构、引用、
数值范围以及可选的本地文件完整性，不验证引文是否支持数值或科学判断。
不要通过构造引文、改写原文或填写推测值来使校验通过。

## 顶层结构

| 键 | 类型及用途 |
|---|---|
| schema_version | 固定字符串 `1.0` |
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
| mean, sd, se, n | 分开保存报告均值、标准差、标准误与实际分析样本量 |

可选数字字段：median、q1、q3、ci_lower、ci_upper、error_value；
配合字符串字段 error_type、ci_level 说明误差和置信水平。若误差类型未知，
error_value 可保存图中明确标注的数值，但 sd 和 se 仍为 unclear/null。
不能从未提供的图片估计任何数值。其他字段名称可扩展，但均须符合 Field 契约。

review = {status, reviewer, notes}。status 为 unreviewed、source_checked、human_reviewed。
后两者要求非空 reviewer，例如 agent 名或实际研究者姓名。代理不可自行标注人工复核；
校验器只能检查声明格式，无法证明 reviewer 是人，也不会自动修改 review。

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

退出码 0 表示命令成功/结构有效，1 表示文件或内容错误，2 表示命令行参数错误。
warnings 可与退出码 0 并存，特别是缺失值、尚无观测、未人工复核与 open issues。
