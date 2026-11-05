"""Direct own-file physical readings and separate AI notes, with offline replay.

No supplement registry, network, author code, scientific inference or scheduler.
Integrity validation can replay a deterministic error; all_sources_read is a
separate, narrower assertion. AI source spans never verify statistical meaning.
"""
import argparse
import copy
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile
import zlib
from xml.parsers import expat

import batch_jobs as batch
import bounded_zip
import content_inventory as inventory
import attachment_readers
import direct_pdf_reader
import delimited_reader
import xlsx_reader
import local_zip_reader
from supplement_candidates import PRINTED_NUMBER

REVIEW = dict(status='unreviewed', human_reviewed=False)
AI_REVIEW = dict(status='ai_unreviewed', human_reviewed=False)
TXT_OPTIONS = dict(encoding='utf-8-sig', whitespace='verbatim', line_breaks='LF_CRLF_CR', byte_offsets='zero_based_end_exclusive_original')
TXT_LIMITS = dict(max_bytes=33554432, max_lines=200000, max_line_bytes=1048576)
TXT_HARD = dict(max_bytes=134217728, max_lines=1000000, max_line_bytes=16777216)
XML_OPTIONS = dict(encoding='utf-8-sig', external_doctype='record_only_no_resolution', internal_subset='reject', custom_entities='reject', parameter_entity_parsing='never', xinclude='inert_physical_node', text_rules='XML-normalized decoded element text; descendant text in document order')
XML_LIMITS = dict(max_bytes=33554432, max_nodes=200000, max_depth=128, max_attributes=1000000, max_text_bytes=33554432, max_events=1000000)
XML_HARD = dict(max_bytes=134217728, max_nodes=2000000, max_depth=512, max_attributes=4000000, max_text_bytes=134217728, max_events=5000000)
DOCX_OPTIONS = dict(external_relationships='record_only', word_pages='not_rendered', scope='legacy_direct_physical_body')
READERS = dict(zip='local-archive-members@1', pdf='pdf-layout-lines@1', csv='delimited@1.0', tsv='delimited@1.0', xlsx='xlsx@1.0', docx='docx-strict-wrapper@1', txt='utf8-lines@1', xml='jats-physical@1', unsupported='unsupported@1')
BINDING_KEYS = {'job_id','revision','attempt_id','paper_id','paper_doi','protocol_pin','target_canonical_json_sha256','source_pins','dependency_fingerprint'}
RAW_KEYS = {'schema_version','binding','runtime','reader_plan','documents','files','scientific_classification','review','analysis_ready'}
NOTES_KEYS = {'schema_version','binding','raw_package_pin','files','records','coverage_notes','review','analysis_ready'}


def require(condition, message):
    if not condition:raise ValueError(message)


def _review(value, expected):
    return isinstance(value,dict) and batch.canonical(value)==batch.canonical(expected)


def _limits(value, defaults, hard):
    require(isinstance(value,dict) and set(value)==set(defaults),'Complete reader limits required')
    require(all(type(v) is int and 0<v<=hard[k] for k,v in value.items()),'Reader limit outside hard bounds')
    return dict(value)


def reader_plan(source_pins, *, archive_selections=None):
    """Expand every option/limit before init/claim. Put plans under job_id."""
    require(archive_selections is None or isinstance(archive_selections,dict),'Archive selections must be a mapping')
    archive_selections=archive_selections or {};remaining=set(archive_selections);result=[]
    for pin in sorted(source_pins,key=lambda p:p['path']):
        batch._check_pin(pin)
        fmt=Path(pin['path']).suffix.lower().lstrip('.')
        if fmt not in READERS:fmt='unsupported'
        options={};limits=dict(max_bytes=33554432)
        if fmt=='zip':
            selected=archive_selections.get(pin['path'],[])
            require(isinstance(selected,list) and all(isinstance(v,dict) and isinstance(v.get('member_chain'),list)
                    and all(isinstance(s,str) for s in v['member_chain']) for v in selected),'Invalid archive selections')
            options=local_zip_reader.reader_options(sorted(selected,key=lambda v:tuple(v['member_chain'])))
            limits=local_zip_reader.reader_limits();local_zip_reader.validate_selections(options,limits,pdf_allowed=True)
            remaining.discard(pin['path'])
        elif fmt=='pdf':options=direct_pdf_reader.reader_options();limits=direct_pdf_reader.reader_limits()
        elif fmt in ('csv','tsv'):options=delimited_reader.reader_options(fmt);limits=delimited_reader.reader_limits()
        elif fmt=='xlsx':options=xlsx_reader.reader_options();limits=xlsx_reader.reader_limits()
        elif fmt=='txt':options=dict(TXT_OPTIONS);limits=dict(TXT_LIMITS)
        elif fmt=='xml':options=dict(XML_OPTIONS);limits=dict(XML_LIMITS)
        elif fmt=='docx':
            options=dict(DOCX_OPTIONS)
            limits=dict(max_bytes=33554432, office=inventory._limits({}), attachment=attachment_readers._limits({}))
        result.append(dict(source_pin=copy.deepcopy(pin),format=fmt,format_reader=READERS[fmt],options=options,limits=limits))
    require(not remaining,'Archive selection root is unknown or not ZIP')
    return result


def _validate_plan_entries(plan, source_pins):
    require(isinstance(plan,list) and len(plan)==len(source_pins),'Plan must cover exact own sources')
    require(all(isinstance(p,dict) for p in plan),'Reader plan entries must be objects')
    require([p.get('source_pin') for p in plan]==sorted(source_pins,key=lambda p:p['path']),'Plan source pins/order differ')
    for entry,base in zip(plan,reader_plan(source_pins)):
        require(isinstance(entry,dict) and set(entry)==set(base),'Reader plan schema differs')
        legacy_unsupported=(Path(entry['source_pin']['path']).suffix.lower() in ('.pdf','.zip') and (entry['format'],entry['format_reader'])==('unsupported','unsupported@1'))
        if legacy_unsupported:
            require(entry['source_pin']==base['source_pin'] and entry['options']=={},'Legacy PDF identity/options differ')
            _limits(entry['limits'],{'max_bytes':33554432},{'max_bytes':134217728})
            continue
        for key in ('source_pin','format','format_reader'):require(entry[key]==base[key],'Reader identity/source differs')
        fmt=entry['format'];opts=entry['options'];limits=entry['limits']
        if fmt=='zip':local_zip_reader.validate_selections(opts,limits,pdf_allowed=True)
        elif fmt=='pdf':direct_pdf_reader.reader_options(opts,snapshot=True);direct_pdf_reader.reader_limits(limits,snapshot=True)
        elif fmt in ('csv','tsv'):
            require(opts==delimited_reader.reader_options(fmt,opts),'Delimited options incomplete');delimited_reader.reader_limits(limits,snapshot=True)
        elif fmt=='xlsx':xlsx_reader.reader_options(opts,snapshot=True);xlsx_reader.reader_limits(limits,snapshot=True)
        elif fmt=='docx':
            require(opts==DOCX_OPTIONS and isinstance(limits,dict) and set(limits)=={'max_bytes','office','attachment'},'DOCX config differs')
            _limits({'max_bytes':limits['max_bytes']},{'max_bytes':33554432},{'max_bytes':134217728})
            require(set(limits['office'])==set(inventory.DEFAULT_LIMITS) and set(limits['attachment'])==set(attachment_readers.DEFAULT_LIMITS),'DOCX explicit limits required')
            inventory._limits(limits['office']);attachment_readers._limits(limits['attachment'])
        else:
            require(opts==base['options'],'Reader options differ')
            defaults,hard=(TXT_LIMITS,TXT_HARD) if fmt=='txt' else (XML_LIMITS,XML_HARD) if fmt=='xml' else ({'max_bytes':33554432},{'max_bytes':134217728})
            _limits(limits,defaults,hard)
    return plan


def pdf_entries_validated(plan):
    """Project known validated PDF occurrences without opening sources/tools.

    Selection indexes count every leaf, matching the controlled callback and
    retained metadata. Equal-byte sources remain distinct logical occurrences.
    """
    pdfs=[]
    for entry in plan:
        if (entry['format'],entry['format_reader'])==('pdf','pdf-layout-lines@1'):
            pdfs.append(entry)
        elif (entry['format'],entry['format_reader'])==('zip','local-archive-members@1'):
            for index,request in enumerate(entry['options']['selected_members'],1):
                if (request['format'],request['format_reader'])!=('pdf','pdf-layout-lines@1'):continue
                pin=dict(path='inputs/L'+format(index,'05d')+'.pdf',sha256=request['sha256'],bytes=request['bytes'])
                for key in ('source_role','source_version'):
                    if key in entry['source_pin']:pin[key]=entry['source_pin'][key]
                pdfs.append(dict(source_pin=pin,**{k:copy.deepcopy(request[k]) for k in ('format','format_reader','options','limits')}))
    return pdfs


def validate_plan(plan, source_pins):
    _validate_plan_entries(plan,source_pins)
    pdfs=pdf_entries_validated(plan)
    if pdfs:local_zip_reader._utf8(plan)
    require(len(pdfs)<=32 and sum(e['source_pin']['bytes'] for e in pdfs)<=536870912 and sum(e['limits']['wall_timeout_ms'] for e in pdfs)<=3600000,'New PDF job budget exceeds hard bounds')
    return plan


def binding(payload, protocol):
    return dict(job_id=payload['job_id'],revision=payload['revision'],attempt_id=payload['attempt_id'],paper_id=payload['paper_id'],paper_doi=protocol.get('paper_doi'),protocol_pin=payload['protocol_pin'],target_canonical_json_sha256=protocol.get('target_canonical_json_sha256') or batch.fingerprint(protocol.get('target')),source_pins=sorted(payload['source_pins'],key=lambda p:p['path']),dependency_fingerprint=payload['dependency_fingerprint'])


def expected_binding(job, claim, protocol):
    payload={**claim,'protocol_pin':job['protocol_pin'],'source_pins':job['source_pins']}
    result=binding(payload,protocol)
    require(result['paper_doi']==job.get('paper_doi'),'Claim DOI differs')
    require(job.get('target_canonical_json_sha256',result['target_canonical_json_sha256'])==result['target_canonical_json_sha256'],'Claim target differs')
    return result


def _binding_schema(value, protocol):
    require(isinstance(value,dict) and set(value)==BINDING_KEYS,'Invalid reading binding')
    for key in ('job_id','paper_id','attempt_id'):batch._identifier(value[key])
    require(type(value['revision']) is int and value['revision']>0,'Invalid reading revision')
    require(value['paper_id']==protocol.get('paper_id') and value['paper_doi']==protocol.get('paper_doi'),'Protocol identity differs')
    for key in ('dependency_fingerprint','target_canonical_json_sha256'):require(isinstance(value[key],str) and batch.SHA.fullmatch(value[key]),'Invalid binding hash')
    require(value['target_canonical_json_sha256']==(protocol.get('target_canonical_json_sha256') or batch.fingerprint(protocol.get('target'))),'Protocol target hash differs')
    require(isinstance(value['source_pins'],list) and bool(value['source_pins']),'Source pins required')
    names=[]
    for pin in value['source_pins']:
        batch._check_pin(pin);names.append(pin['path'].casefold())
        require(len(batch._relative(pin['path']).parts)==2 and pin['path'].startswith('inputs/'),'Own input path required')
    require(len(names)==len(set(names)),'Duplicate source paths')
    require(value['source_pins']==sorted(value['source_pins'],key=lambda p:p['path']),'Source pins must be ordered')
    batch._check_pin(value['protocol_pin'])


def _body(path, maximum):
    with Path(path).open('rb') as stream:
        require(stream.seek(0,2)<=maximum,'Source exceeds max_bytes');stream.seek(0)
        body=stream.read(maximum+1)
    require(len(body)<=maximum,'Source exceeds max_bytes')
    return body


def _txt(body, limits):
    body.decode('utf-8','strict');offset=3 if body.startswith(b'\xef\xbb\xbf') else 0;lines=[]
    while offset<len(body):
        require(len(lines)<limits['max_lines'],'TXT exceeds max_lines')
        match=re.compile(br'\r\n|\r|\n').search(body,offset);end=match.start() if match else len(body)
        require(end-offset<=limits['max_line_bytes'],'TXT exceeds max_line_bytes')
        term=match.group() if match else b''
        lines.append(dict(line=len(lines)+1,byte_start=offset,byte_end=end,terminator={b'\r\n':'CRLF',b'\r':'CR',b'\n':'LF',b'':''}[term],text=body[offset:end].decode('utf-8'),locator=dict(kind='txt_line',line=len(lines)+1)))
        offset=end+len(term)
    return dict(lines=lines,bom_bytes=3 if body.startswith(b'\xef\xbb\xbf') else 0,scope=['all UTF-8 bytes; physical lines; no scientific interpretation'])


def _xml_attribute_entities(body, start):
    """Check only the actual start tag identified by Expat's byte position.

    Expat syntax-checks attributes before StartElementHandler, but with an unread
    external DTD it can silently replace an unknown attribute entity with empty
    text without calling SkippedEntityHandler. Inspect original quoted values;
    comments, PI, CDATA and DOCTYPE literals never enter this callback. Numeric
    references are syntax/codepoint-checked by Expat; do not recursively interpret
    ampersands produced by a legal reference such as &amp; or &#38;.
    """
    require(0<=start<len(body) and body[start]==60,'XML start-tag byte anchor differs')
    offset=start+1;quote=None
    while offset<len(body):
        value=body[offset]
        if quote is None:
            if value==62:return
            if value in (34,39):quote=value
        elif value==quote:quote=None
        elif value==38:
            end=body.find(b';',offset+1)
            require(end!=-1,'Invalid XML attribute reference')
            token=body[offset+1:end]
            require(token.startswith(b'#') or token in (b'amp',b'lt',b'gt',b'apos',b'quot'),'XML unknown named entity in attribute forbidden')
            offset=end
        offset+=1
    raise ValueError('Unterminated XML start tag')


def _xml(body, limits):
    text=body.decode('utf-8-sig','strict')
    xml_bytes=text.encode('utf-8')
    parser=expat.ParserCreate(encoding='UTF-8');parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    stack=[];roots={};channels=[];doctype=[];counts=dict(nodes=0,attributes=0,text_bytes=0,exported_text_bytes=0,events=0)
    selected={'p','td','th','title','article-title','label','caption'}
    def charge(name,n,limit):
        counts[name]+=n;require(counts[name]<=limits[limit],'XML exceeds '+limit)
    def start(name,attrs):
        _xml_attribute_entities(xml_bytes,parser.CurrentByteIndex)
        charge('nodes',1,'max_nodes');charge('attributes',len(attrs),'max_attributes');charge('events',1,'max_events')
        require(len(stack)<limits['max_depth'],'XML exceeds max_depth')
        siblings=stack[-1]['children'] if stack else roots;siblings[name]=siblings.get(name,0)+1
        path=(stack[-1]['path'] if stack else '')+'/'+name+'['+str(siblings[name])+']'
        channel=None
        if name.split(':')[-1] in selected:
            channel=dict(locator=dict(kind='xml_element',element_path=path),text=[]);channels.append(channel)
        stack.append(dict(path=path,children={},channel=channel))
    def end(name):charge('events',1,'max_events');stack.pop()
    def chars(value):
        charge('text_bytes',len(value.encode('utf-8')),'max_text_bytes');charge('events',len(value),'max_events')
        for frame in stack:
            if frame['channel'] is not None:
                charge('exported_text_bytes',len(value.encode('utf-8')),'max_text_bytes')
                frame['channel']['text'].append(value)
    def declaration(version,encoding,standalone):require(encoding is None or encoding.lower().replace('_','-') in ('utf-8','utf8'),'Only UTF-8 XML is supported')
    def doctype_start(name,system,public,internal):
        require(not internal,'XML internal subset forbidden');doctype.append(dict(name=name,system=system,public=public,resolution='not_performed'))
    def entity(*args):raise ValueError('XML custom entities forbidden')
    def external(context,*args):
        require(context is None,'XML external general entities forbidden');return 1
    parser.StartElementHandler=start;parser.EndElementHandler=end;parser.CharacterDataHandler=chars
    parser.XmlDeclHandler=declaration;parser.StartDoctypeDeclHandler=doctype_start;parser.EntityDeclHandler=entity
    parser.ExternalEntityRefHandler=external;parser.SkippedEntityHandler=entity
    parser.Parse(xml_bytes,True)
    require(len(roots)==1 and next(iter(roots)).split(':')[-1]=='article','Expected JATS article root')
    for channel in channels:channel['text']=''.join(channel['text'])
    return dict(channels=channels,doctype=doctype,usage=counts,backend=dict(reader='stdlib.expat',version=expat.EXPAT_VERSION),scope=['safety-parse all XML; physical paragraph/cell/title/label/caption descendant text; XML-normalized decoded characters, not raw XML byte spans'])


def _zip_leaf_reader(body, request, index, *, source_pin, runtime):
    """Current trusted code chooses the controlled temporary basename/reader."""
    name='L'+format(index,'05d')+'.'+request['format']
    pin=dict(path='inputs/'+name,sha256=request['sha256'],bytes=request['bytes'])
    for key in ('source_role','source_version'):
        if key in source_pin:pin[key]=source_pin[key]
    plan=dict(source_pin=pin,**{k:copy.deepcopy(request[k]) for k in ('format','format_reader','options','limits')})
    with tempfile.TemporaryDirectory(prefix='local-archive-leaf-') as directory:
        target=Path(directory)/name;target.write_bytes(body)
        return parse_file(target,plan,runtime=runtime)


def parse_file(path, entry, *, runtime=None):
    """Only trusted bounded readers. Deterministic errors retain no partial text."""
    validate_plan([entry],[entry['source_pin']]);fmt=entry['format'];limits=entry['limits']
    if fmt=='zip':
        def leaf_reader(body,request,index):
            return _zip_leaf_reader(body,request,index,source_pin=entry['source_pin'],runtime=runtime)
        return local_zip_reader.read_zip(path,entry['options'],limits,entry['source_pin'],leaf_reader=leaf_reader)
    if fmt=='pdf':
        execution=direct_pdf_reader.validate_runtime(runtime)
        return direct_pdf_reader.read_pdf(path,entry['options'],limits,execution,entry['source_pin'])
    try:
        if fmt in ('csv','tsv'):return delimited_reader.read_delimited(path,entry['options'],limits,format=fmt)
        if fmt=='xlsx':return xlsx_reader.read_xlsx(path,entry['options'],limits)
        body=_body(path,limits['max_bytes'])
        if fmt=='unsupported':return dict(format=fmt,status='unsupported',complete=False,scope=[],error=dict(code='unsupported_format',message='No trusted reader for source extension'))
        if fmt=='docx':
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                entries=inventory._entries(archive,limits['office'])
                require(len({e.orig_filename.casefold() for e in entries})==len(entries),'Case-colliding DOCX parts')
                strict=bounded_zip.StrictZipReader(archive,entries,dict(limits['office']))
                for entry_zip in entries:strict.read_member(entry_zip)
            data=attachment_readers.read_docx(body,office_limits=limits['office'],**limits['attachment'])
            data['complete']=data['status']=='read';data['strict_zip_verified']=True
            return data
        data=_txt(body,limits) if fmt=='txt' else _xml(body,limits)
        return dict(format=fmt,status='read',complete=True,review=dict(REVIEW),**data)
    except (ValueError,UnicodeError,expat.ExpatError,zipfile.BadZipFile,zlib.error,RuntimeError,NotImplementedError,EOFError) as exc:
        return dict(format=fmt,status='read_error',complete=False,scope=[],error=dict(code='invalid_or_over_limit',message=str(exc)))


def _file_map(root, exclude):
    return {p['path']:{k:p[k] for k in ('sha256','bytes')} for p in batch._pins(root) if p['path'] not in exclude}


def _verify_map(root, files, root_name):
    require(isinstance(files,dict),'Explicit file map required')
    names=batch._files(root)
    require(set(names)==set(files)|{root_name},'Extra/missing file in package')
    for name,pin in files.items():
        require(isinstance(pin,dict) and set(pin)=={'sha256','bytes'},'Invalid file map pin')
        batch._verify(root,dict(path=name,**pin))


def read_files(payload_path, out):
    """Publish immutable raw package; does not create a B1 result or notes."""
    import batch_hostworker
    report=batch_hostworker.validate_payload(payload_path);payload=report['payload'];base=Path(payload_path).absolute().parent
    protocol=batch.load(batch._verify(base,payload['protocol_pin']))
    plan=report['reader_plan']
    with batch._new_output(out) as stage:
        batch._copy_pin(base,payload['protocol_pin'],stage,'protocol.json')
        documents=[]
        for entry in plan:
            pin=entry['source_pin'];name='sources/'+Path(pin['path']).name
            batch._copy_pin(base,pin,stage,name)
            documents.append(dict(source_pin=pin,copied_source_path=name,raw_parse=parse_file(stage/name,entry,runtime=payload['runtime'])))
        data=dict(schema_version='file-readings/1',binding=binding(payload,protocol),runtime=payload['runtime'],reader_plan=plan,documents=documents,files=_file_map(stage,set()),scientific_classification='not_performed',review=dict(REVIEW),analysis_ready=False)
        batch._write(stage/'file-readings.json',data)
        validate_file_readings(stage/'file-readings.json')
    return Path(out).absolute()/'file-readings.json'


def validate_file_readings(path, *, replay=True, expected_binding=None, expected_runtime=None):
    path=Path(path).absolute();root=path.parent;data=batch.load(batch._safe(root,path.name))
    require(isinstance(data,dict) and set(data)==RAW_KEYS and data['schema_version']=='file-readings/1','Invalid file readings schema')
    require(data['analysis_ready'] is False and _review(data['review'],REVIEW) and data['scientific_classification']=='not_performed','Raw reading cannot claim scientific/human approval')
    _verify_map(root,data['files'],path.name)
    protocol=batch.load(batch._safe(root,'protocol.json'));_binding_schema(data['binding'],protocol)
    pin=data['binding']['protocol_pin'];batch._verify(root,dict(pin,path='protocol.json'))
    require(expected_binding is None or data['binding']==expected_binding,'File readings differ from actual claim binding')
    runtime=data['runtime'];require(isinstance(runtime,dict) and runtime.get('worker_projection')=='trusted_scripts_only','Worker runtime projection required')
    require(expected_runtime is None or runtime==expected_runtime,'File readings differ from actual runtime')
    options=runtime.get('options',{});require(options.get('sha256')==batch.fingerprint(options.get('value')),'Runtime options hash differs')
    require(data['reader_plan']==options.get('value',{}).get('file_readings',{}).get(data['binding']['job_id']),'Reader plan differs from bound runtime config')
    validate_plan(data['reader_plan'],data['binding']['source_pins'])
    require(isinstance(data['documents'],list) and len(data['documents'])==len(data['reader_plan']),'Document set differs')
    expected_files={'protocol.json'}
    for document,entry in zip(data['documents'],data['reader_plan']):
        require(isinstance(document,dict) and set(document)=={'source_pin','copied_source_path','raw_parse'},'Invalid document schema')
        require(document['source_pin']==entry['source_pin'],'Document source differs')
        name='sources/'+Path(entry['source_pin']['path']).name
        require(document['copied_source_path']==name,'Source copy path differs');expected_files.add(name)
        source=batch._verify(root,dict(entry['source_pin'],path=name))
        if replay:
            trusted=parse_file(source,entry,runtime=runtime)
            same=(batch.canonical(document['raw_parse'])==batch.canonical(trusted)
                  if entry['format_reader'] in ('pdf-layout-lines@1','local-archive-members@1') else document['raw_parse']==trusted)
            require(same,'Raw parse differs from trusted replay')
    require(set(data['files'])==expected_files,'Unreferenced raw package files')
    return dict(validated=bool(replay),sources_verified=True,binding_verified_against_claim=expected_binding is not None,replay_performed=bool(replay),raw_parse_verified=bool(replay),all_sources_read=all(d['raw_parse'].get('status')=='read' and d['raw_parse'].get('complete') is True for d in data['documents']),notes_schema_verified=False,notes_source_spans_verified=False,notes_semantics_verified=False,analysis_ready=False,documents=data['documents'],binding=data['binding'],runtime=runtime,reachable_files=[path.name]+sorted(data['files']))


def _channels(parsed, *, source_pin=None):
    """Explicit trusted physical channels only, never arbitrary recursive text."""
    result=[];fmt=parsed['format']
    if fmt=='zip' and parsed.get('format_reader')=='local-archive-members@1':
        require(source_pin is not None,'Trusted ZIP source occurrence required')
        batch._check_pin(source_pin)
        if not parsed['inventory_complete']:
            require(parsed['root_source'] is None and not parsed['nodes'] and not parsed['selected_documents'],'Failed ZIP cannot expose channels')
            return []
        require(batch.canonical(parsed['root_source'])==batch.canonical({k:source_pin[k] for k in ('sha256','bytes')}),'ZIP root source differs')
        for document in parsed['selected_documents']:
            for locator,text in _channels(document['raw_parse']):
                require(isinstance(locator,dict) and all(isinstance(k,str) and (isinstance(v,str) or type(v) is int)
                        for k,v in locator.items()),'Flat physical ZIP leaf locator required')
                value=dict(kind='zip_member',root_source_path=source_pin['path'],node_id=document['node_id'],format=document['raw_parse']['format'])
                value.update({'leaf__'+k:v for k,v in locator.items()});result.append((value,text))
    elif fmt=='pdf' and parsed.get('status') in ('read','partial'):
        result=[(dict(kind='pdf_page_line',physical_page=page['physical_page'],line_number=line['line_number']),line['text']) for page in parsed['pages'] for line in page['lines']]
    elif fmt=='txt':result=[(v['locator'],v['text']) for v in parsed.get('lines',[])]
    elif fmt=='xml':result=[(v['locator'],v['text']) for v in parsed.get('channels',[])]
    elif fmt in ('csv','tsv'):result=[(c['locator'],c['text']) for r in parsed.get('records',[]) for c in r['cells']]
    elif fmt=='xlsx':
        for sheet in parsed.get('sheets',[]):
            for row in sheet['rows']:
                for cell in row['cells']:
                    value=cell.get('text')
                    if isinstance(value,str):result.append((cell['locator'],value))
    elif fmt=='docx':
        result=[(v['locator'],v['text']) for v in parsed.get('blocks',[]) if v['kind']=='paragraph']
        result.extend((c['locator'],c['text']) for t in parsed.get('tables',[]) for r in t['rows'] for c in r['cells'])
    return result


def _text(value, nullable=False):
    require((value is None and nullable) or (isinstance(value,str) and bool(value.strip()) and len(value)<=1000000),'Nonempty bounded text required')


def _span(value, text, *, empty=False):
    require(isinstance(value,list) and len(value)==2 and all(type(v) is int for v in value) and 0<=value[0]<=value[1]<=len(text) and (empty or value[0]<value[1]),'Invalid decoded-character span')
    return text[value[0]:value[1]]


def _validate_notes(data, raw):
    zip_entries=[entry for entry in raw.get('reader_plan',[]) if
                 (entry['format'],entry['format_reader'])==('zip','local-archive-members@1')]
    if pdf_entries_validated(zip_entries):local_zip_reader._utf8(data)
    def locator_matches(trusted, candidate):
        if trusted.get('kind')=='zip_member':
            if trusted.get('leaf__kind')=='pdf_page_line':
                return (isinstance(candidate,dict) and set(candidate)=={'kind','root_source_path','node_id','format','leaf__kind','leaf__physical_page','leaf__line_number'}
                        and all(type(candidate[key]) is int and candidate[key]>0 for key in ('leaf__physical_page','leaf__line_number'))
                        and batch.canonical(trusted)==batch.canonical(candidate))
            return (isinstance(candidate,dict) and batch.canonical(trusted)==batch.canonical(candidate))
        if trusted.get('kind')=='pdf_page_line':
            return (isinstance(candidate,dict) and set(candidate)=={'kind','physical_page','line_number'}
                    and candidate['kind']=='pdf_page_line'
                    and all(type(candidate[key]) is int and candidate[key]>0 for key in ('physical_page','line_number'))
                    and trusted==candidate)
        return trusted==candidate
    require(isinstance(data['records'],list) and isinstance(data['coverage_notes'],list),'Notes/coverage lists required')
    documents={};seen_channels={}
    for document in raw['documents']:
        sha=document['source_pin']['sha256'];documents.setdefault(sha,[])
        seen=seen_channels.setdefault(sha,set())
        for channel in _channels(document['raw_parse'],source_pin=document['source_pin']):
            # Trusted physical locators are flat scalar mappings. Keep the full
            # locator AND text in the key; distinct text must remain ambiguous.
            key=(frozenset(channel[0].items()),channel[1])
            if key not in seen:
                seen.add(key);documents[sha].append(channel)
    require(len(data['coverage_notes'])==len(documents) and {c.get('source_sha256') for c in data['coverage_notes'] if isinstance(c,dict)}==set(documents),'Every own source requires exactly one coverage note')
    ids={};unknown={'unknown','not_applicable'}
    required={'note_id','context','field','origin','value_status','lexical','evidence','role','unit','n','questions','review','analysis_ready'}
    for note in data['records']:
        require(isinstance(note,dict) and set(note)==required,'Invalid note schema')
        batch._identifier(note['note_id']);require(note['note_id'] not in ids,'Duplicate note ID');ids[note['note_id']]=note
        require(_review(note['review'],AI_REVIEW) and note['analysis_ready'] is False,'Notes require AI-unreviewed status')
        context=note['context'];require(isinstance(context,dict) and set(context)=={'paper_id','study','group','timepoint','outcome','stratum'} and context['paper_id']==raw['binding']['paper_id'],'Note context/paper differs')
        for key,value in context.items():_text(value,nullable=key!='paper_id')
        _text(note['field']);require(note['origin'] in ('source_reported','raw_observation','secondary_meta','unknown','not_applicable'),'Invalid note origin')
        require(note['value_status'] in ('source_lexical','ambiguous','not_reported','unreadable','not_applicable'),'Invalid note value status')
        require(isinstance(note['questions'],list),'Questions list required')
        for q in note['questions']:_text(q)
        for key in ('role','unit'):
            assertion=note[key];require(isinstance(assertion,dict) and set(assertion)=={'value','status'} and assertion['status'] in ('ai_claimed','unknown','not_applicable'),'Invalid AI assertion')
            _text(assertion['value'],nullable=True)
            require((assertion['value'] is not None) if assertion['status']=='ai_claimed' else assertion['value'] is None,'Claimed assertion requires a value; unknown/not-applicable must retain null')
        count=note['n'];require(isinstance(count,dict) and set(count)=={'lexical','counting_unit','tier','status','evidence_note_id'} and count['tier'] in ('design_n','sampled_n','analysed_n','unknown') and count['status'] in ('ai_claimed','unknown','not_applicable'),'Invalid n assertion')
        _text(count['lexical'],nullable=True);_text(count['counting_unit'],nullable=True)
        if count['status']=='ai_claimed':
            require(count['lexical'] is not None,'Claimed n requires exact lexical value');_text(count['evidence_note_id'])
        else:require(count['lexical'] is None and count['counting_unit'] is None and count['tier']=='unknown' and count['evidence_note_id'] is None,'Unknown/not-applicable n must retain null values and unknown tier')
        if any(note[k]['status']=='unknown' for k in ('role','unit','n')) or note['origin']=='unknown' or note['value_status'] in ('ambiguous','not_reported','unreadable') or any(v is None for v in context.values()) or (count['status']=='ai_claimed' and (count['counting_unit'] is None or count['tier']=='unknown')):require(bool(note['questions']),'Unknown claims require unresolved questions')
        e=note['evidence'];require(isinstance(e,dict) and set(e)=={'source_sha256','locator','quote','quote_span','token_span'},'Invalid note evidence')
        require(e['source_sha256'] in documents,'Note source outside own source pins')
        matches=[text for locator,text in documents[e['source_sha256']] if locator_matches(locator,e['locator'])]
        require(len(matches)==1,'Note locator does not resolve uniquely');physical=matches[0]
        require(_span(e['quote_span'],physical)==e['quote'],'Note quote differs from physical source')
        lexical=note['lexical']
        if lexical is None:
            require(e['token_span'] is None and note['value_status']!='source_lexical','Missing lexical token requires null span and nonreported/ambiguous status')
        else:
            _text(lexical);require(note['value_status'] in ('source_lexical','ambiguous'),'Value status contradicts lexical token')
            require(_span(e['token_span'],physical)==lexical,'Lexical token differs from physical source')
            a,b=e['token_span'];q1,q2=e['quote_span'];require(q1<=a<b<=q2,'Token must be inside the same physical quote')
            for match in PRINTED_NUMBER.finditer(physical):
                begin,stop=match.span()
                if physical[begin]=='-' and physical[:begin].endswith('+/'):begin+=1
                if a<stop and b>begin:require(a<=begin and b>=stop,'Token crops a complete printed numeric lexeme')
    for note in data['records']:
        count=note['n']
        if count['lexical'] is None:require(count['evidence_note_id'] is None,'Unknown n cannot cite a guessed count')
        else:
            ref=ids.get(count['evidence_note_id']);require(ref is not None and ref['lexical']==count['lexical'],'n requires exact source-bound matching count note')
    for coverage in data['coverage_notes']:
        require(isinstance(coverage,dict) and set(coverage)=={'source_sha256','searched_locators','target_scope','gaps','questions'},'Invalid coverage-note schema')
        require(coverage['source_sha256'] in documents,'Coverage outside own sources');_text(coverage['target_scope'])
        available=[loc for loc,text in documents[coverage['source_sha256']]]
        require(isinstance(coverage['searched_locators'],list) and all(any(locator_matches(trusted,loc) for trusted in available) for loc in coverage['searched_locators']),'Coverage locator differs')
        for key in ('gaps','questions'):
            require(isinstance(coverage[key],list),'Coverage questions/gaps must be lists')
            for value in coverage[key]:_text(value)


def write_semantic_notes(raw_path, records, coverage_notes, out):
    """Seal original AI assertions in a new root above the immutable raw package.

    Example: output/raw/file-readings.json -> output/semantic-notes.json.
    No draft, log or return files may be left outside this closed file map.
    """
    raw_path=Path(raw_path).absolute();out=Path(out).absolute();validate_file_readings(raw_path)
    require(not out.exists(),'Notes output exists');relative=raw_path.relative_to(out.parent).as_posix();batch._relative(relative)
    require(len(Path(relative).parts)>1,'Notes must be above the raw package')
    raw=batch.load(raw_path)
    data=dict(schema_version='semantic-notes/1',binding=raw['binding'],raw_package_pin=batch._pin(out.parent,relative),files=_file_map(out.parent,set()),records=copy.deepcopy(records),coverage_notes=copy.deepcopy(coverage_notes),review=dict(AI_REVIEW),analysis_ready=False)
    _validate_notes(data,raw)
    expected={relative,*((Path(relative).parent/name).as_posix() for name in raw['files'])}
    require(set(data['files'])==expected,'Unreferenced draft/output outside raw graph')
    batch._write(out,data)
    return out


def validate_semantic_notes(path, *, replay=True, expected_binding=None, expected_runtime=None):
    path=Path(path).absolute();root=path.parent;data=batch.load(batch._safe(root,path.name))
    require(isinstance(data,dict) and set(data)==NOTES_KEYS and data['schema_version']=='semantic-notes/1','Invalid semantic notes schema')
    require(_review(data['review'],AI_REVIEW) and data['analysis_ready'] is False,'Notes cannot claim human/scientific approval')
    _verify_map(root,data['files'],path.name)
    raw_path=batch._verify(root,data['raw_package_pin']);require(raw_path.parent!=root,'Notes root must be above raw package')
    report=validate_file_readings(raw_path,replay=replay,expected_binding=expected_binding,expected_runtime=expected_runtime);raw=batch.load(raw_path)
    require(data['binding']==raw['binding'],'Notes binding differs from raw package')
    expected={data['raw_package_pin']['path'],*((raw_path.parent/root_name).relative_to(root).as_posix() for root_name in raw['files'])}
    require(set(data['files'])==expected,'Unreferenced note files')
    _validate_notes(data,raw)
    report.update(notes_schema_verified=True,notes_source_spans_verified=bool(replay),notes_semantics_verified=False,reachable_files=[path.name]+sorted(data['files']))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('plan');p.add_argument('source_pins',type=Path)
    p=sub.add_parser('read');p.add_argument('payload',type=Path);p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('notes');p.add_argument('raw',type=Path);p.add_argument('draft',type=Path);p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('validate');p.add_argument('artifact',type=Path)
    args=parser.parse_args()
    if args.command=='plan':result=reader_plan(batch.load(args.source_pins))
    elif args.command=='read':result=str(read_files(args.payload,args.out))
    elif args.command=='notes':
        draft=batch.load(args.draft);require(set(draft)=={'records','coverage_notes'},'Draft requires records and coverage_notes only')
        result=str(write_semantic_notes(args.raw,draft['records'],draft['coverage_notes'],args.out))
    else:
        data=batch.load(args.artifact);validator=validate_semantic_notes if data.get('schema_version')=='semantic-notes/1' else validate_file_readings
        result=validator(args.artifact)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
