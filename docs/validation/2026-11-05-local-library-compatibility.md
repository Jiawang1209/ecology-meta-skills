# K0 完整历史兼容登记验收

日期：2026-11-05。起点 `30063d4`。状态：**工程验收通过：8项K0、33项无site兼容、7项无site发布包、706项全量、独立双审和四条实际重放**。

## 变更范围

唯一生产变更为 `trusted_artifact_profiles.py` 的字面元数据追加，不改 import、任何函数 AST、evaluator、其余32个脚本、13份 instruction 或闭包选择规则。另新增 K0 单测，最小维护 V1/C423 两份既有测试的历史范围；总计四文件。

完整登记已核验 Git `80347b920f494b78f829538af5b4a1f2658b9269` 的46 runtime、33 collection、34 prediction pins，共113条/47个独立字节对象。原582条历史 pin、54个组合、4个 creator逐项保留；新增16个明确组合和第5个完整 creator，总695/70/5。没有笛卡尔扩权，不按单个已知文件授权混合实现。

保存的 implementation/toolchain 只作 hash 证据；重放入口和验证子进程选择当前受信代码。unknown/mixed runtime/archive拒绝；unknown/mixed/wrong creator不能取得current-local别名。已有未知 inert creator 在正确稳定标签下的严格重放语义保留，不把它改成全局拒绝。

## Task A：变更前真实生成的合成软件基线

在任何旧核心变更前，root以尚未修改的当前受信代码实际生成 V1 软件报告。完整46 runtime及evaluator先逐字节对齐Git，再读取原582/54/4规则；没有执行Git registry或包内保存代码。基线使用明确虚构的DOCX/表格，不是真实论文或人工金标准。

清理原临时输入后，当前CLI仍成功重放，1个当前typed child，原包239文件保持不变。外置原始 receipt：SHA `5653cc06639cbe707b833189034ecfa4871b9dd82272d4d9551f023cd239f997`，114124B。原标签current-runtime/current-predictions不重写。捕获时HEAD为30063d4；证据为未入Git的 `work/research-scale-20261105/k0-implementation-001/prechange/`，capture-v001.log、源码、commands、Git OID和三份完整库存保留。

## RED、修正与最终专项

- 新单测从固定受信80347 Git源码集合86个regular blobs自建临时 producer，完整核验后才生成虚构fixture；与依赖ignored目录或执行artifact保存代码不同。CI无需本机外置证据。
- v001保留共享fixture目录碰撞的首失败；v002修正owned测试目录后，缺新profile/pairs/alias产生有效RED。
- 第8个negative测试首次用F7 registry替换preK0 collection，实际上组成合法完整F7，应被接受。v005失败保留，改为经Git核实的C423单文件混合，生产metadata未变。v006跨测试修正窗口的退出99/source变化记录不当最终证据。
- 最终normal K0 v009为8项通过35.743s；最终`-S` compatibility glob v010为33项通过120.443s；最终`-S` bundle v011为7项通过。全部0skip/exit0，四源码SHA前后不变；v012冻结和v013汇总/日志SHA可交叉核对。旧bundle v007亦保留，不冒充最终四文件窗口。
- 独立SPEC PASS：从Git/literal重导出695/70/5及原582/54/4，且仅移除本批字面metadata后整个registry AST与80347逐节点相同；15个有限行为probe、四条实际原件/副本及23child证据和最终4SHA通过。
- fresh QUALITY PASS：独立980个creator/runtime/archive/label组合、15个完整库存负例、unknown inert稳定标签端到端、TaskD实际47源码/23child和六原件根/五外置receipt live pins均符合。探针自身历史表达式识别、macOS临时目录别名和不存在helper的失败版本保留，未改生产来迎合探针。
- root最终正常全量706 tests OK，525.310s，0skip；最终四文件SHA保持不变。前批698项只为旧基线。按已审定literal-only矩阵，不重复第二个完整full-S；focused no-site及下方实际子进程均另有执行证据。

## Task D：owned副本真迁根与当前CLI

根 `replay_owned.py` 先保护5个旧历史root及其外置receipts、再加本次preK0原包，复制四条必要路线到owned新目录、核对所有字节后真正移动副本。owned旧位置已不存在，所有原件仍在。最终重放由独立当前CLI进程执行：`-B -S -I`，Python socket及旧源/原件/owned旧路径读入口拒绝；向每个验证子进程传播guard并显式增加`-S`。

| 路线 | 文件数 | 当前验证子进程 | 结果 |
| --- | ---: | ---: | --- |
| 最早真实V1报告（A0/B4A008输入、B4B1 creator） | 617 | 10 | 通过 |
| 真实collection（A0路线） | 592 | 10 | 通过 |
| 原始B5合成软件V1（C423，原current-local标签） | 238 | 2 | 通过 |
| 本次preK0基线V1（新增第5 creator） | 239 | 1 | 通过 |

共23个子进程，实际argv/importroot/exit保留；仅允许当前B1固定子程序和当前scripts路径，不加载保存toolchain/implementation。四条包的原始manifest/标签/receipt SHA和大小未变，所有源与移动后副本完整pins前后一致；47个当前production source pins也一致。guard是Python instrumentation，不是OS隔离证明。

另外581 prediction与618 V2原件完整pins前后保留，但本批没有单独重跑这两条，不能称其本次实物重放通过。617内prediction与581原外置manifest SHA/bytes一致，故覆盖最老prediction链；V2行为由现有测试覆盖。最后旧F7 creator两条真实软件fixture回归由最终compatibility glob实际执行。

证据在 `prepared-001/`、`replay-001/`、prepare-v001.log、replay-v001.log；原件没有移动或清理。当前解释器和两个Poppler的实际路径/hash/可得性另存actual-runtime.json，harness不调用版本命令，也不从目录名声称测得版本。首份基线与历史包保留原状态，真实十篇仍9partial/1needs_input/815 AI未审notes/0typed/0canonical/Hpending。

## 最终候选身份

| 文件 | SHA256 |
| --- | --- |
| trusted_artifact_profiles.py | 30a12f9190ac7082207f12633117abe8afa87d8d0eef49ec26cc534d7717e7d6 |
| tests/test_k0_compatibility.py | 9e470f7724268f1591428d037c71c4a8a94acc11fda606767bfc506044a6a1c8 |
| tests/test_v1_creator_compatibility.py | c55fcc4e02d6e5788bacca8377d9ae15105d69e44b5348670f70b5d7053cfa0b |
| tests/test_c423_compatibility.py | d2dc400ca045183aeb0d2795f3ff1f0639163f43617163f6c3129b52ee8ea2b4 |

K0不新增PDF reader、OCR、local候选或科学审批。下一L1a真正改核心前，须以实际已提交的K0 parent捕获新的完整前驱并与PDF改动同行登记，避免自指且不丢失K0-current产物；不预造未来commit。L1b本地ZIP父子链、L2实际typed候选/复核/导出仍必做。整体goal active，无push/安装/网络配置修改，源码pin/文档检查后本地提交。
