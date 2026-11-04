"""Engineering acceptance only; synthetic fixtures are not human gold."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

import test_reviewed_dataset as dataset_tests

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'benchmarks/validate_review_closure.py'
spec = importlib.util.spec_from_file_location('review_closure_benchmark', SCRIPT)
benchmark = importlib.util.module_from_spec(spec) if SCRIPT.is_file() else None
if benchmark is not None:
    spec.loader.exec_module(benchmark)


class ReviewClosureBenchmarkTests(unittest.TestCase):
    # Reuse fixture operations, never inherit another TestCase's test methods.
    save = dataset_tests.ReviewedDatasetTests.save
    event = dataset_tests.ReviewedDatasetTests.event
    record = dataset_tests.ReviewedDatasetTests.record
    researcher_record = dataset_tests.ReviewedDatasetTests.researcher_record
    accept = dataset_tests.ReviewedDatasetTests.accept

    def setUp(self):
        self.assertIsNotNone(benchmark, 'R3 review closure benchmark is not implemented')
        dataset_tests.ReviewedDatasetTests.setUp(self)
        self.accept()
        self.accept(mapping=True)
        self.reviewed = dataset_tests.reviewed.materialize_reviewed(self.review, self.root/'dataset')
        self.manifest = self.root/'cases.json'
        self.data = dict(manifest_version='1.0', cases=[dict(
            case_id='synthetic-001', paper_id='SYNTHETIC', kind='synthetic',
            reviewed=dict(path='dataset/reviewed.json', sha256=dataset_tests.fixtures.digest(self.reviewed)))])
        self.write_manifest()

    def write_manifest(self):
        self.manifest.write_text(json.dumps(self.data), encoding='utf-8')

    def run_report(self, name='report'):
        return benchmark.run_benchmark(self.manifest, self.root/name)

    def test_replays_actual_fields_and_cli_with_no_independent_reference(self):
        before = {p: p.read_bytes() for p in self.reviewed.parent.rglob('*') if p.is_file()}
        result = subprocess.run([sys.executable, str(SCRIPT), '--manifest', str(self.manifest),
                                 '--out', str(self.root/'report')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        folder = self.root/'report'
        self.assertEqual({p.name for p in folder.iterdir()}, {'summary.json', 'review.md'})
        summary = json.loads((folder/'summary.json').read_text())
        self.assertFalse(summary['self_contained'])
        self.assertFalse(summary['analysis_ready'])
        self.assertEqual(summary['gates']['independent_numeric_validation'], 'not_evaluable')
        self.assertEqual(summary['gates']['human_scientific_confirmation'], 'pending_human')
        case = summary['cases'][0]
        actual = dataset_tests.reviewed.validate_reviewed(self.reviewed)['fields']
        self.assertEqual(case['fields'], actual)
        self.assertEqual(case['counts']['applied'], sum(r['status']=='applied' for r in actual))
        self.assertEqual(case['counts']['human_confirmed'], 0)
        self.assertEqual(case['counts']['pending_human'], len(actual))
        self.assertEqual(case['validation']['input_sources'], 'verified')
        self.assertEqual(case['validation']['scientific_snapshot'], 'replayed')
        self.assertEqual(case['validation']['lineage'], 'replayed')
        self.assertTrue(case['target_fingerprints']['parent'])
        row = next(r for r in case['fields'] if r['status']=='applied')
        self.assertEqual(row['applied_value'], 10)
        self.assertEqual(row['raw_token']['text'], '10')
        self.assertEqual(before, {p: p.read_bytes() for p in self.reviewed.parent.rglob('*') if p.is_file()})
        self.assertNotIn('accuracy', summary)
        self.assertNotIn('precision', summary)
        self.assertIn('not_evaluable', (folder/'review.md').read_text())

    def test_pin_or_edited_source_body_fails_without_publishing(self):
        original = copy.deepcopy(self.data)
        self.data['cases'][0]['reviewed']['sha256'] = '0'*64
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, 'SHA'):
            self.run_report('bad-pin')
        self.assertFalse((self.root/'bad-pin').exists())
        self.data = original
        self.write_manifest()
        source = self.reviewed.parent/'review/target/reported/extraction.json'
        extraction = json.loads(source.read_text())
        source_ref = next(s for s in extraction['sources'] if s['source_id']=='S1')
        body = dataset_tests.reviews._safe_reference(source.parent, source_ref['path'])
        body.write_bytes(body.read_bytes()+b' altered body')
        with self.assertRaises(ValueError):
            self.run_report('bad-body')
        self.assertFalse((self.root/'bad-body').exists())

    def test_declared_paper_must_match_actual_b1_paper(self):
        self.data['cases'][0]['paper_id'] = 'ANOTHER-PAPER'
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, 'paper'):
            self.run_report()
        self.assertFalse((self.root/'report').exists())

    def test_duplicate_cases_papers_or_datasets_are_not_independent_cases(self):
        first = self.data['cases'][0]
        for changes in ({}, {'case_id':'second'}, {'case_id':'second', 'paper_id':'OTHER'}):
            self.data['cases'] = [first, dict(copy.deepcopy(first), **changes)]
            self.write_manifest()
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.run_report()
        self.assertFalse((self.root/'report').exists())

    def test_manifest_rejects_injected_expectations_and_unknown_version(self):
        for change in (dict(manifest_version='2.0'), dict(expected_applied=999), dict(cases=[])):
            data = dict(self.data, **change)
            self.manifest.write_text(json.dumps(data))
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_report()
        self.assertFalse((self.root/'report').exists())

    def test_existing_output_and_symlink_inputs_or_parent_are_refused(self):
        folder = self.root/'existing'
        folder.mkdir()
        marker = folder/'keep.txt'
        marker.write_text('unchanged')
        with self.assertRaises(ValueError):
            self.run_report('existing')
        self.assertEqual(marker.read_text(), 'unchanged')
        alias = self.root/'alias'
        alias.symlink_to(self.reviewed.parent, target_is_directory=True)
        self.data['cases'][0]['reviewed']['path'] = 'alias/reviewed.json'
        self.write_manifest()
        with self.assertRaises(ValueError):
            self.run_report('input-symlink')
        self.data['cases'][0]['reviewed']['path'] = 'dataset/reviewed.json'
        self.write_manifest()
        with self.assertRaises(ValueError):
            benchmark.run_benchmark(self.manifest, alias/'nested/report')
        self.assertFalse((self.reviewed.parent/'nested').exists())
        manifest_alias = self.root/'manifest-alias.json'
        manifest_alias.symlink_to(self.manifest)
        with self.assertRaises(ValueError):
            benchmark.run_benchmark(manifest_alias, self.root/'manifest-symlink')


if __name__ == '__main__':
    unittest.main()
