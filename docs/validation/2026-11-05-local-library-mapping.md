# L0b 本地正文与附件配对验收

日期：2026-11-05。起点 `36c53f7`，分支 `codex/research-scale`。状态：**工程验收通过（33 专项 / 698 全量 / 独立 SPEC 与 QUALITY）**。

## 实现与边界

新增 `mapping_contract.py`、`library_mapping.py` 和独立专项测试。输入明确 file_id、完整来源 pin、paper_id、正文/附件角色及用户声明或 AI 源内关系依据；无需搜索记录、DOI、URL 或下载历史。L0a 原四文件及旧 extraction runtime 不变。

包内仅有 `mapping.json` 与 `library/{inventory.json,files.json}`。两份清点元数据原字节复制，绑定实际 raw inventory SHA/大小，不用解析后重序列化的 hash 替代。移动包后无需原 index；包本身不含实际论文。

十类问题按冻结规则派生，保留未分配、不完整来源、缺正文/附件、多正文、共享正文及角色冲突；明确共用的附件是提示，不合并 paper/study。缺件或冲突可以冻结为有效 unresolved 包（退出3），明确的其他关系不丢弃。完整 source pin 才能绑定，不完整来源只能保留未分配/建议。

metadata-only 始终 `not_checked`，不继承上次核验。指定 source-root 才公开调用 L0a 对捕获的同字节清点副本核验实际完整来源；失败/缺失/变动/本次验证预算耗尽退出2，原清点有缺口但全部完整来源已验证才为 partial_checked。检查范围为 inventoried_files，不认证目录无新增文件。

scratch 和输出在明确来源/输入闭包之外，创建前检查；descriptor-relative/no-follow/nonblocking 捕获普通文件，原子不覆盖发布，mapping 最后。已观测 inode 的替换与未知 sentinel 保留；不声称抵抗同权限整个命名空间在最初 stat 前被接管。软链/FIFO/未知代码不执行。

AI关系证据是有来源的 actor 声明，本脚本不解析 PDF 验证页文语义，不认证 actor 身份；human_reviewed/analysis_ready 均为 false。L0b 不派发 worker、不复制物理来源、不提取数值；K0/L1/L2 和实际科学 H 仍待后续。

## 专项与保留证据

证据根：未入 Git 的 `work/research-scale-20261105/l0b-evidence/`。

- 单一 owner 依次 contract、派生规则、包/CLI/fresh source、发布/清理完成 RED→GREEN。v001/002/004/005/007/008/009/011 保留初稿、fixture 修正和实现失败；不覆盖为成功。
- 初稿最终普通33项通过1.520s，`-S`33项通过1.519s；含同 basename/同SHA不合身份、noncanonical原字节pin、迁根、source失败、JSON同限、scratch先拒绝、no-clobber与fd/earlyout异常清理。
- 专项1000 binding 场景是一个合成附件显式共用给1000个 toy paper，验证共享关系/完整payload/计数，只有1个实际来源；不能称为1000篇真实处理。
- 独立 SPECv001 PASS：55项合成检查及256组关系派生完整对照，原字节/双边pin、重填external anchor后的派生伪造、FIFO、fresh/partial来源、真实发布边界和writer/reader限额均按预期；三冻结SHA前后相同。QUALITYv001 PASS：另14组独立故障/类型/资源探针在Python3.9.6的-E -s -S -B环境通过，覆盖capture/read/fstat/实际link、未知inode/sentinel保留、输出目录替换、short/zero/error write与真实source deadline传播。有限资源测量呈索引规模增长；JSON cap限制序列化工件，不承诺Python RSS或最大输入性能。最终正常全量 `root-full-001.log` 为698 tests OK，479.625s，0 skip；冻结窗口内三源SHA与双审一致。前批665项只保留为历史基线。

## 根示例、迁移和规模试跑

根用 `root-example-workflow-001.py` 字面执行[四文件示例](../../examples/local-library-mapping.md)的三个命令块：4源文件/2 papers/4 bindings，resolved、4 assigned、0 unassigned；metadata-only not_checked，带源核验 checked。源 SHA/size/mtime不变。

实际移走原 index、移动 map，再复制来源和五个 production Python 文件到独立位置；无 Git/PYTHONPATH，`-E -s -S -B`、外部 PATH 为不存在路径，当前 CLI重新验证成功，mapping pin不变。`l0b-example-001/summary.json`记录 receipt/runtime/source pins；mapping SHA `ff89ec97d2c17a0a930135daa644ee2f22b8e03e55a6b8b1d9b0ce46b8752971`，2573字节。示例 actor 全部为明确合成，不冒充实际用户审查。

另一个根试跑 `l0b-scale-001` 使用1000个独立合成TXT（共41000B）、1000明确 toy paper/正文绑定，无共享或冲突：1000来源实际核验、1000 assigned、0未分配/未解决。单次 scan 0.188s、freeze含source核验0.542s、validate含source核验0.243s；原SHA/size/mtime不变。map468880B，SHA `678f9507f99dfc3ae5622c58fa88329d27f3d4a7975febbcc1724db979e6a271`。该结果只验证小文件清点/配对工程，不是PDF解析、模型取数、1000任务调度或科学质量。

根 `l0b-missing-001` 缺件试跑只有3个合成文件，保留paper-B必需附件supp-B的明确需求。实际CLI退出3，3来源checked但mapping unresolved，唯一issue为paper-B/missing_attachment/supp-B；paper-A两条完整关系原样保留，未分配0/未解决paper1。没有把“来源字节已验证”当成“材料齐备”。

## 最终冻结身份（与初稿及双审相同）

| 文件 | SHA256 |
| --- | --- |
| research_pipeline/mapping_contract.py | 65867a96594d9dee1874b8bce3ec35f0bbcbd95355a3b8dafa0465a0c0e2ab83 |
| research_pipeline/library_mapping.py | 2da6e562a941df135f8d5232ca65fb9f2f9827d39edaf43c1715a93598f186ab |
| tests/test_library_mapping.py | 28b6089c083b1b687ef7c6006121fbfca911e796b27ce3b8331e6f4da112aa77 |

最终源码pin、旧核心/L0a无变化与文档校验另存同批证据；不push/远程CI/安装/配置变更，整体goal active。
