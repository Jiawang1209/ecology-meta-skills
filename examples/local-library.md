# 本地目录清点示例

`local-library/paper-a/`、`local-library/paper-b/` 中的四个文件都是合成材料，不是真实论文；两个 CSV 字节相同，仅用于演示重复提示。
目录和文件名不自动确立论文或附件关系，四个文件仍为 `unassigned`。

从仓库根运行，选择不存在的输出目录：

```bash
mkdir -p work/local-demo
python3 -S -B -m research_pipeline.local_library scan \
  --root examples/local-library --library-id synthetic-library \
  --out work/local-demo/index
python3 -S -B -m research_pipeline.local_library validate work/local-demo/index
python3 -S -B -m research_pipeline.local_library validate work/local-demo/index \
  --source-root examples/local-library
```

前一个 validate 只验证元数据，返回 `source_integrity=not_checked`；带 `--source-root` 才重新读取所列来源。
保存 scan 返回的 `inventory_sha256`，可在 validate 中通过 `--expected-sha256` 固定版本。
输入目录只读，输出必须位于输入外；重复运行请更换输出目录。

该目录应得到四个文件和一个重复字节组；两个副本都保留，不合并论文身份。
该示例只清点文件和核验字节，不解析正文、不识别科学研究，也不产生可分析数据。
