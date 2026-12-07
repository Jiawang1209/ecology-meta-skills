"""Project entry is a view over canonical contracts, never a scientific registry."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SPEC = importlib.util.find_spec('research_pipeline.review_project')
PROJECT = __import__('research_pipeline.review_project', fromlist=['']) if SPEC else None


def tree(path):
    return {str(p.relative_to(path)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in path.rglob('*') if p.is_file()}


class ReviewProjectTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(PROJECT, 'project entry implementation missing')
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / 'originals'; self.source.mkdir()
        (self.source / 'paper.txt').write_text('User supplied bytes; no scientific classification.\n')

    def init(self, **kwargs):
        return PROJECT.init_project(self.root / 'review', question='Does grazing affect soil C?',
                                    brief='Retain unknown n; no automatic adoption.', **kwargs)

    def test_question_only_bootstrap_does_not_invent_research_records_or_probe(self):
        with patch('research_pipeline.doctor.report', side_effect=AssertionError('unexpected probe')):
            manifest = self.init()
        meta = json.loads(manifest.read_text())
        report = PROJECT.status(manifest)
        self.assertEqual(report['question'], 'Does grazing affect soil C?')
        self.assertEqual(meta['artifacts'], {})
        self.assertIsNone(meta['inventory'])
        self.assertEqual(report['inventory']['state'], 'not_supplied')
        self.assertFalse(report['capabilities']['probe_requested'])
        self.assertEqual(report['reading']['state'], 'not_registered')
        self.assertEqual(report['run_goals']['state'], 'not_registered')
        self.assertIsNone(report['requested_inference_fulfilled'])
        self.assertFalse(report['human_reviewed'])
        self.assertEqual(set(tree(manifest.parent)), {'project.json', 'brief.json', 'capabilities.json'})

    def test_bounded_inventory_preserves_sources_and_source_availability_is_explicit(self):
        before = tree(self.source)
        manifest = self.init(source_root=self.source, policy=dict(max_files=2, max_entries=10,
            max_depth=2, max_file_bytes=1024, max_total_hash_bytes=1024, total_deadline_seconds=5))
        self.assertEqual(tree(self.source), before)
        report = PROJECT.status(manifest)
        self.assertEqual(report['inventory']['state'], 'validated_inventory')
        self.assertEqual(report['inventory']['source_availability'], 'unknown')
        self.assertEqual(report['inventory']['report']['source_integrity'], 'not_checked')
        self.assertEqual(PROJECT.status(manifest, source_root=self.source)['inventory']['report']['source_integrity'], 'checked')
        (self.source / 'paper.txt').write_text('changed')
        self.assertEqual(PROJECT.status(manifest, source_root=self.source)['inventory']['state'], 'invalid')
        self.assertEqual(report['reading']['state'], 'not_registered')

    def test_rejects_existing_output_and_both_overlap_directions_including_alias(self):
        manifest = self.init()
        before = tree(self.root)
        with self.assertRaises(ValueError): self.init()
        for out, source in [(self.source / 'new', self.source), (self.root / 'new', self.root / 'new' / 'future')]:
            with self.assertRaises(ValueError): PROJECT.init_project(out, question='Q', source_root=source)
        alias = self.root / 'alias'; alias.symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(ValueError):
            PROJECT.init_project(alias / 'new', question='Q', source_root=self.source)
        self.assertEqual(tree(self.root), before)

    def test_missing_or_tampered_bootstrap_records_fail_without_rewriting(self):
        manifest = self.init()
        record = manifest.parent / 'brief.json'; record.write_text('{}')
        before = tree(manifest.parent)
        with self.assertRaises(ValueError): PROJECT.status(manifest)
        self.assertEqual(tree(manifest.parent), before)
        record.unlink()
        with self.assertRaises((ValueError, OSError)): PROJECT.status(manifest)

    def test_inventory_metadata_tamper_is_invalid_never_complete(self):
        manifest = self.init(source_root=self.source)
        (manifest.parent / 'inventory' / 'files.json').write_text('{}')
        report = PROJECT.status(manifest)
        self.assertEqual(report['inventory']['state'], 'invalid')
        self.assertIsNone(report['requested_inference_fulfilled'])

    def test_explicit_probes_are_captured_only_on_request(self):
        from research_pipeline import doctor
        report = dict(schema_version=doctor.SCHEMA, capabilities={}, scientific_readiness_assessed=False)
        with patch.object(doctor, 'report', return_value=report) as probe:
            manifest = self.init(probe_capabilities=True)
        probe.assert_called_once()
        self.assertTrue(PROJECT.status(manifest)['capabilities']['probe_requested'])

    def test_canonical_run_receipt_preserves_completed_work_unfulfilled_goal(self):
        import test_run_contract
        fixture = test_run_contract.RunContractTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        expected = fixture.evaluate()
        manifest = self.init()
        linked = PROJECT.link(manifest, 'run_contract', fixture.root / 'evaluation', self.root / 'review' / 'linked.json')
        original = PROJECT.status(manifest)
        report = PROJECT.status(linked)
        self.assertEqual(original['run_goals']['state'], 'not_registered')
        self.assertEqual(report['run_goals']['report'], expected)
        self.assertTrue(report['run_goals']['report']['workflow_complete'])
        self.assertFalse(report['run_goals']['report']['requested_inference_fulfilled'])
        self.assertIsNone(report['workflow_complete'])
        self.assertIsNone(report['requested_inference_fulfilled'])
        self.assertEqual(report['run_goals']['project_binding'], 'not_assessed')
        self.assertEqual(report['reading']['state'], 'not_registered')
        self.assertEqual(report['analysis']['state'], 'not_registered')
        (fixture.root / 'evaluation' / 'evidence.json').write_text('{}')
        self.assertEqual(PROJECT.status(linked)['run_goals']['state'], 'invalid')
        shutil.rmtree(fixture.root / 'evaluation')
        self.assertEqual(PROJECT.status(linked)['run_goals']['state'], 'unavailable')

    def test_link_requires_valid_canonical_artifact_and_explicit_new_same_project_file(self):
        manifest = self.init()
        fake = self.root / 'fake'; fake.mkdir(); (fake / 'receipt.json').write_text('{}')
        before = tree(manifest.parent)
        for kind, target in [('run_contract', fake), ('invented', fake)]:
            with self.assertRaises((ValueError, OSError)):
                PROJECT.link(manifest, kind, target, manifest.parent / 'new.json')
        with self.assertRaises(ValueError): PROJECT.link(manifest, 'run_contract', fake, manifest)
        with self.assertRaises(ValueError): PROJECT.link(manifest, 'run_contract', fake, self.root / 'elsewhere.json')
        self.assertEqual(tree(manifest.parent), before)

    def test_real_adaptive_status_deep_replay_without_events_or_checkpoint_writes(self):
        import test_adaptive_project
        fixture = test_adaptive_project.AdaptiveProjectTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        artifact = fixture.project()
        manifest = self.init()
        linked = PROJECT.link(manifest, 'adaptive_project', artifact.parent, manifest.parent / 'reading.json')
        before = tree(fixture.root)
        report = PROJECT.status(linked)
        self.assertEqual(report['reading']['state'], 'validated_reading_status')
        self.assertEqual(len(report['reading']['report']['papers']), 2)
        self.assertEqual(tree(fixture.root), before)
        (artifact.parent / 'events' / '0000000001.json').write_text('{}')
        self.assertEqual(PROJECT.status(linked)['reading']['state'], 'invalid')

    def test_real_preparation_and_export_are_distinct_from_model_and_report_fulfillment(self):
        from research_pipeline import excel_export
        import test_excel_export
        # Use the canonical loader and explicit engineering-only input.
        spec = importlib.util.spec_from_file_location('project_test_prepare', ROOT / 'skills/ecology-meta-analysis/scripts/prepare.py')
        prepare = importlib.util.module_from_spec(spec); spec.loader.exec_module(prepare)
        prepared = self.root / 'prepared'
        prepare.prepare(ROOT / 'examples/meta-analysis/input.json', prepared)
        manifest = self.init()
        linked = PROJECT.link(manifest, 'analysis_prepared', prepared, manifest.parent / 'analysis.json')
        report = PROJECT.status(linked)
        self.assertEqual(report['analysis']['state'], 'validated_preparation')
        self.assertEqual(report['analysis']['model_execution'], 'not_assessed')
        fixture = test_excel_export.ExcelExportTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        export = excel_export.export(fixture.root / 'export', selections=[('P1', fixture.selection())], backend='basic')
        linked = PROJECT.link(linked, 'excel_export', export, manifest.parent / 'export.json')
        report = PROJECT.status(linked)
        self.assertEqual(report['reporting']['state'], 'validated_evidence_export')
        self.assertIsNone(report['requested_inference_fulfilled'])
        self.assertFalse(report['human_reviewed'])

    def test_relocated_internal_preparation_and_unavailable_external_reference(self):
        from test_run_contract import PREP
        manifest = self.init()
        prepared = manifest.parent / 'prepared'
        PREP.prepare(ROOT / 'examples/meta-analysis/input.json', prepared)
        linked = PROJECT.link(manifest, 'analysis_prepared', prepared, manifest.parent / 'analysis.json')
        ref = json.loads(linked.read_text())['artifacts']['analysis_prepared']
        self.assertEqual(ref['location'], 'internal')
        self.assertEqual(ref['path'], 'prepared')
        before = tree(manifest.parent)
        moved = self.root / 'moved-review'; shutil.move(manifest.parent, moved)
        report = PROJECT.status(moved / linked.name)
        self.assertEqual(report['analysis']['state'], 'validated_preparation')
        self.assertEqual(tree(moved), before)

    def test_default_inventory_status_does_not_guess_external_source_availability(self):
        manifest = self.init(source_root=self.source)
        shutil.rmtree(self.source)
        report = PROJECT.status(manifest)
        self.assertEqual(report['inventory']['state'], 'validated_inventory')
        self.assertEqual(report['inventory']['source_availability'], 'unknown')
        self.assertEqual(PROJECT.status(manifest, source_root=self.source)['inventory']['state'], 'invalid')

    def test_internal_artifact_symlink_invalidates_only_its_view(self):
        import test_run_contract
        fixture = test_run_contract.RunContractTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        expected = fixture.evaluate()
        manifest = self.init()
        prepared = manifest.parent / 'prepared'
        test_run_contract.PREP.prepare(ROOT / 'examples/meta-analysis/input.json', prepared)
        first = PROJECT.link(manifest, 'analysis_prepared', prepared, manifest.parent / 'analysis.json')
        linked = PROJECT.link(first, 'run_contract', fixture.root / 'evaluation', manifest.parent / 'run.json')
        relocated = self.root / 'moved-prepared'; shutil.move(prepared, relocated)
        prepared.symlink_to(relocated, target_is_directory=True)
        report = PROJECT.status(linked)
        self.assertEqual(report['analysis']['state'], 'invalid')
        self.assertEqual(report['run_goals']['state'], 'validated_run_receipt')
        self.assertEqual(report['run_goals']['report'], expected)

    def test_malformed_legacy_artifact_exception_isolated_from_independent_valid_run(self):
        import test_adaptive_project, test_run_contract
        adaptive = test_adaptive_project.AdaptiveProjectTests(); adaptive.setUp(); self.addCleanup(adaptive.doCleanups)
        artifact = adaptive.project()
        run = test_run_contract.RunContractTests(); run.setUp(); self.addCleanup(run.doCleanups)
        expected = run.evaluate()
        manifest = self.init()
        first = PROJECT.link(manifest, 'adaptive_project', artifact, manifest.parent / 'reading.json')
        linked = PROJECT.link(first, 'run_contract', run.root / 'evaluation', manifest.parent / 'run.json')
        (artifact.parent / 'events' / '00000001.json').write_text('[]')
        report = PROJECT.status(linked)
        self.assertEqual(report['reading']['state'], 'invalid')
        self.assertEqual(report['reading']['error_type'], 'AttributeError')
        self.assertEqual(report['run_goals']['state'], 'validated_run_receipt')
        self.assertEqual(report['run_goals']['report'], expected)

    def test_link_rejects_nonanchor_file_inside_valid_package(self):
        from test_run_contract import PREP
        manifest = self.init()
        prepared = self.root / 'prepared'
        PREP.prepare(ROOT / 'examples/meta-analysis/input.json', prepared)
        with self.assertRaises(ValueError):
            PROJECT.link(manifest, 'analysis_prepared', prepared / 'input.json', manifest.parent / 'new.json')
        self.assertFalse((manifest.parent / 'new.json').exists())

    def test_manifest_external_receipt_and_internal_path_fence(self):
        manifest = self.init()
        sha = hashlib.sha256(manifest.read_bytes()).hexdigest()
        PROJECT.status(manifest, expected_sha256=sha)
        with self.assertRaises(ValueError): PROJECT.status(manifest, expected_sha256='0' * 64)
        meta = json.loads(manifest.read_text()); meta['brief']['path'] = '../originals/paper.txt'
        manifest.write_text(json.dumps(meta))
        with self.assertRaises(ValueError): PROJECT.status(manifest)

    def test_relocated_whole_bundle_cold_start_and_status_from_unrelated_cwd_python_no_site(self):
        from tools.build_skill_bundle import build_bundle
        bundle = build_bundle(self.root / 'bundle')
        moved = self.root / 'moved'; shutil.move(bundle, moved)
        work = self.root / 'outside'; work.mkdir()
        script = moved / 'research_pipeline/review_project.py'
        env = dict(__import__('os').environ); env.pop('PYTHONPATH', None)
        def cli(*args):
            result = subprocess.run([sys.executable, '-B', '-S', str(script), *map(str, args)],
                cwd=work, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        initialized = cli('init', '--question', 'Cold question', '--out', moved / 'work')
        manifest = moved / 'work/project.json'
        self.assertEqual(initialized['project_sha256'], hashlib.sha256(manifest.read_bytes()).hexdigest())
        prepared = moved / 'work/prepared'
        preparation = subprocess.run([sys.executable, '-B', '-S',
            str(moved / 'skills/ecology-meta-analysis/scripts/prepare.py'),
            str(moved / 'examples/meta-analysis/shared-input.json'), '--out', str(prepared)],
            cwd=work, env=env, capture_output=True, text=True)
        self.assertEqual(preparation.returncode, 0, preparation.stderr)
        cli('link', manifest, '--kind', 'analysis_prepared', '--artifact', prepared,
            '--out', moved / 'work/analysis.json')
        before = tree(moved)
        report = cli('status', moved / 'work/analysis.json')
        self.assertEqual(report['analysis']['state'], 'validated_preparation')
        self.assertEqual(report['question'], 'Cold question')
        self.assertIsNone(report['requested_inference_fulfilled'])
        self.assertEqual(tree(moved), before)
        remapped = self.root / 'relocated'; shutil.move(moved, remapped)
        script = remapped / 'research_pipeline/review_project.py'
        self.assertEqual(cli('status', remapped / 'work/analysis.json')['question'], 'Cold question')


if __name__ == '__main__': unittest.main()
