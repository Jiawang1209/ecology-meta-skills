# V2.2：关联图形估计并交付统一复核包

正文JSON保存作者报告值；图形JSON保存近似估计。关联清单独立使用linkage_version=1.0，
不会把图形估计填回mean/sd/se/n，也不会提升样本量或复核状态。先阅读正文数据契约和图形指南。

## 创建待关联清单

```bash
python3 <skill-dir>/scripts/review_bundle.py init work/extraction.json \
  --figure work/figure/digitization.json --out work/linkage.json
```

可重复--figure登记多张图；省略图形可生成只有正文的复核包，不依赖Pillow。
init固定正文和图形配置的SHA-256，所有图组从unresolved开始；不会用同名group_id或顺序自动连接。
若图形原始来源哈希唯一匹配已登记来源，source_id可填入该文件标识；这只确认文件，不确认科学对应关系。
原始图形来源必须登记在正文的sources及对应study.source_ids中。优先从原始PDF准备图形，便于核对同一来源。

## 明确确认上下文和组对应

每张图的context应限定同一研究/比较/时点及指标。多年份/温度/土层图需拆分目标记录与配置，
不能把同名处理跨条件连起来。下面是格式示例，ID和引文都必须替换为实际阅读的记录：

```json
{
  "figure_id": "F1",
  "config": {"path": "figure/digitization.json", "sha256": "由init登记"},
  "source_id": "PDF",
  "context": {
    "study_id": "EXPERIMENT_1", "comparison_id": "N_COMPARISON",
    "timepoint_id": "2018-07", "outcome": "Bacterial Shannon diversity", "unit": null,
    "fields": {"soil_layer": "Organic soil", "sampling_depth": "按实际正文记录填写"}
  },
  "outcome_alias_reason": "图形指标含organic soil限定词；正文soil_layer已记录该层，阅读原图确认相同对象",
  "links": [{
    "figure_group_id": "CT", "status": "linked", "observation_id": "OS_Shannon_CT_201807",
    "expected_group_id": "CT", "reason": "原图图例CT对应正文的无氮对照",
    "evidence": [{"source_id": "PDF", "page": 6, "locator": "Figure 2 caption, CT definition",
                  "quote": "CT, control without N addition"}],
    "review": {"status": "source_checked", "reviewer": "实际agent名称", "notes": "检查了原图和正文；未做人工复核"}
  }]
}
```

context的study_id/comparison_id/timepoint_id及outcome/unit必须与每条目标观测一致。
正文已明确的soil_layer、sampling_depth、temperature、incubation_temperature必须在context.fields逐项确认；
值须与观测一致。其他影响分层的自定义字段也可列入fields以校验，例如水分处理。不同分层拆成不同配置/图形登记。
study.fields中报告的同类共同条件另用context.study_fields确认，输出保留study_context与context两个命名空间，
不把研究层面的条件/计数自动提升为观测事实。两层同名条件取值不同时，须据原文说明strata_difference_reason，
例如研究包含多个土层而此图只选一个。程序只检查声明一致性，不能自行证明这一解释。
expected_group_id是正文内部组ID；figure_group_id是图形原处理代码，通过显式证据建立对应。
已知单位不一致会拒绝，不自动换算；未知单位保持未知并产生复核提示。
图形指标名称与正文不同时必须提供outcome_alias_reason及对应链接证据，不能用“别名”掩盖不同指标。
原图配置已有observation_id时不允许悄悄改指另一观测。已排除/纳入不明研究会保留资格提示，不自动成为正式meta样本。

每个已取点图组恰好一个disposition：linked、unresolved或excluded。后两者observation_id=null，reason说明尚未匹配或排除原因。
不能删除难以匹配的图组来获得漂亮覆盖率；也不能仅为通过校验宣称source_checked。
同一观测有多份图形估计时保留全部并提示，不平均、不增加独立样本数。

## 构建与检查

```bash
python3 <skill-dir>/scripts/review_bundle.py build work/linkage.json --out work/review-package
```

命令核对输入/来源哈希并从图形配置重新计算，不信任旁边已有的results.json。
如果正确修订了输入，需重新登记/更新经实际核验的路径与SHA-256，保留原稿；不能用更新哈希掩盖来源或科学内容变化。
输出目录必须不存在。来源文件按哈希复制到包内；正文来源、完整图页、裁切面板、配置均使用可移动相对路径。

- review.md：覆盖、未匹配组、图形QA入口、正文缺口和引文待核对入口。
- reported/：正文快照、observations.csv、evidence.csv、原复核状态，作者值保持原样。
- linked-estimates.csv：研究/比较/组/时点、所有正文context字段及状态/计数范围，另外保存图形估计和每侧可见性。
- figures/：各图原页、面板、校准、重新计算的估计及QA叠加图。
- evidence-audit/：正文与链接证据的逐页引文审计；文字匹配不代表语义正确。
- 链接审计使用独立record_type=linkages及L编号，对应关系在bundle.json的linkage_audit_records；不会覆盖同名原文字段。
- link-evidence.csv、linkage.json、bundle.json：链接证据、可重建清单、完整警告与文件哈希。

检查reported与digitized均值不一致、未知单位/实际分析n、重复估计、unresolved/excluded组、
source_unreadable/page_mismatch等审计状态。对于PDF图注，文字提取失败可能需要原页视觉复核，不能自动判为造假。
同一包移动后，可用linkage.json再次build到新目录，并用图形结果中的配置重新convert。

这个包始终analysis_ready=false。结构一致性无法证明选对土层、处理、年份或独立实验；读者必须据原文判断。
正式使用需研究者复核纳入标准、计数范围、共享对照、图形估计精度及统计依赖。

## 附件内容（V3.1可选）

已有V3.0附件绑定时，可按[附件内容指南](supplement-contents.md)用`add-candidates`添加同一论文的候选artifact。
build保留其完整读取来源链，在包内重新派生对照；V3.0登记仍是未解析的历史快照，最新读取scope和候选另外显示。
候选不会改写原observations、issues、图形估计或引文审计状态。移动包后仍可用包内linkage.json重新build。
