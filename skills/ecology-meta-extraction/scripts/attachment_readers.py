"""Offline physical DOCX/PDF readings, pinned to a replayable B1 snapshot.

No scientific classification, OCR, rendered Word page assignment or PDF table
inference is performed. Locators describe physical XML cells or PDF page lines.
"""
import io
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
import zlib

import content_inventory as inventory
from extraction import digest, load
import delimited_reader
import xlsx_reader

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
Q = '{'+W+'}'
REL = '{http://schemas.openxmlformats.org/package/2006/relationships}'
DEFAULT_LIMITS = dict(max_xml_bytes=32*1024*1024, max_xml_nodes=200000,
                      max_xml_depth=128, max_pages=1000, process_timeout=30,
                      max_process_output_bytes=32*1024*1024)
HARD_LIMITS = dict(max_xml_bytes=128*1024*1024, max_xml_nodes=2000000,
                   max_xml_depth=512, max_pages=10000, process_timeout=300,
                   max_process_output_bytes=128*1024*1024)

class ReadingError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _limits(overrides):
    if set(overrides)-set(DEFAULT_LIMITS):
        raise ValueError('Unknown reader limit')
    result = dict(DEFAULT_LIMITS, **overrides)
    for key, value in result.items():
        numeric = type(value) in (int, float) if key == 'process_timeout' else type(value) is int
        if not numeric or not 0 < value <= HARD_LIMITS[key]:
            raise ValueError('Invalid reader limit: '+key)
    return result


def _base(format, limits):
    return dict(format=format, status='read', scope=[], warnings=[], blocks=[], tables=[], pages=[],
                review=dict(status='unreviewed', human_reviewed=False), limits=limits,
                backend=dict(reader='attachment_readers', version='1.0'))


def _warning(data, code, locator=None, **details):
    item = dict(code=code, **details)
    if locator is not None:
        item['locator'] = locator
    data['warnings'].append(item)
    data['status'] = 'partial'


def _failure(data, exc):
    # Do not retain partly parsed tables after an invalid/over-limit document.
    data.update(status='read_error', blocks=[], tables=[], pages=[], scope=[],
                error=dict(code=exc.code if isinstance(exc, ReadingError) else 'invalid_document',
                           message=str(exc)))
    return data


def _xml(body, limits):
    if len(body) > limits['max_xml_bytes']:
        raise ReadingError('limit_exceeded', 'XML exceeds max_xml_bytes')
    # OOXML emitted by this reader is UTF-8 only. Reject other encodings before
    # declaration scanning, so UTF-16 cannot hide a DTD/entity declaration.
    try:
        text = body.decode('utf-8-sig')
    except UnicodeError as exc:
        raise ReadingError('xml_encoding', 'Only UTF-8 XML is supported') from exc
    if '\x00' in text or re.search(r'<\!\s*(?:DOCTYPE|ENTITY)\b', text, re.I):
        raise ReadingError('xml_declaration_forbidden', 'DTD/ENTITY or NUL is forbidden')
    parser = ET.XMLPullParser(events=('start', 'end'))
    depth = count = 0
    root = None
    try:
        for start in range(0, len(text), 4096):
            parser.feed(text[start:start+4096])
            for event, element in parser.read_events():
                if event == 'start':
                    depth += 1; count += 1
                    if root is None:
                        root = element
                    if depth > limits['max_xml_depth'] or count > limits['max_xml_nodes']:
                        raise ReadingError('limit_exceeded', 'XML exceeds node/depth limit')
                else:
                    depth -= 1
        parser.close()
    except ET.ParseError as exc:
        raise ReadingError('xml_malformed', 'Malformed XML: '+str(exc)) from exc
    if root is None:
        raise ReadingError('xml_malformed', 'Empty XML part')
    return root


def _locator(path):
    return dict(part='word/document.xml', element_path=path)


def _integer(parent, name, default, minimum):
    elements = parent.findall(Q+name) if parent is not None else []
    if not elements:
        return default
    if len(elements) != 1:
        raise ReadingError('invalid_grid', 'Duplicate '+name)
    value = elements[0].get(Q+'val')
    if value is None or not re.fullmatch(r'[0-9]+', value) or len(value) > 8 or int(value) < minimum:
        raise ReadingError('invalid_grid', 'Invalid '+name)
    return int(value)


def _merge(parent, name):
    elements = parent.findall(Q+name) if parent is not None else []
    if not elements:
        return None
    if len(elements) != 1:
        raise ReadingError('invalid_merge', 'Duplicate '+name)
    value = elements[0].get(Q+'val', 'continue')
    if value not in ('restart', 'continue'):
        raise ReadingError('invalid_merge', 'Invalid '+name)
    return value


def _paragraph(element, path, data):
    parts = []
    drawing_count = sum(e.tag in (Q+'drawing', Q+'pict') for e in element.iter())
    ignored = {Q+'drawing':'drawing_not_read', Q+'pict':'drawing_not_read',
               Q+'ins':'revision_not_read', Q+'del':'revision_not_read',
               Q+'moveFrom':'revision_not_read', Q+'moveTo':'revision_not_read',
               Q+'txbxContent':'textbox_not_read',
               Q+'object':'embedded_object_not_read', Q+'sdt':'structured_content_not_read',
               Q+'customXml':'custom_xml_not_read', Q+'subDoc':'subdocument_not_read',
               '{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent':'alternate_content_not_read'}
    def visit(node):
        if node.tag in ignored:
            _warning(data, ignored[node.tag], _locator(path))
            return
        if node.tag == Q+'t':
            parts.append(node.text or '')
        elif node.tag == Q+'tab':
            parts.append('\t')
        elif node.tag in (Q+'br', Q+'cr'):
            parts.append('\n')
        elif node.tag in (Q+'instrText', Q+'fldChar', Q+'sym', Q+'footnoteReference', Q+'endnoteReference'):
            _warning(data, 'inline_content_not_read', _locator(path), element=node.tag)
        else:
            for child in node:
                visit(child)
    visit(element)
    return dict(text=''.join(parts), locator=_locator(path), drawing_count=drawing_count)


def _table(table, index, body_index, path, data):
    grids = table.findall(Q+'tblGrid')
    if len(grids) > 1:
        raise ReadingError('invalid_grid', 'Duplicate tblGrid')
    declared = len(grids[0].findall(Q+'gridCol')) if grids else None
    result = dict(table_id='T'+str(index), table_index=index, body_child_index=body_index,
                  locator=_locator(path), declared_grid_columns=declared, rows=[])
    for child in table:
        if child.tag not in (Q+'tblPr', Q+'tblGrid', Q+'tr'):
            _warning(data, 'table_child_not_read', _locator(path), element=child.tag)
    for ri, row in enumerate(table.findall(Q+'tr'), 1):
        row_path = path+'/w:tr['+str(ri)+']'
        props = row.find(Q+'trPr')
        before = _integer(props, 'gridBefore', 0, 0)
        after = _integer(props, 'gridAfter', 0, 0)
        r = dict(row_index=ri, grid_before=before, grid_after=after,
                 locator=_locator(row_path), cells=[])
        column = before+1
        for child in row:
            if child.tag not in (Q+'trPr', Q+'tc'):
                _warning(data, 'row_child_not_read', _locator(row_path), element=child.tag)
        for ci, cell in enumerate(row.findall(Q+'tc'), 1):
            cell_path = row_path+'/w:tc['+str(ci)+']'
            props = cell.find(Q+'tcPr')
            span = _integer(props, 'gridSpan', 1, 1)
            c = dict(cell_index=ci, grid_column_start=column, grid_span=span,
                     v_merge=_merge(props, 'vMerge'), h_merge=_merge(props, 'hMerge'),
                     locator=_locator(cell_path), paragraphs=[])
            for pi, paragraph in enumerate(cell.findall(Q+'p'), 1):
                p = _paragraph(paragraph, cell_path+'/w:p['+str(pi)+']', data)
                p['paragraph_index'] = pi
                c['paragraphs'].append(p)
            c['text'] = '\n'.join(p['text'] for p in c['paragraphs'])
            for child in cell:
                if child.tag not in (Q+'tcPr', Q+'p'):
                    _warning(data, 'nested_table_not_read' if child.tag == Q+'tbl' else 'cell_child_not_read',
                             _locator(cell_path), element=child.tag)
            r['cells'].append(c); column += span
        r['physical_grid_width'] = column-1+after
        if declared is not None and r['physical_grid_width'] != declared:
            _warning(data, 'grid_width_mismatch', _locator(row_path), declared=declared,
                     actual=r['physical_grid_width'])
        result['rows'].append(r)
    return result


def read_docx(body, *, office_limits=None, **overrides):
    """Read direct body paragraphs/tables; preserve physical cells, never fill merges.

    Tables nested in cells, revisions, drawings and other story parts are outside
    scope and produce partial coverage warnings. Cell text joins direct paragraph
    texts with one LF; paragraph text preserves w:t/tab/br/cr order and whitespace.
    """
    limits = _limits(overrides)
    data = _base('docx', limits)
    office_limits = inventory._limits(office_limits or {})
    data['office_limits'] = office_limits
    data['backend']['xml_parser'] = 'xml.etree.ElementTree '+ET.VERSION
    data['text_rules'] = dict(paragraph='w:t verbatim; w:tab=TAB; w:br/w:cr=LF; no stripping',
                              cell='direct physical w:p texts joined with LF',
                              word_pages='not_rendered')
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            # B1 already checks Office internals for integrated reads. Retain the
            # same bounded checks for callers of this standalone format reader.
            budget = inventory._Budget(office_limits)
            entries = inventory._entries(archive, office_limits)
            parts = {}
            for entry in entries:
                payload = inventory._read_member(archive, entry, budget)
                if entry.filename == 'word/document.xml' or entry.filename.endswith('.rels'):
                    parts[entry.filename] = payload
                if (re.match(r'word/(?:header|footer|footnotes|endnotes|comments)', entry.filename)
                        or entry.filename.startswith('word/embeddings/')):
                    _warning(data, 'outside_body_part_not_read', part=entry.filename)
            if '[Content_Types].xml' not in {e.filename for e in entries}:
                raise ReadingError('missing_content_types', 'No [Content_Types].xml')
            if 'word/document.xml' not in parts:
                raise ReadingError('missing_document_part', 'No word/document.xml')
            root = _xml(parts['word/document.xml'], limits)
            if root.tag != Q+'document':
                raise ReadingError('xml_namespace', 'Unsupported Word document namespace/root')
            bodies = root.findall(Q+'body')
            if len(bodies) != 1:
                raise ReadingError('missing_body', 'Expected exactly one physical Word body')
            for name, payload in parts.items():
                if name.endswith('.rels'):
                    rel = _xml(payload, limits)
                    if rel.tag != REL+'Relationships':
                        raise ReadingError('xml_namespace', 'Unsupported relationship namespace/root')
                    for entry in rel:
                        if entry.get('TargetMode') == 'External':
                            _warning(data, 'external_relationship_not_followed', part=name,
                                     target=entry.get('Target'))
            for bi, element in enumerate(bodies[0], 1):
                path = '/w:document/w:body/*['+str(bi)+']'
                if element.tag == Q+'p':
                    block = dict(kind='paragraph', body_child_index=bi, **_paragraph(element, path, data))
                elif element.tag == Q+'tbl':
                    table = _table(element, len(data['tables'])+1, bi, path, data)
                    data['tables'].append(table)
                    block = dict(kind='table', body_child_index=bi, table_id=table['table_id'], locator=_locator(path))
                elif element.tag == Q+'sectPr':
                    block = dict(kind='section_properties', body_child_index=bi, locator=_locator(path))
                else:
                    block = dict(kind='unsupported', body_child_index=bi, element=element.tag, locator=_locator(path))
                    _warning(data, 'body_child_not_read', _locator(path), element=element.tag)
                data['blocks'].append(block)
            # Detect revision metadata in properties too; no silent completeness.
            if any(e.tag in {Q+'ins',Q+'del',Q+'moveFrom',Q+'moveTo',Q+'cellMerge',Q+'cellIns',Q+'cellDel'} for e in root.iter()):
                _warning(data, 'revision_not_read')
            if any(e.tag.startswith(Q) and e.tag[len(Q):].endswith('Change') for e in root.iter()):
                _warning(data, 'revision_properties_not_read')
            data['scope'] = ['word/document.xml direct physical body paragraphs and tables',
                             'direct table rows/cells and their direct paragraphs; no rendered pages']
    except (ReadingError, ValueError, zipfile.BadZipFile, RuntimeError, NotImplementedError, zlib.error, EOFError) as exc:
        return _failure(data, exc)
    return data


def _run(arguments, limits):
    """Drain both pipes with an aggregate cap; timeout kills and reaps the child."""
    try:
        process = subprocess.Popen(arguments, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as exc:
        raise ReadingError('process_unavailable', 'Cannot start installed PDF tool') from exc
    selector = selectors.DefaultSelector()
    output = {'stdout':bytearray(), 'stderr':bytearray()}
    deadline = time.monotonic()+limits['process_timeout']
    total = 0
    try:
        for name in output:
            selector.register(getattr(process, name), selectors.EVENT_READ, name)
        while selector.get_map():
            remaining = deadline-time.monotonic()
            if remaining <= 0:
                raise ReadingError('timeout', 'PDF tool exceeded process_timeout')
            for key, _ in selector.select(min(remaining, 0.1)):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                else:
                    total += len(chunk)
                    if total > limits['max_process_output_bytes']:
                        raise ReadingError('limit_exceeded', 'PDF tool exceeded output byte limit')
                    output[key.data].extend(chunk)
        process.wait(timeout=max(0.001, deadline-time.monotonic()))
        if process.returncode:
            raise ReadingError('process_failed', 'PDF tool returned exit status '+str(process.returncode))
        return {name:bytes(value) for name, value in output.items()}
    except subprocess.TimeoutExpired as exc:
        raise ReadingError('timeout', 'PDF tool exceeded process_timeout') from exc
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
        selector.close()
        process.stdout.close(); process.stderr.close()


def read_pdf(path, *, tools=None, **overrides):
    """Optional installed Poppler, physical cover-inclusive pages and layout lines.

    Remove exactly one terminal form-feed separator from each page output; all
    other text stays verbatim. Lines use split(LF), retaining a final empty line.
    Empty text is not called OCR or proof of a scanned page.
    """
    limits = _limits(overrides)
    data = _base('pdf', limits)
    data.update(table_extraction='not_performed', ocr='not_performed',
                line_rule='layout_text.split(LF), including final empty line; one terminal FF removed')
    resolved = {name:(tools.get(name) if tools is not None else shutil.which(name))
                for name in ('pdfinfo', 'pdftotext')}
    data['backend']['tools'] = {}
    missing = [name for name, path in resolved.items() if not path]
    if missing:
        data.update(status='dependency_missing', missing_dependencies=missing)
        return data
    try:
        for name, executable in resolved.items():
            version = _run([executable, '-v'], limits)
            data['backend']['tools'][name] = dict(version=(version['stdout']+version['stderr']).decode('utf-8', 'replace').strip())
        info = _run([resolved['pdfinfo'], str(path)], limits)['stdout'].decode('utf-8', 'strict')
        match = re.search(r'^Pages:\s+(\d+)\s*$', info, re.M)
        if match is None:
            raise ReadingError('page_inventory_failed', 'pdfinfo did not provide physical page count')
        pages = int(match.group(1))
        if not 0 < pages <= limits['max_pages']:
            raise ReadingError('limit_exceeded', 'PDF page count exceeds max_pages or is empty')
        data['physical_page_count'] = pages
        total = 0
        for page in range(1, pages+1):
            result = _run([resolved['pdftotext'], '-layout', '-enc', 'UTF-8', '-f', str(page), '-l', str(page), str(path), '-'], limits)
            total += len(result['stdout'])
            if total > limits['max_process_output_bytes']:
                raise ReadingError('limit_exceeded', 'PDF total text exceeds output byte limit')
            text = result['stdout'].decode('utf-8', 'strict')
            if text.endswith('\f'):
                text = text[:-1]
            if '\f' in text:
                raise ReadingError('page_inventory_failed', 'Unexpected internal PDF page separator')
            status = 'text_read' if text.strip() else 'no_text_layer_or_empty'
            data['pages'].append(dict(physical_page=page, layout_text=text,
                lines=[dict(line_number=i, text=line) for i, line in enumerate(text.split('\n'), 1)], status=status))
            if status != 'text_read':
                _warning(data, 'empty_page_text_no_ocr', dict(physical_page=page))
        data['scope'] = ['physical PDF pages 1-'+str(pages)+'; Poppler layout text only; no table or image extraction']
    except (ReadingError, UnicodeError) as exc:
        return _failure(data, exc)
    return data


def _documents(contents, base, limits):
    result = []
    for node in contents['nodes']:
        source = dict(node_id=node['node_id'], node_sha256=node['sha256'], node_bytes=node['bytes'],
                      source_record_id=node['record_id'], source_asset_id=node['asset_id'])
        if node['format'] == 'docx':
            data = read_docx(inventory._file(base, node['path']).read_bytes(), office_limits=contents['limits'], **limits)
        elif node['format'] == 'pdf':
            data = read_pdf(inventory._file(base, node['path']), **limits)
        else:
            data = _base(node['format'], limits)
            data.update(status='unsupported', reason='Container/directory is inventoried only' if node['format'] in ('zip','directory') else 'Format reader is not implemented')
        result.append(dict(reading_id='D'+format(len(result)+1,'05d'), source=source, **data))
    return result


def _snapshot_files(contents_path, contents):
    """Exact verified regular-file allowlist; extra files are never copied."""
    names = {'contents.json', contents['registry']['path']}
    registry_path = inventory._file(contents_path.parent, contents['registry']['path'])
    registry = load(registry_path)
    for asset in registry['assets']:
        names.add(str(Path(contents['registry']['path']).parent / asset['path']))
    names.update(n['path'] for n in contents['nodes'] if n['path'] is not None)
    return sorted(names)


# reading 1.0 dispatch, DEFAULT_LIMITS and format-reader outputs above are frozen.
# New readers must register another identifier, keeping unimplemented@1.0 replayable.
FORMAT_READERS_11 = dict(docx='docx@1.0', pdf='pdf@1.0',
                         csv='delimited@1.0', tsv='delimited@1.0',
                         xlsx='xlsx@1.0')
SUPPORTED_FORMAT_READERS_11 = {format: frozenset((reader,))
                               for format, reader in FORMAT_READERS_11.items()}
for _format in ('csv', 'tsv'):
    SUPPORTED_FORMAT_READERS_11[_format] = frozenset(('unimplemented@1.0', 'delimited@1.0'))
SUPPORTED_FORMAT_READERS_11['xlsx'] = frozenset(('unimplemented@1.0', 'xlsx@1.0'))
_UNSET = object()
OPTIONS_11 = dict(csv=dict(encoding='utf-8-sig', delimiter=','),
                  tsv=dict(encoding='utf-8-sig', delimiter='\t'), xlsx=xlsx_reader.DEFAULT_OPTIONS)


def _version(value):
    if type(value) is not str or value not in ('1.0', '1.1'):
        raise ValueError('reading_version must be 1.0 or 1.1')
    return value


def _options_11(options, *, snapshot=False, format_readers=None):
    if options is None and not snapshot:
        options = {}
    if not isinstance(options, dict) or set(options)-set(OPTIONS_11):
        raise ValueError('Unknown or invalid reader_options format')
    if snapshot and set(options) != set(OPTIONS_11):
        raise ValueError('Readings require complete reader_options')
    result = {}
    for format, defaults in OPTIONS_11.items():
        if format == 'xlsx' and format_readers is not None and format_readers['xlsx'] == 'unimplemented@1.0':
            defaults = {}
        saved = options.get(format, {})
        if not isinstance(saved, dict) or set(saved)-set(defaults):
            raise ValueError('Unknown or invalid reader_options for '+format)
        if snapshot and set(saved) != set(defaults):
            raise ValueError('Readings require explicit reader_options for '+format)
        current = dict(defaults, **saved)
        if format in ('csv', 'tsv'):
            if current['encoding'] != 'utf-8-sig':
                raise ValueError('Only UTF-8 with optional BOM is supported')
            delimiter = current['delimiter']
            if not isinstance(delimiter, str) or len(delimiter) != 1 or delimiter in ('\n', '\r', '\x00', '"'):
                raise ValueError('Delimiter must be one character excluding newline, NUL and quote')
        if format in ('csv', 'tsv'):
            delimited_reader.reader_options(format, current)
        elif format == 'xlsx' and defaults:
            xlsx_reader.reader_options(current, snapshot=snapshot)
        result[format] = current
    return result


def _format_readers_11(saved=_UNSET):
    if saved is _UNSET:
        return dict(FORMAT_READERS_11)
    if not isinstance(saved, dict) or set(saved) != set(FORMAT_READERS_11):
        raise ValueError('Readings require complete format_readers')
    if any(type(saved[k]) is not str or saved[k] not in SUPPORTED_FORMAT_READERS_11[k] for k in saved):
        raise ValueError('Unsupported format reader/backend version')
    return dict(saved)


def _reader_limits_11(format_readers, saved=_UNSET, *, overrides=None, xlsx_overrides=None):
    backends = {}
    if 'delimited@1.0' in format_readers.values():
        backends['delimited@1.0'] = (delimited_reader.reader_limits, overrides)
    if 'xlsx@1.0' in format_readers.values():
        backends['xlsx@1.0'] = (xlsx_reader.reader_limits, xlsx_overrides)
    if saved is _UNSET:
        return {name: reader(config) for name, (reader, config) in backends.items()}
    if not isinstance(saved, dict) or set(saved) != set(backends):
        raise ValueError('Readings require explicit limits for selected format backends')
    return {name: reader(saved[name], snapshot=True) for name, (reader, _) in backends.items()}


def _documents_11(contents, base, limits, format_readers, options, reader_limits):
    # Old unsupported snapshots still use the exact frozen legacy result.
    result = _documents(contents, base, limits)
    for index, document in enumerate(result):
        format = document['format']
        if format in options:
            document['reader_options'] = dict(options[format])
            if format_readers[format] == 'unimplemented@1.0':
                document['backend'] = dict(reader='unimplemented', version='1.0')
            elif format_readers[format] == 'delimited@1.0':
                node = contents['nodes'][index]
                data = delimited_reader.read_delimited(inventory._file(base, node['path']),
                    format=format, options=options[format], limits=reader_limits['delimited@1.0'])
                result[index] = dict(reading_id=document['reading_id'], source=document['source'], **data)
            elif format_readers[format] == 'xlsx@1.0':
                node = contents['nodes'][index]
                data = xlsx_reader.read_xlsx(inventory._file(base, node['path']),
                    options=options[format], limits=reader_limits['xlsx@1.0'])
                result[index] = dict(reading_id=document['reading_id'], source=document['source'], **data)
    return result


def _documents_versioned(contents, base, limits, version, format_readers, options, reader_limits):
    if version == '1.0':
        return _documents(contents, base, limits)
    return _documents_11(contents, base, limits, format_readers, options, reader_limits)


def read_contents(contents_path, out, *, reading_version='1.0', reader_options=None, delimited_limits=None, xlsx_limits=None, **overrides):
    """Create a new self-contained reading tree; never modify or overwrite input."""
    version = _version(reading_version)
    if version == '1.0' and reader_options is not None:
        raise ValueError('reading 1.0 does not accept reader_options')
    if version == '1.0' and delimited_limits is not None:
        raise ValueError('reading 1.0 does not accept delimited_limits')
    if version == '1.0' and xlsx_limits is not None:
        raise ValueError('reading 1.0 does not accept xlsx_limits')
    format_readers = _format_readers_11() if version == '1.1' else None
    options = _options_11(reader_options, format_readers=format_readers) if version == '1.1' else None
    reader_limits = _reader_limits_11(format_readers, overrides=delimited_limits, xlsx_overrides=xlsx_limits) if version == '1.1' else None
    path = inventory._input(contents_path)
    contents = inventory.validate(path)
    limits = _limits(overrides)
    out = Path(out).absolute()
    if os.path.lexists(out):
        raise ValueError('Output directory already exists')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.attachment-readings-', dir=out.parent) as temporary:
        folder = Path(temporary)/'readings'
        base = folder/'contents'
        for name in _snapshot_files(path, contents):
            source = path if name == 'contents.json' else inventory._file(path.parent, name)
            target = base/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        copied = base/'contents.json'
        current = inventory.validate(copied)
        if digest(copied) != digest(path):
            raise ValueError('Input contents changed during snapshot copy')
        data = dict(reading_version=version, contents_path='contents/contents.json',
                    contents_sha256=digest(copied), limits=limits,
                    scientific_classification='not_performed',
                    documents=_documents_versioned(current, base, limits, version, format_readers, options, reader_limits))
        if version == '1.1':
            data.update(format_readers=format_readers, reader_options=options)
            if reader_limits:
                data['reader_limits'] = reader_limits
        target = folder/'readings.json'
        target.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        validate_readings(target)
        inventory._publish(folder, out)
    return out/'readings.json'


def validate_readings(path, replay=True):
    """Verify B1 sources and replay actual document text/structure, not JSON claims.

    validated means the recorded reading scope was reproduced using the recorded
    backend, not scientific completeness or human review. Missing dependencies,
    read errors and changed backend versions never return validated=True.
    """
    path = inventory._input(path)
    data = load(path)
    if not isinstance(data, dict):
        raise ValueError('Readings must be an object')
    version = _version(data.get('reading_version'))
    if version == '1.0':
        if 'reader_options' in data or 'format_readers' in data or 'reader_limits' in data:
            raise ValueError('reading 1.0 cannot contain reader configuration')
        options = format_readers = reader_limits = None
    else:
        if 'format_readers' not in data:
            raise ValueError('Readings require explicit format_readers')
        format_readers = _format_readers_11(data['format_readers'])
        options = _options_11(data.get('reader_options'), snapshot=True, format_readers=format_readers)
        reader_limits = _reader_limits_11(format_readers, data.get('reader_limits', {}))
        if not reader_limits and 'reader_limits' in data:
            raise ValueError('Historical readers cannot contain new reader_limits')
    if data.get('contents_path') != 'contents/contents.json':
        raise ValueError('Readings require portable contents/contents.json')
    copied = inventory._file(path.parent, data['contents_path'])
    if digest(copied) != data.get('contents_sha256'):
        raise ValueError('Contents SHA-256 mismatch')
    contents = inventory.validate(copied)
    limits = data.get('limits')
    if not isinstance(limits, dict) or set(limits) != set(DEFAULT_LIMITS):
        raise ValueError('Readings require explicit reader limits')
    limits = _limits(limits)
    if data.get('scientific_classification') != 'not_performed':
        raise ValueError('Reader cannot claim scientific classification')
    actual = data.get('documents')
    if not isinstance(actual, list) or len(actual) != len(contents['nodes']):
        raise ValueError('Reading document/node coverage mismatch')
    report = dict(validated=False, sources_verified=True, replay_performed=bool(replay), documents=[])
    if not replay:
        return report
    expected = _documents_versioned(contents, copied.parent, limits, version, format_readers, options, reader_limits)
    all_verified = True
    for saved, current in zip(actual, expected):
        item = dict(node_id=current['source']['node_id'], status=current['status'], replay_verified=False)
        # Optional PDF dependency failures cannot prove or disprove saved text.
        # Still check every source pin, reading ID and format before reporting.
        if not isinstance(saved, dict) or any(saved.get(k) != current[k] for k in ('source','reading_id','format')):
            raise ValueError('Reading source identity differs from source replay')
        if current['status'] == 'dependency_missing':
            item['reason'] = 'PDF replay dependency_missing; recorded text was not validated'
            all_verified = False
        else:
            saved_content = dict(saved); current_content = dict(current)
            old_backend = saved_content.pop('backend', None)
            new_backend = current_content.pop('backend', None)
            if json.dumps(saved_content, sort_keys=True) != json.dumps(current_content, sort_keys=True):
                raise ValueError('Reading text/structure/status differs from actual document replay: '+current['source']['node_id'])
            if old_backend != new_backend:
                item['reason'] = 'backend_changed; text/structure reproduced but recorded backend differs'
                item['recorded_backend'] = old_backend; item['current_backend'] = new_backend
                all_verified = False
            elif current['status'] == 'read_error':
                item['reason'] = 'Source read_error is reproducible; no successful reading validated'
                all_verified = False
            else:
                item['replay_verified'] = True
        report['documents'].append(item)
    report['validated'] = all_verified
    return report
