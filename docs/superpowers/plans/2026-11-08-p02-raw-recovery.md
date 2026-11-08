# P02原始行描述汇总 Implementation Plan

> **For agentic workers:** 使用superpowers:subagent-driven-development分离源码实现、来源独读、SPEC与fresh QUALITY；root独占计划、日志、README及提交。用户已批准边界，直接执行。

**Goal:** 从现有P02原件取回186目标格的可审计描述均值与SD，实际计数而不预设成功。

**Architecture:** 只改raw_summaries与其测试/已有source-yield指南，复用有界PDF/DOCX/XLSX读取；旧契约模式字节回放不变，新字段显式可选。核心xlsx读取器和SKILL入口不改，无新模块、依赖或schema家族。

**Tech Stack:** Python3.9+ stdlib、既有Poppler读取、宿主artifact-tool制表；无效应量/统计综合。

父ca5073b；分支codex/p02-raw-recovery，工作区work/p02-raw-recovery-20261108/worktree。同级保留原件、独立首封、RED/GREEN与成品；不提交论文原件。

## B0 基线与任务冻结
- [x] 原生goal开启，600 tracked和1411历史case文件SHA冻结，复制正文/全部6附件到E/R独立输入；raw28项基线通过。
- [x] [设计](../specs/2026-11-08-p02-raw-recovery-design.md)确定可选块/文档时间与格式窄识别，README/GOAL/开发记录同步，本地提交。

## B1 TDD实现和代码复审
- [x] 写手工正反例先RED（块标签多层/越组、错页/引文/时间文字、格式padding与缩放拒绝），再最小实现GREEN。
- [x] 旧合法summary/inspection逐字节回放；原source/readings警示不改；新结果保留来源绑定/精确词面、analysisn与条件SE不自动补。
- [x] new/old raw、XLSX、源读取与完整bundle选定回归，SPEC后fresh QUALITY，必要修改留首失败。
- [x] 更新指南/README/日志，B1本地提交。

## B2 原件独立验证与真实产出
- [x] fresh E/R只见本篇8原件及空白目标，独立发现成员/锚点/方法时间/单位与统计计算；首封后才比较，不称未见论文测试。
- [x] 通过当前实现新recipe汇总并和独立oracle逐成员/精确词面/mean/SD比；分组/时间字义、底物/分母与3×8层级另来源复核；未解不靠多数票强配。
- [x] 明确20目标序列中实际能产出多少、其余为何空白。186格不等于186均值；所有派生analysisn/SE未知。
- [x] 更新README/真实验证文档/日志，本地提交。

## B3 主表验收、本地整合
- [x] 新P02 Excel先保留原86列2实际组，描述均值/SD有来源类别与用途限制；简明增量缺项和精确原值/成员/来源可追查。
- [x] 保存后回读/重算/渲染/原生链接/单位行检查；完整raw结果/来源外移当前代码验证；新独立成品复核，旧Excel与首封hash保护。
- [x] 文档提交，干净父版快进、根目录受影响复验、actual integration receipt、原生goal关闭；不push/安装/清理旧材料。


实际验收：20描述mean+20原始行SD，n/SE皆未知；完整raw包及103文件输出外移current113payload工具包重放通过。主表172headers/40数值/40空n/原始精度/链接及fresh成品315检查通过；旧1411case、当前76reader文件不变。Git本地快进/根目录复验和原生goal实际关闭以evidence/local-integration.json为准。
