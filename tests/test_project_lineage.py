"""Exact retained ancestry is structural evidence, never scientific approval."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from research_pipeline import review_project as project, research_delivery
import test_review_methods
from test_run_contract import PREP
from test_review_project import tree


class ProjectLineageTests(unittest.TestCase):
    def setUp(self):
        fixture = test_review_methods.MethodsTests()
        fixture.setUp(); self.addCleanup(fixture.doCleanups)
        self.f = fixture
        self.root = fixture.root
        fixture.f.package(); fixture.f.evaluate('analysis-run')
        fixture.run = self.root / 'analysis-run'
        fixture.value['run_manifest_sha256'] = self.sha(fixture.run / 'manifest.json')
        fixture.assess()
        self.delivery = research_delivery.build(self.root / 'methods/manifest.json', self.root / 'delivery',
            expected_sha256=self.sha(self.root / 'methods/manifest.json')).parent
        self.manifest = project.init_project(self.root / 'project', question='Unassessed initial question')

    @staticmethod
    def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

    def linked(self, prepared=None, run=None, delivery=None):
        paths = dict(analysis_prepared=prepared or self.root / 'prepared',
                     run_contract=run or self.f.run, research_delivery=delivery or self.delivery)
        manifest = self.manifest
        for index, (kind, path) in enumerate(paths.items()):
            manifest = project.link(manifest, kind, path, manifest.parent / ('links-%s-%s.json' % (len(list(manifest.parent.iterdir())), index)))
        return manifest

    def checks(self, manifest):
        report = project.status(manifest)
        self.assertIn('lineage', report, 'read-only lineage diagnostics missing')
        self.assertIsNone(report['workflow_complete'])
        self.assertIsNone(report['requested_inference_fulfilled'])
        self.assertEqual(report['lineage']['scientific_linkage'], 'not_assessed')
        self.assertEqual(report['lineage']['adaptive_project'], 'not_assessed')
        self.assertEqual(report['lineage']['excel_export'], 'not_assessed')
        return report['lineage']['checks']

    def test_native_closures_match_and_status_never_writes_or_executes(self):
        manifest = self.linked(); before = tree(self.root)
        with patch('subprocess.run', side_effect=AssertionError('unexpected execution')):
            checks = self.checks(manifest)
        self.assertEqual({value['state'] for value in checks.values()}, {'matched'})
        self.assertEqual(checks['analysis_prepared_to_run_contract']['retained_paths'], ['analyses/0/manifest.json'])
        self.assertEqual(tree(self.root), before)

    def test_missing_registered_artifacts_are_not_assessed(self):
        self.assertEqual({v['state'] for v in self.checks(self.manifest).values()}, {'not_assessed'})

    def test_same_ids_different_input_bytes_are_not_retained_ancestors(self):
        data = json.loads((self.root / 'analysis-input.json').read_text())
        data['comparisons'][0]['treatment']['mean']['value'] = 123
        source = self.root / 'alternative-input.json'; source.write_text(json.dumps(data))
        other = self.root / 'alternative'; PREP.prepare(source, other)
        checks = self.checks(self.linked(prepared=other))
        self.assertEqual(checks['analysis_prepared_to_run_contract']['state'], 'not_found')
        self.assertEqual(checks['analysis_prepared_to_research_delivery']['state'], 'not_found')
        self.assertEqual(checks['run_contract_to_research_delivery']['state'], 'matched')

    def test_same_ids_changed_source_bytes_do_not_match_run_ancestry(self):
        # A second native run with unchanged labels and analysis but changed source evidence.
        original = self.root / 'old-prepared'
        (self.root / 'prepared').rename(original)
        self.f.f.source.write_text('Different actual source bytes under the same source ID')
        self.f.f.evidence['sources'][0].update(self.f.f.pin(self.f.f.source))
        self.f.f.package(); self.f.f.evaluate('other-run')
        checks = self.checks(self.linked(prepared=original, run=self.root / 'other-run'))
        self.assertEqual(checks['run_contract_to_research_delivery']['state'], 'not_found')
        self.assertEqual(checks['analysis_prepared_to_research_delivery']['state'], 'matched')

    def test_damage_isolated_from_other_valid_views_and_edges(self):
        manifest = self.linked()
        (self.f.run / 'evidence.json').write_text('{}')
        report = project.status(manifest)
        self.assertEqual(report['run_goals']['state'], 'invalid')
        self.assertEqual(report['delivery']['state'], 'validated_research_delivery')
        checks = self.checks(manifest)
        self.assertEqual(checks['analysis_prepared_to_research_delivery']['state'], 'matched')
        self.assertEqual(checks['run_contract_to_research_delivery']['state'], 'not_assessed')
        self.assertEqual(checks['analysis_prepared_to_run_contract']['state'], 'not_assessed')

    def test_all_internal_references_relocate_with_exact_matches(self):
        paths = []
        for name, original in [('prepared', self.root / 'prepared'), ('run', self.f.run), ('delivery', self.delivery)]:
            path = self.manifest.parent / name; shutil.copytree(original, path); paths.append(path)
        manifest = self.linked(*paths)
        moved = self.root / 'relocated'; shutil.move(manifest.parent, moved)
        before = tree(moved)
        self.assertEqual({v['state'] for v in self.checks(moved / manifest.name).values()}, {'matched'})
        self.assertEqual(tree(moved), before)

    def test_retained_preparation_paths_are_typed_by_contract_not_directory_name(self):
        # A valid legacy local path must not be mistaken for a delivery run edge.
        retained = self.f.run / 'methods/run'; retained.parent.mkdir()
        shutil.move(self.f.run / 'analyses/0', retained)
        evidence_path = self.f.run / 'evidence.json'
        evidence = json.loads(evidence_path.read_text()); evidence['analyses'][0]['path'] = 'methods/run'
        evidence_path.write_text(json.dumps(evidence))
        from research_pipeline import run_contract
        anchor = self.f.run / 'manifest.json'
        anchor.write_bytes(run_contract._bytes(dict(schema_version='autonomous-run-files/1',
                                                   files=run_contract._files(self.f.run))))
        checks = self.checks(self.linked())
        self.assertEqual(checks['analysis_prepared_to_run_contract']['state'], 'matched')
        self.assertEqual(checks['analysis_prepared_to_run_contract']['retained_paths'], ['methods/run/manifest.json'])

    def test_canonical_legacy_external_analysis_path_is_not_followed_for_lineage(self):
        # Legacy run replay accepts a sibling prepared package; lineage must
        # explicitly decline this relationship rather than follow its hint.
        evidence_path = self.f.run / 'evidence.json'
        evidence = json.loads(evidence_path.read_text())
        evidence['analyses'][0]['path'] = '../prepared'
        evidence_path.write_text(json.dumps(evidence))
        anchor = self.f.run / 'manifest.json'; value = json.loads(anchor.read_text())
        value['files']['evidence.json'] = self.sha(evidence_path)
        anchor.write_text(json.dumps(value))
        manifest = self.linked()
        self.assertEqual(project.status(manifest)['run_goals']['state'], 'validated_run_receipt')
        checks = self.checks(manifest)
        self.assertEqual(checks['analysis_prepared_to_run_contract']['state'], 'not_assessed')
        self.assertEqual(checks['analysis_prepared_to_research_delivery']['state'], 'matched')

    def test_repinning_changed_delivery_summary_cannot_forge_lineage(self):
        manifest = self.linked()
        path = self.delivery / 'summary.json'; summary = json.loads(path.read_text())
        summary['analyses'][0]['prepared_path'] = '../prepared'
        path.write_text(json.dumps(summary))
        anchor = self.delivery / 'manifest.json'; value = json.loads(anchor.read_text())
        value['files']['summary.json'] = self.sha(path); anchor.write_text(json.dumps(value))
        meta = json.loads(manifest.read_text()); meta['artifacts']['research_delivery']['anchor']['sha256'] = self.sha(anchor)
        manifest.write_text(json.dumps(meta))
        checks = self.checks(manifest)
        self.assertEqual(checks['analysis_prepared_to_research_delivery']['state'], 'not_assessed')
        self.assertEqual(checks['analysis_prepared_to_run_contract']['state'], 'matched')


if __name__ == '__main__': unittest.main()
