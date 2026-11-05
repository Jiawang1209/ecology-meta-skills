# S0：冻结检索协议与规范 CSV 记录验收

起点：P0 `bd97f8d`（原代码基线 `80347b9`），分支 `codex/research-scale`。本批生产 owner 为 `s0_search_records_owner`，仅新增 search_records.py、search_contract.py、test_search_records.py；主端负责合成示例和文档。整体原生 goal 保持 active。

## 已交付

CLI freeze-protocol/import-csv/validate；严格 search-protocol/1 包含概念/同义词、日期角色、具理由的限制和资源 policy，冻结仅保留原字节且 researcher approval pending。canonical 八列 CSV 原始字节、字段字符串、重复源 ID/记录、无 DOI/摘要、年份词面及 CSV record/物理行范围保留，衍生 DOI key 有限且不剥掉 DOI 后缀标点。没有自动去重/筛选、API 请求或全文提取。

四文件 capture 包含 protocol.json、raw/export.csv、records.json、capture.json；当前已知验证器离线重算每条 occurrence/位置/DOI 衍生值及计数，固定 inventory/路径拒绝逃逸、extra/missing/symlink；重填衍生值及 inventory 仍拒绝。外置 SHA receipt 锚定特定包身份，不能靠可编辑自哈希证明整个来源真实。searched_at 缺失保持 unknown/null，与实际 captured_at 分开；reported_hits 声明数与 occurrence_count 实收数分开，coverage=manual_export_unknown、human_reviewed=false、analysis_ready=false。

预算：协议 JSON <=1MiB，CSV <=16MiB，<=10000 records，每字段 <=1Mi 字符；执行冻结 policy 的更低导入限额，API 预算本批只记录不执行。生成 records JSON 采用独立有界读限，不把协议 1MiB 限额误用于有效大导入。

## RED、修复与测试

- 初始 RED：18 tests/25 个缺实现失败；协议补字段后 20 tests/29 个缺实现失败，分别保留。
- 边界 RED：24 tests 两个真实失败——较小字段预算错误用于固定表头、JSON 1e999 溢出引起 traceback。修复后普通 24/24（7.455s）、无 site-packages 24/24（7.587s）通过，旧发布包 7/7（4.077s）通过。
- 主流程全量：**583 tests OK，477.180s，0 skip**，`s0-evidence/root-full-001.log`。这是本批全量，不用旧 559 测试冒充新结果。
- 独立 SPEC PASS：专项 normal/-S 各24/24；另验证原 query/非空 limits/date 不被改写/过滤、低预算、重排表头/BOM/CRLF/多行、独立身份/定位、移根核验、重新填哈希的 bool/int 衍生伪造、外部 SHA 和 symlink 父路径。
- 独立 QUALITY PASS：`-S` 24/24（7.860s）；68/68 实际 CLI 探针覆盖畸形嵌套 JSON/编码/数字、七类重填哈希的语义伪造、外部 receipt、symlink+.. 和 FIFO 等边界。没有为未实现 API/RIS/科学审查伪造覆盖。

首次/追加 RED、GREEN、源码 SHA、完整回归、独立审查和可复现探针脚本保留在 `work/research-scale-20261105/s0-evidence/`，每次日志独立，不覆盖失败。没有修改旧 extraction skill/evaluator/trusted registry，原 A 发布包仍保留其52文件范围。

## 实际使用与移动

已提交的 examples/search-records/protocol.json、export.csv 为明确合成材料。主端运行实例在 `work/research-scale-20261105/s0-example-001/`：声明命中1000，实际3条、searched_at unknown、物理行2/3/4–5，保留重复源 ID/DOI候选及缺信息。四文件 capture SHA `645de9734691a456531ae9029109fa0ed463a1b316efa9ea432a88d9290d79c0` /1739B；实际移动后用独立两脚本副本、`-E -s -S`、无 Git/外部工具 PATH/PYTHONPATH 校验通过。

新检索 skill 注册前，独立无 SKILL baseline agent 在只给原始协议/CSV/可用工具的情况下完成登记，保留原输入并核验产物。它正确报告3条与1000声明未对齐、日期未知和未完成检索/筛选；没有观察到该 baseline 场景失败，不能声称后续 SKILL 对此场景带来已测改进。记录在 `behavior-baseline-001/`，只能作为已见 dev 证据，不冒充 held-out 或科学准确率。

提交收尾修正：首个合成 CSV 使用 CRLF，暂存后的 `git diff --cached --check` 将其识别成行尾空白；同一 shell 后续命令仍提交了 `59853f7`，检查未作为成功门槛拦住提交。该提交和首版 CRLF 输入/包/原 baseline 保留，不重写历史。示例随后仅将行尾 CRLF 改 LF（BOM/引用内换行/三条字段值不变），当前 LF 版新建 `s0-example-002/` 重放/移根通过，capture SHA `86aa65c9fb84ff356e6e03f8f19155ae5d32f8c71ca545f4ee47c52718be2dbe` /1739B。原 CSV SHA `5c13123551bae4fb8945a408136c37581a81e19bc8019f8027f226554fab4184`、新 SHA `3f39768346701ba7021ceb5c959c7c7f78f9100f675796fd51c13c8bcd8b9cad`；新旧版本均可从各自包核验。没有改生产代码，CRLF 功能仍由专项测试覆盖；后续提交检查单独确认退出码后才执行 commit。

## 未交付与保留边界

S0 尚无 Europe PMC client、RIS、自动检索/筛选、SKILL.md 注册或千篇调度，也未更新 A bundle 白名单来包含实验模块。下一批 S1a 做有界 Europe PMC 分页，S1b 再做导入/入口/发布，S2/Q/B/C/D 按总台账继续。

源码/示例无网络依赖，不写真实研究材料。旧 V3 原数据/首稿/失败产物不在本批写入范围；9partial/1needs_input/815 AI notes/0typed/0canonical/Hpending 不变。没有 push、远程 CI、发布、全局安装、配置改动或实际人工标签。单次 API 形状探针仅供后续设计，不是本批 API 能力验收。最终记录本地提交后继续 active goal。
