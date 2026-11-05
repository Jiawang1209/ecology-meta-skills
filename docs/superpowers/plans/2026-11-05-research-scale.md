# 检索与千篇提取复核 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement each batch. Steps use checkbox (`- [ ]`) tracking. Root coordinates and commits; one production owner per batch.

**Goal:** 交付可追溯检索、持久分批提取/封存复核及工程规模/行为验证，保持科学人工门槛独立。

**Architecture:** 新检索组件与外层调度先放在旧 extraction runtime 之外，通过固定协议、来源 pins、B1/B3 和不可变 receipts 连接。S0/S1a 后优先本地 L0/K0/L1/L2，再继续检索导入/筛选及规模队列；本地入口不依赖搜索。L1/L2 对旧核心的必要扩展先登记兼容及完整传递闭包，之后 Q0 复用该已验收契约；最后精简入口、行为与真实示例。

**Tech Stack:** Python 3.9+ 标准库 JSON/CSV/urllib/hashlib/sqlite3/unittest，实际宿主 subagent 工具；沿用 macOS/Linux 和可选 Pillow/Poppler 范围。不强绑模型 API、云队列、Docker 或 Kubernetes。

---

## 执行约束与分批台账

优先级更新：当前 S1a 按原范围收尾，随后优先 L0→K0→L1→L2，S1b/RIS/独立检索入口和 S2 保留。见[本地库设计](../specs/2026-11-05-local-library-design.md)。用户不需要先搜索才能解析已下载文件，也不假造网络来源链。

[设计](../specs/2026-11-05-research-scale-design.md)是总范围；S0 的可执行细节见[首批计划](2026-11-05-search-records.md)。后续各批在依赖冻结后补写同目录的独立具体计划再写代码，不在总计划中预造尚未验证的内部 API。

每批工作流固定为：记录起点/owner/文件边界 → 新测试 RED → 实现 GREEN/必要回归 → 独立 SPEC → 独立 QUALITY → 验收/README/日志 → 本地 commit。失败日志和首稿保留，追加修复记录。原生 goal 在所有工程项结束前保持 active，不因单批完成而关闭。

- [x] P0：旧 GOAL 原字节归档，新 GOAL/README/路线/开发记录、设计及计划；基线 80347b9，独立检索/规模只读审查，新工作区已有 7 项包基线通过。S0 契约漏项经独立规格审查修复并复审，P0 SPEC/QUALITY PASS；整体 goal active。
- [x] S0：严格协议/CSV 导入/原始字节与字段定位/可移动完整核验；未知检索日期/报告数不猜，保存完整 occurrence。583全量/24专项、独立SPEC/QUALITY与3条合成示例移根通过，详见[S0验收](../../validation/2026-11-05-search-records.md)。
- [x] S1a：有界Europe PMC/失败与原始页面、预算/共享replay，39专项/622全量/独立双审、两轮真实1+30条metadata与移动重放通过。详见[S1a验收](../../validation/2026-11-05-epmc-search.md)。
- [ ] S1b：受限RIS、独立检索skill/forward验证、完整发布包接入；在本地优先批次后继续。
- [x] L0a：本地明确根只读清点/预算/格式线索与来源核验/迁根，43专项/665全量及独立双审通过，见[验收](../../validation/2026-11-05-local-library-inventory.md)。
- [x] L0b：显式文件/paper/角色配对，保留未分配/缺件/冲突，原文件不改；33专项/698全量、独立双审/迁根/缺件CLI与1000合成来源配对通过，见[验收](../../validation/2026-11-05-local-library-mapping.md)。
- [x] K0：完整runtime/creator/archive兼容登记，原582/54/4保留，新增113/16/1；8+33-S+7-S、706全量、独立双审和四条实际迁根通过，见[验收](../../validation/2026-11-05-local-library-compatibility.md)。
- [x] L1a：最终normal750/-S750（46可选skip）、新actual/旧路线/完整包迁根及独立SPEC/QUALITY PASS；Q1/Q2关闭，按本批本地提交交付，见[验收](../../validation/2026-11-05-local-library-pdf.md)。
- [x] L1b：A+B1及必做PDF成员B2已本地提交并验收（B2提交6fcef0c）。804普通/804无site（46可选Pillow skip）、真实PDF合成ZIP包装、完整包/迁根/19历史路线及独立SPEC→freshQUALITY PASS；本地来源不伪装HTTP下载。见[验收](../../validation/2026-11-05-local-library-archive.md)。
- [ ] L2：本地候选provenance/严格数字与统计身份/映射/复核/新数据版/导出；必须有实际typed闭环，notes不能改名冒充候选，人工H独立待完成。 L2a[具体计划](2026-11-05-local-library-candidates.md)已完成工程验收：修复后828双模式、1真实候选2provisional数值字段、独立AI复核/JSON及CSV/当前包迁根、SPEC002及QUALITY002 PASS，见[验收](../../validation/2026-11-05-local-library-candidates.md)；L2b ZIP/表格typed和跨claim接入保留后续，不提前完成整项。
- [ ] S2：重复分组只输出候选与冲突，不删源；独立题摘/全文决定/更正/计数；显式选定 report+来源文件到 B1 的桥接，不自动按题目归并 study。
- [ ] Q0：全局冻结 project/registry/protocol/split/规则与来源 pin；有界 B1 批次，验证全局 split 在单批的合法子集绑定，错配/跨批身份变化拒绝。
- [ ] Q1：持久调度、独占领取、预算预留、复核积压与字节上限、停止 producer 后恢复、封存包和复核差异记录。SQLite 如用，删除/损坏可从权威记录重建；缓存不能替代来源真实性。
- [ ] Q2：1000 明确 synthetic 的任务/故障/恢复/计数守恒/内存和磁盘测试；20/50 批次对比，实际小 host 并发证据与串行/并行指标分开，不从执行模拟推断模型吞吐。
- [ ] B：先冻结当前完整 runtime/creator inventories，再缩短入口/拆分批量、评价、人工包参考；既有 V1/V2 可信重放、bundle 资源白名单、入口与示例独立使用全部回归。
- [ ] C：固定正/负触发、路由、来源/未知值、模式、任务完成、恢复行为案例；保存 JSONL trace/实际输出；token 不可得写 unknown；评测集 dev/held-out 与实际暴露分开。
- [ ] D：真实来源/研究目标明确的有界 typed 候选→决定→导出示例；材料不支持时保留缺口另选可支持案例，不把 notes 改名为 typed 候选，不伪造 H。
- [ ] F：完整回归/必要无 site-packages 检查、关键历史实际包重放、发布包与 CLI 移动、最终独立源码/证据审查；README/GOAL/路线/日志同步，本地提交，工程满足后才 complete 原生 goal。

## 全阶段必守验收

- 查询/纳排/协议和来源版本固定，后续修改有新版本和理由；不能看完结果再悄悄删除困难论文或重写 split。
- 每个请求/导入/任务和失败可追溯；新建输出拒绝覆盖；未读/部分/失败、未审、待人工与成功按原语义保留。
- 单写者与当前宿主最多三个实际子 agent；没有工具时诚实串行，不能用 Python 脚本模拟并行后声称实际 host 运行。
- 工程输出不自动 analysis_ready；实际人工/科学 H 独立 pending。原始论文/附件、旧 V3 历史及首稿不改不删，不自动 push/install/deploy。
