"""Portable delivery checks using synthetic inputs, never real-paper accuracy."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / 'tools/build_skill_bundle.py'
SKILL = Path('skills/ecology-meta-extraction')
EVALUATOR = Path('benchmarks/evaluate_extraction.py')
OPERATIONAL_REFERENCES = (Path('benchmarks/reference-contract.md'),
                          Path('tests/fixtures/batch/contract.json'))
SEARCH_SKILL = Path('skills/ecology-literature-search')
LOCAL_ADDITIONS = tuple(Path(name) for name in (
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
))
# Independent exact expected additions; not read from the builder under test.
SEARCH_ADDITIONS = tuple(Path(name) for name in (
    'skills/ecology-literature-search/scripts/epmc_resume.py',
    'skills/README.md',
    'skills/ecology-literature-search/SKILL.md',
    'skills/ecology-literature-search/agents/openai.yaml',
    'skills/ecology-literature-search/references/search-workflow.md',
    'skills/ecology-literature-search/references/ris-import.md',
    'skills/ecology-literature-search/scripts/search_contract.py',
    'skills/ecology-literature-search/scripts/search_records.py',
    'skills/ecology-literature-search/scripts/epmc_search.py',
    'skills/ecology-literature-search/scripts/ris_parser.py',
    'skills/ecology-literature-search/scripts/ris_contract.py',
    'skills/ecology-literature-search/scripts/ris_import.py',
    'skills/ecology-literature-search/scripts/screening_contract.py',
    'skills/ecology-literature-search/scripts/screening_registry.py',
    'skills/ecology-literature-search/scripts/screening_decisions.py',
    'skills/ecology-literature-search/scripts/screening_bridge.py',
    'skills/ecology-literature-search/references/screening.md',
    'skills/ecology-literature-search/references/search-audit.md',
    'skills/ecology-literature-search/scripts/search_audit.py',
    'examples/screening/run_demo.py',
    'examples/search-records/protocol.json',
    'examples/search-records/export.csv',
    'examples/epmc-search/protocol.json',
    'examples/search-ris/protocol.json',
    'examples/search-ris/export.ris',
))
REVIEW_ADDITIONS = tuple(Path(name) for name in (
    'skills/ecology-meta-review/SKILL.md',
    'skills/ecology-meta-review/agents/openai.yaml',
))
ANALYSIS_ADDITIONS = tuple(Path(name) for name in (
    'skills/ecology-meta-analysis/references/hedges-g.md',
    'examples/meta-analysis/smd-input.json',
    'examples/meta-analysis/smd-source.txt',
    'skills/ecology-meta-analysis/SKILL.md',
    'skills/ecology-meta-analysis/agents/openai.yaml',
    'skills/ecology-meta-analysis/references/analysis-input.md',
    'skills/ecology-meta-analysis/references/analysis-input-v2.md',
    'skills/ecology-meta-analysis/references/design-variance.md',
    'skills/ecology-meta-analysis/references/methods.md',
    'skills/ecology-meta-analysis/scripts/prepare.py',
    'skills/ecology-meta-analysis/scripts/conversions.py',
    'skills/ecology-meta-analysis/scripts/shared_control.py',
    'skills/ecology-meta-analysis/scripts/design_variance.py',
    'skills/ecology-meta-analysis/scripts/analyze.R',
    'examples/meta-analysis/input.json',
    'examples/meta-analysis/synthetic-source.txt',
    'examples/meta-analysis/shared-input.json',
    'examples/meta-analysis/shared-source.txt',
))




def pin(root, relative, **extra):
    data = (root / relative).read_bytes()
    return dict(path=relative, sha256=hashlib.sha256(data).hexdigest(),
                bytes=len(data), **extra)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, sort_keys=True) + '\n', encoding='utf-8')


def payload(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob('*') if p.is_file()}


class SkillBundleTests(unittest.TestCase):
    def test_moved_smd_example_prepares_and_replays_without_site(self):
        import csv
        built = self.build(self.base / 'smd-bundle')
        moved = self.base / 'moved-smd-bundle'
        shutil.move(built, moved)
        script = moved / 'skills/ecology-meta-analysis/scripts/prepare.py'
        prepared = self.base / 'smd-prepared'
        result = subprocess.run([sys.executable, '-B', '-S', str(script),
            str(moved / 'examples/meta-analysis/smd-input.json'), '--out', str(prepared)],
            cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # Replay after both the bundle and prepared package move a second time;
        # source paths in original input no longer exist.
        shutil.rmtree(moved / 'examples')
        relocated = self.base / 'relocated-smd-prepared'
        shutil.move(prepared, relocated)
        checked = subprocess.run([sys.executable, '-B', '-S', str(script), 'validate', str(relocated)],
            cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        with (relocated / 'effects.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertTrue(rows)
        self.assertTrue(all(r['measure'] == 'SMD' and r['effect_unit'] == 'dimensionless SD units' for r in rows))
        self.assertTrue((moved / 'skills/ecology-meta-analysis/references/hedges-g.md').is_file())

    def test_moved_batch_runtime_replays_complete_sidecar_receipts_without_original_paths(self):
        from test_batch_runtime import BatchRuntimeTests
        fixture=BatchRuntimeTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        p=fixture.attached();g=fixture.g();a=g.reserve_next(p,dict(host_limit=2,external_active=0,configured_limit=None,resource_limit=None,source='test slots',observed_at='2026-11-28T00:00:00Z'))['payload']
        from research_pipeline import adaptive_project
        adaptive_project.bind(p,a['attempt_id'],'host:actual')
        g.record_usage(p,fixture.telemetry(p,a,total_tokens=7,cost=dict(amount='0.10',currency='USD')))
        result=self.base/'relocated-project';shutil.copytree(p.parent,result);shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'runtime-bundle');moved=self.base/'moved-runtime-bundle';bundle.rename(moved)
        before=payload(result)
        script="import sys,json;sys.path.insert(0,sys.argv[1]);from research_pipeline import batch_runtime as b;print(json.dumps(b.status(sys.argv[2],deep=True)))"
        run=subprocess.run([sys.executable,'-B','-S','-c',script,str(moved),str(result)],cwd=self.cwd,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        report=json.loads(run.stdout)
        self.assertEqual(report['admissions'],1);self.assertEqual(report['usage']['complete_total_tokens'],7)
        self.assertEqual(payload(result),before)

    def test_moved_review_methods_replays_without_originals_or_site(self):
        from test_review_methods import MethodsTests
        fixture=MethodsTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.qualified_pool();expected=fixture.assess();result=self.base/'moved-methods'
        shutil.copytree(fixture.root/'methods',result);shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'methods-bundle');moved=self.base/'moved-methods-bundle';bundle.rename(moved)
        before=payload(result)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.review_methods','validate',str(result/'manifest.json')],cwd=moved,env=self.env,capture_output=True,text=True,timeout=60)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertEqual(json.loads(run.stdout),expected);self.assertEqual(payload(result),before)

    def test_moved_scientific_qualification_replays_without_originals_or_site(self):
        from test_scientific_readiness import ReadinessTests
        fixture=ReadinessTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        expected=fixture.assess();result=self.base/'moved-qualification'
        shutil.copytree(fixture.root/'qualified',result);shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'qualification-bundle');moved=self.base/'moved-qualification-bundle';bundle.rename(moved)
        before=payload(result)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.scientific_readiness','validate',str(result/'manifest.json')],cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertEqual(json.loads(run.stdout),expected);self.assertEqual(payload(result),before)

    def test_moved_recovery_ledger_validates_without_originals_or_site(self):
        from test_evidence_recovery import EvidenceRecoveryTests
        fixture=EvidenceRecoveryTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        manifest=fixture.freeze();fixture.attempt(manifest,handler=lambda _:fixture.result())
        result=self.base/'moved-recovery';shutil.copytree(manifest.parent,result)
        shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'recovery-bundle');moved=self.base/'moved-recovery-bundle';bundle.rename(moved)
        before=payload(result)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.evidence_recovery','validate',str(result/'manifest.json')],cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(payload(result),before)

    def test_moved_experiment_batch_replays_without_originals_or_site(self):
        from test_experiment_batch import ExperimentBatchTests
        fixture=ExperimentBatchTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.add('R1','E1');fixture.add('R2','E2',fixture.second());fixture.independent()
        manifest=fixture.assemble()
        result=self.base/'moved-experiment-batch';shutil.copytree(manifest.parent,result)
        shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'experiment-bundle');moved=self.base/'moved-experiment-bundle';bundle.rename(moved)
        before=payload(result)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.experiment_batch','validate',str(result/'manifest.json')],cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(payload(result),before)

    def test_moved_compatible_normalized_batch_without_originals_or_site(self):
        from test_analysis_compatibility import CompatibilityTests
        fixture=CompatibilityTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.setup_policy()['target']['unit']='g';manifest=fixture.assemble()
        result=self.base/'moved-compatible-batch';shutil.copytree(manifest.parent,result)
        shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'compatibility-bundle');moved=self.base/'moved-compatibility-bundle';bundle.rename(moved)
        self.assertTrue((moved/'research_pipeline/analysis-compatibility-workflow.md').is_file())
        before=payload(result)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.experiment_batch','validate',str(result/'manifest.json')],cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(payload(result),before)

    def test_moved_raw_design_qualification_replays_without_originals_or_site(self):
        from test_raw_design_routing import RawDesignTests
        fixture=RawDesignTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.matched();bridge=fixture.prepare();manifest=fixture.qualify(bridge,blocked=True)
        result=self.base/'moved-raw-design';shutil.copytree(manifest.parent,result)
        shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'design-bundle');moved=self.base/'moved-design-bundle';bundle.rename(moved)
        before=payload(result)
        run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.raw_design','validate',str(result/'manifest.json')],cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(payload(result),before)

    def test_moved_tabular_raw_analysis_replays_without_originals_or_site(self):
        from test_raw_unit_tables import RawUnitTableTests
        fixture=RawUnitTableTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        manifests=[]
        for format in ['xlsx','csv']:
            summary=fixture.summarize(fixture.tabular(format),'raw-'+format)
            spec=fixture.root/'spec.json';spec.write_text(json.dumps(fixture.fixture.spec))
            manifest=fixture.fixture.root/('analysis-'+format)
            from research_pipeline import raw_units
            raw_units.prepare(summary,spec,manifest)
            result=self.base/('moved-tabular-'+format);shutil.copytree(manifest,result);manifests.append(result)
        shutil.rmtree(fixture.root)
        bundle=self.build(self.base/'tabular-bundle');moved=self.base/'moved-tabular-bundle';bundle.rename(moved)
        for result in manifests:
            before=payload(result)
            run=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.raw_units','validate',str(result/'manifest.json')],cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(payload(result),before)

    def test_moved_raw_unit_analysis_replays_without_originals_or_site(self):
        from test_raw_units import RawUnitTests
        fixture = RawUnitTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        manifest = fixture.prepare()
        result = self.base / 'moved-unit-result'
        shutil.copytree(manifest.parent, result)
        shutil.rmtree(fixture.root / 'input')
        shutil.rmtree(fixture.root / 'raw')
        shutil.rmtree(manifest.parent)
        bundle = self.build(self.base / 'raw-unit-bundle')
        moved = self.base / 'moved-raw-unit-bundle'; bundle.rename(moved)
        before = payload(result)
        run = subprocess.run([sys.executable, '-B', '-S', '-m',
            'research_pipeline.raw_units', 'validate', str(result / 'manifest.json')],
            cwd=moved, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(payload(result), before)

    def test_moved_source_discovery_run_replays_without_originals_or_site(self):
        from test_discovery_run_contract import DiscoveryRunTests
        fixture=DiscoveryRunTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        fixture.attach(); expected=fixture.evaluate()
        receipt=self.base/'discovery-receipt'
        shutil.copytree(fixture.root/'evaluation',receipt)
        shutil.rmtree(fixture.root)
        built=self.build(self.base/'discovery-before')
        moved=self.base/'discovery-moved'; built.rename(moved)
        for module,args in [('research_pipeline.source_discovery',['validate',str(receipt/'source-discovery/manifest.json')]),
                            ('research_pipeline.run_contract',['validate',str(receipt)])]:
            result=subprocess.run([sys.executable,'-B','-S','-E','-s','-m',module,*args],
                                  cwd=moved,env=self.env,text=True,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            if module.endswith('run_contract'):
                self.assertEqual(json.loads(result.stdout),expected)
                self.assertEqual(expected['coverage']['basis'],'independent_source_census_and_declared_mapping')

    def test_moved_autonomous_scope_receipt_replays_without_sources_or_site(self):
        from test_run_contract import RunContractTests
        fixture = RunContractTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.package()
        original = fixture.evaluate()
        moved_receipt = self.base / 'moved-run-receipt'
        shutil.copytree(fixture.root / 'evaluation', moved_receipt)
        shutil.rmtree(fixture.root)
        built = self.build(self.base / 'autonomous-before')
        moved = self.base / 'autonomous-moved'
        built.rename(moved)
        for arguments in [['--help'], ['validate', str(moved_receipt)]]:
            result = subprocess.run([sys.executable, '-B', '-S', '-m',
                'research_pipeline.run_contract', *arguments], cwd=moved,
                env=self.env, text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            if arguments[0] == 'validate':
                self.assertEqual(json.loads(result.stdout), original)
                self.assertTrue(original['requested_inference_fulfilled'])
                self.assertIn('no_independent_model_replay', original['evidence_limits'])

    def test_moved_assumed_block_design_prepares_without_site(self):
        moved = self.build(self.base / 'design-bundle')
        example = moved / 'examples/meta-analysis/shared-input.json'
        data = json.loads(example.read_text())
        scenario = data['scenarios'][0]
        scenario['kind'] = 'sensitivity'
        first = data['comparisons'][0]
        scenario['sampling_designs'] = [dict(type='assumed_block_correlation', study_id='A',
            time=first['time'], depth=first['depth'], arm_ids=['A_C', 'A_low', 'A_high'],
            rationale='Synthetic hypothetical covariance, not an empirical claim.',
            evidence=first['unit_evidence'], rho=.5)]
        for comparison in data['comparisons']:
            if comparison['study_id'] == 'A': comparison['design'] = 'blocked_groups'
        source = example.parent / 'hypothetical-design.json'
        source.write_text(json.dumps(data))
        prepared = self.base / 'design-prepared'
        script = moved / 'skills/ecology-meta-analysis/scripts/prepare.py'
        for args in [[str(source), '--out', str(prepared)], ['validate', str(prepared)]]:
            result = subprocess.run([sys.executable, '-B', '-S', str(script)] + args,
                                    cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        audit = json.loads((prepared / 'design-audit.json').read_text())['records'][0]
        self.assertEqual(audit['method'], 'assumed_block_correlation')
        self.assertEqual(audit['rho'], .5)
        self.assertEqual(len(audit['effect_covariance']), 2)

    def test_moved_shared_control_example_is_closed_and_rederives_without_site(self):
        moved = self.build(self.base / 'shared-bundle')
        script = moved / 'skills/ecology-meta-analysis/scripts/prepare.py'
        prepared = self.base / 'shared-prepared'
        for args in [[str(moved / 'examples/meta-analysis/shared-input.json'), '--out', str(prepared)],
                     ['validate', str(prepared)]]:
            result = subprocess.run([sys.executable, '-B', '-S', str(script)] + args,
                                    cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((prepared / 'conversions.json').is_file())
        import csv
        with (prepared / 'covariance.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        shared = next(r for r in rows if r['row_id'] == 'A_low' and r['col_id'] == 'A_high')
        self.assertAlmostEqual(float(shared['covariance']), .01)

    def test_moved_analysis_example_prepares_and_replays_without_site(self):
        moved = self.build(self.base / 'analysis-bundle')
        script = moved / 'skills/ecology-meta-analysis/scripts/prepare.py'
        prepared = self.base / 'analysis-prepared'
        result = subprocess.run([sys.executable, '-B', '-S', str(script),
                                 str(moved / 'examples/meta-analysis/input.json'), '--out', str(prepared)],
                                cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        checked = subprocess.run([sys.executable, '-B', '-S', str(script), 'validate', str(prepared)],
                                 cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertTrue((moved / 'skills/ecology-meta-analysis/scripts/analyze.R').is_file())

    def test_research_alignment_routes_in_complete_delivery(self):
        from tools import build_skill_bundle as delivery
        required = {'skills/ecology-literature-search/scripts/search_audit.py',
                    'skills/ecology-literature-search/references/search-audit.md',
                    'research_pipeline/target_table.py',
                    'research_pipeline/target-table-workflow.md'}
        self.assertTrue(required <= set(delivery.SOURCE_FILES),
                        'Search/identity and target-table tools missing from delivery')

    def test_pdf_table_route_is_in_complete_delivery(self):
        from tools import build_skill_bundle as delivery
        self.assertTrue({'research_pipeline/pdf_tables.py',
                         'research_pipeline/pdf-table-workflow.md'} <= set(delivery.SOURCE_FILES),
                        'PDF table reader and operational contract missing from delivery')

    def test_runtime_and_blind_validation_tools_are_explicit_portable_resources(self):
        from tools import build_skill_bundle as delivery
        required = {'research_pipeline/doctor.py', 'research_pipeline/basic_xlsx.py',
                    'research_pipeline/portable-runtime-workflow.md',
                    'benchmarks/blind_validation.py', 'benchmarks/scientific_behavior.py',
                    'benchmarks/scientific-behavior/README.md',
                    'benchmarks/blind-validation/README.md',
                    'benchmarks/blind-validation/real-trial-20261207.md',
                    'benchmarks/blind-validation/source-manifest.json',
                    'benchmarks/blind-validation/latest-results.json'}
        self.assertTrue(required <= set(delivery.SOURCE_FILES), 'Portable runtime/validation tools missing')

    def test_moved_runtime_and_basic_export_need_no_site_node_or_original_selection(self):
        from test_excel_export import ExcelExportTests
        fixture = ExcelExportTests();fixture.setUp()
        moved = self.build(self.base / 'portable-runtime')
        isolated = dict(self.env)
        isolated.pop('ECOLOGY_XLSX_NODE', None);isolated.pop('ECOLOGY_XLSX_MODULES', None)
        def command(*args):
            result = subprocess.run([sys.executable, '-B', '-S', *args], cwd=moved,
                                    env=isolated, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result.stdout
        try:
            selected = fixture.selection()
            report = json.loads(command('-m', 'research_pipeline.doctor', '--json'))
            self.assertEqual(report['capabilities']['basic_xlsx']['status'], 'available')
            self.assertEqual(report['host_independent_reader']['status'], 'unknown')
            output = self.base / 'basic-export'
            command('-m', 'research_pipeline.excel_export', 'export', '--selection',
                    'SYNTHETIC=' + str(selected), '--out', str(output))
        finally:
            fixture.doCleanups()
        manifest = json.loads((output / 'manifest.json').read_text())
        self.assertEqual(manifest['backend'], 'basic')
        self.assertFalse(manifest['rendered']);self.assertFalse(manifest['recalculated'])
        relocated = self.base / 'relocated-basic-export';output.rename(relocated)
        checked = json.loads(command('-m', 'research_pipeline.excel_export', 'validate', str(relocated)))
        self.assertEqual(len(checked['sheets']), 8)
        self.assertFalse(checked['analysis_ready']);self.assertFalse(checked['human_reviewed'])
        for script in ('blind_validation.py', 'scientific_behavior.py'):
            self.assertIn('usage:', command(str(moved / 'benchmarks' / script), '--help'))

    @unittest.skipUnless(shutil.which('pdftohtml') and shutil.which('pdftoppm'), 'Optional actual Poppler readers unavailable')
    def test_moved_pdf_cells_replay_without_originals_or_external_tools(self):
        from research_pipeline import pdf_tables
        from test_pdf_tables import PdfTableTests
        fixture = PdfTableTests()
        fixture.setUp()
        try:
            source = fixture.make_pdf()
            reading = pdf_tables.prepare(source, fixture.root / 'reading', [1])
            fragment = pdf_tables.load(reading / 'observations.json')['pages'][0]['fragments'][0]
            recipe = {'regions': [], 'cells': [{'id': 'one', 'page': 1,
                      'box': fragment['box'], 'fragments': [fragment['id']], 'bindings': {}}]}
            original = pdf_tables.extract(reading, recipe, fixture.root / 'cells')
            retained = self.base / 'relocated-pdf-cells'
            shutil.copytree(original, retained)
        finally:
            fixture.doCleanups()
        moved = self.build(self.base / 'pdf-table-bundle')
        result = subprocess.run([sys.executable, '-B', '-S', '-m', 'research_pipeline.pdf_tables',
                                 'validate', str(retained)], cwd=moved, env=self.env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report['validated'])
        self.assertFalse(report['full_tool_rerun'])
        self.assertFalse(report['scientific_accuracy_validated'])

    def test_moved_research_alignment_help_without_site(self):
        moved = self.build(self.base / 'alignment-bundle')
        commands = [
            [str(moved / 'skills/ecology-literature-search/scripts/search_audit.py'), '--help'],
            ['-m', 'research_pipeline.target_table', '--help'],
        ]
        for command in commands:
            result = subprocess.run([sys.executable, '-B', '-S', *command], cwd=moved,
                                    env=self.env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('usage:', result.stdout)

    def test_source_context_route_is_in_complete_delivery(self):
        from tools import build_skill_bundle as delivery
        required = {'research_pipeline/figure_sources.py',
                    'research_pipeline/figure_context.py',
                    'research_pipeline/figure-context-workflow.md'}
        self.assertTrue(required <= set(delivery.SOURCE_FILES),
                        'Source/context workflow is missing from the complete delivery')

    def test_moved_source_context_cli_roundtrip_without_site_or_originals(self):
        from test_figure_sources import docx
        moved = self.build(self.base / 'source-context-bundle')
        source_folder = self.base / 'context-inputs'
        source_folder.mkdir()
        original = source_folder / 'paper.docx'
        original.write_bytes(docx())
        source = self.base / 'source-package'
        def run(module, *args):
            result = subprocess.run([sys.executable, '-B', '-S', '-m', module, *map(str,args)],
                                    cwd=moved, env=self.env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        run('research_pipeline.figure_sources', 'prepare', original, '--out', source)
        manifest = json.loads((source/'manifest.json').read_text())
        sid = manifest['source']['source_id'];block = manifest['blocks'][0]
        quoted = dict(source_id=sid,block_id=block['block_id'],start=0,
                      end=len(block['text']),quote=block['text'])
        field = dict(status='reported',value='SE',evidence=[quoted])
        unknown = dict(status='unknown',value=None,evidence=[])
        readings = []
        for role in ('visual','text'):
            reading = dict(schema_version='figure-context-reading@1',role=role,actor='synthetic-'+role,
                           source_only=True,human_reviewed=False,analysis_ready=False,
                           scope=[dict(source_id=sid,pages=[],blocks=[b['block_id'] for b in manifest['blocks']],
                                       assets=[a['asset_id'] for a in manifest['assets']])],
                           panels=[dict(source_id=sid,figure='Figure 2',panel='whole',
                                        visual_refs=[dict(source_id=sid,page=None,asset_id=manifest['assets'][0]['asset_id'],crop=None)],
                                        fields=dict(group_order=unknown,outcome=unknown,unit=unknown,
                                                    centre_statistic=unknown,error_type=field))])
            path = self.base/(role+'-reading.json');write_json(path,reading)
            seal = self.base/(role+'-sealed')
            run('research_pipeline.figure_context','seal',path,'--source',source/'manifest.json','--out',seal)
            readings.append(seal/'manifest.json')
        comparison = self.base/'context-comparison'
        run('research_pipeline.figure_context','compare',*readings,'--out',comparison)
        original.unlink();shutil.rmtree(source)
        relocated = self.base/'relocated-context';comparison.rename(relocated)
        run('research_pipeline.figure_context','validate',relocated/'manifest.json')
        result = json.loads((relocated/'manifest.json').read_text())
        self.assertEqual(result['summary']['field_statuses'],{'agreed':1,'both_unknown':4})
        self.assertFalse(result['human_reviewed']);self.assertFalse(result['analysis_ready'])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.cwd = self.base / 'unrelated-cwd'
        self.cwd.mkdir()
        self.env = dict(os.environ)
        self.env.pop('PYTHONPATH', None)
        # Prove these operations do not invoke Git or external reader programs.
        self.env['PATH'] = str(self.base / 'no-external-programs')

    def test_moved_adaptive_pipeline_uses_real_typed_artifacts_without_site_tools(self):
        built=self.build(self.base/'adaptive-before')
        moved=self.base/'adaptive-moved';built.rename(moved)
        out=self.base/'adaptive-simulation'
        result=self.command(moved/'benchmarks/adaptive_stress.py','--out',out,
                            '--papers','2','--capacity','8','--dispute-every','2')
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        report=json.loads((out/'summary.json').read_text())
        self.assertEqual(report['execution_mode'],'simulation')
        self.assertEqual(report['completed_papers'],2)
        self.assertEqual(report['adjudication_tasks'],1)
        self.assertEqual(report['real_model_invocations'],0)
        self.assertFalse(report['human_reviewed'])
        self.assertFalse(report['analysis_ready'])

    def command(self, script, *args, isolated=True):
        # B1's existing sibling imports require the ordinary script directory.
        # -E/-s/-S still remove environment/user/site-package import fallbacks.
        flags = ['-I', '-S', '-B'] if isolated else ['-E', '-s', '-S', '-B']
        return subprocess.run([sys.executable, *flags, str(script),
                               *map(str, args)], cwd=str(self.cwd), env=self.env,
                              capture_output=True, text=True)

    def build(self, out, root=ROOT):
        result = self.command(root / 'tools/build_skill_bundle.py', '--out', out)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return out

    def source_copy(self):
        root = self.base / 'source-copy'
        shutil.copytree(ROOT / SKILL, root / SKILL,
                        ignore=shutil.ignore_patterns('__pycache__'))
        (root / 'tools').mkdir()
        self.assertTrue(BUILDER.is_file(), 'portable bundle builder is missing')
        shutil.copyfile(BUILDER, root / 'tools/build_skill_bundle.py')
        (root / 'benchmarks').mkdir()
        shutil.copyfile(ROOT / EVALUATOR, root / EVALUATOR)
        for name in OPERATIONAL_REFERENCES:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, root / name)
        for name in SEARCH_ADDITIONS + LOCAL_ADDITIONS + ANALYSIS_ADDITIONS + REVIEW_ADDITIONS:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, root / name)
        return root

    def test_delivery_checker_is_an_explicit_portable_resource(self):
        import ast
        tree = ast.parse(BUILDER.read_text(encoding='utf-8'))
        resources = next(ast.literal_eval(node.value) for node in tree.body
                         if isinstance(node, ast.Assign)
                         and any(isinstance(target, ast.Name) and target.id == 'SKILL_RESOURCES'
                                 for target in node.targets))
        self.assertIn('scripts/delivery_check.py', resources)

    def test_new_search_resources_are_delivered_and_linked(self):
        out = self.build(self.base / 'search-bundle')
        missing = [name.as_posix() for name in SEARCH_ADDITIONS if not (out / name).is_file()]
        self.assertFalse(missing, 'missing search delivery resources: ' + ', '.join(missing))
        from test_search_skill import validate_search_resources
        self.assertTrue(validate_search_resources(out, delivered=True)['links'])

    def test_moved_review_workspace_build_import_and_validation_need_no_site_packages(self):
        out=self.build(self.base/'new-review-bundle');moved=self.base/'moved-review-bundle';out.rename(moved)
        from test_v11 import v11_dataset
        data=v11_dataset();draft=self.base/'source-bound.json';write_json(draft,data)
        workspace=self.base/'review-workspace';result_dir=self.base/'review-result'
        calls=[['build',str(draft),'--out',str(workspace)],
               ['import',str(workspace/'workspace.json'),'--answers',str(workspace/'answers.csv'),'--out',str(result_dir)],
               ['validate',str(result_dir/'result.json')]]
        for args in calls:
            r=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.review_workspace',*args],
                             cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual(json.loads((result_dir/'result.json').read_text())['decisions'],[])

    def test_moved_raw_summary_runs_without_git_site_packages_or_office(self):
        bundle=self.build(self.base/'yield-bundle');moved=self.base/'yield-moved';bundle.rename(moved)
        from test_xlsx_reader import workbook
        folder=self.base/'raw-input';folder.mkdir();source=folder/'raw.xlsx'
        source.write_bytes(workbook(rows='<row r="1"><c r="A1" t="inlineStr"><is><t>ID</t></is></c><c r="B1" t="inlineStr"><is><t>Crop</t></is></c><c r="C1" t="inlineStr"><is><t>SOC</t></is></c></row><row r="2"><c r="A2" t="inlineStr"><is><t>Control</t></is></c><c r="B2" t="inlineStr"><is><t>Wheat</t></is></c><c r="C2"><v>1</v></c></row><row r="3"><c r="A3" t="inlineStr"><is><t>Control</t></is></c><c r="B3" t="inlineStr"><is><t>Wheat</t></is></c><c r="C3"><v>3</v></c></row>'))
        config=self.base/'raw-config';config.mkdir();recipe=config/'recipe.json'
        write_json(recipe,dict(schema_version='raw-summary-recipe@1',sources=[dict(source_id='raw',path=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest())],groups=[dict(group_id='G1',context=dict(study='synthetic',treatment='Control',time='Wheat',outcome='SOC',unit='not specified',normalization='not specified; no conversion',scope='target'),source_id='raw',sheet_id='42',value_cells=['C2','C3'],binding_cells=[dict(role='header',cell='C1',text='SOC'),dict(role='group',cell='A2',text='Control'),dict(role='time',cell='B2',text='Wheat'),dict(role='group',cell='A3',text='Control'),dict(role='time',cell='B3',text='Wheat')],value_role='raw_replicate',evidence=[dict(source_id='raw',locator=dict(kind='xlsx_cell',sheet_id='42',cell='C1'),quote='SOC',page=None)],independence=dict(mode='unresolved',rationale='Synthetic rows without independent plot identity',evidence=[]),dependency_context='Synthetic shared condition; no independence inferred')]))
        target=self.base/'raw-derived'
        for module,args in [('research_pipeline.raw_summaries',['summarize',str(recipe),'--out',str(target)]),('research_pipeline.raw_summaries',['validate',str(target/'summary.json')]),('research_pipeline.legacy_assets',['--help']),('research_pipeline.figure_geometry_io',['--help']),('research_pipeline.figure_pick_assist',['--help']),('research_pipeline.figure_pick_review',['--help']),('research_pipeline.dual_agent_review',['--help'])]:
            result=subprocess.run([sys.executable,'-B','-S','-m',module,*args],cwd=moved,env=self.env,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        group=json.loads((target/'derived.json').read_text())['groups'][0]
        self.assertEqual(float(group['mean']),2);self.assertIsNone(group['analysed_n']);self.assertIsNone(group['conditional_se'])
        self.assertTrue((target/'raw-values.csv').is_file());self.assertFalse(group['analysis_ready'])

    def test_manifest_pins_every_payload_and_preserves_full_source_tree(self):
        out = self.build(self.base / 'bundle')
        originals = {p.relative_to(ROOT).as_posix(): p.read_bytes()
                     for p in (ROOT / SKILL).rglob('*')
                     if p.is_file() and '__pycache__' not in p.parts}
        self.assertEqual(len(originals), 58)
        self.assertEqual(sum(p.endswith('.py') for p in originals), 41)
        originals[EVALUATOR.as_posix()] = (ROOT / EVALUATOR).read_bytes()
        for name in OPERATIONAL_REFERENCES:
            originals[name.as_posix()] = (ROOT / name).read_bytes()
        for name in SEARCH_ADDITIONS + LOCAL_ADDITIONS + ANALYSIS_ADDITIONS + REVIEW_ADDITIONS:
            originals[name.as_posix()] = (ROOT / name).read_bytes()
        actual = payload(out)
        self.assertEqual(len(actual), len(originals) + 2)
        self.assertEqual(set(actual), set(originals) | {'PORTABLE.md', 'bundle-manifest.json'})
        for name, data in originals.items():
            self.assertEqual(actual[name], data, name)
        manifest = json.loads(actual['bundle-manifest.json'])
        self.assertEqual(manifest['schema_version'], 'skill-bundle/1')
        expected = [pin(out, name) for name in sorted(actual)
                    if name != 'bundle-manifest.json']
        self.assertEqual(manifest['files'], expected)
        self.assertEqual(len(expected), len(originals) + 1)
        self.assertEqual(set(manifest), {'schema_version', 'files'})
        self.assertNotIn(str(ROOT).encode(), actual['bundle-manifest.json'])
        self.assertNotIn(str(ROOT).encode(), actual['PORTABLE.md'])
        guide = actual['PORTABLE.md'].decode('utf-8')
        for term in ('SKILL.md', 'extraction.py', 'evaluate_extraction.py',
                     'Python 3.9', 'Pillow', 'Poppler', 'human_reviewed'):
            self.assertIn(term, guide)

    def test_delivered_markdown_links_and_portable_commands_use_delivered_paths(self):
        out = self.build(self.base / 'links-and-guide')
        from test_search_skill import validate_markdown_links
        owners = [p.relative_to(out).as_posix() for p in (out / 'skills').rglob('*.md')]
        links = validate_markdown_links(out, owners, delivered=True)
        omissions = [link for link in links if link.get('omitted')]
        self.assertEqual(len(omissions), 1)
        guide = (out / 'PORTABLE.md').read_text(encoding='utf-8')
        command_scripts = set()
        for line in guide.splitlines():
            if line.startswith('python3 '):
                parts = shlex.split(line)
                index = 1
                while parts[index] in ('-B', '-S'):
                    index += 1
                script = parts[index + 1].replace('.', '/') + '.py' if parts[index] == '-m' else parts[index]
                self.assertTrue((out / script).is_file(), 'guide command points outside delivered payload: ' + script)
                command_scripts.add(script)
        self.assertTrue({str(SKILL / 'scripts/extraction.py'), str(EVALUATOR),
                         str(SEARCH_SKILL / 'scripts/search_records.py'),
                         str(SEARCH_SKILL / 'scripts/epmc_search.py'),
                         str(SEARCH_SKILL / 'scripts/ris_import.py'),
                         'examples/screening/run_demo.py'}.issubset(command_scripts))

    def test_duplicate_builds_have_identical_payload_bytes(self):
        first = self.build(self.base / 'first')
        second = self.build(self.base / 'second')
        self.assertEqual(payload(first), payload(second))

    def test_existing_output_directory_file_and_dangling_link_are_unchanged(self):
        out = self.build(self.base / 'bundle')
        (out / 'stale.txt').write_text('retain this stale output', encoding='utf-8')
        before = payload(out)
        result = self.command(BUILDER, '--out', out)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('already exists', result.stderr)
        self.assertEqual(before, payload(out))
        file_out = self.base / 'existing-file'
        file_out.write_bytes(b'protected')
        link_out = self.base / 'dangling-link'
        link_out.symlink_to(self.base / 'absent-target')
        for target in (file_out, link_out):
            with self.subTest(target=target.name):
                result = self.command(BUILDER, '--out', target)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('already exists', result.stderr)
        self.assertEqual(file_out.read_bytes(), b'protected')
        self.assertTrue(link_out.is_symlink())
        self.assertFalse((self.base / 'absent-target').exists())

    def test_missing_mandatory_sources_leave_no_output(self):
        root = self.source_copy()
        expected = tuple(sorted(
            [p.relative_to(ROOT) for p in (ROOT / SKILL).rglob('*')
             if p.is_file() and '__pycache__' not in p.parts]
            + [EVALUATOR, *OPERATIONAL_REFERENCES, *SEARCH_ADDITIONS, *LOCAL_ADDITIONS, *ANALYSIS_ADDITIONS, *REVIEW_ADDITIONS]))
        for index, name in enumerate(expected):
            with self.subTest(source=name):
                source = root / name
                raw = source.read_bytes()
                source.unlink()
                out = self.base / ('uncreated-parent-' + str(index)) / 'rejected'
                try:
                    result = self.command(root / 'tools/build_skill_bundle.py', '--out', out)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('Missing mandatory source', result.stderr)
                    self.assertFalse(out.exists())
                    self.assertFalse(out.parent.exists(), 'missing source must fail before any output-parent creation')
                finally:
                    source.write_bytes(raw)

    def test_moved_local_triage_and_review_views_need_no_repository_or_site_packages(self):
        bundle = self.build(self.base / 'before-move')
        moved = self.base / 'moved-bundle'
        bundle.rename(moved)
        missing = [str(n) for n in LOCAL_ADDITIONS if not (moved / n).is_file()]
        self.assertFalse(missing, 'Local intake package missing from portable bundle')
        source = self.base / 'input-files'
        source.mkdir()
        (source / '.DS_Store').write_bytes(b'local metadata fixture')
        (source / '.hidden-paper.pdf').write_bytes(b'%PDF-1.4\nSynthetic header hint only')
        index, triage = self.base / 'index', self.base / 'triage'
        for module, args in (
            ('research_pipeline.local_library', ['scan', '--root', str(source), '--library-id', 'synthetic', '--out', str(index)]),
            ('research_pipeline.library_triage', [str(index), '--source-root', str(source), '--out', str(triage)]),
        ):
            result = subprocess.run([sys.executable, '-B', '-S', '-m', module, *args],
                                    cwd=moved, env=self.env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        counts = json.loads((triage / 'triage.json').read_text())['counts']
        self.assertEqual(counts['system_metadata_file_count'], 1)
        self.assertEqual(counts['candidate_file_count'], 1)
        from test_v11 import v11_dataset
        from test_docx_audit import word_document, paragraph, cell
        raw = word_document(paragraph('Known record.') + '<w:tbl><w:tr>' + cell('Mean 210.') + '</w:tr></w:tbl>')
        docx = self.base / 'supplied.docx'
        docx.write_bytes(raw)
        data = v11_dataset()
        data['sources'][0].update(path=str(docx), sha256=hashlib.sha256(raw).hexdigest())
        for kind in ('studies', 'observations'):
            for record in data[kind]:
                for field in record['fields'].values():
                    for evidence in field['evidence']:
                        evidence.update(quote='Known record.', locator='Direct body paragraph',
                                        ref=dict(kind='docx_block', body_child_index=1))
                        evidence.pop('page', None)
        data['observations'][0]['fields']['mean']['evidence'][0].update(
            quote='Mean 210.', locator='Physical table cell',
            ref=dict(kind='docx_cell', table=1, row=1, physical_cell=1))
        draft = self.base / 'extraction.json'
        write_json(draft, data)
        audit = self.command(moved / SKILL / 'scripts/extraction.py', 'audit-evidence', draft,
                             '--out', self.base / 'docx-audit', '--strict', isolated=False)
        self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
        view = self.command(moved / SKILL / 'scripts/review_summary.py', draft,
                            '--out', self.base / 'review-view', isolated=False)
        self.assertEqual(view.returncode, 0, view.stdout + view.stderr)
        summary = json.loads((self.base / 'review-view/summary.json').read_text())
        self.assertEqual(summary['counts']['reported_mean_records'], 1)
        self.assertFalse(summary['analysis_ready'])
        from test_extraction import missing
        observation = data['observations'][0]
        observation['fields']['error_type'] = missing('unclear')
        data['protocol']['coverage'] = [dict(
            {key: observation[key] for key in ('observation_id', 'study_id', 'group_id', 'timepoint_id')},
            target_outcome='Explicit synthetic target')]
        write_json(draft, data)
        checked = self.command(moved / SKILL / 'scripts/delivery_check.py', draft,
                               '--out', self.base / 'delivery-check', isolated=False)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        report = json.loads((self.base / 'delivery-check/delivery-check.json').read_text())
        self.assertTrue(report['contract_pass'])
        self.assertEqual(report['counts']['declared_targets'], 1)
        self.assertFalse(report['analysis_ready'])
        self.assertFalse(report['human_reviewed'])

    def test_symlink_sources_and_resource_directories_leave_no_output(self):
        root = self.source_copy()
        for index, name in enumerate((SKILL / 'scripts/extraction.py', EVALUATOR,
                     SKILL / 'references', SKILL / 'agents', *SEARCH_ADDITIONS, *ANALYSIS_ADDITIONS, *REVIEW_ADDITIONS,
                     SEARCH_SKILL / 'references', SEARCH_SKILL / 'scripts',
                     SEARCH_SKILL / 'agents', Path('examples/search-ris'))):
            with self.subTest(source=name):
                source = root / name
                retained = source.with_name(source.name + '.retained')
                source.rename(retained)
                source.symlink_to(retained, target_is_directory=retained.is_dir())
                out = self.base / ('rejected-' + str(index))
                try:
                    result = self.command(root / 'tools/build_skill_bundle.py', '--out', out)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('Symlink source', result.stderr)
                    self.assertFalse(out.exists())
                finally:
                    source.unlink()
                    retained.rename(source)

    def test_exact_allowlist_excludes_private_junk_even_with_code_suffix(self):
        root = self.source_copy()
        for relative in ('work/private-paper.pdf', 'tests/private-fixture.json',
                         '.git/config', 'private.txt',
                         str(SKILL / 'scripts/private.py'),
                         str(SKILL / 'references/private.md'),
                         str(SKILL / 'agents/private.yaml'),
                         str(SEARCH_SKILL / 'scripts/private.py'),
                         str(SEARCH_SKILL / 'references/private.md'),
                         str(SEARCH_SKILL / 'agents/private.yaml'),
                         'examples/search-ris/private.ris',
                         'examples/search-ris/private/protocol.json',
                         'examples/search-records/private.csv',
                         'examples/epmc-search/private.json'):
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('PRIVATE SYNTHETIC SENTINEL\n', encoding='utf-8')
        out = self.build(self.base / 'bundle', root=root)
        self.assertFalse(any(b'PRIVATE SYNTHETIC SENTINEL' in data
                             for data in payload(out).values()))
        self.assertEqual(len(payload(out)), 63 + len(SEARCH_ADDITIONS) + len(LOCAL_ADDITIONS) + len(ANALYSIS_ADDITIONS) + len(REVIEW_ADDITIONS))

    def test_moved_bundle_pdf_helper_is_stdlib_only_and_uses_frozen_absence(self):
        built=self.build(self.base/'pdf-bundle');moved=self.base/'moved-pdf';shutil.move(str(built),moved)
        script=moved/SKILL/'scripts/direct_pdf_reader.py'
        code='import sys,json;sys.path.insert(0,sys.argv[1]);import direct_pdf_reader as p;b=p.capture_execution();assert all(t["status"]=="absent" for t in b["tools"].values());print(json.dumps(p.current_requirements(b)))'
        result=subprocess.run([sys.executable,'-B','-S','-E','-s','-c',code,str(script.parent)],cwd=self.cwd,env=self.env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(all(x['matches_frozen_pin'] for x in json.loads(result.stdout)))

    def test_moved_bundle_runs_extraction_evaluator_and_synthetic_b1(self):
        built = self.build(self.base / 'initial-location')
        moved = self.base / 'moved-bundle'
        shutil.move(str(built), str(moved))
        self.assertFalse((moved / '.git').exists())
        cli = moved / SKILL / 'scripts/extraction.py'
        extraction = self.cwd / 'synthetic-extraction.json'
        result = self.command(cli, 'init', extraction, '--question',
                              'Synthetic metadata only; not scientific evidence')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(extraction.is_file())
        result = self.command(cli, 'validate', extraction, '--check-files')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(extraction.read_text(encoding='utf-8'))
        self.assertFalse(data['observations'])
        result = self.command(moved / EVALUATOR, '--help')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('usage:', result.stdout)

        inputs = self.cwd / 'synthetic-inputs'
        write_json(inputs / 'protocol.json', dict(schema_version='worker-protocol/1',
                   paper_id='synthetic-paper', version='v1',
                   target={'description': 'synthetic metadata only'}))
        write_json(inputs / 'split.json', dict(schema_version='split/1', synthetic=True))
        write_json(inputs / 'numeric.json', dict(schema_version='numeric/1',
                   synthetic=True, scientific_approval='pending_H'))
        (inputs / 'inputs').mkdir()
        (inputs / 'inputs/source.txt').write_text('Synthetic source. Not scientific data.\n', encoding='utf-8')
        job = dict(schema_version='batch-job/1', job_id='synthetic-job', revision=1,
                   paper_id='synthetic-paper', paper_doi=None, split='dev',
                   protocol_pin=pin(inputs, 'protocol.json', version='v1'),
                   source_pins=[pin(inputs, 'inputs/source.txt', source_role='article', source_version='v1')],
                   candidate_input=dict(status='absent', pins=[]),
                   decision_input=dict(status='absent', pins=[]),
                   task_scope='synthetic metadata inventory', task_kind='metadata_inventory',
                   materials=[], publication_completeness='unknown',
                   scientific_status='pending_human', analysis_ready=False)
        manifest = dict(schema_version='batch-manifest/1', run_id='synthetic-run',
                        synthetic=True, frozen_at='2026-11-04T00:00:00+00:00',
                        split_pin=pin(inputs, 'split.json'),
                        numeric_rules_pin=pin(inputs, 'numeric.json'), jobs=[job],
                        scientific_gates={'status': 'pending_H'})
        write_json(inputs / 'manifest.json', manifest)
        batch_cli = moved / SKILL / 'scripts/batch_jobs.py'
        run = self.cwd / 'synthetic-run'
        result = self.command(batch_cli, 'init', inputs / 'manifest.json', '--out', run,
                              isolated=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.command(batch_cli, 'validate', run, isolated=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report['validated'])
        self.assertFalse(report['analysis_ready'])
        runtime = json.loads((run / 'runtime.json').read_text(encoding='utf-8'))
        bundle_manifest = json.loads((moved / 'bundle-manifest.json').read_text(encoding='utf-8'))
        runtime_expected = [dict(p, path='runtime/skill/' + p['path'][len(SKILL.as_posix()) + 1:])
                            for p in bundle_manifest['files']
                            if p['path'].startswith(SKILL.as_posix() + '/')
                            and Path(p['path']).suffix in ('.py', '.md', '.json')]
        self.assertEqual(runtime['skill']['module_pins'], runtime_expected)
        self.assertEqual(len(runtime_expected), 57)
        profile_check = self.cwd / 'check-profile.py'
        profile_check.write_text(
            'import json, pathlib, sys\n'
            'sys.path.insert(0, sys.argv[1])\n'
            'import trusted_artifact_profiles as profiles\n'
            'run = pathlib.Path(sys.argv[2])\n'
            'runtime = json.loads((run / "runtime.json").read_text())\n'
            'print(profiles.match_runtime_profile(run, runtime))\n', encoding='utf-8')
        result = self.command(profile_check, moved / SKILL / 'scripts', run)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), 'current-runtime')

        # A queued, invented metadata run is valid engineering input for B4;
        # freezing it does not fabricate candidates or scientific reference data.
        result = self.command(moved / EVALUATOR, 'freeze', '--run', run,
                              '--out', self.cwd / 'synthetic-predictions')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(pin(Path(receipt['path']).parent, 'predictions.json')['sha256'],
                         receipt['sha256'])
        result = self.command(moved / EVALUATOR, 'validate',
                              '--predictions', receipt['path'],
                              '--predictions-sha256', receipt['sha256'])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        replay = json.loads(result.stdout)
        self.assertEqual(replay['runtime_profile_id'], 'current-runtime')
        self.assertEqual(replay['archive_profile_id'], 'current-predictions')


if __name__ == '__main__':
    unittest.main()
