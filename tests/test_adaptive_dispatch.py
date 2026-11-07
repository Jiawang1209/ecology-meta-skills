"""Deterministic host-pull scheduling; simulated slots are not scientific evidence."""
import copy
import importlib
import importlib.util
import contextlib
import io
import json
import unittest
from unittest.mock import patch

CAPACITY = dict(host_limit=4, external_active=0, configured_limit=None,
                resource_limit=None, source='simulated normalized child capacity',
                observed_at='2026-11-07T00:00:00Z')


def queue(papers=4):
    tasks = [dict(task_id=f'P{i}:{stage}', paper_id=f'P{i}', stage=stage,
                  status='ready', created_seq=i * 2 + offset,
                  current_attempt_id=None, attempt_ids=[])
             for i in range(papers) for offset, stage in enumerate(('E', 'R'))]
    return dict(policy={}, papers=[dict(paper_id=f'P{i}') for i in range(papers)],
                tasks=tasks, attempts=[], active_count=0, agent_calls_reserved=0,
                ready_actions=[t['task_id'] for t in tasks])


def dispatched(state, task_id, status='validated'):
    task = next(t for t in state['tasks'] if t['task_id'] == task_id)
    attempt_id = f'a{len(state["attempts"])}'
    task.update(status=status, current_attempt_id=attempt_id)
    task['attempt_ids'].append(attempt_id)
    state['ready_actions'].remove(task_id)
    state['attempts'].append(dict(attempt_id=attempt_id, task_id=task_id,
                                 paper_id=task['paper_id'], stage=task['stage'], status=status))
    state['agent_calls_reserved'] += 1
    state['active_count'] = sum(a['status'] in ('reserved', 'running', 'launch_unknown')
                                for a in state['attempts'])


def add_adjudication(state, paper='old', age=-1):
    task_id = paper + ':A'
    state['tasks'].append(dict(task_id=task_id, paper_id=paper, stage='A', status='ready',
                              created_seq=age, current_attempt_id=None, attempt_ids=[]))
    state['ready_actions'].append(task_id)
    return task_id


class DispatchPolicyTests(unittest.TestCase):
    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.adaptive_dispatch'),
                             'adaptive dispatch policy is absent')
        return importlib.import_module('research_pipeline.adaptive_dispatch')

    def test_capacity_normalizes_host_external_and_all_limits(self):
        api = self.api()
        for slots in (1, 2, 4, 8, 16):
            with self.subTest(slots=slots):
                result = api.effective_capacity({'max_agent_calls': 100}, dict(CAPACITY, host_limit=slots), 0)
                self.assertEqual(result['limit'], slots)
                self.assertEqual(result['available'], slots)
                self.assertTrue(result['reason'])
        result = api.effective_capacity({'max_in_flight': 8},
                 dict(CAPACITY, host_limit=16, external_active=3, configured_limit=7, resource_limit=5), 2)
        self.assertEqual((result['limit'], result['available']), (5, 3))

    def test_external_occupancy_is_subtracted_before_project_ceilings(self):
        result = self.api().effective_capacity({'max_in_flight': 4},
                 dict(CAPACITY, host_limit=16, external_active=10), 1)
        self.assertEqual((result['limit'], result['available']), (4, 3))

    def test_unknown_capacity_is_explicit_sequential_fallback_or_configuration(self):
        api = self.api()
        result = api.effective_capacity({}, dict(CAPACITY, host_limit=None), 0)
        self.assertEqual(result['limit'], 1)
        self.assertIn('fallback', result['mode'])
        result = api.effective_capacity({'max_in_flight': 8, 'max_agent_calls': 100}, dict(CAPACITY, host_limit=None), 2)
        self.assertEqual((result['limit'], result['available']), (8, 6))

    def test_shrink_and_budget_do_not_admit_another_attempt(self):
        api = self.api()
        result = api.effective_capacity({}, dict(CAPACITY, host_limit=1), 4)
        self.assertEqual(result['available'], 0)
        result = api.effective_capacity({'max_agent_calls': 5}, CAPACITY, 0, 5)
        self.assertEqual(result['available'], 0)
        result = api.effective_capacity({'max_agent_calls': 5}, CAPACITY, 0, 4)
        self.assertEqual(result['available'], 1)

    def test_capacity_rejects_invalid_report_and_boolean_counts(self):
        api = self.api()
        for key, value in [('host_limit', True), ('external_active', -1),
                           ('configured_limit', False), ('resource_limit', 1.5),
                           ('source', ''), ('observed_at', 'yesterday')]:
            with self.subTest(key=key):
                self.assertRaises(ValueError, api.effective_capacity, {}, dict(CAPACITY, **{key: value}), 0)
        self.assertRaises(ValueError, api.effective_capacity, {}, CAPACITY, True)

    def test_counterpart_precedes_unlimited_new_extractions(self):
        state = queue(500); dispatched(state, 'P0:E', 'running')
        self.assertEqual(self.api().choose_next(state), 'P0:R')
        self.assertIn('counterpart', self.api().selection(state)['reason'])

    def test_uses_ready_actions_as_authority_and_does_not_modify_state(self):
        state = queue(); state['ready_actions'] = ['P2:R']; before = copy.deepcopy(state)
        self.assertEqual(self.api().choose_next(state), 'P2:R')
        self.assertEqual(state, before)
        state['ready_actions'] = []
        self.assertIsNone(self.api().choose_next(state))
        self.assertTrue(self.api().selection(state)['reason'])

    def test_ties_are_stable_even_if_state_lists_are_reordered(self):
        state = queue(); expected = self.api().choose_next(state)
        state['tasks'].reverse(); state['ready_actions'].reverse()
        self.assertEqual(self.api().choose_next(state), expected)

    def test_aged_adjudication_receives_bounded_service_amid_reading_backlog(self):
        state = queue(100); old = add_adjudication(state)
        selected = []
        for _ in range(3):
            task_id = self.api().choose_next(state); selected.append(task_id)
            dispatched(state, task_id)
        self.assertIn(old, selected)

    def test_new_reading_receives_service_amid_adjudication_backlog(self):
        state = queue(1)
        for i in range(50): add_adjudication(state, f'old{i}', -100 + i)
        selected = []
        for _ in range(3):
            task_id = self.api().choose_next(state); selected.append(task_id)
            dispatched(state, task_id)
        self.assertTrue(any(t.endswith(':E') for t in selected))

    def test_new_paper_receives_service_after_bounded_counterpart_streak(self):
        state = queue(10); state['dispatch_capacity'] = {'limit': 16}
        for i in range(4): dispatched(state, f'P{i}:E')
        # These papers are already open but selection must still age new work.
        dispatched(state, 'P0:R'); dispatched(state, 'P1:R')
        self.assertEqual(self.api().choose_next(state), 'P4:E')

    def test_open_paper_window_derives_from_slots(self):
        for slots in (1, 2, 4, 8, 16):
            state = queue(20); state['dispatch_capacity'] = {'limit': slots}
            dispatched(state, 'P0:E', 'running')
            self.assertEqual(self.api().choose_next(state), 'P0:R')
            dispatched(state, 'P0:R', 'running')
            if slots == 1:
                self.assertIsNone(self.api().choose_next(state))
            else:
                self.assertEqual(self.api().choose_next(state), 'P1:E')
            # The window is bounded even when all first readings finished.
            state = queue(20); state['dispatch_capacity'] = {'limit': slots}
            for index in range(slots):
                dispatched(state, f'P{index}:E')
                dispatched(state, f'P{index}:R', 'running')
            self.assertIsNone(self.api().choose_next(state))

    def test_adjudication_uses_slot_when_open_paper_window_blocks_new_readings(self):
        state = queue(3); state['dispatch_capacity'] = {'limit': 1}
        dispatched(state, 'P0:E', 'running'); dispatched(state, 'P0:R', 'running')
        task = add_adjudication(state)
        self.assertEqual(self.api().choose_next(state), task)

    def test_reserved_and_launch_unknown_keep_paper_open_and_slots_counted(self):
        state = queue(3); state['dispatch_capacity'] = {'limit': 1}
        dispatched(state, 'P0:E', 'launch_unknown'); dispatched(state, 'P0:R', 'reserved')
        self.assertIsNone(self.api().choose_next(state))
        self.assertEqual(state['active_count'], 2)

    def test_finite_queue_has_no_starved_role_or_paper(self):
        state = queue(40)
        for i in range(20): add_adjudication(state, f'old{i}')
        expected = set(state['ready_actions']); seen = []
        for _ in range(len(expected)):
            task_id = self.api().choose_next(state)
            self.assertIsNotNone(task_id)
            self.assertNotIn(task_id, seen)
            seen.append(task_id); dispatched(state, task_id)
        self.assertEqual(set(seen), expected)
        self.assertIsNone(self.api().choose_next(state))


class DispatchIntegrationTests(unittest.TestCase):
    def setUp(self):
        from test_adaptive_project import AdaptiveProjectTests
        self.fixture = AdaptiveProjectTests()
        self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.adaptive_dispatch'))
        return importlib.import_module('research_pipeline.adaptive_dispatch')

    def test_actual_core_two_paper_dual_read_lifecycle(self):
        fixture = self.fixture; project = fixture.project(); api = self.api(); core = fixture.api()
        selected = []
        while True:
            payload = api.reserve_next(project, dict(CAPACITY, host_limit=1))
            if payload is None: break
            task_id = payload['task_id']; selected.append(task_id)
            core.bind(project, payload['attempt_id'], '/root/' + task_id)
            from test_adaptive_project import STOP
            core.observe(project, payload['attempt_id'], STOP)
            core.submit(project, payload['attempt_id'], fixture.result(payload))
            core.advance(project, payload['paper_id'])
        self.assertEqual(selected, ['P1:E', 'P1:R', 'P2:E', 'P2:R'])
        state = core.status(project, deep=True)
        self.assertEqual(state['active_count'], 0)
        self.assertEqual(state['agent_calls_reserved'], 4)
        self.assertTrue(all(p['status'] == 'completed_with_unresolved' for p in state['papers']))

    def test_global_host_shrink_and_unknown_reservation_remain_blocked(self):
        fixture = self.fixture; project = fixture.project(); api = self.api(); core = fixture.api()
        first = api.reserve_next(project, dict(CAPACITY, host_limit=2))
        self.assertEqual(first['task_id'], 'P1:E')
        second = api.reserve_next(project, dict(CAPACITY, host_limit=2))
        self.assertEqual(second['task_id'], 'P1:R')
        core.bind(project, first['attempt_id'], '/root/P1:E')
        core.observe(project, first['attempt_id'], dict(state='unknown',
                     source='host timeout does not prove producer stopped',
                     observed_at='2026-11-07T00:02:00Z'))
        self.assertIsNone(api.reserve_next(project, dict(CAPACITY, host_limit=1)))
        self.assertIsNone(api.reserve_next(project, dict(CAPACITY, host_limit=None)))
        self.assertEqual(core.status(project)['active_count'], 2)

    def _assert_slow_reviewers_do_not_idle_free_slots(self, slots):
        fixture = self.fixture
        fixture.spec['papers'] += [dict(fixture.spec['papers'][0], paper_id=f'P{i}')
                                   for i in range(3, 6)]
        project = fixture.project(); api = self.api(); core = fixture.api()
        for index in range(1, slots):
            fixture.complete(project, f'P{index}:E')
            fixture.start(project, f'P{index}:R')
        self.assertEqual(core.status(project)['active_count'], slots - 1)
        payload = api.reserve_next(project, dict(CAPACITY, host_limit=slots))
        self.assertIsNotNone(payload, 'Slow reviewers must not idle a free host slot')
        self.assertEqual(payload['task_id'], f'P{slots}:E')
        self.assertEqual(core.status(project)['active_count'], slots)

    def test_two_slots_use_free_slot_behind_one_slow_reviewer(self):
        self._assert_slow_reviewers_do_not_idle_free_slots(2)

    def test_three_slots_use_free_slot_behind_two_slow_reviewers(self):
        self._assert_slow_reviewers_do_not_idle_free_slots(3)

    def test_reserved_call_budget_blocks_even_when_slots_exist(self):
        fixture = self.fixture; fixture.spec['policy'] = {'max_agent_calls': 1}
        project = fixture.project(); api = self.api()
        self.assertIsNotNone(api.reserve_next(project, CAPACITY))
        self.assertIsNone(api.reserve_next(project, CAPACITY))

    def test_cli_next_reserve_status_use_real_project_and_capacity_report(self):
        fixture = self.fixture; project = fixture.project(); api = self.api()
        capacity_path = fixture.write(fixture.root/'capacity.json', CAPACITY)
        outputs = []
        for command in ('next', 'reserve', 'status'):
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(api.main([command, str(project), '--capacity', str(capacity_path)]), 0)
            outputs.append(json.loads(stream.getvalue()))
        self.assertEqual(outputs[0]['task_id'], 'P1:E')
        self.assertIn('reason', outputs[0])
        self.assertEqual(outputs[1]['task_id'], 'P1:E')
        self.assertEqual(outputs[2]['active_count'], 1)

    def test_stale_selection_cannot_bypass_core_atomic_admission(self):
        fixture = self.fixture; project = fixture.project(); api = self.api(); core = fixture.api()
        original = core.status
        def stale_status(*args, **kwargs):
            state = original(*args, **kwargs)
            core.reserve(project, 'P1:E', dict(CAPACITY, host_limit=1))
            return state
        with patch.object(core, 'status', stale_status):
            self.assertRaises(ValueError, api.reserve_next, project, dict(CAPACITY, host_limit=1))
        self.assertEqual(core.status(project)['active_count'], 1)


if __name__ == '__main__':
    unittest.main()
