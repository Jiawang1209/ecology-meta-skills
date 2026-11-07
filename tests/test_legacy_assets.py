"""Bounded static legacy conversion, replay and isolated process controls."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import warnings
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from research_pipeline import legacy_assets as legacy
except ImportError:
    legacy = None

CFB = bytes.fromhex('d0cf11e0a1b11ae1')
PNG = b'\x89PNG\r\n\x1a\n' + b'png fixture'
EMF = struct.pack('<II', 1, 88) + b'\0'*32 + b' EMF' + b'\0'*44
WMF = bytes.fromhex('010009000003') + b'\0'*24


def docx(entries=()):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Appendix synthetic</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>ANOVA</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
        for name, body in entries:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning)
                z.writestr(name, body)
    return out.getvalue()


def pdf():
    # Genuine one-page PDF, including page tree, byte offsets and trailer.
    out=bytearray(b'%PDF-1.4\n')
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',
             b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
             b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] /Contents 4 0 R >>',
             b'<< /Length 0 >>\nstream\n\nendstream']
    offsets=[0]
    for index,body in enumerate(objects,1):
        offsets.append(len(out)); out.extend(str(index).encode()+b' 0 obj\n'+body+b'\nendobj\n')
    start=len(out); out.extend(b'xref\n0 5\n0000000000 65535 f \n')
    for offset in offsets[1:]: out.extend(('%010d 00000 n \n'%offset).encode())
    out.extend(b'trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n'+str(start).encode()+b'\n%%EOF\n')
    return bytes(out)


INVALID_PDF=b'%PDF-1.4\n/Type /Catalog\nxref\n/Root\nstartxref\n24\n%%EOF\n'


class LegacyAssetTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(legacy, 'legacy-assets adapter is missing')
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.inputs = self.root/'inputs'; self.inputs.mkdir()
        self.source = self.inputs/'original.doc'; self.source.write_bytes(CFB+b'synthetic source')
        self.converted = self.inputs/'converted.docx'
        self.converted.write_bytes(docx([('word/media/image1.wmf',EMF), ('word/media/image2.png',PNG), ('word/media/image3.wmf',WMF), ('word/media/image4.bin',b'unknown'), ('word/embeddings/object.bin',b'inert object')]))

    def inspect(self, name='result'):
        return legacy.inspect_converted_docx(self.source, self.converted, self.root/name, 'Synthetic declared conversion; authenticity not certified')

    def test_static_reading_media_identity_and_move_replay(self):
        result = self.inspect()
        self.assertEqual(result['schema_version'], 'legacy-assets@1')
        self.assertEqual([x['format'] for x in result['media']], ['emf','png','wmf','unknown'])
        self.assertFalse(result['human_reviewed']); self.assertFalse(result['meta_analysis_eligible'])
        self.assertIn('converted',result['pagination'])
        reading = json.loads((self.root/'result/reading.json').read_text())
        self.assertEqual(reading['tables'][0]['rows'][0]['cells'][0]['text'], 'ANOVA')
        self.assertIn('word/embeddings/object.bin', [x['member'] for x in result['package_members']])
        shutil.move(self.root/'result', self.root/'moved')
        self.source.unlink(); self.converted.unlink()
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('must never run converter')):
            self.assertEqual(legacy.validate_legacy(self.root/'moved/legacy.json')['status'], 'recovered')

    def test_replay_rejects_repinning_changed_reading_or_media(self):
        for relative, payload in [('reading.json', b'{}'), ('media/0001.emf', b'changed')]:
            with self.subTest(relative=relative):
                self.inspect('r'+str(len(payload)))
                base=self.root/('r'+str(len(payload)))
                (base/relative).write_bytes(payload)
                data=json.loads((base/'legacy.json').read_text())
                for pin in data['files']:
                    if pin['path']==relative:
                        pin.update(bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
                (base/'legacy.json').write_text(json.dumps(data))
                with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')

    def test_replay_rejects_extra_or_symlink_files(self):
        self.inspect()
        base=self.root/'result'; (base/'extra').write_text('x')
        with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')
        (base/'extra').unlink(); (base/'reading.json').unlink(); (base/'reading.json').symlink_to(self.converted)
        with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')

    def test_source_magic_size_and_protected_output_paths(self):
        self.source.write_bytes(b'PK not legacy DOC')
        with self.assertRaises(ValueError): self.inspect()
        self.source.write_bytes(CFB+b'x')
        with mock.patch.object(legacy, 'MAX_BYTES', 8):
            with self.assertRaises(ValueError): self.inspect()
        with self.assertRaises(ValueError): self.inspect('inputs/nested')
        self.inspect()
        with self.assertRaises(ValueError): self.inspect()
        linked=self.root/'linked.doc'; linked.symlink_to(self.source)
        with self.assertRaises(ValueError): legacy.inspect_converted_docx(linked,self.converted,self.root/'linked-out','note')

    def test_invalid_archive_paths_duplicate_ratio_and_member_limit(self):
        variants = [[('../bad',b'x')], [('word/media/x',b'x'),('word/media/x',b'y')], [('word/media/'+'x'*5,b'x'*500)]]
        for i, entries in enumerate(variants):
            with self.subTest(i=i):
                self.converted.write_bytes(docx(entries))
                patch=mock.patch.dict(legacy.ZIP_LIMITS, max_member_bytes=400) if i==2 else mock.patch.dict(legacy.ZIP_LIMITS)
                with patch, self.assertRaises(ValueError): self.inspect('bad'+str(i))
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z: z.writestr('word/document.xml',b'x'*100000)
        self.converted.write_bytes(buf.getvalue())
        with self.assertRaises(ValueError): self.inspect('ratio')

    def test_unavailable_backend_retains_explicit_replayable_failure(self):
        result=legacy.recover_legacy_doc(self.source,self.root/'missing',converter=self.root/'not-installed')
        self.assertEqual(result['status'],'backend_unavailable')
        self.assertEqual(legacy.validate_legacy(self.root/'missing/legacy.json')['media'],[])
        self.assertTrue((self.root/'missing/source.doc').exists())

    def helper(self, body):
        path=self.root/'converter'
        path.write_text('#!'+sys.executable+'\n'+body)
        path.chmod(0o700)
        return path

    def success_converter(self, pdf_body=None):
        fixture=self.root/'fixture.docx'; fixture.write_bytes(self.converted.read_bytes())
        pdf_fixture=self.root/'fixture.pdf'; pdf_fixture.write_bytes(pdf() if pdf_body is None else pdf_body)
        return self.helper('import pathlib,sys,shutil\nif "--version" in sys.argv: print("fake converter 1"); sys.exit(0)\nfmt=sys.argv[sys.argv.index("--convert-to")+1]; out=pathlib.Path(sys.argv[sys.argv.index("--outdir")+1]); out.mkdir(exist_ok=True)\nshutil.copyfile('+repr(str(fixture))+ ' if fmt=="docx" else '+repr(str(pdf_fixture))+',out/("source."+fmt))\n')

    def repin(self, base, relative):
        data=json.loads((base/'legacy.json').read_text()); path=base/relative
        for pin in data['files']:
            if pin['path']==relative: pin.update(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        (base/'legacy.json').write_text(json.dumps(data))

    def test_mandatory_docx_metadata_is_xml_and_identifies_the_main_document(self):
        body=self.converted.read_bytes()
        variants=[('[Content_Types].xml',b'NOT XML'),
                  ('[Content_Types].xml',b'<Wrong xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'),
                  ('[Content_Types].xml',b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'),
                  ('_rels/.rels',None),('_rels/.rels',b'NOT XML'),
                  ('_rels/.rels',b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="other.xml"/></Relationships>')]
        for index,(name,replacement) in enumerate(variants):
            with self.subTest(index=index):
                output=io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(body)) as source, zipfile.ZipFile(output,'w') as target:
                    for member in source.infolist():
                        if member.filename!=name: target.writestr(member,source.read(member))
                        elif replacement is not None: target.writestr(member,replacement)
                self.converted.write_bytes(output.getvalue())
                with self.assertRaises(ValueError): self.inspect('metadata-'+str(index))

    def test_corrupt_deflate_retains_replayable_failed_conversion(self):
        compressed=io.BytesIO()
        with zipfile.ZipFile(self.converted) as source, zipfile.ZipFile(compressed,'w',compression=zipfile.ZIP_DEFLATED) as target:
            for member in source.infolist(): target.writestr(member.filename,source.read(member))
        payload=bytearray(compressed.getvalue())
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            offset=archive.getinfo('word/media/image1.wmf').header_offset
        name_size,extra_size=struct.unpack_from('<HH',payload,offset+26)
        payload[offset+30+name_size+extra_size]=7  # forbidden raw-DEFLATE block type
        self.converted.write_bytes(payload)
        helper=self.success_converter()
        result=legacy.recover_legacy_doc(self.source,self.root/'corrupt-deflate',converter=helper)
        self.assertEqual(result['status'],'conversion_failed')
        self.assertIn('Invalid DOCX package',result['error'])
        base=self.root/'corrupt-deflate'
        self.assertEqual((base/'source.doc').read_bytes(),self.source.read_bytes())
        conversion=json.loads((base/'conversion.json').read_text())
        self.assertEqual(len(conversion['runs']),2)
        self.assertEqual(conversion['runs'][-1]['returncode'],0)
        self.assertEqual(legacy.validate_legacy(base/'legacy.json')['status'],'conversion_failed')

    def test_marker_only_fake_pdf_rejected(self):
        with self.assertRaises(ValueError): legacy._pdf(INVALID_PDF)

    @unittest.skipUnless(shutil.which('pdfinfo'), 'optional installed pdfinfo required for successful PDF reading')
    def test_fake_pdf_cannot_be_recovered_or_replayed_after_repin(self):
        helper=self.success_converter(INVALID_PDF)
        result=legacy.recover_legacy_doc(self.source,self.root/'invalid-pdf',converter=helper)
        self.assertEqual(result['status'],'conversion_failed')
        helper=self.success_converter()
        legacy.recover_legacy_doc(self.source,self.root/'valid-pdf',converter=helper)
        base=self.root/'valid-pdf'; (base/'converted.pdf').write_bytes(INVALID_PDF); self.repin(base,'converted.pdf')
        with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')

    def test_missing_current_pdf_reader_is_explicit_failure(self):
        helper=self.success_converter()
        with mock.patch.object(legacy.shutil,'which',return_value=None):
            with self.assertRaisesRegex(ValueError,'pdfinfo'): legacy._pdf(pdf())
            result=legacy.recover_legacy_doc(self.source,self.root/'no-pdf-reader',converter=helper)
        self.assertEqual(result['status'],'conversion_failed')
        self.assertIn('pdfinfo',result['error'])
        self.assertEqual(legacy.validate_legacy(self.root/'no-pdf-reader/legacy.json')['status'],'conversion_failed')

    @unittest.skipUnless(shutil.which('pdfinfo'), 'optional installed pdfinfo required for successful PDF reading')
    def test_removed_successful_converter_version_rejected_after_repin(self):
        helper=self.success_converter()
        legacy.recover_legacy_doc(self.source,self.root/'versioned',converter=helper)
        base=self.root/'versioned'; path=base/'conversion.json'
        conversion=json.loads(path.read_text()); del conversion['tool']['version']
        path.write_text(json.dumps(conversion)); self.repin(base,'conversion.json')
        with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')

    def test_replay_rejects_repinning_source_header_and_empty_extra_directory(self):
        self.inspect()
        base=self.root/'result'
        (base/'empty-extra').mkdir()
        with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')
        (base/'empty-extra').rmdir()
        payload=b'not a DOC'
        (base/'source.doc').write_bytes(payload)
        data=json.loads((base/'legacy.json').read_text())
        for pin in data['files']:
            if pin['path']=='source.doc': pin.update(bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
        (base/'legacy.json').write_text(json.dumps(data))
        with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')

    def test_process_output_cap_and_failure_cli_status(self):
        helper=self.helper('print("x"*2000000)\n')
        with mock.patch.object(legacy,'MAX_PROCESS_BYTES',4096):
            result=legacy.recover_legacy_doc(self.source,self.root/'noisy',converter=helper)
        self.assertEqual(result['status'],'conversion_failed')
        runs=json.loads((self.root/'noisy/conversion.json').read_text())['runs']
        self.assertLessEqual(len(runs[0]['stdout'].encode()),4096)
        self.assertEqual(runs[0]['failure'],'process output limit')
        command=[sys.executable,'-m','research_pipeline.legacy_assets']
        failed=subprocess.run(command+['recover',str(self.source),'--out',str(self.root/'cli'),'--converter',str(self.root/'missing')],capture_output=True,text=True,cwd=ROOT)
        self.assertEqual(failed.returncode,1)
        self.assertFalse(json.loads(failed.stdout)['recovered'])
        valid=subprocess.run(command+['validate',str(self.root/'cli/legacy.json')],capture_output=True,text=True,cwd=ROOT)
        self.assertEqual(valid.returncode,0)
        self.assertEqual(json.loads(valid.stdout)['status'],'backend_unavailable')

    def test_conversion_command_hash_rejects_metadata_tampering_after_repin(self):
        helper=self.helper('print("fake converter 1")\n')
        legacy.recover_legacy_doc(self.source,self.root/'record',converter=helper)
        base=self.root/'record'; path=base/'conversion.json'
        conversion=json.loads(path.read_text())
        self.assertIn('argv_sha256',conversion['runs'][0])
        conversion['runs'][0]['argv'][1]='--changed'
        path.write_text(json.dumps(conversion))
        data=json.loads((base/'legacy.json').read_text())
        for pin in data['files']:
            if pin['path']=='conversion.json': pin.update(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        (base/'legacy.json').write_text(json.dumps(data))
        with self.assertRaises(ValueError): legacy.validate_legacy(base/'legacy.json')

    def test_structurally_invalid_pdf_is_rejected(self):
        with self.assertRaises(ValueError): legacy._pdf(b'%PDF-1.4\n/Type /Catalog\n%%EOF')

    def test_empty_success_rc_version_probe_remains_valid_explicit_failure(self):
        helper=self.helper('pass\n')
        result=legacy.recover_legacy_doc(self.source,self.root/'empty-version',converter=helper)
        self.assertEqual(result['status'],'conversion_failed')
        self.assertEqual(legacy.validate_legacy(self.root/'empty-version/legacy.json')['status'],'conversion_failed')

    def test_zero_rc_without_outputs_is_failed_and_profile_removed(self):
        helper=self.helper('import sys\nprint("fake converter 1")\n')
        result=legacy.recover_legacy_doc(self.source,self.root/'empty',converter=helper)
        self.assertEqual(result['status'],'conversion_failed')
        self.assertIn('expected', result['error'].lower())
        commands=json.loads((self.root/'empty/conversion.json').read_text())['runs']
        profile=next(x.split('=',1)[1] for r in commands for x in r['argv'] if x.startswith('-env:UserInstallation='))
        from urllib.parse import urlparse, unquote
        self.assertFalse(Path(unquote(urlparse(profile).path)).exists())
        self.assertEqual(legacy.validate_legacy(self.root/'empty/legacy.json')['status'],'conversion_failed')

    @unittest.skipUnless(shutil.which('pdfinfo'), 'optional installed pdfinfo required for successful PDF reading')
    def test_controlled_converter_success_records_private_settings_and_pdf(self):
        helper=self.success_converter()
        result=legacy.recover_legacy_doc(self.source,self.root/'success',converter=helper)
        self.assertEqual(result['status'],'recovered')
        self.assertTrue((self.root/'success/converted.pdf').exists())
        conversion=json.loads((self.root/'success/conversion.json').read_text())
        self.assertIn('MacroSecurityLevel',conversion['profile_settings'])
        self.assertIn('<value>3</value>',conversion['profile_settings'])
        self.assertIn('UpdateDocMode',conversion['profile_settings'])
        self.assertEqual(conversion['tool']['sha256'],hashlib.sha256(helper.read_bytes()).hexdigest())
        self.assertEqual(legacy.validate_legacy(self.root/'success/legacy.json')['status'],'recovered')
        helper.unlink()
        original_popen=subprocess.Popen
        def current_reader_only(argv,**kwargs):
            self.assertNotEqual(argv[0],str(helper),'saved converter must never execute')
            return original_popen(argv,**kwargs)
        with mock.patch.object(subprocess,'Popen',side_effect=current_reader_only):
            self.assertEqual(legacy.validate_legacy(self.root/'success/legacy.json')['status'],'recovered')
        with mock.patch.object(legacy.shutil,'which',return_value=None):
            with self.assertRaisesRegex(ValueError,'pdfinfo'): legacy.validate_legacy(self.root/'success/legacy.json')

    @unittest.skipUnless(os.name=='posix', 'process groups require POSIX')
    def test_timeout_stops_process_group_and_preserves_logs(self):
        pidfile=self.root/'child.pid'
        helper=self.helper('import sys,subprocess,time\nif "--version" in sys.argv: print("fake converter 1"); sys.exit(0)\np=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"]); open('+repr(str(pidfile))+',"w").write(str(p.pid)); print("before timeout",flush=True); time.sleep(60)\n')
        started=time.monotonic()
        result=legacy.recover_legacy_doc(self.source,self.root/'timeout',converter=helper,timeout=.8)
        self.assertLess(time.monotonic()-started,5)
        self.assertEqual(result['status'],'conversion_failed')
        self.assertIn('timeout',result['error'])
        runs=json.loads((self.root/'timeout/conversion.json').read_text())['runs']
        self.assertIn('before timeout',runs[-1]['stdout'])
        pid=int(pidfile.read_text())
        for _ in range(50):
            try: os.kill(pid,0)
            except ProcessLookupError: break
            # Linux can briefly retain an init-owned zombie after process-group kill.
            stat=Path('/proc')/str(pid)/'stat'
            if stat.exists() and ') Z ' in stat.read_text(): break
            time.sleep(.02)
        else: self.fail('descendant converter process survived timeout')

if __name__=='__main__': unittest.main()
