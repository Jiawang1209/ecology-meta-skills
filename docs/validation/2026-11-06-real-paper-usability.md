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

入口从原15,381字节精简为9,020字节（减少41.36%），按任务路由，保留关键科学约束和高级合同链接，单篇可直接V1/V2，多篇/显式队列仍走完整batch。当前指令闭包14项、runtime54项，旧131 pins和有限配对不变。skill-creator结构校验通过。

另有fresh-context代理只见一份新合成正文/DOCX/系统元数据，完成实际提取、严格审计、导出和摘要，8次原生命令退出0，19组/79引用全部exact_match；源文件未变，21产物封存。主控核对其2组mean/SE/三层n与合成输入一致，未将系统元数据登记为科学来源。此使用测试暴露Markdown缺数值预览，现已增加前12条原统计角色与独立图估读预览，详细状态/全精度仍在CSV/JSON，原封存输出保留。合成使用测试不是新的真实论文科学准确率评测。

## R4：固定真实材料回归

代码提交`086b1a5`后的新输出保存在ignored `work/real-paper-pilot-20261106/runs/usability-003/`，旧actual-001不覆盖。使用封存的已有V1/V2及原科学材料重跑核验/摘要，**没有重新AI取数，不是新盲测或独立人工数值金标准**。

| 项目 | Du 2014 | Chen 2019 |
| --- | --- | --- |
| 清点/系统提示/候选 | 6 / 1 / 5 | 3 / 1 / 2 |
| V1覆盖槽位 | 28 | 112 |
| 明确作者均值 | 4 | 18 |
| 未映射为mean/median的中心数字 | 0 | 24，身份仍待确认 |
| 独立图估读均值 | 16，未自动关联 | 0 |
| 旧引文审计 | 22匹配、30视觉待核验 | 58匹配、59不可读 |
| 新引文审计 | 完全保持旧结果 | 117精确匹配，其中59组DOCX、441次引用 |

59组DOCX均保留source_access=partial、reader_status=partial及notes等未读范围；匹配仅认证原引文在指定位置出现，不认证统计含义。Du的30组PDF字形问题继续待视觉复核，未通过扩大归一化规则强行消除告警。

12条实际CLI全部退出0，约7.26秒仅是已有数据的核验和展示重算，不包括首次7–8分钟AI提取，更不是千篇性能/成本。旧B1 run/collection继续由当前可信validator重放通过，完整86文件包再次构建。默认优先交付3–4个view文件而非整个工作目录；没有量化研究者审查耗时或token消耗。

7份科学原件、Excel快照和130个封存产物与初次运行hash一致。首次usability-002 preflight发现一个.DS_Store在两轮之间改变，保留检查失败及环境差异；usability-003记录当前metadata，运行前后全部snapshot一致。系统文件历史变化不算论文内容变化，也不抹去初次检查。

独立终审PASS：逐项核对140条观测在摘要投影范围内的值、状态、原因、n口径、证据定位、review与原稿一致，140条analysed_n仍为空。原稿open issues/pending protocol原样保留；例如Chen的`AUDIT_DOCX_SCOPE`是旧工具限制的历史issue，当前结果应查看003新audit，不代表新工具仍不可读。没有删除旧issue来宣称科学问题已解决。

## 最终全量与收口审计

相同生产代码提交`086b1a5`下，最终两种全量运行均已终止且退出0：

| 命令 | 实际结果 | 耗时 |
| --- | --- | --- |
| `python3 -B -m unittest discover -s tests -q` | 1070通过，0跳过 | 1197.179秒 |
| `python3 -B -S -m unittest discover -s tests -q` | 1070收集，1022通过、48可选Pillow跳过 | 1115.413秒 |

日志`final-normal.log`和`final-no-site.log`位于ignored父目录evidence。日志中的process_output_limit/cleanup_failed为有意故障注入的测试输出，实际孙进程清除和sentinel缺失均已断言，不能把这些字串误读为全量失败。两套测试都显示OK，不以专项结果替代全量。

独立终审未发现剩余代码/回归必修项；公开文档、开发计划和README收口后本地提交，对仍干净且位于基线的原checkout做`--ff-only`，保留工作树及证据，不push/安装/部署。最终HEAD、干净状态、原件/封存SHA和逐项要求证据在ignored完成审计收据中记录。

完成的是提取与核验工程体验：原统计类型、n和研究者门槛没有补造；没有效应量、统计综合、新OCR或千篇平台。数字记录数、覆盖槽位、图像估读和未知统计身份分开；工程命令退出0、AI引文匹配或历史表接近度均不代表人工科学批准。真实回归复用已知封存源稿，不能声称新版模型提取准确率或成本下降。
