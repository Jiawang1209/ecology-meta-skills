# V1 Paper Extraction Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement task-by-task. Independent skill trials and review use superpowers:writing-skills and superpowers:requesting-code-review.

**Goal:** 交付可试用、可追溯的生态学正文与表格数据提取 skill。

**Architecture:** 一个可移植 skill 目录，说明与数据契约指导 agent 阅读论文；Python 标准库 CLI 负责来源登记、结构检查与导出。抽取与科学判断由 agent 和研究者承担，校验器只验证机械约束。

**Tech Stack:** Markdown、JSON、Python 3.9+、unittest；无网络与 PDF 引擎依赖。

## Task 1: 建立行为基线

- [ ] 以 tests/fixtures/synthetic-paper.txt 和研究问题独立试跑，不提供 skill 或标准答案。
- [ ] 保存基线响应，记录真实出现的问题，避免编造失败或准确率。

## Task 2: 先测后写可移植数据工具

- [ ] 在 tests/test_extraction.py 用 subprocess 调用尚未存在的 CLI，验证 init 生成可校验草稿且拒绝覆盖、register-source 登记文件并记录哈希。
- [ ] 为有证据的统计量通过、无证据数值拒绝、无效引用拒绝、未知误差保留而不猜测、缺失数据保持 null、哈希更改拒绝和导出写入新目录编写测试。
- [ ] 运行 python3 -m unittest discover -s tests -v，确认因功能缺失而失败。
- [ ] 实现 skills/ecology-meta-extraction/scripts/extraction.py 的 init / register-source / validate / export，使上述测试通过；命令均使用 argparse --help 说明参数。

## Task 3: 编写 skill 与参考契约

- [ ] 生成 skills/ecology-meta-extraction，编写 SKILL.md、references/data-contract.md、references/ecology-coding.md、assets/protocol.example.json 和 agents/openai.yaml。
- [ ] 明确字段级证据、实验单位、独立性、误差类型、缺图缺附件、研究方案确认边界。
- [ ] 采用来源已核对与人工已复核两种独立状态，所有输出保留未解决事项。
- [ ] 编写根目录 README.md，提供项目简介、当前能力、快速试用和分期路线；不自动全局安装。

## Task 4: 独立试跑与交付

- [ ] 让独立 agent 按 skill 处理同一模拟文献，输出到临时目录；检查实际 JSON、定位证据和校验结果。
- [ ] 对已观察到的问题补充测试并修正，保留基线和试跑的适用范围说明。
- [ ] 运行 skill-creator/scripts/quick_validate.py、全部 unittest、示例校验和示例导出；检查 git diff --check。
- [ ] 独立代码审查并处理重要问题，写入 docs/validation/2026-11-02-v1.md。
- [ ] 将已验证文件提交到本地功能分支，报告状态和局限；远程创建与推送不在本次任务中执行。
