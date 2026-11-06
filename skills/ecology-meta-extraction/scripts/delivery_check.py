"""Opt-in delivery contract checks; never certify evidence meaning or readiness."""
import argparse
import json
from pathlib import Path
import sys

import extraction as ex
from review_summary import read_input


IDS = ('observation_id', 'study_id', 'group_id', 'timepoint_id')
TARGET_KEYS = set(IDS) | {'target_outcome'}
CENTRAL = ('mean', 'median', 'central_statistic')
COLUMNS = [*IDS, 'target_outcome', 'actual_outcome', 'presence', 'central_field',
           'central_role', 'central_value', 'central_status', 'missing_reason',
           'error_type_value', 'error_type_status', 'analysed_n_value',
           'analysed_n_status', 'additional_central_fields']


def check_delivery(path):
    """Return bounded contract findings and one coverage row per declared target.

    Invalid JSON, V1 structure or source bytes raise ValueError/OSError. Contract
    findings are returned for a valid V1 input, including missing declarations.
    Researcher target labels are never compared semantically with source values.
    """
    path, data, receipt = read_input(path)
    try:
        errors, warnings = ex.validate(data, path.parent, check_files=True)
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError('Invalid extraction structure: ' + str(exc)) from exc
    if errors:
        raise ValueError('\n'.join(errors))
    findings, rows = [], []

    def finding(code, location, message):
        findings.append(dict(code=code, path=location, message=message))

    if data['schema_version'] != '1.1':
        finding('schema_version', 'schema_version', 'New delivery requires schema 1.1.')
    coverage = data['protocol'].get('coverage')
    if not isinstance(coverage, list) or not coverage:
        finding('missing_coverage', 'protocol.coverage', 'A nonempty explicit target list is required.')
        coverage = []
    observations = {obs['observation_id']: obs for obs in data['observations']}
    declared_ids, scopes = set(), set()
    numeric_targets = present_targets = 0
    for index, target in enumerate(coverage):
        location = f'protocol.coverage[{index}]'
        if (not isinstance(target, dict) or set(target) != TARGET_KEYS
                or not all(ex.nonempty(v) for v in target.values())):
            finding('invalid_coverage_entry', location,
                    'Target requires exactly observation_id, study_id, group_id, timepoint_id, target_outcome as nonempty strings.')
            continue
        oid = target['observation_id']
        scope = tuple(target[key] for key in ('study_id', 'group_id', 'timepoint_id', 'target_outcome'))
        if oid in declared_ids:
            finding('duplicate_coverage_id', location + '.observation_id', 'Observation id is declared more than once.')
        if scope in scopes:
            finding('duplicate_coverage_scope', location, 'Study/group/timepoint/target tuple is declared more than once.')
        declared_ids.add(oid)
        scopes.add(scope)
        obs = observations.get(oid)
        row = dict.fromkeys(COLUMNS, None)
        row.update(target)
        row['additional_central_fields'] = '{}'
        if obs is None:
            row['presence'] = 'absent'
            finding('missing_observation', location + '.observation_id', 'Declared target has no observation.')
        elif any(obs[key] != target[key] for key in IDS[1:]):
            row['presence'] = 'scope_mismatch'
            finding('scope_mismatch', location, 'Observation exists but study/group/timepoint scope differs.')
        else:
            row['presence'] = 'present'
            present_targets += 1
            fields = obs['fields']
            numeric = [key for key in CENTRAL if key in fields
                       and fields[key]['status'] == 'reported' and ex.finite_number(fields[key]['value'])]
            numeric_targets += bool(numeric)
            key = numeric[0] if numeric else next((key for key in CENTRAL if key in fields), None)
            central = fields.get(key, {})
            row.update(actual_outcome=fields['outcome']['value'], central_field=key,
                       central_role=(fields.get('central_statistic_type', {}).get('value')
                                     if key == 'central_statistic' else key),
                       central_value=central.get('value'), central_status=central.get('status'),
                       missing_reason=central.get('reason'))
            row['additional_central_fields'] = json.dumps(
                {name: fields[name] for name in CENTRAL if name != key and name in fields},
                ensure_ascii=False, sort_keys=True, allow_nan=False)
            for name in ('error_type', 'analysed_n'):
                field = fields.get(name, {})
                row[name + '_value'] = field.get('value')
                row[name + '_status'] = field.get('status', 'absent')
        rows.append(row)

    for index, obs in enumerate(data['observations']):
        location = f'observations[{index}]'
        if obs['observation_id'] not in declared_ids:
            finding('undeclared_observation', location + '.observation_id', 'Observation is not declared in protocol.coverage.')
        fields = obs['fields']
        if 'error_type' not in fields:
            finding('missing_error_type', location + '.fields.error_type',
                    'An error_type Field is required; explicit unknown is allowed.')
        for alias in ('dispersion_type', 'central', 'central_type'):
            if alias in fields:
                finding('noncanonical_alias', location + '.fields.' + alias,
                        'Use the canonical field explicitly; aliases are not renamed or interpreted.')
        if (ex.finite_number(fields.get('central_statistic', {}).get('value'))
                and 'central_statistic_type' not in fields):
            finding('missing_central_statistic_type', location + '.fields.central_statistic_type',
                    'Numeric central_statistic requires a central_statistic_type Field; explicit unknown is allowed.')

    return dict(input_receipt=receipt, contract_pass=not findings,
                analysis_ready=False, human_reviewed=False,
                source_integrity='checked', validation_warnings=warnings,
                counts=dict(declared_targets=len(coverage), present_targets=present_targets,
                            unrepresented_targets=len(coverage) - present_targets,
                            observations=len(observations),
                            undeclared_observations=len(set(observations) - declared_ids),
                            author_numeric_targets=numeric_targets,
                            present_without_author_central=present_targets - numeric_targets,
                            findings=len(findings)),
                findings=findings, coverage=rows,
                limitations='Contract checks do not establish evidence meaning, scientific support, human review, or analysis readiness.')


def write_check(path, out):
    """Write a new report directory; existing paths, including symlinks, fail."""
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise FileExistsError('Output path already exists: ' + str(out))
    report = check_delivery(path)
    out.mkdir(parents=True, exist_ok=False)
    ex.save_new(out / 'delivery-check.json', report)
    ex.write_csv(out / 'coverage.csv', COLUMNS, report['coverage'])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        report = write_check(args.input, args.out)
    except (OSError, ValueError, UnicodeError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 2
    print('Delivery contract: ' + ('pass' if report['contract_pass'] else 'findings') +
          '; scientific support and analysis readiness are not certified.')
    return 0 if report['contract_pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
