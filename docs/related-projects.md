# GitHub 调研与选型记录

调研日期：2026-11-02。检查范围为仓库说明、相关 SKILL.md 及部分脚本；
未运行这些第三方项目，也未验证其宣传的准确率或发表质量。
本项目首版代码和说明为自行编写，没有复制这些项目的实现或许可证文本。

| 项目 | 可借鉴点 | 本项目的选择 |
|---|---|---|
| [K-Dense literature-review](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/literature-review/SKILL.md) | 检索与筛选记录、证据限制 | V1 先支持已提供材料，不声称检索穷尽 |
| [K-Dense paper-lookup](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/paper-lookup/SKILL.md) | 论文标识、开放全文与数据记录定位 | 后续作为数据发现参考；V1 不依赖在线 API |
| [scientific-plot-digitizer](https://github.com/huangjn58/scientific-plot-digitizer/blob/main/scientific-plot-digitizer/SKILL.md) | 校准坐标、图像取数与叠加检查 | V2 参考，数字化值与作者原值分开 |
| [systematic-review-prisma](https://github.com/KalarisLabs/research-agent-skills/blob/main/skills/systematic-review-prisma/SKILL.md) | 可追溯筛选和综述报告 | 采用生态学规范补足领域信息 |
| [O0000-code/meta-analysis-skill](https://github.com/O0000-code/meta-analysis-skill) | 模块划分、校准和审计记录 | 不照搬医学/心理学默认或固定阈值；其非商业许可须按原项目核查 |
| [Lokenqaq111/meta-analysis-skill](https://github.com/Lokenqaq111/meta-analysis-skill/blob/main/SKILL.md) | 已提取数据的校验与 R 引擎 | 保持取数和统计计算边界 |

## 工具候选（不是 skill）

- [Docling](https://github.com/docling-project/docling)：文档版面、OCR 和表格结构解析候选。
- [metaDigitise](https://github.com/daniel1noble/metaDigitise)：R 环境内的交互图表取数、校准记录与复查候选。
- [WebPlotDigitizer](https://github.com/automeris-io/WebPlotDigitizer)：复杂图表交互式数字化候选。
- [metafor](https://github.com/wviechtb/metafor)：后续统计计算候选，不属于首版运行依赖。

引入工具前需要用实际目标论文确认可用性、误差与运行成本。
报告规范参考见 skill 的 ecology-coding.md；未将这些工具或规范的存在视为本项目已达标的证据。
