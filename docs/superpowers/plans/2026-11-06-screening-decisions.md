# S2b：显式报告与筛选记录（范围简化版）

2026-11-06：用户要求完成 S2c 后暂停，以真实数据决定后续开发。此版取代先前未实现的复杂裁决图/共享消费者提案；旧稿、HOLD、算式与审查保存在 work/research-scale-20261105/s2b-implementation-001，不改写为通过。实际父版本 b2a261f，现有 S2a 两模块不修改。新模块/新测试加六份文档，共八路径；465个既有非文档文件冻结。

## 设计与接口

仅新增 screening_decisions.py（标准库，脚本同目录导入已验收 screening_registry）。公开 build_screening(input_definition, out)、validate(directory, expected_sha256=None)。CLI build --input FILE --out NEWDIR；validate DIR [--expected-sha256 SHA]。错误退出2、空stdout、有界诊断；成功规范JSON。目录独占创建；只清理本次创建的文件，原件/已有目录不修改。没有模型调用/网络/人工认证/自动科学决定。

输入 schema_version=screening-input/1，严格键：registry, parent, protocol, reports, decisions, views。registry={directory,receipt_sha256}，相对于输入文件；parent=null|{receipt_sha256,reason}只是供给的历史说明，不证明祖先/新鲜性。每次为完整checkpoint；修正另建新包，旧包保留，不做事件图或隐含最后写入覆盖。

protocol={protocol_id,version,criteria,approval_status}。version正整数；approval_status=not_supplied|supplied_declared，后者只是供给声明不是认证。criterion={criterion_id,stage,description,priority}，stage=title_abstract|fulltext，priority同阶段唯一正整数。

report={report_id,members,local_sources,reason}；members为S2a精确ref对象列表；local_sources为{source_id,sha256,bytes}供给引用（不读该文件），零members必须有local_sources。无模糊匹配、无study身份推断。report_id唯一；成员不可重复。跨报告成员重叠不删源，所有受影响report标记membership_conflicted并排除筛选分母；未归属occurrence保留。local_only与search_derived分别统计，不能相加冒充检索总数。供给本地来源引用不能冒充已获取全文。

decision={decision_id,report_id,stage,actor_id,layer,origin,outcome,criterion_ids,pending_reason,reason,evidence}。layer=ai_draft|human_supplied；origin=synthetic|actual_supplied；outcome=include|exclude|pending。evidence列表元素={source_id,locator,read_scope}，read_scope=metadata|title_abstract|fulltext|not_read；均为供给声明，不自动证明阅读。source_id是本report的local_source_id或member occurrence_id；若同名无法辨认要求使用本地唯一source_id，不推断来源。决定id唯一，重复同一actor/层/origin/报告/阶段形成冲突（即使值相等），不按时间覆盖。未知ref/报告/criterion拒绝。

include/exclude需非空evidence及已读scope；题摘可title_abstract或fulltext，全文必须fulltext。exclude需本阶段criterion非空，pending_reason=null；include无criterion且pending_reason=null；pending无criterion，pending_reason=uncertain|missing_fulltext|paywall|unread|parse_failed|missing_material|reassessment_required。缺全文/访问/解析失败保留pending，不能当排除理由。reason必填。不声称这些规则证实科学理由。

view={view_id,layer,origin,actor_ids}，actor_ids非空唯一，明确要求各actor一致；AI/人工和synthetic/actual分别计数，不互相顶替。标题分母为resolved reports；全文分母仅标题include，本版没有隐含bypass。全文事件如前阶段未include则保留但不适用。每origin和stage生成有ID的denominator与include/exclude/pending/unassessed/conflicted五个互斥完备集合；没有决定unassessed，缺部分actor或有pending则pending，有include/exclude分歧或重复actor记录则conflicted。多个一致exclude原因按protocol最小priority选唯一primary；其余证据保留。只对exclude分桶，分桶互斥且覆盖所有exclude。取数所需missing_fulltext等作为pending注解，不作为第六结果。报告数不等于独立研究数。

## 输出、来源与边界

精确输出 input.json（registry目录规范为registry/）、reports.json、decisions.json、counts.json、receipt.json、registry/完整原始S2a闭包。规范JSON（sorted keys、UTF8、无NaN、无重复键），外部SHA锚定receipt；receipt pins所有其他文件。validate调用公开S2a validate后重算本模块全部派生内容及receipt，拒绝额外/缺失/变造文件。保存S2a全部raw/protocol/counts，不改变旧字节；来源目录入口及每文件拒绝symlink/非regular、路径逃逸；读取前后身份/哈希检查。复制后再公开验证、发布前重核源，receipt最后写入。使用封闭清单，不盲目递归不可信树。

资源按阶段明确：S2a公开validator保留自身限额/超时，本模块输入最多16MiB、深度32、节点1000000、字符串最多1MiB，report10000、decision100000、成员/证据边各100000、views100、report×view×2最多1000000、文件10000、清单路径最多4096字节/16个分量、来源闭包/派生产物分别256MiB。不宣称所有阶段共用1GiB/64Gi ledger，不修改S2a消费者。限额前置检查、有限读写、不得执行包内代码。validate派生输入规范registry路径；build拒绝输出与输入/registry重叠。

## 实施与验证

1. 手写小输入期望：显式归属/重叠/未归属/local-only、五结果集合、AI/人工与origin分离、题摘→全文、唯一排除桶。先测试RED，保留日志，再最小实现。
2. 检查严格形状/类型/bool/空值/重复JSON、资源上界、来源tamper/重锚语义tamper、目录重叠/额外文件/symlink/读写失败/源不变、确定性与新checkpoint保留旧包。
3. 新测试及受影响现有S2a/search回归normal与-S；不重复无关全量，S2c再做全量。主端独立实际CLI小样本和1000合成书目/显式报告容量试跑，真实移动后离线验证；不宣称1000PDF或科学准确率。
4. 冻结源码后独立SPEC，再不同fresh QUALITY；问题修复复测；同步README/GOAL/验证/日志；本地commit、guarded FF、当前R复验。不push/release/install/删原件。
5. S2c：显式选定报告/本地来源与已准备B1输入绑定、可移动完整包和操作示例；单独计划/测试/审查/commit。完成后原生goal暂停，等待用户真实数据。后续Q/B/C/D/F暂缓。

实施检查点：v003的16项新测试normal/-S通过；SPEC001的验证输入上限缺陷已补RED并修复，最终复核/QUALITY/旧回归/源码CLI待完成。

## S2b 工程验收（2026-11-06）

v003新16项、既有S2a66项、search_records/search_skill36项，normal/-S各118项全部通过，无失败/错误/跳过。主端核对6份终态日志、冻结源码和465旧文件。最终源码实际5CLI通过；36项独立手算比较、整包外移、错误anchor拒绝及1000显式合成报告通过，build28.362s/validate14.848s。0PDF/0Qjobs，不代表科研准确率。

独立SPEC002和不同fresh QUALITY001通过，无可执行P0/P1/P2；保留SPEC001的输入上限缺陷、RED和修复记录。证据位于work/research-scale-20261105/s2b-implementation-001/。后续本地提交、guardedFF和当前R复验由root-final-local-record-v001.json记录，不在此预造Git结果。

S2a代码不改。当前为仓库CLI；接下来S2c接现有B1并纳入完整包，然后按用户要求暂停。Q/B/C/D/F暂缓，真实材料随后提供。
