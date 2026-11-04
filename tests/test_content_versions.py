"""Opt-in parent ZIP integrity, with legacy source replay kept byte-stable."""
import copy
import io
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPTS=Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0,str(SCRIPTS))
import attachment_readers
import bounded_zip
import content_inventory as contents
import supplement_registry
import test_content_inventory as fixtures
from test_bounded_zip import package, archive_zip64_end


class ContentVersionTests(unittest.TestCase):
    registered=fixtures.ContentInventoryTests.registered

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def fresh_registry(self, body):
        if (self.root/'registry').exists():shutil.rmtree(self.root/'registry')
        return self.registered(body)

    def strict(self, body, **limits):
        registry=self.fresh_registry(body)
        return contents.inventory(registry,self.root/'strict',content_version='1.1',**limits)

    def test_default_and_explicit_legacy_bytes_limits_and_helper_unchanged(self):
        registry=self.fresh_registry(fixtures.archive([('a.txt',b'value')]))
        a=contents.inventory(registry,self.root/'default')
        b=contents.inventory(registry,self.root/'explicit',content_version='1.0')
        self.assertEqual(a.read_bytes(),b.read_bytes())
        data=contents.validate(a);self.assertEqual(data['content_version'],'1.0')
        self.assertEqual(set(data['limits']),set(contents.DEFAULT_LIMITS))
        self.assertNotIn('integrity_backend',data)
        body=package(b'abc'+b'TAIL'*100,case='hidden_bytes')
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            self.assertEqual(contents._read_member(archive,archive.infolist()[0],contents._Budget(contents._limits({}))),b'abc')
        registry=self.fresh_registry(body)
        old=contents.validate(contents.inventory(registry,self.root/'legacy-prefix'))
        self.assertEqual(old['nodes'][-1]['bytes'],3)

    def test_new_manifest_matches_legacy_nodes_objects_usage_and_moves_with_reading_11(self):
        body=fixtures.archive([('folder/',b''),('inner.zip',fixtures.archive([('data.csv',b'a,b\n1,2\n')])),
                               ('paper.docx',fixtures.archive([('word/document.xml',b'<opaque/>'),('customXml/blob.bin',b'\xff\x00opaque')]))])
        registry=self.fresh_registry(body)
        old=contents.inventory(registry,self.root/'old')
        new=contents.inventory(registry,self.root/'new',content_version='1.1')
        legacy=contents.validate(old);current=contents.validate(new)
        self.assertEqual(current['integrity_backend'],'zip-stream@1.0')
        for key in ('nodes','records','usage','limits'):self.assertEqual(current[key],legacy[key])
        for node in current['nodes']:
            if node['path']:self.assertEqual((old.parent/node['path']).read_bytes(),(new.parent/node['path']).read_bytes())
        # CSV-only reading separately avoids treating intentionally opaque XML as readable DOCX.
        csv_registry=self.fresh_registry(fixtures.archive([('data.csv',b'a,b\n1,2\n')]))
        clean=contents.inventory(csv_registry,self.root/'clean',content_version='1.1')
        reading=attachment_readers.read_contents(clean,self.root/'reading',reading_version='1.1')
        shutil.rmtree(self.root/'registry');shutil.rmtree(clean.parent)
        moved=self.root/'moved';shutil.move(reading.parent,moved)
        self.assertTrue(attachment_readers.validate_readings(moved/'readings.json')['validated'])
        target=self.root/'moved-inventory';shutil.move(new.parent,target);contents.validate(target/'contents.json')

    def test_forged_prefix_stored_deflated_nested_and_office_opaque_fail_atomically(self):
        for method in (0,8):
            bad=package(b'abc'+b'UNAUTHENTICATED'*200,method=method,case='hidden_bytes')
            cases=[bad,fixtures.archive([('inner.zip',bad)])]
            # The Office member itself must contain a forged compressed payload, not just an opaque ZIP value.
            # A forged member alongside a workbook marker makes this an Office package.
            from test_xlsx_reader import workbook
            stream=io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(workbook())) as original,zipfile.ZipFile(stream,'w',compression=method) as output:
                for entry in original.infolist():output.writestr(entry,original.read(entry))
                output.writestr('customXml/opaque.bin',b'abc'+b'UNAUTHENTICATED'*200)
            import struct,zlib
            office=bytearray(stream.getvalue())
            with zipfile.ZipFile(io.BytesIO(office)) as archive:entry=archive.getinfo('customXml/opaque.bin')
            struct.pack_into('<I',office,entry.header_offset+14,zlib.crc32(b'abc'));struct.pack_into('<I',office,entry.header_offset+22,3)
            pos=office.index(b'PK\x01\x02')
            while office[pos+46:pos+46+len(entry.filename)] != entry.filename.encode():pos=office.index(b'PK\x01\x02',pos+4)
            struct.pack_into('<I',office,pos+16,zlib.crc32(b'abc'));struct.pack_into('<I',office,pos+24,3)
            cases.append(bytes(office))
            for body in cases:
                with self.subTest(method=method,body_size=len(body)):
                    with self.assertRaisesRegex(ValueError,'ZIP|STORED'):self.strict(body,max_member_bytes=10000)
                    self.assertFalse((self.root/'strict').exists())
                    self.assertFalse(list(self.root.glob('.content-inventory-*')))

    def test_stream_local_structure_unsupported_and_descriptor_boundaries(self):
        for case in ('truncated','trailing_bytes','second_stream','bad_actual_crc','local_encrypted','local_method','local_crc','local_size','local_compressed_size','local_name','zip64_extra'):
            with self.subTest(case=case):
                with self.assertRaises(ValueError):self.strict(package(case=case))
                self.assertFalse((self.root/'strict').exists())
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('one.xml',b'abc');archive.writestr('two.xml',b'def')
        import struct
        overlap=bytearray(stream.getvalue());central=overlap.index(b'PK\x01\x02');second=overlap.index(b'PK\x01\x02',central+4)
        struct.pack_into('<I',overlap,second+42,0)
        with self.assertRaises(ValueError):self.strict(bytes(overlap))
        with self.assertRaisesRegex(ValueError,'ZIP64'):self.strict(archive_zip64_end(package()))
        with self.assertRaises(ValueError):self.strict(package(method=12))
        with self.assertRaises(ValueError):self.strict(package(case='descriptor_crc',descriptor=True))
        for index,case in enumerate(('normal','unsigned_descriptor')):
            registry=self.fresh_registry(package(descriptor=True,case=case))
            contents.validate(contents.inventory(registry,self.root/('valid-'+str(index)),content_version='1.1'))

    def test_each_read_is_bounded_by_global_remaining_across_roots_members_and_recursion(self):
        body=fixtures.archive([('one.txt',b'a'*300),('inner.zip',fixtures.archive([('two.txt',b'b'*300)])),('last.txt',b'c'*300)])
        registry=self.fresh_registry(body)
        source=self.root/'origin.html';source.write_text(source.read_text().replace('</section>','<a href="https://example.org/second.zip">Second supplement</a></section>'))
        config=self.root/'paper.json';settings=json.loads(config.read_text());settings['sources'][0]['sha256']=hashlib.sha256(source.read_bytes()).hexdigest();config.write_text(json.dumps(settings))
        template=json.loads(registry.read_text())['records'][0]
        registry=supplement_registry.discover(config,self.root/'two-roots',offline=True)
        data=json.loads(registry.read_text());aid=supplement_registry.add_asset(data,registry.parent,body,'download','.zip')
        for record in data['records']:
            attempt=copy.deepcopy(template['attempts'][0]);attempt.update(asset_id=aid,requested_url=record['url'],final_url=record['url'])
            download=copy.deepcopy(template['download']);download.update(attempt)
            record.update(status='downloaded',attempts=[attempt],download=download)
        data['archive_memberships']=supplement_registry.memberships(data);registry.write_text(json.dumps(data));supplement_registry.validate(registry)
        old=contents.validate(contents.inventory(registry,self.root/'old'))
        total=old['usage']['bytes_checked'];original=bounded_zip.StrictZipReader.read_member
        calls=[];decompressed=[0];root_bytes=len(body)
        def checked(reader,entry):
            # Actual decompressed bytes of all earlier parents/siblings/roots plus root containers.
            roots_seen=1 if len(calls)<4 else 2
            global_used=roots_seen*root_bytes+decompressed[0]
            remaining=total-1-global_used
            allowance=reader.limits['max_total_bytes']-reader.bytes_checked
            calls.append((entry.filename,allowance,remaining))
            self.assertLessEqual(allowance,remaining,'reader must receive global remainder before decompression')
            result=original(reader,entry);decompressed[0]+=len(result);return result
        before=dict(contents.DEFAULT_LIMITS)
        with patch.object(bounded_zip.StrictZipReader,'read_member',checked):
            with self.assertRaises(ValueError):contents.inventory(registry,self.root/'strict',content_version='1.1',max_total_bytes=total-1)
        self.assertGreater(len(calls),4);self.assertFalse((self.root/'strict').exists());self.assertEqual(contents.DEFAULT_LIMITS,before)
        exact=contents.validate(contents.inventory(registry,self.root/'exact',content_version='1.1',max_total_bytes=total))
        self.assertEqual(exact['usage'],old['usage'])

    def test_unknown_version_backend_downgrade_source_tamper_and_no_overwrite(self):
        p=self.strict(fixtures.archive([('a.txt',b'value')]))
        original=p.read_bytes();data=json.loads(original)
        for version in ('2.0',1.1,None,True):
            with self.assertRaises(ValueError):contents.inventory(self.root/'registry/supplements.json',self.root/'bad',content_version=version)
            self.assertFalse((self.root/'bad').exists())
        changes=[lambda d:d.update(content_version='2.0'),lambda d:d.update(content_version='1.0'),lambda d:d.pop('integrity_backend'),lambda d:d.update(integrity_backend='zip-stream@999'),lambda d:d.update(integrity_backend={})]
        for change in changes:
            current=copy.deepcopy(data);change(current);p.write_text(json.dumps(current))
            with self.assertRaises(ValueError):contents.validate(p)
        p.write_bytes(original)
        with self.assertRaises(ValueError):contents.inventory(self.root/'registry/supplements.json',p.parent,content_version='1.1')
        self.assertEqual(p.read_bytes(),original)
        copied=p.parent/data['registry']['path'];source=json.loads(copied.read_text());(copied.parent/source['assets'][-1]['path']).write_bytes(b'tamper')
        with self.assertRaises(ValueError):contents.validate(p)

    def test_cli_requires_explicit_new_content_version(self):
        registry=self.fresh_registry(fixtures.archive([('a.csv',b'x\n1\n')]))
        cli=SCRIPTS/'supplement_contents.py'
        result=subprocess.run([sys.executable,str(cli),'inventory',str(registry),'--out',str(self.root/'cli'),'--content-version','1.1'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(contents.validate(self.root/'cli/contents.json')['content_version'],'1.1')
        result=subprocess.run([sys.executable,str(cli),'inventory','--help'],capture_output=True,text=True)
        self.assertIn('strict',result.stdout.lower())

if __name__=='__main__':unittest.main()
