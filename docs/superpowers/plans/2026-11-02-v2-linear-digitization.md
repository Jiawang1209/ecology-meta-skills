# V2 Linear Digitization Implementation Plan

> **For agentic workers:** Use executing-plans task-by-task, writing-skills for cold trials and requesting-code-review for bounded review.

**Goal:** 从线性均值/误差线图生成可追溯、可复核的数字化估计表。

**Architecture:** 在现有skill增加独立scripts/digitize.py与figure-digitization参考；V1字段语义不变。prepare管理原图/裁切，convert负责验证/换算/QA导出。

**Tech Stack:** Python3.9+、Pillow（仅图像工具）、可选pdftoppm、unittest、JSON/CSV。

## Task 1: 可复核图像与数据契约

- [x] 建立已知值的线性图测试材料和测试辅助函数，明确非真实论文。
- [x] 先写tests/test_digitize.py：prepare裁切和尺寸、convert线性换算、非零基准、上下误差、未知统计类型、不对称和缺失点。
- [x] 运行新增测试确认因未实现而失败，再实现digitize.py的prepare/convert及输入校验。

## Task 2: 证据与QA

- [x] 测试原图/面板/页面哈希变更、校准退化/错刻度、端点越界/次序、误差类型证据、拒绝覆盖及无Pillow时明确报错。
- [x] 输出点位/校准JSON、逐组CSV、面板副本、QA叠加PNG与复核说明，保留每侧误差，不制造未见统计量。
- [x] 源图、页面、面板路径在导出快照中可解析，数字化结果不写回V1的reported字段。

## Task 3: Skill和示例

- [x] 更新SKILL.md路由、references/figure-digitization.md、README和UI说明，说明像素坐标、误差身份与科学边界。
- [x] 提供已知真值的图像示例、生成脚本与可执行配置，分别保留测试真值和冷试跑输入。

## Task 4: 独立验收

- [x] 冷启动agent仅获得测试图/图注和skill，不提供数值真值或参考取点，评估实际端到端误差。
- [x] 冷启动agent对已有真实Figure2C取点，输出到独立临时目录并保存视觉检查。
- [x] 父agent独立核对真实页面、组别、校准和QA，未知原始真值时不宣称准确率。
- [x] 完成独立代码审查、所有测试、skill格式与Git空白检查；写验收记录并本地提交。
