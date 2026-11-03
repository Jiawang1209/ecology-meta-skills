"""Conservative quotation/page checks. Never certifies scientific support."""

from collections import Counter
import json
import re
import shutil
import subprocess
import unicodedata


MATCHED = {'exact_match', 'normalized_match'}


def normalize(text):
    # NFKC flattens scientific exponents (10⁴ -> 104); use canonical NFC only.
    text = unicodedata.normalize('NFC', text.replace('\r\n', '\n'))
    text = text.translate(str.maketrans({'ﬀ': 'ff', 'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬃ': 'ffi',
                                      'ﬄ': 'ffl', 'ﬅ': 'st', 'ﬆ': 'st'}))
    # Only an alphabetic word split at a line ending; never concatenate digits.
    text = re.sub(r'(?<=[A-Za-z])-\n[ \t]*(?=[a-z])', '', text)
    return re.sub(r'\s+', ' ', text).strip()


def read_source(path):
    """Return physical/form-feed pages and explicit reader/error metadata."""
    with path.open('rb') as stream:
        magic = stream.read(5)
    is_pdf = magic == b'%PDF-' or path.suffix.lower() == '.pdf'
    if is_pdf:
        executable = shutil.which('pdftotext')
        if not executable:
            return {'kind': 'pdf', 'reader': None, 'pages': [], 'error': 'pdftotext is unavailable; PDF evidence requires visual review or a readable source.'}
        try:
            result = subprocess.run([executable, '-layout', '-enc', 'UTF-8', str(path), '-'],
                                    capture_output=True, text=True, encoding='utf-8', timeout=30)
        except (OSError, subprocess.TimeoutExpired, UnicodeError) as exc:
            return {'kind': 'pdf', 'reader': 'pdftotext', 'pages': [], 'error': str(exc)}
        if result.returncode:
            return {'kind': 'pdf', 'reader': 'pdftotext', 'pages': [], 'error': result.stderr.strip()}
        text = result.stdout
        kind, reader = 'pdf', 'pdftotext'
    else:
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeError) as exc:
            return {'kind': 'text', 'reader': 'utf-8', 'pages': [], 'error': str(exc)}
        kind, reader = 'text', 'utf-8'
    pages = text.split('\f')
    if text.endswith('\f'):
        pages.pop()
    return {'kind': kind, 'reader': reader, 'pages': pages, 'error': None}


def claimed_page(evidence):
    if 'page' in evidence:
        return evidence['page'], 'explicit'
    # Legacy hints are disclosed, not written back as new evidence.
    locator = evidence['locator']
    for pattern in (r'\bpage\s+(\d+)\b', r'(?:物理第|第)\s*(\d+)\s*页', r'页码\s*(\d+)'):
        match = re.search(pattern, locator, flags=re.I)
        if match and int(match[1]) > 0:
            return int(match[1]), 'legacy_locator'
    return None, 'unscoped'


def check_quote(quote, page, source):
    pages = source['pages']
    if source['error']:
        return 'source_unreadable', [], source['error']
    exact = [i for i, text in enumerate(pages, 1) if quote in text]
    normalized_quote = normalize(quote)
    normalized = [i for i, text in enumerate(pages, 1)
                  if normalized_quote and normalized_quote in normalize(text)]
    matches = sorted(set(exact + normalized))
    if page is not None:
        if page > len(pages):
            return 'page_out_of_range', matches, 'Claimed page exceeds available page count.'
        if page in exact:
            return 'exact_match', matches, 'Quote found literally on the claimed page.'
        if page in normalized:
            return 'normalized_match', matches, 'Quote found after conservative Unicode/whitespace/word-wrap normalization.'
        if matches:
            return 'page_mismatch', matches, 'Quote found on other pages, not the claimed page.'
    elif matches:
        if len(pages) > 1:
            return 'unscoped_match', matches, 'Document-wide match does not establish the intended page; add a supported page claim.'
        return ('exact_match' if exact else 'normalized_match'), matches, 'Single-page source match; no page claim supplied.'
    status = 'needs_visual_review' if source['kind'] == 'pdf' else 'not_found'
    return status, [], 'No text match. Check the source/quote and PDF layout; do not rewrite evidence merely to make it pass.'


def audit(data, base, extra_records=None):
    """Audit original fields and optional separate linkage records without merging them."""
    sources = {}
    for source in data['sources']:
        path = (base / source['path']).resolve()
        try:
            sources[source['source_id']] = read_source(path)
        except OSError as exc:
            sources[source['source_id']] = {'kind': 'unknown', 'reader': None, 'pages': [], 'error': str(exc)}
    groups = {}
    records = [(kind, id_key, record) for kind, id_key in (('studies', 'study_id'), ('observations', 'observation_id'))
               for record in data[kind]]
    records.extend(('linkages', 'link_id', record) for record in (extra_records or []))
    for kind, id_key, record in records:
        for field_name, field in record['fields'].items():
            for index, evidence in enumerate(field['evidence']):
                page, origin = claimed_page(evidence)
                key = (evidence['source_id'], evidence['quote'], page, origin)
                if key not in groups:
                    source = sources[evidence['source_id']]
                    status, matches, detail = check_quote(evidence['quote'], page, source)
                    groups[key] = {'group_id': 'Q' + str(len(groups) + 1), 'source_id': evidence['source_id'],
                                   'source_kind': source['kind'], 'reader': source['reader'],
                                   'source_page_count': len(source['pages']), 'quote': evidence['quote'],
                                   'claimed_page': page, 'page_origin': origin, 'matched_pages': matches,
                                   'status': status, 'detail': detail, 'references': []}
                groups[key]['references'].append({'record_type': kind, 'record_id': record[id_key],
                                                  'field': field_name, 'evidence_index': index,
                                                  'locator': evidence['locator']})
    groups = list(groups.values())
    counts = Counter(group['status'] for group in groups)
    return {'audit_version': '1.0', 'schema_version': data['schema_version'],
            'limits': 'Text/page matching checks quotation presence only, not field meaning, scientific correctness, analysis readiness or human review. Unmatched PDF text may be visible on the rendered page.',
            'summary': {'groups': len(groups), 'occurrences': sum(len(g['references']) for g in groups),
                        'matched_groups': sum(counts[s] for s in MATCHED),
                        'unresolved_groups': sum(count for s, count in counts.items() if s not in MATCHED),
                        'status_counts': dict(counts)}, 'groups': groups}


def write_report(report, out, write_csv):
    out.mkdir(parents=True, exist_ok=False)
    (out / 'audit.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    rows = []
    for group in report['groups']:
        rows.append({key: group[key] for key in ('group_id', 'source_id', 'quote', 'claimed_page', 'page_origin', 'status', 'detail')})
        rows[-1].update(matched_pages=', '.join(map(str, group['matched_pages'])),
                        reference_count=len(group['references']))
    write_csv(out / 'evidence-audit.csv', ['group_id', 'source_id', 'quote', 'claimed_page', 'page_origin', 'matched_pages', 'status', 'reference_count', 'detail'], rows)
    summary = report['summary']
    lines = ['# Evidence audit', '', report['limits'], '',
             f"{summary['occurrences']} references grouped into {summary['groups']} source/quote/page checks.",
             f"Text/page matches: {summary['matched_groups']}; unresolved: {summary['unresolved_groups']}.", '',
             'Matched text does not confirm that a value is interpreted correctly. Review states were not changed.', '',
             '## Status counts', '']
    lines.extend(f'- {key}: {number}' for key, number in sorted(summary['status_counts'].items()))
    lines.extend(['', '## Needs review', ''])
    for group in report['groups']:
        if group['status'] not in MATCHED:
            lines.append(f"- {group['group_id']} [{group['status']}], source {group['source_id']}, claimed page {group['claimed_page']}, candidate pages {group['matched_pages']}: {len(group['references'])} references. {group['detail']}")
    lines.extend(['', 'All original locators and affected record/field references are preserved in audit.json.'])
    (out / 'review.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
