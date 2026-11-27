# 第2项：报告/实验身份与原始单位批次

父53a71f8，分支codex/experiment-batch-linkage；在第1项完成并本地合并后建立。本项仅新增薄批次适配，不改变旧prepare/shared_control/analyze.R公式和模型。公开Git保留代码、指南、合成反例和验证记录，不提交私有来源。

## 功能与边界

experiment-registry@1显式记录报告、规范实验、两两独立/待定关系及来源物理证据；决定保留AI/human actor、日期、版本。物理引文匹配不认证科学独立性，不从新DOI/作者/文件名推断新实验。输入仅为已验证raw_units summary包，不接受旧raw_summaries描述包。

experiment-batch-spec@1明确选择报告/结局/对照/处理及规范arm/comparison。命名空间防止不同实验同名G001/source ID碰撞；mapping保留原局部ID、原实验标签、原始成员与来源。原生SHA+物理定位而非分析者表名/别名确定重复成员；同文件不同sheet可属于不同实验，但仍需正面设计证据和显式关系。相同实验/同物理比较不同报告别名只计一次，冲突/不清楚重叠拒绝；不按数值相等去重。

未选pending/excluded报告保留包与处置，不增加k；选中待定身份或独立性拒绝。当前严格匹配原结局、单位、计量基准、时间/深度/组件操作，不把这种字面一致当作第3项的科学兼容性证明。每实验明确共享对照，跨已支持独立实验的抽样V块为零。一个独立实验仅描述；多个独立实验可进入现有模型，少k风险保留，不新造任意V或跨时间依赖。

## 实际验证

- 20项新测试；配置/usr/local/bin/Rscript及既有项目R库，相关153项通过且无跳过。初版R缺库探测跳过的早期日志保留，实际启用后重新执行，不把skip当R验收。
- 原始单位不等n的合成两实验、四效应完整4×4 ROM/MD V独立核对。实际R的REML/FE均k=2、n_effects=4，REML为既有多层工作模型的独立研究df t推断，非KH/CR2；单实验重复报告情形保持k=1并仅描述。
- 明确子集、未选记录、重复报告/比较别名、源物理重复、冲突成员、单位/时间等不一致、独立关系缺失/待定、真实物理引用、同XLSX不同sheet、长ID、重hash后的mapping/dispositions/input/prepared篡改等反例覆盖。首失败与修复保留。
- 完整包136→138文件；包含module和按需guide。实际外移-S验证后原fixture路径移除；外层复制raw包、注册表/选择原件与重定位版、映射/处置、输入和原样prepared严格子包。validate从原件重放，不只检查文件hash。
- CI既有R job增加test_experiment_batch，延续临时项目库和原Python平台矩阵，没有全局安装或新服务。
- 独立SPEC001另外实际执行153项无skip及20边界检查；不同fresh QUALITY001已通过，另实际47项含R无skip及7项独立对抗/fullV检查；详见本机work/iteration-20261127/evidence/item2-quality-001.md。root另启用R跑新模块并重放封存合成包。

这些为合成工程/数值/原生出处与模型接口验证，不是未见论文准确率或真实两独立实验的主分析证据。新取得的真实鲜重/再分析材料会作为后续可比性/去重/行为验证材料，未与Lozano干重直接合并。对所有未覆盖的科学依赖、来源含义或完整性保持显式限制。

本机实际提交/本地fast-forward与保护检查由work/iteration-20261127/progress.json及evidence/item2-integration.json登记；不push，保留分支/工作树/原件首稿。
