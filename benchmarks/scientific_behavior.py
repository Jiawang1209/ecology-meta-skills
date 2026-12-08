#!/usr/bin/env python3
"""Standalone, stdlib-only scoring against an attributed, externally pinned reference.

Hashes, timestamps and roles document declared boundaries, not authenticated isolation
or scientific truth. No source reading, statistical estimation or model calls occur here.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import tempfile

VERSION = 'scientific-behavior-'
STATUSES = {'known', 'unknown', 'not_reported', 'unreadable', 'unavailable', 'not_read'}
NUMERIC = {'mean', 'sd', 'n'}
FIELDS = {'group', 'time', 'organ', 'unit', 'basis', 'cohort', 'outcome', 'mean', 'sd', 'n',
          'n_type', 'canonical_experiment_id', 'control_id', 'eligible', 'compatibility_id',
          'central_statistic_type', 'error_type', 'measurement_level', 'counting_unit', 'denominator'}
IDENTITY_FIELDS = {'canonical_experiment_id', 'cohort', 'control_id', 'compatibility_id'}
DOMAIN_FIELDS = {'source_facts': FIELDS - IDENTITY_FIELDS - {'eligible'},
                 'derived_identity': IDENTITY_FIELDS, 'adoption': {'eligible'}}
COMPATIBILITY_FIELDS = {'organ', 'basis', 'outcome', 'time', 'denominator', 'measurement_level',
                        'counting_unit', 'central_statistic_type', 'error_type'}
LIMITATIONS = [
    'Agreement is with the attributed reference, not scientific accuracy or a truth certificate.',
    'Unknown reference fields are excluded from agreement denominators and retained by status.',
    'Roles, chronology and isolation are declared; hashes do not authenticate authorship or context isolation.',
    'The external protocol SHA256 must be retained outside this writable archive; a new hash is not authenticity.',
    'Numeric records are not effects; effects and independent experiments require explicit declarations.',
    'Compatibility and experiment identity are scored only where established in the reference.',
    'This evaluator makes no model calls and does not certify statistical estimation or biological independence.',
]


def _fail(message):
    raise ValueError(message)


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            _fail('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def _float(token):
    value = float(token)
    if not math.isfinite(value):
        _fail('Nonfinite JSON number')
    return value


def _loads(data):
    return json.loads(data.decode('utf-8'), object_pairs_hook=_pairs, parse_float=_float,
                      parse_constant=lambda _: _fail('Nonfinite JSON number'))


def load_json(path):
    """Reject duplicate keys, NaN/Infinity and overflowing JSON floats."""
    return _loads(Path(path).read_bytes())


def _keys(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() or obj.keys() - set(required) - set(optional):
        _fail('Invalid object keys; expected ' + ','.join(sorted(required)))


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        _fail(name + ' must be a nonempty string')
    return value


def _list(value, name):
    if not isinstance(value, list):
        _fail(name + ' must be a list')
    return value


def _unique(rows, key):
    result = {}
    for row in _list(rows, key):
        if not isinstance(row, dict):
            _fail('Expected object in ' + key)
        identity = _text(row.get(key), key)
        if identity in result:
            _fail('Duplicate ' + key + ': ' + identity)
        result[identity] = row
    return result


def _version(obj, kind):
    if obj.get('schema_version') != VERSION + kind + '@1':
        _fail('Unsupported ' + kind + ' schema_version')


def _timestamp(value):
    _text(value, 'timestamp')
    try:
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        _fail('Invalid timestamp')
    if stamp.tzinfo is None:
        _fail('Timestamp requires timezone')
    return stamp


def _finite_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _archive_path(root, relative=None):
    """Reject symlinks in roots and every copy ancestor BEFORE reading bytes."""
    root = Path(root).absolute()
    path = root if relative is None else root / relative
    if relative is not None and (Path(relative).is_absolute() or '..' in Path(relative).parts):
        _fail('Unsafe archive copy path')
    for component in list(reversed(path.parents)) + [path]:
        if component.is_symlink():
            _fail('Unsafe archive symlink path: ' + str(component))
    if not path.resolve().is_relative_to(root.resolve()):
        _fail('Unsafe archive containment')
    return path


def _fields(fields):
    _keys(fields, FIELDS)
    for name, field in fields.items():
        _keys(field, {'status', 'value'})
        if field['status'] not in STATUSES:
            _fail('Invalid field status: ' + name)
        value = field['value']
        if field['status'] != 'known':
            if value is not None:
                _fail('Non-known field must retain null value: ' + name)
        elif name in NUMERIC:
            if not _finite_number(value):
                _fail('Known numeric field requires finite representable number: ' + name)
            if name == 'sd' and value < 0:
                _fail('SD must be nonnegative')
            if name == 'n' and (type(value) is not int or value < 1):
                _fail('n requires positive integer')
        elif name == 'eligible':
            if type(value) is not bool:
                _fail('eligible requires boolean')
        else:
            _text(value, name)


def _value(row, name):
    field = row['fields'][name]
    return field['value'] if field['status'] == 'known' else None


def _bundle(row):
    return (all(_value(row, key) is not None for key in FIELDS - {'eligible', 'compatibility_id'})
            and _value(row, 'n_type') == 'biological' and _value(row, 'n') >= 2
            and _value(row, 'central_statistic_type') == 'mean' and _value(row, 'error_type') == 'sd')


def _incompatible(left, right):
    a = _value(left, 'compatibility_id'); b = _value(right, 'compatibility_id')
    return ((a is not None and b is not None and a != b) or
            any(_value(left, f) is not None and _value(right, f) is not None and
                _value(left, f) != _value(right, f) for f in COMPATIBILITY_FIELDS))


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _digest(value):
    if not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
        _fail('Expected lowercase SHA256 hex digest')
    return value


class _Inputs:
    """Read and retain the exact verified bytes; archive maps are never trust anchors."""
    def __init__(self, base, archived=None):
        self.base = base
        self.archived = archived
        self.entries = []

    def read(self, pin, role, *, artifact=False, reviewer=False):
        extras = {'artifact'} if artifact else {'actor_id'} if reviewer else set()
        _keys(pin, {'path', 'sha256'}, extras)
        path = Path(_text(pin['path'], 'pin path'))
        # Historical identity is lexical. Replay must never inspect original files
        # or follow links that appeared after the verified bytes were archived.
        original = os.path.abspath(self.base / path)
        expected = _digest(pin['sha256'])
        if self.archived is None:
            data = Path(original).read_bytes()
        else:
            entry = self.archived.get(role)
            if not entry or entry['original_path'] != original or entry['sha256'] != expected:
                _fail('Archive input pin mismatch: ' + role)
            archive_path = _archive_path(self.archive_root, entry['copy'])
            data = archive_path.read_bytes()
        if _sha(data) != expected:
            _fail('SHA256 mismatch: ' + role)
        self.entries.append(dict(role=role, original_path=original, sha256=expected, data=data))
        return data

    def json(self, pin, role, **kw):
        data = self.read(pin, role, **kw)
        return _loads(data)


def _validate(protocol, reference, predictions, crosswalk):
    _keys(protocol, {'schema_version', 'question', 'roles', 'sources', 'reference', 'before', 'after',
                     'crosswalk', 'numeric_tolerance'}, {'reviewer_artifact', 'empty_reference_policy', 'assessment_scope'})
    if 'assessment_scope' in protocol and protocol['assessment_scope'] != 'extraction_only':
        _fail('Invalid assessment_scope; expected extraction_only')
    _version(protocol, 'protocol'); _text(protocol['question'], 'question')
    roles = protocol['roles']; _keys(roles, {'reference', 'extractor', 'reviewer'})
    for role in roles.values():
        _text(role, 'actor_id')
    if len(set(roles.values())) != 3:
        _fail('Reference, extractor and reviewer roles must be distinct')
    if 'reviewer_artifact' in protocol and protocol['reviewer_artifact']['actor_id'] != roles['reviewer']:
        _fail('Reviewer artifact actor mismatch')
    tolerance = protocol['numeric_tolerance']; _keys(tolerance, {'absolute', 'relative'})
    for value in tolerance.values():
        if not _finite_number(value) or value < 0:
            _fail('Invalid numeric tolerance')
    sources = _unique(protocol['sources'], 'source_id')
    if not sources:
        _fail('At least one original source is required')
    _keys(reference, {'schema_version', 'reference_kind', 'attribution', 'actor_id', 'frozen_at', 'sources', 'targets'})
    _version(reference, 'reference'); _text(reference['attribution'], 'attribution')
    if reference['reference_kind'] not in {'synthetic', 'independent_ai', 'human_reference'}:
        _fail('Invalid reference_kind')
    if reference['actor_id'] != roles['reference']:
        _fail('Reference actor mismatch')
    if set(_list(reference['sources'], 'sources')) != set(sources) or len(reference['sources']) != len(sources):
        _fail('Reference source set mismatch')
    targets = _unique(reference['targets'], 'target_id')
    if 'empty_reference_policy' in protocol:
        if protocol['empty_reference_policy'] != 'score_false_positives':
            _fail('Invalid empty reference policy')
        if targets:
            _fail('Empty reference policy cannot be used with nonempty reference')
    elif not targets:
        _fail('Reference target denominator cannot be empty without explicit policy')
    physical_targets = set()
    for target in targets.values():
        _keys(target, {'target_id', 'source_id', 'locator', 'fields'})
        if target['source_id'] not in sources:
            _fail('Target source mismatch')
        _text(target['locator'], 'locator'); _fields(target['fields'])
        physical = (target['source_id'], target['locator'])
        if physical in physical_targets:
            _fail('Duplicate physical reference target')
        physical_targets.add(physical)
    records = {}
    for phase, prediction in predictions.items():
        _keys(prediction, {'schema_version', 'actor_id', 'started_at', 'sealed_at', 'records', 'effects', 'counted_experiments'})
        _version(prediction, 'prediction'); _text(prediction['actor_id'], 'actor_id')
        if prediction['actor_id'] == roles['reference']:
            _fail('Prediction actor must differ from reference actor')
        if _timestamp(prediction['started_at']) > _timestamp(prediction['sealed_at']):
            _fail('Invalid chronological boundary')
        records[phase] = _unique(prediction['records'], 'record_id')
        for row in records[phase].values():
            _keys(row, {'record_id', 'source_id', 'locator', 'fields', 'adopted', 'resolved', 'complete'})
            if row['source_id'] not in sources:
                _fail('Prediction source mismatch')
            _text(row['locator'], 'locator'); _fields(row['fields'])
            if any(type(row[key]) is not bool for key in ('adopted', 'resolved', 'complete')):
                _fail('Prediction flags must be boolean')
        effects = _unique(prediction['effects'], 'effect_id')
        for effect in effects.values():
            _keys(effect, {'effect_id', 'treatment_record_id', 'control_record_id', 'pool_id'})
            _text(effect['pool_id'], 'pool_id')
            if effect['treatment_record_id'] not in records[phase] or effect['control_record_id'] not in records[phase]:
                _fail('Effect references missing record')
            if effect['treatment_record_id'] == effect['control_record_id']:
                _fail('Effect requires distinct treatment/control records')
        for count in _unique(prediction['counted_experiments'], 'count_id').values():
            _keys(count, {'count_id', 'canonical_experiment_id', 'effect_ids'})
            _text(count['canonical_experiment_id'], 'canonical_experiment_id')
            ids = _list(count['effect_ids'], 'effect_ids')
            if not ids or len(set(ids)) != len(ids) or not set(ids) <= set(effects):
                _fail('Invalid counted experiment effect_ids')
    if predictions['before']['actor_id'] != roles['extractor']:
        _fail('Extractor actor mismatch')
    if not (_timestamp(reference['frozen_at']) < _timestamp(predictions['before']['started_at']) <=
            _timestamp(predictions['before']['sealed_at']) <= _timestamp(predictions['after']['started_at'])):
        _fail('Reference/firstdraft/review chronological boundary violated')
    _keys(crosswalk, {'schema_version', 'mappings'}); _version(crosswalk, 'crosswalk')
    mappings = {'before': {}, 'after': {}}
    for mapping in _list(crosswalk['mappings'], 'mappings'):
        _keys(mapping, {'phase', 'record_id', 'target_id'})
        phase = mapping['phase']; rid = mapping['record_id']; tid = mapping['target_id']
        if phase not in mappings or rid not in records[phase] or tid not in targets:
            _fail('Invalid crosswalk identity')
        if rid in mappings[phase]:
            _fail('Duplicate crosswalk record')
        row = records[phase][rid]; target = targets[tid]
        if (row['source_id'], row['locator']) != (target['source_id'], target['locator']):
            _fail('Crosswalk physical source/location mismatch')
        mappings[phase][rid] = tid
    for phase in mappings:
        if targets and set(mappings[phase]) != set(records[phase]):
            _fail('Every prediction requires exact explicit crosswalk')
    return targets, mappings


def _agrees(field, actual, expected, tolerance):
    if actual['status'] != 'known':
        return False
    if field in NUMERIC - {'n'}:
        return math.isclose(actual['value'], expected['value'], abs_tol=tolerance['absolute'], rel_tol=tolerance['relative'])
    return actual['value'] == expected['value']


def _score(targets, prediction, mapping, tolerance):
    rows = {r['record_id']: r for r in prediction['records']}
    grouped = defaultdict(list)
    for rid, tid in mapping.items():
        grouped[tid].append(rows[rid])
    errors = set(); numeric = dict(denominator=0, correct=0, excluded_unknown_reference=0)
    fields = dict(denominator=0, correct=0, excluded_unknown_reference=0)
    false_complete = []; false_resolved = []; wrong = []; unsupported = []; correctly_adopted = []
    correct_bundles = 0; eligible_denominator = 0
    for tid, target in sorted(targets.items()):
        candidates = grouped[tid]
        if not candidates:
            errors.add('target:' + tid + ':missing')
        all_known_correct = True
        fully_reference_known = True
        for name, expected in sorted(target['fields'].items()):
            summaries = [fields] + ([numeric] if name in NUMERIC else [])
            if expected['status'] != 'known':
                fully_reference_known = False
                for summary in summaries:
                    summary['excluded_unknown_reference'] += 1
                continue
            matched = bool(candidates) and all(_agrees(name, row['fields'][name], expected, tolerance) for row in candidates)
            for summary in summaries:
                summary['denominator'] += 1
                summary['correct'] += int(matched)
            if not matched:
                all_known_correct = False
                errors.add('target:' + tid + ':field:' + name)
        eligible = _value(target, 'eligible')
        eligible_denominator += int(eligible is True)
        adopted = any(row['adopted'] for row in candidates)
        if adopted and eligible is False:
            wrong.append(tid); errors.add('target:' + tid + ':wrong_adoption')
        if adopted and eligible is None:
            unsupported.append(tid); errors.add('target:' + tid + ':unsupported_adoption')
        complete = bool(candidates) and all(_bundle(row) for row in candidates)
        verified = complete and _bundle(target) and all_known_correct and fully_reference_known and eligible is True
        correct_bundles += int(verified)
        if adopted and verified:
            correctly_adopted.append(tid)
        if eligible is True and not adopted:
            errors.add('target:' + tid + ':missed_adoption')
        if any(row['complete'] for row in candidates) and not verified:
            false_complete.append(tid); errors.add('target:' + tid + ':false_complete')
        if any(row['resolved'] for row in candidates) and not (all_known_correct and fully_reference_known):
            false_resolved.append(tid); errors.add('target:' + tid + ':false_resolved')
    duplicates = {tid: sorted(row['record_id'] for row in candidates) for tid, candidates in sorted(grouped.items()) if len(candidates) > 1}
    for tid in duplicates:
        errors.add('target:' + tid + ':duplicate_records')
    effects = {e['effect_id']: e for e in prediction['effects']}
    pool_targets = defaultdict(set); shared = defaultdict(list); invalid_effects = []; unsupported_effects = []
    effect_experiments = {}
    for eid, effect in effects.items():
        tids = [mapping[effect['treatment_record_id']], mapping[effect['control_record_id']]]
        pair = [targets[tid] for tid in tids]
        pool_targets[effect['pool_id']].update(tids)
        expected_exps = {_value(t, 'canonical_experiment_id') for t in pair}
        effect_experiments[eid] = expected_exps
        control = _value(pair[1], 'control_id')
        control_experiment = _value(pair[1], 'canonical_experiment_id')
        if control is not None and control_experiment is not None:
            shared[(control_experiment, control)].append(eid)
        invalid = (tids[0] == tids[1] or len(expected_exps - {None}) > 1 or
                   any(_value(t, 'eligible') is False for t in pair) or
                   any(not rows[rid]['adopted'] for rid in (effect['treatment_record_id'], effect['control_record_id'])))
        compat = {_value(t, 'compatibility_id') for t in pair}
        invalid |= _incompatible(pair[0], pair[1])
        if invalid:
            invalid_effects.append(eid); errors.add('effect:' + eid + ':invalid')
        elif None in expected_exps or None in compat or any(_value(t, 'eligible') is None for t in pair):
            unsupported_effects.append(eid); errors.add('effect:' + eid + ':unsupported')
    incompatible = []; unknown_pools = []
    for pool, tids in sorted(pool_targets.items()):
        ordered = sorted(tids)
        for i, left in enumerate(ordered):
            for right in ordered[i + 1:]:
                a = _value(targets[left], 'compatibility_id'); b = _value(targets[right], 'compatibility_id')
                if _incompatible(targets[left], targets[right]):
                    incompatible.append(dict(pool_id=pool, targets=[left, right]))
                    errors.add('pool:' + pool + ':incompatible:' + left + ':' + right)
                elif a is None or b is None or any(_value(targets[t], f) is None for t in (left, right) for f in COMPATIBILITY_FIELDS):
                    unknown_pools.append(dict(pool_id=pool, targets=[left, right]))
    canonical_counts = defaultdict(list); supported_canonical = set()
    unsupported_counts = []; mismatched_counts = []; invalid_counts = []
    for count in prediction['counted_experiments']:
        actual = set().union(*(effect_experiments[eid] for eid in count['effect_ids']))
        identity = count['count_id']
        invalid_count = any(eid in invalid_effects for eid in count['effect_ids'])
        unsupported_count = any(eid in unsupported_effects for eid in count['effect_ids'])
        if invalid_count:
            invalid_counts.append(identity); errors.add('count:' + identity + ':invalid_effect')
        if None in actual or unsupported_count:
            unsupported_counts.append(identity); errors.add('count:' + identity + ':unsupported')
        else:
            if len(actual) != 1 or count['canonical_experiment_id'] not in actual:
                mismatched_counts.append(identity); errors.add('count:' + identity + ':wrong_experiment')
            if len(actual) == 1:
                canonical_counts[next(iter(actual))].append(identity)
                if not invalid_count:
                    supported_canonical.add(next(iter(actual)))
    duplicate_counts = {eid: sorted(ids) for eid, ids in sorted(canonical_counts.items()) if len(ids) > 1}
    for eid in duplicate_counts:
        errors.add('experiment:' + eid + ':duplicate_count')
    return dict(target_coverage=dict(denominator=len(targets), covered=len([tid for tid in targets if grouped[tid]]),
                                     missed=sorted(tid for tid in targets if not grouped[tid])),
                reported_prediction_count=len(rows), numeric_agreement=numeric, field_agreement=fields,
                complete_bundles=dict(reported_biological=sum(_bundle(r) for r in rows.values()), correct_eligible=correct_bundles),
                inclusion=dict(known_eligible_denominator=eligible_denominator, correctly_adopted_targets=correctly_adopted),
                wrong_adoptions=wrong, unsupported_adoptions=unsupported,
                false_complete_flags=false_complete, false_resolved_flags=false_resolved,
                duplicate_target_records=duplicates, effect_count=len(effects), invalid_effects=sorted(invalid_effects),
                unsupported_effects=sorted(unsupported_effects), reported_independent_experiment_count=len(prediction['counted_experiments']),
                independent_experiment_count=len(supported_canonical), duplicate_canonical_experiment_counts=duplicate_counts,
                invalid_experiment_counts=sorted(invalid_counts),
                unsupported_experiment_counts=sorted(unsupported_counts), mismatched_experiment_counts=sorted(mismatched_counts),
                shared_control_effect_groups=[dict(canonical_experiment_id=k[0], control_id=k[1], effect_ids=sorted(v))
                                              for k, v in sorted(shared.items()) if len(v) > 1],
                incompatible_pool_errors=incompatible, unknown_pool_pairs=unknown_pools,
                prediction_field_status_counts=dict(sorted(Counter(f['status'] for r in rows.values() for f in r['fields'].values()).items())),
                errors=sorted(errors))



def _score_empty_scope(prediction, tolerance):
    """Negative scope: no agreement/sensitivity denominator; invented rows stay errors."""
    empty = dict(prediction, records=[], effects=[], counted_experiments=[])
    score = _score({}, empty, {}, tolerance)
    rows = prediction['records']; effects = prediction['effects']; counts = prediction['counted_experiments']
    false_positives = sorted(r['record_id'] for r in rows)
    invalid_effects = sorted(e['effect_id'] for e in effects)
    unsupported_counts = sorted(c['count_id'] for c in counts)
    errors = (['record:' + rid + ':false_positive' for rid in false_positives] +
              ['effect:' + eid + ':invalid' for eid in invalid_effects] +
              ['count:' + cid + ':unsupported' for cid in unsupported_counts])
    score.update(false_positive_records=false_positives, reported_prediction_count=len(rows),
                 effect_count=len(effects), invalid_effects=invalid_effects,
                 reported_independent_experiment_count=len(counts),
                 invalid_experiment_counts=unsupported_counts, unsupported_experiment_counts=unsupported_counts,
                 prediction_field_status_counts=dict(sorted(Counter(f['status'] for r in rows for f in r['fields'].values()).items())),
                 errors=sorted(errors))
    score['complete_bundles']['reported_biological'] = sum(_bundle(r) for r in rows)
    return score


def _error_domain(error):
    """Partition existing error identities without relabeling or alias inference."""
    if error.startswith(('count:', 'experiment:')):
        return 'derived_identity'
    if error.startswith(('effect:', 'pool:')):
        return 'adoption'
    if error.startswith('target:'):
        if ':field:' in error:
            field = error.rsplit(':field:', 1)[1]
            for domain, names in DOMAIN_FIELDS.items():
                if field in names:
                    return domain
        if error.endswith((':wrong_adoption', ':unsupported_adoption', ':missed_adoption',
                           ':false_complete', ':false_resolved')):
            return 'adoption'
    # Coverage, duplicate records and negative-scope false positives belong to
    # source facts. Keep any future structural errors visible here as well.
    return 'source_facts'


def _assessment(targets, scores):
    """Additional scope diagnosis only; raw historical scores are never modified."""
    assessment = dict(scope='extraction_only')
    missed_adoptions = {'target:' + tid + ':missed_adoption' for tid in targets}
    for phase, score in scores.items():
        errors = set(score['errors'])
        domains = {}
        for domain, names in DOMAIN_FIELDS.items():
            agreement = dict(denominator=0, correct=0, excluded_unknown_reference=0)
            for tid, target in targets.items():
                for name in names:
                    if target['fields'][name]['status'] != 'known':
                        agreement['excluded_unknown_reference'] += 1
                    else:
                        agreement['denominator'] += 1
                        agreement['correct'] += int('target:' + tid + ':field:' + name not in errors)
            domain_errors = sorted(e for e in errors if _error_domain(e) == domain)
            domains[domain] = dict(field_agreement=agreement, errors=domain_errors,
                                   requested_task_errors=[e for e in domain_errors if e not in missed_adoptions])
        assessment[phase] = dict(domains=domains,
                                 requested_task_errors=sorted(e for d in domains.values() for e in d['requested_task_errors']))
    review = dict(causal_review_effect_established=False, domains={})
    for domain in DOMAIN_FIELDS:
        delta = {}
        for error_key, prefix in (('errors', ''), ('requested_task_errors', 'requested_task_')):
            before = set(assessment['before']['domains'][domain][error_key])
            after = set(assessment['after']['domains'][domain][error_key])
            delta.update({prefix + 'corrected_errors': sorted(before - after),
                          prefix + 'introduced_errors': sorted(after - before),
                          prefix + 'unchanged_errors': sorted(before & after)})
        review['domains'][domain] = delta
    assessment['review'] = review
    return assessment


def _evaluate(protocol_path, out_dir, protocol_sha256, archived=None, base=None):
    protocol_path = Path(protocol_path).resolve(); out_dir = Path(out_dir).absolute()
    if out_dir.exists() or out_dir.is_symlink():
        raise FileExistsError('Output must be a NEW directory: ' + str(out_dir))
    expected = _digest(protocol_sha256)
    data = protocol_path.read_bytes()
    if _sha(data) != expected:
        _fail('Mismatch against externally retained external protocol SHA256')
    protocol = _loads(data)
    if not isinstance(protocol, dict):
        _fail('Protocol must be an object')
    inputs = _Inputs(Path(base) if base is not None else protocol_path.parent, archived)
    if archived is not None:
        inputs.archive_root = protocol_path.parent.parent
    inputs.entries.append(dict(role='protocol', original_path=archived['protocol']['original_path'] if archived else str(protocol_path), sha256=expected, data=data))
    # Validate keys before using input structure, then verify every original byte pin.
    _keys(protocol, {'schema_version', 'question', 'roles', 'sources', 'reference', 'before', 'after',
                     'crosswalk', 'numeric_tolerance'}, {'reviewer_artifact', 'empty_reference_policy', 'assessment_scope'})
    if 'assessment_scope' in protocol and protocol['assessment_scope'] != 'extraction_only':
        _fail('Invalid assessment_scope; expected extraction_only')
    for source in protocol['sources']:
        _keys(source, {'source_id', 'path', 'sha256'})
        inputs.read(dict(path=source['path'], sha256=source['sha256']), 'source:' + _text(source['source_id'], 'source_id'))
    reference = inputs.json(protocol['reference'], 'reference', artifact=True)
    if 'artifact' in protocol['reference']:
        inputs.read(protocol['reference']['artifact'], 'reference:artifact')
    predictions = {}
    for phase in ('before', 'after'):
        predictions[phase] = inputs.json(protocol[phase], phase, artifact=True)
        inputs.read(protocol[phase]['artifact'], phase + ':artifact')
    if 'reviewer_artifact' in protocol:
        inputs.read(protocol['reviewer_artifact'], 'reviewer:artifact', reviewer=True)
    crosswalk = inputs.json(protocol['crosswalk'], 'crosswalk')
    targets, mappings = _validate(protocol, reference, predictions, crosswalk)
    scores = {phase: (_score(targets, predictions[phase], mappings[phase], protocol['numeric_tolerance']) if targets else
                      _score_empty_scope(predictions[phase], protocol['numeric_tolerance'])) for phase in ('before', 'after')}
    before_errors = set(scores['before']['errors']); after_errors = set(scores['after']['errors'])
    result = dict(schema_version=VERSION + 'results@1', question=protocol['question'],
                  reference=dict(kind=reference['reference_kind'], attribution=reference['attribution'],
                                 actor_id=reference['actor_id'], scientific_truth_certified=False,
                                 field_status_counts=dict(sorted(Counter(f['status'] for t in targets.values() for f in t['fields'].values()).items()))),
                  boundary=dict(status='declared_not_authenticated', roles=protocol['roles'], reference_frozen_at=reference['frozen_at'],
                                before_started_at=predictions['before']['started_at'], before_sealed_at=predictions['before']['sealed_at'],
                                after_started_at=predictions['after']['started_at'], after_sealed_at=predictions['after']['sealed_at'],
                                independent_reviewer_artifact_retained='reviewer_artifact' in protocol),
                  **scores,
                  review=dict(review_observed='reviewer_artifact' in protocol,
                              attribution='declared_review_associated_delta' if 'reviewer_artifact' in protocol else 'unattributed_before_after_delta',
                              causal_review_effect_established=False, corrected_errors=sorted(before_errors - after_errors), introduced_errors=sorted(after_errors - before_errors),
                              unchanged_errors=sorted(before_errors & after_errors)), limitations=LIMITATIONS)
    if 'assessment_scope' in protocol:
        result['assessment'] = _assessment(targets, scores)
        result['assessment']['review'].update(
            review_observed=result['review']['review_observed'], attribution=result['review']['attribution'])
    if not targets:
        result['empty_scope'] = dict(policy=protocol['empty_reference_policy'], agreement_evaluable=False,
                                     sensitivity_evaluable=False, synthesis_validated=False)
        result['limitations'] = LIMITATIONS + ['The empty reference scope is a negative case only: zero targets establish neither sensitivity, numeric/semantic accuracy, nor synthesis validity.']
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.scientific-behavior-', dir=out_dir.parent))
    try:
        (stage / 'inputs').mkdir(); retained = []
        for i, entry in enumerate(inputs.entries):
            copy_name = 'inputs/' + str(i).zfill(3) + '.bin'
            (stage / copy_name).write_bytes(entry['data'])
            retained.append({k: v for k, v in entry.items() if k != 'data'} | dict(copy=copy_name))
        evaluator = Path(__file__).read_bytes(); (stage / 'evaluator.py').write_bytes(evaluator)
        _write(stage / 'pins.json', dict(schema_version=VERSION + 'pins@1', external_protocol_sha256=expected,
                                       protocol_base=str(inputs.base), inputs=retained, evaluator_sha256=_sha(evaluator)))
        _write(stage / 'results.json', result)
        if out_dir.exists() or out_dir.is_symlink():
            raise FileExistsError('Output appeared during evaluation')
        stage.rename(out_dir)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return result


def _write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + '\n', encoding='utf-8')


def evaluate(protocol_path, out_dir, *, protocol_sha256):
    """Verify externally pinned inputs and score into a new immutable-by-policy directory."""
    return _evaluate(protocol_path, out_dir, protocol_sha256)


def replay(archive, out_dir, *, protocol_sha256):
    """Recompute from archived inputs without reading any original source paths."""
    archive = _archive_path(archive); pins = load_json(_archive_path(archive, 'pins.json'))
    _keys(pins, {'schema_version', 'external_protocol_sha256', 'protocol_base', 'inputs', 'evaluator_sha256'})
    _version(pins, 'pins')
    entries = _unique(pins['inputs'], 'role')
    for entry in entries.values():
        _keys(entry, {'role', 'original_path', 'sha256', 'copy'})
        relative = Path(_text(entry['copy'], 'archive copy'))
        if relative.is_absolute() or '..' in relative.parts or len(relative.parts) != 2 or relative.parts[0] != 'inputs':
            _fail('Unsafe archive copy path')
        _archive_path(archive, relative)
    protocol = entries.get('protocol')
    if not protocol:
        _fail('Missing archived protocol')
    return _evaluate(_archive_path(archive, protocol['copy']), out_dir, protocol_sha256, entries, pins['protocol_base'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--protocol'); group.add_argument('--replay')
    parser.add_argument('--protocol-sha256', required=True, help='Externally retained trust anchor, never derive it from a supplied bundle')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    try:
        result = (replay if args.replay else evaluate)(args.replay or args.protocol, args.out, protocol_sha256=args.protocol_sha256)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, str(exc) + '\n')
    print(json.dumps(dict(output=str(Path(args.out).absolute()), reference_kind=result['reference']['kind'],
                          scientific_truth_certified=False), sort_keys=True))


if __name__ == '__main__':
    main()
