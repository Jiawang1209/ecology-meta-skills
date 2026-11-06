"""Source-bound risk questions and explicitly scoped alternatives, never inference."""
import argparse
import copy
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
import sys

from .review_support import (canonical, ex, extraction_input, fingerprint, load,
                             publish, require, text, write_json)
import evidence_audit as audit

STAT_FIELDS = ex.NUMERIC | {'central_statistic', 'central_statistic_type', 'error_type'}
TOKENS = (('mean', r'\bmeans?\b'), ('median', r'\bmedians?\b'),
          ('SD', r'\bSD\b|standard deviations?'), ('SE', r'\bSEM?\b|standard errors?'),
          ('CI', r'\bCI\b|confidence intervals?'))


def context(observation):
    return {**{k: observation[k] for k in ('study_id','comparison_id','group_id','timepoint_id')},
            'fields': {k: copy.deepcopy(v) for k, v in observation['fields'].items() if k not in STAT_FIELDS}}


def context_fingerprint(observation):
    return fingerprint(context(observation))


def numeric(field):
    return isinstance(field, dict) and field.get('status') == 'reported' and ex.finite_number(field.get('value'))


def known(field):
    return (isinstance(field, dict) and field.get('status') == 'reported'
            and field.get('value') is not None and str(field['value']).strip().casefold() != 'unknown')


def _finding(code, observation, field, severity, detail, evidence=None, **extra):
    original = observation['fields'].get(field)
    entries = copy.deepcopy(evidence if evidence is not None else (original or {}).get('evidence', []))
    return dict(question_id='Q-' + fingerprint([code, observation['observation_id'], field])[:24],
                code=code, severity=severity, observation_ids=[observation['observation_id']], field=field,
                context=context(observation), context_sha256=context_fingerprint(observation),
                original=copy.deepcopy(original), evidence=entries, detail=detail, **extra)


def _claim_key(value):
    # Decimal equality is exact; normalize() can round through the ambient context.
    return ('numeric',Decimal(str(value))) if ex.finite_number(value) else ('text',canonical(value))


def _claims(path, data, manifest):
    require(set(manifest) == {'claims_version','extraction_sha256','claims'}, 'Unknown claim manifest fields')
    require(manifest['claims_version'] == 'review-claims/1', 'Unsupported claims version')
    require(manifest['extraction_sha256'] == ex.digest(path), 'Claims refer to a stale extraction')
    require(isinstance(manifest['claims'], list), 'Claims must be a list')
    observations = {o['observation_id']: o for o in data['observations']}
    studies = {s['study_id']: s for s in data['studies']}
    sources = {s['source_id']: s for s in data['sources']}
    ids, grouped, checks, cache = set(), {}, [], {}
    for claim in manifest['claims']:
        require(isinstance(claim, dict) and set(claim) == {'claim_id','observation_id','field','value','context_sha256','evidence'}, 'Invalid explicit claim keys')
        cid = text(claim['claim_id'], 'claim_id')
        require(cid not in ids, 'Duplicate claim ID'); ids.add(cid)
        require(claim['observation_id'] in observations, 'Unknown claim observation')
        obs = observations[claim['observation_id']]
        require(claim['context_sha256'] == context_fingerprint(obs), 'Claim context mismatch; no aliases/conversions')
        require(claim['field'] in obs['fields'], 'Claim field absent from observation')
        value = claim['value']
        require((ex.finite_number(value) or isinstance(value,str) and bool(value.strip())) and not isinstance(value,bool), 'Claim value must be finite numeric or nonempty text')
        if claim['field'] in ex.NUMERIC | {'central_statistic'}:
            require(ex.finite_number(value), 'Numeric claim must be a finite number')
        require(isinstance(claim['evidence'], list) and bool(claim['evidence']), 'Claim requires source evidence')
        for ev in claim['evidence']:
            require(isinstance(ev,dict) and set(ev) <= {'source_id','quote','locator','page','ref'} and {'source_id','quote','locator'} <= set(ev), 'Invalid claim evidence')
            require(ev['source_id'] in studies[obs['study_id']]['source_ids'], 'Claim source not registered for study')
            text(ev['quote'],'claim quote'); text(ev['locator'],'claim locator')
            if 'page' in ev:
                require(type(ev['page']) is int and ev['page'] > 0, 'Claim page must be positive integer')
            source = sources[ev['source_id']]
            if ev['source_id'] not in cache:
                cache[ev['source_id']] = audit.read_source(path.parent / source['path'])
            reading = cache[ev['source_id']]
            page, _ = audit.claimed_page(ev)
            if reading['kind'] == 'docx':
                ref, _ = audit.claimed_docx_ref(ev)
                status, matches, locator, detail = audit.check_docx_quote(ev['quote'],ref,page,reading)
            elif 'ref' in ev:
                status, detail = 'unsupported_ref', 'Structural ref cannot certify this source'
            else:
                status, matches, detail = audit.check_quote(ev['quote'],page,reading)
            checks.append(dict(claim_id=cid, evidence=copy.deepcopy(ev), status=status, detail=detail,
                               semantic_scope='declared_not_certified'))
        grouped.setdefault((claim['observation_id'],claim['field']), []).append(copy.deepcopy(claim))
    findings = []
    for (oid, field), alternatives in grouped.items():
        original=observations[oid]['fields'][field]
        values={_claim_key(c['value']) for c in alternatives}
        if known(original): values.add(_claim_key(original['value']))
        if len(values) > 1:
            findings.append(_finding('declared_claim_difference', observations[oid], field, 'high',
                                     'Different alternative values under an explicitly declared identical scope; resolve against originals.',
                                     evidence=original.get('evidence',[]) + [ev for c in alternatives for ev in c['evidence']],
                                     alternatives=alternatives, semantic_scope='declared_not_certified'))
    return findings, checks


def check_extraction(extraction_path, claims_path=None, figures=()):
    path, data, warnings = extraction_input(extraction_path)
    findings, hints = [], []
    for obs in data['observations']:
        f = obs['fields']
        has_central = any(numeric(f.get(k)) for k in ('mean','median','central_statistic'))
        if not has_central and not any(f.get(k,{}).get('status') == 'conflicting' for k in ('mean','central_statistic')):
            findings.append(_finding('target_unavailable',obs,'mean','info','No reported numeric centre in this declared target; not an extraction success.'))
        if numeric(f.get('central_statistic')) and not known(f.get('central_statistic_type')):
            findings.append(_finding('central_identity',obs,'central_statistic_type','high',
                                     'Original centre preserved; mean/median identity is not established.',
                                     evidence=f['central_statistic']['evidence'] + f.get('central_statistic_type',{}).get('evidence',[])))
        if (numeric(f.get('mean')) and known(f.get('central_statistic_type'))
                and str(f['central_statistic_type']['value']).casefold() not in ('mean','arithmetic mean')):
            findings.append(_finding('inconsistent_identity',obs,'central_statistic_type','high',
                                     'Reported mean coexists with a different explicit central role; inspect scope before use.',
                                     evidence=f['mean']['evidence'] + f['central_statistic_type']['evidence']))
        if has_central and not known(f.get('unit')):
            findings.append(_finding('unit_identity',obs,'unit','high','Original unit/denominator remains unresolved.'))
        if has_central and not known(f.get('analysed_n')):
            findings.append(_finding('analysis_n',obs,'analysed_n','medium','Analysis n is unresolved; design, cores or technical repeats cannot supply it.'))
        if any(numeric(f.get(k)) for k in ('sd','se','error_value','ci_lower','ci_upper')) and not known(f.get('error_type')):
            findings.append(_finding('error_identity',obs,'error_type','high',
                                     'Check local dispersion identity separately; no SD/SE/CI conversion or inheritance.',
                                     evidence=[ev for k in ('sd','se','error_value','error_type','ci_lower','ci_upper','ci_level') for ev in f.get(k,{}).get('evidence',[])]))
        for key, field in f.items():
            if field['status'] == 'conflicting':
                findings.append(_finding('source_conflict',obs,key,'high',field['reason']))
            for ev in field['evidence']:
                tokens = [label for label, pattern in TOKENS if re.search(pattern,ev['quote'],re.I)]
                if tokens:
                    hints.append(dict(observation_id=obs['observation_id'],field=key,evidence=copy.deepcopy(ev),
                                      tokens=tokens,scope_status='not_established'))
    checks = []
    if claims_path is not None:
        extra, checks = _claims(path,data,load(claims_path)); findings.extend(extra)
    figure_summary = None
    if figures:
        import review_summary
        figure_summary = review_summary.build_summary(path,figures=figures)['figures']
        for i, fig in enumerate(figure_summary):
            if any(p['mean_estimate'] is None for p in fig['results']):
                findings.append(dict(question_id='Q-'+fingerprint(['figure',i,fig['input_receipt']['sha256']])[:24],
                                     code='figure_mean_unresolved',severity='high',observation_ids=[],field='figure_mean',
                                     original=None,context={},evidence=[],
                                     detail='Registered figure centre lacks a supported mean estimate; do not fill from bar height.',
                                     figure=fig))
    counts = Counter(f['code'] for f in findings)
    return dict(check_version='review-checks/1', extraction_sha256=ex.digest(path),
                claims_sha256=ex.digest(Path(claims_path)) if claims_path is not None else None,
                observation_count=len(data['observations']),findings=findings,
                counts=dict(sorted(counts.items())),definition_hints=hints,
                claim_quote_checks=checks,open_issues=copy.deepcopy([i for i in data['issues'] if i['status']=='open']),
                validation_warnings=warnings,figures=figure_summary,
                human_reviewed=False,analysis_ready=False,
                limits='Bounded checks over existing fields/evidence and explicitly declared alternatives. '
                       'Not an exhaustive PDF semantic reader, statistical-role proof, human authentication or scientific acceptance.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('extraction'); parser.add_argument('--claims')
    parser.add_argument('--figure',action='append',default=[]); parser.add_argument('--out',required=True)
    args = parser.parse_args()
    report = check_extraction(args.extraction,args.claims,args.figure)
    with publish(args.out) as stage:
        write_json(stage/'checks.json',report)
    print(canonical(dict(counts=report['counts'],analysis_ready=False)))


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(str(exc),file=sys.stderr); sys.exit(1)
