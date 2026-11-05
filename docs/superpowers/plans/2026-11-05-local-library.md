# L0a：本地文献库只读清点 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Root assigns one production owner, then independent SPEC → QUALITY reviewers; root alone owns shared documentation and local commits.

**Goal:** 给定明确的本地论文/附件目录，生成有界、可移动、可核验的只读文件索引，立即提供覆盖、重复字节和未处理项，不要求 DOI、在线检索或搜索历史。

**Architecture:** 新建旧 extraction runtime 之外的 `research_pipeline` Python 包。L0a 只输出 `inventory.json` 与 `files.json` 两个元数据文件，不复制来源、不解析论文、不确定正文/附件关系；元数据核验与外置 source-root 的实际字节核验分开。L0b 显式配对另立实施计划，随后才进入 K0/L1 实际读取与 L2 typed 候选/复核。

**Tech Stack:** Python 3.9+ 标准库 `argparse`、`os`、`stat`、`hashlib`、`json`、`datetime`、`tempfile`、`unittest`；macOS/Linux 支持 descriptor-relative/no-follow 文件访问；无网络、第三方解析器、数据库或服务。

---

## 起点、范围和交付界限

本计划依据 [已批准本地库设计](../specs/2026-11-05-local-library-design.md) 和 [总计划](2026-11-05-research-scale.md)。编写时基线为 `ea7340065517398a65ef9b5c2645526a93e2b7ea`，`research_pipeline/` 尚不存在；所有复选框均为待实施，本文不是实现或验收报告。并行 S1a 的源码/测试不属于本 owner。

本批只改四个实现文件：

| 文件 | 唯一职责 |
| --- | --- |
| Create `research_pipeline/__init__.py` | 包说明，禁止导入时执行扫描 |
| Create `research_pipeline/library_contract.py` | schema、策略上限、严格 JSON、相对路径与身份、派生计数/重复组、文件 pins 的公共契约 |
| Create `research_pipeline/local_library.py` | 有界只读遍历/流式 hash、格式线索、新目录发布、验证和 CLI |
| Create `tests/test_local_library.py` | 全合成、无网络、不使用真实论文的专项测试 |

README、GOAL、宏观台账、验收文档、提交由 root 负责。不得修改旧技能、creator、reader、validator、registry、历史 inventories 或可信 profiles。本批不得声称已处理用户真实库、支持 direct PDF、完成科学取数或识别 1000 个独立研究。合成 1000 文件仅验证工程清点。

实施收尾：L0a已通过43专项/665全量（476.552s/0skip）、独立SPECv003/QUALITYv002及迁根核验，见[验收](../../validation/2026-11-05-local-library-inventory.md)。下方步骤保留编写时的规划清单，执行事实以验收/开发日志为准；下一批已另立[L0b显式配对计划](2026-11-05-local-library-mapping.md)，尚未实现。

## 冻结 CLI、API 与输出契约

```sh
python3 -B -m research_pipeline.local_library scan --root SOURCE --library-id LIBRARY_ID --out NEW_DIR
python3 -B -m research_pipeline.local_library validate INVENTORY_DIR
python3 -B -m research_pipeline.local_library validate INVENTORY_DIR --source-root SOURCE --expected-sha256 INVENTORY_SHA256
```

`--root`、`--library-id`、`--out` 必填；没有默认 home/Desktop/当前目录递归扫描。library_id 为 1–128 个 ASCII 字母、数字、`.`、`_`、`-`，首字符为字母或数字。源根必须是可读实际目录，不接受根本身为 symlink。`--source-root` 是验证时重新指定的根；不从元数据中取绝对路径或执行任意保存指令。

Python API 固定为以下签名，具体算法和测试由各 Task 定义：

| 模块 | 签名 | 返回/职责 |
| --- | --- | --- |
| library_contract | `LibraryError(ValueError)` | 可诊断的输入/包/来源异常 |
| library_contract | `default_policy()` | 返回新的策略 dict，禁止共享可变默认值 |
| library_contract | `validate_policy(policy)` | 严格键/类型/上下限，返回规范 dict |
| library_contract | `canonical_json(value)` | ASCII JSON bytes，排序、拒绝 NaN、末尾换行 |
| library_contract | `file_id(library_id, relative_path)` | `file-` + SHA256(canonical_json([library_id, path])) |
| library_contract | `summarize(records, traversal)` | 返回 coverage/issue_counts/duplicate_groups/scan_status 的 dict |
| library_contract | `format_hints(relative_path, probe)` | probe 为 bytes；返回排序去重 hint 列表 |
| local_library | `scan_library(root, library_id, out, policy=None)` | 与有效 stdout 相同的 receipt dict |
| local_library | `validate_library(inventory_dir, source_root=None, expected_sha256=None)` | 验证结果 dict |
| local_library | `main(argv=None)` | CLI exit code；模块入口用 SystemExit(main()) |

可恢复文件错误记录到 artifact，不抛到调用方；非法参数、无可用根、坏包或来源不匹配抛 `LibraryError`。CLI 将其变为 `error: <短诊断>` stderr，不输出 traceback、不打印绝对源路径/原始异常中的本机路径。

退出语义固定：

| 命令/情况 | 退出码 | stdout |
| --- | --- | --- |
| scan：有效且完整清点 | 0 | JSON receipt，`scan_status=complete` |
| scan：有效但预算触限或文件问题 | 3 | JSON receipt，`scan_status=bounded` 或 `partial` |
| validate：元数据有效，未指定源根 | 0 | `metadata_integrity=valid`，`source_integrity=not_checked` |
| validate：所有已清点来源完整核验，捕获本身无缺口 | 0 | `source_integrity=checked`，`source_scope=inventoried_files` |
| validate：完整 SHA 文件均通过，但原清点有未核验项/预算缺口 | 3 | `source_integrity=partial_checked`，列出数量/原因 |
| 参数/包/来源不匹配、根不可用、无法发布 | 2 | 空 stdout；有明确 stderr |

`checked` 只覆盖包中所列来源，不承诺验证时目录没有新增文件。找不到 source-root 或任一应完整核验文件，不降级成成功；缺源文件诊断为 unavailable/unverified 并退出 2，不拿保存 SHA 当作可读取来源。若本次重新核验因deadline/读取预算不能检查完应完整核验的文件，则LibraryError/退出2，明确verification_budget_exhausted；这不是认定原件损坏，也不能冒充checked或借原清点缺口的partial_checked代替本次未完成。返回外部 receipt 至少包含 `inventory_sha256`、`inventory_bytes`、`scan_status`、`human_reviewed=false`、`analysis_ready=false`。receipt 中输出目录位置可以由 CLI 返回，但不得写入公开索引。

### 策略和上限

所有策略值为有限正整数，拒绝 bool、浮点、字符串及未知键。CLI 对应 kebab-case flags；所有有效值原样写入 inventory：

| JSON 字段 / CLI flag | 默认 | 硬上限 |
| --- | ---: | ---: |
| `max_files` / `--max-files` | 10000 | 100000 |
| `max_entries` / `--max-entries` | 100000 | 1000000 |
| `max_depth` / `--max-depth` | 16 | 64 |
| `max_file_bytes` / `--max-file-bytes` | 268435456 | 1073741824 |
| `max_total_hash_bytes` / `--max-total-hash-bytes` | 21474836480 | 1099511627776 |
| `total_deadline_seconds` / `--total-deadline-seconds` | 600 | 3600 |

固定 hash chunk 为 1 MiB；每次实际读取不得超过单文件和总剩余额度。`max_entries` 统计 scandir 实际取得的所有条目，包括目录、普通文件、symlink 和特殊项；`max_files` 限制输出文件记录数，symlink/特殊项也占记录，不给无限 skip 留漏洞。根深度为 0，根内文件深度为 1；目录深度到上限时记录该目录未访问范围，不再打开其中内容。保守停止允许少覆盖，不允许越界后声称 complete。若预算恰在字节边界耗尽且未实际观察 EOF，即使初始 size 相同也保留 prefix；不得额外越限读一字节来“证明” EOF。deadline 在 I/O 之间检查，是累计软停止预算；不保证 OS 卡住的单次 read/stat/scandir 能被硬杀。

双方统一的 JSON 读取/写出硬上限：`inventory.json` 4 MiB，`files.json` 256 MiB，单条相对路径编码后最多 32768 字节。Python JSON 必须拒绝重复键、NaN/Infinity、错误编码、超深嵌套（最多 32 层）；输出同样受这些限制。最终序列化超限为清晰失败、不得发布目录；不能生成本工具自身拒读的有效产物。记录集合最多 `max_files`，问题按有限 issue code 集合和计数保存；不得为每个未访问子项积累无限列表。

### 元数据格式

输出目录只含两个普通文件，不得有 symlink、额外文件或保存代码。`files.json` 是严格对象 `{"schema_version":"local-library-files/1","records":[...]}`，按 `relative_path` 排序。普通路径保留大小写、Unicode、空格及换行，不做文件名清洗，不存绝对源根。路径使用 `/` 分段，不允许空段、`.`、`..`、开头 `/`、NUL；反斜杠在 POSIX 是合法文件名字符，不能悄悄当分隔符。

一个完整记录的结构如下（SHA 示例仅说明格式，测试必须计算真实值）：

```json
{
  "file_id":"file-<64 lowercase hex>",
  "relative_path":"paper-a/supplement.csv",
  "entry_kind":"regular",
  "observed_size":4,
  "observed_mtime_ns":1234567890000000000,
  "extension":".csv",
  "hash_state":"complete",
  "bytes_read":4,
  "source_sha256":"<64 lowercase hex>",
  "prefix_sha256":null,
  "format_probe":{"offset":0,"bytes_hex":"612c620a","bytes":4},
  "format_hints":["extension_csv"],
  "issues":[],
  "assignment_state":"unassigned"
}
```

字段全部必需、拒绝未知键。`entry_kind` 允许 regular/symlink/special/unavailable；stat 失败时 size/mtime 为 null，否则 size 为非负整数、mtime_ns 为有符号整数（均拒绝bool，允许1970年前的文件时间）。mtime 只代表读取时观察的文件时间，不是发表、下载或搜索日期。`extension` 为最后后缀 casefold，无后缀为空字符串。`hash_state` 为 complete/prefix/error/changed/skipped：只有 EOF 且 descriptor 前后 `(device,inode,size,mtime_ns)` 稳定才允许 complete 和 source_sha256；prefix 只有 prefix_sha256，不得同时有 source_sha256；error/changed/skipped 两个 SHA 均 null。changed/error 可保留 bytes_read 和实际 probe，但不是可用的来源版本。skipped 必须 bytes_read=0、probe=null。完整空文件 SHA 为 SHA256(empty)，probe bytes=0。

probe 是同一次 hash 流最前最多 1024 字节，不另读来源；hex 长度必须恰为 `2*bytes`，bytes 不大于 bytes_read 或 1024。metadata-only 能重算 hint，但不能证明 probe 真来自该 SHA；外置源根核验时才重比真实 probe。仅有限 hints：extension_pdf/docx/xlsx/csv/tsv/txt/xml/zip/image/other、pdf_header、zip_signature、html_like、png_magic、jpeg_magic、gif_magic、tiff_magic、format_unknown。PDF header 只检查前 1024 中 `%PDF-`；ZIP 仅检查 PK 常见签名，不展开、不列成员。DOCX/XLSX 只能是 ZIP-family + extension 的线索，不认证 OOXML。HTML-like 检查去 BOM/空白后大小写无关的 `<!doctype html`、`<html`、`<head` 开头；`.pdf` + html_like 记录 `extension_content_mismatch`，不得称为已解析 PDF。任何线索均不是可读性/完整性认证。unknown 文件仍登记和受限 hash，带 `unsupported_format`，不执行它。

`inventory.json` 严格包含这些顶层字段：

```json
{
  "schema_version":"local-library/1",
  "library_id":"synthetic-library",
  "acquisition_method":"user_supplied_local",
  "captured_at":"2026-11-05T00:00:00+00:00",
  "declared_search_history":null,
  "policy":{"max_files":10000,"max_entries":100000,"max_depth":16,"max_file_bytes":268435456,"max_total_hash_bytes":21474836480,"total_deadline_seconds":600},
  "traversal":{"walk_complete":true,"entries_seen":1,"directories_opened":1,"unvisited_scopes":[],"unvisited_scope_overflow":0,"unvisited_entry_count":0,"stop_reasons":[]},
  "scan_status":"complete",
  "coverage":{"record_count":1,"complete_file_count":1,"prefix_file_count":0,"error_file_count":0,"changed_file_count":0,"skipped_file_count":0,"unsupported_file_count":0,"bytes_hashed":4,"unassigned_file_count":1},
  "issue_counts":{},
  "duplicate_groups":[],
  "files_pin":{"path":"files.json","sha256":"<64 lowercase hex>","bytes":1234},
  "human_reviewed":false,
  "analysis_ready":false
}
```

上例 files_pin bytes 是示意；实现/测试从实际序列化字节计算。captured_at 是实际 UTC 日历时间。source-root、DOI、paper_id、study_id、URL 和虚构 HTTP 记录均不加入 L0a。`declared_search_history=null` 意味本批未取得历史，不是确定没有历史。

`unvisited_scopes` 最多 1024 项，每项严格为 `{"relative_path":".","reason":"max_entries","descendants_count":null}`；`.` 只在该范围字段表示根，普通文件路径不允许。记录已知未打开目录、停止时活动目录和待处理目录；超出项只累加 `unvisited_scope_overflow`，不继续扫描来计数。只要存在未知范围，`unvisited_entry_count=null`，不猜缺了多少文件；完整遍历才为 0。单文件 size 超限不意味着其余目录未遍历。固定 reason/issue code 由 contract 中白名单定义：max_files/max_entries/max_depth/max_file_bytes/max_total_hash_bytes/deadline/symlink_not_followed/special_not_read/stat_error/open_error/read_error/source_changed/unsupported_format/extension_content_mismatch。错误可给 errno 整数，但不存原始 exception 字符串或绝对路径。

`scan_status=bounded` 优先于其他状态：任一资源截断（包括单文件 prefix）即 bounded；否则文件/目录访问错误、changed 或 skipped 为 partial；其余 complete。unsupported_format 和 extension_content_mismatch 是覆盖提示，不单独把已完成的字节清点改为失败。walk_complete 仅表示目录遍历，不表示所有文件完整 hash。`bytes_hashed` 是所有记录 bytes_read 的和，包括后来 changed/error 的已读取字节，不能只数 complete 文件。

重复组仅由 complete 文件的相同 source_sha256 计算，至少 2 个 file_id，组内/组间排序确定；记录 SHA 和成员列表，不合并记录或身份。不用 prefix digest 分组，不从文件名推断论文/研究重复。所有记录保持 `assignment_state=unassigned`。

## Task 1：契约与测试入口先 RED

**Files:** Create `tests/test_local_library.py`; Create `research_pipeline/__init__.py`; Create `research_pipeline/library_contract.py`。

- [ ] **1. 写测试基础和第一个失败测试。** 临时根与输出相邻，全部内容合成；不要导入任何旧 runtime。

```python
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]

class LocalLibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()

    def command(self, *args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "research_pipeline.local_library", *map(str, args)],
            cwd=ROOT, capture_output=True, text=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def test_default_policy_is_bounded_and_rejects_bool(self):
        from research_pipeline.library_contract import LibraryError, default_policy, validate_policy
        policy = default_policy()
        self.assertEqual(policy["max_files"], 10000)
        policy["max_files"] = True
        with self.assertRaises(LibraryError):
            validate_policy(policy)

    def test_help_does_not_scan(self):
        result = self.command("scan", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--root", result.stdout)
        self.assertEqual(list(self.source.iterdir()), [])
```

- [ ] **2. 运行 RED 并保留唯一日志。** `python3 -B -m unittest discover -s tests -p test_local_library.py -v`；预期因新包/CLI 不存在失败，不得因坏测试语法失败。root 提供 `work/research-scale-20261105/` 下唯一日志位置。
- [ ] **3. 实现最小契约。** `__init__.py` 仅包 docstring。contract 用严格键集合校验 policy，`type(value) is int`，逐字段检查 `1 <= value <= HARD_LIMITS[key]`，copy 后返回；canonical_json 使用 `json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"` 的 ASCII 字节。file_id 仅用 library_id 与合法相对路径，不混入 source SHA 或扫描时间。
- [ ] **4. 加契约测试。** 用 subTest 为每个字段测试 1、默认、硬上限、0、负数、上限+1、True、1.0、`float("inf")`、字符串；缺键/未知键拒绝。相同 library+path 身份稳定，改 library/path 必变，改内容不改变 file_id。newline/Unicode/重复 basename 合法，绝对/逃逸路径拒绝。
- [ ] **5. 运行专项 GREEN。** 此时 help 测试可以继续 RED 到 Task 2 CLI skeleton；不得把暂未实现测试跳过后宣称全部通过。只记录契约测试通过与 CLI 待完成；root 可在 Task 2 形成第一笔有用的本地提交。

## Task 2：最小可用 scan/validate CLI

**Files:** Create `research_pipeline/local_library.py`; Modify `tests/test_local_library.py`。

- [ ] **1. 加端到端 RED。** 测试缺少 root/out/library-id 退出 2；一份 synthetic TXT 清点后生成且仅生成两个文件；stdout receipt 的 inventory SHA 等于磁盘字节 SHA；metadata-only validate 必须 not_checked。

```python
    def test_single_file_round_trip_has_no_scientific_claim(self):
        (self.source / "article.txt").write_bytes(b"Synthetic text, no scientific evidence.\n")
        out = self.base / "index"
        result = self.command("scan", "--root", self.source,
                              "--library-id", "synthetic", "--out", out)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["files.json", "inventory.json"])
        inventory = json.loads((out / "inventory.json").read_text())
        self.assertFalse(inventory["analysis_ready"])
        self.assertFalse(inventory["human_reviewed"])
        self.assertNotIn(str(self.source), json.dumps(inventory))
        self.assertEqual(receipt["inventory_sha256"],
                         hashlib.sha256((out / "inventory.json").read_bytes()).hexdigest())
        checked = self.command("validate", out)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertEqual(json.loads(checked.stdout)["source_integrity"], "not_checked")
```

- [ ] **2. 运行专项确认新增测试 RED。** 预期缺模块/缺命令或 contract 尚未实现，不访问真实用户目录。
- [ ] **3. 建立 CLI 和单文件正常路径。** argparse subcommands `scan`/`validate`，所有预算 flag 解析后仍经 contract 校验；空 argv/非法参数遵守 argparse 退出 2。`main` 捕获 LibraryError 与预期 OSError，格式化安全诊断；不捕获 KeyboardInterrupt 为成功。实现 canonical 两文件序列化、pin、summary 和 metadata-only validate；禁止 `if args.root is None: Path.home()` 一类隐式根。
- [ ] **4. 新输出安全发布。** 先对用户选择的根/输出叶节点做 lexical lstat/is_symlink 检查，拒绝根本身及既有输出symlink，再物理 resolve 识别源/输出祖先关系；不能先resolve后假装检查过根软链。源根的已有祖先可规范化（例如macOS系统/var别名），一旦选定真实根，子项全部descriptor-relative/no-follow。输出必须不存在、在源根之外，父目录必须已存在且是目录；不自动创建源内路径。先在外部输出父目录创建 owned 临时目录，写入并完成自校验，再独占 `mkdir(out)`；从 staging 逐个 `os.replace` 固定文件，最后发布 inventory。异常只清理本次自己创建的 staging 与已知自己发布的文件，最后仅对自己创建的空 out 使用 rmdir；不得递归删除有未知并发写入的目录。绝不触碰既有 out 或来源。并发抢占 out 则失败。该两文件方案不承诺进程被强杀时整目录原子出现；缺 inventory 的目录一定验证失败，正常异常要回滚自身文件。
- [ ] **5. 测试 preexisting out sentinel 原样保留、out 等于/位于源内拒绝、通过 symlink 指回源内拒绝、空库有效 complete/0 文件。** 输入 snapshot 比较内容 SHA/size/mtime，不比较 atime。专项全部 GREEN 后 root 可提交 exact four files；实现 owner 不提交。

## Task 3：有界、安全的目录遍历与 hash 状态

**Files:** Modify `research_pipeline/local_library.py`, `research_pipeline/library_contract.py`, `tests/test_local_library.py`。

- [ ] **1. 加 RED：平铺/嵌套/Unicode/换行文件名、重复 basename、空文件、symlink、FIFO、不可读/消失文件。** 平铺与嵌套记录保持真实相对路径，所有成员 unassigned。POSIX FIFO 用 `os.mkfifo` 创建，测试设置 subprocess timeout 防挂；PermissionError 通过 mock 注入，不能依赖测试账户权限行为。symlink 指向源外 sentinel，也指向内部目录；二者都不得读取。
- [ ] **2. 跑测试确认 RED 后实现流式 walk。** 显式 DFS stack，每层持有最多一个 scandir iterator；不用 `list(scandir(...))`、`rglob` 或先收齐目录。基于目录 descriptor 相对打开子项：目录 O_DIRECTORY|O_NOFOLLOW，文件 O_RDONLY|O_NOFOLLOW|O_NONBLOCK；打开后 fstat 必须 regular 才读。这样检查后被换成 FIFO/symlink 也不会阻塞或跟随。平台缺必要 no-follow/dir_fd 支持时退出清晰错误，不退化到不安全读取。所有 descriptor/iterator 用 finally 关闭。
- [ ] **3. 实现 hash 状态机。** 开始记录 descriptor stat，1 MiB 以内 chunks 累计一个 SHA 和前 1024 字节；每次读前检查 monotonic deadline/单文件/全局剩余额度。实际 EOF 后再次 fstat，比较 dev/ino/size/mtime_ns；不比较 atime。路径 stat 与已打开 descriptor 身份不匹配、或前后 stat 变动为 changed；发生 read OSError 为 error。完整稳定才存 full SHA；触限保留 prefix digest 和 issue；变动/错误清除全部 digest。读预算计数保留已实际读取字节。对 symlink/special 只记录 lstat 信息及 skipped，不 read/open 目标。
- [ ] **4. 将文件局部失败与整体遍历分开。** 单文件 max_file_bytes 后继续其他文件；total bytes 用尽仍可记录已发现但未读取文件，直至 files/entries/deadline 限额；deadline/max_files/max_entries 停止遍历并保存活动/待访问范围。max_depth 不打开过深目录，继续同级。stat/scandir PermissionError 保留范围/问题，不能 chmod、重试无限次或丢弃已成功记录。
- [ ] **5. 每个预算独立低值测试。** `max_files=1`、`max_entries=1`、`max_depth=1`、`max_file_bytes=4`、`max_total_hash_bytes=4`；总 deadline 用 mock monotonic 有控制地过期，禁止依赖慢机器睡眠。断言实际 bytes_read 不越限、partial 没 full SHA、未访问计数 unknown、所有资源 flags 保存、bounded 退出 3。部分遍历顺序是观察到的 scandir 顺序；不承诺两次触限得到同一子集。只有已得到的记录最终排序。
- [ ] **6. 加受控 race 测试并 GREEN。** patch 模块内部包装函数 `_fstat(fd)`（只代理 os.fstat）在第二次返回不同 size/mtime，或 `_read(fd, n)`（只代理 os.read）在读中改写合成文件；测试断言 changed、无 source_sha、源版本不可用。文件消失/目录被替换也须安全失败/记录，不 crash、不读源外数据。两包装函数是测试 seam，不是公共插件接口，包中保存值不得指定调用函数。

## Task 4：格式线索、重复提示与派生统计

**Files:** Modify `research_pipeline/library_contract.py`, `research_pipeline/local_library.py`, `tests/test_local_library.py`。

- [ ] **1. 加格式/重复 RED。** 写 synthetic `%PDF-1.7\nnot a real paper`、`.pdf` 内 HTML、`PK\x03\x04` 的 `.docx/.xlsx`、PNG/JPEG/GIF/TIFF magic、CSV/TXT/XML、空/unknown 文件；均不调用外部工具。两个不同目录下相同 bytes，另一个同名不同 bytes；预算截断成相同 prefix 的两文件不产生重复组。
- [ ] **2. 实现纯函数 `format_hints(relative_path, probe)`。** 签名在 contract 声明；extension 和 probe 规则按上述白名单固定，输出排序去重列表，not parsed/not certified 的范围通过文档及结果字段语义保持。实际保存 `format_probe`；没有读取不猜内容。ZIP 不调用 zipfile 解包或作者脚本，不读取宏。
- [ ] **3. 实现 `summarize` 与 strict record validator。** 从记录重算 coverage、issue_counts、duplicate_groups、状态优先级；禁止接收 manifest 预填统计当事实。count 和 bytes 必须非负 int，SHA 必须小写 64 hex，状态/SHA/probe/issue/path/file_id 组合全部核验；文件 path/file_id 唯一，sort 顺序合法，记录数不超过 policy.max_files。entries_seen 不超过 policy.max_entries 且不小于 record_count，directories_opened 不超过 entries_seen+1，walk_complete 必须与空未访问范围/overflow=0/unvisited_entry_count=0 自洽；bytes_hashed 不超过总 budget，单条 bytes_read 不超过单文件 budget，完整 SHA 的 bytes_read 等于 observed_size。不能从 records 重算的真实遍历事实标为 capture declaration，并核验类型/界限/自洽关系。
- [ ] **4. GREEN 且检查无假合并。** duplicate_groups 仅提示 byte-equivalent，两个记录和 unassigned 状态保留；没有 paper/study/role 字段。metadata-only 能验证 recorded probe→hint 逻辑；不能假称已验证原始 magic/内容。

## Task 5：可移动严格验证与外部 receipt

**Files:** Modify `research_pipeline/library_contract.py`, `research_pipeline/local_library.py`, `tests/test_local_library.py`。

- [ ] **1. 加包篡改 RED。** 缺/额外文件、symlink artifact、重复 JSON 键/未知 schema/NaN/bool 数量、pin 错误、file_id/path 逃逸、伪造 complete 状态、错误计数/重复组均拒绝。测试篡改 files 后更新 files_pin 但保留错误 file_id/summary，仍拒绝；再测试伪造 summary 后更新 inventory 外部 SHA，derived semantics 仍拒绝。不是只做 hash equality。
- [ ] **2. 实现 metadata-only strict validator。** 先安全读 inventory，校验 schema/policy/固定 pins，再按相同固定字节/深度上限读 files；仅两个固定相对文件，不解释包内 script/path 授权。验证预期 inventory SHA（若提供），文件 pin，records 和 derived summary；未知源状态必须 not_checked。writer 发布前调用相同 validator，确保其输出 reader 可读。必须接受有效 bounded/partial artifact，不能因不完整就将其误报为伪造包。
- [ ] **3. 加 source-root RED。** 复制整个合成源到新目录并移动 index；原源移走后，使用新 source-root 成功。元数据-only 仍 not_checked。完整文件的 bytes/probe 不符、缺文件、路径中 symlink、来源变动均退出 2；无 source-root 时不能报告 checked。bounded 库加 source-root 只验证 complete 文件并报告 partial_checked/unverified counts。

```python
    def test_metadata_only_never_claims_source_integrity(self):
        from research_pipeline.local_library import scan_library, validate_library
        (self.source / "a.txt").write_bytes(b"synthetic")
        out = self.base / "index"
        receipt = scan_library(self.source, "synthetic", out)
        result = validate_library(out, expected_sha256=receipt["inventory_sha256"])
        self.assertEqual(result["metadata_integrity"], "valid")
        self.assertEqual(result["source_integrity"], "not_checked")
```

- [ ] **4. 实现外置根核验。** 根据每个相对路径在新根内 no-follow 安全打开所有 complete 文件；按同样 chunk/总 deadline/字节界限重新 hash，检查 EOF/前后 fstat、保存 size、full SHA 与实际 probe/hints。移动复制的 inode/mtime 可以不同，不能拿原机器 inode/mtime 当跨根 identity；本次读前后仍要稳定。原 prefix/error/changed/skipped 保持 unverified，并列出 count/reasons；已捕获 unknown 未访问范围保持 unknown。没有来源字节时不重新认证格式；不得从 filename 或保存 SHA 自动发 read job。
- [ ] **5. 测可信边界并 GREEN。** metadata-only 无法识别攻击者同步、内部自洽地重写所有元数据且没有可信外部 SHA 的伪造；测试显示 trusted `--expected-sha256` 会拒绝改包，而实际 source-root 会拒绝完整来源不匹配。说明这种边界，不写“inventory 自证原始文件真实”。即使 supplied expected SHA 是被攻击者重新计算的，也只能验证 derived semantics；不能凭 self-consistency 发明真实性。

## Task 6：只读与资源验收、独立审查

**Files:** Modify only `tests/test_local_library.py` for any missing regression; implementation fixes remain in the same three package files. Root owns evidence/docs/commit.

- [ ] **1. 补只读与 artifact 上限测试 RED→GREEN。** 在纯合成源制作路径→SHA/size/mtime snapshot，scan + 两种 validate 后完全相同；外部 symlink sentinel 亦不变。注入序列化限额降低测试 seam（常量 patch），writer 必须失败且不留貌似成功输出；reader 同上限拒绝，证明没有 writer/reader cap 分叉。已有 out 所有字节始终不变。
- [ ] **2. 跑专项标准库测试。** `python3 -B -m unittest discover -s tests -p test_local_library.py -v`，再跑 `python3 -S -B -m unittest discover -s tests -p test_local_library.py -v`。预期全部 PASS，无网络或非标准依赖。已有不适用平台的 FIFO/no-follow 用明确平台前置断言，当前 macOS/Linux 验收不得 skip 核心安全项。
- [ ] **3. 跑有界 1000 文件工程 smoke。** 测试临时目录生成 1000 个明确 synthetic 小文件，完整清点 count/byte 守恒，duplicate groups 与真实 hash 对照，捕获实际耗时而非推断模型吞吐。再以 max_files=20 验证 bounded receipt；不称为 1000 论文科学效果。
- [ ] **4. root 运行合适全量回归与 diff 检查。** `python3 -B -m unittest discover -s tests -v`；`git diff --check`；检查旧 extraction/core/registry 无修改。保留 RED、失败修复、GREEN 日志，不覆写旧日志。
- [ ] **5. 冻结源码后独立 SPEC → QUALITY。** SPEC 对照本地设计与本计划；QUALITY 检查流式/资源边界、descriptor 生命周期、race/TOCTOU、JSON 同限、安全发布和错误诊断。修改后重跑相关测试并复审。root 更新 README/GOAL/验收，明确 L0a 清点完成与 L0b/L1/L2 尚未完成，按 exact 四文件及 root 文档清单本地提交，不 push。

## L0b：下一独立计划，当前批禁止实现

L0a 有用交付是“来源在哪里、字节版本是什么、覆盖/缺口是什么”，不等于完整 L0 或全文取数。下一计划文件建议 `docs/superpowers/plans/2026-11-05-local-library-mapping.md`，须在 L0a 接口冻结、审查通过后写出具体实施步骤，不能在本批偷偷加入 paper registry 或候选 API。

L0b 输入将是 L0a inventory receipt + 显式 JSON map；每个绑定至少包含 file_id、完整 source pin、paper_id、role（article/attachment）及依据。映射保留 unassigned、缺正文/附件、多个正文候选、跨 paper 共用附件和冲突；paper_id 不等于 study_id。只有完整已核验 source version 才能成为 worker 来源；部分/变动/缺源先列待办。

主 agent 可依据用户已声明目录规则（user_declared_layout）或实际源内关系证据（ai_source_checked，含文件/页/行定位）生成并冻结映射，不要求用户逐文件点批准；AI 状态不可变成人工。文件夹/文件名只产生 hints，单凭相似性不得自动批准配对。无法确定项进入队列，明确部分继续；未分配文件可以单独物理检查，但不冒充已归属论文或完成提取。

L0b 的 tests 必须覆盖用户 JSON 平铺/子目录映射、缺件、冲突、多正文、相同 bytes 不并研究、共用附件、源 pin 失效和移根。任务/复核封存时再复制“已分配且完整所需”的来源闭包并形成外部 receipt；L0a index 不包含物理来源包，原 root 不是可靠永久 snapshot。worker 不获得整座库默认访问权。

之后 K0 必须先冻结旧完整 runtime/creator/archive inventories；L1 才接真实 PDF/页行/ZIP/附件及累计限额并通过 B1/B3/移动重放；L2 才有 actual typed 候选→复核→新版本→导出。不得把本批格式线索、索引或 physical notes 称为科学提取闭环，`human_reviewed`/`analysis_ready` 保持 false。

## 计划自检与实施交接

- [ ] 实施前 root 确认单一 owner、四文件边界和唯一证据日志路径；S1a 并行文件不覆盖。
- [ ] 本地设计 L0 的只读、资源、格式、来源变化、未分配/重复与移根条目均由 Task 1–6 覆盖；显式 mapping 明确属于下一批 L0b，不把完整 L0 勾完。
- [ ] 所有公共字段与状态只使用本计划定义；所有测试均为合成，未申请用户真实目录或网络材料。
- [ ] 本计划由 root 已授权的当前 agent 工作流交接实施，不再让用户重复选择执行方式；原 active goal 保持 active。
