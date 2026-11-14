"""Freeze/replay a bounded autonomous run, without certifying scientific correctness.

Inventories are source-pinned analyst declarations, not automated full-text discovery.
Query accounting does not establish search sufficiency. Results are identity-bound,
not independently fitted or authenticated as an R execution. Python 3.9+, stdlib.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile

PROTOCOL = 'autonomous-run-protocol/1'
EVIDENCE = 'autonomous-run-evidence/1'
STATUSES = ('primary', 'sensitivity', 'descriptive', 'unsupported', 'unavailable', 'excluded')
LIMITS = ['source_backed_declared_inventory_not_independent_discovery',
          'declared_query_accounting_not_search_sufficiency',
          'source_and_study_identity_are_analyst_declarations',
          'result_execution_provenance_unknown', 'no_independent_model_replay',
          'target_dimensions_checked_only_where_analysis_input_records_them',
          'hashes_detect_changes_not_coordinated_repinning_or_scientific_truth']


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _text(value, name):
    _require(isinstance(value, str) and bool(value.strip()), name + ' must be nonempty text')
    return value


def _shape(value, fields, optional=()):
    _require(isinstance(value, dict), 'expected object')
    _require(set(fields) <= set(value) <= set(fields) | set(optional), 'missing or unsupported fields: ' + str(fields))
    return value


def _id(value):
    _require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}', value), 'invalid portable id')
    return value


def _indexed(rows, key='id'):
    _require(isinstance(rows, list), 'expected list')
    result = {}
    for row in rows:
        _require(isinstance(row, dict), 'expected row object')
        identifier = _id(row.get(key))
        _require(identifier not in result, 'duplicate ' + key + ': ' + identifier)
        result[identifier] = row
    return result


def _bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def _load(path):
    def pairs(items):
        result = {}
        for key, value in items:
            _require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('nonfinite JSON: ' + value)
    result = json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=invalid)
    _bytes(result)  # reject numeric exponent overflow as well
    return result


def _protocol(data):
    _shape(data, ('schema_version', 'question', 'actor', 'review_type', 'goals', 'scope',
                  'selection_policy', 'missingness_policy', 'autonomous_authority'))
    _require(data['schema_version'] == PROTOCOL, 'unsupported protocol')
    _require(data['actor'] == {'type': 'AI', 'human_reviewed': False} and
             data['actor']['human_reviewed'] is False, 'AI identity must not invent human review')
    _require(data['review_type'] in ('local_corpus', 'pilot', 'systematic_review'), 'invalid review_type')
    for field in ('question', 'selection_policy', 'missingness_policy', 'autonomous_authority'):
        _text(data[field], field)
    goals = _indexed(data['goals'])
    _require(goals, 'goals required')
    for goal in goals.values():
        _shape(goal, ('id', 'outcome', 'unit', 'requested_scope', 'effect_measure', 'inference', 'scenario_kind'), ('model_method',))
        _text(goal['outcome'], 'outcome'); _text(goal['unit'], 'unit'); _text(goal['effect_measure'], 'effect_measure')
        _require(goal['inference'] in ('pooled', 'descriptive'), 'unsupported inference')
        _require(goal['inference'] != 'pooled' or goal.get('model_method') in ('REML', 'FE'), 'pooled goal requires explicit model_method')
        _require(goal['scenario_kind'] in ('primary', 'sensitivity'), 'invalid scenario kind')
        _require(isinstance(goal['requested_scope'], dict), 'requested_scope must be dimension filters')
        for dimension, values in goal['requested_scope'].items():
            _text(dimension, 'dimension')
            _require(isinstance(values, list) and values, 'dimension filter must be nonempty list')
            for value in values:
                _text(value, 'dimension value')
    _shape(data['scope'], ('source_ids', 'queries'), ('discovery_required',))
    if 'discovery_required' in data['scope']:
        _require(type(data['scope']['discovery_required']) is bool, 'discovery_required must be boolean')
    sources = data['scope']['source_ids']
    _require(isinstance(sources, list) and sources and len(set(sources)) == len(sources), 'unique source_ids required')
    for sid in sources:
        _id(sid)
    queries = _indexed(data['scope']['queries'])
    _require(data['review_type'] != 'systematic_review' or queries, 'systematic_review requires query scope')
    for query in queries.values():
        _shape(query, ('id', 'text')); _text(query['text'], 'query text')
    return data


def _files(directory):
    directory = Path(directory)
    _require(directory.is_dir() and not directory.is_symlink(), 'snapshot directory missing or symlink')
    result = {}
    for path in directory.rglob('*'):
        _require(not path.is_symlink(), 'snapshot symlink forbidden')
        if path.is_file() and path != directory / 'manifest.json':
            result[path.relative_to(directory).as_posix()] = _hash(path.read_bytes())
    return result


def _verify(directory):
    manifest = _load(Path(directory) / 'manifest.json')
    _require(manifest == {'schema_version': 'autonomous-run-files/1', 'files': _files(directory)}, 'snapshot hash/inventory mismatch')


def _publish(output, builder):
    output = Path(output)
    _require(not output.exists() and not output.is_symlink(), 'output already exists')
    _require(output.parent.is_dir(), 'output parent missing')
    stage = Path(tempfile.mkdtemp(prefix='.run-contract-', dir=output.parent))
    created = None
    try:
        builder(stage)
        (stage / 'manifest.json').write_bytes(_bytes({'schema_version': 'autonomous-run-files/1', 'files': _files(stage)}))
        output.mkdir()  # exclusive; never replace another writer's existing directory
        identity = output.lstat()
        created = (identity.st_dev, identity.st_ino)
        for path in stage.iterdir():
            shutil.move(str(path), output / path.name)
    except BaseException:
        if created and output.exists():
            current = output.lstat()
            if (current.st_dev, current.st_ino) == created:
                shutil.rmtree(output)
        raise
    finally:
        shutil.rmtree(stage)
    return output


def freeze(protocol_path, output):
    """Freeze a separate generic protocol in a new directory; never edit old schemas."""
    data = _protocol(_load(protocol_path))
    return _publish(output, lambda stage: (stage / 'protocol.json').write_bytes(_bytes(data)))


def _prepared(directory):
    # Existing v2 validator imports its bounded sibling modules by their CLI names.
    path = Path(__file__).resolve().parents[1] / 'skills/ecology-meta-analysis/scripts/prepare.py'
    names = ('prepare', 'shared_control', 'conversions', 'design_variance')
    previous, search = {name: sys.modules.get(name) for name in names}, list(sys.path)
    try:
        sys.path.insert(0, str(path.parent))
        for name in names:
            sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location('prepare', path)
        module = importlib.util.module_from_spec(spec)
        sys.modules['prepare'] = module
        spec.loader.exec_module(module)
        return module.validate_prepared(directory)
    finally:
        sys.path[:] = search
        for name, module in previous.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def _artifact(pin, base, copier=None):
    _shape(pin, ('path', 'sha256'))
    path = Path(_text(pin['path'], 'artifact path'))
    if not path.is_absolute():
        path = base / path
    _require(path.is_file() and not path.is_symlink(), 'artifact missing or symlink')
    _require(re.fullmatch(r'[0-9a-f]{64}', str(pin['sha256'])) is not None, 'invalid SHA256')
    raw = path.read_bytes()
    _require(_hash(raw) == pin['sha256'], 'artifact hash mismatch: ' + str(path))
    if copier:
        pin['path'] = copier(raw)
    return path


def _analyse(evidence, base):
    packages = {}
    for pid, item in _indexed(evidence['analyses']).items():
        _shape(item, ('id', 'path', 'results'))
        path = Path(item['path'])
        if not path.is_absolute():
            path = base / path
        data = _prepared(path)
        result = _load(_artifact(item['results'], base))
        _require(type(result.get('schema_version')) is int and result['schema_version'] == 1, 'unsupported result schema')
        _require(result.get('question') == data['question'], 'result question mismatch')
        scenarios = _indexed(data['scenarios'])
        comparisons = _indexed(data['comparisons'])
        models = result.get('models')
        _require(isinstance(models, list), 'result models missing')
        seen, statuses = set(), {}
        for model in models:
            sid = model.get('scenario_id')
            _require(sid in scenarios, 'result scenario mismatch')
            selected = scenarios[sid]['comparison_ids']
            studies = {comparisons[c]['study_id'] for c in selected}
            _require(isinstance(model.get('comparison_ids'), list) and
                     sorted(model['comparison_ids']) == sorted(selected), 'result comparison identity mismatch')
            _require(isinstance(model.get('study_ids'), list) and
                     set(model['study_ids']) == studies and len(model['study_ids']) == len(studies), 'result study identity mismatch')
            _require(type(model.get('k')) is int and model['k'] == len(studies), 'result independent study count mismatch')
            status = model.get('status')
            _require(status in ('pooled', 'single_study_descriptive', 'single_study_correlated_effects', 'not_estimable', 'fit_failed'), 'unknown model status')
            _require(status != 'pooled' or len(studies) >= 2, 'one study cannot be pooled')
            _require(not status.startswith('single_study') or len(studies) == 1, 'single study result count mismatch')
            for role_key in ('kind', 'scenario_kind'):
                _require(role_key not in model or model[role_key] == scenarios[sid]['kind'], 'result role mismatch')
            if status in ('pooled', 'single_study_descriptive'):
                for field in ('estimate', 'se', 'ci_lower', 'ci_upper'):
                    value = model.get(field)
                    _require(type(value) in (int, float) and math.isfinite(value), 'result finite fit missing: ' + field)
                _require(model['se'] > 0 and model['ci_lower'] <= model['estimate'] <= model['ci_upper'], 'invalid fitted interval')
                _require(model.get('method') in (('FE', 'REML') if status == 'pooled' else ('none',)), 'unsupported fitted method')
            seen.add(sid)
            statuses.setdefault(sid, []).append(model)
        _require(seen == set(scenarios), 'result missing scenario')
        packages[pid] = (data, scenarios, comparisons, statuses)
    return packages


def _contrast_identity(comparison, source_pins):
    """Source measurement identity, independent of package/scenario/comparison names.

    n assumptions and scenario choices may change; the underlying source contrast
    cannot acquire contradictory dimensions. Distinct source measurements or
    explicitly recorded times/depths remain distinct contrasts.
    """
    core = {k: comparison[k] for k in ('study_id', 'outcome', 'unit', 'design', 'time', 'depth') if k in comparison}
    for arm in ('treatment', 'control'):
        group = comparison[arm]
        core[arm] = {'cohort_id': group['cohort']['id']}
        for field in ('mean', 'error'):
            item = dict(group[field])
            evidence = dict(item['evidence'])
            evidence['source_sha256'] = source_pins[evidence.pop('source_id')]
            item['evidence'] = evidence
            core[arm][field] = item
    return _hash(_bytes(core))


def _discovery(protocol, evidence, base, targets, sources):
    """Optional independent census anchor; mapping is declared, never a numeric oracle."""
    binding = evidence.get('source_discovery')
    _require(binding is not None or not protocol['scope'].get('discovery_required', False),
             'required source discovery resolution missing')
    if binding is None:
        return None
    from research_pipeline import source_discovery as discovery
    _shape(binding, ('manifest', 'mappings'))
    path = _artifact(binding['manifest'], base)
    report = discovery.validate(path)
    _require(report['schema_version'] == discovery.KINDS['resolution'], 'discovery resolution required')
    session = discovery.validate(path.parent / 'comparison/extractor/session/manifest.json')
    _require(session['question'] == protocol['question'], 'discovery question mismatch')
    source_pins = {s['source_id']: s.get('sha256') for s in session['sources']}
    # Different caller IDs may identify the same exact original bytes.
    allowed_pins = {s.get('sha256') for s in sources.values() if s['state'] == 'checked'}
    _require(set(source_pins.values()) - {None} == allowed_pins, 'discovery source bytes must equal checked run scope')
    selected = {r['record_id']: r['target'] for r in report['coverage']}
    _require(isinstance(binding['mappings'], list), 'discovery mappings must be list')
    seen, mapped, unprojected = set(), set(), 0
    for row in binding['mappings']:
        _shape(row, ('record_id', 'target_id', 'reason'))
        rid = row['record_id']; _text(row['reason'], 'discovery mapping reason')
        _require(rid in selected and rid not in seen, 'unknown/duplicate discovery mapping')
        seen.add(rid); identity = selected[rid]['identity']; tid = row['target_id']
        if tid is None:
            _require(any(identity[k]['status'] != 'reported' for k in ('outcome', 'unit')),
                     'discovery known outcome/unit requires explicit run target')
            unprojected += 1
            continue
        _require(tid in targets, 'discovery mapped target missing')
        target = targets[tid]
        _require(all(identity[k]['status'] == 'reported' and identity[k]['value'] == target[k]
                     for k in ('outcome', 'unit')), 'discovery indicator/unit mapping mismatch')
        choice = next(r['choice'] for r in report['selections'] if r['record_id'] == rid)
        native_material = next(r[choice] for r in report['selections'] if r['kind'] == 'material'
                               and r.get(choice) and r[choice]['material_id'] == selected[rid]['material_id'])
        _require(source_pins[native_material['source_id']] == sources[target['source_id']]['sha256'],
                 'discovery target source mismatch')
        mapped.add(tid)
    _require(seen == set(selected) and mapped == set(targets), 'discovery mapping must cover selected union and run targets')
    return dict(resolution_id=report['resolution_id'], complete=report['complete'],
                selected_target_count=len(selected), mapped_run_target_count=len(mapped),
                unprojected_target_count=unprojected, human_reviewed=False,
                mapping_basis='explicit analyst mapping; preserves unknown units; not numeric or design verification')


def _report(protocol, evidence, base):
    _shape(evidence, ('schema_version', 'protocol_sha256', 'sources', 'query_runs', 'dispositions', 'analyses'), ('source_discovery',))
    _require(evidence['schema_version'] == EVIDENCE, 'unsupported evidence schema')
    _require(evidence['protocol_sha256'] == _hash(_bytes(protocol)), 'evidence protocol anchor mismatch')
    sources = _indexed(evidence['sources'])
    _require(set(sources) <= set(protocol['scope']['source_ids']), 'undeclared source scope')
    targets, source_states, actions = {}, {}, set()
    discovery_complete, sources_closed = True, True
    for sid in protocol['scope']['source_ids']:
        source = sources.get(sid)
        if source is None:
            source_states[sid] = 'not_read'; actions.add('read:' + sid)
            discovery_complete = sources_closed = False
            continue
        _shape(source, ('id', 'state', 'reason'), ('path', 'sha256', 'inventory'))
        _text(source['reason'], 'source reason')
        state = source['state']
        _require(state in ('checked', 'unknown', 'not_read'), 'invalid source state')
        source_states[sid] = state
        if state != 'checked':
            _require(set(source) == {'id', 'state', 'reason'}, 'unread/unknown source cannot claim inventory')
            discovery_complete = False
            if state == 'not_read':
                sources_closed = False; actions.add('read:' + sid)
            continue
        _artifact({'path': source.get('path'), 'sha256': source.get('sha256')}, base)
        inventory = _load(_artifact(source.get('inventory'), base))
        _shape(inventory, ('schema_version', 'source_id', 'complete', 'targets'))
        _require(inventory['schema_version'] == 'autonomous-target-inventory/1' and inventory['source_id'] == sid, 'inventory source/schema mismatch')
        _require(type(inventory['complete']) is bool, 'inventory complete must be boolean')
        if not inventory['complete']:
            discovery_complete = sources_closed = False; actions.add('discover:' + sid)
        for tid, target in _indexed(inventory['targets']).items():
            _shape(target, ('id', 'study_id', 'outcome', 'unit', 'dimensions', 'locator', 'quote'))
            _require(tid not in targets, 'duplicate target across sources')
            _id(target['study_id'])
            for field in ('outcome', 'unit', 'locator', 'quote'):
                _text(target[field], field)
            _require(isinstance(target['dimensions'], dict), 'target dimensions required')
            for key, value in target['dimensions'].items():
                _text(key, 'dimension'); _text(value, 'dimension value')
            targets[tid] = dict(target, source_id=sid)
    discovery = _discovery(protocol, evidence, base, targets, sources)
    if discovery is not None and not discovery['complete']:
        discovery_complete = sources_closed = False
        actions.add('resolve:source_discovery')
    queries = _indexed(evidence['query_runs'])
    required_queries = _indexed(protocol['scope']['queries'])
    _require(set(queries) <= set(required_queries), 'undeclared query')
    queries_complete, queries_closed = True, True
    for qid in required_queries:
        query = queries.get(qid)
        if query is None:
            queries_complete = queries_closed = False; actions.add('query:' + qid)
            continue
        _shape(query, ('id', 'status', 'reason'), ('artifact',))
        _text(query['reason'], 'query reason')
        _require(query['status'] in ('complete', 'unavailable', 'pending'), 'invalid query status')
        if query['status'] == 'complete':
            _artifact(query.get('artifact'), base)
        else:
            queries_complete = False
            if query['status'] == 'pending':
                queries_closed = False; actions.add('query:' + qid)
    dispositions = _indexed(evidence['dispositions'], 'target_id')
    _require(set(dispositions) <= set(targets), 'disposition for unknown target')
    packages = _analyse(evidence, base)
    for data, _, _, _ in packages.values():
        _require(data['question']['text'] == protocol['question'], 'analysis project question mismatch')
    bindings, counts, used_bindings = {}, dict.fromkeys(STATUSES, 0), set()
    contrast_dimensions = {}
    for tid, disposition in dispositions.items():
        _shape(disposition, ('target_id', 'status', 'reason'), ('binding',))
        _text(disposition['reason'], 'disposition reason')
        status = disposition['status']
        _require(status in STATUSES, 'invalid disposition')
        counts[status] += 1
        if status in ('primary', 'sensitivity'):
            _require('binding' in disposition, 'adopted target needs analysis binding')
        if 'binding' in disposition:
            binding = _shape(disposition['binding'], ('package_id', 'scenario_id', 'comparison_id'), ('dimensions',))
            _require(binding['package_id'] in packages, 'unknown package binding')
            data, scenarios, comparisons, statuses = packages[binding['package_id']]
            sid, cid = binding['scenario_id'], binding['comparison_id']
            _require(sid in scenarios and cid in scenarios[sid]['comparison_ids'], 'binding not selected in scenario')
            identity = (binding['package_id'], sid, cid)
            _require(identity not in used_bindings, 'comparison cannot cover multiple discovered targets')
            used_bindings.add(identity)
            _require(status in ('primary', 'sensitivity', 'descriptive'), 'non-analysis disposition cannot carry binding')
            target, comparison = targets[tid], comparisons[cid]
            _require(all(comparison[k] == target[k] for k in ('study_id', 'outcome', 'unit')), 'binding source target identity mismatch')
            source_pins = {s['id']: s['sha256'] for s in data['sources']}
            _require(source_pins.get(target['source_id']) == sources[target['source_id']]['sha256'], 'binding source pin mismatch')
            mapped = binding.get('dimensions', {})
            _require(isinstance(mapped, dict) and set(mapped) <= set(target['dimensions']), 'invalid explicit dimension mapping')
            recorded_dimensions = dict(comparison)
            for arm in ('treatment', 'control'):
                recorded_dimensions[arm + '_label'] = comparison[arm]['label']
                recorded_dimensions[arm + '_cohort_id'] = comparison[arm]['cohort']['id']
            for dimension, value in target['dimensions'].items():
                recorded = recorded_dimensions.get(dimension, mapped.get(dimension))
                _require(recorded == value, 'binding dimension mismatch or missing explicit mapping')
                _require(dimension not in mapped or mapped[dimension] == value, 'explicit dimension mapping mismatch')
            contrast = _contrast_identity(comparison, source_pins)
            known = contrast_dimensions.setdefault(contrast, {})
            for dimension, value in target['dimensions'].items():
                _require(dimension not in known or known[dimension] == value, 'conflicting source-target dimensions')
                known[dimension] = value
            _require(status not in ('primary', 'sensitivity') or scenarios[sid]['kind'] == status, 'binding role mismatch')
            bindings[tid] = (binding['package_id'], sid, cid)
    missing = sorted(set(targets) - set(dispositions))
    actions.update('dispose:' + tid for tid in missing)
    goals = []
    for goal in sorted(protocol['goals'], key=lambda row: row['id']):
        selected = sorted(tid for tid, target in targets.items() if
            target['outcome'] == goal['outcome'] and target['unit'] == goal['unit'] and
            all(target['dimensions'].get(key) in values for key, values in goal['requested_scope'].items()))
        candidates = {}
        def eligible(tid):
            if tid not in bindings:
                return False
            pid, sid, _ = bindings[tid]
            allowed = (goal['scenario_kind'], 'descriptive') if goal['inference'] == 'descriptive' else (goal['scenario_kind'],)
            return (dispositions[tid]['status'] in allowed and packages[pid][1][sid]['kind'] == goal['scenario_kind']
                    and packages[pid][0]['question']['measure'] == goal['effect_measure'])
        for tid in selected:
            if eligible(tid):
                pid, sid, cid = bindings[tid]
                candidates.setdefault((pid, sid), set()).add(cid)
        fulfilled = False
        all_requested_bound = bool(selected) and all(eligible(t) for t in selected)
        for (pid, sid), cids in candidates.items():
            data, scenarios, comparisons, statuses = packages[pid]
            # A scenario containing targets outside this requested scope cannot answer it.
            if not all_requested_bound or len(cids) != len(selected) or cids != set(scenarios[sid]['comparison_ids']):
                continue
            if goal['inference'] == 'pooled':
                fulfilled |= any(m['status'] == 'pooled' and m['method'] == goal['model_method'] for m in statuses[sid])
            else:
                fulfilled |= any(m['status'] in ('pooled', 'single_study_descriptive', 'single_study_correlated_effects') for m in statuses[sid])
        fulfilled = bool(fulfilled and discovery_complete and queries_complete and not missing)
        if not fulfilled:
            actions.add('inference:' + goal['id'])
        goals.append({'id': goal['id'], 'requested_target_ids': selected,
                      'independent_study_count': len({targets[t]['study_id'] for t in selected if t in bindings}),
                      'inference_fulfilled': fulfilled})
    result = {'schema_version': 'autonomous-run-receipt/1', 'review_type': protocol['review_type'],
            'coverage': {'basis': 'source_backed_declared_inventory', 'complete': discovery_complete and not missing,
                         'discovered_count': len(targets), 'missing_target_ids': missing},
            'source_states': source_states, 'queries_complete': queries_complete,
            'workflow_complete': sources_closed and queries_closed and not missing,
            'requested_inference_fulfilled': all(g['inference_fulfilled'] for g in goals),
            'disposition_counts': counts, 'goals': goals, 'next_actions': sorted(actions), 'evidence_limits': LIMITS}
    if discovery is not None:
        result['coverage']['basis'] = 'independent_source_census_and_declared_mapping'
        result['source_discovery'] = discovery
        result['evidence_limits'] = [x for x in LIMITS if x != LIMITS[0]] + [
            'independent_census_may_share_omissions_not_scientific_completeness',
            'discovery_to_analysis_mapping_is_analyst_declared_not_numeric_replay']
        if discovery['unprojected_target_count']:
            result['requested_inference_fulfilled'] = False
            for goal in result['goals']:
                goal['inference_fulfilled'] = False
    return result


def evaluate(frozen, evidence_path, output):
    """Copy pinned evidence into a new portable receipt and evaluate its bounded scope."""
    frozen, evidence_path = Path(frozen), Path(evidence_path)
    _verify(frozen)
    protocol = _protocol(_load(frozen / 'protocol.json'))
    evidence = _load(evidence_path)
    _report(protocol, evidence, evidence_path.parent)  # fail before publication
    def build(stage):
        shutil.copytree(frozen, stage / 'protocol')
        artifacts = stage / 'artifacts'; artifacts.mkdir()
        def copy_artifact(raw):
            name = str(len(list(artifacts.iterdir()))) + '.bin'
            (artifacts / name).write_bytes(raw)
            return 'artifacts/' + name
        for source in evidence['sources']:
            if source['state'] == 'checked':
                pin = {key: source[key] for key in ('path', 'sha256')}
                _artifact(pin, evidence_path.parent, copy_artifact); source.update(pin)
                _artifact(source['inventory'], evidence_path.parent, copy_artifact)
        if 'source_discovery' in evidence:
            pin = evidence['source_discovery']['manifest']
            original = _artifact(pin, evidence_path.parent)
            shutil.copytree(original.parent, stage / 'source-discovery')
            pin['path'] = 'source-discovery/manifest.json'
        for query in evidence['query_runs']:
            if 'artifact' in query:
                _artifact(query['artifact'], evidence_path.parent, copy_artifact)
        for index, analysis in enumerate(evidence['analyses']):
            original = Path(analysis['path'])
            if not original.is_absolute():
                original = evidence_path.parent / original
            analysis['path'] = 'analyses/' + str(index)
            shutil.copytree(original, stage / analysis['path'])
            _artifact(analysis['results'], evidence_path.parent, copy_artifact)
        (stage / 'evidence.json').write_bytes(_bytes(evidence))
        (stage / 'receipt.json').write_bytes(_bytes(_report(protocol, evidence, stage)))
    return _publish(output, build)


def validate(directory):
    """Rehash receipt inventory and replay scope, prepared inputs, and result identities."""
    directory = Path(directory)
    _verify(directory); _verify(directory / 'protocol')
    report = _report(_protocol(_load(directory / 'protocol/protocol.json')), _load(directory / 'evidence.json'), directory)
    _require(_load(directory / 'receipt.json') == report, 'receipt replay mismatch')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('freeze', 'evaluate', 'validate'):
        child = commands.add_parser(command)
        child.add_argument('input')
        if command == 'evaluate':
            child.add_argument('evidence')
        if command != 'validate':
            child.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'freeze':
            print(freeze(args.input, args.out))
        elif args.command == 'evaluate':
            print(evaluate(args.input, args.evidence, args.out))
        else:
            print(json.dumps(validate(args.input), sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, 'Run contract failed: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
