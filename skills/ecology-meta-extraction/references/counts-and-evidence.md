# 样本量分级与引文核验

## 三层数量与计数范围

design_n：研究计划或实验设计中的重复数量。
sampled_n：实际采集到的单位数量，来源必须支持分组、时点及单位。
analysed_n：实际进入目标指标/时点分析的单位数量。
三个字段独立保存；未明确者用null/status/reason。兼容字段n复制analysed_n，不选择“看起来可用”的其他数量。

```json
{
  "value": 4,
  "status": "reported",
  "count_unit": "plot-level composite sample",
  "scope": "per treatment per year",
  "evidence": [{
    "source_id": "S1", "page": 4,
    "locator": "PDF physical page 4, sampling methods",
    "quote": "24 composite samples per year (6 treatments × 4 replicates)"
  }]
}
```

以上为计数格式说明；实际使用须粘贴手中来源真实出现的短引文，不能直接套用示例文字。
若作者明确描述每处理4个样地各提供1份样品，这支持sampled_n=4及相应scope，
不要求作者在表下注重写一遍。若只知道每组设计4个样地，却没说明是否都采样，则sampled_n仍不明确。
若说明所有这些样品均进入目标指标分析，或表注明确n=4，则可保存analysed_n=4，引用该直接证据。
若原文报告总样本数但分组或时点不清，不从总数简单平均推算每组n。

避免两种错误：把子样本或技术重复当独立实验单位；以及因分析n未知而把明确报告的设计/采样信息全部丢掉。
需要“假设无样本排除”等科学假设时，先记录问题，后续由研究者决定是否采用，不在V1.1伪装为reported分析n。

## 页码与短引文

page为从1开始的物理PDF页序；pdftotext输出中的form-feed分页索引可以对应PDF页。
文本来源没有form-feed时不能声称其页号就是PDF物理页。引用PDF图轴标签应指向PDF来源及物理页，
不要把视觉读到但文本转录中没有的标签伪装成TXT原文。
保留表/图号、面板、行列在locator中。表头、数值行和误差定义相距较远时分成多条短证据，
而不是拼接成一条原文不存在的长引文。

## audit-evidence 状态

| 状态 | 含义及处理 |
|---|---|
| exact_match | 指定页内字面匹配，或没有页号的单页文本内字面匹配 |
| normalized_match | 仅经过Unicode、空白、字母词断行连字处理后匹配 |
| page_mismatch | 文本在其他页找到，声明页未找到；核查页序、原文位置及提取读序 |
| page_out_of_range | 声明页超出可读取页数，不能以全文匹配代替 |
| unscoped_match | 多页来源全文有匹配，但尚无可用页码定位；补充有依据的page |
| needs_visual_review | PDF文本提取未匹配；检查实际渲染页，不能直接断言伪造或直接通过 |
| not_found | 可读文本未匹配；检查是否错引、错源或引用了仅PDF可见内容 |
| source_unreadable | PDF工具缺失、转换失败、编码不可读等；说明限制并选择可用阅读方式 |

对旧记录从locator得到的页码候选标明page_origin=legacy_locator；1.1新证据优先显式page。
audit只检查出现位置，不能证明这句话支持某个数值、分组或计数口径。
--strict有未解决组时返回1；普通模式返回0也可能有待复核项。两种模式都会保留报告，且不改输入。

匹配器只用NFC规范化及常见拉丁连字展开；保留科学上下标，避免将10⁴误改成104。
它不删除否定词、不删除数字间空白、不改写数字。双栏、跨行表格、旋转文字、扫描PDF仍可能需要视觉检查。
视觉确认应保留具体页面/区域与审查说明；不要修改原quote/page只为得到匹配。修正真实错引时，保留初次审计和修正原因再另跑一份报告。
