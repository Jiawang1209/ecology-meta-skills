# 开发日志

## 2026-11-04 B0：审核历史并建立持续goal

- 起点：干净的`codex/v3-supplements`，HEAD `e52eea3`；主工作分支切到`codex/v3.1-supplement-content`。
- 用户授权：创建/优化原生goal、使用subagents编排独立任务，按批开发→测试→commit，保留记录。
- 已核对六份历史plan、六份spec、八份阶段验收、README及关键汇总；完整索引见[路线](roadmap.md)。
- 原生goal已创建，范围与[GOAL.md](../GOAL.md)一致；统计综合等后续模块不自动扩入。
- 已并行完成历史审计和DOCX预读；PDF/嵌套ZIP预读发现实际包含可读PDF而非Excel。
- 初步科学边界：SOC相关系数不是SOC均值；森林土壤性质表不是Shannon表；S5中不明±不自动定SE；不要求五篇都有目标数据。
- 私有证据：work/v3.1-20261104/history-audit/、docx-scout/、pdf-zip-scout/。原V3.0文件不变。
- B0只改计划/路线/日志，验证本地链接、范围一致性、Git空白；生产回归基线在B1独立worktree重新运行。
- 本批提交主题：`docs: define V3.1 goal and batch development workflow`。
- 独立历史审查通过；本地Markdown链接检查无断链，`git diff --check`通过。

后续每批在此追加：基线/owner/文件范围、red→green证据、真实案例结果、审查发现与解决、未决限制及提交主题。
实际提交哈希通过该批Git记录及后续批次入口记录核对，不在尚未形成的提交中伪造自身哈希。
