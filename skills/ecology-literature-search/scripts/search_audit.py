#!/usr/bin/env python3
"""Offline known-report recall and explicitly declared report/study links.

Retained hashes detect byte changes; they do not authenticate scientific claims.
"""
import argparse
import copy
import csv
import io
import os
from pathlib import Path
import re
import shutil
import stat
import sys

import epmc_search
import ris_import
import search_records
from search_contract import (ContractError, exact_keys, fail, load_json, make_pin, sha256)
from ris_contract import bounded_json
from search_records import normalize_doi, read_bounded, reserve_output, safe_path

INPUT_MAX_BYTES = 4 * 1024 * 1024
EVIDENCE_MAX_BYTES = 16 * 1024 * 1024
PACKAGE_MAX_BYTES = 96 * 1024 * 1024
TOTAL_SOURCE_MAX_BYTES = 256 * 1024 * 1024
OUTPUT_JSON_MAX_BYTES = 64 * 1024 * 1024
MAX_REPORTS = 10000
MAX_LINKS = 10000
MAX_MATCHES = 100000
ADAPTERS = {'csv': search_records, 'ris': ris_import, 'epmc': epmc_search}
LIMITATIONS = [
    'This is an offline audit of a declared known-report set, not systematic-review recall or search-strategy approval.',
    'Identifier matches and title candidates do not establish eligibility, fulltext access, scientific accuracy, or report/study identity.',
    'Capture completeness, truncation, failure, and provider limitations remain those of each replayed capture.',
    'Confirmed study links are source-backed AI/user declarations, not certification of independent experiments or studies.',
    'Locator, quote, reason, DOI, title and study identity are declared metadata; file hashes authenticate none of these scientific statements.',
    'Hashes detect byte changes against supplied external receipts; the tool cannot authenticate the origin or authority of those receipts.',
    'No automatic DOI merge, deduplication, study assignment, screening change, or network request is performed.',
]


def _text(value, label, *, empty=False, maximum=65536):
    if type(value) is not str or len(value) > maximum or (not empty and not value.strip()) or '\x00' in value:
        fail(label + ' must be bounded ' + ('text' if empty else 'nonempty text'))
    return value


def _list(value, label, maximum, *, empty=False):
    if type(value) is not list or len(value) > maximum or (not empty and not value):
        fail('%s must be a %slist of at most %d items' % (label, '' if empty else 'nonempty ', maximum))
    return value


def _hash(value, label):
    if type(value) is not str or not re.fullmatch(r'[0-9a-f]{64}', value):
        fail(label + ' must be a lowercase SHA256 external receipt')
    return value


def _reference(base, value, label):
    _text(value, label, maximum=4096)
    path = Path(value)
    return safe_path(path if path.is_absolute() else base / path)


def _load_input(path, keys):
    path = safe_path(path)
    raw = read_bounded(path, INPUT_MAX_BYTES, 'audit input')
    value = load_json(raw, 'audit input')
    exact_keys(value, keys, 'audit input')
    return path, raw, value


def _report_fields(report):
    _text(report['report_id'], 'report_id', maximum=256)
    _text(report['doi'], 'doi', empty=True, maximum=4096)
    _text(report['title'], 'title', empty=True)
    doi = normalize_doi(report['doi'])
    if report['doi'].strip() and doi['normalized'] is None:
        fail('doi must be empty or one lexically valid DOI')
    if doi['normalized'] is None and not report['title'].strip():
        fail('report must declare a DOI or a title')
    return doi['normalized']


def _title(value):
    normalized = ' '.join(value.split()).casefold()
    # Provider titles may append one final full stop absent from the paper.
    # Keep internal punctuation and any additional terminal punctuation intact.
    return normalized[:-1].rstrip() if normalized.endswith('.') else normalized


def _encode(value):
    return bounded_json(value, OUTPUT_JSON_MAX_BYTES)


def _csv(rows):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    for row in rows:
        # CSV is for spreadsheet viewing; the exact declared text remains in JSON.
        writer.writerow([("'" + cell if cell.lstrip().startswith(('=', '+', '-', '@')) else cell)
                         if type(cell) is str else cell for cell in row])
    raw = stream.getvalue().encode('utf-8')
    if len(raw) > OUTPUT_JSON_MAX_BYTES:
        fail('audit CSV exceeds output limit')
    return raw


def _publish(out, payload, checks=()):
    root = reserve_output(out)  # Never clean an output we did not create.
    try:
        for name, raw in payload.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as handle:
                if handle.write(raw) != len(raw):
                    raise OSError('short output write')
        for adapter, directory, receipt in checks:
            ADAPTERS[adapter].validate(root / directory, expected_sha256=receipt)
    except BaseException:
        shutil.rmtree(root)
        raise
    return root


def _finish(mode, out, original, portable, result, payload, rows, checks=()):
    # All JSON derivation/validation completes before reserving a new output.
    manifest = [make_pin(name, raw) for name, raw in sorted(payload.items())]
    payload.update({'original-input.json': original, 'input.json': _encode(portable),
                    mode + '.json': _encode(result), mode + '.csv': _csv(rows),
                    'source-manifest.json': _encode({'schema_version': 'search-audit-sources/1',
                                                    'files': manifest,
                                                    'original_input': make_pin('original-input.json', original)})})
    _publish(out, payload, checks)
    return {'output': str(safe_path(out)), 'summary': result['summary']}


def _package_files(root):
    """Bound a closed two-level capture before calling existing replay APIs."""
    if not root.is_dir():
        fail('capture must be a directory')
    paths = []
    with os.scandir(root) as entries:
        for entry in entries:
            if len(paths) >= 3005:
                fail('capture entry limit exceeded')
            if entry.is_symlink():
                fail('symlink is forbidden in capture')
            mode = entry.stat(follow_symlinks=False).st_mode
            if entry.name == 'raw' and stat.S_ISDIR(mode):
                with os.scandir(entry.path) as raw_entries:
                    for raw in raw_entries:
                        if len(paths) >= 3005:
                            fail('capture entry limit exceeded')
                        if raw.is_symlink() or not stat.S_ISREG(raw.stat(follow_symlinks=False).st_mode):
                            fail('capture raw entries must be regular non-symlink files')
                        paths.append(Path(raw.path))
            elif stat.S_ISREG(mode) and entry.name in {'protocol.json', 'records.json', 'capture.json', 'search-run.json', 'attempts.json', 'incomplete.json'}:
                paths.append(Path(entry.path))
            else:
                fail('unexpected capture entry')
    total = sum(path.stat().st_size for path in paths)
    if total > PACKAGE_MAX_BYTES:
        fail('capture exceeds audit package byte limit')
    return sorted(paths), total


def _occurrence(adapter, record, capture_id):
    if adapter == 'ris':
        title = record['derived']['title']['value'] or ''
        doi = record['derived']['doi']['value']
    else:
        title = record['raw'].get('title', '')
        # Provider metadata may have absent or non-text titles; retain in the
        # copied source rather than coercing such values into title candidates.
        title = title if type(title) is str else ''
        doi = record['doi']['normalized']
    return {'capture_id': capture_id, 'occurrence_id': record['occurrence_id'],
            'title': title, 'doi': doi}


def recall(input_path, out):
    path, original, value = _load_input(input_path, {'captures', 'known_reports'})
    captures = _list(value['captures'], 'captures', 16)
    reports = _list(value['known_reports'], 'known_reports', MAX_REPORTS)
    seen = set()
    for report in reports:
        exact_keys(report, {'report_id', 'doi', 'title'}, 'known report')
        _report_fields(report)
        if report['report_id'] in seen:
            fail('duplicate report_id')
        seen.add(report['report_id'])
    portable = copy.deepcopy(value)
    payload, checks, summaries, occurrences = {}, [], [], []
    total = 0
    for index, capture in enumerate(captures):
        exact_keys(capture, {'adapter', 'directory', 'receipt_sha256'}, 'capture reference')
        adapter = capture['adapter']
        if type(adapter) is not str or adapter not in ADAPTERS:
            fail('unknown capture adapter')
        receipt = _hash(capture['receipt_sha256'], 'receipt_sha256')
        directory = _reference(path.parent, capture['directory'], 'capture directory')
        files, size = _package_files(directory)
        total += size
        if total > TOTAL_SOURCE_MAX_BYTES:
            fail('captures exceed total source byte limit')
        # The current trusted validator performs semantic replay against the
        # external receipt; no capture-supplied Python or command is executed.
        ADAPTERS[adapter].validate(directory, expected_sha256=receipt)
        prefix = 'captures/capture-%03d' % (index + 1)
        snapshots = {}
        for source in files:
            name = source.relative_to(directory).as_posix()
            raw = read_bounded(source, PACKAGE_MAX_BYTES, 'capture payload')
            snapshots[name] = raw
            payload[prefix + '/' + name] = raw
        # A second validation on published snapshots below closes a change
        # between replay and copy, with cleanup if copied bytes no longer match.
        checks.append((adapter, prefix, receipt))
        portable['captures'][index]['directory'] = prefix
        capture_id = 'capture-%03d' % (index + 1)
        metadata_name = 'search-run.json' if adapter == 'epmc' else 'capture.json'
        metadata = load_json(snapshots[metadata_name], 'capture metadata')
        summary = {'capture_id': capture_id, 'adapter': adapter, 'directory': prefix,
                   'receipt_sha256': receipt, 'limitations': metadata['limitations']}
        if adapter == 'epmc':
            for key in epmc_search.SUMMARY_KEYS:
                summary[key] = metadata[key]
            summary['transport_mode'] = metadata['transport_mode']
            summary['timing_mode'] = metadata['timing_mode']
        else:
            for key in ('coverage', 'searched_at', 'reported_hits', 'occurrence_count'):
                summary[key] = metadata[key]
            summary['status'] = metadata['coverage']
        summaries.append(summary)
        records = load_json(snapshots['records.json'], 'validated records')
        occurrences.extend(_occurrence(adapter, item, capture_id) for item in records['occurrences'])
    doi_index, title_index = {}, {}
    for occurrence in occurrences:
        if occurrence['doi']:
            doi_index.setdefault(occurrence['doi'], []).append(occurrence)
        title = _title(occurrence['title'])
        if title:
            title_index.setdefault(title, []).append(occurrence)
    results, rows = [], [['report_id', 'doi', 'title', 'status', 'identifier_match_count', 'title_candidate_count', 'conflict_count']]
    match_count = 0
    for report in reports:
        doi, title = _report_fields(report), _title(report['title'])
        identifiers = list(doi_index.get(doi, ())) if doi else []
        candidates, conflicts = [], []
        for item in identifiers:
            if title and _title(item['title']) and _title(item['title']) != title:
                conflicts.append(dict(item, kind='doi_title_conflict'))
        for item in title_index.get(title, ()) if title else ():
            if doi and item['doi'] and doi != item['doi']:
                conflicts.append(dict(item, kind='title_doi_conflict'))
            elif not doi or not item['doi']:
                candidates.append(item)
        match_count += len(identifiers) + len(candidates) + len(conflicts)
        if match_count > MAX_MATCHES:
            fail('audit exceeds total report-occurrence match limit')
        status = ('identifier_match' if identifiers else 'conflict' if conflicts else
                  'title_candidate' if candidates else 'not_matched')
        result = dict(report, normalized_doi=doi, status=status, identifier_matches=identifiers,
                      title_candidates=candidates, conflicts=conflicts)
        results.append(result)
        rows.append([report['report_id'], report['doi'], report['title'], status,
                     len(identifiers), len(candidates), len(conflicts)])
    result = {'schema_version': 'search-recall-audit/1', 'reports': results, 'captures': summaries,
              'summary': {'known_report_count': len(reports),
                          'identifier_match_count': sum(bool(r['identifier_matches']) for r in results),
                          'title_candidate_report_count': sum(bool(r['title_candidates']) for r in results),
                          'conflict_report_count': sum(bool(r['conflicts']) for r in results),
                          'not_matched_report_count': sum(r['status'] == 'not_matched' for r in results),
                          'captured_occurrence_count': len(occurrences)},
              'limitations': list(LIMITATIONS)}
    return _finish('recall', out, original, portable, result, payload, rows, checks)


def identity(input_path, out):
    path, original, value = _load_input(input_path, {'reports'})
    reports = _list(value['reports'], 'reports', MAX_REPORTS)
    portable = copy.deepcopy(value)
    payload, results, studies, warnings = {}, [], {}, []
    declared_studies = {}
    seen_reports, doi_reports = set(), {}
    total_bytes = total_links = evidence_count = possible_count = 0
    rows = [['report_id', 'doi', 'title', 'study_id', 'status', 'reason', 'evidence_paths']]
    for index, report in enumerate(reports):
        exact_keys(report, {'report_id', 'doi', 'title', 'study_links'}, 'report')
        doi = _report_fields(report)
        report_id = report['report_id']
        if report_id in seen_reports:
            fail('duplicate report_id')
        seen_reports.add(report_id)
        if doi:
            doi_reports.setdefault(doi, []).append(report_id)
        links = _list(report['study_links'], 'study_links', MAX_LINKS, empty=True)
        total_links += len(links)
        if total_links > MAX_LINKS:
            fail('total study link limit exceeded')
        seen_studies = set()
        copied_links = []
        for link_index, link in enumerate(links):
            exact_keys(link, {'study_id', 'status', 'reason', 'evidence'}, 'study link')
            study_id = _text(link['study_id'], 'study_id', maximum=256)
            if type(link['status']) is not str or link['status'] not in ('confirmed', 'possible'):
                fail('study link status must be confirmed or possible')
            _text(link['reason'], 'reason')
            if study_id in seen_studies:
                fail('duplicate report-study link, including conflicting statuses')
            seen_studies.add(study_id)
            evidence = _list(link['evidence'], 'evidence', 100)
            copied_evidence = []
            for item in evidence:
                exact_keys(item, {'path', 'sha256', 'locator', 'quote'}, 'evidence')
                expected = _hash(item['sha256'], 'evidence sha256')
                _text(item['locator'], 'locator')
                _text(item['quote'], 'quote')
                source = _reference(path.parent, item['path'], 'evidence path')
                raw = read_bounded(source, EVIDENCE_MAX_BYTES, 'evidence')
                total_bytes += len(raw)
                evidence_count += 1
                if total_bytes > TOTAL_SOURCE_MAX_BYTES or evidence_count > MAX_LINKS:
                    fail('total evidence source limit exceeded')
                if sha256(raw) != expected:
                    fail('evidence SHA256 differs from declaration')
                name = 'evidence/source-%05d.bin' % evidence_count
                payload[name] = raw
                copied_evidence.append(dict(item, path=name))
            copied = dict(link, evidence=copied_evidence)
            copied_links.append(copied)
            portable['reports'][index]['study_links'][link_index] = copied
            declared_studies.setdefault(study_id, []).append({'report_id': report_id, 'status': link['status']})
            if link['status'] == 'confirmed':
                studies.setdefault(study_id, []).append(report_id)
            else:
                possible_count += 1
            rows.append([report_id, report['doi'], report['title'], study_id, link['status'],
                         link['reason'], '; '.join(e['path'] for e in copied_evidence)])
        if not links:
            rows.append([report_id, report['doi'], report['title'], '', 'unresolved', '', ''])
        results.append(dict(report, normalized_doi=doi, study_links=copied_links,
                            status='declared_links' if links else 'unresolved'))
        if len([link for link in links if link['status'] == 'confirmed']) > 1:
            warnings.append({'kind': 'report_multiple_confirmed_studies', 'report_id': report_id})
    for doi, report_ids in sorted(doi_reports.items()):
        if len(report_ids) > 1:
            warnings.append({'kind': 'same_doi_multiple_reports', 'doi': doi, 'report_ids': report_ids,
                             'action': 'preserved_without_merge'})
    report_dois = {r['report_id']: r['normalized_doi'] for r in results}
    for study_id, declared_links in sorted(declared_studies.items()):
        report_ids = [link['report_id'] for link in declared_links]
        distinct_dois = {report_dois[r] for r in report_ids if report_dois[r]}
        if len(distinct_dois) > 1:
            warnings.append({'kind': 'different_dois_shared_declared_study', 'study_id': study_id,
                             'links': declared_links, 'action': 'preserved_declared_links'})
    result = {'schema_version': 'search-identity-audit/1', 'reports': results,
              'studies': [{'study_id': key, 'report_ids': ids} for key, ids in sorted(studies.items())],
              'warnings': warnings,
              'summary': {'report_count': len(reports), 'confirmed_study_id_count': len(studies),
                          'confirmed_link_count': total_links - possible_count,
                          'possible_link_count': possible_count,
                          'unresolved_report_count': sum(not r['study_links'] for r in reports)},
              'limitations': list(LIMITATIONS)}
    return _finish('identity', out, original, portable, result, payload, rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('recall', 'identity'):
        command = commands.add_parser(name)
        command.add_argument('--input', required=True)
        command.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    try:
        result = (recall if args.command == 'recall' else identity)(args.input, args.out)
        sys.stdout.write(_encode(result).decode('utf-8'))
        return 0
    except (ContractError, OSError, UnicodeError, RecursionError, ValueError) as error:
        sys.stderr.write('error: %s\n' % str(error).replace('\n', ' ')[:600])
        return 2


if __name__ == '__main__':
    sys.exit(main())
