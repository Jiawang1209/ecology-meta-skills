"""Local archive bridges keep old unsupported snapshots and source occurrences."""
import copy
import hashlib
import io
import json
import inspect
from pathlib import Path
import sys
import subprocess
import shutil
from unittest.mock import patch
import unittest

import test_local_zip_reader as fixtures
import test_file_readings as direct
import test_k0_compatibility as history
import trusted_artifact_profiles as profiles

readings, batch = direct.readings, direct.batch
PARENT='e5ad4e86f799d797a223bc1714dbb2d60d87bdd3'


from test_usability_compatibility import pre_blind_authority, inventories as source_inventories, sources_from_git

reviewed = pre_blind_authority()

class ZipParentAuthorityTests(unittest.TestCase):
    def test_parent_whole_git_closure_and_exact_finite_authority(self):
        result=subprocess.run(['git','ls-tree','-rz','--full-tree',PARENT,'--',*history.SOURCE_ROOTS],
                              cwd=history.ROOT,capture_output=True,check=True)
        sources={}
        for record in result.stdout.split(b'\0'):
            if not record:continue
            metadata,name=record.split(b'\t');mode,kind,oid=metadata.decode().split();name=name.decode()
            self.assertEqual((mode,kind),('100644','blob'));raw=history.v1.git_bytes(PARENT,name)
            self.assertEqual(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),oid)
            sources[name]=dict(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
        self.assertEqual(len(sources),94);inventories=history.git_inventories(sources)
        self.assertTrue('legacy-l1b-pre-runtime' in reviewed.LEGACY_RUNTIMES,'ZIP predecessor whole profile missing')
        for kind,count in [('runtime',47),('collection',34),('predictions',35)]:
            group=reviewed.LEGACY_RUNTIMES if kind=='runtime' else reviewed.LEGACY_ARCHIVES
            value=group['legacy-l1b-pre-'+kind];self.assertEqual(value['source_commit'],PARENT)
            self.assertEqual(value['pins'],inventories[kind]);self.assertEqual(len(value['pins']),count)
        old=history.profile_snapshot(PARENT)
        for key in ('LEGACY_RUNTIMES','LEGACY_ARCHIVES'):
            for name,value in old[key].items():self.assertEqual(getattr(profiles,key)[name],value)
        additions={(('legacy-l1b-pre-runtime' if r=='current-runtime' else r),a.replace('current-','legacy-l1b-pre-'),p,c)
                   for r,a,p,c in old['ALLOWED_PAIRS'] if a.startswith('current-')}
        additions|={('legacy-l1b-pre-runtime','current-collection','batch-collection/1',profiles.COLLECTION_DERIVATION),
                    ('legacy-l1b-pre-runtime','current-predictions',profiles.POLICY,profiles.DERIVATION)}
        self.assertEqual(len(additions),20);self.assertFalse(additions & old['ALLOWED_PAIRS'])
        # This test keeps the exact A+B1 checkpoint; B2 independently checks
        # every new profile/pair/creator rather than changing this expectation.
        preceding_pairs={p for p in reviewed.ALLOWED_PAIRS if not any(v.startswith(('legacy-l1b-b2-pre-','legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p[:2])}
        self.assertEqual(preceding_pairs,old['ALLOWED_PAIRS']|additions);self.assertEqual(len(preceding_pairs),108)
        preceding_creators=tuple(p for p in reviewed.V1_CREATOR_PROFILES if not any(v.startswith(('legacy-l1b-b2-pre-','legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-')) for v in p))
        self.assertEqual(preceding_creators,old['V1_CREATOR_PROFILES']+(('legacy-l1b-pre-runtime','legacy-l1b-pre-predictions'),))
        self.assertEqual(sum(len(x['pins']) for g in (reviewed.LEGACY_RUNTIMES,reviewed.LEGACY_ARCHIVES) for name,x in g.items() if not name.startswith(('legacy-l1b-b2-pre-','legacy-l2a-pre-','legacy-l2b-pre-','legacy-pilot-pre-','legacy-semantic-pre-','legacy-delivery-pre-','legacy-tenpaper-pre-'))),924)
        # Keep the 55-member instruction epoch that this assertion reviewed.
        frozen = sources_from_git('6c07176a3e7042886ddbf990fd2491853f609475', 56)
        self.assertEqual(len(source_inventories(frozen)['runtime']),55)


class ZipBridgeTests(unittest.TestCase):
    setUp = direct.FileReadingsTests.setUp
    init = direct.FileReadingsTests.init
    claim = direct.FileReadingsTests.claim
    record = direct.FileReadingsTests.record

    def test_new_zip_default_and_exact_legacy_unsupported_are_distinct(self):
        body=fixtures.archive([('results.txt',b'Synthetic 1.25\n')])
        path=self.inputs/'inputs/source.zip';path.write_bytes(body)
        source=direct.pin(self.inputs,'inputs/source.zip')
        entry=readings.reader_plan([source])[0]
        self.assertEqual(entry['format_reader'],'local-archive-members@1')
        self.assertEqual(entry['options']['selected_members'],[])
        parsed=readings.parse_file(path,entry)
        self.assertEqual((parsed['status'],parsed['inventory_complete'],parsed['complete']),('partial',True,False))
        legacy=dict(source_pin=source,format='unsupported',format_reader='unsupported@1',options={},limits={'max_bytes':33554432})
        self.assertEqual(readings.validate_plan([legacy],[source]),[legacy])
        self.assertEqual(readings.parse_file(path,legacy),dict(format='unsupported',status='unsupported',complete=False,scope=[],error=dict(code='unsupported_format',message='No trusted reader for source extension')))

    def prepare_zip(self, *, both=True):
        text=b'Synthetic 1.25\n';body=fixtures.archive([('results.txt',text)])
        for name in ('A.zip','B.zip'):(self.inputs/'inputs'/name).write_bytes(body)
        job=self.manifest['jobs'][0];job['task_kind']='file_reading'
        job['source_pins']=[direct.pin(self.inputs,'inputs/'+name,source_role='supplement',source_version='synthetic-v1') for name in ('A.zip','B.zip')]
        leaf=readings.reader_plan([fixtures.pin(text,'inputs/leaf.txt')])[0]
        selected=dict(member_chain=['results.txt'],sha256=hashlib.sha256(text).hexdigest(),bytes=len(text),
                      **{k:leaf[k] for k in ('format','format_reader','options','limits')})
        selections={'inputs/A.zip':[selected],'inputs/B.zip':[selected] if both else []}
        plan=readings.reader_plan(job['source_pins'],archive_selections=selections)
        self.init(runtime={'reader_options':{'file_readings':{'one':plan}}})
        self.c=self.claim();self.worker=self.run/self.c['worker_directory'];self.payload=self.worker/'payload.json'
        return direct.host.run_payload(self.payload)

    def seal_zip_notes(self, raw):
        data=batch.load(raw);channels=[]
        for document in data['documents']:
            channels.extend(readings._channels(document['raw_parse'],source_pin=document['source_pin']))
        locator,text=channels[0];start=text.index('1.25');sha=data['documents'][0]['source_pin']['sha256']
        note=dict(note_id='N1',context=dict(paper_id=data['binding']['paper_id'],study=None,group=None,timepoint=None,outcome=None,stratum=None),
                  field='unclassified printed value',origin='raw_observation',value_status='source_lexical',lexical='1.25',
                  evidence=dict(source_sha256=sha,locator=locator,quote=text,quote_span=[0,len(text)],token_span=[start,start+4]),
                  role=dict(value=None,status='unknown'),unit=dict(value=None,status='unknown'),
                  n=dict(lexical=None,counting_unit=None,tier='unknown',status='unknown',evidence_note_id=None),
                  questions=['Statistical role and experimental identity unresolved'],review=dict(status='ai_unreviewed',human_reviewed=False),analysis_ready=False)
        coverage=[dict(source_sha256=sha,searched_locators=[v[0] for v in channels],target_scope='Synthetic selected physical channels',
                       gaps=['Scientific meaning unreviewed'],questions=['Researcher review pending'])]
        return readings.write_semantic_notes(raw,[note],coverage,self.worker/'output/semantic-notes.json')

    def test_same_sha_roots_keep_explicit_occurrences_and_strict_note_types(self):
        raw=self.prepare_zip();notes=self.seal_zip_notes(raw);data=batch.load(notes)
        locators=data['coverage_notes'][0]['searched_locators']
        self.assertEqual({v['root_source_path'] for v in locators},{'inputs/A.zip','inputs/B.zip'})
        self.assertEqual(len(locators),2)
        # Explicitly citing selected B is valid B evidence, distinct from A.
        changed=copy.deepcopy(data);changed['records'][0]['evidence']['locator']=locators[1]
        notes.write_bytes(batch.canonical(changed));self.assertTrue(readings.validate_semantic_notes(notes)['notes_source_spans_verified'])
        for key,value in [('root_source_path','inputs/C.zip'),('node_id','N00001'),('leaf__line',1.0),('leaf__line',True)]:
            changed=copy.deepcopy(data);changed['records'][0]['evidence']['locator'][key]=value;notes.write_bytes(batch.canonical(changed))
            with self.assertRaises(ValueError):readings.validate_semantic_notes(notes)
        notes.write_bytes(batch.canonical(data));self.assertTrue(readings.validate_semantic_notes(notes)['validated'])
        root=self.root/'raw-alias';shutil.copytree(raw.parent,root);path=root/raw.name;value=batch.load(path)
        value['documents'][0]['raw_parse']['nodes'][1]['bytes']=float(value['documents'][0]['raw_parse']['nodes'][1]['bytes'])
        path.write_bytes(batch.canonical(value))
        with self.assertRaisesRegex(ValueError,'Raw parse differs'):readings.validate_file_readings(path)

    def test_unselected_equal_byte_root_cannot_resolve_selected_member(self):
        raw=self.prepare_zip(both=False);notes=self.seal_zip_notes(raw);data=batch.load(notes)
        data['records'][0]['evidence']['locator']['root_source_path']='inputs/B.zip';notes.write_bytes(batch.canonical(data))
        with self.assertRaisesRegex(ValueError,'Note locator'):readings.validate_semantic_notes(notes)
        report=readings.validate_file_readings(raw);self.assertFalse(report['all_sources_read'])

    def test_b1_b3_zip_rows_are_pointer_metadata_without_duplicated_leaf_text(self):
        import batch_collection as collection
        raw=self.prepare_zip();notes=self.seal_zip_notes(raw)
        result=direct.host.finalize_return(self.run,'one',notes);self.assertEqual(result['job_status'],'succeeded');self.record(self.c,result)
        target=self.root/'collection';collection.collect_jobs(self.run,target);self.assertTrue(collection.validate_collection(target)['validated'])
        # The public index has metadata and pointers; raw physical text lives in run/.
        index=batch.load(target/'index.json')
        physical=[r for r in index['records'] if r['entity_type']=='physical_document']
        self.assertEqual(len(physical),2)
        for row in physical:
            self.assertNotIn('nodes',row['record']['raw_parse']);self.assertNotIn('selected_documents',row['record']['raw_parse'])
            self.assertEqual(set(row['record']),{'source_pin','copied_source_path','raw_parse'})
            self.assertEqual(set(row['record']['raw_parse']),{'format','format_reader','status','complete','options','limits','backend',
                'root_source','inventory_complete','usage','scope','warnings','error','review','scientific_classification'})
        members=[r for r in index['records'] if r['entity_type']=='archive_member']
        selected=[r for r in index['records'] if r['entity_type']=='selected_archive_document']
        self.assertEqual(len(members),4);self.assertEqual(len(selected),2)
        self.assertEqual(len({r['id'] for r in members}),4)
        for row in members:
            self.assertEqual(set(row['record']),{'root_source_path','root_source_sha256','node_id','parent_id','member_name',
                'member_chain','depth','format','sha256','bytes','status'})
        for row in selected:
            self.assertEqual(set(row['record']),{'root_source_path','node_id','member_chain','source','reader_plan','parse_summary'})
            self.assertEqual(set(row['record']['parse_summary']),{'format','status','complete','backend_name','backend_version',
                'execution_binding_sha256','scope','warning_codes','error_code','missing_dependencies','review_status','human_reviewed'})
            self.assertIn('/selected_documents/',row['lineage']['json_pointer'])

    def test_every_selected_non_pdf_format_uses_existing_physical_contract_without_subprocess(self):
        import test_xlsx_reader as xlsx
        bodies={'txt':b'Caf\xc3\xa9 1.25\n','csv':b'label,value\nCaf\xc3\xa9,1.25\n',
                'tsv':b'label\tvalue\nCaf\xc3\xa9\t1.25\n','xml':b'<article><body><p>Value 1.25</p></body></article>',
                'docx':direct.FileReadingsTests.docx(self),'xlsx':xlsx.workbook()}
        for fmt,body in bodies.items():
            with self.subTest(format=fmt):
                name='leaf.'+fmt;outer=fixtures.archive([(name,body)]);path=self.root/('source-'+fmt+'.zip');path.write_bytes(outer)
                source=fixtures.pin(outer,'inputs/source-'+fmt+'.zip')
                leaf=readings.reader_plan([fixtures.pin(body,'inputs/L00001.'+fmt)])[0]
                request=dict(member_chain=[name],sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),
                    **{k:leaf[k] for k in ('format','format_reader','options','limits')})
                plan=readings.reader_plan([source],archive_selections={source['path']:[request]})[0]
                with patch('subprocess.Popen',side_effect=AssertionError('Non-PDF member invoked a subprocess')):
                    parsed=readings.parse_file(path,plan)
                self.assertTrue(parsed['inventory_complete']);selected=parsed['selected_documents'][0]
                self.assertEqual(selected['raw_parse']['format'],fmt)
                self.assertIn(selected['raw_parse']['status'],('read','partial'))
                channels=readings._channels(parsed,source_pin=source);self.assertTrue(channels)
                self.assertTrue(all(loc['root_source_path']==source['path'] and loc['kind']=='zip_member' and loc['format']==fmt for loc,text in channels))

    def test_unknown_roots_and_explicit_disabled_pdf_reject_and_no_selection_runs_no_tool(self):
        body=b'%PDF-synthetic';outer=fixtures.archive([('unselected.pdf',body)])
        path=self.root/'pdf-containing.zip';path.write_bytes(outer);source=fixtures.pin(outer)
        with self.assertRaises(ValueError):readings.reader_plan([source],archive_selections={'inputs/unknown.zip':[]})
        with patch('subprocess.Popen',side_effect=AssertionError('Inventory-only PDF invoked tool')):
            parsed=readings.parse_file(path,readings.reader_plan([source])[0])
        self.assertEqual(parsed['selected_documents'],[]);self.assertFalse(parsed['complete'])
        pdf=readings.reader_plan([fixtures.pin(body,'inputs/L00001.pdf')])[0]
        selected=dict(member_chain=['unselected.pdf'],sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),
                      **{k:pdf[k] for k in ('format','format_reader','options','limits')})
        with patch('subprocess.Popen',side_effect=AssertionError('Rejected selection invoked tool')):
            plan=readings.reader_plan([source],archive_selections={source['path']:[selected]})
            with self.assertRaises(ValueError):fixtures.local.validate_selections(plan[0]['options'],plan[0]['limits'],pdf_allowed=False)
        self.assertFalse(self.run.exists())

    def test_mixed_format_b3_gap_whitelists_and_true_move_pointers(self):
        import batch_collection as collection
        import test_xlsx_reader as xlsx
        word=b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>PHYSICAL_SECRET_DOCX 1.25</w:t></w:r></w:p></w:body></w:document>'
        office=[('[Content_Types].xml',b'<Types/>'),('word/document.xml',word)]
        bodies={'a.txt':b'PHYSICAL_SECRET_TXT 1.25\n','b.csv':b'label,value\nPHYSICAL_SECRET_CSV,1.25\n',
                'c.xlsx':xlsx.workbook('<row r="1"><c r="A1" t="inlineStr"><is><t>PHYSICAL_SECRET_XLSX</t></is></c></row>'),
                'd.docx':fixtures.archive(office),
                'e-partial.docx':fixtures.archive(office+[('word/footnotes.xml',b'<footnotes>Unread footnote</footnotes>')]),
                'f-unselected.txt':b'Unselected physical text\n','g-unknown.bin':b'\x00\xffunsupported'}
        body=fixtures.archive(list(bodies.items()));path=self.inputs/'inputs/mixed.zip';path.write_bytes(body)
        job=self.manifest['jobs'][0];job['task_kind']='file_reading'
        job['source_pins']=[direct.pin(self.inputs,'inputs/mixed.zip',source_role='supplement',source_version='synthetic-v1')]
        selected=[]
        for name in sorted(bodies)[:5]:
            payload=bodies[name];leaf=readings.reader_plan([fixtures.pin(payload,'inputs/'+name)])[0]
            selected.append(dict(member_chain=[name],sha256=hashlib.sha256(payload).hexdigest(),bytes=len(payload),
                **{k:leaf[k] for k in ('format','format_reader','options','limits')}))
        plan=readings.reader_plan(job['source_pins'],archive_selections={'inputs/mixed.zip':selected})
        self.init(runtime={'reader_options':{'file_readings':{'one':plan}}});self.c=self.claim()
        self.worker=self.run/self.c['worker_directory'];raw=direct.host.run_payload(self.worker/'payload.json')
        notes=self.seal_zip_notes(raw);result=direct.host.finalize_return(self.run,'one',notes)
        self.assertEqual(result['job_status'],'needs_input');self.record(self.c,result)
        target=self.root/'mixed-collection';collection.collect_jobs(self.run,target)
        before=batch._pins(target);moved=self.root/'moved-mixed';shutil.move(target,moved)
        self.assertFalse(target.exists());self.assertTrue(collection.validate_collection(moved)['validated'])
        self.assertEqual(before,batch._pins(moved))
        index=batch.load(moved/'index.json');queue=batch.load(moved/'review-queue.json')['items']
        rows=index['records'];kinds={'physical_document','archive_member','selected_archive_document','artifact_metadata'}
        members=[r for r in rows if r['entity_type']=='archive_member']
        selected_rows=[r for r in rows if r['entity_type']=='selected_archive_document']
        self.assertEqual(len(members),8);self.assertEqual(len(selected_rows),5)
        self.assertEqual({r['record']['parse_summary']['format'] for r in selected_rows},{'txt','csv','xlsx','docx'})
        for row in rows:
            if row['entity_type'] in kinds:
                self.assertNotIn('PHYSICAL_SECRET',json.dumps(row['record']))
            if row['entity_type']=='artifact_metadata':
                self.assertNotIn('documents',row['record'])
        for row in members:
            self.assertEqual(set(row['record']),{'root_source_path','root_source_sha256','node_id','parent_id','member_name','member_chain','depth','format','sha256','bytes','status'})
        summary_keys={'format','status','complete','backend_name','backend_version','execution_binding_sha256','scope','warning_codes','error_code','missing_dependencies','review_status','human_reviewed'}
        for row in selected_rows:
            self.assertEqual(set(row['record']),{'root_source_path','node_id','member_chain','source','reader_plan','parse_summary'})
            self.assertEqual(set(row['record']['parse_summary']),summary_keys)
        member_gaps=[q for q in queue if q['kind']=='archive_member_gap']
        selected_gaps=[q for q in queue if q['kind']=='selected_archive_document_gap']
        self.assertEqual({q['record']['code'] for q in member_gaps},{'unselected_leaf','unsupported_leaf','selected_leaf_incomplete'})
        self.assertEqual(len(member_gaps),3);self.assertEqual(len(selected_gaps),1)
        for q in member_gaps:self.assertEqual(set(q['record']),{'root_source_path','node_id','code'})
        for q in selected_gaps:self.assertEqual(set(q['record']),{'root_source_path','node_id','status','error_code','warning_codes'})
        for q in queue:
            if q['kind'] in ('archive_member_gap','selected_archive_document_gap','physical_reading_only'):
                self.assertNotIn('PHYSICAL_SECRET',json.dumps(q['record']))
        for row in members+selected_rows:
            lineage=row['lineage'];resolved=batch.load(moved/lineage['artifact_path'])
            for part in lineage['json_pointer'].lstrip('/').split('/'):
                key=part.replace('~1','/').replace('~0','~')
                resolved=resolved[int(key)] if isinstance(resolved,list) else resolved[key]
            self.assertEqual(resolved['node_id'],row['original_id'])
            self.assertEqual(resolved['member_chain'],row['record']['member_chain'])
