# 真实试跑后的提取与复核改进验收

本轮依据2026-11-06两篇用户供给论文的实际使用问题改进。固定原始输入和首稿只读保留，新结果另存；历史Excel不是独立金标准。效应量计算和统计综合不属于本轮范围。

## 基线与执行记录

- 基线提交：`d87df3a8774b320a9bcab0437c3253c85bf74324`；规划提交：`35b46f4`。
- 独立工作树：`work/real-paper-improvements-20261106/worktree`，分支`codex/real-paper-usability`。
- 原全量baseline涉及大量历史重放，主控主动中断；保留`baseline-tests.log`和中断状态，**不声称全量基线通过**。
- 改为先完成直接相关原版基线：local_library、library_mapping、evidence_audit、attachment_readers、extraction、v11，共133项，8.992秒通过。最终全量普通/无site模式另行记录。
- 修改前完整冻结原runtime52、collection39、predictions40个pins及53个Git blobs；旧字节只作数据验证，不执行保存的Python。兼容注册保留旧authority，新增有限28配对、1 creator。

## R1：材料杂项与候选清点

新增独立派生`research_pipeline.library_triage`，复用原清点严格验证。保留全部记录、hash状态和原配对状态；有限系统名称或AppleDouble magic给出提示，名称/内容冲突、未知和unsupported保留复核。隐藏文件不一概排除，候选分母不是论文数或已确认科学材料数。

输出`triage.json`和`review.md`，不能写入旧inventory或显式原材料root，拒绝覆盖。metadata-only不声称原文件已核验；带source-root时沿用原有有界来源校验。

首轮普通/无site各90项（43清点、33配对、14triage）通过。独立SPEC随后发现BMP/WebP派生unsupported计数漏项：旧inventory的issues不包含新派生分类范围。保留原报告，先增加实际scan反例，再只修派生聚合，不更改旧清点schema或issues；修复后的测试与审查结果待本记录后续补齐。

修复后普通/无site各91项通过（43清点、33配对、15triage）；独立SPEC复测91项通过并确认旧四模块无差异，独立QUALITY普通/无site各15项通过，均PASS。主控另跑91项无site通过。RED/GREEN、初次测试harness异常及修正均保留于工作树`work/r1-triage/`；源和旧清点/配对包字节及mtime保留测试已覆盖。R1可本地提交；兼容注册及DOCX变更随R2另行交付。

## R2：DOCX引文审计衔接

复用既有`attachment_readers.read_docx`物理段落和单元格；新增严格结构ref、有限完整legacy定位语法，审计按结构位置分组。返回实际XML位置与partial/notes范围，不将Word结构当渲染页，不跨格拼接，不升级统计身份或人审状态。

19项新测试先出现54个预期断言失败；最终相关普通和无site各78项通过（约10秒），另有18项兼容普通和无site均通过。七类反例包括错误单元格、越界、跨格、缺定位、Word页码和notes只读范围，均保留未通过状态。普通PDF/TXT原报告行为有回归检查。

并行R3模块临时进入skill目录而未完成发布allowlist时，包测试出现2项失败；完整保留日志，不将其改写为通过。R2独立提交前移出未提交R3模块，主控重跑10项完整包测试全部通过。独立SPEC普通84项通过、无site70通过/14可选Pillow跳过；独立QUALITY普通/无site各42项通过并补充header/读取失败反例，均PASS。当前R2指令13项/完整runtime52项与实际闭包一致。

主控用修改后的可信CLI重新验证原两篇pilot的physical-run与physical-collection，均`validated=true`，旧包识别为`legacy-pilot-pre-runtime/collection`，未执行保存的旧Python。所有旧status与科学pending状态保留。R0兼容和R2可共同本地提交；R1提交为`150db3f`。最终R3发布验收继续覆盖新增文件后的完整包。

## R3：简明复核交付与渐进加载

新增`review_summary.py`，对已有V1做来源hash校验后生成`review.md`、`review.csv`和`summary.json`，显式图配置通过现有converter复验后另列为unlinked估读。原值/统计身份/三层n不换算，覆盖空槽不算成功数值；原始验证警告、记录ID与证据定位保留，不产生accepted或human_reviewed。

独立SPEC先发现raw central与mean共存时身份问题漏列，以及n超采样警告被缩成数量；分别用失败测试复现后修复。独立QUALITY随后发现既有CI边界/level与q1/q3未投影、预览误显示未知；新增反例RED后恢复全部原统计字段。最终SPEC、QUALITY均PASS。11项摘要测试普通全通过，无site9通过/2可选Pillow跳过；主控11项完整包复测通过。全部初始失败和修正留存，不删除旧证据。

新完整包显式加入4个local inventory/triage依赖、新摘要和指南，总86个payload文件（含PORTABLE/manifest）；配对模块仍仓库专用。迁移测试从无关cwd用绝对脚本执行DOCX审计/摘要，无site、无Git/PYTHONPATH；模块清点/triage从移动包根执行。不递归加入其他仓库文件或真实数据。

入口从原15,381字节按任务路由精简，保留关键科学约束和高级合同链接，单篇可直接V1/V2，多篇/显式队列仍走完整batch。当前指令闭包14项、runtime54项，旧131 pins和有限配对不变。skill-creator结构校验通过。

另有fresh-context代理只见一份新合成正文/DOCX/系统元数据，完成实际提取、严格审计、导出和摘要，8次原生命令退出0，19组/79引用全部exact_match；源文件未变，21产物封存。主控核对其2组mean/SE/三层n与合成输入一致，未将系统元数据登记为科学来源。此使用测试暴露Markdown缺数值预览，现已增加前12条原统计角色与独立图估读预览，详细状态/全精度仍在CSV/JSON，原封存输出保留。合成使用测试不是新的真实论文科学准确率评测。

## R4：待完成的固定真实回归与最终全量

两篇原材料/封存首稿的新版核验与交付回归、普通/无site全量及最终本地集成尚未验收。数字记录数、覆盖槽位、图像估读和未知统计身份分开；工程命令退出0、AI引文匹配或历史表接近度均不代表人工科学批准。
