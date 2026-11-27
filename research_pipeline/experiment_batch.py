"""Bounded report/experiment registry and source-replayed v2 batch bridge.

Identity and independence are attributed analyst interpretations supported by
physical evidence, never conclusions discovered from names, DOIs or SHA pins.
See experiment-batch-workflow.md for the exact schemas and remaining limits.
"""
import argparse
import copy
from pathlib import Path
import shutil

from . import raw_units as raw

io = raw.io
old = raw.old
REGISTRY_VERSION = 'experiment-registry@1'
SPEC_VERSION = 'experiment-batch-spec@1'
COMPAT_SPEC_VERSION = 'experiment-batch-spec@2'
COMPAT_VERSION = 'experiment-batch@2'
VERSION = 'experiment-batch@1'
MAX_REPORTS = 100
MAX_EXPERIMENTS = 100
ROOT_FILES = {'manifest.json', 'registry.original.json', 'registry.json',
              'analysis-spec.json', 'mapping.json', 'dispositions.json', 'input.json',
              'packages', 'prepared'}
INTERPRETATION = ('Report identity, biological independence and source applicability are '
                  'analyst interpretations; matching physical evidence establishes internal '
                  'source support, not scientific truth or authentication.')


def _unique(items, keys, label):
    raw._list(items, label, 1, MAX_REPORTS)
    result = {}
    for item in items:
        raw._obj(item, keys, label)
        identifier = raw._id(item['id'], label+' ID')
        io.require(identifier.casefold() not in {k.casefold() for k in result}, 'Duplicate '+label+' ID')
        result[identifier] = item
    return result


def _registry(registry):
    raw._obj(registry, {'schema_version', 'decision', 'reports', 'experiments', 'relations'}, 'registry')
    io.require(registry['schema_version'] == REGISTRY_VERSION, 'Unsupported registry version')
    decision = registry['decision']
    raw._obj(decision, {'actor_type', 'actor', 'date', 'version'}, 'registry decision attribution')
    io.require(decision['actor_type'] in ('AI', 'human'), 'Invalid registry actor type')
    for key in ('actor', 'date', 'version'):io.text(decision[key], 'registry '+key)
    reports = _unique(registry['reports'], {'id', 'summary', 'experiment_id', 'status', 'rationale', 'evidence'}, 'report')
    experiments = _unique(registry['experiments'], {'id', 'rationale', 'evidence'}, 'experiment')
    for report in reports.values():
        io.text(report['summary'], 'summary path')
        io.require(report['status'] in ('linked', 'pending', 'excluded'), 'Invalid report disposition')
        eid = report['experiment_id']
        io.require(eid is None or type(eid) is str and eid in experiments, 'Unknown canonical experiment')
        io.require(report['status'] != 'linked' or eid is not None, 'Linked report requires experiment identity')
    raw._list(registry['relations'], 'experiment relations', 0, MAX_EXPERIMENTS*(MAX_EXPERIMENTS-1)//2)
    pairs = {}
    for relation in registry['relations']:
        raw._obj(relation, {'experiment_ids', 'status', 'rationale', 'evidence'}, 'relation')
        ids = relation['experiment_ids']
        raw._list(ids, 'relation experiment IDs', 2, 2)
        io.require(all(type(e) is str and e in experiments for e in ids) and ids[0] != ids[1], 'Invalid relation experiment IDs')
        pair = tuple(sorted(ids))
        io.require(pair not in pairs and relation['status'] in ('independent', 'pending'), 'Duplicate or invalid independence relation')
        pairs[pair] = relation
    return reports, experiments, pairs


def _packages(registry, base):
    reports, _, _ = _registry(registry)
    packages = {}
    for rid, report in reports.items():
        path = Path(report['summary'])
        path = old._path(path if path.is_absolute() else base/path)
        raw.validate_summary(path)
        recipe = raw._load(path.parent/'recipe.json')
        readings, derived = raw._derive(recipe, path.parent)
        packages[rid] = dict(path=path, recipe=recipe, readings=readings, derived=derived)
    return packages


def _decision(record, packages):
    io.text(record['rationale'], 'interpretation rationale')
    raw._list(record['evidence'], 'interpretation source evidence', 1, MAX_REPORTS)
    referenced = set()
    for evidence in record['evidence']:
        raw._obj(evidence, {'report_id', 'source_id', 'locator', 'quote'}, 'registry evidence')
        rid = evidence['report_id']
        io.require(type(rid) is str and rid in packages, 'Unknown evidence report')
        package = packages[rid]
        sources = raw._sources(package['recipe'])
        sid = evidence['source_id']
        io.require(type(sid) is str and sid in sources, 'Unknown evidence source')
        readings = package['readings']
        if sid not in readings:
            readings[sid] = raw._read(sources[sid], package['path'].parent)
        checked = {k:copy.deepcopy(evidence[k]) for k in ('source_id', 'locator', 'quote')}
        io.require(raw._evidence(checked, sources, readings), 'Registry interpretation requires physical source evidence')
        referenced.add(rid)
    return referenced


def _row_identity(member):
    # Native row paths include the DOCX body/table path or XLSX sheet identity;
    # analyst table IDs, aliases and local unit IDs never define identity.
    return io.canonical(dict(sha256=member['source_sha256'], locator=member['physical_locator']))


def _arm_signature(package, group, outcome):
    derived = package['derived']
    summary = next(s for s in derived['summaries'] if s['group_id'] == group and s['outcome_id'] == outcome)
    members = [m for m in derived['members'] if m['group_id'] == group]
    observations = sorted((
        _row_identity(m),
        io.canonical(sorted(io.canonical(m['component_bindings'][c]) for c in outcome_components(package, outcome))),
        m['outcome_values'][outcome],
    ) for m in members)
    signature = dict(observations=observations, mean=summary['mean'], sd=summary['sample_sd'],
                     n=summary['analysis_adopted_n'])
    return io.canonical(signature), {_row_identity(m) for m in members}


def outcome_components(package, oid):
    return next(o['component_ids'] for o in package['recipe']['outcomes'] if o['outcome_id'] == oid)


def _compatibility(recipe, oid):
    outcome = next(o for o in recipe['outcomes'] if o['outcome_id'] == oid)
    components = {c['component_id']:c for c in recipe['table']['components']}
    return dict(outcome=outcome['label'], unit=outcome['unit'], normalization=outcome['normalization'],
                operation=outcome['operation'],
                components=[{k:components[c][k] for k in ('header', 'unit', 'normalization')} for c in outcome['component_ids']],
                time=recipe['experiment']['time'], depth=recipe['experiment']['depth'])


def _rewrite_sources(value, names, artifact):
    if isinstance(value, list):
        return [_rewrite_sources(x, names, artifact) for x in value]
    if not isinstance(value, dict):
        return value
    result = {k:_rewrite_sources(v, names, artifact) for k,v in value.items()}
    if 'source_id' in result:
        result['source_id'] = names[result['source_id']]
        if result.get('locator', '').startswith('{'):
            locator = old._json_bytes(result['locator'].encode())
            if locator.get('kind') == 'raw_unit_derivation':
                locator['derived_artifact'] = artifact+'/derived.json'
                result['locator'] = io.canonical(locator)
                result['quote'] = result['quote'].replace('../raw/', artifact+'/')
    return result


def _derive(registry, spec, packages):
    reports, experiments, relations = _registry(registry)
    for rid, report in reports.items():
        io.require(rid in _decision(report, packages), 'Report mapping needs its own source evidence')
    for eid, experiment in experiments.items():
        referenced = _decision(experiment, packages)
        io.require(any(reports[r]['experiment_id'] == eid for r in referenced), 'Experiment identity needs associated report evidence')
    for pair, relation in relations.items():
        referenced = _decision(relation, packages)
        io.require(set(pair) <= {reports[r]['experiment_id'] for r in referenced}, 'Independence requires source evidence for both experiments')
    io.require(type(spec) is dict, 'batch spec must be an object')
    compat_enabled = spec.get('schema_version') == COMPAT_SPEC_VERSION
    raw._obj(spec, {'schema_version', 'question', 'measure', 'kind', 'rationale', 'selections'} | ({'compatibility'} if compat_enabled else set()), 'batch spec')
    io.require(spec['schema_version'] in (SPEC_VERSION, COMPAT_SPEC_VERSION), 'Unsupported batch spec version')
    compatibility = None
    if compat_enabled:
        from . import analysis_compatibility
        compatibility = analysis_compatibility.assess(spec['compatibility'], packages, spec['question'])
    io.require(spec['measure'] in ('ROM', 'MD') and spec['kind'] in ('primary', 'sensitivity'), 'Invalid batch measure/kind')
    for key in ('question', 'rationale'):io.text(spec[key], key)
    raw._list(spec['selections'], 'report selections', 1, MAX_REPORTS)
    report_names = {r:'r%04d'%i for i,r in enumerate(sorted(reports),1)}
    experiment_names = {e:'e%04d'%i for i,e in enumerate(sorted(experiments),1)}
    mappings = dict(schema_version=VERSION, decision=copy.deepcopy(registry['decision']), interpretation=INTERPRETATION, reports=[])
    dispositions = dict(schema_version=VERSION, interpretation=INTERPRETATION, reports=[], groups=[], comparisons=[])
    if compatibility is not None:
        mappings['schema_version'] = dispositions['schema_version'] = COMPAT_VERSION
        mappings['compatibility'] = compatibility
        dispositions['compatibility'] = [dict(report_id=c['report_id'],outcome_id=c['outcome_id'],status=c['status'],reason=c['rationale']) for c in compatibility['candidates']]
    sources = []
    for rid, report in reports.items():
        package = packages[rid];recipe = package['recipe'];prefix = report_names[rid]
        names = {s['source_id']:prefix+'_s%04d'%i for i,s in enumerate(recipe['sources'],1)}
        package['source_names'] = names
        sources.extend(dict(id=names[s['source_id']], path='packages/'+prefix+'/'+s['path'], sha256=s['sha256']) for s in recipe['sources'])
        mappings['reports'].append(dict(report_id=rid, source_study_id=recipe['experiment']['study_id'],
            experiment_id=report['experiment_id'], batch_study_id=experiment_names.get(report['experiment_id']),
            package='packages/'+prefix+'/summary.json', sources=[dict(source_id=s['source_id'], batch_source_id=names[s['source_id']], sha256=s['sha256']) for s in recipe['sources']],
            source_experiment=copy.deepcopy(recipe['experiment']), outcomes=copy.deepcopy(recipe['outcomes']), members=copy.deepcopy(package['derived']['members']), groups=[]))
    selected_reports = set(); selected_experiments = set(); common = None
    experiment_scopes = {}
    comparisons = []; canonical_arms = {}; canonical_comparisons = {}; physical_owners = {}; arm_names = {}; comparison_names = {}; contrast_owners = {}
    for selection in spec['selections']:
        raw._obj(selection, {'report_id', 'outcome_id', 'control_group_id', 'control_arm_id', 'treatments'}, 'report selection')
        rid = selection['report_id']
        io.require(type(rid) is str and rid in reports and rid not in selected_reports, 'Unknown/duplicate selected report')
        report = reports[rid];eid = report['experiment_id']
        io.require(report['status'] == 'linked' and eid is not None, 'Pending/excluded identity cannot enter analysis')
        selected_reports.add(rid);selected_experiments.add(eid)
        package = packages[rid];recipe = package['recipe'];groups = {g['group_id'] for g in recipe['groups']}
        oid = selection['outcome_id'];control = selection['control_group_id']
        io.require(type(oid) is str and oid in {o['outcome_id'] for o in recipe['outcomes']} and type(control) is str and control in groups, 'Unknown selected outcome/control')
        context = _compatibility(recipe, oid)
        if compatibility is None:
            if common is None:common = context
            io.require(context == common, 'Strict native outcome/unit/normalization/context compatibility required')
        else:
            scope = (recipe['experiment']['time'], recipe['experiment']['depth'])
            io.require(eid not in experiment_scopes or experiment_scopes[eid] == scope,
                       'Same experiment cannot vary native time/depth scope, even for duplicate reports')
            experiment_scopes[eid] = scope
            candidate = next((c for c in compatibility['candidates'] if c['report_id']==rid and c['outcome_id']==oid), None)
            io.require(candidate is not None and candidate['status']=='compatible', 'Selected outcome requires compatible question-scoped compatibility decision')
        raw._list(selection['treatments'], 'explicit treatment selections', 1, raw.MAX_GROUPS)
        assignments = {control:raw._id(selection['control_arm_id'], 'canonical control arm')};chosen = set();local_ids=set()
        for treatment in selection['treatments']:
            raw._obj(treatment, {'group_id', 'arm_id', 'comparison_id'}, 'selected treatment')
            group = treatment['group_id'];aid = raw._id(treatment['arm_id'], 'canonical treatment arm');cid = raw._id(treatment['comparison_id'], 'canonical comparison')
            io.require(type(group) is str and group in groups and group != control and group not in chosen and aid not in assignments.values() and cid not in local_ids, 'Duplicate/unknown treatment, arm or comparison')
            chosen.add(group);local_ids.add(cid);assignments[group] = aid
        # Reuse unchanged Decimal summaries and existing v2 arm/evidence adapter;
        # its full-table selection is filtered only after explicit batch selection.
        rawspec = dict(schema_version=raw.SPEC_VERSION, outcome_id=oid, measure=spec['measure'],kind=spec['kind'],question=spec['question'],control_group_id=control,treatment_group_ids=sorted(groups-{control}),rationale=spec['rationale'])
        data = raw._analysis_input(recipe, package['derived'], rawspec)
        if compatibility is not None:
            data = analysis_compatibility.project(data, candidate, compatibility['target'])
        projected_arms = {}
        if compatibility is not None:
            # Native physical equality alone is insufficient after a projection:
            # contradictory unit declarations can turn the same native values
            # into different analysis statistics. Check before deduplication.
            for comparison in data['comparisons']:
                for role in ('treatment', 'control'):
                    arm = comparison[role]
                    projected_arms[arm['cohort']['id']] = dict(mean=arm['mean']['value'],
                        sd=arm['error']['value'], n=arm['n']['biological_n'], unit=arm['unit'])
        data = _rewrite_sources(data, package['source_names'], '../packages/'+report_names[rid])
        mapping = next(m for m in mappings['reports'] if m['report_id'] == rid)
        for gid, aid in assignments.items():
            key = (eid, aid);signature, physical = _arm_signature(package, gid, oid)
            if compatibility is not None:
                signature = io.canonical(dict(native=signature, projected=projected_arms[gid]))
            io.require(key not in canonical_arms or canonical_arms[key] == signature, 'Conflicting canonical arm statistics or membership; unclear cross-report overlap')
            for member in physical:
                io.require(member not in physical_owners or physical_owners[member] == key, 'Physical member overlap assigned to distinct arms/experiments')
                physical_owners[member] = key
            canonical_arms[key] = signature
            if key not in arm_names:arm_names[key] = experiment_names[eid]+'_a%04d'%(1+sum(e==eid for e,a in arm_names))
            mapping['groups'].append(dict(group_id=gid, canonical_arm_id=aid, batch_cohort_id=arm_names[key], outcome_id=oid))
        for treatment in selection['treatments']:
            gid=treatment['group_id'];cid=treatment['comparison_id'];key=(eid,cid)
            signature = (assignments[control], assignments[gid], canonical_arms[eid,assignments[control]], canonical_arms[eid,assignments[gid]])
            io.require(key not in canonical_comparisons or canonical_comparisons[key] == signature, 'Conflicting canonical comparison statistics/membership')
            owner = contrast_owners.get((eid,signature))
            duplicate = owner is not None
            if key not in comparison_names:
                comparison_names[key] = comparison_names[owner] if duplicate else experiment_names[eid]+'_c%04d'%(1+sum(e==eid for e,c in comparison_names))
            dispositions['comparisons'].append(dict(report_id=rid, experiment_id=eid, group_id=gid, canonical_comparison_id=cid,batch_comparison_id=comparison_names[key],status='duplicate' if duplicate else 'selected',reason='Exact canonical arms, native physical observations and statistics already represented' if duplicate else spec['rationale']))
            if not duplicate:
                c=next(c for c in data['comparisons'] if c['id']==gid)
                c.update(id=comparison_names[key],study_id=experiment_names[eid])
                for role, group in [('treatment',gid),('control',control)]:
                    c[role]['cohort']['id']=arm_names[eid,assignments[group]]
                    # Keep one complete arm object for every reuse of a control.
                    c[role]['cohort']['statement']='Canonical experiment arm '+assignments[group]+'; physical/local identities retained in mapping.json'
                comparisons.append(c)
            canonical_comparisons[key] = signature
            contrast_owners.setdefault((eid,signature),key)
    selected = sorted(selected_experiments)
    for i,eid in enumerate(selected):
        for other in selected[i+1:]:
            pair = tuple(sorted((eid,other)))
            io.require(pair in relations and relations[pair]['status']=='independent', 'Missing or pending source-supported experiment independence')
    for rid,report in reports.items():
        dispositions['reports'].append(dict(report_id=rid,experiment_id=report['experiment_id'],status='selected' if rid in selected_reports else report['status'] if report['status']!='linked' else 'not_selected',reason=report['rationale']))
        used = next((s for s in spec['selections'] if s['report_id']==rid),None)
        selected_groups = ({used['control_group_id']}|{t['group_id'] for t in used['treatments']}) if used else set()
        for group in packages[rid]['recipe']['groups']:
            dispositions['groups'].append(dict(report_id=rid,group_id=group['group_id'],status='selected' if group['group_id'] in selected_groups else 'not_selected',reason=spec['rationale'] if group['group_id'] in selected_groups else 'No explicit batch selection; source records retained'))
    first = comparisons[0]
    # Exact duplicated controls arriving through distinct reports retain the first
    # complete source evidence, rather than falsely creating different cohorts.
    controls = {}
    for comparison in comparisons:
        cohort = comparison['control']['cohort']['id']
        controls.setdefault(cohort,comparison['control'])
        comparison['control'] = copy.deepcopy(controls[cohort])
    data = dict(schema_version=2,question=dict(text=spec['question'],outcome=first['outcome'],unit=first['unit'],measure=spec['measure']),sources=sources,comparisons=comparisons,
        scenarios=[dict(id='batch',kind=spec['kind'],comparison_ids=[c['id'] for c in comparisons],rationale=raw._csv_text(spec['rationale']),dependence=dict(type='shared_control',rationale='Explicit canonical independent experiments; one canonical complete control and disjoint treatment rosters per experiment. '+spec['rationale'],evidence=first['adoption']['evidence']))])
    if compatibility is None:mappings['strict_native_compatibility'] = common
    count = len(selected_experiments)
    dispositions.update(independent_experiment_count=count, analysis_status='descriptive_single_experiment' if count==1 else 'eligible_few_experiments' if count<3 else 'eligible',caveat='Few independent experiments; model eligibility does not establish reliable heterogeneity or generalization.' if count<3 else 'Identity and scientific applicability remain source-evidenced analyst interpretations.')
    raw._engine().derive(data)
    return data, mappings, dispositions


def _rebase(registry):
    result=copy.deepcopy(registry)
    for i, rid in enumerate(sorted(r['id'] for r in result['reports']),1):
        next(r for r in result['reports'] if r['id']==rid)['summary']='packages/r%04d/summary.json'%i
    return result


def assemble(registry, spec, out):
    registry=old._path(registry);spec=old._path(spec)
    original_bytes=old._bytes(registry,old.JSON_LIMIT);original=old._json_bytes(original_bytes)
    spec_bytes=old._bytes(spec,old.JSON_LIMIT);spec_data=old._json_bytes(spec_bytes)
    packages=_packages(original,registry.parent);data,mapping,dispositions=_derive(original,spec_data,packages)
    old._safe_out(out,[p['path'].parent for p in packages.values()])
    rebased=_rebase(original)
    with io.publish(out) as stage:
        for rid,package in packages.items():
            target=next(r['summary'] for r in rebased['reports'] if r['id']==rid)
            shutil.copytree(package['path'].parent,(stage/target).parent)
        for name,content in [('registry.original.json',original_bytes),('registry.json',raw._json(rebased)),('analysis-spec.json',spec_bytes),('mapping.json',raw._json(mapping)),('dispositions.json',raw._json(dispositions)),('input.json',raw._json(data))]:
            (stage/name).write_bytes(content)
        raw._engine().prepare(stage/'input.json',stage/'prepared')
        files,_=raw._tree(stage)
        manifest=dict(schema_version=COMPAT_VERSION if spec_data['schema_version']==COMPAT_SPEC_VERSION else VERSION,files=files,human_reviewed=False)
        (stage/'manifest.json').write_bytes(raw._json(manifest))
        validate(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def validate(path):
    path=old._path(path);io.require(path.name=='manifest.json','Expected manifest.json')
    base=path.parent;manifest=raw._load(path)
    raw._obj(manifest,{'schema_version','files','human_reviewed'},'batch manifest')
    io.require(manifest['schema_version'] in (VERSION,COMPAT_VERSION) and manifest['human_reviewed'] is False,'Invalid batch version/review claim')
    files,dirs=raw._tree(base);files.pop('manifest.json')
    io.require(files==manifest['files'],'Batch exact inventory/pin mismatch')
    expected_dirs={ancestor.as_posix() for name in files for ancestor in Path(name).parents if ancestor.as_posix()!='.'}
    io.require(dirs==expected_dirs and {p.name for p in base.iterdir()}==ROOT_FILES,'Unexpected batch directory/root artifact')
    original=raw._load(base/'registry.original.json');_registry(original)
    registry=raw._load(base/'registry.json')
    io.require(registry==_rebase(original),'Rebased registry differs from retained original')
    expected_packages={r['summary'].split('/')[1] for r in registry['reports']}
    io.require({p.name for p in (base/'packages').iterdir()}==expected_packages,'Unexpected report package')
    packages=_packages(registry,base)
    spec=raw._load(base/'analysis-spec.json')
    io.require(manifest['schema_version']==(COMPAT_VERSION if spec['schema_version']==COMPAT_SPEC_VERSION else VERSION), 'Batch manifest/spec version mismatch')
    data,mapping,dispositions=_derive(registry,spec,packages)
    for name,content in [('input.json',data),('mapping.json',mapping),('dispositions.json',dispositions),('prepared/input.json',data)]:
        io.require(old._bytes(base/name,old.JSON_LIMIT)==raw._json(content),'Batch artifact differs from source replay: '+name)
    raw._engine().validate_prepared(base/'prepared')
    return dict(validated=True,schema_version=manifest['schema_version'],human_reviewed=False,independent_experiment_count=dispositions['independent_experiment_count'],analysis_status=dispositions['analysis_status'])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    command=sub.add_parser('assemble');command.add_argument('registry');command.add_argument('spec');command.add_argument('--out',required=True)
    command=sub.add_parser('validate');command.add_argument('manifest')
    args=parser.parse_args(argv)
    try:
        result=str(assemble(args.registry,args.spec,args.out)) if args.command=='assemble' else validate(args.manifest)
        print(io.canonical(result));return 0
    except (ValueError,TypeError,KeyError,OSError) as exc:
        parser.exit(2,str(exc)+'\n')


if __name__=='__main__':raise SystemExit(main())
