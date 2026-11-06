"""Concise, provisional review views; no conversion, alignment or acceptance."""
import argparse
from collections import Counter
import copy
import hashlib
import html
import json
from pathlib import Path
import sys

import extraction as ex


CHECKLIST = [
    'Confirm paper/study identity and independent experimental units.',
    'Map groups and strata explicitly: marginal groups cannot fill joint groups.',
    'Confirm outcome identity, assay and sampling time; similar names are insufficient.',
    'Check the original unit and denominator before any comparison or conversion.',
    'Confirm mean/median/other central statistic and SD/SE/CI identity separately.',
    'Check design_n, sampled_n and analysed_n counting units and scope separately.',
    'Keep shared controls, repeated samples and study dependencies explicit.',
    'Record historical aggregation, conversion or imputation outside author-reported values.',
]
DISPLAY_FIELDS = ('outcome', 'group', 'timepoint', 'unit', 'experimental_unit',
                  'mean', 'median', 'q1', 'q3', 'central_statistic', 'central_statistic_type',
                  'ci_lower', 'ci_upper', 'ci_level',
                  'sd', 'se', 'error_value', 'error_type',
                  'design_n', 'sampled_n', 'analysed_n', 'n')


def read_input(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=ex.unique_keys,
                      parse_constant=ex.reject_constant)
    return path, data, dict(path=str(path), sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))


def numeric(field):
    return (isinstance(field, dict) and field.get('status') == 'reported'
            and ex.finite_number(field.get('value')))


def field_view(field):
    result = {key: copy.deepcopy(field[key]) for key in
              ('value', 'status', 'reason', 'count_unit', 'scope') if key in field}
    result['evidence_locations'] = [
        {key: copy.deepcopy(ev[key]) for key in ('source_id', 'locator', 'page', 'ref') if key in ev}
        for ev in field['evidence']]
    return result


def preview_lines(result):
    """A bounded display of original roles; full values/states remain in CSV/JSON."""
    def cell(value):
        return '?' if value is None else html.escape(str(value)).replace('|', '\\|').replace('\n', ' ')
    lines = ['', '## Original-value preview (first 12 numerical records)', '',
             '| Group | Outcome | Original role | Value | Unit | Original uncertainty |',
             '| --- | --- | --- | --- | --- | --- |']
    rows = [o for o in result['observations'] if o['category'] != 'coverage_without_central_value']
    for obs in rows[:12]:
        f = obs['fields']
        key = {'reported_mean_records': 'mean', 'reported_median_records': 'median',
               'untyped_central_records': 'central_statistic'}[obs['category']]
        role = key
        if key == 'central_statistic':
            role += ' (declared type: ' + cell(f.get('central_statistic_type', {}).get('value')) + ')'
        error = '; '.join(k + '=' + cell(f[k]['value']) for k in
                          ('sd', 'se', 'ci_lower', 'ci_upper', 'ci_level', 'q1', 'q3', 'error_value')
                          if k in f and f[k]['value'] is not None)
        if f.get('error_value', {}).get('value') is not None:
            error += '; error_type=' + cell(f.get('error_type', {}).get('value'))
        lines.append('| ' + ' | '.join(cell(v) for v in
                     (f['group']['value'], f['outcome']['value'], role, f[key]['value'],
                      f['unit']['value'], error or None)) + ' |')
    lines += ['', 'Preview only, not acceptance. ? means unavailable/unconfirmed. '
              'Use review.csv and summary.json for all records, reasons, evidence and count scopes.']
    estimates = [(fig, row) for fig in result['figures'] for row in fig['results']
                 if row['mean_estimate'] is not None]
    if estimates:
        lines += ['', '## Separate figure preview (first 12 estimates)', '',
                  '| Group | Figure/outcome | Mean estimate | Unit | Lower/upper endpoint status |',
                  '| --- | --- | --- | --- | --- |']
        for fig, row in estimates[:12]:
            values = (row['group_label'], fig['target']['figure_id'] + ': ' + fig['target']['outcome'],
                      format(row['mean_estimate'], '.6g'), row['unit'],
                      str(row.get('lower_endpoint_status')) + '/' + str(row.get('upper_endpoint_status')))
            lines.append('| ' + ' | '.join(cell(v) for v in values) + ' |')
        lines += ['', 'Approximate values, rounded for display; unlinked to V1 observations. '
                  'Full precision and separate visible-side geometry remain in figure-estimates.csv.']
    return lines


def build_summary(path, *, figures=()):
    path, data, receipt = read_input(path)
    errors, warnings = ex.validate(data, path.parent, check_files=True)
    if errors:
        raise ValueError('\n'.join(errors))
    observations = []
    category_counts = Counter()
    gaps = {}
    for obs in data['observations']:
        fields = obs['fields']
        if numeric(fields['mean']):
            category = 'reported_mean_records'
        elif numeric(fields.get('median')):
            category = 'reported_median_records'
        elif numeric(fields.get('central_statistic')):
            category = 'untyped_central_records'
        else:
            category = 'coverage_without_central_value'
        category_counts[category] += 1
        row = {key: obs[key] for key in
               ('observation_id', 'study_id', 'comparison_id', 'group_id', 'timepoint_id')}
        row.update(category=category, review=copy.deepcopy(obs['review']),
                   fields={key: field_view(fields[key]) for key in DISPLAY_FIELDS if key in fields})
        observations.append(row)
        question_fields = ['mean', 'unit', 'experimental_unit', 'error_type', 'analysed_n']
        if numeric(fields.get('central_statistic')):
            question_fields.append('central_statistic_type')
        for key in question_fields:
            field = fields.get(key)
            unknown_identity = (key in ('error_type', 'central_statistic_type') and field is not None
                                and field.get('value') == 'unknown')
            if field is None or field['status'] != 'reported' or unknown_identity:
                status = field['status'] if field else 'not_collected_legacy'
                reason = field.get('reason', '') if field else 'Not collected in this record version.'
                if unknown_identity and not reason:
                    reason = 'The reported unknown label does not establish statistical identity.'
                gap = gaps.setdefault((key, status, reason), [])
                gap.append(obs['observation_id'])
    receipts = [receipt]
    figure_views = []
    seen = set()
    registered = {s['sha256'] for s in data['sources']}
    for supplied in figures:
        figure_path, config, pin = read_input(supplied)
        if pin['sha256'] in seen:
            raise ValueError('Duplicate figure configuration; each supplied view is counted once.')
        seen.add(pin['sha256'])
        if config.get('source', {}).get('sha256') not in registered:
            raise ValueError('Figure source is not registered in the input extraction.')
        import digitize
        report, _ = digitize.validate_and_convert(config, figure_path.parent)
        receipts.append(pin)
        figure_views.append(dict(input_receipt=pin, source=copy.deepcopy(config['source']),
                                 linkage_status='not_assessed',
                                 linkage_note='Listed separately. Observation IDs do not establish scientific association.',
                                 **report))
    counts = dict(observation_slots=len(observations),
                  **{key: category_counts[key] for key in
                     ('reported_mean_records', 'reported_median_records',
                      'untyped_central_records', 'coverage_without_central_value')})
    counts['figure_estimate_records'] = sum(
        row['mean_estimate'] is not None for figure in figure_views for row in figure['results'])
    counts['figure_groups_without_mean'] = sum(
        row['mean_estimate'] is None for figure in figure_views for row in figure['results'])
    return dict(summary_version='review-summary/1', question=data['protocol']['question'],
                input_receipts=receipts, source_integrity='checked',
                source_integrity_scope='Registered byte hashes only; not semantic support or publication completeness.',
                counts=counts, observations=observations, figures=figure_views,
                review_questions=[dict(field=k[0], status=k[1], reason=k[2],
                                       affected_records=len(ids), observation_ids=ids)
                                  for k, ids in sorted(gaps.items())],
                open_issues=[copy.deepcopy(i) for i in data['issues'] if i['status'] == 'open'],
                protocol_decisions_pending=data['protocol']['decisions_pending'],
                comparability_status='requires_explicit_mapping',
                comparability_checklist=CHECKLIST,
                source_access=[{key: s[key] for key in ('source_id', 'access')} for s in data['sources']],
                studies=[dict(study_id=s['study_id'], eligibility=s['eligibility'],
                              eligibility_reason=s['eligibility_reason'],
                              fields={k: field_view(v) for k, v in s['fields'].items()})
                         for s in data['studies']],
                structure_warning_count=len(warnings), validation_warnings=warnings,
                analysis_ready=False, human_reviewed=False,
                limits='Provisional view only. Keep the original extraction and sources for quotations. '
                       'No effect sizes, missing-statistic conversion, reference alignment, scientific acceptance '
                       'or human-review promotion is performed. Figure rows remain separate and unlinked.')


def write_summary(path, out, *, figures=()):
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise ValueError('Output already exists: ' + str(out))
    result = build_summary(path, figures=figures)
    for pin in result['input_receipts']:
        if ex.digest(Path(pin['path'])) != pin['sha256']:
            raise ValueError('Input changed while creating the review view.')
    out.mkdir(parents=True, exist_ok=False)
    ex.save_new(out / 'summary.json', result)
    identifiers = ['observation_id', 'study_id', 'comparison_id', 'group_id', 'timepoint_id']
    rows = []
    columns = identifiers + ['category', 'review_status']
    for field in DISPLAY_FIELDS:
        columns += [field + '.' + attr for attr in ('value', 'status', 'reason')]
        if field in ex.COUNT_FIELDS:
            columns += [field + '.count_unit', field + '.scope']
    for obs in result['observations']:
        row = {key: obs[key] for key in identifiers}
        row.update(category=obs['category'], review_status=obs['review']['status'])
        for field, value in obs['fields'].items():
            for attr in ('value', 'status', 'reason', 'count_unit', 'scope'):
                name = field + '.' + attr
                if name in columns:
                    row[name] = value.get(attr)
        rows.append(row)
    ex.write_csv(out / 'review.csv', columns, rows)
    if result['figures']:
        figure_rows = []
        for figure in result['figures']:
            for r in figure['results']:
                figure_rows.append(dict(configuration_sha256=figure['input_receipt']['sha256'],
                                        figure=figure['target']['figure_id'],
                                        outcome=figure['target']['outcome'],
                                        linkage_status=figure['linkage_status'], **r))
        ex.write_csv(out / 'figure-estimates.csv', list(figure_rows[0]), figure_rows)
    lines = ['# Provisional extraction review', '', result['question'], '', result['limits'], '',
             '## Actual numerical coverage', '']
    lines.extend('- ' + key + ': ' + str(value) for key, value in result['counts'].items())
    lines.extend(preview_lines(result))
    lines += ['', 'Counts describe records, not independent samples or accuracy. '
              'Figure counts remain separate from V1 coverage slots.', '',
              '## Confirm before comparing or analysing', '']
    lines.extend('- ' + item for item in CHECKLIST)
    lines += ['', '## Questions grouped by field and missing reason', '']
    question_counts = Counter(q['field'] for q in result['review_questions'])
    for field, groups in sorted(question_counts.items()):
        affected = sum(q['affected_records'] for q in result['review_questions'] if q['field'] == field)
        lines.append('- ' + field + ': ' + str(affected) + ' records in ' + str(groups)
                     + ' reason groups; see summary.json review_questions for exact IDs and reasons.')
    lines += ['', '## Pending protocol decisions', '']
    lines.extend('- ' + p for p in result['protocol_decisions_pending'])
    lines += ['', '## Numerical consistency warnings', '']
    lines.extend('- ' + warning for warning in result['validation_warnings']
                 if 'analysed_n exceeds' in warning)
    lines.append('All original validation warnings remain in summary.json; no counts or values were changed.')
    lines += ['', '## Open issues', '']
    lines.extend('- ' + i['issue_id'] + ': ' + i['message'] for i in result['open_issues'])
    lines += ['', '## Original inputs (retain them with their sources)', '']
    lines.extend('- ' + json.dumps(p, ensure_ascii=False) for p in result['input_receipts'])
    (out / 'review.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--figure', action='append', default=[], type=Path,
                        help='Existing digitization.json; explicitly listed, source-checked, never auto-aligned')
    args = parser.parse_args()
    try:
        result = write_summary(args.input, args.out, figures=args.figure)
    except (OSError, ValueError, ImportError) as exc:
        print('error: ' + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(dict(out=str(args.out), counts=result['counts'], analysis_ready=False)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
