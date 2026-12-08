#!/usr/bin/env python3
"""Build a deterministic, complete portable delivery without Git or third parties."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil


SKILL = 'skills/ecology-meta-extraction/'
# Exact reviewed resource inventory: additions require an explicit delivery update.
# Never recursively include work, tests, new scripts, or private source material.
SKILL_RESOURCES = (
    'SKILL.md',
    'agents/openai.yaml',
    'references/batch-workflow.md',
    'references/candidate-example.md',
    'references/counts-and-evidence.md',
    'references/data-contract.md',
    'references/adaptive-batch.md',
    'references/dual-agent-review.md',
    'references/ecology-coding.md',
    'references/figure-digitization.md',
    'references/real-paper-review.md',
    'references/review-bundle.md',
    'references/review-decisions.md',
    'references/reviewed-datasets.md',
    'references/supplement-contents.md',
    'references/supplements.md',
    'references/tabular-validation.md',
    'scripts/annotation_kits.py',
    'scripts/attachment_readers.py',
    'scripts/batch_collection.py',
    'scripts/batch_hostworker.py',
    'scripts/batch_jobs.py',
    'scripts/bounded_zip.py',
    'scripts/candidate_locations.py',
    'scripts/content_inventory.py',
    'scripts/delimited_reader.py',
    'scripts/delivery_check.py',
    'scripts/digitize.py',
    'scripts/direct_pdf_reader.py',
    'scripts/evaluation_context.py',
    'scripts/evaluation_graph.py',
    'scripts/evaluation_reference.py',
    'scripts/evidence_audit.py',
    'scripts/extraction.py',
    'scripts/figure_contract.py',
    'scripts/file_readings.py',
    'scripts/linkage.py',
    'scripts/local_zip_reader.py',
    'scripts/local_candidates.py',
    'scripts/local_candidate_sources.py',
    'scripts/local_tabular_proofs.py',
    'scripts/local_admission_transport.py',
    'scripts/review_bundle.py',
    'scripts/review_corrections.py',
    'scripts/review_decisions.py',
    'scripts/reviewed_dataset.py',
    'scripts/review_summary.py',
    'scripts/supplement_bundle.py',
    'scripts/supplement_candidates.py',
    'scripts/supplement_content_bundle.py',
    'scripts/supplement_contents.py',
    'scripts/supplement_discovery.py',
    'scripts/supplement_discovery_v11.py',
    'scripts/supplement_io.py',
    'scripts/supplement_registry.py',
    'scripts/supplements.py',
    'scripts/trusted_artifact_profiles.py',
    'scripts/xlsx_reader.py',
)
# Separate exact search family; do not extend the protected extraction inventory.
SEARCH_SKILL = 'skills/ecology-literature-search/'
SEARCH_RESOURCES = (
    'SKILL.md',
    'agents/openai.yaml',
    'references/search-workflow.md',
    'references/ris-import.md',
    'references/screening.md',
    'references/search-audit.md',
    'scripts/search_audit.py',
    'scripts/search_contract.py',
    'scripts/search_records.py',
    'scripts/epmc_search.py',
    'scripts/epmc_resume.py',
    'scripts/ris_parser.py',
    'scripts/ris_contract.py',
    'scripts/ris_import.py',
    'scripts/screening_contract.py',
    'scripts/screening_registry.py',
    'scripts/screening_decisions.py',
    'scripts/screening_bridge.py',
)
REVIEW_SKILL = 'skills/ecology-meta-review/'
REVIEW_RESOURCES = ('SKILL.md', 'agents/openai.yaml')
ANALYSIS_SKILL = 'skills/ecology-meta-analysis/'
ANALYSIS_RESOURCES = (
    'SKILL.md',
    'agents/openai.yaml',
    'references/analysis-input.md',
    'references/analysis-input-v2.md',
    'references/design-variance.md',
    'references/methods.md',
    'references/hedges-g.md',
    'scripts/prepare.py',
    'scripts/conversions.py',
    'scripts/shared_control.py',
    'scripts/design_variance.py',
    'scripts/analyze.R',
)
ANALYSIS_EXAMPLES = (
    'examples/meta-analysis/input.json',
    'examples/meta-analysis/synthetic-source.txt',
    'examples/meta-analysis/shared-input.json',
    'examples/meta-analysis/shared-source.txt',
    'examples/meta-analysis/smd-input.json',
    'examples/meta-analysis/smd-source.txt',
)
# Only these explicitly synthetic operational inputs are delivered.
SEARCH_EXAMPLES = (
    'examples/search-records/protocol.json',
    'examples/search-records/export.csv',
    'examples/epmc-search/protocol.json',
    'examples/search-ris/protocol.json',
    'examples/search-ris/export.ris',
    'examples/screening/run_demo.py',
)
LOCAL_RESOURCES = (
    'research_pipeline/search-resume-workflow.md',
    'research_pipeline/review_update.py',
    'research_pipeline/review-update-workflow.md',
    'research_pipeline/source_discovery.py',
    'research_pipeline/evidence_recovery.py',
    'research_pipeline/evidence-recovery-workflow.md',
    'research_pipeline/source-discovery-workflow.md',
    'research_pipeline/__init__.py',
    'research_pipeline/run_contract.py',
    'research_pipeline/review_methods.py',
    'research_pipeline/research_delivery.py',
    'research_pipeline/research-delivery-workflow.md',
    'research_pipeline/review-methods-workflow.md',
    'research_pipeline/scientific_readiness.py',
    'research_pipeline/scientific-readiness-workflow.md',
    'research_pipeline/autonomous-review-workflow.md',
    'research_pipeline/library_contract.py',
    'research_pipeline/local_library.py',
    'research_pipeline/library_triage.py',
    'research_pipeline/review_support.py',
    'research_pipeline/review_checks.py',
    'research_pipeline/review_workspace.py',
    'research_pipeline/review-workflow.md',
    'research_pipeline/target_table.py',
    'research_pipeline/target-table-workflow.md',
    'research_pipeline/raw_summaries.py',
    'research_pipeline/raw_units.py',
    'research_pipeline/raw_unit_tables.py',
    'research_pipeline/summary_tables.py',
    'research_pipeline/summary-table-workflow.md',
    'research_pipeline/pdf_tables.py',
    'research_pipeline/pdf-table-workflow.md',
    'research_pipeline/doctor.py',
    'research_pipeline/review_project.py',
    'research_pipeline/review-project-workflow.md',
    'research_pipeline/basic_xlsx.py',
    'research_pipeline/portable-runtime-workflow.md',
    'benchmarks/blind_validation.py',
    'benchmarks/scientific_behavior.py',
    'benchmarks/scientific-behavior/README.md',
    'benchmarks/blind-validation/README.md',
    'benchmarks/blind-validation/real-trial-20261207.md',
    'benchmarks/blind-validation/source-manifest.json',
    'benchmarks/blind-validation/latest-results.json',
    'research_pipeline/raw_design.py',
    'research_pipeline/raw-design-routing-workflow.md',
    'research_pipeline/raw-unit-analysis-workflow.md',
    'research_pipeline/experiment_batch.py',
    'research_pipeline/experiment-batch-workflow.md',
    'research_pipeline/analysis_compatibility.py',
    'research_pipeline/analysis-compatibility-workflow.md',
    'research_pipeline/legacy_assets.py',
    'research_pipeline/source-yield-workflow.md',
    'research_pipeline/figure_geometry.py',
    'research_pipeline/figure_geometry_io.py',
    'research_pipeline/figure_pick_assist.py',
    'research_pipeline/figure_pick_review.py',
    'research_pipeline/dual_agent_review.py',
    'research_pipeline/adaptive_project.py',
    'research_pipeline/adaptive_dispatch.py',
    'research_pipeline/batch_runtime.py',
    'research_pipeline/batch-runtime-workflow.md',
    'benchmarks/batch_runtime_stress.py',
    'research_pipeline/excel_export.py',
    'research_pipeline/excel_export.mjs',
    'research_pipeline/figure_sources.py',
    'research_pipeline/figure_context.py',
    'research_pipeline/figure-context-workflow.md',
    'benchmarks/adaptive_stress.py',
    'research_pipeline/figure-geometry-workflow.md',
)
SOURCE_FILES = tuple(sorted([SKILL + name for name in SKILL_RESOURCES]
                            + [SEARCH_SKILL + name for name in SEARCH_RESOURCES]
                            + [ANALYSIS_SKILL + name for name in ANALYSIS_RESOURCES]
                            + [REVIEW_SKILL + name for name in REVIEW_RESOURCES]
                            + ['benchmarks/evaluate_extraction.py',
                               'benchmarks/reference-contract.md',
                               'tests/fixtures/batch/contract.json', 'skills/README.md']
                            + list(SEARCH_EXAMPLES) + list(LOCAL_RESOURCES) + list(ANALYSIS_EXAMPLES)))

PORTABLE = """# Portable ecology meta-analysis skills

Keep this whole directory and its relative layout together. The skill entrypoint
is selected through `skills/README.md`. For starting a question/materials project
or resuming across stages, use `skills/ecology-meta-review/SKILL.md` and
`research_pipeline/review-project-workflow.md` (`review_project.py init/status`).
This thin project pointer does not create scientific records or imply completion.
For a requested final report over an existing validated methods package, use
`research_pipeline/research-delivery-workflow.md` and `research_delivery.py build/validate`.
Keep the whole closed delivery together; native claims and unknown denominators
remain authoritative. Report generation is not scientific approval or an R refit.
Use `skills/README.md`: `skills/ecology-literature-search/SKILL.md`
for protocols and bibliographic metadata, or `skills/ecology-meta-extraction/SKILL.md`
for supplied papers/attachments. Each skill has `agents/openai.yaml` host metadata. Give the entrypoint to your skill-capable host or follow it manually.
For evidence-backed continuous treatment/control analysis, use
`skills/ecology-meta-analysis/SKILL.md`. Its Python preparation supports ROM/MD and v1 independent-group Hedges g (SMD),
with an explicit R/metafor runner. Keep prepare.py and all v2 companion modules
together. R and its
packages are external dependencies; install them in a project library, then use
`Rscript --vanilla .../analyze.R PREPARED NEW_OUTPUT --library LIBRARY`.
Read `skills/ecology-meta-analysis/references/hedges-g.md` for exact gamma correction,
LS variance and SMD boundaries. SMD retains one native outcome/unit per input;
paired, repeated, clustered, shared-control and block SMD, including v2, remain unsupported.
The included `examples/meta-analysis/input.json`, `shared-input.json` and `smd-input.json` are
synthetic, not research data. V1 selects one contrast per study per scenario.
V2 adds explicit same-time/depth independent treatment arms sharing one identical
control, full sampling V, same-basis concentration scaling and identified mean
CIs. Read `skills/ecology-meta-analysis/references/analysis-input-v2.md` for exact
scope and inference assumptions. General clustered/repeated-time and
arbitrary correlated effects remain unsupported. Verified complete matched blocks
and explicitly hypothetical block-correlation sensitivities use the optional
design-variance.md route and design_variance.py; assumed rho is never empirical
covariance or automatic primary use. Conditional n is sensitivity-only.
Copying only the skill folder is not a complete installation: B4 uses the sibling
`benchmarks/evaluate_extraction.py`. This delivery needs no Git checkout/history.
It does not install or activate a skill globally.

Use Python 3.9+ (Python itself and external dependencies are not bundled). Core
record, batch and evaluation commands use the standard library. Image operations
require optional Pillow; PDF reading/rendering requires installed Poppler tools
such as pdftotext, pdfinfo and pdftoppm. Missing optional readers remain explicit
limitations; this bundle does not install packages or invoke models.
New direct PDF runs require the actual matching interpreter and fixed-resolver
Poppler binary paths, bytes, hashes and versions; movement does not rebind them.
Supplied local ZIPs use local_zip_reader.py for source-only lineage and explicitly
selected physical leaves including PDF. Keep each whole inventory/run; inventory alone is partial.
Selected PDF members use the same frozen interpreter/Poppler binding as direct PDFs.
Archive integrity and physical reading do not establish scientific classification or completeness.

From the bundle directory, for example:

```sh
python3 skills/ecology-meta-extraction/scripts/extraction.py init draft.json --question "Your research question"
python3 skills/ecology-meta-extraction/scripts/extraction.py validate draft.json --check-files
python3 skills/ecology-meta-extraction/scripts/batch_jobs.py --help
python3 benchmarks/evaluate_extraction.py --help
```

Absolute script paths also work from another directory. Store research inputs and
outputs separately. This bundle includes no papers, private datasets or test suite.
`benchmarks/reference-contract.md` and the explicitly synthetic vocabulary fixture
`tests/fixtures/batch/contract.json` support links in the batch workflow. Its link
to `docs/superpowers/plans/2026-11-04-v3.4-batch-evaluation.md` is an omitted
historical development checklist, not an operational prerequisite.
The raw-format development validator `benchmarks/validate_tabular_attachments.py`
referenced in `references/tabular-validation.md` is not included and requires the
original repository; extraction, attachment readers, candidates and B4 evaluation
remain available in this bundle.
`bundle-manifest.json` lists every delivered payload's relative path, SHA256 and
byte count (excluding the manifest itself). Source code bytes are preserved.

Python checks structure, provenance and replay. AI reads/interprets supplied
materials and must preserve unknowns, evidence and review scope. AI agreement,
passing validation or a synthetic test never establishes human_reviewed status,
independent human reference data, scientific correctness or analysis readiness.
Actual human review remains human-only. With delegated authority, the controller may make versioned AI analyst protocol decisions through `research_pipeline/autonomous-review-workflow.md`; human metadata remains truthful. The optional run contract checks declared scope/actual artifacts, not scientific certification.

## Supplied local materials and concise review

The exact local-inventory/triage dependency set is included under
`research_pipeline/`. From this bundle root, run
`python3 -B -S -m research_pipeline.local_library scan --help` and
`python3 -B -S -m research_pipeline.library_triage --help`.
The separate mapping module is not included. Inventory/triage only classify
captured file hints and verify optional source hashes; they do not read papers
or assign scientific identity. No metadata files are deleted.

For an existing source-bound V1 extraction, use
`python3 skills/ecology-meta-extraction/scripts/review_summary.py INPUT --out NEW_DIRECTORY`.
An absolute script path works from another directory with `-B -S`.
This provisional view distinguishes reported means, separate central values,
coverage-only records and explicitly supplied figure estimates. It does not
align historical Excel rows, calculate effect sizes or grant acceptance.
The focused instructions are `references/real-paper-review.md` within the
extraction skill. For a researcher handoff, use its research-table-first rules:
organize the supplied template/target units and actual group levels with the
host spreadsheet tools; this provisional CLI view is supporting evidence, not
an automatic project-table mapper. Optional figure inputs require Pillow and remain unlinked
unless a separate existing linkage workflow establishes scientific context.

## Search and bibliography route

Source-bound review forms and scoped identity/conflict questions are optional
host workflows under `research_pipeline/`. Read `research_pipeline/review-workflow.md`.
From this whole bundle root:

```sh
python3 -B -S -m research_pipeline.review_checks --help
python3 -B -S -m research_pipeline.review_workspace --help
```

Direct forms return annotations/correction proposals without changing original
values. Candidate forms append through the existing review ledger; use its
materialize/export commands for new data versions. Blank actions remain pending.
External researcher records are declarations, not authenticated identities.
Registered historical closures remain byte-pinned. The current extraction CLI
also supports apply-shared INPUT ASSIGNMENTS --out NEW_FILE for explicitly
scoped descriptions. Read the real-paper guide before use; it does not broadcast
statistics, resolve conflicting values or confer scientific approval.

## Search and bibliography commands

Raw spreadsheet data and legacy Word figures have a separate source-yield route:
`research_pipeline/source-yield-workflow.md`. Raw summaries preserve exact cell
memberships and remain researcher-derived; conditional SE is not an author SE,
and selected row count is not analysed_n. Legacy conversion requires an explicit
existing LibreOffice backend, a disposable profile and original/derived pins;
the binary is not bundled or installed. Validating retained outputs never runs
a saved converter. No original author field is overwritten.

Complete direct DOCX biological-unit records have a bounded optional bridge:
`research_pipeline/raw-unit-analysis-workflow.md`. It requires source-supported
experimental-unit interpretation plus exact full membership, keeps design n,
observed members, analysis-adopted biological n and author-model n separate,
and recomputes same-unit sums before SD. Each outcome/measure uses the existing
v2 engine with one canonical shared control and its full sampling V. Move the
whole outer package to replay original cells through prepared effects; validating
only the prepared child does not validate raw-unit adoption. Author contact is
optional evidence. This route does not upgrade old descriptive raw summaries.

For explicit report-to-experiment linkage and replayable multi-experiment batches,
read `research_pipeline/experiment-batch-workflow.md`. It retains every source
package, requires source-evidenced canonical identities and pairwise independence,
deduplicates exact repeated physical observations, and namespaces local IDs.
Batch spec v1 keeps strict native compatibility. For explicit question-scoped
source descriptor mappings and supported exact mg/g/kg projections, use batch
spec v2 and `research_pipeline/analysis-compatibility-workflow.md`. Unknown
required facts stay pending; incompatible/pending candidates cannot be selected.
Both routes use the unchanged v2 shared-control/full-V engine.
Move and validate the whole batch outer manifest, not only its prepared child.

For new autonomous analyses, assess the prepared v2 package and attributed source
decisions through `research_pipeline/scientific-readiness-workflow.md` first.
Its closed qualification package replays definition, biological-unit, selection,
actual design/full-V and requested inference checks. Use its guarded R entry
point; a raw analysis-ready flag alone is insufficient. Older CLIs remain valid.

```sh
python3 -B -S -m research_pipeline.raw_summaries --help
python3 -B -S -m research_pipeline.raw_units --help
python3 -B -S -m research_pipeline.experiment_batch --help
python3 -B -S -m research_pipeline.legacy_assets --help
```

For horizontal/vertical geometry with separately declared statistical identities,
see `research_pipeline/figure-geometry-workflow.md`. The geometry package
retains the original source, crop, selections and replayable estimates.

```sh
python3 -B -S -m research_pipeline.figure_geometry_io --help
python3 -B -S -m research_pipeline.figure_pick_assist --help
python3 -B -S -m research_pipeline.figure_pick_review --help
python3 -B -S -m research_pipeline.dual_agent_review --help
python3 -B -S -m research_pipeline.adaptive_project --help
python3 -B -S -m research_pipeline.adaptive_dispatch --help
python3 -B -S -m research_pipeline.excel_export --help
python3 -B -S -m research_pipeline.figure_sources --help
python3 -B -S -m research_pipeline.figure_context --help
```

For PDF/DOCX image objects and exact text locations, see
`research_pipeline/figure-context-workflow.md`. PDF preparation requires actual
installed Poppler tools; it preserves full page renders as well as
embedded media. DOCX package media are preserved with physical body locations.
Embedded objects are not necessarily complete published figures. Semantic
visual/text readings are supplied by the host Agent and sealed separately;
comparison and moved validation do not invoke models or saved backends. Image
semantic evidence requires optional Pillow for bounded actual decoding; source
preparation and text-only context operations do not. Keep
unknown roles and one-sided panels explicit. OCR and image extraction from
XLSX/PPTX are outside this route; old DOC conversion remains a declared derived
input through the existing legacy workflow. No automatic author-statistic or
Excel row is generated merely by extracting an image.

Research-table-first handoff is guided by references/real-paper-review.md.
The fixed eight-sheet evidence exporter does not itself produce that project
table. Unified Excel export reads validated dual selections and retains source/evidence
copies beside results.xlsx. Optional rendering uses an actual host-provided
Node.js and @oai/artifact-tool runtime, passed as --node/--modules
or ECOLOGY_XLSX_NODE/ECOLOGY_XLSX_MODULES. The basic value-only XLSX backend works
without Node; use --backend basic, then validate saved cells and links. Use
python3 -B -S -m research_pipeline.doctor --json for read-only capability inventory.
Basic export does not claim rendering, recalculation or native Excel behavior.
This bundle does not include or install
that external renderer dependency. Validation uses Python standard library;
geometry evidence replay additionally requires Pillow. See the unified Excel
section of references/dual-agent-review.md in the extraction skill.

## Bibliographic commands

For supplied known papers and explicit report/study links, use
`skills/ecology-literature-search/references/search-audit.md`. The offline
`search_audit.py recall`/`identity` commands copy their evidence and retain a
portable input; rerunning that input creates a new audit without provider access.
For an ordered target table with unknown cells retained, read
`research_pipeline/target-table-workflow.md` and run
`python3 -B -S -m research_pipeline.target_table --help`.
The table tool projects source-bound values to CSV/JSON and replays its copied
inputs; researcher-facing Excel follows the existing workbook handoff. It does
not infer field equivalence, convert statistics or establish analysis readiness.

Search protocol freezing, canonical CSV/RIS import and all search replay commands
use Python 3.9+ standard-library modules. They do not require Pillow or Poppler.
Only `epmc_search.py search` uses the network through its fixed Europe PMC API;
`validate` replays retained packages offline and needs no provider access. RIS
manual intake does not fetch URLs or full text. This bundle includes no model or
agent execution service. A supplied local paper can go directly to extraction
without a search, DOI or download-history prerequisite.

The five inputs under `examples/search-records`, `examples/epmc-search` and
`examples/search-ris` are explicitly synthetic engineering inputs, not actual
vendor exports, completed research strategies or scientific validation data.
From this whole bundle, create an output parent and choose new output directories:

```sh
mkdir -p work/search-demo
python3 skills/ecology-literature-search/scripts/search_records.py freeze-protocol examples/search-records/protocol.json --out work/search-demo/protocol
python3 skills/ecology-literature-search/scripts/search_records.py import-csv --protocol work/search-demo/protocol/protocol.json --query-id q1 --source examples/search-records/export.csv --out work/search-demo/csv
python3 skills/ecology-literature-search/scripts/search_records.py validate work/search-demo/csv
python3 skills/ecology-literature-search/scripts/ris_import.py import --protocol examples/search-ris/protocol.json --query-id q1 --source examples/search-ris/export.ris --out work/search-demo/ris
python3 skills/ecology-literature-search/scripts/ris_import.py validate work/search-demo/ris
python3 skills/ecology-literature-search/scripts/epmc_search.py search --protocol examples/epmc-search/protocol.json --query-id ecology-bounded --out work/search-demo/epmc
python3 skills/ecology-literature-search/scripts/epmc_search.py validate work/search-demo/epmc
```

Keep every whole output and its returned external SHA receipt. After moving a
package, add `--expected-sha256 EXTERNAL_SHA` to its validation command. Search
scripts use ordinary script-directory sibling imports; absolute script paths
work from unrelated directories with `python3 -B -S`. No PYTHONPATH, Git checkout,
network or site packages are needed for offline replay. Preserve raw/protocol
bytes, failures, unknown search times and repeated occurrences. Coverage remains
bounded/manual. Missing/paywalled full text remains explicit; supplied screening
decisions retain actor/layer/origin and reading declarations. Import/validation
does not create human review, report/study identity, scientific accuracy or
analysis readiness.

Registry duplicate hints, explicit screening checkpoints and immutable B1
handoffs are documented in `skills/ecology-literature-search/references/screening.md`.
The handoff seals declarations; separate current B1 init actually verifies and
freezes sources and dependencies. Keep both outputs and their external receipts.
From this complete layout, the invented engineering-only example runs locally:

```sh
python3 -B -S examples/screening/run_demo.py --out /absolute/new-screening-demo
```

This example invokes no model. Its metadata_inventory job validates engineering
admission and provenance only, with no claim of scientific extraction accuracy.
"""


def source_bytes(root, relative):
    """Reject links in every selected resource path before reading regular files."""
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError('Symlink source forbidden: ' + relative)
    if not path.is_file():
        raise ValueError('Missing mandatory source: ' + relative)
    return path.read_bytes()


def build_bundle(out):
    """Reserve a new destination; remove our output on any failed construction."""
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise ValueError('Output already exists: ' + str(out))
    root = Path(__file__).resolve().parents[1]
    # Read the entire bounded inventory before creating any output directory.
    files = {name: source_bytes(root, name) for name in SOURCE_FILES}
    files['PORTABLE.md'] = PORTABLE.encode('utf-8')
    manifest = dict(schema_version='skill-bundle/1', files=[
        dict(path=name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
        for name, data in sorted(files.items())])
    files['bundle-manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2)
                                     + '\n').encode('utf-8')
    out.parent.mkdir(parents=True, exist_ok=True)
    # mkdir is exclusive even if another process created the destination after
    # our initial check. Never merge into or replace an existing output.
    try:
        out.mkdir()
    except FileExistsError:
        raise ValueError('Output already exists: ' + str(out)) from None
    try:
        for name, data in sorted(files.items()):
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    except BaseException:
        shutil.rmtree(out)
        raise
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True,
                        help='New directory for the complete portable bundle')
    args = parser.parse_args()
    try:
        out = build_bundle(args.out)
    except (OSError, ValueError) as exc:
        parser.exit(1, str(exc) + '\n')
    print('Built portable bundle: ' + str(out))


if __name__ == '__main__':
    main()
