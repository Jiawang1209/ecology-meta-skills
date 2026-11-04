# V3.2：决定账本与新数据版本

适用于已校验的candidate与明确target linkage。原candidate/extraction不改；决定、数据版本与导出都写新目录。
先读[决定契约](review-decisions.md)。字段接受和mapping接受独立；AI检查与实际研究者确认独立。

## 1. 建立自包含账本

```bash
python3 <skill-dir>/scripts/review_decisions.py init work/candidates/candidates.json --linkage work/linkage.json --out work/decisions-000
python3 <skill-dir>/scripts/review_decisions.py status work/decisions-000/review.json
```

init复制验证后的candidate树、target包和源文件，固定输入fingerprint。字段/关联尚未核查就是unreviewed，不自动接收。
按原source检查指定主张，event的subject选候选字段或mapping，reason/evidence_ids写实际判断。
AI只能以自己的身份作agent_source_check；“用户让继续开发”不能作为human科学确认。

```json
{
  "decision_id": "D001",
  "parent_head_sha256": "从本次输入review.json读取head_sha256",
  "subject": {"candidate_id": "实际candidate_id", "field": "mean", "mapping_id": null},
  "action": "accept",
  "actor": {"actor_id": "实际agent名称", "kind": "ai"},
  "confirmation": {"kind": "agent_source_check", "reference": "实际来源核对记录"},
  "reason": "仅接受该局部作者均值；未知上下文继续保留",
  "evidence_ids": ["实际值证据ID", "实际local mean定义证据ID"],
  "supersedes_decision_id": null
}
```

此为结构示例，必须替换实际ID和证据；不能照抄生成虚假审核。必须从本次输入review.json读取head_sha256，显式填入event.parent_head_sha256；每次追加后都重新读取，旧head会被拒绝。record仅可补decision_id、实际UTC时间、当前input_fingerprint和空supersedes，不补parent head、来源或人审。
可在已经按原文填写的decision.json中补入本次期望head（路径必须对应下一条record的同一输入）：

```python
import json
from pathlib import Path
review = json.loads(Path("work/decisions-000/review.json").read_text())
event_path = Path("work/decision.json")
event = json.loads(event_path.read_text())
event["parent_head_sha256"] = review["head_sha256"]
event_path.write_text(json.dumps(event, ensure_ascii=False, indent=2) + "\n")
```

mapping事件的field=null、mapping_id为实际ID，也需自己的reason/证据和决定。只accept mean不会自动accept mapping或其他统计量。

```bash
python3 <skill-dir>/scripts/review_decisions.py record work/decisions-000/review.json --event work/decision.json --out work/decisions-001
python3 <skill-dir>/scripts/review_decisions.py validate work/decisions-001/review.json
```

accept/reject/defer作用于指定主张；更正用propose_correction及显式supersedes，后续决定也是新事件，不改旧值。
证据不足可defer；未知±接受为转录不等于接受SE。body与supp上下文关联不明要保留，不为获得applied字段补日期/n。
已有subject的新决定必须引用当前decision ID；输入变更导致stale就新建revision，不能刷新pin继续旧批准。
validate/status退出0可能只是生成了stale报告，必须查看inputs_verified与stale；record/materialize会拒绝stale。

## 2. 生成provisional新版本

```bash
python3 <skill-dir>/scripts/reviewed_dataset.py materialize work/decisions-final/review.json --out work/dataset-001
python3 <skill-dir>/scripts/reviewed_dataset.py validate work/dataset-001/reviewed.json
```

只有现有linked观测及field+mapping双accept的直接作者统计，才有机会进入extraction.provisional.json。
未知/未审/拒绝/延期/源过期、非作者origin、不可保值数字和冲突候选继续在sidecar/blockers中；不自动新增研究/观测或解决issues。
当前支持mean/sd/se/analysed_n/n，其他字段保留审查视图；n不能从design/sample复制，兼容alias也不能洗白被标为研究者解释的analysed_n。
schema1.0不自动迁移旧n，schema1.1更新n/analysed_n需要一致的显式接受并原子应用。

输出：

- review/：完整原账本/来源/历史快照；可移根重放。
- base.extraction.unreviewed.json：父数据的重定位快照，保持原字段/问题/复核状态。
- extraction.provisional.json：字段建议合入后的新快照；有作者值不表示纳入资格、上下文或分析n已确认。
- fields.json、coverage.json/csv：逐字段状态、原token/Decimal、source/origin、阻断及待核范围。
- lineage.json、reviewed.json、review.md：输入pins、parent/decision head、变更及机器重放入口。

保留原数字字符串及token，兼容V1数值只做可保值的有限数值转换，不替作者舍入。
作者直接值、digitized_estimate、researcher_interpretation分开；后两者不伪装V1 reported。
新target内容指纹会改变，需要显式新rebind；不得把旧mapping自动改pin说已批准新版本。

## 3. 字段导出与人审边界

```bash
python3 <skill-dir>/scripts/reviewed_dataset.py export work/dataset-001/reviewed.json --format csv --mode provisional --out work/export-provisional
python3 <skill-dir>/scripts/reviewed_dataset.py export work/dataset-001/reviewed.json --format json --mode human_confirmed --out work/export-human-fields
python3 <skill-dir>/scripts/reviewed_dataset.py validate work/export-human-fields/reviewed.json
```

human_confirmed只保留字段及相应mapping都有researcher_record声明的视图，程序不认证真人身份；agent不得捏造外部记录。
没有实际研究者确认时为空视图和pending清单，不能为填满表而伪造人审。coverage仍显示所有候选的provisional应用/未决，applied数不等于human数。
仅审一个字段不提升整observation；context_blockers/unreported_context、原issues与分析资格继续可见，所有输出analysis_ready=false。
导出文件包含完整review快照，移整个目录后仍用reviewed.json重放；不能只搬CSV后声称来源链完整。

## 实际判断范围

机器证明的是源/pins/事件链和派生值重放，不证明统计含义、独立性或真人身份。
新两篇工程case已完成mean/SE或SD的来源录入和AI建议版本；上下文未完整，独立数值参考及人工H缺失，比较保持incomparable/pending。
真实科学验收需研究者按原文实际核查；不能用由同一candidate物化的值自比来生成独立准确率。


## 表格候选1.1（V3.3 D3）

R1/R2可直接消费显式candidate1.1的strict content1.1→reading1.1链；原1.0 artifact仍按旧规则重放。表格reported numeric必须先通过完整格token、物理type与local角色校验，并显式声明canonical value_origin；无origin的新候选不能借用legacy_B3 author_direct缺省。原R2版本与派生规则未变，不需重写旧dataset。

CSV/TSV的record/physical_cell及XLSX实际sheet_id/cell/value_source经generic v1_evidence原样写入locator，只有PDF引用才带page。研究者解释/图估计保持sidecar。真实附件只有raw plot时，可accept其central来源转录并记录excluded/unresolved mapping，物化正确输出0 applied；这不是缺少实现，也不代表paper科学排除。没有真正人工确认时human字段仍为空。


## 已有字段的真实新值更正（review 1.1）

用[显式更正契约](review-decisions.md#显式数值更正-revisionreview-11)的 `init-correction` 建立新账本；不要改旧snapshot、把新fingerprint塞回旧账本，或把description-only proposal当作完成更正。

按新来源录入候选，再引用旧current accepted字段事件和新候选pin：`propose_correction` → fresh字段accept（带本地supersedes与完整旧ref）→ fresh mapping accept → `materialize` → `export`。proposal或仅字段accept仍0 applied；新数字仅取本次candidate，并继续经过author_direct、角色、保值转换及双accept gates。跨版本ref只绑定指定逻辑字段和mapping；其他mapping的fresh accept不能扩大更正范围。

1.1的对应field row与lineage包含 `correction={accept_decision_id,supersedes_decision_ref,new_candidate}`，记录实际新accept ID、完整旧ref和当前候选SHA/input fingerprint/new_claim。未accept时accept_decision_id为null；这些元数据本身不会批准字段。validator从保留review重新派生，不能靠重写sidecar及自hash伪造。1.0输出不添加这些字段；reviewed_version仍1.0，由保存的review_version区分决定语义。

完整parent graph随review复制到物化/导出包。B1 typed reviewed接收时，own-job source_pins必须显式包含新旧所有consumed sources；遗漏旧asset、只pin新asset或借用别job来源均拒绝。B3只索引当前候选；父候选保留为history，不增加观测。base/provisional仍是两个视图，不代表两个独立实验；correction ref随字段与lineage保留，human/identity/analysis资格不升级。
