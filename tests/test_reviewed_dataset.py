"""Source-backed R2 checks; all researcher records below are synthetic."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_review_decisions as ledger_tests
import test_supplement_candidates as fixtures
from test_attachment_readers import docx, para, cell
import test_content_inventory as inventory_tests

sys.path.insert(0, str(fixtures.SCRIPTS))
import review_decisions as reviews
try:
    import reviewed_dataset as reviewed
except ImportError:
    reviewed = None


class ReviewedDatasetTests(unittest.TestCase):
    save = ledger_tests.ReviewDecisionTests.save
    event = ledger_tests.ReviewDecisionTests.event
    record = ledger_tests.ReviewDecisionTests.record
    researcher_record = ledger_tests.ReviewDecisionTests.researcher_record

    def setUp(self):
        self.assertIsNotNone(reviewed, 'R2 reviewed_dataset is not implemented')
        ledger_tests.ReviewDecisionTests.setUp(self)

    def accept(self, field='mean', human=False, mapping=False, action='accept'):
        index=len(reviews.validate_review(self.review)['events'])+1
        event=self.event(field=field, decision_id='D'+str(index), action=action)
        if mapping:event['subject']=dict(candidate_id='A',field=None,mapping_id='M')
        if human:
            event['actor']=dict(actor_id='synthetic-researcher',kind='human')
            self.researcher_record(event)
        self._output_index=getattr(self,'_output_index',0)+1
        self.review=self.record(event,'decision'+str(self._output_index));return self.review

    def materialize(self, name='materialized'):
        return reviewed.materialize_reviewed(self.review,self.root/name)

    def read(self,path):return json.loads(path.read_text())

    def test_only_accepted_fields_and_mapping_apply_preserving_base(self):
        old=fixtures.digest(self.root/'old.json');original=self.review.read_bytes()
        original_source=fixtures.digest(self.root/'article.txt');original_candidate=self.path.read_bytes()
        self.accept();p=self.materialize('no-mapping')
        rows=self.read(p.parent/'fields.json')['fields']
        self.assertEqual(next(r for r in rows if r['field']=='mean')['status'],'blocked')
        self.assertEqual(self.read(p.parent/'extraction.provisional.json')['observations'][0]['fields']['mean']['value'],10)
        self.accept(mapping=True);p=self.materialize()
        report=reviewed.validate_reviewed(p);self.assertTrue(report['validated']);self.assertFalse(report['analysis_ready'])
        row=next(r for r in report['fields'] if r['field']=='mean')
        self.assertEqual(row['status'],'applied');self.assertEqual(row['decimal_value'],'10');self.assertFalse(row['human_confirmed'])
        data=self.read(p.parent/'extraction.provisional.json');base=self.read(p.parent/'base.extraction.unreviewed.json')
        self.assertEqual(data['schema_version'],'1.0');self.assertEqual(data['observations'][0]['review'],base['observations'][0]['review'])
        self.assertEqual(data['observations'][0]['fields']['se'],base['observations'][0]['fields']['se'])
        self.assertEqual(data['issues'],base['issues']);self.assertEqual(data['observations'][0]['fields']['n'],base['observations'][0]['fields']['n'])
        self.assertEqual(fixtures.digest(self.root/'old.json'),old)
        self.assertEqual(fixtures.digest(self.root/'article.txt'),original_source)
        self.assertEqual((self.root/'review/review.json').read_bytes(),original)
        self.assertEqual(self.path.read_bytes(),original_candidate)
        source=data['observations'][0]['fields']['mean']['evidence'][0]['source_id']
        self.assertNotEqual(source,'S1');self.assertIn(source,data['studies'][0]['source_ids'])
        attachment=next(s for s in data['sources'] if s['source_id']==source)
        self.assertEqual(attachment['source_type'],'attachment');self.assertTrue((p.parent/attachment['path']).is_file())
        self.assertIn('docx_cell',data['observations'][0]['fields']['mean']['evidence'][0]['locator'])
        self.assertEqual(reviews.validate_review(self.review)['data']['head_sha256'],report['data']['decision_head_sha256'])

    def test_human_fields_view_requires_both_mapping_and_field_declarations(self):
        self.accept(human=True);self.accept(mapping=True);self.accept('se')
        p=self.materialize();out=reviewed.export_reviewed(p,self.root/'human','json','human_confirmed')
        view=self.read(out/'fields.json');self.assertEqual(view['fields'],[])
        self.assertEqual(view['identity_assurance'],'declared_only_not_authenticated')
        self.assertTrue(self.read(out/'coverage.json')['human_pending'])
        self.assertEqual(self.read(out/'base.extraction.unreviewed.json')['observations'][0]['review']['status'],'unreviewed')
        self.assertFalse((out/'extraction.provisional.json').exists())
        event=self.event(field=None,decision_id='D4',subject=dict(candidate_id='A',field=None,mapping_id='M'),actor=dict(actor_id='synthetic-researcher',kind='human'),supersedes_decision_id='D2')
        self.researcher_record(event);self.review=self.record(event,'human-mapping');p=self.materialize('partially-human')
        out=reviewed.export_reviewed(p,self.root/'partially-human-export',mode='human_confirmed')
        self.assertEqual([r['field'] for r in self.read(out/'fields.json')['fields']],['mean'])
        self.assertEqual(self.read(out/'base.extraction.unreviewed.json')['observations'][0]['review']['status'],'unreviewed')

    def test_unknown_pair_and_unaccepted_fields_never_become_typed(self):
        self.data=fixtures.CandidateTests.fixture(self,True);self.link=fixtures.CandidateTests.linkage(self,self.data,True)
        self.review=reviews.init_review(self.path,self.link,self.root/'unknown')
        self.accept('plus_minus');self.accept(mapping=True);p=self.materialize();rows=self.read(p.parent/'fields.json')['fields']
        row=next(r for r in rows if r['field']=='plus_minus');self.assertEqual(row['decimal_value'],'2');self.assertNotEqual(row['status'],'applied')
        self.assertFalse(any(r['status']=='applied' for r in rows))

    def test_stale_role_and_cross_object_proof_refuse_materialization(self):
        self.accept();self.accept(mapping=True)
        cp=self.review.parent/'candidate/candidates.json';data=self.read(cp);data['candidates'][0]['role']='raw_observation';cp.write_text(json.dumps(data))
        self.assertRaises(ValueError,self.materialize);self.assertFalse((self.root/'materialized').exists())
        data['candidates'][0]['role']='group_summary';data['candidates'][0]['evidence'][1]['scope']='cross_object';cp.write_text(json.dumps(data))
        self.assertRaises(ValueError,self.materialize)

    def test_unknown_context_preserves_comparison_and_pending(self):
        self.data['candidates'][0]['fields']['unit']=dict(value=None,status='unclear',reason='Unknown source unit',evidence=[])
        self.save(self.data);self.review=reviews.init_review(self.path,self.link,self.root/'unknown-context')
        self.accept();self.accept(mapping=True);p=self.materialize();row=next(r for r in self.read(p.parent/'fields.json')['fields'] if r['field']=='mean')
        self.assertEqual(row['status'],'applied');self.assertTrue(row['context_blockers']);self.assertEqual(row['comparison']['result'],'incomparable')
        self.assertFalse(row['context_compatible']);self.assertFalse(row['human_confirmed'])

    def test_reject_defer_correction_do_not_apply(self):
        self.accept(mapping=True);self.accept(action='reject');self.accept('se',action='defer')
        p=self.materialize();self.assertFalse(any(r['status']=='applied' for r in self.read(p.parent/'fields.json')['fields']))
        self.assertRaises(ValueError,self.record,self.event(field='se',decision_id='D4',supersedes_decision_id='D2'),'cross-subject')

    def test_precision_origin_n_and_formula_safety(self):
        self.assertEqual(reviewed.compatible_number('0.1'),0.1)
        for token in ('0.123456789012345678901','1e309','NaN','Infinity'):
            self.assertRaises(ValueError,reviewed.compatible_number,token)
        self.data['candidates'][0]['value_origin']='digitized_estimate';self.save(self.data)
        self.review=reviews.init_review(self.path,self.link,self.root/'origin');self.accept();self.accept(mapping=True)
        p=self.materialize();row=next(r for r in self.read(p.parent/'fields.json')['fields'] if r['field']=='mean')
        self.assertEqual(row['value_origin'],'digitized_estimate');self.assertEqual(row['status'],'blocked')
        self.assertEqual(reviewed.csv_safe('=1+1'),"'=1+1")
        self.assertEqual(reviewed.csv_safe('\t=1'),"'\t=1")

    def test_independent_validation_replays_not_sidecar_self_hash(self):
        self.accept();self.accept(mapping=True)
        for mode in ('value','head','origin','source','lineage'):
            p=self.materialize('tamper-'+mode)
            if mode=='head':
                data=self.read(p);data['decision_head_sha256']='0'*64;p.write_text(json.dumps(data))
            else:
                name='fields.json' if mode in ('value','origin') else 'extraction.provisional.json' if mode=='source' else 'lineage.json'
                f=p.parent/name;data=self.read(f)
                if mode=='value':next(r for r in data['fields'] if r['field']=='mean')['applied_value']=999
                elif mode=='origin':next(r for r in data['fields'] if r['field']=='mean')['value_origin']='researcher_interpretation'
                elif mode=='source':data['sources'][-1]['source_type']='article'
                else:data['decision_head_sha256']='0'*64
                f.write_text(json.dumps(data));manifest=self.read(p);manifest['files'][name]=fixtures.digest(f);p.write_text(json.dumps(manifest))
            with self.subTest(mode=mode):self.assertRaises(ValueError,reviewed.validate_reviewed,p)

    def test_move_allowlist_symlinks_overwrite_and_export_validation(self):
        self.accept();self.accept(mapping=True);(self.review.parent/'secret').write_text('not copied');p=self.materialize()
        self.assertFalse((p.parent/'review/secret').exists());self.assertRaises(ValueError,self.materialize)
        moved=self.root/'moved';shutil.move(p.parent,moved);shutil.rmtree(self.review.parent)
        p=moved/'reviewed.json';self.assertTrue(reviewed.validate_reviewed(p)['validated'])
        out=reviewed.export_reviewed(p,self.root/'export','csv');self.assertTrue((out/'fields.csv').is_file())
        self.assertTrue(reviewed.validate_reviewed(out/'reviewed.json')['validated'])
        self.assertRaises(ValueError,reviewed.export_reviewed,p,out)
        alias=self.root/'alias';alias.symlink_to(self.root,target_is_directory=True)
        self.assertRaises(ValueError,reviewed.export_reviewed,p,alias/'nested/export')
        f=p.parent/'fields.json';saved=f.read_bytes();f.unlink();replacement=self.root/'replacement';replacement.write_bytes(saved);f.symlink_to(replacement)
        self.assertRaises(ValueError,reviewed.validate_reviewed,p)

    def test_replay_detects_json_number_type_tampering_even_with_new_self_hash(self):
        self.accept();self.accept(mapping=True);p=self.materialize()
        f=p.parent/'fields.json';data=self.read(f)
        row=next(r for r in data['fields'] if r['field']=='mean');row['applied_value']=10.0
        f.write_text(json.dumps(data));manifest=self.read(p);manifest['files']['fields.json']=fixtures.digest(f);p.write_text(json.dumps(manifest))
        self.assertRaises(ValueError,reviewed.validate_reviewed,p)

    def test_both_sides_missing_strata_do_not_claim_context_compatibility(self):
        self.accept();self.accept(mapping=True);p=self.materialize()
        row=next(r for r in self.read(p.parent/'fields.json')['fields'] if r['field']=='mean')
        self.assertFalse(row['context_compatible'])
        self.assertTrue(any('sampling_depth' in b for b in row['unreported_context']))
        self.assertTrue(all('not evidence of conflict' in b for b in row['unreported_context']))

    def test_source_backed_long_decimal_is_blocked_without_rounding(self):
        self.root=self.root/'precision-case';self.root.mkdir()
        token='0.123456789012345678901';raw=token+'±2a; n=3'
        body=para('Synthetic table: means ± SE; Control; final; mg/kg; response.')
        body+='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell(raw)+'</w:tr></w:tbl>'
        registry=inventory_tests.ContentInventoryTests.registered(self,docx(body),'docx')
        readings=fixtures.readers.read_contents(fixtures.inventory.inventory(registry,self.root/'inventory'),self.root/'readings')
        self.path=fixtures.candidates.init_candidates(readings,self.root/'candidates')
        data=fixtures.CandidateTests.fixture(self);candidate=data['candidates'][0];candidate['raw_text']=raw;candidate['evidence'][0]['quote']=raw
        for name in ('mean','central'):
            f=candidate['fields'][name];f.update(value=token,token=dict(text=token,fragments=[dict(evidence_id='V',start=0,end=len(token))],join_reason=None))
        for name in ('se','plus_minus'):
            candidate['fields'][name]['token']['fragments'][0].update(start=len(token)+1,end=len(token)+3)
        self.link=fixtures.CandidateTests.linkage(self,data)
        self.review=reviews.init_review(self.path,self.link,self.root/'review');self.accept();self.accept(mapping=True)
        p=self.materialize();row=next(r for r in self.read(p.parent/'fields.json')['fields'] if r['field']=='mean')
        self.assertEqual(row['status'],'blocked');self.assertEqual(row['decimal_value'],token)
        self.assertEqual(row['raw_token']['text'],token);self.assertIsNone(row['applied_value'])
        self.assertEqual(self.read(p.parent/'extraction.provisional.json')['observations'][0]['fields']['mean']['value'],10)

    def test_count_tiers_need_explicit_analysed_claim_and_preserve_schema(self):
        count=dict(value=3,status='reported',reason='Synthetic analysed count',evidence=['V'],count_unit='plot',scope='per group',token=dict(text='3',fragments=[dict(evidence_id='V',start=9,end=10)]))
        self.data['candidates'][0]['fields'].update(n=copy.deepcopy(count),analysed_n=copy.deepcopy(count),design_n=copy.deepcopy(count))
        self.save(self.data);self.review=reviews.init_review(self.path,self.link,self.root/'counts');self.accept('n');self.accept(mapping=True)
        p=self.materialize('count-n-only');rows=self.read(p.parent/'fields.json')['fields']
        self.assertEqual(next(r for r in rows if r['field']=='n')['status'],'blocked')
        self.accept('analysed_n');p=self.materialize('count-v10');ex=self.read(p.parent/'extraction.provisional.json')
        self.assertEqual(ex['schema_version'],'1.0');self.assertNotIn('analysed_n',ex['observations'][0]['fields'])
        self.assertEqual(ex['observations'][0]['fields']['n']['value'],3)
        # A fresh 1.1 target and fresh review are required; no re-pinning old decisions.
        old=self.read(self.root/'old.json');old['schema_version']='1.1'
        missing=dict(value=None,status='not_reported',reason='Unknown analysed count',evidence=[])
        old['observations'][0]['fields'].update({k:copy.deepcopy(missing) for k in ('n','design_n','sampled_n','analysed_n')})
        (self.root/'old.json').write_text(json.dumps(old));link=self.read(self.link);link['extraction']['sha256']=fixtures.digest(self.root/'old.json');self.link.write_text(json.dumps(link))
        self.data['mappings'][0]['target_content_sha256']=fixtures.candidates.target_content_sha256(old);self.save(self.data)
        self.review=reviews.init_review(self.path,self.link,self.root/'counts-v11');self.accept('analysed_n');self.accept(mapping=True)
        p=self.materialize('count-v11-unconfirmed-alias');ex=self.read(p.parent/'extraction.provisional.json')
        self.assertIsNone(ex['observations'][0]['fields']['analysed_n']['value'])
        self.accept('n');p=self.materialize('count-v11');ex=self.read(p.parent/'extraction.provisional.json')
        self.assertEqual(ex['schema_version'],'1.1')
        for name in ('n','analysed_n'):
            self.assertEqual(ex['observations'][0]['fields'][name]['value'],3)
            self.assertEqual(ex['observations'][0]['fields'][name]['count_unit'],'plot')
        self.assertIsNone(ex['observations'][0]['fields']['design_n']['value'])

    def test_explicit_non_author_and_conflicting_origins_cannot_be_defaulted(self):
        for index,tag in enumerate(('researcher_interpretation','unknown','digitized_estimate')):
            data=copy.deepcopy(self.data);data['candidates'][0]['value_origin']='author_direct';data['candidates'][0]['fields']['mean']['origin']=tag
            self.save(data);self.review=reviews.init_review(self.path,self.link,self.root/('tag-'+str(index)))
            # Independent snapshots, reset per-case output record names.
            event=self.event();self.review=reviews.record_decision(self.review,event,self.root/('tag-field-'+str(index)))
            event=self.event(field=None,decision_id='D2',subject=dict(candidate_id='A',field=None,mapping_id='M'))
            self.review=reviews.record_decision(self.review,event,self.root/('tag-map-'+str(index)))
            p=self.materialize('tag-materialized-'+str(index));row=next(r for r in self.read(p.parent/'fields.json')['fields'] if r['field']=='mean')
            self.assertEqual(row['status'],'blocked');self.assertNotEqual(row['value_origin'],'author_direct')

    def test_n_alias_cannot_launder_count_origin_in_either_direction_or_schema(self):
        original_data=copy.deepcopy(self.data);old_path=self.root/'old.json';original_old=self.read(old_path)
        count=dict(value=3,status='reported',reason='Synthetic analysed count',evidence=['V'],count_unit='plot',scope='per group',token=dict(text='3',fragments=[dict(evidence_id='V',start=9,end=10)]))
        for schema in ('1.0','1.1'):
            for origin_field in ('n','analysed_n'):
                for tag in ('researcher_interpretation','digitized_estimate','unsupported_custom'):
                    with self.subTest(schema=schema,origin_field=origin_field,origin=tag):
                        data=copy.deepcopy(original_data);data['candidates'][0]['fields'].update(n=copy.deepcopy(count),analysed_n=copy.deepcopy(count))
                        data['candidates'][0]['fields'][origin_field]['value_origin']=tag
                        old=copy.deepcopy(original_old);old['schema_version']=schema
                        if schema=='1.1':
                            missing=dict(value=None,status='not_reported',reason='Unknown analysed count',evidence=[])
                            old['observations'][0]['fields'].update({k:copy.deepcopy(missing) for k in ('n','design_n','sampled_n','analysed_n')})
                        old_path.write_text(json.dumps(old));link=self.read(self.link);link['extraction']['sha256']=fixtures.digest(old_path);self.link.write_text(json.dumps(link))
                        data['mappings'][0]['target_content_sha256']=fixtures.candidates.target_content_sha256(old);self.save(data)
                        name=schema+'-'+origin_field+'-'+tag;self.review=reviews.init_review(self.path,self.link,self.root/('origin-alias-'+name))
                        self.accept('n');self.accept('analysed_n');self.accept(mapping=True)
                        p=self.materialize('alias-materialized-'+name);rows=self.read(p.parent/'fields.json')['fields']
                        nrow=next(r for r in rows if r['field']=='n');arow=next(r for r in rows if r['field']=='analysed_n')
                        self.assertEqual(nrow['status'],'blocked');self.assertNotEqual(nrow['value_origin'],'author_direct')
                        self.assertEqual(nrow['origin_dependency']['field'],'analysed_n')
                        self.assertEqual(nrow['origin_dependency']['value_origin'],arow['value_origin'])
                        self.assertEqual(self.read(p.parent/'extraction.provisional.json')['observations'][0]['fields']['n'],old['observations'][0]['fields']['n'])
                        self.assertTrue(reviewed.validate_reviewed(p)['validated'])

    def test_pdf_physical_page_survives_v1_evidence_projection(self):
        evidence=dict(ref=dict(kind='pdf',page=2,line_start=3,line_end=4),quote='Synthetic exact physical lines')
        item=reviewed.v1_evidence(evidence,'ATT-source')
        self.assertEqual(item['page'],2);self.assertEqual(item['quote'],evidence['quote'])
        self.assertEqual(json.loads(item['locator']),evidence['ref']);self.assertEqual(item['source_id'],'ATT-source')
        docx_evidence=dict(ref=dict(kind='docx_cell',table=1,row=2,physical_cell=3),quote='Synthetic physical cell')
        self.assertNotIn('page',reviewed.v1_evidence(docx_evidence,'ATT-source'))

    def test_cli_materialize_validate_export_are_explicit(self):
        self.accept();self.accept(mapping=True)
        script=fixtures.SCRIPTS/'reviewed_dataset.py'
        def cli(*args):
            r=subprocess.run([sys.executable,str(script),*map(str,args)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
        result=cli('materialize',self.review,'--out',self.root/'cli');p=Path(result['reviewed'])
        self.assertTrue(cli('validate',p)['validated'])
        cli('export',p,'--out',self.root/'cli-export','--format','csv','--mode','human_confirmed')
        self.assertEqual(self.read(self.root/'cli-export/fields.json')['fields'],[])


if __name__=='__main__':unittest.main()
