# S1a：Europe PMC 有界检索 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development; TDD, unique evidence logs, one owner. No old extraction runtime/profile edits.

**Goal:** 从 S0 冻结协议执行可留存失败的 Europe PMC 分页检索，并在无网络时验证全部原始响应与衍生结果。

**Architecture:** 新 `epmc_search.py` 复用 S0 读取/契约/JSON/DOI 工具，独立 `search-run/1` 格式保存 API 请求、所有尝试和原始字节，不改变 S0 `search-capture/1`。CLI 不自动准备纳排决定、下载全文、声称科学完整或启动模型。

**Tech Stack:** Python 3.9+ 标准库 urllib/json/hashlib/time/datetime/unittest。

---

## Task 1：固定 provider、状态机和数据包

**Files:** Create `skills/ecology-literature-search/scripts/epmc_search.py`, `tests/test_epmc_search.py`。不修改 S0 三个已验收文件；新脚本可导入其 helpers。README/验收由 root 维护。RIS/正式 SKILL.md 另做 S1b，不在同一大文件硬塞。

CLI：

```sh
python3 skills/ecology-literature-search/scripts/epmc_search.py search --protocol /absolute/protocol.json --query-id epmc1 --out NEW_DIRECTORY
python3 skills/ecology-literature-search/scripts/epmc_search.py validate NEW_DIRECTORY --expected-sha256 EXTERNAL_RUN_SHA256
```

Python API 可用 `search(protocol_path, query_id, out, *, transport=None, clock=None, sleeper=None)`，测试 transport 注入必须在 run 中明确 `injected_test`，默认 `urllib_live`。clock/sleeper 用于确定性 deadline/backoff 测试，不伪造实际 host 模型调用。内部 response 类型和 replay helper 在测试先定义可观察接口，不做通用 HTTP 框架。

固定 endpoint `https://www.ebi.ac.uk/europepmc/webservices/rest/search`。query 必须存在且 provider=europe_pmc；strategy 原样发送，固定 `format=json/resultType=core/synonym=false`，从 `cursorMark=*` 开始。每页 `pageSize=min(policy.page_size, remaining_record_budget)`。这三个固定 adapter 选项和实际参数在 run 中明示；概念/日期元数据不被偷偷加入 query，限制作用仍需人工核对。cursor 不解析、不拼接到路径、不跟随响应中的 nextPageUrl。固定 core 提供元数据，仍允许缺 DOI/摘要。

明确保存逻辑配置与实际 wire 参数：pageSize 的预期回显为 int，synonym 的预期回显为 bool false；URL 中用字符串数字和小写 `false`。严格类型核对针对这些明确定义的预期类型，不能让 `True == 1` 混过，也不要求 JSON 回显的整数变成 URL 字符串。

urllib 的默认重定向须关闭；3xx 保留响应体并视为不可重试失败，不出站到其他 origin 或路径。本版 endpoint 固定，不靠网页 nextPageUrl 或重定向猜地址。

使用协议的九项 api resource_policy；源 protocol 原字节复制。一次只发一个请求；每次请求设置 timeout 为声明值和剩余 deadline 的较小者，响应有界读取，单页/总字节/records/pages/deadline 均可结束任务。超限响应可保留最多上限+1字节的观察前缀用于判定，明确 prefix/truncated，不冒充完整响应；计数和限额报告包含这一 sentinel 字节，不能把截断页解析成成功。min_interval_seconds 是本工具保守间隔，不是 provider 官方速率承诺。

总字节预算累计所有 attempts，包括429/5xx/部分响应和 sentinel；每次请求/重试前扣除已观察字节。max_pages 是逻辑页上限，重试不推进页号；max_attempts 按该页计，min_interval 对所有实际请求（含重试）生效。剩余字节为0就不再请求，前缀触限后立即停止，所以总 sentinel 超支最多1字节，必须显式报告。

QUALITY 实测补项：长检索式在每次请求参数中重复，会在 raw budget 合法时令 attempts.json 超过 replay 的32MiB限额。writer/replay 必须使用同一个固定32MiB元数据限额，在下一请求前预留实际逻辑/wire参数和有界固定字段/JSON数组开销；容不下则 bounded/attempt_metadata_budget，不发新请求、不截查询或游标。允许白名单响应头最多捕获4096字符前缀，超长须显式标明截断/原范围，不能把前缀当完整 Retry-After；保留实际 body/HTTP主状态和次要限额诊断。正常未截断 attempt 保持原有形状，既有小live包继续可重放。最终封存前的实际序列化大小还须核对，不能只扩大reader上限来掩盖writer无界增长。两个限额为本工具工程限制，不是provider官方限制。

所有生成JSON都采用相同canonical格式的流式有界写出/重放限额：attempts32MiB、records256MiB、search-run4MiB，避免先构造GB字符串再检查。若丰富provider元数据无法在当前adapter的衍生格式上限内表示，保留已取得原件和有界JSON前缀，写显式incomplete.output_limit（path/limit/written/body_scope），退出2且不返回成功receipt；validator拒绝此未封存结果。此适配器表示能力限额与九项检索策略预算分开，不能假装是科学排除或完整检索。正常HTTP/分页/策略预算失败仍输出可验证的闭合失败/有界包，不能借此改成静默丢数据。未截断普通包保持字节格式兼容。

输出至少含 `protocol.json`、`attempts.json`、`raw/attempt-000001.bin` 等响应体、`records.json`、`search-run.json`。run 严格 schema `search-run/1`，绑定 query_id、adapter版本/固定配置与 endpoint、协议/attempts/records pins、排序完整文件 inventory、开始/结束 UTC、尝试数、成功页数、报告 hitCounts、原始返回条数/规范化 occurrence 数/唯一 provider identity 数/未消费范围、终止原因、错误和状态。`human_reviewed=false/analysis_ready=false/coverage_assessment=pending_human_review` 固定保留。

所有 response（含 HTTP 失败/HTML/无效 JSON）先记原始字节，再决定解析。传输异常无 body 时也有明确尝试记录和空响应 pin。保存白名单 Content-Type/Retry-After/限速类头；不保存鉴权、Cookie 或全量未经筛选 headers。每次尝试含 UTC、页号/尝试序号、精确参数、HTTP status/null、可观测耗时、读到的字节/前缀范围、错误类别/重试原因。网络来源和时间为工具记录，不是经外部独立认证的事实。

原始响应须在 JSON 解析前写入本次独占输出目录；该目录在 terminal search-run.json 写入之前是 incomplete，不可当已封存包。正常可预见 HTTP/分页/预算失败应形成可验证的失败包。不可预见崩溃/中断保留已取得字节及诊断，不为追求干净输出删除请求证据；validator 对未完成包明确拒绝，重试新建目录。无效输入先于目录预留/联网检查。实时 I/O 使用增量有界读取与 deadline 检查，超时测量及任何可观测超支如实保留，不宣称操作系统级硬终止保证。

## Task 2：分页与错误的可重算语义

- 成功 JSON 最低有非 bool 的非负整数 hitCount、resultList.result 列表，以及实际 request 回显；核心回显 queryString/cursorMark/pageSize/resultType/synonym 与发送值严格类型一致。未知外部元数据可保留，不把 provider 的任意新增字段当可执行配置。每个 record 须有非空字符串 source/id，其他字段原样保留；occurrence 有 raw response SHA/页号/结果索引和稳定 ID，DOI 只给有限衍生键。不得无声丢掉无 DOI/摘要记录。
- 正常末页按缺少 nextCursorMark 判定；null/空串/重复/循环游标、空页仍带下一游标、计数类型不对、回显/identity 不符都为 anomalous，停止并保留证据。稳定报告数与累计唯一 identity 不吻合、跨页 hitCount 漂移或重复 identity 也不能标 exhausted。未消费的异常页保持原始字节及明确条数/原因，不自动筛除论文。
- 达 pages/records/bytes/deadline 且仍有下一页，状态 bounded；完整取完只是 transport exhausted，始终不证明科学检索充分。零结果且终止信号/计数相符可以 exhausted。不要把 max_records=1000 当成“全部只有1000条”。
- 仅暂时性网络错误、429、500/502/503/504 有界重试。每页最多 policy.max_attempts；400/401/403、查询/结构错误不重试。Retry-After 支持整数秒和合法 HTTP-date，过长/超过剩余 deadline 时停止并保留 `retry_deferred`；不无限 sleep。无效头记录诊断、使用有界 backoff，不跟随无限重定向。
- `search` 有效 exhausted/bounded 输出 JSON receipt 和状态，退出0；有效 failed/anomalous 同样保存包并输出 receipt，退出1；无效配置/协议/已有 out 等在请求前退出2，不联网、不留成功包。`validate` 对结构/重放有效的失败包仍退出0，报告其原始失败状态；不会“修复”成成功。
- 验证器从复制 protocol、attempts 和原始响应重算参数/游标/页序/计数/记录/终止状态，不联网、不执行保存代码。仅重填衍生 JSON/inventory 不能通过；可选外部 SHA 保证特定封存身份，不能用可编辑的自哈希认证整体来源。严格拒绝 extra/missing/symlink/路径逃逸及不支持版本。

状态优先级须在 search/replay 共用的 reducer 中固定：

1. 发请求前无足够 deadline/字节或明确需延期的重试等待，记 bounded（即使首个请求尚未发生），不是 failed/exhausted。
2. 已观察到不可重试 HTTP 3xx/4xx（429除外）/其他不可重试状态或永久传输错误，记 failed；同时保留任何前缀/超时限额副标志。
3. 其余响应被字节截断/读取 deadline 中断，记 bounded，不尝试把前缀当完整 JSON。
4. 完整成功响应存在结构、回显、身份、计数或 cursor 矛盾，记 anomalous；该矛盾不被同刻触及预算掩盖。
5. 完整有效页先登记所有可消费记录，再检查观察到的总 deadline；到期即 bounded，终页若恰好同刻收到也保留 terminal_seen/计数，而不声称在预算内穷尽。否则终页且计数吻合 exhausted；有后续页但其他预算不足 bounded。
6. 暂时错误需重试时先判断剩余 deadline/字节和 Retry-After 是否容许；不足 bounded/retry_deferred。资源允许但该页尝试耗尽则 failed，否则继续有界重试。

所有主状态保留相应次要诊断/限额标志；最大尝试、已收到终页与 deadline 同时出现的测试必须断言同一优先级。时间由实际或明示注入 clock 提供，不能把注入测试的时间称真实网络性能。

## Task 3：测试、真实小流量、审查和提交

- [x] RED：至少覆盖零/单末页/两页（含 opaque `+/=` cursor）、native query 不变、server echo 严格类型、缺 DOI/摘要、重复 identity/游标循环/空页带 cursor/hitCount漂移；保留每次独立日志。
- [x] RED：恰好记录预算仍带 nextCursor，pages/bytes/total/deadline/慢响应前缀；429后成功/Retry-After超限/5xx耗尽/403只一次/HTML200/坏JSON/错误对象/缺identity/响应超过请求pageSize；不能静默跳项。
- [x] GREEN：按冻结接口最小实现。补报错包可验证/已有out不覆盖/调用前坏协议不请求；移动离线验证；篡改原页/attempt/query/计数/记录并重填inventory仍拒绝；外部SHA错拒绝。
- [x] 跑新专项 normal及-S；重跑 S0专项和旧7项bundle（不改旧内核）；root适当完整回归。SPEC→QUALITY两阶段独立审查后才提交。
- [x] root实际小试跑：一条明确生态学 query，<=3页/<=30条；另以 `DOI:"10.1186/s13643-020-01542-z"` 单记录验证末页。全部真实 metadata/原始响应放 ignored work，保存 request/response/receipt 和移动重放。若访问失败记录失败，不改网络配置，不把mock当live。
- [x] README/路线/GOAL/日志/验收同步，说明仅此API与范围、索引变化/生态学覆盖/人工待审，不声称 WoS/Scopus/OpenAlex 已自动接入。按准确文件清单本地 commit，goal继续 S1b/S2。

依据：[Europe PMC REST](https://dev.europepmc.org/RestfulWebService)及[团队游标公告](https://groups.google.com/a/ebi.ac.uk/g/epmc-webservices/c/yG8kMl1R3cI)。root 前置形状探针已实测 DOI 单记录 HTTP200、API6.9、11111B、无 nextCursorMark，记录 `work/research-scale-20261105/api-probe-001/`；这不是本客户端验收，不替代上面的真实试跑。
