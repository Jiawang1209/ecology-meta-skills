# 六项改进实施计划

**Goal:** 完成已批准六项改进并逐项合入本地 main。
**Architecture:** 保留原生契约、历史参考与只读验证；新增显式诊断，绝不把未知转为科学认证。
**Tech Stack:** Python 3.9+ stdlib、unittest、现有 R/metafor、Poppler/Tesseract。

每项执行：新增可观察行为失败用例 → 确认失败 → 实现 → 专项及关联回归 → SPEC/QUALITY复核 → 提交（2026-12-08 +0800）→ main fast-forward → 合并后回归。使用隔离工作树和独立任务读者/审查者。远端不写入。

- [x] 1. `benchmarks/scientific_behavior.py`、`tests/test_scientific_behavior.py`：新增可重放的显式 extraction_only 评测范围及事实/身份/采用分区；旧默认评分保持。覆盖错误组别、身份碰撞、错误采用、参考未知、归档移位。
- [x] 2. `.github/workflows/ci.yml` 与工具测试 runner：纳入 `test_meta_smd_r`、真实PDF/OCR工具测试和关键 skip 检测。实际运行 runner，包括故意 skip 的失败用例。
- [ ] 3. `research_pipeline/summary_tables.py` 的显式 v2 配方、工作流与测试：复用原生DOCX/PDF证据读取，统计身份需完整词面支持，单位/统计/n逐字段限定组/时间/背景/指标范围，拒绝矛盾声明和借用邻组统计；旧v1结果保留，未知不补造，完整移动重放与portable验收。
- [ ] 4. 新真实材料 benchmark：冻结来源、目标及暴露登记，独立源读与复核；保存错误、修订、不可读和未知；可复现计数，不声称人工金标准。
- [ ] 5. `review_project.py`、项目工作流和测试：产物关联的明确检查，来源字节/父包锚点对不上则报告不一致，无证据保持未评估。跨项目混链、正常链、篡改与迁移测试。
- [ ] 6. `README.md`、`skills/README.md`、历史与验收导航：四入口及最短启动，去除当前/历史口径冲突；归档原全文；核查全部新本地链接。

最终：联合新专项、相关科学行为/项目/交付/portable 回归；实际R；工作树和main提交相同且干净；每项提交双日期为12月8日。实际执行记录写入 `docs/validation/2026-12-09-six-improvements.md`，保留未验收内容。
