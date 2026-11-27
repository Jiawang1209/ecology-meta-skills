# Explicit scientific compatibility for a question

This optional layer checks **attributed analyst decisions** against validated
raw-unit packages and a stated analysis question. It does not infer scientific
identity from labels, unit strings, paper names, effect size arithmetic or AI
agreement. A quote is physical evidence of source text; matching it does not
certify the analyst's interpretation. Recipe labels and adoption declarations
are retained native metadata, themselves prior analyst interpretations rather
than authenticated source facts. Keep those distinct from a controller's
canonical source-descriptor mappings and from the resulting compatibility state.

Use `experiment_batch.assemble(registry, spec, out)` and `validate(manifest)` as
in the [batch guide](experiment-batch-workflow.md). `analysis_compatibility.assess(policy,
packages, question)` is the internal callable decision interface; `packages` is
the validated raw-package mapping returned by `experiment_batch._packages`.
There is no second model, ontology, external resource lookup or automatic unit
factor guess. Always validate the **outer** manifest before analysis.

## Exact versioned schema

`experiment-batch-spec@1` retains its exact native-label/unit/context gate and
byte-identical outputs. To use this layer change `schema_version` to
`experiment-batch-spec@2` and add the single inline `compatibility` object below.
Every other batch field, explicit arm selection, identity and independence rule
is unchanged. No external policy path is accepted. The outer artifact version is
`experiment-batch@2`; it contains the original inline spec, replayed decisions in
`mapping.json` and a compact retained disposition for each candidate in
`dispositions.json`. The same artifact inventory and strict prepared v2 child
apply. Full source packages remain closed and portable.

All objects have exactly the listed keys. This illustrative shape uses one
candidate; supply each field for each actual candidate and physical evidence
from that candidate's own report. Placeholder descriptions are not source facts.

```json
{
  "schema_version": "analysis-compatibility@1",
  "decision": {"actor_type": "AI", "actor": "analyst identifier", "date": "2026-11-27", "version": "1"},
  "target": {
    "pool_id": "dry_root_mass",
    "unit": "g",
    "dimensions": {
      "construct": {"required": true, "value": "root_mass", "rationale": "Question estimates root mass response"},
      "material": {"required": true, "value": "roots", "rationale": "Only the specified organ/material"},
      "mass_basis": {"required": true, "value": "dry", "rationale": "Dry mass target"},
      "denominator": {"required": true, "value": "per_plant", "rationale": "Individual plant target"},
      "measurement_level": {"required": true, "value": "individual_biological_unit", "rationale": "Sample SD must describe biological units"},
      "counting_unit": {"required": true, "value": "one_plant", "rationale": "Source supports one plant for each counted unit"},
      "time": {"required": true, "value": "specified_harvest", "rationale": "Question defines the relevant harvest"},
      "depth": {"required": false, "value": null, "rationale": "Whole-root harvest target explicitly does not stratify soil depth"},
      "design_scope": {"required": true, "value": "controlled_growth", "rationale": "Question is limited to this design scope"}
    }
  },
  "candidates": [
    {
      "report_id": "report_A", "outcome_id": "root_mass",
      "rationale": "Explain applicability to the question and source scope",
      "fields": {
        "construct": {"source_value": "Native source outcome label", "value": "root_mass", "rationale": "Explain source definition correspondence", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact source text supporting the definition"}]},
        "material": {"source_value": "roots", "value": "roots", "rationale": "Explain organ/material mapping", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text containing roots"}]},
        "mass_basis": {"source_value": "dry mass", "value": "dry", "rationale": "Explicit dry basis", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text containing dry mass"}]},
        "denominator": {"source_value": "per plant", "value": "per_plant", "rationale": "Native normalization means one plant", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact normalization source text"}]},
        "measurement_level": {"source_value": "Native adoption measurement_level", "value": "individual_biological_unit", "rationale": "Explain the SD measurement level", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact unit-measurement source text"}]},
        "counting_unit": {"source_value": "Native adoption counting_unit", "value": "one_plant", "rationale": "Explain which biological unit is counted", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact unit-counting source text"}]},
        "time": {"source_value": "Native experiment time", "value": "specified_harvest", "rationale": "Explain source time mapping", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact harvest source text"}]},
        "depth": {"source_value": null, "value": null, "rationale": "Source depth is unknown; question explicitly does not require depth", "evidence": []},
        "design_scope": {"source_value": "controlled growth", "value": "controlled_growth", "rationale": "Explain experimental applicability", "evidence": [{"report_id": "report_A", "source_id": "methods", "locator": {"kind": "docx_block", "body_child_index": 1}, "quote": "Exact physical source text containing controlled growth"}]}
      }
    }
  ]
}
```

The nine dimensions are mandatory keys. Construct, material, mass basis,
denominator, measurement level and counting unit must be required. For a
non-mass outcome explicitly document an applicable non-mass basis; do not leave a
required fact unknown to obtain compatibility. Time, depth and design scope can
be nonrequired only with a nonempty question-specific rationale and null target
value. No global final-harvest, lowest-dose, organ or outcome defaults exist.
All targets of required dimensions must be known nonempty canonical descriptors.
Actor type is `AI` or `human`; actor/date/version and every rationale are nonempty.
IDs follow the existing bounded portable ID grammar.

Each `fields` entry has exactly `source_value`, `value`, `rationale`, `evidence`.
A resolved known mapping requires both nonempty strings and 1–100 physically checked
evidence records from its own report, using the existing four native locator
kinds. For construct, denominator, measurement level, counting unit, time and
depth, `source_value` must match the corresponding native outcome label,
outcome normalization, raw adoption measurement/counting declarations or experiment
time/depth **exactly**. For material, mass basis and design scope it must occur
literally in at least one matched physical quote. These are binding checks;
relevance and interpretation remain the attributed analyst's responsibility.
Do not use arbitrary source words as evidence for unsupported scientific meanings.

Unknown source descriptors use `source_value=null`, `value=null`, `evidence=[]`
and an explanatory rationale. A known source descriptor with unresolved canonical
interpretation keeps its nonempty source value and physical evidence but uses
`value=null`; it also stays pending when required. Exact explicit missing-state descriptors
`unknown`, `unresolved`, `not reported`, `not_reported` in either source or canonical values also stay pending when
required, even if someone fills an unknown source's canonical value. Those missing-state descriptors cannot be required target values. Do not invent a
measurement level from a unit name or row count. Distinct source unit words
(e.g. one plant per pot versus one plant) can map to the same canonical unit
**only through an explicit source-supported interpretation**; words alone do not
force universal rejection or establish equivalent n. Raw-unit roster completeness,
same-unit component operations, biological n and sample SD qualification still
must pass the existing raw validator first.

There are two small exact-category guards against contradictory aliases:
`mass_basis` source descriptors `fresh`, `fresh mass`, `fresh_mass` require
canonical `fresh`; `dry`, `dry mass`, `dry_mass` require canonical `dry`.
`denominator` descriptors `per plant`, `per_plant` require `per_plant`, and
`per area`, `per_area` require `per_area`. A contradictory mapping raises an
error rather than laundering fresh into dry or plant into area. These are exact,
case-sensitive declared-category aliases, **not keyword search or automatic
classification of arbitrary source prose**. Other native descriptor wording
requires explicit analyst mapping and review; this bounded helper cannot detect
all misleading or unsupported scientific interpretations. It has no paper,
outcome or organ whitelist and no general semantic entailment checker.

## Decisions, selection and numerical projection

Each candidate is unique by `(report_id, outcome_id)`. Known unequal canonical
values for a required dimension produce `incompatible`; an unknown required fact
produces `pending`. If a known incompatibility and an unknown coexist,
`incompatible` takes precedence while every field reason remains visible.
`compatible` requires all required dimensions to agree with the question and an
explicitly supported unit projection. Nonrequired field decisions record
`not_required` plus the question rationale; actual native values remain retained.
Time/depth variation is allowed only across independently supported experiments;
reports within one experiment must retain identical native time/depth context,
even when they would otherwise deduplicate. The existing engine's same-cohort
context safeguards are unchanged.

Canonical repeated arms must agree in both native physical observations/statistics
and projected analysis Mean/SD/n/unit before any comparison is deduplicated.
Identical native numbers with contradictory unit declarations cannot hide a
projection conflict as a duplicate, regardless of report selection order.
Existing conservative cross-file identity restrictions still apply.

Only explicit batch selections enter analysis; every selected report/outcome must
have a `compatible` candidate. Missing, `pending` or `incompatible` selections
raise before publishing output. Other candidate decisions and all source records
remain in the package. There is no implicit dose, time or outcome choice.
The target pool is an analyst-defined scientific scope, never a truth certificate.

The target unit must be known: the same four exact missing-state descriptors
(`unknown`, `unresolved`, `not reported`, `not_reported`) are rejected as target
units. If a native measurement unit is one of those declarations, its projection
is `pending` with a null factor and the candidate stays pending unless a known
scientific incompatibility takes precedence. An identical missing-unit string
never establishes identity or a numerical conversion. These finite exact
declarations add no keyword classifier or general unit ontology. Nonstandard
but known exact unit strings remain supported for identity projection.

Known units may remain identical, or use **only** exact
same-basis mass scales `mg`, `g`, `kg`. Supported factors range from `0.000001` to
`1000000`; no generic concentration, molar, area, mass-basis or denominator
conversion is guessed. Different unsupported units give `incompatible`, even
when they might be scientifically convertible by a future explicitly implemented
conversion. Numerical convertibility never bypasses the scientific fields.

The thin projection multiplies the native Decimal group mean and sample SD by
the same positive factor, then uses the existing finite float adapter. Biological
n and native group summaries/SD/units, original outcomes, component definitions,
measurement/counting declarations and native times/depths remain retained. Only
analysis display outcome/unit and normalized Mean/SD are projected; explicit
transformation notes retain the factor and pool. Effects and the **entire**
sampling V are computed by the unchanged v2/shared-control engine. For a uniform
scale change ROM and its full V are invariant; MD scales by the factor and full
V by its square. Unsupported scientific basis changes cannot be implemented as
numerical rescaling.

The outer validator rereads copied physical sources and regenerates native raw
statistics, descriptor decisions, projections, input, dispositions and the prepared
child. Editing a decision or normalized number and rehashing output does not
bypass replay. Consistent rewriting of all source declarations creates a different
internally valid artifact; hashes are replay pins, not signatures or external
scientific truth authentication. Limits: at most 10,000 candidate decisions,
1–100 physical evidence records per known field, plus existing JSON/source and
batch bounds. These synthetic engineering checks are not independent empirical
validation of scientific compatibility judgments.
