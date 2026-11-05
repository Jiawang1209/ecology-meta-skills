<!-- Promoted from immutable draft004; detailed historical draft observations below remain evidence, not current pending gates. -->

执行状态（2026-11-05）：E0 已于 `c3f05f4` 完成文档提交及独立双审；L1a 独立计划审查 001/002 通过。Task A 已在任何生产或入口修改前完成：固定前驱 `f4b0436` 的 91 个 Git blob、113 项/47 个唯一 SHA、原 695/70/5 权限表均保存；真实旧 unsupported run/collection 为 108/147 文件，V1 为 239 文件。证据根 `work/research-scale-20261105/l1a-pdf-implementation-001/prechange`，root 重核验见同级 `prechange-root-verification-v001.json`。旧 producer 已移至保留目录，后续只使用当前受信代码验证。生产实现与专项测试正在推进，Task E/F 尚未验收；下文历史草稿中的“待 promote/E0 未提交”只记录当时状态。

测试方法修订（同日）：真实 A/B、七旧路线和完整包已通过，normal full 为738/0skip；full-S首轮1 ERROR/46可选Pillow skip，不能终验。外置 c018 在冷路径复现 native shell 版本探测2s超时，采样可能扰动且原 full 错误底层未记录，不能反推宿主根因。独立 `test-isolation-plan-review-001/002` 最终接受外置 v002 测试分层方案；root 仅解冻 `test_direct_pdf_reader.py/test_file_readings.py/test_batch_jobs.py/test_batch_collection.py`，生产/两入口 MD 和其他测试保持字节不变。控制 version transport 只能来自 test-controller 固定 owned path/字节且参与真实 Budget 累计，不能取 artifact.version 或吞 negative；累计/优先级用同一 Budget 的受控时钟验证。named 正常15s未mock真实 version transport、真实进程/输出/清理门保留；真实孙进程以15s启动 allowance握手后触发故障并arm sentinel，cleanup从其入口单独计时，EPERM仍critical。实际2s capture由未变生产的A/B/包实证加受控固定capture错误映射共同覆盖，不将每个单测成功绑定宿主冷启动速度。最终新tests须专项 normal/-S和重新两full、主SPEC→freshQUALITY后再提交；此前所有失败/首稿保持。

v004有限修复授权：freeze003 normal745通过、full-S745有1 ERROR均已终止留证；独立补充审查确认capture_limits使用数值dict相等接受等值float，不符合本计划固定literal合同。root仅另解冻新helper的validate_execution_binding函数和对应test文件，增加固定六值的dict/keys/严格int/原值校验，不改预算/API/其他函数/registry/13指令pins。纯账本negative用例改可控host边界验证真实runner计数，真实ready/timeout/kill/reap门保持。helper SHA改变后必须重新绑定并执行actual A/B、当前旧route和完整包验证，再最终两full/独立双审，其他原件和所有旧产物/日志不动；不能继续复用“8生产pins未变”的旧结论来签发新候选。
# L1a direct PDF physical reading Implementation Plan — engineering accepted


最终工程状态：freeze006、实际A005/B004、七route004/完整bundle004及normal750/no-site750（46可选Pillow skip）全部通过，SPEC004/fresh QUALITY005均PASS。初期执行状态和后续修复授权段保留当时记录；以此最终状态及验收文档为准。下述Git集成与HEAD/tree记录由本批提交和外置receipt证明，不把L1a完成当整个goal完成。
> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for the single source/test owner. Steps use checkbox (`- [ ]`) syntax. **Approved by root after independent plan-review-001/002. Production implementation starts only after Task A prechange capture is complete.** Root owns baseline capture, shared docs, actual harness, independent SPEC → QUALITY gates and the only commit. No subagents are created by this drafting task.

**后端决策状态：E0同批成熟引擎复用比较已有实际证据，独立审查收尾及文档提交状态由root在正式执行前填实。** 本L1a草稿采用现成Poppler的薄来源/预算/物理页行适配，作为最低依赖文本入口；不是选择一个“最准确”的唯一/结构化主引擎。E0支持的路线是轻量文本 → 结构检查 → 有理由的OCR升级 → 独立复核；后续成熟引擎升级adapter与原始输出/坐标规范仍需单独有范围接入，本薄适配不假称已经OCR、提取表格或实现自动路由。不自研PDF/ML/OCR引擎，不安装依赖，不暂停active goal。draft002原字节/SHA保持；本draft003只按E0更新决策、执行起点与边界，不放宽原严格合同。

**Goal:** 在完整保存 K0 parent/全部旧 artifact 语义后，把真实 supplied PDF 接入现有 direct file-readings → notes → B1 → B3 → 移动离线重放，固定物理页行、实际工具身份及累计文档预算。

**Architecture:** 一个 flat、stdlib-only `direct_pdf_reader.py`；既有 file-readings/1 和 semantic-notes/1 保持，增加明确 `pdf-layout-lines@1` plan 与 `direct-pdf-execution/1` runtime binding。底层直接复用已装Poppler；新代码只是provenance/budget/locator adapter，不自研PDF或ML解析器。旧 attachment PDF reader/B3 adapter 不变；包内代码和绝对路径永不取得执行授权。

**Tech Stack:** Python 3.9+ stdlib、macOS/Linux POSIX process groups、已有安装的 `pdfinfo`/`pdftotext`；unittest、临时 synthetic fake executables、实际已有 Poppler/获准本地副本。无安装/网络/DOI/search/伪 HTTP。

---

这是 **L1a PDF首批**；原L1的**本地ZIP/附件父子链且不伪造V3 HTTP来源**保留为必做后续 **L1b**，本批不实现。**L2 actual typed候选→复核→导出**仍必做；raw/notes不能满足 requested candidates，不把PDF接通称为完整本地取数闭环。

路径常量：

```text
W=/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree
E=/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/l1a-pdf-implementation-001
PARENT=f4b04365905b79454e320b96ad3d0dde55d940fb  # committed runtime/creator inventory source, not current HEAD
PREFLIGHT=/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/l1a-pdf-preflight-001
```

draft003编写时只读核验实际HEAD为 `f2f3e7b01da7ef586cb5dc5cad129999a1a4d1ea`；E0的README/GOAL/development-log/research/plan/validation六份文档尚待双审和提交，因此**此时不是clean HEAD=PARENT**。`git diff PARENT -- skills/ecology-meta-extraction benchmarks/evaluate_extraction.py tools/build_skill_bundle.py`实际无差异，f4b是完整已提交runtime/creator库存来源；E0随后若仅提交文档，不替换该source_commit，也不另造一个无变化runtime cohort。正式执行前root重新记录actual HEAD/status，核对完整runtime/core与f4b字节；若不相同，停止113/47和有限18的假设，先重新审计，不能静默改PARENT。root提供的K0验收706full/0skip、8normal+33compat-S+7bundle-S、双审及4route/23child已保留，本草稿没有重跑。root另有独立工具preflight和E0引擎比较，二者都不是新direct reader/B1/B3接入验收。本次只读JSON/文档/Git diff，没有运行PDF/version/tests。

## 1. 确切文件责任及冻结边界

下表所有相对路径均相对于上述绝对W；没有隐含递归修改权限。

| Owner | 文件 | 唯一责任 |
| --- | --- | --- |
| source/test owner | `skills/ecology-meta-extraction/scripts/direct_pdf_reader.py`，新增 | 下文全部新PDF配置、binding、runner、bounded physical parse；只import stdlib |
| 同一owner | `skills/ecology-meta-extraction/scripts/file_readings.py` | 新plan/精确旧unsupported variant、PDF预算预检、runtime传递、flat channels；旧分支保持 |
| 同一owner | `skills/ecology-meta-extraction/scripts/batch_jobs.py` | init生成新execution binding，claim时固定resolver验证；其他B1 schema不变 |
| 同一owner | `skills/ecology-meta-extraction/scripts/trusted_artifact_profiles.py` | parent完整literal/18pairs/creator；root两份md冻结后更新current instruction literal；matcher/function AST不改 |
| 同一owner | `benchmarks/evaluate_extraction.py` | 仅 `_runtime_requirements` 读取新binding的已知resolver投影；V1emit/旧V1/V2 shape与科学视图不改 |
| 同一owner | `tools/build_skill_bundle.py` | `SKILL_RESOURCES`显式加入新helper，PORTABLE文字补actual-matching binary边界 |
| 同一owner | 新 `tests/test_direct_pdf_reader.py` | synthetic fake tools、budget/process-group/identity/raw schema专项 |
| 同一owner | 新 `tests/test_l1_pdf_compatibility.py` | 固定PARENT Git来源、parent113/47、新18pairs/creator、历史unsupported/V1原字节移动重放、unknown/mixed拒绝 |
| 同一owner | `tests/test_file_readings.py` | plan/raw/notes span/B1新PDF与旧unsupported；原通用unsupported fixture改未知后缀 |
| 同一owner | `tests/test_batch_jobs.py` | init/claim identity、newPDF预算、变化后CAS/head不动 |
| 同一owner | `tests/test_batch_collection.py` | 现有PDF/notes adapter和artifact pointer迁根验证，不改adapter |
| 同一owner | `tests/test_k0_compatibility.py` | 只把会误含新cohort/current md的global断言转精确K0历史projection，K0历史16等保持 |
| 同一owner | `tests/test_v1_creator_compatibility.py` | 第六creator/PARENT source常量及今日808总量；F7历史113/47/14保持 |
| 同一owner | `tests/test_skill_bundle.py` | final current实际成员计数、missing-helper、moved/no-site/API行为 |
| root | `skills/ecology-meta-extraction/SKILL.md` | direct格式列PDF；text-only/empty/identity/候选待做入口说明 |
| root | `skills/ecology-meta-extraction/references/batch-workflow.md` | exact新plan/binding/budget/channel/状态表、旧plan语义与工程边界 |
| root | `README.md`、`GOAL.md`、`docs/roadmap.md`、总实施台账 `docs/superpowers/plans/2026-11-05-research-scale.md`、`docs/superpowers/specs/2026-11-05-local-library-design.md` | 只同步实证状态，L1a/L1b/L2明确区分；不重置当前goal；总台账和路线在收尾同步，不改runtime闭包 |
| root | 正式 `docs/superpowers/plans/2026-11-05-local-library-pdf.md`、新 `docs/validation/2026-11-05-local-library-pdf.md` | promote受审计划、最终实际命令/证据/限制 |
| root，外置不提交 | E内capture/actual/replay harness、receipts、logs、pins | prechange先封存，actual与旧route保护，不进runtime |

**保持字节不变**：`attachment_readers.py`（包括read_pdf/_run及版本/错误行为）、`batch_hostworker.py`、`batch_collection.py`、`supplement_registry.py`、全部旧V3/候选/review生产代码；`tests/test_c423_compatibility.py`已是历史projection，不改；其他旧tests/报告不随手维护。若无法在此scope闭合，owner给root具体失败与最小扩域，先修正式计划；不得悄悄引入外部Python/resources/reader。

## 2. 精确 reader plan 合同

新增 `READERS['pdf']='pdf-layout-lines@1'`。entry仍只有 `source_pin,format,format_reader,options,limits`；source/order/schema固定现有规则。`direct_pdf_reader.reader_options(options=None, *, snapshot=False)` 在None时返回完整下表dict；snapshot=True时要求字段/值全等，禁止额外argv及自报配置。

```python
PDF_OPTIONS = {
    'encoding': 'UTF-8',
    'locale': 'C',
    'page_basis': 'physical_cover_inclusive_one_based',
    'line_rule': 'split_LF_retain_final_empty',
    'terminal_form_feed': 'remove_one_reject_internal',
    'version_argv': ['-v'],
    'pdfinfo_argv': [],
    'pdftotext_argv': ['-layout', '-enc', 'UTF-8'],
    'ocr': 'not_performed',
    'table_extraction': 'not_performed',
    'image_extraction': 'not_performed',
}
```

`reader_limits(limits=None, *, snapshot=False)`：新计划None取DEFAULT；snapshot要求以下完整key集合，全部 `type(v) is int`，0<v<=对应HARD；不接受bool/NaN/float/未知键。

| limit | DEFAULT | HARD |
| --- | ---: | ---: |
| max_bytes | 33554432 | 134217728 |
| max_pages | 1000 | 10000 |
| wall_timeout_ms | 60000 | 600000 |
| process_timeout_ms | 15000 | 60000 |
| cleanup_timeout_ms | 1000 | 2000 |
| max_process_output_bytes | 4194304 | 33554432 |
| max_total_output_bytes | 33554432 | 134217728 |
| max_page_text_bytes | 4194304 | 16777216 |
| max_text_bytes | 16777216 | 67108864 |
| max_lines | 200000 | 1000000 |
| max_line_bytes | 1048576 | 16777216 |

跨字段还要求process_timeout_ms<=wall_timeout_ms，page_text<=text<=total，process_output<=total，line_bytes<=page_text。这些限制可以调低、不能省略；精确limits进runtime options SHA/dependency fingerprint。

`file_readings.validate_plan` 在有新PDF时额外检查此job的新PDF source个数<=32、这些source pin bytes合计<=536870912、wall_timeout_ms合计<=3600000；常量属于此reader版本，不加新的顶层plan键、不影响无newPDF的旧job。说明这是N个document预算的预检上界，**不是共享project硬deadline**；每次解析与每次重放各自有预算，重复验证的总时间不冒充一个document deadline。

**精确旧variant**：新default只有PDF；validate_plan同时允许 suffix.lower()=='.pdf' 且 `(format,format_reader)==('unsupported','unsupported@1')`、options=={}、limits恰为 `{'max_bytes':int}`且在旧1..134217728硬限额内。source pin/order等仍全等，不能给TXT/DOCX等新增通用fallback；普通未知suffix按原unsupported规则。原parse_file unsupported分支原字节输出不变，不要求newPDF binding、不运行Poppler。

validate_plan的实现只给这个tuple加精确分支，其余继续原identity/options/limits规则；不要用今天reader_plan强制升级旧snapshot。newPDF options/reader ID/limits任一变更需新linked run；旧run不重写。

## 3. 精确 execution binding 与可信 resolver

仅main runtime的options内存在newPDF entry时，`batch_jobs._runtime` 新增顶层 `direct_pdf_execution`。无newPDF runtime保持原字节形状；旧 `external_readers` 两个name/status/sha256 entry形状不变，并且其name→status/SHA必须与新binding一致。worker_runtime deepcopy自然携带此binding，不增加文件/其他paper上下文。

binding严格key集合/值：

```python
{
  'schema_version': 'direct-pdf-execution/1',
  'interpreter': {
    'absolute_path': str, 'sha256': str, 'bytes': int,
    'implementation': str, 'version': str, 'cache_tag': str,
  },
  'tools': {
    'pdfinfo': {'status': 'available' or 'absent',
                'absolute_path': str_or_none, 'sha256': str_or_none,
                'bytes': int_or_none, 'version': str_or_none},
    'pdftotext': {'status': 'available' or 'absent',
                  'absolute_path': str_or_none, 'sha256': str_or_none,
                  'bytes': int_or_none, 'version': str_or_none},
  },
  'capture_limits': {
    'wall_timeout_ms': 5000, 'process_timeout_ms': 2000,
    'cleanup_timeout_ms': 1000,
    'max_process_output_bytes': 65536,
    'max_total_output_bytes': 131072,
    'max_binary_bytes': 134217728,
  },
}
```

以上是schema表达，实际JSON不保存type对象或`or`表达式。capture_limits是固定literal全等，不是artifact可调预算；available每个字段非空、bytes是1..134217728整数、SHA lowercase64hex、version<=65536 UTF8字节；absent四个payload值全部null。工具dict只准两名。interpreter全字段取当前 `Path(sys.executable).resolve()` / platform.python_implementation/sys.version/sys.implementation.cache_tag；path必须absolute、无NUL，源码验证拒绝相对路径/多余键/混合absence。与原runtime.interpreter对应SHA/implementation/version/cache_tag一致。

定义身份异常 `PdfBindingError(ValueError)`，其稳定code集合：`binding_schema, interpreter_identity_mismatch, tool_identity_mismatch, tool_version_mismatch, source_identity_mismatch, tool_probe_failed`；message使用固定code+固定tool名，不回显arbitrary artifact path/工具stderr。另有下节直接继承Exception的critical `PdfCleanupError`；它不属于身份或普通文档错误。

**不允许artifact指定新程序**：`_resolve_tools()` 内部硬编码循环 `('pdfinfo','pdftotext')`，仅当前受信环境的 `shutil.which(name)` 选择，再resolve实际regular/executable文件；解释器仅sys.executable。先测actual path/bytes/hash并与binding比较，**比较通过前绝不启动任何工具**；不把binding.absolute_path直接交给Popen。两工具及interpreter hash流式读取，128MiB上限，每个chunk检查budget；hash前后stat身份/bytes/mtime变化拒绝。resolver允许安装布局的symlink经resolve，但实际执行目标用同一个resolved absolute path。

`capture_execution()` 不接受artifact/tools/path参数，只由可信init调用；固定CAPTURE预算，解析/测量两工具，按pdfinfo再pdftotext顺序运行 `[actual_path,'-v']`。version固定为 `(stdout+stderr).decode('utf-8','replace').strip()`，不记录运行耗时/PID。缺tool记absent；存在但probe非零/超时/输出过大/不可启动→PdfBindingError(tool_probe_failed)，init不发布半run。原batch external_readers由这次已测结果投影，不另which另一个B。

`verify_execution(binding, *, budget)` 校验schema、当前解释器、由固定resolver实际选中的两工具path/bytes/hash/presence，之后才以同一路径执行两次version并比较；所有probe消耗传入budget。返回仅当前代码构造的 `{'pdfinfo': Path_or_none,'pdftotext': Path_or_none}`。snapshot absent但现在出现、snapshot available但现在缺失、PATH A→B（即使B同hash但不同resolvedpath）、binary/hash/version/interpreter变化均抛binding异常，要求新linked run；不吞成文档read_error。两个一直absent时是可重现dependency_missing，和“以前成功现在缺binary”严格区分。

`batch_jobs._check_runtime(current=True)` 对含新binding的runtime先用固定CAPTURE预算verify，并核对external_readers投影；legacy runtime继续旧代码语义。main任一plan含`pdf-layout-lines@1`但binding缺失时，claim前必须binding_schema拒绝；不能因删除binding并重填外围pins而降到legacy分支。非PDF own-job的worker仍可由deepcopy携带main binding，不据此删除或误拒混合run。newPDF `read_pdf` 在自己的document Budget开始后调用verify，不依赖claim时曾检查。**standalone validate_file_readings也走这条路**；攻击者重填path/hash/repin不能让当前validator执行任意脚本。仅在已确认cleanup完成时，版本probe普通预算/进程失败才可映射tool_probe_failed；capture/claim/read/replay全链优先原样传播PdfCleanupError。

`current_requirements(binding)` 仅固定resolver/hash测量，不执行version；返回已有四键name/available/sha256/matches_frozen_pin列表，matches需要presence/path/bytes/hash均匹配。`benchmarks._runtime_requirements` 对新binding调用它，旧runtime保留旧which语义；不向 `evaluator_runtime.readers` 添加path/version键（V1严格四键schema），不改V1emit。完整新binding仍在run runtime/claim/payload/raw graph。工具/解释器不vendored；别机器不同path/版本/hash明确identity mismatch，不能称跨机通用portable或静默重新绑定；兼容bytes需实际typed replay证明。

## 4. 新helper API、process与预算

所有下列名字均定义在新flat helper，不依赖skill外Python/resources：

```python
reader_options(options=None, *, snapshot=False) -> dict
reader_limits(limits=None, *, snapshot=False) -> dict
validate_execution_binding(binding) -> dict
capture_execution() -> dict
verify_execution(binding, *, budget) -> dict
current_requirements(binding) -> list
read_pdf(path, options, limits, execution_binding, source_pin) -> dict

_run(argv, budget, *, stage, physical_page=None) -> {'stdout': bytes, 'stderr': bytes}
```

上面是API签名表。`PdfBindingError`继承ValueError且携带第3节code；`PdfReadError`继承Exception，携带code/stage/physical_page/exit_status，仅read_pdf内部catch它形成下节稳定raw error。新增`PdfCleanupError(Exception)`直接继承Exception，不继承PdfReadError/PdfBindingError/ValueError/RuntimeError/OSError；稳定code=cleanup_failed、stage=cleanup、固定message，不进入canonical raw。实际PID/PGID/时间和原始错误只供外置failed-attempt诊断。`Budget.__init__(limits)`设置absolute monotonic deadline和total_output_bytes=0；`check(stage, physical_page=None)`在截止后抛document_timeout；`charge_output(n, stage, physical_page=None)`先check再累计并在超限抛document_output_limit；cleanup额外grant最多一次。Budget只要求wall/process/cleanup/两项output基础字段，其余document-specific限额由read_pdf检查，binary hash上限恒用CAPTURE_LIMITS的134217728。binding/critical异常永远向调用者传播，budget动态数据不写raw。

读doc时顺序固定：验证plan配置→创建Budget→source regular/bytes/SHA检查→verify_execution→dependency absence判断→pdfinfo→逐页pdftotext→源/工具hash+stat重核验→最终check。source pin mismatch为binding异常；文件合法但max_bytes低于其pin bytes为文档source_bytes_limit。source查验前后路径不跟symlink，文件不能变化；source hash流式不先把整份PDF读进内存。文件系统hash循环检查deadline，但不声称可抢占阻塞的OS文件读取。

argv只由当前代码拼接：

```python
[resolved['pdfinfo'], str(verified_source)]
[resolved['pdftotext'], '-layout', '-enc', 'UTF-8',
 '-f', str(page), '-l', str(page), str(verified_source), '-']
```

Popen固定 `shell=False, stdin=DEVNULL, stdout=PIPE, stderr=PIPE, start_new_session=True`；环境继承但固定LC_ALL=LANG='C'，不使用artifact env/cwd/argv，工具全为absolute。reader只支持sys.platform为darwin或linux；其他platform新PDF返回platform_unsupported，旧格式不受影响。不加入render/OCR/pdftoppm。

_run用selectors drain两pipe；每次select timeout<=min(0.05, 剩余document,剩余process)。process_deadline=min(document.deadline,开始+process_timeout_ms)，不得每页重置document.deadline。每chunk先累计process stdout+stderr字节、document全部命令stdout+stderr字节再append；version/info/stderr同样计数。wait也只用剩余预算。source、toolhash、UTF8解码和line枚举前后/循环检查同一document deadline；max_process_output覆盖单命令，max_page_text覆盖页面stdout原bytes，max_text为所有页面stdout原bytes总和（包括FF），max_lines为所有页split LF后行数合计，max_line_bytes为每decoded line重新UTF8 bytes。不拿Python字符数当字节。

任一路径（成功、timeout、非零、输出触限、Unicode异常、调用方异常）finally关闭selector/pipes；对owned pgid=child.pid执行SIGKILL（ESRCH忽略），reap直系child。即使父已退出仍清理其group，防孙child继承pipe挂住或后台存活；不发送到主进程group。正常cleanup计入documentdeadline；终止异常后只允许一次额外cleanup_timeout_ms收尾，不能每页获得新免费窗口。成功或普通错误返回前，必须在此有限窗口内同时确认直系child已reap且killpg(pgid,0)返回ESRCH；组仍存在/EPERM/观察失败或wait超时均保守视为清理未确认，关闭FD后抛PdfCleanupError覆盖普通错误，绝不返回raw cleanup_failed。不能把发过SIGKILL或直系wait返回当孙进程终止证明，不无限等待/重置grant/启动替代工具。测试用handshake观察父/孙PID与延迟sentinel，确认不再运行；不是只assert调用了kill。无PID/elapsed/random OSError消息进入raw。外置harness可以记录实际时长/argv/PID作为证据。该边界是owned process group和受信固定程序，不是通用OS沙箱。

## 5. 精确raw parse与channels

newPDF raw_parse严格顶层key集合：

```python
{
 'format':'pdf', 'format_reader':'pdf-layout-lines@1',
 'status':status, 'complete':bool,
 'options':PDF_OPTIONS, 'limits':expanded_limits,
 'backend':{'reader':'direct_pdf_reader','version':'1.0',
            'execution_binding_sha256':canonical_binding_sha256},
 'review':{'status':'unreviewed','human_reviewed':False},
 'physical_page_count':positive_int_or_none,
 'pages':pages, 'scope':scope, 'warnings':warnings,
 'ocr':'not_performed', 'table_extraction':'not_performed',
 'image_extraction':'not_performed',
 'missing_dependencies':ordered_missing_names,
 'error':error_or_none,
}
```

canonical SHA用现有canonical JSON规则（UTF8/sort_keys/compact/ensure_ascii=False/allow_nan=False）；helper内stdlib实现同一规则，不import batch形成新循环。

pdfinfo严格UTF8解码，正好一个 `^Pages:\s+(\d+)\s*$` 匹配，count>0且<=max_pages；0/重复/缺失为page_inventory_failed，超上限为page_count_limit；库存成功后raw保留count。每页 `{'physical_page':N,'layout_text':text,'lines':[{'line_number':M,'text':line},...],'status':'text_read'或'no_text_layer_or_empty'}`。从1含封面，不推断印刷页标签；只去恰好一个terminal FF，余下FF即page_separator_invalid；不strip、不合空格、不改CR，按LF split包括末尾空行，哪怕空页也有line1空串。text.strip()为空时page状态no_text_layer_or_empty并warning恰为 `{'code':'empty_page_text_no_ocr','physical_page':N}`；不将其断言为扫描。

status/complete：全部页text_read→read/true；完整遍历且至少一空页→partial/false。两者scope固定一个字符串 `physical cover-inclusive pages 1-N; Poppler layout text only; no OCR/table/image extraction`，error=null, missing_dependencies=[]。工具缺失且与冻结absence一致→dependency_missing/false,count=null,pages/scope/warnings=[],error=null,missing_dependencies按pdfinfo,pdftotext顺序。支持平台检查先于工具probe，工具absence不启动任何子进程。

文档失败→read_error/false,pages/scope/warnings=[],missing_dependencies=[]；原子清除已读页，不留可消费partial channels；physical_page_count保留已知库存（未成功则null），error严格 `{'code':code,'stage':stage,'physical_page':page_or_none,'exit_status':int_or_none}`。stage只准 `source,page_inventory,page_text,platform`。code固定：`source_bytes_limit,source_unavailable,document_timeout,process_timeout,process_output_limit,document_output_limit,page_text_limit,document_text_limit,line_count_limit,line_bytes_limit,page_count_limit,page_inventory_failed,invalid_utf8,page_separator_invalid,process_unavailable,process_failed,platform_unsupported`；只有process_failed有实际exit_status，其余null。cleanup_failed只属于向外传播的critical异常，不允许序列化为raw状态。timeout优先document_timeout当共享deadline先到；不输出stdout/stderr/任意异常message。

`file_readings.parse_file(path,entry,*,runtime=None)` 在原legacy try/catch之前独立dispatch新PDF：验证runtime binding存在且与原runtime interpreter/external_readers一致，调用read_pdf；不得让其PdfBindingError掉进旧catch(ValueError)成为read_error。旧路径原返回字典不变。`read_files`与`validate_file_readings`都传 `runtime=data/payload['runtime']`；replay仍raw_parse精确全等。可重现raw错误只是integrity valid，all_sources_read=false；一次timeout下次没发生则exact replay失败，不放宽error equality。

`_channels`仅对PDF且status in(read,partial)枚举page/line，locator严格flat：`{'kind':'pdf_page_line','physical_page':N,'line_number':M}`。notes现有quote/token span是decoded字符zero-based/end-exclusive；不是PDFbyte offset。read_error/dependency_missing无channel；任意递归extra text不成为证据。行/页/text/locator/quote/span任一篡改都须trusted replay拒绝。

保持hostcoverage原四态：read+complete→read；partial/dependency_missing→unread；read_error→failed；旧unsupported→unsupported。target_data_presence总unknown；raw/notes不是候选/科学身份，human_reviewed/analysis_ready始终false。partial空页在raw及coverage notes有明确gap；不能read_status=read伪造成功。

## 6. parent完整库存与有限新授权

本草稿已用stdlib AST/literal-only +固定Git命令重导出PARENT，未执行其registry：三来源根 `skills/ecology-meta-extraction/`、`benchmarks/evaluate_extraction.py`、`tests/` 共91个tracked regular100644 blobs。runtime46=33py+13md，collection33py，prediction34含evaluator，共113 pins/47独立byte SHA。canonical库存SHA：

```text
runtime     1fea517f80c64b65e7f36d0fc38cb606411fcc361c7970b2d36ecbbf2406fb37
collection  61ec074b9df433f83536d88c53a9633e0745b6c7c26cb6123e50ce8d73db4d36
predictions 864d1f83a131f6a7643c8758905b594196fd3c6ff8a3e4cd98524ccf7b98e77e
13 nonpy    93f110cc3bca4333469ef7615a4bd6ffdae7968c7091de502ec3f3ea25440132
```

新增exact IDs：`legacy-l1-pre-runtime`、`legacy-l1-pre-collection`、`legacy-l1-pre-predictions`，source_commit均PARENT；literal完整46/33/34，无subset/根hash替代。新creator仅追加 `('legacy-l1-pre-runtime','legacy-l1-pre-predictions')`。旧695 entries/70pairs/5creator每一值保留；今日全局exact808/88/6。CONTRACTS/POLICY/DERIVATION/matcher/creatoradapter函数AST不变。

新18pair由以下**明确有限集合**（production展开为18条literal，不运行笛卡尔积）固定：对runtime集合 `{legacy-a0-runtime,legacy-b4a008-runtime,legacy-b4b1-runtime,legacy-b4b2-runtime,legacy-c423-runtime,legacy-f7-runtime,legacy-k0-pre-runtime,legacy-l1-pre-runtime}`，每个到 `legacy-l1-pre-collection` 的 `(batch-collection/1,b3-replay-index/1)` 一条及到 `legacy-l1-pre-predictions` 的 `(current_attempt_field_assertions/1,b4a-current-attempt-assertions/1)` 一条，共16；另 `legacy-l1-pre-runtime→current-collection/current-predictions` 各一条同kind合同，共18。该集合等于PARENT16条current-archive映射+2桥接，root/独立review从Git再导出比较。newcurrent→oldarchive、parent→wrong-oldarchive、unknown/policy/contract混搭继续拒绝。

parent registry自身取PARENT字节；L1a新current动态量测，不把自己最终SHA写自己，不增加无限“只冻结”提交。root两个md更新后CURRENT_INSTRUCTION_PINS改为final source树全部nonpy运行资源的实测literal；PARENT13旧pins留在完整历史profile。新helper虽预期flat被rglob/glob收入，但**新current runtime/collection/prediction/bundle文件数与unique SHA一律final实际计算**，不硬套113/47；builder白名单同步是必需。

历史测试维护的具体projection：`test_k0_compatibility` 新常量 `K0_COMMIT=PARENT`，使用现有literal-only profile_snapshot(K0_COMMIT)得完整snapshot。其test_preserves_582保持原80347 582及新K0113/47逐项Git校验；原global695替换为PARENT snapshot总695，并断言today在该snapshot列名集合的值全等；creator比较today[:len(k0_creators)]==k0_creators且k0_creators等于原4+K0第五。pairs保持原old54+expected16==K0snapshot70，并令today过滤 **K0snapshot包含的runtime和archive身份集合** 的pairs恰等于snapshot70（集合含current-IDs，不含legacy-l1-pre）；不能只subset。13instruction原expected不改，比较PARENT snapshot CURRENT_INSTRUCTION_PINS及新增parent historical runtime的nonpy，而不比较已更新的current md字节。K0负例、current-child、oldoriginal/V1所有行为tests保留。

`test_v1_creator_compatibility`加 `COMMITS['l1-pre']=PARENT`，globalcreator explicit顺序扩六项、global entries808；F7局部113/47、原14pair历史projection完全保持。C423已有限projection无需变。新L1 test单独断言808/88/6、parent18全等、旧695/70/5完整对象保留、finalcurrent instruction全等及newclosure实际成员；不能借更新历史test掩盖新边。

## 7. Task A — root先封存真正parent产物（任何旧skill mutation前）

- [x] root先核对E0独立SPEC→QUALITY结果与文档提交；记录其真实commit、actual HEAD/status，确认没有runtime/core变化。E0比较证据已经存在，不因本计划启动重复25次或两次诊断；review发现确切问题才补相应证据。再经L1a独立planreview/promote后进入本Task A，不能把E0实际运行或draft003存在当生产已获实施门。
- [x] root新建E，exclusive不存在；记录当时actual HEAD/status、实际解释器absolute/hash/version及与E0文档提交的关系，不要求HEAD==PARENT。确认W旧skill/evaluator对PARENT完整46/34逐字节相同；还要确认builder/core无非文档变化。先保存所有下面任务的source/command/pins，未封存不得通知owner改生产。
- [x] root在E写 `capture_parent.py`，只取固定PARENT和上述三根。Git `rev-parse PARENT^{commit}`、`ls-tree -rz --full-tree PARENT -- <three-roots>`、`show PARENT:PATH`、`rev-parse PARENT:PATH`；要求91普通100644 blobs、无symlink/submodule/escape，91个完整来源逐项导出SHA/bytes/Gitblob。runtime/archives113与上节hash相等；registry授权仅AST/literal读取，不exec/compile历史blob。保存 `parent-source-pins.json`、`parent-{runtime,collection,predictions}.json`、`parent-authority.json`（695/70/5原值）、`new-18-pairs.json`、完整literal文本和summary。
- [x] root核验prefight原PDF SHA/bytes为 `24d784b8ea7e787da432f30c3f45d5d71d9f0681d259628e779c218e2a533e62`/1481；复制PREFLIGHT `/synthetic-cover-body-empty.pdf`到E owned source，原件不改。它是有效合成材料，不是研究论文；不再跑render或将preflight充当newreader通过。
- [x] root由91已核验tracked blobs建立 `E/parent-producer`，实际成员/每字节与Git全等后，才允许以实际sys.executable `-B -S` 执行这个明确固定的受信producer源码（不是artifact保存的toolchain）。其stdlib测试fixtures全部在91核验闭包内。与K0测试相同，后续replay一律当前W，不执行/导入包内implementation/toolchain。
- [x] parent producer使用 `test_file_readings.FileReadingsTests` 的setUp/prepare/raw/coverage/finish/record，sources为 `a.txt=b'Synthetic -1.20e-3\n'`、`z.pdf=owned preflight bytes`。PDF plan应原样unsupported@1；创建raw后，用TXT的note helper及两source coverage创建semantic-notes；finalize/record应needs_input，sourcecoverage TXTread/PDFunsupported；copy封闭run到 `E/prechange/unsupported/run`，用parent `batch_collection.collect_jobs`封存 `.../collection`。raw/notes原件都在run graph，另存外置root manifest SHA/bytes receipts及全部pins；不用新代码事后重建旧artifact。
- [x] parent producer另用 `test_reference_evaluation.ReferenceEvaluationTests` 原source_fixture/evaluate生成真正V1/current-local report到 `E/prechange/v1/evaluation`；保存真正EvaluationReceipt到report外、raw reports/prediction/implementation完整pins/labels。这里是受信旧软件synthetic产物，非科学人类reference。
- [x] 保存producer stdout/stderr/exit、91源码pins、两产物全闭包pins与原外置receipts、PREFLIGHT source before/after SHA/bytes/mtime。producercase finally doCleanups；将E/parent-producer移除或后续guard拒读。任何后续mutation前root明确核对两个prechange已存在且完整。

执行形态：`python3 -B -S E/capture_parent.py --repo W --source-commit f4b04365905b79454e320b96ad3d0dde55d940fb --preflight PREFLIGHT --out E/prechange`（实际argv使用上文绝对路径，不在shell中展开未定义$变量）。parent源码checkout、生成器是E开发证据，不提交。

## 8. Task B — owner TDD：配置/历史variant/完整parent metadata

- [x] 新test_l1_pdf_compatibility固定PARENT、91源码核验，独立导出113/47与18；运行 `python3 -B -S -m unittest discover -s tests -p test_l1_pdf_compatibility.py -v` 保存有效RED（missing profile或newID，不是ImportError/fixture失败）。测试由临时目录自包含生成可信parent fixture，不能依赖E/作者Mac路径；Task A真实prechange仍独立必需，不由此替代。
- [x] 新test_direct_pdf_reader为完整options/limits/strict binding编写RED；test_file_readings增加旧unsupported PDF/newdefault分离、不可混配、旧unsupported parse字典全等、newPDF缺binding拒绝。fake工具只临时owned script，shebang固定实际sys.executable，version写明synthetic；不进入skill。
- [x] owner实现第2/3/6节metadata/API最小内容：新增helper constants/validation，file_readings精确旧variant和newdefault，registry完整parent literal+18+creator。此时尚无PDF parser成功断言；不要先把旧globaltests宽放。运行上述三模块定点到对应GREEN，记录sourcehash。
- [x] owner按第6节精确维护K0/V1历史projection；`test_k0`16、old113/47、old13nonpy都不跟current改变。运行全部compatibility glob确认旧cohort与newparent仍完整可重放。

关键断言必须具体，例如：

```python
self.assertEqual(plan[0]['format_reader'], 'pdf-layout-lines@1')
self.assertEqual(readings.validate_plan([old_pdf_entry], [pin]), [old_pdf_entry])
self.assertEqual(readings.parse_file(source, old_pdf_entry), old_unsupported_raw)
with self.assertRaises(direct_pdf_reader.PdfBindingError):
    readings.parse_file(source, plan[0], runtime={'worker_projection':'trusted_scripts_only'})
self.assertEqual(len(profiles.ALLOWED_PAIRS), 88)
```

其中old_pdf_entry/old_unsupported_raw从固定PARENT可信producer生成，不用今天default反推；standalone unit可同时固定旧literal核对相等。

## 9. Task C — owner TDD：actual identity、process预算与raw

- [x] fake工具专项先RED：A/B两个独立owned bin目录，均名pdfinfo/pdftotext；cap A后PATH换B，B启动写marker，verify必须抛tool_identity_mismatch且B marker不存在；artifact path改成owned sentinel+重填hash/bytes也不能执行sentinel。版本字符串篡改、unknown tool键、path相对、absence null混搭、解释器变更都拒绝，source hash mismatch不转read_error。记录捕获/执行argv证明首元素为同一resolved absolute A。
- [x] 实现capture/verify/requirements和 `_runtime`/`_check_runtime`调用；无PDF runtime/oldruntime路径保持原样，newPDF captureprobe预算失败init无输出发布；claim身份变化失败head/pins不变。`test_batch_jobs`增加exact main binding→worker projection→raw runtime一致断言。
- [x] runner RED矩阵：stdout+stderr各自不超但合计超、所有process各自不超但累计wall超、version/info byte纳入total、页数先超不启动页child、page/text/line limits、process非零/不可启动、孙child持pipe/后台迟写sentinel。用短受控budget及进程handshake，观察超时后父/孙终止和FD关闭；不靠长sleep或仅mock kill。测试monotonic可注入patch，对累计账本精确断言；另有真实fake-process终止测试。
- [x] critical清理矩阵：受控注入wait超时、group仍存在、EPERM/观察失败，有限窗口内抛PdfCleanupError且无raw cleanup_failed、无新页/重试/额外grant；fixture最外层finally使用保存的真实OS接口清理/reap自己的进程，绝不故意留活跃child。分别覆盖capture/init、verify/claim、read_pdf/parse_file、read_files初次parse/内置replay、standalonevalidate；异常原样传播，init/raw最终目录不发布，原artifact/head不变，不产生accepted result/notes/collection。另测已确认清理后的恒定普通非零/输出超限仍可稳定read_error并exact replay，不把critical混入普通错误。
- [x] main newPDF移除binding并重填外围pins的负例：claim前binding_schema拒绝，Poppler未启动，head不推进；混合run的非PDF own-job携带合法main binding仍允许，不能删binding来降级。
- [x] 实现Budget/_run/read_pdf，严格第4/5节，不修改attachment_readers。raw source/error/warnings/page/channel字段按固定schema；因恒定fixture错误可exact replay，因wall变化不能replay则拒绝。只有owned fake scripts可执行，来源PDF里的指令完全不执行。
- [x] fake完整PDF数据测试：pdfinfo3页，page1带cover/空格/空行，page2有Unicode/完整`-1.20e-3`，page3仅FF；预期physical1/2/3、line包含末尾空行、partial/false、空页line1=''；纯textful另一模式read/true；新raw不含PID/elapsed/source绝对路径/versionstdout任意stderr。
- [x] `test_direct_pdf_reader.py`、`test_batch_jobs.py`、`test_file_readings.py` 逐个no-site GREEN；同sourcehash已有log不机械重复，后续变动按影响重验。

## 10. Task D — owner集成raw/notes/B1/B3/bundle；root冻结入口md

- [x] file_readings新PDF dispatch放legacycatch外，read_files/replay传runtime。新增PDF raw → note的exactlocator `{kind:pdf_page_line,physical_page:2,line_number:M}`、quote与decodedtoken span；篡改页/行/quote/token、负/越界/嵌套locator、raw/source/runtime/plan pins拒绝。raw/notes不把印刷标签7用作physical_page7。
- [x] file_reading请求raw可succeeded当所有页textful；有空页/缺依赖/error必须needs_input或按原contractpartial，不能人为succeeded；extraction默认requested candidates即使read+notes也partial，target presence/analysis_ready不能被提升。保持B1四态和hostworker字节；此处失败不能直接扩enum。
- [x] B3实际test通过现有adapter：PDF physical_document metadata有status/backend/count/error/source pins/lineage pointer，原raw pages在run封闭graph可定位；notes/coverage队列保留gap，不复制全文到index、不生成candidate。collect后owned-copy true-move，旧路径不可访问，当前validator重导出equal。
- [x] builder显式加入helper；test_skill_bundle按最终current实际源成员更新计数，并验证删helper使build拒绝、bundle含helper与旧全资源不漏；bundle moved、不靠repo/source/Git/PYTHONPATH/site、当前flat toolchain能matchruntime。只增加已知一个stdlib模块，不从repo外拷贝闭包。
- [x] root在Task A封存之后修改两份入口md，写入新PDFplan完整字段/defaults/hardlimits、actualbinding/PATH变化、新scope/状态/channel、旧unsupported重放、L1b与L2未完成。root其余README/design/goal仅在实际门后登记验收事实。owner待两md冻结后生成final CURRENT_INSTRUCTION_PINS literal并核对其余11nonpy与PARENT一致；修改13项中任一未授权文件即失败。
- [x] owner运行new专项+全部compatibility+bundle no-site，保存候选6生产/8tests/2入口md的最终pins及无越界diff。final current runtime/archive/bundle数量、uniqueSHA实际重算写E，不把parent113/47复用成current数字。

## 11. Task E — root实际门A/B与parent/旧route真迁根

root使用E内 `accept_actual.py`，从W当前CLI/API调用；参数表只接受下面已冻结的ownedsources。所有输出exclusive新目录；任何原件只读，before/after完整pins/mtime，receipt仅relocated path变化。Python audit/打开入口guard和child注入禁网/旧路径，明确instrumentation不是OS沙箱。

**A 新reader actual tiny PDF**：复制PREFLIGHT有效1481B原件到 `E/actual-a/inputs/source.pdf`（不改原）；新default plan/binding、真实已装pdfinfo/pdftotext完整absolute/hash/bytes/version重新测量并保存argv，不因preflight25.09.1就伪造当前版本。匹配preflight时预期physical count3、lines7/10/1、page3empty、Café正确、printed i/7不改变physical1/2；statuspartial/all_sources_read=false。页2 `Synthetic response = 10.0 mg/kg` 只作source lexical unreviewed note，精确decoded span；raw→notes→B1 record needs_input→B3 collect→owned-copy true-move→当前CLI离线重放。此空页fixture故意不宣称全read；textful成功路径由deterministic fake及下面真实paper实际情况另列，不丢弃空页来凑succeeded。

**B 真实正文+真实附件工程pilot**：root先从本会话已获准existing论文副本选1篇正文PDF及其实际已配对附件，**在实施前**将exact absolute paths、source role/paper_id、SHA/bytes和配对证据固定到 `E/actual-b-source-manifest.json`；无已确认pair则该actual门明确pending，不臆造文件名/DOI/联网取得。manifest选定后只用owned verified copies，origin=user_supplied_local，DOI可null，不写V3下载史。正文必须实际newPDF parser读取；附件选既有direct支持的PDF/CSV/XLSX/DOCX之一（ZIP保留L1b），完整raw→source-bound notes→B1→B3→true-move当前CLI验证。保存每source全部physical scope/status/gaps、实际paired关系依据；有partial就如实needs_input。至少一个source span从真实源精确重放，不把科学role/n自动认证；candidate仍L2 pending，无human reference/accuracy结论。不得把已删除/权限外原件当新授权源。

E0已提供实际获准pair候选：`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/pdf-backend-eval-001/cohort/manifest.json`的 `soil-article` 与 `soil-supplement`（也有1063027 pair），原/副本pins与role_basis均保存。root无需再猜路径或依文件名推断配对；默认复用SOIL这对的owned copies，把manifest中的原路径/source_path/pins/原declared_role完整转记到actual-b-source-manifest，并核验每一源。SOIL为16页/9页；附件物理第8页S4已知分组/拼行风险必须进coverage notes/review queue。L1a从原PDF得到layout-lines，不从E0已推断表格或OCR结果反填行结构；`read/complete`最多表示全部text-only scope处理，不能消除这个结构复核缺口。E0先前exit=0/页集合一致/数字抽查不能代替本次newPDF raw→notes→B1/B3真实迁根，也不能变成human reference。

**Parent原字节门**：Task A的unsupported raw/notes/B1 run及collection、副本owned-copy true-move后由当前W读取；PDF仍unsupported，无Poppler调用，all_sources_read=false、source coverage旧值原字节；current-fileplan不能改写。Task A真正V1 current-local report保持原label/manifest/receipt SHA/bytes，root重放为legacy-l1-pre整套profile，第六creator alias只能本creator对应input；unknown/mixed/subset/extra无法alias。source originals/prechange只保留，不移动原件。

**历史四route门**：复用K0已冻结manifest/receipts输入清单（真实617V1、真实592collection、原238syntheticV1、preK0 syntheticV1）制作本批新的owned副本/真move并guarded-S当前CLI重放；不运行K0保存harness旧配置/包内代码。root从 `docs/validation/2026-11-05-local-library-compatibility.md` 记录的E拿已验收exactsource/receipt常量，先核对外部pins，不从artifact自报代码位置。各route original/moved before/after equal、原labels不重写，记录current children argv/importroot/returncode；数量按K0 route证据精确比较，变化解释。最老A0/B1及B3、最后旧F7行为tests和新parent不可互相替代。

全部actual输出：command.json、source-before/after-pins.json、external original/relocated receipts、runtime-binding.json、children.json（必须指向W当前scripts）、copy-before/moved-before/after-pins.json、guarded-replay.json、summary.json；source目录、prechange原件、K0四route原件、PREFLIGHT原件都不变。无site重放child flags/guard必须实际记录，不能仅父进程禁网。当前脚本中的subprocess `-c` importroot固定W，不从toolchain载入validator。工具执行只固定name resolver已核验binary，artifact不能提供新的argv/code。

## 12. Task F — final矩阵、双审、root唯一提交

- [x] final代码+两入口md+instructionpins冻结后运行一次normalfull及一次full-S：

```sh
python3 -B -m unittest discover -s tests -p 'test_*.py' -v
python3 -B -S -m unittest discover -s tests -p 'test_*.py' -v
```

两条都保存command/exit/stdout/stderr/duration/实际test与skip数/原因、解释器absolute/hash/version、finalsourcepins；本批runner/runtime/helper/入口md变化较大，**不套K0 literal-only的full-S豁免**。定点中同hash已通过compat-S/bundle-S log可复用，不要求在full-S之后再重复；失败与后续修复按具体影响重跑，必要最终full重新绑定实际finalsource，不能拿旧hash的绿灯覆盖新候选。

- [x] root确认Task E所有必做actual/parent/历史route已通过；真实B尚未找到pair不能把整个L1a验收标完成，先保留工程测试结果/明确pending。actual未用network、不自动安装Poppler；本机preflight仅辅助，不替代新reader路径。tests正常退出不替代actualB。
- [x] **SPEC独立审查**（不由source owner代审）：从PARENT Git独立重导出113/47、18和808/88/6，91trustedproducer完整closure、旧695/70/5原样/旧13nonpy保留；Task A先于任何生产/md变更；exact options/limits/newbinding/oldunsupported/version/physicalpage/line/channel/status/B1/B3语义；L1b/L2保留，file allowlist及raw不能完成candidates。结果写E/spec-review-001。
- [x] **QUALITY独立审查**（SPEC通过后fresh reviewer）：独立probe artifactpath重填/repin仍不能执行sentinel、PATHA→B拒绝、samepathbinaryversion变化、累计wall/总stderrbytes/孙进程终止、binding异常未吞、before/after source/toolrace、unknown/mixed/creatorlocal alias、full/no-site/finalclosure与actualA/Bguard证据。确认旧attachment/B3/hostworker字节不变；evaluator除了requirements函数外AST与旧emit/shape不变。写E/quality-review-001。
- [x] review问题只由同一owner修复，保存失败review/log，重冻source并重验影响面后SPEC→QUALITY确认实际finalhash；root不边改生产边称独立复核。新外部依赖/resources或扩schema必须重新定scope，不临场落地。
- Git集成约束：root更新共享README/GOAL/design/正式plan/validation为实证状态，冻结其与两个skill入口md关系；若旧skill md再变，必须刷新CURRENT_INSTRUCTION_PINS并重验受影响profile/bundle/full gate，不能当无影响文案。final diff/原件pins/首稿labels/receipts验证完成后root独占stage/commit（不push），建议 `feat: integrate bounded direct PDF physical readings`。一个L1a实现提交内包含parent历史literal与新reader，不额外递归freeze commit。
- Git交付凭据：root记录最终HEAD、testedsource与commit tree一致、实际current库存统计、actualA/B覆盖/状态、科学/H/candidate pending、L1b本地ZIP后续。若只有测试或只有tinyPDF，不称真实本地路径完成；即使L1a通过也不写整个L1/L2完成。

## E0实际复用证据、结构升级边界与promote输入

E0验收文档：`/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/worktree/docs/validation/2026-11-05-pdf-backend-evaluation.md`。外置证据根 `E0=/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105/pdf-backend-eval-001`；本次读取并核验的原JSON SHA：

| 证据 | SHA256 |
| --- | --- |
| E0/evaluation-v002.json | e328715f1973ef88a20bb98058d16624c86faae6c9f8df51861f10404752ab39 |
| E0/diagnostics-v001.json | 3f2c6e606968a37724876c8205429e850d3bfdbb65dbafb88e075b2aa824ffea |
| E0/visual-v001/observations-v004.json | 91f13f72f77b7918e6398f6e3fb5e7a6ff579ec85b0a610f9e0e931a43a11c6f |
| E0/synthetic-exact-v001.json | bcd5203be05f7e14a228caf710270754be5ba8d87a7c7bdda4057245f9a6c19d |

同批5文件/47物理页、5模式25次最终成功，另有两次独立强制OCR诊断，不能合并成27次主模式比较。Poppler、Docling native、MinerU Flash、Docling标准CPU、MinerU Standard AUTO均有实际输出；页号集合一致只证明工程页覆盖。SOIL附件第8页S4在默认结构模式中有分组/拼行错误；单独MinerU Standard OCR诊断恢复4列/8处理行及两个rowspan=4，Docling force_full_page_ocr诊断仍有拼行。本观察来自root AI视觉复核而非独立人类金标准，不能称最准确、全表全论文正确或强制OCR总优；H、人类科学审批/实验单位判定仍pending。原始失败、partial、模型/软件配置及原输出都保留，不把首次失败抹成一次即成功。E0尚待独立SPEC/QUALITY验收，当前分级路线是有证据支持的工程选择，仍不是生产自动路由。

补充进度：synthetic-exact-v001中五模式逐页七项受控检查全部true（封面/正文label、response数字单位、SD/n标签数字、Unicode、空页与封面无response），只适用于合成fixture。root另报告独立SPEC已重算5source、77输出pin/ZIP CRC/全部image引用、30 HF+3 Rapid模型字节以及57attempt/49stage累计1153.658秒，暂未发现阻断；最终review文档状态与E0文档commit在正式执行前由root记录，本草稿不预造或等待一个未知SHA。Docling标准早期运行与MinerU模型下载重叠，VLM实际Metal状态未知，不能推导同等设备/静默独占条件下的性能优劣。这些进度不替代L1a实际adapter验收。

**与L1a精确合同一致**：Poppler现成引擎的layout-line读取已实际可用，L1a补的是own-source/claim/工具身份/预算/typed replay，采用它作为最低依赖文本入口；除本次独立planreview明确的critical清理控制流及缺binding负例外，reader-options/limits、absence、fixed resolver、same-absolute execution、累计document/process-group、strict legacyunsupported、parent113/47/18pairs、actual A/B及B1/B3迁根门保持draft002合同。E0四真实PDF的bytes/pages均在本草稿max_bytes/max_pages范围内，但E0命令墙钟不是新adapter逐页+probe+replay的实测预算通过证据，actual门仍必须跑。不安装或import E0隔离venv/模型到3.9 core，不把其新backend输出直接冒认为现有B1支持artifact。

**升级接入保留为后续有范围工作**：结构需求由明确任务/已观察缺口触发；复杂表分组/拼行异常保留原材料和问题，使用成熟引擎升级，OCR必须记录针对何文件/页、原因/参数和预算并保留前后结果，再独立复核。E0证明的是这个选择有工程依据，L1a本身不执行结构检查算法、自动择引擎/OCR、强制OCR或table extraction。`pdf-layout-lines@1`永远表示本文Poppler合同，不能在同ID换Docling/MinerU或按artifact URL/importname载backend；其他引擎未来用独立reader ID、strict execution/schema、已知完整Python/模型资源闭包及own-source绑定，另行审定B1/B3/review/portable接入。

后续结构模式的原始输出规范必须保留未改写的Docling JSON/Markdown、MinerU原ZIP/middle/structured/images及对应pins/actual software-model-options身份；转换视图引用原产物pointer/source SHA，不能只存一份“清洗后的正确表”。**每个bbox各自保留**物理页、原点、单位/归一化基准、该物理页尺寸，记录变换规则和对应原对象；Docling table/cell的BOTTOMLEFT/TOPLEFT可不同，MinerU归一化坐标不能直接当像素。L1a纯layout-lines没有bbox或page-dimension字段，也不声称保留结构模式原输出；不得从行号/空格臆造bbox/格子、给全篇硬填一个坐标原点或把E0结构字段塞进本reader版本。它保存pinned原PDF与冻结规则下的layout_text/lines，去末尾FF是已声明变换，不把它称为所有命令输出逐字节档案。此差异不要求L1a伪造结构，也不删除未来原始输出/坐标工作。

L1b本地ZIP/附件父子链、L2实际typed候选/复核/导出以及整个active goal中的检索/去重/筛选、规模队列、入口精简和固定行为评测均保持。本薄适配不能完成完整目标。

### 正式promote前的具体门与有限技术风险

1. E0独立SPEC已有上述重算进展；最终SPEC/QUALITY结论及六份文档的真实提交由root在正式执行前填实，并复核runtime/core仍等于f4b。若有core变化，必须重新审计库存/oldfirstartifact前置，不能借“仅文档”标签跳过。此为正式执行前必须核实的门，不要求本草稿等待E0最终commit SHA；本草稿不代审E0。
2. L1a独立planreview与Task A真正parent原产物捕获仍未执行；E0输出或旧preflight都不能替代它们。核心identity/累计预算/旧行为合同不因E0而放宽。
3. **critical清理与B1封存先后已依独立planreview固定**：未能证明owned group停止/直系child回收时，PdfCleanupError全链传播并阻断publication，调用方只在E外置failed-attempt诊断目录保留job/attempt/code/原始原因/PID/PGID/观察，不把它当file-readings/notes或accepted B1 terminal result。保留active claim；不得先record_attempt(failed,artifacts=[])或recover_job关claim，再绕过collect的active-producer门。root在另一次有界、记录实际句柄的核验确认无活跃owned group且child结束后，才可按既有真实process-failure或explicit-controller recovery合同收尾；不无限等待或自动重试，不新增通用生命周期数据库或改hostworker/B3。capture init异常则init不发布，claim验证异常则head不推进，standalonevalidate异常则不能返回validated=true；既有child rejection最多是拒绝记录，不是accepted result或成功collection。

## 草稿自审与待promote门

已覆盖：真实K0 committed runtime来源、当前E0文档未提交状态与core字节核对；parent113/47和91producer来源；旧695/70/5及K0历史16/13nonpy；严格options/limits/capture预算/absence；固定resolver先核identity再同absolute执行、artifact不授权binary；累计document/输出/ownedchildgroup；稳定raw schema/flat channels；新旧B1/B3/notes和builderclosure；真正parentfirstartifact/外置receipts先封存；actualA不重复preflight冒充通过、actualB真实pair；normalfull+full-S；单owner、SPEC→QUALITY、root唯一shared docs/commit；L1b/L2明确后续。

本草稿的source选择manifest/actual时间/最后current文件数属于执行期测量，不是未定义schema。E0实际比较及分级复用证据已有，待其独立双审/文档提交，以及独立审查者复核draft004已落实plan-review-001的有限清理/binding修正后，由root审定promote。draft003原SHA不变；draft004只改此外置计划，没有运行新reader/PDF/version/tests、安装依赖或修改W生产。
