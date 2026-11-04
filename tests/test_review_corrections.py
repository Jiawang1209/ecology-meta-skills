"""Explicitly synthetic correction revisions. No real paper or human record is used."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_supplement_candidates as fixtures
from test_attachment_readers import docx, para, cell
import test_content_inventory as inventory_tests
import review_decisions as reviews
import reviewed_dataset as reviewed


def offline_guard(forbidden,allowed):
    """Python audit instrumentation, including validator children; not an OS sandbox."""
    return ("import sys,os\n_forbidden="+repr([str(p) for p in forbidden])+"\n_allowed="+repr([str(p) for p in allowed])+"\n"
            "def _guard_audit(event,args):\n"
            " if event in ('socket.__new__','socket.connect','socket.getaddrinfo'):raise AssertionError('offline socket guard')\n"
            " if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):\n"
            "  path=os.path.abspath(os.fsdecode(args[0]))\n"
            "  if any(path==p or path.startswith(p+os.sep) for p in _forbidden) and not any(path==p or path.startswith(p+os.sep) for p in _allowed):raise AssertionError('original path forbidden: '+path)\n"
            "sys.addaudithook(_guard_audit)\n")


class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.old_candidate,self.old_link=self.version('v1','10','A')
        self.review=reviews.init_review(self.old_candidate,self.old_link,self.root/'old-init')
        self.review=self.append(self.event('old-field'), 'old-field')
        self.review=self.append(self.event('old-map',mapping=True), 'old-map')
        self.old=self.review
        self.old_materialized=reviewed.materialize_reviewed(self.old,self.root/'old-materialized')
        self.new_candidate,self.new_link=self.version('v2','12','B')
        parent=reviews.validate_review(self.old)
        ev=parent['events'][0]
        self.spec=dict(predecessor=dict(path='predecessor/review.json',sha256=fixtures.digest(self.old),head_sha256=parent['data']['head_sha256'],input_fingerprint=parent['data']['input_fingerprint']),
                       old_claim=dict(decision_id=ev['decision_id'],event_sha256=parent['data']['events'][0]['sha256'],subject=ev['subject'],mapping_id='M'),
                       new_claim=dict(subject=dict(candidate_id='B',field='mean',mapping_id=None),mapping_id='M'))

    def version(self,name,value,cid,source_note='',group='Control',paper_id='SYNTHETIC',article_text=None):
        class Builder:
            save=fixtures.CandidateTests.save
        b=Builder();b.root=self.root/name;b.root.mkdir()
        header='Synthetic table: means ± SE; '+group+'; final; mg/kg; response.'
        body=para(header)
        raw=value+'±2a; n=3'
        body+='<w:tbl><w:tblGrid><w:gridCol/></w:tblGrid><w:tr>'+cell(raw)+'</w:tr></w:tbl>'
        registry=inventory_tests.ContentInventoryTests.registered(b,docx(body+para(source_note) if source_note else body),'docx')
        if paper_id!='SYNTHETIC' or article_text is not None:
            reg=json.loads(registry.read_text());reg['paper']['paper_id']=paper_id
            if article_text is not None:
                article=next(a for a in reg['assets'] if a['asset_id']==reg['paper']['article_asset_id']);(registry.parent/article['path']).write_text(article_text);(b.root/'article.txt').write_text(article_text)
                article.update(sha256=fixtures.digest(registry.parent/article['path']),bytes=(registry.parent/article['path']).stat().st_size)
            registry.write_text(json.dumps(reg))
        reading=fixtures.readers.read_contents(fixtures.inventory.inventory(registry,b.root/'inventory'),b.root/'readings')
        b.path=fixtures.candidates.init_candidates(reading,b.root/'candidates')
        data=fixtures.CandidateTests.fixture(b);c=data['candidates'][0];c.update(candidate_id=cid,raw_text=raw);c['evidence'][0]['quote']=raw;c['evidence'][1]['quote']=header;c['fields']['group']['value']=group
        for key in ('mean','central'):
            c['fields'][key].update(value=value,token=dict(text=value,fragments=[dict(evidence_id='V',start=0,end=2)],join_reason=None))
        target=fixtures.CandidateTests.linkage(b,data);data['mappings'][0]['candidate_id']=cid
        if group!='Control':
            t=json.loads((b.root/'old.json').read_text());t['observations'][0]['fields']['group']['value']=group;(b.root/'old.json').write_text(json.dumps(t))
            link=json.loads(target.read_text());link['extraction']['sha256']=fixtures.digest(b.root/'old.json');target.write_text(json.dumps(link))
            data['mappings'][0]['context']['group']=group;data['mappings'][0]['target_content_sha256']=fixtures.candidates.target_content_sha256(t)
        b.save(data)
        return b.path,target

    def event(self,did,action='accept',mapping=False,**changes):
        data=reviews.validate_review(self.review)['data'];cid=json.loads((self.review.parent/'candidate/candidates.json').read_text())['candidates'][0]['candidate_id']
        e=dict(decision_id=did,timestamp='2026-11-04T00:00:00Z',parent_head_sha256=data['head_sha256'],input_fingerprint=data['input_fingerprint'],
               subject=dict(candidate_id=cid,field=None if mapping else 'mean',mapping_id='M' if mapping else None),action=action,
               actor=dict(actor_id='synthetic-agent',kind='ai'),confirmation=dict(kind='agent_source_check',reference='synthetic-source-check'),reason='Synthetic local source verification only',evidence_ids=['V','C'],supersedes_decision_id=None)
        e.update(changes);return e

    def append(self,event,name):return reviews.record_decision(self.review,event,self.root/name)
    def init(self,name='new-init',spec=None):
        self.assertTrue(callable(getattr(reviews,'init_correction_review',None)), 'explicit correction revision API missing')
        return reviews.init_correction_review(self.new_candidate,self.new_link,self.old,spec or self.spec,self.root/name)
    def refs(self):
        d=reviews.validate_review(self.review)['data'];c=d['inputs']['correction']
        return dict(predecessor=c['predecessor'],old_claim=c['old_claim']),dict(candidate_sha256=d['inputs']['candidate']['sha256'],input_fingerprint=d['input_fingerprint'],new_claim=c['new_claim'])
    def propose(self):
        old,new=self.refs();self.review=self.append(self.event('proposal','propose_correction',proposal=dict(description='Synthetic attachment corrected 10 to 12',old_decision=old,new_candidate=new)),'proposal');return self.review
    def accepted(self):
        self.review=self.init();self.propose();old,_=self.refs()
        self.review=self.append(self.event('corrected',supersedes_decision_id='proposal',supersedes_decision_ref=old),'corrected')
        self.review=self.append(self.event('new-map',mapping=True),'new-map');return self.review
    def fields(self,path):return json.loads((path.parent/'fields.json').read_text())['fields']
    def applied(self,path):return [r for r in self.fields(path) if r['status']=='applied']
    def snapshot(self,root):return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}

    def test_numeric_revision_full_lifecycle_export_and_old_bytes(self):
        protected=self.snapshot(self.old.parent);old_product=self.snapshot(self.old_materialized.parent);original_inputs={name:self.snapshot(self.root/name) for name in ('v1','v2')}
        self.assertEqual(self.applied(self.old_materialized)[0]['applied_value'],10)
        self.review=self.init();self.assertTrue(all(r['state']=='unreviewed' and r['actor'] is None for r in reviews.reduce_decisions(self.review)['subjects']))
        self.propose();p=reviewed.materialize_reviewed(self.review,self.root/'proposed-view');self.assertEqual(self.applied(p),[])
        old,new=self.refs();self.review=self.append(self.event('corrected',supersedes_decision_id='proposal',supersedes_decision_ref=old),'corrected')
        p=reviewed.materialize_reviewed(self.review,self.root/'field-view');self.assertEqual(self.applied(p),[])
        self.review=self.append(self.event('new-map',mapping=True),'new-map')
        p=reviewed.materialize_reviewed(self.review,self.root/'new-view');row=self.applied(p)[0]
        self.assertEqual(row['applied_value'],12);self.assertFalse(row['human_confirmed']);self.assertFalse(row['analysis_ready'])
        self.assertEqual(row['correction'],dict(accept_decision_id='corrected',supersedes_decision_ref=old,new_candidate=new))
        self.assertEqual(json.loads((p.parent/'lineage.json').read_text())['correction'],row['correction'])
        for fmt in ('json','csv'):
            out=reviewed.export_reviewed(p,self.root/('export-'+fmt),fmt)
            self.assertTrue(reviewed.validate_reviewed(out/'reviewed.json')['validated'])
            self.assertEqual(json.loads((out/'extraction.provisional.json').read_text())['observations'][0]['fields']['mean']['value'],12)
        out=reviewed.export_reviewed(p,self.root/'human',mode='human_confirmed');self.assertEqual(json.loads((out/'fields.json').read_text())['fields'],[])
        self.assertEqual(self.snapshot(self.old.parent),protected);self.assertEqual(self.snapshot(self.old_materialized.parent),old_product)
        self.assertEqual({name:self.snapshot(self.root/name) for name in ('v1','v2')},original_inputs)

    def test_exact_refs_and_no_proposal_bypass(self):
        self.review=self.init();old,new=self.refs()
        events=[self.event('bad'),self.event('bad','propose_correction',proposal=dict(description='description only'))]
        for key in ('predecessor','old_claim'):
            wrong=copy.deepcopy(old);wrong[key][next(iter(wrong[key]))]='wrong'
            events.append(self.event('bad','propose_correction',proposal=dict(description='synthetic',old_decision=wrong,new_candidate=new)))
        wrong=copy.deepcopy(new);wrong['candidate_sha256']='0'*64
        events.append(self.event('bad','propose_correction',proposal=dict(description='synthetic',old_decision=old,new_candidate=wrong)))
        for i,event in enumerate(events):
            with self.subTest(index=i):
                self.assertRaises(ValueError,self.append,event,'bad-'+str(i));self.assertFalse((self.root/('bad-'+str(i))).exists())
        self.propose()
        for i,changes in enumerate(({},dict(supersedes_decision_ref={}),dict(supersedes_decision_ref=old,supersedes_decision_id=None))):
            e=self.event('bad',supersedes_decision_id='proposal');e.update(changes)
            with self.subTest(index=i):self.assertRaises(ValueError,self.append,e,'bad-accept-'+str(i))

    def test_legacy_version_rejects_new_fields_and_unknown_version(self):
        self.assertEqual(reviews.reduce_decisions(self.old)['review_version'],'1.0')
        e=self.event('new',supersedes_decision_id='old-field',supersedes_decision_ref={})
        self.assertRaises(ValueError,self.append,e,'legacy-extra')
        saved=self.old.read_bytes();d=json.loads(saved);d['inputs']['correction']={}
        self.old.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,'input manifest fields'):reviews.validate_review(self.old)
        d=json.loads(saved);d['review_version']='future';self.old.write_text(json.dumps(d))
        self.assertRaises(ValueError,reviews.validate_review,self.old)


    def test_bad_predecessor_and_claim_references_never_publish(self):
        changes=[('predecessor','sha256'),('predecessor','head_sha256'),('predecessor','input_fingerprint'),('old_claim','event_sha256'),('old_claim','decision_id')]
        for i,(section,key) in enumerate(changes):
            spec=copy.deepcopy(self.spec);spec[section][key]='bad' if key=='decision_id' else '0'*64
            with self.subTest(key=key):
                self.assertRaises(ValueError,self.init,'bad-parent-'+str(i),spec);self.assertFalse((self.root/('bad-parent-'+str(i))).exists())
        for path in ('../review.json','/review.json','predecessor/../review.json'):
            spec=copy.deepcopy(self.spec);spec['predecessor']['path']=path
            self.assertRaises(ValueError,self.init,'bad-path',spec)
        self.review=self.old
        self.review=self.append(self.event('old-replaced',supersedes_decision_id='old-field'),'old-replaced')
        self.old=self.review;d=reviews.validate_review(self.old)['data'];self.spec['predecessor'].update(sha256=fixtures.digest(self.old),head_sha256=d['head_sha256'])
        self.assertRaises(ValueError,self.init,'not-current')

    def test_same_ids_do_not_prove_logical_identity(self):
        # All changes are made to explicit new source inputs before init, never saved ledgers.
        candidate_bytes=self.new_candidate.read_bytes();target=self.new_link.parent/'old.json';target_bytes=target.read_bytes();link_bytes=self.new_link.read_bytes()
        for i,kind in enumerate(('observation','group','timepoint','study','comparison','context','stratum','nonlinked','field','paper')):
            d=json.loads(candidate_bytes);t=json.loads(target_bytes);link=json.loads(link_bytes)
            c=d['candidates'][0];m=d['mappings'][0];o=t['observations'][0]
            c['candidate_id']='A';m['candidate_id']='A';spec=copy.deepcopy(self.spec);spec['new_claim']['subject']['candidate_id']='A'
            if kind=='observation':o['observation_id']='O2';m['observation_id']='O2'
            elif kind=='group':o['group_id']='treatment';m['expected_group_id']='treatment'
            elif kind=='timepoint':o['timepoint_id']='other';m['context']['timepoint_id']='other'
            elif kind=='study':t['studies'][0]['study_id']='E2';o['study_id']='E2';m['context']['study_id']='E2'
            elif kind=='comparison':o['comparison_id']='C2';m['context']['comparison_id']='C2'
            elif kind=='context':
                o['fields']['group']['value']='Treatment';m['context']['group']='Treatment'
                c['fields']['group']['value']='Treatment' # invalid local quote also refuses; identity is independently checked below.
            elif kind=='stratum':
                t['studies'][0]['fields']['sampling_depth']=dict(value=None,status='unclear',reason='Synthetic unresolved depth',evidence=[])
            elif kind=='nonlinked':m.update(status='unresolved',observation_id=None)
            elif kind=='field':spec['new_claim']['subject']['field']='se'
            elif kind=='paper':d['paper_id']='OTHER'
            target.write_text(json.dumps(t));link['extraction']['sha256']=fixtures.digest(target);self.new_link.write_text(json.dumps(link))
            m['target_content_sha256']=fixtures.candidates.target_content_sha256(t);self.new_candidate.write_text(json.dumps(d))
            with self.subTest(kind=kind):
                if kind in ('observation','group','timepoint','study','comparison','stratum'):
                    self.assertTrue(fixtures.candidates.validate_candidates(self.new_candidate)['validated'])
                    fixtures.candidates.compare_candidates(self.new_candidate,self.new_link)
                self.assertRaises(ValueError,self.init,'wrong-object-'+str(i),spec);self.assertFalse((self.root/('wrong-object-'+str(i))).exists())
        self.new_candidate.write_bytes(candidate_bytes);target.write_bytes(target_bytes);self.new_link.write_bytes(link_bytes)
        self.review=self.init();self.assertTrue(reviews.validate_review(self.review)['inputs_verified'])

    def test_noop_artifact_description_and_review_status_are_not_revisions(self):
        original=self.new_candidate;original_link=self.new_link
        self.new_candidate=self.old_candidate;self.new_link=self.old_link
        self.spec['new_claim']['subject']['candidate_id']='A'
        self.assertRaises(ValueError,self.init,'same-artifact')
        saved=self.new_candidate.read_bytes()
        for i,kind in enumerate(('description','review','labels')):
            data=json.loads(saved)
            if kind=='description':data['candidates'][0]['fields']['mean']['reason']='Unrelated new description only'
            elif kind=='review':data['candidates'][0]['review'].update(status='source_checked',reviewer='synthetic-agent')
            else:
                def labels(value):
                    if isinstance(value,dict):return {key:labels(v) for key,v in value.items()}
                    if isinstance(value,list):return [labels(v) for v in value]
                    return {'V':'renamed-value-evidence','C':'renamed-context-evidence'}.get(value,value) if isinstance(value,str) else value
                data=labels(data)
            self.new_candidate.write_text(json.dumps(data))
            self.assertTrue(fixtures.candidates.validate_candidates(self.new_candidate)['validated']);fixtures.candidates.compare_candidates(self.new_candidate,self.new_link)
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(ValueError,'changed value/token/evidence/source'):self.init('noop-'+str(i))
        self.new_candidate.write_bytes(saved);self.new_candidate=original;self.new_link=original_link

    def test_defer_reject_history_and_foreign_ref_gate(self):
        self.review=self.init();self.propose();old,_=self.refs()
        self.review=self.append(self.event('deferred','defer',supersedes_decision_id='proposal'),'deferred')
        self.review=self.append(self.event('rejected','reject',supersedes_decision_id='deferred'),'rejected')
        self.review=self.append(self.event('accepted',supersedes_decision_id='rejected',supersedes_decision_ref=old),'accepted')
        self.assertEqual(next(r for r in reviews.reduce_decisions(self.review)['subjects'] if r['subject']['field']=='mean')['decision_id'],'accepted')
        self.assertRaises(ValueError,self.append,self.event('foreign',mapping=True,supersedes_decision_ref=old),'foreign')

    def test_human_receipt_binds_new_fingerprint_even_same_subject_actor_reason(self):
        # Same candidate ID and exactly matching receipt scope, only input fp wrong.
        d=json.loads(self.new_candidate.read_text());d['candidates'][0]['candidate_id']='A';d['mappings'][0]['candidate_id']='A';self.new_candidate.write_text(json.dumps(d));self.spec['new_claim']['subject']['candidate_id']='A'
        self.review=self.old
        old_event=self.event('old-human',actor=dict(actor_id='synthetic-researcher',kind='human'),supersedes_decision_id='old-field')
        old_receipt={key:copy.deepcopy(old_event[key]) for key in ('subject','action','reason')};old_receipt.update(synthetic=True,actor_id=old_event['actor']['actor_id'],input_fingerprint=old_event['input_fingerprint'])
        retained_receipt=self.root/'actual-synthetic-old-receipt.json';retained_receipt.write_text(json.dumps(old_receipt))
        old_event['confirmation']=dict(kind='researcher_record',path=str(retained_receipt),sha256=fixtures.digest(retained_receipt))
        self.review=self.append(old_event,'old-human');self.old=self.review;parent=reviews.validate_review(self.old)
        self.spec['predecessor'].update(sha256=fixtures.digest(self.old),head_sha256=parent['data']['head_sha256'])
        self.spec['old_claim'].update(decision_id='old-human',event_sha256=parent['data']['events'][-1]['sha256'])
        self.review=self.init();self.assertTrue(all(r['actor'] is None and not r['human_confirmed'] for r in reviews.reduce_decisions(self.review)['subjects']));self.propose();old,_=self.refs()
        e=self.event('synthetic-human',actor=dict(actor_id='synthetic-researcher',kind='human'),supersedes_decision_id='proposal',supersedes_decision_ref=old)
        record=copy.deepcopy(old_receipt)
        for key in ('subject','action','reason'):self.assertEqual(record[key],e[key])
        self.assertEqual(record['actor_id'],e['actor']['actor_id']);self.assertNotEqual(record['input_fingerprint'],e['input_fingerprint'])
        receipt=self.root/'synthetic-receipt.json';receipt.write_text(json.dumps(record))
        e['confirmation']=dict(kind='researcher_record',path=str(receipt),sha256=fixtures.digest(receipt))
        with self.assertRaisesRegex(ValueError,'input_fingerprint'):self.append(e,'receipt-old-fp')
        record['input_fingerprint']=e['input_fingerprint'];receipt.write_text(json.dumps(record));e['confirmation']['sha256']=fixtures.digest(receipt)
        self.review=self.append(e,'receipt-current-fp');states=reviews.reduce_decisions(self.review)['subjects']
        self.assertTrue(next(r for r in states if r['subject']['field']=='mean')['human_confirmed'])
        self.assertEqual(next(r for r in states if r['subject']['mapping_id']=='M')['state'],'unreviewed')
        p=reviewed.materialize_reviewed(self.review,self.root/'receipt-view');self.assertEqual(self.applied(p),[])

    def test_retained_sources_stale_restore_without_repin_and_structural_tamper(self):
        self.accepted();p=reviewed.materialize_reviewed(self.review,self.root/'stable-product')
        manifest=self.review.read_bytes();data=json.loads(manifest)
        paths=[next(pin['path'] for pin in data['inputs']['files'] if pin['path'].startswith('predecessor/') and '/sources/' in pin['path']),
               next(pin['path'] for pin in data['inputs']['files'] if pin['path'].startswith('candidate/') and '/objects/' in pin['path'])]
        for i,name in enumerate(paths):
            source=self.review.parent/name;raw=source.read_bytes();source.write_bytes(b'synthetic stale bytes')
            self.assertTrue(reviews.validate_review(self.review)['stale'])
            self.assertRaises(ValueError,self.append,self.event('blocked',mapping=True,supersedes_decision_id='new-map'),'stale-record-'+str(i))
            self.assertRaises(ValueError,reviewed.materialize_reviewed,self.review,self.root/('stale-view-'+str(i)))
            source.write_bytes(raw);self.assertTrue(reviews.validate_review(self.review)['inputs_verified']);self.assertEqual(self.review.read_bytes(),manifest)
            retained=p.parent/'review'/name;retained_raw=retained.read_bytes();retained.write_bytes(b'synthetic stale bytes')
            self.assertRaises(ValueError,reviewed.export_reviewed,p,self.root/('stale-export-'+str(i)))
            retained.write_bytes(retained_raw);self.assertTrue(reviewed.validate_reviewed(p)['validated'])
        for i,name in enumerate(('predecessor/review.json','predecessor/events/000001.json','predecessor/history/000001.json','events/000002.json')):
            f=self.review.parent/name;raw=f.read_bytes();f.write_bytes(b'{}')
            with self.subTest(path=name):self.assertRaises(ValueError,reviews.validate_review,self.review)
            f.write_bytes(raw)

    def test_portable_graph_true_move_offline_and_missing_parent_files(self):
        self.accepted();p=reviewed.materialize_reviewed(self.review,self.root/'portable')
        before=self.snapshot(p.parent);moved=self.root/'moved';shutil.move(p.parent,moved)
        # All original trees are made unavailable, including the original reviews.
        for f in list(self.root.iterdir()):
            if f!=moved:
                if f.is_dir():shutil.rmtree(f)
                else:f.unlink()
        p=moved/'reviewed.json';self.assertEqual(before,self.snapshot(moved))
        with patch('socket.socket',side_effect=AssertionError('offline')):
            self.assertTrue(reviews.validate_review(moved/'review/review.json')['inputs_verified'])
            self.assertTrue(reviewed.validate_reviewed(p)['validated'])
            out=reviewed.export_reviewed(p,self.root/'moved-export','csv');self.assertEqual(self.applied(out/'reviewed.json')[0]['applied_value'],12)
        code="import ssl,socket,sys;socket.socket=lambda *a,**k:(_ for _ in ()).throw(AssertionError('offline'));sys.path.insert(0,sys.argv[1]);import reviewed_dataset as d;d.validate_reviewed(sys.argv[2])"
        code=offline_guard([self.root],[moved,self.root/'moved-export'])+code
        r=subprocess.run([sys.executable,'-B','-I','-c',code,str(fixtures.SCRIPTS),str(p)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        data=json.loads((moved/'review/review.json').read_text());source=next(x['path'] for x in data['inputs']['files'] if x['path'].startswith('predecessor/') and '/sources/' in x['path'])
        for name in ('predecessor/review.json','predecessor/events/000001.json',source):
            f=moved/'review'/name;raw=f.read_bytes();f.unlink()
            with self.subTest(path=name):
                with self.assertRaises((ValueError,OSError)):reviewed.validate_reviewed(p)
            f.write_bytes(raw)

    def test_default_legacy_bytes_against_independent_base967101f_implementation(self):
        baseline=self.root/'baseline-scripts';baseline.mkdir()
        names=subprocess.check_output(['git','ls-tree','-r','--name-only','967101f','skills/ecology-meta-extraction/scripts'],text=True).splitlines()
        for name in names:
            if name.endswith('.py'):(baseline/Path(name).name).write_bytes(subprocess.check_output(['git','show','967101f:'+name]))
        code="""import json,sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import review_decisions as r;import reviewed_dataset as d
out=Path(sys.argv[4]);p=r.init_review(sys.argv[2],sys.argv[3],out/'init')
for i,mapping in enumerate((False,True)):
 data=r.load(p);e=dict(decision_id='fixed-'+str(i),timestamp='2026-11-04T00:00:00Z',parent_head_sha256=data['head_sha256'],subject=dict(candidate_id='A',field=None if mapping else 'mean',mapping_id='M' if mapping else None),action='accept',actor=dict(actor_id='synthetic-agent',kind='ai'),confirmation=dict(kind='agent_source_check',reference='synthetic-source-check'),reason='Synthetic source check',evidence_ids=['V','C'],supersedes_decision_id=None);p=r.record_decision(p,e,out/('event'+str(i)))
r._write(out/'status.json',r.reduce_decisions(p));q=d.materialize_reviewed(p,out/'product');d.export_reviewed(q,out/'export','csv')
"""
        for source,out in ((baseline,self.root/'base-run'),(fixtures.SCRIPTS,self.root/'current-run')):
            p=subprocess.run([sys.executable,'-B','-I','-c',code,str(source),str(self.old_candidate),str(self.old_link),str(out)],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(self.snapshot(self.root/'base-run'),self.snapshot(self.root/'current-run'))


    def test_real_source_revision_with_same_numeric_value_is_allowed(self):
        self.new_candidate,self.new_link=self.version('source-only','10','B','Synthetic explicit new attachment version; same numerical claim')
        self.review=self.init();self.propose();self.assertEqual(reviews.reduce_decisions(self.review)['review_version'],'1.1')
        self.assertNotEqual(reviews.validate_review(self.review)['data']['inputs']['candidate']['sha256'],reviews.validate_review(self.old)['data']['inputs']['candidate']['sha256'])

    def test_depth_and_duplicate_ancestor_guard_precede_recursive_descent(self):
        import review_corrections
        self.review=self.init();d=reviews.validate_review(self.review)['data']
        with patch.object(review_corrections,'MAX_ANCESTORS',0):
            with self.assertRaisesRegex(ValueError,'depth'):reviews.validate_review(self.review)
        with self.assertRaisesRegex(ValueError,'fingerprint/cycle'):reviews.validate_review(self.review,_seen={d['input_fingerprint']})
        # A real second-generation correction retains the first complete graph.
        self.propose();old,_=self.refs();self.review=self.append(self.event('v2-accepted',supersedes_decision_id='proposal',supersedes_decision_ref=old),'v2-accepted')
        self.old=self.review;report=reviews.validate_review(self.old);event=report['events'][-1]
        self.new_candidate,self.new_link=self.version('v3','14','C')
        self.spec=dict(predecessor=dict(path='predecessor/review.json',sha256=fixtures.digest(self.old),head_sha256=report['data']['head_sha256'],input_fingerprint=report['data']['input_fingerprint']),old_claim=dict(decision_id=event['decision_id'],event_sha256=report['data']['events'][-1]['sha256'],subject=event['subject'],mapping_id='M'),new_claim=dict(subject=dict(candidate_id='C',field='mean',mapping_id=None),mapping_id='M'))
        p=self.init('third-generation');self.assertTrue(reviews.validate_review(p)['validated'])
        pins=reviews.validate_review(p)['data']['inputs']['files'];self.assertTrue(any(x['path']=='predecessor/predecessor/review.json' for x in pins))
        with patch.object(review_corrections,'MAX_ANCESTORS',1):
            with self.assertRaisesRegex(ValueError,'depth'):reviews.validate_review(p)

    def test_exact_parent_closure_rejects_omission_and_extra_even_rehashed(self):
        self.review=self.init();data=json.loads(self.review.read_text());raw=self.review.read_bytes()
        for kind in ('omitted','extra'):
            d=copy.deepcopy(data)
            if kind=='omitted':d['inputs']['files']=[x for x in d['inputs']['files'] if x['path']!='predecessor/events/000001.json']
            else:d['inputs']['files'].append(dict(path='predecessor/extra',sha256='0'*64))
            d['input_fingerprint']=reviews.canonical_sha256(d['inputs']);d['head_sha256']=reviews.initial_head(d['input_fingerprint'],'1.1');self.review.write_text(json.dumps(d))
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(ValueError,'closure'):reviews.validate_review(self.review)
        self.review.write_bytes(raw)

    def test_b1_b3_parent_sources_owned_closure_and_current_candidate_only(self):
        import test_batch_collection as bc
        self.accepted();artifact=reviewed.materialize_reviewed(self.review,self.root/'batch-product')
        f=bc.CollectionTests();f.setUp();self.addCleanup(f.doCleanups)
        batch=bc.batch;job=f.manifest['jobs'][0];job.update(paper_doi='10.0000/synthetic',task_kind='extraction',requested_artifact_types=['reviewed_dataset'],source_pins=[])
        seen=set()
        for version in ('v1','v2'):
            registry=self.root/version/'registry/supplements.json';reg=batch.load(registry)
            for asset in reg['assets']:
                if asset['sha256'] in seen:continue
                seen.add(asset['sha256']);name='inputs/'+version+'-'+asset['asset_id']+Path(asset['path']).suffix
                shutil.copyfile(registry.parent/asset['path'],f.inputs/name);job['source_pins'].append(bc.pin(f.inputs,name,source_role=asset['role']))
        bc.write(f.inputs/'protocol.json',dict(schema_version='worker-protocol/1',paper_id=job['paper_id'],paper_doi=job['paper_doi'],version='v1',target={'description':'Synthetic correction closure'}));job['protocol_pin']=bc.pin(f.inputs,'protocol.json',version='v1')
        f.init();claim=f.claim();result=f.result(claim);worker=f.run/claim['worker_directory'];shutil.rmtree(worker/'output');shutil.copytree(artifact.parent,worker/'output/legacy')
        result['artifacts']=[bc.pin(worker,n,artifact_type='reviewed_dataset' if n=='output/legacy/reviewed.json' else 'supporting_file') for n in batch._files(worker) if n.startswith('output/')]
        result['source_coverage']=[dict(path=p['path'],read_status='read',target_data_presence='unknown') for p in claim['dependency_pins']['source_pins']]
        entry=next(a for a in result['artifacts'] if a['artifact_type']=='reviewed_dataset')
        closure=batch._typed_replay(worker,entry,job,f.run)
        self.assertTrue(any('/predecessor/events/' in name for name in closure))
        for version in ('v1','v2'):
            wrong=copy.deepcopy(job);wrong['source_pins']=[p for p in wrong['source_pins'] if not (p['path'].startswith('inputs/'+version+'-') and p['source_role']=='download')]
            with self.subTest(omitted=version):self.assertRaises(ValueError,batch._typed_replay,worker,entry,wrong,f.run)
        wrong=copy.deepcopy(job);wrong['source_pins'][0]['sha256']='0'*64;self.assertRaises(ValueError,batch._typed_replay,worker,entry,wrong,f.run)
        retained=worker/'output/legacy/review/predecessor/events/000001.json';raw=retained.read_bytes();retained.unlink();self.assertRaises((ValueError,OSError),batch._typed_replay,worker,entry,job,f.run);retained.write_bytes(raw)
        f.record(claim,result);f.collect();index=f.read('index.json')
        candidates=[r for r in index['records'] if r['entity_type']=='candidate'];self.assertEqual([r['original_id'] for r in candidates],['B'])
        self.assertEqual(len(index['observations']),2);self.assertEqual({r['extraction_view'] for r in index['observations']},{'base.extraction.unreviewed.json','extraction.provisional.json'})
        fields=[r['record'] for r in index['records'] if r['entity_type']=='reviewed_field'];corrected=next(r for r in fields if r['field']=='mean');self.assertEqual(corrected['correction']['accept_decision_id'],'corrected');self.assertFalse(corrected['human_confirmed'])
        lines=[r['record'] for r in index['records'] if r['entity_type']=='reviewed_lineage'];self.assertEqual(lines[0]['correction'],corrected['correction'])
        self.assertTrue(bc.collection.validate_collection(f.root/'collection')['validated'])
        moved=f.root/'moved-collection';shutil.move(f.root/'collection',moved)
        shutil.rmtree(f.inputs);shutil.rmtree(f.run);shutil.rmtree(self.root)
        # Prefix the top-level frozen validator and all Python -c children with
        # the same original-path/socket audit guard, even for -I interpreters.
        guard=offline_guard([self.root,f.inputs,f.run],[moved])
        wrapper=("import subprocess\n_real_run=subprocess.run\n_child_guard="+repr(guard)+"\n"
                 "def _guarded_run(args,*a,**kw):\n"
                 " if isinstance(args,(list,tuple)) and '-c' in args:\n"
                 "  args=list(args);i=args.index('-c')+1;args[i]=_child_guard+args[i]\n"
                 " return _real_run(args,*a,**kw)\n"
                 "subprocess.run=_guarded_run\n")
        code=guard+wrapper+"sys.path.insert(0,sys.argv[1]);import batch_collection as c;c.validate_collection(sys.argv[2])"
        child=subprocess.run([sys.executable,'-B','-I','-c',code,str(moved/'toolchain'),str(moved)],capture_output=True,text=True)
        self.assertEqual(child.returncode,0,child.stderr)



    def test_source_backed_new_group_claim_validates_but_cannot_correct_old_group(self):
        self.new_candidate,self.new_link=self.version('other-group','12','A',group='Treatment')
        self.spec['new_claim']['subject']['candidate_id']='A'
        self.assertTrue(fixtures.candidates.validate_candidates(self.new_candidate)['validated'])
        fixtures.candidates.compare_candidates(self.new_candidate,self.new_link)
        with self.assertRaisesRegex(ValueError,'identity/context'):self.init('different-group')

    def test_cli_explicit_correction_entry_and_dispatch(self):
        spec=self.root/'correction-spec.json';spec.write_text(json.dumps(self.spec))
        p=subprocess.run([sys.executable,'-B',str(fixtures.SCRIPTS/'review_decisions.py'),'init-correction',str(self.new_candidate),'--linkage',str(self.new_link),'--predecessor',str(self.old),'--correction',str(spec),'--out',str(self.root/'cli-correction')],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr);self.review=Path(json.loads(p.stdout)['review_path'])
        self.assertEqual(reviews.reduce_decisions(self.review)['review_version'],'1.1')


    def test_corrected_field_cannot_apply_to_a_second_fresh_accepted_mapping(self):
        tpath=self.new_link.parent/'old.json';target=json.loads(tpath.read_text());other=copy.deepcopy(target['observations'][0]);other['observation_id']='O2';target['observations'].append(other);tpath.write_text(json.dumps(target))
        link=json.loads(self.new_link.read_text());link['extraction']['sha256']=fixtures.digest(tpath);self.new_link.write_text(json.dumps(link))
        d=json.loads(self.new_candidate.read_text());m=copy.deepcopy(d['mappings'][0]);m.update(mapping_id='M2',observation_id='O2');d['mappings'].append(m)
        for m in d['mappings']:m['target_content_sha256']=fixtures.candidates.target_content_sha256(target)
        self.new_candidate.write_text(json.dumps(d));fixtures.candidates.compare_candidates(self.new_candidate,self.new_link)
        self.accepted();e=self.event('second-map',mapping=True);e['subject']['mapping_id']='M2';self.review=self.append(e,'second-map')
        p=reviewed.materialize_reviewed(self.review,self.root/'second-map-product');rows=self.fields(p)
        first=next(r for r in rows if r['field']=='mean' and r['mapping_id']=='M');second=next(r for r in rows if r['field']=='mean' and r['mapping_id']=='M2')
        self.assertEqual(first['status'],'applied');self.assertEqual(second['status'],'blocked');self.assertNotIn('correction',second)
        self.assertTrue(any('correction' in reason.lower() and 'mapping' in reason.lower() for reason in second['blocked_reasons']))
        extraction=json.loads((p.parent/'extraction.provisional.json').read_text());values={o['observation_id']:o['fields']['mean']['value'] for o in extraction['observations']}
        self.assertEqual(values,dict(O1=12,O2=10));self.assertEqual(json.loads((p.parent/'lineage.json').read_text())['correction'],first['correction'])


    def test_rehashed_accept_reference_and_derived_correction_tamper_rejected(self):
        self.review=self.init();self.propose();old,_=self.refs();self.review=self.append(self.event('corrected',supersedes_decision_id='proposal',supersedes_decision_ref=old),'corrected')
        data=json.loads(self.review.read_text());manifest_bytes=self.review.read_bytes();event_path=self.review.parent/data['events'][-1]['path'];event_bytes=event_path.read_bytes();event=json.loads(event_bytes)
        event['supersedes_decision_ref']['old_claim']['event_sha256']='0'*64;reviews._write(event_path,event)
        data['events'][-1]['sha256']=fixtures.digest(event_path);data['head_sha256']=reviews.event_head(event['parent_head_sha256'],data['events'][-1]['sha256']);reviews._write(self.review,data)
        with self.assertRaisesRegex(ValueError,'supersedes_decision_ref'):reviews.validate_review(self.review)
        self.review.write_bytes(manifest_bytes);event_path.write_bytes(event_bytes)
        self.review=self.append(self.event('new-map',mapping=True),'new-map');p=reviewed.materialize_reviewed(self.review,self.root/'ref-product')
        for i,name in enumerate(('fields.json','lineage.json')):
            f=p.parent/name;raw=f.read_bytes();d=json.loads(raw)
            correction=d['correction'] if name=='lineage.json' else next(r['correction'] for r in d['fields'] if 'correction' in r)
            correction['accept_decision_id']='forged-new-accept';reviews._write(f,d)
            manifest=json.loads(p.read_text());saved=p.read_bytes();manifest['files'][name]=fixtures.digest(f);reviews._write(p,manifest)
            with self.subTest(name=name):self.assertRaises(ValueError,reviewed.validate_reviewed,p)
            f.write_bytes(raw);p.write_bytes(saved)


    def test_independently_valid_different_paper_or_article_same_ids_rejected(self):
        for i,changes in enumerate((dict(paper_id='OTHER-SYNTHETIC-PAPER'),dict(article_text='Synthetic other article bytes'))):
            self.new_candidate,self.new_link=self.version('other-paper-'+str(i),'12','A',**changes);self.spec['new_claim']['subject']['candidate_id']='A'
            self.assertTrue(fixtures.candidates.validate_candidates(self.new_candidate)['validated']);fixtures.candidates.compare_candidates(self.new_candidate,self.new_link)
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(ValueError,'identity/context'):self.init('reject-other-paper-'+str(i))


    def test_ignored_ref_metadata_and_explicit_unique_quote_offset_are_noops(self):
        original=json.loads(self.old_candidate.read_text());spec=copy.deepcopy(self.spec);spec['new_claim']['subject']['candidate_id']='A'
        for i,kind in enumerate(('extra-ref-label','explicit-unique-offset')):
            data=copy.deepcopy(original)
            if kind=='extra-ref-label':data['candidates'][0]['evidence'][0]['ref']['label']='metadata-only-label'
            else:data['candidates'][0]['evidence'][0]['quote_start']=0
            path=self.old_candidate.parent/('metadata-'+str(i)+'.json');path.write_text(json.dumps(data))
            self.assertTrue(fixtures.candidates.validate_candidates(path)['validated']);fixtures.candidates.compare_candidates(path,self.old_link)
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(ValueError,'changed value/token/evidence/source'):
                    reviews.init_correction_review(path,self.old_link,self.old,spec,self.root/('metadata-correction-'+str(i)))
                self.assertFalse((self.root/('metadata-correction-'+str(i))).exists())

    def test_resolved_second_quote_occurrence_is_real_provenance_revision(self):
        original_cell=cell
        with patch(__name__+'.cell',side_effect=lambda text:original_cell(text+' '+text)):
            cp,lp=self.version('duplicate-physical-quote','10','A')
        data=json.loads(cp.read_text());data['candidates'][0]['evidence'][0]['quote_start']=0;cp.write_text(json.dumps(data))
        self.assertTrue(fixtures.candidates.validate_candidates(cp)['validated']);fixtures.candidates.compare_candidates(cp,lp)
        self.review=reviews.init_review(cp,lp,self.root/'duplicate-old-init')
        self.review=self.append(self.event('duplicate-old-field'),'duplicate-old-field')
        self.review=self.append(self.event('duplicate-old-map',mapping=True),'duplicate-old-map');self.old=self.review
        parent=reviews.validate_review(self.old);event=parent['events'][0]
        spec=dict(predecessor=dict(path='predecessor/review.json',sha256=fixtures.digest(self.old),head_sha256=parent['data']['head_sha256'],input_fingerprint=parent['data']['input_fingerprint']),old_claim=dict(decision_id=event['decision_id'],event_sha256=parent['data']['events'][0]['sha256'],subject=event['subject'],mapping_id='M'),new_claim=dict(subject=dict(candidate_id='A',field='mean',mapping_id=None),mapping_id='M'))
        data['candidates'][0]['evidence'][0]['quote_start']=len(data['candidates'][0]['raw_text'])+1
        new=cp.parent/'new-occurrence.json';new.write_text(json.dumps(data))
        self.assertTrue(fixtures.candidates.validate_candidates(new)['validated']);fixtures.candidates.compare_candidates(new,lp)
        self.assertEqual(fixtures.digest(new.parent/'readings/readings.json'),data['readings']['sha256'])
        result=reviews.init_correction_review(new,lp,self.old,spec,self.root/'quote-occurrence-correction')
        self.assertTrue(reviews.validate_review(result)['inputs_verified'])
        self.assertTrue(all(r['state']=='unreviewed' for r in reviews.reduce_decisions(result)['subjects']))

if __name__=='__main__':unittest.main()
