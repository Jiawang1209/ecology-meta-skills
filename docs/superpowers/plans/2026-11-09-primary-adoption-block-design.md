# Primary adoption and block variance implementation plan

> For agentic workers: use superpowers:subagent-driven-development; owner TDD, then independent SPEC and QUALITY. User already approved this bounded direction; no additional permission gate.

**Goal:** Evidence-backed H06 C2016 primary adoption and transparent matched-block/assumed-correlation variance, followed by D05/H02 real sensitivity checks.
**Architecture:** Optional v2 fields; one new helper and one focused guide. Preserve old input/output bytes, do not introduce a new platform or generic arbitrary V.
**Tech stack:** Python stdlib, existing R/metafor/jsonlite project library, host artifact-tool workbook.

## A0 Sources, preservation and plan
- [x] Baseline632tracked/664prior-delivery hashes, ignored worktree, original59test baseline.
- [x] Independent source audits: H06 supports declared primary interpretation; D05/H02 lack verified block mapping; no author gate.
- [x] Commit spec/plan/GOAL with scope and phases.

## B1 Python finite adoption and sampling design
Files: scripts/design_variance.py, scripts/shared_control.py; tests/test_meta_design_variance.py.
- [x] Red test old v2 rejects newfields and corrected V differs; retain red log before implementation.
- [x] API helper `design_matrix(spec, arm_values, contrasts, measure, kind, pins)` returns (V,audit). arm_values keyed cohortID and carries mean/sd/n; contrasts keyedcomparison IDs and treatment/controlID. Validate exact keys/study/time/depth and evidence in integration, preserve full raw rows/rho in audit.
- [x] Adoption validates required basis/evidence/assumptions/risks and role consistency; old absent fields preserve bytes.
- [x] Mean covariance S from matched biological blocks or explicit equicorrelation; J ROM/MD, V=J S J'. No independent-arm-only vi check after design adjustment; overwrite derived vi with corresponding V diagonal, never source group SD/n.
- [x] Tests use synthetic C=[9,11,10,13,12],T1=[11,14,12,14,15],T2=[14,16,15,16,17]. Independently sample-cov/B and J crossproducts; MD formula var(T-C)/B; ROM offdiag includes T-C and T-T. Require raw stats and count match, no incomplete/duplicate blocks or wrong arms. PSD bounds, covariance singular and primary assumed-rho refusal. rho0 agrees with old sharedC, rho.5 altersvi andoffdiag. Tamper audit and rehash must fail deterministic replay.
- [x] Focused and old regressions, independent SPEC then QUALITY, README and commit.

## B2 Actual R compatible design audit
Files: scripts/analyze.R; tests/test_meta_design_variance_r.py.
- [x] Red actualR test correctedV currentlyrejects independent-escalc validation.
- [x] R reads optional design-audit; validates full V using independent `%*%` from auditS/J and IDs, source means pointyi versus metafor. Existing alllegacy JSON numerical outputs unchanged.
- [x] Preserve reported/derived/error roles, show design/rho/adoption in results/report without changing old outputs. Single-study H06primary threeeffects no pool; LOO removes full study.
- [x] Actual R directstats/matrix comparisons: pairedMD/ROM, assumedrho, reordered IDs, one/two independentstudies; oldR9/sharedR4 regressions. SPEC/QUALITY then README and commit.

## C Rules and portable closure
Files: analysis SKILL/references/design-variance.md, existing v2/methods guide, README/GOAL, tools/build_skill_bundle.py and tests/test_skill_bundle.py, CI workflow.
- [x] Clear evidence-supported main-use criteria, assumptions allowed, knownpseudo cannot rescued; authorreply optional. Source design and analysis interpretation distinct. CI/unsupported designs not broadened.
- [x] Exacthelper/guide allowlist and moved off-repo prepare/validate/actualR proof for new fields; preserve oldresources and private exclusion. Add newtest modules to actualR CI command, not silent skip.
- [x] Docs/SPEC/QUALITY and commit.

## D Real H06 first, then D05/H02
Private newcase only; reuse original source statistics and source audit, prior folder readonly.
- [x] H06 C2016 threeprimary comparisons; sourceMean/SE/n3 unchanged, conditional design interpretation/basis/counterevidence visible. C2015 replacement sensitivity; one study no cross-study pool.
- [x] D05 SG/GG andH02 W1/W2 rho0,.25,.5,.75 predeclared sensitivity; exactstudy/time/depth/cohort matching, no invented realcov. SD/SE/sourceunits original unchanged; D05%×10valid recorded. H02 ambientmissingSD andN8/N16 conflict persist.
- [x] Source/science SPEC independently check actualadoption and matrix results; evaluate how much vi/SE changes versusrho0, not p-chosen adoption. No claimed new numeric extraction or empirical blockcorr.
- [x] One new3sheetExcel withsource stats, adoption, rho andvariance/status, source-specific fieldreferences; artifactruntime save/import/recalc/render/native-links + independent finalSPEC/QUALITY.

## F Integration
- [x] v1/v2 oldSOC/new12pilot replay unchanged, selected root tests, moved final package actualR replay, source/old664 hashes.
- [x] README validation doc, perbatch commits, guardedlocalFF/finalrecord, nativegoal complete only after finite tasks all verified; no push/globalinstall.
