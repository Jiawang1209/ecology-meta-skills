"""Bounded UTF-8 CSV/TSV physical records; no type or scientific inference.

The project dialect accepts CRLF, LF and CR terminators, quoted newlines and
Unicode single-character delimiters. Quotes must enclose an entire field.
Byte spans are zero-based, end-exclusive, and include a field's lexical quotes.
No csv module process-global settings are changed.
"""
from pathlib import Path

DEFAULT_LIMITS = dict(max_bytes=32*1024*1024, max_records=100000,
                      max_cells=250000, max_field_bytes=1024*1024)
HARD_LIMITS = dict(max_bytes=128*1024*1024, max_records=1000000,
                   max_cells=1000000, max_field_bytes=16*1024*1024)


def reader_limits(overrides=None, *, snapshot=False):
    if overrides is None and not snapshot:
        overrides = {}
    if not isinstance(overrides, dict) or set(overrides)-set(DEFAULT_LIMITS):
        raise ValueError('Unknown or invalid delimited reader limits')
    if snapshot and set(overrides) != set(DEFAULT_LIMITS):
        raise ValueError('Delimited reading requires explicit reader limits')
    result = dict(DEFAULT_LIMITS, **overrides)
    for key, value in result.items():
        if type(value) is not int or not 0 < value <= HARD_LIMITS[key]:
            raise ValueError('Invalid delimited reader limit: '+key)
    return result


def reader_options(format, options=None):
    if format not in ('csv', 'tsv'):
        raise ValueError('Delimited format must be csv or tsv')
    if options is None:
        options = {}
    if not isinstance(options, dict) or set(options)-{'encoding', 'delimiter'}:
        raise ValueError('Unknown delimited reader options')
    result = dict(encoding='utf-8-sig', delimiter=',' if format == 'csv' else '\t')
    result.update(options)
    delimiter = result['delimiter']
    if result['encoding'] != 'utf-8-sig':
        raise ValueError('Only UTF-8 with optional BOM is supported')
    if (not isinstance(delimiter, str) or len(delimiter) != 1
            or delimiter in ('\n', '\r', '\x00', '"')):
        raise ValueError('Invalid delimited reader delimiter')
    try:
        delimiter.encode('utf-8', 'strict')
    except UnicodeError as exc:
        raise ValueError('Delimiter must be valid UTF-8') from exc
    return result


class _ReadError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _require(condition, message):
    if not condition:
        raise _ReadError('limit_exceeded', message)


def _parse(body, data):
    limits = data['limits']
    delimiter = data['reader_options']['delimiter'].encode('utf-8')
    size = len(body)
    offset = data['bom_bytes']
    line = 1
    total_cells = 0
    records = data['records']
    width = None
    while offset < size:
        _require(len(records) < limits['max_records'], 'Delimited input exceeds max_records')
        record_start = offset
        line_start = line
        cells = []
        # A physically blank line is retained with zero cells, distinct from "".
        if body[offset] not in (10, 13):
            while True:
                _require(total_cells < limits['max_cells'], 'Delimited input exceeds max_cells')
                start = offset
                field_line_start = line
                quoted = offset < size and body[offset] == 34
                state = 'quoted' if quoted else 'unquoted'
                if quoted:
                    offset += 1
                while offset < size:
                    value = body[offset]
                    if state != 'quoted' and (body.startswith(delimiter, offset) or value in (10, 13)):
                        break
                    if state == 'closed':
                        raise _ReadError('malformed_quote', 'Unexpected character after closing quote')
                    if value == 34:
                        if state == 'unquoted':
                            raise _ReadError('malformed_quote', 'Quote inside unquoted field')
                        if offset+1 < size and body[offset+1] == 34:
                            offset += 2
                        else:
                            offset += 1
                            state = 'closed'
                    elif value in (10, 13):
                        offset += 2 if body.startswith(b'\r\n', offset) else 1
                        line += 1
                    else:
                        offset += 1
                    _require(offset-start <= limits['max_field_bytes'], 'Delimited field exceeds max_field_bytes')
                _require(offset-start <= limits['max_field_bytes'], 'Delimited field exceeds max_field_bytes')
                if state == 'quoted':
                    raise _ReadError('malformed_quote', 'Unclosed quoted field')
                raw = body[start:offset].decode('utf-8')
                text = raw[1:-1].replace('""', '"') if quoted else raw
                physical_cell = len(cells)+1
                cells.append(dict(physical_cell=physical_cell, text=text, raw_text=raw,
                                  raw_span=[start, offset], physical_line_start=field_line_start,
                                  physical_line_end=line, quoted=quoted,
                                  locator=dict(kind='delimited_cell', record=len(records)+1,
                                               physical_cell=physical_cell)))
                total_cells += 1
                if offset < size and body.startswith(delimiter, offset):
                    offset += len(delimiter)
                    continue
                break
        record_end = offset
        line_end = line
        if offset < size:
            offset += 2 if body.startswith(b'\r\n', offset) else 1
            line += 1
        record = dict(record=len(records)+1, text=body[record_start:record_end].decode('utf-8'),
                      raw_span=[record_start, record_end], physical_line_start=line_start,
                      physical_line_end=line_end, cells=cells,
                      terminator=dict(text=body[record_end:offset].decode('utf-8'),
                                      raw_span=[record_end, offset]))
        records.append(record)
        locator = dict(kind='delimited_record', record=record['record'])
        if not cells:
            data['warnings'].append(dict(code='blank_record', locator=locator))
        if width is None:
            width = len(cells)
            seen = {}
            for cell in cells:
                seen.setdefault(cell['text'], []).append(cell['physical_cell'])
            for text, positions in seen.items():
                if len(positions) > 1:
                    data['warnings'].append(dict(code='duplicate_first_record_text', locator=locator,
                                                 text=text, physical_cells=positions))
        elif len(cells) != width:
            data['warnings'].append(dict(code='record_width_mismatch', locator=locator,
                                         first_record_cells=width, actual=len(cells)))
    data['record_count'] = len(records)
    data['cell_count'] = total_cells


def read_delimited(path, options=None, limits=None, *, format='csv'):
    """Read an entire bounded source or return read_error with no partial records.

    max_field_bytes counts the raw UTF-8 lexical field, including enclosing and
    escaped quotes. First-record duplicate warnings do not declare a header.
    Strings such as NA, NaN, 001 and formula-like text remain verbatim strings.
    """
    limits = reader_limits(limits)
    options = reader_options(format, options)
    data = dict(format=format, status='read', complete=False, scope=[], warnings=[],
                blocks=[], tables=[], pages=[], records=[], limits=limits,
                backend=dict(reader='delimited', version='1.0'), reader_options=options,
                review=dict(status='unreviewed', human_reviewed=False),
                header_interpretation='not_performed',
                text_rules=dict(encoding='strict UTF-8; optional initial BOM excluded from first record',
                                field='verbatim string; enclosing quotes removed and doubled quotes decoded',
                                raw_span='zero-based end-exclusive original byte offsets; lexical quotes included',
                                record='raw text excludes terminator; blank physical lines have zero cells',
                                physical_lines='1-based; CRLF is one break, CR and LF each one break',
                                field_budget='raw bytes including enclosing/escaped quotes'))
    try:
        with Path(path).open('rb') as source:
            _require(source.seek(0, 2) <= limits['max_bytes'], 'Delimited input exceeds max_bytes')
            source.seek(0)
            body = source.read(limits['max_bytes']+1)
        _require(len(body) <= limits['max_bytes'], 'Delimited input exceeds max_bytes')
        # Validate before byte parsing; syntax bytes cannot hide in UTF-8 continuations.
        try:
            body.decode('utf-8', 'strict')
        except UnicodeError as exc:
            raise _ReadError('encoding_unsupported', 'Only strict UTF-8 with optional BOM is supported') from exc
        data.update(source_bytes=len(body), bom_bytes=3 if body.startswith(b'\xef\xbb\xbf') else 0)
        _parse(body, data)
        data.update(complete=True, scope=['all source bytes; physical delimited records/cells; no header, type or scientific interpretation'])
    except _ReadError as exc:
        data.update(status='read_error', complete=False, records=[], warnings=[], scope=[],
                    error=dict(code=exc.code, message=str(exc)))
    return data
