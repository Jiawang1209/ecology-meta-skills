# Project entry validation — 2026-12-07

Branch `codex/skill-project-entry` starts at local main `d146be7`. The new `ecology-meta-review` skill is a short orchestrator over the existing three focused skills. `research_pipeline.review_project` creates only a brief/capability snapshot, optional existing bounded source inventory and immutable explicit pointers. It does not create a research protocol, studies, adopted facts or another research registry. Existing focused skills and authority/profile code are unchanged.

## Contract and portability checks

Tests ran with the local Python 3.9 interpreter and `-B`:

| Command suffix | Result | Scope |
| --- | --- | --- |
| `-m unittest discover -s tests -p test_review_project.py -v` | 17 passed, 1.604 s | Question-only/source init, byte preservation, overlap/overwrite guards, missing/tampered records, external availability unknown, real canonical run/adaptive/preparation/basic-XLSX replay, internal relocation, per-view failures, cold V2 `-B -S` |
| `-m unittest discover -s tests -p test_run_contract.py -v` | 35 passed, 0.643 s | Existing run closure and declared inference boundaries |
| `-m unittest discover -s tests -p test_skill_bundle.py -v` | 37 passed, 39.526 s | Exact delivery inventory, no-site relocation, original portable operations and no-overwrite builder |
| `-m unittest discover -s tests -p 'test_*compatibility.py' -v` | 203 run, 202 passed, 1 skipped; 221.394 s | Existing immutable authority/profile and historical replay checks; actual R smoke skipped because the project R library is not configured |

These are overlapping engineering checks, not additional independent scientific samples. Initial 12 project tests failed before implementation. Retained later RED cases cover a wrong canonical anchor, internal symlink aborting all views, malformed legacy adaptive event `[]` escaping as `AttributeError`, and cold V2 sibling imports. The last three were reproduced before their fixes. Metadata/path schema errors remain fatal at project bootstrap; canonical artifact failures are isolated with state/error class/reason while independently valid views remain visible. The existing bounded trusted loader validates V2 without executing code saved in research packages.

`skill-creator/scripts/quick_validate.py skills/ecology-meta-review` passed; `git diff --check` passed. The UI metadata was generated with the skill-creator helper. Independent SPEC passed 16 tests after the symlink isolation fix; a separate final QUALITY review passed all 17 project tests and 37 bundle checks after the malformed-event and cold-V2 fixes. The compatibility suite passed as recorded above; no old authority checks were relaxed.

## Actual CLI cold start and moved status

The retained driver is `work/stage4-project-entry/cold-start-run.py`; the latest pointer is `work/stage4-project-entry/cold-start-pointer.json`. Eight actual subprocess commands ran with absolute bundle scripts, `python -B -S`, no `PYTHONPATH`, an unrelated cwd and a bundle outside Git. They initialized a question-only project, initialized a bounded two-file engineering-material project with explicit doctor probes, checked actual source bytes, prepared the synthetic shared-control V2 example, linked it, read status, moved the whole bundle again and reread status. The 167 delivered payload files were retained. Source files were unchanged; status did not change bundle files; the two relocated status objects were identical. This verifies operations, not new research readings or an R fit.

Durable receipt, eight full command records, driver, GREEN/RED logs and evidence hashes are retained in the main checkout's ignored `work/iteration-20261207/stage4-real/implementation-validation-v001/`. Its `cold-start-receipt.json` records the final code's successful run and `evidence-manifest.json` pins the retained files. The final full bundle remains at the receipt's explicit external path. Failed command records are preserved as `cold-v2-failure-commands.json`; `first-cold-cli-invocation-failure.txt` explicitly transcribes the first manual invocation's missing-`--out` tool output. No scientific input was repaired or inferred to make replay pass.

The parent independently executed init/status from `/tmp` with `-B -S` against six actual retained PDF/metadata files. All six source hashes stayed unchanged and source integrity reported `checked`. It separately linked the existing stage-3 basic XLSX engineering export: `validated_evidence_export`, synthetic provenance retained, initial-question fulfillment null. Receipts are in the main checkout's ignored `work/iteration-20261207/stage4-real/root-real-cold-start-v001.json` and `real-material-status-v001.json`. This is a real-material inventory check, not a new extraction or scientific validation.

## Skill routing exercise

An independent source-only baseline using the original three skills already routed question-only, supplied-materials and resume cases without invented study identities, forced JSON or budget resets. The new skill's forward exercise preserved those boundaries while exposing the unified project entry/status route. The exercise inspected instructions, not an agent execution service or scientific accuracy. The parent retained `work/iteration-20261207/stage4-real/forward-behavior.json` in the main checkout.

The resume guidance explicitly distinguishes a review pointer from an existing adaptive project: use that project's original trusted runtime, `adaptive_project.status(deep=True)` and `batch_runtime.status(deep=True)` before continuing. No replacement queue, new budget epoch or mtime discovery is introduced.

## Limits

Inventory does not establish reading; prepared inputs do not establish a model run; an evidence workbook does not establish final reporting acceptance. Each canonical reference is replayed independently, so a linked run's actual fulfillment belongs only to its own protocol. Project-level fulfillment stays null. External artifact references are explicit absolute, nonportable links; source availability stays unknown unless explicitly checked. Internal fenced relative links relocate with the project. Optional underlying image replay still needs its declared dependency. No source mutation, package installation, global configuration, R fit, remote push or release was performed by this stage.
