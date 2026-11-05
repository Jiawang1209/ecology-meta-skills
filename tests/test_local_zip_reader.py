"""Synthetic source-only archive lineage, bounded integrity and closed replay."""
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

SCRIPTS=Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0,str(SCRIPTS))
try:
    import local_zip_reader as local
except ImportError:
    local=None
import batch_jobs as batch
import file_readings as readings


def archive(entries):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        for name,body in entries:z.writestr(name,body)
    return stream.getvalue()


def pin(body,path='inputs/A.zip'):
    return dict(path=path,sha256=hashlib.sha256(body).hexdigest(),bytes=len(body))


class LocalZipTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(local,'source-only ZIP reader is missing')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)

    def source(self,body):
        path=self.root/'source.zip';path.write_bytes(body);return path,pin(body)

    def test_nested_occurrences_deduplicated_objects_and_move(self):
        leaf=b'Caf\xc3\xa9 1.25\n';nested=archive([('same.txt',leaf)])
        body=archive([('a.txt',leaf),('nested.zip',nested),('folder/',b'')]);path,p=self.source(body)
        info=local.inspect_archive(path,local.reader_limits(),p)
        nodes=info['nodes'];self.assertEqual([n['node_id'] for n in nodes],['N00001','N00002','N00003','N00004','N00005'])
        self.assertEqual(nodes[3]['member_chain'],['nested.zip','same.txt']);self.assertEqual(nodes[3]['parent_id'],'N00003')
        self.assertEqual(nodes[1]['object_path'],nodes[3]['object_path']);self.assertEqual(info['usage'],dict(files_checked=5,bytes_checked=len(body)+len(nested)+2*len(leaf)))
        output=local.inventory_local_zip(path,p,self.root/'out');raw=output.read_bytes();self.assertEqual(raw,batch.canonical(json.loads(raw)))
        receipt=hashlib.sha256(raw).hexdigest();shutil.move(self.root/'out',self.root/'moved')
        data=local.validate_local_zip_inventory(self.root/'moved/local-archive.json',expected_manifest_sha256=receipt)
        self.assertIsNone(data['declared_search_history']);self.assertFalse(data['analysis_ready']);self.assertFalse(data['scientific_contents_parsed'])
        with self.assertRaises(ValueError):local.validate_local_zip_inventory(self.root/'moved/local-archive.json',expected_manifest_sha256='0'*64)
        value=copy.deepcopy(data);value['nodes'][3]['parent_id']='N00001';(self.root/'moved/local-archive.json').write_bytes(batch.canonical(value))
        with self.assertRaises(ValueError):local.validate_local_zip_inventory(self.root/'moved/local-archive.json')

    def test_unsafe_corrupt_limits_and_binding_are_atomic(self):
        for body in (archive([('../x',b'x')]),archive([('/x',b'x')]),b'PK broken'):
            path,p=self.source(body)
            with self.assertRaises(local.LocalZipReadError):local.inventory_local_zip(path,p,self.root/'out')
            self.assertFalse((self.root/'out').exists())
        body=archive([('a.txt',b'hello')]);path,p=self.source(body)
        with self.assertRaises(local.LocalZipBindingError):local.inspect_archive(path,local.reader_limits(),dict(p,sha256='0'*64))
        for key,value in [('max_files',1),('max_depth',0),('max_total_bytes',len(body))]:
            limits=local.reader_limits();limits['archive'][key]=value
            with self.assertRaises(local.LocalZipReadError):local.inspect_archive(path,limits,p)
        path.unlink();path.symlink_to(self.root/'missing')
        with self.assertRaises(local.LocalZipReadError):local.inspect_archive(path,local.reader_limits(),p)

    def test_actual_central_count_precedes_zipfile_even_false_small_eocd(self):
        body=bytearray(archive([('a.txt',b'a'),('b.txt',b'b')]))
        end=body.rfind(b'PK\x05\x06');struct.pack_into('<HH',body,end+8,1,1)
        limits=local.reader_limits();limits['archive']['max_files']=2
        path,p=self.source(bytes(body))
        with patch.object(zipfile,'ZipFile',side_effect=AssertionError('ZipFile allocated before admission')):
            with self.assertRaises(local.LocalZipReadError) as caught:local.inspect_archive(path,limits,p)
        self.assertEqual(caught.exception.code,'inventory_limit')

    def test_limits_strict_utf8_canonical_and_tiny_metadata_error(self):
        self.assertEqual(local.canonical_bytes({'x':'\u00e9'}),batch.canonical({'x':'\u00e9'}))
        for key,value in [('max_bytes',True),('max_selected_members',1.0),('max_metadata_json_bytes',0)]:
            with self.assertRaises(ValueError):local.reader_limits({key:value})
        opts=local.reader_options();opts['selection_rule']='\ud800'
        with self.assertRaises(ValueError):local.reader_options(opts,snapshot=True)
        body=archive([('a.txt',b'hi')]);path,p=self.source(body);limits=local.reader_limits({'max_metadata_json_bytes':1})
        result=local.read_zip(path,local.reader_options(),limits,p,leaf_reader=lambda *args:self.fail('empty selection parsed'))
        self.assertEqual(result['error'],dict(code='metadata_limit',stage='inventory'));self.assertIsNone(result['usage']);self.assertIsNone(result['root_source']);self.assertEqual(result['nodes'],[])
        self.assertGreater(len(local.canonical_bytes(result)),1)
        with self.assertRaises(local.LocalZipReadError):local.inventory_local_zip(path,p,self.root/'out',limits=limits)
        self.assertFalse((self.root/'out').exists())

    def test_manifest_rejects_noncanonical_duplicate_depth_extra_and_bool(self):
        path,p=self.source(archive([('a.txt',b'hi')]))
        manifest=local.inventory_local_zip(path,p,self.root/'out');original=manifest.read_bytes();data=json.loads(original)
        for body in (original+b'\n',b'{"x":1,"x":2}',b'['*65+b']'*65):
            manifest.write_bytes(body)
            with self.assertRaises(ValueError):local.validate_local_zip_inventory(manifest)
        value=copy.deepcopy(data);value['nodes'][1]['bytes']=True;manifest.write_bytes(batch.canonical(value))
        with self.assertRaises(ValueError):local.validate_local_zip_inventory(manifest)
        manifest.write_bytes(original);(manifest.parent/'extra').write_bytes(b'')
        with self.assertRaises(ValueError):local.validate_local_zip_inventory(manifest)

    def selection(self, name, body):
        entry=readings.reader_plan([pin(body,'inputs/leaf.txt')])[0]
        return dict(member_chain=[name],sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),
                    **{k:entry[k] for k in ('format','format_reader','options','limits')})

    def leaf_reader(self, body, request, index):
        source=self.root/('L%05d.txt'%index);source.write_bytes(body)
        entry=dict(source_pin=pin(body,'inputs/'+source.name),
                   **{k:request[k] for k in ('format','format_reader','options','limits')})
        return readings.parse_file(source,entry)

    def test_selection_prechecks_every_identity_before_any_reader(self):
        a,b=b'A 1.0\n',b'B 2.0\n';path,p=self.source(archive([('a.txt',a),('b.txt',b)]))
        requests=[self.selection('a.txt',a),self.selection('b.txt',b)]
        for change,code in [(dict(member_chain=['missing.txt']),'selected_member_missing'),
                            (dict(sha256='0'*64),'selected_member_identity_mismatch'),
                            (dict(bytes=1),'selected_member_identity_mismatch')]:
            bad=copy.deepcopy(requests);bad[1].update(change)
            # Canonical selection order must still be valid for this fixture.
            bad.sort(key=lambda x:tuple(x['member_chain']))
            with self.assertRaises(local.LocalZipBindingError) as caught:
                local.read_zip(path,local.reader_options(bad),local.reader_limits(),p,
                               leaf_reader=lambda *a:self.fail('reader preceded complete binding check'))
            self.assertEqual(caught.exception.code,code)

    def test_complete_partial_empty_and_callback_errors_are_distinct(self):
        body=b'Caf\xc3\xa9 1.25\n';path,p=self.source(archive([('a.txt',body),('b.txt',body)]))
        one=self.selection('a.txt',body);two=self.selection('b.txt',body)
        result=local.read_zip(path,local.reader_options([one,two]),local.reader_limits(),p,leaf_reader=self.leaf_reader)
        self.assertEqual((result['status'],result['complete']),('read',True));self.assertEqual(result['warnings'],[])
        self.assertEqual([d['reader_plan']['source_pin']['path'] for d in result['selected_documents']],['inputs/L00001.txt','inputs/L00002.txt'])
        partial=local.read_zip(path,local.reader_options([one]),local.reader_limits(),p,leaf_reader=self.leaf_reader)
        self.assertEqual((partial['status'],partial['complete']),('partial',False))
        self.assertEqual(partial['warnings'],[dict(code='unselected_leaf',node_id='N00003')])
        empty=local.read_zip(path,local.reader_options(),local.reader_limits(),p,leaf_reader=self.leaf_reader)
        self.assertEqual(empty['selected_documents'],[]);self.assertFalse(empty['complete'])
        for exception in (ValueError('callback programming error'),RuntimeError('callback runtime error')):
            with self.assertRaises(type(exception)):
                local.read_zip(path,local.reader_options([one]),local.reader_limits(),p,
                               leaf_reader=lambda *a:(_ for _ in ()).throw(exception))

    def test_output_ledgers_charge_utf8_and_repeated_occurrences_before_dedup(self):
        body='é 1.0\n'.encode();path,p=self.source(archive([('a.txt',body),('b.txt',body)]))
        selected=[self.selection(name,body) for name in ('a.txt','b.txt')];options=local.reader_options(selected)
        good=local.read_zip(path,options,local.reader_limits(),p,leaf_reader=self.leaf_reader)
        leafbytes=sum(len(local.canonical_bytes(d['raw_parse'])) for d in good['selected_documents'])
        textbytes=2*len('é 1.0'.encode())
        for key,threshold,code in [('max_selected_parse_json_bytes',leafbytes,'selected_parse_limit'),
                                   ('max_channel_text_bytes',textbytes,'selected_channel_limit'),
                                   ('max_selected_channels',2,'selected_channel_limit')]:
            for delta in (-1,0,1):
                with self.subTest(key=key,delta=delta):
                    limits=local.reader_limits({key:threshold+delta})
                    value=local.read_zip(path,options,limits,p,leaf_reader=self.leaf_reader)
                    if delta<0:
                        self.assertEqual(value['error'],dict(code=code,stage='selected_output'))
                        self.assertIsNone(value['usage']);self.assertIsNone(value['root_source']);self.assertEqual(value['selected_documents'],[])
                    else:self.assertTrue(value['complete'])

    def test_raw_envelope_floor_is_preparse_and_success_metadata_cap_is_separate(self):
        options=local.reader_options();base=local.reader_limits({'max_metadata_json_bytes':1,'max_selected_parse_json_bytes':1})
        # Solve the tiny digit-length dependency using these exact candidate limits.
        candidate=1
        while True:
            trial=dict(base,max_raw_parse_json_bytes=candidate)
            raws=[]
            for code,stage in local.ERROR_STAGES.items():
                value=local._raw(options,trial);value.update(status='read_error',error=dict(code=code,stage=stage));raws.append(len(local.canonical_bytes(value)))
            new=max(raws)
            if new==candidate:break
            candidate=new
        for delta in (-1,0,1):
            limits=dict(base,max_raw_parse_json_bytes=candidate+delta)
            if delta<0:
                with self.assertRaises(ValueError):local.validate_selections(options,limits)
            else:self.assertEqual(local.validate_selections(options,limits),[])

    def test_symlink_special_duplicate_crc_and_closed_objects_reject(self):
        symlink=zipfile.ZipInfo('link');symlink.create_system=3;symlink.external_attr=(0o120777<<16)
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:z.writestr(symlink,b'target')
        path,p=self.source(stream.getvalue())
        with self.assertRaises(local.LocalZipReadError):local.inspect_archive(path,local.reader_limits(),p)
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_STORED) as z:z.writestr('a.txt',b'hello')
        corrupt=bytearray(stream.getvalue());corrupt[35]^=1
        path,p=self.source(bytes(corrupt))
        with self.assertRaises(local.LocalZipReadError):local.inspect_archive(path,local.reader_limits(),p)
        path,p=self.source(archive([('a.txt',b'hello')]))
        manifest=local.inventory_local_zip(path,p,self.root/'out');data=json.loads(manifest.read_bytes())
        object_path=manifest.parent/data['nodes'][1]['object_path'];object_path.write_bytes(b'wrong')
        with self.assertRaises(ValueError):local.validate_local_zip_inventory(manifest)

    def test_office_internal_occurrences_count_but_do_not_become_nodes(self):
        office=archive([('word/document.xml',b'<document/>'),('opaque.bin',b'opaque')])
        body=archive([('a.docx',office),('b.docx',office)]);path,p=self.source(body)
        info=local.inspect_archive(path,local.reader_limits(),p)
        self.assertEqual(len(info['nodes']),3)
        self.assertEqual(info['usage'],dict(files_checked=7,bytes_checked=len(body)+2*(len(office)+len(b'<document/>')+len(b'opaque'))))
        for key,threshold in [('max_files',7),('max_total_bytes',info['usage']['bytes_checked'])]:
            limits=local.reader_limits();limits['archive'][key]=threshold-1
            with self.assertRaises(local.LocalZipReadError) as caught:local.inspect_archive(path,limits,p)
            self.assertEqual(caught.exception.code,'inventory_limit')

    def test_strict_selection_schema_and_pdf_are_rejected_before_read(self):
        body=b'1.0';item=self.selection('a.txt',body)
        changes=[dict(bytes=True),dict(bytes=3.0),dict(sha256='F'*64),dict(member_chain=['../a.txt']),
                 dict(member_chain=['\ud800']),dict(format='pdf',format_reader='pdf-layout-lines@1')]
        for change in changes:
            with self.subTest(change=repr(change)):
                bad=dict(item,**change)
                with self.assertRaises(ValueError):local.validate_selections(local.reader_options([bad]),local.reader_limits())
        with self.assertRaises(ValueError):local.validate_selections(local.reader_options([item,item]),local.reader_limits())

    def test_ambiguous_comment_eocd_rejects_before_zipinfo_allocation(self):
        honest=archive([('a.txt',b'a')]);offset=honest.rfind(b'PK\x05\x06')
        size,start=struct.unpack_from('<II',honest,offset+12);record=honest[start:start+size]
        extra=b''.join(record.replace(b'a.txt',name) for name in (b'b.txt',b'c.txt',b'd.txt'))
        fake=struct.pack('<4s4H2IH',b'PK\x05\x06',0,0,3,3,len(extra),offset+22,0)
        comment=extra+fake+b'X';end=bytearray(honest[offset:]);struct.pack_into('<H',end,20,len(comment))
        body=honest[:offset]+end+comment;path,p=self.source(body)
        limits=local.reader_limits();limits['archive']['max_files']=2
        with patch.object(zipfile,'ZipFile',side_effect=AssertionError('ambiguous EOCD reached ZipFile')):
            with self.assertRaises(local.LocalZipReadError) as caught:local.inspect_archive(path,limits,p)
        self.assertEqual(caught.exception.code,'invalid_archive')
        original=zipfile.ZipFile
        for name in ('nested.zip','Data_Sheet_1.docx'):
            wrapper=archive([(name,bytes(body))]);path,p=self.source(wrapper)
            def guarded(fp,*args,**kwargs):
                if isinstance(fp,io.BytesIO) and fp.getvalue()==bytes(body):
                    self.fail('ambiguous nested/Office detection reached ZipFile')
                return original(fp,*args,**kwargs)
            with patch.object(zipfile,'ZipFile',side_effect=guarded):
                with self.assertRaises(local.LocalZipReadError) as caught:local.inspect_archive(path,local.reader_limits(),p)
            self.assertEqual(caught.exception.code,'invalid_archive')

    def test_known_full_metadata_overflow_never_calls_selected_reader(self):
        body=b'Caf\xc3\xa9 1.25\n';path,p=self.source(archive([('a.txt',body)]))
        options=local.reader_options([self.selection('a.txt',body)]);calls=[]
        def reader(*args):calls.append(1);return self.leaf_reader(*args)
        result=local.read_zip(path,options,local.reader_limits({'max_metadata_json_bytes':1000}),p,leaf_reader=reader)
        self.assertEqual(result['error'],dict(code='metadata_limit',stage='inventory'))
        self.assertEqual(calls,[],'Known full metadata overflow must reject before reader execution')

    def test_malformed_format_is_a_configuration_error(self):
        item=self.selection('a.txt',b'1.0');item['format']=[]
        try:local.validate_selections(local.reader_options([item]),local.reader_limits())
        except Exception as exc:self.assertIsInstance(exc,ValueError,'Malformed selected format must reject as configuration')
        else:self.fail('Malformed selected format accepted')

    def test_invalid_utf8_unselected_xml_is_unsupported_not_archive_corruption(self):
        for suffix in ('xml','txt','csv'):
            with self.subTest(suffix=suffix):
                path,p=self.source(archive([('invalid.'+suffix,b'\xff')]))
                value=local.read_zip(path,local.reader_options(),local.reader_limits(),p,
                                     leaf_reader=lambda *a:self.fail('Unselected invalid text parsed'))
                self.assertTrue(value['inventory_complete'])
                self.assertEqual(value['nodes'][1]['format'],'unsupported')
                self.assertEqual(value['warnings'],[dict(code='unsupported_leaf',node_id='N00002')])

    def test_success_metadata_exact_boundary_and_normal_comments(self):
        body=b'Value 1.25\n';stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('a.txt',body);z.comment=b'ordinary bounded archive comment'
        path,p=self.source(stream.getvalue());options=local.reader_options([self.selection('a.txt',body)])
        def result(cap):
            limits=local.reader_limits({'max_metadata_json_bytes':cap})
            return local.read_zip(path,options,limits,p,leaf_reader=self.leaf_reader)
        cap=8388608
        while True:
            value=result(cap);metadata=dict(value,selected_documents=[{k:v for k,v in d.items() if k!='raw_parse'} for d in value['selected_documents']])
            size=len(local.canonical_bytes(metadata))
            if size==cap:break
            cap=size
        for delta in (-1,0,1):
            value=result(cap+delta)
            if delta<0:self.assertEqual(value['error'],dict(code='metadata_limit',stage='inventory'))
            else:self.assertTrue(value['complete'])
