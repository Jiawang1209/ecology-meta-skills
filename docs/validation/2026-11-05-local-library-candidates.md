# L2a 直接本地候选、复核和版本化导出：最终工程验收

批次始于2026-11-05，修正后的最终验收于2026-11-06完成。前驱为实际B2提交`6fcef0c06a9081c0c370d93732dfd3cc3924598e`。本批接通直接PDF/TXT/DOCX的`local-file-readings/1`候选，沿用原复核/导出和finalize接口；不伪造下载registry，不引入新upstream审计契约或research_pipeline运行依赖。L2b ZIP/表格/XML typed与跨claim修正/再接入仍待开发，完整L2及原生goal未完成。

## 新行为和信任边界

每个来源保留完整逻辑path/SHA/bytes/role/version及出现身份；相同字节的不同路径/角色不合并。一个显式article、既有冻结target/linkage及完整main-owned claim/runtime确定归属。主端在源解析前验证新候选内raw的实际claim/runtime；叶验证器明确不重新验证原本地库mapping。沿用既有main admission审计，旧格式不变。

新本地数值只接收单片段、完整原文词面和严格物理定位。mean/SD/SE保留角色证据，analysed_n/n必须由原文支持的分析/最终纳入计数条款及同一token/unit/scope证明；设计、采样、裸n和邻近其他数字不能替代。单位/范围字面大小写和条款分隔符严格核对。无SD/SE换算、单位转换、行数当n或效应量计算。

候选首稿先封存，再保留独立source-first AI记录和后续assisted决定。字段与显式mapping均接受后才进入新provisional版本；AI不变成人工。article不被重标attachment，实际来源文件、SHA、role、PDF物理page/ref及DOCX/TXT原定位进入导出。一个reviewed根完整保留candidate/raw/protocol/source/decisions；不删除首稿来满足output闭包。本地review1.1 correction在本批明确拒绝，旧correction路径继续兼容。PDF身份/清理critical异常保留阻断类别，不误写普通拒绝或推进head。

## 最终实测

| 门槛 | 修正后v002证据 |
|---|---|
| 冻结 | 116份完整输入、50运行资源、13指令pins；97份其余前驱完整输入与Git字节相同 |
| 普通全量 | 828项，666.093s，0skip，exit0 |
| 无site全量 | 828项，602.431s，46项可选Pillow skip，exit0 |
| 前驱兼容 | 完整旧1043/130/8保留，追加真实前驱119 pin/24精确组合/1creator，成为1162/154/9；matcher函数不变 |
| 历史重放 | 43条路线、44验证child；复用真实此前owned-copy/true-move，不把重放说成重新移动；所有源图/receipt不变 |
| 真实本地目标 | SOIL-10-779-2024正文+附件两份真实PDF，无合成包装/新下载；1候选、2已应用数值字段、1provisional观察 |
| 独立读取 | 首稿封存后fresh无继承上下文AI读取，独立渲染物理5页TableS1，核对2021 N+PK/SOC列；和assisted决定分开 |
| 数值与限制 | mean21.08、SD1.82 g kg-1；精确Decimal及物理5页14行/局部图例保留，analysed_n/n未知；eligibility/独立性/人工H待定 |
| 迁根 | raw4/candidate5/run176/B3218/JSON36/CSV37，6个当前CLI/2验证child；另source-first9文件随同复制/真移动且全字节相同 |
| 完整发布包 | 55文件/54payload，新增local_candidates；同六类数据移根后6CLI/2child通过，W/新旧原件/输入/producer/network屏蔽 |
| 合计 | 55有效guarded CLI/48验证child；native PDF进程另计；原16完整图/61外置receipt不变 |
| 最终SPEC002 | PASS，9661B，SHA00e396a36e486ed91086203e612bae72ccdea125ad1299415fafe4a9f1ca4230 |
| 最终QUALITY002 | PASS，9317B，SHA6ce943f4206c2f2df2f42bf611637fc2d0e2bd55676f76eb97bcdb5e98533a6c |

两组全量使用各自TMPDIR并行运行，不是性能比较或千篇吞吐验证。job_status=succeeded表示本次显式请求的工程artifact/物理读取流程完成；scientific_status仍pending_human，analysis_ready=false。root已接触旧scout，独立AI读取按新任务排除draft/scout/history，但不构成人工数值金标准、无先验暴露证明或科学准确率。精确模型版本未由工具提供，记录unknown。两轮是同一来源/目标的工程重试，不增加独立实验数。

原真实十篇仍保持9partial/1needs_input、815 AI notes、0typed/0canonical；本批单独新增的有界真实目标不回改其历史结果。B2的1118.60词面note也原样保持unknown/0typed。

## 首失败与修正

修改前封存98Git来源、同TXT B1run108/B3149及prediction147/evaluation187、18旧candidate1.0/1.1/review1.0/correction1.1/JSON/CSV根。外置receipt及版本链独立核验后才GO。前三次控制器平台探针/TMPDIR问题仅修外置harness，所有来源和失败保留，producer原路径移走后不执行保存代码。

初始实现的独立预检发现非法Unicode可通过候选校验却在导出失败，收紧了仅新本地schema的canonical/UTF8入口。随后修复本地样本量tier误用、unit/scope大小写、review bool/int别名及计数分隔符；旧1.1和物理readers保持原行为。

第一冻结轮825双模式、真实试跑及SPEC001通过后，fresh QUALITY001发现Q1：连续注释12.50abc可被截成12.50并进入review/export。QUALITY001 FAIL及完整公共API重现保留。只改local_candidates.py和test_local_candidates.py的原物理端点检查及回归；完整12.50abc仍按既有TOKEN语法解码12.50，截掉字母则拒绝。%属于单位上下文，保留原文/单位，不做百分数和比例换算。69受影响normal/-S检查、独立17例Q1复查及SPEC002自建14例通过，再以新冻结重跑828全量和整个真实/迁根/发布包链。未添加dirty中间运行时alias；v001首稿、源图、报告、FAIL与第一轮产物保持惰性原样，不作为最终代码验收的替代。

真实harness还保留了exclusive-write写入已有空模板、事件UTC时间戳未用Z被产品正确拒绝的记录。原raw/空模板/坏事件/init均未删除，续接原claim时使用新候选包或合法新事件；未放宽产品schema。第二轮真实试跑使用新run、重新封存首稿、fresh source-first读取，原资料SHA/bytes/mtime不变。

## 记录和交付

证据根：`work/research-scale-20261105/l2a-implementation-001/`。最终来源为`root-source-freeze-v002.json`、`root-final-matrix-v002.json`、`actual-pilot-002/`、`actual-move-002/`、`legacy-replay-002/`、`bundle-actual-002/`、SPEC002/QUALITY002；第一轮和所有失败另存，不覆盖。guard为instrumentation，不是OS sandbox；未运行远程CI或跨平台实验。

双审允许root仅更新六份共享状态文档，116输入和13指令仍完全冻结；按25文件allowlist执行本地提交并核对Git树，再受控快进主工作区。实际Git动作由外置`commit-receipt-v001.json`和`main-integration-v001.json`证明，不为提交编号再造状态提交；不push/Release/全局安装。

L2a工程出口已满足，本地交付以Git收据为准。继续L2b和S1b/S2/Q0–Q2/B/C/D/F等完整目标；1000合成调度及有界多论文host流水线尚未验收。H研究者方案、人工参考/裁决及实验独立性继续external pending。
