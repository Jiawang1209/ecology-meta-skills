# 完整候选与映射结构示例（纯模拟）

此例来自独立使用试跑的synthetic DOCX，不是论文数据或人工金标准。数字、ID、来源SHA和target指纹仅属于该模拟输入；实际任务须从自己的readings/目标extraction取得，不能照抄。

先用init生成自包含artifact；把candidate对象放入其candidates数组，mapping放入mappings数组，并据实际来源填写coverage。此文件展示完整记录形状，不含来源树，不能直接作为CLI输入。review特意重置为unreviewed；只有实际核验后才能署名更新。精确数值相等不解决旧目标编码/协议是否受原文支持。

```json
{
  "candidate": {
    "node_id": "N00001",
    "document_sha256": "5bc65c026a5161fecdbe483b781e22c8176df22d7f065c0af2cdb11f88ce1195",
    "reading_id": "D00001",
    "candidate_id": "CAND001",
    "role": "group_summary",
    "summary_kind": "mean",
    "dispersion_kind": "SE",
    "raw_text": "Synthetic table: means ± SE; Control; final; mg/kg; response.\n10±2a; n=3",
    "evidence": [{"node_id": "N00001", "document_sha256": "5bc65c026a5161fecdbe483b781e22c8176df22d7f065c0af2cdb11f88ce1195", "reading_id": "D00001", "evidence_id": "E1", "scope": "local", "ref": {"kind": "docx_block", "body_child_index": 1}, "quote": "Synthetic table: means ± SE; Control; final; mg/kg; response."}, {"node_id": "N00001", "document_sha256": "5bc65c026a5161fecdbe483b781e22c8176df22d7f065c0af2cdb11f88ce1195", "reading_id": "D00001", "evidence_id": "E2", "scope": "local", "ref": {"kind": "docx_cell", "table": 1, "row": 1, "physical_cell": 1}, "quote": "10±2a; n=3"}],
    "fields": {
      "outcome": {"value": "response", "status": "reported", "reason": "Explicit local table description.", "evidence": ["E1"]},
      "group": {"value": "Control", "status": "reported", "reason": "Explicit local table description.", "evidence": ["E1"]},
      "timepoint": {"value": "final", "status": "reported", "reason": "Explicit local table description.", "evidence": ["E1"]},
      "unit": {"value": "mg/kg", "status": "reported", "reason": "Explicit local table description.", "evidence": ["E1"]},
      "soil_layer": {"value": null, "status": "not_reported", "reason": "Not reported in this direct paragraph and physical table.", "evidence": []},
      "sampling_depth": {"value": null, "status": "not_reported", "reason": "Not reported in this direct paragraph and physical table.", "evidence": []},
      "temperature": {"value": null, "status": "not_reported", "reason": "Not reported in this direct paragraph and physical table.", "evidence": []},
      "incubation_temperature": {"value": null, "status": "not_reported", "reason": "Not reported in this direct paragraph and physical table.", "evidence": []},
      "central": {"value": 10, "status": "reported", "reason": "Physical cell printed value; local header identifies means ± SE. Letter suffix a preserved literally, significance meaning unknown.", "evidence": ["E2", "E1"], "token": {"text": "10", "fragments": [{"evidence_id": "E2", "start": 0, "end": 2}], "join_reason": null}},
      "plus_minus": {"value": 2, "status": "reported", "reason": "Physical cell printed value; local header identifies means ± SE. Letter suffix a preserved literally, significance meaning unknown.", "evidence": ["E2", "E1"], "token": {"text": "2a", "fragments": [{"evidence_id": "E2", "start": 3, "end": 5}], "join_reason": null}},
      "mean": {"value": 10, "status": "reported", "reason": "Physical cell printed value; local header identifies means ± SE. Letter suffix a preserved literally, significance meaning unknown.", "evidence": ["E2", "E1"], "token": {"text": "10", "fragments": [{"evidence_id": "E2", "start": 0, "end": 2}], "join_reason": null}, "role_evidence": ["E1"]},
      "sd": {"value": null, "status": "not_reported", "reason": "Header specifies SE rather than SD; no SD reported.", "evidence": []},
      "se": {"value": 2, "status": "reported", "reason": "Physical cell printed value; local header identifies means ± SE. Letter suffix a preserved literally, significance meaning unknown.", "evidence": ["E2", "E1"], "token": {"text": "2a", "fragments": [{"evidence_id": "E2", "start": 3, "end": 5}], "join_reason": null}, "role_evidence": ["E1"]},
      "n": {"value": null, "status": "unclear", "reason": "Cell prints n=3 but no counting unit or scope and no explicit analysed count tier; retain literal n=3 without promoting to analysis n.", "evidence": ["E2"]},
      "design_n": {"value": null, "status": "not_reported", "reason": "Not reported in this direct paragraph and physical table.", "evidence": []},
      "sampled_n": {"value": null, "status": "not_reported", "reason": "Not reported in this direct paragraph and physical table.", "evidence": []},
      "analysed_n": {"value": null, "status": "unclear", "reason": "Cell prints n=3 but no counting unit or scope and no explicit analysed count tier; retain literal n=3 without promoting to analysis n.", "evidence": ["E2"]}
    },
    "review": {"status": "unreviewed", "reviewer": null, "notes": "Synthetic format example only; source/association review must be performed for actual inputs."}
  },
  "mapping": {
    "mapping_id": "MAP001",
    "candidate_id": "CAND001",
    "status": "linked",
    "observation_id": "O1",
    "expected_group_id": "control",
    "source_id": "S1",
    "target_content_sha256": "f5a9f7ce3a7421e04f7715ec5b35443cf918f635c864396bdfee989053b559fc",
    "context": {"study_id": "E1", "comparison_id": "C1", "timepoint_id": "final", "outcome": "response", "group": "Control", "timepoint": "final", "unit": "mg/kg", "fields": {}, "study_fields": {}},
    "reason": "Explicit provisional crosscheck to supplied O1: exact response/Control/final/mg/kg context and same registered article hash. E1/C1 inherited from old target for comparison only; source text does not corroborate experiment identity, and legacy quotes fail source support. Human scientific mapping review remains required.",
    "evidence": ["E1", "E2"],
    "review": {"status": "unreviewed", "reviewer": null, "notes": "Synthetic format example only; source/association review must be performed for actual inputs."}
  }
}
```

字段status的reported表示当前转录声明，不表示人工科学确认。此例的打印n=3因计数单位/范围/层级不明留在raw_text与reason中；analysed_n/n均null。无需给未知计数强造类别。
