"""Independent declarations, real V1/geometry replay and immutable AI selection views."""
import copy
import importlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_extraction import FIXTURE, missing, reported
from test_v11 import count, v11_dataset
from research_pipeline import review_support as io
from research_pipeline import figure_geometry_io as geometry
from test_figure_pick_review import _figure


TARGET = dict(observation_id='O1', study_id='E1', group_id='control',
              timepoint_id='final', target_outcome='Microbial biomass carbon')


class DualAgentReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root/'source.txt'
        shutil.copyfile(FIXTURE, self.source)
        self.data = v11_dataset()
        self.data['sources'][0]['path'] = str(self.source)
        self.data['protocol']['coverage'] = [TARGET]
        self.plan = dict(schema_version='dual-agent-plan@1', question='MBC?',
                         sources=[dict(source_id='S1', path=str(self.source))],
                         coverage=[TARGET], figure_panels=[], pixel_tolerance=2)

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.dual_agent_review'),
                             'Dual agent source-bound review is not implemented')
        return importlib.import_module('research_pipeline.dual_agent_review')

    def write(self, name, data):
        path = self.root/name
        io.write_json(path, data)
        return path

    def session(self, name='session'):
        return self.api().freeze(self.write(name+'-plan.json', self.plan), self.root/name)

    def seal(self, session, role='extractor', data=None, name=None, actor=None, figures=None):
        name = name or role
        extraction = self.write(name+'-v1.json', self.data if data is None else data)
        submission = dict(role=role, actor=actor or role+'-agent', source_only=True,
                          extraction_path=str(extraction), figures=figures or {})
        original = self.write(name+'-submission.json', submission)
        return self.api().seal(session, original, self.root/name)

    def comparison(self, a=None, b=None):
        session = self.session()
        left = self.seal(session, data=a)
        right = self.seal(session, role='reviewer', data=b)
        return self.api().compare(left, right, self.root/'comparison')

    def repin(self, manifest):
        receipt = io.load(manifest)
        receipt['files'] = [io.pin(manifest.parent, p['path']) for p in sorted(receipt['files'],key=lambda p:p['path'])]
        identity=receipt['schema_version'].split('@')[0].replace('dual-agent-','')+'_id'
        receipt.pop(identity)
        receipt[identity]=io.fingerprint(receipt)
        io.write_json(manifest, receipt)

    def decisions(self, comparison, rows):
        return self.write('decisions.json', dict(comparison_id=self.api().validate(comparison)['comparison_id'],
                                                actor='controller', decisions=rows))

    def test_freeze_and_seal_preserve_exact_original_and_portable_sources(self):
        session = self.session()
        original = self.write('extractor-v1.json', self.data).read_bytes()
        sealed = self.seal(session)
        report = self.api().validate(sealed)
        self.assertEqual((sealed.parent/'extraction.original.json').read_bytes(), original)
        snapshot, _, _ = io.extraction_input(sealed.parent/'extraction.json')
        self.assertTrue(snapshot.is_file())
        self.assertFalse(report['human_reviewed']); self.assertFalse(report['analysis_ready'])
        self.assertEqual(self.source.read_bytes(), FIXTURE.read_bytes())
        self.assertRaises(ValueError, self.api().freeze, self.root/'session-plan.json', session.parent)

    def test_empty_duplicate_and_unsafe_plan_scope_reject_atomically(self):
        for change in (dict(coverage=[]), dict(coverage=[TARGET, TARGET]),
                       dict(sources=[dict(source_id='S1', path=str(self.source))]*2),
                       dict(pixel_tolerance=True)):
            self.plan.update(change)
            with self.assertRaises(ValueError):
                self.session()
            self.assertFalse((self.root/'session').exists())
            self.setUp_plan()
        self.source.unlink(); self.source.symlink_to(FIXTURE)
        self.assertRaises(ValueError, self.session)

    def setUp_plan(self):
        self.plan.update(coverage=[TARGET], figure_panels=[], pixel_tolerance=2,
                         sources=[dict(source_id='S1', path=str(self.source))])

    def test_distinct_actor_session_and_true_source_only_are_required(self):
        session = self.session()
        a = self.seal(session)
        b = self.seal(session, role='reviewer', actor='extractor-agent')
        self.assertRaises(ValueError, self.api().compare, a, b, self.root/'bad')
        self.plan['question'] = 'Another question'
        other = self.session('other-session')
        c = self.seal(other, role='reviewer', name='other-reader')
        self.assertRaises(ValueError, self.api().compare, a, c, self.root/'bad')
        sub = self.write('false.json', dict(role='reviewer',actor='new',source_only=False,
                                           extraction_path=None,figures={}))
        self.assertRaises(ValueError, self.api().seal, session, sub, self.root/'bad')

    def test_source_and_coverage_identity_mismatch_reject(self):
        session = self.session()
        for mutation in ('source', 'coverage'):
            data = copy.deepcopy(self.data)
            if mutation == 'source':
                other = self.root/'other.txt'; other.write_text('different')
                data['sources'][0].update(path=str(other),sha256=io.ex.digest(other))
            else:
                data['protocol']['coverage'][0] = dict(TARGET,group_id='different')
            self.assertRaises(ValueError, self.seal, session, data=data)
        self.assertFalse((self.root/'extractor').exists())

    def test_unknown_fields_are_visible_and_quotes_do_not_create_disagreement(self):
        b = copy.deepcopy(self.data)
        b['observations'][0]['fields']['mean']['evidence'][0]['quote'] = 'Same value different quote wording.'
        comparison = self.comparison(b=b)
        report = self.api().validate(comparison)
        row, = report['records']
        self.assertEqual(row['status'], 'agreed_unknown')
        self.assertEqual(row['fields']['mean']['status'], 'agreed')
        self.assertEqual(row['fields']['analysed_n']['status'], 'agreed_unknown')
        self.assertIn('evidence',row['extractor']['observation']['fields']['mean'])
        self.assertEqual(report['counts']['agreed_unknown'], 1)

    def test_missing_both_one_side_and_extra_observations_remain_visible(self):
        self.plan['coverage'] += [dict(TARGET,observation_id='O2',group_id='g2'),
                                 dict(TARGET,observation_id='O3',group_id='g3')]
        a = copy.deepcopy(self.data); b = copy.deepcopy(self.data)
        a['protocol']['coverage'] = copy.deepcopy(self.plan['coverage'])
        b['protocol']['coverage'] = copy.deepcopy(self.plan['coverage'])
        one = copy.deepcopy(a['observations'][0]); one.update(observation_id='O2',group_id='g2')
        extra = copy.deepcopy(one); extra.update(observation_id='EXTRA',group_id='found')
        a['observations'] += [one, extra]
        report = self.api().validate(self.comparison(a,b))
        rows = {r['target']['observation_id']:r for r in report['records']}
        self.assertEqual(rows['O2']['status'],'one_sided')
        self.assertEqual(rows['O3']['status'],'both_missing')
        self.assertFalse(rows['EXTRA']['expected'])
        self.assertEqual(rows['EXTRA']['status'],'one_sided')

    def test_direct_value_identity_and_count_context_are_separate_conflicts(self):
        b = copy.deepcopy(self.data)
        f = b['observations'][0]['fields']
        f['mean']['value'] = 211
        f['design_n']['count_unit'] = 'soil sample'
        report = self.api().validate(self.comparison(b=b))
        row, = report['records']
        self.assertEqual(row['fields']['mean']['status'],'reading_conflict')
        self.assertEqual(row['fields']['design_n']['status'],'metadata_conflict')
        self.assertEqual(row['status'],'metadata_conflict')

    def test_integer_precision_and_incomplete_fields_never_agree_accidentally(self):
        a = copy.deepcopy(self.data); b = copy.deepcopy(self.data)
        a['observations'][0]['fields']['mean']['value'] = 9007199254740992
        b['observations'][0]['fields']['mean']['value'] = 9007199254740993
        b['observations'][0]['fields']['reader_added'] = missing()
        row, = self.api().validate(self.comparison(a,b))['records']
        self.assertEqual(row['fields']['mean']['status'],'reading_conflict')
        self.assertEqual(row['fields']['reader_added']['status'],'one_sided')

    def test_evidence_required_whole_record_resolution_and_default_pending(self):
        b = copy.deepcopy(self.data); b['observations'][0]['fields']['mean']['value'] = 211
        comparison = self.comparison(b=b)
        row, = self.api().validate(comparison)['records']
        decision = dict(record_id=row['record_id'],choice='reviewer',reason='Source checked',evidence=[])
        path = self.decisions(comparison,[decision])
        self.assertRaises(ValueError,self.api().resolve,comparison,path,self.root/'bad')
        decision['evidence'] = [dict(source_id='S1',locator='Table 1',quote='211')]
        result = self.api().resolve(comparison,self.decisions(comparison,[decision]),self.root/'result')
        chosen, = self.api().validate(result)['selections']
        self.assertEqual(chosen['selected']['observation']['fields']['mean']['value'],211)
        self.assertEqual(chosen['status'],'ai_selected')
        self.assertFalse(self.api().validate(result)['human_reviewed'])
        pending = self.api().resolve(comparison,self.decisions(comparison,[]),self.root/'pending')
        self.assertIsNone(self.api().validate(pending)['selections'][0]['selected'])

    def test_duplicate_stale_extra_or_missing_side_decisions_reject(self):
        b = copy.deepcopy(self.data); b['observations'] = []
        comparison = self.comparison(b=b)
        row, = self.api().validate(comparison)['records']
        d = dict(record_id=row['record_id'],choice='extractor',reason='Source checked',
                 evidence=[dict(source_id='S1',locator='Table',quote='210')])
        for decisions in ([d,d],[dict(d,record_id='stale')],[dict(d,choice='reviewer')]):
            self.assertRaises(ValueError,self.api().resolve,comparison,
                              self.decisions(comparison,decisions),self.root/'bad')
        path = self.decisions(comparison,[d]); data=io.load(path);data['comparison_id']='stale';io.write_json(path,data)
        self.assertRaises(ValueError,self.api().resolve,comparison,path,self.root/'bad')

    def test_exact_closure_replay_rejects_repinned_derived_tampering(self):
        comparison = self.comparison()
        records = io.load(comparison.parent/'records.json')
        records[0]['status'] = 'agreed'
        io.write_json(comparison.parent/'records.json', records); self.repin(comparison)
        self.assertRaises(ValueError,self.api().validate,comparison)

    def test_repinned_unexpected_file_and_symlink_v1_source_reject(self):
        session=self.session()
        (session.parent/'extra.txt').write_text('not a schema member')
        receipt=io.load(session)
        receipt['files'].append(io.pin(session.parent,'extra.txt'))
        io.write_json(session,receipt)
        self.repin(session)
        self.assertRaises(ValueError,self.api().validate,session)
        (session.parent/'extra.txt').unlink()
        receipt['files']=receipt['files'][:-1]
        io.write_json(session,receipt)
        self.repin(session)
        linked=self.root/'linked-source.txt';linked.symlink_to(self.source)
        self.data['sources'][0]['path']=str(linked)
        self.assertRaises(ValueError,self.seal,session)

    def test_selected_projection_cannot_be_repinned_into_a_new_value(self):
        comparison=self.comparison()
        result=self.api().resolve(comparison,self.decisions(comparison,[]),self.root/'result')
        rows=io.load(result.parent/'selections.json')
        rows[0]['status']='ai_consistent'
        rows[0]['selected']=dict(arbitrary_value=999)
        io.write_json(result.parent/'selections.json',rows)
        self.repin(result)
        self.assertRaises(ValueError,self.api().validate,result)

    def test_moved_selection_replays_after_all_original_inputs_removed(self):
        comparison = self.comparison()
        result = self.api().resolve(comparison,self.decisions(comparison,[]),self.root/'result')
        moved = self.root/'moved'; shutil.move(result.parent,moved)
        for item in list(self.root.iterdir()):
            if item != moved:
                shutil.rmtree(item) if item.is_dir() else item.unlink()
        self.assertFalse(self.api().validate(moved/'manifest.json')['analysis_ready'])
        extra = moved/'extra'; extra.write_text('unregistered')
        self.assertRaises(ValueError,self.api().validate,moved/'manifest.json')

    def figure_pair(self, mutate=None, crop=None, missing_panel=False, both=None, expected_groups=None):
        left = _figure(self.root/'figure-left')
        if both:
            shared=io.load(left.parent/'geometry.json')
            both(shared)
            for key in ('source','page_image','panel_image'):
                shared[key]['path']=str(left.parent/shared[key]['path'])
            recipe=self.write('shared-recipe/geometry.json',shared)
            left=geometry.convert(recipe,self.root/'shared-figure')
        config = io.load(left.parent/'geometry.json')
        if crop:
            from PIL import Image
            with Image.open(left.parent/'page.png') as image:
                cropped=image.crop(tuple(crop))
                cropped.save(self.root/'cropped.png')
            config['panel_image'].update(path=str(self.root/'cropped.png'),sha256=io.ex.digest(self.root/'cropped.png'),
                                         width=cropped.width,height=cropped.height,crop=crop)
            for tick in config['value_axis']['anchors']+config['value_axis']['check_ticks']:
                tick['pixel']=[tick['pixel'][0]-crop[0],tick['pixel'][1]-crop[1]]
            for point in config['points']:
                for name in ('centre','lower','upper'):
                    if point[name]['pixel'] is not None:
                        point[name]['pixel']=[point[name]['pixel'][0]-crop[0],point[name]['pixel'][1]-crop[1]]
        source = left.parent/config['source']['path']
        self.plan['sources'] = [dict(source_id='S1',path=str(source))]
        self.plan['coverage'] = []
        self.plan['figure_panels'] = [dict(panel_id='P',source_id='S1',group_ids=expected_groups or ['001','related','missing'])]
        if mutate:
            mutate(config)
        recipe=self.write('recipe/right-recipe.json',config)
        for key in ('source','page_image','panel_image'):
            config[key]['path'] = str(left.parent/config[key]['path'])
        io.write_json(recipe,config)
        right=geometry.convert(recipe,self.root/'figure-right')
        session=self.session()
        def make(role,figure):
            sub=self.write(role+'-submission.json',dict(role=role,actor=role,source_only=True,
                                                       extraction_path=None,figures={} if missing_panel and role=='reviewer' else {'P':str(figure)}))
            return self.api().seal(session,sub,self.root/role)
        return self.api().compare(make('extractor',left),make('reviewer',right),self.root/'comparison')

    def test_figure_marks_unknown_semantics_and_missing_groups_are_retained(self):
        comparison=self.figure_pair(lambda c:c['points'][0]['centre'].update(pixel=[51,42]))
        report=self.api().validate(comparison)
        rows={r['target']['group_id']:r for r in report['records']}
        self.assertEqual(rows['001']['marks']['centre']['delta_page_pixels'],[1,0])
        self.assertEqual(rows['001']['status'],'agreed_unknown')
        self.assertEqual(rows['missing']['status'],'both_missing')
        self.assertFalse(rows['related']['extractor']['point']['scope']=='target')

    def test_figure_large_delta_and_axis_metadata_conflict(self):
        comparison=self.figure_pair(lambda c:c['points'][0]['centre'].update(pixel=[53,42]))
        rows=self.api().validate(comparison)['records']
        self.assertEqual(next(r for r in rows if r['target']['group_id']=='001')['status'],'reading_conflict')

    def test_different_crops_compare_actual_page_pixels(self):
        comparison=self.figure_pair(crop=[2,3,98,98])
        rows=self.api().validate(comparison)['records']
        row=next(r for r in rows if r['target']['group_id']=='001')
        self.assertTrue(row['frame_comparable'])
        self.assertEqual(row['marks']['centre']['delta_page_pixels'],[0,0])
        self.assertEqual(row['metadata_conflicts'],[])

    def test_bad_page_frame_never_uses_pixel_agreement(self):
        def bad_frame(config):
            from PIL import Image
            page=self.root/'different-page.png';panel=self.root/'different-panel.png'
            with Image.open(self.root/'figure-left/original/page.png') as image:
                image.putpixel((0,0),(0,0,0));image.save(page);image.save(panel)
            for key,path in (('source',page),('page_image',page),('panel_image',panel)):
                config[key].update(path=str(path),sha256=io.ex.digest(path))
        # Source binding blocks changed image pages before comparison.
        self.assertRaises(ValueError,self.figure_pair,bad_frame)

    def test_axis_and_semantic_metadata_conflicts_are_separate_from_marks(self):
        def modify(config):
            for tick in config['value_axis']['anchors']+config['value_axis']['check_ticks']:
                tick['value']*=2
            config['target']['unit']='different unit'
            config['points'][0]['group_label']='different group'
        comparison=self.figure_pair(modify)
        row=next(r for r in self.api().validate(comparison)['records'] if r['target']['group_id']=='001')
        self.assertEqual(row['marks']['centre']['delta_page_pixels'],[0,0])
        self.assertEqual(row['status'],'metadata_conflict')
        self.assertIn('semantic_metadata',row['metadata_conflicts'])
        self.assertIn('axis_calibration',row['metadata_conflicts'])

    def test_missing_entire_panel_is_not_dropped(self):
        comparison=self.figure_pair(missing_panel=True)
        rows=self.api().validate(comparison)['records']
        statuses={r['target']['group_id']:r['status'] for r in rows}
        self.assertEqual(statuses,{'001':'one_sided','related':'one_sided','missing':'both_missing'})

    def test_matching_wrong_outcome_cannot_satisfy_frozen_target(self):
        fields=self.data['observations'][0]['fields']
        fields.update(sd=reported(10),analysed_n=count(3),n=count(3),
                      outcome=reported('Soil organic carbon'))
        comparison=self.comparison()
        row,=self.api().validate(comparison)['records']
        self.assertEqual(row['status'],'metadata_conflict')
        self.assertIn('frozen_target_outcome',row['metadata_conflicts'])
        self.assertEqual(row['extractor']['observation']['fields']['outcome']['value'],'Soil organic carbon')
        result=self.api().resolve(comparison,self.decisions(comparison,[]),self.root/'result')
        self.assertEqual(self.api().validate(result)['selections'][0]['status'],'pending')

    @staticmethod
    def known_geometry(config,unit='mg kg-1',scope='target'):
        config['target']['unit']=unit
        config['centre_statistic'].update(type='mean',evidence=[dict(locator='Caption',quote='means')])
        config['error'].update(type='none',evidence=[])
        config['points']=config['points'][:1]
        config['points'][0]['scope']=scope
        for name in ('lower','upper'):
            config['points'][0][name]=dict(pixel=None,basis=None,status='not_applicable',note='No errors shown')

    def test_related_scope_cannot_satisfy_expected_geometry_target(self):
        comparison=self.figure_pair(both=lambda c:self.known_geometry(c,scope='related'))
        row=next(r for r in self.api().validate(comparison)['records'] if r['target']['group_id']=='001')
        self.assertEqual(row['status'],'metadata_conflict')
        self.assertIn('frozen_target_scope',row['metadata_conflicts'])
        result=self.api().resolve(comparison,self.decisions(comparison,[]),self.root/'result')
        self.assertEqual(self.api().validate(result)['selections'][0]['status'],'pending')

    def test_additional_related_group_is_visible_without_satisfying_expected_scope(self):
        comparison=self.figure_pair(both=lambda c:self.known_geometry(c,scope='related'),
                                    expected_groups=['requested-other-group'])
        rows={r['target']['group_id']:r for r in self.api().validate(comparison)['records']}
        self.assertFalse(rows['001']['expected'])
        self.assertEqual(rows['001']['status'],'agreed')
        self.assertEqual(rows['001']['extractor']['point']['scope'],'related')
        self.assertTrue(rows['requested-other-group']['expected'])
        self.assertEqual(rows['requested-other-group']['status'],'both_missing')

    def test_missing_geometry_unit_remains_unknown_and_pending(self):
        comparison=self.figure_pair(both=lambda c:self.known_geometry(c,unit=None))
        row=next(r for r in self.api().validate(comparison)['records'] if r['target']['group_id']=='001')
        self.assertIsNone(row['extractor']['target']['unit'])
        self.assertEqual(row['status'],'agreed_unknown')
        result=self.api().resolve(comparison,self.decisions(comparison,[]),self.root/'result')
        self.assertEqual(self.api().validate(result)['selections'][0]['status'],'pending')

    def complete_unit_mean(self):
        self.data['observations'][0]['fields'].update(mean=reported(1),sd=reported(10),
                                                     analysed_n=count(3),n=count(3))

    def test_replay_rejects_boolean_substitution_for_original_numeric_projection(self):
        self.complete_unit_mean()
        seal=self.seal(self.session())
        projection=io.load(seal.parent/'projection.json')
        projection['observations']['O1']['observation']['fields']['mean']['value']=True
        io.write_json(seal.parent/'projection.json',projection)
        self.repin(seal)
        self.assertRaisesRegex(ValueError,'projection',self.api().validate,seal)

    def test_replay_rejects_boolean_substitution_in_comparison_records(self):
        self.complete_unit_mean()
        comparison=self.comparison()
        records=io.load(comparison.parent/'records.json')
        records[0]['extractor']['observation']['fields']['mean']['value']=True
        io.write_json(comparison.parent/'records.json',records)
        self.repin(comparison)
        self.assertRaisesRegex(ValueError,'record replay',self.api().validate,comparison)

    def test_replay_rejects_boolean_substitution_in_selected_record(self):
        self.complete_unit_mean()
        comparison=self.comparison()
        result=self.api().resolve(comparison,self.decisions(comparison,[]),self.root/'result')
        selections=io.load(result.parent/'selections.json')
        selections[0]['selected']['observation']['fields']['mean']['value']=True
        io.write_json(result.parent/'selections.json',selections)
        self.repin(result)
        self.assertRaisesRegex(ValueError,'Selection replay',self.api().validate,result)

    def test_replay_receipt_flags_require_actual_false_not_numeric_zero(self):
        session=self.session()
        receipt=io.load(session)
        receipt.update(human_reviewed=0,analysis_ready=0)
        io.write_json(session,receipt)
        self.assertRaisesRegex(ValueError,'Receipt',self.api().validate,session)

    def test_exact_v1_snapshot_replay_distinguishes_boolean_from_integer(self):
        self.data['protocol']['retained_flag']=False
        seal=self.seal(self.session())
        snapshot=io.load(seal.parent/'extraction.json')
        snapshot['protocol']['retained_flag']=0
        io.write_json(seal.parent/'extraction.json',snapshot)
        self.repin(seal)
        self.assertRaisesRegex(ValueError,'V1 snapshot',self.api().validate,seal)

    def test_cli_help_and_nested_output_hazards(self):
        run=subprocess.run([sys.executable,'-B','-m','research_pipeline.dual_agent_review','--help'],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        for command in ('freeze','seal','compare','resolve','validate'):
            self.assertIn(command,run.stdout)
        session=self.session()
        self.assertRaises(ValueError,self.seal,session,name='session/nested')
        self.assertFalse((session.parent/'nested').exists())


if __name__ == '__main__':
    unittest.main()
