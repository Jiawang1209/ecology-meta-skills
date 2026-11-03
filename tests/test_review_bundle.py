"""Integration tests: explicit context identity, provenance and portable review.

The constructed record is a structural fixture, not a scientific extraction.
"""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_extraction import dataset, reported

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'skills/ecology-meta-extraction/scripts/review_bundle.py'
FIGURE = ROOT / 'examples/linear-figure/digitization.json'


class BundleTextTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name);self.extraction = self.root / 'extraction.json'
        self.extraction.write_text(json.dumps(dataset()))
        self.manifest = self.root / 'links.json'

    def cli(self, *args, no_site=False):
        return subprocess.run([sys.executable] + (['-S'] if no_site else []) + [str(CLI), *map(str, args)], capture_output=True, text=True)

    def init(self, *extra):
        r = self.cli('init', self.extraction, '--out', self.manifest, *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(self.manifest.read_text())

    def build(self, data=None, name='bundle', no_site=False):
        if data is not None:self.manifest.write_text(json.dumps(data))
        out = self.root / name;r = self.cli('build', self.manifest, '--out', out, no_site=no_site)
        return r, out

    def test_text_only_bundle_moves_without_pillow_and_preserves_inputs(self):
        original = self.extraction.read_bytes();self.init()
        r, out = self.build(no_site=True);self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.extraction.read_bytes(), original)
        self.assertTrue((out / 'reported/observations.csv').exists())
        self.assertTrue((out / 'evidence-audit/audit.json').exists())
        self.assertFalse(json.loads((out / 'bundle.json').read_text())['analysis_ready'])
        moved = self.root / 'moved';shutil.move(str(out), moved)
        r = subprocess.run([sys.executable, '-S', str(ROOT / 'skills/ecology-meta-extraction/scripts/extraction.py'),
                            'validate', str(moved / 'reported/extraction.json'), '--check-files'],capture_output=True,text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_pinned_extraction_tampering_fails_before_output(self):
        self.init();self.extraction.write_text(self.extraction.read_text() + ' ')
        r, out = self.build();self.assertNotEqual(r.returncode, 0);self.assertFalse(out.exists())
        self.assertIn('SHA-256', r.stderr)

    def test_existing_output_is_never_overwritten(self):
        self.init();out=self.root/'bundle';out.mkdir();(out/'keep.txt').write_text('retain')
        r, _=self.build();self.assertNotEqual(r.returncode,0)
        self.assertEqual((out/'keep.txt').read_text(),'retain')
        self.assertNotEqual(self.cli('init',self.extraction,'--out',self.manifest).returncode,0)

    def test_top_review_surfaces_open_blocking_issues(self):
        data=dataset();data['issues']=[dict(issue_id='B1',study_id='E1',observation_id='O1',field='mean',severity='blocking',status='open',message='Cannot interpret plot as mean/error bars.',resolution=None)]
        self.extraction.write_text(json.dumps(data));self.init();r,out=self.build()
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('Cannot interpret plot as mean/error bars.',(out/'review.md').read_text())


@unittest.skipUnless(Image is not None, 'Pillow required for figure linkage')
class BundleFigureTests(BundleTextTests):
    def setUp(self):
        super().setUp()
        self.config = self.root/'figure.json';config=json.loads(FIGURE.read_text())
        for key in ('source','page_image','panel_image'):config[key]['path']=str((FIGURE.parent/config[key]['path']).resolve())
        self.config.write_text(json.dumps(config))
        data=dataset();data['sources'].append(dict(source_id='FIG',path=config['source']['path'],sha256=config['source']['sha256'],access='full_text',notes='Synthetic figure'))
        data['studies'][0]['source_ids'].append('FIG')
        data['observations'][0]['fields'].update(outcome=reported('Synthetic response'),unit=reported('mg/kg'))
        self.extraction.write_text(json.dumps(data))

    def linked(self):
        d=self.init('--figure',self.config);figure=d['figures'][0]
        figure['source_id']='FIG'
        figure['context']={'study_id':'E1','comparison_id':'C1','timepoint_id':'final','outcome':'Synthetic response','unit':'mg/kg'}
        link=figure['links'][0]
        link.update(status='linked',observation_id='O1',expected_group_id='control',reason='Explicit structural fixture association.',
                    evidence=[{'source_id':'S1','locator':'Synthetic caption','quote':'Control | 210 | 12 | mg C kg-1 dry soil | 3'}],
                    review={'status':'source_checked','reviewer':'Test agent','notes':'Structural test only; no human review.'})
        return d

    def test_init_never_joins_groups_automatically(self):
        d=self.init('--figure',self.config)
        self.assertTrue(all(x['status']=='unresolved' and x['observation_id'] is None for x in d['figures'][0]['links']))
        r,out=self.build(d);self.assertEqual(r.returncode,0,r.stderr)
        report=json.loads((out/'bundle.json').read_text());self.assertEqual(len(report['unlinked']),5)

    def test_explicit_link_preserves_reported_and_estimated_values_and_is_portable(self):
        d=self.linked();original=self.extraction.read_bytes();r,out=self.build(d)
        self.assertEqual(r.returncode,0,r.stderr)
        result=json.loads((out/'bundle.json').read_text());row=result['linked_estimates'][0]
        self.assertEqual(row['observation_id'],'O1');self.assertEqual(row['reported_mean'],210)
        self.assertLess(abs(row['mean_estimate']-22.4),.3)
        self.assertEqual(self.extraction.read_bytes(),original)
        stored=json.loads((out/'reported/extraction.json').read_text())
        self.assertEqual(stored['observations'][0]['fields']['mean']['value'],210)
        self.assertTrue(any('disagree' in str(w).lower() for w in result['warnings']))
        moved=self.root/'moved';shutil.move(str(out),moved)
        config=moved/result['figures'][0]['config']['path']
        r=subprocess.run([sys.executable,str(ROOT/'skills/ecology-meta-extraction/scripts/digitize.py'),'convert',str(config),'--out',str(self.root/'replayed')],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)

    def test_wrong_study_year_group_or_outcome_is_rejected(self):
        d=self.linked()
        for index,(field,value) in enumerate([('study_id','OTHER'),('timepoint_id','2017'),('comparison_id','C_OTHER'),('outcome','Fungal response')]):
            with self.subTest(field=field):
                item=copy.deepcopy(d);item['figures'][0]['context'][field]=value
                r,out=self.build(item,'wrong-'+str(index));self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())
        item=copy.deepcopy(d);item['figures'][0]['links'][0]['expected_group_id']='wrong'
        self.assertNotEqual(self.build(item,'wrong-group')[0].returncode,0)

    def test_source_binding_and_known_units_are_checked(self):
        d=self.linked();item=copy.deepcopy(d);item['figures'][0]['source_id']='S1'
        self.assertNotEqual(self.build(item,'wrong-source')[0].returncode,0)
        item=copy.deepcopy(d);item['figures'][0]['context']['unit']='g/kg'
        self.assertNotEqual(self.build(item,'wrong-unit')[0].returncode,0)

    def test_layer_depth_and_temperature_context_must_be_asserted(self):
        data=json.loads(self.extraction.read_text())
        data['observations'][0]['fields'].update(soil_layer=reported('Organic soil'),sampling_depth=reported('0–10 cm'),temperature=reported('20°C'))
        self.extraction.write_text(json.dumps(data));d=self.linked()
        self.assertNotEqual(self.build(d,'missing-strata')[0].returncode,0)
        d['figures'][0]['context']['fields']={'soil_layer':'Organic soil','sampling_depth':'0–10 cm','temperature':'20°C'}
        r,_=self.build(d,'correct-strata');self.assertEqual(r.returncode,0,r.stderr)
        d['figures'][0]['context']['fields']['soil_layer']='Mineral soil'
        self.assertNotEqual(self.build(d,'wrong-strata')[0].returncode,0)

    def test_study_strata_are_separate_from_observation_and_required(self):
        data=json.loads(self.extraction.read_text());data['studies'][0]['fields'].update(soil_layer=reported('Organic soil'),temperature=reported('20°C'))
        self.extraction.write_text(json.dumps(data));d=self.linked()
        self.assertNotEqual(self.build(d,'missing-study-strata')[0].returncode,0)
        d['figures'][0]['context']['study_fields']={'soil_layer':'Organic soil','temperature':'20°C'}
        r,out=self.build(d,'study-strata');self.assertEqual(r.returncode,0,r.stderr)
        row=json.loads((out/'bundle.json').read_text())['linked_estimates'][0]
        self.assertEqual(row['study_context.soil_layer'],'Organic soil')
        self.assertNotIn('context.soil_layer',row)
        d['figures'][0]['context']['study_fields']['temperature']='30°C'
        self.assertNotEqual(self.build(d,'wrong-study-strata')[0].returncode,0)

    def test_link_evidence_never_overwrites_custom_original_audit_fields(self):
        data=json.loads(self.extraction.read_text())
        data['observations'][0]['fields']['linkage.F1.G0']=reported('original custom field','ORIGINAL CUSTOM AUDIT CLAIM')
        self.extraction.write_text(json.dumps(data));d=self.linked();r,out=self.build(d)
        self.assertEqual(r.returncode,0,r.stderr)
        groups=json.loads((out/'evidence-audit/audit.json').read_text())['groups']
        self.assertTrue(any(g['quote']=='ORIGINAL CUSTOM AUDIT CLAIM' for g in groups))
        self.assertTrue(any(ref['record_type']=='linkages' for g in groups for ref in g['references']))

    def test_every_group_has_exactly_one_disposition(self):
        d=self.linked();item=copy.deepcopy(d);item['figures'][0]['links'].append(copy.deepcopy(item['figures'][0]['links'][0]))
        self.assertNotEqual(self.build(item,'duplicate')[0].returncode,0)
        item=copy.deepcopy(d);item['figures'][0]['links'].pop()
        self.assertNotEqual(self.build(item,'missing')[0].returncode,0)
        item=copy.deepcopy(d);item['figures'][0]['links'][0]['observation_id']='absent'
        self.assertNotEqual(self.build(item,'dangling')[0].returncode,0)

    def test_config_observation_id_cannot_be_redirected(self):
        d=self.linked();config=json.loads(self.config.read_text());config['points'][0]['observation_id']='OTHER'
        self.config.write_text(json.dumps(config));d['figures'][0]['config']['sha256']=hashlib.sha256(self.config.read_bytes()).hexdigest()
        self.assertNotEqual(self.build(d)[0].returncode,0)

    def test_config_and_assets_are_validated_instead_of_trusting_results(self):
        d=self.linked();fake=self.root/'fake-results.json';fake.write_text('{"mean_estimate":999}')
        d['figures'][0]['results']={'path':str(fake),'sha256':hashlib.sha256(fake.read_bytes()).hexdigest()}
        r,out=self.build(d);self.assertEqual(r.returncode,0,r.stderr)
        self.assertNotEqual(json.loads((out/'bundle.json').read_text())['linked_estimates'][0]['mean_estimate'],999)
        self.config.write_text(self.config.read_text()+' ')
        r,out=self.build(d,'tampered');self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
