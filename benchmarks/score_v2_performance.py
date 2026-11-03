"""Score frozen cold trials separately from oracle-coordinate CLI timing.

Usage: python3 benchmarks/score_v2_performance.py --bundle BUNDLE --out NEWDIR
The bundle contains truth.json and trial-manifest.json with relative paths.
Hidden endpoints never contribute to accuracy scores, even if numerically close.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def score(bundle, out):
    truth = read(bundle / 'truth.json')
    manifest = read(bundle / 'trial-manifest.json')
    comparisons, summaries = [], []
    for case in truth['cases']:
        name = case['id']
        trial = manifest[name]
        elapsed = read(bundle / trial['timing'])['elapsed_seconds']
        if not case['supported']:
            decline = read(bundle / trial['decline'])
            summaries.append(dict(case=name, elapsed_seconds=elapsed,
                                  declined=decline.get('numerical_digitization') == 'declined'
                                  and 'result' not in trial,
                                  reason=decline.get('reason')))
            continue
        data = read(bundle / trial['result'])
        config = read(bundle / trial['config'])
        rows = {r['group_id']: r for r in data['results']}
        assert len(rows) == len(data['results']), 'Duplicate group IDs'
        assert set(rows) == {r['group_id'] for r in case['records']}, 'Group mismatch'
        actual_hash = hashlib.sha256((bundle / trial['config']).parent.joinpath(config['source']['path']).read_bytes()).hexdigest()
        assert actual_hash == case['sha256'] == config['source']['sha256'], 'Input mismatch'
        assert config['panel_image']['width'] == case['width'], 'Resampled input'
        assert config['panel_image']['height'] == case['height'], 'Resampled input'
        span = abs(config['y_axis']['anchors'][1]['value'] - config['y_axis']['anchors'][0]['value'])
        # All fixtures span 40 units. Do not allow reader calibration to relax thresholds.
        assert span == 40
        thresholds = {'mean': 40 * truth['accuracy_rules']['mean_absolute_error_range_fraction'],
                      'error': 40 * truth['accuracy_rules']['sided_error_absolute_error_range_fraction']}
        mean_errors, side_errors, relative_errors = [], [], []
        missing, hidden_emitted, hidden_abstained = 0, 0, 0
        case_rows = []
        for expected in case['records']:
            row = rows[expected['group_id']]
            for metric, key in [('mean', 'mean_estimate'), ('lower', 'lower_endpoint_estimate'),
                                ('upper', 'upper_endpoint_estimate'), ('lower_error', 'lower_error_estimate'),
                                ('upper_error', 'upper_error_estimate')]:
                side = metric.replace('_error', '')
                visible = expected['visible'][side]
                value = row[key]
                error = abs(value - expected[metric]) if visible and value is not None else None
                relative = error / abs(expected[metric]) if error is not None and metric.endswith('_error') else None
                limit = thresholds['mean'] if metric == 'mean' else thresholds['error'] if metric.endswith('_error') else None
                status = ('within_threshold' if error <= limit + 1e-10 else 'outside_threshold') if limit is not None and error is not None else 'measured' if error is not None else 'missing_visible' if visible else 'unsupported_hidden_value' if value is not None else 'correctly_absent'
                record = dict(case=name, group=expected['group_id'], metric=metric, visible=visible,
                              truth=expected[metric], estimate=value, absolute_error=error,
                              relative_error=relative, threshold=limit, status=status)
                comparisons.append(record)
                case_rows.append(record)
                if metric == 'mean' and error is not None:
                    mean_errors.append(error)
                if metric.endswith('_error') and error is not None:
                    side_errors.append(error)
                    relative_errors.append(relative)
                if metric in ('mean', 'lower', 'upper'):
                    missing += visible and value is None
                    hidden_emitted += not visible and value is not None
                    hidden_abstained += not visible and value is None
        identity_ok = all(r['error_type'] == case['error_type'] for r in rows.values())
        ci_ok = data['confidence_level'] == case['confidence_level']
        origin_ok = data['value_origin'] == 'digitized_estimate' and all(r['value_origin'] == 'digitized_estimate' for r in rows.values())
        units_ok = all(r['unit'] == 'mg/kg' for r in rows.values())
        contract_checks = {}
        if 'genuinely_uncapped' in case:
            # V2.1 holdouts exercise explicit reader declarations as well as numbers.
            assessment_ok = config['digitization_version'] == data['digitization_version'] == '1.1'
            for expected in case['records']:
                for side in ('lower', 'upper'):
                    row = rows[expected['group_id']]
                    status = row.get(side + '_endpoint_status')
                    if expected['visible'][side]:
                        expected_basis = 'uncapped_endpoint' if case['genuinely_uncapped'] else 'cap'
                        assessment_ok &= status == 'visible' and row.get(side + '_endpoint_basis') == expected_basis
                    else:
                        assessment_ok &= status in ('obscured', 'uncertain')
            ci_unit_ok = data.get('confidence_level_unit') == ('percent' if case['confidence_level'] is not None else None)
            contract_checks = dict(assessment_correct=bool(assessment_ok), ci_unit_correct=ci_unit_ok)
        outside = sum(r['status'] == 'outside_threshold' for r in case_rows)
        summaries.append(dict(case=name, elapsed_seconds=elapsed, mean_count=len(mean_errors),
                              mean_mae=statistics.mean(mean_errors), mean_max_error=max(mean_errors),
                              visible_sided_count=len(side_errors), visible_sided_max_error=max(side_errors),
                              visible_sided_mean_relative_error=statistics.mean(relative_errors),
                              visible_sided_max_relative_error=max(relative_errors),
                              missing_visible_points=missing, hidden_endpoints_emitted=hidden_emitted,
                              hidden_endpoints_abstained=hidden_abstained, threshold_failures=outside,
                              error_type_correct=identity_ok, ci_level_correct=ci_ok,
                              expected_confidence_level=case['confidence_level'], actual_confidence_level=data['confidence_level'],
                              origin_correct=origin_ok, units_correct=units_ok,
                              **contract_checks,
                              passed=not (missing or hidden_emitted or outside) and identity_ok and ci_ok and origin_ok and units_ok and all(contract_checks.values())))
    measured = [r for r in comparisons if r['absolute_error'] is not None]
    means = [r['absolute_error'] for r in measured if r['metric'] == 'mean']
    sides = [r for r in measured if r['metric'].endswith('_error')]
    summary = dict(skill_commit=truth['skill_commit'], accuracy_rules=truth['accuracy_rules'], cases=summaries,
                   aggregate=dict(mean_count=len(means), mean_mae=statistics.mean(means), mean_max_error=max(means),
                                  visible_sided_count=len(sides), visible_sided_max_error=max(r['absolute_error'] for r in sides),
                                  visible_sided_mean_relative_error=statistics.mean(r['relative_error'] for r in sides),
                                  visible_sided_max_relative_error=max(r['relative_error'] for r in sides)),
                   scope='One cold reading per case, synthetic holdouts, no human gold-standard claim. Hidden values excluded from numeric accuracy and penalized separately. CI level is percentage, without rescaling reader output.')
    if 'implementation_state' in truth:
        summary['implementation_state'] = truth['implementation_state']
    out.mkdir(parents=True, exist_ok=False)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    with (out / 'accuracy-comparison.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(comparisons[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparisons)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    score(args.bundle.resolve(), args.out.resolve())
