# Project entry: brief and independent status views

Use [ecology-meta-review](../skills/ecology-meta-review/SKILL.md) when starting from a question/materials or resuming across stages. Use a focused skill directly for a single-stage task. Keep the whole portable bundle together; Python 3.9+ standard library is sufficient for init and metadata status.

From the bundle root:

```sh
python3 -B -S -m research_pipeline.review_project init --question "Does grazing affect soil C?" --brief "Agreed outcomes, materials and deliverable; unknowns retained" --out /existing/parent/new-review
python3 -B -S -m research_pipeline.review_project status /existing/parent/new-review/project.json
```

An absolute path to `research_pipeline/review_project.py` also works from another directory with `python3 -B -S`. The output parent must exist and the destination must be new. Init saves only `brief.json`, `capabilities.json`, `project.json` and, when requested, a bounded existing [local-library](local_library.py) inventory. It does not create a research protocol, scientific identity, study independence, adopted statistic, reading or model result.

Add `--source-root /selected/originals` only for an existing supplied directory. Both directions of source/output overlap, including resolved aliases, are rejected. Source files are neither copied nor modified. Optional `--max-files`, `--max-entries`, `--max-depth`, `--max-file-bytes`, `--max-total-hash-bytes`, `--total-deadline-seconds` override the existing scanner's finite policy; truncated scans remain partial. No local source directory is required for question-only planning. Capabilities are unprobed by default; explicit `--probe-capabilities` calls the existing [doctor](portable-runtime-workflow.md) for bounded executable/version probes and records their result. No packages are installed.

Status validates retained inventory metadata against its captured SHA. External source availability remains **unknown** unless the user explicitly requests `status ... --source-root /actual/originals`, which uses the existing bounded source-byte validator. A missing original does not invalidate portable inventory metadata or imply it was read successfully. A relocated source can be checked at its new explicit path.

## Explicit canonical links

After producing a real canonical artifact through its own workflow, write a new pointer manifest:

```sh
python3 -B -S -m research_pipeline.review_project link /existing/parent/new-review/project.json --kind adaptive_project --artifact /actual/adaptive-project --out /existing/parent/new-review/reading-v1.json
python3 -B -S -m research_pipeline.review_project status /existing/parent/new-review/reading-v1.json
```

For an existing adaptive project without a review pointer, first use its original trusted runtime with `adaptive_project.status(deep=True)` and `batch_runtime.status(deep=True)`; do not pass an adaptive directory to `review_project.status` or initialize a replacement queue. The review pointer is optional.

`--out` must be a new file in the same project directory. Earlier manifests remain unchanged; always select an exact manifest filename. Directory status means `project.json`, never the newest snapshot. Each new manifest records the previous manifest SHA as provenance, not a second event log or a new research registry. Preserve the returned `project_sha256` outside the package and supply `status ... --expected-sha256 SHA` to detect changes to the pointer itself. Hashes detect byte changes, not authentication or coordinated repinning.

Supported links and replay:

| Link kind | Existing contract | Meaning of successful replay |
| --- | --- | --- |
| `adaptive_project` | `adaptive_project.status(deep=True)` | Reading/queue status, source sessions, seals, events, gaps and unresolved flags; no dispatch/checkpoint write |
| `run_contract` | `run_contract.validate` | That run's declared coverage, workflow and inference fulfillment, with its retained evidence limits |
| `analysis_prepared` | `prepare.validate_prepared` | Recomputed prepared-input package; actual model execution remains unassessed |
| `research_delivery` | `research_delivery.validate` | Derived editable report and exact closed methods/results replay; no scientific approval or model refit |
| `excel_export` | `excel_export.validate` | Saved evidence-workbook projection, source copies and links; research-report fulfillment remains unassessed |

Link accepts the canonical directory or its anchor file (`receipt.json` for a run, otherwise `manifest.json`). It validates before writing and pins the immutable anchor. Adaptive events can evolve through the existing controller; changing its initial manifest invalidates the reference. No executable saved in an artifact is run. Optional geometry/image replay can still require Pillow as declared by the underlying contract.

Artifacts inside the project directory use fenced relative paths and relocate with the whole directory; external artifacts use explicit absolute paths and are **nonportable** references. Move/copy an existing canonical package through its own supported workflow before linking it internally. External source paths remain declarations with unknown availability; the CLI never guesses replacements. Missing links report unavailable, changed/invalid records report invalid, and one bad link does not erase the other independent views. Damaged project bootstrap records reject status itself.

Each link is validated independently. Status also reports read-only `lineage.checks` for three exact retained-ancestor edges: `analysis_prepared_to_run_contract` compares the registered preparation manifest with the run’s retained `evidence.json` analysis packages; `run_contract_to_research_delivery` compares the registered run manifest with `methods/run/manifest.json`; `analysis_prepared_to_research_delivery` compares the preparation with the delivery summary’s retained prepared packages. Current trusted canonical validators own integrity checks; status rechecks pinned files and closure, fences relative consumer paths, and executes no retained code or R.

Each check is `matched` for exact manifest SHA equality, `not_found` when a validated consumer retains no exact ancestor, or `not_assessed` for missing/invalid artifacts or unsupported retained paths. A `not_found` is structural absence, not project or scientific invalidity: a registered preparation may be a future or alternative analysis. Hash equality binds exact retained input/source bytes; it does not authenticate execution, resolve cross-source identity, establish dependent-effect semantics or assess scientific validity. Adaptive reading and Excel export relationships remain explicitly `not_assessed`; filenames, IDs and modification times are never join keys.

Linking unrelated runs does not establish that their protocols, scientific identities or outputs belong to the brief or to each other. `workflow_complete` and `requested_inference_fulfilled` at project level remain null; a run's actual booleans stay under `run_goals.report` with `project_binding: not_assessed`. Inventory never establishes successful reading; prepared effects never establish an R execution; an evidence workbook never establishes final report acceptance or human review. Continue the requested scientific work through the three focused skills rather than treating this manifest as delivery.

The optional `research_delivery` link appears under `delivery`, with `project_binding: not_assessed`. The initial question remains unassessed even when the linked report validates. See [derived delivery](research-delivery-workflow.md).
