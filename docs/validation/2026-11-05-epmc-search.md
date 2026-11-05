# S1a：有界 Europe PMC 检索验收

起点9aa7f3f，期间按用户澄清单独提交本地优先设计ea73400；生产owner仅新增epmc_search.py/test_epmc_search.py，S0/旧提取核心/evaluator/profiles不改。实际代码最终hash b743ec3089fad51cfcea2c01013a0e74737894ff22e6200a9d02e57bc4578151，tests 346794bd5bac95092d19e6041ff041bbd26c5a77f431edf5854695fb5cc99492。

## 功能与边界

固定Europe PMC endpoint/core/json/synonym=false，原样query及opaque cursor、严格typed echo、所有响应/失败/前缀在解析前保存。九项API策略预算、瞬时错误/429/指定5xx的有界重试与Retry-After、3xx不跳转、终页/计数/重复/异常有共用reducer。data-only search-run/1完整文件集/pins/计数/衍生记录离线重放，外部SHA锚定特定身份，不自证网络来源或人工身份。

长请求元数据额外受固定32MiB台账限制：下一请求前预留精确array增量及有界header/固定开销，容不下则bounded/attempt_metadata_budget；不裁query/cursor。header<=4096字符前缀，截断有显式marker，不将prefix Retry-After当完整头。最终JSON同格式流式限额attempts32MiB/records256MiB/run4MiB；无法表示的超大衍生metadata保留原件/有界prefix及incomplete.output_limit，退出2、不封存成功。正常HTTP/分页/策略失败仍为可验证失败包。

CLI search有效exhausted/bounded退出0，failed/anomalous退出1但保存包，坏输入/未封存错误退出2；validate可对结构有效失败包退出0并保留失败状态。所有输出human_reviewed=false/analysis_ready=false/coverage_assessment=pending_human_review。没有全文下载/模型调用/RIS/自动筛选/检索SKILL注册或发布包更新。

## 失败、修复与最终测试

- 最初模拟专项通过24项，独立SPEC仍发现并实测四缺口：解析耗时跨deadline仍exhausted；EOF恰到deadline丢完整终页；unique>hitCount被页预算掩盖；顶层pin.bytes容忍float。原FAIL/probe保留，新增实际RED修复后28项通过。
- SPEC v002另发现failed/anomalous遗漏最终观察到的deadline次诊断；新增RED2例、最小修复后30项通过，v003 PASS。
- QUALITY原始有效984350B协议/18页仅17.7MB raw，却产生35.4MB attempts.json，search宣称exhausted而自身validator32MiB拒绝。原坏包及SHA不改；共享metadata预留/前缀头/actual accounting修复后同输入在第17请求前停止，16records/31473455B台账、bounded/attempt_metadata_budget并离线通过。追加流式衍生JSON cap/不封存prefix检查，不靠无限调大reader限额。
- 最终39 tests普通3.317s、隔离3.820s；独立SPEC v004 normal/-S各39及原六回归、header/前缀/大query复测PASS；独立QUALITY v002 normal/-S各39及原坏输入/最坏JSON转义headers/Retry-After/计账/输出prefix探针PASS。
- 主流程早期611项基线全量481.394s通过（不是最后新增11项）；最终版本另跑**622 tests OK，468.577s，0 skip**。两轮完整日志及全部原始RED/失败/复审保留在work/research-scale-20261105/s1a-evidence/，没有把早期基线冒充最终版本。

## 两轮真实小试跑和移动

live001用先前1f60837b快照，live002用最终b743ec30，各仅同一工程协议的两个query：DOI终页和`"nitrogen addition" AND grassland`，无OA/语言/日期隐式限制。每次<=3页/30条/20秒请求/120秒总预算，实际均4次请求；正式研究方案/检索充分性未批准。

最终live002：单DOI 1条/1页/11112B，exhausted、terminal_seen=true、1.494s；生态query hitCounts=[1006,1006,1006]，3页/30唯一记录/188319B，bounded/max_pages、terminal_seen=false、7.117s。实时索引会变化，这些只描述该次观察。HTTP已取完某query不等于找到全部合格生态研究，metadata不等于可用全文。

最终外置run receipts：DOI cd3cbf9c11e3522007d987278b93c6ca9f867ee54b7588b033821c56ddfa0054/2396B；生态b61cc003cce0ce6ecde238f2faaa64ee3c26ff454aa7f4f14d5004c3dca4e490/2721B。两轮12+12文件复制迁根、当前三脚本副本、无Git/PYTHONPATH/外部工具PATH、`-E -s -S`离线重放退出0，原始与复制哈希一致。live001首次原件/receipt同样由最终代码重放，未编辑以过检查。

数据与receipt在s1a-live-001/002，迁根与当前trusted代码身份在s1a-moved-001/002；只提交工程协议示例，不提交真实metadata/论文。helper S0两个源码hash与之前相同。没有push/远程CI/全局安装/配置改动。整体goal active；下一批优先本地L0a清点，再配对/兼容/PDF/实际候选复核，检索不作为本地入口前置。
