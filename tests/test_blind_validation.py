"""Blind enrollment contracts; all readings in these tests are synthetic."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'benchmarks/blind_validation.py'


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result


class BlindValidationTests(unittest.TestCase):
    def setUp(self):
        fixture = module(ROOT / 'tests/test_scientific_behavior.py', 'fixture')
        self.fixture = fixture.ScientificBehaviorTests(); self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.spec = dict(schema_version='blind-validation-enrollment@1',
                         question='Synthetic leaf and root biomass under mineral supply',
                         frozen_at='2025-12-31T23:59:00Z', numeric_tolerance=dict(absolute=0.0, relative=0.0),
                         known_exposed=dict(report_ids=[], family_ids=[]),
                         families=[dict(family_id='F', novelty='unverified', rationale='No known overlap; identity not independently verified')],
                         cases=[dict(case_id='C', report_id='report-1', family_ids=['F'], split='holdout',
                                     sources=[dict(source_id='S', **self.fixture.pin(self.fixture.source))])])

    def api(self):
        self.assertTrue(SCRIPT.is_file(), 'Blind enrollment harness is not implemented')
        return module(SCRIPT, 'blind_validation')

    def enroll(self):
        self.api().enroll(self.fixture.write('enrollment-input.json', self.spec), self.root / 'enrollment')
        return hashlib.sha256((self.root / 'enrollment/enrollment.json').read_bytes()).hexdigest()

    def archive(self, change=None):
        path, digest = self.fixture.protocol()
        if change:
            change(self.fixture.protocol_data)
            path = self.fixture.write('protocol.json', self.fixture.protocol_data)
            digest = self.fixture.pin(path)['sha256']
        self.fixture.api().evaluate(path, self.root / 'evaluation', protocol_sha256=digest)
        return self.fixture.write('submissions.json', [dict(case_id='C', archive=str(self.root / 'evaluation'), protocol_sha256=digest)])

    def aggregate(self, submissions, digest, name='aggregate'):
        return self.api().aggregate(self.root / 'enrollment', submissions, self.root / name, enrollment_sha256=digest)

    def test_enrollment_is_movable_and_preserves_unverified_novelty(self):
        digest = self.enroll()
        moved = self.root / 'moved'; shutil.move(self.root / 'enrollment', moved)
        self.fixture.source.unlink()
        value = self.api().validate(moved, enrollment_sha256=digest)
        self.assertEqual(value['families'][0]['novelty'], 'unverified')
        self.assertEqual(value['cases'][0]['split'], 'holdout')

    def test_existing_enrollment_and_aggregate_outputs_are_refused(self):
        digest = self.enroll(); path = self.fixture.write('input-again.json', self.spec)
        with self.assertRaises(FileExistsError):
            self.api().enroll(path, self.root / 'enrollment')
        submissions = self.archive(); self.aggregate(submissions, digest)
        with self.assertRaises(FileExistsError):
            self.aggregate(submissions, digest)

    def test_known_report_and_family_holdouts_are_rejected(self):
        for key, identity in [('report_ids', 'report-1'), ('family_ids', 'F')]:
            with self.subTest(key=key):
                self.spec['known_exposed'][key] = [identity]
                with self.assertRaisesRegex(ValueError, 'exposed|holdout'):
                    self.enroll()
                self.spec['known_exposed'][key] = []

    def test_dev_and_holdout_cannot_share_a_family(self):
        extra = copy.deepcopy(self.spec['cases'][0]); extra.update(case_id='D', report_id='report-2', split='dev')
        extra['sources'][0].update(path=str(self.fixture.write('other.json', {})), sha256=self.fixture.pin(self.root / 'other.json')['sha256'])
        self.spec['cases'].append(extra)
        with self.assertRaisesRegex(ValueError, 'family|overlap'):
            self.enroll()

    def test_duplicates_source_tamper_naive_time_and_false_verified_claim_are_rejected(self):
        original = copy.deepcopy(self.spec)
        mutations = [lambda s: s['cases'].append(copy.deepcopy(s['cases'][0])),
                     lambda s: s['cases'][0]['sources'].append(copy.deepcopy(s['cases'][0]['sources'][0])),
                     lambda s: s['cases'][0]['sources'][0].update(sha256='0' * 64),
                     lambda s: s.update(frozen_at='2025-12-31T23:59:00'),
                     lambda s: s['families'][0].update(novelty='verified')]
        for mutate in mutations:
            self.spec = copy.deepcopy(original); mutate(self.spec)
            with self.subTest(spec=self.spec), self.assertRaises(ValueError):
                self.enroll()

    def test_enrollment_manifest_and_retained_source_tampering_are_detected(self):
        digest = self.enroll(); manifest = self.root / 'enrollment/enrollment.json'
        original = manifest.read_bytes(); manifest.write_bytes(original + b' ')
        with self.assertRaisesRegex(ValueError, 'SHA256'):
            self.api().validate(manifest.parent, enrollment_sha256=digest)
        manifest.write_bytes(original)
        retained = next((manifest.parent / 'sources').iterdir()); retained.write_text('tampered')
        with self.assertRaisesRegex(ValueError, 'SHA256'):
            self.api().validate(manifest.parent, enrollment_sha256=digest)

    def test_aggregation_replays_inputs_ignores_results_and_counts_fixed_denominators(self):
        self.fixture.before['records'][0]['fields']['n']['value'] = 8
        digest = self.enroll(); submissions = self.archive()
        (self.root / 'evaluation/results.json').write_text('{"substituted":true}')
        result = self.aggregate(submissions, digest)
        self.assertEqual(result['cases'][0]['reference']['kind'], 'synthetic')
        self.assertEqual(result['totals']['before']['target_coverage'], dict(denominator=1, covered=1))
        self.assertEqual(result['totals']['before']['numeric_agreement']['correct'], 2)
        self.assertGreater(result['totals']['review']['corrected_errors'], 0)
        self.assertEqual(result['totals']['reference_kinds'], {'synthetic': 1})
        self.assertEqual(result['totals']['before']['semantic_agreement']['correct'], 17)
        self.assertEqual(result['boundary_status'], 'declared_not_authenticated')

    def test_extraction_scope_diagnostics_survive_trusted_aggregation_without_changing_raw_totals(self):
        self.fixture.before['records'][0].update(adopted=False, complete=False, resolved=False)
        digest = self.enroll()
        submissions = self.archive(lambda p: p.update(assessment_scope='extraction_only'))
        expected = json.loads((self.root / 'evaluation/results.json').read_text())
        (self.root / 'evaluation/results.json').write_text('{}')
        result = self.aggregate(submissions, digest)
        case = result['cases'][0]
        self.assertEqual(case['assessment'], expected['assessment'])
        self.assertIn('target:T1:missed_adoption', case['before']['errors'])
        self.assertEqual(case['assessment']['before']['requested_task_errors'], [])
        self.assertIn('target:T1:missed_adoption', case['review']['corrected_errors'])
        self.assertEqual(result['totals']['review']['corrected_errors'], 1)
        adoption_review = case['assessment']['review']['domains']['adoption']
        self.assertEqual(adoption_review['corrected_errors'], ['target:T1:missed_adoption'])
        self.assertEqual(adoption_review['requested_task_corrected_errors'], [])

    def test_question_tolerance_and_source_bindings_cannot_be_substituted(self):
        mutations = [lambda p: p.update(question='Another question'),
                     lambda p: p.update(numeric_tolerance=dict(absolute=100, relative=0)),
                     lambda p: p['sources'][0].update(source_id='another')]
        # Valid scorer archives can still be incompatible with this enrollment.
        for i, mutate in enumerate(mutations[:2]):
            with self.subTest(index=i):
                digest = self.enroll(); submissions = self.archive(mutate)
                with self.assertRaisesRegex(ValueError, 'binding|question|tolerance'):
                    self.aggregate(submissions, digest)
                shutil.rmtree(self.root / 'enrollment'); shutil.rmtree(self.root / 'evaluation')

    def test_changed_source_with_valid_new_protocol_is_rejected(self):
        digest = self.enroll(); self.fixture.source.write_text('Different scientific source')
        submissions = self.archive()
        with self.assertRaisesRegex(ValueError, 'source|binding'):
            self.aggregate(submissions, digest)

    def test_extractor_must_start_strictly_after_enrollment(self):
        self.spec['frozen_at'] = self.fixture.before['started_at']; digest = self.enroll()
        with self.assertRaisesRegex(ValueError, 'enrollment|chronolog'):
            self.aggregate(self.archive(), digest)

    def test_missing_duplicate_and_wrong_protocol_digest_submissions_fail(self):
        digest = self.enroll(); submissions = self.archive(); original = json.loads(submissions.read_text())
        for rows in ([], original + original, [dict(original[0], protocol_sha256='0' * 64)]):
            self.fixture.write('submissions.json', rows)
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.aggregate(submissions, digest)

    def test_archive_input_tamper_is_rejected_during_replay(self):
        digest = self.enroll(); submissions = self.archive()
        pins = json.loads((self.root / 'evaluation/pins.json').read_text())
        entry = next(p for p in pins['inputs'] if p['role'] == 'before')
        (self.root / 'evaluation' / entry['copy']).write_text('{}')
        with self.assertRaisesRegex(ValueError, 'SHA256'):
            self.aggregate(submissions, digest)

    def test_verified_family_holdout_requires_and_retains_evidence(self):
        self.spec['families'][0].update(novelty='verified', verification_evidence='Independent registry audit record A')
        digest = self.enroll(); result = self.aggregate(self.archive(), digest)
        self.assertEqual(result['groups']['verified_family_holdout']['before']['target_coverage']['denominator'], 1)
        self.assertEqual(result['groups']['unverified_family_holdout']['before']['target_coverage']['denominator'], 0)

    def test_unverified_holdout_cannot_contribute_to_verified_family_group(self):
        digest = self.enroll(); result = self.aggregate(self.archive(), digest)
        self.assertEqual(result['groups']['verified_family_holdout']['before']['target_coverage']['denominator'], 0)
        self.assertEqual(result['groups']['unverified_family_holdout']['before']['target_coverage']['denominator'], 1)

    def test_same_bytes_from_substituted_source_path_are_rejected(self):
        digest = self.enroll()
        replacement = self.root / 'other-source.txt'; replacement.write_bytes(self.fixture.source.read_bytes())
        self.fixture.source = replacement
        with self.assertRaisesRegex(ValueError, 'Source binding'):
            self.aggregate(self.archive(), digest)

    def test_source_id_substitution_is_rejected_even_with_valid_scorer_archive(self):
        digest = self.enroll(); self.fixture.reference['sources'] = ['OTHER']
        for row in self.fixture.reference['targets'] + self.fixture.before['records'] + self.fixture.after['records']:
            row['source_id'] = 'OTHER'
        submissions = self.archive(lambda p: p['sources'][0].update(source_id='OTHER'))
        with self.assertRaisesRegex(ValueError, 'Source binding'):
            self.aggregate(submissions, digest)

    def test_bundled_evaluator_is_never_executed(self):
        digest = self.enroll(); submissions = self.archive()
        (self.root / 'evaluation/evaluator.py').write_text('raise AssertionError("untrusted executable")')
        self.assertEqual(self.aggregate(submissions, digest)['totals']['reference_kinds'], {'synthetic': 1})

    def test_duplicate_report_source_and_overlapping_holdout_families_are_rejected(self):
        extra = copy.deepcopy(self.spec['cases'][0]); extra['case_id'] = 'D'
        self.spec['cases'].append(extra)
        for change in ({}, {'report_id': 'report-2'}, {'report_id': 'report-2', 'family_ids': ['OTHER']}):
            extra.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.enroll()

    def test_symlinked_enrollment_source_is_rejected(self):
        digest = self.enroll(); retained = next((self.root / 'enrollment/sources').iterdir())
        retained.unlink(); retained.symlink_to(self.fixture.source)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.api().validate(self.root / 'enrollment', enrollment_sha256=digest)

    def test_aggregate_refuses_output_nested_in_immutable_input_packages(self):
        digest = self.enroll(); submissions = self.archive()
        for protected in ('enrollment', 'evaluation'):
            before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*'))
            with self.subTest(protected=protected), self.assertRaisesRegex(ValueError, 'overlap|protected'):
                self.api().aggregate(self.root / 'enrollment', submissions, self.root / protected / 'new-output', enrollment_sha256=digest)
            self.assertEqual(before, sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*')))

    def test_oversized_source_json_and_case_count_are_rejected_before_read(self):
        api = self.api()
        original = copy.deepcopy(self.spec)
        for kind in ('source', 'json', 'cases'):
            with self.subTest(kind=kind):
                self.spec = copy.deepcopy(original)
                if kind == 'source':
                    with self.fixture.source.open('wb') as stream:
                        stream.truncate(64 * 1024 * 1024 + 1)
                elif kind == 'json':
                    self.fixture.source.write_text('source restored')
                else:
                    self.spec['cases'] *= 101
                path = self.fixture.write('oversized.json', self.spec)
                if kind == 'json':
                    with path.open('ab') as stream:
                        stream.truncate(8 * 1024 * 1024 + 1)
                with self.assertRaisesRegex(ValueError, 'limit|large'):
                    api.enroll(path, self.root / 'enrollment')

    def test_oversized_archived_input_is_rejected_without_replay_output(self):
        digest = self.enroll(); submissions = self.archive(); api = self.api()
        pins = json.loads((self.root / 'evaluation/pins.json').read_text())
        entry = next(p for p in pins['inputs'] if p['role'] == 'before')
        with (self.root / 'evaluation' / entry['copy']).open('wb') as stream:
            stream.truncate(8 * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, 'limit|large'):
            self.aggregate(submissions, digest)
        self.assertFalse((self.root / 'aggregate').exists())

    def test_reference_must_be_sealed_strictly_after_enrollment(self):
        self.spec['frozen_at'] = self.fixture.reference['frozen_at']; digest = self.enroll()
        with self.assertRaisesRegex(ValueError, 'Reference.*enrollment|chronolog'):
            self.aggregate(self.archive(), digest)

    def test_empty_scope_case_is_retained_with_false_positives_and_no_agreement_denominator(self):
        digest = self.enroll()
        path, protocol_digest = self.fixture.negative_scope(invented=True)
        self.fixture.api().evaluate(path, self.root / 'evaluation', protocol_sha256=protocol_digest)
        submissions = self.fixture.write('submissions.json', [dict(case_id='C', archive=str(self.root / 'evaluation'), protocol_sha256=protocol_digest)])
        result = self.aggregate(submissions, digest)
        self.assertEqual(len(result['cases']), 1)
        self.assertEqual(result['totals']['empty_scope_cases'], 1)
        self.assertEqual(result['totals']['before']['false_positive_records'], 2)
        self.assertEqual(result['totals']['after']['false_positive_records'], 0)
        self.assertEqual(result['totals']['before']['semantic_agreement']['denominator'], 0)
        self.assertEqual(result['totals']['before']['numeric_agreement']['denominator'], 0)
        self.assertEqual(result['totals']['before']['target_coverage']['denominator'], 0)
        self.assertEqual(result['groups']['unverified_family_holdout']['empty_scope_cases'], 1)

    def test_relative_protocol_path_cannot_be_rebased_by_untrusted_archive_metadata(self):
        enrolled_parent = self.root / 'enrolled-originals'; enrolled_parent.mkdir()
        enrolled_source = enrolled_parent / 'source.txt'; enrolled_source.write_bytes(self.fixture.source.read_bytes())
        self.spec['cases'][0]['sources'][0]['path'] = str(enrolled_source)
        digest = self.enroll()
        submissions = self.archive(lambda p: p['sources'][0].update(path='source.txt'))
        pins_path = self.root / 'evaluation/pins.json'; pins = json.loads(pins_path.read_text())
        protocol_entry = next(entry for entry in pins['inputs'] if entry['role'] == 'protocol')
        protocol_copy = self.root / 'evaluation' / protocol_entry['copy']
        externally_pinned_protocol = protocol_copy.read_bytes()
        pins['protocol_base'] = str(enrolled_parent)
        next(entry for entry in pins['inputs'] if entry['role'] == 'source:S')['original_path'] = str(enrolled_source)
        pins_path.write_text(json.dumps(pins))
        # The scorer retains backward-compatible relative-path replay, but enrollment cannot trust its mutable base.
        self.fixture.api().replay(self.root / 'evaluation', self.root / 'scorer-replay',
                                  protocol_sha256=hashlib.sha256(externally_pinned_protocol).hexdigest())
        with self.assertRaisesRegex(ValueError, 'absolute.*source|Source.*absolute'):
            self.aggregate(submissions, digest)
        self.assertEqual(protocol_copy.read_bytes(), externally_pinned_protocol)

    def test_cli_validate_runs_with_stdlib_only(self):
        digest = self.enroll()
        proc = subprocess.run([sys.executable, '-B', '-S', str(SCRIPT), 'validate', '--enrollment', str(self.root / 'enrollment'),
                               '--enrollment-sha256', digest], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('declared_not_authenticated', proc.stdout)


if __name__ == '__main__':
    unittest.main()
