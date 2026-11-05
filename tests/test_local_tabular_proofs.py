"""Synthetic actual table geometry and XML narrative scope for local v2."""
import copy
import csv
import io
from xml.sax.saxutils import escape

import test_local_candidate_sources as sources
import test_batch_jobs as b
import file_readings as raw
import local_candidates as local
import supplement_candidates as shared
from test_xlsx_reader import workbook, worksheet, relationship

HEADERS=['Row type','Group','Timepoint','Outcome','Unit','Mean','SD','Analysed n','Count unit','Count scope']
VALUES=['Group summary','Control','final','response','mg/kg','10','2','3','plots','per group']


class TabularProofTests(sources.LocalSourcesTests):
    def prepare_table(self,fmt='csv',rows=None,*,numeric_override=None,value_row=2,kind_cell=None,**xlsx_options):
        rows=rows or [HEADERS,VALUES]
        if fmt=='xlsx':
            xml=''
            for i,row in enumerate(rows,1):
                cells=''
                for j,value in enumerate(row):
                    cell=chr(65+j)+str(i)
                    if numeric_override and cell in numeric_override:cells+=numeric_override[cell]
                    else:cells+=('<c r="'+cell+'"><v>'+value+'</v></c>' if i>1 and j in (5,6,7) else '<c r="'+cell+'" t="inlineStr"><is><t>'+escape(value)+'</t></is></c>')
                xml+='<row r="'+str(i)+'">'+cells+'</row>'
            body=workbook(xml,**xlsx_options)
        else:
            stream=io.StringIO(newline='');writer=csv.writer(stream,delimiter='\t' if fmt=='tsv' else ',');writer.writerows(rows);body=stream.getvalue().encode()
        self.prepare_v2(direct=('body.'+fmt,body));report=local.validate_candidates(self.cp);doc=next(iter(report['documents'].values()))
        identity={k:doc[k] for k in ('node_id','document_sha256','reading_id')};evidence=[];ids={}
        for ref,text in raw._channels(doc['raw_parse']):
            if not text:continue
            eid='E'+str(len(evidence));evidence.append(dict(evidence_id=eid,**identity,scope='cross_object' if fmt=='xlsx' and ref['sheet_id']!='42' else 'local',ref=ref,quote=text,quote_start=0))
            if fmt=='xlsx':ids[(ref['cell'],ref['sheet_id'])]=eid
            else:ids[(ref['record'],ref['physical_cell'])]=eid
        def at(row,col,sheet='42'):return ids[(chr(64+col)+str(row),sheet)] if fmt=='xlsx' else ids[(row,col)]
        fields={k:dict(value=None,status='not_reported',reason='Synthetic unresolved',evidence=[]) for k in shared.CONTEXT_FIELDS+shared.NUMERIC_FIELDS}
        contexts={k:at(value_row,col) for k,col in [('group',2),('timepoint',3),('outcome',4),('unit',5)]}
        for k,eid in contexts.items():fields[k]=dict(value=next(e['quote'] for e in evidence if e['evidence_id']==eid),status='reported',reason='Actual row literal',evidence=[eid])
        region={'first_row':value_row,'last_row':value_row} if fmt=='xlsx' else {'first_record':value_row,'last_record':value_row}
        for key,col in [('mean',6),('sd',7),('analysed_n',8),('n',8)]:
            eid=at(value_row,col);value=next(e['quote'] for e in evidence if e['evidence_id']==eid)
            fields[key]=dict(value=value,status='reported',reason='Actual summary row',evidence=[eid],role_evidence=[at(1,col)],token=dict(text=value,fragments=[dict(evidence_id=eid,start=0,end=len(value))]),table_proof=dict(value_evidence_id=eid,role_header_evidence_id=at(1,col),row_kind_evidence_id=at(*(kind_cell or (value_row,1))),context_evidence_ids=contexts,count_unit_evidence_id=at(value_row,9) if key in ('n','analysed_n') else None,count_scope_evidence_id=at(value_row,10) if key in ('n','analysed_n') else None,region=region))
            if key in ('n','analysed_n'):fields[key].update(count_unit='plots',scope='per group')
        candidate=dict(candidate_id='A',**identity,role='group_summary',summary_kind='mean',dispersion_kind='SD',value_origin='author_direct',raw_text='Synthetic physical table',fields=fields,evidence=evidence,review={'status':'unreviewed'})
        self.data['candidates']=[candidate];self.data['coverage'][0].update(status='candidates_recorded');self.save(self.data)
        self.at=at
        return self.cp

    def test_real_csv_tsv_xlsx_summary_proofs(self):
        for fmt in ('csv','tsv','xlsx'):
            case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups);case.prepare_table(fmt)
            with self.subTest(fmt=fmt):self.assertTrue(local.validate_candidates(case.cp)['validated'])

    def test_table_proof_is_required_and_geometry_is_actual(self):
        self.prepare_table();base=copy.deepcopy(self.data)
        mutations=[lambda d:d['candidates'][0]['fields']['mean'].pop('table_proof'),lambda d:d['candidates'][0]['fields']['mean']['table_proof'].update(role_header_evidence_id=self.at(1,7)),lambda d:d['candidates'][0]['fields']['mean']['table_proof'].update(row_kind_evidence_id=self.at(1,1)),lambda d:d['candidates'][0]['fields']['mean']['table_proof']['region'].update(first_record=True),lambda d:d['candidates'][0]['fields']['mean']['table_proof']['region'].update(last_record=3),lambda d:d['candidates'][0]['fields']['mean']['table_proof']['context_evidence_ids'].update(group=self.at(2,4)),lambda d:d['candidates'][0]['fields']['analysed_n'].update(count_unit='plants')]
        for mutate in mutations:
            d=copy.deepcopy(base);mutate(d)
            with self.subTest(mutate=mutate):self.assertRaises(ValueError,local.validate_candidates,self.save(d))

    def test_raw_row_and_substring_header_are_not_summary_proof(self):
        for headers,values in [(HEADERS,['Raw observation']+VALUES[1:]),(HEADERS[:5]+['Mean model estimate']+HEADERS[6:],VALUES),(HEADERS[:7]+['Design n']+HEADERS[8:],VALUES)]:
            case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups);case.prepare_table(rows=[headers,values])
            self.assertRaises(ValueError,local.validate_candidates,case.cp)

    def test_xlsx_cross_sheet_and_formula_are_not_measurements(self):
        self.prepare_table('xlsx',sheets='<sheet name="summary" sheetId="42" r:id="rActual"/><sheet name="other" sheetId="99" r:id="rOther"/>',workbook_rels=relationship('rActual','worksheets/unusual7.xml')+relationship('rOther','worksheets/other.xml'),extra=[('xl/worksheets/other.xml',worksheet('<row r="1"><c r="F1" t="inlineStr"><is><t>Mean</t></is></c></row>'))])
        self.assertTrue(local.validate_candidates(self.cp)['validated'])
        d=copy.deepcopy(self.data);d['candidates'][0]['fields']['mean']['table_proof']['role_header_evidence_id']=self.at(1,6,'99');self.assertRaises(ValueError,local.validate_candidates,self.save(d))

    def test_xlsx_formula_cached_boolean_and_merged_numeric_reject(self):
        for cell,extra in [('<c r="F2"><f>5+5</f><v>10</v></c>',{}),('<c r="F2" t="b"><v>1</v></c>',{}),('<c r="F2"><v>10</v></c>',{'sheet_extra':'<mergeCells count="1"><mergeCell ref="E2:F2"/></mergeCells>'})]:
            case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups);case.prepare_table('xlsx',numeric_override={'F2':cell},**extra)
            self.assertRaises(ValueError,local.validate_candidates,case.cp)

    def test_delimited_multiline_and_intervening_header(self):
        values=VALUES.copy();values[1]='Control,\narm'
        self.prepare_table(rows=[HEADERS,values]);self.assertTrue(local.validate_candidates(self.cp)['validated'])
        case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups)
        case.prepare_table(rows=[HEADERS,HEADERS,VALUES],value_row=3)
        self.assertRaises(ValueError,local.validate_candidates,case.cp)

    def test_ambiguous_second_header_cannot_borrow_earlier_mean(self):
        headers=HEADERS.copy();headers[5]='Mean model estimate'
        self.prepare_table(rows=[HEADERS,headers,VALUES],value_row=3)
        for key in ('sd','n','analysed_n'):
            self.data['candidates'][0]['fields'][key]=dict(value=None,status='not_reported',reason='Isolate mean header conflict',evidence=[])
        self.assertRaises(ValueError,local.validate_candidates,self.save(self.data))

    def test_bounded_caption_and_count_header(self):
        headers=HEADERS.copy();headers[0]='Group means; rows 2-2';headers[7]='Analysed n (plots; per group; rows 2-2)'
        self.prepare_table(rows=[headers,VALUES])
        for field in self.data['candidates'][0]['fields'].values():
            if 'table_proof' in field:
                proof=field['table_proof'];proof['row_kind_evidence_id']=self.at(1,1)
                if proof['count_unit_evidence_id'] is not None:proof['count_unit_evidence_id']=proof['count_scope_evidence_id']=self.at(1,8)
        self.assertTrue(local.validate_candidates(self.save(self.data))['validated'])

    def test_count_header_bounds_must_match_even_with_direct_scope_cells(self):
        for text in ('Analysed n (plots; per group; rows 3-3)','Analysed n (plants; per plant; rows 2-2)'):
            headers=HEADERS.copy();headers[7]=text
            case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups);case.prepare_table(rows=[headers,VALUES])
            self.assertRaises(ValueError,local.validate_candidates,case.cp)

    def caption_mean_case(self,fmt,row_kind,*,explicit=True,earlier_table=False,split_header=False):
        headers=HEADERS.copy();headers[0]='Row type' if explicit else 'Notes'
        values=VALUES.copy();values[0]=row_kind
        if earlier_table:
            rows=[HEADERS,['Raw observations']+VALUES[1:],['']*10,headers,values]
            header_row,value_row=4,5
            rows[3][0]='Group means; rows 5-5'
            caption_row=4
        else:
            caption=HEADERS.copy();caption[0]='Group means; rows 3-3'
            rows=[caption,headers,values];header_row,value_row,caption_row=2,3,1
            if split_header:
                rows[1][5:8]=['','',''];header_row=1
        overrides={}
        if fmt=='xlsx':
            for col in ('F','G','H'):
                address=col+str(header_row);text=rows[header_row-1][ord(col)-65]
                overrides[address]='<c r="'+address+'" t="inlineStr"><is><t>'+escape(text)+'</t></is></c>'
                if split_header:
                    address=col+'2';overrides[address]='<c r="'+address+'" t="inlineStr"><is><t></t></is></c>'
        self.prepare_table(fmt,rows=rows,value_row=value_row,kind_cell=(caption_row,1),numeric_override=overrides)
        fields=self.data['candidates'][0]['fields']
        for key in ('sd','n','analysed_n'):
            fields[key]=dict(value=None,status='not_reported',reason='Isolate row-kind authority for mean',evidence=[])
        mean=fields['mean'];mean['role_evidence']=[self.at(header_row,6)]
        mean['table_proof'].update(role_header_evidence_id=self.at(header_row,6),row_kind_evidence_id=self.at(caption_row,1))
        return self.save(self.data)

    def test_caption_cannot_override_explicit_non_summary_row_kind(self):
        for fmt in ('csv','tsv','xlsx'):
            for kind in ('Raw observations','Unclassified row kind'):
                case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups)
                with self.subTest(fmt=fmt,kind=kind):
                    self.assertRaises(ValueError,local.validate_candidates,case.caption_mean_case(fmt,kind))

    def test_caption_row_kind_controls_use_applicable_header(self):
        for fmt in ('csv','tsv','xlsx'):
            for kind,explicit,earlier in [('Group summary',True,False),('',True,False),('Unclassified row kind',False,False),('Raw observations',False,True)]:
                case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups)
                with self.subTest(fmt=fmt,kind=kind,explicit=explicit,earlier=earlier):
                    self.assertTrue(local.validate_candidates(case.caption_mean_case(fmt,kind,explicit=explicit,earlier_table=earlier))['validated'])

    def test_caption_cannot_override_explicit_kind_in_split_header_band(self):
        for fmt in ('csv','tsv','xlsx'):
            for kind in ('Raw observations','Unclassified row kind'):
                case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups)
                with self.subTest(fmt=fmt,kind=kind):
                    self.assertRaises(ValueError,local.validate_candidates,case.caption_mean_case(fmt,kind,split_header=True))

    def test_split_header_caption_positive_controls(self):
        for fmt in ('csv','tsv','xlsx'):
            for kind,explicit in [('Group summary',True),('',True),('Unclassified row kind',False)]:
                case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups)
                with self.subTest(fmt=fmt,kind=kind,explicit=explicit):
                    self.assertTrue(local.validate_candidates(case.caption_mean_case(fmt,kind,explicit=explicit,split_header=True))['validated'])

    def test_earlier_scalar_data_row_does_not_interrupt_header(self):
        self.prepare_table(rows=[HEADERS,VALUES,VALUES],value_row=3)
        self.assertTrue(local.validate_candidates(self.cp)['validated'])

    def test_xml_narrative_positive_and_table_paragraph_negative(self):
        for inner,valid in [('<p>'+sources.TEXT.splitlines()[0]+'</p>',True),('<table><tr><td><p>'+sources.TEXT.splitlines()[0]+'</p></td></tr></table>',False),('<p>'+sources.TEXT.splitlines()[0]+'<table><tr><td>1</td></tr></table></p>',False)]:
            case=TabularProofTests();case.setUp();self.addCleanup(case.doCleanups);case.prepare_v2(direct=('body.xml',('<article>'+inner+'</article>').encode()))
            doc=next(iter(local.validate_candidates(case.cp)['documents'].values()));case.fill(case.data,doc,count=False);case.save(case.data)
            if valid:self.assertTrue(local.validate_candidates(case.cp)['validated'])
            else:self.assertRaises(ValueError,local.validate_candidates,case.cp)


for _name in tuple(dir(sources.LocalSourcesTests)):
    if _name.startswith('test_') and _name not in vars(TabularProofTests):setattr(TabularProofTests,_name,None)
