# V2.1：线性均值/误差线图数字化

## 适用范围与阅读责任

首版支持纵向、轴对齐、清晰线性数值轴上的均值/误差线图与分类柱状图。图像阅读者（agent或研究者）
负责识别图号、面板、分组、图例、指标和坐标含义，选择像素；程序负责校验和坐标换算，尚无全自动识别。
原始数值表已经提供时优先使用它。不能从显著性字母、叙述的“增加”或相邻组形态补点。
对数/断轴、旋转/倾斜坐标、不可见/重叠端点、曲线批量恢复和扫描OCR不属于本模式。

图像工具依赖Pillow（本次验证10.4）；PDF渲染可选Poppler pdftoppm。命令不自动安装包，V1工具仍可独立使用。

## 先核实中心统计量，再核实误差身份

mean_pixel和mean_estimate专指均值，不是任意柱高、箱线中线或未定义中心位置的通用名称。
使用前在图注或适用范围明确的方法说明中找到均值身份依据，在source-only语义记录中保留物理页/位置及真实短引文。
柱形外观、显著性字母或“这是图形中心高度”不能独立证明作者报告的是均值。表格脚注的mean±SD及
“下同”等范围不清的措辞，不能自动扩展到其他图；先明确其适用范围。

中心身份与误差身份独立：作者明确均值但没定义误差时，均值可以估读，error.type仍unknown。
反之，不能借error.type=unknown来把身份未知的中心高度放进mean_pixel，再仅在handoff说明它其实不确定。
JSON、结果CSV和简明review中的“均值估计”标签也必须成立。

中心身份无法确认时，当前均值模式保留缺口：不填写该中心的mean_pixel，说明unknown central-statistic identity，
或仅登记该图未能数字化及原图位置/阅读记录。不要输出有数值的mean_estimate，也不把图像高度写成V1作者reported原数。
这不新增未知中心统计量或箱线图恢复模式；以后取得明确定义/原始数据时另建有来源依据的新版本。

## 1. 准备原图与面板

```bash
python3 <skill-dir>/scripts/digitize.py prepare paper.pdf --page 6 --dpi 200 --out work/figure/prepared
# 查看page.png，必要时用相同源文件另建一次带裁切的准备目录：
python3 <skill-dir>/scripts/digitize.py prepare paper.pdf --page 6 --dpi 200 \
  --crop 100 700 1400 1500 --out work/figure/panel-prepared
```

以上crop只是命令格式示例，不能直接当成任何真实论文的面板范围。先实际查看page.png的尺寸和目标。
PNG/JPEG等图像可直接作为输入，此时不填--page。PDF page从1开始，指物理页序。

输出page.png（完整渲染页）、panel.png（裁切图）和digitization.json；源文件只读，保存SHA-256。
crop为原页面像素的[left, top, right, bottom]，左上包含、右下不包含；不缩放裁切图。
随后所有取点都相对于panel.png，原点左上，x向右、y向下；不能把page.png坐标直接写进裁切面板。

## 2. 填写digitization.json

prepare生成的source/page_image/panel_image元数据不手工改写。只填写目标、校准、误差身份、点位和review。
新prepare使用digitization_version="1.1"，它是图像侧记录格式，不是V1提取JSON的schema_version。
旧1.0仍可读取，但缺少逐侧判断时输出unassessed警告；不能用降级版本绕过端点检查再声称通过新版验收。

```json
{
  "target": {"figure_id": "Figure 2", "panel_id": "C", "outcome": "Bacterial Shannon diversity", "unit": null},
  "y_axis": {
    "scale": "linear", "orientation": "vertical",
    "anchors": [{"pixel": [60, 640], "value": 5.0}, {"pixel": [60, 40], "value": 6.5}],
    "check_ticks": [{"pixel": [60, 240], "value": 6.0}], "check_tolerance_pixels": 2
  },
  "error": {"type": "unknown", "confidence_level": null, "confidence_level_unit": "percent",
            "evidence": [], "note": "待核实图注"},
  "pixel_uncertainty": 2,
  "points": [{"group_id": "CT", "group_label": "Control", "observation_id": "O_CT",
              "mean_pixel": [190, 200], "lower_pixel": null, "upper_pixel": [190, 176],
              "missing_reason": "下端点不可见，不重建",
              "endpoint_assessment": {
                "lower": {"status": "obscured", "basis": null, "note": "柱体遮住下误差帽"},
                "upper": {"status": "visible", "basis": "cap", "note": "可见完整横帽及连接竖线"}
              }}]
}
```

这只是格式说明，坐标不对应真实论文。必须根据实际面板阅读填写。

- anchors恰好两个可见刻度，tick位置要在同一纵轴上（x差不超过3像素）；刻度y和值均需不同。
  支持非零起点和向下增大的线性轴，不能默认柱底等于0。尽量选间距较大的清晰刻度。
- check_ticks可保存第三个或更多独立刻度；不一致超过check_tolerance_pixels就拒绝换算。
  没有核对刻度时，两点可以确定一条直线，但程序无法证明读者正确判断了线性轴。
- 每组保留原处理代码group_id和可读group_label；可填observation_id关联V1记录。单面板记录内group_id唯一。
- mean_pixel为均值位置；lower_pixel/upper_pixel按数值较低/较高命名，不按屏幕上下命名。
  图轴反向时尤其注意。垂直误差端点应与均值x对齐（3像素容差）。
- 不清楚的点填null，missing_reason解释缺口。均值缺失仍可保留可见端点，但不能计算侧误差；
  只有一侧可见时只输出该侧长度，不对称时保留两侧，不镜像、不平均。
- 每侧endpoint_assessment必填status、basis、note，按数值lower/upper对应：
  visible须有坐标及basis=cap或uncapped_endpoint；obscured/uncertain须坐标和basis均null并说明原因。
  error.type=none时两侧用not_applicable及null坐标/basis，其余误差类型不能用not_applicable。
  判断记录不是程序视觉认证，不能仅为了通过校验宣称visible。
- error.type为SD/SE/CI/unknown/none。SD、SE、CI至少一条原图注/方法的locator和短quote，PDF可加page。
  全部evidence均指本记录source文件；相关引文的科学解释仍需读取者核查。
  未定义的误差身份保留unknown。
- CI的confidence_level以百分数填写：90% CI写90，confidence_level_unit写percent，不能写0.9或自动乘100。
  非空水平在1.1中须有明确该百分数CI水平的error.evidence原文，如“90% confidence intervals”或“CI (90%)”。
  程序识别常见英文及中文百分数CI表达并交叉核对；多个矛盾水平或无法识别的表述应核实对应引文，
  暂无法确认则填null并说明，不编造引文来过校验，也不默认95。明确的0.9% CI可以写0.9，
  但必须显式percent且原文确实支持0.9%；旧记录中没有单位的0到1值会拒绝，绝不静默转换。
- pixel_uncertainty为读者声明的取点像素容差；它不是抽样不确定度。选择像素、图像分辨率、遮挡和线宽均影响估计。
  prepare默认1像素只作初值，应根据实际图像调整。

### 遮挡与真正无帽误差条

先在未标注原图检查端点，再看叠加图。核对竖线是否连续到真实终点、横帽是否完整、附近是否有字母/白底遮盖/柱体。
字母下方突然终止的残余线段不是可靠端点；即使它与均值对齐、数值合理，仍需保留该侧null并标obscured或uncertain。
不要用字母位置、对称性、邻组误差或放大插值重建隐藏端点。可见均值和另一侧继续保存。

没有横帽也可能是作者实际绘图样式。若远离遮挡、终点清晰，且同图其他未遮挡误差条或原文能支持这种样式，
可用basis=uncapped_endpoint，另填style_evidence（例如“同面板三个无遮挡组也均无横帽，竖线端点清晰”）。
没有样式依据时标uncertain；不能把“看得到竖线末端”本身当作样式依据。

## 3. 换算与复核

```bash
python3 <skill-dir>/scripts/digitize.py convert work/figure/panel-prepared/digitization.json \
  --out work/figure/result
```

输出：

- digitization.json：保留校准、取点及可解析来源路径的快照；results.json含来源性质、换算结果和限制。
- data.csv：逐组mean_estimate、lower_endpoint_estimate、upper_endpoint_estimate及两侧error_estimate。
  每行明确value_origin=digitized_estimate；error_type是经证据确认的类型或unknown，另保留各侧status/basis/note。
  results.json及review.md明确CI水平与percent单位，不把CI水平和像素取点容差混淆。
- panel.png：未标注面板副本；overlay.png：均值M、下端L、上端U、校准A和核对刻度T。
  叠加图右侧增加图例，该新增区域不是取点坐标的一部分。
- review.md：未定单位、缺失点、校准外推、误差身份和复核限制。

程序核对源文件/图像哈希、尺寸和裁切对应关系，拒绝非法坐标/不一致刻度/端点次序以及已有输出目录。
复核overlay确认刻度、分组、均值位置与误差端点，特别避免把显著性字母顶端当作误差线。

每点取点容差值界为abs(斜率)×pixel_uncertainty，差值的最坏界为其两倍，假定校准刻度固定。
它不包含校准点读取误差、图形失真或全部数字化误差，更不是统计置信区间。
两侧误差长度与统计身份分开保存；不自动生成单个sd_estimate/se_estimate或从CI换算SE。

结果不改写V1的reported值，也不改变V1中未知的实际分析n。共享对照、实验单位和统计独立性仍需原文编码。
review.status只允许unreviewed/source_checked/human_reviewed；agent实际检查可写source_checked并注明agent身份，
不能发明agent_reviewed，也不能将convert成功写成human_reviewed。命令默认不完成研究者人审。
原始源文件和prepared中的全页图被引用而非重新打包，移动结果前应保留并核查相应文件。
