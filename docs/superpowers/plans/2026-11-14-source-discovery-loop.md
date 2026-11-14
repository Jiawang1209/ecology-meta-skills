# 来源发现闭环实施计划

> 使用superpowers:subagent-driven-development。用户已授权按通用来源发现/完整取数/独立复核建议推进，不重复审批。源读者fresh fork_turns=none，SPEC后QUALITY。

**Goal:** 从问题和原件独立发现实际目标并完整取数，在不同问题的新真实论文上检验覆盖、数值和统计意义，主表交付。
**Architecture:** 新增薄发现层，复用V1/geometry/dual/run_contract及既有宿主能力；不改统计引擎或重写调度。
**Tech Stack:** Python3.9+ stdlib；已有PDF/图形工具；宿主artifact-tool工作簿。

## A0 保护、设计、基线与元数据冻结
- [x] 主52e0752/668tracked/2446历史文件冻结；ignored隔离工作树。
- [x] 119相关旧检查通过，无跳过；设计/计划/GOAL提交3e094f0。
- [x] 42旧报告DOI排重；3研究问题/6新报告，2D/4H预冻结；91源文件/57可读规范原件，35图、12附件。两篇PDF格式受限，XML与原图保留；未读H数值。

## B1 发现与独立封存/比较/裁决
Files: research_pipeline/source_discovery.py; tests/test_source_discovery.py。
- [x] 先写问题-only freeze和新面板/单侧目标不能闭环的RED；再实现最小模块及元数据/原件绑定。
- [x] 材料/目标清点状态、不同本地ID映射、未知语义、原文非笛卡尔组合、actor/源/旧裁决拒绝，所有目标有处置。
- [x] 与V1/geometry/dual衔接仅数据不变投影，原首稿字节保留；真实宿主阶段不得伪造adaptive历史。
- [x] 71相关检查、独立SPEC后QUALITY、四项RED修复收据及本地B1提交。

## B2 总体闭环、指南与便携
Files: run_contract.py/tests; shared source-discovery workflow; dual-agent reference; bundle builder/tests; exact compatibility registry/tests。
- [x] discovery-required模式绑定实际闭环，不接受单个complete标记，保留旧模式。
- [x] 三入口经现有引用按需路由；不预填组别/时间/目标数或偷换科学问题。
- [x] 精确52e旧版57/41/42闭包及56有限配对、133文件移位包-S回放；77相关检查、独立双审、本地提交b85dac5。

## B3 已声明CI水平的衔接修复
- [x] 合成95/90合法摘要先RED，修正完整geometry报告顶层字段对应；比例误传/错误/未知水平无据拒绝，null保留，不扩统计方法。
- [x] 21发现层及51旧回归、独立SPEC后QUALITY；控制者最终167相关检查通过，本地提交。

## C 跨问题真实首读与验收
Private inputs/protocols/readers/sealed/comparisons/decisions/outputs。
- [x] D两篇E/R首读和封存，必要通用修补有RED/负例；不向H读者传答案。
- [x] 冻结b85代码/skill版本后H新上下文完整首读，实际材料/目标、支持的完整几何及raw成员保留；V1为可选，无伪造缺字段，停止后比较回源。
- [x] 独立来源语义/数值复核；缺失源、未读、读错、未知身份与不支持分开，标明AI参考非人类金标准及H filename-only事件。
- [x] 一份三表研究Excel：597数值、3250来源、1219唯一目标，498待定/89范围外及另一读法保留；不等597效应，严格自动成套为0如实说明。
- [x] 回读/重算/5663链接/视觉、真正temp当前133包和数据重放、保护哈希、独立最终SPEC/QUALITY。

## F 记录与本地整合
- [x] README/验证/路线/日志/GOAL反映实际能力和边界；分批提交，不把案例写成默认。
- [x] 167相关检查、独立双审及原件保护，所有真实首稿不改；未跑范围不声称通过。
- [x] main父版/clean/668tracked及2446科学文件守卫、本地ff-only、根70复验与收据；原生goal按真实阶段完成，不push、不删分支/工作树。
