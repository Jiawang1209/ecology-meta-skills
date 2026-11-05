# S0：冻结检索协议与离线记录 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development. Use TDD; root owns shared docs/commit. Do not change old extraction runtime, evaluator or trusted profiles.

**Goal:** 先提供可用的协议冻结和规范 CSV 导入/来源重放核心，作为后续 API/RIS/筛选/调度输入。

**Architecture:** 新脚本放在未来独立检索 skill 的 scripts 目录，S0 暂不注册 SKILL.md，README 明确实验 CLI 范围。当前可信验证器只解释数据，不执行包内保存的代码。原始 CSV/protocol 字节保留，规范化结果从保存原件确定性重算。

**Tech Stack:** Python 3.9+ 标准库 csv/json/hashlib/datetime/pathlib/unittest。

---

## Task 1：契约与 CLI

**Files:** Create `skills/ecology-literature-search/scripts/search_records.py`, `skills/ecology-literature-search/scripts/search_contract.py`, `tests/test_search_records.py`。实现者只写这三个文件。

公开 CLI：

```sh
python3 skills/ecology-literature-search/scripts/search_records.py freeze-protocol definition.json --out NEW_PROTOCOL_DIR
python3 skills/ecology-literature-search/scripts/search_records.py import-csv --protocol NEW_PROTOCOL_DIR/protocol.json --query-id q1 --source export.csv --out NEW_CAPTURE_DIR
python3 skills/ecology-literature-search/scripts/search_records.py validate NEW_CAPTURE_DIR
```

import 可选 `--searched-at UTC`、`--reported-hits INTEGER`；省略分别是 unknown/null，不以导入时间代替。validate 可选 `--expected-sha256 HASH` 锚定外部 capture.json receipt。命令退出 0 为工程有效，错误非零并给清晰诊断，stdout 成功 JSON 便于后续调度。

最小有效定义（原字节复制到 protocol.json）：

```json
{
  "schema_version":"search-protocol/1",
  "project_id":"synthetic-project",
  "version":"v1",
  "created_at":"2026-11-05T00:00:00+00:00",
  "research_question":"Synthetic test only",
  "concepts":[{"concept":"Synthetic exposure","terms":["Synthetic exposure synonym"]}],
  "eligibility":{"include":["Synthetic field experiments"],"exclude":["Synthetic indoor experiments"]},
  "outcomes":["Synthetic outcome"],
  "queries":[{"query_id":"q1","provider":"manual_export","database":"synthetic-index","platform":"synthetic-platform","strategy":"EXACT SYNTHETIC QUERY","limits":[],"date_field":null,"coverage_start":null,"coverage_end":null}],
  "resource_policy":{"max_import_bytes":16777216,"max_import_records":10000,"max_field_chars":1048576,"api":{"page_size":100,"max_pages":10,"max_records":1000,"max_response_bytes":10485760,"total_byte_budget":33554432,"max_attempts":3,"request_timeout_seconds":30,"total_deadline_seconds":600,"min_interval_seconds":1}},
  "supplementary_search_plan":"Not executed; synthetic engineering only",
  "human_approval_status":"pending_researcher"
}
```

严格顶层/嵌套键、版本、非空文本、唯一 query_id、合法日历日期/UTC；S0 provider 允许 manual_export 和 europe_pmc（仅登记，不声称可联网 search），其余 provider 拒绝或新版本再扩展。coverage 日期为空或 YYYY-MM-DD，开始不晚于结束；任一日期非空则 date_field 必须是非空字段/日期角色文本，无日期可 null。human 状态当前只允许 pending_researcher；冻结不造批准。数值字段拒绝 bool/nonfinite，JSON 重复键拒绝。

concepts 是非空列表，项严格为 concept/terms，terms 是非空非空文本列表。每条 query 的 limits 是列表，非空项严格含 expression/reason 两个非空字符串；不接受缺理由或简单字符串。date_field/coverage 是待研究者复核的声明，S0/S1 都不自动改写原样 strategy 或凭这些元数据宣称 provider 实际应用了过滤。

resource_policy 严格包含 max_import_bytes/max_import_records/max_field_chars/api。前三者为正整数（拒绝 bool），上限分别 16MiB/10000/1MiB；S0 实际导入必须遵守所冻结的更低限额。api 严格含示例的九个字段，均为正整数，只有 min_interval_seconds 允许 0；对应硬上限为 page_size 1000、max_pages 1000、max_records 100000、max_response_bytes 16MiB、total_byte_budget 64MiB、max_attempts 3、request_timeout_seconds 120、total_deadline_seconds 3600、min_interval_seconds 60。要求响应上限不大于总字节预算、单次 timeout 不大于总 deadline。S0 只冻结 API 预算，S1 才执行；这些是工程限额，不是官方 provider 保证。协议字段以版本化形式变更，不在已冻结定义上补填猜测。

CSV 明确固定列（不声称任意数据库导出兼容）：

```csv
record_id,title,doi,year,authors,journal,abstract,url
source-1,Synthetic title,10.1234/SYNTHETIC,2020,Author A,Synthetic Journal,,
```

保留所有列的原始字符串、重复记录/源 ID、缺 DOI/摘要和出版年词面；CSV BOM/CRLF/引号换行合法，坏编码/重复或未知/缺失表头、行宽不匹配清晰拒绝。全空行/空记录不得悄悄丢失（拒绝并给定位即可）。每条 occurrence 有基于完整 raw SHA 与 record 序号的稳定 ID、CSV record 与物理行范围定位；源记录 ID 不充当全局论文/实验 ID。有限 DOI 衍生键保留 raw：剥离明确 doi:/doi.org resolver 后缀文本不乱删标点，casefold；多个/无效 DOI 保持 unresolved/null 与诊断，不选一个猜测。日期 year 原样保存，不补 1 月 1 日。不得科学筛选或自动去重。

capture.json 至少绑定 schema `search-capture/1`、kind manual_export、protocol/源/records pins、query_id、实际 captured_at、声明 searched_at/unknown、reported_hits/null、实际 occurrence_count、coverage/manual_export_unknown、human_reviewed=false、analysis_ready=false、明确 limits/limitations 和完整文件 inventory。输出包含原始 protocol.json、raw/export.csv、records.json 和 capture.json；inventory 覆盖前三者，capture 自身用外置 receipt。有效返回含 capture 路径/SHA/bytes。只允许固定相对路径，不保存原本机绝对路径/鉴权/其他资料。

读取硬预算：CSV <=16 MiB、最多10000 records、每字段 <=1 MiB 字符数；同时遵守 resource_policy 的更低导入限额。协议定义 JSON <=1 MiB。错误说明触及的界限。这些是工程限制，不是数据库上限。

## Task 2：RED→GREEN 与真实行为边界

- [x] 先写至少覆盖下面不变量的测试并运行记录缺实现 RED；CLI 和最小 Python API 根据测试定义，避免大而全框架。
- [x] 正常 freeze/import/validate，原始字节/来源记录/缺失信息不变；searched_at unknown、reported_hits null，与 captured_at 分开。
- [x] 引号多行/BOM/Unicode、重复源 ID、无 DOI/无摘要仍保留；稳定 occurrence 身份与物理行范围正确。
- [x] 同一 raw+protocol+参数重新导入的 records 稳定；运行时间可以不同但不得覆盖原目录。
- [x] 非法协议/日期/重复 query、未知键版本、bool 报告数、负数、坏 CSV/表头/编码/空行/预算均拒绝；不留貌似成功输出，已有输出/原输入不变。
- [x] 非空 concepts/同义词、具理由的非空 limits、非空日期角色与范围、低于硬上限的自定义导入预算要有正例；漏理由/日期角色、预算 bool/未知键/零负/超硬上限/timeout 和字节相互矛盾要有反例。不能只用空列表掩盖字段遗漏。
- [x] 所有来源文件/中间目录 symlink、路径逃逸、extra/missing files、protocol/raw/records 篡改拒绝；即使手工重算 inventory 仍必须从 raw/protocol 重算结果发现伪造的衍生记录。
- [x] 整包移动到仓库外、无网络/Git/PYTHONPATH、标准库 `-S` 仍验证；saved script/README instructions 不执行。
- [x] 跑 `python3 -B -m unittest discover -s tests -p test_search_records.py -v`、同命令加 `-S`，保存每次唯一日志；新旧 bundle 7 项仍通过。涉及旧内核的代码为零，root 在 S0 完成后跑全量适当回归。

## Task 3：审查、记录、本地提交

- [x] 实现者完成并冻结源码后，独立 SPEC→独立 QUALITY；任何修改修复后复审。
- [x] root 更新 README/路线/开发日志和 S0 验收，明确 API/RIS/自动筛选/完整检索 skill 尚未实现。
- [x] 检查文档链接、`git diff --check` 和旧 skill/evaluator/registry 无变化；按精确文件清单本地 commit，保留所有 RED/失败/首稿，不 push。
- [x] S0 完成直接进入 S1 具体计划与实现，整体原生 goal 保持 active。

S0 执行结果：24专项normal/-S通过，完整583项通过477.180s/0skip，独立SPEC/QUALITY PASS。两类边界失败和修复、68条独立CLI探针及实际3条示例移根保存，见[验收](../../validation/2026-11-05-search-records.md)。无SKILL baseline场景已通过，不虚构技能带来的改进。接着S1a，原生goal active。
