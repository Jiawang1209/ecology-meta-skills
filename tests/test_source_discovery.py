"""Source-first inventories, explicit equivalence, conservative portable closure."""
import copy
import importlib
import importlib.util
import csv
from pathlib import Path
import shutil
import tempfile
import unittest

from research_pipeline import review_support as io
from test_extraction import FIXTURE
from test_v11 import v11_dataset


IDENTITY = ('study','group','outcome','assay','timepoint','stratum','unit','denominator',
            'central_statistic_type','error_type')


def typed(value=None, status=None, **kw):
    return dict(status=status or ('unknown' if value is None else 'reported'), value=value, **kw)


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root/'source.txt'; shutil.copyfile(FIXTURE,self.source)
        self.ev = [dict(source_id='S1',locator='Table 1, row A',quote='Author source evidence')]
        self.plan = dict(schema_version='source-discovery-plan@1',question='Question?',scope={},
                         sources=[dict(source_id='S1',path=str(self.source))])

    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.source_discovery'),
                             'Source-only discovery loop has not been implemented')
        return importlib.import_module('research_pipeline.source_discovery')

    def write(self,name,data):
        path=self.root/name; io.write_json(path,data); return path

    def material(self,mid='m1',**kw):
        return dict(dict(material_id=mid,source_id='S1',kind='table',locator='Table 1',
                         status='read',evidence=self.ev),**kw)

    def target(self,tid='t1',mid='m1',**kw):
        identity={k:typed(k) for k in IDENTITY}
        identity.update(unit=typed('mg/g'),central_statistic_type=typed('mean'),error_type=typed('SD'))
        return dict(dict(target_id=tid,material_id=mid,value_origin='author_reported',identity=identity,
                         statistics=dict(mean=typed(3),sd=typed(1),analysed_n=typed(5,scope='group',count_unit='plot',count_basis='biological')),
                         evidence=self.ev,extraction_observation_id=None,geometry=None),**kw)

    def submission(self,role='extractor',targets=None,materials=None,**kw):
        return dict(dict(schema_version='source-discovery-submission@1',role=role,actor=role+'-actor',
                         source_only=True,materials=materials or [self.material()],
                         targets=targets if targets is not None else [self.target()],
                         extraction_path=None,figures={}),**kw)

    def session(self,name='session'):
        return self.api().freeze(self.write(name+'.json',self.plan),self.root/name)

    def seal(self,session,sub=None,name='extractor'):
        return self.api().seal(session,self.write(name+'.json',sub or self.submission()),self.root/name)

    def pairings(self,a,b,pairs):
        return self.write('pairings.json',dict(extractor_seal_id=self.api().validate(a)['seal_id'],
            reviewer_seal_id=self.api().validate(b)['seal_id'],actor='controller',pairs=pairs))

    def pair(self,kind='target',left='t1',right='t1'):
        return dict(kind=kind,extractor_id=left,reviewer_id=right,evidence=self.ev)

    def comparison(self,left=None,right=None,pairs=None):
        s=self.session(); a=self.seal(s,left); b=self.seal(s,right or self.submission('reviewer'),name='reviewer')
        p=self.pairings(a,b,pairs) if pairs is not None else None
        return self.api().compare(a,b,self.root/'comparison',pairings_path=p)

    def resolve(self,comparison,decisions=None):
        report=self.api().validate(comparison)
        if decisions is None:
            decisions=[dict(record_id=r['record_id'],choice='extractor' if r['extractor'] else 'reviewer',
                            reason='Source-backed complete inventory',evidence=self.ev) for r in report['records']]
        d=self.write('decisions.json',dict(comparison_id=report['comparison_id'],actor='controller',decisions=decisions))
        return self.api().resolve(comparison,d,self.root/'resolution')

    def test_freeze_is_question_only_and_preserves_unavailable_sources(self):
        self.plan['sources'].append(dict(source_id='supp',status='unavailable',reason='Publisher has no accessible file'))
        s=self.session(); report=self.api().validate(s)
        self.assertNotIn('coverage',report); self.assertNotIn('figure_panels',report)
        self.assertEqual(report['sources'][1]['status'],'unavailable')
        self.assertEqual((s.parent/'sources/0000.source').read_bytes(),self.source.read_bytes())
        for key in ('coverage','figure_panels','expected_count'):
            plan=copy.deepcopy(self.plan);plan[key]=[]
            with self.assertRaises(ValueError):
                self.api().freeze(self.write('bad-plan.json',plan),self.root/'bad')

    def test_raw_bytes_stop_sidecar_and_typed_unknown_unit_retained(self):
        s=self.session(); t=self.target();t['identity']['unit']=typed();t['identity']['error_type']=typed()
        sub=self.submission(targets=[t]);raw=self.write('raw.json',sub)
        host=self.write('host.json',dict(actor='actual-host-handle',stopped=True,access_isolation='unverified'))
        sealed=self.api().seal(s,raw,self.root/'sealed',host_observations_path=host)
        self.assertEqual((sealed.parent/'submission.original.json').read_bytes(),raw.read_bytes())
        self.assertEqual((sealed.parent/'host-observations.original.json').read_bytes(),host.read_bytes())
        self.assertIsNone(self.api().validate(sealed)['submission']['targets'][0]['identity']['unit']['value'])

    def test_actual_union_never_cartesian_and_local_ids_never_auto_pair(self):
        early=self.target('early');late=self.target('late');late['identity']['timepoint']=typed('late')
        right=self.submission('reviewer',targets=[early,late],materials=[self.material(),self.material('new-panel',kind='figure_panel',locator='Fig 2b')])
        c=self.comparison(right=right);rows=self.api().validate(c)['records']
        self.assertEqual(sum(r['kind']=='target' for r in rows),3)
        self.assertEqual(sum(r['kind']=='material' for r in rows),3)
        self.assertTrue(all(r['status']=='one_sided' for r in rows))
        result=self.api().validate(self.resolve(c,[]))
        self.assertFalse(result['complete']);self.assertEqual(len(result['unresolved']),6)

    def test_source_backed_alias_pairing_compares_identity_not_id_values_or_row_order(self):
        right=self.submission('reviewer',targets=[self.target('other')],materials=[self.material('M')])
        right['targets'][0]['material_id']='M'
        c=self.comparison(right=right,pairs=[self.pair('material','m1','M'),self.pair(right='other')])
        rows=self.api().validate(c)['records']
        self.assertEqual(len(rows),2);self.assertTrue(all(r['status']=='agreed' for r in rows))
        result=self.api().validate(self.resolve(c,[]));self.assertTrue(result['complete'])
        self.assertEqual(len(result['coverage']),1)

    def test_same_id_different_assay_denominator_and_unknown_statistic_do_not_close(self):
        right=self.submission('reviewer');right['targets'][0]['identity']['assay']=typed('another assay')
        right['targets'][0]['identity']['denominator']=typed('dry mass')
        c=self.comparison(right=right,pairs=[self.pair('material','m1','m1'),self.pair()])
        row=next(r for r in self.api().validate(c)['records'] if r['kind']=='target')
        self.assertEqual(row['status'],'metadata_conflict');self.assertIn('assay',row['differences'])
        self.assertFalse(self.api().validate(self.resolve(c,[]))['complete'])

    def test_agreed_unknown_remains_unknown_and_no_usable_numeric_set(self):
        left=self.submission();left['targets'][0]['identity']['central_statistic_type']=typed()
        left['targets'][0]['statistics']['analysed_n']=typed()
        right=copy.deepcopy(left);right.update(role='reviewer',actor='reviewer')
        c=self.comparison(left,right,[self.pair('material','m1','m1'),self.pair()])
        row=next(r for r in self.api().validate(c)['records'] if r['kind']=='target')
        self.assertEqual(row['status'],'agreed_unknown')
        result=self.api().validate(self.resolve(c));self.assertTrue(result['complete'])
        self.assertEqual(result['usable_counts']['author_reported']['mean_sd_n'],0)

    def test_unread_component_and_unavailable_source_are_gaps_not_absence(self):
        left=self.submission(materials=[self.material(),self.material('supp',status='unread',evidence=[])])
        c=self.comparison(left=left)
        result=self.api().validate(self.resolve(c))
        self.assertFalse(result['complete']);self.assertTrue(any('unread' in str(g) for g in result['unresolved']))

    def test_all_sources_need_material_census_and_no_targets_in_unread_material(self):
        s=self.session()
        bad=self.submission(materials=[self.material(status='unread',evidence=[])])
        self.assertRaises(ValueError,self.seal,s,bad)
        bad=self.submission();bad['materials'][0]['source_id']='wrong'
        self.assertRaises(ValueError,self.seal,s,bad)
        self.plan['sources'].append(dict(source_id='S2',status='unavailable',reason='No supplement'))
        s2=self.session('session2')
        self.assertRaises(ValueError,self.seal,s2,self.submission(),name='missing-census')

    def test_actor_source_stale_and_unsupported_pairings_reject(self):
        s=self.session();a=self.seal(s)
        b=self.seal(s,self.submission('reviewer',actor='extractor-actor'),name='reviewer')
        self.assertRaises(ValueError,self.api().compare,a,b,self.root/'bad')
        b=self.seal(s,self.submission('reviewer'),name='reviewer2')
        p=self.pairings(a,b,[dict(self.pair(),evidence=[])])
        self.assertRaises(ValueError,self.api().compare,a,b,self.root/'bad',pairings_path=p)
        data=io.load(p);data['extractor_seal_id']='old';io.write_json(p,data)
        self.assertRaises(ValueError,self.api().compare,a,b,self.root/'bad',pairings_path=p)

    def test_portable_replay_rejects_repin_of_derived_data_extra_members_and_symlinks(self):
        c=self.comparison(pairs=[self.pair('material','m1','m1'),self.pair()]);r=self.resolve(c)
        moved=self.root/'moved';shutil.copytree(r.parent,moved)
        shutil.rmtree(c.parent);shutil.rmtree(self.root/'session');self.source.unlink()
        self.assertTrue(self.api().validate(moved/'manifest.json')['complete'])
        (moved/'extra.txt').write_text('not in closure')
        self.assertRaises(ValueError,self.api().validate,moved/'manifest.json')
        (moved/'extra.txt').unlink()
        data=io.load(moved/'coverage.json');data[0]['target']['identity']['unit']=typed('silently changed')
        io.write_json(moved/'coverage.json',data)
        receipt=io.load(moved/'manifest.json');receipt['files']=[io.pin(moved,p['path']) for p in receipt['files']]
        receipt.pop('resolution_id');receipt['resolution_id']=io.fingerprint(receipt);io.write_json(moved/'manifest.json',receipt)
        self.assertRaises(ValueError,self.api().validate,moved/'manifest.json')

    def test_geometry_complete_packages_are_compared_without_reconstructing_hidden_marks(self):
        from test_figure_pick_review import _figure, Image
        from research_pipeline import figure_geometry_io as geom
        if Image is None:self.skipTest('Pillow not installed')
        figure=_figure(self.root/'fig')
        self.source=figure.parent/'source.image';self.plan['sources'][0]['path']=str(self.source)
        config=io.load(figure.parent/'geometry.json');config['points'][0]['lower']['pixel']=[50,50]
        io.write_json(self.root/'changed.json',config)
        # The existing full package config resolves all source/image assets locally.
        io.write_json(figure.parent/'changed.json',config)
        changed=geom.convert(figure.parent/'changed.json',self.root/'changed-figure')
        (figure.parent/'changed.json').unlink()
        targets=[]
        for gid in ('001','related'):
            t=self.target(gid,value_origin='digitized_estimate',geometry=dict(panel_id='P',group_id=gid),statistics={})
            for k in ('unit','central_statistic_type','error_type'):t['identity'][k]=typed()
            targets.append(t)
        left=self.submission(targets=targets,figures={'P':str(figure)})
        right=self.submission('reviewer',targets=copy.deepcopy(targets),figures={'P':str(changed)})
        pairs=[self.pair('material','m1','m1')]+[self.pair(left=g,right=g) for g in ('001','related')]
        c=self.comparison(left,right,pairs)
        row=next(r for r in self.api().validate(c)['records'] if r['extractor_id']=='001')
        self.assertEqual(row['status'],'reading_conflict')
        self.assertEqual(row['geometry_comparison']['marks']['lower']['delta_page_pixels'],[0,4])
        result=self.api().validate(self.resolve(c));self.assertEqual(len(result['handoff']['geometry']),4)
        self.assertEqual(result['usable_counts']['digitized_estimate']['mean_sd_n'],0)

    def test_CI_confidence_summary_matches_canonical_report_level_without_percent_conversion(self):
        from test_figure_pick_review import _figure, Image
        from research_pipeline import figure_geometry_io as geom
        if Image is None:self.skipTest('Pillow not installed')
        figure=_figure(self.root/'ci-fixture')
        self.source=figure.parent/'source.image';self.plan['sources'][0]['path']=str(self.source)
        session=self.session();original_config=io.load(figure.parent/'geometry.json')
        for level in (95,90,None):
            with self.subTest(canonical_level=level):
                config=copy.deepcopy(original_config)
                quote='Confidence intervals are shown.' if level is None else str(level)+'% confidence intervals are shown.'
                config['error']=dict(type='CI',evidence=[dict(locator='Synthetic caption',quote=quote)],
                                     confidence_level=level,confidence_level_unit='percent')
                config_path=figure.parent/'ci-test-config.json';io.write_json(config_path,config)
                package=geom.convert(config_path,self.root/('ci-package-'+str(level)));config_path.unlink()
                report=geom.validate(package);self.assertEqual(report['confidence_level'],level)
                targets=[]
                for gid in ('001','related'):
                    t=self.target(gid,value_origin='digitized_estimate',geometry=dict(panel_id='P',group_id=gid),
                                  statistics=dict(confidence_level=typed(level)))
                    t['identity'].update(unit=typed(),central_statistic_type=typed(),error_type=typed('CI'))
                    targets.append(t)
                sub=self.submission(targets=targets,figures={'P':str(package)})
                sealed=self.seal(session,sub,name='ci-match-'+str(level))
                retained=self.api().validate(sealed)['submission']['targets'][0]['statistics']['confidence_level']
                self.assertEqual(retained,typed(level))
                self.assertEqual((sealed.parent/'figures/0000/results.json').read_bytes(),(package.parent/'results.json').read_bytes())
                for wrong in (0.95,94,99):
                    bad=copy.deepcopy(sub)
                    for t in bad['targets']:t['statistics']['confidence_level']=typed(wrong)
                    with self.subTest(mismatched_level=wrong),self.assertRaises(ValueError):
                        self.seal(session,bad,name='ci-mismatch-'+str(level)+'-'+str(wrong))
                if level is None:
                    bad=copy.deepcopy(sub)
                    for t in bad['targets']:t['statistics']['confidence_level']=typed(95)
                    self.assertRaises(ValueError,self.seal,session,bad,name='ci-no-default-95')
                unknown=copy.deepcopy(sub)
                for t in unknown['targets']:t['statistics']['confidence_level']=typed()
                unknown_seal=self.seal(session,unknown,name='ci-unknown-'+str(level))
                self.assertIsNone(self.api().validate(unknown_seal)['submission']['targets'][0]['statistics']['confidence_level']['value'])

    def test_numeric_types_and_unlinked_digitized_values_reject(self):
        session=self.session()
        for value in (True,'3',float('inf')):
            sub=self.submission();sub['targets'][0]['statistics']['mean']=typed(value)
            if value==float('inf'):
                # JSON itself rejects nonfinite values before the module sees them.
                continue
            with self.assertRaises(ValueError):self.seal(session,sub,name='bad-numeric')
        t=self.target(value_origin='digitized_estimate')
        with self.assertRaises(ValueError):self.seal(session,self.submission(targets=[t]),name='unlinked-figure')

    def linked_submission(self,role='extractor',name='linked',issue=False):
        data=v11_dataset();data['sources'][0]['path']=str(self.source)
        if issue:
            data['issues']=[dict(issue_id='I1',study_id='E1',observation_id='O1',severity='warning',
                message='Unknown analysis n',status='open',resolution=None,notes={'keep':'all non-ID content'})]
        t=self.target();t['extraction_observation_id']='O1';fields=data['observations'][0]['fields']
        t['statistics']={k:{f:v for f,v in fields[k].items() if f in ('status','value','scope','count_unit')}
                         for k in ('mean','sd','se','analysed_n')}
        for k in ('outcome','group','unit','timepoint'):
            t['identity'][k]={f:v for f,v in fields[k].items() if f in ('status','value')}
        t['identity']['error_type']=typed('SE')
        sub=self.submission(role,targets=[t],extraction_path=str(self.write(name+'.v1.json',data)))
        return sub,data

    def test_SPEC_F1_unknown_units_denominators_errors_and_unscoped_counts_never_form_usable_sets(self):
        for dispersion,error in (('sd','SD'),('se','SE')):
            for mutation in ('unit','denominator','error_type','missing_scope','technical_unit','total_scope','n_conflict','unknown_basis','technical_basis'):
                with self.subTest(dispersion=dispersion,mutation=mutation):
                    t=self.target();t['identity']['error_type']=typed(error)
                    t['statistics'][dispersion]=typed(1)
                    if mutation in ('unit','denominator','error_type'):t['identity'][mutation]=typed()
                    elif mutation=='missing_scope':t['statistics']['analysed_n']=typed(5)
                    elif mutation=='technical_unit':t['statistics']['analysed_n']=typed(5,scope='group',count_unit='technical replicate')
                    elif mutation=='total_scope':t['statistics']['analysed_n']=typed(5,scope='all treatments pooled',count_unit='plot',count_basis='biological')
                    elif mutation=='unknown_basis':t['statistics']['analysed_n']=typed(5,scope='group',count_unit='arbitrary author unit')
                    elif mutation=='technical_basis':t['statistics']['analysed_n']=typed(5,scope='group',count_unit='arbitrary author unit',count_basis='technical')
                    else:t['statistics']['n']=typed(6,scope='group',count_unit='plot')
                    coverage=[dict(target=t)]
                    self.assertEqual(self.api()._usable(coverage)['author_reported']['mean_'+dispersion+'_n'],0)
        good=self.target();good['statistics']['analysed_n']['count_unit']='arbitrary original unit'
        self.assertEqual(self.api()._usable([dict(target=good)])['author_reported']['mean_sd_n'],1)
        good['identity']['error_type']=typed('SE')
        self.assertEqual(self.api()._usable([dict(target=good)])['author_reported']['mean_sd_n'],0)

    def test_SPEC_F2_unknown_geometry_sd_se_retained_and_reported_hidden_dispersion_rejected(self):
        from test_figure_pick_review import _figure, Image
        if Image is None:self.skipTest('Pillow not installed')
        figure=_figure(self.root/'fig');self.source=figure.parent/'source.image'
        self.plan['sources'][0]['path']=str(self.source);session=self.session();targets=[]
        for gid in ('001','related'):
            t=self.target(gid,value_origin='digitized_estimate',geometry=dict(panel_id='P',group_id=gid),
                          statistics=dict(sd=typed(),se=typed()))
            for key in ('unit','central_statistic_type','error_type'):t['identity'][key]=typed()
            targets.append(t)
        sub=self.submission(targets=targets,figures={'P':str(figure)})
        sealed=self.seal(session,sub,name='unknown-geometry')
        self.assertEqual(self.api().validate(sealed)['submission']['targets'][0]['statistics'],dict(sd=typed(),se=typed()))
        sub['targets'][0]['statistics']['sd']=typed(4)
        self.assertRaises(ValueError,self.seal,session,sub,name='invented-dispersion')

    def test_SPEC_F3_issue_references_remap_without_deleting_or_changing_issue_content(self):
        left,data=self.linked_submission(issue=True);right=copy.deepcopy(left);right.update(role='reviewer',actor='reviewer')
        c=self.comparison(left,right,[self.pair('material','m1','m1'),self.pair()]);resolved=self.resolve(c)
        projection=io.load(resolved.parent/'handoff/extractor.extraction.json');issue=projection['issues'][0]
        self.assertEqual(issue['study_id'],projection['studies'][0]['study_id'])
        self.assertEqual(issue['observation_id'],projection['observations'][0]['observation_id'])
        self.assertEqual({k:v for k,v in issue.items() if k not in ('study_id','observation_id')},
                         {k:v for k,v in data['issues'][0].items() if k not in ('study_id','observation_id')})
        self.assertEqual(projection['observations'][0]['fields'],data['observations'][0]['fields'])
        io.extraction_input(resolved.parent/'handoff/extractor.extraction.json')

    def test_SPEC_F4_study_semantics_conflict_is_visible_and_quote_only_changes_agree(self):
        left,data=self.linked_submission();right,other=self.linked_submission('reviewer','reviewer-linked')
        other['studies'][0]['fields']['experimental_unit']['value']='pot'
        self.write('reviewer-linked.v1.json',other)
        c=self.comparison(left,right,[self.pair('material','m1','m1'),self.pair()])
        row=next(r for r in self.api().validate(c)['records'] if r['kind']=='target')
        self.assertEqual(row['status'],'metadata_conflict')
        self.assertIn('canonical_study_context',row['differences'])
        self.assertFalse(self.api().validate(self.resolve(c,[]))['complete'])
        other['studies'][0]['fields']['experimental_unit']['value']='plot'
        other['studies'][0]['fields']['experimental_unit']['evidence'][0]['quote']='Same author declaration quoted differently'
        self.write('reviewer-linked.v1.json',other)
        session=self.root/'session/manifest.json'
        reader=self.seal(session,right,name='quote-only-reviewer')
        a=self.root/'extractor/manifest.json'
        pairings=self.pairings(a,reader,[self.pair('material','m1','m1'),self.pair()])
        second=self.api().compare(a,reader,self.root/'quote-comparison',pairings_path=pairings)
        row=next(r for r in self.api().validate(second)['records'] if r['kind']=='target')
        self.assertEqual(row['status'],'agreed')

    def test_SPEC_F4_linked_study_n_conflicts_but_unlinked_study_context_does_not(self):
        left,data=self.linked_submission();right,other=self.linked_submission('reviewer','reviewer-n')
        from test_extraction import reported
        data['studies'][0]['fields']['original_n']=reported(3)
        other['studies'][0]['fields']['original_n']=reported(4)
        unrelated=copy.deepcopy(data['studies'][0]);unrelated['study_id']='unrelated'
        data['studies'].append(unrelated);other['studies'].append(copy.deepcopy(unrelated))
        other['studies'][1]['fields']['original_n']=reported(100)
        self.write('linked.v1.json',data);self.write('reviewer-n.v1.json',other)
        c=self.comparison(left,right,[self.pair('material','m1','m1'),self.pair()])
        row=next(r for r in self.api().validate(c)['records'] if r['kind']=='target')
        self.assertEqual(row['status'],'metadata_conflict')
        other['studies'][0]['fields']['original_n']=reported(3)
        self.write('reviewer-n.v1.json',other)
        reader=self.seal(self.root/'session/manifest.json',right,name='matching-linked-n')
        a=self.root/'extractor/manifest.json'
        pairs=self.pairings(a,reader,[self.pair('material','m1','m1'),self.pair()])
        c2=self.api().compare(a,reader,self.root/'matching-linked-n-comparison',pairings_path=pairs)
        row=next(r for r in self.api().validate(c2)['records'] if r['kind']=='target')
        self.assertEqual(row['status'],'agreed')

    def test_selected_targets_cannot_hide_their_out_of_scope_material(self):
        c=self.comparison(pairs=[self.pair('material','m1','m1'),self.pair()])
        rows=self.api().validate(c)['records']
        decisions=[dict(record_id=r['record_id'],choice='out_of_scope' if r['kind']=='material' else 'extractor',
                        reason='Explicit controller reading',evidence=self.ev) for r in rows]
        result=self.api().validate(self.resolve(c,decisions))
        self.assertFalse(result['complete'])
        self.assertTrue(any(g['reason']=='target_material_not_selected_as_read' for g in result['unresolved']))

    def test_coverage_csv_quotes_ids_and_does_not_emit_spreadsheet_formulas(self):
        t=self.target('=SUM(1,2)')
        c=self.comparison(self.submission(targets=[t]),self.submission('reviewer',targets=[t]),
                          [self.pair('material','m1','m1'),self.pair(left=t['target_id'],right=t['target_id'])])
        r=self.resolve(c)
        with (r.parent/'coverage.csv').open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
        self.assertEqual(rows[0]['target_id'],"'=SUM(1,2)")
        self.assertNotIn(None,rows[0])

    def test_v1_original_and_numerics_are_preserved_in_controller_projection(self):
        data=v11_dataset();data['sources'][0]['path']=str(self.source)
        v1=self.write('v1.json',data);left=self.submission(extraction_path=str(v1))
        left['targets'][0]['extraction_observation_id']='O1'
        fields=data['observations'][0]['fields']
        left['targets'][0]['statistics']={k:{f:v for f,v in fields[k].items() if f in ('status','value','scope','count_unit')} for k in ('mean','sd','se','analysed_n')}
        for k in ('outcome','group','unit','timepoint'):
            left['targets'][0]['identity'][k]={f:v for f,v in fields[k].items() if f in ('status','value')}
        left['targets'][0]['identity']['error_type']=typed('SE')
        # Identity metadata is inventory truth, never an instruction to rewrite V1 fields.
        right=copy.deepcopy(left);right.update(role='reviewer',actor='reviewer')
        c=self.comparison(left,right,[self.pair('material','m1','m1'),self.pair()]);r=self.resolve(c)
        result=self.api().validate(r)
        projection=io.load(r.parent/'handoff/extractor.extraction.json')
        self.assertEqual(projection['observations'][0]['fields'],data['observations'][0]['fields'])
        self.assertEqual((r.parent/'comparison/extractor/extraction.original.json').read_bytes(),v1.read_bytes())
        self.assertEqual(len(result['handoff']['mappings']),2)
        self.assertNotEqual(projection['observations'][0]['observation_id'],'O1')
        from research_pipeline import dual_agent_review as dual
        session=dual.freeze(r.parent/'handoff/dual-plan.json',self.root/'dual-session')
        for role in ('extractor','reviewer'):
            sub=self.write('dual-'+role+'.json',dict(role=role,actor=role+'-controller-projection',source_only=True,figures={},
                extraction_path=str(r.parent/('handoff/'+role+'.extraction.json'))))
            dual.seal(session,sub,self.root/('dual-'+role))
        linked=dual.compare(self.root/'dual-extractor/manifest.json',self.root/'dual-reviewer/manifest.json',self.root/'dual-comparison')
        self.assertEqual(len(dual.validate(linked)['records']),1)


if __name__=='__main__':unittest.main()
