# 合成本地库：正文与附件显式配对

本例仅使用 `examples/local-library/` 的四个合成文件，不是真实论文或人工科学标注。
明确指定两个正文与两个附件；两个 CSV 虽然字节相同，仍属于两个不同的文件与 paper，不合并研究。
这不是根据文件名自动推断关系的通用程序。

从仓库根运行。所有输出目录必须是新目录，重复试跑请换名称：

```bash
mkdir -p work/local-map-demo
python3 -S -B -m research_pipeline.local_library scan \
  --root examples/local-library --library-id synthetic-library \
  --out work/local-map-demo/index
```

下面把**本例明确给定的关系**与刚清点的来源版本绑定，生成实际 CLI 输入。
`synthetic-user` 是演示声明的角色，不代表研究者已经审查了任何科学数据；生成绑定的动作归属于 AI。
真正研究中，agent 应保留实际用户声明或源内关系证据，不能虚构声明。

```bash
python3 -B - <<'PY'
from pathlib import Path
import hashlib
import json

base = Path("work/local-map-demo")
raw = (base / "index/inventory.json").read_bytes()
inventory = json.loads(raw)
records = json.loads((base / "index/files.json").read_bytes())["records"]
by_path = {r["relative_path"]: r for r in records}
# Explicit relations for this synthetic example only.
relations = [
    ("paper-a/article.txt", "paper-A", "article", None),
    ("paper-a/supplement.csv", "paper-A", "attachment", "supp-A"),
    ("paper-b/article.txt", "paper-B", "article", None),
    ("paper-b/supplement-copy.csv", "paper-B", "attachment", "supp-B"),
]
assert set(by_path) == {p for p, _, _, _ in relations}
bindings = []
for i, (path, paper, role, attachment) in enumerate(relations, 1):
    record = by_path[path]
    assert record["entry_kind"] == "regular" and record["hash_state"] == "complete"
    bindings.append({
        "binding_id": "bind-%d" % i,
        "file_id": record["file_id"],
        "source_pin": {"sha256": record["source_sha256"], "bytes": record["observed_size"]},
        "paper_id": paper, "role": role, "attachment_id": attachment,
        "actor": {"kind": "ai", "id": "synthetic-agent"},
        "basis": {"kind": "user_declared_layout", "declaration_id": "toy-layout"},
    })
value = {
    "schema_version": "local-library-map-input/1",
    "inventory_pin": {
        "library_id": inventory["library_id"], "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw), "files_pin": inventory["files_pin"],
    },
    "papers": [
        {"paper_id": "paper-A", "expects_article": True, "required_attachment_ids": ["supp-A"]},
        {"paper_id": "paper-B", "expects_article": True, "required_attachment_ids": ["supp-B"]},
    ],
    "declarations": [{
        "declaration_id": "toy-layout", "actor": {"kind": "human", "id": "synthetic-user"},
        "text": "SYNTHETIC EXAMPLE ONLY: the four explicit path/paper/role relations in this example are supplied fixture assignments, not scientific review.",
    }],
    "bindings": bindings, "proposed": [],
}
with (base / "mapping-input.json").open("x", encoding="utf-8") as stream:
    json.dump(value, stream, ensure_ascii=True, indent=2)
    stream.write("\n")
print(value["inventory_pin"]["sha256"])
PY
```

保存最后输出的 inventory SHA，替换下方 `INVENTORY_SHA`：

```bash
python3 -S -B -m research_pipeline.library_mapping freeze \
  --inventory work/local-map-demo/index --expected-inventory-sha256 INVENTORY_SHA \
  --input work/local-map-demo/mapping-input.json --source-root examples/local-library \
  --out work/local-map-demo/map
python3 -S -B -m research_pipeline.library_mapping validate work/local-map-demo/map
python3 -S -B -m research_pipeline.library_mapping validate work/local-map-demo/map \
  --source-root examples/local-library
```

预期为 2 papers、4 bindings、4 assigned files、0 unassigned，`mapping_status=resolved`。
metadata-only validate 必须为 `source_integrity=not_checked`；给定来源根才重新核验实际字节。
保存返回的 mapping SHA，可通过 `--expected-mapping-sha256` 锚定后续验证。

包内只有 `mapping.json` 和 `library/{inventory.json,files.json}`，不包含真实来源文件；移动包后不需要原 index，
重新验证来源则要提供实际的新 `--source-root`。历史核验不保证可变来源现在仍相同。
缺件、冲突或未分配文件可以冻结为有效但 unresolved 的包（退出 3），明确部分不会被丢弃。
本批不解析 PDF、不派发 worker、不提取数值，`human_reviewed` 与 `analysis_ready` 均保持 false。
