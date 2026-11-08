# Real Batch and Shared-Control Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development. Owner implements tests first; specification and quality reviews are separate.

**Goal:** Deliver a finite new-paper pilot with shared-control covariance, necessary unit/CI conversion and explicit review-quality records, preserving research-table-first delivery.

**Architecture:** Keep existing3skills. Preserve v1 exact replay; v2 analysis input adds native-unit/CI preparation and explicitly evidenced same-time independent-arm shared controls. Python derives effects/V and audit; R runs matching covariance-aware models. No new platform or generic unknown-correlation default.

**Tech Stack:** Python3stdlib, R/metafor/jsonlite with existing explicit project library, artifact-tool XLSX, existing per-paper dual reading and source utilities.

## Scope and frozen contracts
- First priority is A enrollment/development baseline, B1a shared-control ROM/MD, C1same-basis multiplicative units/C2identified normal/t mean CI, D protocol/search/screening/study/quality records, H locked-source acceptance.
- Paired/block-adjusted/repeated-time/multivariate estimates, Hedgesg/moderators/bias procedures remain independent later batches triggered by actual material; do not falsely mark the full broad design implemented.
- 12metadata candidates (6D/6H) are not12eligible/independent studies. Retain source/access failures, unknown families, nonmatching endpoints/controls, reading gaps and unsupported designs.
- v1 packages and oldSOC46-file delivery unchanged. v2 sources/originalJSON retained; normalized statistics and assumptions separate.

## A0 Plan, preserve, acquire
Files: this plan/spec, GOAL.md; private case acquisition/inputs/evidence.
- [x] Preserve root621tracked and previous46-fileSOCdeliverable hashes; create ignored isolatedcodex/real-batch-dependent worktree.
- [x] Commit approved spec/plan/goal. Record true metadata queries/candidates/failures and freeze D/H by available family evidence; unknownfamiliesstayunknown.
- [x] Two fresh reader roles independently read D originals with existing skill, seal before exchange; keep H numerical contents unavailable to code owners.

## A1+C1/C2 Normalization helper
Files: skills/ecology-meta-analysis/scripts/conversions.py; tests/test_meta_conversions.py.
- [x] Write/runred normal/unit/CI/refusal tests. `normalize_group(group,target_unit,n_used, rscript=None)` returns sanitized v1-compatible group and auditable notes; original untouched. v2 groups add native `unit`, `unit_evidence`, optional normalization{source_basis,target_basis,rationale}. Identity units allowed; conversion only exact supported mass-concentration scales with same declared denominator. No dry/fresh/SOC-to-soil inference.
- [x] SD/SE as before; `error.type=CI` requires mean CI, raw scale, explicitlevel/distribution/method basis and matching evidence; t additionallyexplicitdf. Center/symmetry checked with explicit source-rounding allowance; no1.96fallback. Fixed template stats::qt via explicit R executable for t quantiles (no arbitrary expression). Preserve original interval, q/df/formula/native/target values and roles. Unknown/asymmetric/otherstatisticCI rejects.
- [x] Green tests incl authoritative normal/t quantiles, %x10bothmean/error, rejectincompatiblebasis, n/CIroles, inputimmutable; independent review then localcommit.

## B1a Shared-control v2 input and V
Files: prepare.py, shared_control.py ifneeded, tests/test_meta_shared_control.py; existingv1tests unchanged.
- [x] Red tests explicitmultipleNsameC permitted onlyv2 scenario `dependence:{type:shared_control,rationale,evidence}`. Each contrast's treatment/control groups themselves independent; same-time/depth independent treatment cohorts share one identical control cohort perstudy. Duplicated/cohortcrossstudy/time/ctrlstat conflicts reject; multipleunknownrelations never inferred from values.
- [x] Preserve v1derive bytes; v2 normalizes via helper then reuses validated biologicaln/mean/error; write effects, conversions audit and full scenario V keyed bycomparison IDs. ROMcov=Var(shared C mean)/meanC²; MDcov=Var(shared C mean), only exact supporteddesign. Vdiag=vi, offdiag0across declaredindependentstudies, validatefinitePD. Scenario supportneverrelaxesv1 bydefault. Conditionaln remains sensitivityonly.
- [x] Validate completeportable closure including V/audit by re-deriving. Test sort/subset/duplicateid/contradictorycohort/independentlimit/nonPD and tamper. Independent spec+quality then commit.

## B2 Covariance-aware R
Files: analyze.R, tests/test_meta_shared_control_r.py; existingR9regression.
- [x] Red tests read V by IDs, allowmultipleeffectsonlydeclaredsharedcontrolv2, verify inverse-V FE against independent linearalgebra and directmetafor, whole-studyLOO, independentlimit and unsafeinputrefusal.
- [x] v1 numerical resultsunchanged. v2 generalized FE and study-levelrandom RE usingmetafor::rma.mv, explicitly chosen inference/df based on independentstudies, no fakeknha argument to rma.mv. Keep effectcount/independentstudycount separate. Report V/IDs/method/warnings/analystbasis; ifinsufficientindependentinfo keepdescriptive/no false inference. NoCR2unlessseparatelyvalidated.
- [x] Preserve overwrite/racefail protections and plots, represent allsourceeffects without countingsharedC asnewstudies. ActualRtests/directmanualV checks, review and commit.

## D Minimum review chain and H acceptance
Files: existingskillrefs/README and privatecase protocol/screening/identity/appraisal/readingoutputs.
- [x] Compose existing search/identity/screening utilities wherevalid; record actualstudyeligibility and source-backed quality items. No fake researcher approval/independence, no invented totalqualityscore.
- [x] Freeze finaltoolchain before H extraction; E/R independently read heldoutoriginals, seal and compare. Report all cases/access/scope failures and familyuncertainty; any already exposednewpaper becomes regression not unseenbenchmark. Select compatiblepools withoutcherry-pick; unsupportedcasesretained.
- [x] MainExcel includes everypaper's outcome/group/unit/source/error/n or clear missingness, analystnormalization, sharedcontrolusage, model/sensitivity and readable quality/coverage. Artifact-tool savedfile/import/recalc/render/nativechecks + independent finalartifactreview. Humanreferences notavailable => no humangoldaccuracyclaims.

## Final integration
Files: skillentry/references, README, skillsREADME, tools/build_skill_bundle.py+exactbundle tests, validationdoc/GOAL.
- [x] Expand the exact analysis resource inventory only as needed, preserve legacyprofiles/extraction code; examples synthetic and explicitlylabelled. Newformats selfcontainedwithcompanions.
- [x] Run appropriate v1/v2/conversion/R/bundle/source regressions and actualoldSOCreplay; completebundle/delivery moved outsideRepoactualrerun. Record failures and scientific limits separately.
- [x] Perbatch test/review/commit+README updates; guardrootparent/knownuntrackeddesignbytecopy then localFF, rootchecks, finalrecord and nativegoalclosure onlywhen finiteobjectivefulfilled. No push/globalinstall/oldartifactcleanup.
