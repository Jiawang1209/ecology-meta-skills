"""Lossless, bounded search RIS recipe/1; not an exhaustive RIS dialect parser.

Raw bytes are the authority. All spans are original zero-based byte half-open
intervals, except occurrence line_span, which gives inclusive 1-based lines.
Only CR, LF, and CRLF delimit physical lines. No source instruction is executed.
"""
import datetime
import re

from search_contract import ContractError, fail, integer, sha256
from search_records import normalize_doi

MIB = 1024 * 1024
LIMITS = {'max_import_bytes': 16 * MIB, 'max_import_records': 10000,
          'max_field_chars': MIB, 'max_line_bytes': MIB, 'max_lines': 200000,
          'max_entries': 100000, 'max_entries_per_record': 4096}
HEADER = re.compile(r'^([A-Z][A-Z0-9]) {1,2}-(?: (.*))?$', re.DOTALL)
TAGLIKE = re.compile(r'^[A-Za-z0-9]{2}[ \t]*-')
CONTROL_LIKE = re.compile(r'^(?:TY|ER)(?:$|[ \t])', re.IGNORECASE)
BLANK_CODEPOINTS = frozenset(list(range(9, 14)) + [0x20, 0x85, 0xa0, 0x1680] +
                            list(range(0x2000, 0x200b)) +
                            [0x2028, 0x2029, 0x202f, 0x205f, 0x3000])
KNOWN_TYPES = frozenset(('JOUR', 'BOOK', 'CHAP', 'CONF', 'THES', 'RPRT', 'ELEC', 'GEN'))
SINGLETONS = {'source_id': ('ID',), 'title': ('TI', 'T1'),
              'container': ('JO', 'JF', 'T2'), 'abstract': ('AB', 'N2')}
DATE_TAGS = frozenset(('PY', 'Y1', 'DA', 'Y2'))
KNOWN_TAGS = frozenset(('ID', 'TI', 'T1', 'JO', 'JF', 'T2', 'AB', 'N2', 'AU', 'A1',
                        'A2', 'A3', 'KW', 'DO', 'PY', 'Y1', 'DA', 'Y2', 'LA', 'UR'))


def is_blank(value):
    """Fixed recipe B; unlike str.strip/isspace this excludes e.g. U+001C."""
    return all(ord(char) in BLANK_CODEPOINTS for char in value)


def _limits(overrides):
    result = dict(LIMITS)
    if overrides is not None:
        if type(overrides) is not dict or not set(overrides).issubset(LIMITS):
            fail('RIS limits must contain only the supported limit names')
        for key, value in overrides.items():
            integer(value, 'RIS ' + key, minimum=1, maximum=LIMITS[key])
            result[key] = value
    return result


def _error(message, line, offset):
    # Messages contain no arbitrary source values or unbounded line text.
    fail('RIS line %d byte %d: %s' % (line, offset, message))


def _lines(raw, limits):
    """Scan byte boundaries before decoding; yield one bounded physical line."""
    offset, number, size = 0, 0, len(raw)
    while offset < size:
        start = offset
        while offset < size and raw[offset] not in (10, 13):
            offset += 1
            if offset - start > limits['max_line_bytes']:
                _error('physical line exceeds byte limit', number + 1, start)
        content_end = offset
        if offset < size:
            if raw[offset] == 13 and offset + 1 < size and raw[offset + 1] == 10:
                offset += 2
            else:
                offset += 1
        number += 1
        if number > limits['max_lines']:
            _error('physical line count exceeds limit', number, start)
        if offset - start > limits['max_line_bytes']:
            _error('physical line exceeds byte limit', number, start)
        content_start = start + (3 if start == 0 and raw.startswith(b'\xef\xbb\xbf') else 0)
        try:
            content = raw[content_start:content_end].decode('utf-8', errors='strict')
        except UnicodeError:
            _error('invalid UTF-8', number, content_start)
        if '\ufeff' in content:
            _error('BOM is permitted only at byte zero', number, content_start)
        yield {'line': number, 'line_span': [start, offset],
               'content_span': [content_start, content_end],
               'value_span': [content_start, content_end], 'prefix': '',
               'terminator': raw[content_end:offset].decode('ascii'), 'text': content}


def _header_segment(segment, value):
    item = dict(segment)
    # Header codes/separators are ASCII; value may be multibyte Unicode.
    prefix_chars = len(segment['text']) - len(value)
    item['prefix'] = segment['text'][:prefix_chars]
    item['text'] = value
    item['value_span'] = [segment['content_span'][0] + prefix_chars, segment['content_span'][1]]
    return item


def _date(value):
    parts = value.split('/', 3)
    part = parts[3] if len(parts) == 4 else None
    calendar_parts = parts[:3]
    errors = []
    parsed = None
    if '/' not in value and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        calendar_parts = value.split('-')
    if (not calendar_parts or not re.fullmatch(r'[0-9]{4}', calendar_parts[0]) or
            any(component and not re.fullmatch(r'[0-9]{2}', component)
                for component in calendar_parts[1:])):
        errors.append('invalid_date_shape')
    else:
        year = int(calendar_parts[0])
        month = int(calendar_parts[1]) if len(calendar_parts) > 1 and calendar_parts[1] else None
        day = int(calendar_parts[2]) if len(calendar_parts) > 2 and calendar_parts[2] else None
        if day is not None and month is None:
            errors.append('day_without_month')
        else:
            try:
                datetime.date(year, month if month is not None else 1, day if day is not None else 1)
            except ValueError:
                errors.append('invalid_calendar_date')
            else:
                parsed = {'year': year, 'month': month, 'day': day,
                          'precision': 'day' if day is not None else 'month' if month is not None else 'year'}
    if part:
        errors.append('whitespace_date_part' if is_blank(part) else 'uninterpreted_date_part')
    return parsed, part, errors


def _metadata(record):
    entries, issues = record['entries'], record['issues']
    if is_blank(record['type']):
        issues.append({'code': 'missing_type'})
    elif record['type'] not in KNOWN_TYPES:
        issues.append({'code': 'unsupported_type'})
    for index, entry in enumerate(entries):
        value, tag = entry['joined_value'], entry['tag']
        if is_blank(value):
            issues.append({'code': 'empty_value' if not value else 'whitespace_only_value', 'entry_index': index})
        if tag not in KNOWN_TAGS:
            issues.append({'code': 'uninterpreted_tag', 'entry_index': index})
    derived = {}
    for name, tags in SINGLETONS.items():
        indexes = [i for i, entry in enumerate(entries) if entry['tag'] in tags]
        value = None
        if len(indexes) != 1:
            issues.append({'code': 'missing_singleton' if not indexes else 'repeated_singleton', 'field': name})
        elif is_blank(entries[indexes[0]]['joined_value']):
            issues.append({'code': 'empty_singleton', 'field': name})
        else:
            value = entries[indexes[0]]['joined_value']
        derived[name] = {'value': value, 'entry_indexes': indexes}
    for name, tags in [('authors', ('AU', 'A1')), ('keywords', ('KW',)),
                       ('languages', ('LA',)), ('urls', ('UR',))]:
        derived[name] = [{'entry_index': i, 'value': entry['joined_value']}
                         for i, entry in enumerate(entries) if entry['tag'] in tags]
    derived['contributors'] = [{'entry_index': i, 'tag': entry['tag'], 'value': entry['joined_value']}
                               for i, entry in enumerate(entries) if entry['tag'] in ('A2', 'A3')]
    dois = [{'entry_index': i, **normalize_doi(entry['joined_value'])}
            for i, entry in enumerate(entries) if entry['tag'] == 'DO']
    doi_value = None
    if len(dois) != 1:
        issues.append({'code': 'missing_singleton' if not dois else 'repeated_singleton', 'field': 'doi'})
    elif is_blank(dois[0]['raw']):
        issues.append({'code': 'empty_singleton', 'field': 'doi'})
    else:
        doi_value = dois[0]['normalized']
        if doi_value is None:
            issues.append({'code': 'invalid_doi', 'entry_index': dois[0]['entry_index']})
    derived['doi'] = {'value': doi_value, 'entry_indexes': [d['entry_index'] for d in dois], 'entries': dois}
    derived['dates'] = []
    for i, entry in enumerate(entries):
        if entry['tag'] in DATE_TAGS:
            parsed, part, date_issues = _date(entry['joined_value'])
            derived['dates'].append({'entry_index': i, 'tag': entry['tag'], 'raw': entry['joined_value'],
                                     'parsed': parsed, 'part': part, 'issues': date_issues})
        if entry['tag'] == 'LA':
            issues.append({'code': 'empty_language' if is_blank(entry['joined_value']) else 'unmapped_language_declaration', 'entry_index': i})
    record['derived'] = derived


def parse_ris(raw, *, limits=None):
    """Return deterministic lossless records, rejecting unsupported syntax whole.

    limits may only lower named recipe caps. Source bytes are bounded before any
    complete SHA; read_bounded in the importer also enforces an actual read cap.
    """
    caps = _limits(limits)
    if type(raw) is not bytes:
        fail('RIS input must be bytes')
    if len(raw) > caps['max_import_bytes']:
        _error('source exceeds byte limit (no complete source SHA)', 1, 0)
    source_sha = sha256(raw)
    records, separators, current, active, total_entries = [], [], None, None, 0
    active_chars = 0
    for segment in _lines(raw, caps):
        content = segment['text']
        match = HEADER.fullmatch(content)
        if match:
            tag, value = match.group(1), match.group(2) or ''
            proof = _header_segment(segment, value)
            if tag == 'TY':
                if current is not None:
                    _error('nested TY is not permitted', segment['line'], segment['line_span'][0])
                if len(records) >= caps['max_import_records']:
                    _error('record count exceeds limit', segment['line'], segment['line_span'][0])
                if len(value) > caps['max_field_chars']:
                    _error('type exceeds field character limit', segment['line'], segment['line_span'][0])
                ordinal = len(records) + 1
                current = {'occurrence_id': 'ris-occ-' + sha256((source_sha + ':' + str(ordinal)).encode('ascii')),
                           'ris_record_number': ordinal, 'byte_span': [segment['content_span'][0], None],
                           'line_span': [segment['line'], None], 'type': value,
                           'controls': {'ty': proof}, 'entries': [], 'padding': [], 'derived': {}, 'issues': []}
                active = None
            elif tag == 'ER':
                if current is None:
                    _error('ER outside a record', segment['line'], segment['line_span'][0])
                if value != '':
                    _error('ER must have empty value', segment['line'], segment['line_span'][0])
                current['controls']['er'] = proof
                current['byte_span'][1] = segment['line_span'][1]
                current['line_span'][1] = segment['line']
                for entry in current['entries']:
                    entry['joined_value'] = '\n'.join(item['text'] for item in entry['segments'])
                _metadata(current)
                records.append(current)
                current, active = None, None
            else:
                if current is None:
                    _error('tag outside TY/ER record', segment['line'], segment['line_span'][0])
                total_entries += 1
                if total_entries > caps['max_entries'] or len(current['entries']) >= caps['max_entries_per_record']:
                    _error('ordinary entry count exceeds limit', segment['line'], segment['line_span'][0])
                if len(value) > caps['max_field_chars']:
                    _error('field exceeds character limit', segment['line'], segment['line_span'][0])
                active = {'tag': tag, 'segments': [proof], 'joined_value': value}
                current['entries'].append(active)
                active_chars = len(value)
            continue
        left = content.lstrip(' \t')
        if TAGLIKE.match(left) or CONTROL_LIKE.match(left):
            _error('unsupported malformed tag-like line', segment['line'], segment['line_span'][0])
        padding = not content or all(char in ' \t' for char in content)
        if current is None:
            if not padding:
                _error('data outside TY/ER record', segment['line'], segment['line_span'][0])
            separators.append(segment)
        elif active is None:
            if not padding:
                _error('continuation cannot attach to TY', segment['line'], segment['line_span'][0])
            current['padding'].append(segment)
        else:
            if active_chars + 1 + len(content) > caps['max_field_chars']:
                _error('joined field exceeds character limit', segment['line'], segment['line_span'][0])
            active['segments'].append(segment)
            active_chars += 1 + len(content)
    if current is not None:
        _error('missing ER at EOF', current['line_span'][0], current['byte_span'][0])
    if not records:
        _error('empty intake has no TY/ER records', 1, 0)
    return {'schema_version': 'search-ris-records/1', 'source_sha256': source_sha,
            'bom_span': [0, 3] if raw.startswith(b'\xef\xbb\xbf') else None,
            'separators': separators, 'occurrences': records}
