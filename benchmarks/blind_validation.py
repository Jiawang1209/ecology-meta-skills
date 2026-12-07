#!/usr/bin/env python3
"""Enroll source-bound blind-validation declarations, then replay trusted scorer archives.

No reader is run here. Hashes and timestamps do not authenticate reader isolation.
Keep the printed enrollment SHA256 outside the writable enrollment directory.
"""
import argparse
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile

# Import only the checked-out scorer, never executable code supplied in an archive.
_spec = importlib.util.spec_from_file_location('_trusted_scientific_behavior', Path(__file__).with_name('scientific_behavior.py'))
scorer = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(scorer)
VERSION = 'blind-validation-enrollment@1'
MAX_JSON_BYTES = 8 * 1024 * 1024
MAX_SOURCE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
MAX_CASES = 100
MAX_SOURCES = 16
LIMITATIONS = [
    'Enrollment chronology, roles, family identities and exposure registries are declarations, not authenticated isolation.',
    'Unverified family novelty is report-heldout only; it cannot support verified-family generalization claims.',
    'Verified family novelty records supplied evidence, not independent authentication by this program.',
    'Agreement is with the actual attributed reference kind, never scientific accuracy or human truth by default.',
    'All enrolled cases are required; fixed target denominators come from the separately frozen attributed references.',
    'Keep external enrollment and per-case protocol SHA256 anchors outside these writable archives.',
    'Directories are immutable by policy and refuse overwrite; filesystem permissions do not make them tamper-proof.',
]



def _read(path, limit):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > limit:
        scorer._fail('Input exceeds size limit or is not a regular file: ' + str(path))
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        scorer._fail('Input exceeds size limit: ' + str(path))
    return data


def _json(path):
    return scorer._loads(_read(path, MAX_JSON_BYTES))


def _no_overlap(out, protected):
    target = out.resolve(); source = Path(protected).resolve()
    if target.is_relative_to(source) or source.is_relative_to(target):
        scorer._fail('Output overlaps protected input package: ' + str(protected))


def _archive_budget(archive):
    archive = scorer._archive_path(archive); pins = _json(scorer._archive_path(archive, 'pins.json'))
    inputs = scorer._list(pins['inputs'], 'inputs')
    if len(inputs) > 64:
        scorer._fail('Archive input count exceeds limit')
    total = 0
    for entry in inputs:
        path = scorer._archive_path(archive, scorer._text(entry['copy'], 'copy'))
        role = scorer._text(entry['role'], 'role')
        limit = MAX_SOURCE_BYTES if role.startswith('source:') or role.endswith(':artifact') else MAX_JSON_BYTES
        if not path.is_file() or path.stat().st_size > limit:
            scorer._fail('Archived input exceeds size limit')
        total += path.stat().st_size
    return total


def _strings(value, name, nonempty=False):
    values = scorer._list(value, name)
    for item in values:
        scorer._text(item, name)
    if len(set(values)) != len(values) or (nonempty and not values):
        scorer._fail('Duplicate or empty ' + name)
    return set(values)


def _validate_manifest(manifest, retained=False):
    scorer._keys(manifest, {'schema_version', 'question', 'frozen_at', 'numeric_tolerance', 'known_exposed', 'families', 'cases'})
    if manifest['schema_version'] != VERSION:
        scorer._fail('Unsupported enrollment schema_version')
    scorer._text(manifest['question'], 'question'); scorer._timestamp(manifest['frozen_at'])
    scorer._keys(manifest['numeric_tolerance'], {'absolute', 'relative'})
    if any(not scorer._finite_number(v) or v < 0 for v in manifest['numeric_tolerance'].values()):
        scorer._fail('Invalid numeric tolerance')
    exposed = manifest['known_exposed']; scorer._keys(exposed, {'report_ids', 'family_ids'})
    reports = _strings(exposed['report_ids'], 'report_ids'); known_families = _strings(exposed['family_ids'], 'family_ids')
    families = scorer._unique(manifest['families'], 'family_id')
    for family in families.values():
        scorer._keys(family, {'family_id', 'novelty', 'rationale'}, {'verification_evidence'})
        scorer._text(family['rationale'], 'rationale')
        if family['novelty'] not in {'verified', 'unverified'}:
            scorer._fail('Invalid family novelty')
        if family['novelty'] == 'verified' or 'verification_evidence' in family:
            scorer._text(family.get('verification_evidence'), 'verification_evidence')
    if len(scorer._list(manifest['cases'], 'cases')) > MAX_CASES:
        scorer._fail('Case count exceeds limit')
    cases = scorer._unique(manifest['cases'], 'case_id')
    if not cases:
        scorer._fail('Enrollment requires cases')
    report_ids = set(); source_hashes = set(); source_paths = set(); memberships = {}
    for case in cases.values():
        scorer._keys(case, {'case_id', 'report_id', 'family_ids', 'split', 'sources'})
        report = scorer._text(case['report_id'], 'report_id')
        if report in report_ids:
            scorer._fail('Duplicate report_id')
        report_ids.add(report)
        case_families = _strings(case['family_ids'], 'family_ids', True)
        if not case_families <= families.keys() or case['split'] not in {'dev', 'holdout'}:
            scorer._fail('Unknown family or invalid split')
        if case['split'] == 'holdout' and (report in reports or case_families & known_families):
            scorer._fail('Known exposed report/family cannot be holdout')
        for fid in case_families:
            memberships.setdefault(fid, []).append(case['split'])
        if len(scorer._list(case['sources'], 'sources')) > MAX_SOURCES:
            scorer._fail('Sources per case exceed limit')
        sources = scorer._unique(case['sources'], 'source_id')
        if not sources:
            scorer._fail('Case requires original sources')
        for source in sources.values():
            scorer._keys(source, {'source_id', 'path', 'sha256'} | ({'copy'} if retained else set()))
            path = scorer._text(source['path'], 'source path'); digest = scorer._digest(source['sha256'])
            if digest in source_hashes or path in source_paths:
                scorer._fail('Duplicate source bytes/path across enrolled cases')
            source_hashes.add(digest); source_paths.add(path)
    if any(len(splits) > 1 and 'holdout' in splits for splits in memberships.values()):
        scorer._fail('Overlapping family cannot be holdout across cases')
    return cases, families


def _new_output(out_dir):
    out = Path(out_dir).absolute()
    if out.exists() or out.is_symlink():
        raise FileExistsError('Output must be a NEW directory: ' + str(out))
    return out


def _publish(stage, out):
    _new_output(out); stage.rename(out)


def enroll(spec_path, out_dir):
    """Freeze declarations and exact source copies before any reader sees values."""
    out = _new_output(out_dir); spec_path = Path(spec_path).absolute()
    manifest = _json(spec_path); _validate_manifest(manifest)
    retained = []
    for case in manifest['cases']:
        for source in case['sources']:
            source['path'] = os.path.abspath(spec_path.parent / source['path'])
            data = _read(source['path'], MAX_SOURCE_BYTES)
            if sum(len(entry[1]) for entry in retained) + len(data) > MAX_TOTAL_BYTES:
                scorer._fail('Total source bytes exceed limit')
            if scorer._sha(data) != source['sha256']:
                scorer._fail('Source SHA256 mismatch')
            source['copy'] = 'sources/' + str(len(retained)).zfill(3) + '.bin'
            retained.append((source['copy'], data))
    _validate_manifest(manifest, retained=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.blind-enrollment-', dir=out.parent))
    try:
        (stage / 'sources').mkdir()
        for copy, data in retained:
            (stage / copy).write_bytes(data)
        scorer._write(stage / 'enrollment.json', manifest)
        digest = scorer._sha((stage / 'enrollment.json').read_bytes())
        _publish(stage, out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return dict(enrollment_sha256=digest, boundary_status='declared_not_authenticated', limitations=LIMITATIONS)


def validate(enrollment, *, enrollment_sha256):
    """Validate portable retained copies using an independently retained anchor."""
    root = scorer._archive_path(enrollment)
    data = _read(scorer._archive_path(root, 'enrollment.json'), MAX_JSON_BYTES)
    if scorer._sha(data) != scorer._digest(enrollment_sha256):
        scorer._fail('Enrollment SHA256 mismatch against external anchor')
    manifest = scorer._loads(data); _validate_manifest(manifest, retained=True)
    copies = set(); total = 0
    for case in manifest['cases']:
        for source in case['sources']:
            copy = scorer._text(source['copy'], 'copy')
            if len(Path(copy).parts) != 2 or Path(copy).parts[0] != 'sources' or copy in copies:
                scorer._fail('Unsafe or duplicate enrollment source copy')
            copies.add(copy)
            data = _read(scorer._archive_path(root, copy), MAX_SOURCE_BYTES); total += len(data)
            if total > MAX_TOTAL_BYTES:
                scorer._fail('Total source bytes exceed limit')
            if scorer._sha(data) != source['sha256']:
                scorer._fail('Retained source SHA256 mismatch')
    return manifest


def _summary(results):
    totals = dict(reference_kinds=dict(sorted(Counter(r['reference']['kind'] for r in results).items())),
                  empty_scope_cases=sum('empty_scope' in r for r in results))
    for phase in ('before', 'after'):
        totals[phase] = {}
        for metric, fields in [('target_coverage', ('denominator', 'covered')),
                               ('numeric_agreement', ('denominator', 'correct', 'excluded_unknown_reference')),
                               ('semantic_agreement', ('denominator', 'correct', 'excluded_unknown_reference'))]:
            totals[phase][metric] = {field: sum(r[phase][metric][field] for r in results) for field in fields}
        for metric in ('wrong_adoptions', 'unsupported_adoptions', 'false_positive_records'):
            totals[phase][metric] = sum(len(r[phase].get(metric, [])) for r in results)
    totals['review'] = {key: sum(len(r['review'][key]) for r in results)
                        for key in ('corrected_errors', 'introduced_errors', 'unchanged_errors')}
    return totals


def aggregate(enrollment, submissions_path, out_dir, *, enrollment_sha256):
    """Require every enrolled case, replay inputs, then summarize reference agreement."""
    out = _new_output(out_dir); _no_overlap(out, enrollment)
    manifest = validate(enrollment, enrollment_sha256=enrollment_sha256)
    cases, families = _validate_manifest(manifest, retained=True)
    submissions_path = Path(submissions_path).absolute()
    submissions = scorer._unique(_json(submissions_path), 'case_id')
    if submissions.keys() != cases.keys():
        scorer._fail('Submissions must exactly cover every enrolled case')
    budget = 0
    for submission in submissions.values():
        scorer._keys(submission, {'case_id', 'archive', 'protocol_sha256'})
        archive = submissions_path.parent / scorer._text(submission['archive'], 'archive')
        _no_overlap(out, archive); budget += _archive_budget(archive)
    if budget > MAX_TOTAL_BYTES:
        scorer._fail('Total archived inputs exceed limit')
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.blind-aggregate-', dir=out.parent))
    try:
        results = []; (stage / 'replays').mkdir()
        for i, (cid, case) in enumerate(cases.items()):
            submission = submissions[cid]; scorer._keys(submission, {'case_id', 'archive', 'protocol_sha256'})
            archive = submissions_path.parent / scorer._text(submission['archive'], 'archive')
            replay_dir = stage / 'replays' / str(i).zfill(3)
            result = scorer.replay(archive, replay_dir, protocol_sha256=submission['protocol_sha256'])
            pins = scorer.load_json(replay_dir / 'pins.json')
            entries = {entry['role']: entry for entry in pins['inputs']}
            protocol = scorer.load_json(replay_dir / entries['protocol']['copy'])
            if protocol['question'] != manifest['question'] or protocol['numeric_tolerance'] != manifest['numeric_tolerance']:
                scorer._fail('Question/tolerance binding does not match enrollment')
            expected = sorted((s['source_id'], s['path'], s['sha256']) for s in case['sources'])
            if any(not Path(s['path']).is_absolute() for s in protocol['sources']):
                scorer._fail('Source bindings require absolute source paths in the externally pinned protocol')
            actual = sorted((s['source_id'], os.path.abspath(s['path']), s['sha256']) for s in protocol['sources'])
            if actual != expected:
                scorer._fail('Source binding does not match enrollment')
            if scorer._timestamp(result['boundary']['reference_frozen_at']) <= scorer._timestamp(manifest['frozen_at']):
                scorer._fail('Reference chronology must seal strictly after enrollment')
            if scorer._timestamp(result['boundary']['before_started_at']) <= scorer._timestamp(manifest['frozen_at']):
                scorer._fail('Extractor chronology must start strictly after enrollment')
            for phase in ('before', 'after'):
                fields = result[phase]['field_agreement']; numeric = result[phase]['numeric_agreement']
                result[phase]['semantic_agreement'] = {key: fields[key] - numeric[key] for key in numeric}
            verified = all(families[fid]['novelty'] == 'verified' for fid in case['family_ids'])
            result.update(case_id=cid, report_id=case['report_id'], split=case['split'], family_ids=case['family_ids'],
                          family_novelty='verified' if verified else 'unverified', protocol_sha256=submission['protocol_sha256'])
            results.append(result)
        groups = {split: _summary([r for r in results if r['split'] == split]) for split in ('dev', 'holdout')}
        for novelty in ('verified', 'unverified'):
            groups[novelty + '_family_holdout'] = _summary([r for r in results if r['split'] == 'holdout' and r['family_novelty'] == novelty])
        output = dict(schema_version='blind-validation-results@1', question=manifest['question'],
                      enrollment_sha256=enrollment_sha256, boundary_status='declared_not_authenticated',
                      cases=results, totals=_summary(results), groups=groups, limitations=LIMITATIONS)
        scorer._write(stage / 'results.json', output)
        destination = stage / 'enrollment'; (destination / 'sources').mkdir(parents=True)
        source_root = scorer._archive_path(enrollment)
        (destination / 'enrollment.json').write_bytes(_read(scorer._archive_path(source_root, 'enrollment.json'), MAX_JSON_BYTES))
        for case in manifest['cases']:
            for source in case['sources']:
                (destination / source['copy']).write_bytes(_read(scorer._archive_path(source_root, source['copy']), MAX_SOURCE_BYTES))
        # Revalidate the copied enrollment as well: publication never trusts a second unverified read.
        validate(stage / 'enrollment', enrollment_sha256=enrollment_sha256)
        _publish(stage, out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__); commands = parser.add_subparsers(dest='command', required=True)
    creation = commands.add_parser('enroll'); creation.add_argument('--spec', required=True); creation.add_argument('--out', required=True)
    for name in ('validate', 'aggregate'):
        command = commands.add_parser(name); command.add_argument('--enrollment', required=True)
        command.add_argument('--enrollment-sha256', required=True, help='Externally retained SHA256; never derive from an untrusted bundle')
        if name == 'aggregate':
            command.add_argument('--submissions', required=True); command.add_argument('--out', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'enroll':
            result = enroll(args.spec, args.out)
        elif args.command == 'validate':
            validate(args.enrollment, enrollment_sha256=args.enrollment_sha256)
            result = dict(valid=True, boundary_status='declared_not_authenticated')
        else:
            result = aggregate(args.enrollment, args.submissions, args.out, enrollment_sha256=args.enrollment_sha256)
            result = dict(output=str(Path(args.out).absolute()), totals=result['totals'], boundary_status=result['boundary_status'])
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, str(exc) + '\n')
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == '__main__':
    main()
