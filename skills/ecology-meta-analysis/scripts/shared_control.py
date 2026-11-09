"""Finite v2: same-time shared controls and explicit complete-block designs.

No repeated-time, overlapping-treatment or arbitrary covariance input.
The same cohort ID is an explicit source-backed declaration, not a discovered
identity; all registered statistics and scopes must agree as well.
"""
import math

from conversions import normalize_group
from design_variance import design_matrix, validate_adoption
from prepare import (DECISION_FIELDS, EFFECT_FIELDS, csv_bytes, evidence, group_values,
                     identifier, json_bytes, number, obj, require, source_mapping, text)


def _positive_definite(matrix):
    n = len(matrix)
    # Scale to a correlation matrix so the numerical test is unit invariant.
    scales = [math.sqrt(matrix[i][i]) for i in range(n)]
    correlation = [[matrix[i][j]/scales[i]/scales[j] for j in range(n)] for i in range(n)]
    pivot_floor = 64*math.ulp(1.0)*n
    lower = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            value = correlation[i][j] - sum(lower[i][k]*lower[j][k] for k in range(j))
            require(math.isfinite(value), 'nonfinite covariance decomposition')
            if i == j:
                require(value > pivot_floor, 'sampling covariance matrix is singular or numerically ill-conditioned; no automatic repair')
                lower[i][j] = math.sqrt(value)
            else:
                lower[i][j] = value/lower[j][j]


def _arm(group, target, pins, kind, label):
    require(isinstance(group, dict), label+' must be a group object')
    evidence(group.get('unit_evidence'), pins, label+'.unit_evidence')
    n = group.get('n', {})
    require(isinstance(n,dict),label+'.n must be a count object')
    n_used = n.get('biological_n') if n.get('status') == 'reported' else n.get('adopted_n')
    normalized, audit = normalize_group(group, target, n_used)
    values = group_values(normalized, pins, kind, label)
    return values, audit


def derive_v2(data):
    obj(data, 'v2 input', ('schema_version','question','sources','comparisons','scenarios'),
        ('schema_version','question','sources','comparisons','scenarios'))
    require(type(data['schema_version']) is int and data['schema_version'] == 2, 'unsupported v2 schema')
    question = obj(data['question'], 'question', ('text','outcome','unit','measure'), ('text','outcome','unit','measure'))
    for field in ('text','outcome','unit'):
        text(question[field], 'question.'+field)
    require(question['measure'] in ('ROM','MD'), 'measure must be ROM or MD')
    pins = source_mapping(data)
    require(isinstance(data['comparisons'],list) and data['comparisons'], 'comparisons must be nonempty')
    comparisons = {}
    for c in data['comparisons']:
        require(isinstance(c,dict), 'comparison must be an object')
        cid = identifier(c.get('id'), 'comparison.id')
        require(cid not in comparisons, 'duplicate comparison id')
        identifier(c.get('study_id'), 'comparison.study_id')
        text(c.get('design'), 'comparison.design')
        if 'exclude_reason' in c:
            text(c['exclude_reason'], 'comparison.exclude_reason')
        if 'adoption' in c:
            validate_adoption(c['adoption'],pins)
        comparisons[cid] = c
    require(isinstance(data['scenarios'],list) and data['scenarios'], 'scenarios must be nonempty')
    scenario_ids, effects, decisions, covariance, audits, cohort_registry = set(), [], [], [], [], {}
    primary_count = 0
    design_audits = []
    for scenario in data['scenarios']:
        obj(scenario, 'scenario', ('id','kind','comparison_ids','rationale','dependence','sampling_designs'), ('id','kind','comparison_ids','rationale'))
        sid = identifier(scenario['id'], 'scenario.id')
        require(sid not in scenario_ids, 'duplicate scenario id')
        scenario_ids.add(sid)
        require(scenario['kind'] in ('primary','sensitivity'), 'scenario.kind invalid')
        primary_count += scenario['kind'] == 'primary'
        text(scenario['rationale'], 'scenario.rationale')
        selected = scenario['comparison_ids']
        require(isinstance(selected,list) and selected and all(isinstance(x,str) for x in selected), 'comparison_ids must be nonempty strings')
        require(len(selected) == len(set(selected)) and all(cid in comparisons for cid in selected), 'duplicate or unknown selected comparison')
        dependency = scenario.get('dependence')
        if dependency is not None:
            obj(dependency,'dependence',('type','rationale','evidence'),('type','rationale','evidence'))
            require(dependency['type'] == 'shared_control', 'only explicit same-time shared_control supported')
            text(dependency['rationale'],'dependence.rationale')
            evidence(dependency['evidence'],pins,'dependence.evidence')
        sampling_designs = scenario.get('sampling_designs', [])
        require(isinstance(sampling_designs,list), 'sampling_designs must be a list')
        require('sampling_designs' not in scenario or bool(sampling_designs), 'sampling_designs cannot be empty')
        design_specs = {}
        for spec in sampling_designs:
            require(isinstance(spec,dict), 'sampling design must be an object')
            study = identifier(spec.get('study_id'),'sampling design.study_id')
            require(study not in design_specs,'duplicate sampling design study')
            design_specs[study] = spec
        rows, by_study = [], {}
        for cid in selected:
            c = comparisons[cid]
            require('exclude_reason' not in c, 'excluded comparison cannot be selected')
            obj(c,'comparison '+cid,
                ('id','study_id','design','outcome','unit','unit_evidence','treatment','control','human_reviewed',
                 'time','depth','assumptions','risks','transformations','source_class','selection_reason','adoption'),
                ('id','study_id','design','outcome','unit','unit_evidence','treatment','control'))
            adoption = c.get('adoption')
            if adoption is not None:
                require(adoption['role'] != 'exclude', 'excluded adoption cannot be selected')
                require(not adoption['known_invalid_replication'], 'known invalid replication cannot enter effect-variance analysis')
                require(scenario['kind'] != 'primary' or adoption['role'] == 'primary', 'sensitivity adoption cannot be upgraded to primary')
            if c['study_id'] in design_specs:
                require(c['design'] == 'blocked_groups', 'sampling designs require explicit blocked_groups comparison design')
            else:
                require(c['design'] == 'independent_groups', 'blocked groups require a matching sampling_design record')
            require(c['outcome'] == question['outcome'] and c['unit'] == question['unit'], 'mixed outcomes or analysis units')
            if 'human_reviewed' in c:
                require(type(c['human_reviewed']) is bool, 'human_reviewed must be boolean')
            evidence(c['unit_evidence'],pins,cid+'.unit_evidence')
            t, ta = _arm(c['treatment'],question['unit'],pins,scenario['kind'],cid+'.treatment')
            control, ca = _arm(c['control'],question['unit'],pins,scenario['kind'],cid+'.control')
            tids = [identifier(c[a]['cohort']['id'], cid+'.'+a+'.cohort.id') for a in ('treatment','control')]
            require(tids[0] != tids[1], 'treatment/control cannot be same cohort')
            for arm, audit in [('treatment',ta),('control',ca)]:
                cohort = c[arm]['cohort']['id']
                signature = json_bytes({k:c[arm].get(k) for k in ('mean','error','n','unit','normalization')})
                context = (c['study_id'],c.get('time'),c.get('depth'),signature)
                require(cohort not in cohort_registry or cohort_registry[cohort] == context,
                        'cohort reused across different study/time/depth/statistic contexts')
                cohort_registry[cohort] = context
                audits.append(dict(scenario_id=sid,comparison_id=cid,arm=arm,cohort_id=cohort,normalization=audit))
            mt, mc, st, sc, nt, nc = t['mean'],control['mean'],t['sd'],control['sd'],t['n'],control['n']
            try:
                if question['measure'] == 'ROM':
                    require(mt > 0 and mc > 0, 'ROM requires positive means')
                    yi = math.log(mt)-math.log(mc)
                    vi = (st/mt)**2/nt+(sc/mc)**2/nc
                    shared = (sc/mc)**2/nc
                else:
                    yi, vi, shared = mt-mc, st**2/nt+sc**2/nc, sc**2/nc
            except (OverflowError,ZeroDivisionError) as exc:
                raise ValueError('effect calculation overflow/underflow') from exc
            require(all(math.isfinite(x) for x in (yi,vi,shared)) and vi > 0, 'invalid effect/variance')
            row = dict(scenario_id=sid,scenario_kind=scenario['kind'],comparison_id=cid,study_id=c['study_id'],
                       measure=question['measure'],outcome=question['outcome'],unit=question['unit'],yi=yi,vi=vi,
                       treatment_cohort_id=tids[0],control_cohort_id=tids[1])
            for prefix, values in [('treatment',t),('control',control)]:
                row.update({prefix+'_'+k:v for k,v in values.items()})
            rows.append((row,shared,c))
            by_study.setdefault(c['study_id'],[]).append((row,shared,c))
        for study, group in by_study.items():
            if len(group) < 2:
                continue
            require(dependency is not None, 'multiple effects per study require explicit shared-control declaration')
            c0 = group[0][2]
            text(c0.get('time'),'shared-control time');text(c0.get('depth'),'shared-control depth')
            controls = {row['control_cohort_id'] for row,_,_ in group}
            treatments = [row['treatment_cohort_id'] for row,_,_ in group]
            require(len(controls) == 1 and len(treatments) == len(set(treatments)) and not set(treatments)&controls,
                    'only distinct independent treatments with one identical common control supported')
            require(all(c.get('time') == c0['time'] and c.get('depth') == c0['depth'] for _,_,c in group),
                    'shared controls require identical sampling time and depth')
        require(set(design_specs) <= set(by_study), 'sampling design references an unselected study')
        designed = {}
        for study,spec in design_specs.items():
            group = by_study[study]
            require(all(c.get('time') == spec.get('time') and c.get('depth') == spec.get('depth') for _,_,c in group),
                    'sampling design time/depth must match every selected comparison')
            if spec.get('type') == 'matched_blocks':
                require(spec.get('unit') == question['unit'], 'raw block unit must equal analysis unit')
            arm_values,contrasts = {},{}
            for row,_,_ in group:
                for role in ('treatment','control'):
                    if spec.get('type') == 'matched_blocks':
                        require(row[role+'_n_status'] == 'reported', 'verified matched blocks require reported biological n, not assumed counts')
                    arm = row[role+'_cohort_id']
                    arm_values[arm] = {key:row[role+'_'+key] for key in ('mean','sd','n')}
                contrasts[row['comparison_id']] = dict(treatment=row['treatment_cohort_id'],control=row['control_cohort_id'])
            block_matrix,audit = design_matrix(spec,arm_values,contrasts,question['measure'],scenario['kind'],pins)
            audit['scenario_id'] = sid
            design_audits.append(audit)
            for i,(row,_,_) in enumerate(group):
                row['vi'] = block_matrix[i][i]
                require(math.isfinite(row['vi']) and row['vi'] > 0, 'invalid design-adjusted sampling variance')
                for j,(other,_,_) in enumerate(group):
                    designed[row['comparison_id'],other['comparison_id']] = block_matrix[i][j]
        n = len(rows)
        matrix = [[0.0]*n for _ in range(n)]
        for i,(row,shared,_) in enumerate(rows):
            effects.append(row)
            for j,(other,other_shared,_) in enumerate(rows):
                if (row['comparison_id'],other['comparison_id']) in designed:
                    value,basis = designed[row['comparison_id'],other['comparison_id']], 'explicit sampling design mean covariance and Jacobian'
                elif i == j:
                    value,basis = row['vi'],'diagonal sampling variance'
                elif row['study_id'] == other['study_id']:
                    require(shared == other_shared, 'common control uncertainty differs')
                    value,basis = shared,'same-time identical control cohort'
                else:
                    value,basis = 0.0,'declared independent studies'
                matrix[i][j] = value
                covariance.append(dict(scenario_id=sid,row_id=row['comparison_id'],col_id=other['comparison_id'],covariance=value,basis=basis))
        _positive_definite(matrix)
        for cid,c in comparisons.items():
            chosen = cid in selected
            decisions.append(dict(scenario_id=sid,comparison_id=cid,study_id=c['study_id'],status='selected' if chosen else 'excluded',
                reason=scenario['rationale'] if chosen else c.get('exclude_reason','Not selected by this scenario: '+scenario['rationale'])))
    require(primary_count <= 1, 'at most one primary scenario')
    analysis = dict(schema_version=2,question=question,scenarios=data['scenarios'],input_file='input.json',effects_file='effects.csv',
        decisions_file='decisions.csv',sources=pins,variance_method='LS',supported_design='independent_arms_with_explicit_shared_control',
        covariance_file='covariance.csv',conversions_file='conversions.json',
        source_identity='Source semantics, experimental identity and dependence are evidenced analyst declarations; pins prove internal consistency only.')
    if design_audits:
        analysis['design_audit_file'] = 'design-audit.json'
        analysis['supported_design'] = 'independent_arms_with_explicit_shared_control_and_block_design_covariance'
    outputs = {'effects.csv':csv_bytes(EFFECT_FIELDS+['treatment_cohort_id','control_cohort_id'],effects),
            'decisions.csv':csv_bytes(DECISION_FIELDS,decisions),'analysis.json':json_bytes(analysis),
            'covariance.csv':csv_bytes(['scenario_id','row_id','col_id','covariance','basis'],covariance),
            'conversions.json':json_bytes(dict(schema_version=1,records=audits))}
    if design_audits:
        outputs['design-audit.json'] = json_bytes(dict(schema_version=1,records=design_audits))
    return outputs,pins
