"""Unified immutable XLSX views of validated dual selections. No scientific inference.

Projection/replay and value-only basic authoring use Python's standard library.
Rendering uses the optional explicit host Node/artifact-tool backend.
"""
import argparse
import copy
import json
import math
import os
import posixpath
from pathlib import Path
import re
import shutil
import subprocess
import zipfile
import xml.etree.ElementTree as ET
from urllib.parse import unquote
from . import dual_agent_review as dual
from . import review_support as io

SCHEMA='excel-review-export@1'  # Stable scientific projection and legacy package.
PACKAGE_SCHEMA='excel-review-export@2'
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
RID='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
LIMIT=200000

def _unescape(value):
    # OOXML escape tokens are decoded once; an escaped underscore protects literal tokens.
    value=re.sub(r'_x([0-9A-Fa-f]{4})_',lambda match:chr(int(match.group(1),16)),value)
    return value.encode('utf-16-le',errors='surrogatepass').decode('utf-16-le')

def _cell(value):
    if isinstance(value,(dict,list)):value=io.canonical(value)
    if type(value) in (int,float):
        io.require(math.isfinite(value),'Nonfinite Excel value')
        io.require(type(value)!=int or abs(value)<=999999999999999,'Integer exceeds exact Excel precision; retain it as a source text field')
    if isinstance(value,str) and (len(value)>32767 or re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',value)):
        return '[完整内容见同包证据 JSON：超出 Excel 单元格限制]'
    return value

def _items(selections):
    io.require(isinstance(selections,list) and selections,'At least one named selection required')
    seen=set();result=[]
    for paper,path in selections:
        io.require(isinstance(paper,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',paper) and paper not in seen,'Invalid/duplicate paper ID')
        seen.add(paper);path=dual._file(path);report=dual.validate(path)
        io.require(report['schema_version']==dual.KINDS['selection'],'Expected a sealed dual selection')
        result.append((paper,path,report))
    return result

def _source_suffix(path):
    with path.open('rb') as f:head=f.read(8)
    if head.startswith(b'%PDF-'):return '.pdf'
    if head.startswith(b'\x89PNG'):return '.png'
    if head.startswith(b'\xff\xd8'):return '.jpg'
    if head.startswith(b'PK'):
        with zipfile.ZipFile(path) as z:
            if 'word/document.xml' in z.namelist():return '.docx'
            if 'xl/workbook.xml' in z.namelist():return '.xlsx'
        return '.zip'
    return '.txt'

def projection(selections,metadata=None):
    """Build typed tables directly from retained evidence, not lossy summary CSV."""
    items=_items(selections);sheets={};sources=[];meta={} if metadata is None else metadata
    io.require(isinstance(meta,dict) and set(meta)<=set(p for p,_,_ in items),'Unknown project metadata paper')
    for info in meta.values():
        io.require(isinstance(info,dict) and set(info)=={'status','material_gaps','scientific_unresolved'} and info['status'] in {'completed','completed_with_gaps','completed_with_unresolved'} and type(info['scientific_unresolved']) is bool and isinstance(info['material_gaps'],list) and all(isinstance(v,str) and v.strip() for v in info['material_gaps']),'Invalid project summary metadata')
    def sheet(name,columns):sheets[name]=dict(name=name,columns=columns,rows=[])
    sheet('总览',['paper_id','status','target_rows','graph_groups','selected_records','pending_records','scientific_unresolved','material_gaps','human_reviewed','analysis_ready','selection_link'])
    author=['paper_id','observation_id','group_id','choice','group','outcome','mean','sd','se','error_value','median','ci_lower','ci_upper','error_type','central_statistic_type','unit','timepoint','experimental_unit','design_n','sampled_n','analysed_n','n']
    author += [f'{key}_{suffix}' for key in ['design_n','sampled_n','analysed_n'] for suffix in ['count_unit','scope']]
    author += ['mean_status','analysed_n_status','expected','source_ids','human_reviewed','analysis_ready','source_link','evidence_link']
    sheet('作者统计',author)
    graph=['paper_id','panel_id','group_id','choice','group_label','outcome','unit','centre_estimate','mean_estimate','centre_statistic_type','error_type','lower_endpoint_estimate','upper_endpoint_estimate','lower_distance_estimate','upper_distance_estimate','lower_error_estimate','upper_error_estimate','centre_status','lower_status','upper_status','pixel_uncertainty_value_bound','difference_uncertainty_value_bound','expected','scope','observation_id','analysed_n','analysed_n_count_unit','analysed_n_scope','human_reviewed','analysis_ready','source_link','panel_link','evidence_link']
    sheet('图形估值',graph)
    sheet('未知与缺失',['paper_id','record_id','view','field','status','reason','count_unit','scope','source_link','evidence_link'])
    sheet('分歧记录',['paper_id','record_id','kind','field','initial_status','extractor','reviewer','choice','target','decision_reason','decision_evidence','evidence_link','decision_link'])
    sheet('逐字段原稿',['paper_id','record_id','view','field_scope','field','value','status','reason','count_unit','scope','evidence_ids','source_link','evidence_link'])
    sheet('原文证据',['evidence_id','paper_id','record_id','view','field_scope','field','source_id','page','locator','quote','structural_ref','source_link','evidence_link'])
    sheet('来源索引',['paper_id','source_id','sha256','bytes','source_link','selection_link'])
    def add(name,row):
        target=sheets[name];target['rows'].append([_cell(row.get(c)) for c in target['columns']])
        io.require(len(target['rows'])<=LIMIT,'Excel table exceeds row budget')
    evidence_count=0
    for paper,path,selected in items:
        base=path.parent;comp=dual.validate(base/'comparison/manifest.json')
        records={r['record_id']:r for r in comp['records']}
        session=dual.validate(base/'comparison/extractor/session/manifest.json')
        source_map={}
        for index,src in enumerate(session['sources']):
            original=base/'comparison/extractor/session'/src['path']
            dest=f'sources/{paper}-{index:03d}'+_source_suffix(original)
            source_map[src['source_id']]=dest
            sources.append(dict(paper_id=paper,source_id=src['source_id'],path=dest,sha256=src['sha256'],bytes=original.stat().st_size))
            add('来源索引',dict(paper_id=paper,source_id=src['source_id'],sha256=src['sha256'],bytes=original.stat().st_size,source_link=dest,selection_link=f'evidence/{paper}/manifest.json'))
        source_link=next(iter(source_map.values()))
        evidence_link=f'evidence/{paper}/selections.json'
        info=meta.get(paper,{})
        from .adaptive_project import _science
        gaps,unknown=_science(selected,comp)
        io.require('scientific_unresolved' not in info or type(info['scientific_unresolved']) is bool and info['scientific_unresolved']==unknown,'Project summary conflicts with retained scientific unknowns')
        if info:io.require(info['status']==('completed_with_unresolved' if unknown else 'completed_with_gaps' if gaps or info['material_gaps'] else 'completed'),'Project status conflicts with retained selection')
        add('总览',dict(paper_id=paper,status=info.get('status','sealed_selection'),target_rows=sum(r['kind']=='observation' and r['expected'] for r in comp['records']),graph_groups=sum(r['kind']=='figure_group' and r['expected'] for r in comp['records']),selected_records=sum(s['selected'] is not None for s in selected['selections']),pending_records=sum(s['selected'] is None for s in selected['selections']),scientific_unresolved=unknown,material_gaps=info.get('material_gaps'),human_reviewed=False,analysis_ready=False,selection_link=f'evidence/{paper}/manifest.json'))
        if info.get('material_gaps'):
            for gap in info['material_gaps']:add('未知与缺失',dict(paper_id=paper,view='project',field='material',status='not_accessible',reason=gap,evidence_link='projection.json'))
        projections={role:io.load(base/'comparison'/role/'projection.json') for role in ['extractor','reviewer']}
        known_n={s['selected']['observation']['observation_id']:s['selected']['observation']['fields']['analysed_n'] for s in selected['selections'] if s['kind']=='observation' and s['selected'] and s['selected']['observation']['fields'].get('analysed_n',{}).get('status')=='reported'}
        for item in selected['selections']:
            record=records[item['record_id']];chosen=item['selected'];common=dict(paper_id=paper,record_id=item['record_id'],source_link=source_link,evidence_link=evidence_link)
            if item['kind']=='observation':
                obs=chosen['observation'] if chosen else item['target'];fields=obs.get('fields',{})
                row={key:fields.get(key,{}).get('value') for key in author}
                row.update(paper_id=paper,observation_id=obs.get('observation_id'),group_id=obs.get('group_id'),choice=item['choice'],human_reviewed=False,analysis_ready=False,source_link=source_link,evidence_link=evidence_link)
                for key in ['design_n','sampled_n','analysed_n']:
                    for suffix in ['count_unit','scope']:row[key+'_'+suffix]=fields.get(key,{}).get(suffix)
                for key in ['mean','analysed_n']:row[key+'_status']=fields.get(key,{}).get('status','pending_selection')
                sids=list(dict.fromkeys(ev['source_id'] for key in ['mean']+sorted(fields) for ev in fields.get(key,{}).get('evidence',[])))
                row.update(expected=record['expected'],source_ids=sids,source_link=source_map[sids[0]] if sids else source_link)
                add('作者统计',row)
            else:
                row=dict(paper_id=paper,panel_id=item['target']['panel_id'],group_id=item['target']['group_id'],choice=item['choice'],expected=record['expected'],human_reviewed=False,analysis_ready=False,source_link=source_link,evidence_link=evidence_link)
                if chosen:
                    panel=item['target']['panel_id'];figure=projections[item['choice']]['figures'][panel]
                    common=dict(common,source_link=source_map[figure['source_id']])
                    datum=next(r for r in figure['report']['results'] if r['group_id']==item['target']['group_id'])
                    row.update(datum)
                    row.update(expected=record['expected'],source_link=source_map[figure['source_id']])
                    n=known_n.get(datum.get('observation_id'),{})
                    row.update(analysed_n=n.get('value'),analysed_n_count_unit=n.get('count_unit'),analysed_n_scope=n.get('scope'))
                    if not n:add('未知与缺失',dict(common,view='selected',field=panel+':'+item['target']['group_id']+':analysed_n',status='unclear',reason='No selected source-bound analysed_n is associated with this figure group.',source_link=source_map[figure['source_id']]))
                    for key in ['pixel_uncertainty_value_bound','difference_uncertainty_value_bound']:row[key]=figure['report'][key]
                    index=sorted(projections[item['choice']]['figures']).index(panel)
                    row['panel_link']=f'evidence/{paper}/comparison/{item["choice"]}/figures/{index:04d}/panel.png'
                    for mark in ['centre','lower','upper']:
                        if datum[mark+'_status'] not in ['visible','not_applicable']:add('未知与缺失',dict(common,view='selected',field=panel+':'+item['target']['group_id']+':'+mark,status=datum[mark+'_status'],reason=chosen['point'][mark]['note']))
                    for key in ['centre_statistic_type','error_type','unit']:
                        if datum.get(key) in (None,'unknown'):add('未知与缺失',dict(common,view='selected',field=panel+':'+item['target']['group_id']+':'+key,status='unclear',reason='Retained figure declaration is unknown.'))
                add('图形估值',row)
            if record['status'] not in ['agreed','agreed_unknown']:
                decision=item.get('decision') or {}
                def disagreement(field,left,right,status):
                    add('分歧记录',dict(common,kind=item['kind'],field=field,target=item['target'],initial_status=status,extractor=left,reviewer=right,choice=item['choice'],decision_reason=decision.get('reason'),decision_evidence=decision.get('evidence'),evidence_link=f'evidence/{paper}/comparison/records.json',decision_link=evidence_link))
                def short_field(alt,scope,key):
                    if alt is None:return None
                    field=alt[scope]['fields'].get(key)
                    return None if field is None else {k:field[k] for k in ['value','status','count_unit','scope'] if k in field}
                if item['kind']=='observation' and record['extractor'] and record['reviewer']:
                    for scope,bucket in [('observation','fields'),('study','study_fields')]:
                        for key,info in record[bucket].items():
                            if info['status'] not in ['agreed','agreed_unknown']:disagreement(scope+':'+key,short_field(record['extractor'],scope,key),short_field(record['reviewer'],scope,key),info['status'])
                    for key in record['metadata_conflicts']:
                        def context(alt):
                            obs=alt['observation'];return dict(identity={k:obs[k] for k in ['observation_id','study_id','comparison_id','group_id','timepoint_id']},outcome={k:obs['fields']['outcome'].get(k) for k in ['value','status']},study={k:alt['study'].get(k) for k in ['study_id','source_ids','eligibility']})
                        disagreement(key,context(record['extractor']),context(record['reviewer']),'metadata_conflict')
                elif item['kind']=='figure_group' and record['extractor'] and record['reviewer']:
                    for mark,info in record['marks'].items():
                        if info['status'] not in ['agreed','agreed_unknown']:disagreement(mark,record['extractor']['point'][mark],record['reviewer']['point'][mark],info['status'])
                    for key in record['metadata_conflicts']:
                        def context(alt):
                            return dict(source_id=alt['source_id'],source={k:alt['source'].get(k) for k in ['sha256','kind','page','render_dpi']},page={k:alt['page_image'].get(k) for k in ['sha256','width','height']},crop=alt['panel_image']['crop'],target=alt['target'],group={k:alt['point'].get(k,alt['target'].get(k)) for k in ['group_label','scope','outcome','unit','observation_id']},centre=alt['centre_statistic']['type'],error={k:alt['error'].get(k) for k in ['type','confidence_level','confidence_level_unit']},axis=alt['value_axis'])
                        disagreement(key,context(record['extractor']),context(record['reviewer']),'metadata_conflict')
                else:disagreement('whole_record',record['extractor'],record['reviewer'],record['status'])
            if chosen is None:add('未知与缺失',dict(common,view='pending',field='whole_record',status='pending_selection',reason='No alternative selected; both readings remain retained.'))
            views=[('extractor',record['extractor']),('reviewer',record['reviewer'])]+([('selected',chosen)] if chosen else [])
            for view,alternative in views:
                if alternative is None:continue
                view_common=dict(common,evidence_link=evidence_link if view=='selected' else f'evidence/{paper}/comparison/{view}/projection.json')
                if item['kind']=='observation':
                    containers=[('study',alternative['study']['fields']),('observation',alternative['observation']['fields'])]
                else:
                    containers=[('figure',dict(point=alternative['point'],target=alternative['target'],centre_statistic=alternative['centre_statistic'],error=alternative['error'],value_axis=alternative['value_axis']))]
                for scope,fields in containers:
                    for key,field in fields.items():
                        if scope=='figure':field=dict(value=field,status='retained_geometry',evidence=field.get('evidence',[]) if isinstance(field,dict) else [])
                        ids=[]
                        for ev in field.get('evidence',[]):
                            evidence_count+=1;eid=f'EV{evidence_count:07d}';ids.append(eid)
                            sid=ev.get('source_id',alternative.get('source_id'))
                            add('原文证据',dict(view_common,evidence_id=eid,view=view,field_scope=scope,field=key,source_id=sid,page=ev.get('page'),locator=ev['locator'],quote=ev['quote'],structural_ref=ev.get('ref'),source_link=source_map[sid]))
                        field_source=field.get('evidence',[{}])[0].get('source_id') if field.get('evidence') else alternative.get('source_id')
                        field_common=dict(view_common,source_link=source_map.get(field_source,source_link))
                        add('逐字段原稿',dict(field_common,view=view,field_scope=scope,field=key,value=field.get('value'),status=field.get('status'),reason=field.get('reason'),count_unit=field.get('count_unit'),scope=field.get('scope'),evidence_ids=ids))
                        if (view=='selected' or chosen is None) and field.get('status') not in ['reported','retained_geometry']:
                            add('未知与缺失',dict(field_common,view=view,field=scope+':'+key,status=field.get('status'),reason=field.get('reason'),count_unit=field.get('count_unit'),scope=field.get('scope')))
        # Preserve original declared issues/protocols via exact retained files;
        # surface each reader's issue without converting it into an accepted fact.
        for view in ['extractor','reviewer']:
            draft=base/f'comparison/{view}/extraction.original.json'
            if draft.is_file():
                for index,issue in enumerate(io.load(draft).get('issues',[])):
                    add('未知与缺失',dict(paper_id=paper,view=view,field='source_issue:'+str(index),status='source_issue',reason=issue,source_link=source_link,evidence_link=f'evidence/{paper}/comparison/{view}/extraction.original.json'))
    return dict(schema_version=SCHEMA,papers=[p for p,_,_ in items],metadata=meta,sources=sources,sheets=list(sheets.values()),human_reviewed=False,analysis_ready=False)

def _project_items(project):
    from . import adaptive_project
    root=Path(project);root=root.parent if root.name=='manifest.json' else root
    status=adaptive_project.status(root,deep=True)
    io.require(all(p['selection'] and p['status'].startswith('completed') for p in status['papers']),'Project has unfinished papers; export explicitly named completed selections instead')
    return [(p['paper_id'],root/p['selection']) for p in status['papers']],{p['paper_id']:{k:p[k] for k in ['status','material_gaps','scientific_unresolved']} for p in status['papers']}

def _links(data):
    for i,sheet in enumerate(data['sheets'],1):
        for col,key in enumerate(sheet['columns']):
            if not key.endswith('_link'):continue
            for row,values in enumerate(sheet['rows'],2):
                if values[col]:yield i,_address(row,col),values[col]

def _address(row,col):
    name='';col+=1
    while col:col,k=divmod(col-1,26);name=chr(65+k)+name
    return name+str(row)

def _hyperlinks(book,data):
    """Add native relative hyperlinks: artifact-tool has no documented link API."""
    with zipfile.ZipFile(book) as z:files={n:z.read(n) for n in z.namelist()}
    by_sheet={}
    for i,cell,target in _links(data):by_sheet.setdefault(i,[]).append((cell,target))
    ET.register_namespace('',NS);ET.register_namespace('r',RID)
    for i,links in by_sheet.items():
        name=f'xl/worksheets/sheet{i}.xml';sheet=ET.fromstring(files[name]);node=ET.Element('{'+NS+'}hyperlinks')
        after={'printOptions','pageMargins','pageSetup','headerFooter','rowBreaks','colBreaks','customProperties','cellWatches','ignoredErrors','smartTags','drawing','legacyDrawing','legacyDrawingHF','picture','oleObjects','controls','webPublishItems','tableParts','extLst'}
        position=next((n for n,child in enumerate(sheet) if child.tag.split('}')[-1] in after),len(sheet))
        sheet.insert(position,node)
        # Keep escaped API input as exact literal source text in native OOXML.
        for row,values in enumerate([data['sheets'][i-1]['columns']]+data['sheets'][i-1]['rows'],1):
            for col,value in enumerate(values):
                if not isinstance(value,str) or not value.startswith('='):continue
                cell=next(c for c in sheet.iter('{'+NS+'}c') if c.attrib['r']==_address(row,col))
                io.require(cell.find('{'+NS+'}f') is None,'Escaped source became a formula')
                for child in list(cell):cell.remove(child)
                cell.set('t','inlineStr');ET.SubElement(ET.SubElement(cell,'{'+NS+'}is'),'{'+NS+'}t').text=re.sub(r'_x[0-9A-Fa-f]{4}_',lambda m:'_x005F_'+m.group()[1:],value)
        rels=ET.Element('{'+REL+'}Relationships')
        for n,(cell,target) in enumerate(links,1):
            rid='source'+str(n)
            ET.SubElement(node,'{'+NS+'}hyperlink',{'ref':cell,'{'+RID+'}id':rid})
            ET.SubElement(rels,'{'+REL+'}Relationship',{'Id':rid,'Type':RID+'/hyperlink','Target':target,'TargetMode':'External'})
        ET.register_namespace('',NS)
        files[name]=ET.tostring(sheet,encoding='utf-8',xml_declaration=True).replace(b'\r',b'&#13;')
        relpath=f'xl/worksheets/_rels/sheet{i}.xml.rels'
        if relpath in files:
            old=ET.fromstring(files[relpath]);ids={e.attrib['Id'] for e in old}
            io.require(not ids&{e.attrib['Id'] for e in rels},'Hyperlink relationship collision')
            for e in rels:old.append(e)
            rels=old
        ET.register_namespace('',REL)
        files[relpath]=ET.tostring(rels,encoding='utf-8',xml_declaration=True)
    with zipfile.ZipFile(book,'w',zipfile.ZIP_DEFLATED) as z:
        for name,value in files.items():z.writestr(name,value)

def workbook_check(book,data,base,*,legacy_raw_strings=False):
    """Inspect cells/links; sealed @1 packages retain their original raw-string contract."""
    read_string=str if legacy_raw_strings else _unescape
    with zipfile.ZipFile(book) as z:
        io.require(len(z.namelist())==len(set(z.namelist())),'Duplicate XLSX members')
        io.require(len(z.namelist())<=256 and sum(i.file_size for i in z.infolist())<=128*1024*1024,'Workbook exceeds XML replay budget')
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            shared=[read_string(''.join(t.text or '' for t in si.iter('{'+NS+'}t'))) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        workbook=ET.fromstring(z.read('xl/workbook.xml'))
        named=list(workbook.find('{'+NS+'}sheets'))
        io.require([e.attrib['name'] for e in named]==[s['name'] for s in data['sheets']],'Workbook sheet names/order changed')
        relations=list(ET.fromstring(z.read('xl/_rels/workbook.xml.rels')))
        io.require(len({r.attrib['Id'] for r in relations})==len(relations),'Duplicate workbook relationship ID')
        mapping={r.attrib['Id']:r.attrib for r in relations}
        io.require(sum(r.attrib['Type']==RID+'/worksheet' for r in relations)==len(named),'Unexpected worksheet relationship')
        sheet_targets=[]
        for i,declared in enumerate(named,1):
            io.require(declared.attrib.get('state','visible')=='visible','Hidden workbook sheet')
            rel=mapping.get(declared.attrib.get('{'+RID+'}id'),{})
            io.require(rel.get('Type')==RID+'/worksheet' and rel.get('TargetMode','Internal')=='Internal','Invalid worksheet relationship')
            target=rel.get('Target','');resolved=posixpath.normpath(target.lstrip('/') if target.startswith('/') else 'xl/'+target)
            io.require(resolved==f'xl/worksheets/sheet{i}.xml' and resolved in z.namelist(),'Named worksheet mapping changed')
            sheet_targets.append(resolved)
        io.require(len(set(sheet_targets))==len(named),'Duplicate named worksheet target')
        for i,table in enumerate(data['sheets'],1):
            sheet=ET.fromstring(z.read(sheet_targets[i-1]));cells={}
            for cell in sheet.iter('{'+NS+'}c'):
                io.require(cell.attrib['r'] not in cells,'Duplicate workbook cell reference')
                io.require(cell.find('{'+NS+'}f') is None,'Unexpected workbook formula')
                kind=cell.attrib.get('t');v=cell.find('{'+NS+'}v');value=None
                if kind=='inlineStr':value=read_string(''.join(t.text or '' for t in cell.iter('{'+NS+'}t')))
                elif v is not None and v.text is not None:
                    value=shared[int(v.text)] if kind=='s' else bool(int(v.text)) if kind=='b' else float(v.text) if kind not in ['str','e'] else v.text
                cells[cell.attrib['r']]=(value,kind)
            expected={}
            for row,values in enumerate([table['columns']]+table['rows'],1):
                for col,value in enumerate(values):expected[_address(row,col)]=value
            for address,value in expected.items():
                actual,kind=cells.get(address,(None,None))
                io.require(type(actual)==type(value) or type(actual) in (int,float) and type(value) in (int,float),'Workbook cell type changed: '+table['name']+'!'+address)
                io.require(actual==value,'Workbook value changed: '+table['name']+'!'+address)
            io.require(all(v[0] is None or address in expected for address,v in cells.items()),'Unexpected populated workbook cell')
            relname=f'xl/worksheets/_rels/sheet{i}.xml.rels';rels={}
            if relname in z.namelist():
                entries=list(ET.fromstring(z.read(relname)));rels={e.attrib['Id']:e.attrib for e in entries}
                io.require(len(entries)==len(rels),'Duplicate worksheet relationship ID')
            actual_links={}
            for e in sheet.iter('{'+NS+'}hyperlink'):
                io.require(e.attrib['ref'] not in actual_links,'Duplicate workbook hyperlink reference')
                rel=rels.get(e.attrib.get('{'+RID+'}id'),{})
                io.require(rel.get('Type')==RID+'/hyperlink' and rel.get('TargetMode')=='External','Invalid source hyperlink')
                target=rel['Target'];path=Path(base)/unquote(target)
                io.require(not Path(target).is_absolute() and '..' not in Path(target).parts and path.is_file() and path.resolve().is_relative_to(Path(base).resolve()),'Broken/escaping source link')
                actual_links[e.attrib['ref']]=target
            io.require(actual_links=={cell:t for n,cell,t in _links(data) if n==i},'Workbook hyperlinks differ from projection')
    return True

def export(out,project=None,selections=None,node=None,modules=None,previews=False,backend='auto'):
    io.require(bool(project)!=bool(selections),'Choose exactly one project or named selections')
    items,metadata=_project_items(project) if project else (selections,{})
    checked=_items(items)
    protected=[p.parent for _,p,_ in checked]
    if project:
        root=Path(project).absolute();protected.append(root.parent if root.name=='manifest.json' else root)
    dual._guard(out,packages=protected)
    io.require(type(previews) is bool,'Previews are an internal package option, not an external writable path')
    data=projection(items,metadata)
    io.require(len((json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())<=32*1024*1024,'Excel projection exceeds replay JSON budget; export smaller named batches')
    io.require(backend in {'auto','basic','artifact'},'Unknown Excel backend')
    explicit_runtime=node is not None or modules is not None
    configured_node=node if node is not None else os.environ.get('ECOLOGY_XLSX_NODE')
    configured_modules=modules if modules is not None else os.environ.get('ECOLOGY_XLSX_MODULES')
    if backend=='auto':backend='artifact' if configured_node is not None or configured_modules is not None else 'basic'
    if backend=='basic':
        io.require(not explicit_runtime,'Explicit renderer arguments require the artifact backend')
        io.require(not previews,'Basic XLSX is unrendered/value-only; --previews requires the artifact backend')
    else:
        io.require(configured_node is not None and configured_modules is not None,'Actual optional Node/artifact-tool renderer paths required (--node/--modules)')
        node=Path(configured_node);modules=Path(configured_modules)
        io.require(node.is_file() and (modules/'@oai/artifact-tool/package.json').is_file(),'Actual optional Node/artifact-tool renderer paths required (--node/--modules)')
    with io.publish(out) as stage:
        for paper,path,_ in checked:shutil.copytree(path.parent,stage/'evidence'/paper)
        copied=[(paper,stage/'evidence'/paper/'manifest.json') for paper,_,_ in checked]
        io.require(io.canonical(projection(copied,metadata))==io.canonical(data),'Copied evidence differs from source projection')
        (stage/'sources').mkdir()
        for source in data['sources']:
            paper=source['paper_id'];session=dual.validate(stage/f'evidence/{paper}/comparison/extractor/session/manifest.json')
            original=next(s for s in session['sources'] if s['source_id']==source['source_id'])
            shutil.copyfile(stage/f'evidence/{paper}/comparison/extractor/session'/original['path'],stage/source['path'])
        io.write_json(stage/'projection.json',data)
        if backend=='basic':
            from . import basic_xlsx
            basic_xlsx.write(stage/'results.xlsx',data)
        else:
            command=[str(node),str(Path(__file__).with_suffix('.mjs')),'--input',str(stage/'projection.json'),'--output',str(stage/'results.xlsx'),'--modules',str(modules)]
            if previews:command+=['--previews',str(stage/'previews')]
            result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240)
            io.require(result.returncode==0,'XLSX renderer failed: '+result.stdout[-3000:])
            diagnostic=stage/'results.xlsx.inspect.ndjson'
            if diagnostic.exists():diagnostic.unlink()
        _hyperlinks(stage/'results.xlsx',data);workbook_check(stage/'results.xlsx',data,stage)
        files=[io.pin(stage,p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()]
        io.write_json(stage/'manifest.json',dict(schema_version=PACKAGE_SCHEMA,papers=data['papers'],metadata=metadata,files=files,previews=previews,backend=backend,value_only=True,rendered=previews,recalculated=backend=='artifact',human_reviewed=False,analysis_ready=False))
        validate(stage)
    return Path(out).absolute()/'manifest.json'

def validate(path):
    path=Path(path);path=path/'manifest.json' if path.is_dir() else path
    meta=io.load(dual._file(path));io.require(meta.get('schema_version') in {SCHEMA,PACKAGE_SCHEMA},'Expected Excel export package')
    keys={'schema_version','papers','metadata','files','previews','human_reviewed','analysis_ready'}
    if meta['schema_version']==PACKAGE_SCHEMA:keys|={'backend','value_only','rendered','recalculated'}
    io.require(set(meta)==keys and type(meta['previews']) is bool,'Invalid Excel export manifest')
    if meta['schema_version']==PACKAGE_SCHEMA:
        io.require(meta['backend'] in {'basic','artifact'} and meta['value_only'] is True and type(meta['rendered']) is bool and type(meta['recalculated']) is bool,'Invalid Excel backend provenance')
        io.require(meta['rendered']==meta['previews'] and meta['recalculated']==(meta['backend']=='artifact') and (meta['backend']!='basic' or not meta['previews']),'Invalid Excel render/recalculation flags')
    base=path.parent
    io.require(meta.get('human_reviewed') is False and meta.get('analysis_ready') is False,'Excel export cannot promote scientific acceptance')
    actual=set()
    for p in base.rglob('*'):
        io.require(not p.is_symlink(),'Symlink export member')
        if p.is_file() and p!=path:actual.add(p.relative_to(base).as_posix())
    io.require(len(meta['files'])==len({p['path'] for p in meta['files']}) and actual=={p['path'] for p in meta['files']},'Export inventory mismatch')
    for pin in meta['files']:io.check_pin(base,pin)
    selections=[(p,base/f'evidence/{p}/manifest.json') for p in meta['papers']]
    expected=projection(selections,meta['metadata']);saved=io.load(base/'projection.json')
    io.require(io.canonical(expected)==io.canonical(saved),'Excel projection differs from retained scientific records')
    closure={'projection.json','results.xlsx'}|{s['path'] for s in expected['sources']}
    for paper in expected['papers']:
        prefix='evidence/'+paper+'/'
        closure.add(prefix+'manifest.json');closure.update(prefix+n for n in dual._tree(base/'evidence'/paper))
    if meta['previews']:closure.update(f'previews/{i}.png' for i in range(1,len(expected['sheets'])+1))
    io.require(actual==closure,'Export contains files outside its scientific/view closure')
    directories={parent.as_posix() for name in closure for parent in Path(name).parents if parent!=Path('.')}
    io.require({p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_dir()}==directories,'Unexpected export directory')
    for source in expected['sources']:
        io.require(io.ex.digest(base/source['path'])==source['sha256'],'Copied source identity mismatch')
    workbook_check(base/'results.xlsx',expected,base,legacy_raw_strings=meta['schema_version']==SCHEMA)
    return dict(schema_version=meta['schema_version'],papers=len(expected['papers']),sheets={s['name']:len(s['rows']) for s in expected['sheets']},human_reviewed=False,analysis_ready=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    ex=sub.add_parser('export');group=ex.add_mutually_exclusive_group(required=True);group.add_argument('--project');group.add_argument('--selection',action='append')
    ex.add_argument('--out',required=True);ex.add_argument('--node');ex.add_argument('--modules');ex.add_argument('--previews',action='store_true');ex.add_argument('--backend',choices=['auto','basic','artifact'],default='auto')
    check=sub.add_parser('validate');check.add_argument('path');args=p.parse_args()
    if args.command=='validate':result=validate(args.path)
    else:
        selections=[tuple(v.split('=',1)) for v in args.selection] if args.selection else None
        result=str(export(args.out,project=args.project,selections=selections,node=args.node,modules=args.modules,previews=args.previews,backend=args.backend))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
