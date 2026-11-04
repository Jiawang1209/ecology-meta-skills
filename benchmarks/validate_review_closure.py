#!/usr/bin/env python3
"""Offline engineering replay of reviewed datasets; never scientific approval.

Manifest v1.0: {"manifest_version":"1.0", "cases":[{"case_id":"...",
"paper_id":"...", "kind":"real_workflow|synthetic", "reviewed":{"path":
"relative/to/manifest/reviewed.json", "sha256":"..."}}]}. Only these keys are
accepted. This report references, rather than copies, self-contained datasets.
No independent human numerical reference is accepted by this engineering CLI.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'skills/ecology-meta-extraction/scripts'))
import content_inventory as inventory
import extraction
import review_decisions as reviews
import reviewed_dataset


VERSION = '1.0'
GATES = dict(software_replay='passed', independent_numeric_validation='not_evaluable',
             human_scientific_confirmation='pending_human')


def _shape(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError('Invalid '+label+' keys; expected '+', '.join(sorted(keys)))


def _manifest(path):
    data = extraction.load(path)
    _shape(data, {'manifest_version', 'cases'}, 'benchmark manifest')
    if data['manifest_version'] != VERSION:
        raise ValueError('Unsupported benchmark manifest version')
    if not isinstance(data['cases'], list) or not data['cases']:
        raise ValueError('Benchmark requires nonempty cases')
    case_ids, paper_ids, paths, pins = set(), set(), set(), set()
    cases = []
    for case in data['cases']:
        _shape(case, {'case_id', 'paper_id', 'kind', 'reviewed'}, 'case')
        for key, seen in (('case_id', case_ids), ('paper_id', paper_ids)):
            value = reviews._text(case[key], key)
            if value in seen:
                raise ValueError('Duplicate '+key+': '+value)
            seen.add(value)
        if case['kind'] not in ('real_workflow', 'synthetic'):
            raise ValueError('Unknown case kind')
        pin = case['reviewed']
        _shape(pin, {'path', 'sha256'}, 'reviewed pin')
        reviews._sha(pin['sha256'], 'reviewed.sha256')
        actual = inventory._file(path.parent, pin['path'])
        if actual in paths or pin['sha256'] in pins:
            raise ValueError('Duplicate reviewed dataset is not an independent case')
        paths.add(actual)
        pins.add(pin['sha256'])
        if extraction.digest(actual) != pin['sha256']:
            raise ValueError('Reviewed SHA-256 mismatch: '+case['case_id'])
        cases.append((case, actual))
    return cases


def _case(case, path):
    # This replays source bytes, token/role evidence, pinned target and the event
    # chain, then recomputes every scientific artifact and lineage, not just SHA.
    replay = reviewed_dataset.validate_reviewed(path)
    if extraction.digest(path) != case['reviewed']['sha256']:
        raise ValueError('Reviewed SHA-256 changed during replay')
    data = replay['data']
    review_path = inventory._file(path.parent, data['review']['path'])
    ledger = extraction.load(review_path)
    candidate_path = inventory._file(review_path.parent, ledger['inputs']['candidate']['path'])
    candidate = extraction.load(candidate_path)
    readings_path = inventory._file(candidate_path.parent, candidate['readings']['path'])
    readings = extraction.load(readings_path)
    contents_path = inventory._file(readings_path.parent, readings['contents_path'])
    contents = extraction.load(contents_path)
    paper_id = contents['paper']['paper_id']
    if case['paper_id'] != paper_id or candidate['paper_id'] != paper_id:
        raise ValueError('Declared paper_id differs from actual B1 paper: '+case['case_id'])
    lineage = extraction.load(inventory._file(path.parent, 'lineage.json'))
    rows = replay['fields']
    statuses = Counter(row['status'] for row in rows)
    comparisons = Counter(row['comparison']['result'] for row in rows if row['comparison'] is not None)
    return dict(
        case_id=case['case_id'], paper_id=paper_id, kind=case['kind'],
        reviewed=dict(case['reviewed']), dataset_id=data['dataset_id'],
        validation=dict(reviewed='replayed', input_sources='verified',
                        scientific_snapshot='replayed', lineage='replayed',
                        scientific_semantics='not_independently_validated'),
        input_fingerprint=ledger['input_fingerprint'], decision_head_sha256=data['decision_head_sha256'],
        target_fingerprints=dict(parent=lineage['parent_target_content_sha256'],
                                 derived=lineage['new_target_content_sha256']),
        counts=dict(fields=len(rows), applied=statuses['applied'], proposed=statuses['proposed'],
                    blocked=statuses['blocked'], human_confirmed=sum(row['human_confirmed'] for row in rows),
                    pending_human=sum(not row['human_confirmed'] for row in rows),
                    context_blocked_fields=sum(bool(row['context_blockers']) for row in rows),
                    unreported_context_fields=sum(bool(row['unreported_context']) for row in rows)),
        origin_counts=dict(sorted(Counter(row['value_origin'] for row in rows).items())),
        applied_origin_counts=dict(sorted(Counter(row['value_origin'] for row in rows if row['status']=='applied').items())),
        context_blockers=dict(sorted(Counter(reason for row in rows for reason in row['context_blockers']).items())),
        source_target_comparison=dict(basis='pinned_parent_target_not_independent_human_reference',
                                      counts=dict(sorted(comparisons.items()))),
        human_identity_assurance=replay['human_identity_assurance'],
        independent_numeric_validation='not_evaluable', human_scientific_confirmation='pending_human',
        rebind_required=replay['rebind_required'], analysis_ready=False, fields=rows)


def _markdown(summary):
    lines = ['# Review closure engineering replay', '',
             'Software replay: passed. Analysis ready: false.', '',
             'This is a non-self-contained validator report. Reviewed datasets retain their own source snapshots; '
             'the manifest paths and SHA-256 pins identify them.', '',
             'Independent numeric validation: not_evaluable. Human scientific confirmation: pending_human.',
             'No independent human numerical reference was supplied. Source/target comparisons describe the '
             'pinned parent target only; materialized values are never used as an independent reference.',
             'Human-confirmed counts are ledger declarations, not authenticated identities or numerical gold.', '',
             '| Case | Paper | Kind | Fields | Applied | Proposed | Blocked | Human confirmed | Pending human |',
             '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    def cell(value):
        return str(value).replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')
    for case in summary['cases']:
        counts = case['counts']
        values = [case['case_id'], case['paper_id'], case['kind']]
        values += [counts[k] for k in ('fields', 'applied', 'proposed', 'blocked', 'human_confirmed', 'pending_human')]
        lines.append('| '+' | '.join(cell(v) for v in values)+' |')
    lines += ['', 'Per-field Decimal strings, raw tokens, applied values, origins, comparison outcomes, '
              'context blockers, source pins and target fingerprints are retained in summary.json.',
              'A replay pass verifies reproducibility and lineage. It does not approve scientific interpretation, '
              'resolve context gaps, authorize rebind, or release data for analysis.', '']
    return '\n'.join(lines)


def run_benchmark(manifest, out):
    """Validate every input, then publish summary.json and review.md to a new dir."""
    manifest = reviews._safe_reference(Path.cwd(), str(manifest))
    out = reviews._new_out(out)
    manifest_sha256 = extraction.digest(manifest)
    cases = [_case(case, path) for case, path in _manifest(manifest)]
    if extraction.digest(manifest) != manifest_sha256:
        raise ValueError('Benchmark manifest changed during replay')
    totals = {key:sum(case['counts'][key] for case in cases) for key in cases[0]['counts']}
    totals.update(cases=len(cases), real_workflow=sum(c['kind']=='real_workflow' for c in cases),
                  synthetic=sum(c['kind']=='synthetic' for c in cases))
    summary = dict(report_version=VERSION, report_type='engineering_validator_report',
                   manifest=dict(path=str(manifest), sha256=manifest_sha256), self_contained=False,
                   validated=True, analysis_ready=False, gates=dict(GATES), totals=totals, cases=cases)
    with tempfile.TemporaryDirectory(prefix='.review-closure-', dir=out.parent) as temporary:
        stage = Path(temporary)/'report'
        stage.mkdir()
        reviews._write(stage/'summary.json', summary)
        (stage/'review.md').write_text(_markdown(summary), encoding='utf-8')
        inventory._publish(stage, out)
    return out/'summary.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = run_benchmark(args.manifest, args.out)
        print(json.dumps(dict(summary=str(result), validated=True, analysis_ready=False)))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, 'error: '+str(exc)+'\n')


if __name__ == '__main__':
    main()
