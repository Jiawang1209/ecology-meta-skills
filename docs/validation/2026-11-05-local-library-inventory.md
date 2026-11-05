# L0a 本地文献库只读清点验收

日期：2026-11-05。起点 `f841257`，分支 `codex/research-scale`。状态：**工程验收通过（43 专项 / 665 全量 / 独立 SPEC 与 QUALITY）**。

## 交付范围

新增 `research_pipeline` 标准库组件，不修改旧 extraction runtime。`scan` 输入明确本地根目录，输出外置新目录内的 `inventory.json` 和 `files.json`；登记真实相对路径、作用域文件 ID、完整或前缀 hash、格式线索、预算和未访问范围。没有 DOI、在线检索或下载历史前置；获取方式为 `user_supplied_local`，搜索历史未知。

原目录只读；软链/特殊文件不跟随、不执行作者代码、不展开 ZIP。所有文件仍为 `unassigned`，同 SHA 仅提示重复字节，不合并论文或研究。`human_reviewed`、`analysis_ready` 均保持 false。

metadata-only validate 只能报告 `not_checked`；指定 `--source-root` 才重新读取索引内完整来源。迁移允许 inode/mtime 改变，本次读前后仍须稳定。检查范围是已登记文件，不额外认证验证时目录没有新增文件。扫描预算触限/文件问题与无效包分开；部分结果保留，不能把前缀当完整来源。

入口及四文件合成示例见 [README](../../README.md) 和 [示例](../../examples/local-library.md)。当前仅完整仓库可用，尚未加入已有 A 发布包。L0b 显式配对、K0 兼容冻结、L1 PDF/本地附件读取与 L2 实际候选/复核导出仍待实施；本批不宣称解析了论文或完成科学取数。

## 测试、失败与修复

证据根为未入 Git 的 `work/research-scale-20261105/l0a-evidence/`，首稿与各轮失败不覆盖。

- 初始 RED 为缺少新包；后续测试发现读取后 stat 错误分类、发布中断回滚和 traversal/reason 自洽问题，修复过程保留。
- 第一轮冻结 35 项通过，但独立 SPEC 发现两处严格元数据缺口：完整遍历能接受无去向的观察条目；资源触限声明能与 quota/深度矛盾。原 FAIL、合成探针与日志在 `spec-20261105-independent/`。
- 新增 RED09 复现八个矛盾子场景。修复完整遍历计数守恒、单文件/总字节额度、files/entries 数量和 depth 原因一致性；总字节计数包含 error/changed 已读取字节，并保留耗尽后合法的零字节 prefix。
- 最终 owner 普通 38 项通过 1.785s、`-S` 38 项通过 1.829s；旧独立反例全部拒绝。`owner-red-09`、`owner-green-10/11`、`owner-check-12` 保留。
- SPECv002 独立正常与 `-S` 各38项通过，并确认合法 bounded/partial 边界；QUALITYv001 又发现发布检查与 replace 间可覆盖并发同名文件、根初始 fstat 错误泄漏 fd、输出 mkdir 后 open/fstat 失败遗留空目录。三项确定性合成探针及首轮注入路径错误均保留；同一 owner 新RED13/14复现四个故障子场景后，改为descriptor-relative `os.link`原子不覆盖发布（inventory最后），补根fd所有权转移及新out早期identity捕获；原staging链接保留到清理，未知并发项保留。最终普通43项1.705s、`-S`43项1.729s；SPECv003独立43项和新旧正反例PASS，QUALITYv002独立43项及七个真实link/异常路径探针PASS；两个发布位置均保留并发同名叶，fd关闭、早期失败重试和未知哨兵保留均通过。新probe首轮mock改变平台capability身份未到达注入点，失败记录保留，最终明确断言真实link边界已到达。
- 根最终 `root-full-002.log`：665 tests OK，476.552s，0 skip；运行窗口内四个源码 SHA 始终与最终冻结一致。中间 `root-full-001.log` 为660项/521.686s通过，但跨修复窗口，只作为中间运行记录，不冒充最终版本。

## 合成及真实来源试跑

1000 个合成小文件测试核对记录和 14000 字节守恒、实际来源核验及 max_files=20 的 bounded 路径。最终 QUALITYv002 的 `-S` 单次合成清点与核验约 0.297s；这是小文件工程观察，不是 1000 篇论文吞吐量或数值质量。

根 `l0a-smoke-001` 与最终 `l0a-example-final-005` 清点四个合成文件：4 unassigned、1 重复字节组，metadata-only 明确 not_checked；复制来源并迁移索引后重新核验成功。原输入 SHA/size/mtime 不变。

`l0a-real-local-001` 使用既有允许的两篇正文及其 PDF 附件副本，共 4 文件、21154949 字节，4 个完整来源 hash/4 个 PDF header hints/4 unassigned，实际来源核验通过；原始 PDF SHA 不变；最终 `root-original-pdf-check-005.json` 再次核对四个原件与首轮副本的 SHA/大小完全一致。这里 PDF header 只为格式线索，不是内容解析。

上一冻结版迁移试跑保留在 `l0a-moved-runtime-003`；最终源码复制到 `l0a-moved-runtime-004/isolated-app`，无 Git/PYTHONPATH、外部 PATH 为不存在路径，Python 3.9 使用 `-E -s -S -B`。真实 PDF 副本清点后实际移动 source/index，再由该三文件包 validate 成功：metadata-only not_checked，source-root checked/4 files。来源副本 SHA/size/mtime 不变。

该最终迁移包 inventory SHA256：`f401d3ca1de729aec570e59c28b82ad6085496e2564f8e24797b46eacf901dfa`，974 字节。首次 `l0a-moved-runtime-002` 的根 smoke helper 误用了 Python 3.9 没有的 `hashlib.file_digest`，在 CLI 之前失败；保留原部分副本/失败记录，新目录改用流式 SHA 后通过，不把失败首轮改写成成功。

## 冻结源码

| 文件 | SHA256 |
| --- | --- |
| research_pipeline/__init__.py | c198c558edffa3e1998969b224c109e5957ddf8cec0d93909bd3864252eca54a |
| research_pipeline/library_contract.py | d9f70c1349ce4bafaf3b1ecd7b864c903902f4722e77bea4965483659ae21a4e |
| research_pipeline/local_library.py | cf8fec244be0b16d6036dddcf1766746633ae0fe00dfa505488bbd9ecd7176ad |
| tests/test_local_library.py | 79a2bbce42aebc340897d7ef969f2f18cb7918bffe4f2b24a4d0269dd75d662b |

上述 SHA 与最终独立审查一致；提交前另核对旧核心无变更、文档链接和 Git 空白。无 push、远程 CI、安装、配置变更或人工标签；整体 goal 保持 active。
