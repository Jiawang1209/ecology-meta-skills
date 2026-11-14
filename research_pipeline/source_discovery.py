"""Portable question-first discovery; explicit source-backed links, no truth certification.

Reader declarations and source quotation meaning remain self-attested. No matching
by labels, local IDs, numerical values or row order is performed. Host observations
are retained as evidence only; this module never manufactures execution history.
"""
import argparse
import copy
from collections import Counter
import math
from pathlib import Path
import shutil
import sys

from . import dual_agent_review as dual
from . import figure_geometry_io as geometry
from . import review_support as io

PLAN = 'source-discovery-plan@1'
SUBMISSION = 'source-discovery-submission@1'
KINDS = {k: 'source-discovery-'+k+'@1' for k in ('session','seal','comparison','resolution')}
IDENTITY = {'study','group','outcome','assay','timepoint','stratum','unit','denominator',
            'central_statistic_type','error_type'}
NUMERIC = {'mean','median','sd','se','q1','q3','ci_lower','ci_upper','error_value','n',
           'analysed_n','sampled_n','design_n','confidence_level'}
GAPS = {'unread','unavailable','unreadable'}
ORIGINS = ('author_reported','digitized_estimate','raw_description')


def _exact(value, keys, label):
    io.require(isinstance(value,dict) and set(value)==set(keys), 'Invalid '+label+' keys')


def _evidence(rows, sources, required=True):
    io.require(isinstance(rows,list) and (rows or not required), 'Source evidence required')
    for row in rows:
        _exact(row,('source_id','locator','quote'),'evidence')
        io.require(row['source_id'] in sources and sources[row['source_id']]['status']=='available',
                   'Evidence requires an available frozen source')
        io.text(row['locator'],'evidence locator');io.text(row['quote'],'evidence quote')


def _typed(field, numeric=False, name='field'):
    io.require(isinstance(field,dict) and {'status','value'} <= set(field) <=
               {'status','value','scope','count_unit','count_basis'}, 'Invalid typed '+name)
    status=field['status'];value=field['value']
    io.require(status in ('reported','unknown','not_reported','not_applicable'), 'Invalid field status')
    if status!='reported':
        io.require(value is None,'Unknown/unreported field must retain null')
    elif numeric:
        io.require(type(value) in (int,float) and math.isfinite(value),'Finite numeric statistic required')
        if name in ('n','analysed_n','sampled_n','design_n'):
            io.require(value>0 and value==int(value),'Count must be a positive integer')
        if name in ('sd','se','error_value'):
            io.require(value>=0,'Dispersion cannot be negative')
    else:
        io.require(isinstance(value,(str,int,float)) and not isinstance(value,bool) and
                   (not isinstance(value,str) or value.strip()) and
                   (not isinstance(value,float) or math.isfinite(value)), 'Reported identity requires scalar value')
    if 'count_basis' in field:
        io.require(name in ('n','analysed_n','sampled_n','design_n') and
                   field['count_basis'] in ('biological','technical','unknown'),'Invalid explicit count_basis')
    for key in set(field)-{'status','value','count_basis'}:
        io.text(field[key],name+'.'+key)


def _plan(data):
    _exact(data,('schema_version','question','scope','sources'),'discovery plan')
    io.require(data['schema_version']==PLAN,'Expected '+PLAN);io.text(data['question'],'question')
    scope=data['scope']
    io.require(isinstance(scope,dict) and set(scope)<={'outcomes','inclusion','exclusion','research_unit'},
               'Scope accepts question definitions only, no expected source targets')
    for value in scope.values():
        for text in value if isinstance(value,list) else [value]:io.text(text,'scope definition')
    dual._unique(data['sources'],'source_id','sources');io.require(data['sources'],'Sources required')
    for source in data['sources']:
        if 'path' in source:
            _exact(source,('source_id','path'),'available source');io.text(source['path'],'source path')
        else:
            _exact(source,('source_id','status','reason'),'unavailable source')
            io.require(source['status']=='unavailable','Invalid source status');io.text(source['reason'],'missing source reason')


def _session(base):
    plan=io.load(base/'plan.original.json');_plan(plan);sources=[];roots={'plan.original.json'}
    for i,source in enumerate(plan['sources']):
        if 'path' in source:
            name=f'sources/{i:04d}.source';roots.add(name)
            path=io.inventory._file(base,name)
            sources.append(dict(source_id=source['source_id'],status='available',path=name,sha256=io.ex.digest(path)))
        else:sources.append(copy.deepcopy(source))
    return dict(question=plan['question'],scope=plan['scope'],sources=sources),{},roots,[]


def freeze(plan_path,out):
    """Freeze question definitions and bytes, without expected scientific answers."""
    path,plan=dual._read(plan_path);_plan(plan)
    paths={i:dual._file(path.parent/s['path']) for i,s in enumerate(plan['sources']) if 'path' in s}
    dual._guard(out,[path]+list(paths.values()))
    with io.publish(out) as stage:
        shutil.copyfile(path,stage/'plan.original.json')
        for i,source in paths.items():
            dest=stage/f'sources/{i:04d}.source';dest.parent.mkdir(exist_ok=True);shutil.copyfile(source,dest)
            io.require(io.ex.digest(source)==io.ex.digest(dest),'Source changed during copy')
        _finish(stage,'session')
    return Path(out).absolute()/'manifest.json'


def _submission(data,session):
    _exact(data,('schema_version','role','actor','source_only','materials','targets','extraction_path','figures'),'submission')
    io.require(data['schema_version']==SUBMISSION,'Expected '+SUBMISSION)
    io.require(data['role'] in ('extractor','reviewer') and data['source_only'] is True,'Source-only reader role required')
    io.text(data['actor'],'actual reader actor')
    sources={s['source_id']:s for s in session['sources']}
    dual._unique(data['materials'],'material_id','materials');dual._unique(data['targets'],'target_id','targets')
    materials={m['material_id']:m for m in data['materials']}
    for m in materials.values():
        _exact(m,('material_id','source_id','kind','locator','status','evidence'),'material')
        io.require(m['source_id'] in sources,'Unknown material source');io.text(m['kind'],'material kind');io.text(m['locator'],'material locator')
        io.require(m['status'] in GAPS|{'read','read_no_targets','out_of_scope'},'Invalid material reading status')
        io.require(sources[m['source_id']]['status']=='available' or m['status']=='unavailable',
                   'Unavailable source cannot be read or declared absent')
        _evidence(m['evidence'],sources,m['status'] not in GAPS)
    io.require({m['source_id'] for m in materials.values()}==set(sources),'Every frozen source requires material census coverage')
    for t in data['targets']:
        _exact(t,('target_id','material_id','value_origin','identity','statistics','evidence','extraction_observation_id','geometry'),'target')
        io.require(t['material_id'] in materials and materials[t['material_id']]['status']=='read','Target requires a read material')
        io.require(t['value_origin'] in ORIGINS,'Invalid value origin');_exact(t['identity'],IDENTITY,'target identity')
        for key,field in t['identity'].items():_typed(field,name=key)
        io.require(isinstance(t['statistics'],dict) and set(t['statistics'])<=NUMERIC,'Invalid statistic keys')
        for key,field in t['statistics'].items():_typed(field,True,key)
        _evidence(t['evidence'],sources)
        io.require(materials[t['material_id']]['source_id'] in {e['source_id'] for e in t['evidence']},'Target evidence must bind its material source')
        if t['extraction_observation_id'] is not None:io.text(t['extraction_observation_id'],'V1 observation ID')
        if t['geometry'] is not None:
            _exact(t['geometry'],('panel_id','group_id'),'geometry target link')
            for value in t['geometry'].values():io.text(value,'geometry link')
    if data['extraction_path'] is not None:io.text(data['extraction_path'],'extraction_path')
    io.require(isinstance(data['figures'],dict),'Figures must be an object')
    for key,value in data['figures'].items():io.text(key,'figure panel');io.text(value,'figure manifest')


def _summary(field):
    result={k:v for k,v in field.items() if k in ('status','value','scope','count_unit')}
    if result.get('status') in ('unclear','not_accessible','conflicting'):result['status']='unknown'
    return result


def _link_check(sub,data,figures,sources):
    """Validate every canonical record is explicitly accounted; summaries cannot contradict it."""
    observations={o['observation_id']:o for o in data['observations']} if data else {}
    used=[];marks=[];materials={m['material_id']:m for m in sub['materials']}
    for t in sub['targets']:
        oid=t['extraction_observation_id'];link=t['geometry']
        io.require(not (oid and link),'Target cannot claim both canonical author and digitized records')
        io.require(t['value_origin']!='digitized_estimate' or link is not None,'Digitized target requires complete geometry package')
        if oid:
            io.require(t['value_origin']=='author_reported' and oid in observations,'Invalid V1 target link')
            used.append(oid);fields=observations[oid]['fields']
            for key,field in t['statistics'].items():
                io.require(key in fields and dual._equal(_summary(field),_summary(fields[key])), 'V1 statistic summary contradicts canonical '+key)
            for key,field in t['identity'].items():
                if key in fields:
                    io.require(dual._equal(_summary(field),_summary(fields[key])),'V1 identity summary contradicts canonical '+key)
            source_id=materials[t['material_id']]['source_id']
            io.require(source_id in next(s['source_ids'] for s in data['studies'] if s['study_id']==observations[oid]['study_id']), 'V1 target material source mismatch')
        if link:
            io.require(t['value_origin']=='digitized_estimate' and link['panel_id'] in figures,'Invalid geometry link')
            fig=figures[link['panel_id']];config=fig['config'];report=fig['report']
            points={p['group_id']:p for p in config['points']};io.require(link['group_id'] in points,'Unknown geometry group')
            marks.append((link['panel_id'],link['group_id']))
            io.require(config['source']['sha256']==sources[materials[t['material_id']]['source_id']].get('sha256'),'Figure differs from target source')
            for name,value in (('unit',config['target']['unit']),('central_statistic_type',config['centre_statistic']['type']),('error_type',config['error']['type'])):
                expected=None if value in (None,'unknown') else value
                io.require(t['identity'][name]['value']==expected,'Geometry statistic identity contradiction: '+name)
            row=next(r for r in report['results'] if r['group_id']==link['group_id'])
            # Geometry owns pixels and calibrated values. Never reconstruct marks from inventory numbers.
            for name,field in t['statistics'].items():
                # Null unknowns assert no dispersion and cannot reconstruct hidden marks.
                if field['status']!='reported' or name in ('n','analysed_n','sampled_n','design_n'):continue
                key={'mean':'mean_estimate','median':'centre_estimate','ci_lower':'lower_endpoint_estimate','ci_upper':'upper_endpoint_estimate'}.get(name,name)
                if name=='confidence_level':
                    io.require(config['error']['type']=='CI' and field['value']==report['confidence_level'],
                               'Geometry confidence level must match canonical CI report')
                elif name in ('sd','se'):
                    io.require(config['error']['type']==name.upper() and row['lower_error_estimate']==row['upper_error_estimate'] and
                               field['value']==row['lower_error_estimate'],'Asymmetric/hidden geometry cannot supply one dispersion')
                else:
                    io.require(name!='median' or config['centre_statistic']['type']=='median','Unknown centre cannot be a median')
                    io.require(name not in ('ci_lower','ci_upper') or config['error']['type']=='CI','Endpoints do not establish a confidence interval')
                    io.require(key in row and field['value']==row[key], 'Geometry numeric summary lacks canonical field '+name)
    io.require(len(used)==len(set(used)) and set(used)==set(observations),'Every V1 observation requires exactly one target link')
    expected={(pid,p['group_id']) for pid,f in figures.items() for p in f['config']['points']}
    io.require(len(marks)==len(set(marks)) and set(marks)==expected,'Every geometry point requires exactly one target link')


def _seal(base):
    session=validate(base/'session/manifest.json');io.require(session['schema_version']==KINDS['session'],'Seal requires session')
    sub=io.load(base/'submission.original.json');_submission(sub,session)
    roots={'submission.original.json'};children=['session'];derived={};data=None
    sources={s['source_id']:s for s in session['sources']}
    if sub['extraction_path'] is not None:
        roots|={'extraction.original.json','extraction.json'};data=io.load(base/'extraction.original.json')
        io.require({s['source_id']:s['sha256'] for s in data['sources']}==
                   {s['source_id']:s['sha256'] for s in session['sources'] if s['status']=='available'},'V1 frozen source set mismatch')
        snapshot=copy.deepcopy(data)
        for s in snapshot['sources']:s['path']='session/'+sources[s['source_id']]['path']
        errors,_=io.ex.validate(snapshot,base,check_files=True);io.require(not errors,'; '.join(errors));derived['extraction.json']=snapshot
    figures={}
    for i,pid in enumerate(sorted(sub['figures'])):
        child=f'figures/{i:04d}';children.append(child)
        figures[pid]=dict(config=io.load(base/child/'geometry.json'),report=geometry.validate(base/child/'manifest.json'),path=child+'/manifest.json')
    _link_check(sub,data,figures,sources)
    if (base/'host-observations.original.json').exists():
        roots.add('host-observations.original.json');io.require(isinstance(io.load(base/'host-observations.original.json'),dict),'Host sidecar must be an object')
    return dict(session_id=session['session_id'],role=sub['role'],actor=sub['actor'],source_only=True,
                host_observations_present='host-observations.original.json' in roots),derived,roots,children


def seal(session_path,submission_path,out,host_observations_path=None):
    """Seal exact first-read bytes plus optional canonical V1/full geometry and host sidecar."""
    session_path=dual._file(session_path);session=validate(session_path)
    path,sub=dual._read(submission_path);_submission(sub,session)
    v1=dual._file(path.parent/sub['extraction_path']) if sub['extraction_path'] else None
    figures={pid:dual._file(path.parent/p) for pid,p in sub['figures'].items()}
    for p in figures.values():geometry.validate(p)
    host=dual._file(host_observations_path) if host_observations_path else None
    if v1:io.extraction_input(v1)
    dual._guard(out,[path]+([v1] if v1 else [])+([host] if host else []),[session_path.parent]+[p.parent for p in figures.values()])
    with io.publish(out) as stage:
        dual._copy_package(session_path,stage/'session');shutil.copyfile(path,stage/'submission.original.json')
        if v1:shutil.copyfile(v1,stage/'extraction.original.json')
        if host:shutil.copyfile(host,stage/'host-observations.original.json')
        for i,(_,p) in enumerate(sorted(figures.items())):dual._copy_package(p,stage/f'figures/{i:04d}')
        _finish(stage,'seal')
    return Path(out).absolute()/'manifest.json'


def _readers(base):
    a=validate(base/'extractor/manifest.json');b=validate(base/'reviewer/manifest.json')
    io.require(a['schema_version']==b['schema_version']==KINDS['seal'] and
               a['role']=='extractor' and b['role']=='reviewer','Expected extractor/reviewer discovery seals')
    io.require(a['actor']!=b['actor'],'Independent declared actors must differ')
    io.require(a['session_id']==b['session_id'],'Frozen session mismatch')
    return a,b


def _records(base):
    a,b=_readers(base);session=validate(base/'extractor/session/manifest.json')
    sources={s['source_id']:s for s in session['sources']}
    original=io.load(base/'pairings.original.json')
    _exact(original,('extractor_seal_id','reviewer_seal_id','actor','pairs'),'pairings')
    io.require(original['extractor_seal_id']==a['seal_id'] and original['reviewer_seal_id']==b['seal_id'],'Stale seal pairings')
    io.text(original['actor'],'pairing actor');io.require(isinstance(original['pairs'],list),'Pairs must be a list')
    inventories=[r['submission'] for r in (a,b)];records=[];used=set()
    tables={kind:[{r[kind+'_id']:r for r in inv[kind+'s']} for inv in inventories] for kind in ('material','target')}
    def add(kind,xid,yid,evidence):
        x=tables[kind][0].get(xid);y=tables[kind][1].get(yid)
        identity=dict(kind=kind,extractor_id=xid,reviewer_id=yid)
        row=dict(record_id=io.fingerprint(identity),**identity,extractor=x,reviewer=y,pairing_evidence=evidence,differences=[])
        if x is None or y is None:row['status']='one_sided'
        elif kind=='material':
            keys=('source_id','kind','locator','status');row['differences']=[k for k in keys if x[k]!=y[k]]
            row['status']='metadata_conflict' if row['differences'] else 'agreed'
        else:
            row['differences']=[k for k in sorted(IDENTITY) if not dual._equal(x['identity'][k],y['identity'][k])]
            if x['value_origin']!=y['value_origin']:row['differences'].append('value_origin')
            semantic=bool(row['differences'])
            if not dual._equal(x['statistics'],y['statistics']):row['differences'].append('statistics')
            unknown=any(f['status']=='unknown' for t in (x,y) for f in list(t['identity'].values())+list(t['statistics'].values()))
            row['status']='metadata_conflict' if semantic else 'reading_conflict' if row['differences'] else 'agreed_unknown' if unknown else 'agreed'
            # Canonical scientific values are compared too, even when inventory summaries omit fields.
            canonical=[]
            for role,t in zip(('extractor','reviewer'),(x,y)):
                item={}
                if t['extraction_observation_id']:
                    data=io.load(base/role/'extraction.original.json')
                    obs=next(o for o in data['observations'] if o['observation_id']==t['extraction_observation_id'])
                    item['v1_fields']={k:_summary(v) for k,v in obs['fields'].items()}
                    study=next(s for s in data['studies'] if s['study_id']==obs['study_id'])
                    item['study_context']=dict(source_ids=sorted(study['source_ids']),eligibility=study['eligibility'],
                                               fields={k:_summary(v) for k,v in study['fields'].items()})
                canonical.append(item)
            if not dual._equal(*(c.get('v1_fields') for c in canonical)):
                row['differences'].append('canonical_v1_fields');row['status']='reading_conflict' if not semantic else 'metadata_conflict'
            if not dual._equal(*(c.get('study_context') for c in canonical)):
                row['differences'].append('canonical_study_context');row['status']='metadata_conflict'
            if x['geometry'] and y['geometry']:
                points=[]
                for role,t in zip(('extractor','reviewer'),(x,y)):
                    sub=io.load(base/role/'submission.original.json');pid=t['geometry']['panel_id'];index=sorted(sub['figures']).index(pid)
                    folder=base/role/f'figures/{index:04d}';config=io.load(folder/'geometry.json');report=geometry.validate(folder/'manifest.json')
                    material=next(m for m in sub['materials'] if m['material_id']==t['material_id'])
                    points.append(dual._point(dict(geometry=config,report=report,source_id=material['source_id']),t['geometry']['group_id']))
                row['geometry_comparison']=dual._figure(*points,2)
                row['status']=dual._overall([row['status'],row['geometry_comparison']['status']])
            elif bool(x['geometry'])!=bool(y['geometry']):
                row['differences'].append('canonical_geometry_presence');row['status']='metadata_conflict'
        records.append(row)
    for pair in original['pairs']:
        _exact(pair,('kind','extractor_id','reviewer_id','evidence'),'pair')
        kind=pair['kind'];io.require(kind in tables,'Invalid pairing kind')
        _evidence(pair['evidence'],sources)
        for side,key in enumerate(('extractor_id','reviewer_id')):
            rid=pair[key];token=(kind,side,rid)
            io.require(rid in tables[kind][side] and token not in used,'Unknown/duplicate paired local ID');used.add(token)
        add(kind,pair['extractor_id'],pair['reviewer_id'],pair['evidence'])
    for kind in ('material','target'):
        for side in (0,1):
            for rid in sorted(tables[kind][side]):
                if (kind,side,rid) not in used:add(kind,rid if side==0 else None,rid if side==1 else None,[])
    records.sort(key=lambda r:r['record_id'])
    return records,dict(session_id=a['session_id'],extractor_seal_id=a['seal_id'],reviewer_seal_id=b['seal_id'])


def _csv_text(columns,rows):
    import csv
    import io as streams
    stream=streams.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader()
    for row in rows:writer.writerow({k:io.csv_safe(io.canonical(row[k]) if isinstance(row[k],list) else row[k]) for k in columns})
    return '\ufeff'+stream.getvalue()


def _comparison(base):
    records,payload=_records(base)
    report='\n'.join(['# Source discovery comparison','','Declared actors/source-only access are self-attested.',
                      'Agreement does not prove full-text completeness or scientific truth.','']+
                     [r['kind']+' '+str(r['extractor_id'])+' / '+str(r['reviewer_id'])+': '+r['status'] for r in records])+'\n'
    return dict(**payload,counts=dict(Counter(r['status'] for r in records))),{
        'records.json':records,'comparison.csv':_csv_text(('record_id','kind','extractor_id','reviewer_id','status','differences'),records),'report.md':report},{'pairings.original.json'},['extractor','reviewer']


def compare(extractor_seal,reviewer_seal,out,pairings_path=None):
    """Compare explicit pairings and retain every unpaired material/actual target candidate."""
    paths=[dual._file(p) for p in (extractor_seal,reviewer_seal)];a,b=[validate(p) for p in paths]
    pairpath=dual._file(pairings_path) if pairings_path else None
    dual._guard(out,[pairpath] if pairpath else [],[p.parent for p in paths])
    with io.publish(out) as stage:
        for name,p in zip(('extractor','reviewer'),paths):dual._copy_package(p,stage/name)
        if pairpath:shutil.copyfile(pairpath,stage/'pairings.original.json')
        else:io.write_json(stage/'pairings.original.json',dict(extractor_seal_id=a['seal_id'],reviewer_seal_id=b['seal_id'],actor='unpaired-controller',pairs=[]))
        _finish(stage,'comparison')
    return Path(out).absolute()/'manifest.json'


def _unknown(target):
    return [k for k,v in target['identity'].items() if v['status']=='unknown']+[
        k for k,v in target['statistics'].items() if v['status']=='unknown']


def _usable(coverage):
    result={origin:dict(targets=0,numeric_fields=0,mean_sd_n=0,mean_se_n=0) for origin in ORIGINS}
    for row in coverage:
        t=row['target'];bucket=result[t['value_origin']];bucket['targets']+=1
        if t['value_origin']=='raw_description':continue
        stats=t['statistics'];has=lambda k:stats.get(k,{}).get('status')=='reported'
        bucket['numeric_fields']+=sum(f['status']=='reported' for f in stats.values())
        identity=t['identity'];known=lambda k:identity[k]['status']=='reported'
        mean=all(known(k) for k in ('unit','denominator','central_statistic_type','error_type')) and identity['central_statistic_type']['value']=='mean' and has('mean')
        count=stats.get('analysed_n',stats.get('n',{}))
        n=count.get('status')=='reported' and count.get('scope')=='group' and bool(count.get('count_unit')) and count.get('count_basis','unknown')=='biological'
        if 'n' in stats and 'analysed_n' in stats:
            n=n and dual._equal(stats['n'],stats['analysed_n'])
        bucket['mean_sd_n']+=int(mean and n and has('sd') and identity['error_type']['value']=='SD')
        bucket['mean_se_n']+=int(mean and n and has('se') and identity['error_type']['value']=='SE')
    return result


def _handoff(base,selections):
    """Project IDs/coverage/source paths only. Geometry stays a full referenced package."""
    outputs={};mappings=[];geometry_refs=[];coverage=[];unresolved=[];originals={}
    for role in ('extractor','reviewer'):
        path=base/'comparison'/role/'extraction.original.json'
        if path.exists():originals[role]=io.load(path)
    # Equivalence edges come exclusively from explicit paired target links, never labels/values.
    parent={}
    def node(role,obs,key):
        return (key,role,obs['study_id'],obs[key] if key!='study_id' else '')
    def find(n):
        parent.setdefault(n,n)
        if parent[n]!=n:parent[n]=find(parent[n])
        return parent[n]
    def join(a,b):parent[find(a)]=find(b)
    def canonical(n):
        root=find(n);members=sorted(k for k in list(parent) if find(k)==root)
        return 'discovery-'+io.fingerprint(members)[:24]
    target_rows=[r for r in selections if r['kind']=='target' and r['selected'] is not None]
    references={}
    for row in target_rows:
        refs={role:next((o for o in originals.get(role,{}).get('observations',[]) if o['observation_id']==row[role]['extraction_observation_id']),None)
              for role in ('extractor','reviewer') if row[role] is not None}
        references[row['record_id']]=refs
        for key in ('study_id','group_id','timepoint_id'):
            nodes=[node(role,obs,key) for role,obs in refs.items() if obs]
            for n in nodes:find(n)
            if len(nodes)==2:join(*nodes)
    for role,data in originals.items():
        for obs in data['observations']:
            for key in ('study_id','group_id','timepoint_id'):find(node(role,obs,key))
    for row in target_rows:
        refs=references[row['record_id']];representative=refs.get(row['choice'])
        if representative:
            outcome=representative['fields'].get('outcome',{})
            if outcome.get('status')!='reported' or not isinstance(outcome['value'],str):
                unresolved.append(dict(record_id=row['record_id'],reason='V1 outcome unavailable for dual handoff'));continue
            target=dict(observation_id='discovery-'+row['record_id'],target_outcome=outcome['value'])
            for key in ('study_id','group_id','timepoint_id'):target[key]=canonical(node(row['choice'],representative,key))
            coverage.append(target)
            for role,obs in refs.items():
                if obs:mappings.append(dict(role=role,target_id=row[role]['target_id'],original_observation_id=obs['observation_id'],coverage=target))
        for role in ('extractor','reviewer'):
            t=row[role]
            if t and t['geometry']:
                sub=io.load(base/'comparison'/role/'submission.original.json');pid=t['geometry']['panel_id'];index=sorted(sub['figures']).index(pid)
                geometry_refs.append(dict(role=role,record_id=row['record_id'],target_id=t['target_id'],**t['geometry'],
                                          path=f'../comparison/{role}/figures/{index:04d}/manifest.json'))
    for role,original in originals.items():
        data=copy.deepcopy(original)
        for obs,old in zip(data['observations'],original['observations']):
            for key in ('study_id','group_id','timepoint_id'):obs[key]=canonical(node(role,old,key))
            m=next((m for m in mappings if m['role']==role and m['original_observation_id']==old['observation_id']),None)
            if m:obs['observation_id']=m['coverage']['observation_id']
        for study in data['studies']:
            study['study_id']=canonical(('study_id',role,study['study_id'],''))
        observation_ids={old['observation_id']:new['observation_id'] for old,new in zip(original['observations'],data['observations'])}
        for issue in data['issues']:
            if issue.get('study_id') is not None:issue['study_id']=canonical(('study_id',role,issue['study_id'],''))
            if issue.get('observation_id') is not None:issue['observation_id']=observation_ids[issue['observation_id']]
        data['protocol']['coverage']=coverage
        session=validate(base/f'comparison/{role}/session/manifest.json');sources={s['source_id']:s for s in session['sources']}
        for source in data['sources']:source['path']=f'../comparison/{role}/session/'+sources[source['source_id']]['path']
        errors,_=io.ex.validate(data,base/'handoff',check_files=True)
        io.require(not errors,'Invalid V1 controller projection: '+'; '.join(errors))
        outputs[f'handoff/{role}.extraction.json']=data
    session=validate(base/'comparison/extractor/session/manifest.json')
    plan=dict(schema_version=dual.PLAN,question=session['question'],sources=[dict(source_id=s['source_id'],path='../comparison/extractor/session/'+s['path']) for s in session['sources'] if s['status']=='available'],coverage=coverage,figure_panels=[],pixel_tolerance=2)
    if coverage:dual._plan(plan);outputs['handoff/dual-plan.json']=plan
    return dict(mappings=mappings,geometry=geometry_refs,coverage=coverage,gaps=unresolved,
                geometry_policy='complete retained package references; no numerical rewrite'),outputs


def _resolution(base):
    comparison=validate(base/'comparison/manifest.json');io.require(comparison['schema_version']==KINDS['comparison'],'Resolution requires discovery comparison')
    decisions=io.load(base/'decisions.original.json');_exact(decisions,('comparison_id','actor','decisions'),'decisions')
    io.require(decisions['comparison_id']==comparison['comparison_id'],'Stale comparison decisions');io.text(decisions['actor'],'decision actor')
    dual._unique(decisions['decisions'],'record_id','decisions');rows={r['record_id']:r for r in comparison['records']}
    sources={s['source_id']:s for s in validate(base/'comparison/extractor/session/manifest.json')['sources']}
    by_id={}
    for d in decisions['decisions']:
        _exact(d,('record_id','choice','reason','evidence'),'decision');io.require(d['record_id'] in rows,'Unknown decision record')
        io.require(d['choice'] in ('extractor','reviewer','pending','out_of_scope'),'Invalid choice');io.text(d['reason'],'decision reason')
        row=rows[d['record_id']];_evidence(d['evidence'],sources,d['choice']!='pending' and row['status']!='agreed')
        if d['choice'] in ('extractor','reviewer'):io.require(row[d['choice']] is not None,'Cannot select missing reader record')
        if d['choice']=='out_of_scope':_evidence(d['evidence'],sources)
        by_id[d['record_id']]=d
    selections=[];coverage=[];unresolved=[]
    for row in comparison['records']:
        decision=by_id.get(row['record_id']);choice=decision['choice'] if decision else 'extractor' if row['status']=='agreed' else 'pending'
        selected=row.get(choice) if choice in ('extractor','reviewer') else None
        result=dict(row,choice=choice,selected=selected,decision=decision);selections.append(result)
        if choice=='pending':unresolved.append(dict(record_id=row['record_id'],reason=row['status']))
        # An unavailable/unread component on either side remains an explicit source gap.
        if row['kind']=='material':
            for role in ('extractor','reviewer'):
                if row[role] and row[role]['status'] in GAPS:
                    unresolved.append(dict(record_id=row['record_id'],role=role,reason=row[role]['status']))
        elif selected is not None:
            coverage.append(dict(record_id=row['record_id'],choice=choice,target=selected,unknown_fields=_unknown(selected)))
    for row in selections:
        if row['kind']=='target' and row['selected'] is not None:
            material=next((m for m in selections if m['kind']=='material' and m.get(row['choice']) is not None and
                           m[row['choice']]['material_id']==row['selected']['material_id']),None)
            if material is None or material['selected'] is None or material['selected']['status']!='read':
                unresolved.append(dict(record_id=row['record_id'],reason='target_material_not_selected_as_read'))
    handoff,outputs=_handoff(base,selections);unresolved+=handoff['gaps']
    payload=dict(comparison_id=comparison['comparison_id'],actor=decisions['actor'],complete=not unresolved,
                 unresolved=unresolved,usable_counts=_usable(coverage),handoff=handoff,
                 completeness_boundary='Declared component census and enumerated target union only; shared omissions remain possible')
    outputs.update({'selections.json':selections,'coverage.json':coverage,'unresolved.json':unresolved})
    outputs['coverage.csv']=_csv_text(('record_id','origin','target_id','unknown_fields'),[
        dict(record_id=r['record_id'],origin=r['target']['value_origin'],target_id=r['target']['target_id'],unknown_fields=r['unknown_fields']) for r in coverage])
    return payload,outputs,{'decisions.original.json'},['comparison']


DERIVE={'session':_session,'seal':_seal,'comparison':_comparison,'resolution':_resolution}


def _receipt(base,kind,payload,roots,children,derived):
    expected=set(roots)|set(derived)
    for child in children:
        expected.add(child+'/manifest.json');expected.update(child+'/'+p for p in dual._tree(base/child))
    io.require(set(dual._tree(base))==expected,'Unexpected artifact file outside exact schema closure')
    receipt=dict(schema_version=KINDS[kind],**payload,human_reviewed=False,analysis_ready=False,
                 files=[io.pin(base,p) for p in dual._tree(base)])
    receipt[kind+'_id']=io.fingerprint(receipt)
    return receipt


def _derived(base,outputs,write):
    for name,value in outputs.items():
        path=base/name
        if write:
            path.parent.mkdir(parents=True,exist_ok=True)
            if isinstance(value,str):path.write_bytes(value.encode('utf-8'))
            else:io.write_json(path,value)
        elif isinstance(value,str):io.require(path.read_bytes()==value.encode('utf-8'),'Derived text replay mismatch: '+name)
        else:io.require(dual._same(io.load(path),value),'Derived record replay mismatch: '+name)


def _finish(stage,kind):
    payload,outputs,roots,children=DERIVE[kind](stage);_derived(stage,outputs,True)
    io.write_json(stage/'manifest.json',_receipt(stage,kind,payload,roots,children,outputs));validate(stage/'manifest.json')


def resolve(comparison_path,decisions_path,out):
    """Source-backed whole-record dispositions; unknown science remains explicitly unknown."""
    comparison=dual._file(comparison_path);validate(comparison);decisions=dual._file(decisions_path)
    dual._guard(out,[decisions],[comparison.parent])
    with io.publish(out) as stage:
        dual._copy_package(comparison,stage/'comparison');shutil.copyfile(decisions,stage/'decisions.original.json');_finish(stage,'resolution')
    return Path(out).absolute()/'manifest.json'


def validate(path):
    """Replay exact closure, IDs, source binding, canonical links and all derived projections."""
    path,receipt=dual._read(path);io.require(path.name=='manifest.json' and isinstance(receipt,dict),'Expected manifest.json')
    kind=next((k for k,v in KINDS.items() if receipt.get('schema_version')==v),None);io.require(kind is not None,'Unknown discovery schema')
    pins=receipt.get('files');io.require(isinstance(pins,list) and all(isinstance(p,dict) and isinstance(p.get('path'),str) for p in pins),'Invalid pins')
    names=[p['path'] for p in pins];io.require(len(names)==len(set(names)) and sorted(names)==dual._tree(path.parent),'Exact pinned closure mismatch')
    for pin in pins:io.check_pin(path.parent,pin)
    payload,outputs,roots,children=DERIVE[kind](path.parent);_derived(path.parent,outputs,False)
    io.require(dual._same(receipt,_receipt(path.parent,kind,payload,roots,children,outputs)),'Discovery receipt replay mismatch')
    report=copy.deepcopy(receipt)
    if kind=='seal':report['submission']=io.load(path.parent/'submission.original.json')
    if kind=='comparison':report['records']=outputs['records.json']
    if kind=='resolution':report.update(selections=outputs['selections.json'],coverage=outputs['coverage.json'])
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for name,args in (('freeze',('plan',)),('seal',('session','submission')),('compare',('extractor','reviewer')),('resolve',('comparison','decisions')),('validate',('manifest',))):
        cmd=sub.add_parser(name)
        for arg in args:cmd.add_argument(arg,type=Path)
        if name!='validate':cmd.add_argument('--out',required=True,type=Path)
        if name=='seal':cmd.add_argument('--host-observations',type=Path)
        if name=='compare':cmd.add_argument('--pairings',type=Path)
    args=parser.parse_args(argv)
    try:
        if args.command=='freeze':result=freeze(args.plan,args.out)
        elif args.command=='seal':result=seal(args.session,args.submission,args.out,args.host_observations)
        elif args.command=='compare':result=compare(args.extractor,args.reviewer,args.out,args.pairings)
        elif args.command=='resolve':result=resolve(args.comparison,args.decisions,args.out)
        else:result=validate(args.manifest)['schema_version']+' validated; human_reviewed=false, analysis_ready=false'
        print(result)
    except (ValueError,OSError,TypeError,KeyError) as exc:print('ERROR: '+str(exc),file=sys.stderr);return 1
    return 0


if __name__=='__main__':sys.exit(main())
