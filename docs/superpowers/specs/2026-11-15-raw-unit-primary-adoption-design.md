# 原始实验单位到主分析效应：最小设计

用户已批准本轮开发：Lozano 2021 的147条原始描述，补充实验单位、n采用和共享对照方差；分批测试、本地提交、README更新。作者回复不是前提，测试论文不是默认规则。

保留三个现有skill、旧raw-summary输出、原分析v1/v2及ROM/MD公式。新增薄的 `research_pipeline.raw_units` 和一份指南，复用DOCX读取器及Decimal统计，形成原件→物理成员→统计→v2的可搬移重放包。不建立第四个skill或任意V/跨结局模型。本轮适配限于完整、直接、无合并的DOCX记录表，既有XLSX路线不变。

`raw-unit-recipe@1` 显式提供sources(id/path/SHA)、单一实验/context、物理表及完整记录范围、组列/头/逐行绑定、组件列/头/单位、完整成员名单、组和结局、来源独立性采用解释。输入只提供选择和解释，不填期望均值/SD。精确键、有限大小和数值规则写入模块与指南。没有论文、单位名、指标、组数、剂量或n白名单。

成员身份为source SHA+物理表/行；分析者定位ID不伪装作者ID。范围完整覆盖，同一行各组件属于同一成员，组字段逐行匹配，header/grid一致，原token保存。拒绝重复物理成员/同SHA来源别名、漏行、错组、合并/不完整结构、非有限/混合数字文本及跨行合成。不用数值相等去重。ID或行数不能代替独立性来源证据。

各组分列：source_reported_design_n（可null）、observed_member_count、analysis_adopted_n、author_model_analysed_n（未知null）。独立生物单位、完整记录及相同统计层级有原文依据时，方可采用完整成员数；设计n不符最小版本拒绝，不能静默删失。采用需设计/计数单位/独立性解释、正面证据、假设风险和AI/analyst/human角色。已知技术重复/无效复制、未知独立性不能改名进入主分析；本适配不把假定数值n导出reported。

结局仅单组件或同单位同量纲组件和，逐成员相加后算均值及n−1样本SD，不能相加SD/跨表按行zip。不同结局分别分析，不自动换单位。来源均值/SD若有仍与派生统计分列。

外层manifest保留原件、recipe、成员/统计、分析输入和原样prepared子包，validate从原件重算统计/输入，再调用旧prepared验证，不只验hash。派生CSV篡改后重hash应失败。完整恶意重写全部原件/pins超出本地一致性认证能力。

一个实验、互斥处理成员、一个规范共享对照。每结局/measure分别导出v2，不复制对照为独立研究，不从行序猜区组。`n.status=reported` 表示来源已支持且完整的生物n；report_n保存原文设计n/null，biological_n为核验成员数，adopted_n=null；basis/source_class/transformations/adoption明确原始单位派生，作者模型实际n仍未知。旧conditional数值n仅sensitivity规则不改。

沿用ROM：yi=ln(mt/mc)，vi=st²/(nt mt²)+sc²/(nc mc²)，共享对照非对角=sc²/(nc mc²)；MD：yi=mt−mc，vi=st²/nt+sc²/nc，非对角=sc²/nc。保留大样本uncorrected近似、SPD检查，不修补V或拆对照n。多层模型不能修补错误V。

本次独立原件审查得350成员/49组，48处理各7盆、14盆共用对照，shoot/root完整、同株同行，total逐盆相加。对照原始0.4剂量字段保留；按正文无塑料语义注明分析对照，不改原token。行→盆/同株配对为有原文依据的AI解释，无作者pot ID；分配算法/盲法/根回收损失未知。

效应计算前固定三结局分开、全部实际处理剂量，ROM主资格，MD尺度敏感性，不按结果筛选。预期147描述数值不变，新增144 ROM及144 MD比较和各自完整V，实际数以运行验收为准。一个实验只提供描述性效应与V，无跨研究pooled估计；这是既有原件验证，不宣称未见测试/人工金标准。

优先交付可读Excel主表（指标、单位、组、时间、均值/SD、四种n、来源/风险），然后效应、fullV和R复核。AI复核不等于人工确认。合成反例/TDD、独立SPEC→不同fresh QUALITY、源147统计复算、实际R metafor、外移重放、历史字节保护分别验收。
