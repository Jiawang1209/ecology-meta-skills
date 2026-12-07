"""Bounded methods assurance over existing evaluated runs and native closures.

This replays accounting and attributed decisions, not scientific truth, exhaustive
search, external preregistration or PRISMA certification. Python 3.9+, offline.
"""
import argparse
import importlib
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile

from . import run_contract as rc
from . import review_support as io

VERSION = 'review-methods-decisions/1'
PACKAGE = 'review-methods-package/1'
LIMITS = ['source_pins_and_declared_locator_quote_not_semantic_entailment',
          'scope_appraisal_and_identity_are_attributed_interpretations',
          'native_exhaustion_not_search_sufficiency', 'whole_import_not_database_coverage',
          'protocol_freeze_not_external_preregistration', 'not_PRISMA_certification',
          'hashes_detect_changes_not_authentication_or_coordinated_repinning',
          'evaluated_result_not_independent_numerical_replay']
FIELDS = ('schema_version', 'actor', 'run_manifest_sha256', 'screening', 'identity_input',
          'qualifications', 'query_bindings', 'report_sources', 'decision_reasons',
          'scope_assessment', 'domains', 'appraisals', 'requested_claims')
MAX_FILE = 128 * 1024 * 1024
MAX_TOTAL = 8 * 1024 * 1024 * 1024
_require, _shape, _text = rc._require, rc._shape, rc._text


def _safe(path):
    path = Path(path).absolute()
    for p in (path,) + tuple(path.parents):
        _require(not p.is_symlink(), 'symlink forbidden: ' + str(p))
    return path


def _read(path, maximum=32 * 1024 * 1024):
    path = _safe(path)
    _require(stat.S_ISREG(path.stat().st_mode) and path.stat().st_size <= maximum, 'nonregular or oversized input')
    return rc._load(path)


def _inventory(root, *, omit_own_manifest=False):
    root = _safe(root); _require(root.is_dir(), 'package directory missing')
    files, directories, total = {}, [], 0
    for index, path in enumerate(root.rglob('*')):
        _require(index < 100000 and not path.is_symlink(), 'package entry limit or symlink')
        mode = path.stat().st_mode
        if stat.S_ISDIR(mode):
            directories.append(path.relative_to(root).as_posix()); continue
        _require(stat.S_ISREG(mode), 'nonregular package file')
        size = path.stat().st_size; total += size
        _require(size <= MAX_FILE and total <= MAX_TOTAL, 'package byte limit')
        if not (omit_own_manifest and path == root / 'manifest.json'):
            files[path.relative_to(root).as_posix()] = rc._hash(path.read_bytes())
    return dict(files=files, directories=sorted(directories))


def _array(value):
    _require(type(value) is list and len(value) <= 10000, 'bounded list required')
    return value


def _strings(value):
    for x in _array(value): _text(x, 'list text')
    return value


def _unique(rows, key):
    result = {}
    for r in _array(rows):
        _require(type(r) is dict, 'row object required'); name = _text(r.get(key), key)
        _require(name not in result, 'duplicate ' + key); result[name] = r
    return result


def _choice(value, choices, label):
    _require(type(value) is str and value in choices, 'invalid ' + label)


def _sha(value):
    _require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'invalid SHA256')
    return value


def _path(base, value, closed=False):
    path = Path(_text(value, 'path'))
    if closed:
        _require(not path.is_absolute() and '..' not in path.parts, 'closed relative path required')
    return _safe(path if path.is_absolute() else base / path)


def _pin(pin, base, closed=False):
    _shape(pin, ('path','sha256')); path = _path(base,pin['path'],closed)
    _sha(pin['sha256']); _require(path.is_file() and path.stat().st_size <= MAX_FILE, 'source file missing or oversized')
    _require(rc._hash(path.read_bytes()) == pin['sha256'], 'source pin mismatch')
    return path


def _search(name):
    scripts = Path(__file__).resolve().parents[1] / 'skills/ecology-literature-search/scripts'
    old = list(sys.path)
    try:
        sys.path.insert(0,str(scripts)); module = importlib.import_module(name)
        _require(Path(module.__file__).resolve() == scripts / (name+'.py'), 'untrusted search module origin')
        return module
    finally: sys.path[:] = old


def _evidence(rows, base, closed=False):
    for ev in _array(rows):
        _shape(ev, ('path','sha256','locator','quote'))
        _text(ev['locator'],'locator'); _text(ev['quote'],'quote')
        _pin({k:ev[k] for k in ('path','sha256')},base,closed)


def _declarations(data):
    _shape(data,FIELDS); _require(data['schema_version']==VERSION,'unsupported decisions schema')
    _shape(data['actor'],('id','kind')); _text(data['actor']['id'],'actor')
    _choice(data['actor']['kind'],('ai','human'),'actor kind'); _sha(data['run_manifest_sha256'])
    for key in FIELDS[5:]:
        if key != 'scope_assessment': _array(data[key])
    scope = _shape(data['scope_assessment'],('status','rationale','assumptions','gaps'))
    _choice(scope['status'],('supported','insufficient','unknown'),'scope status')
    _text(scope['rationale'],'scope rationale'); _strings(scope['assumptions']); _strings(scope['gaps'])


def _rebuild_identity(pin, base, closed):
    if pin is None: return None
    path = _pin(pin,base,closed)
    # Rebuild from retained input using CURRENT trusted code; never accept old summary.
    with tempfile.TemporaryDirectory(prefix='review-methods-identity-') as temp:
        out = Path(temp).resolve()/'identity'; _search('search_audit').identity(path,out)
        if closed:
            _require(path == base/'identity/input.json', 'identity closure path mismatch')
            _require(_inventory(path.parent, omit_own_manifest=False) == _inventory(out, omit_own_manifest=False), 'identity closure replay mismatch')
        return _read(out/'identity.json',64*1024*1024)


def _screening(data, base, closed):
    item = data['screening']
    if item is None: return None,{},[]
    _shape(item,('directory','receipt_sha256','view_id')); _sha(item['receipt_sha256'])
    directory = _path(base,item['directory'],closed)
    if closed:_require(directory==base/'screening','screening closure path mismatch')
    _inventory(directory); _search('screening_decisions').validate(directory,item['receipt_sha256'])
    reports = _read(directory/'reports.json',64*1024*1024)
    views = _read(directory/'counts.json',64*1024*1024)['views']
    view = next((v for v in views if v['view_id']==item['view_id']),None)
    _require(view is not None,'unknown selected screening view')
    selected = [d for d in _read(directory/'decisions.json',64*1024*1024)['decisions']
        if d['layer']==view['layer'] and d['origin']==view['origin'] and d['actor_id'] in view['actor_ids']]
    reasons = _unique(data['decision_reasons'],'decision_id'); known = {d['decision_id']:d for d in selected}
    _require(set(reasons)<=set(known),'reason references unknown selected decision')
    access = ('missing_fulltext','paywall','unread','parse_failed','missing_material')
    for d in selected:
        if d['outcome'] in ('exclude','pending'):
            _require(d['decision_id'] in reasons,'exclusion/pending requires typed decision reason')
    for key,r in reasons.items():
        _shape(r,('decision_id','kind','rationale')); _text(r['rationale'],'reason rationale')
        _choice(r['kind'],('eligibility','access_gap','other'),'decision kind'); d=known[key]
        _require(not (r['kind']=='access_gap' and d['outcome']=='exclude'),'access_gap cannot justify exclusion')
        _require(not (d['outcome']=='pending' and d['pending_reason'] in access and r['kind']!='access_gap'), 'pending access reason must remain access_gap')
    unresolved=[]; included=[]
    for stage in view['stages'].values():
        for group in stage.values():
            unresolved += group['pending']+group['unassessed']+group['conflicted']
    for group in view['stages']['fulltext'].values(): included += group['include']
    complete = not (unresolved or reports['membership_conflicted'] or reports['unassigned_occurrences'])
    registry = _read(directory/'registry/registry.json',64*1024*1024)
    return dict(selected_view=view,complete=complete,included_report_ids=sorted(included),
        membership_conflicted=reports['membership_conflicted'],unassigned_occurrences=reports['unassigned_occurrences'],
        decision_reasons=data['decision_reasons']), {r['report_id']:r for r in reports['reports']}, registry['captures']


def _queries(data, protocol, captures, base, closed):
    required = {q['id']:q for q in protocol['scope']['queries']}; native={c['capture_sha256']:c for c in captures}
    seen=set(); rows=[]; gaps=[]
    for b in data['query_bindings']:
        _shape(b,('query_id','capture_sha256','coverage_declaration')); edge=(b['query_id'],b['capture_sha256'])
        _require(edge not in seen,'duplicate query capture edge'); seen.add(edge)
        _require(b['query_id'] in required and b['capture_sha256'] in native,'unknown query/capture foreign key')
        c=native[b['capture_sha256']]; meta=c['original_declaration']; q=c['query']
        declared=b['coverage_declaration']
        if declared is not None:
            _shape(declared,('status','rationale','evidence')); _choice(declared['status'],('complete_export','partial_export','unknown'),'coverage declaration')
            _text(declared['rationale'],'export rationale'); _evidence(declared['evidence'],base,closed)
            _require(declared['evidence'],'export declaration requires sourced evidence')
        match = required[b['query_id']]['text']==q['strategy']
        synthetic = c.get('source_namespace') == 'synthetic'
        actual = None
        if c['adapter']=='epmc':
            actual = meta['transport_mode']=='urllib_live' and meta['timing_mode'] in ('actual_monotonic','actual_segmented_monotonic')
            synthetic = not actual
            coverage=meta['status']; supported=coverage=='exhausted' and meta['termination_reason']=='terminal_consistent'
            basis='native_exhaustion' if supported else 'native_incomplete'
        else:
            coverage='manual_export_unknown'; supported=bool(declared and declared['status']=='complete_export')
            basis='attributed_complete_export' if supported else 'unknown_export_coverage'
        supported=bool(supported and match)
        if not match: gaps.append('query_strategy_mismatch:'+b['query_id'])
        if not supported:gaps.append('query_coverage_unsupported:'+b['query_id'])
        if synthetic:gaps.append('synthetic_capture:'+b['query_id'])
        rows.append(dict(query_id=b['query_id'],capture_sha256=b['capture_sha256'],adapter=c['adapter'],
            query=q,original_metadata=meta,whole_input_complete=c['whole_input_complete'],
            native_coverage=coverage,coverage_supported=supported,coverage_basis=basis,
            coverage_declaration=declared,actual_search=actual,source_namespace=c.get('source_namespace'),
            origin_basis='native_transport_and_timing' if c['adapter']=='epmc' else 'manual_export_search_origin_unknown',exact_strategy_match=match))
    for qid in required:
        if not any(x[0]==qid for x in seen): gaps.append('query_without_native_capture:'+qid)
    if set(native)-{x[1] for x in seen}:gaps.append('unbound_native_captures')
    return rows,gaps


def _report(base, data, closed=False):
    _declarations(data)
    _require(rc._hash((base/'run/manifest.json').read_bytes())==data['run_manifest_sha256'],'evaluated run manifest pin mismatch')
    receipt = rc.validate(base/'run'); protocol=_read(base/'run/protocol/protocol.json')
    evidence=_read(base/'run/evidence.json'); goals={g['id']:g for g in protocol['goals']}
    screening,reports,captures=_screening(data,base,closed)
    if screening is None:_require(not data['decision_reasons'],'decision reasons require screening')
    identity=_rebuild_identity(data['identity_input'],base,closed)
    id_reports={r['report_id']:r for r in identity['reports']} if identity else {}
    if screening is not None and identity:
        _require(set(id_reports)==set(reports),'identity report IDs must equal screening corpus')
    known=set(reports)|set(id_reports); sources={s['id']:s for s in evidence['sources']}
    edges=set(); bound={}
    for b in data['report_sources']:
        _shape(b,('report_id','source_id','sha256')); edge=(b['report_id'],b['source_id'])
        _require(edge not in edges,'duplicate report source edge');edges.add(edge)
        _require(b['report_id'] in known,'unknown report source foreign key')
        _require(b['source_id'] in sources and sources[b['source_id']]['state']=='checked' and sources[b['source_id']]['sha256']==b['sha256'],'evaluated source binding mismatch')
        bound.setdefault(b['report_id'],set()).add(b['source_id'])
    unresolved=sorted(r for r in known if r not in id_reports or not id_reports[r]['study_links'] or
        any(l['status']!='confirmed' for l in id_reports[r]['study_links']))
    by_study={}
    for rid,r in id_reports.items():
        for link in r['study_links']:
            if link['status']=='confirmed':by_study.setdefault(link['study_id'],[]).append(rid)
    identity_report=dict(audit=identity,unresolved_report_ids=unresolved,independent_studies=None,
        multiple_reports_same_study={s:rs for s,rs in by_study.items() if len(rs)>1},
        report_sources=data['report_sources'],basis='confirmed labels are not independent experiments')
    queries,gaps=_queries(data,protocol,captures,base,closed)
    if not (receipt['workflow_complete'] and receipt['coverage']['complete']):gaps.append('bounded_accounting_incomplete')
    if screening is None:gaps.append('screening_not_supplied')
    elif not screening['complete']:gaps.append('screening_incomplete')
    if screening and screening['selected_view']['origin']!='actual_supplied':gaps.append('synthetic_screening_view')
    if not identity:gaps.append('identity_not_supplied')
    adopted=set(screening['included_report_ids']) if screening else set(bound)
    adopted_unresolved=sorted(r for r in adopted if not any(link['status']=='confirmed' for link in id_reports.get(r,{}).get('study_links',[])))
    identity_report['adopted_unresolved_report_ids']=adopted_unresolved
    if adopted_unresolved:gaps.append('adopted_identity_unresolved')
    if screening and adopted-set(bound):gaps.append('included_report_without_run_source_binding')
    scope=data['scope_assessment']
    if scope['status']!='supported' or scope['gaps']:gaps.append('scope_adequacy_not_supported')
    domains=_unique(data['domains'],'domain_id')
    for d in domains.values():
        _shape(d,('domain_id','question','goal_ids'));_text(d['question'],'domain question');_strings(d['goal_ids'])
        _require(d['goal_ids'] and len(set(d['goal_ids']))==len(d['goal_ids']) and set(d['goal_ids'])<=set(goals),'unknown/duplicate domain goal')
    apps={}; appraisal_rows=[]
    for a in data['appraisals']:
        _shape(a,('goal_id','report_id','domain_id','source','judgment','consequence'))
        key=(a['goal_id'],a['report_id'],a['domain_id'])
        _require(key not in apps,'duplicate appraisal');apps[key]=a
        _require(key[0] in goals and key[1] in known and key[1] in bound and key[2] in domains and key[0] in domains[key[2]]['goal_ids'],'unbound report/goal/domain appraisal')
        s=_shape(a['source'],('state','statement','evidence'));j=_shape(a['judgment'],('risk','rationale','assumptions'));c=_shape(a['consequence'],('role','rationale'))
        _choice(s['state'],('reported','not_reported','unread','unavailable','conflicting'),'source state');_text(s['statement'],'source statement');_evidence(s['evidence'],base,closed)
        _choice(j['risk'],('low','concern','high','unknown'),'risk');_text(j['rationale'],'judgment rationale');_strings(j['assumptions'])
        _choice(c['role'],('primary','sensitivity','descriptive','exclude'),'consequence role');_text(c['rationale'],'consequence rationale')
        if s['state'] in ('reported','not_reported','conflicting'):
            _require(len(s['evidence']) >= (2 if s['state']=='conflicting' else 1),'read source state requires evidence')
        else:_require(not s['evidence'],'unread/unavailable cannot claim read evidence')
        _require(not (s['state']!='reported' and j['risk']=='low'),'unknown/nonreported source cannot yield low risk')
        _require(all(ev['sha256'] in {sources[sid]['sha256'] for sid in bound[key[1]]} for ev in s['evidence']),'appraisal evidence must bind report source')
        qualified=j['risk']=='unknown' and c['role']=='primary'
        if qualified:_require(j['assumptions'],'unknown primary requires explicit assumptions')
        appraisal_rows.append(dict(a,qualified_primary=qualified))
    analyses=rc._analyse(evidence,base/'run'); targets={}
    for source in sources.values():
        if source['state']=='checked':
            inv=_read(rc._artifact(source['inventory'],base/'run'))
            targets.update({t['id']:dict(t,source_id=source['id']) for t in inv['targets']})
    goal_details=[]
    quals={}
    for q_index,q in enumerate(data['qualifications']):
        _shape(q,('goal_id','manifest','scenario_id'));_require(q['goal_id'] in goals and q['goal_id'] not in quals,'unknown/duplicate qualification goal')
        manifest=_pin(q['manifest'],base,closed)
        if closed:_require(manifest==base/'qualifications'/str(q_index)/'manifest.json','qualification closure path mismatch')
        from . import scientific_readiness
        result=scientific_readiness.validate(manifest)
        quals[q['goal_id']]=(q,manifest,result)
    for goal_receipt in receipt['goals']:
        gid=goal_receipt['id'];selected=[targets[t] for t in goal_receipt['requested_target_ids']]
        selected_studies=sorted({t['study_id'] for t in selected}); relevant=set();binding_gaps=[]
        for t in selected:
            candidates=[rid for rid in by_study.get(t['study_id'],[]) if t['source_id'] in bound.get(rid,set())]
            if not candidates:binding_gaps.append('selected_study_without_source_bound_confirmed_report:'+t['study_id'])
            relevant.update(candidates)
            relevant.update(rid for rid,sids in bound.items() if t['source_id'] in sids and rid in unresolved
                and not any(l['status']=='confirmed' for l in id_reports.get(rid,{}).get('study_links',[])))
        if screening:
            if not relevant<=set(screening['included_report_ids']):binding_gaps.append('selected_report_not_fulltext_included')
        if not selected:binding_gaps.append('no_selected_targets')
        qualification_binding_gaps=[g for g in binding_gaps if g.startswith('selected_study_without_source_bound_confirmed_report:') or g=='no_selected_targets']
        domain_ids=sorted(d for d,v in domains.items() if gid in v['goal_ids'])
        missing=[dict(report_id=rid,domain_id=d) for rid in sorted(relevant) for d in domain_ids if (gid,rid,d) not in apps]
        if not domain_ids:binding_gaps.append('goal_appraisal_domains_missing')
        if missing:binding_gaps.append('goal_report_domain_coverage_missing')
        if any(rid not in bound for rid in relevant):binding_gaps.append('included_report_without_run_source_binding')
        qualification=None
        if gid in quals:
            q,manifest,result=quals[gid];matches=[]
            for pid,(prepared,scenarios,comparisons,statuses) in analyses.items():
                sid=q['scenario_id']
                if sid not in scenarios:continue
                if rc._hash((manifest.parent/'prepared/manifest.json').read_bytes())!=rc._hash((base/'run'/next(a['path'] for a in evidence['analyses'] if a['id']==pid)/'manifest.json').read_bytes()):continue
                scenario_studies=sorted({comparisons[c]['study_id'] for c in scenarios[sid]['comparison_ids']})
                linked={t['id'] for t in selected if any(d['target_id']==t['id'] and d.get('binding',{}).get('package_id')==pid and d.get('binding',{}).get('scenario_id')==sid for d in evidence['dispositions'])}
                if scenario_studies==selected_studies and linked=={t['id'] for t in selected}:matches.append(pid)
            _require(len(matches)==1,'qualification must bind exact run prepared/scenario/selected study pool')
            request=next((r for r in result['requests'] if r['scenario_id']==q['scenario_id']),None)
            _require(request is not None and request['declared_study_ids']==selected_studies,'qualification selected study identity mismatch')
            qualification=dict(goal_id=gid,scenario_id=q['scenario_id'],request=request,prepared_package_id=matches[0],
                supported=bool(request['ready'] and request['run_allowed'] and request['purpose']=='primary' and not qualification_binding_gaps))
        else:binding_gaps.append('scientific_qualification_not_supplied')
        if qualification is not None and not qualification['supported']:binding_gaps.append('scientific_qualification_not_supported')
        primary_apps=[a for a in appraisal_rows if a['goal_id']==gid and a['report_id'] in relevant]
        adopted=bool(domain_ids and relevant and not missing and all(a['consequence']['role']=='primary' for a in primary_apps))
        method_gaps=[x for x in binding_gaps if not x.startswith('scientific_qualification_')]
        if any(a['source']['state'] in ('unread','unavailable') for a in primary_apps):method_gaps.append('appraisal_unread_or_unavailable')
        goal_details.append(dict(goal_id=gid,selected_study_ids=selected_studies,report_ids=sorted(relevant),domain_ids=domain_ids,
            missing_appraisals=missing,binding_gaps=sorted(set(binding_gaps)),method_gaps=sorted(set(method_gaps)),qualification=qualification,
            appraisal_primary_adopted=adopted,source_inference_qualified=bool(qualification and qualification['supported'] and adopted and not binding_gaps and goal_receipt['inference_fulfilled'])))
    accounting=dict(complete=bool(receipt['workflow_complete'] and receipt['coverage']['complete']),run_receipt=receipt,
        basis='declared bounded run accounting; arbitrary query artifact is not native exhaustion')
    claims=[]; seen_claims=set()
    for claim in data['requested_claims']:
        _shape(claim,('goal_id','kind'));key=(claim['goal_id'],claim['kind']);_require(key not in seen_claims,'duplicate claim');seen_claims.add(key)
        _require(key[0] in goals,'unknown claim goal');_choice(key[1],('bounded_accounting_complete','systematic_methods_supported','primary_inference_supported'),'claim kind')
        detail=next(g for g in goal_details if g['goal_id']==key[0]);why=[]
        if key[1]=='bounded_accounting_complete':supported=accounting['complete'];why=[] if supported else ['bounded_accounting_incomplete']
        elif key[1]=='primary_inference_supported':
            supported=detail['source_inference_qualified'];why=[] if supported else detail['binding_gaps']+(['appraisal_primary_adoption_missing'] if not detail['appraisal_primary_adopted'] else [])+(['run_inference_unfulfilled'] if not next(g for g in receipt['goals'] if g['id']==key[0])['inference_fulfilled'] else [])
            if protocol['review_type']=='systematic_review':
                why+=list(gaps)+detail['method_gaps'];supported=bool(supported and not why)
        else:
            why=list(gaps)+detail['method_gaps']
            if protocol['review_type']!='systematic_review':why.append('review_type_not_systematic_review')
            supported=not why
        claims.append(dict(claim,supported=bool(supported),gaps=sorted(set(why))))
    return dict(schema_version='review-methods-report/1',actor=data['actor'],question=protocol['question'],review_type=protocol['review_type'],
        accounting=accounting,search_coverage=queries,screening=screening,identity=identity_report,
        scope_assessment=scope,appraisals=appraisal_rows,goals=goal_details,claims=claims,method_gaps=sorted(set(gaps)),limits=LIMITS)


def _readable(report):
    lines=['# Review methods assurance','', 'Question: '+report['question'], 'Review type: '+report['review_type'],
        'Declared bounded accounting complete: '+str(report['accounting']['complete']),
        'Scope/appraisals/identity are attributed interpretations; source quotes are pinned declarations.','']
    for c in report['claims']:lines.append(c['goal_id']+' / '+c['kind']+': '+('supported within stated limits' if c['supported'] else 'unsupported: '+', '.join(c['gaps'])))
    lines+=['','Method gaps: '+(', '.join(report['method_gaps']) or 'none in the declared checks'),'', 'Limits:']+['- '+x for x in LIMITS]
    return ('\n'.join(lines)+'\n').encode()


def assess(evaluated_run_directory, decisions_path, new_out):
    """Close one evaluated existing run and explicit caller/Agent decisions."""
    run=_safe(evaluated_run_directory);_inventory(run);rc.validate(run)
    path=_safe(decisions_path);data=_read(path);_declarations(data);base=path.parent
    _require(rc._hash((run/'manifest.json').read_bytes())==data['run_manifest_sha256'],'run manifest pin mismatch')
    with io.publish(new_out) as stage:
        copied_bytes=0
        def copy_tree(source,destination):
            nonlocal copied_bytes
            inventory=_inventory(source)
            size=sum((source/name).stat().st_size for name in inventory['files'])
            copied_bytes+=size
            _require(copied_bytes<=MAX_TOTAL,'total copying byte limit')
            shutil.copytree(source,destination)
        copy_tree(run,stage/'run')
        if data['screening'] is not None:
            ref=data['screening'];directory=_path(base,ref['directory']);_inventory(directory)
            _search('screening_decisions').validate(directory,ref['receipt_sha256'])
            copy_tree(directory,stage/'screening');ref['directory']='screening'
        if data['identity_input'] is not None:
            original=_pin(data['identity_input'],base)
            with tempfile.TemporaryDirectory(prefix='review-methods-identity-') as temp:
                interim=Path(temp).resolve()/'identity';_search('search_audit').identity(original,interim)
                _search('search_audit').identity(interim/'input.json',stage/'identity')
            data['identity_input']=dict(path='identity/input.json',sha256=rc._hash((stage/'identity/input.json').read_bytes()))
        for index,q in enumerate(data['qualifications']):
            original=_pin(q['manifest'],base);_inventory(original.parent)
            from . import scientific_readiness
            scientific_readiness.validate(original)
            name='qualifications/'+str(index);copy_tree(original.parent,stage/name);q['manifest']['path']=name+'/manifest.json'
        def copy_evidence(rows):
            nonlocal copied_bytes
            for ev in rows:
                original=_pin({k:ev[k] for k in ('path','sha256')},base)
                name='sources/'+ev['sha256']+'.bin';(stage/'sources').mkdir(exist_ok=True)
                if not (stage/name).exists():
                    copied_bytes+=original.stat().st_size;_require(copied_bytes<=MAX_TOTAL,'total copying byte limit')
                    shutil.copyfile(original,stage/name)
                ev['path']=name
        for b in data['query_bindings']:
            if b['coverage_declaration'] is not None:copy_evidence(b['coverage_declaration']['evidence'])
        for a in data['appraisals']:copy_evidence(a['source']['evidence'])
        (stage/'decisions.json').write_bytes(rc._bytes(data))
        report=_report(stage,data,True)
        (stage/'report.json').write_bytes(rc._bytes(report));(stage/'methods.md').write_bytes(_readable(report))
        (stage/'manifest.json').write_bytes(rc._bytes(dict(schema_version=PACKAGE,**_inventory(stage, omit_own_manifest=True))))
        validate(stage/'manifest.json')
    return Path(new_out)/'manifest.json'


def validate(manifest, expected_sha256=None):
    """Check exact inventory and replay with current trusted code after relocation."""
    manifest=_safe(manifest);_require(manifest.name=='manifest.json','expected manifest.json')
    if expected_sha256 is not None:_require(rc._hash(manifest.read_bytes())==_sha(expected_sha256),'external manifest SHA256 mismatch')
    value=_read(manifest);base=manifest.parent
    _require(value==dict(schema_version=PACKAGE,**_inventory(base, omit_own_manifest=True)),'methods hash/inventory mismatch')
    data=_read(base/'decisions.json');_declarations(data)
    expected={'manifest.json','run','decisions.json','report.json','methods.md'}
    if data['screening'] is not None:expected.add('screening')
    if data['identity_input'] is not None:expected.add('identity')
    if data['qualifications']:
        expected.add('qualifications')
        container=base/'qualifications'
        _require({p.name for p in container.iterdir()}=={str(i) for i in range(len(data['qualifications']))}
            and all(p.is_dir() for p in container.iterdir()), 'unreferenced qualification container inventory')
    literals=[ev for a in data['appraisals'] for ev in a['source']['evidence']]+[ev for b in data['query_bindings'] if b['coverage_declaration'] for ev in b['coverage_declaration']['evidence']]
    names={ev['path'] for ev in literals}
    if names:
        expected.add('sources')
        container=base/'sources'
        _require({p.relative_to(base).as_posix() for p in container.iterdir()}==names
            and all(p.is_file() for p in container.iterdir()), 'unreferenced source container inventory')
    _require({p.name for p in base.iterdir()}==expected,'unreferenced package root inventory')
    _require({n for n in value['files'] if n.startswith('sources/')}==names,'unreferenced source inventory')
    report=_report(base,data,True)
    _require((base/'report.json').read_bytes()==rc._bytes(report),'methods report replay mismatch')
    _require((base/'methods.md').read_bytes()==_readable(report),'methods text replay mismatch')
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='command',required=True)
    assess_p=commands.add_parser('assess');assess_p.add_argument('run');assess_p.add_argument('decisions');assess_p.add_argument('--out',required=True)
    validate_p=commands.add_parser('validate');validate_p.add_argument('manifest');validate_p.add_argument('--expected-sha256')
    args=parser.parse_args(argv)
    try:
        if args.command=='assess':print(assess(args.run,args.decisions,args.out))
        else:print(rc._bytes(validate(args.manifest,args.expected_sha256)).decode(),end='')
    except (ValueError,OSError,KeyError,TypeError,RecursionError) as exc:parser.exit(1,'Review methods failed: '+str(exc)+'\n')


if __name__=='__main__':main()
