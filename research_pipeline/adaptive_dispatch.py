"""Deterministic host-pull scheduling for independent per-paper readers.

This module launches no models and reads no scientific artifacts. Selection is a
suggestion; adaptive_project.reserve owns atomic admission, budget and fencing.
Host reports contain normalized child slots, already excluding the controller.
"""
import argparse
import json
from typing import Any, Dict, Optional


_DONE = frozenset(('sealed', 'validated', 'completed', 'completed_with_gaps',
                   'completed_with_unresolved', 'needs_materials', 'unsupported',
                   'cancelled', 'failed'))
_STAGE_ORDER = {'E': 0, 'R': 1, 'A': 2}


def effective_capacity(policy: Dict[str, Any], capacity: Dict[str, Any],
                       active_count: int, agent_calls_reserved: int = 0) -> Dict[str, Any]:
    """Describe the same admission ceiling enforced atomically by the project.

    ``limit`` excludes external occupancy but includes this project's occupied
    slots. ``available`` additionally reflects active attempts and call budget.
    Unknown host capacity has a labelled sequential fallback unless an explicit
    ceiling is supplied. A fallback is a policy, not measured host capacity.
    """
    from . import adaptive_project
    result = dict(adaptive_project.capacity_status(policy, capacity, active_count,
                                                   agent_calls_reserved))
    result['limit'] = result['effective_limit']
    result['slots_available'] = result['available']
    result['available'] = min(result['available'], result['budget_remaining'])
    result['mode'] = ('sequential_fallback' if result['serial_fallback']
                      else 'reported_or_configured')
    result['reason'] = ('Host capacity unknown: sequential fallback of one child slot.'
                        if result['serial_fallback'] else
                        'Host, external occupancy, configured and resource ceilings constrain admission.')
    if not result['available']:
        result['reason'] += ' No admission is available under occupied slots and reserved call budget.'
    return result


def _sort_key(task):
    return (task.get('created_seq', 0), task['paper_id'],
            _STAGE_ORDER.get(task['stage'], 99), task['task_id'])


def _history(state):
    """Classify reservations using only earlier reservations, never later state."""
    seen = {}
    history = []
    for attempt in state.get('attempts', []):
        stage = attempt['stage']; paper = attempt['paper_id']
        prior = seen.setdefault(paper, set())
        history.append('A' if stage == 'A' else
                       'counterpart' if ({'E', 'R'} - {stage}) & prior else 'new')
        prior.add(stage)
    return history


def _tail_count(history, allowed):
    count = 0
    for category in reversed(history):
        if category not in allowed:
            break
        count += 1
    return count


def selection(state: Dict[str, Any]) -> Dict[str, Optional[str]]:
    """Return a deterministic next task and a readable policy reason.

    Missing counterparts receive priority. At most two consecutive reading
    reservations defer a ready adjudication; at most two consecutive counterpart
    reservations defer a new pair when its capacity-derived window has space.
    These service bounds govern queue order, not fixed role-specific slot pools.
    FIFO within each class uses created_seq, paper id and E-before-R ties.
    """
    ready = set(state.get('ready_actions', []))
    tasks = state.get('tasks', [])
    candidates = sorted((task for task in tasks if task['task_id'] in ready), key=_sort_key)
    if not candidates:
        return {'task_id': None, 'reason': 'No authoritative ready action remains.'}
    by_paper = {}
    for task in tasks:
        by_paper.setdefault(task['paper_id'], {})[task['stage']] = task
    terminal_papers = {paper['paper_id'] for paper in state.get('papers', [])
                       if paper.get('status') in _DONE}
    opened = set()
    for paper_id, stages in by_paper.items():
        readings = [stages[s] for s in ('E', 'R') if s in stages]
        started = any(t.get('attempt_ids') or t.get('current_attempt_id') for t in readings)
        closed = len(readings) == 2 and all(t.get('status') in _DONE for t in readings)
        if started and not closed and paper_id not in terminal_papers:
            opened.add(paper_id)

    # reserve_next supplies the current measured/configured limit. Pure callers
    # without a report receive the explicit policy ceiling or sequential window.
    limit = state.get('dispatch_capacity', {}).get('limit')
    if limit is None:
        limit = state.get('dispatch_capacity', {}).get('effective_limit')
    if limit is None:
        limit = state.get('policy', {}).get('max_in_flight') or 1
    # A slow remaining reader must not leave another admitted host slot idle.
    # Bound unfinished papers by child capacity, without reserving a role pool.
    window = max(1, limit)
    counterparts = []
    new_readings = []
    adjudications = []
    for task in candidates:
        if task['stage'] == 'A':
            adjudications.append(task)
        elif task['stage'] in ('E', 'R'):
            peer_stage = 'R' if task['stage'] == 'E' else 'E'
            peer = by_paper[task['paper_id']].get(peer_stage, {})
            peer_started = bool(peer.get('attempt_ids') or peer.get('current_attempt_id'))
            if peer_started:
                counterparts.append(task)
            elif task['paper_id'] in opened or len(opened) < window:
                new_readings.append(task)

    history = _history(state)
    reading_streak = _tail_count(history, {'new', 'counterpart'})
    pair_streak = _tail_count(history, {'counterpart'})
    if adjudications and reading_streak >= 2:
        chosen, reason = adjudications[0], 'Aged adjudication: two reading reservations reached the fairness bound.'
    elif new_readings and pair_streak >= 2:
        chosen, reason = new_readings[0], 'New pair: two counterpart reservations reached the fairness bound.'
    elif counterparts:
        chosen, reason = counterparts[0], 'Complete the independent counterpart of an already opened paper.'
    elif new_readings:
        chosen, reason = new_readings[0], 'Open the oldest ready independent pair within the capacity-derived paper window.'
    elif adjudications:
        chosen, reason = adjudications[0], 'Serve the oldest ready adjudication while reading work is unavailable.'
    else:
        return {'task_id': None, 'reason': 'Open-paper window is occupied; await existing independent readers.'}
    return {'task_id': chosen['task_id'], 'reason': reason}


def choose_next(state: Dict[str, Any]) -> Optional[str]:
    """Pure suggestion from a status snapshot; does not grant a reservation."""
    return selection(state)['task_id']


def _next_action_from_state(state: Dict[str, Any], capacity: Dict[str, Any]) -> Dict[str, Any]:
    """Explain an advisory snapshot using the shared capacity and fairness policy."""
    report = effective_capacity(state['policy'], capacity, state['active_count'],
                                state['agent_calls_reserved'])
    if not report['available']:
        return {'task_id': None, 'reason': report['reason'], 'capacity': report}
    state = dict(state, dispatch_capacity=report)
    return dict(selection(state), capacity=report)


def next_action(project, capacity: Dict[str, Any]) -> Dict[str, Any]:
    """Read a fresh project snapshot and explain its current next suggestion."""
    from . import adaptive_project
    return _next_action_from_state(adaptive_project.status(project), capacity)


def reserve_next(project, capacity: Dict[str, Any], *,
                 _snapshot: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Reserve one suggestion atomically; stale-snapshot admission errors propagate.

    Re-read/retry after concurrent-writer or stale-task errors. Never assume a
    returned payload means a model has launched; the host must bind its real
    handle or explicitly reconcile the reservation using the project protocol.
    The private snapshot is advisory only; core reserve always reloads under its
    writer lock and enforces the current task, capacity and execution budgets.
    """
    from . import adaptive_project
    action = (next_action(project, capacity) if _snapshot is None else
              _next_action_from_state(_snapshot, capacity))
    if action['task_id'] is None:
        return None
    return adaptive_project.reserve(project, action['task_id'], capacity)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('next', 'reserve', 'status'))
    parser.add_argument('project')
    parser.add_argument('--capacity', help='JSON file containing a normalized host capacity report')
    args = parser.parse_args(argv)
    from . import adaptive_project
    if args.command == 'status':
        result = adaptive_project.status(args.project)
    else:
        if not args.capacity:
            parser.error('--capacity is required for next/reserve')
        with open(args.capacity, encoding='utf-8') as stream:
            capacity = json.load(stream)
        result = (next_action(args.project, capacity) if args.command == 'next'
                  else reserve_next(args.project, capacity))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
