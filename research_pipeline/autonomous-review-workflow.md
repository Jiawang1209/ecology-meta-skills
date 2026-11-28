# Autonomous review controller

Use this shared route when the user delegates a complete review or unattended batch to the three skills. A source-only worker performs its assigned reading and stops; it does not become a controller. Existing search, extraction and analysis contracts remain unchanged.

## Scientific authority and scope

Record the user's question, constraints and intended deliverable. When autonomous analysis is delegated, the controller can make and version analyst decisions without requesting approval at each stage. Separate **user requirements**, **AI analyst decisions** and **source-reported facts**. State actor, reason, version and whether a decision precedes effect inspection. Do not set human approval/review fields for AI work. Existing `pending_researcher` search metadata describes absence of human approval, not an instruction to stop authorized AI work.

Create a concise project protocol and decision record before selecting results: review type (systematic review, update, supplied-materials corpus or pilot); question/estimand; eligibility; outcomes with definitions, native units/bases and direction; requested dimensions; search/source plan; report-to-experiment identity; extraction and comparison-selection rules; supported effect/variance/model route; missingness and conditional-adoption policy; domain appraisal; sensitivity scenarios; resource/retry bounds and delivery checks. The Agent writes these records and projects to existing strict formats; the researcher need not author JSON.

No project example is a universal extraction target. Do not substitute SOC, two arms, a fixed depth, final time, lowest positive dose or a fixed paper count for the user's question. With no template, design columns for this question and actual material. Explain unavoidable analyst choices, rather than silently importing a previous study's protocol. A new estimand, narrowed outcome or restriction requires a versioned amendment with scientific rationale; never select it to obtain significance or make the workflow pass.

## Discover before selecting

1. Inventory the actual bibliography and local originals/attachments; use supported search tools if required. Keep access failures distinct from scientific exclusions. A local-corpus task can proceed without online search; it must not become a claimed exhaustive systematic search.
2. From each report, discover native indicators/assays, eligible arms, backgrounds, summary levels, sampling times, strata/depths and units. Preserve concrete combinations that actually exist; do not create a Cartesian product of unrelated dimensions. Use all question-relevant combinations unless a prospective scientific restriction is explicit. A previously selected comparison list or historical Excel is not the discovery inventory.
3. Retain missing requested outcomes, source-not-read, unavailable, inspected-absent, unknown meaning, outside-scope and incompatible mappings as distinct conclusions. A successful JSON export does not establish discovery completeness. Have independent source-only readings check omissions as well as values, including captions, methods and attachments.
4. When targets have not already been independently discovered, start with the [source-first discovery workflow](source-discovery-workflow.md): freeze question definitions and original bytes before independent readers discover their own actual materials and targets. Only then use any target-based dual/adaptive handoff. Do not prefill selected targets as the discovery scope. For already source-verified inventories, freeze per-paper targets and scope before E/R dispatch; use the existing adaptive workflow under actual host capacity, not a universal worker count. Readers receive only their own neutral target definitions and originals; no historical values, selected answers or the other's interpretation. Stop/seal before comparison. A question-driven scope amendment creates a new version; preserve the first scope and readings.

Extraction and synthesis selection are separate. Extract the required times/doses even when the available covariance method supports only a subset in one fitted model. For an early-response question, the primary time can be early; late data remain secondary. All requested doses sharing a control remain in the evidence table; use the supported full V when eligible. Alternative times, doses, strata and papers from one experiment never inflate independent study count.

For long adaptive batches, the controller uses [batch runtime assurance](batch-runtime-workflow.md) around the existing dispatcher. Attach an explicit finite policy once, then resume via retained policy/history instead of creating a fresh budget. Preserve original project start, cumulative reservations/admissions, unknown launch occupancy and nullable actual telemetry. Existing host observations govern recovery; a deadline stops new grants, not running workers. Source-only readers remain outside controller authority.

## Resolve and continue without supervision

Compare coverage, then source identity and statistics, then numbers/geometry. Route discrepancies through independent source reinspection or a fresh adjudicator using the exact original scope. Save both readings and the actual reason for the selected coherent source set. Bound reinspection/retry/adjudication by the protocol and actual host resources. If evidence still cannot determine a value/meaning, mark the unresolved field, continue other targets and deliver the gap; do not loop indefinitely or ask the user to retype data.

Autonomy permits analyst interpretation; it does not invent a source fact. Keep Mean/median, SD/SE/CI, graph marks, units/denominators, design/sampled/analysed n, technical repeats and study families distinct. No default n; no SD borrowed from another table; no presumed boxplot mean. Author contact is optional supplementary evidence, not a prerequisite. Never contact others without explicit authorization.

The current executable analysis contract allows **conditional numerical n only in sensitivity**. A source-supported design interpretation using unchanged reported biological n can separately qualify for primary adoption under the existing design-variance route. Do not treat these as the same permission. Known technical repeats cannot become biological n under either branch.

Use supported methods on compatible pools. Current continuous ROM/MD, finite conversions, shared controls and complete-block routes do not imply support for binary effects, Hedges g, repeated-time joint models, arbitrary dependence or automatic bias correction. Preserve the requested estimand and complete its extraction, record the method gap, and run supported independent parts; do not silently replace the scientific question. Small k and unsupported designs remain visible. No-pool outputs are valid descriptive deliveries, not successful pooled analyses.

## Check the whole requested work

The optional thin `research_pipeline.run_contract` helper freezes the separate project protocol and evaluates a run against pinned source inventories, per-target dispositions, actual prepared packages and result identity. It does not dispatch Agents, read papers, replace source review or certify publication readiness. Consult `python3 -B -S -m research_pipeline.run_contract --help` and its subcommands; use fresh output directories.

```sh
python3 -B -S -m research_pipeline.run_contract freeze project-protocol.json --out frozen-project
python3 -B -S -m research_pipeline.run_contract evaluate frozen-project run-evidence.json --out run-evaluation
python3 -B -S -m research_pipeline.run_contract validate run-evaluation
```

The controller constructs protocol/evidence records, using existing source and observation/comparison IDs. Keep independently discovered targets distinct from final selected effects; explicitly account for every discovered target. Preserve the protocol receipt outside its directory. A structural coverage result is relative to the declared source-backed inventory, not proof that no item exists elsewhere in a paper or database. Model file/identity checking is not independent fitted-number replay.

### Controller record contract

The Agent constructs these records; the scientist supplies the research question/materials, not schema code. Use portable nonempty IDs. Do not add these keys to old search, V1 or analysis formats.

- Protocol `autonomous-run-protocol/1`: `question`, `actor:{type:AI,human_reviewed:false}`, `review_type:local_corpus|pilot|systematic_review`, `goals`, `scope`, and nonempty `selection_policy`, `missingness_policy`, `autonomous_authority`. Systematic review requires a nonempty query plan.
- Each goal: `{id,outcome,unit,requested_scope,effect_measure,inference,scenario_kind,model_method?}`. `requested_scope` maps arbitrary dimension names to allowed textual values; `{}` means every discovered matching target, not final-time/lowest-dose. `effect_measure` is the requested measure, including currently unsupported measures; do not substitute another. `inference` is `pooled|descriptive`, `scenario_kind` is `primary|sensitivity`; pooling requires explicit `model_method:REML|FE`. Distinct outcome/time/stratum/model questions use distinct goals. Every requested target must match one complete scenario to fulfil that goal; several unrelated subset fits cannot masquerade as one full analysis.
- `scope:{source_ids:[...],queries:[{id,text}]}`. Freeze after declaring current materials/query scope; newly found material creates a versioned amendment. All declared sources and queries are accounted for.
- Evidence `autonomous-run-evidence/1`: `protocol_sha256` (hash the saved frozen `protocol.json`), `sources`, `query_runs`, `dispositions`, `analyses`. External paths resolve from the evidence JSON; the evaluation copies a closed relative-path snapshot.
- Source: `{id,state,reason,path?,sha256?,inventory?}`. `state` is `checked|unknown|not_read`. Checked requires an actual source file/hash plus inventory `{path,sha256}`; unread/unknown sources cannot claim checked inventories. Unknown may close bounded work with limitations; not-read remains work.
- Inventory `autonomous-target-inventory/1`: `{source_id,complete,targets:[...]}` plus `schema_version`. A target is `{id,study_id,outcome,unit,dimensions:{dimension:value},locator,quote}`; IDs are globally unique. Retain actual source combinations, with one target for the intended source contrast, distinct from separate control/treatment extraction observation IDs. Discovery is a source-backed declaration to be independently checked, not proof from a Boolean.
- Disposition: `{target_id,status,reason,binding?}`. Status is `primary|sensitivity|descriptive|unsupported|unavailable|excluded`; primary/sensitivity require `{package_id,scenario_id,comparison_id,dimensions?}` binding. Declared outside-scope records still need a disposition. Source hashes, study/outcome/unit and recorded time/depth/arm labels/cohorts must agree with prepared data. For dimensions absent in the old schema, an explicit map is an analyst declaration with that limit, not new source proof.
- Analysis: `{id,path,results:{path,sha256}}`, where `path` is the existing validated prepared directory. Actual result question, scenario/comparison/study identities, k, supported status, finite fit and requested model/measure are checked. Only the retained result identity is replayed, not a new R fit.
- Query run: `{id,status,reason,artifact?}`; `complete` needs pinned actual artifact. `pending` remains work; `unavailable` can close bounded work with a disclosed gap. This counts declared query execution only: use existing capture validators for transport state, provenance and bounds; a bounded capture does not prove an exhaustive search.

Keep the external protocol/receipt hash separately. The CLI `freeze` and `evaluate` return directory paths; `validate` emits the recomputed receipt. Retain unchanged sources/first attempts. The helper intentionally does not parse policy prose as a scientific decision, authenticate coordinated re-pinning, discover hidden source targets, or certify formal-review sufficiency.

Before presenting a formal review claim, use [review methods assurance](review-methods-workflow.md) on the evaluated run. Reuse actual native captures, screening, report/source/experiment links and question-specific appraisal. Separate source qualification from appraisal adoption and systematic methods support; unfulfilled claims retain explicit gaps without requiring author replies or human sign-off.

Assess completion at three levels:

| Level | Completion evidence |
|---|---|
| Authorized work | All planned sources/queries and source discovery accounted for; every discovered target has a disposition; bounded remaining actions exhausted or explicitly deferred |
| Requested inference | The requested outcome, estimand, role and comparisons actually executed with supported variance and model; no sensitivity-only or k=1 result relabelled pooled primary |
| Scientific reporting | Search/selection counts from actual records; report→experiment mapping; supported domain appraisal; extraction/automation methods; missingness, assumptions, deviations and limitations; exact analysis input/code/outputs |

`unsupported` or `unavailable` can close an exhausted task with limitations, but does not fulfil a still-requested pooled inference. `not_read`, incomplete discovery and pending queries remain next actions. Do not describe task closure, AI agreement, receipts or checklist completion as proof of unbiased science, an exhaustive search or human validation.

Use existing validators for frozen search captures, screening registries, adaptive deep closure, V1 delivery/coverage, target correspondence and prepared analyses. Do not invent aggregate success by counting files or accepting unchecked flags. R models require actual execution, independent numeric checks and source/prepared/result lineage; retain warnings and failed scenarios.

## Deliver and reproduce

Deliver the question-specific research workbook first: definitions/units/bases, actual groups/time/strata, source statistics and separate estimates/analyst transformations, analysis role and concise remaining gaps. Show actual effects and independent studies separately. Follow an explicit non-Excel deliverable preference. Retain immutable originals/first drafts, selection/adoption/amendment records, source links, methods summary, executed code, session versions, results and code-generated figures.

Reopen/recalculate/render the saved workbook and check links against the actual files; independently check the requested scope and analysis. Reproduce the analysis after moving the complete package. State which checks ran versus native-application/runtime, unseen-paper accuracy or scientific assumptions that remain unverified. Routine unresolved source evidence does not require a user interruption; access/authority/resource limits still apply.

PRISMA-EcoEvo supplies ecological reporting items ([official extension](https://www.prisma-statement.org/ecoevo)); PRISMA2020 explains reporting automation/validation and all requested outcomes and selection rules ([explanation](https://pmc.ncbi.nlm.nih.gov/articles/PMC8005925/)). Apply relevant items to actual records. Neither guideline nor this helper certifies that an autonomous review is scientifically correct.
