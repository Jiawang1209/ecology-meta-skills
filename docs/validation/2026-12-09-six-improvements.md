# 六项改进实际验收（2026-12-09）

本轮实际开发与运行日期为2026-12-09；用户要求Git author/committer 日期设为2026-12-08 +0800。源码、材料读取及验收时间不因此改写。所有合并仅本地main，无远端写入。

## 1. 评测语义分区

显式 `assessment_scope: extraction_only` 增加独立 assessment，区分来源事实、四类派生身份与采用决定；历史before/after/review及其错误原样保留。只有新 requested-task 诊断不计未请求的 missed_adoption；错误/无据采用、错误组别、身份差异、虚构负例、效应与计数错误仍可见。不把字面标签不一致自动当科学错误，也不自动合并别名。

父流程实际运行：`PYTHONPATH=tests python3 -B -S -m unittest test_scientific_behavior test_blind_validation -q`，80项通过。实现者另完成38项portable、5项盲测指令兼容检查；历史HEAD scorer生成的归档由新代码重放，完整结果及结果字节一致。该检查不代表新材料科学准确率。

实际R基线：显式 `/usr/local/bin/Rscript` 和既有项目 `work/end-to-end-meta-20261109/r-library`，`test_meta_smd_r` 5项通过；没有安装或修改全局R库。

独立SPEC审查发现合法目标ID末尾恰为 `:missed_adoption` 时，后缀过滤会误删不兼容pool错误。新增实际协议回归先失败，再改为只匹配完整生成的target错误身份，80项复测通过。

独立QUALITY复查完整身份修复及历史重放，118项（53科学行为、27盲测、38portable）通过，无阻断问题。

其余阶段的实际结果随实现追加。

## 2. CI必须实际执行集成

`tools/run_required_tests.py` 显式加载所选仓库测试，任何skip、空选择、空模块、零执行、加载错误或失败返回非零，并显示被跳过的测试身份。CI的R作业纳入SMD两套测试；新PDF/OCR作业安装实际Poppler、Tesseract和Pillow。纯标准库/可选依赖矩阵保留。

父流程实际运行 `python3 -B -S tools/run_required_tests.py test_run_required_tests test_pdf_tables`：24项通过、零skip，含真实Tesseract OCR、reader重跑、移位后无工具重放和重新封存的篡改拒绝。显式本地R与项目库运行 `test_meta_smd test_meta_smd_r`：12项通过、零skip。实现者还用缺工具PATH模拟，入口非零并列出OCR skip身份；这是失败守卫验证，不是扫描论文的普遍准确率。GitHub-hosted CI未执行。
