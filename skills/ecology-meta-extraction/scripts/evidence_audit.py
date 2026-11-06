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
    if path.suffix.lower() == '.docx':
        from attachment_readers import read_docx
        reading = read_docx(path.read_bytes())
        units = [dict(ref={'kind': 'docx_block', 'body_child_index': block['body_child_index']},
                      text=block['text'], locator=block['locator'])
                 for block in reading['blocks'] if block['kind'] == 'paragraph']
        units.extend(dict(ref={'kind': 'docx_cell', 'table': table['table_index'],
                               'row': row['row_index'], 'physical_cell': cell['cell_index']},
                          text=cell['text'], locator=cell['locator'])
                     for table in reading['tables'] for row in table['rows'] for cell in row['cells'])
        return dict(kind='docx', reader='attachment_readers.read_docx', pages=[], units=units,
                    error=reading.get('error', {}).get('message'),
                    reader_status=reading['status'], reader_scope=reading['scope'],
                    reader_warnings=reading['warnings'])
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


def claimed_docx_ref(evidence):
    """Accept explicit refs first, or only these complete historical locators."""
    if 'ref' in evidence:
        return evidence['ref'], 'explicit'
    locator = evidence['locator']
    match = re.fullmatch(r'DOCX word/document\.xml physical Table ([1-9][0-9]*), row ([1-9][0-9]*), cell ([1-9][0-9]*); no rendered page', locator)
    if match:
        return dict(kind='docx_cell', table=int(match[1]), row=int(match[2]), physical_cell=int(match[3])), 'legacy_locator'
    match = re.fullmatch(r'DOCX word/document\.xml direct body child ([1-9][0-9]*); no rendered page', locator)
    if match:
        return dict(kind='docx_block', body_child_index=int(match[1])), 'legacy_locator'
    return None, 'unscoped'


def check_docx_quote(quote, ref, page, source):
    """Check one physical paragraph/cell, never the concatenated body or table."""
    if source['error']:
        return 'source_unreadable', [], None, source['error']
    units = source['units']
    normalized_quote = normalize(quote)
    exact = {i for i, unit in enumerate(units) if quote in unit['text']}
    normalized = {i for i, unit in enumerate(units) if normalized_quote and normalized_quote in normalize(unit['text'])}
    matches = [units[i]['locator'] for i in sorted(exact | normalized)]
    target = next((i for i, unit in enumerate(units) if unit['ref'] == ref), None)
    locator = units[target]['locator'] if target is not None else None
    if page is not None:
        return 'unsupported_page_claim', matches, locator, 'Word pages are not rendered; a page claim cannot be certified by a physical XML ref.'
    if ref is None:
        if matches:
            return 'unscoped_match', matches, None, 'Quote found in a physical paragraph/cell; add an explicit DOCX structural ref to establish its intended location.'
    elif target is None:
        return 'locator_out_of_range', matches, None, 'No readable direct body paragraph or physical cell exists at the claimed ref.'
    elif target in exact:
        return 'exact_match', matches, locator, 'Quote found literally in the claimed physical paragraph/cell; no rendered page or scientific support is certified.'
    elif target in normalized:
        return 'normalized_match', matches, locator, 'Quote found in the claimed physical paragraph/cell after conservative normalization.'
    elif matches:
        return 'locator_mismatch', matches, locator, 'Quote found in other physical paragraphs/cells, not the claimed ref.'
    return 'not_found', [], locator, 'No quote match within any single read paragraph/cell. Unread story parts and cross-cell/body joins cannot establish a match.'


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
                source = sources[evidence['source_id']]
                ref, ref_origin = (claimed_docx_ref(evidence) if source['kind'] == 'docx' else
                                   (evidence.get('ref'), 'explicit' if 'ref' in evidence else 'unscoped'))
                key = (evidence['source_id'], evidence['quote'], page, origin,
                       json.dumps(ref, sort_keys=True), ref_origin)
                if key not in groups:
                    if source['kind'] == 'docx':
                        status, locators, locator, detail = check_docx_quote(evidence['quote'], ref, page, source)
                        matches = []
                    elif ref is not None and not source['error']:
                        status, matches, detail = 'unsupported_ref', [], 'DOCX structural refs cannot certify a non-DOCX source.'
                    else:
                        status, matches, detail = check_quote(evidence['quote'], page, source)
                    groups[key] = {'group_id': 'Q' + str(len(groups) + 1), 'source_id': evidence['source_id'],
                                   'source_kind': source['kind'], 'reader': source['reader'],
                                   'source_page_count': len(source['pages']), 'quote': evidence['quote'],
                                   'claimed_page': page, 'page_origin': origin, 'matched_pages': matches,
                                   'status': status, 'detail': detail, 'references': []}
                    if source['kind'] == 'docx' or ref is not None:
                        groups[key].update(claimed_ref=ref, ref_origin=ref_origin)
                    if source['kind'] == 'docx':
                        groups[key].update(claimed_locator=locator, matched_locators=locators,
                                           source_access=next(s['access'] for s in data['sources'] if s['source_id'] == evidence['source_id']),
                                           **{k: source[k] for k in ('reader_status', 'reader_scope', 'reader_warnings')})
                reference = {'record_type': kind, 'record_id': record[id_key],
                             'field': field_name, 'evidence_index': index, 'locator': evidence['locator']}
                if 'ref' in evidence:
                    reference['ref'] = evidence['ref']
                groups[key]['references'].append(reference)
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
    structural = any('claimed_ref' in group for group in report['groups'])
    extra_columns = (['claimed_ref', 'ref_origin', 'claimed_locator', 'matched_locators',
                      'source_access', 'reader_status', 'reader_scope', 'reader_warnings'] if structural else [])
    for group in report['groups']:
        rows.append({key: group[key] for key in ('group_id', 'source_id', 'quote', 'claimed_page', 'page_origin', 'status', 'detail')})
        rows[-1].update(matched_pages=', '.join(map(str, group['matched_pages'])),
                        reference_count=len(group['references']))
        rows[-1].update({key: json.dumps(group[key], ensure_ascii=False) if isinstance(group.get(key), (dict, list))
                        else group.get(key, '') for key in extra_columns})
    write_csv(out / 'evidence-audit.csv', ['group_id', 'source_id', 'quote', 'claimed_page', 'page_origin', 'matched_pages', 'status', 'reference_count', 'detail'] + extra_columns, rows)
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
    docx_sources = {group['source_id']: group for group in report['groups'] if group['source_kind'] == 'docx'}
    if docx_sources:
        lines.extend(['', '## DOCX scope', '',
                      'Each match covers only one direct body paragraph or physical cell; no rendered pages, complete-document coverage, scientific interpretation or human review is certified.', ''])
        for source_id, group in docx_sources.items():
            lines.append(f"- {source_id}: declared access {group['source_access']}; reader status {group['reader_status']}; scope: " + '; '.join(group['reader_scope']))
            lines.append('  Reader warnings: ' + json.dumps(group['reader_warnings'], ensure_ascii=False))
    lines.extend(['', 'All original locators and affected record/field references are preserved in audit.json.'])
    (out / 'review.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
