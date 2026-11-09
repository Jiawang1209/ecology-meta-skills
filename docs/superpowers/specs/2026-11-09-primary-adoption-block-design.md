# 主分析采用与区组抽样方差设计

用户2026-11-09批准按上一轮分析建议执行。父7cb47d6；隔离codex/main-adoption-block；只本地提交，旧原件、首稿和664文件交付保护。保持三个skill和主表优先，不把作者回复作为前提。

## 选择与边界

采用“有依据的主分析判定 + 有限设计方差”的路线。只改变primary标签不足以解决区组方差；引入任意外部V/通用设计平台超出本轮需要。沿用v2输入和现有R，增加可选采用记录及同时间/土层、同一对照下的区组设计记录；无新字段的v1/v2结果字节兼容。

H06 C2016有每处理3个物理重复样地、随机放置、5点复合、Table3均值SE及n3相符的正面依据，未见single-N-area反证。可用明确的独立施氮样地解释进入主分析；不是原文认证全部独立性。原n3不改，2015整套替代2016，三个剂量仍一研究，无跨研究pool。

D05/H02实际原件均无法验证区组匹配。D05原始288SOC位置含281数值/7na，无PlotID/BlockID；生物量表I–IV不映射SOC。不得按行序或sampeid造配对。H02只有边际Mean/SD,n4；48plots并不提供逐块SOC。它们只能运行预设相关性敏感性，不能标真实区组协方差或自动primary。H02的W0缺可靠controlSD，W1/W2保留增温背景，N16/N8冲突不纠正。

## 最小输入扩展

v2 comparison可选`adoption`：role(primary/sensitivity/exclude)、basis、evidence、assumptions、risks、source_design、interpretation。有该字段时selected primary必须role=primary，exclude不选；n conditional原有敏感性约束保留。记录允许有来源支持的设计解释，不要求无一切未知或作者回复，不接受已知单一施氮区域/技术子样的“解释修复”。旧input不补造采用结论。

v2 scenario可选`sampling_designs`，每项精确study_id/time/depth及选中arm_ids、type、rationale、evidence：

- `assumed_block_correlation`含rho；等相关矩阵严格满足-1/(a-1)<rho<1，有限且非bool。仅sensitivity；所有臂同生物n，假设完整共同区组。Sii=SDi²/ni，Sij=rho*sqrt(Sii*Sjj)。rho0恢复原独立臂共享对照结果，不把0写成来源事实。
- `matched_blocks`含unit(本轮必须等于分析单位)与blocks[{id,values:{arm_id:value},evidence}]。至少2独立block、ID唯一、每block各臂各一plot均值，无缺失。各臂n=block数，mean和SD须与原输入完全相符至浮点容差，调用者应以有依据的raw-derived统计作为输入，不能与不一致的作者摘要硬拼。S=样本arm协方差/B。B2多效应可能秩亏，拒绝而不修补；可选择事先规定的单比较。独立block和跨臂匹配仍需源证据。

两种类型均由同一J计算V=J S J'；ROM的J行为+1/meanT,-1/meanC；MD为+1,-1。T-C及T-T相关同时进入单效应方差和跨效应协方差。保留原组mean/SD/SE/n，设计审计单列S/J/方法/rho/原始block成员，严禁把调整后误差冒充作者SD。跨研究为显式独立声明。

仅接受同study同time/depth的一个共同C；同一scenario每study设计一条、无多余/缺失arm或study、完整key关联。仍不支持重复时间联合分析、不等n不完整区组、任意矩阵/未知重叠。V正定/有限检查沿用，无jitter。

## Python/R和交付

新增一个stdlib helper `design_variance.py`，由shared_control按需调用；新增设计记录才产生design-audit.json及analysis.design_audit_file，旧bytes不变。R有设计审计时仍独立检查yi与metafor，但不错误要求设计vi等于独立臂escalc；以审计S/J的R矩阵乘法独立验证全V。使用原有rma.mv/GLS及独立研究计数，单研究不pool；报告role、设计与rho、全V适用边界。

相关性网格固定0/.25/.5/.75，仅用于展示假设影响，不是来源估计或有实证支持的rho范围，不按p选择。实际D05分SG/GG、H02分W1/W2独立替代情景，不成为新研究。H06有3个primary比较、仍1研究，仅个别效应和主分析数据表。

新Excel保持SOC主表/复核/分析三页，以原值和采用/方差类型为前列，未知和原文冲突保留。显示相对上轮新增主分析资格3，但新增作者均值0；D05/H02真实区组协方差仍未恢复。源N、分析N、source-design和analysis-interpretation分开。给定采用input的复现不冒充重新AI读文。
