"""Source-replayed native Word summary tables; attributed interpretations, no adoption.

Agent-authored summary-table-recipe@1: sources [{source_id,path,sha256}], table
{source_id,table_id,header_rows,data_rows,value_columns}, bindings
[{field,value,rows,columns,kind,source_text,evidence:{source_id,locator,quote},rationale}].
kind is header/row/document. Native cell locators are copied from inspect readings;
docx_block locators select body_child_index; pdf_lines select physical_page,
first_line,last_line. PDF evidence is optional unit/time/n context only, not tables.
Fields: outcome,treatment,time,unit,background,centre_kind,error_kind,n. Values are
source text except attributed centre_kind mean/other/unknown and error_kind SD/SE/
other/unknown. n adds counting_unit and cohort:{treatment,time,background}; its
source_text is the full unsigned integer, never a count of extracted rows.
All bindings have finite selected rows/columns and exact source_text within quote.
Exact matching proves physical support, not scientific meaning or applicability.
Every nonblank header cell over selected columns in the header band needs a
binding. Row context requires the same physical row or a genuine vMerge ancestor.
A document unit binding may reference another table in the same DOCX only when
the entire cell is a literal outcome (unit) label; other fields cannot.
Whitespace and up to three postfix *, dagger or double-dagger markers are allowed
after the outcome or closing parenthesis; arbitrary prose is refused.
A count quote with any known competing cohort label is refused, even if the
selected cohort is also mentioned; use an unambiguous physical proof instead.
No automatic blank filling, unit/error conversion, effect calculation or adoption.
"""
import argparse
import copy
import csv
from decimal import Decimal
import hashlib
import io as streams
import json
from pathlib import Path
import re
import sys

from . import review_support as io
import attachment_readers as readers

VERSION = 'summary-tables@1'
RECIPE = 'summary-table-recipe@1'
LIMIT = 32*1024*1024
FIELDS = ['outcome','treatment','time','unit','background','centre_kind','error_kind','n']
NUMBER = r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,4})?'
TOKEN = re.compile(r'\s*('+NUMBER+r')\s*(?:±|\+/-)\s*('+NUMBER+r')\s*\Z')
COLUMNS = ['row_id','source_id','table_id','row','grid_column','raw','centre','error']+FIELDS+['n_counting_unit','source_bundle_complete','gaps']


def _object(value, keys, label):
    io.require(type(value) is dict and set(value)==set(keys),'Invalid '+label+' keys')


def _list(value, label, maximum=10000):
    io.require(type(value) is list and 0<len(value)<=maximum,'Invalid '+label+' list')


def _path(path):
    selected=Path(path).absolute(); current=Path(selected.anchor)
    for part in selected.parts[1:]:
        current=current/part
        if current.is_symlink():
            io.require(str(current) in ('/var','/tmp','/etc') and str(current.resolve())=='/private'+str(current),'Symlink input forbidden')
            current=current.resolve()
    return io.inventory._input(current)


def _bytes(path):
    path=_path(path); io.require(path.stat().st_size<=LIMIT,'Input exceeds 32 MiB limit')
    payload=path.read_bytes();io.require(len(payload)<=LIMIT,'Input exceeds 32 MiB limit');return payload


def _json(path):
    def pairs(items):
        result={}
        for key,value in items:
            io.require(key not in result,'Duplicate JSON key'); result[key]=value
        return result
    return json.loads(_bytes(path).decode('utf-8'),object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def _sources(sources, base, stage=None):
    _list(sources,'sources',20); seen=set(); paths=set(); hashes=set(); result=[]; total=0
    for index,source in enumerate(sources):
        _object(source,{'source_id','path','sha256'},'source');io.text(source['source_id'],'source_id')
        path=Path(io.text(source['path'],'source path'))
        if not path.is_absolute(): io.inventory._relative(source['path'])
        path=_path(path if path.is_absolute() else base/path)
        payload=_bytes(path); total+=len(payload); digest=hashlib.sha256(payload).hexdigest()
        io.require(total<=128*1024*1024,'Total source limit exceeded')
        io.require(source['source_id'] not in seen and path not in paths and digest not in hashes,'Duplicate source reference')
        io.require(source['sha256']==digest,'Source SHA mismatch')
        suffix=path.suffix.lower();io.require(suffix in ('.docx','.pdf'),'Only DOCX/PDF sources supported')
        name='sources/source-'+str(index+1).zfill(4)+suffix
        if stage:
            (stage/'sources').mkdir(exist_ok=True);(stage/name).write_bytes(payload)
        else: io.require(source['path']==name,'Invalid retained source path')
        result.append(dict(source_id=source['source_id'],path=name,sha256=digest))
        seen.add(source['source_id']);paths.add(path);hashes.add(digest)
    return result


def _read(sources, base):
    result={}
    for source in sources:
        path=io.inventory._file(base,source['path'])
        data=(readers.read_docx(_bytes(path)) if path.suffix=='.docx' else readers.read_pdf(path,max_pages=100,max_process_output_bytes=8*1024*1024,process_timeout=15))
        io.require(data['status'] in ('read','partial'),'Source reading unavailable: '+data['status'])
        result[source['source_id']]=data
    return result


def _domain(value, label):
    _list(value,label)
    io.require(all(type(x) is int and 1<=x<=10000 for x in value) and value==sorted(set(value)),'Invalid '+label+' domain')


def _geometry(table, reading):
    prefix=table['locator']['element_path']; grid={}; origins={}; previous={}; width=table['declared_grid_columns']
    io.require(type(width) is int and 1<=width<=100,'Missing/excessive declared table grid')
    for warning in reading['warnings']:
        location=warning.get('locator',{}).get('element_path')
        io.require(not(location and (location==prefix or location.startswith(prefix+'/'))) and
                   not(warning['code'].startswith('revision') and not location),'Selected table has unread/uncertain structure')
    for row in table['rows']:
        ri=row['row_index']; current={}
        io.require(row['physical_grid_width']==width and not row['grid_before'] and not row['grid_after'],'Inconsistent selected table geometry')
        for cell in row['cells']:
            start=cell['grid_column_start'];span=cell['grid_span']; key=(start,span)
            io.require(cell['h_merge'] is None,'Legacy hMerge unsupported')
            origin=(ri,cell)
            if cell['v_merge']=='continue':
                io.require(key in previous,'Broken vertical merge chain')
                origin=previous[key]
                io.require(not cell['text'] or cell['text']==origin[1]['text'],'Conflicting vertical merge continuation')
            if cell['v_merge'] in ('restart','continue'):current[key]=origin
            for col in range(start,start+span): grid[ri,col]=cell;origins[ri,col]=origin
        previous=current
    return grid,origins


def _evidence(evidence, readings):
    _object(evidence,{'source_id','locator','quote'},'evidence');io.text(evidence['quote'],'quote')
    io.require(evidence['source_id'] in readings,'Unregistered evidence source')
    reading=readings[evidence['source_id']];loc=evidence['locator'];io.require(type(loc) is dict,'Invalid locator')
    matches=[];native=None
    if set(loc)=={'part','element_path'}:
        for table in reading['tables']:
            for row in table['rows']:
                for cell in row['cells']:
                    if cell['locator']==loc:matches.append(cell['text']);native=(table,row,cell)
    elif loc.get('kind')=='docx_block':
        _object(loc,{'kind','body_child_index'},'DOCX block locator')
        io.require(type(loc['body_child_index']) is int and 0<loc['body_child_index']<=10000,'Invalid physical paragraph index')
        matches=[b['text'] for b in reading['blocks'] if b['kind']=='paragraph' and b['body_child_index']==loc['body_child_index']]
        for w in reading['warnings']:
            io.require(w.get('locator') not in [b['locator'] for b in reading['blocks'] if b.get('body_child_index')==loc['body_child_index']],'Unread evidence paragraph')
    elif loc.get('kind')=='pdf_lines':
        _object(loc,{'kind','physical_page','first_line','last_line'},'PDF locator')
        io.require(all(type(loc[k]) is int and loc[k]>0 for k in ('physical_page','first_line','last_line')) and 0<=loc['last_line']-loc['first_line']<40,'Invalid PDF line bounds')
        for page in reading['pages']:
            if page['physical_page']==loc['physical_page'] and loc['last_line']<=len(page['lines']):
                matches.append('\n'.join(x['text'] for x in page['lines'][loc['first_line']-1:loc['last_line']]))
    io.require(len(matches)==1 and matches[0]==evidence['quote'],'Evidence quote/locator differs from source')
    return native


def _shape(recipe):
    _object(recipe,{'schema_version','sources','table','bindings'},'recipe')
    io.require(recipe['schema_version']==RECIPE,'Unsupported recipe schema')
    table=recipe['table'];_object(table,{'source_id','table_id','header_rows','data_rows','value_columns'},'table')
    for key in ('header_rows','data_rows','value_columns'):_domain(table[key],key)
    io.require(table['header_rows']==list(range(min(table['header_rows']),max(table['header_rows'])+1)) and max(table['header_rows'])+1==min(table['data_rows']),'Header band must immediately precede data')
    io.require(len(table['data_rows'])*len(table['value_columns'])<=10000,'Selected cell limit exceeded')
    _list(recipe['bindings'],'bindings',10000)


def _derive(recipe, readings):
    _shape(recipe);selection=recipe['table'];sid=selection['source_id']
    io.require(sid in readings and readings[sid]['format']=='docx','Table requires registered native DOCX')
    tables=[t for t in readings[sid]['tables'] if t['table_id']==selection['table_id']]
    io.require(len(tables)==1,'Missing selected table');table=tables[0]; grid,origins=_geometry(table,readings[sid])
    points=[(r,c) for r in selection['data_rows'] for c in selection['value_columns']]
    io.require(all((r,c) in grid for r in selection['header_rows']+selection['data_rows'] for c in selection['value_columns']),'Missing selected physical cell')
    io.require(all(grid[p]['grid_span']==1 and grid[p]['v_merge'] is None for p in points),'Merged value cells ambiguous')
    bound={p:{} for p in points};covered=set();proofs={p:[] for p in points};foreign_units=[]
    for index,binding in enumerate(recipe['bindings']):
        io.require(type(binding) is dict,'Invalid binding object')
        field=binding.get('field'); extra={'counting_unit','cohort'} if field=='n' else set()
        _object(binding,{'field','value','rows','columns','kind','source_text','evidence','rationale'}|extra,'binding')
        io.require(field in FIELDS,'Unsupported context field');io.text(binding['value'],'binding value');io.text(binding['rationale'],'binding rationale');io.text(binding['source_text'],'source_text')
        for key,domain in (('rows','data_rows'),('columns','value_columns')):
            _domain(binding[key],key);io.require(set(binding[key])<=set(selection[domain]),'Binding exceeds selected scope')
        native=_evidence(binding['evidence'],readings)
        io.require(binding['source_text'] in binding['evidence']['quote'],'source_text absent from quote')
        if field not in ('centre_kind','error_kind'):io.require(binding['value']==binding['source_text'],'Context value differs from source_text')
        if field=='centre_kind':io.require(binding['value'] in ('mean','other','unknown'),'Invalid centre identity')
        if field=='error_kind':io.require(binding['value'] in ('SD','SE','other','unknown'),'Invalid error identity')
        kind=binding['kind'];io.require(kind in ('header','row','document'),'Unsupported binding kind')
        if native:
            nt,nr,nc=native
            io.require(binding['evidence']['source_id']==sid,'Cross-source cell context forbidden')
            if kind=='document' and field=='unit' and nt['table_id']!=table['table_id']:
                _geometry(nt,readings[sid]);foreign_units.append(binding)
            elif kind=='header':
                io.require(nt['table_id']==table['table_id'],'Cross-table header forbidden')
                io.require(nr['row_index'] in selection['header_rows'],'Header evidence outside selected band')
                io.require(all(nc['grid_column_start']<=c<nc['grid_column_start']+nc['grid_span'] for c in binding['columns']),'Header does not cover value column')
            else:
                io.require(nt['table_id']==table['table_id'] and kind=='row' and field not in ('centre_kind','error_kind'),'Cross-table/unsupported row context or statistic identity')
                for r in binding['rows']:
                    io.require(origins.get((r,nc['grid_column_start']))==(nr['row_index'],nc),'Row context lacks original merge ancestor')
        else:
            io.require(kind=='document','Document evidence needs explicit document scope')
            if readings[binding['evidence']['source_id']]['format']=='pdf':io.require(field in ('unit','time','n'),'PDF evidence limited to unit/time/n')
        if field=='n':
            io.require(re.fullmatch(r'[0-9]{1,8}',binding['value']) and int(binding['value'])>0,'Invalid explicit n token')
            io.require(re.search(r'(?<![\w.+%/,−±-])'+re.escape(binding['value'])+r'(?![\w.%/+−±-]|,[0-9])',binding['evidence']['quote']),'n must match a full source count token')
            io.text(binding['counting_unit'],'n counting_unit');_object(binding['cohort'],{'treatment','time','background'},'n cohort')
            io.require(binding['counting_unit'] in binding['evidence']['quote'],'n counting unit absent from source quote')
        for p in points:
            if p[0] in binding['rows'] and p[1] in binding['columns']:
                io.require(field not in bound[p],'Conflicting/ambiguous context bindings')
                bound[p][field]=binding;proofs[p].append(index)
                if kind=='header':covered.add((p,io.canonical(nc['locator'])))
    for r in selection['header_rows']:
        for c in selection['value_columns']:
            cell=grid[r,c];origin=origins[r,c][1]
            io.require(not origin['text'] or all(((row,c),io.canonical(origin['locator'])) in covered for row in selection['data_rows']),'Unaccounted competing header in selected band')
    rows=[]
    for r,c in points:
        b=bound[r,c];cell=grid[r,c];raw=cell['text'];match=TOKEN.fullmatch(raw) if len(raw)<=2048 else None
        valid=bool(match) and Decimal(match[2])>=0
        context={field:b[field]['value'] if field in b and b[field]['value']!='unknown' else None for field in FIELDS}
        gaps=[] if valid else ['unsupported_combined_token']
        for field in ('outcome','treatment','time','unit','centre_kind','error_kind','n'):
            if context[field] is None:gaps.append('unknown_'+field)
        if context['centre_kind'] not in (None,'mean'):gaps.append('centre_not_mean')
        if context['error_kind'] not in (None,'SD','SE'):gaps.append('error_identity_unsupported')
        if b.get('unit') in foreign_units and b.get('unit') is not None:
            label=(r'\s*'+re.escape(context['outcome'])+r'\s*[*†‡]{0,3}\s*\(\s*'+re.escape(context['unit'])+r'\s*\)\s*[*†‡]{0,3}\s*') if context['outcome'] is not None else None
            io.require(label is not None and re.fullmatch(label,b['unit']['evidence']['quote']),'Cross-table unit requires literal outcome (unit) label')
        if 'n' in b:
            io.require(b['n']['cohort']=={k:context[k] for k in ('treatment','time','background')},'n cohort differs from row context')
            quote=b['n']['evidence']['quote']
            for key in ('treatment','time','background'):
                known={x['value'] for x in recipe['bindings'] if x['field']==key}
                mentioned={value for value in known if value in quote}
                io.require(not (mentioned-{context[key]}),'n quote contains known competing cohort context')
        rows.append(dict(
            row_id=table['table_id']+':r'+str(r)+'c'+str(c),
            source_id=sid, table_id=table['table_id'], row=r, grid_column=c,
            physical_cell_index=cell['cell_index'], locator=cell['locator'], raw=raw,
            centre=match[1] if valid else None, error=match[2] if valid else None,
            **context,
            n_counting_unit=b['n']['counting_unit'] if 'n' in b else None,
            n_cohort=b['n']['cohort'] if 'n' in b else None,
            binding_indexes=proofs[r,c], gaps=gaps, source_bundle_complete=not gaps))
    data=dict(analysis_ready=False,human_reviewed=False,rows=rows,bindings=recipe['bindings'])
    audit=dict(
        source_warnings={s:d['warnings'] for s,d in readings.items()},
        row_count=len(rows),
        parsed_pair_count=sum(r['centre'] is not None for r in rows),
        mean_error_pair_count=sum(r['centre'] is not None and r['centre_kind']=='mean'
                                  and r['error_kind'] in ('SD','SE') for r in rows),
        complete_source_bundle_count=sum(r['source_bundle_complete'] for r in rows),
        analysis_ready=False,human_reviewed=False,
        semantic_status='Agent-attributed interpretation; physical checks are not scientific certification')
    return data,audit



def _csv(data):
    stream=streams.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=COLUMNS);writer.writeheader()
    for row in data['rows']:
        writer.writerow({k:io.csv_safe('; '.join(row[k]) if k=='gaps' else row.get(k)) for k in COLUMNS})
    return ('\ufeff'+stream.getvalue()).encode('utf-8')


def _outputs(recipe, readings):
    if recipe is None:return {}
    rows,audit=_derive(recipe,readings)
    return {'rows.json':rows,'audit.json':audit,'rows.csv':_csv(rows)}


def _publish(sources, base, out, recipe=None, original=None):
    outpath=Path(out).absolute().resolve(strict=False)
    io.require(outpath!=base.resolve() and base.resolve() not in outpath.parents,'Output nested inside input directory')
    with io.publish(out) as stage:
        retained=_sources(sources,base,stage);readings=_read(retained,stage)
        if recipe is not None:
            recipe=copy.deepcopy(recipe);recipe['sources']=retained
            (stage/'recipe.original.json').write_bytes(original);io.write_json(stage/'recipe.json',recipe)
        outputs={'readings.json':readings,**_outputs(recipe,readings)}
        for name,value in outputs.items():
            if type(value) is bytes:(stage/name).write_bytes(value)
            else:io.write_json(stage/name,value)
        names=set(outputs)|({'recipe.original.json','recipe.json'} if recipe else set())
        manifest=dict(schema_version=VERSION,mode='extract' if recipe else 'inspect',sources=retained,artifacts={name:io.pin(stage,name) for name in sorted(names)},analysis_ready=False,human_reviewed=False)
        io.write_json(stage/'package.json',manifest);validate(stage/'package.json')
    return Path(out).absolute()/'package.json'


def inspect(source, out):
    """Publish a bounded physical inspection, retaining warnings and the original."""
    path=_path(source);payload=_bytes(path)
    return _publish([dict(source_id='source',path=str(path),sha256=hashlib.sha256(payload).hexdigest())],path.parent,out)


def extract(recipe_path, out):
    """Publish every selected source cell as an unadopted readable candidate."""
    path=_path(recipe_path);recipe=_json(path);_shape(recipe)
    return _publish(recipe['sources'],path.parent,out,recipe,_bytes(path))


def validate(package_manifest):
    """Check closure/pins, then recompute all reports from retained physical sources."""
    path=_path(package_manifest);io.require(path.name=='package.json','Expected package.json');base=path.parent;m=_json(path)
    _object(m,{'schema_version','mode','sources','artifacts','analysis_ready','human_reviewed'},'manifest')
    io.require(m['schema_version']==VERSION and m['mode'] in ('inspect','extract'),'Unsupported package schema/mode')
    io.require(m['analysis_ready'] is False and m['human_reviewed'] is False,'Package cannot claim scientific adoption')
    sources=_sources(m['sources'],base);io.require(sources==m['sources'],'Retained source inventory mismatch')
    names={'readings.json'}|({'rows.json','rows.csv','audit.json','recipe.json','recipe.original.json'} if m['mode']=='extract' else set())
    _object(m['artifacts'],names,'artifact pins')
    io.require({p.name for p in base.iterdir()}==names|{'package.json','sources'},'Unexpected/missing package closure')
    folder=base/'sources';io.require(folder.is_dir() and not folder.is_symlink(),'Invalid source folder')
    io.require({str(p.relative_to(base)) for p in folder.iterdir()}=={s['path'] for s in sources},'Unexpected/missing source closure')
    for name,pin in m['artifacts'].items():io.require(type(pin) is dict and pin.get('path')==name,'Invalid artifact path');io.check_pin(base,pin)
    readings=_read(sources,base);recipe=None
    if m['mode']=='extract':
        original=_json(base/'recipe.original.json');_shape(original);recipe=_json(base/'recipe.json');rebased=copy.deepcopy(original)
        _list(original['sources'],'original sources',20)
        rebased['sources']=[dict(source_id=s['source_id'],path='sources/source-'+str(i+1).zfill(4)+Path(s['path']).suffix.lower(),sha256=s['sha256']) for i,s in enumerate(original['sources'])]
        io.require(recipe==rebased and recipe['sources']==sources,'Rebased recipe differs from original/source inventory')
    outputs={'readings.json':readings,**_outputs(recipe,readings)}
    for name,value in outputs.items():
        actual=_bytes(base/name) if type(value) is bytes else _json(base/name)
        io.require(actual==value,'Source replay differs: '+name)
    return dict(validated=True,mode=m['mode'],source_count=len(sources),row_count=len(outputs.get('rows.json',{}).get('rows',[])),analysis_ready=False,human_reviewed=False)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__.split('\n')[0]);sub=parser.add_subparsers(dest='command',required=True)
    for name,argument in (('inspect','source'),('extract','recipe')):
        p=sub.add_parser(name);p.add_argument(argument);p.add_argument('--out',required=True)
    p=sub.add_parser('validate');p.add_argument('manifest');args=parser.parse_args(argv)
    try:
        result=(inspect(args.source,args.out) if args.command=='inspect' else extract(args.recipe,args.out) if args.command=='extract' else validate(args.manifest))
        print(json.dumps(str(result) if isinstance(result,Path) else result,ensure_ascii=False));return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:print(str(exc),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
