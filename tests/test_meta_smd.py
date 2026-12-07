"""Bounded independent-group Hedges g: arithmetic, source replay, and rejections."""
import copy
import csv
import hashlib
import io
import json
import math
import unittest

import test_meta_analysis as legacy


class SMDTests(unittest.TestCase):
    def setUp(self):
        self.fixture = legacy.PrepareTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.data = self.fixture.data
        self.data['question']['measure'] = 'SMD'

    def row(self, data=None):
        files, _ = legacy.PREPARE.derive(data or self.data)
        return next(csv.DictReader(io.StringIO(files['effects.csv'].decode()))), files

    def test_exact_gamma_correction_and_ls_variance_not_ls2(self):
        row, files = self.row()
        # df=6: Gamma(3)/(sqrt(3)*Gamma(5/2)); not 1-3/(4df-1).
        j = 8/(3*math.sqrt(3*math.pi))
        self.assertAlmostEqual(float(row['yi']), j, places=14)
        self.assertAlmostEqual(float(row['vi']), .5+j*j/16, places=14)
        self.assertNotAlmostEqual(float(row['yi']), 1-3/23, places=5)
        self.assertNotAlmostEqual(float(row['vi']), j*j*(.5+1/16), places=5)
        config = json.loads(files['analysis.json'])
        self.assertEqual(config['effect_method']['name'], "Hedges' g")
        self.assertEqual(config['effect_method']['correction'], 'exact_gamma')
        self.assertEqual(config['effect_method']['effect_unit'], 'dimensionless SD units')
        self.assertEqual(config['effect_method']['direction'], 'treatment_minus_control')
        self.assertEqual(row['effect_unit'], 'dimensionless SD units')
        self.assertEqual(row['unit'], 'g/kg')
        self.assertEqual(row['treatment_error'], '2')

    def test_unequal_n_sd_negative_zero_and_one_zero_sd(self):
        t, c = (self.data['comparisons'][0][x] for x in ('treatment','control'))
        for mt, mc, st, sc, nt, nc in [(0,-3,1,4,2,7),(-4,-2,3,1,11,4),(0,0,2,2,4,4),(2,1,0,3,3,6)]:
            with self.subTest(case=(mt,mc,st,sc,nt,nc)):
                for g,m,s,n in [(t,mt,st,nt),(c,mc,sc,nc)]:
                    g['mean']['value']=m; g['error'].update(value=s,type='SD')
                    g['n'].update(report_n=n,biological_n=n)
                row,_=self.row(); df=nt+nc-2
                j=math.exp(math.lgamma(df/2)-.5*math.log(df/2)-math.lgamma((df-1)/2))
                g=j*(mt-mc)/math.sqrt(((nt-1)*st*st+(nc-1)*sc*sc)/df)
                self.assertAlmostEqual(float(row['yi']),g,places=13)
                self.assertAlmostEqual(float(row['vi']),1/nt+1/nc+g*g/(2*(nt+nc)),places=13)

    def test_existing_same_group_se_conversion_and_source_replay(self):
        for role in ('treatment','control'):
            self.data['comparisons'][0][role]['error'].update(type='SE',value=1)
        self.fixture.run_prepare()
        row=self.fixture.effects()[0]
        self.assertEqual(row['treatment_sd'],'2.0')
        self.assertEqual(row['treatment_error'],'1')
        saved=json.loads((self.fixture.root/'prepared/input.json').read_text())
        self.assertEqual(saved,self.data)
        self.assertEqual(legacy.PREPARE.validate_prepared(self.fixture.root/'prepared'),self.data)

    def test_invalid_pooled_sd_and_nonfinite_arithmetic_are_rejected(self):
        for value in [0,1e308]:
            d=copy.deepcopy(self.data)
            for role in ('treatment','control'):
                d['comparisons'][0][role]['error']['value']=value
            if value:
                d['comparisons'][0]['treatment']['mean']['value']=1e308
                d['comparisons'][0]['control']['mean']['value']=-1e308
                # May be representable through scale-normalized arithmetic.
                try:
                    row,_=self.row(d)
                except legacy.PREPARE.InputError:
                    continue
                self.assertTrue(math.isfinite(float(row['yi'])) and math.isfinite(float(row['vi'])))
            else:
                with self.assertRaisesRegex(legacy.PREPARE.InputError,'pooled SD'):
                    self.row(d)
        d=copy.deepcopy(self.data)
        d['comparisons'][0]['treatment']['mean']['value']=1e308
        d['comparisons'][0]['control']['mean']['value']=-1e308
        with self.assertRaises(legacy.PREPARE.InputError): self.row(d)

    def test_rejects_dependence_mixed_native_units_and_repeated_studies(self):
        for design in ('paired','repeated_measures','clustered','shared_control','complete_blocks'):
            d=copy.deepcopy(self.data);d['comparisons'][0]['design']=design
            with self.subTest(design=design),self.assertRaisesRegex(legacy.PREPARE.InputError,'dependent design'):
                self.row(d)
        for field in ('unit','outcome'):
            d=copy.deepcopy(self.data);d['comparisons'][0][field]='different'
            with self.assertRaisesRegex(legacy.PREPARE.InputError,'mixed outcomes or units'):self.row(d)
        d=copy.deepcopy(self.data);alt=copy.deepcopy(d['comparisons'][0]);alt['id']='other'
        d['comparisons'].append(alt);d['scenarios'][0]['comparison_ids'].append('other')
        with self.assertRaisesRegex(legacy.PREPARE.InputError,'one comparison per study'): self.row(d)
        d['schema_version']=2
        with self.assertRaisesRegex(legacy.PREPARE.InputError,'SMD.*v1|SMD.*version 1'):self.row(d)

    def test_unreliable_gamma_evaluation_is_rejected_before_publication(self):
        for role in ('treatment','control'):
            self.data['comparisons'][0][role]['n'].update(report_n=10**9,biological_n=10**9)
        result=self.fixture.run_prepare(ok=False)
        self.assertIn('gamma evaluation precision',result.stderr)

    def test_v1_rom_md_derived_bytes_remain_baseline_identical(self):
        expected={
            'ROM': ['a9bbb631c05db28da1a64ecfe2da4c9ac5779cd28f2b8aa00556417ab0ce871b','a60fc6d26f136c2db0987ad4206f3278da7ce9a462540ed64984061042b2c583','b7012b4acea46de78a327ab2075d64cc86da92e2938d65d2b2a24835fb481584'],
            'MD': ['692200986bae1c05f4e016e09bef54495315e0cc4ec30411d099cd256deec925','a60fc6d26f136c2db0987ad4206f3278da7ce9a462540ed64984061042b2c583','74e9c49f659401674fa31a09331bde8f172fce3c71577c5c5e599692c2b25420']}
        for measure, hashes in expected.items():
            d=copy.deepcopy(self.data);d['question']['measure']=measure
            _,files=self.row(d)
            self.assertEqual([hashlib.sha256(files[n]).hexdigest() for n in ('effects.csv','decisions.csv','analysis.json')],hashes)


if __name__ == '__main__': unittest.main()
