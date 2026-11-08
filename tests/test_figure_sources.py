"""Real local-source packages, structural replay, and bounded failure behavior."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest import mock
import warnings
import zipfile
import zlib


POPPLER = all(shutil.which(x) for x in ('pdfinfo', 'pdfimages', 'pdftoppm', 'pdftotext'))
PNG = (b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' +
       struct.pack('>IIBBBBB', 2, 1, 8, 2, 0, 0, 0))


def docx(extra=()):
    content = '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
    root = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="main" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    body = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><w:body><w:p><w:r><w:t>Figure 2. Bars show SE.</w:t><a:blip r:embed="im1"/></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Panel A: control</w:t><a:blip r:embed="im1"/><a:blip r:link="outside"/></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'
    rels = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="im1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/><Relationship Id="outside" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" TargetMode="External" Target="https://invalid.example/unread.png"/></Relationships>'
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, payload in [('[Content_Types].xml', content), ('_rels/.rels', root),
                              ('word/document.xml', body), ('word/_rels/document.xml.rels', rels),
                              ('word/media/image1.png', PNG)] + list(extra):
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                archive.writestr(name, payload)
    return output.getvalue()


def pdf(jpeg=None):
    """Three physical pages: RGB+mask, vector only, optional genuine JPEG."""
    def stream(data, entries=b''):
        return b'<< /Length '+str(len(data)).encode()+b' '+entries+b' >>\nstream\n'+data+b'\nendstream'
    # Handcrafted xref/streams, so no report or scientific answer is a fixture dependency.
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R 4 0 R 5 0 R] /Count 3 >>']
    for content in (6, 7, 8):
        objects.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 160 120] /Resources << /Font << /F1 9 0 R >> /XObject << /Im1 10 0 R /Jpeg 12 0 R >> >> /Contents '+str(content).encode()+b' 0 R >>')
    objects += [stream(b'BT /F1 10 Tf 10 100 Td (Figure 1. Bars show SE.) Tj ET q 20 0 0 20 20 20 cm /Im1 Do Q'),
        stream(b'BT /F1 10 Tf 10 100 Td (Figure 1. Vector panel B.) Tj ET 0 0 1 RG 10 10 40 30 re S'),
        stream(b'BT /F1 10 Tf 10 100 Td (Figure 2. Native image.) Tj ET '+(b'q 20 0 0 20 20 20 cm /Jpeg Do Q' if jpeg else b'')),
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        stream(zlib.compress(b'\xff\x00\x00\x00\xff\x00'), b'/Type /XObject /Subtype /Image /Width 2 /Height 1 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /SMask 11 0 R'),
        stream(zlib.compress(b'\xff\x80'), b'/Type /XObject /Subtype /Image /Width 2 /Height 1 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode'),
        stream(jpeg or b'', b'/Type /XObject /Subtype /Image /Width 2 /Height 1 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode')]
    output = bytearray(b'%PDF-1.4\n'); offsets = [0]
    for index, body in enumerate(objects, 1):
        offsets.append(len(output)); output.extend(str(index).encode()+b' 0 obj\n'+body+b'\nendobj\n')
    start = len(output); output.extend(b'xref\n0 '+str(len(objects)+1).encode()+b'\n0000000000 65535 f \n')
    for offset in offsets[1:]: output.extend(('%010d 00000 n \n'%offset).encode())
    output.extend(b'trailer\n<< /Size '+str(len(objects)+1).encode()+b' /Root 1 0 R >>\nstartxref\n'+str(start).encode()+b'\n%%EOF\n')
    return bytes(output)


class FigureSourceTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('research_pipeline.figure_sources'),
                             'figure source image/text producer is not implemented')
        from research_pipeline import figure_sources
        self.api = figure_sources
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve(); self.inputs = self.root/'inputs'; self.inputs.mkdir()
        self.source = self.inputs/'paper.docx'; self.source.write_bytes(docx())

    def prepare(self, name='package', **options):
        path = self.api.prepare(self.source, self.root/name, **options)
        self.assertIsInstance(path, Path)
        return path, json.loads(path.read_text())

    def repin(self, path, relative):
        data = json.loads(path.read_text()); body = (path.parent/relative).read_bytes()
        for pin in data['files']:
            if pin['path'] == relative: pin.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        path.write_text(json.dumps(data)); return data

    def test_docx_media_relationships_physical_body_and_table_anchors(self):
        path, data = self.prepare()
        self.assertEqual(data['schema_version'], 'figure-source-package@1')
        self.assertEqual(data['kind'], 'docx'); self.assertEqual(data['pages'], [])
        self.assertEqual(data['scope']['pages'], [])
        asset = data['assets'][0]
        self.assertEqual((path.parent/asset['path']).read_bytes(), PNG)
        self.assertEqual(asset['origin'], 'package_bytes'); self.assertEqual(asset['relationship_ids'], ['im1'])
        self.assertEqual([b['text'] for b in data['blocks']], ['Figure 2. Bars show SE.', 'Panel A: control'])
        self.assertIn('/tbl[1]/tr[1]/tc[1]/p[1]', data['blocks'][1]['locator']['path'])
        self.assertEqual(data['blocks'][0]['asset_refs'], [asset['asset_id']])
        self.assertEqual(data['blocks'][1]['relationship_refs'][1]['mode'], 'External')
        self.assertIsNone(data['blocks'][1]['page'])
        self.assertEqual(data, self.api.validate(path))

    def test_replay_after_move_without_original_or_subprocess(self):
        path, data = self.prepare(); moved = self.root/'moved'; shutil.move(path.parent, moved)
        self.source.unlink()
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('offline replay executed a process')):
            self.assertEqual(self.api.validate(moved/'manifest.json'), data)

    def test_docx_repin_changed_text_media_and_relationship_is_rejected(self):
        for kind in ('text', 'media', 'relationship'):
            with self.subTest(kind=kind):
                path, data = self.prepare(kind)
                if kind == 'text': data['blocks'][0]['text'] = 'invented result'
                elif kind == 'relationship': data['assets'][0]['relationship_ids'] = ['other']
                else:
                    relative = data['assets'][0]['path']; (path.parent/relative).write_bytes(b'changed')
                    self.repin(path, relative); data = json.loads(path.read_text())
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError): self.api.validate(path)

    def test_exact_closure_rejects_extra_file_empty_directory_and_symlink(self):
        path, _ = self.prepare()
        for name, directory in [('extra', False), ('empty', True)]:
            extra = path.parent/name; extra.mkdir() if directory else extra.write_text('x')
            with self.assertRaises(ValueError): self.api.validate(path)
            extra.rmdir() if directory else extra.unlink()
        (path.parent/'link').symlink_to(self.source)
        with self.assertRaises(ValueError): self.api.validate(path)

    def test_rejects_overwrite_nested_source_output_and_symlink(self):
        self.prepare()
        for out in (self.root/'package', self.inputs/'nested'):
            with self.assertRaises(ValueError): self.api.prepare(self.source, out)
        linked = self.root/'linked.docx'; linked.symlink_to(self.source)
        with self.assertRaises(ValueError): self.api.prepare(linked, self.root/'linked-out')

    def test_bounded_unsafe_duplicate_and_corrupt_zip_fail_without_publication(self):
        for index, body in enumerate((docx([('../escape', b'x')]), docx([('word/media/image1.png', b'x')]), b'PKbroken')):
            self.source.write_bytes(body); target = self.root/('bad'+str(index))
            with self.assertRaises(ValueError): self.api.prepare(self.source, target)
            self.assertFalse(target.exists())
        self.source.write_bytes(docx())
        with mock.patch.object(self.api, 'MAX_BYTES', 100):
            with self.assertRaises(ValueError): self.api.prepare(self.source, self.root/'too-big')
        with mock.patch.dict(self.api.ZIP_LIMITS, max_total_bytes=100):
            with self.assertRaises(ValueError): self.api.prepare(self.source, self.root/'too-expanded')

    def test_typed_pages_dpi_and_docx_no_fake_pagination(self):
        for options in ({'pages':[True]}, {'pages':[0]}, {'pages':['1']}, {'pages':[1,1]}, {'pages':[]}, {'pages':[1]}, {'dpi':True}, {'dpi':0}, {'dpi':601}):
            with self.subTest(options=options), self.assertRaises(ValueError): self.prepare('invalid', **options)

    @unittest.skipUnless(POPPLER, 'requires actual optional installed Poppler tools')
    def test_real_pdf_decoded_images_masks_vector_fallback_and_page_text(self):
        self.source = self.inputs/'mixed.pdf'; self.source.write_bytes(pdf())
        path, data = self.prepare(pages=[1,2], dpi=72)
        self.assertEqual(data['scope']['pages'], [1,2])
        self.assertEqual([p['page'] for p in data['pages']], [1,2])
        self.assertTrue(all((path.parent/p['render']).is_file() for p in data['pages']))
        self.assertTrue(any(a['origin']=='decoded' for a in data['assets']))
        self.assertTrue(any(a['type']=='smask' for a in data['assets']))
        self.assertFalse(any(a['kind']=='embedded_raster' and a['page']==2 for a in data['assets']))
        self.assertIn('Figure 1. Vector panel B.', [b['text'] for b in data['blocks']])
        self.assertTrue(all(b['bbox'] and b['page'] in (1,2) for b in data['blocks']))
        self.assertTrue((path.parent/data['pages'][0]['image_list']).read_text().startswith('page'))
        self.assertEqual(self.api.validate(path), data)

    @unittest.skipUnless(POPPLER and importlib.util.find_spec('PIL'), 'requires actual optional Poppler and Pillow')
    def test_native_jpeg_bytes_are_preserved_and_scoped_same_figure_pages_separate(self):
        from PIL import Image
        output = io.BytesIO(); Image.new('RGB', (2,1), 'red').save(output, 'JPEG'); original = output.getvalue()
        self.source = self.inputs/'native.pdf'; self.source.write_bytes(pdf(original))
        path, data = self.prepare(pages=[1,3], dpi=72)
        native = [a for a in data['assets'] if a['origin']=='native']
        self.assertEqual(len(native), 1)
        self.assertEqual((path.parent/native[0]['path']).read_bytes(), original)
        self.assertEqual(native[0]['encoding'], 'jpeg'); self.assertEqual(native[0]['page'], 3)
        self.assertEqual(self.api.validate(path), data)

    @unittest.skipUnless(POPPLER, 'requires actual optional installed Poppler tools')
    def test_pdf_repin_block_bbox_page_size_and_asset_identity_rejected(self):
        self.source = self.inputs/'mixed.pdf'; self.source.write_bytes(pdf())
        path, data = self.prepare(pages=[1], dpi=72)
        for mutate in (lambda d: d['blocks'][0].update(text='invented'),
                       lambda d: d['blocks'][0].update(bbox=[0,0,1,1]),
                       lambda d: d['pages'][0].update(width=999),
                       lambda d: d['assets'][-1].update(object_id='999 0')):
            bad = copy.deepcopy(data); mutate(bad); path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError): self.api.validate(path)
        path.write_text(json.dumps(data))
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('replay must not execute tools')):
            self.assertEqual(self.api.validate(path), data)

    @unittest.skipUnless(POPPLER, 'requires actual optional installed Poppler tools')
    def test_missing_backend_bad_pages_and_pixel_budget_fail_atomically(self):
        self.source = self.inputs/'mixed.pdf'; self.source.write_bytes(pdf())
        with mock.patch.object(self.api.shutil, 'which', return_value=None):
            with self.assertRaisesRegex(ValueError, 'unavailable'): self.prepare('missing')
        self.assertFalse((self.root/'missing').exists())
        with self.assertRaises(ValueError): self.prepare('bad-page', pages=[4])
        with mock.patch.object(self.api, 'MAX_PIXELS', 10):
            with self.assertRaises(ValueError): self.prepare('pixel-budget', pages=[1], dpi=72)
        self.assertFalse((self.root/'pixel-budget').exists())

    def test_unsupported_source_explicitly_rejected(self):
        self.source = self.inputs/'legacy.doc'; self.source.write_bytes(bytes.fromhex('d0cf11e0a1b11ae1'))
        with self.assertRaisesRegex(ValueError, 'PDF or DOCX'): self.prepare()

    @unittest.skipUnless(POPPLER, 'requires actual optional installed Poppler tools')
    def test_replay_rejects_boolean_page_bounds_and_forged_saved_command(self):
        self.source = self.inputs/'mixed.pdf'; self.source.write_bytes(pdf())
        path, data = self.prepare(pages=[1], dpi=72)
        bad = copy.deepcopy(data); bad['blocks'][0]['page'] = True
        path.write_text(json.dumps(bad))
        with self.assertRaises(ValueError): self.api.validate(path)
        path.write_text(json.dumps(data))
        provenance = path.parent/'provenance/tools.json'
        receipt = json.loads(provenance.read_text()); receipt['runs'][1]['argv'][1] = '--wrong-page'
        provenance.write_text(json.dumps(receipt)); self.repin(path,'provenance/tools.json')
        with self.assertRaises(ValueError): self.api.validate(path)

    @unittest.skipUnless(POPPLER and importlib.util.find_spec('PIL'), 'requires actual optional Poppler and Pillow')
    def test_native_image_repin_rejected_when_direct_source_stream_derivable(self):
        from PIL import Image
        def jpeg(color):
            buffer = io.BytesIO(); Image.new('RGB',(2,1),color).save(buffer,'JPEG'); return buffer.getvalue()
        self.source = self.inputs/'native.pdf'; self.source.write_bytes(pdf(jpeg('red')))
        path,data = self.prepare(pages=[3],dpi=72)
        native = next(a for a in data['assets'] if a['origin']=='native')
        (path.parent/native['path']).write_bytes(jpeg('blue')); self.repin(path,native['path'])
        with self.assertRaises(ValueError): self.api.validate(path)

    @unittest.skipUnless(POPPLER, 'requires actual optional installed Poppler tools')
    def test_processor_failure_never_publishes_partial_package(self):
        self.source = self.inputs/'mixed.pdf'; self.source.write_bytes(pdf())
        original = self.api._run
        def fail_extraction(argv,stage,deadline):
            if '-png' in argv and '-jp2' in argv:
                raise ValueError('processor failed after text inventory')
            return original(argv,stage,deadline)
        with mock.patch.object(self.api,'_run',side_effect=fail_extraction):
            with self.assertRaisesRegex(ValueError,'processor failed'): self.prepare('partial',pages=[1],dpi=72)
        self.assertFalse((self.root/'partial').exists())

    @unittest.skipUnless(POPPLER, 'requires actual optional installed Poppler tools')
    def test_invalid_xml_control_is_retained_raw_replaced_explicitly_and_replayed(self):
        self.source = self.inputs/'mixed.pdf'; self.source.write_bytes(pdf())
        original = self.api._run
        def malformed_output(argv,stage,deadline):
            result = original(argv,stage,deadline)
            if '-bbox-layout' in argv:
                output = Path(argv[-1]); output.write_bytes(output.read_bytes().replace(b'Bars',b'Bars\x14'))
            return result
        with mock.patch.object(self.api,'_run',side_effect=malformed_output):
            try: path,data = self.prepare('control',pages=[1],dpi=72)
            except ValueError as exc:
                self.fail('Source producer must preserve malformed control as explicit replacement: '+str(exc))
        self.assertIn(b'Bars\x14',(path.parent/data['pages'][0]['text']).read_bytes())
        self.assertIn('Bars\ufffd',data['blocks'][0]['text'])
        self.assertEqual(data['pages'][0]['text_status'],'text_available_with_replacement')
        self.assertEqual(data['pages'][0]['text_diagnostics']['xml_control_replacements'],1)
        self.assertEqual(self.api.validate(path),data)


if __name__ == '__main__': unittest.main()
