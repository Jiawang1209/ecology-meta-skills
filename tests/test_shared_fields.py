import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_extraction import CLI, FIXTURE, dataset, missing, reported


IDS = ('observation_id', 'study_id', 'group_id', 'timepoint_id')


class SharedFieldTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.input = self.root / 'input.json'
        self.assignments = self.root / 'assignments.json'
        self.out = self.root / 'new-folder' / 'output.json'
        self.data = dataset()
        second = copy.deepcopy(self.data['observations'][0])
        second.update(observation_id='O2', group_id='treatment')
        second['fields']['group'] = reported('Treatment')
        self.data['observations'].append(second)
        self.payload = {'actor': 'source-reader-agent', 'assignments': [self.assignment()]}

    def selector(self, row=0):
        return {key: self.data['observations'][row][key] for key in IDS}

    def assignment(self, field='soil_type', value='Loam', targets=None):
        return {'field': field, 'field_value': reported(value, 'The study soil was loam.'),
                'reason': 'Methods explicitly describes the selected sampling group.',
                'targets': [self.selector()] if targets is None else targets}

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), *map(str, args)],
                              capture_output=True, text=True)

    def apply(self):
        self.input.write_text(json.dumps(self.data), encoding='utf-8')
        self.assignments.write_text(json.dumps(self.payload), encoding='utf-8')
        before = self.input.read_bytes()
        sources = [(Path(s['path']), Path(s['path']).read_bytes()) for s in self.data['sources']]
        result = self.run_cli('apply-shared', self.input, self.assignments, '--out', self.out)
        self.assertEqual(self.input.read_bytes(), before)
        for path, content in sources:
            self.assertEqual(path.read_bytes(), content)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def assert_refused(self, diagnostic):
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(diagnostic, result.stderr)
        self.assertFalse(self.out.exists())
        self.assertFalse(self.out.parent.exists())

    def test_only_explicit_target_changes_and_lineage_is_recorded(self):
        self.data['protocol']['coverage'] = [{'observation_id': 'O1', 'target_outcome': 'MBC'}]
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = json.loads(self.out.read_text())
        self.assertEqual(actual['observations'][1], self.data['observations'][1])
        self.assertEqual(actual['observations'][0]['fields']['soil_type'], self.payload['assignments'][0]['field_value'])
        self.assertEqual(actual['studies'], self.data['studies'])
        self.assertEqual(actual['protocol']['coverage'], self.data['protocol']['coverage'])
        self.assertEqual(actual['protocol']['shared_assignments'], [self.payload])
        for old, new in zip(self.data['observations'], actual['observations']):
            self.assertEqual({k: old[k] for k in IDS}, {k: new[k] for k in IDS})
        self.assertIn('does not', result.stdout)
        self.assertIn('semantic', result.stdout)

    def test_changed_human_review_is_reset_and_actor_is_not_human_approval(self):
        self.data['observations'][0]['review'] = {'status': 'human_reviewed', 'reviewer': 'A person', 'notes': 'Prior review.'}
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        review = json.loads(self.out.read_text())['observations'][0]['review']
        self.assertEqual(review['status'], 'unreviewed')
        self.assertIsNone(review['reviewer'])

    def test_equal_typed_value_preserves_complete_field_evidence_and_review(self):
        original = reported('Loam', 'Original group-specific evidence.')
        original['annotation'] = 'Keep this annotation.'
        self.data['observations'][0]['fields']['soil_type'] = original
        self.data['observations'][0]['review'] = {'status': 'human_reviewed', 'reviewer': 'Person', 'notes': 'Reviewed.'}
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(self.out.read_text())['observations'][0]
        self.assertEqual(row, self.data['observations'][0])

    def test_numerically_equal_different_types_are_conflict(self):
        self.data['observations'][0]['fields']['latitude'] = reported(30)
        self.payload['assignments'] = [self.assignment('latitude', 30.0)]
        self.assert_refused('conflict')

    def test_not_reported_can_be_filled(self):
        self.data['observations'][0]['fields']['soil_type'] = missing()
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.out.read_text())['observations'][0]['fields']['soil_type']['value'], 'Loam')

    def test_missing_or_blank_actor_is_refused(self):
        for value in (None, '', ' ', 3):
            with self.subTest(value=value):
                self.payload['actor'] = value
                self.assert_refused('actor')
        self.payload.pop('actor')
        self.assert_refused('actor')

    def test_empty_or_nonlist_assignments_and_targets_are_refused(self):
        for value in ([], {}, None, ''):
            with self.subTest(value=value):
                self.payload['assignments'] = value
                self.assert_refused('assignments')
        for value in ([], {}, None, ''):
            self.payload['assignments'] = [self.assignment(targets=value)] if value is not None else [self.assignment()]
            self.payload['assignments'][0]['targets'] = value
            self.assert_refused('targets')

    def test_selectors_require_exact_nonempty_four_ids(self):
        selectors = []
        for key in IDS:
            row = self.selector()
            row.pop(key)
            selectors.append(row)
            for value in ('', ' ', None, 42):
                row = self.selector()
                row[key] = value
                selectors.append(row)
        selectors += [dict(self.selector(), comparison_id='C1'), 'O1', None]
        for selector in selectors:
            with self.subTest(selector=selector):
                self.payload['assignments'][0]['targets'] = [selector]
                self.assert_refused('target')

    def test_duplicate_targets_and_assignment_pairs_are_refused(self):
        self.payload['assignments'][0]['targets'] *= 2
        self.assert_refused('Duplicate')
        self.payload['assignments'] = [self.assignment(), self.assignment()]
        self.assert_refused('Duplicate')

    def test_mismatched_scope_and_unknown_observation_are_refused(self):
        for key in IDS:
            self.payload['assignments'][0]['targets'] = [dict(self.selector(), **{key: 'absent'})]
            self.assert_refused('target')

    def test_one_assignment_cannot_cross_studies(self):
        study = copy.deepcopy(self.data['studies'][0])
        study['study_id'] = 'E2'
        self.data['studies'].append(study)
        self.data['observations'][1]['study_id'] = 'E2'
        self.payload['assignments'][0]['targets'] = [self.selector(), self.selector(1)]
        self.assert_refused('study')

    def test_primary_scientific_identity_statistics_counts_are_forbidden(self):
        keys = ('outcome', 'group', 'unit', 'mean', 'sd', 'se', 'n', 'median', 'q1', 'q3',
                'ci_lower', 'ci_upper', 'ci_level', 'error_value', 'error_type', 'dispersion_type',
                'central_statistic', 'central_statistic_type', 'central', 'plus_minus',
                'design_n', 'sampled_n', 'analysed_n', 'experimental_unit', 'timepoint',
                'observation_id', 'study_id', 'group_id', 'timepoint_id', 'comparison_id',
                'experiment_id', 'shared_control_id', 'stratum', 'sampling_depth',
                'source_ids', 'coverage', 'review', 'review_status', 'treatment_dose',
                'Outcome', 'group-name', 'mean_value', 'analysis_n', 'sample_count',
                'target_outcome', 'denominator', 'assay', 'measurement_method')
        for key in keys:
            with self.subTest(field=key):
                self.payload['assignments'] = [self.assignment(key)]
                self.assert_refused('field')

    def test_nonreported_or_invalid_incoming_field_is_refused(self):
        invalid = [missing(), missing('unclear'), 'Loam', {'status': 'reported'},
                   dict(reported('Loam'), evidence=[]), reported(True)]
        for field in invalid:
            with self.subTest(field=field):
                self.payload['assignments'][0]['field_value'] = field
                self.assert_refused('field')

    def test_reason_and_assignment_shape_required(self):
        for key in ('field', 'field_value', 'reason', 'targets'):
            self.payload['assignments'] = [self.assignment()]
            self.payload['assignments'][0].pop(key)
            self.assert_refused('assignment')
        self.payload['assignments'] = [dict(self.assignment(), reason=' ')]
        self.assert_refused('reason')

    def test_existing_unresolved_or_different_field_refuses(self):
        fields = [reported('Clay'), missing('unclear'), missing('not_accessible'),
                  dict(missing('conflicting'), evidence=reported('a')['evidence'] * 2)]
        for field in fields:
            self.data['observations'][0]['fields']['soil_type'] = field
            self.assert_refused('conflict')

    def test_late_conflict_leaves_no_partial_output_or_directory(self):
        self.data['observations'][1]['fields']['soil_type'] = reported('Clay')
        self.payload['assignments'].append(self.assignment(targets=[self.selector(1)]))
        self.assert_refused('conflict')

    def test_unregistered_or_wrong_study_evidence_refuses_entire_batch(self):
        self.payload['assignments'].append(self.assignment('climate'))
        self.payload['assignments'][1]['field_value']['evidence'][0]['source_id'] = 'UNKNOWN'
        self.assert_refused('source')
        source = copy.deepcopy(self.data['sources'][0])
        source['source_id'] = 'S2'
        self.data['sources'].append(source)
        self.payload['assignments'][1]['field_value']['evidence'][0]['source_id'] = 'S2'
        self.assert_refused('source')

    def test_even_equal_noop_incoming_evidence_is_validated(self):
        self.data['observations'][0]['fields']['soil_type'] = reported('Loam')
        self.payload['assignments'][0]['field_value']['evidence'][0]['source_id'] = 'UNKNOWN'
        self.assert_refused('source')

    def test_invalid_input_is_not_repaired(self):
        self.data['observations'][0]['fields'].pop('mean')
        self.assert_refused('required observation fields')

    def test_source_integrity_is_checked(self):
        self.data['sources'][0]['sha256'] = '0' * 64
        self.assert_refused('SHA-256 mismatch')

    def test_readonly_sources_and_relative_paths_survive_new_output_base(self):
        source = self.root / 'source.txt'
        source.write_bytes(FIXTURE.read_bytes())
        source.chmod(0o444)
        self.data['sources'][0]['path'] = str(source)
        self.input.write_text(json.dumps(self.data))
        self.assignments.write_text(json.dumps(self.payload))
        # Exercise a relative input reference rather than the default absolute fixture.
        self.data['sources'][0]['path'] = 'source.txt'
        self.input.write_text(json.dumps(self.data))
        before = source.read_bytes()
        result = self.run_cli('apply-shared', self.input, self.assignments, '--out', self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = json.loads(self.out.read_text())
        self.assertEqual((self.out.parent / actual['sources'][0]['path']).resolve(), source.resolve())
        self.assertEqual(source.read_bytes(), before)
        result = self.run_cli('validate', self.out, '--check-files')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_existing_output_input_and_dangling_symlink_are_preserved(self):
        self.out.parent.mkdir()
        self.out.write_bytes(b'existing output')
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.out.read_bytes(), b'existing output')
        self.out.unlink()
        self.out.symlink_to(self.root / 'absent-target')
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(self.out.is_symlink())
        self.assertEqual(self.out.readlink(), self.root / 'absent-target')
        self.assertFalse((self.root / 'absent-target').exists())
        self.out = self.input
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
