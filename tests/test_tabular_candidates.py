"""Synthetic D3 sources: physical type/locator checks are not scientific gold."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import test_content_inventory as fixtures
import test_supplement_candidates as legacy
import test_xlsx_reader as xlsx_fixtures
import test_review_decisions as ledger_fixtures

sys.path.insert(0, str(legacy.SCRIPTS))
import attachment_readers as readers
import content_inventory as inventory
import supplement_candidates as candidates
import review_decisions as reviews
import reviewed_dataset as reviewed
try:
    import candidate_locations as locations
except ImportError:
    locations = None


class TabularCandidateTests(unittest.TestCase):
    save = legacy.CandidateTests.save
    linkage = legacy.CandidateTests.linkage
    event = ledger_fixtures.ReviewDecisionTests.event
    record = ledger_fixtures.ReviewDecisionTests.record

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def setup_source(self, body=None, suffix='csv', strict=True, version='1.1'):
        if body is None:
            body = b'group,mean,SD,analysed n,unit,outcome,timepoint\nControl,10,2,3,mg/kg,response,final\n'
        registry = fixtures.ContentInventoryTests.registered(self, body, suffix)
        content = inventory.inventory(registry, self.root/'inventory', content_version='1.1' if strict else '1.0')
        reading = readers.read_contents(content, self.root/'readings', reading_version='1.1')
        self.path = candidates.init_candidates(reading, self.root/'candidates', candidate_version=version)
        self.document = json.loads(reading.read_text())['documents'][0]
        return reading

    def fixture(self, xlsx=False):
        data=json.loads(self.path.read_text()); d=self.document
        identity=dict(node_id=d['source']['node_id'],document_sha256=d['source']['node_sha256'],reading_id=d['reading_id'])
        def ref(row,col):
            return dict(kind='xlsx_cell',sheet_id='42',cell=chr(64+col)+str(row),value_source='resolved_text' if row==1 or col in (1,5,6,7) else 'stored_numeric') if xlsx else dict(kind='delimited_cell',record=row,physical_cell=col)
        evidence=[]
        for eid,row,col,text in [('V',2,2,'10'),('D',2,3,'2'),('N',2,4,'3'),('C',1,2,'mean'),('DR',1,3,'SD'),('NR',1,4,'analysed n'),('G',2,1,'Control'),('U',2,5,'mg/kg'),('O',2,6,'response'),('T',2,7,'final')]:
            evidence.append(dict(evidence_id=eid,**identity,scope='local',ref=ref(row,col),quote=text))
        fields={key:dict(value=None,status='not_reported',reason='Synthetic unknown',evidence=[]) for key in candidates.CONTEXT_FIELDS+candidates.NUMERIC_FIELDS}
        for key,value,eid in [('outcome','response','O'),('group','Control','G'),('timepoint','final','T'),('unit','mg/kg','U')]:
            fields[key]=dict(value=value,status='reported',reason='Synthetic literal context',evidence=[eid])
        for key,value,eid,role in [('mean','10','V','C'),('sd','2','D','DR'),('analysed_n','3','N','NR'),('n','3','N','NR')]:
            fields[key]=dict(value=value,status='reported',reason='Synthetic author summary',evidence=[eid],role_evidence=[role],token=dict(text=value,fragments=[dict(evidence_id=eid,start=0,end=len(value))]))
            if key in ('n','analysed_n'):fields[key].update(count_unit='plot',scope='per group')
        data['candidates']=[dict(candidate_id='A',**identity,role='group_summary',summary_kind='mean',dispersion_kind='SD',value_origin='author_direct',raw_text='Synthetic summary: 10; 2; 3',fields=fields,evidence=evidence,review=dict(status='unreviewed'))]
        data['coverage'][0].update(status='candidates_recorded',reason='Synthetic author summary only')
        return data

    def xlsx(self):
        labels=['group','mean','SD','analysed n','unit','outcome','timepoint']
        first=''.join('<c r="'+chr(65+i)+'1" t="inlineStr"><is><t>'+t+'</t></is></c>' for i,t in enumerate(labels))
        second=''.join('<c r="'+chr(65+i)+'2"'+('><v>'+t+'</v>' if 1<=i<=3 else ' t="inlineStr"><is><t>'+t+'</t></is>')+'</c>' for i,t in enumerate(['Control','10','2','3','mg/kg','response','final']))
        return xlsx_fixtures.workbook('<row r="1">'+first+'</row><row r="2">'+second+'</row>')

    def test_explicit_version_strict_parent_and_default_stays_legacy(self):
        registry=fixtures.ContentInventoryTests.registered(self,b'x\n1\n','csv')
        content=inventory.inventory(registry,self.root/'inventory')
        reading=readers.read_contents(content,self.root/'readings',reading_version='1.1')
        self.assertRaises(ValueError,candidates.init_candidates,reading,self.root/'default')
        with self.assertRaisesRegex(ValueError,'content 1.1'):
            candidates.init_candidates(reading,self.root/'strict',candidate_version='1.1')

    def test_csv_and_xlsx_author_summary_and_portable_replay(self):
        self.setup_source(); self.save(self.fixture())
        self.assertTrue(candidates.validate_candidates(self.path)['validated'])
        shutil.move(self.path.parent,self.root/'moved');self.path=self.root/'moved/candidates.json'
        shutil.rmtree(self.root/'readings');shutil.rmtree(self.root/'inventory');shutil.rmtree(self.root/'registry')
        self.assertTrue(candidates.validate_candidates(self.path)['validated'])

    def test_xlsx_author_summary(self):
        self.setup_source(self.xlsx(),'xlsx');self.save(self.fixture(True))
        self.assertTrue(candidates.validate_candidates(self.path)['validated'])

    def test_resolver_actual_cell_types_merge_and_value_source(self):
        self.assertIsNotNone(locations,'D3 physical resolver is missing')
        p=self.root/'types.xlsx';p.write_bytes(xlsx_fixtures.workbook('<row r="1"><c r="A1"><v>10</v></c><c r="B1"><v>2</v></c><c r="C1" t="s"><v>0</v></c><c r="D1"><f>1+2</f><v>3</v></c><c r="E1" t="b"><v>1</v></c><c r="F1" t="e"><v>#N/A</v></c><c r="G1" t="d"><v>2020-01-01</v></c><c r="H1"/><c r="I1" s="1"><v>12</v></c></row>',shared='<si><t>12</t></si>',styles='<cellXfs><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs>',sheet_extra='<mergeCells><mergeCell ref="A1:B1"/></mergeCells>'))
        import xlsx_reader
        document=xlsx_reader.read_xlsx(p)
        for cell,source,eligible in [('A1','stored_numeric',True),('B1','stored_numeric',False),('C1','resolved_text',False),('D1','formula',False),('D1','cached_value',False),('E1','resolved_text',False),('F1','resolved_text',False),('G1','resolved_text',False),('H1','resolved_text',False),('I1','stored_numeric',False)]:
            with self.subTest(cell=cell,source=source):
                result=locations.resolve_location('1.1',document,dict(kind='xlsx_cell',sheet_id='42',cell=cell,value_source=source))
                self.assertEqual(result['numeric_eligible'],eligible)
        for ref in [dict(kind='xlsx_cell',sheet_id=42,cell='A1',value_source='stored_numeric'),dict(kind='xlsx_cell',sheet_id='1',cell='A1',value_source='stored_numeric'),dict(kind='xlsx_cell',sheet_id='42',cell='J1',value_source='stored_numeric'),dict(kind='xlsx_cell',sheet_id='42',cell='C1',value_source='stored_numeric')]:
            self.assertRaises(ValueError,locations.resolve_location,'1.1',document,ref)

    def test_wrong_positions_cropped_tokens_and_editable_internal_flags(self):
        self.setup_source();base=self.fixture()
        for ref in [dict(kind='delimited_cell',record=20,physical_cell=2),dict(kind='delimited_cell',record=True,physical_cell=2),dict(kind='delimited_cell',record=2,physical_cell=20),dict(kind='xlsx_cell',sheet_id='42',cell='B2',value_source='stored_numeric')]:
            data=copy.deepcopy(base);data['candidates'][0]['evidence'][0]['ref']=ref
            self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        data=copy.deepcopy(base);c=data['candidates'][0];c['evidence'][0].update(quote='1',_physical_text='1',_numeric_eligible=True);f=c['fields']['mean'];f.update(value='1',token=dict(text='1',fragments=[dict(evidence_id='V',start=0,end=1)]))
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_raw_role_counts_origin_and_missing_local_role_are_not_promoted(self):
        self.setup_source();base=self.fixture()
        for mutate in ['raw','missing_origin','alias_origin','bad_origin','no_role','cross_role','wrong_unit_ref']:
            data=copy.deepcopy(base);c=data['candidates'][0]
            if mutate=='raw':
                c['role']='raw_observation';c['fields']['mean']=dict(value=None,status='not_reported',reason='raw',evidence=[]);c['fields']['sd']=copy.deepcopy(c['fields']['mean'])
            if mutate=='missing_origin':del c['value_origin']
            if mutate=='alias_origin':c['value_origin']='direct_author'
            if mutate=='bad_origin':c['value_origin']='invented'
            if mutate=='no_role':c['fields']['mean']['role_evidence']=[]
            if mutate=='cross_role':next(e for e in c['evidence'] if e['evidence_id']=='C')['scope']='cross_object'
            if mutate=='wrong_unit_ref':next(e for e in c['evidence'] if e['evidence_id']=='U')['ref']['physical_cell']=2
            with self.subTest(mutate=mutate):self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_scalar_cannot_join_distinct_cells_even_with_visual_review(self):
        self.setup_source();data=self.fixture();c=data['candidates'][0];f=c['fields']['mean'];f.update(value='102',evidence=['V','D'],token=dict(text='102',fragments=[dict(evidence_id='V',start=0,end=2),dict(evidence_id='D',start=0,end=1)],join_reason='Synthetic visual join',visual_review=dict(status='source_checked',reviewer='synthetic',reason='Not permission to concatenate cells')))
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_cross_worksheet_context_must_be_cross_object(self):
        labels='<row r="1"><c r="B1" t="inlineStr"><is><t>mg/kg</t></is></c></row>'
        sheets='<sheet name="summary" sheetId="42" r:id="rActual"/><sheet name="elsewhere" sheetId="99" r:id="rOther"/>'
        # Preserve both real worksheet identities and package relationships.
        import zipfile, io
        with zipfile.ZipFile(io.BytesIO(self.xlsx())) as z:
            parts=[(n,z.read(n)) for n in z.namelist()]
        parts=[(n,b.replace(b'<sheet name="raw plots" sheetId="42" r:id="rActual"/>',sheets.encode()) if n=='xl/workbook.xml' else b.replace(b'</Relationships>',(xlsx_fixtures.relationship('rOther','worksheets/other.xml')+'</Relationships>').encode()) if n=='xl/_rels/workbook.xml.rels' else b) for n,b in parts]
        parts.append(('xl/worksheets/other.xml',xlsx_fixtures.worksheet(labels)))
        self.setup_source(fixtures.archive(parts),'xlsx');data=self.fixture(True)
        unit=next(e for e in data['candidates'][0]['evidence'] if e['evidence_id']=='U')
        unit['ref'].update(sheet_id='99',cell='B1')
        with self.assertRaisesRegex(ValueError,'worksheet'):
            candidates.validate_candidates(self.save(data))
        unit['scope']='cross_object'
        self.assertTrue(candidates.validate_candidates(self.save(data))['validated'])

    def test_csv_missing_formula_strings_and_full_lexemes(self):
        self.assertIsNotNone(locations)
        from delimited_reader import read_delimited
        p=self.root/'cells.csv';p.write_text('10,-10,1e2,−10,NA,NaN,,=10,@10,header10\n')
        d=read_delimited(p)
        for index,eligible in enumerate([True,True,True,False,False,False,False,False,False,False],1):
            result=locations.resolve_location('1.1',d,dict(kind='delimited_cell',record=1,physical_cell=index))
            self.assertEqual(result['numeric_eligible'],eligible)
        self.setup_source();base=self.fixture()
        for source,quote,text,start,end in [('10','1','1',0,1),('-10','10','10',0,2),('1e2','1','1',0,1),('−10','10','10',0,2)]:
            data=copy.deepcopy(base);c=data['candidates'][0]
            doc=copy.deepcopy(self.document);doc['records'][1]['cells'][1]['text']=source
            ev=c['evidence'][0];ev.update(quote=quote,_physical_text=quote,_numeric_eligible=True,_tabular=False)
            f=c['fields']['mean'];f.update(value=text,token=dict(text=text,fragments=[dict(evidence_id='V',start=start,end=end)]))
            with self.subTest(source=source):self.assertRaises(ValueError,candidates._candidate,c,{doc['source']['node_id']:doc},'1.1')

    def test_reader_options_version_and_document_repin_do_not_forge_replay(self):
        self.setup_source();base=self.fixture();rp=self.path.parent/'readings/readings.json';original=rp.read_bytes()
        for change in ['options','version','document','limits']:
            reading=json.loads(original)
            if change=='options':reading['reader_options']['csv']['delimiter']=';'
            elif change=='version':reading['reading_version']='1.0'
            elif change=='limits':reading['reader_limits']['delimited@1.0']['max_cells']-=1
            else:reading['documents'][0]['records'][1]['cells'][1]['text']='11'
            rp.write_text(json.dumps(reading));data=copy.deepcopy(base);data['readings']['sha256']=legacy.digest(rp)
            with self.subTest(change=change):self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        rp.write_bytes(original)
        self.assertTrue(candidates.validate_candidates(self.save(base))['validated'])

    def test_portable_review_bundle_retains_tabular_sources_after_move(self):
        import supplement_bundle, supplement_content_bundle, review_bundle
        self.setup_source(self.xlsx(),'xlsx');data=self.fixture(True);link=self.linkage(data)
        bound=self.root/'bound.json';supplement_bundle.add(link,self.root/'registry/supplements.json','S1',['E1'],'Synthetic association','synthetic',bound)
        attached=self.root/'attached.json';supplement_content_bundle.add(bound,self.path,'S1','Synthetic tabular attachment','synthetic',attached)
        pack=self.root/'package';review_bundle.build(attached,pack)
        moved=self.root/'different-root/package';moved.parent.mkdir();shutil.move(pack,moved)
        rebuilt=self.root/'rebuilt';review_bundle.build(moved/'linkage.json',rebuilt)
        content=json.loads((rebuilt/'bundle.json').read_text())['supplements'][0]['attachment_content']
        self.assertEqual(content['candidate_count'],1)
        self.assertEqual(content['candidate_version'],'1.1')
        self.assertIn('formulas/styles remain uninterpreted',(rebuilt/'review.md').read_text())
        candidate=rebuilt/content['candidate_artifact']['path']
        self.assertTrue(candidates.validate_candidates(candidate)['validated'])

    def test_scalar_cannot_duplicate_one_lexeme_by_visual_join(self):
        self.setup_source();data=self.fixture();f=data['candidates'][0]['fields']['mean']
        f.update(value='1010',token=dict(text='1010',fragments=[dict(evidence_id='V',start=0,end=2),dict(evidence_id='V',start=0,end=2)],join_reason='Synthetic repeated slice',visual_review=dict(status='source_checked',reviewer='synthetic',reason='Cannot multiply a source token by concatenation')))
        with self.assertRaisesRegex(ValueError,'scalar'):
            candidates.validate_candidates(self.save(data))

    def test_formula_cache_cannot_be_made_numeric_with_editable_flags(self):
        import zipfile, io
        with zipfile.ZipFile(io.BytesIO(self.xlsx())) as z:
            parts=[(n,z.read(n).replace(b'<c r="B2"><v>10</v></c>',b'<c r="B2"><f>10</f><v>10</v></c>')) for n in z.namelist()]
        self.setup_source(fixtures.archive(parts),'xlsx');base=self.fixture(True)
        for source in ('formula','cached_value','stored_numeric'):
            data=copy.deepcopy(base);ev=data['candidates'][0]['evidence'][0]
            ev['ref']['value_source']=source
            ev.update(_numeric_eligible=True,_tabular=False,_source_kind='xlsx_stored_numeric')
            with self.subTest(source=source):self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_field_origins_are_explicit_and_estimates_interpretations_stay_sidecar(self):
        self.setup_source();base=self.fixture();link=self.linkage(base)
        for origin in ('digitized_estimate','researcher_interpretation','author_direct'):
            data=copy.deepcopy(base);candidate=data['candidates'][0];del candidate['value_origin']
            for name in ('mean','sd','analysed_n','n'):candidate['fields'][name]['value_origin']=origin
            self.save(data);self.review=reviews.init_review(self.path,link,self.root/('origin-'+origin))
            self.review=self.record(self.event(decision_id='D1'),'field-'+origin)
            event=self.event(field=None,decision_id='D2');event['subject']=dict(candidate_id='A',field=None,mapping_id='M')
            self.review=self.record(event,'mapping-'+origin)
            p=reviewed.materialize_reviewed(self.review,self.root/('materialized-'+origin))
            row=next(r for r in reviewed.validate_reviewed(p)['fields'] if r['field']=='mean')
            self.assertEqual(row['value_origin'],origin)
            self.assertEqual(row['status'],'applied' if origin=='author_direct' else 'blocked')
            self.assertEqual(row['origin_basis'],'explicit_origin_declaration')

    def test_new_cli_explicit_version(self):
        reading=self.setup_source()
        p=subprocess.run([sys.executable,str(legacy.SCRIPTS/'supplement_candidates.py'),'init',str(reading),'--candidate-version','1.1','--out',str(self.root/'cli')],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads((self.root/'cli/candidates.json').read_text())['candidate_version'],'1.1')

    def test_ai_ledger_materialize_export_moved_bundle_human_empty(self):
        self.setup_source();data=self.fixture();link=self.linkage(data)
        self.review=reviews.init_review(self.path,link,self.root/'review')
        for i,field in enumerate(['mean','sd','analysed_n','n',None],1):
            e=self.event(field=field,decision_id='D'+str(i));e['evidence_ids']=['V','C']
            if field is None:e['subject']=dict(candidate_id='A',field=None,mapping_id='M')
            self.review=self.record(e,'decision'+str(i))
        result=reviewed.materialize_reviewed(self.review,self.root/'materialized')
        report=reviewed.validate_reviewed(result)
        self.assertTrue(report['validated']);self.assertTrue(any(r['field']=='mean' and r['status']=='applied' for r in report['fields']))
        for ev in json.loads((result.parent/'extraction.provisional.json').read_text())['observations'][0]['fields']['mean']['evidence']:
            self.assertIn('delimited_cell',ev['locator']);self.assertNotIn('page',ev)
        exported=reviewed.export_reviewed(result,self.root/'export','csv')
        moved=self.root/'moved';shutil.move(exported,moved)
        self.assertTrue(reviewed.validate_reviewed(moved/'reviewed.json')['validated'])
        human=reviewed.export_reviewed(result,self.root/'human',mode='human_confirmed')
        self.assertEqual(json.loads((human/'fields.json').read_text())['fields'],[])
        self.assertTrue(json.loads((human/'coverage.json').read_text())['human_pending'])


if __name__=='__main__':unittest.main()
