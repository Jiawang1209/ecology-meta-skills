# Field delivery fixes and fresh source repeat006

## Scope and baseline

The user approved fixing quotation attribution, canonical field names and missing coverage, then a fresh two-paper extraction, tests, local commits and README update. Fresh005 is the prior source-only behavioral baseline:24generic method/citation fragments across18identity fields; Du customdispersion_type instead oferror_type creates20spurious questions;8Du SOC/TN target combinations live outside canonical observations. The source data and prior drafts remain immutable.

## Implementation

- Identity fields use definitions/row labels; assay/processing/unit evidence stays on corresponding fields. Relevant methodological detail is retained rather than discarded; legitimate continuous multi-indicator definitions remain valid. Semantic support still requires source reading.
- Added small opt-in delivery_check.py without changing original V1 validate/export. New deliveries explicitly declare protocol.coverage with study/group/timepoint/target and observation identifiers; each target, including unavailable/unreported statistics, remains a canonical observation. Derived coverage.csv has one row per declared target.
- Known aliases produce actionable findings, not silent renaming. Each new observation has standarderror_type even whenunknown; numericcentral_statistic also hascentral_statistic_type. Missing rows are reported rather than automatically created. Other ecological extensions remain allowed.
- This proves internal consistency against the declaration; it cannot prove the declaration fully answers the research question or identify scientifically valid groups. Source-only review compares the target file, actual source and declared scope. No analysis-ready or human-review state is promoted.
- Preserved exact af5b36f source closure as a finite inert cohort, keeping earlier authority unchanged. Added new script to the explicit complete portable allowlist:87files/86payload pins; no papers or privatework are included.

## Engineering verification

- Tests-first delivery failures retained;13new delivery tests PASS. Existing extraction/schema/summary plus delivery:51tests PASS.
- New delivery13tests and literal audit17tests also PASS without site packages.
- All96compatibility tests PASS (189.641s); complete portable12tests PASS (17.033s), including the delivery CLI after relocation without repo/site/PATH dependency.
- Independent code/instruction review PASS:68independently observed tests and8additional probes, CSV formula protection, explicitunknowns/allmissing rows, malformed input and unchanged legacy validator/functions checked.
- Current trusted CLI validates original actual001 run and collection, preserving pending human / analysis_ready=false. Historical Python remains inert.
- Read-only005 replay demonstrates rejection of real alias/missingfield cases and absent coverage declarations; this is a deterministic old-artifact check, not the fresh006 extraction.

Logs and reviews: work/field-delivery-20261106/evidence/. ExpectedRED, malformed-input preflight failures and one stale portable fixture count are retained beside successful reruns. No full repository test suite was rerun; the1070test statement remains a historical prior-stage result.

## Fresh006 source-only run (2026-11-06/07)

Same nine supplied files were newly copied (seven scientific materials/two system entries), unchanged safe target questions pinned, and complete tools built from tested commit69de5de8da762fbe82a907ecd66ad50de5beb3a1. Two new fork-none workers received only own raw sources/target/current skill, with no005derived values, pixels, Excel, diagnosis or expected result counts. The controller knows prior results; this is isolated source-first extraction plus informed independent AI review, not a fully blind human benchmark.

Both producers stopped before sealing. Du148files and Chen47files (195total) independently verified; all6old seals/465old files,141old review files,9original/staged pairs,2targets and86tool pins remain unchanged. Independent comparison started only after BOTH_SEALS_VERIFIED. New outputs were not repaired after comparison.

### 三项定向结果：006对比005

| 项目 | 005问题 | 006原文重跑与独立核对 |
| --- | --- | --- |
| 引文归属 | 上轮记24段弱方法引用/18字段；本轮更严格逐条口径另计6段MBC方法续句，即30段/24字段 | 新稿62个有来源支持的outcome字段、68处身份引文均支持对应身份；通用方法/单位引用挂在身份字段的问题为0。两种旧口径分别保留，不改写005报告 |
| 标准命名 | Du用dispersion_type，摘要20条已知SE的误报 | 76条观测均显式有标准error_type，无已知别名；20条误报消失，8条SOC/TN真实未报告身份仍保留复核问题 |
| 缺失覆盖 | Du8个SOC/TN组合仅在外部JSON，canonical20行 | Du28/Chen48共76行，包含8个SOC/TN与6个DON缺失行；主记录、protocol.coverage、自动coverage.csv、导出JSON/CSV及reviewCSV均保留所有目标ID |

Generatedcoverage.csv明确保留target_outcome标签；普通observations.csv/review.csv仍使用来源outcome字段，14个未报告目标的该字段为null，不伪装为作者reported值。所请求标签可用稳定ID关联coverage.csv，且完整存在于canonicalprotocol.coverage。相比005外置人工缺失表，缺失行已经进入主记录和所有行数统计；普通reviewCSV不单列目标标签仍是展示限制。

Relevant method information was preserved on assay/processing/unit/study fields rather than simply deleted: Carter/Gregorich SOC/TN methods, MBC chloroform protocol, enzyme microplate/timing/SOC normalization; DuKC0.379/K2SO4 and enzyme buffer/wells/incubation/wavelength details remain source-bound. Control water/noN and fertilized-arm urea/doses retain correct group scope; AP remains acid phosphatase. Source definitions may span real consecutive lines or name multiple indicators; no keyword-only semantic certificate was used.

### 数值、图像和科学未知

Independent raw-source transcription yields46direct records/92numeric cells:4Du MBC mean/SE pairs,18Chen mean/SE pairs,24Chen untyped central/parenthetical pairs. Both005and006 each92/92agree (184checked cells,0mismatches), not merely new=old. The24untyped statistic identities remain unknown. Actual analysed_n remains unsupported; design/sample counts retain their separate scope, and no cores/wells become independent biological n. TDN is not substituted for DON.

All16graph means and upper endpoints remain separate V2 estimates. New200dpi versus old250dpi changes picking grids: mean MAE3.9705/max8.3904; upper endpoint MAE3.8206/max9.5890; upper error length MAE4.3450/max9.5890nmol g-1h-1. Relative mean difference averages0.7979%,max2.5424%; upper-length difference averages6.4903%,max16.6667%. These are repeat-picking differences, not source error/accuracy scores or total uncertainty. All16lower coordinates remain null. During source-only preparation, their status was refined fromobscured touncertain because absence versus rendering occlusion cannot be distinguished; mean/upper pixels did not change in that refinement. Earlier versions remain sealed alongside final ones.

New Du literal audit24matched/18needs_visual_review; strict exit1 remains explicit. Chen148exact groups/no unresolved, strict exit0. Different quote inventories prevent treating match counts as accuracy. Independent source visual and semantic checks remain separate from script statuses. Known unknowns, partial reading scope and absence of human approval remain visible; no effect sizes or accepted analysis dataset were created.

### 记录与限制

Worker instrumented intervals: Du519.845896s, Chen332.694282s. These are uncontrolled attempts with different reading/verification workloads; not controlled performance or thousand-paper cost evidence. Prior005timing and initial-read exclusions are preserved in original receipts.

Detailed evidence is under work/real-paper-pilot-20261106/runs/fresh-extraction-006/review/: source-value-checks.csv,semantic-checks.csv,coverage-checks.csv,statistic-n-unit-checks.csv,context-role-checks.csv,figure-comparison.csv,endpoint-refinement-checks.csv,glyph-visual-checks.csv and current CLI receipts. After all comparison writers stopped, the controller independently verified145review files with no mismatch. Review manifest SHA-256: `3c9d914c9484b175709b70a06c85d1cef0eaeace04d7496481f8d1a19d9db2ca`. final-verification.json checks184numeric comparisons,76targets across allviews and68identity quotes; targeted_checks_passed=true while human_reviewed=false/analysis_ready=false. Current CLI receipts preserve expected old-delivery findings and strict Du visual-review exit1 separately from successful new contract checks. Source originals, old drafts, initial new attempts and new seals remain immutable.

Implementation commit69de5de; planning5051d12. Final documentation/README commit records the verified comparison and is integrated locally; no push or global installation. Skill/code/test bytes remain identical to the tested implementation throughout source extraction.
