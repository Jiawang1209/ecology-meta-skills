"""Question-scoped, source-evidenced analyst compatibility decisions.

Canonical descriptors are supplied explicitly by the analyst. This module checks
bindings and policy consistency; it does not discover scientific equivalence.
"""
import copy
from decimal import Decimal, localcontext

from . import raw_units as raw

io = raw.io
VERSION = 'analysis-compatibility@1'
DIMENSIONS = ('construct', 'material', 'mass_basis', 'denominator',
              'measurement_level', 'counting_unit', 'time', 'depth', 'design_scope')
CORE = frozenset(DIMENSIONS[:6])
MASS_SCALES = {'mg': Decimal('0.001'), 'g': Decimal('1'), 'kg': Decimal('1000')}
# Exact declared-category aliases, never substring/name classification. Other
# descriptors remain explicit attributed analyst mappings.
CATEGORIES = {
    'mass_basis': {'fresh': 'fresh', 'fresh mass': 'fresh', 'fresh_mass': 'fresh',
                   'dry': 'dry', 'dry mass': 'dry', 'dry_mass': 'dry'},
    'denominator': {'per plant': 'per_plant', 'per_plant': 'per_plant',
                    'per area': 'per_area', 'per_area': 'per_area'},
}
MISSING_DESCRIPTORS = frozenset(('unknown', 'unresolved', 'not reported', 'not_reported'))
INTERPRETATION = ('Compatibility labels and canonical source-descriptor mappings are attributed '
                  'analyst decisions for the stated question, not scientific truth certificates. '
                  'Physical evidence matching supports provenance, not semantic equivalence.')


def _native(recipe, oid):
    outcome = next((o for o in recipe['outcomes'] if o['outcome_id'] == oid), None)
    io.require(outcome is not None, 'Unknown compatibility outcome')
    components = {c['component_id']: c for c in recipe['table']['components']}
    return dict(outcome=copy.deepcopy(outcome),
                components=[copy.deepcopy(components[c]) for c in outcome['component_ids']],
                experiment=copy.deepcopy(recipe['experiment']),
                adoption={k: copy.deepcopy(recipe['adoption'][k]) for k in
                          ('counting_unit', 'measurement_level', 'source_design')})


def _evidence(field, rid, packages):
    # Imported lazily to keep the compatibility checks usable through the same
    # physical-evidence verifier without introducing another reader interface.
    from . import experiment_batch as batch
    raw._list(field['evidence'], 'compatibility evidence', 1, batch.MAX_REPORTS)
    io.require(all(type(e) is dict and e.get('report_id') == rid for e in field['evidence']),
               'Compatibility field requires evidence from its own report')
    batch._decision(dict(rationale=field['rationale'], evidence=field['evidence']), packages)


def assess(policy, packages, question):
    """Replay one inline policy against validated raw packages; return decisions."""
    io.text(question, 'compatibility question')
    raw._obj(policy, {'schema_version', 'decision', 'target', 'candidates'}, 'compatibility policy')
    io.require(policy['schema_version'] == VERSION, 'Unsupported compatibility version')
    actor = policy['decision']
    raw._obj(actor, {'actor_type', 'actor', 'date', 'version'}, 'compatibility attribution')
    io.require(actor['actor_type'] in ('AI', 'human'), 'Invalid compatibility actor type')
    for key in ('actor', 'date', 'version'): io.text(actor[key], 'compatibility '+key)
    target = policy['target']
    raw._obj(target, {'pool_id', 'unit', 'dimensions'}, 'compatibility target')
    raw._id(target['pool_id'], 'compatibility pool ID');io.text(target['unit'], 'target unit')
    io.require(target['unit'] not in MISSING_DESCRIPTORS, 'Required target unit must be known')
    raw._obj(target['dimensions'], set(DIMENSIONS), 'target dimensions')
    for key, scope in target['dimensions'].items():
        raw._obj(scope, {'required', 'value', 'rationale'}, 'target dimension')
        io.require(type(scope['required']) is bool, 'Target required must be boolean')
        io.text(scope['rationale'], 'question dimension rationale')
        io.require(key not in CORE or scope['required'], 'Core compatibility dimensions must be required')
        if scope['required']:
            io.text(scope['value'], 'required target descriptor')
            io.require(scope['value'] not in MISSING_DESCRIPTORS, 'Required target descriptor must be known')
        else: io.require(scope['value'] is None, 'Nonrequired dimension must have null target')
    raw._list(policy['candidates'], 'compatibility candidates', 1, 10000)
    candidates = [];seen = set()
    for candidate in policy['candidates']:
        raw._obj(candidate, {'report_id', 'outcome_id', 'fields', 'rationale'}, 'compatibility candidate')
        rid = candidate['report_id'];oid = candidate['outcome_id']
        io.require(type(rid) is str and rid in packages, 'Unknown compatibility report')
        raw._id(oid, 'compatibility outcome ID');io.text(candidate['rationale'], 'candidate rationale')
        io.require((rid, oid) not in seen, 'Duplicate compatibility candidate');seen.add((rid, oid))
        native = _native(packages[rid]['recipe'], oid)
        native['summaries'] = [copy.deepcopy(s) for s in packages[rid]['derived']['summaries'] if s['outcome_id'] == oid]
        bound = dict(construct=native['outcome']['label'], denominator=native['outcome']['normalization'],
                     measurement_level=native['adoption']['measurement_level'],
                     counting_unit=native['adoption']['counting_unit'],
                     time=native['experiment']['time'], depth=native['experiment']['depth'])
        raw._obj(candidate['fields'], set(DIMENSIONS), 'candidate dimensions')
        fields = {}
        for key in DIMENSIONS:
            field = candidate['fields'][key];scope = target['dimensions'][key]
            raw._obj(field, {'source_value', 'value', 'rationale', 'evidence'}, 'source descriptor mapping')
            io.text(field['rationale'], 'source mapping rationale')
            unknown = field['source_value'] is None
            if unknown:
                io.require(field['value'] is None and field['evidence'] == [],
                           'Unknown source descriptor cannot claim a canonical value or evidence')
            else:
                io.text(field['source_value'], 'source descriptor')
                if field['value'] is not None:io.text(field['value'], 'canonical descriptor')
                _evidence(field, rid, packages)
                if key in bound:
                    io.require(field['source_value'] == bound[key], 'Compatibility native metadata binding mismatch: '+key)
                else:
                    io.require(any(field['source_value'] in e['quote'] for e in field['evidence']),
                               'Source descriptor must appear in physical source evidence: '+key)
                category = CATEGORIES.get(key, {}).get(field['source_value'])
                io.require(category is None or field['value'] is None or field['value'] in MISSING_DESCRIPTORS or field['value'] == category,
                           'Explicit source category cannot be remapped to a contradictory descriptor: '+key)
            unresolved = unknown or field['source_value'] in MISSING_DESCRIPTORS or field['value'] is None or field['value'] in MISSING_DESCRIPTORS
            status = ('pending' if unresolved else 'compatible' if field['value'] == scope['value'] else 'incompatible') if scope['required'] else 'not_required'
            reason = ('Required source fact or canonical interpretation is unknown' if status == 'pending' else
                      'Canonical source descriptor differs from question target' if status == 'incompatible' else
                      'Explicit canonical mapping agrees with question target' if status == 'compatible' else
                      'Question explicitly permits variation: '+scope['rationale'])
            fields[key] = dict(status=status, reason=reason, source_mapping=copy.deepcopy(field), target=copy.deepcopy(scope))
        unit = native['outcome']['unit'];target_unit = target['unit']
        missing_unit = unit in MISSING_DESCRIPTORS
        factor = (None if missing_unit else Decimal('1') if unit == target_unit else
                  MASS_SCALES[unit]/MASS_SCALES[target_unit] if unit in MASS_SCALES and target_unit in MASS_SCALES else None)
        projection = dict(source_unit=unit, target_unit=target_unit,
                          factor=None if factor is None else format(factor, 'f'),
                          status='pending' if missing_unit else 'unsupported' if factor is None else 'supported',
                          reason='Native measurement unit is explicitly unknown; no identity or scale projection is established' if missing_unit else
                                 'Only identical known units or exact same-basis mg/g/kg scales are supported; scientific dimensions must pass independently')
        states = {f['status'] for f in fields.values()}
        status = ('incompatible' if 'incompatible' in states or factor is None and not missing_unit else
                  'pending' if missing_unit or 'pending' in states else 'compatible')
        candidates.append(dict(report_id=rid, outcome_id=oid, status=status,
                               rationale=candidate['rationale'], fields=fields,
                               native=native, projection=projection))
    return dict(schema_version=VERSION, question=question, decision=copy.deepcopy(actor),
                interpretation=INTERPRETATION, target=copy.deepcopy(target), candidates=candidates)


def project(data, candidate, target):
    """Thin positive-factor Mean/SD projection; n/native package stay untouched."""
    io.require(candidate['status'] == 'compatible', 'Compatibility decision does not permit selected candidate')
    factor = Decimal(candidate['projection']['factor'])
    io.require(factor.is_finite() and factor > 0, 'Invalid compatibility projection')
    label = raw._csv_text(target['dimensions']['construct']['value']);unit = raw._csv_text(target['unit'])
    summaries = {s['group_id']: s for s in candidate['native']['summaries']}
    for comparison in data['comparisons']:
        comparison.update(outcome=label, unit=unit)
        note = ('Explicit analyst compatibility pool '+target['pool_id']+'; native source outcome/unit retained in mapping.json; '
                'Mean and sample SD multiplied by exact positive factor '+str(factor)+'; biological n unchanged')
        comparison['transformations'].append(note)
        for role in ('treatment', 'control'):
            arm = comparison[role];arm['unit'] = unit
            for statistic in ('mean', 'error'):
                arm[statistic]['evidence'] = copy.deepcopy(arm[statistic]['evidence'])
                native_statistic = summaries[arm['cohort']['id']]['mean' if statistic == 'mean' else 'sample_sd']
                number = Decimal(native_statistic)
                with localcontext() as context:
                    context.prec = max(80, len(number.as_tuple().digits)+len(factor.as_tuple().digits)+10)
                    arm[statistic]['value'] = raw._float(str(number*factor))
                arm[statistic]['evidence']['quote'] += ' '+note+'.'
    data['question'].update(outcome=label, unit=unit)
    return data
