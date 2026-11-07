"""Portable source-bound comparison and AI selection views; no scientific acceptance.

Declarations are self-attested. This module does not dispatch agents, authenticate
identity, evaluate quotation meaning or establish isolation. Inputs are never edited.
"""
import argparse
from collections import Counter
import copy
from decimal import Decimal
import json
from pathlib import Path
import shutil
import sys

from . import figure_geometry_io as geometry
from . import review_support as io

PLAN = 'dual-agent-plan@1'
KINDS = {k: 'dual-agent-'+k+'@1' for k in ('session', 'seal', 'comparison', 'selection')}
IDS = dict(session='session_id', seal='seal_id', comparison='comparison_id', selection='selection_id')
TARGET_KEYS = {'observation_id', 'study_id', 'group_id', 'timepoint_id', 'target_outcome'}
STATUSES = ('agreed', 'agreed_unknown', 'both_missing', 'one_sided', 'metadata_conflict', 'reading_conflict')
COLUMNS = ('record_id', 'kind', 'target', 'expected', 'status', 'extractor', 'reviewer')


def _file(path):
    path = Path(path).absolute()
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current /= part
        if current.is_symlink():
            io.require(str(current) in ('/var', '/tmp', '/etc') and
                       str(current.resolve()) == '/private'+str(current), 'Symlink input forbidden')
            current = current.resolve()
    return io.inventory._input(path)


def _read(path):
    path = _file(path)
    return path, io.load(path)


def _guard(out, files=(), packages=()):
    dest = Path(out).absolute().resolve()
    for path in files:
        path = Path(path).resolve()
        io.require(not path.is_relative_to(dest), 'Output contains an input')
    for base in packages:
        base = Path(base).resolve()
        io.require(not dest.is_relative_to(base) and not base.is_relative_to(dest),
                   'Nested input/output package forbidden')


def _tree(base):
    files, dirs = set(), set()
    for path in Path(base).rglob('*'):
        io.require(not path.is_symlink(), 'Symlink in package forbidden')
        name = path.relative_to(base).as_posix()
        if path.is_dir():
            dirs.add(name)
        else:
            io.require(path.is_file(), 'Nonregular package member')
            if name != 'manifest.json':
                files.add(name)
    expected_dirs = {parent.as_posix() for name in files for parent in Path(name).parents
                     if parent != Path('.')}
    io.require(dirs == expected_dirs, 'Unexpected/empty directory in package')
    io.require(len(files) <= 4096, 'Review package exceeds file budget')
    return sorted(files)


def _receipt(base, kind, payload):
    roots = {
        'session': {'plan.original.json'},
        'seal': {'submission.original.json','projection.json'},
        'comparison': {'records.json','comparison.csv','report.md'},
        'selection': {'decisions.original.json','selections.json'},
    }
    expected = set(roots[kind])
    children = {'session': [], 'seal': ['session'],
                'comparison': ['extractor','reviewer'], 'selection': ['comparison']}[kind]
    if kind == 'session':
        expected.update(s['path'] for s in payload['sources'])
    if kind == 'seal':
        if payload['extraction_present']:
            expected.update(('extraction.original.json','extraction.json'))
        children += [f'figures/{i:04d}' for i in range(len(payload['figure_panels']))]
    for child in children:
        expected.add(child+'/manifest.json')
        expected.update(child+'/'+name for name in _tree(base/child))
    io.require(set(_tree(base)) == expected, 'Unexpected artifact file outside exact schema closure')
    result = dict(schema_version=KINDS[kind], **payload,
                  human_reviewed=False, analysis_ready=False,
                  files=[io.pin(base, name) for name in _tree(base)])
    result[IDS[kind]] = io.fingerprint(result)
    return result


def _finish(stage, kind, payload):
    io.write_json(stage/'manifest.json', _receipt(stage, kind, payload))
    validate(stage/'manifest.json')


def _copy_package(path, dest):
    shutil.copytree(Path(path).parent, dest)


def _unique(rows, key, label):
    io.require(isinstance(rows, list) and all(isinstance(r, dict) for r in rows), label+' must be a list')
    ids = [io.text(r.get(key), label+'.'+key) for r in rows]
    io.require(len(ids) == len(set(ids)), 'Duplicate '+label+' '+key)


def _plan(data):
    io.require(isinstance(data, dict) and set(data) <=
               {'schema_version','question','sources','coverage','figure_panels','pixel_tolerance'}
               and data.get('schema_version') == PLAN, 'Expected dual-agent-plan@1')
    io.text(data.get('question'), 'question')
    sources = data.get('sources')
    _unique(sources, 'source_id', 'sources')
    io.require(sources and all(set(s) == {'source_id','path'} for s in sources), 'Exact source IDs and paths required')
    for s in sources:
        io.text(s['path'], 'source.path')
    coverage = data.get('coverage')
    _unique(coverage, 'observation_id', 'coverage')
    scopes = []
    for target in coverage:
        io.require(set(target) == TARGET_KEYS and all(isinstance(v,str) and v.strip() for v in target.values()),
                   'Coverage requires exact V1 target keys')
        scopes.append(tuple(target[k] for k in sorted(TARGET_KEYS-{'observation_id'})))
    io.require(len(scopes) == len(set(scopes)), 'Duplicate coverage scope')
    panels = data.get('figure_panels')
    _unique(panels, 'panel_id', 'figure_panels')
    for panel in panels:
        io.require(set(panel) == {'panel_id','source_id','group_ids'} and
                   panel['source_id'] in {s['source_id'] for s in sources}, 'Invalid panel source/keys')
        groups = panel['group_ids']
        io.require(isinstance(groups,list) and groups and all(isinstance(g,str) and g.strip() for g in groups)
                   and len(groups) == len(set(groups)), 'Panel requires unique expected group IDs')
    tolerance = data.get('pixel_tolerance', 2)
    io.require(type(tolerance) is int and 0 <= tolerance <= 100, 'Invalid pixel_tolerance')
    io.require(coverage or panels, 'Frozen scope must not be empty')
    return dict(question=data['question'], coverage=coverage, figure_panels=panels, pixel_tolerance=tolerance)


def _session_payload(base):
    plan = io.load(base/'plan.original.json')
    payload = _plan(plan)
    payload['sources'] = []
    for i, source in enumerate(plan['sources']):
        name = f'sources/{i:04d}.source'
        path = io.inventory._file(base,name)
        payload['sources'].append(dict(source_id=source['source_id'],path=name,sha256=io.ex.digest(path)))
    return payload


def freeze(plan_path, out):
    """Freeze exact original files and neutral expected targets before dispatch."""
    path, plan = _read(plan_path)
    _plan(plan)
    sources = [_file(path.parent/s['path']) for s in plan['sources']]
    _guard(out,[path]+sources)
    with io.publish(out) as stage:
        shutil.copyfile(path,stage/'plan.original.json')
        (stage/'sources').mkdir()
        for i, source in enumerate(sources):
            shutil.copyfile(source, stage/f'sources/{i:04d}.source')
            io.require(io.ex.digest(source) == io.ex.digest(stage/f'sources/{i:04d}.source'), 'Source changed during copy')
        _finish(stage,'session',_session_payload(stage))
    return Path(out).absolute()/'manifest.json'


def _submission(data):
    io.require(isinstance(data,dict) and set(data) <= {'role','actor','source_only','extraction_path','figures'}
               and {'role','actor','source_only','figures'} <= set(data), 'Invalid submission schema')
    io.require(data['role'] in ('extractor','reviewer'), 'Invalid reader role')
    io.text(data['actor'],'actor')
    io.require(data['source_only'] is True, 'Reader must declare source_only=true')
    io.require(data.get('extraction_path') is None or
               isinstance(data['extraction_path'],str) and bool(data['extraction_path'].strip()), 'Invalid extraction_path')
    io.require(isinstance(data['figures'],dict) and all(isinstance(k,str) and k.strip() and
               isinstance(v,str) and v.strip() for k,v in data['figures'].items()), 'Invalid figures mapping')


def _check_v1(data, session):
    sources = {s['source_id']:s['sha256'] for s in session['sources']}
    io.require({s['source_id']:s['sha256'] for s in data['sources']} == sources, 'V1 source set differs from frozen session')
    coverage = data['protocol'].get('coverage', [])
    _unique(coverage,'observation_id','V1 coverage')
    expected = {t['observation_id']:t for t in session['coverage']}
    io.require(all(t == expected.get(t['observation_id']) for t in coverage), 'V1 coverage identity differs from frozen plan')
    # A valid V1 draft may omit targets and may contain newly discovered observations.


def _same(a,b):
    """Replay preserves exact JSON types; numerical equivalence belongs only to comparison."""
    return io.canonical(a)==io.canonical(b)


def _seal_payload(base):
    session = validate(base/'session/manifest.json')
    io.require(session['schema_version'] == KINDS['session'], 'Seal requires a frozen session')
    submission = io.load(base/'submission.original.json')
    _submission(submission)
    panels = {p['panel_id']:p for p in session['figure_panels']}
    io.require(set(submission['figures']) <= set(panels), 'Unexpected figure panel')
    projection = dict(observations={}, figures={})
    has_v1 = submission.get('extraction_path') is not None
    if has_v1:
        original = io.load(base/'extraction.original.json')
        _check_v1(original,session)
        rebased = copy.deepcopy(original)
        sources = {s['source_id']:s for s in session['sources']}
        for source in rebased['sources']:
            source['path'] = 'session/'+sources[source['source_id']]['path']
        _, snapshot, _ = io.extraction_input(base/'extraction.json')
        io.require(_same(snapshot,rebased), 'V1 snapshot does not replay exact original records')
        studies = {s['study_id']:s for s in original['studies']}
        projection['observations'] = {o['observation_id']:dict(observation=o,study=studies[o['study_id']])
                                      for o in original['observations']}
    for i, panel_id in enumerate(sorted(submission['figures'])):
        folder = base/f'figures/{i:04d}'
        report = geometry.validate(folder/'manifest.json')
        config = io.load(folder/'geometry.json')
        source_id = panels[panel_id]['source_id']
        source = next(s for s in session['sources'] if s['source_id'] == source_id)
        io.require(config['source']['sha256'] == source['sha256'], 'Figure source differs from frozen panel source')
        projection['figures'][panel_id] = dict(source_id=source_id, geometry=config, report=report)
    io.require(_same(io.load(base/'projection.json'),projection), 'Seal projection does not replay')
    return dict(session_id=session['session_id'],role=submission['role'],actor=submission['actor'],
                source_only=True,extraction_present=has_v1,figure_panels=sorted(submission['figures']))


def seal(session_path, submission_path, out):
    """Retain a reader's first source-only draft with exact bytes and valid snapshots."""
    session_path = _file(session_path)
    session = validate(session_path)
    io.require(session['schema_version'] == KINDS['session'], 'Expected frozen session')
    sub_path, submission = _read(submission_path)
    _submission(submission)
    panel_ids = {p['panel_id'] for p in session['figure_panels']}
    io.require(set(submission['figures']) <= panel_ids, 'Unexpected figure panel')
    extraction_path = None
    data = None
    if submission.get('extraction_path') is not None:
        extraction_path = _file(sub_path.parent/submission['extraction_path'])
        _, data, _ = io.extraction_input(extraction_path)
        for source in data['sources']:
            _file(extraction_path.parent/source['path'])
        _check_v1(data,session)
    figures = {key:_file(sub_path.parent/value) for key,value in submission['figures'].items()}
    for figure in figures.values():
        geometry.validate(figure)
    _guard(out,[sub_path]+([extraction_path] if extraction_path else []),
           [session_path.parent]+[p.parent for p in figures.values()])
    with io.publish(out) as stage:
        _copy_package(session_path, stage/'session')
        shutil.copyfile(sub_path,stage/'submission.original.json')
        projection = dict(observations={},figures={})
        if data is not None:
            shutil.copyfile(extraction_path,stage/'extraction.original.json')
            snapshot=copy.deepcopy(data)
            sources={s['source_id']:s for s in session['sources']}
            for source in snapshot['sources']:
                source['path']='session/'+sources[source['source_id']]['path']
            io.write_json(stage/'extraction.json',snapshot)
            studies={s['study_id']:s for s in data['studies']}
            projection['observations']={o['observation_id']:dict(observation=o,study=studies[o['study_id']]) for o in data['observations']}
        for i, (key,path) in enumerate(sorted(figures.items())):
            dest=stage/f'figures/{i:04d}'
            _copy_package(path,dest)
            panel=next(p for p in session['figure_panels'] if p['panel_id']==key)
            projection['figures'][key]=dict(source_id=panel['source_id'],geometry=io.load(dest/'geometry.json'),
                                           report=geometry.validate(dest/'manifest.json'))
        io.write_json(stage/'projection.json',projection)
        _finish(stage,'seal',_seal_payload(stage))
    return Path(out).absolute()/'manifest.json'


def _equal(a,b):
    """Compare finite JSON numbers without converting high integers to float."""
    if type(a) in (int,float) and type(b) in (int,float):
        return Decimal(str(a)) == Decimal(str(b))
    if type(a) != type(b):
        return False
    if isinstance(a,dict):
        return set(a)==set(b) and all(_equal(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return len(a)==len(b) and all(_equal(x,y) for x,y in zip(a,b))
    return a==b


def _overall(statuses):
    for status in ('metadata_conflict','reading_conflict','one_sided','both_missing','agreed_unknown'):
        if status in statuses:
            return status
    return 'agreed'


def _field(a,b):
    if a is None or b is None:
        return dict(status='both_missing' if a is b else 'one_sided')
    if not _equal({k:a.get(k) for k in ('count_unit','scope')}, {k:b.get(k) for k in ('count_unit','scope')}):
        status='metadata_conflict'
    elif not _equal({k:a.get(k) for k in ('value','status')},{k:b.get(k) for k in ('value','status')}):
        status='reading_conflict'
    elif a.get('status')!='reported' or a.get('value') in (None,'unknown','uncertain'):
        status='agreed_unknown'
    else:
        status='agreed'
    return dict(status=status)


def _observation(a,b,target):
    fields={}
    metadata=[]
    for side in (a,b):
        obs=side['observation']
        metadata.append({k:obs.get(k) for k in ('study_id','comparison_id','group_id','timepoint_id')})
    mismatches=[]
    if not _equal(*metadata):
        mismatches.append('observation_identity')
    if target:
        for side in (a,b):
            obs=side['observation']
            if any(obs.get(k)!=target[k] for k in ('study_id','group_id','timepoint_id')):
                mismatches.append('frozen_target_identity')
            outcome=obs['fields'].get('outcome',{})
            if outcome.get('status')=='reported' and outcome.get('value')!=target['target_outcome']:
                # Labels may be aliases, but equivalence requires source adjudication.
                mismatches.append('frozen_target_outcome')
    for key in sorted(set(a['observation']['fields']) | set(b['observation']['fields'])):
        fields[key]=_field(a['observation']['fields'].get(key),b['observation']['fields'].get(key))
        if key in ('outcome','group','unit','timepoint','experimental_unit','central_statistic_type','error_type') and fields[key]['status']=='reading_conflict':
            fields[key]['status']='metadata_conflict'
    study_fields={k:_field(a['study']['fields'].get(k),b['study']['fields'].get(k))
                  for k in sorted(set(a['study']['fields'])|set(b['study']['fields']))}
    if any(a['study'].get(k)!=b['study'].get(k) for k in ('study_id','source_ids','eligibility')):
        mismatches.append('study_context')
    status=_overall([f['status'] for f in fields.values()]+[f['status'] for f in study_fields.values()]+
                    (['metadata_conflict'] if mismatches else []))
    return dict(fields=fields,study_fields=study_fields,metadata_conflicts=sorted(set(mismatches)),status=status)


def _point(figure,group):
    if figure is None:
        return None
    config=figure['geometry']
    point=next((p for p in config['points'] if p['group_id']==group),None)
    if point is None:
        return None
    return dict(point=point,source_id=figure['source_id'],source=config['source'],
                page_image=config['page_image'],panel_image=config['panel_image'],target=config['target'],
                value_axis=config['value_axis'],centre_statistic=config['centre_statistic'],error=config['error'],
                calibration=figure['report']['calibration'])


def _page_pixel(side,pixel):
    crop=side['panel_image']['crop']
    return [pixel[0]+crop[0],pixel[1]+crop[1]]


def _figure(a,b,tolerance,expected=False):
    conflicts=[]
    if expected and any(side['point'].get('scope','target')!='target' for side in (a,b)):
        conflicts.append('frozen_target_scope')
    # Crops differ safely only within one exact original page render/frame.
    frame=lambda x:(x['source_id'],{k:x['source'].get(k) for k in ('sha256','kind','page','render_dpi')},
                    {k:x['page_image'].get(k) for k in ('sha256','width','height')},
                    x['value_axis']['orientation'])
    comparable=_equal(frame(a),frame(b))
    if not comparable:
        conflicts.append('page_frame')
    semantics=lambda x:dict(target=x['target'],centre=x['centre_statistic']['type'],
        error={k:x['error'].get(k) for k in ('type','confidence_level','confidence_level_unit')},
        group={k:x['point'].get(k,x['target'].get(k)) for k in ('group_label','scope','outcome','unit','observation_id')})
    if not _equal(semantics(a),semantics(b)):
        conflicts.append('semantic_metadata')
    # Page-coordinate anchors must agree exactly; matching marks alone cannot
    # establish matching value calibrations. Conservatively flag any difference.
    def axis(x):
        result=copy.deepcopy(x['value_axis'])
        for name in ('anchors','check_ticks'):
            result[name]=[dict(pixel=_page_pixel(x,t['pixel']),value=t['value']) for t in result[name]]
        return result
    if not _equal(axis(a),axis(b)):
        conflicts.append('axis_calibration')
    marks={}
    for name in ('centre','lower','upper'):
        left,right=a['point'][name],b['point'][name]
        delta=None
        if left['status']!=right['status']:
            status='reading_conflict'
        elif left['status']!='visible':
            status='agreed_unknown' if left['status']!='not_applicable' else 'agreed'
        elif not comparable:
            status='metadata_conflict'
        else:
            x,y=_page_pixel(a,left['pixel']),_page_pixel(b,right['pixel'])
            delta=[y[i]-x[i] for i in range(2)]
            status='agreed' if all(abs(d)<=tolerance for d in delta) else 'reading_conflict'
        if left.get('basis')!=right.get('basis'):
            status='metadata_conflict'
        marks[name]=dict(status=status,delta_page_pixels=delta)
    unknown=any(not side['point'].get('unit',side['target'].get('unit')) for side in (a,b)) or \
            a['centre_statistic']['type']=='unknown' or a['error']['type']=='unknown' or \
            a['error']['type']=='CI' and a['error'].get('confidence_level') is None
    statuses=[m['status'] for m in marks.values()]+(['metadata_conflict'] if conflicts else [])+(['agreed_unknown'] if unknown else [])
    return dict(marks=marks,frame_comparable=comparable,metadata_conflicts=conflicts,status=_overall(statuses))


def _records(base):
    left=validate(base/'extractor/manifest.json')
    right=validate(base/'reviewer/manifest.json')
    io.require(left['schema_version']==right['schema_version']==KINDS['seal'] and
               left['role']=='extractor' and right['role']=='reviewer','Expected extractor and reviewer seals')
    io.require(left['actor']!=right['actor'],'Independent declared actors must differ')
    io.require(left['session_id']==right['session_id'],'Frozen session mismatch')
    session=validate(base/'extractor/session/manifest.json')
    a,b=(io.load(base/p/'projection.json') for p in ('extractor','reviewer'))
    records=[]
    expected={t['observation_id']:t for t in session['coverage']}
    def add(kind,target,x,y,exp,details):
        rid=io.fingerprint(dict(kind=kind,target=target))
        result=dict(record_id=rid,kind=kind,target=target,expected=exp,extractor=x,reviewer=y)
        if x is None or y is None:
            result['status']='both_missing' if x is y else 'one_sided'
        else:
            result.update(details())
        records.append(result)
    for oid in sorted(set(expected)|set(a['observations'])|set(b['observations'])):
        x,y=a['observations'].get(oid),b['observations'].get(oid)
        target=expected.get(oid,dict(observation_id=oid))
        add('observation',target,x,y,oid in expected,lambda:_observation(x,y,expected.get(oid)))
    for panel in session['figure_panels']:
        pid=panel['panel_id']
        af,bf=a['figures'].get(pid),b['figures'].get(pid)
        groups=set(panel['group_ids'])
        for f in (af,bf):
            if f:
                groups.update(p['group_id'] for p in f['geometry']['points'])
        for group in sorted(groups):
            x,y=_point(af,group),_point(bf,group)
            add('figure_group',dict(panel_id=pid,source_id=panel['source_id'],group_id=group),x,y,
                group in panel['group_ids'],lambda:_figure(x,y,session['pixel_tolerance'],group in panel['group_ids']))
    return records,dict(session_id=left['session_id'],extractor_seal_id=left['seal_id'],reviewer_seal_id=right['seal_id'])


def _csv_rows(records):
    return [{k:io.canonical(row[k]) if isinstance(row[k],(dict,list)) else row[k] for k in COLUMNS} for row in records]


def _report(records,counts):
    lines=['# Independent AI reading comparison','',
           'Reader identity and source-only isolation are self-attested declarations.',
           'Human reviewed: false. Analysis ready: false.',
           'Agreement is consistency of recorded facts, not scientific accuracy. Unknowns remain pending.','']
    lines.extend(f'- {key}: {value}' for key,value in counts.items())
    lines.append('')
    lines.extend(f"- {r['record_id']}: {io.canonical(r['target'])} — {r['status']}" for r in records)
    return '\n'.join(lines)+'\n'


def _comparison_payload(base):
    records,payload=_records(base)
    counts={key:sum(r['status']==key for r in records) for key in STATUSES}
    io.require(_same(io.load(base/'records.json'),records),'Comparison record replay mismatch')
    # CSV is a display projection, never an input to scientific selection.
    import io as stream_io
    import csv
    stream=stream_io.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=COLUMNS);writer.writeheader()
    for row in _csv_rows(records):
        writer.writerow({k:io.csv_safe(row.get(k,'')) for k in COLUMNS})
    io.require((base/'comparison.csv').read_bytes()==b'\xef\xbb\xbf'+stream.getvalue().encode(), 'Comparison CSV replay mismatch')
    io.require((base/'report.md').read_text(encoding='utf-8')==_report(records,counts),'Comparison report replay mismatch')
    return dict(**payload,counts=counts)


def compare(extractor_seal, reviewer_seal, out):
    """Compare full original alternatives without modifying canonical V1 or geometry."""
    paths=[_file(p) for p in (extractor_seal,reviewer_seal)]
    for p in paths:
        validate(p)
    _guard(out,packages=[p.parent for p in paths])
    with io.publish(out) as stage:
        for name,path in zip(('extractor','reviewer'),paths):
            _copy_package(path,stage/name)
        records,_=_records(stage)
        counts={key:sum(r['status']==key for r in records) for key in STATUSES}
        io.write_json(stage/'records.json',records)
        io.write_csv(stage/'comparison.csv',COLUMNS,_csv_rows(records))
        (stage/'report.md').write_text(_report(records,counts),encoding='utf-8')
        _finish(stage,'comparison',_comparison_payload(stage))
    return Path(out).absolute()/'manifest.json'


def _selection(base):
    comparison=validate(base/'comparison/manifest.json')
    io.require(comparison['schema_version']==KINDS['comparison'],'Expected comparison artifact')
    decisions=io.load(base/'decisions.original.json')
    io.require(isinstance(decisions,dict) and set(decisions)=={'comparison_id','actor','decisions'} and
               decisions['comparison_id']==comparison['comparison_id'],'Invalid/stale comparison decisions')
    io.text(decisions['actor'],'decision actor')
    _unique(decisions['decisions'],'record_id','decisions')
    by_id={r['record_id']:r for r in comparison['records']}
    session=validate(base/'comparison/extractor/session/manifest.json')
    source_ids={s['source_id'] for s in session['sources']}
    selected={}
    for d in decisions['decisions']:
        io.require(set(d)=={'record_id','choice','reason','evidence'} and d['record_id'] in by_id,
                   'Unknown record or invalid decision keys')
        io.require(d['choice'] in ('extractor','reviewer','pending'),'Invalid whole-record choice')
        io.text(d['reason'],'decision reason')
        io.require(isinstance(d['evidence'],list),'Decision evidence must be a list')
        row=by_id[d['record_id']]
        for ev in d['evidence']:
            io.require(isinstance(ev,dict) and set(ev)=={'source_id','locator','quote'} and ev['source_id'] in source_ids,
                       'Decision evidence must reference a registered source')
            io.text(ev['locator'],'evidence locator');io.text(ev['quote'],'evidence quote')
        if d['choice']!='pending':
            io.require(row[d['choice']] is not None,'Cannot choose a missing alternative')
            io.require(row['status']=='agreed' or d['evidence'],'Source locator and quote required for disputed/unknown selection')
        selected[d['record_id']]=d
    selections=[]
    for row in comparison['records']:
        decision=selected.get(row['record_id'])
        choice=decision['choice'] if decision else ('extractor' if row['status']=='agreed' else 'pending')
        selections.append(dict(record_id=row['record_id'],kind=row['kind'],target=row['target'],choice=choice,
            status='pending' if choice=='pending' else 'ai_consistent' if row['status']=='agreed' else 'ai_selected',
            selected=None if choice=='pending' else row[choice],decision=decision))
    return selections,dict(comparison_id=comparison['comparison_id'],actor=decisions['actor'])


def _selection_payload(base):
    selections,payload=_selection(base)
    io.require(_same(io.load(base/'selections.json'),selections),'Selection replay mismatch')
    return dict(**payload,counts=dict(Counter(s['status'] for s in selections)))


def resolve(comparison, decisions, out):
    """Create a separate immutable AI selection view; no new numeric alternative."""
    comparison=_file(comparison)
    validate(comparison)
    decisions=_file(decisions)
    _guard(out,[decisions],packages=[comparison.parent])
    with io.publish(out) as stage:
        _copy_package(comparison,stage/'comparison')
        shutil.copyfile(decisions,stage/'decisions.original.json')
        selections,_=_selection(stage)
        io.write_json(stage/'selections.json',selections)
        _finish(stage,'selection',_selection_payload(stage))
    return Path(out).absolute()/'manifest.json'


def validate(path):
    """Verify exact pinned closure and replay all derived content without originals."""
    path,receipt=_read(path)
    io.require(path.name=='manifest.json' and isinstance(receipt,dict),'Expected manifest.json')
    kind=next((k for k,v in KINDS.items() if receipt.get('schema_version')==v),None)
    io.require(kind is not None,'Unknown dual-agent artifact schema')
    pins=receipt.get('files')
    io.require(isinstance(pins,list) and all(isinstance(p,dict) and isinstance(p.get('path'),str) for p in pins),'Invalid file pins')
    names=[p['path'] for p in pins]
    io.require(len(names)==len(set(names)) and sorted(names)==_tree(path.parent),'Exact pinned file closure mismatch')
    for pin in pins:
        io.check_pin(path.parent,pin)
    payload={'session':_session_payload,'seal':_seal_payload,
             'comparison':_comparison_payload,'selection':_selection_payload}[kind](path.parent)
    expected=_receipt(path.parent,kind,payload)
    io.require(_same(receipt,expected),'Receipt/identity replay mismatch')
    report=copy.deepcopy(receipt)
    if kind=='seal':
        report['projection']=io.load(path.parent/'projection.json')
    elif kind=='comparison':
        report['records']=io.load(path.parent/'records.json')
    elif kind=='selection':
        report['selections']=io.load(path.parent/'selections.json')
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for name,args in (('freeze',('plan',)),('seal',('session','submission')),
                      ('compare',('extractor','reviewer')),('resolve',('comparison','decisions')),
                      ('validate',('manifest',))):
        cmd=sub.add_parser(name)
        for arg in args:
            cmd.add_argument(arg,type=Path)
        if name!='validate':
            cmd.add_argument('--out',required=True,type=Path)
    args=parser.parse_args(argv)
    try:
        if args.command=='freeze': result=freeze(args.plan,args.out)
        elif args.command=='seal': result=seal(args.session,args.submission,args.out)
        elif args.command=='compare': result=compare(args.extractor,args.reviewer,args.out)
        elif args.command=='resolve': result=resolve(args.comparison,args.decisions,args.out)
        else:
            report=validate(args.manifest)
            result=report['schema_version']+' validated; human_reviewed=false, analysis_ready=false'
        print(result)
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':
    sys.exit(main())
