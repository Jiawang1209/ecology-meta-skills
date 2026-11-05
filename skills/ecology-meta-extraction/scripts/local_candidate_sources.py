"""Local v2 occurrence views over unchanged trusted physical readers.

Header verification is distinct from replay. Selected ZIP payloads exist only in
the operation that obtained and verified them; they are never an authority cache.
"""
import copy
import hashlib
from pathlib import Path

import batch_jobs as batch
import file_readings as raw
import local_zip_reader as archives

VERSION='local-file-readings/2'
OCCURRENCE_KEYS={'root_source_path','member_chain','sha256','bytes','source_role'}


def validate_occurrences(protocol, pins, plan=None):
    values=protocol.get('target',{}).get('local_source_occurrences')
    raw.require(isinstance(values,list) and values,'Frozen local source occurrences required')
    roots={p['path']:p for p in pins};entries={} if plan is None else {e['source_pin']['path']:e for e in plan}
    found=[];articles=0
    for value in values:
        raw.require(isinstance(value,dict) and set(value)==OCCURRENCE_KEYS,'Invalid local occurrence schema')
        root=value['root_source_path'];chain=value['member_chain']
        raw.require(isinstance(root,str) and root in roots,'Occurrence root must be an own source pin')
        raw.require(isinstance(chain,list) and all(isinstance(n,str) for n in chain),'Occurrence member chain must be a list of paths')
        for name in chain:batch._relative(name)
        raw.require(isinstance(value['sha256'],str) and batch.SHA.fullmatch(value['sha256']) is not None and type(value['bytes']) is int and value['bytes']>=0,'Invalid occurrence source identity')
        raw.require(value['source_role'] in ('article','attachment'),'Explicit occurrence role required')
        articles+=value['source_role']=='article';found.append((root,tuple(chain)))
        pin=roots[root]
        if not chain:
            raw.require(Path(root).suffix.lower()!='.zip' and all(value[k]==pin.get(k) for k in ('sha256','bytes','source_role')),'Direct occurrence differs from own source role/identity')
        elif plan is not None:
            entry=entries.get(root)
            raw.require(entry is not None and entry['format']=='zip','Member occurrence requires frozen ZIP plan')
            requests=[r for r in entry['options']['selected_members'] if r['member_chain']==chain]
            raw.require(len(requests)==1 and all(requests[0][k]==value[k] for k in ('sha256','bytes')),'Occurrence differs from selected frozen leaf')
    raw.require(found==sorted(found) and len(set(found))==len(found) and articles==1,'Occurrences must be sorted/unique with one article')
    if plan is not None:
        expected={(e['source_pin']['path'],tuple(r['member_chain'])) for e in plan if e['format']=='zip' for r in e['options']['selected_members']}
        expected|={(p['path'],()) for p in pins if Path(p['path']).suffix.lower()!='.zip'}
        raw.require(set(found)==expected,'Occurrences must cover every direct source and selected leaf')
    return copy.deepcopy(values)


def replay(path, *, expected_binding=None, expected_runtime=None):
    import local_admission_transport as admission
    expected_binding,expected_runtime=admission.bound_expectations(path,expected_binding,expected_runtime)
    path=Path(path).absolute();initial_sha=batch.digest(path)
    header=raw.validate_file_readings(path,replay=False,expected_binding=expected_binding,expected_runtime=expected_runtime)
    raw.require(batch.digest(path)==initial_sha,'Raw changed during header verification')
    plan=copy.deepcopy(header['runtime']['options']['value']['file_readings'][header['binding']['job_id']])
    data=dict(reader_plan=plan,documents=header['documents'])
    protocol_body=admission.read_body(path.parent/'protocol.json',134217728)
    protocol_pin=header['binding']['protocol_pin']
    raw.require(len(protocol_body)==protocol_pin['bytes'] and hashlib.sha256(protocol_body).hexdigest()==protocol_pin['sha256'],'Protocol changed after header verification')
    protocol=admission._json(protocol_body)
    occurrences=validate_occurrences(protocol,header['binding']['source_pins'],data['reader_plan'])
    if expected_binding is not None:raw.require(batch.canonical(header['binding'])==batch.canonical(expected_binding),'Local binding canonical type mismatch')
    if expected_runtime is not None:raw.require(batch.canonical(header['runtime'])==batch.canonical(expected_runtime),'Local runtime canonical type mismatch')
    cache=admission.proof_cache();key=initial_sha
    if cache is not None and key in cache:
        saved=cache[key]
        raw.require(batch.canonical(header['binding'])==batch.canonical(saved['binding']) and batch.canonical(header['runtime'])==batch.canonical(saved['runtime']) and batch.canonical(data['reader_plan'])==batch.canonical(saved['reader_plan']),'Operation proof binding/runtime/plan differs')
        if raw.pdf_entries_validated(data['reader_plan']):
            import direct_pdf_reader as pdf
            binding=pdf.validate_runtime(header['runtime']);interpreter,tools,_,_=pdf._identities(pdf.Budget(pdf.CAPTURE_LIMITS))
            if interpreter!=binding['interpreter']:raise pdf.PdfBindingError('interpreter_identity_mismatch')
            if any(any(tools[name][k]!=binding['tools'][name][k] for k in ('status','absolute_path','sha256','bytes')) for name in tools):raise pdf.PdfBindingError('tool_identity_mismatch')
        result=copy.deepcopy(saved);result.update(raw_path=str(path),reachable_files=header['reachable_files'])
        return result
    payloads={};documents=[]
    for document,entry in zip(data['documents'],data['reader_plan']):
        source=batch._safe(path.parent,document['copied_source_path']);pin=entry['source_pin'];captured={}
        if entry['format']=='zip':
            def leaf(body,request,index):
                captured[tuple(request['member_chain'])]=body
                return raw._zip_leaf_reader(body,request,index,source_pin=pin,runtime=header['runtime'])
            parsed=archives.read_zip(source,entry['options'],entry['limits'],pin,leaf_reader=leaf)
            if parsed.get('inventory_complete'):
                for selected in parsed['selected_documents']:
                    chain=tuple(selected['member_chain']);body=captured[chain]
                    raw.require(len(body)==selected['source']['bytes'] and hashlib.sha256(body).hexdigest()==selected['source']['sha256'],'Captured leaf identity differs')
                    payloads[(pin['path'],chain)]=body
        else:parsed=raw.parse_file(source,entry,runtime=header['runtime'])
        raw.require(batch.canonical(document['raw_parse'])==batch.canonical(parsed),'Local raw parse differs from canonical trusted replay')
        documents.append(dict(document,raw_parse=parsed))
    for document in documents:
        batch._verify(path.parent,dict(document['source_pin'],path=document['copied_source_path']))
    batch._verify(path.parent,dict(protocol_pin,path='protocol.json'))
    raw.require(batch.digest(path)==initial_sha,'Raw changed during trusted replay')
    # A fresh replay report; never mutate/relabel the header-only report.
    report=dict(header,validated=True,replay_performed=True,raw_parse_verified=True,documents=documents,
                all_sources_read=all(d['raw_parse'].get('status')=='read' and d['raw_parse'].get('complete') is True for d in documents),
                reader_plan=data['reader_plan'],raw_sha256=initial_sha,raw_path=str(path),_occurrences=occurrences,_selected_payloads=payloads)
    if cache is not None:cache[key]=copy.deepcopy(report)
    return report


def source_views(report,candidate_root):
    raw.require(report.get('validated') is True and report.get('raw_parse_verified') is True,'Occurrence views require complete replay proof')
    documents={};article=None;raw_root=Path(report['raw_path']).parent
    roots={d['source_pin']['path']:d for d in report['documents']}
    for spec in report['_occurrences']:
        root=roots[spec['root_source_path']];pin=root['source_pin'];chain=spec['member_chain'];parsed=root['raw_parse'];node_provenance=None
        occurrence=dict(root_source_pin=copy.deepcopy(pin),**{k:copy.deepcopy(spec[k]) for k in ('member_chain','sha256','bytes','source_role')})
        oid=batch.fingerprint(occurrence);node='D-'+oid;member=None
        if chain:
            selected=[d for d in parsed.get('selected_documents',[]) if d['member_chain']==chain]
            raw.require(len(selected)==1,'Selected member has no verified physical reading')
            selected=selected[0];node_provenance=selected['node_id'];parsed=selected['raw_parse']
            raw.require(all(selected['source'][k]==spec[k] for k in ('sha256','bytes')),'Selected occurrence identity differs')
            member='members/'+oid+'.'+parsed['format'];source=Path(candidate_root)/member
            source_pin=dict(path=member,sha256=spec['sha256'],bytes=spec['bytes'],source_role=spec['source_role'])
        else:source=raw_root/root['copied_source_path'];source_pin=copy.deepcopy(pin)
        view=dict(node_id=node,document_sha256=spec['sha256'],reading_id=batch.fingerprint(dict(raw_sha256=report['raw_sha256'],local_source_occurrence=occurrence)),
                  source_pin=source_pin,source_role=spec['source_role'],local_source_occurrence=occurrence,root_source_pin=copy.deepcopy(pin),archive_node_id=node_provenance,
                  raw_parse=parsed,source_path=str(source),member_path=member,status=parsed['status'],source=dict(node_id=node,node_sha256=spec['sha256']),format=parsed['format'])
        documents[node]=view
        if spec['source_role']=='article':article=occurrence
    return documents,article


def copy_member_sources(report,stage):
    documents,_=source_views(report,stage)
    for view in documents.values():
        if view['member_path'] is None:continue
        occurrence=view['local_source_occurrence'];key=(occurrence['root_source_pin']['path'],tuple(occurrence['member_chain']))
        body=report['_selected_payloads'][key];target=Path(stage)/view['member_path']
        raw.require(hashlib.sha256(body).hexdigest()==occurrence['sha256'] and len(body)==occurrence['bytes'],'Leaf changed before retention')
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream:stream.write(body)
    for document in report['documents']:
        batch._verify(Path(report['raw_path']).parent,dict(document['source_pin'],path=document['copied_source_path']))
    raw.require(batch.digest(report['raw_path'])==report['raw_sha256'],'Raw changed before member publication')


def member_files(documents):
    return sorted(d['member_path'] for d in documents.values() if d['member_path'] is not None)
