# L0b：显式本地文献配对 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Root assigns one production owner and independent SPEC → QUALITY review; root owns shared docs and commits. L0a has passed final acceptance; root has promoted this reviewed plan. Start implementation after the L0a local commit, within this three-file scope.

**Goal:** 将明确文件—paper—角色绑定及依据冻结为可移动、严格验证的本地映射包，保留缺件、未分配和冲突；无需在线检索或逐文件人工批准。

**Architecture:** 新包携带 L0a 两份原样元数据和一份 mapping.json，不携带论文、PDF 或附件。L0a 字段和原四文件保持不变；通过其公开 validate_library 验证受限捕获的元数据副本。显式配对、关系覆盖与当前来源核验分别报告；不实现自动目录推断、worker、物理来源闭包或 K0/L1/L2。

**Tech Stack:** Python 3.9+ 标准库、unittest、现有 research_pipeline 公共契约与公开 validate_library；macOS/Linux descriptor-relative/no-follow 文件访问；无第三方包或网络。

---

## 1. 范围、文件边界及前置

本计划已由root在[L0a验收](../../validation/2026-11-05-local-library-inventory.md)后审定，依据[本地库设计](../specs/2026-11-05-local-library-design.md)的L0与[L0a计划](2026-11-05-local-library.md)的L0b。L0a公开字段/退出语义保持不变；编写时为待实施，现已按下方收尾记录验收；不要求用户重复选择执行方式。独立review001三处歧义已在draft003修正，review002为READY；各版草稿/审查保存在work/research-scale-20261105，不覆盖历史。

实施收尾：L0b已通过33专项/698全量（479.625s/0skip）、独立SPEC/QUALITY及根迁根/缺件/规模试跑，见[验收](../../validation/2026-11-05-local-library-mapping.md)。下方步骤保留编写时清单，执行事实以验收/开发日志为准；下一批K0兼容尚未实施。

仅新增：

| 文件 | 职责 |
| --- | --- |
| research_pipeline/mapping_contract.py | 精确 schema、limits、严格 JSON、引用/依据校验、纯派生统计 |
| research_pipeline/library_mapping.py | 有界输入捕获、L0a公开验证、闭合包发布/验证、CLI |
| tests/test_library_mapping.py | 合成库/映射、RED→GREEN、迁根/篡改/发布边界测试 |

不得改 `research_pipeline/__init__.py`、`library_contract.py`、`local_library.py`、`tests/test_local_library.py` 或旧 runtime/core/reader/creator/registry/profiles。root 管 README/GOAL/正式计划/验收/提交。所有源和测试材料合成；无真实用户库、网络或生产安装目录。

## 2. 冻结 CLI / API / 包闭包

```sh
python3 -B -m research_pipeline.library_mapping freeze --inventory INDEX_DIR --expected-inventory-sha256 SHA --input EXPLICIT_JSON --out NEW_DIR
python3 -B -m research_pipeline.library_mapping validate MAP_DIR
python3 -B -m research_pipeline.library_mapping validate MAP_DIR --expected-mapping-sha256 SHA --source-root SOURCE
```

freeze 可选 `--source-root SOURCE`；validate 可选 `--expected-mapping-sha256 SHA`。无默认扫描根、无 search 参数、无 `--inventory` 验证前置。全部命令必需参数不足/未知参数退出2；help只说明参数，不读取来源。SOURCE 为本次显式重新给定的根，不从包中执行路径。

| 模块 | 公共签名 / 结果 |
| --- | --- |
| mapping_contract | `MappingError(ValueError)` |
| mapping_contract | `strict_json(data, byte_limit)` → 对象；拒绝坏编码/重复键/非有限数字/超深/超字节 |
| mapping_contract | `validate_input(value, inventory, records)` → 规范输入dict；不修改调用者；inventory/records必须已由公开L0a validator验证 |
| mapping_contract | `derive_mapping(value, inventory, records)` → `{coverage, issues, mapping_status}` |
| library_mapping | `freeze_mapping(inventory_dir, expected_inventory_sha256, mapping_input, out, source_root=None)` → receipt；mapping_input是JSON文件路径 |
| library_mapping | `validate_mapping(mapping_dir, source_root=None, expected_mapping_sha256=None)` → receipt |
| library_mapping | `main(argv=None)` → CLI退出码；模块入口SystemExit(main()) |

新包闭包固定为：根仅 `mapping.json` 普通文件与 `library` 实际目录；library仅两个普通文件 `inventory.json`、`files.json`。每层拒绝额外条目、软链、特殊文件。library两文件逐字节复制L0a元数据，不重序列化；原索引可删除/移动而新包仍可独立metadata验证。这不是物理来源包。

纯函数validate_input的可信前置是inventory/records来自同一份已通过公开validate_library验证的捕获bytes；derive_mapping同样接收该已验证inventory/records及validate_input的规范返回值。纯helper只校验inventory_pin的精确键/类型/范围/SHA形状，并比较library_id及files_pin与已验证inventory的对应字段相等；它没有raw inventory bytes，不能核验自身sha256/bytes真实性。freeze和validate的library_mapping捕获边界必须分别计算**实际捕获原字节**的SHA和长度，与mapping中的inventory_pin.sha256/bytes精确比较后才可继续；freeze另比较必需expected_inventory_sha256。禁止用canonical_json(inventory)重建原字节pin。

receipt严格包含 `mapping_sha256`、`mapping_bytes`、`inventory_sha256`、`inventory_bytes`、`metadata_integrity`、`mapping_status`、`source_integrity`、`source_scope`、`verified_file_count`、`unverified_file_count`、`unverified_reasons`、`unvisited_entry_count`、`human_reviewed`、`analysis_ready`。两个false固定；source_scope未查为null，已查为inventoried_files。未查时verified/unverified counts及unvisited_entry_count为null、reasons为空数组，避免把未查误报为0个未核验。已查直接保留公开L0a验证返回的这些字段。receipt不写入包；无自嵌mapping hash。

| 情况 | 退出码 / stdout |
| --- | --- |
| 有效、mapping_status=resolved，当前source未查或checked | 0 / receipt JSON |
| 有效、mapping_status=unresolved，或当前source=partial_checked | 3 / receipt JSON；明确部分保留 |
| 参数、schema、pin、来源、预算耗尽、发布失败 | 2 / stdout空，stderr安全短诊断 |

metadata-only始终 `metadata_integrity=valid, source_integrity=not_checked`。包中不保存可冒充当前核验的source_checked布尔。指定source-root则调用公开L0a核验所有complete记录：成功checked/partial_checked，失败包括完整文件缺失/变动/软链/限额耗尽直接退出2，不能降级为成功。partial_checked意味着原capture有缺口，所有complete记录仍确实核验；不核验原prefix/error/changed/skipped字节。scope不承诺源根无新增文件。

## 3. 精确输入与输出 JSON

以下键均必需；每层拒绝未知键。对象键排序不作为输入前置，数组按明确规则规范化；writer输出canonical_json的ASCII bytes、排序键、紧凑分隔符、末尾换行、禁止NaN。定义中的`ID`均1–128 ASCII字母/数字/._-，首字符字母或数字；SHA为64位小写hex；byte/count为非负int且拒绝bool。

输入顶层精确键：`schema_version, inventory_pin, papers, declarations, bindings, proposed`；schema_version=`local-library-map-input/1`。输出mapping顶层精确键：`schema_version, inventory_pin, papers, declarations, bindings, proposed, coverage, issues, mapping_status, human_reviewed, analysis_ready`；schema_version=`local-library-map/1`。后5项派生，两个false固定，不接受输入预填。输出不加入时间或主机绝对路径以便确定性freeze。

| 对象 | 精确字段与类型 |
| --- | --- |
| inventory_pin | `{library_id: ID, sha256: SHA, bytes: int, files_pin: {path: "files.json", sha256: SHA, bytes: int}}`；捕获边界核对原字节SHA/长度，纯helper只核对shape及已验证inventory的library_id/files_pin |
| paper | `{paper_id: ID, expects_article: bool, required_attachment_ids: [ID]}`；附件ID只在同paper内唯一；空数组表示没有声明必需附件，不表示证明不存在附件 |
| declaration | `{declaration_id: ID, actor: actor, text: string}`；actor.kind必须human；声明冻结用户明确配对/目录规则原文，不执行规则 |
| actor | `{kind: "human"|"ai", id: ID}`；作者类型是归属声明，不是身份认证或human review |
| binding | `{binding_id: ID, file_id: string, source_pin: source_pin, paper_id: ID, role: "article"|"attachment", attachment_id: ID|null, actor: actor, basis: basis}` |
| source_pin | `{sha256: SHA, bytes: int}`；对应file_id的regular+complete源记录，分别等于source_sha256/observed_size |
| user basis | `{kind: "user_declared_layout", declaration_id: ID}`；引用存在声明；binding.actor可human或ai，AI物化用户规则仍是ai |
| ai basis | `{kind: "ai_source_checked", evidence: [evidence]}`；binding.actor.kind必须ai；至少1条证据 |
| evidence | `{file_id: string, source_pin: source_pin, locator: locator, statement: string}`；引用同inventory的regular+complete证据文件，可与绑定来源不同 |
| file locator | `{kind: "file"}`；表示实际文件级依据，不能把文件名相似当文件内关系证据 |
| page locator | `{kind: "page", first: positive_int, last: positive_int}`；first≤last |
| line locator | `{kind: "line", first: positive_int, last: positive_int}`；first≤last |
| proposed | `{file_id: string, paper_id: ID, role: "article"|"attachment", reason: string}`；不含pin/assigned状态/依据，不满足正文或附件需求；允许引用不完整文件 |

不存在study_id，paper_id不等于study身份。同SHA不合并file_id或paper；同basename不用于解析引用。paper_id在papers全数组唯一，declaration_id在declarations全数组唯一；即使重复对象完全相同也拒绝，不能先建dict覆盖后再校验。file_id必须存在于pin绑定的records，不能由输入路径另造；绑定正文attachment_id必须null，附件允许null或本paper声明的required_attachment_id。声明/证据引用完整解析；拒绝悬空引用。重复binding_id和重复(file_id,paper_id,role,attachment_id)均拒绝，避免靠新ID重复计数。proposed按(file_id,paper_id,role)唯一。

papers/declarations/bindings分别按paper_id/declaration_id/binding_id排序；每paper的required_attachment_ids排序；proposed按(file_id,paper_id,role)排序；证据按(file_id, canonical_json(locator), statement)排序且不重复。保留字符串原文，不清洗Unicode/换行。完整source_pin不可null；不完整源只能留unassigned/proposed，不能以prefix SHA伪造assigned。未使用declaration可保留，不提升任何关系。

ai_source_checked是actor声称实际查阅来源的可追溯依据，不是本脚本PDF/页文认证。statement必须非空；脚本核验结构和源pin，不解析PDF核对语义。仅文件夹/文件名相似只能proposed。无需逐绑定向用户要许可；AI可依据已有用户声明或实际关系证据冻结明确绑定。用户声明的存在不把AI动作改成人工，human_reviewed仍false。schema不接URL/HTTP/search历史/脚本/reader指令。

## 4. 有限 limits 与派生覆盖

mapping输入和输出各≤32MiB，深度≤32；papers/declarations/bindings/proposed每数组≤100000；每paper必需附件≤1024；每binding证据≤16；text/statement/reason为非空字符串且UTF-8编码≤4096 bytes；locator first/last≤2147483647。SHA/source bytes≤L0a policy.max_file_bytes，inventory/files大小遵守L0a 4MiB/256MiB；file_id必须直接匹配既有合法记录，relative_path遵守L0a规则。数组总组合仍受最终JSON cap，不截断输入冒充有效映射。reader/writer同一constants，降常量seam测试。

`coverage`精确键：`file_count, binding_count, paper_count, assigned_file_count, unassigned_file_count, source_incomplete_file_count, proposed_count, unresolved_paper_count`。按独立file_id计文件，按独立binding_id计bindings；source_incomplete为原非complete记录数。assigned含存在显式绑定的文件，即使关系冲突也不假称unassigned；冲突由issues表示。

每issue严格 `{code: CODE, paper_ids: [ID], file_ids: [file_id], attachment_id: ID|null}`；两个数组排序去重，issue排序按(code,paper_ids,file_ids,attachment_id或空字符串)，重复issues合并。**只有missing_attachment的attachment_id非null，其余所有code固定null。** 以下表精确冻结触发条件、生成粒度和完整payload；F表示触发的一个file_id，P表示触发的一个paper_id：

| code | 精确产生规则 / 阻塞性 | paper_ids | file_ids | attachment_id |
| --- | --- | --- | --- | --- |
| unassigned_file | 每个无binding的inventory文件一项；全局未解决 | [] | [F] | null |
| source_incomplete | 每个原非complete文件一项；全局未解决，可同时unassigned | [] | [F] | null |
| proposed_binding | 每条proposed产生，完整相同payload去重；未解决，不算已绑定 | [该条paper_id] | [该条file_id] | null |
| missing_article | 每个expects_article=true且article绑定数为0的paper一项；该paper未解决 | [P] | [] | null |
| missing_attachment | 每个未由attachment绑定满足的(P,required_attachment_id)一项；该paper未解决 | [P] | [] | 该required_attachment_id |
| multiple_articles | 每个article绑定数>1的paper一项；不自动选胜者 | [P] | 该paper所有article绑定的独立file_id | null |
| shared_article | 每个article绑定跨>1paper的file一项；相关paper未解决 | 该F的全部article绑定的独立paper_id | [F] | null |
| conflicting_roles | 每个同时存在article与attachment绑定的file一项；相关paper未解决 | 该F的全部两种角色绑定的独立paper_id | [F] | null |
| shared_attachment | 每个attachment绑定跨>1paper的file一项；仅提示，不合并paper | 该F的全部attachment绑定的独立paper_id | [F] | null |
| capture_incomplete | 原inventory.scan_status不是complete时全局一项；保留原traversal未知范围 | [] | [] | null |

除shared_attachment外任一issue令mapping_status=unresolved，否则resolved。unresolved_paper_count仅计带paper_ids的阻塞issue中独立paper数；文件未分配/全局capture缺口不虚构paper。某paper未解决不删除其关系或其他明确paper。map不创建dispatch_ready字段或发worker；未来只有关系明确且完整、**当时实际核验**的来源才可进入物理闭包和worker。shared_attachment提示本身不阻止明确共用关系；其他冲突要先解决。

## 5. 安全捕获、严格验证与新目录发布

新模块私有helpers固定职责：`_capture_library`取两固定原字节；`_load_snapshot`在owned临时根构造library闭包并调用公开validate_library；`_capture_mapping`捕获精确包；`_publish`发布；不调用L0a私有函数。

_capture_library先lexical检查输入叶根不是symlink，再规范化已有祖先；打开实际根目录fd，用dir_fd/O_NOFOLLOW读取固定两个普通文件，scandir流式最多观察第三项就拒绝闭包。每文件cap+1读足以拒绝超限，不读来源论文；fstat前后身份/size/mtime稳定，所有fd finally关闭。不解析包内路径作为打开指令。捕获完整bytes后计算actual inventory SHA/长度，比较expected_inventory_sha256（freeze）与输入或输出mapping的inventory_pin.sha256/bytes；严格解析inventory/files并检查files原字节pin。将**这些原字节**写到owned临时library闭包，先公开validate_library(snapshot, source_root, actual_inventory_sha256)；通过后才以同bytes解析所得inventory/records调用validate_input和derive_mapping。这样不依赖原index后来变化，也不把先验证A再解析未pin的B当同一次验证。L0a会做完整record/traversal/summary验证；新module不重写它。有效noncanonical JSON的空白/键顺序必须原样保留，不能用重序列化pin替代原pin。

mapping包validate先按固定闭包descriptor相对捕获mapping及library，核对可选external mapping SHA与精确输出键集合；执行上段raw inventory SHA/长度及files pin检查，并在owned临时library做公开L0a验证。只有此后才把输出schema转换为input schema调用同一纯validator，并重新派生coverage/issues/status逐字段canonical字节相等。派生字段不是输入事实。所有临时根用TemporaryDirectory并finally清理，不用正式用户目录作为测试材料。TemporaryDirectory创建前必须选定并检查scratch-parent：freeze用canonical out.parent，validate用canonical mapdir.parent；该父目录必须已存在且不等于/位于已选source-root、输入index闭包或输入map闭包内。检查通过后才可在其下创建owned scratch；临时根也不得进入这些闭包。不使用系统默认临时位置替代失败的检查，不回退到来源内。常规同级source/index/map共享外部父目录可用；若选定source-root本身涵盖该父目录，则清晰失败，要求先把metadata/output位置移到外部，不新增隐式CLI配置或自动移动输入。

freeze输入文件亦O_NOFOLLOW|O_NONBLOCK、regular、32MiB bounded strict读取，禁止FIFO挂起。out必须不存在，父目录已存在，既有out/symlink不碰；禁止out等于输入JSON文件、等于/位于输入index或给定实际source-root内，不自动创建来源内父目录。输入文件的父目录不是输入文件本身，不能因此概括禁写：input.json与out可同处一个外部父目录。先按上述scratch-parent规则检查，再创建owned staging构造并自校验整个包，最后独占mkdir(out)。固定内容使用已打开、身份核对的目录fd发布；library先建、两元数据先写，mapping.json最后作为完成标记。不以可替换的绝对路径重开输出后再写；不覆盖并发他人创建的条目。异常只清理本次已知创建的文件/目录，未知条目留下并报告失败；不递归删除未知目录。进程强杀不承诺整目录原子，缺任一闭包/marker必须验证失败。沿用L0a审查认可的发布原则，但不复制未经验收的race写法。

receipt计算实际mapping字节与inventory原字节；不将原源根/输出绝对位置写入包。可信external SHA能拒绝被替换的自洽包，不能靠包自洽证明原始论文真实。移根不比较旧inode/mtime，核验时读前后仍要稳定；source pin失败不会按同路径file_id自动重绑。重扫同file_id不同bytes必须新inventory pin+新map输出。

没有source-root时工具不知道原论文根，不能声称已证明out位于那个未知根之外；只核验明确已知的inventory边界。CLI说明调用者应选择独立外部输出位置，不从历史路径猜测原根。指定source-root时必须执行实际祖先关系拒绝测试。此边界不能用metadata-only的not_checked掩盖为已核验来源路径。

## Task 1：精确输入和最小fixture（RED→GREEN）

**Files:** Create mapping_contract.py, test_library_mapping.py。

- [ ] 1. 写unittest临时根fixture：source/index/map为同级；source/a.txt=`b"article"`、source/s.csv=`b"x,y\n"`；用公开scan_library创建index。以实际SHA/size构造两绑定、一paper、human声明、ai物化actor；所有ID固定，fixture从disk原字节计算inventory_pin，不硬编码SHA。写test_validate_explicit_flat_map_returns_canonical_input与test_actor_cannot_be_upgraded，前者应接受，后者把ai_source_checked actor改human应MappingError。
- [ ] 2. 运行 `python3 -B -m unittest discover -s tests -p test_library_mapping.py -v`；预期新模块/函数缺失RED，不接受测试语法错误。
- [ ] 3. 实现本稿精确键表、limits、strict_json及validate_input：以前置已验证inventory/records调用，先严格基础类型/上限并拒绝paper_id/declaration_id重复，再建ID字典，最后引用/complete pin/basis/排序校验；inventory_pin只查shape、library_id和files_pin，raw SHA/长度留capture边界；copy后返回。复用library_contract的LibraryError、canonical_json、is_sha等公开函数，转换错误为MappingError；不导入私有函数，不读取来源。
- [ ] 4. 加subTest拒绝矩阵：未知/缺键、重复JSON键、NaN/Infinity、bool bytes、ID边界、坏Unicode/深度/字节、未知paper/file/declaration、pin shape/library_id/files_pin错、非complete assignment、坏locator/证据空集、article附件ID非null、重复绑定tuple；paper_id/declaration_id分别覆盖完全相同与内容冲突的重复条目，均拒绝。添加合法Unicode换行statement、same basename不同file_id、human声明+ai动作接受；测试类型声明不等于身份认证。
- [ ] 5. 重跑专项；此Task契约测试GREEN，保留证据；本批尚未完成，不中途commit。

## Task 2：派生缺件、冲突与明确部分（RED→GREEN）

**Files:** Modify mapping_contract.py, test_library_mapping.py。

- [ ] 1. 写test_missing_and_conflict_matrix，以纯输入表逐项构造第4节每个issue；assert完整issue对象、coverage计数和status，不只assert字符串包含。当前derive_mapping缺失/错误应RED。
- [ ] 2. 实现derive_mapping：用file_id→bindings和paper_id→bindings索引，逐规则生成有限issues并去重排序；coverage从records和validated input重算。shared_attachment仅提示；任何其他issue未解决。相同SHA不得作为paper/group键。
- [ ] 3. 加组合测试：paperA缺附件、paperB明确绑定仍保留；多正文不挑选；同article跨paper/跨role冲突unresolved；空库+无paper resolved；不完整文件proposed保留但不能满足需求；有complete文件的bounded index产生capture_incomplete，明确绑定不丢。共享附件测试使用**独立、仅一个complete文件F的完整清点库**，不复用含额外article文件的Task1库；完整输入fixture如下，PIN/F/inventory_pin从该库已验证records和raw bytes实际计算。

```python
shared_input = {
    "schema_version": "local-library-map-input/1",
    "inventory_pin": inventory_pin,
    "papers": [
        {"paper_id": "paper-A", "expects_article": False, "required_attachment_ids": ["supp-A"]},
        {"paper_id": "paper-B", "expects_article": False, "required_attachment_ids": ["data-B"]},
    ],
    "declarations": [{"declaration_id": "D", "actor": {"kind": "human", "id": "user"},
                      "text": "同一附件明确属于paper-A的supp-A和paper-B的data-B。"}],
    "bindings": [
        {"binding_id": "bind-A", "file_id": F, "source_pin": PIN, "paper_id": "paper-A",
         "role": "attachment", "attachment_id": "supp-A", "actor": {"kind": "ai", "id": "agent"},
         "basis": {"kind": "user_declared_layout", "declaration_id": "D"}},
        {"binding_id": "bind-B", "file_id": F, "source_pin": PIN, "paper_id": "paper-B",
         "role": "attachment", "attachment_id": "data-B", "actor": {"kind": "ai", "id": "agent"},
         "basis": {"kind": "user_declared_layout", "declaration_id": "D"}},
    ],
    "proposed": [],
}
expected_issue = {"code": "shared_attachment", "paper_ids": ["paper-A", "paper-B"],
                  "file_ids": [F], "attachment_id": None}
expected_coverage = {"file_count": 1, "binding_count": 2, "paper_count": 2,
                     "assigned_file_count": 1, "unassigned_file_count": 0,
                     "source_incomplete_file_count": 0, "proposed_count": 0,
                     "unresolved_paper_count": 0}
```

断言issues恰为`[expected_issue]`、coverage恰为expected_coverage、mapping_status=resolved，不选某个attachment_id或拆成两issue。
- [ ] 4. 重跑专项GREEN；验证输出顺序对输入数组排列不敏感，输入对象未被修改；不产生study/dispatch/job/HTTP字段。

## Task 3：闭合包和最小CLI（RED→GREEN）

**Files:** Create library_mapping.py; Modify test_library_mapping.py。

- [ ] 1. 写test_freeze_then_metadata_validate：执行freeze生成固定闭包，receipt mapping/inventory SHA等于实际字节，library副本字节等于原index；metadata-only validate为not_checked；移走原index后仍有效。resolved退出0，缺件但有效输出退出3。
- [ ] 2. 运行专项确认RED；实现CLI/API及第5节_capture_library/_load_snapshot/_capture_mapping/_publish；只依赖公开L0a API，JSON cap与fixed pins先行。main捕获MappingError/LibraryError/预期OSError为安全短诊断2，不输出绝对路径/traceback；不把KeyboardInterrupt当成功。
- [ ] 3. 写missing args/help空扫描、输入FIFO/软链拒绝、package额外/缺失/软链文件、篡改mapping更新external SHA但伪造derived字段仍拒绝、篡改files更新files pin但record不自洽仍由L0a拒绝；writer self-validate不允许生成自身拒读的包。加入valid noncanonical inventory回归：将合成index的inventory写成等价缩进/不同键顺序JSON，files及其pin不变；用实际新raw SHA/长度更新输入pin和freeze expected anchor，freeze/独立validate成功且副本原字节一致；把输入pin或包内pin换成canonical重序列化的SHA/长度（其余parsed inventory相同）则capture边界拒绝。分别覆盖freeze/validate，不要求纯validate_input凭parsed对象识别raw pin差异。
- [ ] 4. 重跑专项GREEN。检查metadata-only不访问source-root；输入声明文本里出现路径/HTTP字符串仅作为用户原文，不执行、不形成HTTP provenance字段。保留证据，本批尚未双审，不中途commit。

## Task 4：当前来源核验、迁根及旧pin失效（RED→GREEN）

**Files:** Modify library_mapping.py, test_library_mapping.py。

- [ ] 1. 写test_relocation_and_stale_pin：复制合成source到新根，移动map，原source/index移走；metadata-only仍not_checked，新root bytes相同可checked；复制inode/mtime不同不影响。改新root bytes或缺complete文件立即exit2/空stdout，不写历史checked。
- [ ] 2. 实现source_root透传owned snapshot的公开validate_library，精确保留其source scope/count/reasons，不从metadata SHA替代来源读取。捕获snapshot已锚定inventory/files，不在原index上再次验证后误用别的bytes。
- [ ] 3. 加partial index且有complete记录：来源验证成功partial_checked、exit3、不完整项保持未核验。patch公开validate_library模拟verification_budget_exhausted、source变化/软链错误，确认fresh失败exit2；另保留至少一条真实源变动集成测试，不全靠mock。
- [ ] 4. 同路径改bytes后重扫生成新index，file_id相同但inventory/source pin不同；旧input对新index冻结拒绝，不能自动更新源SHA。trusted external mapping SHA拒绝自洽整体替换；无可信anchor时只声称结构/pins自洽。
- [ ] 5. 重跑专项GREEN；完整来源当前核验只提供未来dispatch前置之一，本批无任务派发/物理复制。

## Task 5：上限、只读和发布回归（RED→GREEN）

**Files:** Modify test_library_mapping.py；fix只在两个新package文件。

- [ ] 1. 对同一shared limits patch小JSON/string/array/depth上限，writer和reader均拒绝；输入/输出不截断后继续成功。超限失败无完整貌似成功包。source/index/input map前后SHA/size/mtime snapshot相同，不比较atime。加入路径矩阵：input.json与source/index/map同处外部tempbase可用；out等于input文件、out位于index/source内拒绝；freeze/validate scratch-parent位于已选source/index/map内时，在TemporaryDirectory创建前拒绝且没有新增条目；source-root覆盖scratch-parent时清晰失败，不回退默认tmp或来源内。
- [ ] 2. 注入捕获期间文件替换/改写，要求拒绝或取得满足完整pins的同一字节版本；注入发布out目录替换/并发新条目，确保不向替代目录写、不覆盖他人内容、不递归清未知内容。已有out sentinel始终原样。所有descriptor和owned temp最终关闭/清理。
- [ ] 3. 运行 `python3 -B -m unittest discover -s tests -p test_library_mapping.py -v` 和 `python3 -S -B -m unittest discover -s tests -p test_library_mapping.py -v`，预期全部PASS；root给唯一日志，不覆盖旧证据。合成1000绑定可作工程smoke，不称科学效果。
- [ ] 4. root运行 `python3 -B -m unittest discover -s tests -v`、`git diff --check`，比较L0a原四文件与旧核未变化；完整测试→SPEC→QUALITY独立审查通过→root更新docs/验收→按exact三文件与root文档清单本地commit，不push。修复后重跑相关测试并复审，不以中途GREEN代替本批完整流程。

## root审定检查

- [x] L0a已验收，当前公开validator真实行为与第2节checked/partial_checked相符；原四文件不改。
- [x] 精确schema/issue规则/limits/exit无二义；shared_attachment提示不等同正文或角色冲突。
- [x] 三元数据文件闭合可移动；source_root验证可选且fresh，index从未冒充物理来源。
- [x] AI归属/声明/证据保留而human_reviewed=false；paper不等于study，无search前置。
- [x] 未分配、未知capture范围、缺件和冲突可有效冻结为exit3；明确部分保留，不强求每文件人工许可。
- [x] K0旧运行时封存、L1真实PDF/附件读取、L2typed候选/复核/导出未提前实现；未来只允许完整且当时核验的来源dispatch。
