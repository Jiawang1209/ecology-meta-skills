"""Conservative local-v2 table and narrative proof adapters, no parsing."""
import re

import candidate_locations as locations
import file_readings as raw
import batch_jobs as batch

PROOF_KEYS={'value_evidence_id','role_header_evidence_id','row_kind_evidence_id','context_evidence_ids','count_unit_evidence_id','count_scope_evidence_id','region'}
LABELS={'mean':'Mean','sd':'SD','se':'SE','design_n':'Design n','sampled_n':'Sampled n','analysed_n':'Analysed n','n':'Analysed n'}
CONTEXT=('group','timepoint','outcome','unit')


def _segments(path):
    return [p.split('[',1)[0].rsplit(':',1)[-1] for p in path.split('/') if p]


def resolve(document,ref):
    parsed=document['raw_parse'];fmt=document['format']
    if fmt in ('csv','tsv','xlsx'):
        result=locations.resolve_location('1.1',parsed,ref)
        result['worksheet']=(document['node_id'],result.get('worksheet','delimited-records'))
        return result
    if fmt=='xml':
        raw.require(isinstance(ref,dict) and set(ref)=={'kind','element_path'} and ref.get('kind')=='xml_element' and isinstance(ref.get('element_path'),str),'Exact XML element path required')
        path=ref['element_path'];parts=_segments(path)
        raw.require(parts and parts[-1]=='p' and not any(n in ('table','td','th') for n in parts[:-1]),'Only XML narrative p outside tables is supported')
        raw.require(not any(c['locator']['element_path'].startswith(path+'/') and _segments(c['locator']['element_path'])[-1] in ('td','th') for c in parsed.get('channels',[])),'XML paragraph containing cells is not narrative')
    channels=[text for locator,text in raw._channels(parsed) if batch.canonical(locator)==batch.canonical(ref)]
    raw.require(len(channels)==1,'Local evidence requires exact typed physical channel')
    return dict(text=channels[0],numeric_eligible=True,source_kind=fmt,tabular=False,worksheet=None,physical_context=channels[0])


def _coordinate(ev):
    ref=ev['ref']
    if ref['kind']=='delimited_cell':return locations._positive(ref['record']),locations._positive(ref['physical_cell'])
    raw.require(ref['kind']=='xlsx_cell','Table proof requires actual physical cell')
    return locations._address(ref['cell'])


def _all_cells(document,worksheet):
    parsed=document['raw_parse']
    if document['format'] in ('csv','tsv'):
        return {(row['record'],cell['physical_cell']):cell['text'] for row in parsed['records'] for cell in row['cells']}
    sheet=next(s for s in parsed['sheets'] if s['sheet_id']==worksheet[1])
    return {locations._address(cell['cell']):cell['text'] for row in sheet['rows'] for cell in row['cells']}


def verify(key,field,candidate,evidence,document):
    proof=field.get('table_proof')
    raw.require(isinstance(proof,dict) and set(proof)==PROOF_KEYS,'Reported table scalar requires exact table_proof')
    value_id=proof['value_evidence_id'];fragments=field['token']['fragments']
    raw.require(len(fragments)==1 and fragments[0]['evidence_id']==value_id,'Table value proof must be the exact numeric fragment')
    value=evidence.get(value_id);raw.require(value is not None and value['_tabular'] and value['_numeric_eligible'],'Table value requires eligible physical numeric storage')
    worksheet=value['_worksheet'];row,col=_coordinate(value)
    def item(eid):
        ev=evidence.get(eid) if isinstance(eid,str) else None
        raw.require(ev is not None and ev['scope']=='local' and ev['node_id']==candidate['node_id'] and ev['_tabular'] and ev['_worksheet']==worksheet and ev['quote']==ev['_physical_text'],'Table proof must use complete local cells on the same worksheet')
        return ev
    item(value_id)
    cells=_all_cells(document,worksheet)
    region=proof['region'];prefix='row' if document['format']=='xlsx' else 'record'
    raw.require(isinstance(region,dict) and set(region)=={'first_'+prefix,'last_'+prefix},'Exact table region required')
    first=locations._positive(region['first_'+prefix]);last=locations._positive(region['last_'+prefix]);rows={r for r,c in cells}
    raw.require(first<=row<=last and first in rows and last in rows,'Table value/region must use actual worksheet rows')
    raw.require(key in LABELS,'Unsupported table statistic header grammar')
    header=item(proof['role_header_evidence_id']);hr,hc=_coordinate(header);label=LABELS[key]
    count=key in ('design_n','sampled_n','analysed_n','n')
    header_text=header['_physical_text'];clause=None
    if count:
        clause=re.fullmatch(re.escape(label)+r' \(([^;\r\n]+); ([^;\r\n]+); rows ([1-9][0-9]*)-([1-9][0-9]*)\)',header_text,re.I)
    raw.require(header_text.casefold()==label.casefold() or clause is not None,'Table role header must match a full frozen label')
    if clause is not None:
        raw.require((clause[1],clause[2],int(clause[3]),int(clause[4]))==(field['count_unit'],field['scope'],first,last),'Bounded count role header unit/scope/region differs')
    raw.require(hr<first and hc==col,'Table role header must precede region in the same column')
    raw.require(proof['role_header_evidence_id'] in field.get('role_evidence',[]),'Actual header must be direct role evidence')
    # Any intervening populated non-scalar cell interrupts the selected header's
    # bounded column scope. Unknown/model/median labels must not inherit Mean;
    # ambiguous notes and unit rows stay pending rather than adding vocabulary.
    raw.require(not any(hr<r<row and c==col and isinstance(text,str) and text and locations.SCALAR.fullmatch(text) is None for (r,c),text in cells.items()),'Intervening non-scalar cell interrupts table header scope')
    kind=item(proof['row_kind_evidence_id']);kr,kc=_coordinate(kind)
    summary=kind['_physical_text']=='Group summary' and kr==row
    caption=re.fullmatch(r'Group means; rows ([1-9][0-9]*)-([1-9][0-9]*)',kind['_physical_text'])
    summary=summary or caption is not None and kr<first and (int(caption[1]),int(caption[2]))==(first,last)
    raw.require(summary and candidate['role']=='group_summary','Table scalar requires actual group-summary row/caption')
    # The selected statistic's header through the region's first row bounds
    # the active header band, including split-row explicit row metadata.
    # A caption may fill absent metadata, but cannot override a non-summary kind;
    # Row type columns belonging to earlier tables have no authority here.
    explicit_kinds=[cells.get((row,c),'') for (r,c),text in cells.items() if hr<=r<first and text=='Row type']
    raw.require(all(not text or text=='Group summary' for text in explicit_kinds),'Explicit table row kind conflicts with group-summary proof')
    raw.require(not any(r==row and isinstance(text,str) and text.casefold() in ('raw observation','model statistic','model estimate','correlation') for (r,c),text in cells.items()),'Raw/model/correlation row cannot borrow a summary caption')
    context=proof['context_evidence_ids']
    raw.require(isinstance(context,dict) and set(context)==set(CONTEXT),'Table proof requires group/time/outcome/unit context cells')
    for name,eid in context.items():
        ev=item(eid);field_context=candidate['fields'][name]
        raw.require(_coordinate(ev)[0]==row and field_context['status']=='reported' and field_context['value']==ev['_physical_text'] and eid in field_context['evidence'],'Table context must bind actual row literal')
    if count:
        unit=field['count_unit'];scope=field['scope']
        for name,text in [('count_unit_evidence_id',unit),('count_scope_evidence_id',scope)]:
            ev=item(proof[name]);er,ec=_coordinate(ev)
            direct=er==row and ev['_physical_text']==text
            bounded=clause is not None and ev['_position_key']==header['_position_key'] and (clause[1],clause[2],int(clause[3]),int(clause[4]))==(unit,scope,first,last)
            raw.require(direct or bounded,'Count unit/scope must be exact same-row cells or bounded same-column clause')
    else:raw.require(proof['count_unit_evidence_id'] is None and proof['count_scope_evidence_id'] is None,'Non-count table proof must not declare count scope')
    # Exact proof reuse for n and analysed_n, distinct acceptance subjects later.
    return batch.canonical(dict(proof=proof,token=field['token'],count_unit=field.get('count_unit'),scope=field.get('scope')))
