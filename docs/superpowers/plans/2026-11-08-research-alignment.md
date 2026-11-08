# 检索、研究身份与目标表对应 Implementation Plan

> **For agentic workers:** 使用 superpowers:subagent-driven-development 分任务实施与独立审查；主 Agent 单写开发记录、打包清单和提交。用户已批准上位提案，本计划细化其第一阶段，不再次请求批准。

**Goal:** 用现有检索记录和来源绑定数据，检查已知论文召回、显式报告/研究对应以及目标表单元格适配，交付主表和可读缺项。

**Architecture:** 新增两个小工具：检索 skill 内的 search_audit.py（召回、身份）和完整包的 research_pipeline/target_table.py（目标对应）。复用现有 CSV/RIS/EPMC 回放与 V1 校验；不修改旧 producer、来源记录或封存结果，不新增第三个 skill、数据库服务或分析功能。

**Tech Stack:** Python stdlib、unittest；真实交付复用已有可用的表格运行时生成并检查 Excel，不新增 Excel 引擎。

工作树：`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-alignment-20261108/worktree`。证据与真实产物：其同级 `evidence/`、`validation/`、`outputs/`，不提交私有论文。

## B0 — 范围与基线

- [x] 原生 goal、干净父版76f0a47、隔离分支codex/research-alignment。
- [x] 冻结587跟踪文件及上次Chen案例716文件哈希；现有search_records 24项基线通过。
- [x] 写入本计划、GOAL、README和日志后本地提交。

## B1 — 检索召回与报告/研究身份

**Files:** Create `skills/ecology-literature-search/scripts/search_audit.py`, `tests/test_search_audit.py`, `skills/ecology-literature-search/references/search-audit.md`；只读复用 search_records/ris_import/epmc_search。

- [x] 先写并运行失败用例：已知DOI召回/未召回、题名相同DOI冲突、题名候选不算确认、多来源重复不增加已知论文分母、来源损坏拒绝；身份同DOI不自动同研究、possible不并组、多报告共享/一个报告多个研究、证据缺失拒绝、重复输入ID拒绝、已有输出不覆盖。
- [x] `recall --input INPUT --out NEWDIR`：input含 `captures:[{adapter:csv|ris|epmc,directory,receipt_sha256}]`、`known_reports:[{report_id,doi,title}]`。验证原捕获包及外部receipt，离线重放；精确规范DOI命中仅称identifier_match，题名候选及DOI/题名冲突分列；空DOI保持候选，不依标题合并。输出原输入副本、recall.json、可读recall.csv与限制，不声称系统综述召回率/全文可得或资格成立。报告实际捕获状态/截断限制，不联网。
- [x] `identity --input INPUT --out NEWDIR`：input含 `reports:[{report_id,doi,title,study_links:[{study_id,status:confirmed|possible,reason,evidence:[{path,sha256,locator,quote}]}]}]`。显式link多对多；证据路径相对于输入文件，校验存在和SHA并复制到结果；confirmed仅是有来源的AI/用户声明，不是实验独立性认证。无link输出unresolved；分别列报告数、明确研究ID数、可能关联，不把未分配当单独实验。相同DOI多报告或不同DOI共享study不自动改动，输出冲突提示。不同status的重复report-study拒绝。保留一报告多个研究、研究共享多报告；不改screening登记。
- [x] 最小实现后运行 `python3 -B -m unittest discover -s tests -p test_search_audit.py`，审查规格后质量，记录实际结果，README及日志更新后提交。

## B2 — 目标表对应与缺项

**Files:** Create `research_pipeline/target_table.py`, `tests/test_target_table.py`, `research_pipeline/target-table-workflow.md`。

- [x] 先写并运行失败用例：原始mean/SE正确映射；SE→SD不得填；TDN→DON不得填；边际→联合组不得填；单位不同无转换不得填；未知n与中心身份仍空；缺映射不漏格；重复映射/未知ID拒绝；输入与已有输出保持。
- [x] `python3 -B -m research_pipeline.target_table build --dataset V1 --plan PLAN --out NEWDIR`：复用extraction.validate(check_files=True)。plan含 `rows:[{row_id,label,study_id,comparison_id,group_id,timepoint_id,summary_level}]`、`columns:[{column_id,label,outcome,statistic,unit}]`、`mappings:[{row_id,column_id,observation_id}]`。statistic仅mean/sd/se/median/central_statistic/analysed_n；不支持n别名、design_n或自动换算。每格核对四元组、group_summary_level、outcome原文值、统计键与单位；不满足或字段未知则空，记录候选原值和原因；确认结构不等于确认语义。
- [x] 输出主表CSV（请求列顺序和单位行，行ID/组标签在前）、同序JSON数值视图、逐格gaps.csv与来源/evidence；从输入和原件复制创建可移动新包，来源相对链接。保留空行/空列/未知，summary仅统计已映射/空格，不叫analysis_ready。对不兼容值不改原V1；不推断单位等价与统计身份。

实际材料补充：人工模板g/kg与原文g kg−1/g kg-1仅书写不同，允许每列可选`unit_aliases:[{source_unit,reason}]`作已核对同维度/同基准声明，记录原单位、目标单位与理由，不计算或默认换算；无声明的差异仍空。不能用此声明跨gSOC/g土等分母，科学合理性须回源检查。此补充由当前真实单位差异触发，不扩大到通用单位系统。

计数列约定：`analysed_n`目标显示单位固定`n`，实际count_unit与scope随单元格保留，不比较指标浓度单位。人工模板未注明Urease单位，允许目标`unit:null`表示未定；对应值继续空且保留原因、原值和该列，不造单位、不丢整张表。
- [x] 先实现单元格对应，测试通过后做独立规格/质量审查；README/日志更新后本地提交。

## B3 — Skill接入与完整包

**Files:** Modify `tools/build_skill_bundle.py`, `skills/ecology-literature-search/SKILL.md`, `skills/README.md`, `README.md`；仅在未纳入历史指纹的按需参考中补取数路由，避免改旧运行时/信任注册表。

- [ ] 新命令/参考进入完整包；在便携包内实际执行两种新工具的帮助与离线示例；有针对性增加bundle测试，不改硬编码历史authority。
- [ ] 用户启动模板说明目标表/已知文献为可选；本地论文不需补造检索。搜索缺口不自动触发全量策略变更或下载，身份疑点不自动排除。
- [ ] 新模块 + 既有search_records/epmc/RIS、bundle和原提取选定回归；不运行会执行封存producer的广兼容脚本，不以局部测试叫全量。通过后提交。

## B4 — 真实论文与可读主表

- [ ] 至少用Chen2019和另一篇本地真实论文；从原件首页核对DOI/题名，读取方法核对study范围。保留Chen旧结果回归；若复用旧值如实标注，不把重导出叫新盲提取。
- [ ] 从真实既有捕获包核对已知论文召回，必要时仅一次有界实际查询保存真实响应/失败；已知集仅定位漏检原因，不宣称总体召回率。为本地缺失文献保留待补/未命中，不强造命中。
- [ ] 用Chen来源数据和目标表构造正常映射以及TDN/DON、SE/SD、边际/联合和单位负例；真实来源身份用explicit及unresolved/possible例展示能力边界，不能用虚构关系当科学发现。
- [ ] 优先交付新Excel主表（保留本次要求列顺序、单位、实际分组）、简明缺项及研究身份/检索说明；检查存储值、公式/链接、回读和渲染。未知仍空，不追求填满。
- [ ] 独立成品复核，写 `docs/validation/2026-11-08-research-alignment.md`；更新GOAL/README/日志，分批提交；重新验历史哈希，干净根目录按预期父版快进，本地验证后关闭goal。不push，不删旧工作树。
