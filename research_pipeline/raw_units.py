"""Finite DOCX/XLSX/CSV biological-unit adapter and replayable v2 bridge (stdlib).

Exact raw-unit-recipe@1/@2 and raw-unit-analysis-spec@1 shapes are documented in
raw-unit-analysis-workflow.md. One complete physical table, explicit row roster,
group columns and same-row components; no inferred IDs, independent n, units,
missingness, pairing, grouping or defaults. IDs are analyst locator keys only.
Scientific source applicability/independence remains an attributed interpretation;
physical quote matching does not prove it. See the guide for bounded limits,
source-evidence distinctions, output closure, precision and authentication limits.
"""
import argparse
import copy
import csv
from decimal import Decimal, DecimalException, localcontext
import importlib
import io as stream_io
import json
import math
from pathlib import Path
import re
import shutil
import sys

from . import raw_summaries as old
from . import raw_unit_tables as tabular
from . import review_support as io
import attachment_readers
from evidence_audit import normalize

RECIPE_VERSION = 'raw-unit-recipe@1'
VERSION = 'raw-unit-summary@1'
BRIDGE_VERSION = 'raw-unit-analysis@1'
SPEC_VERSION = 'raw-unit-analysis-spec@1'
ARTIFACTS = {'readings.json','derived.json','derived.csv','raw-values.csv','review.md'}
MAX_MEMBERS = 10000
MAX_GROUPS = 1000
MAX_COMPONENTS = 16
MAX_OUTCOMES = 32
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')


def _obj(value, keys, name):
    old._object(value, keys, name)


def _list(value, name, minimum=1, maximum=MAX_MEMBERS):
    old._list(value, name, minimum, maximum)


def _id(value, name):
    io.text(value,name)
    io.require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',value) is not None, 'Invalid portable '+name)
    return value


def _count(value, name, nullable=False):
    io.require(nullable and value is None or type(value) is int and 1 <= value <= MAX_MEMBERS, 'Invalid '+name)


def _strings(value, name, minimum=0):
    _list(value,name,minimum,1000)
    for v in value:io.text(v,name)


def _json(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')


def _load(path):
    return old._json_bytes(old._bytes(path,old.JSON_LIMIT))


def _sources(recipe):
    _obj(recipe,{'schema_version','sources','experiment','table','members','groups','outcomes','adoption'},'recipe')
    io.require(recipe['schema_version'] in (RECIPE_VERSION,tabular.VERSION),'Unsupported raw unit recipe version')
    _list(recipe['sources'],'sources',1,100)
    result={}; hashes=set()
    for s in recipe['sources']:
        _obj(s,{'source_id','path','sha256'},'source');sid=_id(s['source_id'],'source_id');io.text(s['path'],'source path')
        io.require(type(s['sha256']) is str and old.SHA.fullmatch(s['sha256']),'Invalid source SHA')
        io.require(sid.casefold() not in {x.casefold() for x in result} and s['sha256'] not in hashes,'Duplicate source ID or source SHA alias')
        result[sid]=s;hashes.add(s['sha256'])
    return result


def _read(source, base, table=None):
    if table is not None:return tabular.read(source,base,table)
    path=Path(source['path']);path=path if path.is_absolute() else base/path
    payload=old._bytes(path,old.SOURCE_LIMIT)
    io.require(old._digest(payload)==source['sha256'],'Source SHA mismatch')
    io.require(path.suffix.lower() in ('.docx','.pdf'),'Referenced source must be DOCX or PDF')
    return (attachment_readers.read_docx(payload) if path.suffix.lower()=='.docx'
            else attachment_readers.read_pdf(path,**old.DOCUMENT_LIMITS))


def _evidence(evidence, sources, readings):
    _obj(evidence,{'source_id','locator','quote'},'evidence')
    sid=evidence['source_id'];io.require(type(sid) is str and sid in sources,'Unknown evidence source');io.text(evidence['quote'],'evidence quote')
    loc=evidence['locator'];io.require(type(loc) is dict,'Invalid evidence locator');kind=loc.get('kind')
    if kind=='document':
        _obj(loc,{'kind','location'},'declared evidence locator');io.text(loc['location'],'declared location')
        return False
    reading=readings[sid];io.require(reading['status'] in ('read','partial'),'Evidence source cannot be read')
    if kind in ('xlsx_cell','delimited_cell'):
        text=tabular.evidence(loc,reading)
    elif kind=='docx_block':
        _obj(loc,{'kind','body_child_index'},'DOCX evidence locator');_count(loc['body_child_index'],'body child index')
        io.require(reading['format']=='docx','Evidence source format mismatch')
        blocks=[b for b in reading['blocks'] if b['kind']=='paragraph' and b['body_child_index']==loc['body_child_index']]
        io.require(len(blocks)==1,'Missing physical evidence paragraph');text=blocks[0]['text']
    else:
        _obj(loc,{'kind','physical_page','first_line','last_line'},'PDF evidence locator')
        io.require(kind=='pdf_lines' and reading['format']=='pdf','Unsupported physical evidence locator')
        for key in ('physical_page','first_line','last_line'):_count(loc[key],key)
        io.require(0 <= loc['last_line']-loc['first_line'] < 40,'Invalid PDF evidence span')
        pages=[p for p in reading['pages'] if p['physical_page']==loc['physical_page']]
        io.require(len(pages)==1,'Missing physical evidence page')
        lines={x['line_number']:x['text'] for x in pages[0]['lines']}
        io.require(all(i in lines for i in range(loc['first_line'],loc['last_line']+1)),'Missing physical evidence lines')
        text='\n'.join(lines[i] for i in range(loc['first_line'],loc['last_line']+1))
    io.require(normalize(evidence['quote']) in normalize(text),'Evidence quote differs from physical source')
    return True


def _adoption(a,sources,readings):
    keys={'status','role','basis','source_design','counting_unit','measurement_level','interpretation','evidence','assumptions','risks','known_invalid_replication','decision_actor_type','decision_actor','date','version'}
    _obj(a,keys,'adoption')
    io.require(a['status'] in ('source_supported_independent','unresolved','known_technical'),'Invalid independence status')
    io.require(a['role'] in ('primary','exclude'),'Invalid adoption role')
    for k in ('basis','source_design','counting_unit','measurement_level','interpretation','decision_actor','date','version'):io.text(a[k],'adoption '+k)
    io.require(a['decision_actor_type'] in ('AI','analyst','human'),'Invalid adoption actor type')
    io.require(type(a['known_invalid_replication']) is bool,'Invalid known replication flag')
    for k in ('assumptions','risks'):_strings(a[k],k)
    _list(a['evidence'],'adoption evidence',0,1000)
    checks=[_evidence(e,sources,readings) for e in a['evidence']]
    eligible=a['status']=='source_supported_independent' and not a['known_invalid_replication']
    if a['status']=='source_supported_independent':
        io.require(checks and all(checks),'Independent adoption requires replayable physical source evidence')
        io.require(not a['known_invalid_replication'] and a['role']=='primary','Invalid independence/adoption contradiction')
    else:io.require(a['role']=='exclude','Unresolved/technical units cannot be adopted into primary analysis')
    if a['status']=='known_technical':io.require(a['known_invalid_replication'],'Known technical units require invalid replication flag')
    return eligible


def _decimal(token):
    io.require(type(token) is str and len(token)<=1100 and NUMBER.fullmatch(token),'Nonfinite, missing or mixed numeric text')
    value=Decimal(token)
    io.require(value.is_finite() and abs(value.adjusted())<=1000 and len(value.as_tuple().digits)<=1000,'Numeric magnitude/digit bound exceeded')
    return value


def _derive(recipe,base):
    sources=_sources(recipe)
    referenced={recipe['table']['source_id']}
    for e in recipe['adoption']['evidence']:
        if e['locator'].get('kind')!='document':referenced.add(e['source_id'])
    for group in recipe['groups']:
        for item in group.get('author_reported_statistics') or []:
            if item['evidence']['locator'].get('kind')!='document':referenced.add(item['evidence']['source_id'])
    io.require(referenced <= set(sources),'Unknown referenced source')
    readings={sid:_read(sources[sid],base,recipe['table'] if recipe['schema_version']==tabular.VERSION and sid==recipe['table']['source_id'] else None) for sid in sorted(referenced)}
    experiment=recipe['experiment'];_obj(experiment,{'study_id','time','depth','normalization'},'experiment');_id(experiment['study_id'],'study_id')
    for k in ('time','depth','normalization'):io.text(experiment[k],k)
    eligible=_adoption(recipe['adoption'],sources,readings)
    t=recipe['table']
    if recipe['schema_version']==tabular.VERSION:
        table=tabular.normalize(t,readings[t['source_id']]);width=table['declared_grid_columns']
    else:
        t=recipe['table'];_obj(t,{'source_id','table_id','body_child_index','header_row','first_record_row','last_record_row','group_columns','components'},'table')
        io.require(type(t['source_id']) is str and t['source_id'] in sources,'Unknown table source')
        reading=readings[t['source_id']]
        io.require(reading['format']=='docx' and reading['status']=='read' and not reading['warnings'],'Raw table needs complete direct DOCX reading without unresolved warnings')
        for k in ('body_child_index','header_row','first_record_row','last_record_row'):_count(t[k],k)
        tables=[x for x in reading['tables'] if x['table_id']==t['table_id'] and x['body_child_index']==t['body_child_index']]
        io.require(len(tables)==1,'Missing physical table or conflicting table/body identity');table=tables[0]
        io.require(t['header_row']==1 and t['first_record_row']==2 and t['last_record_row']==len(table['rows']) and t['last_record_row']>=3,'Record domain must cover full physical table after its single header')
        width=table['declared_grid_columns']
        io.require(type(width) is int and 1<=width<=100,'Missing or excessive declared table grid')
        for row in table['rows']:
            io.require(row['grid_before']==row['grid_after']==0 and len(row['cells'])==width and row['physical_grid_width']==width,'Incomplete physical row/grid')
            for ci,c in enumerate(row['cells'],1):
                io.require(c['cell_index']==c['grid_column_start']==ci and c['grid_span']==1 and c['v_merge'] is None and c['h_merge'] is None,'Merged or ambiguous physical cells forbidden')
    header=table['rows'][0]['cells'];columns=set()
    _list(t['group_columns'],'group columns',1,16)
    _list(t['components'],'components',1,MAX_COMPONENTS)
    components={}
    for is_component,bindings in ((False,t['group_columns']),(True,t['components'])):
        for binding in bindings:
            _obj(binding,{'component_id','cell_index','header','unit','normalization'} if is_component else {'cell_index','header'},('component' if is_component else 'group')+' column binding')
            col=binding['cell_index'];_count(col,'cell_index');io.text(binding['header'],'header')
            io.require(col<=width and col not in columns,'Duplicate or missing physical component/group column');columns.add(col)
            io.require(header[col-1]['text']==binding['header'],'Physical header binding mismatch')
            if is_component:
                cid=_id(binding['component_id'],'component_id');io.require(cid not in components,'Duplicate component ID')
                for k in ('unit','normalization'):io.text(binding[k],k)
                io.require(binding['normalization']==experiment['normalization'],'Component normalization differs from experiment')
                components[cid]=binding
    _list(recipe['groups'],'groups',1,MAX_GROUPS);groups={};signatures=set()
    for g in recipe['groups']:
        _obj(g,{'group_id','label','group_values','source_reported_design_n','author_model_analysed_n','author_reported_statistics'},'group')
        gid=_id(g['group_id'],'group_id');io.text(g['label'],'group label');_strings(g['group_values'],'group values',1)
        io.require(len(g['group_values'])==len(t['group_columns']),'Group binding width mismatch')
        sig=tuple(g['group_values']);io.require(gid not in groups and sig not in signatures,'Duplicate group ID or physical group signature')
        for k in ('source_reported_design_n','author_model_analysed_n'):_count(g[k],k,True)
        groups[gid]=g;signatures.add(sig)
    _list(recipe['outcomes'],'outcomes',1,MAX_OUTCOMES);outcomes={}
    for o in recipe['outcomes']:
        _obj(o,{'outcome_id','label','component_ids','operation','unit','normalization'},'outcome')
        oid=_id(o['outcome_id'],'outcome_id');io.text(o['label'],'outcome label')
        io.require(oid not in outcomes,'Duplicate outcome ID');_list(o['component_ids'],'outcome components',1,MAX_COMPONENTS)
        io.require(all(type(c) is str and c in components for c in o['component_ids']) and len(set(o['component_ids']))==len(o['component_ids']),'Unknown/duplicate required component')
        io.require(o['operation'] in ('single','sum_components') and (len(o['component_ids'])==1 if o['operation']=='single' else len(o['component_ids'])>=2),'Invalid same-unit operation')
        io.require(all(components[c]['unit']==o['unit'] and components[c]['normalization']==o['normalization']==experiment['normalization'] for c in o['component_ids']),'Incompatible component outcome unit/normalization')
        outcomes[oid]=o
    _list(recipe['members'],'members',2,MAX_MEMBERS);members=[];ids=set();physical=set();group_members={g:[] for g in groups}
    for m in recipe['members']:
        _obj(m,{'unit_id','row_index','group_id','group_values'},'member')
        uid=_id(m['unit_id'],'unit_id');ri=m['row_index'];_count(ri,'row_index')
        gid=m['group_id'];io.require(type(gid) is str and gid in groups,'Unknown member group')
        io.require(uid not in ids and ri not in physical,'Duplicate unit ID or physical member row');ids.add(uid);physical.add(ri)
        io.require(t['first_record_row']<=ri<=t['last_record_row'],'Member outside complete physical record domain')
        io.require(m['group_values']==groups[gid]['group_values'],'Member group differs from group registry')
        row=table['rows'][ri-1]
        io.require([row['cells'][x['cell_index']-1]['text'] for x in t['group_columns']]==m['group_values'],'Member physical group binding mismatch')
        values={};tokens={};bindings={}
        for cid,c in components.items():
            cell=row['cells'][c['cell_index']-1];tokens[cid]=cell['text'];values[cid]=_decimal(cell['text']);bindings[cid]=copy.deepcopy(cell['locator'])
        outcome_values={}
        for oid,o in outcomes.items():
            vals=[values[c] for c in o['component_ids']]
            with localcontext() as context:
                context.prec=max(old.PRECISION,max(v.adjusted() for v in vals)-min(v.as_tuple().exponent for v in vals)+old.PRECISION)
                outcome_values[oid]=str(sum(vals,Decimal(0)))
        member=dict(m,source_sha256=sources[t['source_id']]['sha256'],source_id=t['source_id'],table_id=t['table_id'],**({'body_child_index':t['body_child_index']} if recipe['schema_version']==RECIPE_VERSION else tabular.member_identity(t)),physical_locator=copy.deepcopy(row['locator']),component_tokens=tokens,component_bindings=bindings,outcome_values=outcome_values,identity_kind='analyst_locator_not_author_unit_id')
        members.append(member);group_members[gid].append(member)
    io.require(physical==set(range(t['first_record_row'],t['last_record_row']+1)),'Incomplete member roster omits physical records')
    members.sort(key=lambda m:m['row_index']);summaries=[]
    for gid,g in groups.items():
        n=len(group_members[gid]);io.require(n>=2,'Each group requires at least two complete biological records')
        io.require(g['source_reported_design_n'] is None or g['source_reported_design_n']==n,'Source design n mismatch with complete observed members')
        # Author-model n is retained separately and never used for raw summaries.
        reported=g['author_reported_statistics']
        if reported is not None:
            _list(reported,'author reported statistics',1,MAX_OUTCOMES);seen=set()
            for item in reported:
                _obj(item,{'outcome_id','mean','sd','evidence'},'author reported statistic');oid=item['outcome_id']
                io.require(type(oid) is str and oid in outcomes and oid not in seen,'Unknown/duplicate author reported outcome');seen.add(oid)
                _decimal(item['mean']);io.require(_decimal(item['sd'])>=0,'Negative author reported SD');_evidence(item['evidence'],sources,readings)
        for oid,o in outcomes.items():
            values=[Decimal(m['outcome_values'][oid]) for m in group_members[gid]]
            stats=old._statistics(values,False)
            summaries.append(dict(group_id=gid,label=g['label'],outcome_id=oid,outcome=o['label'],unit=o['unit'],normalization=o['normalization'],mean=stats['mean'],sample_sd=stats['sample_sd'],source_reported_design_n=g['source_reported_design_n'],observed_member_count=n,analysis_adopted_n=n if eligible else None,author_model_analysed_n=g['author_model_analysed_n'],member_ids=[m['unit_id'] for m in sorted(group_members[gid],key=lambda m:m['row_index'])],value_origin='researcher_derived',sd_level=recipe['adoption']['measurement_level'],author_reported_statistics=copy.deepcopy(reported)))
    return readings,dict(schema_version=VERSION,experiment=experiment,table=t,adoption=recipe['adoption'],outcomes=recipe['outcomes'],members=members,summaries=summaries,analysis_ready=eligible,human_reviewed=False,arithmetic='Decimal member sums then mean and n-1 sample SD; no rounding or unit conversion')


def _csv_text(value):
    text='' if value is None else str(value)
    # LF-terminated legacy CSV writers do not quote lone CR. Project all text
    # controls visibly before handing text to them; native JSON stays verbatim.
    visible=text.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t')
    safe=io.csv_safe(visible)
    return "'"+visible if safe==visible and text.lstrip(' ').startswith(('\t','\r','\n')) else safe


def _csv(fields,rows):
    # Numeric columns have typed contracts. Preserve their validated lexemes;
    # apply formula protection to all other (untrusted text) columns.
    counts={'source_reported_design_n','observed_member_count','analysis_adopted_n',
            'author_model_analysed_n','row_index'}
    def value(key,item):
        if key in counts:
            _count(item,'CSV '+key,key!='row_index')
            return '' if item is None else str(item)
        if key=='token':
            _decimal(item)
            return item
        if key in ('mean','sample_sd'):
            # Derived Decimal strings can have more guard digits than source
            # tokens; do not apply the narrower source-token magnitude bound.
            io.require(type(item) is str and len(item)<=10000 and NUMBER.fullmatch(item),
                       'Invalid derived numeric CSV '+key)
            number=Decimal(item)
            io.require(number.is_finite() and (key!='sample_sd' or number>=0),
                       'Invalid derived numeric CSV '+key)
            return item
        return _csv_text(item)
    stream=stream_io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader()
    for row in rows:writer.writerow({k:value(k,row.get(k)) for k in fields})
    return stream.getvalue().encode('utf-8-sig')


def _artifacts(readings,derived):
    fields=['group_id','label','outcome_id','outcome','unit','normalization','mean','sample_sd','source_reported_design_n','observed_member_count','analysis_adopted_n','author_model_analysed_n','value_origin','sd_level']
    values=[]
    for m in derived['members']:
        for cid,token in m['component_tokens'].items():values.append(dict(unit_id=m['unit_id'],group_id=m['group_id'],source_id=m['source_id'],source_sha256=m['source_sha256'],table_id=m['table_id'],row_index=m['row_index'],component_id=cid,token=token,locator=io.canonical(m['component_bindings'][cid])))
    review='# Raw biological-unit source replay\n\n'
    review+='Source applicability and independence are attributed scientific interpretations; quote matching is a literal check. No automatic human confirmation.\n\n'
    review+='```json\n'+json.dumps(derived['adoption'],ensure_ascii=False,sort_keys=True,indent=2)+'\n```\n\n'
    review+='Source design n, observed records, adopted analysis n and author-model n remain separate. Unknown author-model n is null.\n'
    review+='Derived values are per-unit sums, then Decimal mean and n-1 sample SD. No numeric-equality deduplication. Local pins cannot authenticate a malicious rewrite of all retained sources and pins.\n'
    return {'readings.json':_json(readings),'derived.json':_json(derived),'derived.csv':_csv(fields,derived['summaries']),'raw-values.csv':_csv(['unit_id','group_id','source_id','source_sha256','table_id','row_index','component_id','token','locator'],values),'review.md':review.encode('utf-8')}


def summarize_recipe(recipe,out):
    recipe=old._path(recipe);payload=old._bytes(recipe,old.JSON_LIMIT);data=old._json_bytes(payload);_sources(data)
    old._safe_out(out,[recipe.parent])
    with io.publish(out) as stage:
        (stage/'recipe.original.json').write_bytes(payload);rebased=copy.deepcopy(data)
        rebased['sources']=old._retain_sources(data,recipe.parent,stage)
        (stage/'recipe.json').write_bytes(_json(rebased))
        readings,derived=_derive(rebased,stage)
        for name,content in _artifacts(readings,derived).items():(stage/name).write_bytes(content)
        manifest=dict(schema_version=VERSION,sources=rebased['sources'],recipe_pin=io.pin(stage,'recipe.json'),original_recipe_pin=io.pin(stage,'recipe.original.json'),artifacts={name:io.pin(stage,name) for name in sorted(ARTIFACTS)},analysis_ready=derived['analysis_ready'],human_reviewed=False)
        (stage/'summary.json').write_bytes(_json(manifest));validate_summary(stage/'summary.json')
    return Path(out).absolute()/'summary.json'


def validate_summary(path):
    path=old._path(path);io.require(path.name=='summary.json','Expected summary.json');base=path.parent;m=_load(path)
    _obj(m,{'schema_version','sources','recipe_pin','original_recipe_pin','artifacts','analysis_ready','human_reviewed'},'summary manifest')
    io.require(m['schema_version']==VERSION and m['human_reviewed'] is False,'Invalid summary version/review claim')
    _obj(m['artifacts'],ARTIFACTS,'artifact pins')
    for key,name in [('recipe_pin','recipe.json'),('original_recipe_pin','recipe.original.json')]:
        io.require(m[key]['path']==name,'Invalid recipe pin path');io.check_pin(base,m[key])
    original=_load(base/'recipe.original.json');_sources(original);rebased=copy.deepcopy(original)
    rebased['sources']=[dict(source_id=s['source_id'],path=old._source_name(i,s),sha256=s['sha256']) for i,s in enumerate(original['sources'])]
    recipe=_load(base/'recipe.json');io.require(recipe==rebased and recipe['sources']==m['sources'],'Rebased recipe/source mapping differs from original')
    old._closure(base,m['sources'],{'summary.json','recipe.json','recipe.original.json'}|ARTIFACTS)
    total=0
    for s in m['sources']:
        content=old._bytes(base/s['path'],old.SOURCE_LIMIT);total+=len(content)
        io.require(total<=old.TOTAL_LIMIT and old._digest(content)==s['sha256'],'Retained source SHA mismatch')
    readings,derived=_derive(recipe,base)
    io.require(type(m['analysis_ready']) is bool and m['analysis_ready']==derived['analysis_ready'],'Analysis-ready claim differs from replay')
    for name,content in _artifacts(readings,derived).items():
        io.require(m['artifacts'][name]['path']==name,'Invalid artifact pin path');io.check_pin(base,m['artifacts'][name])
        io.require(old._bytes(base/name,old.JSON_LIMIT)==content,'Artifact differs from source replay: '+name)
    return dict(validated=True,schema_version=VERSION,group_count=len(recipe['groups']),member_count=len(derived['members']),analysis_ready=derived['analysis_ready'],human_reviewed=False)


def _engine():
    """Load only companions from this delivery, including under python -S."""
    folder=Path(__file__).resolve().parents[1]/'skills/ecology-meta-analysis/scripts'
    for name in ('prepare','shared_control','conversions','design_variance'):
        if name in sys.modules:
            io.require(Path(sys.modules[name].__file__).resolve()==folder/(name+'.py'),'Foreign analysis module already loaded: '+name)
    sys.path.insert(0,str(folder))
    try:
        engine=importlib.import_module('prepare')
        for name in ('conversions','design_variance','shared_control'):importlib.import_module(name)
        return engine
    finally:sys.path.remove(str(folder))


def _float(token):
    value=float(token)
    io.require(math.isfinite(value) and (value!=0 or Decimal(token)==0) and (value==0 or abs(value)>=sys.float_info.min),'Decimal value not representable as a reliable finite analysis float')
    return value


def _analysis_input(recipe,derived,spec):
    _obj(spec,{'schema_version','outcome_id','measure','kind','question','control_group_id','treatment_group_ids','rationale'},'analysis spec')
    io.require(spec['schema_version']==SPEC_VERSION,'Unsupported raw-unit analysis spec')
    io.require(derived['analysis_ready'],'Source-supported independent biological adoption required before effect-variance analysis')
    io.require(spec['measure'] in ('ROM','MD') and spec['kind'] in ('primary','sensitivity'),'Invalid measure/scenario')
    for key in ('question','rationale'):io.text(spec[key],key)
    groups={g['group_id']:g for g in recipe['groups']};outcomes={o['outcome_id']:o for o in recipe['outcomes']}
    oid=spec['outcome_id'];control=spec['control_group_id'];treatments=spec['treatment_group_ids']
    io.require(type(oid) is str and oid in outcomes and type(control) is str and control in groups,'Unknown analysis outcome/control')
    _list(treatments,'treatments',1,MAX_GROUPS)
    io.require(all(type(x) is str and x in groups for x in treatments) and len(treatments)==len(set(treatments)) and control not in treatments and set(treatments)==set(groups)-{control},'Treatments must exactly cover all distinct other groups with one canonical control')
    o=outcomes[oid];a=recipe['adoption'];experiment=recipe['experiment'];sid=recipe['table']['source_id']
    display=dict(outcome=_csv_text(o['label']),unit=_csv_text(o['unit']),rationale=_csv_text(spec['rationale']))
    labels={gid:_csv_text(g['label']) for gid,g in groups.items()}
    projected=display['outcome']!=o['label'] or display['unit']!=o['unit'] or display['rationale']!=spec['rationale'] or any(labels[gid]!=g['label'] for gid,g in groups.items())
    transformations=['Same-unit '+o['operation']+': '+','.join(o['component_ids']),'Decimal mean and n-1 sample SD, then finite binary float conversion; no unit conversion']
    if projected:transformations.append('CSV-safe analysis display labels; source labels retained')
    def derivation_evidence(group_id=None):
        members=[m for m in derived['members'] if group_id is None or m['group_id']==group_id]
        locator=dict(kind='raw_unit_derivation',source_table_id=recipe['table']['table_id'],**({'source_body_child_index':recipe['table']['body_child_index']} if recipe['schema_version']==RECIPE_VERSION else tabular.derivation_identity(recipe['table'],members,o['component_ids'])),source_header_row=1,source_member_rows=[m['row_index'] for m in members],source_component_columns=[next(c['cell_index'] for c in recipe['table']['components'] if c['component_id']==cid) for cid in o['component_ids']],derived_artifact='../raw/derived.json',outcome_id=oid,group_id=group_id)
        return dict(source_id=sid,locator=io.canonical(locator),quote='Derivation note, not author quotation: researcher-derived same-unit values; Decimal mean and n-1 sample SD; complete source-supported biological roster. Source tokens and physical locators are retained in ../raw/derived.json and ../raw/readings.json.')
    evidence=derivation_evidence()
    ae=a['evidence'][0];adoption={k:copy.deepcopy(a[k]) for k in ('role','basis','source_design','interpretation','assumptions','risks','known_invalid_replication')}
    adoption['evidence']=dict(source_id=ae['source_id'],locator=io.canonical(ae['locator']),quote=ae['quote'])
    arms={}
    for gid,g in groups.items():
        s=next(x for x in derived['summaries'] if x['group_id']==gid and x['outcome_id']==oid)
        arm_evidence=derivation_evidence(gid)
        arms[gid]=dict(label=labels[gid],cohort=dict(id=gid,statement='Canonical complete raw biological roster: '+','.join(s['member_ids'])),mean=dict(value=_float(s['mean']),evidence=arm_evidence),error=dict(value=_float(s['sample_sd']),type='SD',evidence=arm_evidence),n=dict(status='reported',report_n=s['source_reported_design_n'],biological_n=s['analysis_adopted_n'],adopted_n=None,evidence=arm_evidence,basis=a['basis']+'; source-supported biological count from complete raw members, not imputed n; author-model n='+str(s['author_model_analysed_n']),assumptions=a['assumptions'],risks=a['risks']),unit=display['unit'],unit_evidence=evidence,human_reviewed=False)
    comparisons=[]
    for gid in treatments:
        comparisons.append(dict(id=gid,study_id=experiment['study_id'],design='independent_groups',outcome=display['outcome'],unit=display['unit'],unit_evidence=evidence,treatment=copy.deepcopy(arms[gid]),control=copy.deepcopy(arms[control]),time=experiment['time'],depth=experiment['depth'],assumptions=a['assumptions'],risks=a['risks'],transformations=copy.deepcopy(transformations),source_class='source_supported_raw_unit_derived',selection_reason=spec['rationale'],adoption=adoption,human_reviewed=False))
    return dict(schema_version=2,question=dict(text=spec['question'],outcome=display['outcome'],unit=display['unit'],measure=spec['measure']),sources=[dict(id=s['source_id'],path='raw/'+s['path'],sha256=s['sha256']) for s in recipe['sources']],comparisons=comparisons,scenarios=[dict(id='raw_units',kind=spec['kind'],comparison_ids=treatments,rationale=display['rationale'],dependence=dict(type='shared_control',rationale='One canonical complete control roster shared by mutually exclusive treatment rosters; '+spec['rationale'],evidence=adoption['evidence']))])


def _tree(base):
    files={};dirs=set()
    for p in base.rglob('*'):
        io.require(not p.is_symlink(),'Snapshot symlink forbidden')
        name=p.relative_to(base).as_posix()
        if p.is_file():files[name]=io.pin(base,name)
        else:dirs.add(name)
    return files,dirs


def prepare(summary,spec,out):
    summary=old._path(summary);validate_summary(summary);spec=old._path(spec);spec_bytes=old._bytes(spec,old.JSON_LIMIT);spec_data=old._json_bytes(spec_bytes)
    if spec_data.get('schema_version')=='raw-unit-analysis-spec@2':
        from . import raw_design
        return raw_design.prepare(summary,spec,out)
    recipe=_load(summary.parent/'recipe.json');_,derived=_derive(recipe,summary.parent);data=_analysis_input(recipe,derived,spec_data);engine=_engine()
    # Derive before staging so semantic failures cannot publish partial output.
    engine.derive(data);old._safe_out(out,[summary.parent])
    with io.publish(out) as stage:
        shutil.copytree(summary.parent,stage/'raw');(stage/'analysis-spec.json').write_bytes(spec_bytes)
        (stage/'input.json').write_bytes(_json(data));engine.prepare(stage/'input.json',stage/'prepared')
        files,_=_tree(stage);manifest=dict(schema_version=BRIDGE_VERSION,files=files,raw_manifest='raw/summary.json',prepared_manifest='prepared/manifest.json',analysis_spec='analysis-spec.json',input='input.json',human_reviewed=False)
        (stage/'manifest.json').write_bytes(_json(manifest));validate(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def validate(path):
    path=old._path(path)
    if path.name=='summary.json':return validate_summary(path)
    io.require(path.name=='manifest.json','Expected manifest.json');base=path.parent;m=_load(path)
    if m.get('schema_version')=='raw-unit-analysis@2':
        from . import raw_design
        return raw_design.validate(path)
    _obj(m,{'schema_version','files','raw_manifest','prepared_manifest','analysis_spec','input','human_reviewed'},'bridge manifest')
    io.require(m['schema_version']==BRIDGE_VERSION and m['human_reviewed'] is False and m['raw_manifest']=='raw/summary.json' and m['prepared_manifest']=='prepared/manifest.json' and m['analysis_spec']=='analysis-spec.json' and m['input']=='input.json','Invalid bridge manifest paths/version')
    io.require(type(m['files']) is dict,'Invalid bridge inventory');actual,dirs=_tree(base);actual.pop('manifest.json')
    io.require(actual==m['files'],'Bridge exact inventory/pin mismatch')
    expected_dirs={str(Path(name).parent) for name in actual if str(Path(name).parent)!='.'}
    io.require(dirs==expected_dirs,'Unexpected bridge directory')
    io.require({p.name for p in base.iterdir()}=={'manifest.json','raw','prepared','analysis-spec.json','input.json'},'Unexpected bridge root artifact')
    validate_summary(base/'raw/summary.json');recipe=_load(base/'raw/recipe.json');_,derived=_derive(recipe,base/'raw')
    data=_analysis_input(recipe,derived,_load(base/'analysis-spec.json'));expected=_json(data)
    io.require(old._bytes(base/'input.json',old.JSON_LIMIT)==expected and old._bytes(base/'prepared/input.json',old.JSON_LIMIT)==expected,'Analysis input differs from raw source replay')
    _engine().validate_prepared(base/'prepared')
    return dict(validated=True,schema_version=BRIDGE_VERSION,analysis_ready=True,human_reviewed=False)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__.split('\n')[0]);sub=parser.add_subparsers(dest='command',required=True)
    child=sub.add_parser('summarize');child.add_argument('recipe');child.add_argument('--out',required=True)
    child=sub.add_parser('prepare');child.add_argument('summary');child.add_argument('spec');child.add_argument('--out',required=True)
    child=sub.add_parser('validate');child.add_argument('manifest')
    args=parser.parse_args(argv)
    try:
        result=(str(summarize_recipe(args.recipe,args.out)) if args.command=='summarize' else str(prepare(args.summary,args.spec,args.out)) if args.command=='prepare' else validate(args.manifest))
        print(json.dumps(result,ensure_ascii=False));return 0
    except (ValueError,OSError,DecimalException,TypeError,KeyError,ImportError) as exc:
        print(str(exc),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
