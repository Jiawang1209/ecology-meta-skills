# S2c：筛选到现有 B1 的最小桥接和完整交付

用户明确要求本批结束后暂停，真实数据随后提供。依赖：S2b实际验收提交，再推进本批；不实施Q/B/C/D/F。复用现有B1与S2b公开接口，不改extraction runtime/研究protocol。

## 产品边界

两个独立产物：不可变handoff封存筛选与供给的准备信息；B1 run由既有init_jobs实际复制冻结依赖。handoff本身不保存全文/协议等B1全部依赖，不声称源文件仍可用或可独立重新初始化。B1初始化是另一个显式命令，失败保留handoff，不宣称两目录原子成功。AI/人工标签、科学资格和study身份不提升。

新增 search/scripts/screening_bridge.py。API build_handoff(input_definition,out)、validate(directory,expected_sha256=None)、init_run(handoff,expected_sha256,run_out,*,input_root,audit_map=None,runtime=None)。CLI build --input FILE --out NEWDIR；validate DIR [--expected-sha256 SHA]；init DIR --expected-sha256 SHA --input-root DIR --out NEW_RUN [--audit-map FILE] [--runtime FILE]。init必须带外部anchor和input-root，使用handoff内已封存manifest，不重新读未固定的原manifest。

输入严格键schema_version=screening-handoff-input/1,screening,manifest,view_id,bindings。screening={directory,receipt_sha256}；manifest={path,sha256,bytes}（两路径均相对输入）；bindings=[{job_id,report_id,sources:[{path,source_id}]}]，sources.path为该job source_pins逻辑path，source_id引用该report local_sources。所有job恰好一次、report最多一次、source逻辑path恰好一次且source_id唯一；job集合和每job source集合必须精确匹配manifest，不自动过滤或追加任务。要求选定view全文include且无membership conflict。每个绑定source的sha/bytes必须等于显式local_sources声明；不模糊匹配/不按同DOI归并。输入的report与job paper_id不同不推断或改写，由显式映射承担供给声明。

输出精确input.json（规范screening/与manifest.json路径）、manifest.json（原字节）、handoff.json（派生view/report/job/source pins及限制）、receipt.json、screening/完整S2b闭包；receipt pins各静态payload/完整闭包。build调用S2b公开validate、有限复制、对复制件公开validate、最终源重新核验，receipt最后；validate按供给input重算派生并核对文件清单/外部anchor。复用S2b已接受有限IO工具，按新阶段分别限额；不提供共享全调用ledger。输入16MiB/manifest16MiB/closure512MiB/10000jobs/100000source边/100000文件、路径字符串4KiB/深度32/节点1M；拒绝symlink/nonregular/额外文件/目录交叠/已有输出。所有包代码惰性数据，绝不执行。

handoff验证只核对声明和筛选来源，source_verification=requires_b1_init；实际原文件与B1协议完整性由init阶段现有验证器负责。init定位当前可信sibling extraction/scripts/batch_jobs.py，用当前解释器-B -S调用固定init，然后validate。传入封存manifest、显式input_root及optional audit_map/runtime；不自行重写B0或复制第二套依赖。B1 stdout/stderr/失败bounded，300s有限等待并终止子进程；错误exit2，无虚假成功；初始化成功但验证失败保留run并说明失败阶段，便于检查。run_out不能在handoff/input_root内或反向包含它们。成功返回handoff外部pin和实际B1验证结果，运行结果由调用者保存为主端审计，不发给worker。B1工具管理后续claim/record/collect；本模块不新增可变队列。

## 交付与验证

新增筛选reference和synthetic完整示例脚本（当前可信工具，只使用自造TXT/CSV），演示CSV→registry→screening→handoff→实际B1 init/validate，不调用模型；清楚标metadata_inventory只验证工程。示例需支持给新out参数、绝对脚本/异地cwd，不要求Git/site/network。

builder SEARCH_RESOURCES显式增加S2a两模块/S2b/bridge/reference；SEARCH_EXAMPLES增加示例脚本。更新现有search SKILL/router/metadata的实际能力说明，删除“尚未筛选”旧描述；保持独立本地提取入口，无强制在线搜索。更新bundle和资源链接测试的明确inventory，保留extraction runtime脚本数/旧文件字节，保护清单列明这些必要现有文件变更。新增bridge测试，不修改旧科学期望。

先手写RED：精确job/source绑定、题摘/全文阻挡、未知view/report/source、额外job/source、重复映射、错误pins、真实B1源tamper/split/protocol拒绝、B1初始化失败保留handoff、实际合法init并公开validate。验证handoff迁根/重锚semantic tamper/symlink/额外文件/输出交叠/已有目录/来源不变。worker claim在复制run中检查无screening/全局审计文件。实际生成完整bundle并将bundle+handoff+已初始化run移到checkout外，用当前交付代码-B -S异地离线重放和示例实际初始化。

本批冻结后专项双模式与全量normal/-S各一次，保存首失败与后续修复；实际root小样本完整CLI流程、交付包迁根；独立SPEC→不同freshQUALITY；README/GOAL/计划/验证/日志同步；本地commit→guardedFF→当前R复验。完成后goal=paused（用户明确要求），不标完整研究路线complete。不push/发布/全局安装/删除原资料。真实科学准确率/独立研究/人工标签仍待真实数据。

Intake path clarification: relative source directory/manifest paths resolve from input JSON; absolute existing paths are also allowed, matching S2a/S2b. Only persisted inventory/job logical paths require canonical relative names. This avoids another source-copy prerequisite; no symlink/overlap guard is relaxed.

## S2c 工程验收与阶段暂停（2026-11-06）

S2b 已在 2e87d00 本地提交/集成。本批完成显式 report→job→local source 绑定、不可变筛选交接包和单独 B1 初始化：交接包只证明筛选/供给准备信息，B1 实际冻结并校验正文/附件及协议等依赖。精确核对 manifest job/source 集合、所选 view 的全文 include、来源 SHA/字节，并比较 B1 实际准备内容与封存 manifest；不推断独立 study，不提升 AI/人工标签。

最终冻结源码全量：normal 1016 项通过、0跳过；-S 1016 项中 970 项通过、46 项可选 Pillow 跳过；两模式均无失败/错误。主端核对终态日志、PID/退出、源码/模式和464旧文件保护，所有受测15路径在两轮运行前后不变。最终仅六份ROOT状态文档更新，代码、测试、操作说明、示例不再变化。

独立 SPEC001 与不同 fresh QUALITY001 均 PASS，无可执行P0/P1/P2。实际11条CLI按预期退出：交接build/validate、错误anchor拒绝、实际B1初始化/直接校验、未选job拒绝、80文件完整包（79 payload）构建、整包/交接包/B1 run真正移出仓库、异地当前交付代码验证、完整示例实际B1以及独立run副本claim。Worker仅含本篇protocol/payload/input与39个逐字节核对的可信脚本，无全局筛选/manifest/audit map或原准备目录路径；只领取任务，未调用模型。

保留首失败：availability-only RED不伪称执行了实质语义测试；供给路径限制、子进程关闭流后wait超时、实际B1 manifest临时替换关联错误均有独立RED/修复。初轮双37项各1个旧指南参数解析失败，修复后受影响2项双模式通过，最终全量覆盖全部。主端首轮worker文件名检查把可信evidence_audit.py误判为全局审计，所有11CLI本身通过；精确allowlist/39脚本字节复核纠正，原记录保留。未为抹去失败重写历史证据。

证据：work/research-scale-20261105/s2c-implementation-001/；root-final-matrix-v001.json、minimal-spec-review-001.md、minimal-quality-review-001.md、root-actual-pilot-001/summary.json、worker-isolation-v002.json。后续本地commit/guardedFF/当前R复验见root-final-local-record-v001.json，不在本段预造提交哈希。

S2c结束后按用户要求暂停原生goal；Q0–Q2、B/C、D/F保留规划但不自动继续，用户会在阶段结束后提供真实数据。真实科学准确率、研究者审核、人工参考、实验独立性仍未由本批证明；不是1000篇PDF或1000个B1任务验证。不push、发布、全局安装或删除原资料。
