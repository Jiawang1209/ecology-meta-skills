"""Optional source-discovery closure must be real, portable and conservative."""
import json
import shutil
import test_run_contract as legacy
import test_source_discovery as fixtures


class DiscoveryRunTests(legacy.RunContractTests):
    def attach(self, unknown=False, pending=False):
        fixture=fixtures.DiscoveryTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        target=fixture.target()
        target['identity']['outcome']['value']='phosphatase activity'
        target['identity']['unit']['value']='umol/h/g'
        if unknown:
            target['identity']['unit']={'status':'unknown','value':None}
        compare=fixture.comparison(fixture.submission(targets=[target]),fixture.submission('reviewer',targets=[target]),
                                   [fixture.pair('material','m1','m1'),fixture.pair()])
        rows=fixture.api().validate(compare)['records']
        resolution=fixture.resolve(compare,[] if pending else None)
        report=fixture.api().validate(resolution)
        # This run source uses precisely the bytes the two independent readers saw.
        self.source.write_bytes(fixture.source.read_bytes())
        self.evidence['sources'][0].update(self.pin(self.source))
        self.protocol['question']='Question?'
        self.protocol['scope']['discovery_required']=True
        rid=next(x['record_id'] for x in rows if x['kind']=='target')
        self.evidence['source_discovery']={'manifest':self.pin(resolution),
            'mappings':[{'record_id':rid,'target_id':None if unknown else 'early_low',
                         'reason':'Exact source-backed indicator; unknown units cannot be fabricated.'}]}
        # One source group is represented; do not invent a second comparison.
        self.targets=self.targets[:1]
        self.evidence['sources'][0]['inventory']=self.inventory()
        self.evidence['dispositions']=self.evidence['dispositions'][:1]
        return resolution,report

    def test_required_discovery_cannot_be_satisfied_by_complete_boolean(self):
        self.protocol['scope']['discovery_required']=True
        with self.assertRaisesRegex(ValueError,'discovery'):
            self.evaluate()

    def test_real_resolution_binds_source_and_survives_move(self):
        self.attach()
        r=self.evaluate()
        self.assertEqual(r['coverage']['basis'],'independent_source_census_and_declared_mapping')
        self.assertTrue(r['coverage']['complete'])
        moved=self.root/'moved'; shutil.copytree(self.root/'evaluation',moved)
        shutil.rmtree(self.root/'evaluation')
        from test_run_contract import RUN
        self.assertEqual(RUN.validate(moved),r)

    def test_stale_wrong_source_and_unmapped_target_rejected(self):
        self.attach()
        self.evidence['source_discovery']['mappings'][0]['record_id']='wrong'
        with self.assertRaisesRegex(ValueError,'discovery'):
            self.evaluate()

    def test_unknown_unit_remains_explicit_and_never_fulfils_inference(self):
        self.attach(unknown=True)
        # A unit-unknown source row cannot be projected into a fabricated run target.
        self.targets=[]; self.evidence['sources'][0]['inventory']=self.inventory()
        self.evidence['dispositions']=[]
        r=self.evaluate()
        self.assertEqual(r['source_discovery']['unprojected_target_count'],1)
        self.assertFalse(r['requested_inference_fulfilled'])

    def test_manifest_hash_and_source_identity_cannot_be_replaced(self):
        self.attach()
        self.source.write_text('different paper')
        self.evidence['sources'][0].update(self.pin(self.source))
        with self.assertRaisesRegex(ValueError,'discovery source bytes'):
            self.evaluate()

    def test_dropping_mapping_or_changing_unit_is_rejected(self):
        self.attach()
        self.evidence['source_discovery']['mappings']=[]
        with self.assertRaisesRegex(ValueError,'discovery mapping'):
            self.evaluate()

    def test_partial_source_discovery_is_visible_not_closed_by_inventory(self):
        self.attach(pending=True,unknown=True)
        self.targets=[]; self.evidence['sources'][0]['inventory']=self.inventory()
        self.evidence['dispositions']=[]
        # Pending target is not selected, so no mapping may silently select it.
        self.evidence['source_discovery']['mappings']=[]
        r=self.evaluate()
        self.assertFalse(r['coverage']['complete'])
        self.assertFalse(r['workflow_complete'])
        self.assertIn('resolve:source_discovery',r['next_actions'])

    def test_extra_checked_run_source_cannot_bypass_independent_census(self):
        self.attach()
        extra=self.root/'never-read.txt'; extra.write_text('Another experiment, not in discovery session')
        self.protocol['scope']['source_ids'].append('extra')
        self.evidence['sources'].append({'id':'extra','state':'checked','reason':'Declared only',
            **self.pin(extra),'inventory':self.write_pin('extra-inventory.json',{
                'schema_version':'autonomous-target-inventory/1','source_id':'extra',
                'complete':True,'targets':[]})})
        with self.assertRaisesRegex(ValueError,'discovery source'):
            self.evaluate()
