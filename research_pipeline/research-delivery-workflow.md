# Derived research delivery

Use this route when the requested final report is based on an existing validated [review-methods package](review-methods-workflow.md). A single supported analysis can use its own analysis report directly; it does not need a full review-methods package merely to deliver results. The host Agent prepares inputs from actual retained records; researchers do not need to author JSON.

The delivery retains the **entire closed methods package** and produces editable `report.md`, `summary.json`, `counts.csv`, `sources.csv`, `screening-flow.csv`, `exclusions.csv`, `methods.csv`, `results.csv`, `limitations.csv` and `reproduce.md`. `effects` counts unique selected comparison IDs within each analysis; `effect_rows` counts scenario-specific prepared rows, and `prepared_comparisons` also retains unselected comparison declarations. Declared labels are counted separately within each analysis and as exact unique selected labels across the delivery; they do not resolve cross-analysis identity. Reports, repeated search occurrences, checked source files, target dispositions, prepared effects, model rows and declared study labels have separate scopes. Per-analysis/scenario tables prevent FE plus REML rows or alternative scenarios from becoming independent effect/study counts.

From the whole trusted bundle root, with Python 3.9+ standard library:

```sh
python3 -B -S -m research_pipeline.research_delivery build /actual/methods/manifest.json --expected-sha256 EXTERNAL_METHODS_SHA --out /existing/parent/new-delivery
python3 -B -S -m research_pipeline.research_delivery validate /existing/parent/new-delivery/manifest.json --expected-sha256 EXTERNAL_DELIVERY_SHA
```

Save the returned delivery SHA outside the package. `build(methods_manifest, new_out, *, expected_sha256, notes_path=None, execution_assets=None)` returns the new manifest path; `validate(manifest, expected_sha256=None)` returns the replayed summary. CLI build returns its manifest and SHA. Output must be new, the parent must exist, and overlap with source/asset/note paths is rejected. Earlier outputs and originals remain unchanged. Move the whole delivery together; replay uses retained relative paths and current trusted native validators, never artifact code. Hashes detect changes, not authenticity or coordinated repinning.

The reader bounds files at 128 MiB, JSON at 32 MiB, a package/cumulative source copies at 512 MiB, entries at 10,000 and depth at 32. It rejects symlinks/nonregular files and checks limits while reading as well as stat identity before/after reads. It captures a private bounded snapshot before native replay. Generated JSON is bounded during serialization and cumulative output is bounded before writing/publication; failure cleans only its unpublished staging directory. This is an ordinary local-filesystem contract, not protection against a hostile operating system or authenticated signing.

## Preserve scientific meaning

The frozen question, review type, selectors, actual queries/native capture metadata, selected screening layer/origin/actor partitions, identity declarations, qualifications, source appraisal, analyst assumptions and native supported/unsupported claims remain visible. Exclusions derive only from **settled selected-view decisions**; conflicted/inapplicable declarations do not become settled exclusions. Pending access gaps remain pending access gaps. Missing native screening leaves report/occurrence/exclusion denominators **null/unknown**, never zero or a full PRISMA flow. With supplied screening, a recorded zero is distinct from missing screening.

Result records retain the actual effect definition and variance metadata, model/test/df/CI, warning/version fields and leave-one-study records. Absent execution fields stay null. In particular, covariance-aware REML with `t_study_df` is not Knapp–Hartung; no reporting default changes it. Source-backed study qualification belongs to the existing methods/readiness contracts. The total declared label count is not verified independent k, and the same experiment across scenarios is not a new independent study.

A generated report is not approval of scientific methods, inference, source truth, eligibility or completeness. Bounded accounting may be supported while formal methods and primary inference remain unsupported. No human review is created by report generation. Read the report and tables, inspect any actual plots, and deliver the remaining gaps beside the results. Keep human review, scientific acceptance and independent numerical reproduction separate.

## Optional attributed deviations

Without notes, deviation status is `unknown`, not verified none. Pass `--notes /actual/notes.json` only for an explicit declaration bound to the exact methods manifest:

```json
{
  "schema_version": "research-delivery-notes/1",
  "methods_manifest_sha256": "EXACT_64_HEX_METHODS_SHA",
  "actor": {"id": "actual-actor-id", "kind": "ai"},
  "deviations": [
    {
      "statement": "Attributed departure and its consequence for this question",
      "evidence": [
        {"path": "run/protocol/protocol.json", "sha256": "EXACT_RETAINED_FILE_SHA", "locator": "selection_policy", "quote": "Actual retained wording"}
      ]
    }
  ]
}
```

Evidence paths are fenced relative to retained `methods/`; no external files are adopted through notes. Locator/quote and pinned bytes are attributed evidence declarations, not semantic entailment. An empty deviation list remains an attributed declaration, never independently verified absence. Use `kind: human` only for an actual supplied human declaration; the schema does not authenticate identity. Each nonempty deviation requires at least one retained evidence citation.

## Optional original execution assets

Pass `--execution-assets /actual/assets-map.json` containing a plain object mapping an existing `analysis_id` to its explicit directory, for example `{"analysis-id": "/actual/run/models"}`. Python callers may pass the same mapping, with path strings or Path values. Every directory must contain `results.json` whose exact bytes match that analysis's already retained run-evidence SHA. Bounded regular files, such as executed R text, CSV tables, PDF plots and `sessionInfo.txt`, are copied with an exact closed inventory; they are **data only**, never executed or accepted as authentic merely because the result hash matches. No new plot rendering is required when existing actual PDF assets suffice.

`reproduce.md` points to current trusted bundle scripts, retained prepared packages and explicitly selected external R/packages. It records build-time current trusted script hashes, clearly distinguished from the originally executed script. Validation never reruns R or installs packages. A numerical reproduction uses fresh output and compares actual scenario/effect/model/test/df/CI/warnings and leave-one-study records; source qualification and inference remain separate.

## Project pointer

Use `review_project link ... --kind research_delivery --artifact /actual/delivery --out /same/project/new-version.json` for an explicit independent reference. Read-only status shows `delivery.state: validated_research_delivery` after semantic replay. Its `project_binding` remains `not_assessed`; the initial brief's `workflow_complete` and `requested_inference_fulfilled` remain null. Read-only `lineage.checks` can establish exact retained ancestry from a registered run manifest to `methods/run/manifest.json`, or from a registered preparation manifest to the summary’s retained prepared packages. Checks revalidate canonical closures and pinned bytes. `matched` means exact manifest SHA equality; `not_found` means no retained exact ancestor, which can be a future or alternative preparation rather than invalid science; missing, invalid or unsupported references yield `not_assessed`. This does not authenticate source truth or model execution, resolve identity/dependent-effect semantics, or scientifically join unrelated artifacts. Adaptive reading and Excel export relationships remain unassessed.

The validated delivery is an immutable reproducible snapshot. For editorial changes, fork an editable draft outside that snapshot or rebuild into a new version with attributed notes; hand edits to retained generated files invalidate replay.

The attributed `sources.csv` projects only retained report titles/DOIs/study links and explicit report-to-source bindings. Missing DOI/title/linkage stays unknown; no bibliographic lookup or identity resolution is performed. Read prepared supported-design/variance/covariance metadata alongside the original R effect-definition string and actual model engine/test/rationale; an old generic string does not replace the retained full-V contract.
