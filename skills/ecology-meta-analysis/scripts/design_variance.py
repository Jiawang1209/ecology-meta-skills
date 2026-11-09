"""Finite complete-block arm mean covariance and contrast Jacobians.

No arbitrary covariance input, incomplete-block reconstruction or repair is
provided. Source marginal summaries remain separate from the designed variance.
"""
import copy
import math
import statistics
import sys

from prepare import evidence, identifier, number, obj, require, text


def validate_adoption(adoption, pins):
    fields = ('role','basis','evidence','source_design','interpretation','assumptions','risks','known_invalid_replication')
    obj(adoption,'adoption',fields,fields)
    require(adoption['role'] in ('primary','sensitivity','exclude'),'invalid adoption role')
    for field in ('basis','source_design','interpretation'):
        text(adoption[field],'adoption.'+field)
    evidence(adoption['evidence'],pins,'adoption.evidence')
    for field in ('assumptions','risks'):
        require(isinstance(adoption[field],list),'adoption.'+field+' must be a list')
        for item in adoption[field]:text(item,'adoption.'+field)
    require(type(adoption['known_invalid_replication']) is bool,'known_invalid_replication must be boolean')


def design_matrix(spec, arm_values, contrasts, measure, kind, pins):
    """Return (V, audit) for exact selected cohort IDs in one study/time/depth.

    arm_values maps IDs to normalized mean/sd/n; contrasts is an ordered mapping
    of comparison IDs to {treatment: cohortID, control: cohortID}. Integration
    checks study/time/depth and blocked_groups labels against original records.
    """
    common = ('type','study_id','time','depth','arm_ids','rationale','evidence')
    require(isinstance(spec,dict),'sampling design must be an object')
    method = spec.get('type')
    require(method in ('assumed_block_correlation','matched_blocks'),'unsupported sampling design')
    extras = ('rho',) if method == 'assumed_block_correlation' else ('unit','blocks')
    obj(spec,'sampling design',common+extras,common+extras)
    identifier(spec['study_id'],'sampling design.study_id')
    for field in ('time','depth','rationale'):text(spec[field],'sampling design.'+field)
    evidence(spec['evidence'],pins,'sampling design.evidence')
    arms = spec['arm_ids']
    require(isinstance(arms,list) and len(arms)>=2,'sampling design requires at least two arms')
    for arm in arms:identifier(arm,'sampling design.arm_id')
    require(len(set(arms))==len(arms) and set(arms)==set(arm_values),'design arm_ids must exactly match selected arms')
    require(isinstance(contrasts,dict) and contrasts,'design contrasts must be nonempty')
    require(measure in ('MD','ROM') and kind in ('primary','sensitivity'),'invalid design measure/scenario kind')
    for arm in arms:
        values=arm_values[arm]
        number(values['mean'],'arm mean')
        number(values['sd'],'arm SD',minimum=0)
        number(values['n'],'arm biological n',minimum=2,integer=True)
    counts={arm_values[a]['n'] for a in arms}
    require(len(counts)==1,'complete matched blocks require the same biological n for all arms')
    count=next(iter(counts))
    audit={key:copy.deepcopy(spec[key]) for key in ('study_id','time','depth','rationale','evidence','arm_ids')}
    audit.update(method=method,means=[arm_values[a]['mean'] for a in arms],
                 arms={a:{key:arm_values[a][key] for key in ('mean','sd','n')} for a in arms})
    try:
        if method == 'assumed_block_correlation':
            require(kind=='sensitivity','assumed block correlation is sensitivity only')
            rho=number(spec['rho'],'rho')
            require(-1/(len(arms)-1)<rho<1,'rho outside strict complete-arm positive-definite bounds')
            variances=[arm_values[a]['sd']**2/count for a in arms]
            covariance=[[variances[i] if i==j else rho*math.sqrt(variances[i])*math.sqrt(variances[j])
                         for j in range(len(arms))] for i in range(len(arms))]
            audit['rho']=rho
        else:
            text(spec['unit'],'matched block unit')
            blocks=spec['blocks']
            require(isinstance(blocks,list) and len(blocks)>=2,'matched blocks require at least two blocks')
            require(count==len(blocks),'source biological n must equal the raw block count')
            ids=set();raw={a:[] for a in arms}
            for block in blocks:
                obj(block,'block',('id','values','evidence'),('id','values','evidence'))
                bid=identifier(block['id'],'block.id')
                require(bid not in ids,'duplicate block id');ids.add(bid)
                evidence(block['evidence'],pins,'block.evidence')
                require(isinstance(block['values'],dict) and set(block['values'])==set(arms),'block values must exactly match selected arms')
                for arm in arms:raw[arm].append(number(block['values'][arm],'block value'))
            for arm in arms:
                # Raw-derived statistics, not rounded author summaries, are the
                # input contract. Absolute tolerance is in the analysis unit.
                require(math.isclose(arm_values[arm]['mean'],statistics.mean(raw[arm]),rel_tol=0,abs_tol=1e-10),
                        'input mean does not match raw-derived block mean')
                require(math.isclose(arm_values[arm]['sd'],statistics.stdev(raw[arm]),rel_tol=0,abs_tol=1e-10),
                        'input SD does not match raw-derived block SD')
            centers = {a:statistics.mean(raw[a]) for a in arms}
            covariance=[[math.fsum((x-centers[a])*(y-centers[b]) for x,y in zip(raw[a],raw[b])) / (count-1) / count
                         for b in arms] for a in arms]
            audit.update(unit=spec['unit'],blocks=copy.deepcopy(blocks))
        # Subnormal arm variance loses relative precision before ROM's J can
        # amplify it. Refuse that representation; exact zero-variance arms are
        # still valid when the resulting effect covariance is positive.
        require(all(not (0 < covariance[i][i] < sys.float_info.min) for i in range(len(arms))),
                'subnormal arm mean variance is numerically unreliable; choose representable analysis units')
        jacobian=[]
        used=set()
        for cid,contrast in contrasts.items():
            identifier(cid,'design comparison_id')
            obj(contrast,'design contrast',('treatment','control'),('treatment','control'))
            t,c=contrast['treatment'],contrast['control']
            require(t in arms and c in arms and t!=c,'invalid design contrast arm IDs')
            used.update((t,c))
            if measure=='ROM':
                require(arm_values[t]['mean']>0 and arm_values[c]['mean']>0,'ROM requires positive means')
            jacobian.append([(1/arm_values[t]['mean'] if measure=='ROM' else 1) if a==t else
                             (-1/arm_values[c]['mean'] if measure=='ROM' else -1) if a==c else 0 for a in arms])
        require(used==set(arms),'design contains unused arms')
        matrix=[[math.fsum(jacobian[i][a]*covariance[a][b]*jacobian[j][b]
                           for a in range(len(arms)) for b in range(len(arms)))
                 for j in range(len(jacobian))] for i in range(len(jacobian))]
        # A signed crossproduct can leave a tiny positive residue for an exact
        # constant contrast. The final correlation-scaled PD check cannot see
        # that cancellation in a 1x1 V. Refuse diagonals below their forward
        # arithmetic resolution, relative to absolute terms in the same units;
        # this adds no jitter and leaves well-resolved S/J/V bytes unchanged.
        relative_floor = 64 * math.ulp(1.0) * len(arms)**2
        for i in range(len(jacobian)):
            term_scale = math.fsum(abs(jacobian[i][a]*covariance[a][b]*jacobian[i][b])
                                   for a in range(len(arms)) for b in range(len(arms)))
            resolution = relative_floor * term_scale
            require(math.isfinite(term_scale) and math.isfinite(resolution) and math.isfinite(matrix[i][i])
                    and matrix[i][i] > resolution,
                    'design-adjusted sampling variance is zero or numerically unresolved by cancellation; no automatic repair')
    except (OverflowError,ZeroDivisionError,statistics.StatisticsError) as exc:
        raise ValueError('block covariance calculation overflow or unresolved raw statistics') from exc
    require(all(math.isfinite(value) for row in covariance+matrix+jacobian for value in row),'nonfinite design covariance/Jacobian')
    audit.update(comparison_ids=list(contrasts),mean_covariance=covariance,jacobian=jacobian,effect_covariance=matrix)
    return matrix,audit
