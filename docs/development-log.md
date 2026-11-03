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

## 2026-11-04 B1：有界清单与来源重放

- 入口：B0 `e090d41`；唯一owner `b1_implementer`，独立worktree `codex/v31-b1-contents`；主流程按固定3文件集成。
- 新增 content_inventory.py、supplement_contents.py、test_content_inventory.py；V3.0登记保持unparsed，不改原文件。
- RED：21项因缺模块失败，另保存根归档未按哈希命名的失败；GREEN：26项新增测试通过。
- 主流程集成全回归：146 tests OK，46.080s，证据 work/v3.1-20261104/b1-integration.log。
- 5份真实清单共11节点：三篇ZIP→DOCX、一篇ZIP→PDF、一篇ZIP→ZIP→PDF；原V3的50个登记/资产文件哈希不变。
- 5份final及5份moved-check均离线重放通过，复制的registry/asset逐字节相同；失败测试覆盖路径、重复、加密、symlink、CRC、篡改、预算、深度和拒绝覆盖。
- 规格审查 b1_spec_review、随后代码审查 b1_quality_review 均通过；审查文件哈希与最终owner版本一致。
- 证据：work/v3.1-20261104/b1-report.md、b1-spec-review.md、b1-quality-review.md、b1-trials-final-summary.json。初轮/失败输出保留。
- 限额约束内容检查/归档扩展，不是整个进程内存或V3来源快照大小上限；原V3 validate会先读取源资产。原子发布支持macOS/Linux；登记资产须为内部相对路径，旧包中跨目录asset引用不能直接作为inventory输入。
- 尚未读科学内容；B2继续。提交主题：`feat: inventory supplement contents with bounded provenance replay`。
