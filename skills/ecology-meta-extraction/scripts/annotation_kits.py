"""Closed movable annotation materials; current trusted validator stays external.

Structural screening is deliberately finite, not a semantic answer detector.
No original protocol is stripped or rewritten. Sources are declared originals;
byte integrity and policy declarations do not authenticate provenance or people.
"""
import copy
from pathlib import Path
import shutil

import batch_jobs as batch
import evaluation_graph as graph
import evaluation_reference as reference

VERSION='annotation-kit/1'
INDEX='annotation-protocols/1'
RECIPE='original-own-job-materials/1'
ORIGINAL_ROLES=('article','supplement','attachment')
LEAK_KEYS=frozenset(('prediction','predictions','prediction_receipt','prediction_fields',
    'prediction_output','ai_output','ai_outputs','ai_notes','parser_output','parser_outputs',
    'candidate','candidates','candidate_values','draft','drafts','old_draft','old_drafts',
    'first_draft','first_drafts','derived_answer','derived_answers','expected_answer',
    'expected_answers','graph_output','answer','answers','reference_answer','reference_answers','normalized_predictions'))
LIMITATIONS=[
    'Declared article/supplement provenance is not authenticated by byte integrity.',
    'Finite structural screening rejects recognized answer fields; arbitrary prose cannot be proved answer-free.',
    'Canonical context/source proof quotes and answer-free graph selectors are protocol metadata, not human reference labels.',
    'Neither blank template is a reference or a completed human annotation; do not invent people, approvals or records.',
    'Missing materials, family identity, protocol completeness and scientific review remain unresolved gates.',
    'Full prediction archive integrity and trusted typed replay are checked before building; graph geometry/scientific scoring is not performed by kit preparation.',
    'Current trusted validators, a compatible Python interpreter and any required external readers remain external dependencies; no executable toolchain is included in source-first.',
    'No authorship, undisclosed exposure, scientific accuracy or semantic blindness certification is provided.',
]
INSTRUCTIONS='''# Annotation materials\n\nRead each own-job protocol beside its inputs directory, then the original article and supplements. Record physical source locators (page/table/row/cell/figure/panel or exact document block), source SHA, scope, reported labels and uncertainty. Preserve original job, paper and protocol identities. Consult unchanged split.json and numeric-rules.json; never override frozen policies.\n\nThe template is intentionally blank and is not a reference. Do not infer missing labels or fabricate people, annotations, approval or adjudication. Review missing materials and publication completeness per revision. Family or cross-split source overlap requires explicit review; byte overlap is not scientific independence. New completed references require external source-first records, explicit reviewed scope and unresolved gates retained. Do not send these materials without authorization.\n\nSource-first omits AI prediction material. Assisted includes a frozen prediction directory and must be declared assisted; both require fresh independent annotation, with no prefilled answers. Structural screening cannot certify that arbitrary protocol prose is answer-free. Integrity validation uses an externally retained own-kit SHA receipt and current trusted validator; interpreters/readers are external dependencies.\n'''
TEMPLATE=dict(schema_version='annotation-template/1',is_reference=False,records=[],review_status='pending_human',analysis_ready=False)
ROOT_KEYS={'schema_version','recipe','method','protocol_index_pin','template_pin','files','limitations','analysis_ready'}
INDEX_KEYS={'schema_version','split_pin','numeric_rules_pin','revisions','scientific_gates','review_gates','policy_before','analysis_ready'}
REVISION_KEYS={'job_id','paper_id','paper_doi','revision','split','protocol_pin','original_protocol_pin','sources','materials','missing_materials','family_grouping','publication_completeness','scientific_status','analysis_ready'}


def _same(a,b,message):
    if batch.canonical(a)!=batch.canonical(b):raise ValueError(message)


def screen_protocol(value):
    """Reject finite normalized key names anywhere, not field-name list strings.

    graph_output_contract and source-backed canonical/graph context metadata are
    allowed; their recognized nested answer fields are still rejected. This is
    neither NLP filtering nor a claim about arbitrary prose semantics.
    """
    if isinstance(value,dict):
        for key,item in value.items():
            normalized=key.lower().replace('-','_').replace(' ','_')
            if normalized in LEAK_KEYS:raise ValueError('Protocol answer leakage field: '+key)
            screen_protocol(item)
    elif isinstance(value,list):
        for item in value:screen_protocol(item)


# Finite new-kit metadata closure. B1 itself stays unchanged and may retain
# opaque historical metadata; such objects are never copied into reader kits.
MATERIAL_REQUIRED={'material_id','acquisition_status','target_relevance','read_status'}
MATERIAL_KEYS=MATERIAL_REQUIRED|{'pin','source_urls','failure','attempted','mimetype','source_role','supplement_id','api_digest_metadata','reason','locator','target_relevance_reason','target_relevance_locator'}
FAMILY_KEYS={'paper_group_id','experiment_family_id','family_id','experiment_family_status','status','family_review_status','cross_split_no_leakage_certified'}
# Exact pending spellings from the public B1 contract; retain the original
# keys/values in each new kit, without projecting aliases or granting approval.
GATE_VALUES=dict(status=('pending_H',),formal_protocol_approval=('pending_H',),numeric_rules_human_approval=('pending_H',),formal_protocol=('not_supplied',),human_reference=('pending_human','absent'),family_identity=('unknown',),family_review=('pending',),metrics_status=('not_evaluable',),analysis_ready=(False,),cross_split_no_leakage_certified=(False,))
FAILURE_KEYS={'error','error_type','retrieval_started_at','retrieved_at','http_status','attempted_at','requested_url','final_url','url'}


def _text_or_none(value,where):
    if value is not None and not isinstance(value,str):raise ValueError('Invalid metadata '+where)


def _scientific_gates(value):
    screen_protocol(value)
    if not isinstance(value,dict) or not value or set(value)-set(GATE_VALUES):raise ValueError('Unsupported scientific gate metadata')
    for key,item in value.items():
        if not any(type(item) is type(expected) and item==expected for expected in GATE_VALUES[key]):raise ValueError('Unsupported scientific gate state: '+key)


def _family(value):
    if value is None:return
    screen_protocol(value)
    if not isinstance(value,dict) or set(value)-FAMILY_KEYS:raise ValueError('Unsupported family metadata')
    for key,item in value.items():
        if key in ('paper_group_id','experiment_family_id','family_id'):_text_or_none(item,'family identity')
        elif key in ('experiment_family_status','status'):
            if item not in ('family_unknown',None):raise ValueError('Unsupported family status')
        elif key=='family_review_status':
            if item not in ('pending',None):raise ValueError('Unsupported family review state')
        elif item is not False:raise ValueError('Family independence is not certified')


def _materials(value,originals):
    screen_protocol(value)
    if not isinstance(value,list):raise ValueError('Material metadata must be a list')
    for item in value:
        if not isinstance(item,dict) or not MATERIAL_REQUIRED<=set(item) or set(item)-MATERIAL_KEYS:raise ValueError('Unsupported material metadata fields')
        if not isinstance(item['material_id'],str) or not item['material_id'].strip():raise ValueError('Invalid material ID')
        for key in ('mimetype','reason','target_relevance_reason'):
            if key in item:_text_or_none(item[key],key)
        if 'supplement_id' in item and item['supplement_id'] is not None and (type(item['supplement_id']) not in (str,int) or isinstance(item['supplement_id'],str) and not item['supplement_id'].strip()):raise ValueError('Invalid supplement metadata identity')
        if 'source_role' in item and item['source_role'] not in ORIGINAL_ROLES+('policy_approval',):raise ValueError('Unsupported material source role')
        if 'source_urls' in item and (not isinstance(item['source_urls'],list) or any(not isinstance(v,str) or not v.strip() for v in item['source_urls'])):raise ValueError('Invalid material provenance URLs')
        if 'attempted' in item and type(item['attempted']) is not bool:raise ValueError('Invalid attempted metadata')
        for key in ('locator','target_relevance_locator'):
            if key in item:
                if isinstance(item[key],dict):reference._locator(item[key],graph_mode=True)
                else:_text_or_none(item[key],key)
        failure=item.get('failure')
        if isinstance(failure,dict):
            if set(failure)-FAILURE_KEYS:raise ValueError('Unsupported failure diagnostic metadata')
            for key,v in failure.items():
                if key=='http_status':
                    if v is not None and (type(v) is not int or not 100<=v<=599):raise ValueError('Invalid failure HTTP status')
                else:_text_or_none(v,'failure '+key)
        else:_text_or_none(failure,'failure')
        api_metadata=item.get('api_digest_metadata')
        if api_metadata is not None:
            if not isinstance(api_metadata,dict) or set(api_metadata)-{'api_digest','api_digest_type','api_reported_bytes'}:raise ValueError('Unsupported API digest metadata')
            for key,v in api_metadata.items():
                if key=='api_reported_bytes':
                    if v is not None and (type(v) is not int or v<0):raise ValueError('Invalid reported API bytes metadata')
                else:_text_or_none(v,key)
    # Reuse the existing finite B1 acquisition/read/relevance enums, exact own
    # material pin binding, uniqueness and missing-material contract.
    shim=dict(schema_version='batch-job/1',job_id='kit-metadata',paper_id='kit-metadata',revision=1,split='dev',protocol_pin=dict(path='protocol.json',sha256='0'*64,bytes=0),source_pins=originals,candidate_input=dict(status='absent',pins=[]),decision_input=dict(status='absent',pins=[]),task_scope='Validate retained material declarations',materials=value,analysis_ready=False)
    batch._job_schema(shim)


def _original_pin(pin, *, protocol=False):
    """Only scalar/list provenance in original pins; no opaque B1 extras."""
    screen_protocol(pin)
    keys={'path','sha256','bytes','version','protocol_id'}
    if not protocol:keys|={'source_role','source_version','source_urls'}
    if not isinstance(pin,dict) or set(pin)-keys:raise ValueError('Unsupported original pin metadata fields')
    # Existing B1 checks enforce SHA/bytes/path and nonempty scalar version,
    # role/ID declarations, plus a list of string provenance URLs.
    batch._check_pin(pin)


def _row_metadata(row,originals):
    screen_protocol(row)
    _original_pin(row['original_protocol_pin'],protocol=True)
    for pin in originals:_original_pin(pin)
    _materials(row['materials'],originals);_materials(row['missing_materials'],originals);_family(row['family_grouping'])
    _same(row['missing_materials'],[m for m in row['materials'] if m['acquisition_status']!='available'],'Missing material declarations differ from unavailable materials')


def _protocol_metadata(protocol,originals):
    screen_protocol(protocol)
    if 'status' in protocol and protocol['status'] not in (None,'pending','pending_H','pending_human','not_dispatched','engineering_frozen_scientific_approval_pending'):raise ValueError('Unsupported protocol approval gate status')
    def gates(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key in ('human_gold','analysis_ready','formal_meta_analysis_protocol') and item is not False and item is not None:raise ValueError('Unsupported protocol scientific gate: '+key)
                if key=='human_approval_status' and item not in (None,'unknown','pending','pending_H','pending_human'):raise ValueError('Unsupported protocol approval state')
                gates(item)
        elif isinstance(value,list):
            for item in value:gates(item)
    gates(protocol)
    for key in ('materials','missing_materials'):
        if key in protocol:_materials(protocol[key],originals)
    if 'family_grouping' in protocol:_family(protocol['family_grouping'])


def _pin(api,root,name):
    pin=batch._pin(root,name);api._b4_pin_shape(pin);return pin


def _receipt(api,root):
    pin=_pin(api,root,'kit.json')
    return api.AnnotationKitReceipt(str(root/'kit.json'),pin['sha256'],pin['bytes'])


def _policy(index,root,protocols,rules,api):
    """Re-use B2 approval validator; exact policy metadata only, never labels."""
    metadata=[];scopes=[];contracts=[]
    for row,protocol in zip(index['revisions'],protocols):
        target=graph.effective_target(protocol)
        if 'graph_output_contract' in target:
            c=graph.contract(target['graph_output_contract']);contracts.append(c)
            scopes.append(dict(job_id=row['job_id'],paper_id=row['paper_id'],revision=row['revision'],split=row['split'],scientific_source_pins=[{k:s['original_pin'][k] for k in ('path','sha256','bytes','source_role')} for s in row['sources'] if s['original_pin']['source_role'] in ('article','supplement')]))
        for source in row['sources']:
            if source['original_pin']['source_role']=='policy_approval':metadata.append((row,source))
    if rules['schema_version']!='numeric-rules/2':
        if metadata:raise ValueError('Source role policy_approval requires exact validated B2 policy')
        if index['policy_before'] is not None:raise ValueError('Unexpected policy timing metadata')
        return
    if not scopes or len(metadata)!=len(scopes):raise ValueError('Missing exact policy metadata closure')
    binding=rules['actual_human_approval'];first=contracts[0]
    expected=dict(schema_version='approved-graph-policy/1',adapter=graph.ADAPTER,point_kind='mean',x_semantics='categorical_group',y_scale='linear',metric='absolute_y_read_off_error',absolute_range_lexical=rules['graph_tolerance']['absolute_range_lexical'],job_scopes=scopes,output_contract={k:first[k] for k in graph.ANSWER_FREE_KEYS})
    if graph.digest(expected)!=binding['approved_policy_sha256'] or graph.digest(expected)!=rules['graph_tolerance']['approved_policy_sha256']:raise ValueError('Policy digest differs from frozen rules')
    clocks=[index['policy_before'],rules['frozen_at']]
    for c in contracts:
        _same({k:c[k] for k in graph.ANSWER_FREE_KEYS},expected['output_contract'],'Policy selector differs')
        _same(c['range_policy'],dict(schema_version='graph-range-policy/2',kind='actual_human_pre_view',approved_policy_sha256=graph.digest(expected)),'Policy range differs')
    seen=set()
    for row,s in metadata:
        key=(row['job_id'],row['revision'])
        if key in seen or key not in {(v['job_id'],v['revision']) for v in scopes}:raise ValueError('Unexpected policy metadata scope')
        seen.add(key)
        _same({k:s['original_pin'][k] for k in ('path','sha256','bytes')},binding['approval_record_source_pin'],'Policy original input differs')
        record=api._strict_load(batch._verify(root,s['kit_pin']))
        checked=graph.validate_approval_record(record,expected,clocks)
        if checked['completed_at']!=binding['approved_at']:raise ValueError('Policy completion differs from rules')


def _gates(index,api):
    sources={}
    for row in index['revisions']:
        for s in row['sources']:
            p=s['original_pin']
            if p['source_role'] in ORIGINAL_ROLES:sources.setdefault(p['sha256'],[]).append(row)
    overlaps=[]
    for sha,rows in sorted(sources.items()):
        if len({r['split'] for r in rows})>1:
            overlaps.append(dict(source_sha256=sha,job_ids=sorted({r['job_id'] for r in rows}),revisions=[{k:r[k] for k in ('job_id','revision','paper_id','split')} for r in rows],status='unresolved_overlap_hint',automatic_merge=False,independence_certified=False))
    families=api._evaluation_families(dict(revisions=index['revisions'],cross_split_source_overlap=overlaps))
    return dict(material_review='pending_human',protocol_review='pending_human',family_review=families,scientific_release='pending_human',analysis_ready=False)


def _recipe(index,root,api):
    if not isinstance(index,dict) or set(index)!=INDEX_KEYS or index['schema_version']!=INDEX or index['analysis_ready'] is not False:raise ValueError('Unknown annotation protocol index schema')
    screen_protocol(index)
    expected={'annotation-protocols.json','annotation-template.json','instructions.md','split.json','numeric-rules.json'}
    for key,name in (('split_pin','split.json'),('numeric_rules_pin','numeric-rules.json')):
        api._b4_pin_shape(index[key]);_same(index[key],_pin(api,root,name),'Kit metadata pin differs')
    rules=reference.validate_rules(api._strict_load(root/'numeric-rules.json'))
    _scientific_gates(index['scientific_gates'])
    screen_protocol(api._strict_load(root/'split.json'))
    rows=index['revisions']
    if not isinstance(rows,list) or not rows:raise ValueError('Missing own-job protocol metadata')
    identities=set();protocols=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!=REVISION_KEYS:raise ValueError('Invalid kit revision metadata')
        for k in ('job_id','paper_id'):batch._identifier(row[k])
        if type(row['revision']) is not int or row['revision']<1 or row['split'] not in ('dev','heldout'):raise ValueError('Invalid kit revision identity')
        identity=(row['job_id'],row['revision'])
        if identity in identities:raise ValueError('Duplicate kit revision')
        identities.add(identity)
        prefix=f"jobs/{row['job_id']}/revisions/{row['revision']}/"
        p=row['protocol_pin'];api._b4_pin_shape(p);original=row['original_protocol_pin'];_original_pin(original,protocol=True)
        if original['path']!='protocol.json' or p!=dict(path=prefix+'protocol.json',sha256=original['sha256'],bytes=original['bytes']):raise ValueError('Kit protocol relocation differs')
        protocol=api._strict_load(batch._verify(root,p));screen_protocol(protocol);protocols.append(protocol);expected.add(p['path'])
        if row['analysis_ready'] is not False or row['scientific_status']!='pending_human' or row['publication_completeness']!='unknown':raise ValueError('Invalid kit scientific gates')
        if not isinstance(row['sources'],list) or not row['sources']:raise ValueError('Missing original sources')
        originals=[];local=set()
        for s in row['sources']:
            if not isinstance(s,dict) or set(s)!={'original_pin','kit_pin'}:raise ValueError('Invalid original source mapping')
            original=s['original_pin'];_original_pin(original);api._b4_pin_shape(s['kit_pin'])
            role=original.get('source_role')
            if role not in ORIGINAL_ROLES+('policy_approval',):raise ValueError('Unsupported original source role: '+str(role))
            parts=batch._relative(original['path']).parts
            if len(parts)!=2 or parts[0]!='inputs' or original['path'] in local:raise ValueError('Original source must retain unique inputs/basename')
            local.add(original['path']);originals.append(original)
            _same(s['kit_pin'],dict(path=prefix+original['path'],sha256=original['sha256'],bytes=original['bytes']),'Kit source relocation differs')
            batch._verify(root,s['kit_pin']);expected.add(s['kit_pin']['path'])
        if not any(p['source_role'] in ORIGINAL_ROLES for p in originals):raise ValueError('Missing original article/supplement sources')
        _row_metadata(row,originals);_protocol_metadata(protocol,originals)
        shim=dict(row,source_pins=originals)
        batch._protocol(batch._safe(root,p['path']),shim,numeric_rules=rules)
    batch._bind_split(rows,api._strict_load(root/'split.json'))
    _policy(index,root,protocols,rules,api)
    _same(index['review_gates'],_gates(index,api),'Kit review gates differ')
    api._path_set(expected)
    return expected


def validate(receipt,api):
    if not isinstance(receipt,api.AnnotationKitReceipt):raise ValueError('External AnnotationKitReceipt required')
    path=Path(receipt.path)
    if not path.is_absolute() or path.name!='kit.json':raise ValueError('Absolute own kit.json path required')
    path=api._plain_path(path);root=path.parent
    api._b4_pin_shape(dict(path='kit.json',sha256=receipt.sha256,bytes=receipt.bytes))
    batch._verify(root,dict(path='kit.json',sha256=receipt.sha256,bytes=receipt.bytes))
    data=api._strict_load(path)
    if not isinstance(data,dict) or set(data)!=ROOT_KEYS or data['schema_version']!=VERSION or data['recipe']!=RECIPE or data['method'] not in ('source-first','assisted') or data['analysis_ready'] is not False:raise ValueError('Unknown annotation kit schema/recipe')
    _same(data['limitations'],LIMITATIONS,'Kit limitations differ')
    api._b4_pin_shape(data['protocol_index_pin']);api._b4_pin_shape(data['template_pin'])
    _same(data['protocol_index_pin'],_pin(api,root,'annotation-protocols.json'),'Protocol index binding differs')
    _same(data['template_pin'],_pin(api,root,'annotation-template.json'),'Template binding differs')
    _same(api._strict_load(root/'annotation-template.json'),TEMPLATE,'Annotation template must remain blank')
    if (root/'instructions.md').read_text()!=INSTRUCTIONS:raise ValueError('Annotation instructions differ')
    expected=_recipe(api._strict_load(root/'annotation-protocols.json'),root,api)
    if data['method']=='assisted':
        p=root/'prediction/predictions.json';manifest=api._strict_load(p)
        if not isinstance(manifest,dict) or not isinstance(manifest.get('files'),list):raise ValueError('Invalid assisted frozen prediction')
        expected|={'prediction/predictions.json'}|{'prediction/'+pin['path'] for pin in manifest['files']}
        # This is trusted current replay, never supplied code self-authentication.
        api.validate_predictions(api.PredictionReceipt(str(p),batch.digest(p),p.stat().st_size))
    if not isinstance(data['files'],list):raise ValueError('Invalid kit closed files')
    for pin in data['files']:api._b4_pin_shape(pin);batch._verify(root,pin)
    actual=api._path_set(batch._files(root));listed=api._path_set([p['path'] for p in data['files']])
    if listed!=expected or actual!=expected|{'kit.json'}:raise ValueError('Kit recipe whitelist/closed files differ')
    return dict(validated=True,schema_version=VERSION,method=data['method'],receipt=dict(path=str(path),sha256=receipt.sha256,bytes=receipt.bytes),is_reference=False,scientific_status='pending_human',analysis_ready=False,limitations=LIMITATIONS)


def build(receipt,out,api):
    validated=api.validate_predictions(receipt)  # Entire input freeze BEFORE output.
    root,out=batch._collector_paths(Path(receipt.path).parent,out)
    before=batch._pins(root);index=validated['protocol_index']
    anchor=dict(path='predictions.json',sha256=receipt.sha256,bytes=receipt.bytes)
    batch._verify(root,anchor)
    rules=reference.validate_rules(api._strict_load(batch._verify(root,index['numeric_rules_pin'])))
    approval,declarations=graph.derive_policy(root,validated,rules,api._strict_load)
    _scientific_gates(index['scientific_gates'])
    screen_protocol(api._strict_load(batch._verify(root,index['split_pin'])))
    allowed_metadata={(m['job_id'],m['revision'],m['pin']['sha256']) for m in approval['validated_metadata']}
    rows=[];copies=[]
    for r in index['revisions']:
        jobpath=batch._verify(root,r['job_pin']);job=api._strict_load(jobpath)
        protocol=batch._safe(root,r['protocol_pin']['path']);screen_protocol(api._strict_load(protocol))
        prefix=f"jobs/{r['job_id']}/revisions/{r['revision']}/"
        row={k:copy.deepcopy(job.get(k)) for k in ('job_id','paper_id','paper_doi','revision','split','materials','family_grouping')}
        row.update(protocol_pin=dict(path=prefix+'protocol.json',sha256=r['protocol_pin']['sha256'],bytes=r['protocol_pin']['bytes']),original_protocol_pin=copy.deepcopy(job['protocol_pin']),sources=[],missing_materials=copy.deepcopy(r['missing_materials']),publication_completeness=r['publication_completeness'],scientific_status='pending_human',analysis_ready=False)
        copies.append((protocol,row['protocol_pin']))
        for p in job['source_pins']:
            role=p.get('source_role')
            valid=role in ORIGINAL_ROLES or role=='policy_approval' and (r['job_id'],r['revision'],p['sha256']) in allowed_metadata
            if not valid:raise ValueError('Unsupported original source role (derived/AI sources are never relabelled): '+str(role))
            mapped=dict(path=prefix+p['path'],sha256=p['sha256'],bytes=p['bytes'])
            row['sources'].append(dict(original_pin=copy.deepcopy(p),kit_pin=mapped));copies.append((batch._verify(jobpath.parent,p),mapped))
        _row_metadata(row,[s['original_pin'] for s in row['sources']]);_protocol_metadata(api._strict_load(protocol),[s['original_pin'] for s in row['sources']])
        rows.append(row)
    clocks=[api._strict_load(root/'run/manifest.json')['initialized_at']]
    for a in validated['history']['attempts']:clocks.append(api._strict_load(batch._verify(root,a['claim_pin']))['claimed_at'])
    with batch._new_output(out) as stage:
        for method in ('source-first','assisted'):
            dest=stage/method;dest.mkdir()
            for source,pin in copies:
                target=batch._safe(dest,pin['path'],file=False);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);batch._verify(dest,pin)
            for key,name in (('split_pin','split.json'),('numeric_rules_pin','numeric-rules.json')):shutil.copyfile(batch._verify(root,index[key]),dest/name)
            local=dict(schema_version=INDEX,split_pin=_pin(api,dest,'split.json'),numeric_rules_pin=_pin(api,dest,'numeric-rules.json'),revisions=rows,scientific_gates=copy.deepcopy(index['scientific_gates']),policy_before=min(clocks,key=batch._utc) if allowed_metadata else None,analysis_ready=False)
            local['review_gates']=_gates(local,api)
            batch._write(dest/'annotation-protocols.json',local);batch._write(dest/'annotation-template.json',TEMPLATE);(dest/'instructions.md').write_text(INSTRUCTIONS)
            _recipe(local,dest,api)
            if method=='assisted':
                shutil.copytree(root,dest/'prediction')
                batch._verify(dest/'prediction',anchor)
            batch._write(dest/'kit.json',dict(schema_version=VERSION,recipe=RECIPE,method=method,protocol_index_pin=_pin(api,dest,'annotation-protocols.json'),template_pin=_pin(api,dest,'annotation-template.json'),files=batch._pins(dest),limitations=LIMITATIONS,analysis_ready=False))
            validate(_receipt(api,dest),api)
        batch._verify(root,anchor)
        if before!=batch._pins(root):raise ValueError('Prediction input changed during kit preparation')
        controller=dict(schema_version='annotation-kits-controller/1',prediction=dict(path=str(Path(receipt.path)),sha256=receipt.sha256,bytes=receipt.bytes),source_first=_pin(api,stage,'source-first/kit.json'),assisted=_pin(api,stage,'assisted/kit.json'),freeze_validation=dict(full_integrity_replayed=True,geometry_scoring_performed=False,scientific_accuracy_evaluated=False),analysis_ready=False)
        batch._write(stage/'controller.json',controller);p=_pin(api,stage,'controller.json')
    return api.AnnotationKitsReceipt(str(out/'controller.json'),p['sha256'],p['bytes'])
