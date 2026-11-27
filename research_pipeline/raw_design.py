"""Explicit native stratum/design routing around unchanged raw and v2 engines.

Mechanical bindings do not certify source interpretation. No group, block link,
scientific adoption, or correlation is inferred. Keep the complete original raw
package and original experiment identity for every selected output package.
"""
import argparse
import copy
import math
import sys
from pathlib import Path
import shutil

from . import raw_units as raw
from . import scientific_readiness as readiness

SPEC_VERSION = 'raw-unit-analysis-spec@2'
VERSION = 'raw-unit-analysis@2'
QUALIFIED = 'raw-design-qualified@1'
RESULT = 'raw-design-result@1'
BASE_FIELDS = {'schema_version','outcome_id','measure','kind','question','control_group_id','treatment_group_ids','rationale'}


def _selection(recipe, derived, spec):
    raw._obj(spec, BASE_FIELDS | {'selection','sampling_design'}, 'analysis spec v2')
    raw.io.require(spec['schema_version'] == SPEC_VERSION, 'Unsupported raw design analysis spec')
    groups = {g['group_id']: g for g in recipe['groups']}
    control, treatments = spec['control_group_id'], spec['treatment_group_ids']
    raw._list(treatments, 'selected treatments', 1, raw.MAX_GROUPS)
    selected = [control] + treatments
    raw.io.require(all(type(g) is str and g in groups for g in selected) and len(set(selected)) == len(selected),
                   'Selected groups require one canonical control and distinct registered treatments')
    selection = spec['selection']
    raw._obj(selection, {'stratum','experimental_contrasts','unselected'}, 'selection')
    columns = {b['cell_index']: (i, b) for i, b in enumerate(recipe['table']['group_columns'])}
    used = set()
    raw._list(selection['stratum'], 'explicit stratum', 0, 16)
    raw._list(selection['experimental_contrasts'], 'experimental contrasts', 0, 16)
    for is_stratum, bindings in ((True, selection['stratum']), (False, selection['experimental_contrasts'])):
        for binding in bindings:
            raw._obj(binding, {'cell_index','header','value' if is_stratum else 'interpretation'}, 'selection column')
            col = binding['cell_index']; raw._count(col, 'selection cell_index')
            raw.io.require(col in columns and col not in used, 'Selection must bind distinct actual native group columns')
            index, physical = columns[col]; used.add(col)
            raw.io.require(binding['header'] == physical['header'], 'Selection physical group header mismatch')
            if is_stratum:
                raw.io.text(binding['value'], 'stratum value')
                raw.io.require(all(groups[g]['group_values'][index] == binding['value'] for g in selected),
                               'Control/treatment background differs from explicit source stratum')
            else: raw.io.text(binding['interpretation'], 'experimental contrast interpretation')
    raw.io.require(used == set(columns), 'Every native group factor must be bound as stratum or explicit experimental contrast')
    raw._list(selection['unselected'], 'unselected group dispositions', 0, raw.MAX_GROUPS)
    dispositions = {}
    for item in selection['unselected']:
        raw._obj(item, {'group_id','reason'}, 'unselected disposition')
        gid = item['group_id']; raw.io.text(item['reason'], 'unselected reason')
        raw.io.require(type(gid) is str and gid in groups and gid not in dispositions, 'Unknown/duplicate unselected group')
        dispositions[gid] = item['reason']
    raw.io.require(set(dispositions) == set(groups)-set(selected), 'Unselected dispositions must exactly cover all original unselected groups')
    ledger = dict(schema_version='raw-source-selection-design@1', original_experiment=copy.deepcopy(recipe['experiment']),
                  selection=copy.deepcopy(selection), groups=[])
    for gid, group in groups.items():
        ledger['groups'].append(dict(group_id=gid, group_values=copy.deepcopy(group['group_values']),
            member_ids=[m['unit_id'] for m in derived['members'] if m['group_id']==gid],
            disposition='control' if gid==control else 'treatment' if gid in treatments else 'unselected',
            reason=spec['rationale'] if gid in selected else dispositions[gid]))
    return selected, ledger


def _physical_evidence(recipe, readings, base, design):
    raw._list(design['evidence'], 'physical design evidence', 1, 1000)
    sources = raw._sources(recipe)
    for ev in design['evidence']:
        sid=ev['source_id']
        raw.io.require(sid in sources, 'Unknown design evidence source')
        if sid not in readings:
            readings[sid]=raw._read(sources[sid], base, recipe['table'] if recipe['schema_version']==raw.tabular.VERSION and sid==recipe['table']['source_id'] else None)
        raw.io.require(raw._evidence(ev,sources,readings), 'Design interpretation requires replayable physical methods evidence')
    ev=design['evidence'][0]
    return dict(source_id=ev['source_id'],locator=raw.io.canonical(ev['locator']),quote=ev['quote'])


def _blocks(recipe, derived, readings, selected, binding, oid, evidence):
    raw._obj(binding, {'cell_index','header','members'}, 'native block binding')
    col=binding['cell_index'];raw._count(col,'block cell_index');raw.io.text(binding['header'],'block header')
    t=recipe['table'];reading=readings[t['source_id']]
    table=(raw.tabular.normalize(t,reading) if recipe['schema_version']==raw.tabular.VERSION else
           next(x for x in reading['tables'] if x['table_id']==t['table_id'] and x['body_child_index']==t['body_child_index']))
    raw.io.require(col<=table['declared_grid_columns'] and table['rows'][0]['cells'][col-1]['text']==binding['header'], 'Native block physical header mismatch')
    raw.io.require(col not in {b['cell_index'] for b in t['components']+t['group_columns']}, 'Block binding must be a distinct native column')
    members={m['unit_id']:m for m in derived['members'] if m['group_id'] in selected}
    raw._list(binding['members'],'block member bindings',2,raw.MAX_MEMBERS)
    bound={};blocks={};audit=[]
    for item in binding['members']:
        raw._obj(item, {'unit_id','value'}, 'block member binding')
        uid=item['unit_id'];raw.io.text(item['value'],'native block value')
        raw.io.require(type(uid) is str and uid in members and uid not in bound,'Unknown/duplicate selected block member')
        m=members[uid];ri=m['row_index'];cell=table['rows'][ri-1]['cells'][col-1];token=cell['text']
        if recipe['schema_version']==raw.tabular.VERSION and t['format']=='xlsx':
            native=next(c for sheet in reading['sheets'] if sheet['sheet_id']==t['sheet_id'] for row in sheet['rows'] if row['row']==ri for c in row['cells'] if c['column']==col)
            if native['storage_type']=='n':raw.old._numeric(native);token=native['raw_numeric']
            else:raw.io.require(native['storage_type'] in ('s','str','inlineStr'),'Block code must be stored native text or safe numeric')
        raw.io.require(token==item['value'], 'Native block cell value differs from explicit binding; row-order zipping is unsupported')
        bound[uid]=token;block=blocks.setdefault(token,{})
        raw.io.require(m['group_id'] not in block,'Duplicate native block arm/member')
        block[m['group_id']]=m
        audit.append(dict(unit_id=uid,identity_kind='analyst_locator_not_author_unit_id',group_id=m['group_id'],native_block_value=token,
                          physical_locator=copy.deepcopy(cell['locator']),outcome_value=m['outcome_values'][oid]))
    raw.io.require(set(bound)==set(members),'Native block binding must cover every selected original biological member once')
    raw.io.require(len(blocks)>=2 and all(set(b)==set(selected) for b in blocks.values()), 'Incomplete native biological blocks; no reconstruction')
    # Deterministic source-row order, independent of analyst binding-list order.
    ordered=sorted(blocks.items(),key=lambda item:min(m['row_index'] for m in item[1].values()))
    result=[];native_codes=[]
    for i,(token,block) in enumerate(ordered,1):
        bid='block'+str(i)
        result.append(dict(id=bid,values={a:raw._float(block[a]['outcome_values'][oid]) for a in selected},evidence=copy.deepcopy(evidence)))
        native_codes.append(dict(block_id=bid,native_block_value=token,member_ids={a:block[a]['unit_id'] for a in selected}))
    for a in selected:
        summary=next(s for s in derived['summaries'] if s['group_id']==a and s['outcome_id']==oid)
        raw.io.require(summary['analysis_adopted_n']==len(result), 'Source biological n must equal complete native block count')
    return result,dict(native_codes=native_codes,members=sorted(audit,key=lambda x:members[x['unit_id']]['row_index']))


def derive(recipe, derived, readings, spec, base):
    selected, ledger = _selection(recipe,derived,spec)
    design=spec['sampling_design'];raw.io.require(type(design) is dict, 'Invalid explicit sampling design')
    method=design.get('type')
    raw.io.require(method in ('independent_groups','matched_blocks','assumed_block_correlation'),
                   'descriptive design gap: unknown/unsupported sampling route; no independent variance fallback')
    common={'type','rationale','evidence','interpretation'}
    raw._obj(design, common|({'block_binding'} if method=='matched_blocks' else {'rho_grid'} if method=='assumed_block_correlation' else set()), 'sampling design')
    for key in ('rationale','interpretation'):raw.io.text(design[key], 'design '+key)
    ev=_physical_evidence(recipe,readings,base,design)
    # This temporary analysis projection never changes raw originals or raw summaries.
    projection=copy.deepcopy(recipe);projection['groups']=[g for g in projection['groups'] if g['group_id'] in selected]
    old_spec={k:copy.deepcopy(spec[k]) for k in BASE_FIELDS};old_spec['schema_version']=raw.SPEC_VERSION
    data=raw._analysis_input(projection,derived,old_spec)
    ledger['sampling_design']=copy.deepcopy(design)
    ledger['mechanical_binding_limit']='Physical binding and quotations do not prove scientific interpretation or biological independence.'
    for c in data['comparisons']:
        c['transformations'].append('Explicit native stratum and experimental contrast selection; all original raw groups/members retained in outer ledger')
    if method=='independent_groups':return data,ledger
    for c in data['comparisons']:c['design']='blocked_groups'
    experiment=recipe['experiment']
    d=dict(type=method,study_id=experiment['study_id'],time=experiment['time'],depth=experiment['depth'],arm_ids=selected,
           rationale=raw._csv_text(design['rationale']),evidence=ev)
    if method=='matched_blocks':
        blocks,audit=_blocks(recipe,derived,readings,selected,design['block_binding'],spec['outcome_id'],ev)
        outcome=next(o for o in recipe['outcomes'] if o['outcome_id']==spec['outcome_id'])
        d.update(unit=raw._csv_text(outcome['unit']),blocks=blocks);ledger['native_blocks']=audit
        data['scenarios'][0]['sampling_designs']=[d]
    else:
        raw.io.require(spec['kind']=='sensitivity','Assumed block correlation is sensitivity only; no primary scenario')
        grid=design['rho_grid'];raw._list(grid,'explicit rho grid',1,1000)
        raw.io.require(all(type(r) in (int,float) and -1/(len(selected)-1)<r<1 for r in grid) and len(set(grid))==len(grid),
                       'rho grid requires unique finite numbers within strict complete-arm bounds')
        scenario=data['scenarios'][0];data['scenarios']=[]
        for i,rho in enumerate(grid,1):
            s=copy.deepcopy(scenario);s['id']='rho'+str(i);s['sampling_designs']=[dict(d,rho=rho)];data['scenarios'].append(s)
    return data,ledger


def prepare(summary, spec, out):
    summary=raw.old._path(summary);raw.validate_summary(summary);spec=raw.old._path(spec)
    spec_bytes=raw.old._bytes(spec,raw.old.JSON_LIMIT);spec_data=raw.old._json_bytes(spec_bytes)
    recipe=raw._load(summary.parent/'recipe.json');readings,derived=raw._derive(recipe,summary.parent)
    data,ledger=derive(recipe,derived,readings,spec_data,summary.parent)
    engine=raw._engine();engine.derive(data);raw.old._safe_out(out,[summary.parent])
    with raw.io.publish(out) as stage:
        shutil.copytree(summary.parent,stage/'raw');(stage/'analysis-spec.json').write_bytes(spec_bytes)
        (stage/'input.json').write_bytes(raw._json(data));(stage/'selection-design.json').write_bytes(raw._json(ledger))
        engine.prepare(stage/'input.json',stage/'prepared')
        files,_=raw._tree(stage)
        (stage/'manifest.json').write_bytes(raw._json(dict(schema_version=VERSION,files=files,human_reviewed=False)))
        validate(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def _inventory(path,version,roots):
    path=raw.old._path(path);raw.io.require(path.name=='manifest.json','Expected manifest.json')
    base=path.parent;m=raw._load(path);raw._obj(m,{'schema_version','files','human_reviewed'},'raw design manifest')
    actual,dirs=raw._tree(base);actual.pop('manifest.json')
    raw.io.require(m==dict(schema_version=version,files=actual,human_reviewed=False),'Raw design exact inventory/pin mismatch')
    expected_dirs=set()
    for name in actual:
        parent=Path(name).parent
        while str(parent)!='.':expected_dirs.add(parent.as_posix());parent=parent.parent
    raw.io.require(dirs==expected_dirs and {p.name for p in base.iterdir()}==roots,'Unexpected raw design closure')
    return base


def validate(path):
    base=_inventory(path,VERSION,{'manifest.json','raw','prepared','analysis-spec.json','input.json','selection-design.json'})
    raw.validate_summary(base/'raw/summary.json');recipe=raw._load(base/'raw/recipe.json');readings,derived=raw._derive(recipe,base/'raw')
    data,ledger=derive(recipe,derived,readings,raw._load(base/'analysis-spec.json'),base/'raw')
    raw.io.require((base/'input.json').read_bytes()==raw._json(data) and (base/'prepared/input.json').read_bytes()==raw._json(data), 'Analysis input differs from original full raw source replay')
    raw.io.require((base/'selection-design.json').read_bytes()==raw._json(ledger),'Selection/design ledger differs from source replay')
    raw._engine().validate_prepared(base/'prepared')
    return dict(validated=True,schema_version=VERSION,analysis_ready=True,scientific_qualification_required=True,human_reviewed=False)


def qualify(bridge, decisions, out):
    """Bind complete raw bridge to A using caller-supplied attributed decisions."""
    bridge=raw.old._path(bridge);validate(bridge);raw.old._safe_out(out,[bridge.parent])
    with raw.io.publish(out) as stage:
        shutil.copytree(bridge.parent,stage/'bridge')
        readiness.assess(stage/'bridge/prepared',decisions,stage/'qualification')
        files,_=raw._tree(stage)
        (stage/'manifest.json').write_bytes(raw._json(dict(schema_version=QUALIFIED,files=files,human_reviewed=False)))
        validate_qualified(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def validate_qualified(manifest):
    base=_inventory(manifest,QUALIFIED,{'manifest.json','bridge','qualification'})
    validate(base/'bridge/manifest.json');report=readiness.validate(base/'qualification/manifest.json')
    original,_=raw._tree(base/'bridge/prepared');qualified,_=raw._tree(base/'qualification/prepared')
    raw.io.require(original==qualified,'Qualification prepared input differs from source-bound bridge')
    return report


def _result_binding(base):
    prepared=base/'workflow/qualification/prepared'
    return dict(input=raw.io.pin(base,'workflow/qualification/prepared/input.json'),
                covariance=raw.io.pin(base,'workflow/qualification/prepared/covariance.csv'),
                qualification=raw.io.pin(base,'workflow/qualification/report.json'),
                results=raw.io.pin(base,'models/results.json'),
                limitation='Result identities and pinned outputs checked; R model fitting is not recomputed by validation.')


def _same_serialized_numbers(left,right):
    """Allow only relative JSON numeric serialization loss from unchanged jsonlite."""
    if type(left) in (int,float) and type(right) in (int,float):
        return math.isclose(left,right,rel_tol=1e-13,abs_tol=0)
    if type(left) is dict and type(right) is dict:
        return left.keys()==right.keys() and all(_same_serialized_numbers(left[k],right[k]) for k in left)
    if type(left) is list and type(right) is list:
        return len(left)==len(right) and all(_same_serialized_numbers(x,y) for x,y in zip(left,right))
    return type(left) is type(right) and left==right


def validate_result(manifest):
    base=_inventory(manifest,RESULT,{'manifest.json','workflow','models','execution.json'})
    report=validate_qualified(base/'workflow/manifest.json')
    raw.io.require(all(r['run_allowed'] for r in report['requests']), 'Result qualification does not permit execution')
    raw.io.require((base/'execution.json').read_bytes()==raw._json(_result_binding(base)), 'Result input/output binding mismatch')
    # Reuse existing result identity checker; do not introduce a second model engine.
    readiness.rc._analyse(dict(analyses=[dict(id='raw_design',path='workflow/qualification/prepared',
        results=dict(path='models/results.json',sha256=raw.old._digest((base/'models/results.json').read_bytes())))]),base)
    result=raw._load(base/'models/results.json');audit=base/'workflow/qualification/prepared/design-audit.json'
    if audit.exists():
        raw.io.require(_same_serialized_numbers(result.get('sampling_design_audit'),raw._load(audit)), 'Result design covariance audit differs from prepared full V')
    return dict(validated=True,schema_version=RESULT,model_recomputed=False,human_reviewed=False)


def run(manifest,out,*,library,rscript):
    """Close full raw/A chain and actual R artifacts in one portable result."""
    manifest=raw.old._path(manifest);report=validate_qualified(manifest)
    raw.io.require(report['requests'] and all(r['run_allowed'] for r in report['requests']), 'Requested qualification does not permit R execution')
    raw.old._safe_out(out,[manifest.parent])
    with raw.io.publish(out) as stage:
        shutil.copytree(manifest.parent,stage/'workflow')
        readiness.run(stage/'workflow/qualification/manifest.json',stage/'models',library=library,rscript=rscript)
        (stage/'execution.json').write_bytes(raw._json(_result_binding(stage)))
        files,_=raw._tree(stage)
        (stage/'manifest.json').write_bytes(raw._json(dict(schema_version=RESULT,files=files,human_reviewed=False)))
        validate_result(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='command',required=True)
    q=commands.add_parser('qualify');q.add_argument('bridge');q.add_argument('decisions');q.add_argument('--out',required=True)
    v=commands.add_parser('validate');v.add_argument('manifest')
    r=commands.add_parser('run');r.add_argument('manifest');r.add_argument('--out',required=True);r.add_argument('--library',required=True);r.add_argument('--rscript',required=True)
    args=parser.parse_args(argv)
    try:
        if args.command=='qualify':print(qualify(args.bridge,args.decisions,args.out))
        elif args.command=='run':print(run(args.manifest,args.out,library=args.library,rscript=args.rscript))
        else:
            version=raw._load(args.manifest).get('schema_version')
            action={VERSION:validate,QUALIFIED:validate_qualified,RESULT:validate_result}.get(version)
            raw.io.require(action is not None,'Unsupported raw-design package version');print(raw.io.canonical(action(args.manifest)))
        return 0
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print(str(exc),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
