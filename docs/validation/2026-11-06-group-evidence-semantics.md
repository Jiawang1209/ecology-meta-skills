# Group context / quotation support: real-paper repeat

## Scope and baseline

User approved a narrow skill correction and a fresh source-only repeat of two supplied papers. The prior fresh-extraction-004 run was sealed before comparison. It exposed seven Du Control observation fields inheriting the intervention's fertilizer form, and eighteen Chen BG/NAG/LAP outcome fields carrying an unrelated AP definition alongside correct DOCX row labels. These are context and quotation-support failures, not eighteen wrong numerical results. All 92 author numerical cells agreed with the earlier source extraction.

## Patch design

The skill now distinguishes study-level moderators from actual group treatments, requires checking control/carrier/background exceptions, and checks the support role of every attached quotation. Multiple relevant quotations remain valid. A real literal match is not scientific support. A concise source-only semantic check is kept before sealing; unresolved findings stay visible, and AI checks confer no human approval.

No numerical extraction, graph conversion, schema or text-audit matching algorithm was changed. The only Python production edit preserves exact pre-change runtime/archive authority and refreshes current instruction hashes. The finite historical admission rules remain bounded, with explicit unknown/mixed rejection tests. Historical source is read as data, never executed.

## Verification log

- Skill quick validation: PASS.
- Literal evidence audit: 17 normal and 17 no-site tests PASS.
- Summary: 11 normal PASS; no-site 11 collected, 9 PASS / 2 optional Pillow skips.
- V1.1 schema: 9 no-site tests PASS.
- Complete portable bundle: 11 no-site tests PASS, including moved bundle and private-file exclusion.
- New exact compatibility: expected RED recorded before profile addition; 5 new tests PASS after addition. Broader affected compatibility suite: 68 tests PASS in 121.771 s. New five also PASS without site packages. Independent compatibility review PASS, checking append-only frozen authority and exact current instruction pins. The current trusted CLI revalidates the actual-001 physical run and collection (exit 0), retaining pending human / analysis_ready=false.
- Independent documentation review PASS; four synthetic source-to-rule exercises are explicitly reviewer applications, not blind model evaluations.

Focused logs and review receipts are retained under `work/semantic-evidence-20261106/evidence/`. The previous 1070-test suite is historical; it has not been rerun for this narrow instruction patch. The new paper rerun is the behavioral acceptance gate.

## New source-only extraction and measured comparison

Two new fork-none agents received only their own supplied PDF/attachments/target, a complete bundle from tested commit `bfe7fb171f01203ca43444804c0c5d75c07c3f1c`, and the host PDF skill. No prior extracted values, picks, Excel or error diagnosis were supplied. The controller knows prior results; this is isolated source-first extraction followed by an informed independent AI review, not a fully blind human experiment.

New run: `work/real-paper-pilot-20261106/runs/fresh-extraction-005`. Both producers stopped before sealing. Du sealed99files, Chen64; controller independently verified all163new files, the4old seals/302old output files,9original/staged input pairs and85tool pins, with no mismatches or bytecode files. Original scientific files and earlier drafts remain immutable. Controller's initial verifier assumed an optional file_count summary field; the resulting preflight error and original verifier were preserved, then the check was corrected to count manifest entries without changing seals.

### 定向改进结果（005对比004）

| 检查项 | 上轮004 | 本轮005与来源核对 |
| --- | --- | --- |
| Du对照组施肥材料 | 7条Control字段误继承尿素，其中2条属SOC/TN缺失槽位 | 5条保留的Control记录均为不加N/水；15条施肥组记录仍正确保留尿素；另2条随缺失覆盖移出canonical，不能称为7条直接修正 |
| Chen指标身份引用 | BG/NAG/LAP共18字段附带无关AP专属定义 | 18处特定错配未再出现；新定义包含相应指标。包含NAG和AP的真实连续原句可支持NAG，未按关键词误删 |
| 作者原数值 | 46记录、92数值单元 | 两版各92/92与独立来源核读一致；22明确mean/SE对、24身份未知的中心/括号原数对 |
| 图像估读 | 16组独立V2值 | 重新取点；均值相对004平均绝对变化0.383645%、最大1.538462%；上侧误差长度平均5.165098%、最大20%。是重复取点差异，不是准确率 |
| 科学未知 | 分析n、附件统计身份、图下端点未确定 | 未擅自补齐；16下端点仍null，24附件统计量身份仍未知 |

The new Du image grid is250dpi versus old300dpi; max absolute mean/upper-endpoint/upper-error differences are3.995434/5.593607/7.191781 nmol g-1 h-1. All8old/new overlays were checked against raw source. No new exact graph ground truth exists.

### 尚未解决与新暴露的问题

- **引文角色仍有冗余。** 18个Chen outcome字段仍附带24段通用方法/文献片段（SOC12段、TN6段、BG6段）。这些字段也有正确指标身份引文，数值没有错配，但附加说明更适合放assay/unit字段。不能把“特定AP错引消失”扩大为所有引文语义已完全通过。
- **字段命名不稳定。** Du新版使用自定义dispersion_type=SE，缺少标准error_type。SE身份没有丢失，但当前review_summary因此生成20条不必要的误差类型待确认问题。封存结果未事后修补。
- **缺失覆盖的表示改变。** Du8个SOC/TN组合保存在target-coverage.json，并在review.md开放问题说明；canonical-only导出和统计不会包含这些8行，交付必须附覆盖表。
- **部分描述性背景/方法细节未稳定保留。** ecotone/气候类型、部分测定时长和仪器等在新结构化值中遗漏；气候数值、主要测定方法、采样深度和计数范围仍保留。MAP的mm留在证据中，属于表示变化；不据字段改名直接判定信息丢失。逐项见context-checks.csv。

### 审计、复核和计时限制

Independent reviewer ran20current-tool CLI replays (4canonical files × validate/audit/export/review, plus4new digitize converts), all exit0. This uses default quotation audits; it does not negate Du strict audit's exit1. New Du56quote groups:30exact/1normalized/25needs_visual_review; Chen149/149exact. The reviewer recorded separate visual dispositions for the25Du groups. Earlier Du39/63matched and Chen155/155exact use different quotation sets/denominators; none of these are scientific accuracy percentages.

Instrumented source-worker intervals: Du414.782s and Chen372.565s versus004364.607s/359.057s. Both exclude initial reads and were uncontrolled runs; no speedup or thousand-paper cost claim. Independent AI review is source_checked, not human_reviewed. No accepted dataset, effect size, statistic conversion or analysis-ready status was created.

Detailed comparison: `work/real-paper-pilot-20261106/runs/fresh-extraction-005/review/comparison-report.md`, with source-numerical-checks.csv, source-evidence-semantic-checks.csv, alignment-comparison.csv, figure-comparison.csv, n-statistic-checks.csv, context-checks.csv and CLI receipts. After all review writers stopped, the controller independently verified all141review files. Manifest SHA-256: `6b176c45bbf3b36056b977f562b312fde6833ad84ded7e048734e3e418e02d4e`. Final identity/CSV checks are in fresh-extraction-005/final-verification.json; scientific_full_acceptance=false deliberately retains the remaining findings.

Local implementation commit: `bfe7fb1`; planning commit: `86b6417`. The final documentation commit records the source repeat and locally integrates onto the existing project branch; no push or installation. No skill/code/test bytes changed after the tested implementation while running the new extraction.
