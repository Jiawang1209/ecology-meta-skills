"""B3 synthetic source-backed sidecars; no scientific gold-standard claims."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_attachment_readers import docx, para, cell
import test_content_inventory as inventory_tests
from test_extraction import dataset, reported

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import attachment_readers as readers
import content_inventory as inventory
from extraction import digest
try:
    import supplement_candidates as candidates
except ImportError:
    candidates = None


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(candidates, 'B3 supplement_candidates is not implemented')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        body=para('Synthetic table: means ± SE; Control; final; mg/kg; response.')
        body+='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell('10±2a; n=3')+'</w:tr></w:tbl>'
        registry=inventory_tests.ContentInventoryTests.registered(self, docx(body),'docx')
        readings=readers.read_contents(inventory.inventory(registry,self.root/'inventory'),self.root/'readings')
        self.path=candidates.init_candidates(readings,self.root/'candidates')

    def save(self, data):
        self.path.write_text(json.dumps(data,ensure_ascii=False));return self.path

    def fixture(self, unknown=False):
        data=json.loads(self.path.read_text());d=json.loads((self.path.parent/'readings/readings.json').read_text())['documents'][0]
        identity=dict(node_id=d['source']['node_id'],document_sha256=d['source']['node_sha256'],reading_id=d['reading_id'])
        ev=[dict(evidence_id='V',**identity,scope='local',ref=dict(kind='docx_cell',table=1,row=1,physical_cell=1),quote='10±2a; n=3'),
            dict(evidence_id='C',**identity,scope='local',ref=dict(kind='docx_block',body_child_index=1),quote='Synthetic table: means ± SE; Control; final; mg/kg; response.')]
        missing=lambda:dict(value=None,status='not_reported',reason='Not stated',evidence=[])
        fields={key:missing() for key in candidates.CONTEXT_FIELDS+candidates.NUMERIC_FIELDS}
        for key,value in [('outcome','response'),('group','Control'),('timepoint','final'),('unit','mg/kg')]:
            fields[key]=dict(value=value,status='reported',reason='Literal context',evidence=['C'])
        def number(value,text,start,end):
            return dict(value=value,status='reported',reason='Literal token',evidence=['V'],token=dict(text=text,fragments=[dict(evidence_id='V',start=start,end=end)],join_reason=None))
        fields['central']=number('10','10',0,2);fields['plus_minus']=number('2','2a',3,5)
        if not unknown:
            fields['mean']=dict(copy.deepcopy(fields['central']),role_evidence=['C'])
            fields['se']=dict(copy.deepcopy(fields['plus_minus']),role_evidence=['C'])
        candidate=dict(candidate_id='A',**identity,role='central_unknown' if unknown else 'group_summary',summary_kind='unknown' if unknown else 'mean',dispersion_kind='unknown' if unknown else 'SE',raw_text='10±2a; n=3',fields=fields,evidence=ev,review=dict(status='unreviewed'))
        data['candidates']=[candidate]
        data['coverage'][0].update(status='candidates_recorded',reason='Synthetic test only')
        return data

    def linkage(self,data, linked=True):
        old=dataset();old['sources'][0].update(path=str(self.root/'article.txt'),sha256=digest(self.root/'article.txt'))
        old['observations'][0]['fields'].update(outcome=reported('response'),group=reported('Control'),timepoint=reported('final'),unit=reported('mg/kg'),mean=reported(10),se=reported(2))
        ex=self.root/'old.json';ex.write_text(json.dumps(old))
        link=self.root/'linkage.json';link.write_text(json.dumps(dict(linkage_version='1.0',extraction=dict(path='old.json',sha256=digest(ex)),figures=[])))
        m=dict(mapping_id='M',candidate_id='A',status='linked' if linked else 'unresolved',observation_id='O1' if linked else None,expected_group_id='control',source_id='S1',reason='Explicit synthetic binding',evidence=['C'],review=dict(status='unreviewed'),target_content_sha256=candidates.target_content_sha256(old),context=dict(study_id='E1',comparison_id='C1',timepoint_id='final',outcome='response',group='Control',timepoint='final',unit='mg/kg',fields={},study_fields={}),aliases={})
        data['mappings']=[m];self.save(data);return link

    def test_init_portable_empty_pending_and_refuses_overwrite(self):
        data=json.loads(self.path.read_text());self.assertEqual(data['candidates'],[]);self.assertEqual(data['mappings'],[])
        self.assertTrue(all(c['status']=='pending' for c in data['coverage']))
        self.assertTrue(candidates.validate_candidates(self.path)['validated'])
        self.assertRaises(ValueError,candidates.init_candidates,self.root/'readings/readings.json',self.path.parent)
        shutil.rmtree(self.root/'readings');shutil.rmtree(self.root/'inventory');shutil.rmtree(self.root/'registry')
        moved=self.root/'moved';shutil.move(self.path.parent,moved)
        self.assertTrue(candidates.validate_candidates(moved/'candidates.json')['validated'])

    def test_literal_docx_typed_roles_and_unreviewed_survive(self):
        data=self.fixture();self.save(data);result=candidates.validate_candidates(self.path)
        self.assertTrue(result['validated']);self.assertFalse(result['analysis_ready']);self.assertEqual(json.loads(self.path.read_text()),data)

    def test_unknown_plus_minus_cannot_become_se_or_mean(self):
        for field in ('mean','sd','se'):
            data=self.fixture(True);data['candidates'][0]['fields'][field]=copy.deepcopy(self.fixture()['candidates'][0]['fields']['se'])
            with self.subTest(field=field):self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        self.assertTrue(candidates.validate_candidates(self.save(self.fixture(True)))['validated'])

    def test_cross_object_caption_does_not_prove_typed_role(self):
        data=self.fixture();data['candidates'][0]['evidence'][1]['scope']='cross_object'
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_non_group_roles_never_accept_group_mean(self):
        for role in ('correlation','raw_observation','model_statistic','loading','sequence','other'):
            data=self.fixture();data['candidates'][0]['role']=role
            with self.subTest(role=role):self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_replay_rejects_cell_quote_identity_and_editable_reading_hash(self):
        for key,value in [('physical_cell',2),('row',2),('table',2)]:
            data=self.fixture();data['candidates'][0]['evidence'][0]['ref'][key]=value
            self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        for key,value in [('document_sha256','0'*64),('reading_id','other'),('quote','invented')]:
            data=self.fixture();data['candidates'][0]['evidence'][0][key]=value
            self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        data=self.fixture();p=self.path.parent/'readings/readings.json';r=json.loads(p.read_text());r['documents'][0]['tables'][0]['rows'][0]['cells'][0]['text']='11±2a; n=3';p.write_text(json.dumps(r));data['readings']['sha256']=digest(p)
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_numeric_tokens_are_replayed_and_nonfinite_bool_rejected(self):
        for value in (True,float('nan'),float('inf'),'11'):
            data=self.fixture();data['candidates'][0]['fields']['mean']['value']=value
            with self.subTest(value=value):self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        data=self.fixture();data['candidates'][0]['fields']['mean']['token']['text']='11'
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_fragment_join_requires_explicit_visual_review_and_exact_slices(self):
        data=self.fixture();f=data['candidates'][0]['fields']['central'];f['token']['fragments']=[dict(evidence_id='V',start=0,end=1),dict(evidence_id='V',start=1,end=2)]
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        f['token'].update(join_reason='Manual visual-confirmed split token',visual_review=dict(status='source_checked',reviewer='Synthetic reviewer',reason='Synthetic adjacency reviewed'))
        self.assertTrue(candidates.validate_candidates(self.save(data))['validated'])
        f['token']['fragments'][1]['end']=3
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_n_only_copies_analysed_n_not_design(self):
        data=self.fixture();f=data['candidates'][0]['fields'];count=dict(value=3,status='reported',reason='Analysis replicate count',evidence=['V'],count_unit='plot',scope='per group',token=dict(text='3',fragments=[dict(evidence_id='V',start=9,end=10)]))
        f['design_n']=copy.deepcopy(count);f['n']=copy.deepcopy(count)
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        f['analysed_n']=copy.deepcopy(count)
        self.assertTrue(candidates.validate_candidates(self.save(data))['validated'])

    def test_equal_different_missing_and_unknown_are_derived_without_changes(self):
        data=self.fixture();link=self.linkage(data);original=self.path.read_bytes();old=(self.root/'old.json').read_bytes()
        report=candidates.compare_candidates(self.path,link);mean=next(r for r in report['checks'] if r['field']=='mean')
        self.assertEqual(mean['result'],'equal');self.assertEqual(mean['left_value'],'10');self.assertEqual(mean['right_value'],10)
        self.assertEqual(self.path.read_bytes(),original);self.assertEqual((self.root/'old.json').read_bytes(),old)
        ex=json.loads(old);ex['observations'][0]['fields']['mean']['value']=11;(self.root/'old.json').write_text(json.dumps(ex))
        ld=json.loads(link.read_text());ld['extraction']['sha256']=digest(self.root/'old.json');link.write_text(json.dumps(ld));data['mappings'][0].update(target_content_sha256=candidates.target_content_sha256(ex));self.save(data)
        mean=next(r for r in candidates.compare_candidates(self.path,link)['checks'] if r['field']=='mean');self.assertEqual(mean['result'],'different');self.assertEqual(mean['delta'],'-1')
        data=self.fixture(True);self.linkage(data)
        mean=next(r for r in candidates.compare_candidates(self.path,link)['checks'] if r['field']=='mean');self.assertEqual(mean['result'],'incomparable')

    def test_linked_wrong_paper_context_group_unit_depth_and_pins_are_rejected(self):
        base=self.fixture();link=self.linkage(base)
        for key,value in [('expected_group_id','other'),('source_id','other'),('target_content_sha256','0'*64)]:
            data=copy.deepcopy(base);data['mappings'][0][key]=value
            with self.subTest(key=key):self.assertRaises(ValueError,candidates.compare_candidates,self.save(data),link)
        for key,value in [('study_id','other'),('comparison_id','other'),('timepoint_id','2017'),('outcome','other'),('group','Other'),('timepoint','2017'),('unit','g/kg')]:
            data=copy.deepcopy(base);data['mappings'][0]['context'][key]=value
            with self.subTest(key=key):self.assertRaises(ValueError,candidates.compare_candidates,self.save(data),link)
        data=copy.deepcopy(base);data['candidates'][0]['fields']['sampling_depth']=dict(value='1 cm',status='reported',reason='Synthetic unsupported context',evidence=['C']);data['mappings'][0]['context']['fields']['sampling_depth']='1 cm'
        self.assertRaises(ValueError,candidates.compare_candidates,self.save(data),link)
        data=copy.deepcopy(base);data['article_sha256']='0'*64;self.assertRaises(ValueError,candidates.compare_candidates,self.save(data),link)

    def test_nonlinked_retains_reason_and_never_auto_joins(self):
        data=self.fixture();link=self.linkage(data,False);report=candidates.compare_candidates(self.path,link)
        self.assertEqual(report['checks'],[]);self.assertEqual(report['unlinked'][0]['status'],'unresolved')
        data['mappings'][0]['reason']='';self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_candidate_internal_statistics_must_agree_with_printed_pair(self):
        data=self.fixture();fields=data['candidates'][0]['fields']
        fields['mean']=dict(copy.deepcopy(fields['plus_minus']),role_evidence=['C'])
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        data=self.fixture();fields=data['candidates'][0]['fields']
        fields['se']=dict(copy.deepcopy(fields['central']),role_evidence=['C'])
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_missing_old_mean_and_count_scope_are_distinct(self):
        data=self.fixture();link=self.linkage(data)
        old=json.loads((self.root/'old.json').read_text());old['observations'][0]['fields']['mean']=dict(value=None,status='not_reported',reason='Missing',evidence=[])
        (self.root/'old.json').write_text(json.dumps(old));ld=json.loads(link.read_text());ld['extraction']['sha256']=digest(self.root/'old.json');link.write_text(json.dumps(ld));data['mappings'][0]['target_content_sha256']=candidates.target_content_sha256(old)
        report=candidates.compare_candidates(self.save(data),link)
        self.assertEqual(next(r for r in report['checks'] if r['field']=='mean')['result'],'missing')
        left=dict(value=3,status='reported',count_unit='plot',scope='per group')
        right=dict(value=3,status='reported',count_unit='plot',scope='per experiment')
        row=candidates._check('A',data['mappings'][0],'reported_observation','O1','analysed_n',left,right)
        self.assertEqual(row['result'],'incomparable')
        right['scope']='per group';self.assertEqual(candidates._check('A',data['mappings'][0],'reported_observation','O1','analysed_n',left,right)['result'],'equal')

    def test_portable_content_pin_ignores_only_paths(self):
        old=dataset();moved=copy.deepcopy(old);moved['sources'][0]['path']='elsewhere/paper.txt'
        self.assertEqual(candidates.target_content_sha256(old),candidates.target_content_sha256(moved))
        moved['observations'][0]['fields']['mean']['value']=211
        self.assertNotEqual(candidates.target_content_sha256(old),candidates.target_content_sha256(moved))

    def test_figure_group_comparison_uses_assessed_separate_visible_endpoints(self):
        try:
            import PIL
        except ImportError:
            self.skipTest('Pillow unavailable')
        data=self.fixture();link=self.linkage(data)
        original=Path(__file__).resolve().parents[1]/'examples/linear-figure/digitization.json'
        config=json.loads(original.read_text())
        for key in ('source','page_image','panel_image'):config[key]['path']=str((original.parent/config[key]['path']).resolve())
        config['target']['outcome']='response'
        for point in config['points']:
            point['endpoint_assessment']={side:dict(status='visible',basis='cap',note='Synthetic visible cap') for side in ('lower','upper')}
        cfg=self.root/'figure.json';cfg.write_text(json.dumps(config))
        old=json.loads((self.root/'old.json').read_text());old['sources'].append(dict(source_id='FIG',path=config['source']['path'],sha256=config['source']['sha256'],access='full_text',notes='Synthetic'))
        old['studies'][0]['source_ids'].append('FIG');(self.root/'old.json').write_text(json.dumps(old))
        disposition=[dict(figure_group_id=p['group_id'],status='unresolved',observation_id=None,reason='No binding',review=dict(status='unreviewed')) for p in config['points']]
        disposition[0].update(status='linked',observation_id='O1',expected_group_id='control',evidence=[dict(source_id='S1',locator='Synthetic binding',quote='Control')])
        ld=json.loads(link.read_text());ld['extraction']['sha256']=digest(self.root/'old.json');ld['figures']=[dict(figure_id='F',config=dict(path='figure.json',sha256=digest(cfg)),source_id='FIG',context=dict(study_id='E1',comparison_id='C1',timepoint_id='final',outcome='response',unit='mg/kg'),links=disposition)];link.write_text(json.dumps(ld))
        data['mappings'][0].update(target_content_sha256=candidates.target_content_sha256(old),figure_id='F',figure_group_id='G0')
        report=candidates.compare_candidates(self.save(data),link);rows=[r for r in report['checks'] if r['target_kind']=='digitized_estimate']
        self.assertEqual(len(rows),5)
        for name in ('se_lower','se_upper'):
            row=next(r for r in rows if r['field']==name);self.assertEqual(row['result'],'different');self.assertIsNotNone(row['right_value']);self.assertEqual(row['right_status'],'estimated')
        config['target']['unit']=None;cfg.write_text(json.dumps(config));ld['figures'][0]['config']['sha256']=digest(cfg);link.write_text(json.dumps(ld))
        rows=[r for r in candidates.compare_candidates(self.path,link)['checks'] if r['target_kind']=='digitized_estimate']
        self.assertTrue(all(r['result']=='incomparable' for r in rows))
        self.assertIn('unit',next(r for r in rows if r['field']=='mean')['reason'])
        data['mappings'][0]['figure_group_id']='G1';self.assertRaises(ValueError,candidates.compare_candidates,self.save(data),link)

    def test_source_doi_mismatch_is_rejected_and_normalized_match_passes(self):
        data=self.fixture();link=self.linkage(data)
        old=json.loads((self.root/'old.json').read_text());old['sources'][0]['doi']='10.9999/wrong'
        def update():
            (self.root/'old.json').write_text(json.dumps(old));ld=json.loads(link.read_text());ld['extraction']['sha256']=digest(self.root/'old.json');link.write_text(json.dumps(ld));data['mappings'][0]['target_content_sha256']=candidates.target_content_sha256(old);self.save(data)
        update();self.assertRaises(ValueError,candidates.compare_candidates,self.path,link)
        old['sources'][0]['doi']='https://doi.org/10.0000/SYNTHETIC';update()
        self.assertTrue(candidates.compare_candidates(self.path,link)['checks'])

    @unittest.skipUnless(shutil.which('pdfinfo') and shutil.which('pdftotext'),'Poppler unavailable')
    def test_pdf_physical_page_line_fragments_replay_and_no_whitespace_normalization(self):
        self.root=self.root/'pdfcase';self.root.mkdir()
        stream=b'BT /F1 12 Tf 72 720 Td (means SE response Control final mg/kg) Tj 0 -30 Td (2.96+/-0.) Tj 0 -30 Td (10a) Tj ET'
        objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
        pdf=b'%PDF-1.4\n';offsets=[0]
        for i,obj in enumerate(objects,1):offsets.append(len(pdf));pdf+=str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
        xref=len(pdf);pdf+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(('%010d 00000 n \n'%n).encode() for n in offsets[1:])+b'trailer << /Size 6 /Root 1 0 R >>\nstartxref\n'+str(xref).encode()+b'\n%%EOF\n'
        registry=inventory_tests.ContentInventoryTests.registered(self,pdf,'pdf');readings=readers.read_contents(inventory.inventory(registry,self.root/'inventory'),self.root/'readings');self.path=candidates.init_candidates(readings,self.root/'candidates')
        data=self.fixture();c=data['candidates'][0];d=json.loads((self.path.parent/'readings/readings.json').read_text())['documents'][0]
        line_for=lambda text:next(line['line_number'] for line in d['pages'][0]['lines'] if line['text']==text)
        for ev,text in zip(c['evidence'],('2.96+/-0.','means SE response Control final mg/kg')):
            ev.update(quote=text,ref=dict(kind='pdf',page=1,line_start=line_for(text),line_end=line_for(text)))
        other=copy.deepcopy(c['evidence'][0]);other.update(evidence_id='W',quote='10a',ref=dict(kind='pdf',page=1,line_start=line_for('10a'),line_end=line_for('10a')));c['evidence'].append(other)
        f=c['fields'];f['central'].update(value='2.96',token=dict(text='2.96',fragments=[dict(evidence_id='V',start=0,end=4)]));f['plus_minus'].update(value='0.10',evidence=['V','W'],token=dict(text='0.10a',fragments=[dict(evidence_id='V',start=7,end=9),dict(evidence_id='W',start=0,end=3)],join_reason='Explicit synthetic visual-confirmed line split',visual_review=dict(status='source_checked',reviewer='Synthetic reviewer',reason='Both literal fragments are one printed cell')))
        f['mean']=dict(copy.deepcopy(f['central']),role_evidence=['C']);f['se']=dict(copy.deepcopy(f['plus_minus']),role_evidence=['C']);c['raw_text']='2.96+/-0.\n10a'
        self.assertTrue(candidates.validate_candidates(self.save(data))['validated'])
        for bad in (2,True,0):
            item=copy.deepcopy(data);item['candidates'][0]['evidence'][0]['ref']['page']=bad;self.assertRaises(ValueError,candidates.validate_candidates,self.save(item))
        item=copy.deepcopy(data);item['candidates'][0]['evidence'][0]['quote']='2.96 +/- 0.';self.assertRaises(ValueError,candidates.validate_candidates,self.save(item))

    def test_scope_conflicts_and_extra_unvalidated_fields_are_rejected(self):
        data=self.fixture();data['candidates'][0]['fields']['unchecked_mean']=dict(value=999,status='reported')
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_figure_unassessed_endpoints_are_incomparable(self):
        # The real-config test above exercises visible endpoints. Legacy geometry
        # without a visibility assessment cannot establish an SD/SE comparison.
        data=self.fixture();m=dict(mapping_id='M')
        row=candidates._check('A',m,'digitized_estimate','F/G','se',data['candidates'][0]['fields']['se'],dict(value=2,status='estimated'),'Endpoint visibility is unassessed')
        self.assertEqual(row['result'],'incomparable');self.assertEqual(row['right_status'],'estimated')

    def test_known_candidate_strata_unknown_target_is_incomparable(self):
        data=self.fixture();link=self.linkage(data)
        data['candidates'][0]['fields']['sampling_depth']=dict(value='10 cm',status='reported',reason='Declared synthetic depth',evidence=['C'])
        rows=candidates.compare_candidates(self.save(data),link)['checks']
        self.assertEqual(next(r for r in rows if r['field']=='mean')['result'],'incomparable')

    def test_unmapped_candidates_are_explicitly_reported(self):
        data=self.fixture();link=self.linkage(data);data['mappings']=[]
        report=candidates.compare_candidates(self.save(data),link)
        self.assertEqual(report['checks'],[]);self.assertEqual(len(report['unlinked']),1);self.assertEqual(report['unlinked'][0]['candidate_id'],'A')
        self.assertEqual(report['unlinked'][0]['status'],'unresolved');self.assertTrue(report['unlinked'][0]['reason'])

    def test_numeric_fragments_must_be_local_complete_tokens(self):
        data=self.fixture();data['candidates'][0]['evidence'][0]['scope']='cross_object'
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        data=self.fixture();f=data['candidates'][0]['fields'];f['central'].update(value='1',token=dict(text='1',fragments=[dict(evidence_id='V',start=0,end=1)]));f['mean']=dict(copy.deepcopy(f['central']),role_evidence=['C'])
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def lexical_fixture(self, physical, quote, value, text, start, end):
        self.root=self.root/'lexical';self.root.mkdir()
        body=para('Synthetic table: means ± SE; Control; final; mg/kg; response.')+'<w:tbl><w:tr>'+cell(physical)+'</w:tr></w:tbl>'
        registry=inventory_tests.ContentInventoryTests.registered(self,docx(body),'docx')
        readings=readers.read_contents(inventory.inventory(registry,self.root/'inventory'),self.root/'readings')
        self.path=candidates.init_candidates(readings,self.root/'candidates')
        data=self.fixture();c=data['candidates'][0];c['raw_text']=physical;c['evidence'][0]['quote']=quote
        f=c['fields'];f['central'].update(value=value,token=dict(text=text,fragments=[dict(evidence_id='V',start=start,end=end)]));f['mean']=dict(copy.deepcopy(f['central']),role_evidence=['C'])
        for key in ('plus_minus','se'):f[key]=dict(value=None,status='not_reported',reason='Not used in lexical fixture',evidence=[])
        return data

    def test_shortened_quote_cannot_crop_the_actual_physical_number(self):
        data=self.lexical_fixture('10±2a; n=3','1','1','1',0,1)
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_complete_exponent_cannot_be_truncated_to_mantissa_or_exponent(self):
        data=self.lexical_fixture('1e-3','1e-3','1','1',0,1)
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        for key in ('central','mean'):data['candidates'][0]['fields'][key].update(value='3',token=dict(text='3',fragments=[dict(evidence_id='V',start=3,end=4)]))
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        for key in ('central','mean'):data['candidates'][0]['fields'][key].update(value='0.001',token=dict(text='1e-3',fragments=[dict(evidence_id='V',start=0,end=4)]))
        self.assertTrue(candidates.validate_candidates(self.save(data))['validated'])

    def test_unicode_negative_sign_cannot_be_dropped(self):
        data=self.lexical_fixture('−10','−10','10','10',1,3)
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_complete_ascii_sign_and_explicit_repeated_quote_location(self):
        data=self.lexical_fixture('-10 10','-10 10','-10','-10',0,3)
        self.assertTrue(candidates.validate_candidates(self.save(data))['validated'])
        c=data['candidates'][0];c['evidence'][0]['quote']='10'
        for key in ('central','mean'):c['fields'][key].update(value='10',token=dict(text='10',fragments=[dict(evidence_id='V',start=0,end=2)]))
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))
        c['evidence'][0]['quote_start']=4
        self.assertTrue(candidates.validate_candidates(self.save(data))['validated'])
        c['evidence'][0]['quote_start']=1
        self.assertRaises(ValueError,candidates.validate_candidates,self.save(data))

    def test_cli_validate_compare_refuses_existing_outputs(self):
        data=self.fixture();link=self.linkage(data)
        run=lambda *args:subprocess.run([sys.executable,str(SCRIPTS/'supplement_candidates.py'),*map(str,args)],capture_output=True,text=True)
        self.assertEqual(run('validate',self.path).returncode,0)
        out=self.root/'report';result=run('compare',self.path,'--linkage',link,'--out',out);self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue((out/'crosscheck.json').is_file());self.assertNotEqual(run('compare',self.path,'--linkage',link,'--out',out).returncode,0)

if __name__=='__main__':unittest.main()
