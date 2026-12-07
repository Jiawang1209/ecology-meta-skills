"""Derived editable research reporting over a closed review-methods package.

Python 3.9+, stdlib, offline. Current trusted validators replay retained data;
no code from a research artifact is imported or executed.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_pipeline import review_methods as methods
from research_pipeline import run_contract as rc
from research_pipeline import review_support

PACKAGE = 'research-delivery-package/1'
INPUT = 'research-delivery-input/1'
MAX_FILE = 128 * 1024 * 1024
MAX_JSON = 32 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_ENTRIES = 10000
MAX_DEPTH = 32
_require = rc._require


def _safe(path):
    path = Path(path).absolute()
    for part in (path,) + tuple(path.parents):
        _require(not part.is_symlink(), 'symlink forbidden: ' + str(part))
    return path


def _sha(value):
    _require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'invalid SHA256')
    return value


def _raw(path, maximum=None):
    """Enforce limits during reads, not only against a preceding pathname stat."""
    path = _safe(path)
    maximum = min(MAX_FILE, MAX_JSON if path.suffix.lower()=='.json' else MAX_FILE) if maximum is None else maximum
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        _require(stat.S_ISREG(before.st_mode) and before.st_size <= maximum, 'nonregular input or file byte limit')
        chunks=[];total=0
        while True:
            chunk=stream.read(min(1024*1024, maximum-total+1))
            if not chunk:break
            total+=len(chunk);_require(total<=maximum, 'file byte limit during read');chunks.append(chunk)
        after=os.fstat(stream.fileno())
        _require((before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_size,after.st_mtime_ns,after.st_ctime_ns)
                 and total==before.st_size, 'input changed during read')
    return b''.join(chunks)


def _load(path):
    raw=_raw(path, min(MAX_JSON,MAX_FILE))
    def pairs(items):
        result={}
        for key,value in items:
            _require(key not in result, 'duplicate JSON key');result[key]=value
        return result
    def finite(text):
        value=float(text);_require(math.isfinite(value),'nonfinite JSON number');return value
    try:
        return json.loads(raw,object_pairs_hook=pairs,parse_float=finite,parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
    except (UnicodeError,json.JSONDecodeError,RecursionError) as exc:
        raise ValueError('invalid or excessively nested JSON') from exc


def _walk(root):
    root=_safe(root);_require(root.is_dir(), 'package directory missing')
    count=0;stack=[(root,0)]
    while stack:
        directory,depth=stack.pop();_require(depth<=MAX_DEPTH, 'package depth limit')
        with os.scandir(directory) as entries:
            for entry in entries:
                count+=1;_require(count<=MAX_ENTRIES, 'package entry limit')
                path=Path(entry.path);_require(not entry.is_symlink(), 'symlink forbidden')
                mode=entry.stat(follow_symlinks=False).st_mode
                if stat.S_ISDIR(mode):
                    yield path,True;stack.append((path,depth+1))
                else:
                    _require(stat.S_ISREG(mode), 'nonregular package file')
                    yield path,False


def _inventory(root, omit_manifest=False, destination=None, budget=None):
    root=_safe(root);files={};directories=[];total=0
    if destination is not None:destination.mkdir()
    for path,is_directory in _walk(root):
        name=path.relative_to(root).as_posix()
        if is_directory:
            directories.append(name)
            if destination is not None:(destination/name).mkdir(parents=True,exist_ok=True)
            continue
        remaining=MAX_TOTAL-total
        if budget is not None:remaining=min(remaining,MAX_TOTAL-budget[0])
        raw=_raw(path,min(MAX_FILE,MAX_JSON if path.suffix.lower()=='.json' else MAX_FILE,remaining));total+=len(raw)
        _require(total<=MAX_TOTAL, 'package byte limit')
        if budget is not None:
            budget[0]+=len(raw);_require(budget[0]<=MAX_TOTAL, 'total copying byte limit')
        if destination is not None:
            target=destination/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        if not (omit_manifest and name=='manifest.json'):files[name]=hashlib.sha256(raw).hexdigest()
    return dict(files=files,directories=sorted(directories))


def _bytes(value):
    chunks=[];total=0
    encoder=json.JSONEncoder(ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)
    for chunk in encoder.iterencode(value):
        raw=chunk.encode('utf-8');total+=len(raw)
        _require(total+1<=MAX_JSON, 'serialized JSON byte limit');chunks.append(raw)
    return b''.join(chunks)+b'\n'


def _relative(root, name):
    _require(type(name) is str and name and '\\' not in name and not Path(name).is_absolute()
             and all(p not in ('','..','.') for p in name.split('/')), 'fenced relative path required')
    return _safe(root/name)


def _overlap(out, source):
    out=_safe(out).resolve();source=_safe(source).resolve()
    _require(out!=source and source not in out.parents and out not in source.parents, 'output/source overlap forbidden')


def _notes(value, root, anchor):
    if value is None:return dict(status='unknown',actor=None,deviations=None,basis='No deviation declaration supplied; absence is not verified none')
    rc._shape(value,('schema_version','methods_manifest_sha256','actor','deviations'))
    _require(value['schema_version']=='research-delivery-notes/1', 'unsupported notes schema')
    _require(value['methods_manifest_sha256']==anchor, 'notes methods SHA256 mismatch')
    rc._shape(value['actor'],('id','kind'));rc._text(value['actor']['id'],'notes actor')
    _require(value['actor']['kind'] in ('ai','human'), 'invalid notes actor kind')
    for row in methods._array(value['deviations']):
        rc._shape(row,('statement','evidence'));rc._text(row['statement'],'deviation statement')
        _require(bool(methods._array(row['evidence'])), 'deviation requires retained evidence citation')
        for ev in row['evidence']:
            rc._shape(ev,('path','sha256','locator','quote'));rc._text(ev['locator'],'locator');rc._text(ev['quote'],'quote')
            path=_relative(root,ev['path']);_require(hashlib.sha256(_raw(path)).hexdigest()==_sha(ev['sha256']), 'deviation evidence pin mismatch')
    return dict(status='attributed_declaration',actor=value['actor'],deviations=value['deviations'],
                basis='Caller declaration, including declared empty list; pins and locator/quote do not prove semantic truth or completeness')


def _screening(root, native):
    if native['screening'] is None:return None,None,None,None,[]
    base=root/'screening';reports=_load(base/'reports.json');registry=_load(base/'registry/registry.json')
    selected=native['screening']['selected_view'];decisions=_load(base/'decisions.json')['decisions']
    reasons={r['decision_id']:r for r in native['screening']['decision_reasons']};rows=[]
    for decision in decisions:
        if not (decision['layer']==selected['layer'] and decision['origin']==selected['origin'] and decision['actor_id'] in selected['actor_ids']):continue
        if decision['outcome'] not in ('exclude','pending'):continue
        # A conflicting or upstream-inapplicable declaration is not a settled exclusion.
        groups=selected['stages'][decision['stage']]
        if not any(decision['report_id'] in group[decision['outcome']] for group in groups.values()):continue
        rows.append(dict(decision,**{k:v for k,v in reasons[decision['decision_id']].items() if k!='decision_id'}))
    excluded={d['report_id'] for d in rows if d['outcome']=='exclude'}
    return native['screening'],len(reports['reports']),len(registry['occurrences']),len(excluded),rows


def _derive(base, value):
    rc._shape(value,('schema_version','methods_manifest_sha256','notes','execution_assets','build_tools'))
    _require(value['schema_version']==INPUT,'unsupported delivery input')
    root=base/'methods';anchor=hashlib.sha256(_raw(root/'manifest.json')).hexdigest()
    _require(anchor==_sha(value['methods_manifest_sha256']), 'methods manifest SHA256 mismatch')
    native=methods.validate(root/'manifest.json',anchor)
    protocol=_load(root/'run/protocol/protocol.json');evidence=_load(root/'run/evidence.json')
    decisions=_load(root/'decisions.json');analyses=[];all_studies=set();effects=0;effect_rows=0;prepared_comparisons=0;models_count=0
    prepared=rc._analyse(evidence,root/'run')
    for item in evidence['analyses']:
        data,scenarios,comparisons,statuses=prepared[item['id']]
        result_path=rc._artifact(item['results'],root/'run');result=_load(result_path)
        prepared_metadata=_load(root/'run'/item['path']/'analysis.json')
        records=[]
        for sid,scenario in scenarios.items():
            studies=sorted({comparisons[c]['study_id'] for c in scenario['comparison_ids']})
            records.append(dict(scenario,declared_study_ids=studies,declared_study_count=len(studies),effect_count=len(scenario['comparison_ids']),model_rows=len(statuses[sid])))
        selected_ids=set(cid for scenario in scenarios.values() for cid in scenario['comparison_ids'])
        study_ids=sorted({comparisons[cid]['study_id'] for cid in selected_ids});all_studies.update(study_ids)
        analysis_effect_rows=sum(len(s['comparison_ids']) for s in scenarios.values())
        effects+=len(selected_ids);effect_rows+=analysis_effect_rows;prepared_comparisons+=len(comparisons);models_count+=len(result['models'])
        analyses.append(dict(analysis_id=item['id'],prepared_path='methods/run/'+item['path'],results_path='methods/run/'+item['results']['path'],
            results_sha256=item['results']['sha256'],question=data['question'],effect_count=len(selected_ids),effect_rows=analysis_effect_rows,prepared_comparison_count=len(comparisons),selected_comparison_ids=sorted(selected_ids),declared_study_ids=study_ids,
            scenarios=records,models=result['models'],prepared_metadata=prepared_metadata,effect_definition=result.get('effect_definition'),
            effect_method=result.get('effect_method'),prepared_effect_method=data.get('effect_method'),
            sampling_design_audit=result.get('sampling_design_audit'),analyst_context=result.get('analyst_context'),
            warnings=result.get('warnings'),versions=result.get('versions'),limitations=result.get('limitations'),
            leave_one_study=result.get('leave_one_study'),synthetic_demonstration=result.get('synthetic_demonstration'),
            retained_result=result))
    screening,reports,occurrences,excluded,exclusions=_screening(root,native)
    checked=[s for s in evidence['sources'] if s['state']=='checked']
    source_paths={s['path'] for s in checked};source_hashes={s['sha256'] for s in checked}
    audit=native['identity']['audit']
    assets=[];expected={'methods','input.json','manifest.json'}
    if value['execution_assets']:expected.add('execution-assets')
    by_id={a['analysis_id']:a for a in analyses};seen=set()
    for index,item in enumerate(methods._array(value['execution_assets'])):
        rc._shape(item,('analysis_id','directory','files','directories','results_sha256'))
        aid=item['analysis_id'];_require(aid in by_id and aid not in seen,'unknown/duplicate execution asset analysis');seen.add(aid)
        _require(item['directory']=='execution-assets/'+str(index), 'execution assets closure path mismatch')
        directory=_relative(base,item['directory']);_require(_inventory(directory)=={k:item[k] for k in ('files','directories')},'execution asset inventory mismatch')
        _require(item['results_sha256']==by_id[aid]['results_sha256'] and hashlib.sha256(_raw(directory/'results.json')).hexdigest()==item['results_sha256'], 'execution result SHA256 mismatch')
        assets.append(dict(item,executed_by_delivery=False,authenticity_assessed=False))
    if value['execution_assets']:
        _require({p.name for p in (base/'execution-assets').iterdir()}=={str(i) for i in range(len(assets))}, 'extra execution asset container')
    for name,pin in value['build_tools'].items():
        _require(type(name) is str and name in ('research_pipeline/research_delivery.py','research_pipeline/review_methods.py','skills/ecology-meta-analysis/scripts/analyze.R'),'unknown build tool')
        _sha(pin)
    counts=dict(source_records=len(evidence['sources']),checked_source_records=len(checked),source_files=len(source_paths),distinct_source_hashes=len(source_hashes),
        screening_reports=reports,occurrences=occurrences,excluded_reports=excluded,
        identity_reports=None if audit is None else len(audit['reports']),native_query_captures=len(native['search_coverage']),recorded_query_runs=len(evidence['query_runs']),
        target_dispositions=len(evidence['dispositions']),effects=effects,effect_rows=effect_rows,prepared_comparisons=prepared_comparisons,models=models_count,declared_study_ids=len(all_studies),independent_studies=None)
    summary=dict(schema_version='research-delivery-summary/1',question=protocol['question'],review_type=protocol['review_type'],
        methods_manifest_sha256=anchor,protocol=protocol,counts=counts,source_records=evidence['sources'],
        target_dispositions=evidence['dispositions'],recorded_query_runs=evidence['query_runs'],native_searches=native['search_coverage'],
        screening=screening,exclusions=exclusions,analyses=analyses,native_methods=native,
        declarations=decisions,deviations=_notes(value['notes'],root,anchor),execution_assets=assets,build_tools=value['build_tools'],
        scientific_approval_assessed=False,human_reviewed=False,
        limits=['Generated report is not scientific-methods or inference approval.',
                'Declared study labels are not independently established experiments; scenarios and model rows do not increase independent k.',
                'Missing screening, searches or deviation notes remain unknown; no complete PRISMA flow is inferred.',
                'Validation replays current trusted native validators and derived files, not R fits or retained executable code.',
                'Hashes detect changes, not authenticity or coordinated repinning.'])
    return summary,expected


def _csv(columns,rows):
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader()
    for row in rows:
        def cell(value):
            if isinstance(value,(dict,list)):value=json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)
            return review_support.csv_safe(value) if isinstance(value,str) else value
        writer.writerow({k:cell(row.get(k)) for k in columns})
        _require(stream.tell()<=MAX_FILE,'CSV output byte limit')
    raw=('\ufeff'+stream.getvalue()).encode('utf-8');_require(len(raw)<=MAX_FILE,'CSV output byte limit')
    return raw


def _generated(summary):
    files={'summary.json':_bytes(summary)}
    count_rows=[dict(metric=k,value=v,status='unknown' if v is None else 'recorded',basis='Separate native record scopes; no count implies independent k') for k,v in summary['counts'].items()]
    for a in summary['analyses']:
        for s in a['scenarios']:
            for k in ('effect_count','declared_study_count','model_rows'):
                count_rows.append(dict(metric=a['analysis_id']+'/'+s['id']+'/'+k,value=s[k],status='recorded',basis='Per analysis/scenario; never sum alternative scenarios as independent experiments'))
    flow=[]
    if summary['screening'] is None:
        flow.append(dict(status='unknown',count=None,report_ids=None))
    else:
        view=summary['screening']['selected_view']
        for stage,groups in view['stages'].items():
            for group,partitions in groups.items():
                for partition,ids in partitions.items():
                    if not isinstance(ids,list):continue
                    flow.append(dict(status='recorded',view_id=view['view_id'],layer=view['layer'],origin=view['origin'],actor_ids=view['actor_ids'],stage=stage,group=group,partition=partition,count=len(ids),report_ids=ids))
                    count_rows.append(dict(metric='screening/'+stage+'/'+group+'/'+partition,value=len(ids),status='recorded',basis='Selected native view; report IDs in screening-flow.csv'))
    files['screening-flow.csv']=_csv(('status','view_id','layer','origin','actor_ids','stage','group','partition','count','report_ids'),flow)
    files['counts.csv']=_csv(('metric','value','status','basis'),count_rows)
    identity=summary['native_methods']['identity']['audit']
    reports={} if identity is None else {r['report_id']:r for r in identity['reports']}
    source_rows=[]
    for source in summary['source_records']:
        bindings=[b for b in summary['native_methods']['identity']['report_sources'] if b['source_id']==source['id']]
        for binding in bindings or [None]:
            report={} if binding is None else reports.get(binding['report_id'],{})
            doi=report.get('doi') or None
            source_rows.append(dict(source_id=source['id'],state=source['state'],path=None if 'path' not in source else 'methods/run/'+source['path'],sha256=source.get('sha256'),report_id=None if binding is None else binding['report_id'],title=report.get('title') or None,doi=doi,doi_status='unknown' if doi is None else 'attributed',study_links=report.get('study_links'),mapping_status='not_supplied' if binding is None else 'attributed_native_binding'))
    files['sources.csv']=_csv(('source_id','state','path','sha256','report_id','title','doi','doi_status','study_links','mapping_status'),source_rows)
    exclusions=[dict(status='recorded',report_id=r['report_id'],stage=r['stage'],outcome=r['outcome'],kind=r['kind'],rationale=r['rationale'],decision_id=r['decision_id'],layer=r['layer'],origin=r['origin'],actor_id=r['actor_id']) for r in summary['exclusions']]
    if summary['screening'] is None:exclusions=[dict(status='unknown',rationale='Native screening not supplied; denominators and exclusions unknown')]
    files['exclusions.csv']=_csv(('status','report_id','stage','outcome','kind','rationale','decision_id','layer','origin','actor_id'),exclusions)
    method_rows=[dict(scope='protocol',field=k,value=v) for k,v in summary['protocol'].items()]
    method_rows += [dict(scope='native_methods',field=k,value=summary['native_methods'][k]) for k in ('search_coverage','scope_assessment','identity','appraisals','goals','claims','method_gaps')]
    for a in summary['analyses']:
        method_rows += [dict(scope=a['analysis_id'],field=k,value=a[k]) for k in ('question','scenarios','prepared_metadata','effect_definition','effect_method','prepared_effect_method','sampling_design_audit','analyst_context','versions')]
    method_rows.append(dict(scope='deviations',field='attributed_notes',value=summary['deviations']))
    files['methods.csv']=_csv(('scope','field','value'),method_rows)
    results=[dict(analysis_id=a['analysis_id'],record_kind=kind,scenario_id=row.get('scenario_id'),method=row.get('method'),test=row.get('test'),df=row.get('df'),engine=row.get('engine'),reason=row.get('reason'),status=row.get('status'),k=row.get('k'),n_effects=row.get('n_effects',len(row['comparison_ids']) if isinstance(row.get('comparison_ids'),list) else None),estimate=row.get('estimate'),se=row.get('se'),ci_lower=row.get('ci_lower'),ci_upper=row.get('ci_upper'),record=row) for a in summary['analyses'] for kind,rows in [('model',a['models']),('leave_one_study',a['leave_one_study'] or [])] for row in rows]
    files['results.csv']=_csv(('analysis_id','record_kind','scenario_id','method','test','df','engine','reason','status','k','n_effects','estimate','se','ci_lower','ci_upper','record'),results)
    limitations=[dict(scope='delivery',kind='limit',detail=s) for s in summary['limits']]
    limitations += [dict(scope='native_methods',kind='gap',detail=s) for s in summary['native_methods']['method_gaps']]
    limitations += [dict(scope=a['analysis_id'],kind=k,detail=s) for a in summary['analyses'] for k in ('warnings','limitations') for s in (a[k] or [])]
    files['limitations.csv']=_csv(('scope','kind','detail'),limitations)
    lines=['# Research delivery','',summary['question'],'','Review type: '+summary['review_type'],
        '', 'Generated from the retained [methods package](methods/manifest.json). This editable report does not approve scientific methods or inference.',
        '', '## Counts','', '| Native scope | Count |','| --- | --- |']
    lines += ['| '+k+' | '+('unknown' if v is None else str(v))+' |' for k,v in summary['counts'].items()]
    lines += ['', '[Attributed report/source titles, DOI declarations and study links](sources.csv). Missing bibliographic fields remain unknown.','', 'Study IDs are declarations. Shared experiments across scenarios and FE/REML fits are not new independent studies.', '', '## Frozen question and selection','', 'Selection policy: '+summary['protocol']['selection_policy'], '', 'Missingness policy: '+summary['protocol']['missingness_policy'], '', '[Full frozen protocol](methods/run/protocol/protocol.json)','', '| Goal | Outcome / native unit | Effect measure | Requested inference / scope |', '| --- | --- | --- | --- |']
    lines += ['| '+g['id']+' | '+g['outcome']+' / '+g['unit']+' | '+g['effect_measure']+' | '+g['inference']+' / '+json.dumps(g['requested_scope'],ensure_ascii=False,sort_keys=True)+' |' for g in summary['protocol']['goals']]
    lines += ['', '## Native methods claims','', 'Bounded accounting describes the declared run. Formal methods and primary inference retain their separate native judgments.','']
    lines += ['- '+c['goal_id']+' / '+c['kind']+': '+('supported within native limits' if c['supported'] else 'unsupported; '+', '.join(c['gaps'])) for c in summary['native_methods']['claims']]
    lines += ['', '## Searches, screening and exclusions','',
        'Native screening: '+('unknown; denominators and exclusions unknown.' if summary['screening'] is None else 'Selected view '+summary['screening']['selected_view']['view_id']+'; layer '+summary['screening']['selected_view']['layer']+'; origin '+summary['screening']['selected_view']['origin']+'. See retained partitions and settled decisions.'),
        '', '[Native search metadata and declarations](summary.json) · [Settled exclusions and access gaps](exclusions.csv) · [Methods and assumptions](methods.csv)','']
    if summary['screening'] is not None:
        lines += ['| Stage | Native group | Partition | Count |','| --- | --- | --- | --- |']
        lines += ['| '+r['stage']+' | '+r['group']+' | '+r['partition']+' | '+str(r['count'])+' |' for r in flow]
        lines += ['', '[Partition report IDs and selected-view provenance](screening-flow.csv). Counts are native partitions, not a certified PRISMA flow.','']
    if summary['protocol']['scope']['queries']:
        lines += ['Frozen query strategies:','']+['- '+q['id']+': '+q['text'] for q in summary['protocol']['scope']['queries']]+['']
    lines += ['## Analysis results','']
    for a in summary['analyses']:
        lines += ['### '+a['analysis_id'],'','Measure: '+str(a['question'].get('measure'))+'; native unit: '+str(a['question'].get('unit')),
            '', 'Recorded effect definition: '+str(a['effect_definition'] or 'unknown'),'',
            'Prepared supported design: '+str(a['prepared_metadata'].get('supported_design','unknown')),
            'Prepared variance method: '+str(a['prepared_metadata'].get('variance_method','unknown')),
            'Prepared covariance method/file: '+str(a['prepared_metadata'].get('covariance_method',a['prepared_metadata'].get('covariance_file','unknown'))),
            'The retained effect-definition string and prepared covariance metadata are reported separately; model engines/tests below retain their recorded meaning.','', '| Scenario | Effects | Declared study IDs | Model rows |','| --- | --- | --- | --- |']
        lines += ['| '+s['id']+' | '+str(s['effect_count'])+' | '+str(s['declared_study_count'])+' | '+str(s['model_rows'])+' |' for s in a['scenarios']]
        lines += ['', '| Scenario / model | Status / test / df | Estimate | Recorded interval |','| --- | --- | --- | --- |']
        lines += ['| '+str(m.get('scenario_id'))+' / '+str(m.get('method'))+' | '+str(m.get('status'))+' / '+str(m.get('test','unknown'))+' / '+str(m.get('df','unknown'))+' | '+str(m.get('estimate'))+' | '+str(m.get('ci_lower'))+', '+str(m.get('ci_upper'))+' |' for m in a['models']]
        lines += ['', 'Recorded engine and model rationale:','']
        lines += ['- '+str(m.get('scenario_id'))+' / '+str(m.get('method'))+': engine '+str(m.get('engine','unknown'))+'; '+str(m.get('reason','unknown')) for m in a['models']]
        lines += ['', 'Recorded versions: `'+json.dumps(a['versions'],ensure_ascii=False,sort_keys=True)+'`','', '[Retained results]('+a['results_path']+')','']
    if summary['execution_assets']:
        lines += ['## Retained execution assets','', 'These bounded copies are retained data; delivery does not execute or authenticate them.','']
        for asset in summary['execution_assets']:
            lines += ['- ['+asset['analysis_id']+' / '+name+']('+asset['directory']+'/'+name+')' for name in sorted(asset['files'])]
        lines += ['']
    lines += ['[All models and leave-one-study records](results.csv). Recorded test/df/CI, warnings, effect/variance metadata and versions remain unchanged in summary.json; missing fields stay null.','', '## Deviations','', 'Status: '+summary['deviations']['status']+'. '+summary['deviations']['basis'], '', '## Gaps and interpretation limits','']
    lines += ['- '+r['scope']+': '+str(r['detail']) for r in limitations]
    lines += ['', '[Counts](counts.csv) · [Limitations](limitations.csv) · [Reproduction instructions](reproduce.md)','']
    files['report.md']='\n'.join(lines).encode('utf-8')
    reproduction=['# Reproduce from retained inputs','',
        'Keep this whole delivery and the whole current trusted skill bundle. Use Python 3.9+ standard library. From the trusted bundle root:', '', '```sh',
        'python3 -B -S -m research_pipeline.research_delivery validate /absolute/delivery/manifest.json --expected-sha256 EXTERNAL_DELIVERY_SHA',
        'python3 -B -S -m research_pipeline.review_methods validate /absolute/delivery/methods/manifest.json --expected-sha256 '+summary['methods_manifest_sha256'], '```','',
        'Obtain EXTERNAL_DELIVERY_SHA from the separately retained build receipt. Validation performs no R execution, network access or installation. Do not execute retained evidence scripts.', '',
        'A separate numerical reproduction requires an explicitly selected external Rscript and project library containing metafor and jsonlite. Use the CURRENT TRUSTED bundle runner and a fresh output per analysis; retained prepared inputs are data:', '']
    for a in summary['analyses']:
        reproduction += ['```sh','/explicit/external/Rscript --vanilla /current/trusted/bundle/skills/ecology-meta-analysis/scripts/analyze.R /absolute/delivery/'+a['prepared_path']+' /absolute/new-output --library /explicit/project/r-library','```','', 'Compare effects, scenario identities, model/test/df/intervals, warnings and leave-one-study results against `'+a['results_path']+'`. Reassess source qualification and scope before any new scientific adoption.','']
    reproduction += ['Build-time CURRENT TRUSTED script SHA256 records (not evidence of the original executed script):','', '```json',json.dumps(summary['build_tools'],sort_keys=True,indent=2),'```','',
        'Retained optional execution assets are data only, bound by exact results.json SHA. Their presence is not authentication or independent execution evidence. No model refit is certified by generated-file validation.','']
    files['reproduce.md']='\n'.join(reproduction).encode('utf-8')
    _require(all(len(raw)<=(MAX_JSON if name.endswith('.json') else MAX_FILE) for name,raw in files.items()), 'generated file byte limit')
    _require(sum(map(len,files.values()))<=MAX_TOTAL,'generated output byte limit')
    return files


def build(methods_manifest,new_out,*,expected_sha256,notes_path=None,execution_assets=None):
    """Retain an exact closed package and publish a fresh derived delivery."""
    manifest=_safe(methods_manifest);_require(manifest.name=='manifest.json','expected methods manifest.json')
    anchor=_sha(expected_sha256);_require(hashlib.sha256(_raw(manifest)).hexdigest()==anchor, 'external methods SHA256 mismatch')
    out=_safe(new_out);_overlap(out,manifest.parent)
    _require(not os.path.lexists(out), 'output already exists')
    assets={} if execution_assets is None else execution_assets
    _require(type(assets) is dict and len(assets)<=1000,'bounded execution assets mapping required')
    for source in assets.values():_overlap(out,source)
    if notes_path is not None:_overlap(out,_safe(notes_path))
    budget=[0]
    with review_support.publish(out) as stage:
        original=_inventory(manifest.parent,destination=stage/'methods',budget=budget)
        value=dict(schema_version=INPUT,methods_manifest_sha256=anchor,notes=None if notes_path is None else _load(notes_path),execution_assets=[],
            build_tools={name:hashlib.sha256(_raw(Path(__file__).resolve().parents[1]/name)).hexdigest() for name in ('research_pipeline/research_delivery.py','research_pipeline/review_methods.py','skills/ecology-meta-analysis/scripts/analyze.R')})
        evidence=_load(stage/'methods/run/evidence.json');by_id={a['id']:a for a in evidence['analyses']}
        if assets:(stage/'execution-assets').mkdir()
        for index,(aid,source) in enumerate(sorted(assets.items())):
            _require(aid in by_id,'unknown execution asset analysis')
            name='execution-assets/'+str(index);inv=_inventory(source,destination=stage/name,budget=budget)
            _require(hashlib.sha256(_raw(stage/name/'results.json')).hexdigest()==by_id[aid]['results']['sha256'], 'execution result SHA256 mismatch')
            value['execution_assets'].append(dict(analysis_id=aid,directory=name,results_sha256=by_id[aid]['results']['sha256'],**inv))
        (stage/'input.json').write_bytes(_bytes(value));summary,_=_derive(stage,value)
        generated=_generated(summary)
        _require(budget[0]+len(_raw(stage/'input.json'))+sum(map(len,generated.values()))<=MAX_TOTAL,'output package byte limit')
        for name,raw in generated.items():(stage/name).write_bytes(raw)
        inventory=_inventory(stage,omit_manifest=True)
        (stage/'manifest.json').write_bytes(_bytes(dict(schema_version=PACKAGE,**inventory)))
        _inventory(stage)  # Bound final manifest and aggregate output too.
        _require(_inventory(manifest.parent)==original,'source package changed during delivery')
        validate(stage/'manifest.json')
    return Path(new_out)/'manifest.json'


def validate(manifest,expected_sha256=None):
    """Snapshot bounded data, replay native validators, rederive every output byte."""
    manifest=_safe(manifest)
    if manifest.is_dir():manifest=manifest/'manifest.json'
    _require(manifest.name=='manifest.json','expected manifest.json')
    raw=_raw(manifest)
    if expected_sha256 is not None:_require(hashlib.sha256(raw).hexdigest()==_sha(expected_sha256),'external delivery SHA256 mismatch')
    # A private bounded copy ensures downstream legacy validators see only the
    # captured finite files, never a growing original or executable evidence.
    with tempfile.TemporaryDirectory(prefix='research-delivery-replay-') as temporary:
        base=Path(temporary).resolve()/'delivery';original=_inventory(manifest.parent,destination=base)
        _require(_raw(base/'manifest.json')==raw,'delivery manifest changed during snapshot')
        value=_load(base/'manifest.json')
        _require(value==dict(schema_version=PACKAGE,**_inventory(base,omit_manifest=True)), 'delivery hash/inventory mismatch')
        summary,expected=_derive(base,_load(base/'input.json'));generated=_generated(summary)
        _require({p.name for p in base.iterdir()}==expected|set(generated), 'unreferenced delivery root inventory')
        for name,wanted in generated.items():_require(_raw(base/name)==wanted,'derived delivery replay mismatch: '+name)
        _require(_inventory(manifest.parent)==original,'delivery changed during validation')
        return summary


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    make=sub.add_parser('build');make.add_argument('methods_manifest');make.add_argument('--expected-sha256',required=True);make.add_argument('--out',required=True);make.add_argument('--notes');make.add_argument('--execution-assets')
    check=sub.add_parser('validate');check.add_argument('manifest');check.add_argument('--expected-sha256')
    args=parser.parse_args(argv)
    try:
        if args.command=='validate':result=validate(args.manifest,args.expected_sha256)
        else:
            manifest=build(args.methods_manifest,args.out,expected_sha256=args.expected_sha256,notes_path=args.notes,execution_assets=None if args.execution_assets is None else _load(args.execution_assets))
            result=dict(manifest=str(manifest),sha256=hashlib.sha256(_raw(manifest)).hexdigest())
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as exc:parser.exit(1,str(exc)+'\n')
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False))


if __name__=='__main__':main()
