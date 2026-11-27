"""Replayable scientific qualification around unchanged prepared-v2/R engines.

Facts are attributed source readings, not verified scientific truths. Physical
checks establish quotation/locator agreement only. No design is inferred from
words, row order, agreement between agents, or an analysis_ready flag.
"""
import argparse
import copy
from itertools import combinations
from pathlib import Path
import shutil
import subprocess
import sys

from . import run_contract as rc
from . import review_support as io

VERSION = 'scientific-readiness-decisions/1'
PACKAGE = 'scientific-readiness-package/1'
FACTS = ('outcome_definition', 'statistic_identity', 'measurement_unit', 'denominator',
         'biological_unit', 'biological_count', 'same_cohort', 'source_design', 'author_analysed_n')
LIMITS = ['not_scientific_truth', 'source_meaning_and_compatibility_are_attributed',
          'physical_quote_match_does_not_prove_semantic_support',
          'self_attested_evidence_is_not_physically_matched',
          'hashes_do_not_authenticate_against_coordinated_repinning',
          'unrecorded_background_is_not_established_compatible']
MISSING = {'unknown', 'not_reported', 'not reported', 'unreported', 'missing', 'unclear', 'na', 'n/a', 'none', '?'}
_require, _shape, _text = rc._require, rc._shape, rc._text


def _descriptor(value, name):
    _text(value, name)
    _require(value.strip().casefold() not in MISSING, name + ' must be a known descriptor, not a missing token')


def _physical(ev, paths, cache):
    """Verify exact native locations with current bounded readers; never meaning."""
    loc = ev['locator']; _require(isinstance(loc, dict), 'physical evidence needs a structured native locator')
    path = paths[ev['source_id']]
    if loc.get('kind') == 'text_lines':
        _shape(loc, ('kind', 'first_line', 'last_line'))
        _require(path.suffix.lower() in ('.txt', '.csv', '.tsv'), 'text_lines requires a native UTF-8 text source')
        for key in ('first_line', 'last_line'):
            _require(type(loc[key]) is int and loc[key] > 0, 'invalid physical line')
        _require(0 <= loc['last_line'] - loc['first_line'] < 40, 'invalid physical span')
        _require(path.stat().st_size <= 32 * 1024 * 1024, 'text source too large')
        if path not in cache: cache[path] = path.read_text(encoding='utf-8').splitlines()
        lines = cache[path]
        _require(loc['last_line'] <= len(lines), 'physical line out of range')
        from evidence_audit import normalize
        _require(normalize(ev['quote']) in normalize('\n'.join(lines[loc['first_line']-1:loc['last_line']])),
                 'quote does not match physical source')
    else:
        # Reuse native DOCX paragraph/PDF line checks, including reader limits.
        from . import raw_units
        sid = ev['source_id']
        if path not in cache:
            cache[path] = raw_units._read(dict(path=str(path), sha256=rc._hash(path.read_bytes())), path.parent)
        raw = {k: ev[k] for k in ('source_id', 'locator', 'quote')}
        _require(raw_units._evidence(raw, paths, {sid: cache[path]}), 'locator is not physically verifiable')


def _evidence(ev, paths, cache):
    _shape(ev, ('source_id', 'locator', 'quote', 'verification'))
    _require(isinstance(ev['source_id'], str) and ev['source_id'] in paths, 'unknown evidence source')
    _text(ev['quote'], 'source quote')
    _require(ev['verification'] in ('physical', 'self_attested'), 'invalid evidence verification')
    if ev['verification'] == 'physical': _physical(ev, paths, cache)
    else: _text(ev['locator'], 'self-attested location')


def _fact(name, fact, paths, cache):
    _shape(fact, ('status', 'value', 'evidence'))
    _require(fact['status'] in ('known', 'unknown'), 'invalid fact status')
    _require(isinstance(fact['evidence'], list) and len(fact['evidence']) <= 100, 'invalid fact evidence')
    for ev in fact['evidence']: _evidence(ev, paths, cache)
    if fact['status'] == 'unknown':
        _require(fact['value'] is None, 'unknown fact must retain null value')
        return
    _require(fact['evidence'], 'known fact requires source evidence')
    value = fact['value']
    if name == 'outcome_definition':
        _shape(value, ('native_label', 'construct', 'material', 'basis'))
        for key in value: _descriptor(value[key], name + '.' + key)
    elif name == 'statistic_identity':
        _shape(value, ('centre', 'error_types', 'level'))
        _require(value['centre'] in ('mean', 'median') and value['level'] in ('biological_unit', 'technical_measurement', 'author_model'), 'invalid statistic identity')
        _shape(value['error_types'], ('control', 'treatment'))
        _require(all(x in ('SD', 'SE', 'CI', 'unknown') for x in value['error_types'].values()), 'invalid source error types')
    elif name == 'biological_unit':
        _shape(value, ('kind', 'description'))
        _require(value['kind'] in ('biological', 'technical'), 'invalid biological unit kind')
        _descriptor(value['description'], 'biological unit description')
    elif name in ('same_cohort', 'biological_count'):
        _shape(value, ('control', 'treatment'))
        for x in value.values():
            if name == 'same_cohort': _descriptor(x, 'cohort identity')
            else: _require(type(x) is int and x >= 2, 'invalid biological count')
    elif name == 'source_design':
        _require(value in ('independent_groups', 'blocked_groups', 'clustered', 'repeated_measures'), 'invalid explicit source design family')
    elif name == 'author_analysed_n':
        _require(type(value) is int and value >= 1, 'invalid author analysed n')
    else: _descriptor(value, name)


def _scope(comparison):
    return dict(outcome=comparison['outcome'], time=comparison.get('time'), depth=comparison.get('depth'),
                background=comparison.get('background'), cohorts={arm: comparison[arm]['cohort']['id'] for arm in ('control', 'treatment')})


def _decisions(data, decisions, paths):
    _shape(decisions, ('schema_version', 'actor', 'comparisons', 'requests', 'study_independence'))
    _require(decisions['schema_version'] == VERSION, 'unsupported readiness decisions')
    _shape(decisions['actor'], ('id', 'kind'))
    _text(decisions['actor']['id'], 'actor identity')
    _require(decisions['actor']['kind'] in ('ai', 'human'), 'invalid actor kind')
    comparisons = rc._indexed(data['comparisons'])
    rows = rc._indexed(decisions['comparisons'], 'comparison_id')
    selected = {cid for s in data['scenarios'] for cid in s['comparison_ids']}
    _require(selected <= rows.keys() <= comparisons.keys(), 'every selected comparison requires exactly one decision')
    cache = {}
    for cid, row in rows.items():
        c = comparisons[cid]
        _require('exclude_reason' not in c, 'excluded prepared comparison cannot be adopted')
        _shape(row, ('comparison_id', 'source_facts', 'interpretation'))
        _shape(row['source_facts'], FACTS)
        for key, fact in row['source_facts'].items(): _fact(key, fact, paths, cache)
        a = row['interpretation']
        _shape(a, ('compatibility', 'selection', 'requested_role', 'rationale', 'assumptions', 'risks'))
        _require(a['compatibility'] in ('compatible', 'incompatible', 'unknown'), 'invalid compatibility interpretation')
        _require(a['requested_role'] in ('primary', 'sensitivity', 'descriptive', 'exclude'), 'invalid requested role')
        _shape(a['selection'], ('scope', 'rationale'))
        _require(a['selection']['scope'] == _scope(c), 'selection scope must bind actual prepared comparison identities/time/depth/background')
        _text(a['selection']['rationale'], 'selection rationale'); _text(a['rationale'], 'interpretation rationale')
        for key in ('assumptions', 'risks'):
            _require(isinstance(a[key], list) and len(a[key]) <= 100, 'invalid interpretation list')
            for x in a[key]: _text(x, key)
        if any(ev['verification'] == 'self_attested' for f in row['source_facts'].values() for ev in f['evidence']):
            _require(a['assumptions'], 'self-attested facts require disclosed interpretation assumptions')
    requests = rc._indexed(decisions['requests'], 'scenario_id')
    scenarios = rc._indexed(data['scenarios'])
    _require(requests.keys() == scenarios.keys(), 'exactly all prepared scenarios must be requested')
    for sid, request in requests.items():
        _shape(request, ('scenario_id', 'purpose', 'inference'))
        _require(request['purpose'] in (scenarios[sid]['kind'], 'descriptive'), 'request cannot change prepared scenario kind')
        _require(request['inference'] in ('estimation', 'pooled'), 'invalid requested inference')
        _require(request['purpose'] != 'descriptive' or request['inference'] == 'estimation', 'descriptive request cannot claim pooled inference')
    _require(isinstance(decisions['study_independence'], list), 'study_independence must be a list')
    selected_pairs = {tuple(sorted(pair)) for scenario in data['scenarios']
                      for pair in combinations(sorted({comparisons[c]['study_id'] for c in scenario['comparison_ids']}), 2)}
    independence = {}
    for pair in decisions['study_independence']:
        _shape(pair, ('study_ids', 'status', 'rationale', 'evidence'))
        ids = pair['study_ids']
        _require(isinstance(ids, list) and len(ids) == 2 and all(isinstance(x, str) for x in ids) and ids[0] != ids[1], 'invalid pairwise study IDs')
        key = tuple(sorted(ids))
        _require(key in selected_pairs and key not in independence, 'unselected or duplicate pairwise study decision')
        _require(pair['status'] in ('supported_independent', 'unknown', 'same_experiment'), 'invalid pairwise independence status')
        _text(pair['rationale'], 'pairwise independence rationale')
        _require(isinstance(pair['evidence'], list) and len(pair['evidence']) <= 100, 'invalid independence evidence')
        _require(pair['status'] == 'unknown' or pair['evidence'], 'supported independence/same experiment requires source evidence')
        for ev in pair['evidence']: _evidence(ev, paths, cache)
        independence[key] = pair
    return comparisons, rows, requests, independence


def _stage(reasons, unknown=False):
    return dict(status=('unknown' if unknown or all(x.startswith('unknown_') for x in reasons) else 'blocked') if reasons else 'ready', reasons=reasons)


def _report(prepared, decisions):
    data = rc._prepared(prepared)
    _require(type(data['schema_version']) is int and data['schema_version'] == 2, 'scientific qualification requires prepared v2')
    pins = rc._load(Path(prepared) / 'manifest.json')['sources']
    paths = {sid: Path(prepared) / pin['path'] for sid, pin in pins.items()}
    # Already byte-rederived by the unchanged prepared validator: retain its
    # actual per-scenario/arm conversions rather than optional analyst notes.
    conversions = rc._load(Path(prepared) / 'conversions.json')['records']
    comparisons, rows, requests, independence = _decisions(data, decisions, paths)
    records = []
    for cid, row in rows.items():
        c = comparisons[cid]; facts = row['source_facts']; a = row['interpretation']
        value = lambda key: facts[key]['value']
        definition = []
        for key in ('outcome_definition', 'statistic_identity', 'measurement_unit', 'denominator'):
            if facts[key]['status'] == 'unknown': definition.append('unknown_' + key)
        if value('outcome_definition') and value('outcome_definition')['native_label'] != c['outcome']: definition.append('outcome_identity_mismatch')
        if value('measurement_unit') is not None and value('measurement_unit') != c['unit']: definition.append('measurement_unit_mismatch')
        expected_stat = dict(centre='mean', error_types={arm: c[arm]['error']['type'] for arm in ('control', 'treatment')}, level='biological_unit')
        if value('statistic_identity') is not None and value('statistic_identity') != expected_stat: definition.append('statistic_identity_or_level_mismatch')
        biology = []
        for key in ('biological_unit', 'biological_count', 'same_cohort'):
            if facts[key]['status'] == 'unknown': biology.append('unknown_' + key)
        if value('biological_unit') and value('biological_unit')['kind'] == 'technical': biology.append('known_invalid_technical_replication')
        if c.get('adoption', {}).get('known_invalid_replication'): biology.append('prepared_known_invalid_replication')
        counts = {arm: c[arm]['n']['biological_n'] or c[arm]['n']['adopted_n'] for arm in ('control', 'treatment')}
        if value('biological_count') is not None and value('biological_count') != counts: biology.append('biological_count_mismatch')
        if value('same_cohort') is not None and value('same_cohort') != _scope(c)['cohorts']: biology.append('cohort_mismatch')
        selection = []
        if a['compatibility'] != 'compatible': selection.append('compatibility_' + a['compatibility'])
        if a['requested_role'] in ('exclude', 'descriptive'): selection.append('adoption_role_' + a['requested_role'])
        records.append(dict(comparison_id=cid, source_facts=copy.deepcopy(facts), interpretation=copy.deepcopy(a),
            evidence_verification=sorted({ev['verification'] for f in facts.values() for ev in f['evidence']}),
            binding_context=dict(analysis_unit=c['unit'],native_units={arm:c[arm]['unit'] for arm in ('control','treatment')},
                prepared_transformations=[copy.deepcopy(r) for r in conversions if r['comparison_id'] == cid],
                input_transformation_notes=copy.deepcopy(c.get('transformations',[])),
                unit_binding_origin='prepared_input_not_reconstructed_physical_source',n_records={arm:copy.deepcopy(c[arm]['n']) for arm in ('control','treatment')},
                background_status='not_recorded' if c.get('background') is None else 'recorded'),
            actual_sampling_method=None, stages=dict(raw_statistics=_stage([]), source_definition=_stage(definition),
                biological_unit=_stage(biology), scientific_selection=_stage(selection))))
    by_id = {r['comparison_id']: r for r in records}
    request_results = []
    for scenario in data['scenarios']:
        sid = scenario['id']; request = requests[sid]; members = [by_id[c] for c in scenario['comparison_ids']]
        reasons = []; design_results = []
        for record in members:
            c = comparisons[record['comparison_id']]; f = record['source_facts']; a = record['interpretation']
            designs = [d for d in scenario.get('sampling_designs', []) if d['study_id'] == c['study_id']]
            method = designs[0]['type'] if designs else 'independent_groups'
            record.setdefault('scenario_designs', {})[sid] = method
            problem = []
            family = f['source_design']['value']
            if family is None: problem.append('unknown_source_design')
            elif family in ('clustered', 'repeated_measures'): problem.append('unsupported_source_design_' + family)
            elif family == 'blocked_groups' and method not in ('matched_blocks', 'assumed_block_correlation'): problem.append('blocked_source_with_independent_V')
            elif family == 'independent_groups' and method != 'independent_groups': problem.append('source_design_variance_mismatch')
            if method == 'assumed_block_correlation' and (scenario['kind'] != 'sensitivity' or request['purpose'] == 'primary'): problem.append('assumed_rho_sensitivity_only')
            conditional = any(c[arm]['n']['status'] == 'conditional' for arm in ('control', 'treatment'))
            if conditional and request['purpose'] == 'primary': problem.append('conditional_n_sensitivity_only')
            if request['purpose'] == 'primary' and a['requested_role'] != 'primary': problem.append('comparison_not_adopted_primary')
            stage = _stage(problem, family is None)
            # Per-scenario design stages retain differing methods across scenarios.
            design_results.append(dict(comparison_id=c['id'], actual_sampling_method=method, stage=stage))
            for name, s in dict(record['stages'], design_variance=stage).items():
                if s['status'] != 'ready':
                    for reason in s['reasons']:
                        assumed_n = reason == 'unknown_biological_count' and conditional and request['purpose'] == 'sensitivity' and bool(a['assumptions'])
                        if not assumed_n: reasons.append(c['id'] + ':' + name + ':' + reason)
        signatures = []
        for r in members:
            f = r['source_facts']; definition = f['outcome_definition']['value']
            if definition:
                signatures.append((definition['construct'], definition['material'], definition['basis'], f['denominator']['value'], f['measurement_unit']['value']))
        if len({rc._bytes(x) for x in signatures}) > 1: reasons.append('incompatible_outcome_material_basis_denominator_or_unit')
        study_ids = sorted({comparisons[c]['study_id'] for c in scenario['comparison_ids']})
        pair_checks = []
        for pair in combinations(study_ids, 2):
            decision = independence.get(tuple(pair))
            status = decision['status'] if decision else 'unknown'
            pair_checks.append(dict(study_ids=list(pair), status=status, decision=copy.deepcopy(decision)))
            if status != 'supported_independent': reasons.append('study_independence_' + status + ':' + ','.join(pair))
        independent = all(x['status'] == 'supported_independent' for x in pair_checks)
        k = len(study_ids) if independent else None
        if request['inference'] == 'pooled' and (k is None or k < 2): reasons.append('pooled_inference_requires_two_supported_independent_studies')
        ready = not reasons or request['purpose'] == 'descriptive'
        # The unchanged R backend fits pooled models whenever k >= 2. An
        # estimation-only request must never silently request that inference.
        inference_run = independent and (request['inference'] == 'pooled' or len(study_ids) < 2)
        request_results.append(dict(**request, comparison_ids=list(scenario['comparison_ids']), independent_studies=k, declared_study_ids=study_ids, study_independence=pair_checks,
            ready=ready, run_allowed=ready and request['purpose'] != 'descriptive' and inference_run,
            descriptive_available=True, reasons=reasons, design_checks=design_results,
            execution_limits=[] if inference_run else (['unsupported_cross_study_independence'] if not independent else ['unchanged_R_backend_would_fit_unrequested_pooled_models'])))
    for record in records:
        methods = set(record.get('scenario_designs', {}).values())
        record['actual_sampling_method'] = next(iter(methods)) if len(methods) == 1 else ('scenario_specific' if methods else None)
        checks = [x['stage'] for request in request_results for x in request['design_checks'] if x['comparison_id'] == record['comparison_id']]
        record['stages']['design_variance'] = (_stage(sorted({reason for check in checks for reason in check['reasons']}))
            if checks else _stage(['not_selected_in_any_scenario'], unknown=True))
    return dict(schema_version='scientific-readiness-report/1', actor=copy.deepcopy(decisions['actor']),
                limits=LIMITS, comparisons=records, requests=request_results)


def _readable(report):
    lines = ['# Scientific readiness', '', 'Attributed decisions; quotation checks do not certify scientific meaning.', '',
             'Actor: ' + report['actor']['id'] + ' (' + report['actor']['kind'] + ')', '',
             '| Scenario | Purpose | Inference | Ready | R allowed |', '| --- | --- | --- | --- | --- |']
    for r in report['requests']:
        lines.append('| ' + ' | '.join(str(r[x]) for x in ('scenario_id', 'purpose', 'inference', 'ready', 'run_allowed')) + ' |')
        lines.extend('- ' + reason for reason in r['reasons'] + r['execution_limits'])
    lines.extend(['', '## Comparison stages', ''])
    for r in report['comparisons']:
        lines.append('- ' + r['comparison_id'] + ': ' + '; '.join(k + '=' + s['status'] for k, s in r['stages'].items()))
        unknown = sorted(k for k, f in r['source_facts'].items() if f['status'] == 'unknown')
        lines.append('  Unknown source facts: ' + ', '.join(unknown))
        lines.append('  Evidence verification: ' + ', '.join(r['evidence_verification']))
    lines.extend(['', '## Limits', ''] + ['- ' + x for x in report['limits']])
    return ('\n'.join(lines) + '\n').encode('utf-8')


def assess(prepared, decisions, out):
    """Close an existing validated prepared-v2 package and explicit decisions."""
    prepared = Path(prepared); decisions = rc._load(decisions)
    report = _report(prepared, decisions)
    with io.publish(out) as stage:
        shutil.copytree(prepared, stage / 'prepared')
        (stage / 'decisions.json').write_bytes(rc._bytes(decisions))
        (stage / 'report.json').write_bytes(rc._bytes(report))
        (stage / 'readiness.md').write_bytes(_readable(report))
        (stage / 'manifest.json').write_bytes(rc._bytes(dict(schema_version=PACKAGE, files=rc._files(stage))))
        validate(stage / 'manifest.json')
    return Path(out) / 'manifest.json'


def validate(manifest):
    """Rehash closed inputs, revalidate engine computations and replay stages."""
    manifest = Path(manifest)
    _require(manifest.name == 'manifest.json' and not manifest.is_symlink(), 'expected qualification manifest.json')
    base = manifest.parent; value = rc._load(manifest)
    _require({p.name for p in base.iterdir()} == {'manifest.json', 'prepared', 'decisions.json', 'report.json', 'readiness.md'}, 'unexpected qualification root inventory')
    _require(value == dict(schema_version=PACKAGE, files=rc._files(base)), 'qualification hash/inventory mismatch')
    expected = {'prepared', 'prepared/sources'}
    _require(all(p.relative_to(base).as_posix() in expected for p in base.rglob('*') if p.is_dir()), 'unexpected qualification directory')
    report = _report(base / 'prepared', rc._load(base / 'decisions.json'))
    _require((base / 'report.json').read_bytes() == rc._bytes(report), 'recomputed qualification report mismatch')
    _require((base / 'readiness.md').read_bytes() == _readable(report), 'recomputed qualification checklist mismatch')
    return report


def run(manifest, out, *, library, rscript):
    """Validate qualifications, then invoke the unchanged all-scenario R CLI."""
    report = validate(manifest)
    _require(report['requests'] and all(r['run_allowed'] for r in report['requests']), 'requested scenario qualification does not permit R execution')
    out = Path(out); library = Path(library)
    _require(not out.exists() and not out.is_symlink(), 'output already exists')
    _require(out.parent.is_dir(), 'output parent missing')
    _require(library.is_dir(), 'explicit project R library missing')
    _text(str(rscript), 'Rscript path')
    script = Path(__file__).resolve().parents[1] / 'skills/ecology-meta-analysis/scripts/analyze.R'
    return subprocess.run([str(rscript), '--vanilla', str(script), str(Path(manifest).resolve().parent / 'prepared'),
                           str(out.resolve()), '--library', str(library.resolve()), '--python', sys.executable], check=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    a = commands.add_parser('assess'); a.add_argument('prepared'); a.add_argument('decisions'); a.add_argument('--out', required=True)
    v = commands.add_parser('validate'); v.add_argument('manifest')
    r = commands.add_parser('run'); r.add_argument('manifest'); r.add_argument('--out', required=True); r.add_argument('--library', required=True); r.add_argument('--rscript', required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'assess': print(assess(args.prepared, args.decisions, args.out))
        elif args.command == 'validate': print(rc._bytes(validate(args.manifest)).decode('utf-8'), end='')
        else: run(args.manifest, args.out, library=args.library, rscript=args.rscript)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(2, str(exc) + '\n')


if __name__ == '__main__': main()
