# Scientific readiness: prepared statistics to attributed analysis adoption

This optional thin adapter accepts an existing **validated prepared v2** package.
It does not extract sources, change formulas, infer scientific designs from words,
or treat an AI/human consensus as truth. Keep the research main table and native
source values first. Author replies and human approval are not prerequisites.
An unknown author-model analysed n alone does not block otherwise supported
biological statistics. Existing preparation and R CLIs remain compatible.

Run from the portable bundle root (Python 3.9+, standard library):

```sh
python3 -B -S -m research_pipeline.scientific_readiness assess PREPARED DECISIONS.json --out NEW_QUALIFICATION
python3 -B -S -m research_pipeline.scientific_readiness validate NEW_QUALIFICATION/manifest.json
python3 -B -S -m research_pipeline.scientific_readiness run NEW_QUALIFICATION/manifest.json --out NEW_MODELS --library PROJECT_R_LIBRARY --rscript /absolute/path/to/Rscript
```

`assess(prepared, decisions, out)` creates a new closed package with `prepared/`,
`decisions.json`, `report.json`, `readiness.md`, and an exact recursive SHA256
`manifest.json` (`scientific-readiness-package/1`). `validate(manifest)` validates
all prepared source pins/calculations using the unchanged engine, checks the
complete outer inventory and rederives the report/checklist bytes. Move the
whole qualification package. Rehashing altered derived outputs does not bypass
replay; coordinated replacement of evidence and declarations is not authenticated.
Publication never overwrites an existing output.

## Exact decisions contract

The top-level object has exactly `schema_version`, `actor`, `comparisons`,
`requests`, `study_independence`. Version is `scientific-readiness-decisions/1`. `actor` is exactly
`{id: nonempty identity, kind: ai|human}`. There is exactly one row for every
selected comparison; additional non-excluded prepared comparisons may be retained.
No `approved`, `analysis_ready`, keyword mapping or implicit paper defaults apply.

Each comparison row has exactly `comparison_id`, `source_facts`, `interpretation`.
Each source fact is exactly `{status: known|unknown, value: VALUE|null,
evidence: [EVIDENCE...]}`. Unknown always retains null. Known requires nonempty
attributed source evidence. Required fact keys and typed known values:

| Fact | Known value |
| --- | --- |
| `outcome_definition` | `{native_label, construct, material, basis}` with meaningful explicit text; native label must equal prepared outcome |
| `statistic_identity` | `{centre: mean|median, error_types: {control: SD|SE|CI|unknown, treatment: SD|SE|CI|unknown}, level: biological_unit|technical_measurement|author_model}` |
| `measurement_unit` | Explicit analysis-unit binding matching prepared comparison unit |
| `denominator` | Explicit applicable source basis, including a meaningful nonmass basis where relevant |
| `biological_unit` | `{kind: biological|technical, description: meaningful text}` |
| `biological_count` | `{control: integer >=2, treatment: integer >=2}` |
| `same_cohort` | `{control: exact prepared cohort ID, treatment: exact prepared cohort ID}` |
| `source_design` | `independent_groups|blocked_groups|clustered|repeated_measures`; unknown uses fact status unknown and null |
| `author_analysed_n` | Positive integer; unknown is permitted |

These are source-based **attributed bindings**, not claims that every value is a
literal author quote. The analysis unit can be an existing engine conversion of
prepared input units. `binding_context.native_units` records those prepared input
arm units; upstream adapters may already have projected them, so they are not a
reconstruction of original physical-source units. The explicit
`unit_binding_origin` states that limit. `prepared_transformations` contains the
actual relevant, validated `prepared/conversions.json` records, retaining each
comparison/scenario/arm identity, original and target mean/error statistics,
factor, formula and denominator declaration. Optional input `transformations`
remain separately attributed as `input_transformation_notes`. Original prepared
n records remain intact in `n_records`; no upstream provenance is inferred. Distinguish observed,
biological, adopted scenario and author-model counts. A conditional adopted n is
an assumption, never newly established source knowledge. Unknown required counts
block primary inference; an already valid conditional-n sensitivity may retain
unknown source count with explicit adoption assumptions. No other unknown required
fact gains readiness through a compatibility enum. Known technical replication
stays blocked under primary and sensitivity.

`interpretation` is exactly:

```json
{
  "compatibility": "compatible",
  "selection": {
    "scope": {
      "outcome": "EXACT_PREPARED_OUTCOME",
      "time": "EXACT_PREPARED_TIME_OR_NULL",
      "depth": "EXACT_PREPARED_DEPTH_OR_NULL",
      "background": null,
      "cohorts": {"control": "EXACT_CONTROL_ID", "treatment": "EXACT_TREATMENT_ID"}
    },
    "rationale": "Explicit question and selection basis"
  },
  "requested_role": "primary",
  "rationale": "Source interpretation and adoption reason",
  "assumptions": ["Explicit assumptions"],
  "risks": ["Explicit limitations"]
}
```

Compatibility may be `compatible|incompatible|unknown`; role may be
`primary|sensitivity|descriptive|exclude`. Time/depth/background bind actual
prepared fields, using JSON null for absent fields (replace example strings with
actual strings or null). Prepared v2 currently lacks a background field: null
means not recorded, never proven same background. Retain actual scientific
background interpretation in the source definitions, selection rationale and
assumptions. Differing construct/material/basis/denominator/unit bindings cannot
be pooled by asserting compatible. This is a bounded exact compatibility check,
not a general scientific ontology.

## Evidence and physical checks

Each evidence entry is exactly `{source_id, locator, quote, verification}` and
references a prepared pinned source. `verification` is `physical|self_attested`.
For `self_attested`, locator is nonempty text: a source-based AI visual reading
can be retained with explicit assumptions. It is visibly **not physically
matched**, regardless of actor identity. For `physical`, locator is a native
structured object and the adapter actually checks the quote at that location:

- UTF-8 TXT/CSV/TSV: `{kind: text_lines, first_line: 1, last_line: 1}`.
- DOCX paragraph: `{kind: docx_block, body_child_index: 1}`.
- PDF: `{kind: pdf_lines, physical_page: 1, first_line: 1, last_line: 1}`.

Reuse existing bounded DOCX/PDF readers; PDF needs the existing Poppler tools.
Line spans are positive, ordered and shorter than 40 lines. Unsupported physical
formats/locations fail rather than silently downgrade; explicitly choose
self-attested evidence when physical checking is unavailable. Quote agreement
establishes location/text consistency, never semantic entailment of a design,
unit, scientific comparability, or study identity. Agent agreement adds no truth
certification.

## Stages, scenarios and guarded R

Each request is exactly `{scenario_id, purpose: primary|sensitivity|descriptive,
inference: estimation|pooled}`. Request **exactly all prepared scenarios**; purpose
must equal their existing kind or descriptive. Primary and sensitivity cannot
be relabeled to each other. Report raw-statistic replay, source definition,
biological unit, scientific selection, source design versus actual per-scenario
sampling method, and requested inference separately, with ready/blocked/unknown
stages. Every selected comparison is checked; unselected records/source scope
remain in the unchanged prepared child.

A source-known blocked family with independent-group V cannot qualify as primary.
Complete evidenced matches use the existing `matched_blocks` backend and strict
full-V replay. Existing `assumed_block_correlation`, **including rho=0**, is
sensitivity only. Unsupported clustered/repeated/unknown designs remain
source-described gaps, not automatically independent groups. Known invalid
replication cannot be rescued by n changes. Pooled inference requires at least
two source-supported independent experiments, using explicit pairwise decisions;
two arbitrary study IDs, reports, DOIs or source files do not establish k.

`study_independence` is a list of exact objects:
`{study_ids: [id1,id2], status: supported_independent|unknown|same_experiment,
rationale: nonempty text, evidence: [EVIDENCE...]}`. It reuses the prepared study
identities; it does not create another experiment registry. Supply all selected
study pairs for supported inference, with empty list for a single study. Missing
pairs remain unknown gaps. Known statuses require pinned source evidence under
the same physical/self-attested rules; unknown can have empty evidence. Pair
order is irrelevant; duplicate or unrelated pairs fail. Unknown or same-experiment
pairs cannot qualify pooled inference or invoke the all-scenario R backend.
`independent_studies` is null when pair independence is unsupported; the separate
`declared_study_ids` list is never represented as an established independent k.
Even supported identity and independence remain attributed source interpretations.

`run` first validates the qualification again. Only when **all** scenarios have
`run_allowed=true` does it invoke unchanged `analyze.R` through
`Rscript --vanilla`, with explicit project library, current Python and a new
output directory. Descriptive or unsupported-variance requests never run a wrong
V. The unchanged R runner fits pooled models when there are at least two studies:
an estimation-only request then stays effect-qualified but cannot invoke R until
pooled inference is explicitly requested. This prevents an unrequested increase
in inference. Single-study output retains existing descriptive model labels.
