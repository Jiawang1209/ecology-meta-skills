"""Current raster y-mean evaluation; independent of archived field derivation.

Pillow is lazy. Geometry is replayed by digitize, whose float calibration is a
producer boundary. Decimal error on its finite lexical render is not author data.
"""
import copy
import hashlib
from pathlib import Path

import batch_jobs as batch
from evaluation_context import shape, text, array, pin_shape
import evaluation_reference as ref

ADAPTER='current-raster-y-mean/1'
CONTRACT_KEYS=('schema_version','adapter','carrier_relative_name','manifest_relative_name','carrier_member','prediction_schema','point_kind','x_semantics','y_scale','range_policy','analysis_ready')
ANSWER_FREE_KEYS=tuple(k for k in CONTRACT_KEYS if k!='range_policy')
POINT_KEYS=('point_id','figure_group_id','point_kind','context','role','unit','source_evidence')
BINDING_KEYS=('point_id','figure_group_id','figure','panel','context','role','unit','source_evidence')


def same(a,b,message):
    if batch.canonical(a)!=batch.canonical(b):raise ValueError(message)


def digest(value):return hashlib.sha256(batch.canonical(value)).hexdigest()


def sha(value):
    if not isinstance(value,str) or not batch.SHA.fullmatch(value):raise ValueError('Invalid policy SHA')


def nonnegative(value):
    n=ref.decimal(value)
    if n is None or n<0:raise ValueError('Invalid finite nonnegative graph range')
    return n


def effective_target(protocol):
    preferred='target_frozen_from_manifest' in protocol
    if preferred and isinstance(protocol.get('target'),dict) and any(k in protocol['target'] for k in ('graph_output_contract','graph_point_bindings')):raise ValueError('Graph declaration in unused target')
    value=protocol.get('target_frozen_from_manifest' if preferred else 'target')
    return value if isinstance(value,dict) else {}


def contract(value):
    shape(value,CONTRACT_KEYS,'graph output contract')
    fixed=dict(schema_version='graph-output-contract/1',adapter=ADAPTER,carrier_member='graph_output',prediction_schema='current-graph-output/1',point_kind='mean',x_semantics='categorical_group',y_scale='linear',analysis_ready=False)
    for k,v in fixed.items():same(value[k],v,'Unsupported graph contract '+k)
    for key in ('carrier_relative_name','manifest_relative_name'):
        name=value[key];parts=batch._relative(name).parts
        if parts[0]!='output' or len(parts)<2 or Path(name).suffix!='.json':raise ValueError('Graph selector must name contained output JSON')
    if value['carrier_relative_name']==value['manifest_relative_name']:raise ValueError('Graph manifest and carrier must differ')
    policy=value['range_policy']
    if not isinstance(policy,dict):raise ValueError('Invalid graph range policy object')
    if policy.get('schema_version')=='graph-range-policy/1':
        shape(policy,('schema_version','kind','absolute_range_lexical','actual_human_approval'),'synthetic graph range')
        if policy['kind']!='synthetic_predeclared' or policy['actual_human_approval'] is not False:raise ValueError('Invalid synthetic graph range provenance')
        nonnegative(policy['absolute_range_lexical'])
    elif policy.get('schema_version')=='graph-range-policy/2':
        shape(policy,('schema_version','kind','approved_policy_sha256'),'actual graph range')
        if policy['kind']!='actual_human_pre_view':raise ValueError('Invalid actual graph range kind')
        sha(policy['approved_policy_sha256'])
    else:raise ValueError('Unsupported graph range policy')
    return value


def validate_approval_record(record, expected_policy, clocks, *, software_mode=False):
    """Declaration/byte-policy validator. Software mode is explicitly synthetic.

    It never authenticates persons or hidden prior exposure. Callers of the
    actual branch cannot select software_mode from input/configuration.
    """
    shape(record,('schema_version','record_id','record_origin','actor','method','started_at','completed_at','approved_policy','approved_policy_sha256','decision','limitations'),'graph policy approval')
    if record['schema_version']!='graph-policy-approval/1' or record['decision']!='approved':raise ValueError('Unsupported/blank graph approval')
    text(record['record_id'],'approval ID')
    actor=record['actor'];shape(actor,('annotator_id','actor_kind','declared_identity'),'approval actor')
    text(actor['annotator_id'],'approver ID');text(actor['declared_identity'],'approver identity')
    expected_origin='synthetic_fixture' if software_mode else 'external_human_record'
    expected_actor='synthetic' if software_mode else 'human'
    if record['record_origin']!=expected_origin or actor['actor_kind']!=expected_actor:raise ValueError('Actual approval requires external actual human record; synthetic mode is software only')
    method=record['method'];shape(method,('kind','prediction_exposure','reference_exposure','approval_timing'),'approval method')
    same(method,dict(kind='source_first_policy_approval',prediction_exposure='none_declared',reference_exposure='none_declared',approval_timing='before_prediction_generation_and_any_prediction_or_reference_view'),'Approval exposure/timing declaration invalid')
    limitations=array(record['limitations'],'approval limitations')
    for item in limitations:text(item,'approval limitation')
    if not any('declaration' in x.lower() and 'identity' in x.lower() and 'exposure' in x.lower() for x in limitations):raise ValueError('Approval must disclose declaration-based identity/exposure assurance')
    payload=record['approved_policy']
    shape(payload,('schema_version','adapter','point_kind','x_semantics','y_scale','metric','absolute_range_lexical','job_scopes','output_contract'),'approved graph policy')
    for k,v in dict(schema_version='approved-graph-policy/1',adapter=ADAPTER,point_kind='mean',x_semantics='categorical_group',y_scale='linear',metric='absolute_y_read_off_error').items():same(payload[k],v,'Unsupported approved policy '+k)
    nonnegative(payload['absolute_range_lexical']);shape(payload['output_contract'],ANSWER_FREE_KEYS,'answer-free graph selector')
    contract(dict(payload['output_contract'],range_policy=dict(schema_version='graph-range-policy/2',kind='actual_human_pre_view',approved_policy_sha256='0'*64)))
    scopes=array(payload['job_scopes'],'approved job scopes')
    if not scopes:raise ValueError('Empty approved scope')
    keys=set()
    for scope in scopes:
        shape(scope,('job_id','paper_id','revision','split','scientific_source_pins'),'approved job scope')
        for k in ('job_id','paper_id'):text(scope[k],k)
        if type(scope['revision']) is not int or scope['revision']<1 or scope['split'] not in ('dev','heldout'):raise ValueError('Invalid approved revision/split')
        key=(scope['job_id'],scope['revision'])
        if key in keys:raise ValueError('Duplicate approved job scope')
        keys.add(key);seen=set()
        for p in array(scope['scientific_source_pins'],'approved scientific inputs'):
            shape(p,('path','sha256','bytes','source_role'),'approved scientific source pin');pin_shape({k:p[k] for k in ('path','sha256','bytes')})
            if p['source_role'] not in ('article','supplement') or p['path'] in seen:raise ValueError('Unsupported/duplicate approved scientific role')
            seen.add(p['path'])
    same(payload,expected_policy,'Approved policy source/split/job/revision/selector/range mismatch')
    sha(record['approved_policy_sha256'])
    if digest(payload)!=record['approved_policy_sha256']:raise ValueError('Approved policy digest mismatch')
    started=batch._utc(record['started_at']);completed=batch._utc(record['completed_at'])
    if started>completed or any(completed>=batch._utc(t) for t in clocks):raise ValueError('Approval must complete before policy/runtime/all claims/reference reads')
    return dict(approved_policy_sha256=digest(payload),completed_at=record['completed_at'],software_only=software_mode,identity_assurance='Declared identity/exposure only; no authentication or proof of undisclosed prior view.')


def effective_overlap(index, occurrences, validated_metadata, scientific_shas=()):
    """Only exact proved metadata in every occurrence is exempt; archive intact."""
    effective=[];metadata=[]
    for hint in index['cross_split_source_overlap']:
        h=hint['source_sha256'];rows=[r for r in occurrences if r['pin']['sha256']==h]
        proofs=[v for v in validated_metadata if v['pin']['sha256']==h]
        valid=bool(rows and proofs) and h not in scientific_shas
        for r in rows:
            valid=valid and any(r['job_id']==v['job_id'] and r['revision']==v['revision'] and r['pin']==dict(v['pin'],source_role='policy_approval') for v in proofs)
        if valid:metadata.append(dict(original_hint=copy.deepcopy(hint),approval_proofs=copy.deepcopy(proofs),reason='Every occurrence is exact validated answer-free policy metadata.'))
        else:effective.append(copy.deepcopy(hint))
    return dict(effective_scientific_source_overlap=effective,validated_policy_metadata_overlap=metadata,independence_certified=False)


def derive_policy(root,validated,rules,strict_load):
    root=Path(root);revisions=validated['protocol_index']['revisions'];run= strict_load(root/'run/manifest.json')
    declarations=[];occurrences=[];scopes=[];records=[]
    enabled=rules['schema_version']=='numeric-rules/2'
    if enabled and run.get('synthetic') is not False:raise ValueError('numeric-rules/2 requires an explicit actual run: manifest.synthetic must be false')
    for r in revisions:
        job_path=batch._safe(root,r['job_pin']['path']);job=strict_load(job_path);protocol=strict_load(batch._safe(root,r['protocol_pin']['path']));target=effective_target(protocol)
        for p in job['source_pins']:
            occurrences.append(dict(job_id=job['job_id'],revision=job['revision'],pin={k:p[k] for k in ('path','sha256','bytes','source_role')}))
        if 'graph_output_contract' not in target:
            if 'graph_point_bindings' in target:raise ValueError('Graph bindings without output contract')
            continue
        c=contract(target['graph_output_contract']);declarations.append(dict(revision=r,job=job,job_root=job_path.parent,protocol=protocol,target=target,contract=c))
        if enabled:
            if c['range_policy']['schema_version']!='graph-range-policy/2':raise ValueError('Actual rules cannot use synthetic range')
            approval=rules['actual_human_approval'];p=approval['approval_record_source_pin']
            own=next((x for x in job['source_pins'] if {k:x[k] for k in ('path','sha256','bytes')}==p),None)
            if own is None or own['source_role']!='policy_approval':raise ValueError('Missing exact own pre-init policy approval input')
            scientific=[]
            for x in job['source_pins']:
                batch._verify(job_path.parent,x)
                if x==own:continue
                if x['source_role'] not in ('article','supplement'):raise ValueError('Unsupported additional source role in actual graph policy')
                scientific.append({k:x[k] for k in ('path','sha256','bytes','source_role')})
            scopes.append(dict(job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],split=job['split'],scientific_source_pins=scientific))
            records.append((r,strict_load(batch._verify(job_path.parent,p)),p))
        elif c['range_policy']['schema_version']!='graph-range-policy/1' or run.get('synthetic') is not True:raise ValueError('Synthetic graph range requires explicit synthetic run and disabled /1 rules')
    metadata=[];approval_result=None
    if enabled:
        if not declarations:raise ValueError('Enabled graph policy has no scoped graph declaration')
        first=declarations[0]['contract'];binding=rules['actual_human_approval'];tolerance=rules['graph_tolerance']
        expected=dict(schema_version='approved-graph-policy/1',adapter=ADAPTER,point_kind='mean',x_semantics='categorical_group',y_scale='linear',metric='absolute_y_read_off_error',absolute_range_lexical=tolerance['absolute_range_lexical'],job_scopes=scopes,output_contract={k:first[k] for k in ANSWER_FREE_KEYS})
        h=digest(expected)
        if h!=tolerance['approved_policy_sha256'] or h!=binding['approved_policy_sha256']:raise ValueError('Frozen actual approved policy SHA mismatch')
        clocks=[rules['frozen_at'],run['initialized_at']]
        if batch._utc(rules['frozen_at'])>batch._utc(run['frozen_at']):raise ValueError('Rules frozen after manifest')
        for a in validated['history']['attempts']:
            if (a['job_id'],a['revision']) in {(s['job_id'],s['revision']) for s in scopes}:clocks.append(strict_load(batch._safe(root,a['claim_pin']['path']))['claimed_at'])
        for d,(r,record,p) in zip(declarations,records):
            same({k:d['contract'][k] for k in ANSWER_FREE_KEYS},expected['output_contract'],'Actual graph selectors differ across approved scopes')
            if d['contract']['range_policy']['approved_policy_sha256']!=h:raise ValueError('Graph range approved digest mismatch')
            approval_result=validate_approval_record(record,expected,clocks)
            if record['completed_at']!=binding['approved_at']:raise ValueError('Approval completion differs from frozen binding')
            metadata.append(dict(job_id=r['job_id'],revision=r['revision'],pin=p,approved_policy_sha256=h))
        if any(record!=records[0][1] for _,record,_ in records):raise ValueError('Approval bytes/declarations differ across scoped jobs')
    metadata_shas={p['pin']['sha256'] for p in metadata}
    if any(c.get('source_sha256') in metadata_shas for c in validated['fieldview']['claims']):raise ValueError('Policy approval cannot serve as candidate scientific evidence')
    overlap=effective_overlap(validated['protocol_index'],occurrences,metadata)
    return dict(schema_version='evaluation-approval-view/1',rule_schema=rules['schema_version'],actual_human_approval=bool(approval_result),approval=approval_result,validated_metadata=metadata,**overlap,analysis_ready=False),declarations


def _proofs(point,job,job_root,local_root,allowed,strict_load):
    import attachment_readers
    from candidate_locations import resolve_location
    covered=set()
    required=set(ref.CONTEXT)-{'paper_id','protocol_sha256','field'}|{'role','unit','figure','panel','figure_group_id','point_id'}
    for proof in array(point['source_evidence'],'graph source evidence'):
        shape(proof,('components','source_pin','ref','quote','quote_start','scope_explanation'),'graph metadata proof')
        components=array(proof['components'],'graph proof components')
        if not components or any(c not in required for c in components) or len(set(components))!=len(components):raise ValueError('Unknown/duplicate graph proof component')
        p=proof['source_pin'];pin_shape(p)
        own=next((x for x in job['source_pins'] if all(x[k]==p[k] for k in p)),None)
        if own is None or own['source_role'] not in ('article','supplement') or not p['path'].endswith('.docx'):raise ValueError('Graph metadata proof requires exact own original DOCX')
        source=batch._verify(job_root,p)
        if local_root is not None:
            local=batch._verify(local_root,p)
            if local.resolve() not in allowed:raise ValueError('Graph proof outside accepted current artifact closure')
        locator=proof['ref'];keys={'docx_block':{'kind','body_child_index'},'docx_cell':{'kind','table','row','physical_cell'}}
        if not isinstance(locator,dict) or locator.get('kind') not in keys or set(locator)!=keys[locator['kind']] or any(type(v) is not int or v<1 for k,v in locator.items() if k!='kind'):raise ValueError('Graph proof requires exact physical DOCX locator')
        physical=resolve_location('1.1',attachment_readers.read_docx(source.read_bytes()),locator)['text']
        quote=text(proof['quote'],'graph metadata quote');offset=proof['quote_start'];text(proof['scope_explanation'],'graph scope explanation')
        if type(offset) is not int or offset<0 or physical[offset:offset+len(quote)]!=quote:raise ValueError('Graph proof quote occurrence mismatch')
        covered.update(components)
    if not required<=covered:raise ValueError('Graph metadata has unproved context/role/unit/identity')


def derive(root,validated,rules,approval,declarations,strict_load):
    root=Path(root);rows=[];gaps=[];image_replay=False;selected={(s['job_id'],s['revision'],s['attempt_id']) for s in validated['current_slots']}
    declared=[];current_revisions={(s['job_id'],s['revision']) for s in validated['current_slots']}
    by_scope={(d['job']['job_id'],d['job']['revision']):d for d in declarations}
    for attempt in validated['history']['attempts']:
        if attempt['result_pin'] is None:continue
        rp=batch._safe(root,attempt['result_pin']['path']);result=strict_load(rp)
        d=by_scope.get((attempt['job_id'],attempt['revision']))
        for artifact in result['artifacts']:
            if artifact['artifact_type']!='candidates':continue
            data=strict_load(batch._verify(rp.parent/'artifacts',artifact))
            if 'graph_output' in data and (d is None or artifact['path']!=d['contract']['carrier_relative_name']):raise ValueError('Undeclared/competing graph output carrier')
    for d in declarations:
        r,job,c,target=d['revision'],d['job'],d['contract'],d['target'];ext=target.get('graph_point_bindings')
        shape(ext,('schema_version','bindings'),'graph point bindings')
        if ext['schema_version']!='graph-point-bindings/1':raise ValueError('Unsupported graph point binding schema')
        bindings={}
        for b in array(ext['bindings'],'prefrozen graph point bindings'):
            shape(b,BINDING_KEYS,'prefrozen graph point binding');text(b['point_id'],'prefrozen point ID')
            if b['point_id'] in bindings:raise ValueError('Duplicate prefrozen point ID')
            shape(b['context'],set(ref.CONTEXT)-{'protocol_sha256'},'answer-free graph context')
            for v in b['context'].values():ref.atom(v)
            for name in ('role','unit'):ref.atom(b[name],name)
            for name in ('figure','panel','figure_group_id'):text(b[name],name)
            _proofs(b,job,d['job_root'],None,set(),strict_load);bindings[b['point_id']]=b
        if not bindings:raise ValueError('No prefrozen graph point IDs')
        current_revision=(job['job_id'],job['revision']) in current_revisions
        declared.append(dict(job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],protocol_sha256=r['protocol_pin']['sha256'],current=current_revision,contract=c,point_ids=sorted(bindings)))
        current=False;current_ids=set()
        for attempt in validated['history']['attempts']:
            if (attempt['job_id'],attempt['revision'])!=(job['job_id'],job['revision']):continue
            active=(attempt['job_id'],attempt['revision'],attempt['attempt_id']) in selected
            if attempt['result_pin'] is None:continue
            rp=batch._safe(root,attempt['result_pin']['path']);result=strict_load(rp);artifact_root=rp.parent/'artifacts'
            carriers=[a for a in result['artifacts'] if a['path']==c['carrier_relative_name']]
            if not carriers:continue
            if len(carriers)!=1 or carriers[0]['artifact_type']!='candidates':raise ValueError('Graph carrier must be exact current candidates root')
            carrier_path=batch._verify(artifact_root,carriers[0]);carrier=strict_load(carrier_path)
            if 'graph_output' not in carrier:
                if any(a['path']==c['manifest_relative_name'] for a in result['artifacts']):raise ValueError('Present graph manifest lacks declared carrier pin')
                continue
            gp=carrier['graph_output'];pin_shape(gp);manifest_path=batch._verify(carrier_path.parent,gp)
            if manifest_path!=batch._safe(artifact_root,c['manifest_relative_name']):raise ValueError('Graph carrier selector mismatch')
            allowed={batch._verify(artifact_root,a).resolve() for a in result['artifacts']}
            def checked(base,p):
                pin_shape(p);path=batch._verify(base,p)
                if path.resolve() not in allowed:raise ValueError('Graph pin outside same accepted attempt closure')
                if not any(batch._safe(artifact_root,a['path'])==path and a['artifact_type']=='supporting_file' for a in result['artifacts']):raise ValueError('Graph supporting pin has wrong artifact kind')
                return path
            checked(carrier_path.parent,gp);manifest=strict_load(manifest_path)
            shape(manifest,('schema_version','synthetic','binding','digitization_pin','points','analysis_ready'),'current graph output')
            if manifest['schema_version']!='current-graph-output/1' or type(manifest['synthetic']) is not bool or manifest['analysis_ready'] is not False:raise ValueError('Unsupported current graph schema/flags')
            run_synthetic=strict_load(root/'run/manifest.json').get('synthetic') is True
            if manifest['synthetic'] is not run_synthetic:raise ValueError('Graph/run synthetic provenance mismatch')
            same(manifest['binding'],dict(job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],attempt_id=attempt['attempt_id'],protocol_sha256=r['protocol_pin']['sha256']),'Graph current attempt/protocol binding mismatch')
            config_path=checked(manifest_path.parent,manifest['digitization_pin']);config=strict_load(config_path)
            if not isinstance(config.get('source'),dict) or config['source'].get('kind')!='image':raise ValueError('Graph evaluation supports raster originals only')
            import digitize
            for name in ('source','page_image','panel_image'):
                if not isinstance(config.get(name),dict) or not {'path','sha256','bytes'}<=set(config[name]):raise ValueError('Graph geometry requires exact complete asset pins: '+name)
            original=digitize.asset(config['source'],config_path.parent,'source');page=digitize.asset(config['page_image'],config_path.parent,'page_image')
            for name in ('source','page_image','panel_image'):
                p={k:config[name][k] for k in ('path','sha256','bytes')};checked(config_path.parent,p)
            owns=[p for p in job['source_pins'] if p['sha256']==batch.digest(original) and p['bytes']==original.stat().st_size and p['source_role'] in ('article','supplement')]
            if len(owns)!=1:raise ValueError('Graph original must bind exact unambiguous own original scientific raster')
            if any(p['pin']['sha256']==batch.digest(original) for p in approval['validated_metadata']):raise ValueError('Policy approval cannot be scientific image')
            batch._verify(d['job_root'],owns[0]);a=digitize.rgb_image(original);b=digitize.rgb_image(page)
            if a.size!=b.size or a.tobytes()!=b.tobytes():raise ValueError('Original raster to page pixels/dimensions differ')
            if any(k in config for k in ('x_axis','numeric_x')):raise ValueError('Numeric x calibration unsupported; categorical groups only')
            report,_=digitize.validate_and_convert(config,config_path.parent);image_replay=True
            values={p['group_id']:p for p in report['results']};ids=set();groups=set()
            for i,point in enumerate(array(manifest['points'],'graph points')):
                shape(point,POINT_KEYS,'current graph point');pid=text(point['point_id'],'graph point ID')
                if pid in ids or point['figure_group_id'] in groups:raise ValueError('Duplicate graph point/group selection')
                ids.add(pid);groups.add(point['figure_group_id']);binding=bindings.get(pid)
                if binding is None:raise ValueError('Graph point ID not answer-free prefrozen')
                ref.context(point['context']);expected_context=dict(binding['context'],protocol_sha256=dict(state='known',value=r['protocol_pin']['sha256']))
                same(point['context'],expected_context,'Graph canonical context differs from prefrozen binding')
                for k in ('figure_group_id','role','unit','source_evidence'):same(point[k],binding[k],'Graph metadata differs from prefrozen binding '+k)
                if point['point_kind']!='mean' or point['context']['paper_id']!=dict(state='known',value=job['paper_id']) or point['context']['field']!=dict(state='known',value='mean'):raise ValueError('Invalid graph point kind/paper/field')
                for name in ('role','unit'):ref.atom(point[name],name)
                _proofs(point,job,d['job_root'],manifest_path.parent,allowed,strict_load)
                if binding['figure']!=config['target']['figure_id'] or binding['panel']!=config['target']['panel_id']:raise ValueError('Graph figure/panel differs from prefrozen target')
                value=values.get(point['figure_group_id'])
                if value is None:raise ValueError('Selected graph group absent from replay')
                if point['unit']['state']=='known' and point['unit']['value']!=config['target']['unit']:raise ValueError('Graph unit differs from replay target')
                lexical=str(value['mean_estimate']) if value['mean_estimate'] is not None else None
                if lexical is not None and ref.decimal(lexical) is None:raise ValueError('Nonfinite graph replay mean')
                blockers=[]
                if ref.context_key(point['context']) is None:blockers.append('Unknown canonical context')
                if point['role']!=dict(state='known',value='group_summary_mean'):blockers.append('Unknown/unsupported mean role')
                if point['unit']['state']!='known':blockers.append('Unknown unit')
                if lexical is None:blockers.append('No replay mean pick')
                if point['context']['outcome']['state']=='known' and point['context']['outcome']['value']!=config['target']['outcome']:raise ValueError('Graph outcome differs from exact target; no alias inference')
                if active:
                    current=True;current_ids.add(pid)
                    rows.append(dict(job_id=job['job_id'],paper_id=job['paper_id'],revision=job['revision'],attempt_id=attempt['attempt_id'],split=job['split'],point_id=pid,figure_group_id=point['figure_group_id'],context=point['context'],role=point['role'],unit=point['unit'],figure=binding['figure'],panel=binding['panel'],source_image_pin={k:owns[0][k] for k in ('path','sha256','bytes')},mean_lexical=lexical,value_origin='digitized_estimate',review_state='unreviewed',range_policy=c['range_policy'],eligible=not blockers,blockers=blockers,manifest_pin=dict(path=manifest_path.relative_to(root).as_posix(),sha256=batch.digest(manifest_path),bytes=manifest_path.stat().st_size),digitization_pin=dict(path=config_path.relative_to(root).as_posix(),sha256=batch.digest(config_path),bytes=config_path.stat().st_size),point_json_pointer='/points/'+str(i),geometry=dict(source=config['source'],page_image=config['page_image'],panel_image=config['panel_image'],y_axis=config['y_axis'],point=next(p for p in config['points'] if p['group_id']==point['figure_group_id']),pixel_uncertainty_is_tolerance=False),statistical_CI=None))
        missing=sorted(set(bindings)-current_ids)
        if current_revision and (not current or missing):gaps.append(dict(job_id=job['job_id'],revision=job['revision'],missing_point_ids=missing,reason='Requested current graph output/points absent; historical attempts never fill current coverage.'))
    return dict(schema_version='evaluation-graph-view/1',adapter=ADAPTER,declarations=declared,predictions=rows,coverage_gaps=gaps,image_replay_performed=image_replay,numerical_boundary='Existing digitize float calibration; finite lexical Decimal comparison; not exact author numbers.',analysis_ready=False)


def compare(view,approval,rules,reference):
    """Pair complete identities before touching values; keep uncovered rows visible."""
    empty=dict(status='not_evaluable',errors=[],within_approved_range=ref.metric(),absolute_error_lexical=None,statistical_CI=None,coverage=[],unmatched_prediction_ids=[],unmatched_reference_ids=[],missing_required_reference_ids=[],reasons=['No eligible graph reference pairing.'])
    if reference is None:return empty
    synthetic=reference['synthetic']
    if synthetic and rules['schema_version']!='numeric-rules/1':raise ValueError('Synthetic references cannot activate actual approved rules')
    points=[p for doc in reference['graphs'] if doc['schema_version']=='graph-y-reference-points/1' for p in doc['points']]
    if not synthetic and rules['schema_version']!='numeric-rules/2':return empty
    if not synthetic:
        p=rules['actual_human_approval']['approval_record_source_pin'];h=p['sha256']
        if any(p['sha256']==h for p in reference['manifest']['source_pins']):raise ValueError('Policy approval cannot serve as original scientific reference source')
        if any(p['source_image_pin'] and p['source_image_pin']['sha256']==h for p in points):raise ValueError('Policy approval cannot serve as reference scientific image')
        if any(s['source_sha256']==h for scope in reference['scopes'].values() for s in scope['reviewed_sources']):raise ValueError('Policy approval cannot serve as scientific reference coverage')
        completed=batch._utc(approval['approval']['completed_at'])
        for r in reference['human_records'].values():
            relevant=any(p['point_id'] in r['reference_record_ids'] and p['scope_id'] in r['scope_ids'] for p in points)
            if relevant and completed>=batch._utc(r['started_at']):raise ValueError('Approval late relative to bound reference read/review')
        for e in reference['manifest']['method']['exposure_sequence']:
            if e['at'] is None or completed>=batch._utc(e['at']):raise ValueError('Approval exposure timing absent/late')
    def identity(p,prediction):
        context=ref.context_key(p['context'])
        if context is None:return None
        image=p['source_image_pin']
        if image is None:return None
        if any(p[k] is None for k in ('figure','panel','figure_group_id','point_id')):return None
        return (context,image['sha256'],image['bytes'],p['figure'],p['panel'],p['figure_group_id'],p['point_id'])
    available={};coverage=[]
    current_contexts={(d['paper_id'],d['protocol_sha256']) for d in view['declarations'] if d['current']}
    for i,p in enumerate(points):
        if (p['context']['paper_id']['value'],p['context']['protocol_sha256']['value']) not in current_contexts:
            coverage.append(dict(reference_point_id=p['point_id'],status='historical_or_outside_current_graph_request',reason='No current revision graph request for this frozen paper/protocol.'));continue
        key=identity(p,False);eligible=p.get('_image_reviewed') is True and key is not None and p['role']==dict(state='known',value='group_summary_mean') and p['unit_y']['state']=='known' and p['axis_y']=='linear' and p['x_semantics']=='categorical_group' and p['y_lexical'] is not None and p['review_status']=='reviewed' and p['adjudication']['status']!='unresolved'
        eligible=eligible and reference['scopes'][p['scope_id']]['review_status']=='reviewed'
        if not synthetic:
            linked={v['path'] for v in p['external_record_pins']}
            known_exposure=reference['manifest']['method']['prediction_exposure']!='unknown' and all(r['prediction_exposure']!='unknown' for path,r in reference['human_records'].items() if path in linked)
            eligible=eligible and known_exposure
        eligible=eligible and (synthetic or reference['eligible_human'] and p['_human_completed'])
        if p['frozen_rule_document_pin'] is None or p['frozen_rule_json_pointer']!='/graph_tolerance' or p['approval_record_pin'] is None:eligible=False
        if not synthetic and p['approval_record_pin'] is not None and any(p['approval_record_pin'][k]!=rules['actual_human_approval']['approval_record_source_pin'][k] for k in ('sha256','bytes')):raise ValueError('Reference approval differs from exact frozen approval bytes')
        if eligible:available.setdefault(key,[]).append((i,p))
        else:coverage.append(dict(reference_point_id=p['point_id'],status='ineligible_reference',reason='Unresolved identity/role/unit/geometry/rule/review/completion'))
    errors=[];used=set();unmatched=[]
    ordered=sorted(view['predictions'],key=lambda p:(p['job_id'],p['revision'],p['attempt_id'],p['manifest_pin']['path'],p['point_json_pointer']))
    for p in ordered:
        key=identity(p,True);choices=available.get(key,[])
        if not choices:unmatched.append(p['point_id']);continue
        i,r=choices.pop(0);used.add(i)
        absolute_range=p['range_policy']['absolute_range_lexical'] if synthetic else rules['graph_tolerance']['absolute_range_lexical']
        reasons=[]
        if p['role']!=dict(state='known',value='group_summary_mean'):reasons.append('Predicted mean role unknown/incorrect.')
        if p['unit']['state']!='known' or p['unit']['value']!=r['unit_y']['value']:reasons.append('Predicted unit unknown/incorrect; no conversion.')
        if ref.decimal(p['mean_lexical']) is None:reasons.append('Predicted mean read-off absent/invalid.')
        error=None;within=False
        if not reasons:
            result=ref.synthetic_graph_error(p['mean_lexical'],r['y_lexical'],absolute_range)
            error=format(ref.decimal(result['absolute_error_lexical']),'f')
            if '.' in error:error=error.rstrip('0').rstrip('.')
            within=result['within_range']
        errors.append(dict(point_id=p['point_id'],job_id=p['job_id'],revision=p['revision'],attempt_id=p['attempt_id'],prediction_lexical=p['mean_lexical'],reference_lexical=r['y_lexical'],absolute_error_lexical=error,absolute_range_lexical=absolute_range,within_approved_range=within,property_reasons=reasons,statistical_CI=None))
    return dict(status='computed_synthetic_only' if errors and synthetic else 'computed_covered_actual' if errors else 'not_evaluable',errors=errors,within_approved_range=ref.metric(sum(e['within_approved_range'] for e in errors),len(errors)),absolute_error_lexical=None,statistical_CI=None,coverage=coverage+copy.deepcopy(view['coverage_gaps']),unmatched_prediction_ids=unmatched,unmatched_reference_ids=[p['point_id'] for i,p in enumerate(points) if i not in used],missing_required_reference_ids=[p['point_id'] for values in available.values() for i,p in values if i not in used],reasons=['Synthetic software evidence only.' if synthetic else 'Covered external declared human read-off records; global scientific gates remain separate.'])


def decoder_metadata(view):
    """Historical runtime measurement, not code admission or pixel authority."""
    required=view['image_replay_performed']
    version=None;available=None
    if required:
        import PIL
        version=PIL.__version__;available=True
    return dict(name='Pillow',required=required,available=available,version=version,vendored=False)
