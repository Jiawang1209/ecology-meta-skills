"""Actual compressed-stream integrity, independent of ZipExtFile's size cap."""
import io
import struct
import sys
from pathlib import Path
import unittest
import zipfile
import zlib

SCRIPTS=Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0,str(SCRIPTS))
import content_inventory as inventory
try:
    import bounded_zip
except ImportError:
    bounded_zip=None


def package(payload=b'abc', *, method=8, case='normal', descriptor=False):
    """Local/central declarations can intentionally differ from actual streams."""
    name=b'data.xml'
    compressor=zlib.compressobj(wbits=-15)
    encoded=compressor.compress(payload)+compressor.flush() if method==8 else payload
    declared=payload[:3] if case=='hidden_bytes' else payload
    crc=zlib.crc32(declared);size=len(declared);flags=8 if descriptor else 0
    if case=='trailing_bytes':encoded+=b'TAIL'
    if case=='second_stream':
        compressor=zlib.compressobj(wbits=-15);encoded+=compressor.compress(b'EXTRA')+compressor.flush()
    if case=='truncated':encoded=encoded[:-1]
    if case=='bad_actual_crc':crc^=1
    local_flags=flags|1 if case=='local_encrypted' else flags
    local_method=0 if case=='local_method' else method
    local_crc=crc^1 if case=='local_crc' else crc
    local_size=size+1 if case=='local_size' else size
    local_csize=len(encoded)+1 if case=='local_compressed_size' else len(encoded)
    local_name=b'fake.xml' if case=='local_name' else name
    extra=b'\x01\x00\x00\x00' if case=='zip64_extra' else b''
    header=struct.pack('<IHHHHHIIIHH',0x04034b50,20,local_flags,local_method,0,0,
        0 if descriptor else local_crc,0 if descriptor else local_csize,0 if descriptor else local_size,len(local_name),len(extra))
    local=header+local_name+extra+encoded
    if descriptor:
        descriptor_crc=crc^1 if case=='descriptor_crc' else crc
        values=struct.pack('<III',descriptor_crc,len(encoded),size)
        local+=(b'' if case=='unsigned_descriptor' else b'PK\x07\x08')+values
    central=struct.pack('<IHHHHHHIIIHHHHHII',0x02014b50,20,20,flags,method,0,0,crc,len(encoded),size,len(name),len(extra),0,0,0,0,0)+name+extra
    return local+central+struct.pack('<IHHHHIIH',0x06054b50,0,0,1,1,len(central),len(local),0)


def archive_zip64_end(body, saturated=False):
    """Archive-level ZIP64 with ordinary members and no member ZIP64 extras."""
    end=body.rfind(b'PK\x05\x06')
    count=struct.unpack_from('<H',body,end+10)[0]
    central_size,central_offset=struct.unpack_from('<II',body,end+12)
    record=struct.pack('<4sQ2H2I4Q',b'PK\x06\x06',44,45,45,0,0,count,count,central_size,central_offset)
    locator=struct.pack('<4sIQI',b'PK\x06\x07',0,end,1)
    classic=bytearray(body[end:])
    if saturated:
        struct.pack_into('<HHII',classic,8,0xffff,0xffff,0xffffffff,0xffffffff)
    return body[:end]+record+locator+classic


class BoundedZipTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(bounded_zip,'strong member reader is not implemented')

    def read(self,body,**overrides):
        limits=inventory._limits(overrides)
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            entries=inventory._entries(archive,limits)
            reader=bounded_zip.StrictZipReader(archive,entries,limits)
            result=[reader.read_member(e) for e in entries]
            return result,reader.usage()

    def test_stored_deflate_and_both_descriptor_forms_positive(self):
        for method in (0,8):
            for descriptor,case in ((False,'normal'),(True,'normal'),(True,'unsigned_descriptor')):
                with self.subTest(method=method,descriptor=descriptor,case=case):
                    result,usage=self.read(package(method=method,descriptor=descriptor,case=case))
                    self.assertEqual(result,[b'abc']);self.assertEqual(usage,dict(files_checked=1,bytes_checked=3))

    def test_forged_declared_prefix_is_not_accepted_or_counted_as_whole_stream(self):
        for method in (0,8):
            with self.subTest(method=method):
                with self.assertRaises(ValueError):self.read(package(b'abc'+b'UNAUTHENTICATED'*200,method=method,case='hidden_bytes'),max_member_bytes=1000)

    def test_missing_eof_trailing_and_second_stream_are_rejected(self):
        for case in ('truncated','trailing_bytes','second_stream','bad_actual_crc'):
            with self.subTest(case=case):
                with self.assertRaises(ValueError):self.read(package(case=case))

    def test_local_and_central_structures_must_agree(self):
        for case in ('local_encrypted','local_method','local_crc','local_size','local_compressed_size','local_name','zip64_extra'):
            with self.subTest(case=case):
                with self.assertRaises(ValueError):self.read(package(case=case))
        with self.assertRaises(ValueError):self.read(package(case='descriptor_crc',descriptor=True))
        with self.assertRaises(ValueError):self.read(package(method=12))

    def test_archive_level_zip64_is_rejected_without_scanning_payload_or_comment_markers(self):
        for saturated in (False,True):
            with self.subTest(saturated=saturated):
                with self.assertRaisesRegex(ValueError,'ZIP64'):self.read(archive_zip64_end(package(),saturated))
        marker=b'PK\x06\x06'+b'PK\x06\x07'
        for method in (0,8):
            body=bytearray(package(marker,method=method));end=body.rfind(b'PK\x05\x06')
            struct.pack_into('<H',body,end+20,len(marker));body+=marker
            self.assertEqual(self.read(body)[0],[marker])

    def test_actual_remaining_total_and_ratio_budgets_bound_decompression(self):
        # Declarations deliberately lie, while actual bytes cross total/ratio.
        body=package(b'abc'+b'x'*10000,case='hidden_bytes')
        with self.assertRaises(ValueError):self.read(body,max_total_bytes=20)
        with self.assertRaises(ValueError):self.read(body,max_ratio=1)
        with self.assertRaises(ValueError):self.read(package(b'x'*1000),max_member_bytes=999)

    def test_total_budget_covers_multiple_members_at_exact_boundary(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('one',b'abc');z.writestr('two',b'def')
        result,usage=self.read(stream.getvalue(),max_total_bytes=6)
        self.assertEqual(result,[b'abc',b'def']);self.assertEqual(usage['bytes_checked'],6)
        with self.assertRaises(ValueError):self.read(stream.getvalue(),max_total_bytes=5)

    def test_overlapping_local_headers_and_central_overlap_are_rejected(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('one.xml',b'abc');z.writestr('two.xml',b'def')
        body=bytearray(stream.getvalue());first=body.index(b'PK\x01\x02');second=body.index(b'PK\x01\x02',first+4)
        struct.pack_into('<I',body,second+42,0)
        with self.assertRaises(ValueError):self.read(body)
        body=bytearray(package());offset=body.index(b'PK\x01\x02')
        struct.pack_into('<I',body,offset+20,99999)
        with self.assertRaises(ValueError):self.read(body)

if __name__=='__main__':unittest.main()
