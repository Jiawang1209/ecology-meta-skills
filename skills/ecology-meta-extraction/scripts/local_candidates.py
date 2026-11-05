"""Explicit direct-local candidates; literal replay is not scientific approval.

Only admitted direct PDF/TXT/DOCX sources are supported. L0 library mapping is a
main-process responsibility; this leaf authenticates the retained full raw claim.
"""
import copy
from pathlib import Path
import re
import shutil

import batch_jobs as batch
import file_readings as raw
import linkage
import supplement_candidates as shared

VERSION = 'local-file-readings/1'
VERSIONS=(VERSION,'local-file-readings/2')
KEYS = {'candidate_version','readings','provenance','paper_id','article_sha256','doi','coverage','candidates','mappings','review','analysis_ready'}
REVIEW = dict(status='ai_unreviewed',human_reviewed=False)


def _sources(report):
    documents={};articles=[]
    for document,entry in zip(report['documents'],report['reader_plan']):
        pin=document['source_pin']
        raw.require(pin.get('source_role') in ('article','attachment'),'Local source requires explicit article/attachment role')
        raw.require((entry['format'],entry['format_reader']) in (('pdf','pdf-layout-lines@1'),('txt',raw.READERS['txt']),('docx','docx-strict-wrapper@1')),'Unsupported local typed scope: only direct PDF/TXT/DOCX')
        node='D-'+batch.fingerprint(pin)
        rid=batch.fingerprint(dict(raw_sha256=report['raw_sha256'],source_pin=pin))
        parsed=document['raw_parse']
        view=dict(node_id=node,document_sha256=pin['sha256'],reading_id=rid,source_pin=copy.deepcopy(pin),raw_parse=parsed,
                  source_path=str(Path(report['raw_path']).parent/document['copied_source_path']),status=parsed['status'],
                  source=dict(node_id=node,node_sha256=pin['sha256']),format=parsed['format'])
        raw.require(node not in documents,'Duplicate local source occurrence')
        documents[node]=view
        if pin['source_role']=='article':articles.append(pin)
    raw.require(len(articles)==1,'Local candidates require one explicit article source occurrence')
    return documents,articles[0]


def _raw(path, *, expected_binding=None, expected_runtime=None):
    import local_admission_transport as admission
    expected_binding,expected_runtime=admission.bound_expectations(path,expected_binding,expected_runtime)
    report=raw.validate_file_readings(path,expected_binding=expected_binding,expected_runtime=expected_runtime)
    data=batch.load(path)
    # Raw validator authenticates these exact plans before any local adaptation.
    report.update(reader_plan=data['reader_plan'],raw_sha256=batch.digest(path),raw_path=str(Path(path).absolute()))
    return report


def _resolver(document, ref):
    raw.require(isinstance(ref,dict),'Local physical locator must be an object')
    key=batch.canonical(ref)
    matches=[text for locator,text in raw._channels(document['raw_parse']) if batch.canonical(locator)==key]
    raw.require(len(matches)==1,'Local evidence requires exact typed physical channel')
    return dict(text=matches[0],numeric_eligible=True,source_kind=document['format'],tabular=False,worksheet=None,physical_context=matches[0])


def _proof(field, verified):
    fragment=field['token']['fragments'][0];ev=verified[fragment['evidence_id']]
    offset=ev['_quote_offsets'][0]
    return ev,(offset+fragment['start'],offset+fragment['end'])


def _count(field, verified, kind='analysed_n'):
    ev,span=_proof(field,verified);physical=ev['_physical_text'];unit=field['count_unit'];scope=field['scope'];token=field['token']['text']
    raw.require(all(isinstance(x,str) and x and x==x.strip() and not any(c in x for c in '\n\r;') for x in (unit,scope)),'Local count unit/scope must be exact literal clause components')
    label={'analysed_n':r'(?:Analysed n|Analyzed n|Analysis sample size|Final included n|Final included sample size)', 'n':r'(?:Analysed n|Analyzed n|Analysis sample size|Final included n|Final included sample size)', 'design_n':r'(?:Design n|Designed n|Planned n|Design sample size)', 'sampled_n':r'(?:Sampled n|Sampled sample size)'}[kind]
    role_refs=shared._refs(field.get('role_evidence'),verified,kind+'.role_evidence')
    pattern=re.compile(r'\s*(?i:'+label+r')(?:(?:\s*(?:=|:)\s*)|\s+)(?P<token>'+re.escape(token)+r')\s+'+re.escape(unit)+r'\s+'+re.escape(scope)+r'\s*\.?\s*')
    proofs=[];start=0
    for clause in physical.split(';'):
        match=pattern.fullmatch(clause)
        if match and len(list(shared.PRINTED_NUMBER.finditer(clause)))==1 and (start+match.start('token'),start+match.end('token'))==span:
            # Role evidence must cover the actual label, token, unit and scope,
            # from the same physical source occurrence, not another nearby n.
            a=start+len(clause)-len(clause.lstrip());z=start+len(clause.rstrip())
            if any(verified[e]['scope']=='local' and verified[e]['_position_key']==ev['_position_key'] and any(o<=a and o+len(verified[e]['quote'])>=z for o in verified[e]['_quote_offsets']) for e in role_refs):
                proofs.append((ev['_position_key'],span,clause.strip(),unit,scope))
        start+=len(clause)+1
    raw.require(len(proofs)==1,'Local analysed count requires exact anchored analysed token/unit/scope clause')
    return proofs[0]


def _candidate(candidate,documents,version=VERSION):
    if version==VERSION:resolver=_resolver
    else:
        import local_tabular_proofs as tables
        resolver=tables.resolve
    verified=shared._candidate(candidate,documents,'1.1',resolve_evidence=resolver)
    raw.require(candidate.get('review')=={'status':'unreviewed'},'Local candidate remains AI unreviewed')
    table_counts={}
    for key in shared.NUMERIC_FIELDS:
        field=candidate['fields'][key]
        if field['status']=='reported':
            raw.require(len(field['token']['fragments'])==1,'Local numeric token must use one contiguous fragment')
            # Shared strict 1.1 verifies the complete signed scalar/exponent.
            # Local tokens also retain every contiguous ASCII annotation letter
            # supported by shared.TOKEN; percent/unit semantics are unchanged.
            evidence,(_,end)=_proof(field,verified)
            raw.require(re.match(r'[A-Za-z]',evidence['_physical_text'][end:]) is None,
                        'Local numeric token crops a contiguous annotation suffix in the physical source')
            if version!=VERSION and evidence['_tabular']:
                proof=tables.verify(key,field,candidate,verified,documents[candidate['node_id']])
                if key in ('n','analysed_n'):table_counts[key]=proof
                continue
            if key in shared.COUNT_FIELDS:
                raw.require(candidate['role']=='group_summary','Local reported count requires explicit group-summary role')
                if key in ('design_n','sampled_n'):_count(field,verified,key)
    proofs=[]
    for key in ('analysed_n','n'):
        if candidate['fields'][key]['status']=='reported':proofs.append(table_counts[key] if key in table_counts else _count(candidate['fields'][key],verified))
    raw.require(not proofs or len(proofs)==2 and proofs[0]==proofs[1],'n and analysed_n require the same exact count proof')
    return verified


def init_candidates(raw_path, out, *, candidate_version=VERSION):
    raw.require(candidate_version in VERSIONS,'Unknown local candidate version')
    raw_path=Path(raw_path).absolute()
    if candidate_version==VERSION:report=_raw(raw_path);documents,article=_sources(report)
    else:
        import local_candidate_sources as sources
        report=sources.replay(raw_path);documents,article=sources.source_views(report,Path(out).absolute())
    with batch._new_output(out) as stage:
        for name in report['reachable_files']:
            source=batch._safe(raw_path.parent,name);target=stage/'readings'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
        raw.require(batch.digest(raw_path)==report['raw_sha256'],'Raw changed during snapshot')
        if candidate_version!=VERSION:sources.copy_member_sources(report,stage)
        data=dict(candidate_version=candidate_version,readings=dict(path='readings/file-readings.json',sha256=report['raw_sha256']),provenance=dict(kind='user_supplied_local'),paper_id=report['binding']['paper_id'],article_sha256=article['sha256'],doi=report['binding']['paper_doi'],coverage=[dict(node_id=node,status='pending',reason='Explicit local target review pending',review=dict(status='unreviewed')) for node in documents],candidates=[],mappings=[],review=dict(REVIEW),analysis_ready=False)
        batch._write(stage/'candidates.json',data);validate_candidates(stage/'candidates.json')
    return Path(out).absolute()/'candidates.json'


def validate_candidates(path, *, expected_binding=None, expected_runtime=None):
    path=Path(path).absolute();data=batch.load(batch._safe(path.parent,path.name))
    raw.require(isinstance(data,dict) and set(data)==KEYS and data['candidate_version'] in VERSIONS,'Invalid local candidates schema')
    # Reject escaped lone surrogates/nonfinite metadata before parser replay or publication.
    batch.canonical(data)
    raw.require(batch.canonical(data['review'])==batch.canonical(REVIEW) and data['analysis_ready'] is False and data['provenance']=={'kind':'user_supplied_local'},'Local candidates cannot claim human/scientific approval')
    pin=data['readings'];raw.require(isinstance(pin,dict) and set(pin)=={'path','sha256'} and pin['path']=='readings/file-readings.json','Fixed local raw path required')
    rp=batch._safe(path.parent,pin['path']);raw.require(batch.digest(rp)==pin['sha256'],'Local raw SHA differs')
    if data['candidate_version']==VERSION:
        report=_raw(rp,expected_binding=expected_binding,expected_runtime=expected_runtime);documents,article=_sources(report)
        members=[]
    else:
        import local_candidate_sources as sources
        report=sources.replay(rp,expected_binding=expected_binding,expected_runtime=expected_runtime);documents,article=sources.source_views(report,path.parent)
        members=sources.member_files(documents)
        for d in documents.values():
            if d['member_path'] is not None:batch._verify(path.parent,dict(d['source_pin'],path=d['member_path']))
    raw.require((data['paper_id'],data['doi'],data['article_sha256'])==(report['binding']['paper_id'],report['binding']['paper_doi'],article['sha256']),'Local paper/article identity differs')
    reachable=[path.name]+['readings/'+n for n in report['reachable_files']]+members
    raw.require(set(batch._files(path.parent))==set(reachable),'Extra/missing local candidate snapshot files')
    seen=set()
    for cov in shared._list(data['coverage'],'coverage'):
        shared._object(cov,'coverage');node=cov.get('node_id')
        raw.require(node in documents and node not in seen and cov.get('status') in shared.COVERAGE,'Local coverage requires each occurrence exactly once');seen.add(node)
        shared._text(cov.get('reason'),'coverage reason');raw.require(cov.get('review')=={'status':'unreviewed'},'Local coverage remains unreviewed')
        if 'evidence' in cov:shared._evidence(cov['evidence'],documents,candidate_version='1.1',resolve_evidence=_resolver)
    raw.require(seen==set(documents),'Missing local source coverage')
    by_id={};proofs={}
    for candidate in shared._list(data['candidates'],'candidates'):
        evidence=_candidate(candidate,documents,data['candidate_version']);cid=candidate['candidate_id'];raw.require(cid not in by_id,'Duplicate candidate_id');by_id[cid]=candidate;proofs[cid]=evidence
    ids=set()
    for mapping in shared._list(data['mappings'],'mappings'):
        shared._object(mapping,'mapping');mid=shared._text(mapping.get('mapping_id'),'mapping_id');cid=mapping.get('candidate_id')
        raw.require(mid not in ids and cid in by_id,'Duplicate mapping or unknown candidate');ids.add(mid)
        raw.require(mapping.get('status') in ('linked','unresolved','excluded'),'Mapping requires explicit disposition');shared._text(mapping.get('reason'),'mapping reason');raw.require(mapping.get('review')=={'status':'unreviewed'},'Local mapping remains unreviewed');shared._refs(mapping.get('evidence'),proofs[cid],'mapping evidence')
        if mapping['status']=='linked':
            for key in ('observation_id','expected_group_id','source_id','target_content_sha256'):shared._text(mapping.get(key),key)
            shared._object(mapping.get('context'),'mapping context')
        else:raw.require(mapping.get('observation_id') is None,'Unlinked mapping cannot select observation')
    public_report=report if data['candidate_version']==VERSION else {key:value for key,value in report.items() if not key.startswith('_')}
    return dict(validated=True,analysis_ready=False,data=data,readings_report=public_report,documents=documents,reachable_files=reachable,local_library_mapping_validation='not_performed',semantic_validation='not_performed; literal replay does not authenticate scientific roles')


def snapshot_files(path):
    path=Path(path).absolute();report=validate_candidates(path)
    return [('candidates.json' if name==path.name else name,batch._safe(path.parent,name),batch.digest(batch._safe(path.parent,name))) for name in report['reachable_files']]


def source_document(path,node_id):
    report=validate_candidates(path);raw.require(node_id in report['documents'],'Unknown local source occurrence');return report['documents'][node_id]


def check_target(report, assessment):
    target=assessment['extraction'];binding=report['readings_report']['binding'];protocol=batch.load(Path(report['readings_report']['raw_path']).parent/'protocol.json')
    raw.require('target_frozen_from_manifest' in protocol and batch.fingerprint(protocol['target_frozen_from_manifest'])==protocol.get('target_canonical_json_sha256')==shared.target_content_sha256(target)==binding['target_canonical_json_sha256'],'Local target scientific-content snapshot is missing or differs')
    if report['data']['candidate_version']!=VERSION:
        article=next(d for d in report['documents'].values() if d['source_role']=='article')
        for mapping in report['data']['mappings']:
            if mapping['status']!='linked':continue
            source=next((s for s in target['sources'] if s['source_id']==mapping['source_id']),None)
            raw.require(source is not None and source.get('local_source_occurrence')==article['local_source_occurrence'] and source.get('sha256')==article['document_sha256'] and source.get('bytes')==article['local_source_occurrence']['bytes'] and source.get('source_role')=='article' and source.get('source_type')=='article','Target article occurrence differs from selected leaf')
    for mapping in report['data']['mappings']:
        if mapping['status']!='linked':continue
        candidate=next(c for c in report['data']['candidates'] if c['candidate_id']==mapping['candidate_id']);document=report['documents'][candidate['node_id']]
        # Mapped source is the article anchor. Article evidence also requires its
        # explicit role to agree; an absent legacy role remains declaration-only.
        source=next((s for s in target['sources'] if s['source_id']==mapping['source_id']),None)
        if document['source_pin']['source_role']=='article' and source:
            for key in ('source_type','source_role'):
                raw.require(key not in source or source[key]=='article','Mapped target source role conflicts with actual local article occurrence')


# One public operation shares only fresh v2 physical proofs. V1 replay semantics
# and every independently invoked operation remain unchanged.
from local_admission_transport import scoped as _scoped
init_candidates=_scoped(init_candidates)
validate_candidates=_scoped(validate_candidates)
snapshot_files=_scoped(snapshot_files)
source_document=_scoped(source_document)
