"""Restricted native XLSX/CSV tables for raw-unit-recipe@2; no scientific inference."""
import copy
from pathlib import Path

from . import raw_summaries as old
from . import review_support as io
import delimited_reader
import xlsx_reader

VERSION = 'raw-unit-recipe@2'
BASE_KEYS = {'format','source_id','table_id','reader_options','header_row','first_record_row','last_record_row','group_columns','components'}


def read(source, base, table):
    """Read a pinned explicitly formatted table, including retained CSV .bin names."""
    format=table.get('format')
    io.require(format in ('xlsx','csv'),'Unsupported explicit raw table format')
    old._object(table,BASE_KEYS | ({'sheet_id','sheet_name'} if format=='xlsx' else set()),'tabular table')
    options=table['reader_options']
    if format=='xlsx':
        xlsx_reader.reader_options(options,snapshot=True)
    else:
        old._object(options,{'encoding','delimiter'},'CSV reader options')
        delimited_reader.reader_options('csv',options)
    path=Path(source['path']);path=path if path.is_absolute() else base/path
    payload=old._bytes(path,old.SOURCE_LIMIT)
    io.require(old._digest(payload)==source['sha256'],'Source SHA mismatch')
    result=(xlsx_reader.read_xlsx(path,options=options) if format=='xlsx' else delimited_reader.read_delimited(path,options=options,format='csv'))
    io.require(result['status']=='read' and result['complete'] and not result['warnings'],'Raw table requires complete warning-free physical reading')
    return result


def normalize(table, reading):
    """Produce internal common rows; all physical identities remain native."""
    format=table['format']
    io.text(table['table_id'],'table_id')
    for key in ('header_row','first_record_row','last_record_row'):
        io.require(type(table[key]) is int and 1<=table[key]<=10000,'Invalid '+key)
    if format=='xlsx':
        io.text(table['sheet_id'],'sheet_id');io.text(table['sheet_name'],'sheet_name')
        sheets=[s for s in reading['sheets'] if s['sheet_id']==table['sheet_id'] and s['name']==table['sheet_name']]
        io.require(len(sheets)==1,'Raw XLSX requires one explicitly matched sheet')
        sheet=sheets[0]
        io.require(not sheet['merges'],'Merged physical cells forbidden')
        rows=sorted(sheet['rows'],key=lambda r:r['row'])
        io.require([r['row'] for r in rows]==list(range(1,len(rows)+1)),'Incomplete physical row domain')
        native_rows=[(r['row'],sorted(r['cells'],key=lambda c:c['column']),dict(kind='xlsx_row',sheet_id=sheet['sheet_id'],row=r['row'])) for r in rows]
    else:
        native_rows=[(r['record'],r['cells'],dict(kind='delimited_record',record=r['record'])) for r in reading['records']]
    io.require(len(native_rows)>=3,'Raw table needs one header and at least two records')
    io.require(table['header_row']==1 and table['first_record_row']==2 and table['last_record_row']==len(native_rows),'Record domain must cover entire physical table')
    width=len(native_rows[0][1]);io.require(1<=width<=100,'Missing or excessive table width')
    # Validate lists before inspecting their bindings; the shared unit adapter
    # validates their exact per-binding schemas and all outcome declarations.
    old._list(table['group_columns'],'group columns',1,16)
    old._list(table['components'],'components',1,16)
    numeric={b.get('cell_index') for b in table['components'] if type(b) is dict}
    grouping={b.get('cell_index') for b in table['group_columns'] if type(b) is dict}
    result=[]
    for ri,cells,locator in native_rows:
        io.require(len(cells)==width,'Incomplete physical row width')
        normalized=[]
        for ci,cell in enumerate(cells,1):
            io.require(cell['column' if format=='xlsx' else 'physical_cell']==ci,'Incomplete physical cell domain')
            if format=='xlsx':
                io.require(cell['formula'] is None and cell['cached_value'] is None,'Formula/cache cells forbidden')
                if ri==1:
                    io.require(cell['storage_type'] in ('s','str','inlineStr'),'Header must be stored text')
                elif ci in grouping:
                    if cell['storage_type']=='n':old._numeric(cell)
                    else:io.require(cell['storage_type'] in ('s','str','inlineStr'),'Group must be stored text or safe plain numeric')
                if ri>1 and ci in numeric:old._numeric(cell)
            io.require(type(cell['text']) is str and bool(cell['text']),'Empty physical cells forbidden')
            text=cell['raw_numeric'] if format=='xlsx' and ri>1 and ci in grouping and cell['storage_type']=='n' else cell['text']
            normalized.append(dict(cell_index=ci,text=text,locator=copy.deepcopy(cell['locator'])))
        result.append(dict(cells=normalized,locator=locator))
    return dict(rows=result,declared_grid_columns=width)


def evidence(locator, reading):
    """Resolve one native physical cell; caller checks exact quote matching."""
    kind=locator.get('kind')
    if kind=='xlsx_cell':
        old._object(locator,{'kind','sheet_id','cell','value_source'},'XLSX evidence locator')
        io.require(reading['format']=='xlsx','Evidence source format mismatch')
        matches=[c for s in reading['sheets'] if s['sheet_id']==locator['sheet_id'] for r in s['rows'] for c in r['cells'] if c['locator']==locator]
    else:
        old._object(locator,{'kind','record','physical_cell'},'CSV evidence locator')
        io.require(kind=='delimited_cell' and reading['format']=='csv','Evidence source format mismatch')
        io.require(type(locator['record']) is int and type(locator['physical_cell']) is int,'Invalid physical evidence cell')
        matches=[c for r in reading['records'] for c in r['cells'] if c['locator']==locator]
    io.require(len(matches)==1,'Missing native physical evidence cell')
    cell=matches[0]
    io.require(cell.get('formula') is None and cell.get('cached_value') is None,'Formula/cache evidence forbidden')
    return cell['text']


def member_identity(table):
    fields=dict(source_format=table['format'])
    if table['format']=='xlsx':fields.update(sheet_id=table['sheet_id'],sheet_name=table['sheet_name'])
    return fields


def derivation_identity(table, members, component_ids):
    return dict(source_format=table['format'],
        source_member_locators=[m['physical_locator'] for m in members],
        source_component_locators=[m['component_bindings'][cid] for m in members for cid in component_ids])
