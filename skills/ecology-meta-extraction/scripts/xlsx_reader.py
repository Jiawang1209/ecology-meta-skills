"""Bounded offline Transitional UTF-8 XLSX cells, without display/semantic inference.

Only actual cells are returned. Formulas, caches, storage types and numeric lexical
text remain separate; no formula, macro, date, percent or merge is evaluated.
"""
from bisect import bisect_right
from pathlib import Path
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib

import content_inventory as inventory
import bounded_zip

S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
Q = '{'+S+'}'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P = '{http://schemas.openxmlformats.org/package/2006/relationships}'
CT = '{http://schemas.openxmlformats.org/package/2006/content-types}'
MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'
DEFAULT_OPTIONS = dict(encoding='utf-8', formulas='preserve_only', external_relationships='record_only')
DEFAULT_LIMITS = dict(max_bytes=32*1024*1024, max_member_bytes=32*1024*1024,
    max_total_bytes=128*1024*1024, max_files=200, max_ratio=200,
    max_xml_bytes=32*1024*1024, max_xml_nodes=1000000, max_xml_depth=128,
    max_sheets=100, max_rows=100000, max_cells=250000,
    max_strings=250000, max_string_bytes=1024*1024, max_total_string_bytes=32*1024*1024)
HARD_LIMITS = dict(max_bytes=128*1024*1024, max_member_bytes=128*1024*1024,
    max_total_bytes=512*1024*1024, max_files=10000, max_ratio=10000,
    max_xml_bytes=128*1024*1024, max_xml_nodes=2000000, max_xml_depth=512,
    max_sheets=1000, max_rows=1000000, max_cells=1000000,
    max_strings=1000000, max_string_bytes=16*1024*1024, max_total_string_bytes=128*1024*1024)
NUMERIC = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
DATE_FORMATS = frozenset((*range(14,23), *range(27,37), *range(45,48), *range(50,59)))
KNOWN_FORMATS = frozenset((*range(0,23), *range(27,50), *range(50,59)))


class XlsxError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def reader_limits(overrides=None, *, snapshot=False):
    if overrides is None and not snapshot:
        overrides = {}
    if not isinstance(overrides, dict) or set(overrides)-set(DEFAULT_LIMITS):
        raise ValueError('Unknown or invalid XLSX reader limits')
    if snapshot and set(overrides) != set(DEFAULT_LIMITS):
        raise ValueError('XLSX reading requires complete explicit reader limits')
    result = dict(DEFAULT_LIMITS, **overrides)
    for key, value in result.items():
        if type(value) is not int or not 0 < value <= HARD_LIMITS[key]:
            raise ValueError('Invalid XLSX reader limit: '+key)
    return result


def reader_options(options=None, *, snapshot=False):
    if options is None and not snapshot:
        options = {}
    if not isinstance(options, dict) or set(options)-set(DEFAULT_OPTIONS):
        raise ValueError('Unknown XLSX reader options')
    if snapshot and set(options) != set(DEFAULT_OPTIONS):
        raise ValueError('XLSX reading requires complete reader options')
    result = dict(DEFAULT_OPTIONS, **options)
    if result != DEFAULT_OPTIONS:
        raise ValueError('Only UTF-8, preserved formulas and recorded external relationships are supported')
    return result


def _require(condition, message, code='invalid_xlsx'):
    if not condition:
        raise XlsxError(code, message)


def _uint(value, label, maximum=None, minimum=0):
    _require(isinstance(value, str) and re.fullmatch('[0-9]+', value) is not None and len(value) <= 10,
             'Invalid '+label)
    number = int(value)
    _require(number >= minimum and (maximum is None or number <= maximum), 'Out-of-range '+label)
    return number


def _boolean(value, label, default=False):
    if value is None:
        return default
    _require(value in ('0','1','true','false'), 'Invalid '+label)
    return value in ('1','true')


def _one(parent, name, required=False):
    children = parent.findall(Q+name)
    _require(len(children) <= 1 and (not required or len(children) == 1), 'Missing/duplicate '+name)
    return children[0] if children else None


def _address(value):
    _require(isinstance(value,str) and re.fullmatch(r'[A-Z]{1,3}[1-9][0-9]{0,6}',value) is not None,
             'Invalid physical cell address')
    letters = re.match('[A-Z]+',value)[0]
    col = 0
    for c in letters:
        col = col*26+ord(c)-64
    row = int(value[len(letters):])
    _require(col <= 16384 and row <= 1048576, 'Cell address outside XLSX grid')
    return row, col


def _range(value):
    _require(isinstance(value,str), 'Missing cell range')
    ends = value.split(':')
    _require(len(ends) in (1,2), 'Invalid cell range')
    start = _address(ends[0]);end = _address(ends[-1])
    _require(start[0] <= end[0] and start[1] <= end[1], 'Reversed cell range')
    return ends[0]


def _part(source, target):
    # Relationship targets are URI references. This limited reader does not guess
    # percent-encoded names, query/fragment references or non-package schemes.
    _require(isinstance(target,str) and bool(target) and not any(c in target for c in ('\\','\x00',':','?','#','%')),
             'Unsupported/unsafe internal relationship target')
    value = posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join(posixpath.dirname(source),target))
    inventory._relative(value)
    return value


def _relationships(root, part, source, data):
    _require(root.tag == P+'Relationships', 'Unsupported relationship namespace/root','xml_namespace')
    result = {}
    for entry in root:
        _require(entry.tag == P+'Relationship', 'Unknown relationship element')
        rid = entry.get('Id');target = entry.get('Target');kind = entry.get('Type')
        _require(bool(rid) and rid not in result and bool(target) and bool(kind), 'Missing/duplicate relationship identity')
        mode = entry.get('TargetMode','Internal')
        _require(mode in ('Internal','External'), 'Unsupported relationship TargetMode')
        record = dict(id=rid, type=kind, target=target, mode=mode)
        if mode == 'External':
            data['external_relationships'].append(dict(part=part,**record))
            data['warnings'].append(dict(code='external_relationship_not_followed',part=part,relationship_id=rid))
        else:
            record['part'] = _part(source,target)
        result[rid] = record
    return result


def _typed_part(rel, kind, trees):
    _require(rel is not None and rel['type'] == R+'/'+kind and rel['mode'] == 'Internal',
             'Missing/unsupported internal '+kind+' relationship')
    _require(rel['part'] in trees, 'Missing '+kind+' XML target')
    return rel['part'], trees[rel['part']]


def _rich_text(node):
    # Only direct text and actual rich-text runs count; rPh annotations do not.
    _require(all(child.tag in (Q+'t',Q+'r',Q+'rPh',Q+'phoneticPr') for child in node),
             'Unsupported rich string element')
    for child in node:
        if child.tag == Q+'t':
            _require(not len(child), 'Nested content in string text')
        elif child.tag == Q+'r':
            _require(all(c.tag in (Q+'rPr',Q+'t') for c in child), 'Unsupported rich text run')
            _require(all(not len(t) for t in child.findall(Q+'t')), 'Nested content in run text')
    return ''.join((child.text or '') if child.tag == Q+'t' else
                   ''.join(t.text or '' for t in child.findall(Q+'t')) if child.tag == Q+'r' else ''
                   for child in node)


class _TextBudget:
    def __init__(self, limits):
        self.limits=limits;self.count=0;self.bytes=0

    def charge(self, text):
        size=len(text.encode('utf-8'))
        self.count+=1;self.bytes+=size
        _require(self.count <= self.limits['max_strings'], 'XLSX exceeds max_strings','limit_exceeded')
        _require(size <= self.limits['max_string_bytes'], 'XLSX exceeds max_string_bytes','limit_exceeded')
        _require(self.bytes <= self.limits['max_total_string_bytes'], 'XLSX exceeds max_total_string_bytes','limit_exceeded')
        return text


def _styles(tree):
    if tree is None:
        return None
    _require(tree.tag == Q+'styleSheet','Unsupported stylesheet namespace/root','xml_namespace')
    formats={}
    custom=_one(tree,'numFmts')
    if custom is not None:
        for entry in custom:
            _require(entry.tag == Q+'numFmt','Unknown number format element')
            id=_uint(entry.get('numFmtId'),'numFmtId')
            _require(id not in formats and entry.get('formatCode') is not None,'Duplicate/missing number format')
            formats[id]=entry.get('formatCode')
    bases=_one(tree,'cellStyleXfs')
    base_formats=[]
    if bases is not None:
        for xf in bases:
            _require(xf.tag == Q+'xf','Unknown base style element')
            base_formats.append(_uint(xf.get('numFmtId','0'),'base numFmtId'))
    xfs=_one(tree,'cellXfs')
    result=[]
    if xfs is not None:
        for xf in xfs:
            _require(xf.tag == Q+'xf','Unknown cell style element')
            id=_uint(xf.get('numFmtId','0'),'numFmtId')
            # Custom display grammars/locales/conditional sections are retained,
            # with conservative numeric eligibility, rather than interpreted.
            custom_format=formats.get(id)
            inherited=None
            if xf.get('xfId') is not None:
                base=_uint(xf.get('xfId'),'base style index')
                _require(base < len(base_formats),'Broken base style reference')
                inherited=base_formats[base]
            if xf.get('applyNumberFormat') is not None:
                _boolean(xf.get('applyNumberFormat'),'applyNumberFormat')
            uncertain_inheritance=inherited is not None and inherited != id
            result.append(dict(num_fmt_id=id,format_code=custom_format,
                               date_format=id in DATE_FORMATS or inherited in DATE_FORMATS,
                               needs_review=custom_format is not None or id not in KNOWN_FORMATS or uncertain_inheritance,
                               attributes=dict(xf.attrib)))
    return result


def _style(cell, styles):
    raw=cell.get('s')
    index=_uint(raw,'cell style index') if raw is not None else 0
    if styles is None:
        _require(index == 0,'Style index references missing styles')
        result=dict(num_fmt_id=0,format_code=None,date_format=False,needs_review=False,attributes={})
    else:
        _require(index < len(styles),'Cell style index out of range')
        result=dict(styles[index])
    return dict(index=index,explicit=raw is not None,**result)


def _cell(cell, sheet_id, row, styles, shared, text_budget, data, style_context):
    address=cell.get('r');r,col=_address(address)
    _require(r == row, 'Cell address does not belong to physical row')
    storage=cell.get('t','n')
    _require(storage in ('n','s','str','inlineStr','b','e','d'),'Unsupported cell storage type')
    value=_one(cell,'v');formula=_one(cell,'f');inline=_one(cell,'is')
    _require(all(child.tag in (Q+'v',Q+'f',Q+'is',Q+'extLst') for child in cell),'Unsupported cell element')
    _require(value is None or not len(value),'Nested content in cell value')
    _require(formula is None or not len(formula),'Nested content in formula')
    raw=None if value is None else value.text or ''
    raw_numeric=None;text='';index=None
    if storage == 'inlineStr':
        _require(inline is not None and value is None,'Invalid inline string cell')
        text=text_budget.charge(_rich_text(inline))
    else:
        _require(inline is None,'Inline string in non-inline cell')
        if storage == 's':
            index=_uint(raw,'shared string index')
            _require(shared is not None and index < len(shared),'Broken shared string reference')
            text=text_budget.charge(shared[index])
        elif raw is not None:
            text=raw
            if storage == 'n' and raw:
                _require(NUMERIC.fullmatch(raw) is not None,'Invalid numeric lexical value')
                raw_numeric=raw
            elif storage == 'b':
                _require(raw in ('0','1'),'Invalid boolean value')
            elif storage in ('str','d','e'):
                text_budget.charge(raw)
    style=_style(cell,styles)
    if style_context and cell.get('s') is None:
        style.update(needs_review=True,context=style_context)
    formula_data=None;cached=None
    if formula is not None:
        formula_text=text_budget.charge(formula.text or '')
        formula_data=dict(text=formula_text,attributes=dict(formula.attrib))
        if formula.get('ref') is not None:
            _range(formula.get('ref'))
        cached=dict(raw_value=raw,storage_type=storage,text=text) if value is not None else None
        data['warnings'].append(dict(code='formula_not_evaluated',sheet_id=sheet_id,cell=address))
    eligible=raw_numeric is not None and formula is None and not style['date_format'] and not style['needs_review']
    source='formula' if formula is not None else 'stored_numeric' if raw_numeric is not None else 'resolved_text'
    if style['date_format'] or style['needs_review']:
        data['warnings'].append(dict(code='number_format_not_interpreted',sheet_id=sheet_id,cell=address,
                                     num_fmt_id=style['num_fmt_id']))
    if cell.find(Q+'extLst') is not None:
        data['warnings'].append(dict(code='cell_extension_not_read',sheet_id=sheet_id,cell=address))
    return dict(cell=address,column=col,storage_type=storage,raw_value=raw,raw_numeric=raw_numeric,
                text=text,shared_string_index=index,formula=formula_data,cached_value=cached,style=style,
                value_source=source,numeric_eligible=eligible,attributes=dict(cell.attrib),
                locator=dict(kind='xlsx_cell',sheet_id=sheet_id,cell=address,value_source=source))


def _sheet(tree, entry, part, styles, shared, texts, data, usage):
    _require(tree.tag == Q+'worksheet','Unsupported worksheet namespace/root','xml_namespace')
    state=entry.get('state','visible')
    _require(state in ('visible','hidden','veryHidden'),'Unknown sheet state')
    result=dict(sheet_id=entry.get('sheetId'),name=entry.get('name'),part=part,
                relationship_id=entry.get('{'+R+'}id'),state=state,rows=[],columns=[],merges=[])
    cols=_one(tree,'cols')
    if cols is not None:
        for col in cols:
            _require(col.tag == Q+'col','Unsupported column definition')
            start=_uint(col.get('min'),'column min',16384,1);end=_uint(col.get('max'),'column max',16384,1)
            _require(start <= end,'Reversed column range')
            if col.get('style') is not None:
                _style(ET.Element(Q+'c',s=col.get('style')),styles)
            result['columns'].append(dict(min=start,max=end,hidden=_boolean(col.get('hidden'),'column hidden'),attributes=dict(col.attrib)))
    ordered=sorted(result['columns'],key=lambda c:c['min'])
    _require(all(a['max'] < b['min'] for a,b in zip(ordered,ordered[1:])),
             'Overlapping column definitions are unsupported')
    starts=[c['min'] for c in ordered]
    rows=_one(tree,'sheetData',required=True)
    seen_rows=set();seen_cells=set()
    for row in rows:
        _require(row.tag == Q+'row','Unknown sheetData element')
        number=_uint(row.get('r'),'physical row',1048576,1)
        _require(number not in seen_rows,'Duplicate physical row')
        seen_rows.add(number);usage['rows']+=1
        _require(usage['rows'] <= data['limits']['max_rows'],'XLSX exceeds max_rows','limit_exceeded')
        row_context=[]
        if row.get('s') is not None:
            _style(ET.Element(Q+'c',s=row.get('s')),styles)
            row_context=[dict(kind='row_style',row=number,index=int(row.get('s')))]
        current=dict(row=number,hidden=_boolean(row.get('hidden'),'row hidden'),attributes=dict(row.attrib),cells=[])
        for child in row:
            if child.tag == Q+'extLst':
                data['warnings'].append(dict(code='row_extension_not_read',sheet_id=result['sheet_id'],row=number));continue
            _require(child.tag == Q+'c','Unsupported physical row child')
            usage['cells']+=1
            _require(usage['cells'] <= data['limits']['max_cells'],'XLSX exceeds max_cells','limit_exceeded')
            _,column=_address(child.get('r'))
            context=list(row_context)
            position=bisect_right(starts,column)-1
            if position >= 0 and column <= ordered[position]['max']:
                definition=ordered[position]
                if definition['attributes'].get('style') is not None:
                    context.append(dict(kind='column_style',min=definition['min'],max=definition['max'],
                                        index=int(definition['attributes']['style'])))
            cell=_cell(child,result['sheet_id'],number,styles,shared,texts,data,context)
            _require(cell['cell'] not in seen_cells,'Duplicate physical cell')
            seen_cells.add(cell['cell']);current['cells'].append(cell)
        result['rows'].append(current)
    merges=_one(tree,'mergeCells');seen=set()
    if merges is not None:
        for merge in merges:
            _require(merge.tag == Q+'mergeCell','Unknown merge element')
            value=merge.get('ref');anchor=_range(value)
            _require(value not in seen,'Duplicate merge range');seen.add(value)
            result['merges'].append(dict(range=value,anchor=anchor))
    understood={Q+n for n in ('sheetData','cols','mergeCells','dimension','sheetPr','sheetViews','sheetFormatPr','pageMargins','pageSetup','printOptions','headerFooter','autoFilter')}
    for child in tree:
        if child.tag not in understood:
            data['warnings'].append(dict(code='worksheet_feature_not_read',sheet_id=result['sheet_id'],element=child.tag))
    return result


class _XmlParts:
    """Parse only reading parts; every ZIP member is separately CRC/budget checked."""
    def __init__(self, payloads, limits):
        self.payloads=payloads;self.limits=limits;self.parsed={};self.bytes=0;self.nodes=0

    def __contains__(self, name):
        return name in self.payloads

    def __getitem__(self, name):
        if name not in self.parsed:
            from attachment_readers import _xml
            payload=self.payloads[name]
            self.bytes+=len(payload)
            _require(self.bytes <= self.limits['max_xml_bytes'],'XLSX exceeds total max_xml_bytes','limit_exceeded')
            try:
                text=payload.decode('utf-8-sig')
            except UnicodeError as exc:
                raise XlsxError('xml_encoding','Only UTF-8 XML is supported') from exc
            declaration=re.match(r"\s*<\?xml\b[^?]*\bencoding\s*=\s*['\"]([^'\"]+)",text,re.I)
            _require(declaration is None or declaration[1].lower() in ('utf-8','utf8'),
                     'Only UTF-8 XML declaration is supported','xml_encoding')
            root=_xml(payload,self.limits);self.nodes+=sum(1 for _ in root.iter())
            _require(self.nodes <= self.limits['max_xml_nodes'],'XLSX exceeds total max_xml_nodes','limit_exceeded')
            self.parsed[name]=root
        return self.parsed[name]


def read_xlsx(path, options=None, limits=None):
    """Read bounded actual cells or return read_error with no partly read sheets.

    Complete describes the declared physical-cell scope, not all OOXML features,
    display rendering, independent authorship verification or scientific review.
    """
    limits=reader_limits(limits);options=reader_options(options)
    data=dict(format='xlsx',status='read',complete=False,scope=[],warnings=[],blocks=[],tables=[],pages=[],
              sheets=[],limits=limits,backend=dict(reader='xlsx',version='1.0'),reader_options=options,
              date1904=False,external_relationships=[],review=dict(status='unreviewed',human_reviewed=False),
              scientific_classification='not_performed',
              text_rules=dict(values='original XML v lexical text; no numeric coercion or display scaling',
                  strings='direct t and r/t in order; phonetic rPh excluded',
                  formulas='formula and cached v separate; never evaluated',
                  grid='actual physical cells only; absent cells not filled; merges never expanded'))
    try:
        path=Path(path)
        _require(not path.is_symlink() and path.is_file(),'XLSX source must be a regular file')
        _require(path.stat().st_size <= limits['max_bytes'],'XLSX exceeds max_bytes','limit_exceeded')
        office={k:limits[k] for k in ('max_member_bytes','max_total_bytes','max_files','max_ratio')}
        payloads={};names=set();trees=_XmlParts(payloads,limits)
        with zipfile.ZipFile(path) as archive:
            entries=inventory._entries(archive,office)
            budget=bounded_zip.StrictZipReader(archive,entries,office)
            for entry in entries:
                payload=budget.read_member(entry);name=entry.filename;names.add(name)
                _require(not name.lower().endswith('vbaproject.bin'),'Macro package is unsupported','unsupported_format')
                if name.endswith(('.xml','.rels')):
                    payloads[name]=payload
        _require('[Content_Types].xml' in trees,'Missing [Content_Types].xml')
        types=trees['[Content_Types].xml'];_require(types.tag == CT+'Types','Unsupported content types root','xml_namespace')
        content_types={}
        for entry in types:
            _require(entry.tag in (CT+'Override',CT+'Default'),'Unknown content type entry')
            kind=entry.get('ContentType','')
            _require('macroenabled' not in kind.lower() and 'vbaproject' not in kind.lower(),'Macro package is unsupported','unsupported_format')
            if entry.tag == CT+'Override':
                part=entry.get('PartName');_require(bool(part) and part not in content_types,'Duplicate/missing content type part')
                content_types[part]=kind
        relationships={}
        for name in payloads:
            if name.endswith('.rels'):
                root=trees[name]
                if name == '_rels/.rels':source=''
                else:
                    parent,base=posixpath.split(name)
                    _require(posixpath.basename(parent) == '_rels','Invalid relationship part path')
                    source=posixpath.join(posixpath.dirname(parent),base[:-5])
                relationships[name]=_relationships(root,name,source,data)
        for part_rels in relationships.values():
            for rel in part_rels.values():
                _require(rel['mode'] == 'External' or rel['part'] in names, 'Broken internal relationship target')
        root_rels=relationships.get('_rels/.rels',{})
        office_rels=[r for r in root_rels.values() if r['type'] == R+'/officeDocument']
        _require(len(office_rels) == 1,'Expected one package workbook relationship')
        workbook_part,workbook=_typed_part(office_rels[0],'officeDocument',trees)
        _require(content_types.get('/'+workbook_part) == MIME,'Only ordinary XLSX workbook content type is supported','unsupported_format')
        _require(workbook.tag == Q+'workbook','Unsupported workbook namespace/root','xml_namespace')
        props=_one(workbook,'workbookPr')
        data['date1904']=_boolean(props.get('date1904') if props is not None else None,'date1904')
        wb_rel_name=posixpath.join(posixpath.dirname(workbook_part),'_rels',posixpath.basename(workbook_part)+'.rels')
        wb_rels=relationships.get(wb_rel_name,{})
        def optional(kind):
            matching=[r for r in wb_rels.values() if r['type'] == R+'/'+kind]
            _require(len(matching) <= 1,'Duplicate '+kind+' relationship')
            return _typed_part(matching[0],kind,trees)[1] if matching else None
        texts=_TextBudget(limits);shared_tree=optional('sharedStrings');shared=None
        if shared_tree is not None:
            _require(shared_tree.tag == Q+'sst','Unsupported shared strings namespace/root','xml_namespace')
            shared=[]
            for entry in shared_tree:
                _require(entry.tag in (Q+'si',Q+'extLst'),'Unsupported shared string element')
                if entry.tag == Q+'si':shared.append(texts.charge(_rich_text(entry)))
        styles=_styles(optional('styles'))
        sheets=_one(workbook,'sheets',required=True);ids=set();sheet_names=set();targets=set();usage=dict(rows=0,cells=0)
        _require(len(sheets) > 0,'Workbook has no worksheets')
        _require(len(sheets) <= limits['max_sheets'],'XLSX exceeds max_sheets','limit_exceeded')
        for entry in sheets:
            _require(entry.tag == Q+'sheet','Unknown workbook sheet element')
            id=entry.get('sheetId');numeric_id=_uint(id,'sheetId',4294967295,1)
            name=entry.get('name');rid=entry.get('{'+R+'}id')
            _require(numeric_id not in ids and bool(name) and name.casefold() not in sheet_names,'Duplicate/missing sheet identity')
            ids.add(numeric_id);sheet_names.add(name.casefold())
            part,tree=_typed_part(wb_rels.get(rid),'worksheet',trees)
            _require(part not in targets,'Duplicate worksheet target');targets.add(part)
            data['sheets'].append(_sheet(tree,entry,part,styles,shared,texts,data,usage))
        data.update(complete=True,sheet_count=len(data['sheets']),row_count=usage['rows'],cell_count=usage['cells'],
                    scope=['Transitional UTF-8 workbook worksheet physical cells, stored values, formula/cache metadata, styles, merge and hidden metadata'],
                    package_usage=dict(files_checked=budget.files_checked,bytes_checked=budget.bytes_checked,
                                       xml_bytes=trees.bytes,xml_nodes=trees.nodes,strings=texts.count,string_bytes=texts.bytes),
                    unread_parts=sorted(name for name in names if name not in trees.parsed and not name.endswith('/')))
        data['unread_scope']=['rendered display and formatting semantics','formula calculation and external targets',
                              'charts, drawings, pivots, custom XML, embedded objects and other non-cell features','scientific roles and summaries']
    except (ValueError,OSError,zipfile.BadZipFile,zipfile.LargeZipFile,RuntimeError,NotImplementedError,zlib.error,EOFError) as exc:
        data.update(status='read_error',complete=False,sheets=[],scope=[],external_relationships=[],warnings=[],
                    error=dict(code=getattr(exc,'code','invalid_xlsx'),message=str(exc)))
    return data
