# V3.2–V3.4 下一轮开发设计

日期：2026-11-04；实现基线：`73d2569`。状态：规划；本文不代表功能已实现。
来源：研究者最初的正文/图片/附件取数三项目标，以及本轮“开一个/goal，把这几项好好规划”的要求。

执行更新：研究者随后明确要求V3.2→V3.3→V3.4在同一连续goal内开发/测试/提交，不在版本之间停止。下述“本次仅规划/各阶段另开goal”是此前规划期说明，执行停止条件以当前[GOAL](../../../GOAL.md)为准；人工H仍单独记录。

## 目标和范围

从V3.1可追溯候选，推进到可版本化复核、结构化附件读取和可恢复批量处理，并准备真正的人工科学评价。
本次规划goal交付本设计、三个执行蓝图、依赖/验收/人工门槛、协作规则及记录；随后分别开工，不能把规划完成当成功能完成。

当前有196项工程测试的验收记录，五篇流程已跑通；18条新候选中六条统计身份未知、十二条非原目标，真实数值crosscheck=0。
这些是开发起点，不是科学准确率或人工参考答案。既有论文、失败、初稿、包、复核状态和旧goal保留。

本轮范围不含效应量/方差换算、原始样本自动汇总、统计模型、OCR/箱线/对数图新算法、全库抓取、联网模型服务、push、部署或全局安装。
已有V2清晰线性图继续回归；新增图型单列未来设计，避免与当前三子系统混合。

## 方案比较与选择

| 方案 | 好处 | 代价/风险 | 决定 |
|---|---|---|---|
| 复核闭环→结构化格式→批量与评价 | 先固定数据与决定的来源，再扩大输入和并发 | 首先需要把复核契约讲清楚 | 采用，沿用上轮建议 |
| 先并行扩所有格式与批量入口 | 演示覆盖快 | 共享契约仍变化，旧读取重放/重复研究/自动人审易出错 | 不作为当前执行顺序 |
| 先接统计分析 | 可快速展示模型输出 | 当前角色、单位、n和参考答案尚有未知 | 保留后续独立范围 |

## 阶段和依赖

| 阶段 | 工程终点 | 真实数据门槛 | 后继 |
|---|---|---|---|
| V3.2 / R | 决定ledger、审查队列、不可变新数据版本、导出/包接入 | 至少2篇新增真实同目标附件正例，保留AI与人工状态区别 | D的读取契约可提前设计；B正式集成需R稳定 |
| V3.3 / D | UTF-8 CSV/TSV与受限XLSX读取，带单元格证据的候选新版本 | 实际取得的CSV与XLSX各至少1份；没有文件就不声称该格式真实验收 | B可消费稳定reader版本 |
| V3.4 / B | job清单、分篇worker、恢复/去重提示、汇总包、评价工具 | 冻结首轮10篇面板；5篇开发/5篇此前未见held-out；历史5篇另做回归 | H人工标签齐备后才跑科学验收 |
| H / 人工科学验收 | 对固定预测与人工参考做指标及误差审查 | 研究者真实标注、裁决和签认；第二人/独立核查未完成时如实标明 | 决定是否扩到20篇与新增图型 |

R的软件交付和真实正例门槛分别记录。若正例不可取得，可完成软件批次并保存发现/访问证据，R整体仍为partial，不用模拟正例冒充真实正例。
B工程可在H未完成时交付；整体“真实研究可靠性已验收”必须等H，不能用AI双读或自造标签替代。
不设未经基准支撑的完成百分比或人天承诺；每批结束记录实际耗时、成功/失败及下一批的前置条件。

## 数据流与不变量

```mermaid
flowchart LR
  P[固定研究协议] --> J[批量job与来源pins]
  J --> W[按论文隔离的worker]
  W --> S[来源链与版本化读取快照]
  S --> C[候选与显式映射]
  C --> Q[复核队列]
  Q --> E[追加决定ledger]
  E --> V[新reviewed dataset版本]
  V --> O[导出与可移动复核包]
  C --> F[冻结预测]
  H[真实人工参考与裁决] --> M[独立评价]
  F --> M
```

1. 原始文件、旧reading/candidate/extraction和旧决定不可覆盖；所有新输出全新目录。
2. 决定引用artifact SHA、candidate/field/mapping、证据及基础版本；修订是新事件，旧事件保留。
3. `accept`不补数据、不清issues、不推断SE/n。修正需先产生新候选并重新验证；无法确定可defer。
4. 直接作者报告、图形估计、研究者解释、原始样本值、组摘要分开。解释不进入V1的reported统计量。
5. 人类身份是外部实际行为声明与来源记录，程序只校验格式/链；agent不能生成“真人已审”事实。
6. 任何科学数据、issues或review变化都会改变现有`target_content_sha256`；保留原mapping及旧pins，新版本需要显式重新绑定/比较。
7. 候选允许Decimal字符串，V1数字只允许有限int/float。reviewed sidecar保留decimal文本和原token；兼容V1导出只接受可保值的转换，损失精度拒绝并说明。
8. reader新能力走版本分发：冻结reading 1.0旧行为；设计reading/candidate 1.1新格式locator，不把原unsupported快照改成已读。
9. 行数、测序reads、技术重复/混样芯数不自动成为analysed_n；XLSX/CSV原始样本不自动求mean/SD/SE。
10. DOI/hash重复是文件/论文去重线索；同一实验多篇报道、共享对照、重复测量只给待确认关系，不自动合并或增加独立研究数。

## 接口边界

| 子系统 | 拟新文件（均相对仓库根） | 复用现有入口 |
|---|---|---|
| R事件与状态 | skills/ecology-meta-extraction/scripts/review_decisions.py | supplement_candidates.validate_candidates、target_content_sha256 |
| R新数据版本/导出 | skills/ecology-meta-extraction/scripts/reviewed_dataset.py | extraction.validate/write_csv；不改旧schema枚举 |
| D文本表/工作簿 | skills/ecology-meta-extraction/scripts/delimited_reader.py、xlsx_reader.py | content_inventory预算/源重放、attachment_readers版本分发 |
| D证据定位 | skills/ecology-meta-extraction/scripts/candidate_locations.py | supplement_candidates证据/数字完整性守卫；冻结旧版resolver |
| B任务状态 | skills/ecology-meta-extraction/scripts/batch_jobs.py | 现有inventory/read/candidates/review包API；不是模型客户端 |
| B worker指南 | skills/ecology-meta-extraction/references/batch-workflow.md | skill主流程调用实际可用的subagent工具 |
| B评价 | benchmarks/evaluate_extraction.py | 独立冻结预测、reference ledger；不读参考后改预测 |

拟接口和测试在各阶段蓝图中规定。每阶段第一个契约批冻结输入/输出JSON；只有自己的测试和兼容测试通过后接入下一阶段。
文件名是规划约定，不是当前存在的API。若实现发现必须调整，先更新该批契约和日志，不让不同agent各自发明格式。

## Subagent与提交编排

- 主流程负责protocol/pins/契约、任务图、集成与commit；同时最多3个subagent，每个worker有独占目录。
- 多论文/不同附件可并行只读。读者看原文件和研究协议，不看参考答案或其他读者初稿；交付后才比较。
- 生产实现一次一个owner，在被忽略的work目录下独立worktree；源码集成后主流程再验证。
- 每批先必要失败测试→实现→focused→相关兼容/全量→规格审查→质量审查→日志→本地commit，随后进入下一批。
- 审查有阻断就回到owner修复，保存初审和RED证据；修正数据契约会使依赖任务失效，不能沿用旧green报告。
- Python batch只管理清单/状态和验证，不能假称在普通CLI里能创建Codex subagent。无subagent环境给相同job的串行路径。
- 原生goal按阶段创建，不能把等待研究者多日标注的H混成无限自动开发任务；等待/取消/阻塞状态据实际授权和工具规则处理。

## 全局验收与风险

工程：旧V3.1 196项用新HEAD实际重跑且保留历史报告；新增测试数以真实结果为准。旧v1.0/1.1数据及旧包可重建、来源SHA不变、无可选依赖路径明确；不把跳过算通过某能力。
真实：R最少两篇同目标数字正例；D两种格式实际来源；B十篇独立paper job均有结果/失败/缺失状态，重跑不偷偷复用旧协议结果。
科学：H标签未齐时precision/recall/数值误差为not_evaluable，报告标注覆盖和缺口，不输出0或100%伪准确率。
判定阈值在看到held-out预测前冻结；关键数字/符号/指数/SD-SE/n层级错误是发布阻断，修复后必须用新未见样本再验证泛化。
若研究协议/目标改变，建立新protocol版本；不得为获得附件正例把S3 PLFA悄悄当原Shannon目标。

## 启动顺序

先执行[R计划](../plans/2026-11-04-v3.2-review-closure.md)的R0–R1，形成可验证的决定记录。
随后逐批完成R2–R4，按[D计划](../plans/2026-11-04-v3.3-tabular-attachments.md)和[B/H计划](../plans/2026-11-04-v3.4-batch-evaluation.md)推进。
本轮只完成规划；全部阶段在[GOAL](../../../GOAL.md)和[路线](../../roadmap.md)中保持“未实施”。
