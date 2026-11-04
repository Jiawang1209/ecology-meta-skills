"""Synthetic ledger checks; synthetic researcher records are not real human review."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_supplement_candidates as fixtures

SCRIPTS = fixtures.SCRIPTS
sys.path.insert(0, str(SCRIPTS))
try:
    import review_decisions as reviews
except ImportError:
    reviews = None


class ReviewDecisionTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(reviews, 'R1 review_decisions is not implemented')
        fixtures.CandidateTests.setUp(self)
        self.data = fixtures.CandidateTests.fixture(self)
        self.link = fixtures.CandidateTests.linkage(self, self.data)
        self.review = reviews.init_review(self.path, self.link, self.root/'review')

    def save(self, data):
        return fixtures.CandidateTests.save(self, data)

    def event(self, field='mean', action='accept', **changes):
        data = dict(decision_id='D1', parent_head_sha256=json.loads(self.review.read_text())['head_sha256'],
                    subject=dict(candidate_id='A', field=field, mapping_id=None), action=action,
                    actor=dict(actor_id='synthetic-agent', kind='ai'),
                    confirmation=dict(kind='agent_source_check', reference='synthetic-source-check'),
                    reason='Synthetic local source verification only', evidence_ids=['V','C'], supersedes_decision_id=None)
        data.update(changes)
        return data

    def record(self, event=None, name='next'):
        return reviews.record_decision(self.review, event or self.event(), self.root/name)

    def test_init_replays_pins_portable_snapshot_and_unreviewed_subjects(self):
        report=reviews.validate_review(self.review)
        self.assertTrue(report['structural_valid']); self.assertTrue(report['inputs_verified']); self.assertFalse(report['stale'])
        m=report['data']; self.assertFalse(m['analysis_ready']); self.assertEqual(m['events'], [])
        self.assertEqual(m['input_fingerprint'], reviews.canonical_sha256(m['inputs']))
        self.assertEqual(m['inputs']['candidate']['original_sha256'], fixtures.digest(self.path))
        self.assertEqual(m['inputs']['target_linkage']['original_sha256'], fixtures.digest(self.link))
        states=reviews.reduce_decisions(self.review)['subjects']
        self.assertTrue(all(s['state']=='unreviewed' for s in states)); self.assertTrue(any(s['subject']['mapping_id']=='M' for s in states))

    def test_actions_and_supersedes_preserve_parent_bytes(self):
        parent=self.review.read_bytes(); p=self.record(); first=json.loads(p.read_text()); old_event=(p.parent/first['events'][0]['path']).read_bytes()
        self.assertEqual(self.review.read_bytes(),parent)
        for i,action in enumerate(('reject','defer','propose_correction'), 2):
            self.review=p
            event=self.event(action=action, decision_id='D'+str(i), supersedes_decision_id='D'+str(i-1))
            if action=='propose_correction': event['proposal']=dict(description='Synthetic correction requires new candidate revision')
            p=self.record(event, 'next'+str(i))
        m=json.loads(p.read_text()); self.assertEqual((p.parent/m['events'][0]['path']).read_bytes(), old_event)
        self.assertTrue(any((p.parent/h['path']).read_bytes()==parent for h in m['history']))
        state=next(s for s in reviews.reduce_decisions(p)['subjects'] if s['subject']['field']=='mean')
        self.assertEqual(state['state'],'deferred'); self.assertEqual(state['decision_id'],'D4'); self.assertIn('proposal',state)

    def test_repeated_subject_requires_current_supersedes(self):
        self.review=self.record()
        for sup in (None,'missing','D2'):
            with self.subTest(sup=sup): self.assertRaises(ValueError,self.record,self.event(decision_id='D2',supersedes_decision_id=sup))

    def test_duplicate_id_wrong_head_input_and_cross_subject_supersedes_rejected(self):
        self.review=self.record()
        events=[self.event(),self.event(decision_id='D2',parent_head_sha256='0'*64,supersedes_decision_id='D1'),
                self.event(decision_id='D2',input_fingerprint='0'*64,supersedes_decision_id='D1'),
                self.event(field='se',decision_id='D2',supersedes_decision_id='D1')]
        for event in events:
            with self.subTest(event=event): self.assertRaises(ValueError,self.record,event)

    def test_reason_evidence_actor_subject_and_confirmation_required(self):
        events=[]
        for key,value in [('reason',''),('evidence_ids',[]),('evidence_ids',['missing']),('actor',dict(kind='ai',actor_id='')),
                          ('subject',dict(candidate_id='A',field='mean',mapping_id='M')),
                          ('subject',dict(candidate_id='missing',field='mean',mapping_id=None)),
                          ('subject',dict(candidate_id='A',field='invented',mapping_id=None)),
                          ('confirmation',dict(kind='agent_source_check',reference=''))]:
            event=self.event();event[key]=value;events.append(event)
        for event in events:
            with self.subTest(event=event): self.assertRaises(ValueError,self.record,event)

    def test_field_accept_does_not_accept_mapping_or_human(self):
        p=self.record();states=reviews.reduce_decisions(p)['subjects']
        field=next(s for s in states if s['subject']['field']=='mean'); mapping=next(s for s in states if s['subject']['mapping_id']=='M')
        self.assertEqual(field['state'],'accepted'); self.assertEqual(field['actor']['kind'],'ai')
        self.assertFalse(field['human_confirmed']); self.assertEqual(mapping['state'],'unreviewed')
        self.review=p
        p=self.record(self.event(field=None,subject=dict(candidate_id='A',field=None,mapping_id='M'),decision_id='D2'),'mapped')
        self.assertEqual(next(s for s in reviews.reduce_decisions(p)['subjects'] if s['subject']['mapping_id']=='M')['state'],'accepted')

    def test_unknown_plus_minus_accept_is_only_transcription(self):
        self.data=fixtures.CandidateTests.fixture(self,True);self.link=fixtures.CandidateTests.linkage(self,self.data,False)
        self.review=reviews.init_review(self.path,self.link,self.root/'unknown')
        p=self.record(self.event(field='plus_minus'))
        copied=json.loads((p.parent/'candidate/candidates.json').read_text())['candidates'][0]
        self.assertEqual(copied['dispersion_kind'],'unknown'); self.assertIsNone(copied['fields']['se']['value'])
        self.assertEqual(copied['fields']['plus_minus']['value'],'2'); self.assertFalse(json.loads(p.read_text())['analysis_ready'])

    def test_human_cannot_use_ai_claim_or_missing_record(self):
        self.assertRaises(ValueError,self.record,self.event(actor=dict(actor_id='researcher',kind='human')))
        self.assertRaises(ValueError,self.record,self.event(actor=dict(actor_id='researcher',kind='human'),confirmation=dict(kind='researcher_record',path='missing',sha256='0'*64)))

    def researcher_record(self, event):
        p=self.root/'synthetic-researcher-record.json'
        p.write_text(json.dumps(dict(synthetic=True,actor_id=event['actor']['actor_id'],subject=event['subject'],action=event['action'],reason=event['reason'])))
        event['confirmation']=dict(kind='researcher_record',path=str(p),sha256=fixtures.digest(p));return p

    def test_synthetic_human_attestation_matches_scope_and_survives_move(self):
        event=self.event(actor=dict(actor_id='synthetic-researcher',kind='human'))
        attestation=self.researcher_record(event); p=self.record(event);attestation.unlink()
        report=reviews.validate_review(p);self.assertTrue(report['inputs_verified'])
        state=next(s for s in reviews.reduce_decisions(p)['subjects'] if s['subject']['field']=='mean')
        self.assertTrue(state['human_confirmed']); self.assertEqual(state['identity_assurance'],'declaration_only_not_authenticated')
        record=json.loads((p.parent/json.loads((p.parent/report['data']['events'][0]['path']).read_text())['confirmation']['path']).read_text())
        self.assertTrue(record['synthetic'])

    def test_human_record_mismatch_and_tampering_rejected(self):
        for key,value in [('actor_id','other'),('action','reject'),('reason','other'),('subject',dict(candidate_id='A',field='se',mapping_id=None))]:
            event=self.event(actor=dict(actor_id='synthetic-researcher',kind='human'));p=self.researcher_record(event)
            record=json.loads(p.read_text());record[key]=value;p.write_text(json.dumps(record));event['confirmation']['sha256']=fixtures.digest(p)
            with self.subTest(key=key):self.assertRaises(ValueError,self.record,event)
        event=self.event(actor=dict(actor_id='synthetic-researcher',kind='human'));p=self.researcher_record(event);recorded=self.record(event)
        m=json.loads(recorded.read_text());ep=recorded.parent/m['events'][0]['path'];ev=json.loads(ep.read_text());(recorded.parent/ev['confirmation']['path']).write_text('{}')
        self.assertRaises(ValueError,reviews.validate_review,recorded)

    def test_event_hash_head_chain_and_history_tamper_rejected(self):
        for mode in ('event','head','chain','history'):
            p=self.record(name=mode);m=json.loads(p.read_text())
            if mode=='event':(p.parent/m['events'][0]['path']).write_text('{}')
            elif mode=='head':m['head_sha256']='0'*64;p.write_text(json.dumps(m))
            elif mode=='history':(p.parent/m['history'][0]['path']).write_text('{}')
            else:
                ep=p.parent/m['events'][0]['path'];ev=json.loads(ep.read_text());ev['parent_head_sha256']='0'*64;ep.write_text(json.dumps(ev));m['events'][0]['sha256']=fixtures.digest(ep);p.write_text(json.dumps(m))
            with self.subTest(mode=mode):self.assertRaises(ValueError,reviews.validate_review,p)

    def test_source_candidate_target_and_review_issue_changes_are_stale(self):
        for mode in ('candidate','source','target','issues','review'):
            p=self.record(name='stale-'+mode);m=json.loads(p.read_text())
            if mode=='candidate':changed=p.parent/'candidate/candidates.json';data=json.loads(changed.read_text());data['candidates'][0]['raw_text']='changed';changed.write_text(json.dumps(data))
            elif mode=='source':
                source=next(x for x in m['inputs']['files'] if '/sources/' in x['path']);(p.parent/source['path']).write_bytes(b'changed')
            else:
                changed=p.parent/'target/inputs/extraction.json';data=json.loads(changed.read_text())
                if mode=='issues':data['issues'].append(dict(issue_id='new',message='new review issue'))
                elif mode=='review':data['observations'][0]['review']['status']='source_checked'
                else:data['observations'][0]['fields']['mean']['value']=11
                changed.write_text(json.dumps(data))
            report=reviews.validate_review(p);self.assertTrue(report['structural_valid']);self.assertTrue(report['stale']);self.assertFalse(report['inputs_verified'])
            state=next(s for s in reviews.reduce_decisions(p)['subjects'] if s['subject']['field']=='mean')
            self.assertEqual(state['state'],'stale');self.assertEqual(state['previous_state'],'accepted')
            self.assertRaises(ValueError,reviews.record_decision,p,self.event(),self.root/('blocked-'+mode))

    def test_replay_backend_failure_is_stale_without_repin(self):
        before=self.review.read_bytes()
        with patch.object(reviews.candidates,'validate_candidates',side_effect=ValueError('Backend unavailable')):
            report=reviews.validate_review(self.review)
        self.assertTrue(report['stale']);self.assertIn('Backend unavailable',' '.join(report['stale_reasons']));self.assertEqual(self.review.read_bytes(),before)

    def test_self_contained_allowlist_moves_without_original_trees(self):
        extra=self.path.parent/'secret.txt';extra.write_text('not allowed')
        p=reviews.init_review(self.path,self.link,self.root/'portable');self.assertFalse((p.parent/'candidate/secret.txt').exists())
        before=self.path.read_bytes();self.assertEqual((p.parent/'candidate/candidates.json').read_bytes(),before)
        for name in ('candidates','registry','readings','inventory'):shutil.rmtree(self.root/name)
        for name in ('article.txt','old.json','linkage.json'):(self.root/name).unlink()
        manifest_bytes=p.read_bytes();moved=self.root/'moved';shutil.move(p.parent,moved)
        self.assertTrue(reviews.validate_review(moved/'review.json')['inputs_verified'])
        self.assertEqual((moved/'review.json').read_bytes(),manifest_bytes)

    def test_existing_output_symlinks_and_extra_files_are_refused_or_ignored(self):
        self.assertRaises(ValueError,reviews.init_review,self.path,self.link,self.review.parent)
        out=self.root/'out';out.symlink_to(self.root/'nonexistent');self.assertRaises(ValueError,self.record,self.event(),'out')
        ep=self.review.parent/'extra';ep.write_text('not copied');p=self.record();self.assertFalse((p.parent/'extra').exists())
        saved=self.path.read_bytes();self.path.unlink();self.path.symlink_to(self.review.parent/'candidate/candidates.json')
        self.assertRaises(ValueError,reviews.init_review,self.path,self.link,self.root/'symlink')
        self.assertEqual((self.review.parent/'candidate/candidates.json').read_bytes(),saved)

    def test_decimal_tokens_unchanged_without_any_computation(self):
        original=self.path.read_bytes();p=self.record();self.assertEqual((p.parent/'candidate/candidates.json').read_bytes(),original)
        self.assertEqual(json.loads((p.parent/'candidate/candidates.json').read_text())['candidates'][0]['fields']['mean']['value'],'10')

    def test_history_prefix_is_required_and_must_match_parent_chain(self):
        for mode in ('missing','unrelated'):
            p=self.record(name='history-'+mode);m=json.loads(p.read_text())
            if mode=='missing':m['history']=[]
            else:
                hp=p.parent/m['history'][0]['path'];old=json.loads(hp.read_text());old['head_sha256']='0'*64;hp.write_text(json.dumps(old));m['history'][0]['sha256']=fixtures.digest(hp)
            p.write_text(json.dumps(m))
            with self.subTest(mode=mode):self.assertRaises(ValueError,reviews.validate_review,p)

    def test_nested_symlink_output_parent_and_target_source_symlink_rejected(self):
        alias=self.root/'alias';alias.symlink_to(self.root,target_is_directory=True)
        self.assertRaises(ValueError,reviews.record_decision,self.review,self.event(),alias/'nested/out')
        source=self.root/'article.txt';saved=source.read_bytes();replacement=self.root/'replacement.txt';replacement.write_bytes(saved);source.unlink();source.symlink_to(replacement)
        self.assertRaises(ValueError,reviews.init_review,self.path,self.link,self.root/'linked-source')

    def test_event_and_history_paths_cannot_collide_with_future_append(self):
        for kind in ('events','history'):
            p=self.record(name='renamed-'+kind);m=json.loads(p.read_text());old=p.parent/m[kind][0]['path'];name=kind+'/000002.json';old.rename(p.parent/name);m[kind][0]['path']=name;p.write_text(json.dumps(m))
            with self.subTest(kind=kind):self.assertRaises(ValueError,reviews.validate_review,p)

    def test_snapshot_helper_does_not_overwrite_existing_staging_files(self):
        staging=self.root/'stage';staging.mkdir();(staging/'keep').write_text('keep')
        self.assertRaises(ValueError,reviews.copy_review_snapshot,self.review,staging)
        self.assertEqual((staging/'keep').read_text(),'keep')

    def test_correction_requires_prior_decision_and_never_writes_value(self):
        self.assertRaises(ValueError,self.record,self.event(action='propose_correction',proposal=dict(description='new candidate revision required')))
        p=self.record();self.review=p;before=(p.parent/'candidate/candidates.json').read_bytes()
        p=self.record(self.event(action='propose_correction',decision_id='D2',supersedes_decision_id='D1',proposal=dict(description='Review different value in a new candidate revision',proposed_token='999')),'correction')
        self.assertEqual((p.parent/'candidate/candidates.json').read_bytes(),before)
        self.assertEqual(next(s for s in reviews.reduce_decisions(p)['subjects'] if s['subject']['field']=='mean')['state'],'deferred')

    def test_metadata_defaults_and_invalid_timestamps_are_not_silently_repaired(self):
        event=self.event();event.pop('decision_id');p=self.record(event)
        ev=reviews.validate_review(p)['events'][0]
        self.assertTrue(ev['decision_id']);self.assertRegex(ev['timestamp'],r'Z$')
        for stamp in ('yesterday','2026-99-04T00:00:00Z','2026-11-04T00:00:00+08:00'):
            with self.subTest(stamp=stamp):self.assertRaises(ValueError,self.record,self.event(timestamp=stamp))

    def test_cli_init_record_validate_and_status(self):
        script=SCRIPTS/'review_decisions.py'
        def cli(*args):
            result=subprocess.run([sys.executable,str(script),*map(str,args)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr);return json.loads(result.stdout)
        cli('init',self.path,'--linkage',self.link,'--out',self.root/'cli')
        self.review=self.root/'cli/review.json';event=self.root/'event.json';event.write_text(json.dumps(self.event()))
        cli('record',self.review,'--event',event,'--out',self.root/'cli-next')
        self.assertTrue(cli('validate',self.root/'cli-next/review.json')['inputs_verified'])
        self.assertTrue(cli('status',self.root/'cli-next/review.json')['subjects'])


if __name__=='__main__': unittest.main()
