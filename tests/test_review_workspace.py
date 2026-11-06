"""Real CSV round trips; reviewer declarations are not identity authentication."""
import copy
import csv
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from test_extraction import reported, missing
from test_v11 import v11_dataset


class ReviewWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root/'extraction.json'
        self.data = v11_dataset()
        self.path.write_text(json.dumps(self.data))

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.review_workspace'),
                             'Review workspace is not implemented')
        return importlib.import_module('research_pipeline.review_workspace')

    def build(self):
        return self.api().build_workspace(self.path,self.root/'workspace')

    def edit(self, workspace, action='defer', index=0, **changes):
        template = Path(workspace).parent/'answers.csv'
        with template.open(newline='',encoding='utf-8-sig') as s:
            reader=csv.DictReader(s);columns=reader.fieldnames;rows=list(reader)
        if action:
            rows[index].update(action=action,reason='Synthetic source check; scientific unknown remains',
                               actor_kind='ai',actor_id='synthetic-agent',reference='synthetic-source-check')
        rows[index].update(changes)
        out=self.root/'returned.csv'
        self.save_rows(out,columns,rows)
        return out,columns,rows

    @staticmethod
    def save_rows(path,columns,rows):
        with path.open('w',newline='',encoding='utf-8-sig') as s:
            writer=csv.DictWriter(s,fieldnames=columns);writer.writeheader();writer.writerows(rows)

    def test_build_and_blank_import_remain_pending_without_source_changes(self):
        before=self.path.read_bytes();workspace=self.build()
        r=self.api().validate_workspace(workspace)
        self.assertEqual(r['kind'],'direct')
        self.assertTrue(r['questions'])
        result=self.api().import_answers(workspace,Path(workspace).parent/'answers.csv',self.root/'result')
        receipt=self.api().validate_result(result)
        self.assertEqual(receipt['decisions'],[])
        self.assertFalse(receipt['analysis_ready']);self.assertFalse(receipt['human_reviewed'])
        self.assertEqual(self.path.read_bytes(),before)

    def test_partial_ai_defer_and_proposal_are_versioned_not_numeric_edits(self):
        workspace=self.build();p,columns,rows=self.edit(workspace)
        result=self.api().import_answers(workspace,p,self.root/'result')
        receipt=self.api().validate_result(result)
        self.assertEqual(len(receipt['decisions']),1)
        self.assertEqual(receipt['decisions'][0]['action'],'defer')
        self.assertFalse(receipt['decisions'][0]['human_confirmed'])
        self.assertFalse(receipt['analysis_ready'])
        original=json.loads((Path(workspace).parent/'input/extraction.json').read_text())
        self.assertEqual(original['observations'][0]['fields']['mean']['value'],210)
        rows[0].update(action='propose_correction',proposal_json=json.dumps({'description':'Synthetic unsupported alternate value','proposed_value':999}))
        self.save_rows(p,columns,rows)
        other=self.api().import_answers(workspace,p,self.root/'proposal')
        self.assertEqual(self.api().validate_result(other)['decisions'][0]['proposal']['proposed_value'],999)
        self.assertEqual(json.loads(self.path.read_text())['observations'][0]['fields']['mean']['value'],210)

    def test_reordered_complete_rows_are_allowed_but_missing_extra_duplicate_reject(self):
        workspace=self.build();p,columns,rows=self.edit(workspace)
        self.save_rows(p,columns,list(reversed(rows)))
        self.api().import_answers(workspace,p,self.root/'reordered')
        for name,bad in [('missing',rows[1:]),('duplicate',rows+[rows[0]]),
                         ('extra',rows+[dict(rows[0],question_id='unknown')])]:
            self.save_rows(p,columns,bad)
            with self.subTest(name=name),self.assertRaises(ValueError):
                self.api().import_answers(workspace,p,self.root/name)
            self.assertFalse((self.root/name).exists())

    def test_tampered_original_cells_and_stale_workspace_reject(self):
        workspace=self.build();p,columns,rows=self.edit(workspace,original_json='999')
        self.assertRaises(ValueError,self.api().import_answers,workspace,p,self.root/'bad')
        source=next((Path(workspace).parent/'sources').iterdir());source.write_bytes(b'changed')
        self.assertRaises(ValueError,self.api().validate_workspace,workspace)

    def test_missing_reason_actor_reference_and_unsupported_action_reject_atomically(self):
        workspace=self.build()
        for key,value in [('reason',''),('actor_kind',''),('actor_id',''),('reference',''),('action','accept')]:
            p,columns,rows=self.edit(workspace,**{key:value})
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.api().import_answers(workspace,p,self.root/'bad')
            self.assertFalse((self.root/'bad').exists())

    def test_human_requires_external_scoped_record_not_ai_permission(self):
        workspace=self.build();p,columns,rows=self.edit(workspace,actor_kind='human',actor_id='synthetic-researcher',reference='')
        self.assertRaises(ValueError,self.api().import_answers,workspace,p,self.root/'bad')
        record=self.root/'synthetic-record.json'
        record.write_text(json.dumps(dict(synthetic=True,actor_id=rows[0]['actor_id'],workspace_fingerprint=rows[0]['workspace_fingerprint'],
                                         question_id=rows[0]['question_id'],action=rows[0]['action'],reason=rows[0]['reason'],
                                         evidence_ids=[],proposal=None)))
        rows[0].update(record_path=str(record),record_sha256=hashlib.sha256(record.read_bytes()).hexdigest())
        self.save_rows(p,columns,rows)
        result=self.api().import_answers(workspace,p,self.root/'result')
        receipt=self.api().validate_result(result)
        self.assertEqual(receipt['decisions'][0]['actor']['kind'],'human')
        self.assertFalse(receipt['human_reviewed'])
        self.assertFalse(receipt['decisions'][0]['human_confirmed'])

    def test_confirm_transcription_requires_reported_value_and_own_evidence(self):
        workspace=self.build();r=self.api().validate_workspace(workspace)
        idx=next(i for i,row in enumerate(r['questions']) if row['field']=='mean' and row['code']=='transcription')
        p,columns,rows=self.edit(workspace,'confirm_transcription',idx,evidence_ids_json='["invented"]')
        self.assertRaises(ValueError,self.api().import_answers,workspace,p,self.root/'bad')
        row=r['questions'][idx];rows[idx]['evidence_ids_json']=json.dumps([row['evidence'][0]['evidence_id']])
        self.save_rows(p,columns,rows)
        result=self.api().import_answers(workspace,p,self.root/'result')
        self.assertFalse(self.api().validate_result(result)['human_reviewed'])

    def test_moved_result_survives_original_workspace_and_external_record_removal(self):
        workspace=self.build();p,_,_=self.edit(workspace)
        result=self.api().import_answers(workspace,p,self.root/'result')
        moved=self.root/'moved';shutil.move(Path(result).parent,moved)
        shutil.rmtree(Path(workspace).parent);self.path.unlink();p.unlink()
        self.assertEqual(len(self.api().validate_result(moved/'result.json')['decisions']),1)

    def test_formula_display_cells_are_escaped_and_round_trip_without_coercion(self):
        self.data['observations'][0]['fields']['group']=reported('=HYPERLINK("example")')
        self.path.write_text(json.dumps(self.data));workspace=self.build()
        p,columns,rows=self.edit(workspace)
        self.api().import_answers(workspace,p,self.root/'result')
        self.assertEqual(json.loads(self.path.read_text())['observations'][0]['fields']['group']['value'],'=HYPERLINK("example")')

    def test_overwrite_symlink_and_tampered_derived_report_rejected(self):
        workspace=self.build()
        self.assertRaises(ValueError,self.api().build_workspace,self.path,Path(workspace).parent)
        (self.root/'linked').symlink_to(self.root/'elsewhere')
        self.assertRaises(ValueError,self.api().build_workspace,self.path,self.root/'linked/child')
        report=Path(workspace).parent/'checks.json';report.write_text('{}')
        self.assertRaises(ValueError,self.api().validate_workspace,workspace)

    def test_nested_output_and_later_bad_row_leave_no_published_result(self):
        workspace=self.build();p,columns,rows=self.edit(workspace)
        self.assertRaises(ValueError,self.api().import_answers,workspace,p,Path(workspace).parent/'nested')
        rows[-1].update(action='defer',actor_kind='ai',actor_id='synthetic-agent',reference='checked',reason='')
        self.save_rows(p,columns,rows)
        self.assertRaises(ValueError,self.api().import_answers,workspace,p,self.root/'bad')
        self.assertFalse((self.root/'bad').exists())

    def test_readable_review_index_maps_evidence_to_local_sources(self):
        workspace=self.build();review=(Path(workspace).parent/'review.md').read_text()
        self.assertIn('sources/',review)
        self.assertIn('Analysis readiness: false',review)
        self.assertIn('questions.json',review)

    def test_actual_figure_assets_are_copied_and_replay_after_move(self):
        from test_review_summary import ReviewSummaryTests
        fixture=ReviewSummaryTests('test_figures_remain_unlinked_estimates_and_do_not_replace_reported_values')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        figure,_=fixture.figure()
        manifest=self.api().build_workspace(fixture.path,self.root/'with-figure',figures=[figure])
        result=self.api().import_answers(manifest,manifest.parent/'answers.csv',self.root/'figure-reply')
        moved=self.root/'figure-moved';shutil.move(result.parent,moved)
        shutil.rmtree(fixture.root)
        self.api().validate_result(moved/'result.json')
        report=json.loads((moved/'workspace/checks.json').read_text())
        self.assertEqual(report['figures'][0]['results'][0]['mean_estimate'],50)
        self.assertEqual(report['figures'][0]['linkage_status'],'not_assessed')
