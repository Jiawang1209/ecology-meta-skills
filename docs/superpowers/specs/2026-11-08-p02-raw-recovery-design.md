# P02原始行汇总最小设计

用户已批准：仅解决P02 186目标格的分组/时间来源绑定、数字格式，再验证实际新增描述均值/SD，分批测试提交，主表优先。以原生goal为进度入口，不另建框架。

## 选择与边界

采用现有raw_summaries可选字段扩展。保留xlsx_reader、核心SKILL和既有封存者不动；不补写源标签/时间、不修改原文件、不重新定义其他指标。相比直接forward-fill原件，本方案保留真实物理空白；相比新解析/队列框架，只在一个既有模块内加有限检查。全局reader numeric_eligible不改。

## 绑定接口

既有binding_cells逐行模式原样保持；group可选group_block和source_document_time。新增字段只替代对应group/time角色，不能与同角色逐行binding冲突；header仍必须物理精确对应唯一数值列。旧合法package输出字节与回放保持不变。

- group_block = {start_row,end_row,anchors:[{cell,text}],rationale}。start/end正整数，value_cells须恰覆盖其连续每行且只一列。至少一真实锚点在start_row，其余锚点可在之前（例如Fert行承接上方草种）；锚点列唯一、不与数值列相同。每个锚点从其行至end_row，物理label只可为空或与锚点完全相同，不得穿过另一标签/公式。所有必要草种/处理标签由Agent显式提供，软件不能自动知道科学分层是否齐全。累计扫描跨度沿用MAX_SELECTIONS限额防止远锚点大范围扫描。
- source_document_time = {source_id,locator,quote,time_text,rationale}。source已登记SHA；context.time与time_text保守normalize后相同，time_text须为quote内实际连续文字。locator仅允许既有reader可核对的pdf_lines={kind,physical_page,first_line,last_line}或docx_block={kind,body_child_index}。quote须在指定物理页行区间或实际段落中精确/保守normalize匹配。PDF引用跨度至多40行，不允许全篇匹配替代位置；有界复用attachment_readers，source不可读/quote错位则拒绝，不回退到声明即通过。literal匹配不证明科学适用性，独立来源复核另做。

## 数值格式

raw adapter接受既有General/0.00及普通integer内置1；custom只完整匹配0(?:\.0{1,12})?(?:_ )?，要求显式本地style且applyNumberFormat=1/true。不strip格式，不接受日期、百分比、千分/缩放逗号、条件/多section、locale、literal单位、公式/cache、文本或未解继承。原numeric_eligible/style/lexeme保持，新增接受custom的结果记录明确adapter规则，仅新情况添加说明，旧合法结果不变。不显示舍入或单位转换。

## 科学输出与验证

固定原P02两实际组/最终土壤采样0–10cm和10个已确认源指标。两名fresh source-only读者各从正文和全部6附件自行确认成员、标签、单位/底物/时间并独立算Decimal均值/样本SD(ddof1)，先首封再比较，源码实现者不看其数值答案。预计20序列但不预称20新增。技术/批次/块身份未解，统一independence=unresolved，分析n与SE不供；SD只能称原始行描述性SD，不称生物重复SD。8类未明确源指标/非目标仍保留不误纳入。

交付新86列研究主表（2组）及简明增量/缺项/原值与来源，来源类型明确研究者派生，n未知不写3/8/24/4。旧3篇主表、全部原件和首封保留。保存后回读、重算、渲染、链接和完整raw包外移回放；native Excel未实际跑则明示。新增Mean/SD数目按已核验目标序列计，不按186 cells计。
