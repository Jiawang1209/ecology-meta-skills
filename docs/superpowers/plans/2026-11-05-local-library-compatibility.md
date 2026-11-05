# K0 finite whole-profile compatibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Root promoted this independently reviewed plan after accepted L0b commit 57c6c9c438e1b9b4e7b73c616b43a22d116e569c. K0 implementation has passed acceptance; see the completion record below. Root assigns one source/test owner, then independent SPEC → QUALITY review. Root owns shared docs and commit. The L0b commit and plan-promotion gates are satisfied. Root must complete Task A before the owner changes registry code.

**Goal:** 在修改旧核心前，将已知80347b9完整实现登记为有限历史runtime/archive/creator身份，保住全部已有582历史条目、13instruction及原始V1标签，拒绝未知/混合授权。

**Architecture:** 沿用既有 `LEGACY_RUNTIMES`、`LEGACY_ARCHIVES`、显式 `ALLOWED_PAIRS`、整库 `V1_CREATOR_PROFILES`。新增46/33/34完整库存与16个精确组合；current仍动态测量当前受信源码。保存实现只作hash证据，验证入口及所有child固定为当前受信代码。

**Tech Stack:** Python3标准库、unittest、不可变Git对象；已有B1/B3/evaluator CLI；合成fixture与受控外置证据。无依赖安装、网络、PDF新reader、L1/L2实现。

---

L0b acceptance: [validation](../../validation/2026-11-05-local-library-mapping.md), commit `57c6c9c438e1b9b4e7b73c616b43a22d116e569c`. Draft002 and independent review002 are READY; draft001/review001 remain preserved. K0 baseline capture, implementation and runtime acceptance have passed; original planning gates below are retained as the execution record.

实施收尾：K0已通过8项normal、33项-S compatibility、7项-S bundle、706全量（525.310s/0skip）、独立SPEC/QUALITY和四条实物迁根/23当前child，见[验收](../../validation/2026-11-05-local-library-compatibility.md)。上方及下方待办语句保留编写时规划状态，执行事实以本收尾、验收和开发日志为准；下一L1a/L1b/L2尚未实施。

## 1. 前置、权限与确切边界

工作树：`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree`（下称 W）；证据新根：`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/k0-implementation-001`（下称 E；必须exclusive新建，不复用已有非空目录）。审计依据：`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/k0-readiness-001/report.md`及同目录Git/inventory/pairs证据。

- [x] Root先完成L0b代码/例子/shared docs的独立验收与本地commit；记录确切HEAD。K0此时尚未实施。本计划不授权把未提交L0b混入K0，不得抢改其文件。
- [x] Root确认旧skill和evaluator对80347b9逐字节仍相同；若不相同，停止本计划的数量/身份假设，先审计差异，不能强套已生成inventory。
- [ ] Root先在改任何旧skill文件之前完成下文preK0 synthetic V1生成、原始外置receipt、source pins与Git导出；只有此项证据封存后production owner才能改registry。
- [ ] 唯一source/test owner只修改下表4个文件（仅registry是生产文件，另外3个均为tests）。Root负责正式计划、README/GOAL/validation、外置实际验收harness和commit；独立reviewer只在各自新证据目录写审查，不改代码。若审查修复，再由同一owner改、定点复验、重审。

| 文件（相对W） | 操作/函数与责任 |
| --- | --- |
| `skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py` | 追加三个完整literal profiles、16pairs、第五creator tuple；不改现有matchers/contract/schema |
| `tests/test_k0_compatibility.py` | 新增K0 immutable whole库存、精确pairs、移动原始V1、wrong/mixed/unknowncreator及current-child证据测试 |
| `tests/test_v1_creator_compatibility.py` | `COMMITS`增加`k0-pre`完整提交；已有exact creator tuple预期增第五项；全局总量582改695并新增baseline582原样断言；F7 actual筛选限定历史cohort，精确保留113/47/14与现有negative cases |
| `tests/test_c423_compatibility.py` | 仅维护`test_C423_pairs_are_deliberate_supported_producer_mappings`的historical actual筛选，固定原C423/F7/current范围；原positive/negative admissions、期望历史14不变 |

不新增repo内开发期导出器。现有外置audit已有全部113条；实施期用下文外置捕获器复核并生成literal，避免把开发工具加入runtime。`batch_jobs.py`、`batch_collection.py`、`benchmarks/evaluate_extraction.py`、33旧Python中其余32个、13instruction、上述三份test之外的旧tests及全部旧报告不得随手修改。不得引入外部reader资源闭包新规则、PDFdispatch/channels、候选、统计或检索功能。

## 2. 冻结的身份与数量不变量

权威前驱Git source commit：`80347b920f494b78f829538af5b4a1f2658b9269`（也与最后core提交`cdddfe21c00578f16eb7ea22e34f825e8841effa`相同）；当前L0b commit只作工作树父提交，不替换这一已核验source身份。profile ID固定：

```python
LEGACY_RUNTIMES['legacy-k0-pre-runtime']
LEGACY_ARCHIVES['legacy-k0-pre-collection']
LEGACY_ARCHIVES['legacy-k0-pre-predictions']
```

| 不变量 | preK0 | K0后 |
| --- | ---: | ---: |
| 历史runtime/archive inventory总条数 | 582 | **695 = 582 + 46 + 33 + 34** |
| 新前驱整体独立byte SHA/Gitblob | 无登记 | **47** |
| 显式compatibility tuples | 54 | **70 = 54 + 16** |
| V1 creator tuple数量 | 4 | **5** |
| 当前非pyinstruction pins | 13 | **13，逐字节不变** |

46runtime = 33py+13md，无json；collection为33个平铺py；prediction/creator是33py+evaluator共34个。每个新profile保存完整source_commit。原582条对象的每一值、54tuple、4creator tuple、全部CONTRACTS/POLICY/DERIVATION保持原样。

新16tuple严格由preK0现有14个 `archive_id.startswith('current-')` 条目映射，另加2桥接：

```python
new_pairs = {
    ('legacy-k0-pre-runtime' if r == 'current-runtime' else r,
     a.replace('current-', 'legacy-k0-pre-'), policy, contract)
    for r, a, policy, contract in BASE_ALLOWED_PAIRS
    if a.startswith('current-')
}
new_pairs |= {
    ('legacy-k0-pre-runtime', 'current-collection',
     'batch-collection/1', 'b3-replay-index/1'),
    ('legacy-k0-pre-runtime', 'current-predictions',
     'current_attempt_field_assertions/1', 'b4a-current-attempt-assertions/1'),
}
assert len(new_pairs) == 16
```

production源只放生成后明确的frozenset literal，不运行上述开发期枚举、不做cartesian product。完整预期见审计 `proposed-minimal-pairs.json`；独立reviewer必须从Git父规则重导出比较，不能仅信此JSON。

第五creator仅追加：

```python
('legacy-k0-pre-runtime', 'legacy-k0-pre-predictions')
```

不得为了接受V1把`v1_creator_local_validation`放宽：完整physical membership、34个已知字节和每项input identity都须匹配。unknown/mixed runtime/archive拒绝；unknown/mixedcreator不能获得current-local别名。现有未知inertcreator在**已记录正确稳定标签**时的严格replay语义保留，不能把无alias等同全局拒绝保存implementation。

## 3. Task A — 变更前外置synthetic V1与Git冻结（root先做）

- [ ] 新建E并记录 `git rev-parse HEAD`、`git status --short`、实际解释器绝对路径/hash/version；固定运行所用解释器，后续root CLI及child用同一实际解释器。不得安装Poppler或换依赖以掩盖兼容差异。
- [ ] 写E内 `capture_pre_k0.py`（开发期harness，不提交）。确切CLI：

```sh
python3 -B -S /Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/k0-implementation-001/capture_pre_k0.py --repo /Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree --source-commit 80347b920f494b78f829538af5b4a1f2658b9269 --out /Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/k0-implementation-001/prechange
```

参数精确，out必须新建、在repo旧skill/来源/原始报告之外。该脚本只import**当前受信W代码**；通过固定Git子命令 `rev-parse COMMIT^{commit}`、`ls-tree -rz --full-tree COMMIT -- skills/ecology-meta-extraction`、`show COMMIT:PATH`、`rev-parse COMMIT:PATH`取历史字节；不import/exec/compile/runpy Git blob，不运行artifact toolchain/implementation。Git路径来自既定完整skill规则与固定evaluator路径，不从来源metadata找可执行入口。

固定输出：`source-pins.json`（113条、三个source inventory SHA及Gitblob OID）、`runtime.json`（46pins）、`collection.json`（33pins）、`predictions.json`（34pins）、`base-profiles.json`（原582条）、`base-pairs.json`（54tuple）、`new-pairs.json`（16tuple）、`base-creators.json`（4tuple）、`profile-additions.py.txt`（将要追加的literal）、`original-report/evaluation.json`及其完整封闭包、外置`evaluation-receipt.json`、`original-report-pins.json`、`commands.json`、`summary.json`。所有JSON仅元数据，保存code不执行。runtime/collection/prediction canonical SHA必须分别为审计中的`5976df…52e1`、`02acda…4e6`、`a36839…95`完整值。

base规则从当前受信模块取值之前，先将其及完整46/34来源对上述Git逐字节核验；这使import的是**尚未变更的当前受信模块**，而不是执行Git blob。三类新增pin只由Git原字节SHA/长度生成，不接调用者自报hash。base snapshot记录后不得重写；后续review用literal-only AST重新读Git规则（仅literal/已知POLICY、DERIVATION标量、ALLOWED_PAIRS集合并集与frozenset包装；不支持任何其它call/expression），独立确认582/54/4。

合成报告生成使用当前已有受信fixtures，核心代码应为：

```python
import json
import sys

def write_exclusive(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
        stream.write('\n')

sys.path[:0] = [str(repo/'tests'), str(repo/'benchmarks')]
import test_reference_evaluation as f
case = f.ReferenceEvaluationTests()
case.setUp()
try:
    case.source_fixture()  # invented DOCX/table only; no actual papers/reference
    receipt = case.evaluate(name=str(out/'original-report'))
    report = f.batch.load(receipt.path)
    assert report['schema_version'] == 'extraction-evaluation/1'
    assert report['reference_pin'] is None
    assert report['freeze_validation']['runtime_profile_id'] == 'current-runtime'
    assert report['freeze_validation']['archive_profile_id'] == 'current-predictions'
    # Exclusive write outside original-report, raw SHA/bytes from returned receipt.
    write_exclusive(out/'evaluation-receipt.json', receipt.__dict__)
    write_exclusive(out/'original-report-pins.json', f.batch._pins(out/'original-report'))
finally:
    case.doCleanups()
```

`write_exclusive`使用`open('x')`、JSON有限值、真实换行；输出已存在则失败。out及sys.argv解析后先canonicalize/验证；不得依赖case临时原run继续存在。cleanup后当前CLI可验证原报告，保存此preK0通过的完整argv/stdout/stderr/exit与child路径。receipt只在包外保存，之后不能为修复兼容改其sha/bytes或原报告labels。

- [ ] Root记录baseline捕获成功、原labels及pins封存，再允许唯一owner写K0源码。若此处失败，保留错误/partial evidence，换新attempt修复捕获；不能先改registry后补一个“原始”fixture。

## 4. Task B — RED：自包含Git producer基线、精确库存/组合及creator回归

- [ ] 唯一owner新增 `tests/test_k0_compatibility.py`；helper从固定80347b9的Git对象获取字节，复用现有fixtures，不能从artifact import测试入口。至少定义以下named tests：

| 测试类 `K0CompatibilityTests` 的精确方法名 | 必须触发的行为 |
| --- | --- |
| `test_k0_preserves_582_and_registers_113_immutable_git_entries` | old582逐项原样、新113对Git、总695 |
| `test_k0_adds_exactly_16_pairs_without_cartesian_authority` | old54、新16、总70及非法组合 |
| `test_k0_keeps_all_13_instruction_pins_byte_identical` | 非py实际bytes、pins、已知Git相同 |
| `test_original_pre_k0_v1_true_move_keeps_receipt_and_labels` | 原外置receipt迁址、标签原样及当前child |
| `test_k0_creator_over_f7_runtime_aliases_only_its_own_outer` | 第五creator只能改自身archive-local标签 |
| `test_k0_unknown_mixed_or_wrong_creator_cannot_alias` | 未知、混合、错误creator均无别名授权 |
| `test_unknown_inert_creator_with_stable_labels_keeps_strict_replay` | 未知inert实现但正确稳定标签仍依严格语义重放 |

Implementation owner必须实现以下断言和真实操作后才运行RED。第一项逐条验证原582值相等，新46/33/34排序完整成员对Git SHA/bytes，unique47，总695；第二项核对old54 unchanged、exact new16、total70，以及current-runtime→newlegacy、newlegacy→F7旧archive、wrongpolicy/derivation拒绝；第三项读取13非py原字节与Git相等且既有constant不变。

**Committed unittest与Task A外置证据是两套独立责任。** 所有新unittest必须只依赖当前checkout、已存在的固定可信Git对象和标准库，不能引用E、忽略目录、作者Mac绝对路径、Task A receipt或现存真实包；缺这些外置材料不能skip必需回归。W在tests中由既有 `fixtures.archive.ROOT` 派生，不写死路径。Task A仍必须先在未改core的当前W生成真实pre-mutation外置receipt，Task D必须重放它的**原字节**；自包含测试不能代替或事后重建Task A证据。

自包含测试使用唯一受信producer commit常量 `PRE_K0_COMMIT='80347b920f494b78f829538af5b4a1f2658b9269'`。优先复用 `test_v1_creator_compatibility.git_checkout(destination, commit)` / `git_bytes(commit, path)` 与其已有 `test_reference_evaluation.ReferenceEvaluationTests.source_fixture/evaluate` 构建模式。现有 `original(cohort)` 会在调用内部先执行producer，不能直接绕过下述**执行前完整Git字节核验**；新helper `pre_k0_original()` 应复用checkout/get-bytes后再核验，然后执行同一公开fixture生成流程。

已知path集合固定为这个commit下Git列出的三个且仅三个根：`skills/ecology-meta-extraction/`、`benchmarks/evaluate_extraction.py`、`tests/` 的全部tracked regular blobs（80347当前确认为86个、全部mode100644；这是测试producer源码集合，不等于46个runtime）；不能从artifact metadata、工作树新增文件、ENV或命令行扩展。对 `git ls-tree -rz --full-tree PRE_K0_COMMIT -- skills/ecology-meta-extraction benchmarks/evaluate_extraction.py tests` 的每条要求type=blob、mode=100644，root-relative路径无escape；拒绝symlink/submodule/特殊模式。完整列名须等于checkout实际普通文件全集，逐项用 `git show PRE_K0_COMMIT:PATH` 与checkout原字节相等并核对length/SHA，保存对应blob OID；固定46runtime/33collection/34prediction与13instruction清单另对齐。所有真实导入的fixture helper都来自已核验tracked tests，不只验证producer根文件。Git profile/pair导出保持literal-only AST，**不执行registry blob以取授权值**。

测试setUp复用现有fixture `setUp` 的 `tempfile.TemporaryDirectory()`和`addCleanup`，在其owned `self.root` 中exclusive创建 `trusted-pre-k0-source`、`original`、`owned-copy`、`moved`四个分离位置。只有完整核验通过后，才用实际 `sys.executable` 和 `-B -S` 运行这个明确选定、固定commit的trusted producer checkout；不得使用下载/未知commit/包内路径。producer核心与Task A相同，但out为owned临时 `original/report`；返回原始 `EvaluationReceipt.__dict__`，caller在 `original/evaluation-receipt.json` 保存（在report包外），核对原V1/current-local labels、complete pins。此例外仅是**测试生成受信原始软件产物**，不是赋予artifact保存的 `implementation/`、`toolchain/` 验证权；后续验证只import当前checkout受信代码，不运行保存实现。

执行producer子进程完成并记录receipt/pins后，先清理 `trusted-pre-k0-source`（或将其路径加入guard拒读），同时producer原case临时root在finally里cleanup；确认后续replay不依赖producer源或原case位置。对owned `original/report` 做新的 `owned-copy/report` 副本并核验完整pins，真正move此owned副本到 `moved/report`；`owned-copy/report`必须不存在，original/report保持原样。只重定位**外置receipt的path**，保持sha/bytes及包内全部bytes。测试在当前 `batch/evaluation` 下重放并断言legacy-k0-pre身份、原current-local labels未重写；patch subprocess.run记录所有validator child的当前checkout scripts路径，patch socket拒网并传播old-producer/original/old-copy路径guard。tearDown/finally仅清理这个TemporaryDirectory下owned材料，不清理repo、E或任何真实原件。

完整工作路径均用 `self.root / ...`、`ROOT / ...`；tests的普通discover命令无需额外fixture参数，fresh checkout含所需历史Git对象即可复现。历史Git对象缺失应明确报source前置失败，不能自动联网fetch或skip兼容断言。

unknown/mixedcreator测试复用既有`repin_report` adversarial模式以测试不能仅靠重pin授权；wrong-known完整creator、仅替换evaluator、额外未列physical `.txt`/nested文件、subsetpins都不能获得alias。稳定标签未知inertcreator测试保留现有通过语义；artifact内保存py可写`raise AssertionError('never execute saved code')`但不得执行。

- [ ] 在旧registry保持不变时运行：

```sh
python3 -B -S -m unittest discover -s tests -p test_k0_compatibility.py -v
```

预期核心新增profile/alias测试RED：缺`legacy-k0-pre-*`或原current匹配随现场变化失效；保存完整log和exit。单纯test导入/fixture错误不算有效RED。不要先调全局旧测试695/fifth预期导致大范围无意义红。

## 5. Task C — GREEN：只追加有限metadata

- [ ] Owner将Task A的 `profile-additions.py.txt` 确认来自80347b9后追加到registry，源形态：

| 追加对象 | 完整literal来源（Task A生成；不得在运行期读JSON） | 元字段 |
| --- | --- | --- |
| `LEGACY_RUNTIMES['legacy-k0-pre-runtime']` | E `/prechange/runtime.json` 的完整46pins | `source_commit=80347b920f494b78f829538af5b4a1f2658b9269` |
| `LEGACY_ARCHIVES['legacy-k0-pre-collection']` | E `/prechange/collection.json` 的完整33pins | 同source_commit，`kind=collection` |
| `LEGACY_ARCHIVES['legacy-k0-pre-predictions']` | E `/prechange/predictions.json` 的完整34pins | 同source_commit，`kind=predictions` |

实际生成的 `profile-additions.py.txt` 必须包含全部113条pin的完整Python literal，无省略号、导入JSON调用或未定义变量。追加16明确tuple、第五creator tuple，不改函数体、CONTRACTS、13instruction。更新既有V1测试`COMMITS['k0-pre']`和五项tuple/695总量预期；`COMMITS`增加第五生成来源只为新cohort，不能按其长度或遍历全部COMMITS自动改变F7的expected producer集合。F7局部113/47与独立历史14不变；原582、54、4值逐项相等，不因新总量而改写旧snapshot。

两份旧cohort测试必须作以下精确projection维护，不把历史14改16，不改成subset，不删除K0的合法F7/C423 producer边：

```python
# tests/test_c423_compatibility.py, only this historical actual selection.
historical_archives = {
    'legacy-c423-collection', 'legacy-c423-predictions',
    'legacy-f7-collection', 'legacy-f7-predictions',
    'current-collection', 'current-predictions',
}
actual = {
    pair for pair in profiles.ALLOWED_PAIRS
    if pair[1] in historical_archives
    and (pair[0] == 'legacy-c423-runtime'
         or pair[1].startswith('legacy-c423-'))
}
self.assertEqual(len(expected), 14)
self.assertEqual(actual, expected)

# tests/test_v1_creator_compatibility.py, F7 historical actual selection.
actual = {
    pair for pair in profiles.ALLOWED_PAIRS
    if pair[1] in {'legacy-f7-collection', 'legacy-f7-predictions'}
    or (pair[0] == 'legacy-f7-runtime'
        and pair[1] in {'current-collection', 'current-predictions'})
}
self.assertEqual(len(expected), 14)
self.assertEqual(actual, expected)
```

两函数原positive `admit_pair`与negative current→old / old→wrong-old cases完整保留。新的C423/F7→K0各两条边由K0新test的**exact16及whole70 equality**独立负责。原始14 expected来自各自已知Git历史规则，不能用今天全量邻接表反推修改它。K0新test的literal-only snapshot helper可在F7方法内部复用，以替换现有exec/compile取Git registry的方式；不从artifact执行授权代码。

- [ ] 运行GREEN与受影响定点：

```sh
python3 -B -S -m unittest discover -s tests -p 'test_*compatibility.py' -v
python3 -B -S -m unittest discover -s tests -p test_skill_bundle.py -v
```

预期全部通过；这就是最终矩阵的两条focused no-site，不再逐模块重复同一批测试。若绑定的是最终4文件hash，Task E由root审读原log复用，不再运行同命令。V1旧四creator/new第五、最老A0 public freeze/currentchildren、混合库存、未知profile、错误pair必须覆盖。每次保存command、exit、stdout/stderr和before/after sourcepins。除非失败指出确切缺口，不扩大生产文件范围。

## 6. Task D — root 有限实际迁根验证

已在准备期仅检查下表receipt/manifest元数据与目录条目，没有打开PDF或执行保存代码。以下路径均实际存在；文件数是当前清点，不是科学样本数。

| route | 原始source root / 外置receipt（均在`/Users/liuyue/Desktop/Github_repos/meta-skills/work/v3-finish-20261104/`下） | 精确输入身份/理由 |
| --- | --- | --- |
| **必做真实617 V1** | root `b4b1-core10-evaluation-v001/moved/evaluation`；receipt `b4b1-core10-evaluation-v001/relocated-evaluation-receipt.json` | A0runtime+B4A008prediction、B4B1creator（最早支持creator）。receipt SHA `b698d09bb307dae95da67095b07c3c383ad5d3978cb0d5efb100f3b531339287`, bytes929639 |
| **必做真实592 collection** | root `b3-core-run-v001/moved/collection`；manifest `collection.json` | A0runtime+A0collection，独立B3archive路线，保存其manifest外部hash/bytes与所有pin |
| **必做原始238 synthetic V1** | root `b5-forward-run-v001/relocated/artifacts/evaluation`；receipt `b5-forward-run-v001/receipts/evaluation-external-moved-v1.json`（同continuation-v003 receipt） | C423runtime/archive/creator，原labels均current；SHA `27f776ac2d593c8f3b5fffadce311f595de70ca8bc133a6a90a0307f3600a0e5`, bytes120988；真实历史软件产物，非真实科研 |
| **必做本次preK0 V1** | E `/prechange/original-report`；E `/prechange/evaluation-receipt.json` | 实际旧current完整creator，验证第五alias与新113profile，原labels不可重写 |
| 保存但无需另跑581 | root `b4a-core10-freeze-v002/moved/predictions`；receipt `b4a-core10-freeze-v002/relocated-receipt.json` | SHA `d5dfc5e868b797acb15a1142183c68869ee0ac0d812b3711e551e4030140987e`, bytes249901；617内nested prediction的manifest与此receipt**SHA/bytes完全一致**，617重放已覆盖最老prediction链，无需重复实际10job replay |
| 保存但默认不另跑618 V2 | root `b4b2-core10-evaluation-v001/moved/evaluation`；receipt `b4b2-core10-evaluation-v001/relocated-evaluation-receipt.json` | B4B2creator，A0/B4A008input；SHA `a1002ece39a50c9aed0ff86b9e7be14487783bdcf12996ebbb7549a503de70f2`, bytes929911；本批不动V2逻辑，已有graph/full测试覆盖；仅出现V2或pair风险才升级此route |

**最后历史creator F7**：已有`test_v1_creator_compatibility.V1CreatorCompatibilityTests.test_F7_genuine_non_graph_V1_current_local_report_replays_unchanged`与`test_F7_creator_over_C423_runtime_aliases_only_its_own_outer`必须实际运行并通过，不用宣称存在未经核实的“真实F7研究报告”。已有238报告是C423，不是F7。新增preK0 creator为第五项，不能替代最后旧creator F7的回归。

- [ ] Root写E内受控harness `replay_owned.py`，明确输入上述四必做route，逐个生成新的 `owned/<route>`副本，核对原件与副本完整pins后，**move副本**到E内全新 `moved/<route>`。断言owned旧路径不存在，源原件仍在；移动前后source与moved包所有hash/bytes相等。没有移动/修改原件，没有更新原始manifest、labels、receipt SHA或bytes。baseline原始外部receipt另保留，relocatedreceipt只换path。
- [ ] harness把socket及旧原件root、owned旧位置、源码外来源目录访问在Python读入口拒绝，并向每个当前受信child传播guard；保存被禁路径清单、wrapper源pin。其argv只选W当前CLI；允许读取moved自包含材料，不能从保存toolchain/implementation运行任何脚本。每个child `-c`后的importroot必须严格等于W的`scripts`，记录exit；没有child则不能把typed replay算通过。

确切当前CLI形态（harness从已验证外置receipt取SHA，不从包自报推断；collection直接脚本需要保留W脚本目录的sys.path，若harness用-I则必须如既有证据显式插入W的scripts后runpy当前CLI）：

```sh
python3 -B -S -I /Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree/benchmarks/evaluate_extraction.py validate-evaluation --report MOVED_ROOT/evaluation.json --report-sha256 ORIGINAL_EXTERNAL_SHA
python3 -B -S /Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree/skills/ecology-meta-extraction/scripts/batch_collection.py validate MOVED_COLLECTION_ROOT
```

`MOVED_ROOT`/SHA是harness上述已冻结route参数替换，不是可任意输入的validator/代码位置。现有`f-final-c2-current-legacy-check.py`及`b4c2-original-b5-evaluation-compat-check.py`可作为只读参考，**不可直接运行**其保存旧REPO/DEST配置；新harness必须显式W/E、新ownedmove、originaldenial与当前sourcefreeze。两者都以runpy执行当前W CLI，不能runpy保存code。

每route固定输出：`source-before-pins.json`、`copy-before-move-pins.json`、`moved-before-pins.json`、`original-receipt.json`、`relocated-receipt.json`、`guarded-cli-command.json`（完整argv/exit/stdout/stderr）、`children.json`（actual argv/importroot/returncode）、`moved-after-pins.json`、`source-after-pins.json`、`summary.json`。summary明确type/reference状态、analysis_ready=false、network/oldpathguard、instrumentation_not_os_sandbox、actual interpreter/reader身份、oldlabels未重写。原238应至少观察到2个typedcurrentchildren，真实617与592各预期10个；数量变化须解释，不机械改成“至少1”掩盖漏replay。

582旧条目的“preservation”由literal-only Git独立审计逐项证明；真实原件保护另外列所有五历史root及外置receipts的before/after完整pins，不能把582条profilepin数量误称成582个真实文件。未选重放的581/618也保护原件，复核pins不等于它们本次重放通过。实际harness属于root定点验收，不进入生产代码范围。

## 7. Task E — full回归、双审、root提交

- [ ] Owner GREEN后冻结候选**4文件**source SHA/bytes。Root运行一次正常full；no-site只跑全部compatibility glob与skill bundle，再配Task D四条guarded-S实际route：

```sh
python3 -B -m unittest discover -s tests -p 'test_*.py' -v
python3 -B -S -m unittest discover -s tests -p 'test_*compatibility.py' -v
python3 -B -S -m unittest discover -s tests -p test_skill_bundle.py -v
```

预期0failed/0error。compatibility glob覆盖K0、batch/A0、C423和全部V1 creators（含F7），以及unknowninert稳定标签例外；skill_bundle覆盖真实movedbundle、无site、unrelatedcwd、清除PYTHONPATH/外部PATH下的current/flat inventory与typed APIs。Task D本身继续用`-S`当前CLI并向实际child传播guard，不删除任何route/receipt/true-move门。

矩阵成立的冻结条件是：生产只改registry literal metadata；imports、matcher/creator全部function AST、evaluator（含V1emit/V2）、13非pyresources与闭包规则逐字节/AST不变。owner/root/SPEC/QUALITY都必须对最终sourcehash验证这些条件。若增加import、改function/optional dependency/resource、暴露no-site失败或越过唯一production文件，再按**具体风险**扩矩阵，必要时full-S，不能继续套literal-only豁免。

记录实际test总数/skip数量及原因、解释器与可用依赖状态，保存三条command/exit/stdout/stderr、候选sourcepins及Task D当前child证据。正常full尚未结束不能报通过。**本K0默认不再运行第二个完整full-S**；后续集成F阶段的完整full-S留给组合最终状态，旧552/full-S也不作为本批新证据。Task C最终hash下已完成相同no-site focused可由root复核log复用，不因清单重复再跑；任何后续source/test变化须定点重验，full仅按新风险或必要最终候选变化重跑。
- [ ] **SPEC独立审查**：从完整80347Git原字节重新导出695/70/第五alias/13nonpy不变；确认旧582/54/4原样、唯一registry生产文件与三份tests无越界、Task A先于core mutation、source与测试+root运行证据绑定、没有L1扩权或执行保存code。把结果、命令、证据引用写E `/spec-review-001/`。
- [ ] **QUALITY独立审查**（SPEC通过后，fresh reviewer）：检查whole-membership/unknown/mixed拒绝、creator逐inputalias、unknowninert稳定标签语义、自指有限流程、child实际W路径、ownedtrue-move与原件保留、外部receipt真实性、V1emit/V2 AST不变；独立定点probe而非仅复述owner日志。写E `/quality-review-001/`。
- [ ] 任一review发现问题由唯一owner修复，保留失败窗口/旧review，重跑受影响测试、按具体风险必要时full，冻结新source，SPEC→QUALITY重新确认实际最终hash；root再跑Task D的必要route，不用全体无边界重跑。
- [ ] Root核对源码diff只允许上述4文件（唯一production registry + 3tests）、旧13instruction/evaluator/B1/B3其余代码逐字节不变、源包/旧receipt/pins无变化，promote正式计划与验收文档并更新GOAL的工程状态；不把兼容验收写成PDF提取或科学验证完成。
- [ ] Root独占stage/commit（不push/deploy）；提交信息建议 `fix: preserve pre-local-reader whole artifact profiles`。commit后记录HEAD、source树与testedsource一致；如root还需改旧skill文档，将改变新current，必须重新评估sourcefreeze，不能把它当无影响文字变化。

## 8. registry自身的有限跨版本守则（只说明，不实施L1）

K0当前registry字节也在46/33/34闭包。K0把已提交80347整体literal写到新registry，提交后新current由本机完整源码动态测量；没有把自己的最终SHA写自己。

未来L1开始时，以**已提交K0 parent**生成其完整113-ish库存、有限pairs、creatoralias；把该parent历史登记与L1 PDF实现同行放在L1提交。literal引用不可变parent字节，L1新代码是新的dynamiccurrent。每轮core改动捕获上个已提交current并保留所有旧profiles，不要求额外无穷“只冻结commit”，也不能只做K0一次便永远忽略新current。**本批不预生成未知K0commit、不登记L1 profile、不改reader/resource规则。**

L1若引入skill外Python、资源、嵌套模块、渲染/OCR/Pillow等，必须独立版本化完整传递闭包及实际解释器/binary/resource契约，贯通claim/B1/B3/archive/移动离线replay；本K0不得借此扩大准入。

## 9. 草稿自审记录

本草稿核对过：库存113/695、有限16/70、五creator、13instruction、不可变source、独立自包含Git测试基线与Task A prechangebaseline顺序、C423/F7历史projection、真实原件ownedmove、最老A0/B1及最后F7、238原始currentlabels、unknowninert例外、一次normalfull+no-site compatibility/bundle/TaskD+双审+rootcommit门、L0b先提交与未来L1同行parentfreeze。没有实施或请求用户重复授权。Root has promoted the plan; only two proven preconditions are checked. Implementation remains pending.

## 10. draft002 最小修订对照

保留draft001原字节；其SHA-256为 `28910001ded3b8697bf1b3d36bdd9eb6ae3f32dc74c81ca8883eae18f9415857`。本版仅按 `/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/k0-plan-review-001.md` 与root矩阵指示修订：自包含固定Git producer unittest与Task A原始外置证据分开；放行第四文件C423历史projection维护；F7 historical14 projection且K0新16独立；正常full一次与focused no-site矩阵。Task A先于core mutation、Task D四必做route及原label/receipt/ownedtrue-move、全部历史原件保护、最老A0/B1/最后F7、695/70/creator5/13、SPEC→QUALITY、L0b先commit及未来L1parent同行freeze保持。未修改K0代码、tests、shared docs、goal，未commit。
