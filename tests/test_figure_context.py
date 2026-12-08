"""Source-first semantic declarations; real DOCX producer and offline replay."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import struct
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
import zlib

try:
    from PIL import Image
except ImportError:
    Image = None

MODULE = Path(__file__).resolve().parents[1] / 'research_pipeline/figure_context.py'



def label_png():
    """A bounded actual RGB fixture: visible bitmap glyphs A, B and g."""
    glyphs=('01110/10001/10001/11111/10001/10001/10001',
            '11110/10001/10001/11110/10001/10001/11110',
            '00000/01111/10001/10001/01111/00001/11110')
    width,height=54,21
    pixels=bytearray(b'\xff'*(width*height*3))
    for i,glyph in enumerate(glyphs):
        for y,line in enumerate(glyph.split('/')):
            for x,bit in enumerate(line):
                if bit=='1':
                    for dy in range(3):
                        for dx in range(3):
                            at=((y*3+dy)*width+i*18+x*3+dx)*3
                            pixels[at:at+3]=b'\0\0\0'
    def chunk(kind,body):
        return struct.pack('>I',len(body))+kind+body+struct.pack('>I',zlib.crc32(kind+body)&0xffffffff)
    raw=b''.join(b'\0'+pixels[y*width*3:(y+1)*width*3] for y in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')

class AvailabilityTest(unittest.TestCase):
    def test_context_module_is_implemented(self):
        self.assertTrue(MODULE.is_file(), 'figure_context module is not implemented')


@unittest.skipUnless(MODULE.is_file(), 'first RED records missing implementation')
class ContextTest(unittest.TestCase):
    def setUp(self):
        from research_pipeline import figure_context, figure_sources
        self.context, self.sources = figure_context, figure_sources
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.inputs=self.root/'inputs';self.inputs.mkdir()
        doc = self.inputs / 'paper.docx'
        with zipfile.ZipFile(doc, 'w') as z:
            z.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="main" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            z.writestr('word/_rels/document.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="im1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/></Relationships>')
            z.writestr('word/media/image1.png',label_png())
            z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><w:body><w:p><w:r><w:t>Figure 1a. Control then Treatment; biomass (g); mean ± SEM.</w:t><a:blip r:embed="im1"/></w:r></w:p><w:p><w:r><w:t>Figure 2b. Soil carbon; median; error type not reported.</w:t></w:r></w:p></w:body></w:document>')
        self.package = self.sources.prepare(doc, self.root / 'source')
        self.manifest = self.sources.validate(self.package)
        self.sid = self.manifest['source']['id']
        self.blocks = self.manifest['blocks']

    def reading(self, role='visual'):
        evidence = [{'source_id': self.sid, 'block_id': self.blocks[0]['id'], 'start':0, 'end':len(self.blocks[0]['text']), 'quote': self.blocks[0]['text']}]
        def field(value):
            return {'status': 'reported', 'value': value, 'evidence': copy.deepcopy(evidence)}
        return {'schema_version':'figure-context-reading@1', 'role':role, 'actor':role+'-actual-agent',
                'source_only':True, 'human_reviewed':False, 'analysis_ready':False,
                'scope':[{'source_id':self.sid,'pages':[], 'assets':[a['id'] for a in self.manifest['assets']], 'blocks':[b['id'] for b in self.blocks]}],
                'panels':[{'source_id':self.sid,'figure':'Figure 1','panel':'a','visual_refs':[{'source_id':self.sid,'page':None,'asset_id':self.manifest['assets'][0]['id'],'crop':None}] if role=='visual' else [],
                           'fields':{'group_order':field(['Control','Treatment']), 'outcome':field('biomass'),
                                     'unit':field('g'), 'centre_statistic':field('mean'), 'error_type':field('SEM')}}]}

    def seal(self, reading, name):
        path = self.root / (name+'.json')
        path.write_text(json.dumps(reading), encoding='utf-8')
        return self.context.seal(path, [self.package], self.root / name)

    def repin(self, manifest):
        from research_pipeline import review_support as io
        data = json.loads(manifest.read_text())
        data['files'] = [io.pin(manifest.parent,p['path']) for p in data['files']]
        key = 'seal_id' if data['schema_version'] == 'figure-context-seal@1' else 'comparison_id'
        data.pop(key)
        data[key] = io.fingerprint(data)
        io.write_json(manifest,data)


    def image_reading(self, role='visual'):
        reading=self.reading(role)
        reading['scope'][0]['blocks']=[]
        panel=reading['panels'][0]
        panel['fields']={name:{'status':'unknown','value':None,'evidence':[]} for name in self.context.FIELDS}
        image={'source_id':self.sid,'asset_id':self.manifest['assets'][0]['id'],
               'crop':[0.0,0.0,1.0,1.0],'note':'Visible glyphs A and B occur left to right; the final glyph is g.'}
        panel['fields']['group_order']={'status':'reported','value':['A','B'],'evidence':[copy.deepcopy(image)]}
        panel['fields']['unit']={'status':'reported','value':'g','evidence':[copy.deepcopy(image)]}
        return reading

    @unittest.skipUnless(Image is not None, 'Pillow needed to decode image evidence')
    def test_visual_only_evidence_retained_compared_and_moved_without_fabricated_quotes(self):
        visual=self.image_reading()
        # Labels A/B exist in the raster, not the actual retained DOCX text blocks.
        self.assertFalse(any('glyph' in b['text'] for b in self.blocks))
        v=self.seal(visual,'image-v');t=self.seal(self.reading('text'),'text-t')
        out=self.context.compare(v,t,self.root/'image-cmp')
        result=self.context.validate(out)
        unit=next(r for r in result['records'] if r['field']=='unit')
        self.assertEqual(unit['status'],'agreed')
        self.assertEqual(unit['visual']['evidence'],visual['panels'][0]['fields']['unit']['evidence'])
        group=next(r for r in result['records'] if r['field']=='group_order')
        self.assertEqual(group['status'],'conflict')
        report=(out.parent/'report.md').read_text()
        self.assertIn('visual observation',report)
        self.assertIn('Visible glyphs A and B',report)
        self.assertIn('normalized crop',report)
        self.assertIn('Unicode',report)
        self.assertNotIn('quote',unit['visual']['evidence'][0])
        moved=self.root/'image-moved';shutil.copytree(out.parent,moved)
        for folder in ('source','image-v','text-t','image-cmp'):shutil.rmtree(self.root/folder)
        shutil.rmtree(self.inputs)
        self.assertEqual(self.context.validate(moved/'manifest.json')['summary'],result['summary'])

    @unittest.skipUnless(Image is not None, 'Pillow needed to decode image evidence')
    def test_text_first_reader_may_declare_actual_scoped_image_evidence(self):
        reading=self.image_reading('text')
        result=self.context.validate(self.seal(reading,'text-image'))
        self.assertEqual(result['role'],'text')

    def test_visual_evidence_rejects_unknown_unread_nonfinite_or_mixed_references(self):
        changes=[lambda e,r:e.update(asset_id='missing-asset'),
                 lambda e,r:r['scope'][0].update(assets=[],blocks=[self.blocks[0]['id']]),
                 lambda e,r:e.update(crop=None),lambda e,r:e.update(crop=[0,0,0,1]),
                 lambda e,r:e.update(crop=[0,0,float('nan'),1]),
                 lambda e,r:e.update(crop=[0,0,float('inf'),1]),
                 lambda e,r:e.update(crop=[False,0,1,1]),lambda e,r:e.update(note=''),
                 lambda e,r:e.update(quote='made-up image quote')]
        for i,change in enumerate(changes):
            with self.subTest(i=i):
                reading=self.image_reading('text');e=reading['panels'][0]['fields']['unit']['evidence'][0]
                change(e,reading)
                with self.assertRaises(ValueError):self.seal(reading,'bad-image'+str(i))
                self.assertFalse((self.root/('bad-image'+str(i))).exists())

    def test_opaque_wmf_asset_cannot_be_used_for_decoded_visual_label_evidence(self):
        opaque=self.inputs/'opaque.docx'
        with zipfile.ZipFile(self.inputs/'paper.docx') as original, zipfile.ZipFile(opaque,'w') as modified:
            for info in original.infolist():modified.writestr(info,original.read(info.filename))
            modified.writestr('word/media/opaque.wmf',bytes.fromhex('d7cdc69a')+b'opaque-vector')
        package=self.sources.prepare(opaque,self.root/'opaque-source');manifest=self.sources.validate(package)
        sid=manifest['source']['id'];wmf=next(a for a in manifest['assets'] if a['encoding']=='wmf')
        reading=self.image_reading();reading['scope']=[{'source_id':sid,'pages':[],'blocks':[],'assets':[wmf['id']]}]
        panel=reading['panels'][0];panel['source_id']=sid
        panel['visual_refs']=[{'source_id':sid,'asset_id':wmf['id'],'page':None,'crop':None}]
        for field in panel['fields'].values():
            for e in field['evidence']:e.update(source_id=sid,asset_id=wmf['id'])
        path=self.root/'opaque-reading.json';path.write_text(json.dumps(reading))
        with self.assertRaises(ValueError):self.context.seal(path,[package],self.root/'opaque-seal')


    def test_opt_in_single_letter_panel_casefold_matches_21_not_two_without_rewriting_readings(self):
        v,t=self.reading(),self.reading('text')
        def panels(reading,labels):
            original=reading['panels'][0]
            reading['panels']=[]
            for label in labels:
                panel=copy.deepcopy(original);panel['panel']=label;reading['panels'].append(panel)
        panels(v,list('ABCDEFGHIJKLMNOPQRS')+['whole','overview'])
        panels(t,list('abcdefghijklmnopqrs')+['whole','overview']+['extra'+str(i) for i in range(8)])
        visual,text=self.seal(v,'case-v'),self.seal(t,'case-t')
        old=self.context.compare(visual,text,self.root/'case-literal')
        literal=self.context.validate(old)
        self.assertEqual(literal['summary']['panels'],48)
        self.assertEqual(literal['summary']['coverage']['shared'],2)
        self.assertFalse((old.parent/'matching.json').exists())
        self.assertNotIn('matching',literal)
        out=self.context.compare(visual,text,self.root/'case-fold',panel_casefold=True)
        result=self.context.validate(out)
        self.assertEqual(result['summary']['panels'],29)
        self.assertEqual(result['summary']['coverage'],{'shared':21,'text_only':8})
        self.assertEqual(result['summary']['field_statuses'],{'agreed':105,'incomparable':40})
        aliases=[r for r in result['records'] if r['field']=='__identity__']
        self.assertEqual(len(aliases),19)
        self.assertEqual(aliases[0]['status'],'panel_casefold_match')
        self.assertEqual(aliases[0]['visual'],{'figure':'Figure 1','panel':'A'})
        self.assertEqual(aliases[0]['text'],{'figure':'Figure 1','panel':'a'})
        self.assertEqual(json.loads((out.parent/'visual/reading.original.json').read_text()),v)
        self.assertEqual(json.loads((out.parent/'text/reading.original.json').read_text()),t)
        self.assertEqual(json.loads((out.parent/'matching.json').read_text()),{'panel_casefold':True})
        self.assertIn('panel_casefold_match',(out.parent/'report.md').read_text())
        self.assertIn('matching.json',(out.parent/'report.md').read_text())
        moved=self.root/'case-moved';shutil.copytree(out.parent,moved)
        for folder in ('source','case-v','case-t','case-literal','case-fold'):shutil.rmtree(self.root/folder)
        shutil.rmtree(self.inputs)
        self.assertEqual(self.context.validate(moved/'manifest.json')['summary'],result['summary'])

    def test_casefold_rejects_within_reading_collision_and_repin_of_matching(self):
        v,t=self.reading(),self.reading('text')
        v['panels'][0]['panel']='A';other=copy.deepcopy(v['panels'][0]);other['panel']='a';v['panels'].append(other)
        visual,text=self.seal(v,'collision-v'),self.seal(t,'collision-t')
        with self.assertRaises(ValueError):self.context.compare(visual,text,self.root/'collision',panel_casefold=True)
        # Raw literal keys remain valid in the default mode.
        self.context.compare(visual,text,self.root/'literal')
        v=self.reading();v['panels'][0]['panel']='A';visual=self.seal(v,'single-v')
        out=self.context.compare(visual,text,self.root/'fold',panel_casefold=True)
        config=out.parent/'matching.json'
        for value in ({'panel_casefold':False},{'panel_casefold':True,'aliases':{}},{'panel_casefold':1}):
            config.write_text(json.dumps(value));self.repin(out)
            with self.assertRaises(ValueError):self.context.validate(out)
        config.write_text(json.dumps({'panel_casefold':True}));self.repin(out)
        self.context.validate(out)


    @unittest.skipUnless(Image is not None, 'Pillow needed to decode image evidence')
    def test_visual_evidence_rejects_header_only_png_and_jpeg_without_publication(self):
        headers=[label_png()[:29], b'\xff\xd8\xff\xc0'+struct.pack('>H',17)+b'\x08'+struct.pack('>HH',1,1)+b'\x03'+b'\x01\x11\x00\x02\x11\x00\x03\x11\x00']
        for index,body in enumerate(headers):
            with self.subTest(format=index):
                source=self.inputs/('truncated'+str(index)+'.docx')
                with zipfile.ZipFile(self.inputs/'paper.docx') as original, zipfile.ZipFile(source,'w') as modified:
                    for info in original.infolist():
                        modified.writestr(info,body if info.filename=='word/media/image1.png' else original.read(info.filename))
                package=self.sources.prepare(source,self.root/('truncated-source'+str(index)))
                manifest=self.sources.validate(package);asset=manifest['assets'][0];sid=manifest['source']['id']
                self.assertGreater(asset['width'],0)
                reading=self.image_reading();reading['scope']=[{'source_id':sid,'pages':[],'blocks':[],'assets':[asset['id']]}]
                panel=reading['panels'][0];panel['source_id']=sid
                panel['visual_refs'][0].update(source_id=sid,asset_id=asset['id'])
                for field in panel['fields'].values():
                    for evidence in field['evidence']:evidence.update(source_id=sid,asset_id=asset['id'])
                path=self.root/('truncated-reading'+str(index)+'.json');path.write_text(json.dumps(reading))
                out=self.root/('truncated-seal'+str(index))
                with self.assertRaisesRegex(ValueError,'decode|decodable'):
                    self.context.seal(path,[package],out)
                self.assertFalse(out.exists())

    def test_pillow_is_conditional_and_missing_codec_does_not_publish(self):
        with mock.patch.dict(sys.modules,{'PIL':None,'PIL.Image':None}):
            ordinary=self.seal(self.reading(),'text-evidence-without-pillow')
            self.context.validate(ordinary)
            with self.assertRaisesRegex(ValueError,'Pillow'):
                self.seal(self.image_reading(),'image-without-pillow')
            self.assertFalse((self.root/'image-without-pillow').exists())

    def test_missing_pillow_refuses_image_semantic_seal_for_either_reader(self):
        # Run even without Pillow: encoded fixtures do not require a decoder to
        # prepare, but neither reader may publish a seal from undecoded pixels.
        with mock.patch.dict(sys.modules, {'PIL': None, 'PIL.Image': None}):
            for role in ('visual', 'text'):
                with self.subTest(role=role):
                    name = 'missing-decoder-' + role
                    with self.assertRaisesRegex(ValueError, 'Pillow'):
                        self.seal(self.image_reading(role), name)
                    self.assertFalse((self.root / name).exists())

    def test_source_bound_both_complete_readings_and_standalone_report(self):
        v, t = self.reading(), self.reading('text')
        visual, text = self.seal(v,'visual'), self.seal(t,'text')
        out = self.context.compare(visual,text,self.root/'comparison')
        result = self.context.validate(out)
        self.assertEqual(result['summary']['field_statuses'], {'agreed':5})
        self.assertEqual(json.loads((out.parent/'visual/reading.original.json').read_text()),v)
        self.assertEqual(json.loads((out.parent/'text/reading.original.json').read_text()),t)
        report=(out.parent/'report.md').read_text()
        self.assertIn('Control',report)
        self.assertIn('reading.original.json',report)
        self.assertIn('source.docx',report)
        self.assertIn('unreviewed',report)
        self.assertIn(self.manifest['assets'][0]['path'],report)
        self.assertTrue((out.parent/'comparison.csv').is_file())
        with self.assertRaises(ValueError):
            self.context.compare(visual,text,self.root/'comparison')

    def test_coverage_unknown_conflict_and_order_are_not_filled(self):
        v,t=self.reading(),self.reading('text')
        t['panels'][0]['fields']['group_order']['value'].reverse()
        for reading in (v,t):
            reading['panels'][0]['fields']['error_type']={'status':'unknown','value':None,'evidence':[]}
        t['panels'][0]['fields']['unit']={'status':'unknown','value':None,'evidence':[]}
        extra=copy.deepcopy(v['panels'][0]);extra['figure']='Figure 2';extra['panel']='b'
        v['panels'].append(extra)
        out=self.context.compare(self.seal(v,'v'),self.seal(t,'t'),self.root/'cmp')
        result=self.context.validate(out)
        statuses={r['field']:r['status'] for r in result['records'] if r['figure']=='Figure 1'}
        self.assertEqual(statuses['group_order'],'conflict')
        self.assertEqual(statuses['error_type'],'both_unknown')
        self.assertEqual(statuses['unit'],'one_unknown')
        self.assertTrue(any(r['status']=='visual_only' for r in result['records']))

    def test_rejects_semantic_schema_bad_quotes_scope_duplicate_and_promotion(self):
        changes=[lambda r:r.update(human_reviewed=True),lambda r:r.update(source_only=False),
                 lambda r:r.update(actor=''),lambda r:r['scope'][0].update(source_id=[]),
                 lambda r:r['panels'][0]['visual_refs'][0].update(asset_id=[]),
                 lambda r:r['panels'][0]['fields']['unit']['evidence'][0].update(block_id=[]),lambda r:r['panels'][0].update(visual_refs=[]),lambda r:r['panels'].append(copy.deepcopy(r['panels'][0])),
                 lambda r:r['panels'][0]['fields']['unit']['evidence'][0].update(quote='not in source'),
                 lambda r:r['scope'][0].update(blocks=[]),
                 lambda r:r['panels'][0]['fields']['error_type'].update(value=3),
                 lambda r:r['panels'][0]['fields']['unit']['evidence'][0].update(start=True),
                 lambda r:r['panels'][0]['fields']['unit']['evidence'][0].update(start=-1),
                 lambda r:r['panels'][0]['fields']['unit']['evidence'][0].update(end=99999),
                 lambda r:r['panels'][0]['fields'].update(author_mean={'status':'reported','value':7,'evidence':[]}),
                 lambda r:r['panels'][0].update(visual_refs=[{'source_id':self.sid,'page':1,'asset_id':None,'crop':None}])]
        for i,change in enumerate(changes):
            with self.subTest(i=i):
                r=self.reading();change(r)
                with self.assertRaises(ValueError):self.seal(r,'bad'+str(i))
                self.assertFalse((self.root/('bad'+str(i))).exists())

    def test_closed_replay_rejects_tamper_extra_and_repin(self):
        visual=self.seal(self.reading(),'v');text=self.seal(self.reading('text'),'t')
        out=self.context.compare(visual,text,self.root/'cmp')
        report=out.parent/'report.md';original=report.read_bytes()
        report.write_text('fabricated agreement')
        self.repin(out)
        with self.assertRaises(ValueError):self.context.validate(out)
        report.write_bytes(original);self.repin(out)
        self.context.validate(out)
        (out.parent/'extra.json').write_text('{}')
        with self.assertRaises(ValueError):self.context.validate(out)
        (out.parent/'extra.json').unlink()
        projection=visual.parent/'reading.json';data=json.loads(projection.read_text())
        data['panels'][0]['fields']['unit']['value']='kg'
        projection.write_text(json.dumps(data));self.repin(visual)
        with self.assertRaises(ValueError):self.context.validate(visual)

    def test_moved_replay_without_original_inputs_or_processes(self):
        visual=self.seal(self.reading(),'v');text=self.seal(self.reading('text'),'t')
        out=self.context.compare(visual,text,self.root/'cmp')
        moved=self.root/'moved';shutil.copytree(out.parent,moved)
        for name in ('source','v','t','cmp'):shutil.rmtree(self.root/name)
        (self.inputs/'paper.docx').unlink()
        script="import sys; from research_pipeline.figure_context import validate; sys.addaudithook(lambda e,a: (_ for _ in ()).throw(RuntimeError(e)) if e in ('subprocess.Popen','socket.connect','os.system') else None); r=validate(sys.argv[1]); assert r['summary']['panels']==1"
        subprocess.run([sys.executable,'-B','-c',script,str(moved/'manifest.json')],check=True)




    def test_empty_discovery_is_scoped_text_only_not_absence(self):
        visual=self.reading();visual['panels']=[]
        out=self.context.compare(self.seal(visual,'v'),self.seal(self.reading('text'),'t'),self.root/'cmp')
        result=self.context.validate(out)
        self.assertEqual(result['summary']['coverage'],{'text_only':1})
        self.assertEqual(result['summary']['field_statuses'],{'incomparable':5})
        self.assertEqual(len(result['read_scope']['visual']),1)

    def test_exact_quotes_are_not_semantic_applicability_proof(self):
        reading=self.reading()
        reading['panels'][0]['fields']['unit']['value']='kg'
        sealed=self.seal(reading,'unreviewed')
        result=self.context.validate(sealed)
        self.assertFalse(result['human_reviewed'])
        self.assertFalse(result['analysis_ready'])
        self.assertIn('not applicability', ' '.join(result['limitations']))

    def test_roles_and_different_sources_rejected_and_cli_validates(self):
        v=self.seal(self.reading(),'v');t=self.seal(self.reading('text'),'t')
        with self.assertRaises(ValueError):self.context.compare(t,v,self.root/'wrong-role')
        same=self.reading('text');same['actor']='visual-actual-agent'
        same_seal=self.seal(same,'same')
        with self.assertRaises(ValueError):self.context.compare(v,same_seal,self.root/'same-actor')
        process=subprocess.run([sys.executable,'-B','-m','research_pipeline.figure_context','validate',str(v)],capture_output=True,text=True)
        self.assertEqual(process.returncode,0,process.stderr)
        self.assertEqual(json.loads(process.stdout)['role'],'visual')
        with self.assertRaises(ValueError):self.context.validate(v,expected_id='wrong-external-pin')

    def test_multiple_source_identity_never_merges_same_figure(self):
        source2=self.inputs/'second.docx';shutil.copyfile(self.inputs/'paper.docx',source2)
        with zipfile.ZipFile(source2,'a') as z:z.writestr('custom.xml','different source identity')
        package2=self.sources.prepare(source2,self.root/'source2')
        m2=self.sources.validate(package2);sid2=m2['source']['id']
        def second(reading):
            reading['scope'].append({'source_id':sid2,'pages':[],'assets':[a['id'] for a in m2['assets']],'blocks':[b['id'] for b in m2['blocks']]})
            p=copy.deepcopy(reading['panels'][0]);p['source_id']=sid2
            for ref in p['visual_refs']:ref.update(source_id=sid2,asset_id=m2['assets'][0]['id'])
            for f in p['fields'].values():
                for e in f['evidence']:e['source_id']=sid2
            reading['panels'].append(p)
        paths=[]
        for role in ('visual','text'):
            r=self.reading(role);second(r);p=self.root/(role+'.json');p.write_text(json.dumps(r))
            paths.append(self.context.seal(p,[self.package,package2],self.root/role))
        out=self.context.compare(*paths,self.root/'cmp')
        self.assertEqual(self.context.validate(out)['summary']['panels'],2)


if __name__=='__main__':unittest.main()
