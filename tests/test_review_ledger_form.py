"""CSV is an editor of existing decisions, not an alternate acceptance engine."""
import csv
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import unittest

import test_supplement_candidates as fixtures
import review_decisions as ledger
import reviewed_dataset as datasets


class ReviewLedgerFormTests(unittest.TestCase):
    def setUp(self):
        fixtures.CandidateTests.setUp(self)
        self.data=fixtures.CandidateTests.fixture(self)
        self.link=fixtures.CandidateTests.linkage(self,self.data)
        self.ledger=ledger.init_review(self.path,self.link,self.root/'ledger')
        self.api=importlib.import_module('research_pipeline.review_workspace')

    def save(self,data): return fixtures.CandidateTests.save(self,data)

    def form(self):
        self.assertTrue(hasattr(self.api,'build_ledger_workspace'),'Existing ledger CSV adapter not implemented')
        self.workspace=self.api.build_ledger_workspace(self.ledger,self.root/'workspace')
        return self.workspace

    def answers(self, select=('mean',), action='accept', human=False):
        report=self.api.validate_workspace(self.workspace)
        with (self.workspace.parent/'answers.csv').open(newline='',encoding='utf-8-sig') as s:
            reader=csv.DictReader(s);columns=reader.fieldnames;rows=list(reader)
        for q,row in zip(report['questions'],rows):
            key=q['subject']['field'] or 'mapping'
            if key not in select: continue
            row.update(action=action,reason='Synthetic declared source check',
                       evidence_ids_json=json.dumps([e['evidence_id'] for e in q['evidence']]),
                       actor_kind='human' if human else 'ai',actor_id='synthetic-researcher' if human else 'synthetic-agent',
                       reference='' if human else 'synthetic-source-review')
            if human:
                record=self.root/('synthetic-'+key+'.json')
                record.write_text(json.dumps(dict(synthetic=True,actor_id=row['actor_id'],subject=q['subject'],action=action,reason=row['reason'])))
                row.update(record_path=str(record),record_sha256=hashlib.sha256(record.read_bytes()).hexdigest())
        path=self.root/'returned.csv';self.write(path,columns,rows)
        return path,columns,rows

    @staticmethod
    def write(path,columns,rows):
        with path.open('w',newline='',encoding='utf-8-sig') as s:
            writer=csv.DictWriter(s,fieldnames=columns);writer.writeheader();writer.writerows(rows)

    def test_field_and_mapping_remain_separate_and_existing_materializer_applies(self):
        self.form();answers,_,_=self.answers()
        result=self.api.import_answers(self.workspace,answers,self.root/'field-only')
        r=self.api.validate_result(result)
        review=result.parent/'ledger-final/review.json'
        states=ledger.reduce_decisions(review)['subjects']
        self.assertEqual(next(s for s in states if s['subject']['field']=='mean')['state'],'accepted')
        self.assertEqual(next(s for s in states if s['subject']['mapping_id']=='M')['state'],'unreviewed')
        self.assertFalse(any(s['human_confirmed'] for s in states))
        self.workspace=self.api.build_ledger_workspace(review,self.root/'round2')
        answers,_,_=self.answers(('mapping',))
        result2=self.api.import_answers(self.workspace,answers,self.root/'mapped')
        derived=datasets.materialize_reviewed(result2.parent/'ledger-final/review.json',self.root/'dataset')
        materialized=datasets.validate_reviewed(derived)
        self.assertFalse(materialized['data']['analysis_ready'])
        self.assertTrue((derived.parent/'extraction.provisional.json').is_file())
        self.assertEqual(json.loads((derived.parent/'extraction.provisional.json').read_text())['observations'][0]['fields']['mean']['value'],10)

    def test_synthetic_external_human_record_round_trips_and_survives_move(self):
        self.form();answers,_,_=self.answers(('mean','mapping'),human=True)
        result=self.api.import_answers(self.workspace,answers,self.root/'result')
        states=ledger.reduce_decisions(result.parent/'ledger-final/review.json')['subjects']
        self.assertTrue(next(s for s in states if s['subject']['field']=='mean')['human_confirmed'])
        self.assertTrue(self.api.validate_result(result)['decisions'][0]['human_confirmed'])
        self.assertFalse(self.api.validate_result(result)['human_reviewed'])
        moved=self.root/'moved';shutil.move(result.parent,moved)
        for p in self.root.glob('synthetic-*.json'): p.unlink()
        shutil.rmtree(self.workspace.parent)
        self.api.validate_result(moved/'result.json')

    def test_blank_form_adds_no_events_and_original_ledger_unchanged(self):
        before=self.ledger.read_bytes();self.form()
        result=self.api.import_answers(self.workspace,self.workspace.parent/'answers.csv',self.root/'result')
        data=json.loads((result.parent/'ledger-final/review.json').read_text())
        self.assertEqual(data['events'],[]);self.assertEqual(self.ledger.read_bytes(),before)

    def test_bad_later_event_evidence_and_wrong_head_leave_no_publication(self):
        self.form();answers,columns,rows=self.answers(('mean','mapping'))
        for row in rows:
            if row['action'] and json.loads(row['subject_json'])['mapping_id']:
                row['evidence_ids_json']='["not-from-this-subject"]'
        self.write(answers,columns,rows)
        self.assertRaises(ValueError,self.api.import_answers,self.workspace,answers,self.root/'bad')
        self.assertFalse((self.root/'bad').exists())
        manifest=json.loads(self.workspace.read_text());manifest['ledger_head']='0'*64;self.workspace.write_text(json.dumps(manifest))
        self.assertRaises(ValueError,self.api.validate_workspace,self.workspace)

    def test_repeated_subject_uses_current_supersedes_without_overwriting_history(self):
        self.form();answers,_,_=self.answers()
        result=self.api.import_answers(self.workspace,answers,self.root/'first')
        parent=result.parent/'ledger-final/review.json'
        self.workspace=self.api.build_ledger_workspace(parent,self.root/'second-workspace')
        answers,_,_=self.answers(action='defer')
        second=self.api.import_answers(self.workspace,answers,self.root/'second')
        states=ledger.reduce_decisions(second.parent/'ledger-final/review.json')['subjects']
        state=next(s for s in states if s['subject']['field']=='mean')
        self.assertEqual(state['state'],'deferred');self.assertTrue(state['supersedes_decision_id'])
        self.assertEqual(len(json.loads(parent.read_text())['events']),1)

    def test_later_ledger_gate_failure_rolls_back_all_earlier_staged_events(self):
        before=self.ledger.read_bytes();self.form()
        answers,columns,rows=self.answers(('mean','mapping'))
        for row in rows:
            if row['action'] and json.loads(row['subject_json'])['mapping_id']:
                row.update(action='propose_correction',proposal_json=json.dumps({'description':'No preceding accepted mapping exists'}))
        self.write(answers,columns,rows)
        self.assertRaises(ValueError,self.api.import_answers,self.workspace,answers,self.root/'bad')
        self.assertFalse((self.root/'bad').exists())
        self.assertEqual(self.ledger.read_bytes(),before)

    def test_v11_proposed_correction_accepts_with_pinned_cross_version_ref(self):
        from test_review_corrections import CorrectionTests
        fixture=CorrectionTests('test_numeric_revision_full_lifecycle_export_and_old_bytes')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.review=fixture.init();fixture.propose()
        self.root=fixture.root;self.ledger=fixture.review
        self.form();answers,_,_=self.answers(('mean','mapping'))
        result=self.api.import_answers(self.workspace,answers,self.root/'csv-corrected')
        product=datasets.materialize_reviewed(result.parent/'ledger-final/review.json',self.root/'csv-product')
        applied=next(r for r in fixture.fields(product) if r['status']=='applied')
        self.assertEqual(applied['applied_value'],12)
        self.assertTrue(applied['correction']['supersedes_decision_ref'])
        self.assertFalse(applied['human_confirmed'])
