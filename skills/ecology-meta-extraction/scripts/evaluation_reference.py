"""Strict external reference declarations and deterministic scoped comparisons.

This module checks bytes/declarations, never authenticates actual people. Synthetic
fixtures are software evidence only. No source label creates a canonical identity.
"""
from decimal import Decimal, InvalidOperation, localcontext
import re

import batch_jobs as batch
from evaluation_context import shape, text, array, pin_shape

NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
CONTEXT = ('paper_id','protocol_sha256','study_id','experiment_id','group_id','shared_control_id','timepoint','outcome','stratum','field')
ORIGINS = {'author_direct','raw_observation','secondary_model_or_meta','digitized_estimate','researcher_interpretation','unknown','not_applicable'}
METRICS = ('extraction_precision','extraction_recall','author_direct_decimal_exact','role_correct','unit_correct','n_tier_correct','source_correct','origin_correct','unknown_preservation','human_review_fraction')
RULE_KEYS = {'schema_version','version','frozen_at','freeze_scope','author_direct','display_rounding','aliases','numeric_tolerance','unit_conversion','raw_aggregation','sd_se_conversion','graph_numeric_evaluation','graph_tolerance','actual_human_approval','scientific_approval_status','metrics_status','reference_status','change_rule'}


def decimal(value):
    if not isinstance(value,str) or not NUMBER.fullmatch(value):return None
    try:
        number=Decimal(value)
        return number if number.is_finite() else None
    except InvalidOperation:return None


def validate_rules(rules):
    shape(rules,RULE_KEYS,'numeric-rules/1')
    if rules['schema_version'] not in ('numeric-rules/1','numeric-rules/2'):raise ValueError('Unsupported frozen numeric rules version')
    for name in ('version','freeze_scope','change_rule'):text(rules[name],'numeric '+name)
    batch._utc(rules['frozen_at'])
    expected=dict(author_direct='Decimal_exact',display_rounding=None,aliases=[],numeric_tolerance=None,
                  unit_conversion=False,raw_aggregation=False,sd_se_conversion=False,
                  graph_numeric_evaluation='disabled_pending_actual_human_pre_view_approval',graph_tolerance=None,
                  actual_human_approval=None,scientific_approval_status='pending_H',metrics_status='not_evaluable',reference_status='pending_human')
    if rules['schema_version']=='numeric-rules/2':
        from evaluation_graph import nonnegative, sha
        expected.pop('graph_tolerance');expected.pop('actual_human_approval')
        expected['graph_numeric_evaluation']='enabled_actual_human_pre_view_approval'
        tolerance=rules['graph_tolerance']
        shape(tolerance,('schema_version','adapter','metric','absolute_range_lexical','approved_policy_sha256'),'actual graph tolerance')
        if tolerance['schema_version']!='graph-range-policy/2' or tolerance['adapter']!='current-raster-y-mean/1' or tolerance['metric']!='absolute_y_read_off_error':raise ValueError('Unsupported actual graph tolerance')
        nonnegative(tolerance['absolute_range_lexical']);sha(tolerance['approved_policy_sha256'])
        approval=rules['actual_human_approval']
        shape(approval,('schema_version','approval_record_source_pin','approved_policy_sha256','approved_at','method','prediction_exposure','reference_exposure'),'actual graph approval binding')
        if approval['schema_version']!='graph-human-approval-binding/1' or approval['method']!='external_source_first_policy_approval' or approval['prediction_exposure']!='none_declared' or approval['reference_exposure']!='none_declared':raise ValueError('Invalid actual approval exposure/method')
        pin_shape(approval['approval_record_source_pin']);sha(approval['approved_policy_sha256']);batch._utc(approval['approved_at'])
        if approval['approved_policy_sha256']!=tolerance['approved_policy_sha256']:raise ValueError('Actual approval/range policy SHA mismatch')
    for name,value in expected.items():
        if batch.canonical(rules[name])!=batch.canonical(value):raise ValueError('Unsupported or unapproved frozen numeric rule: '+name)
    return rules


def atom(value,where='atom'):
    shape(value,('state','value'),where)
    if value['state']=='known':text(value['value'],where+' value')
    elif value['state'] not in ('unknown','not_applicable') or value['value'] is not None:raise ValueError('Invalid '+where+' state/value')


def context(value):
    shape(value,CONTEXT,'full reference context')
    for name in CONTEXT:atom(value[name],'context '+name)
    if value['protocol_sha256']['state']=='known' and not batch.SHA.fullmatch(value['protocol_sha256']['value']):raise ValueError('Invalid context protocol SHA')


def context_key(value):
    if any(value.get(k,{}).get('state') not in ('known','not_applicable') for k in CONTEXT):return None
    return tuple((value[k]['state'],value[k]['value']) for k in CONTEXT)


def metric(numerator=0,denominator=0,reasons=(), *, eligible=True):
    if not eligible:return dict(numerator=0,denominator=0,value=None,status='not_evaluable',reasons=list(reasons))
    return dict(numerator=numerator,denominator=denominator,value=numerator/denominator if denominator else None,
                status='evaluable' if denominator else 'not_evaluable',reasons=list(reasons) if denominator else list(reasons)+['No eligible denominator.'])


def _strings(values,where):
    for value in array(values,where):text(value,where)


def _locator(value, *, graph_mode=False):
    if not isinstance(value,dict):raise ValueError('Invalid physical reference locator')
    if graph_mode and value.get('kind')=='image_panel':
        shape(value,('kind','figure','panel'),'reviewed raster panel locator');text(value['figure'],'reviewed figure');text(value['panel'],'reviewed panel');return
    keys={'docx_block':{'kind','body_child_index'},'docx_cell':{'kind','table','row','physical_cell'},
          'delimited_cell':{'kind','record','physical_cell'},'xlsx_cell':{'kind','sheet_id','cell','value_source'},
          'pdf':{'kind','page','line_start','line_end'}}
    if value.get('kind') not in keys or set(value)!=keys[value['kind']]:raise ValueError('Unsupported physical reference locator')
    for key,item in value.items():
        if key=='kind':continue
        if key in ('sheet_id','cell','value_source'):text(item,'locator '+key)
        elif type(item) is not int or item<1:raise ValueError('Invalid locator coordinate')
    if value['kind']=='pdf' and value['line_end']<value['line_start']:raise ValueError('Invalid PDF line interval')


def load_reference(path,root,protocol_index,strict_load,path_set, *, graph_mode=False):
    """Strict closed local input. Called only after predictive replay/context/rules."""
    manifest=strict_load(path)
    shape(manifest,('schema_version','synthetic','reference_kind','created_at','human_gold','protocol_index_pin','source_pins','record_pins','external_record_pins','graph_reference_pins','annotators','record_origin','method','coverage','adjudication','review_status','files','limitations','analysis_ready'),'reference manifest')
    if manifest['schema_version']!='extraction-reference/1' or type(manifest['synthetic']) is not bool or type(manifest['human_gold']) is not bool or manifest['analysis_ready'] is not False:raise ValueError('Unsupported reference schema/flags')
    kinds={'independent_human_reference','single_reviewer_reference','assisted_audit_reference','synthetic','ai_only','absent'}
    if manifest['reference_kind'] not in kinds:raise ValueError('Unsupported reference kind')
    batch._utc(manifest['created_at']);_strings(manifest['limitations'],'reference limitations')
    files=array(manifest['files'],'reference files');names=[]
    for pin in files:pin_shape(pin);names.append(pin['path'])
    if path.name in names or path_set(names)!=(path_set(batch._files(root))-{path.name}):raise ValueError('Reference closed file inventory differs')
    for pin in files:batch._verify(root,pin)
    by_path={p['path']:p for p in files}
    used=set()
    def checked(pin):
        pin_shape(pin)
        if by_path.get(pin['path'])!=pin:raise ValueError('Reference pin not in exact file closure')
        used.add(pin['path']);return batch._verify(root,pin)
    def pins(values):
        values=array(values,'reference pins');seen=set()
        for pin in values:
            checked(pin)
            if pin['path'] in seen:raise ValueError('Duplicate reference pin')
            seen.add(pin['path'])
        return values
    index_path=checked(manifest['protocol_index_pin'])
    if batch.canonical(strict_load(index_path))!=batch.canonical(protocol_index):raise ValueError('Reference protocol index differs from sealed per-job bindings')
    sources=pins(manifest['source_pins']);source_shas={p['sha256'] for p in sources}
    frozen_sources={p['sha256'] for r in protocol_index['revisions'] for p in r['source_pins']}
    if not source_shas<=frozen_sources:raise ValueError('Reference source is outside frozen source inventory')
    external=pins(manifest['external_record_pins']);external_by_path={p['path']:p for p in external}
    def external_pins(values):
        for pin in pins(values):
            if external_by_path.get(pin['path'])!=pin:raise ValueError('Undeclared external annotator record')
    actors={}
    for actor in array(manifest['annotators'],'annotators'):
        shape(actor,('annotator_id','actor_kind','external_record_pins','declared_identity'),'annotator')
        aid=text(actor['annotator_id'],'annotator ID');text(actor['declared_identity'],'declared identity')
        if aid in actors or actor['actor_kind'] not in ('human','ai','synthetic'):raise ValueError('Invalid/duplicate annotator')
        external_pins(actor['external_record_pins']);actors[aid]=actor
    method=manifest['method'];shape(method,('mode','review_method','input_material_pins','prediction_exposure','exposure_sequence','limitations'),'reference method')
    if method['mode'] not in ('source_first','assisted') or method['prediction_exposure'] not in ('none_declared','exposed','unknown'):raise ValueError('Invalid method/exposure')
    text(method['review_method'],'review method');pins(method['input_material_pins']);_strings(method['limitations'],'method limitations')
    required_materials={p['path'] for p in sources}|{manifest['protocol_index_pin']['path']}
    if not required_materials<={p['path'] for p in method['input_material_pins']}:raise ValueError('Reference method must bind reviewed original sources and protocol index')
    for event in array(method['exposure_sequence'],'exposure sequence'):
        shape(event,('event','at','evidence_pin'),'exposure event');text(event['event'],'exposure event')
        if event['at'] is not None:batch._utc(event['at'])
        if event['evidence_pin'] is not None:checked(event['evidence_pin'])
    def adjudication(value):
        shape(value,('status','method','external_record_pins','limitations'),'adjudication')
        if value['status'] not in ('not_needed_single_reviewer','resolved','unresolved','not_applicable'):raise ValueError('Invalid adjudication status')
        text(value['method'],'adjudication method');external_pins(value['external_record_pins']);_strings(value['limitations'],'adjudication limitations')
    adjudication(manifest['adjudication'])
    statuses=('reviewed','partially_reviewed','unreviewed','unresolved')
    if manifest['review_status'] not in statuses:raise ValueError('Invalid reference review status')
    synthetic=manifest['reference_kind']=='synthetic'
    human_kind=manifest['reference_kind'] in ('independent_human_reference','single_reviewer_reference','assisted_audit_reference')
    if synthetic:
        if manifest['synthetic'] is not True or manifest['human_gold'] is not False or manifest['record_origin']!='synthetic_fixture' or any(a['actor_kind']!='synthetic' for a in actors.values()):raise ValueError('Synthetic reference cannot assert human provenance')
    elif manifest['synthetic'] is not False:raise ValueError('Synthetic flag/kind mismatch')
    if manifest['reference_kind'] in ('ai_only','absent') and manifest['human_gold'] is not False:raise ValueError('AI/absent reference is not human gold')
    if human_kind and (manifest['record_origin']!='external_human_record' or not actors or any(a['actor_kind']!='human' for a in actors.values())):raise ValueError('Human reference requires actual external human actors/records')
    if manifest['reference_kind']=='single_reviewer_reference' and (not manifest['limitations'] or not method['limitations']):raise ValueError('Single actual reviewer requires explicit limitations')
    if manifest['record_origin'] not in ('external_human_record','ai_output','synthetic_fixture','absent'):raise ValueError('Invalid record origin')
    human_records={}
    if human_kind:
        for pin in external:
            record=strict_load(checked(pin))
            shape(record,('schema_version','record_id','annotator_id','kind','started_at','completed_at','prediction_exposure','input_material_pins','scope_ids','reference_record_ids','independent_of'),'external human record')
            if record['schema_version']!='external-human-annotation/1' or record['kind'] not in ('source_first_read','completed_review','resolution') or record['annotator_id'] not in actors:raise ValueError('Invalid actual human record declaration')
            text(record['record_id'],'external record ID');batch._utc(record['started_at']);batch._utc(record['completed_at'])
            if batch._utc(record['completed_at'])<batch._utc(record['started_at']) or record['prediction_exposure'] not in ('none_declared','exposed','unknown'):raise ValueError('Invalid human completion/exposure')
            pins(record['input_material_pins']);_strings(record['scope_ids'],'human scope IDs');_strings(record['reference_record_ids'],'human reference IDs');_strings(record['independent_of'],'independent reader IDs')
            if not required_materials<={p['path'] for p in record['input_material_pins']}:raise ValueError('Actual human record lacks original source/protocol material pins')
            if pin not in actors[record['annotator_id']]['external_record_pins']:raise ValueError('External record not bound to declared actor')
            if any(r['record_id']==record['record_id'] for r in human_records.values()):raise ValueError('Duplicate external human record identity')
            human_records[pin['path']]=record
    eligible_human=human_kind and manifest['review_status'] in ('reviewed','partially_reviewed')
    label=manifest['reference_kind'];eligibility_reasons=[]
    exposed=method['mode']=='assisted' or method['prediction_exposure']!='none_declared' or any(r['prediction_exposure']!='none_declared' for r in human_records.values())
    if human_kind and exposed:label='assisted_audit_reference'
    if manifest['reference_kind']=='independent_human_reference' and not exposed:
        readers={r['annotator_id'] for r in human_records.values() if r['kind']=='source_first_read' and r['prediction_exposure']=='none_declared'}
        independent=all(any(r['annotator_id']==aid and readers-{aid}<=set(r['independent_of']) for r in human_records.values() if r['kind']=='source_first_read') for aid in readers)
        if len(readers)<2 or not independent:eligible_human=False;eligibility_reasons.append('Two actual independent source-first reader records required.')
        if manifest['adjudication']['status'] not in ('resolved','unresolved'):eligible_human=False;eligibility_reasons.append('Resolution or retained field disagreement required.')
    if human_kind and not human_records:eligible_human=False;eligibility_reasons.append('No completed external human records.')
    scopes={};scope_coverage=set()
    for scope in array(manifest['coverage'],'reference coverage'):
        shape(scope,('scope_id','paper_id','protocol_sha256','split','field','reviewed_sources','missing_materials','completeness','enumerated_contexts','reviewed_absence_contexts','review_status','external_record_pins'),'coverage scope')
        sid=text(scope['scope_id'],'scope ID')
        if sid in scopes:raise ValueError('Duplicate coverage scope')
        for name in ('paper_id','protocol_sha256','field'):text(scope[name],'scope '+name)
        if scope['split'] not in ('dev','heldout') or scope['completeness'] not in ('exhaustive_within_material_scope','enumerated_targets_only') or scope['review_status'] not in ('reviewed','unreviewed','unresolved'):raise ValueError('Invalid coverage declaration')
        revisions=[r for r in protocol_index['revisions'] if r['paper_id']==scope['paper_id'] and r['protocol_pin']['sha256']==scope['protocol_sha256'] and r['split']==scope['split']]
        if not revisions:raise ValueError('Scope lacks frozen paper/protocol/split binding')
        own_sources={p['sha256'] for r in revisions for p in r['source_pins']}
        materials=set()
        for material in array(scope['reviewed_sources'],'reviewed sources'):
            shape(material,('source_sha256','locators'),'reviewed material')
            if material['source_sha256'] not in source_shas&own_sources:raise ValueError('Scope source is not exact own frozen input')
            for locator in array(material['locators'],'reviewed locators'):
                _locator(locator,graph_mode=graph_mode);key=(material['source_sha256'],batch.canonical(locator))
                if key in materials:raise ValueError('Duplicate reviewed source locator')
                materials.add(key)
        if not materials:raise ValueError('Coverage requires exact reviewed materials/locators')
        external_pins(scope['external_record_pins']);_strings(scope['missing_materials'],'missing materials')
        contexts=[]
        for name in ('enumerated_contexts','reviewed_absence_contexts'):
            for value in array(scope[name],name):
                context(value)
                if not _scope_identity(scope,value):raise ValueError('Enumerated context outside declared scope')
                key=context_key(value)
                if key is None:raise ValueError('Enumerated scope context must be resolved, never unknown wildcard')
                if key in contexts:raise ValueError('Duplicate enumerated/absence context')
                contexts.append(key)
        for other in scopes.values():
            if tuple(scope[k] for k in ('paper_id','protocol_sha256','split','field'))!=tuple(other[k] for k in ('paper_id','protocol_sha256','split','field')):continue
            overlap=materials&other['_materials']
            if set(contexts)&other['_contexts'] or overlap and 'exhaustive_within_material_scope' in (scope['completeness'],other['completeness']):raise ValueError('Ambiguous overlapping reference coverage scopes')
        scope['_materials']=materials;scope['_contexts']=set(contexts);scopes[sid]=scope
    records=[];ids=set();known_targets=set()
    for pin in pins(manifest['record_pins']):
        doc=strict_load(checked(pin));shape(doc,('schema_version','synthetic','records','analysis_ready'),'reference records')
        if doc['schema_version']!='extraction-reference-records/1' or doc['synthetic'] is not synthetic or doc['analysis_ready'] is not False:raise ValueError('Invalid reference records schema/flags')
        for record in array(doc['records'],'reference records'):
            shape(record,('record_id','scope_id','context','value_status','lexical','source_reported_label','origin','role','plus_minus_role','unit','n_assertions','source','annotator_ids','external_record_pins','review_status','adjudication','notes'),'reference field')
            rid=text(record['record_id'],'reference record ID')
            if rid in ids:raise ValueError('Duplicate reference record ID')
            ids.add(rid);context(record['context']);scope=scopes.get(record['scope_id'])
            if scope is None or not _scope_identity(scope,record['context']):raise ValueError('Reference record outside scope')
            if record['value_status'] not in ('known','unknown','missing','not_applicable','unresolved') or record['origin'] not in ORIGINS:raise ValueError('Invalid reference state/origin')
            if record['value_status']=='known' and decimal(record['lexical']) is None:raise ValueError('Known reference value must be finite whole lexical Decimal')
            if record['value_status']!='known' and record['lexical'] is not None:raise ValueError('Nonknown reference value must be null')
            if record['source_reported_label'] is not None:text(record['source_reported_label'],'source label')
            for name in ('role','plus_minus_role','unit'):atom(record[name],name)
            tiers=set()
            for n in array(record['n_assertions'],'n assertions'):
                shape(n,('state','tier','lexical','counting_unit','scope'),'reference n')
                if n['tier'] not in ('design_n','sampled_n','analysed_n') or n['tier'] in tiers:raise ValueError('Unknown/duplicate reference n tier')
                tiers.add(n['tier'])
                if n['state']=='known':
                    number=decimal(n['lexical'])
                    if number is None or number<=0 or number!=number.to_integral_value():raise ValueError('Invalid reference n count')
                elif n['state'] not in ('unknown','not_applicable') or n['lexical'] is not None:raise ValueError('Invalid reference n state')
                atom(n['counting_unit'],'n counting unit');atom(n['scope'],'n scope')
            source=record['source'];shape(source,('source_sha256','locator'),'reference source');_locator(source['locator'])
            if (source['source_sha256'],batch.canonical(source['locator'])) not in scope['_materials']:raise ValueError('Reference source locator outside reviewed material scope')
            _strings(record['annotator_ids'],'record annotator IDs')
            if any(a not in actors for a in record['annotator_ids']):raise ValueError('Unknown record annotator')
            external_pins(record['external_record_pins']);adjudication(record['adjudication']);_strings(record['notes'],'reference notes')
            if record['review_status'] not in ('reviewed','unreviewed','unresolved'):raise ValueError('Invalid record review status')
            key=context_key(record['context'])
            if scope['completeness']=='enumerated_targets_only' and key is not None and key not in scope['_contexts']:raise ValueError('Reference target not explicitly enumerated')
            if record['value_status']=='missing' and key not in {context_key(c) for c in scope['reviewed_absence_contexts']}:raise ValueError('Missing reference requires explicit source-reviewed absence')
            if key is not None and key in known_targets:raise ValueError('Duplicate reference target requires explicit unresolved adjudication, not favorable choice')
            if key is not None:known_targets.add(key)
            linked={p['path'] for p in record['external_record_pins']}
            record['_human_completed']=eligible_human and bool(linked) and all(any(rid in r['reference_record_ids'] and record['scope_id'] in r['scope_ids'] for path,r in human_records.items() if r['annotator_id']==aid and path in linked) for aid in record['annotator_ids']) and bool(record['annotator_ids'])
            if label=='independent_human_reference' and record['value_status']!='unresolved':
                resolutions={p['path'] for p in record['adjudication']['external_record_pins']}
                record['_human_completed']=record['_human_completed'] and len(set(record['annotator_ids']))>=2 and record['adjudication']['status']=='resolved' and any(r['kind']=='resolution' and rid in r['reference_record_ids'] and record['scope_id'] in r['scope_ids'] for path,r in human_records.items() if path in resolutions)
            records.append(record)
    graph_docs=[]
    for pin in pins(manifest['graph_reference_pins']):
        doc=strict_load(checked(pin))
        if graph_mode and doc.get('schema_version')=='graph-y-reference-points/1':
            validate_y_graph_document(doc,synthetic,checked,external_pins,actors,protocol_index['numeric_rules_pin'],scopes,adjudication,eligible_human,label,human_records,strict_load,sources)
        else:validate_graph_document(doc,synthetic,checked,external_pins,actors,protocol_index['numeric_rules_pin'])
        graph_docs.append(doc)
    if used!=set(by_path):raise ValueError('Reference has unowned files')
    if eligible_human and not completed_support(records,graph_docs,allow_graph=graph_mode):
        eligible_human=False;eligibility_reasons.append('No field bound to actual completed external review/resolution records.')
    return dict(manifest=manifest,records=records,scopes=scopes,eligible_human=eligible_human,label=label,synthetic=synthetic,
                eligibility_reasons=eligibility_reasons,graphs=graph_docs,human_records=human_records)


def _scope_identity(scope,value):
    return all(value[k]['state']=='known' and value[k]['value']==scope[k] for k in ('paper_id','protocol_sha256','field'))


def _material(row,scope):
    locators=row.get('field_physical_locators',[]) if _reported(row) else row['physical_locators']
    return any((row['source_sha256'],batch.canonical(e.get('ref',e))) in scope['_materials'] for e in locators)


def _property_known(record,name):
    if name=='role_correct':return record['role']['state']!='unknown' or record['plus_minus_role']['state']!='unknown'
    if name=='unit_correct':return record['unit']['state']!='unknown'
    if name=='origin_correct':return record['origin']!='unknown'
    if name=='source_correct':return True
    if name=='n_tier_correct':return any(n['state']!='unknown' and n['counting_unit']['state']!='unknown' and n['scope']['state']!='unknown' for n in record['n_assertions'])


def _atom_equal(pred,ref):
    return pred.get('state')==ref['state'] and pred.get('value')==ref['value'] and ref['state']!='unknown'


def _property_equal(row,record,name):
    if name=='role_correct':return all(_atom_equal(row.get(p,{}),record[r]) for p,r in (('statistical_role','role'),('plus_minus_role','plus_minus_role')) if record[r]['state']!='unknown')
    if name=='unit_correct':return _atom_equal(row['unit'],record['unit'])
    if name=='origin_correct':return row['origin']==record['origin']
    if name=='source_correct':return row['source_sha256']==record['source']['source_sha256'] and any(e.get('ref',e)==record['source']['locator'] for e in row.get('field_physical_locators',[]))
    if name=='n_tier_correct':
        for ref in record['n_assertions']:
            if ref['state']=='unknown' or ref['counting_unit']['state']=='unknown' or ref['scope']['state']=='unknown':continue
            pred=row.get('count_assertions',{}).get(ref['tier'],{})
            if ref['state']=='not_applicable':
                if pred.get('original_value_status')!='not_applicable':return False
            elif pred.get('original_value_status')!='reported' or decimal(pred.get('lexical')) is None or decimal(pred['lexical'])!=decimal(ref['lexical']):return False
            for name in ('counting_unit','scope'):
                state='not_applicable' if pred.get('original_value_status')=='not_applicable' else 'known' if pred.get(name) else 'unknown'
                if not _atom_equal(dict(state=state,value=pred.get(name)),ref[name]):return False
        return True


def _strict_eligible(record):
    resolved=all(record[n]['state']!='unknown' for n in ('role','plus_minus_role','unit'))
    counts=bool(record['n_assertions']) and all(n['state']!='unknown' and n['counting_unit']['state']!='unknown' and n['scope']['state']!='unknown' for n in record['n_assertions'])
    return record['value_status']=='known' and record['origin']=='author_direct' and resolved and counts


def _reported(row):
    return row['assertion_state']=='known' and row['field'] in ('mean','central','sd','se','plus_minus','n','design_n','sampled_n','analysed_n')


def compare(rows,reference):
    """Full-context stable one-to-one pairing precedes every value comparison."""
    human=reference['eligible_human'];synthetic=reference['synthetic'];scorable=human or synthetic
    records=reference['records'];scopes=reference['scopes'];events=[];pairs=[];coverage=[]
    scoped_predictions={sid:[] for sid in scopes};unlabelled=[]
    for row in rows:
        possible=[]
        for sid,scope in scopes.items():
            if scope['review_status']!='reviewed' or not _scope_identity(scope,row['effective_context']) or row['split']!=scope['split']:continue
            key=context_key(row['effective_context'])
            labelled=any(context_key(r['context'])==key and key is not None for r in records if r['scope_id']==sid)
            absence=key is not None and key in {context_key(c) for c in scope['reviewed_absence_contexts']}
            in_material=scope['completeness']=='exhaustive_within_material_scope' and _material(row,scope)
            if labelled or absence or in_material:possible.append(sid)
        if len(possible)>1:raise ValueError('Prediction intersects ambiguous coverage scopes')
        if possible:scoped_predictions[possible[0]].append(row)
        else:unlabelled.append(row['claim_key'])
    for sid,scope in scopes.items():
        preds=scoped_predictions[sid];refs=[r for r in records if r['scope_id']==sid]
        events.append(dict(paper_id=scope['paper_id'],protocol_sha256=scope['protocol_sha256'],split=scope['split'],field=scope['field'],counts={n:[0,0] for n in METRICS}))
        eligible_refs=[r for r in refs if r['review_status']=='reviewed' and (synthetic or r['_human_completed'])] if scorable and scope['review_status']=='reviewed' else []
        unresolved_context=any(context_key(r['context']) is None for r in refs)
        predgroups={};refgroups={}
        for pred in preds:
            key=context_key(pred['effective_context'])
            if key is not None:predgroups.setdefault(key,[]).append(pred)
        for ref in eligible_refs:
            key=context_key(ref['context'])
            if key is not None:refgroups.setdefault(key,[]).append(ref)
        paired={};used=set()
        for key,group in predgroups.items():
            ordered=sorted(group,key=lambda p:(p['representative_pointer']['artifact_pin']['sha256'],p['representative_pointer']['json_pointer'],p['job_id'],p['revision'],p['attempt_id']))
            for pred,ref in zip(ordered,sorted(refgroups.get(key,[]),key=lambda r:r['record_id'])):
                paired[tuple(pred['claim_key'])]=ref;used.add(ref['record_id']);pairs.append(dict(claim_key=pred['claim_key'],reference_record_id=ref['record_id'],scope_id=sid,
                    prediction_lexical=pred['lexical'],reference_lexical=ref['lexical'],prediction_record_role=pred.get('role'),prediction_statistical_role=pred.get('statistical_role'),reference_statistical_role=ref['role']))
        strict_ids={r['record_id'] for r in eligible_refs if context_key(r['context']) is not None and _strict_eligible(r)}
        strict_correct=set()
        for pred in preds:
            ref=paired.get(tuple(pred['claim_key']));counts={n:[0,0] for n in METRICS}
            numeric_ok=False;strict=False
            if ref:
                if ref['value_status']=='known' and ref['origin']=='author_direct':
                    numeric_ok=pred['assertion_state']=='known' and pred['origin']=='author_direct' and decimal(pred['lexical']) is not None and decimal(pred['lexical'])==decimal(ref['lexical'])
                    counts['author_direct_decimal_exact']=[int(numeric_ok),1]
                for name in ('role_correct','unit_correct','n_tier_correct','source_correct','origin_correct'):
                    if _property_known(ref,name):counts[name]=[int(_property_equal(pred,ref,name)),1]
                strict=ref['record_id'] in strict_ids and numeric_ok and not pred['context_blockers'] and all(_property_equal(pred,ref,name) for name in ('role_correct','unit_correct','n_tier_correct','source_correct','origin_correct'))
                if strict:strict_correct.add(ref['record_id'])
            # Unknown required reference semantics cannot become false positives.
            related=[r for r in refs if context_key(r['context']) is not None and context_key(r['context'])==context_key(pred['effective_context'])]
            ref_ineligible=any(r not in eligible_refs or r['value_status'] in ('known','unresolved') and r['record_id'] not in strict_ids for r in related)
            if scorable and not unresolved_context and _reported(pred) and not ref_ineligible:counts['extraction_precision']=[int(strict),1]
            events.append(dict(paper_id=scope['paper_id'],protocol_sha256=scope['protocol_sha256'],split=scope['split'],field=scope['field'],counts=counts))
        for ref in eligible_refs:
            counts={n:[0,0] for n in METRICS}
            if ref['record_id'] in strict_ids:counts['extraction_recall']=[int(ref['record_id'] in strict_correct),1]
            if ref['value_status']=='unknown' and context_key(ref['context']) is not None:
                pred=next((p for p in preds if paired.get(tuple(p['claim_key']),{}).get('record_id')==ref['record_id']),None)
                preserved=pred is not None and pred['assertion_state'] in ('unknown','unresolved','unreadable') and decimal(pred['lexical']) is None
                counts['unknown_preservation']=[int(preserved),1]
            events.append(dict(paper_id=scope['paper_id'],protocol_sha256=scope['protocol_sha256'],split=scope['split'],field=scope['field'],counts=counts))
        coverage.append(dict(scope_id=sid,predictions=len(preds),reference_records=len(refs),eligible_reference_records=len(eligible_refs),paired=len(used),known_targets=len(strict_ids),
                             missed_strict_targets=len(strict_ids-strict_correct),absent_known_targets=len(strict_ids-used),extra_predictions=len(preds)-len(used),
                             reference_states={state:sum(r['value_status']==state for r in refs) for state in ('known','unknown','missing','not_applicable','unresolved')},
                             unresolved_context=unresolved_context,completeness=scope['completeness']))
    # Human review is actual completed external review, irrespective of correctness.
    if human:
        covered={tuple(p['claim_key']) for p in pairs if next(r for r in records if r['record_id']==p['reference_record_id'])['_human_completed']}
        for row in rows:
            counts={n:[0,0] for n in METRICS};counts['human_review_fraction']=[int(tuple(row['claim_key']) in covered),1]
            events.append(dict(paper_id=row['paper_id'],protocol_sha256=row['effective_context']['protocol_sha256']['value'],split=row['split'],field=row['field'],counts=counts))
    strata=partitions(events)
    return dict(strata=strata,matching=dict(paired=len(pairs),pairs=pairs,coverage=coverage,unlabelled_claim_keys=unlabelled,
                 identity_rule='full_context_before_values; stable artifact/pointer/job/revision/attempt order; one_to_one',duplicates_preserved=True))


def partitions(events):
    groups={}
    axes={'atomic':('paper_id','protocol_sha256','split','field'),'field':('field',),'paper':('paper_id',),'protocol':('protocol_sha256',),'split':('split',)}
    for event in events:
        for partition,fields in axes.items():
            key=(partition,tuple(event[f] for f in fields));group=groups.setdefault(key,dict(partition=partition,**{n:event[n] if n in fields else None for n in ('paper_id','protocol_sha256','split','field')},counts={n:[0,0] for n in METRICS}))
            for name,pair in event['counts'].items():
                group['counts'][name][0]+=pair[0];group['counts'][name][1]+=pair[1]
    result=[]
    for key,group in sorted(groups.items(),key=lambda pair:repr(pair[0])):
        group['metrics']={name:metric(*pair) for name,pair in group.pop('counts').items()}
        # Cross-protocol summaries remain labelled support, never pooled accuracy.
        protocols={e['protocol_sha256'] for e in events if all(group[n] is None or e[n]==group[n] for n in ('paper_id','protocol_sha256','split','field'))}
        if group['partition']!='atomic' and len(protocols)>1:
            group['metrics']={n:metric(reasons=['Heterogeneous protocols: use atomic/protocol strata.'],eligible=False) for n in METRICS}
        result.append(group)
    return result


def validate_graph_document(doc,synthetic,checked,external_pins,actors,rules_pin):
    shape(doc,('schema_version','synthetic','points','analysis_ready'),'graph reference points')
    if doc['schema_version']!='graph-reference-points/1' or doc['synthetic'] is not synthetic or doc['analysis_ready'] is not False:raise ValueError('Invalid graph reference schema/flags')
    ids=set()
    for point in array(doc['points'],'graph points'):
        shape(point,('point_id','context','source_image_pin','figure','panel','x_lexical','y_lexical','axis_x','axis_y','role','unit_x','unit_y','frozen_rule_document_pin','frozen_rule_json_pointer','approval_record_pin','external_record_pins','annotator_ids','review_status'),'graph point')
        pid=text(point['point_id'],'graph point ID')
        if pid in ids:raise ValueError('Duplicate graph point ID')
        ids.add(pid);context(point['context'])
        for name in ('figure','panel','frozen_rule_json_pointer'):
            if point[name] is not None:text(point[name],name)
        for name in ('source_image_pin','frozen_rule_document_pin','approval_record_pin'):
            if point[name] is not None:checked(point[name])
        if point['frozen_rule_document_pin'] is not None and any(point['frozen_rule_document_pin'][k]!=rules_pin[k] for k in ('sha256','bytes')):raise ValueError('Graph rule document is not the exact frozen numeric rules')
        if point['frozen_rule_json_pointer'] is not None and point['frozen_rule_json_pointer']!='/graph_tolerance':raise ValueError('Unsupported graph frozen rule pointer')
        if point['approval_record_pin'] is not None:external_pins([point['approval_record_pin']])
        external_pins(point['external_record_pins']);_strings(point['annotator_ids'],'graph annotators')
        if any(a not in actors for a in point['annotator_ids']):raise ValueError('Unknown graph annotator')
        for name in ('role','unit_x','unit_y'):atom(point[name],name)
        if any(point[name] not in ('linear','unknown',None) for name in ('axis_x','axis_y')):raise ValueError('Unsupported declared graph axis version')
        if any(point[name] is not None and decimal(point[name]) is None for name in ('x_lexical','y_lexical')):raise ValueError('Invalid finite graph reference point lexical')
        if point['review_status'] not in ('reviewed','unreviewed','unresolved'):raise ValueError('Invalid graph review status')


def synthetic_graph_error(prediction,reference,absolute_range):
    """Pure Decimal kernel; never substitutes for actual image/approval provenance."""
    p,r,t=(decimal(v) for v in (prediction,reference,absolute_range))
    if p is None or r is None or t is None or t<0:raise ValueError('Invalid finite graph numeric input/range')
    with localcontext() as ctx:
        ctx.prec=max(len(p.as_tuple().digits),len(r.as_tuple().digits),len(t.as_tuple().digits))+abs(p.adjusted()-r.adjusted())+8
        error=abs(p-r)
    return dict(absolute_error_lexical=str(error),approved_absolute_range_lexical=absolute_range,within_range=error<=t,
                within_approved_range=metric(int(error<=t),1),
                evidence_kind='synthetic_software_evidence',actual_human_approval=False)


def validate_y_graph_document(doc,synthetic,checked,external_pins,actors,rules_pin,scopes,adjudication,eligible_human,label,human_records,strict_load,sources):
    shape(doc,('schema_version','synthetic','points','analysis_ready'),'y graph reference')
    if doc['schema_version']!='graph-y-reference-points/1' or doc['synthetic'] is not synthetic or doc['analysis_ready'] is not False:raise ValueError('Invalid y graph reference flags')
    ids=set()
    for p in array(doc['points'],'y reference points'):
        shape(p,('point_id','scope_id','context','source_image_pin','figure','panel','figure_group_id','x_semantics','axis_y','y_lexical','role','unit_y','frozen_rule_document_pin','frozen_rule_json_pointer','approval_record_pin','external_record_pins','annotator_ids','review_status','adjudication'),'y graph reference point')
        pid=text(p['point_id'],'graph point ID')
        if pid in ids:raise ValueError('Duplicate graph point ID')
        ids.add(pid);context(p['context']);scope=scopes.get(p['scope_id'])
        if scope is None or not _scope_identity(scope,p['context']):raise ValueError('Graph point outside explicit reference scope')
        key=context_key(p['context'])
        if scope['completeness']=='enumerated_targets_only' and key is not None and key not in scope['_contexts']:raise ValueError('Graph context not enumerated')
        for name in ('figure','panel','figure_group_id'):
            if p[name] is not None:text(p[name],name)
        for name in ('source_image_pin','frozen_rule_document_pin','approval_record_pin'):
            if p[name] is not None:checked(p[name])
        if synthetic and p['approval_record_pin'] is not None:
            declaration=strict_load(checked(p['approval_record_pin']))
            if not isinstance(declaration,dict) or declaration.get('synthetic') is not True or declaration.get('record_origin')=='external_human_record' or declaration.get('actor_kind')=='human':raise ValueError('Synthetic graph declaration must be clearly software-only')
        if p['frozen_rule_document_pin'] is not None and any(p['frozen_rule_document_pin'][k]!=rules_pin[k] for k in ('sha256','bytes')):raise ValueError('Graph rule not exact frozen numeric rule')
        if p['frozen_rule_json_pointer'] not in (None,'/graph_tolerance'):raise ValueError('Unsupported graph rule pointer')
        external_pins(p['external_record_pins']);_strings(p['annotator_ids'],'graph annotators')
        if any(a not in actors for a in p['annotator_ids']):raise ValueError('Unknown graph annotator')
        if p['x_semantics']!='categorical_group' or p['axis_y'] not in ('linear','unknown',None):raise ValueError('Unsupported y graph axis semantics')
        if p['y_lexical'] is not None and decimal(p['y_lexical']) is None:raise ValueError('Invalid finite y reference lexical')
        atom(p['role']);atom(p['unit_y']);adjudication(p['adjudication'])
        if p['review_status'] not in ('reviewed','unreviewed','unresolved'):raise ValueError('Invalid graph review state')
        # A closed image file is not evidence that the source/panel was reviewed.
        resolved=p['review_status']=='reviewed' and key is not None and p['y_lexical'] is not None and p['axis_y']=='linear' and p['role']==dict(state='known',value='group_summary_mean') and p['unit_y']['state']=='known' and p['source_image_pin'] is not None and p['figure'] is not None and p['panel'] is not None
        p['_image_reviewed']=False
        if resolved:
            image=p['source_image_pin'];locator=dict(kind='image_panel',figure=p['figure'],panel=p['panel'])
            if image not in sources:raise ValueError('Known reviewed graph point image is not a declared original scientific reference source')
            if (image['sha256'],batch.canonical(locator)) not in scope['_materials']:raise ValueError('Known reviewed graph point lacks exact image/panel reviewed coverage')
            p['_image_reviewed']=scope['review_status']=='reviewed'
        linked={v['path'] for v in p['external_record_pins']}
        p['_human_completed']=p['_image_reviewed'] and eligible_human and bool(linked) and bool(p['annotator_ids']) and all(any(pid in r['reference_record_ids'] and p['scope_id'] in r['scope_ids'] for path,r in human_records.items() if path in linked and r['annotator_id']==aid and r['kind'] in ('source_first_read','completed_review') and p['source_image_pin'] in r['input_material_pins']) for aid in p['annotator_ids'])
        if label=='independent_human_reference':
            resolutions={v['path'] for v in p['adjudication']['external_record_pins']}
            p['_human_completed']=p['_human_completed'] and independent_point_reads(p,human_records,actors) and p['adjudication']['status']=='resolved' and any(r['kind']=='resolution' and pid in r['reference_record_ids'] and p['scope_id'] in r['scope_ids'] for path,r in human_records.items() if path in resolutions)
        elif label=='single_reviewer_reference':p['_human_completed']=p['_human_completed'] and p['adjudication']['status']=='not_needed_single_reviewer' and bool(p['adjudication']['limitations'])


def completed_support(records,graphs, *, allow_graph=False,software_mode=False):
    """Separate field/graph completion; software flags never activate human gate."""
    flag='_software_completed' if software_mode else '_human_completed'
    return any(r.get(flag) for r in records) or allow_graph and any(p.get(flag) for doc in graphs if doc['schema_version']=='graph-y-reference-points/1' for p in doc['points'])


def independent_point_reads(point,records,actors, *, software_mode=False):
    """Require independent source-first reads of THIS point, scope and image.

    Actual calls use only already validated external-human-annotation/1 records.
    Explicit software mode is reserved for synthetic helper evidence, never
    selected by public input or used to activate actual reference eligibility.
    """
    linked={p['path'] for p in point['external_record_pins']};readers={}
    actor_kind='synthetic' if software_mode else 'human'
    schema='synthetic-point-reader/1' if software_mode else 'external-human-annotation/1'
    for path,record in records.items():
        aid=record['annotator_id']
        if path not in linked or aid not in point['annotator_ids'] or actors.get(aid,{}).get('actor_kind')!=actor_kind:continue
        if record.get('schema_version')!=schema or software_mode and record.get('synthetic') is not True:continue
        if record['kind']!='source_first_read' or record['prediction_exposure']!='none_declared':continue
        if point['point_id'] not in record['reference_record_ids'] or point['scope_id'] not in record['scope_ids']:continue
        if point['source_image_pin'] not in record['input_material_pins']:continue
        readers.setdefault(aid,[]).append(record)
    return len(readers)>=2 and all(any(set(readers)-{aid}<=set(r['independent_of']) for r in rows) for aid,rows in readers.items())
