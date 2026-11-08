# 有条件采用 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement task-by-task. 已获用户批准，沿当前会话执行，不重复请求启动许可。

**Goal:** 来源事实与有条件分析采用分开，不依赖作者回复；用P02七项土壤指标主表验证。

**Architecture:** 入口短规则和现有按需指南，无新schema/解析/统计模块。现有有限兼容机制保存一个精确前版本；采用记录只在明确标记的研究展示层。

**Tech Stack:** Markdown skill、Python unittest/现有兼容清单、宿主artifact-tool Excel、源码/成品SHA保全。

## B0 基线与计划

- [x] 冻结603个已跟踪文件和323个科学原件/首封/旧交付；隔离worktree父002ddd8。
- [x] 旧skill跑三合成情景并封存原答案。第一情景只给来源n空白与描述用途，未交付采用n；技术重复反例和明确生物n均正确。作者回复已非旧版硬前提。
- [x] 运行 `python3 -B -m unittest discover -s tests -p test_raw_summaries.py -q`，确认旧45项通过。
- [x] 记录设计/计划、当前GOAL和README开发中，本地提交。

## B1 规则、兼容、行为

**修改范围**：`skills/ecology-meta-extraction/SKILL.md`、`research_pipeline/source-yield-workflow.md`、`research_pipeline/target-table-workflow.md`、现有`trusted_artifact_profiles.py`；新增一个有限前版本兼容测试，精确维护workflow/scope_groups/table_delivery三项历史断言。

- [x] 最先写 `tests/test_conditional_adoption_compatibility.py`。以实际父002ddd8的58个Git blobs作只读原字节、57/41/42清单为断言；当前与父指令差异只准SKILL.md；全部旧authority定义不变，恰50新增pair和1 creator；拒绝篡改/未知hash/子集/混搭。先运行见RED，不执行旧代码。
- [x] 入口加入来源重复数/生物分析n/分析采用n的区分并路由现有指南；现有指南给出条件采用字段、默认用途、反证处理、正常明确n路径和可读主表交付。V1/raw/target计划字段不变。
- [x] 最小增补精确有限兼容epoch，保留父registry原bytes；修订三处当前闭包/追加定义计数断言，不放宽旧epoch。
- [x] 运行新兼容及相关历史测试normal/-S，旧raw/target/bundle测试。实际命令：`python3 -B -m unittest discover -s tests -p 'test_*compatibility.py' -v`；同命令加 `-S`；对test_raw_summaries.py、test_target_table.py、test_skill_bundle.py分别normal/-S运行。
- [x] fresh行为读者只收同三题与更新skill，不收旧答案/隐藏rubric；第一题需提供明确的条件采用分支，第二题不得把技术n3变生物n3，第三题正常来源n3；如失败先保存再最小修订重测。
- [x] 独立SPEC先于fresh QUALITY审查，无阻塞后更新README/记录并本地提交。

## B2 P02和新主表

**真实输入**：原8文件、已有raw-v002、原86列表头；仅七土壤指标×两处理有条件采用n3，酶不采用。复验不称未见论文测试。

- [x] 两个fresh来源读者各自读原件和更新skill，保留源Repeat3、设计4、原生物n未知、14组成员/单位/Mean/SD来源及采用建议，先封存再比较。控制器另记采用执行者与理由，不改来源首封。
- [x] 新输出保存来源快照、精确14组分析采用记录和排除的酶边界。14个采用n=3不得变成14个新作者n，原均值/SD不计新增。
- [x] 使用宿主Spreadsheets技能、依赖定位器和单一新builder，创建v002。原86列/172表头、原20Mean/20SD保留；原40来源n格不填。第一表同页增加14行分析采用区和显著说明，列出n3的依据、假设、风险、默认用途及条件。
- [x] 保存XLSXfresh回读、各页预览并亲看；逐14组42原格、原20Mean/20SD、14采用n、40来源空n、源与采用身份和链接核验。保留完整raw包/两旧首封及新读稿，真正移出后重查来源/当前raw validate；不执行任何保存的旧producer。
- [x] 独立SPEC再QUALITY成品审查，修复后回验；记录收益/局限及本地提交。

## B3 收尾

- [x] README顶部、交付说明、GOAL和development-log反映最终事实；验证文档保存命令、回执、失败和最终路径。
- [x] 当前源码/完整bundle与选定复验通过；保护原件/首封/旧表及历史authority不变。父HEAD一致、根干净后本地ff-only整合；根71项及raw20组复验通过，不push。
- [x] 本地整合回执记录最终提交/保全/输出，原生goal最后状态以工具回执为准；交付主表、采用数与风险、测试及提交。
