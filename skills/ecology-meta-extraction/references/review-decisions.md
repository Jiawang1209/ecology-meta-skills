# Review decisions 1.0 / 显式 correction 1.1

状态：R1账本和R2数据版本/导出已实现并完成工程复核。依赖V3.1 candidate/reading与target内容指纹；真实人审及科学gate不自动完成。

## 输入、快照与pins

`init_review(candidates_path, linkage_path, out)`在新目录输出`review.json`，携带自包含`candidate/`与`target/`。
candidate树只复制已校验allowlist，target使用已验证的可移动review包；原输入不改。保留原文件SHA作来源记录。
manifest的`inputs`包含candidate/target-linkage文件pin及`target_content_sha256`；下层来源/reading/协议/角色通过既有校验重放。
文件path固定相对当前位置，移整个目录不改深层JSON或head。输入内容、review/issues变化不能用repin沿用旧决定。

manifest：`review_version="1.0"`、`inputs`、`input_fingerprint`、`events`（按顺序的path/SHA列表）、`head_sha256`、`analysis_ready=false`。
`input_fingerprint`是canonical inputs的SHA；空账本head由`review_version+input_fingerprint`确定。
事件是完整不可变JSON文件；新决定复制原snapshot和事件字节到新目录，再增加事件和新manifest。禁止覆盖旧文件/目录。

## 事件与决定

每个事件包含decision_id、UTC时间、parent_head_sha256、input_fingerprint、subject、action、actor、confirmation、reason、evidence_ids、supersedes_decision_id。
record可填真实记录时间，但不能凭空生成human确认。subject为同一candidate的字段或mapping，字段名/映射ID必须在候选中存在。

```json
{
  "subject": {"candidate_id": "C1", "field": "mean", "mapping_id": null},
  "action": "accept",
  "actor": {"actor_id": "actual-agent-id", "kind": "ai"},
  "confirmation": {"kind": "agent_source_check", "reference": "actual-check-record"},
  "reason": "仅接受指定字段的来源主张，不接受未知统计身份",
  "evidence_ids": ["E-value", "E-caption"],
  "supersedes_decision_id": null
}
```

此片段仅示例，真实decision_id/head/pins/时间由实际账本提供。`field`非空时mapping_id为null；mapping决定则field=null且mapping_id指定该candidate的现有mapping。

| action | 归约状态 | 有效作用 |
|---|---|---|
| accept | accepted | 接受指定字段或关联的明确主张，不补mean/SE/n、不升级其他字段 |
| reject | rejected | 拒绝该主张，不删除数据、不等于排除整篇论文 |
| defer | deferred | 保留等待证据/研究者的理由 |
| propose_correction | deferred（带proposal） | 记录更正建议，不直接写科学数值；引用supersedes，后续新决定显式确认 |

同subject第二个决定必须显式supersede其当前有效决定；重复ID、错误parent/head、跨subject、环及隐藏冲突拒绝。
新候选/目标的更正需要新的review revision与重新验证，不能把旧input_fingerprint替换后继续同一审批历史。
未知central/±可以被接受为转录，但不是mean/SE；接受一个mean字段不等于批准mapping或整条观测。

## 身份与作用范围

actor.kind为ai或human。AI实际署名只代表AI核对，不能产生human_reviewed。
human需要实际外部研究者确认记录：`confirmation.kind="researcher_record"`及文件path/SHA，记录中包含actor_id、subject、action和确认说明。
记录作为新来源快照携带，必须与事件对应；agent不得自造真人材料。程序只能核声明/来源链，不能认证真人身份。
测试中的模拟human材料必须明确synthetic；实际工程演示无真人确认则只用ai，human_confirmed结果保持pending。
泛指“继续开发/通过测试”不是对科学值的人工确认。

## 验证、过期与恢复

`validate_review(path)`校验manifest、事件文件/chain/head及subject，再重放输入。
结构/事件篡改、错误引用拒绝；输入不可访问/改变/未能重放报告stale与原因，禁止物化，不把旧决定删掉。
`reduce_decisions(path)`输出逐subject的accepted/rejected/deferred/unreviewed/stale及actor、evidence、decision ID；不修改原数据。
CLI `init/record/validate/status`已可用；validate/status退出0只表示报告生成，须检查inputs_verified/stale；record在stale时拒绝。R2物化也必须检查该标记，不能只看进程退出码。
head是相对于保留的pin的完整性依据，不是防止所有文件及pin同时替换的外部真实性签名。
并发记录只接受调用者期望的head；不支持多个owner向一个输出目录写入。失败/中断保留日志，out不发布伪完整结果。

## R2物化边界

`materialize_reviewed(review, out)`只产生新版本：reviewed manifest、lineage、字段视图、原base快照和变更摘要。
首版只处理已linked的既有observation，需要字段accept及对应mapping accept，关联通过现有context/source/target校验。
provisional可消费AI建议并保留未审/AI身份；human_confirmed只导出有实际human声明记录的字段和覆盖清单。
未知角色、rejected/deferred/stale、缺少映射确认均不能写成已确认科学字段。
author_direct、digitized_estimate、researcher_interpretation分开；研究者解释留sidecar，不假装V1 reported。
candidate Decimal串保留原token。写V1数值时要求有限且Decimal(str(converted))与原值相等，不能偷偷舍入；n只兼容analysed_n。
接受字段不自动解决issue，不自动重算旧mapping pin，不提升完整观测review，不允许analysis_ready=true。

所有新版本保留原source/candidate/target/decision head。目标review/issues更新后需要显式新target关联；旧决定仍引用原输入，不自证新版审批。

R2 CLI为`reviewed_dataset.py materialize REVIEW --out NEWDIR`、`validate NEWDIR/reviewed.json`和`export REVIEWED --format json|csv --mode provisional|human_confirmed --out NEWDIR`。
human模式的fields只含有声明记录的字段；coverage仍报告全部候选，不能把其中applied总数当成人审数。无实际human时字段视图为空而资料/待核清单保留。
n兼容别名同时受自身与analysed_n的来源分类约束，不能把研究者解释/图估计经旧schema1.0 n写成作者reported；旧1.0 n未被新的计数审批覆盖时按原样保留。


## 显式数值更正 revision（review 1.1）

默认 `init_review(candidates, linkage, out)` / CLI `init` 继续创建严格1.0账本。1.0的旧proposal仅记录延期，不构成跨候选版本更正。新候选/来源版本需要显式入口：

```bash
python3 <skill-dir>/scripts/review_decisions.py init-correction NEW_CANDIDATES --linkage NEW_LINKAGE --predecessor OLD_REVIEW --correction SPEC_JSON --out NEW_DIRECTORY
```

Python入口为 `init_correction_review(candidates, linkage, predecessor_review, correction, out)`；correction可为对象或JSON路径。每个1.1账本只绑定一个逻辑字段。SPEC精确包含：

- `predecessor`：固定 `path="predecessor/review.json"`、旧manifest文件 `sha256`、`head_sha256`、`input_fingerprint`。
- `old_claim`：当前accepted字段的 `decision_id`、精确 `event_sha256`、三键 `subject`、该字段旧 `mapping_id`。
- `new_claim`：新字段的三键 `subject` 与新 `mapping_id`。subject的 `field` 非空、`mapping_id=null`，关联ID单独填写。

必须从实际旧账本与事件读取这些值，不填示例占位值。`inputs.correction`保存SPEC；原五项inputs与七项顶层字段不变。完整父manifest、输入、事件、history、researcher records按原字节保留在固定 `predecessor/` 内，全部进入本次 `inputs.files` 与fingerprint。parent可为已验证1.0或1.1；最多16个ancestor，重复fingerprint、超深、软链、路径穿越和不完整/额外parent closure拒绝。record/status/validate按保存版本处理，未知版本拒绝。

两端分别重放候选、来源和linked mapping，并比较paper_id、article SHA、规范DOI、field、绑定study/observation/comparison/timepoint/group，以及candidate/target/mapping明确声明的context/strata值与status。不同candidate ID可以指向同一逻辑字段；同名ID不能证明身份。必须是不同候选artifact SHA，且该字段value/token/所用evidence/source至少一项实际变化；只改description或review状态不能充当revision。仅重命名evidence/reading/source label也不算变化；证据按物理来源SHA、实际locator/quote及token span比较。目标可显式换版，但不刷新旧pin、不继承批准。

新账本所有subjects均unreviewed，旧events只作provenance。更正字段的首事件必须为 `propose_correction`，本地 `supersedes_decision_id=null`；proposal精确三键：

- `description`：实际更正说明。
- `old_decision`：完整 `{predecessor, old_claim}`，逐项等于保存SPEC。
- `new_candidate`：`{candidate_sha256, input_fingerprint, new_claim}`，绑定本次候选pin与完整新主张。

proposal仍为deferred、0 applied。新accept必须显式 `supersedes_decision_id` 指向同subject当前proposal/defer/reject，并携带 `supersedes_decision_ref={predecessor,old_claim}`。经历defer/reject后仍须存在本地有效同subject proposal历史。缺引用、错误旧head/input/event SHA、新candidate pin、绕过proposal、跨subject/跨版本借用ref均拒绝。其他subjects不能携带此跨版本ref。

新mapping必须另行fresh accept；旧mapping状态、actor与human确认不继承。更正字段仅可对new_claim指定mapping应用；其他mapping即使fresh accepted也不能借用这次更正accept。其他非更正字段按原流程处理。1.1所有human外部record除原actor_id/subject/action/reason外必须精确绑定本次input_fingerprint；旧receipt不能批准同名candidate的新值。记录仍只验证声明，不能认证真人身份；synthetic测试不能当真人确认。

父来源或新来源过期时整条新review stale，record/materialize/export拒绝；恢复确切原字节可恢复重放，不改变任何pin/head。完整移动整个包可离线重放，不需原路径。
