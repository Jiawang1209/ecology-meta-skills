"""Offline synthetic archives: provenance, bounded expansion and replay validation."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import supplement_registry as registry
from supplement_io import inspect_file
try:
    import content_inventory as contents
except ImportError:
    contents = None


def archive(entries):
    stream = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, body in entries:
                z.writestr(name, body)
    return stream.getvalue()


class ContentInventoryTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(contents, 'B1 content_inventory module is not implemented')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def registered(self, body, suffix='zip'):
        article = self.root/'article.txt'; article.write_text('Synthetic article')
        source = self.root/'origin.html'
        source.write_text('<meta name="citation_doi" content="10.0000/synthetic"><section id="supplementary-material"><a href="https://example.org/supp.'+suffix+'">Supplement file</a></section>')
        ref = lambda p: dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        config = self.root/'paper.json'
        config.write_text(json.dumps(dict(paper_id='SYNTHETIC', doi='10.0000/synthetic', article_url='https://example.org/article', article=ref(article), sources=[dict(kind='html',url='https://example.org/article',**ref(source))])))
        path = registry.discover(config, self.root/'registry', offline=True)
        data=json.loads(path.read_text());aid=registry.add_asset(data,path.parent,body,'download','.'+suffix)
        attempt=dict(requested_url='https://example.org/supp.'+suffix,final_url='https://example.org/supp.'+suffix,http_status=200,media_type='application/octet-stream',retrieved_at='synthetic',error=None,asset_id=aid)
        data['records'][0].update(status='downloaded', attempts=[attempt], download=dict(attempt,**inspect_file(body,attempt['final_url'])))
        data['archive_memberships']=registry.memberships(data);path.write_text(json.dumps(data));registry.validate(path)
        return path

    def inventory(self, body=None, **limits):
        path=self.registered(body if body is not None else archive([('folder/',b''),('folder/data.csv',b'x,y\n1,2\n')]))
        return contents.inventory(path,self.root/'inventory',**limits)

    def edit(self,path,change):
        data=json.loads(path.read_text());change(data);path.write_text(json.dumps(data));return path

    def test_nested_tree_office_leaves_unsupported_and_portable_copy(self):
        docx=archive([('[Content_Types].xml',b'types'),('word/document.xml',b'<document/>')])
        xlsx=archive([('xl/workbook.xml',b'<workbook/>')])
        body=archive([('folder/',b''),('inner.zip',archive([('table.docx',docx),('sheet.xlsx',xlsx),('image.xyz',b'opaque')]))])
        path=self.inventory(body);data=contents.validate(path);nodes=data['nodes']
        self.assertEqual([n['depth'] for n in nodes],[0,1,1,2,2,2]);self.assertEqual([n['format'] for n in nodes],['zip','directory','zip','docx','xlsx','unsupported'])
        self.assertEqual(nodes[-1]['status'],'unsupported');self.assertEqual(nodes[1]['status'],'directory')
        for n in nodes:
            self.assertEqual(n['record_id'],'R001');self.assertTrue(n['asset_id']);self.assertTrue(n['node_id'])
            if n['path']:
                self.assertEqual(Path(n['path']).stem,n['sha256'])
        original=self.root/'registry/supplements.json';copied=path.parent/data['registry']['path']
        self.assertEqual(copied.read_bytes(),original.read_bytes())
        shutil.rmtree(self.root/'registry');moved=self.root/'moved';shutil.move(path.parent,moved)
        contents.validate(moved/'contents.json')

    def test_root_office_is_a_leaf(self):
        p=self.registered(archive([('word/document.xml',b'<document/>')]),'docx')
        d=contents.validate(contents.inventory(p,self.root/'inventory'));self.assertEqual(len(d['nodes']),1);self.assertEqual(d['nodes'][0]['format'],'docx')

    def test_skipped_registry_records_are_explicit(self):
        p=self.registered(archive([('a.txt',b'x')]));d=json.loads(p.read_text());d['records'][0].update(status='discovered',attempts=[],download=None);d['archive_memberships']=[];p.write_text(json.dumps(d))
        result=contents.validate(contents.inventory(p,self.root/'inventory'));self.assertEqual(result['records'][0]['status'],'skipped');self.assertTrue(result['records'][0]['reason']);self.assertFalse(result['scientific_contents_parsed']);self.assertEqual(result['nodes'],[])

    def test_replay_rejects_missing_leaf(self):
        p=self.inventory();self.edit(p,lambda d:d['nodes'].pop());self.assertRaises(ValueError,contents.validate,p)

    def test_replay_rejects_missing_whole_subtree(self):
        p=self.inventory(archive([('inner.zip',archive([('leaf.txt',b'data')]))]));self.edit(p,lambda d:d.update(nodes=d['nodes'][:1]));self.assertRaises(ValueError,contents.validate,p)

    def test_replay_rejects_forged_member_name_parent_id_and_depth(self):
        for key,value in [('member_name','invented.csv'),('parent_id',None),('depth',99),('record_id','R999'),('asset_id','S999'),('status','parsed')]:
            with self.subTest(key=key):
                with tempfile.TemporaryDirectory() as td:
                    p=self.inventory() if not (self.root/'inventory').exists() else self.root/'inventory/contents.json'
                    q=Path(td)/'copy';shutil.copytree(p.parent,q);self.edit(q/'contents.json',lambda d:d['nodes'][-1].update({key:value}));self.assertRaises(ValueError,contents.validate,q/'contents.json')

    def test_replay_rejects_leaf_replaced_with_self_consistent_hash(self):
        p=self.inventory();d=json.loads(p.read_text());n=d['nodes'][-1];body=b'forged values';new=hashlib.sha256(body).hexdigest();n.update(sha256=new,bytes=len(body),path='objects/'+new+'.csv');(p.parent/n['path']).write_bytes(body);p.write_text(json.dumps(d));self.assertRaises(ValueError,contents.validate,p)

    def test_rejects_materialized_leaf_tampering(self):
        p=self.inventory();d=json.loads(p.read_text());(p.parent/d['nodes'][-1]['path']).write_bytes(b'tampered');self.assertRaises(ValueError,contents.validate,p)

    def test_rejects_source_asset_and_registry_tampering(self):
        p=self.inventory();d=json.loads(p.read_text());reg=p.parent/d['registry']['path'];data=json.loads(reg.read_text());asset=reg.parent/data['assets'][-1]['path'];asset.write_bytes(b'tampered');self.assertRaises(ValueError,contents.validate,p)
        reg.write_text('{}');self.assertRaises(ValueError,contents.validate,p)

    def test_rejects_bad_registry_before_output(self):
        p=self.registered(archive([('a.txt',b'x')]));self.edit(p,lambda d:d['assets'][0].update(sha256='0'*64));self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory');self.assertFalse((self.root/'inventory').exists())

    def test_rejects_unsafe_member_paths_atomically(self):
        for name in ('../escape','/absolute','C:/drive.txt','C:\\drive.txt','\\server\\share','a/../b','a\\b','a//b','./same'):
            with self.subTest(name=name):
                body=archive([(name,b'x')]);p=self.registered(body) if not (self.root/'registry').exists() else None
                if p is None:shutil.rmtree(self.root/'registry');p=self.registered(body)
                self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory');self.assertFalse((self.root/'inventory').exists())

    def test_rejects_duplicate_archive_member(self):
        p=self.registered(archive([('a.txt',b'a'),('a.txt',b'b')]));self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory');self.assertFalse((self.root/'inventory').exists())

    def test_rejects_symlink_member(self):
        info=zipfile.ZipInfo('link');info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
        p=self.registered(archive([(info,b'/etc/passwd')]));self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory')

    def test_rejects_crc_corruption(self):
        body=bytearray(archive([('a.txt',b'UNIQUE_PAYLOAD')]));name_len,extra_len=struct.unpack_from('<HH',body,26);body[30+name_len+extra_len]^=255
        p=self.registered(bytes(body));self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory');self.assertFalse((self.root/'inventory').exists())

    def test_rejects_encrypted_nested_archive(self):
        inner=bytearray(archive([('a.txt',b'value')]));struct.pack_into('<H',inner,6,struct.unpack_from('<H',inner,6)[0]|1);pos=inner.index(b'PK\x01\x02');struct.pack_into('<H',inner,pos+8,struct.unpack_from('<H',inner,pos+8)[0]|1)
        p=self.registered(archive([('inner.zip',inner)]));self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory')

    def test_member_total_count_depth_and_ratio_limits(self):
        cases=[(dict(max_member_bytes=300),archive([('a.txt',b'x'*1000)])),(dict(max_total_bytes=1000),archive([('a.txt',b'x'*900)])),(dict(max_files=1),archive([('a.txt',b'x')])),(dict(max_depth=1),archive([('inner.zip',archive([('deep.txt',b'x')]))])),(dict(max_ratio=2),archive([('a.txt',b'x'*10000)]))]
        for limits,body in cases:
            with self.subTest(limits=limits):
                if (self.root/'registry').exists():shutil.rmtree(self.root/'registry')
                p=self.registered(body)
                with self.assertRaisesRegex(ValueError,next(iter(limits))):contents.inventory(p,self.root/'inventory',**limits)
                self.assertFalse((self.root/'inventory').exists())

    def test_office_internal_limits_and_paths_are_checked_without_exposing_xml_nodes(self):
        body=archive([('word/document.xml',b'x'*10000)])
        p=self.registered(archive([('a.docx',body)]));self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory',max_ratio=2)

    def test_invalid_limits_are_rejected(self):
        p=self.registered(archive([('a.txt',b'x')]))
        for limits in (dict(max_depth=-1),dict(max_files=0),dict(max_member_bytes=True),dict(max_ratio=float('nan')),dict(max_total_bytes=0),dict(max_depth=100)):
            with self.subTest(limits=limits):self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory',**limits)

    def test_output_directory_and_dangling_symlink_are_not_overwritten(self):
        p=self.inventory();before=p.read_bytes();self.assertRaises(ValueError,contents.inventory,self.root/'registry/supplements.json',p.parent);self.assertEqual(p.read_bytes(),before)
        link=self.root/'dangling';link.symlink_to(self.root/'missing');self.assertRaises(ValueError,contents.inventory,self.root/'registry/supplements.json',link);self.assertTrue(link.is_symlink())

    def test_source_and_content_symlinks_are_rejected(self):
        p=self.inventory();d=json.loads(p.read_text());node=p.parent/d['nodes'][-1]['path'];original=self.root/'elsewhere';shutil.move(node,original);node.symlink_to(original);self.assertRaises(ValueError,contents.validate,p)


    def test_source_asset_symlink_is_rejected(self):
        p=self.registered(archive([('a.txt',b'x')]));d=json.loads(p.read_text());source=p.parent/d['assets'][-1]['path'];actual=self.root/'actual.zip';shutil.move(source,actual);source.symlink_to(actual)
        with self.assertRaisesRegex(ValueError,'Symlink'):contents.inventory(p,self.root/'inventory')
        self.assertFalse((self.root/'inventory').exists())

    def test_external_registry_asset_path_is_rejected_without_rewriting_registry(self):
        p=self.registered(archive([('a.txt',b'x')]));data=json.loads(p.read_text());asset=data['assets'][-1];actual=self.root/'external.zip';shutil.move(p.parent/asset['path'],actual);asset['path']='../external.zip';p.write_text(json.dumps(data));before=p.read_bytes()
        with self.assertRaisesRegex(ValueError,'Unsafe'):contents.inventory(p,self.root/'inventory')
        self.assertEqual(p.read_bytes(),before);self.assertFalse((self.root/'inventory').exists())

    def test_office_internal_unsafe_path_and_crc_are_rejected(self):
        bad=bytearray(archive([('word/document.xml',b'UNIQUE_PAYLOAD')]));name_len,extra_len=struct.unpack_from('<HH',bad,26);bad[30+name_len+extra_len]^=255
        for body in (archive([('word/document.xml',b'doc'),('../escape',b'bad')]),bytes(bad)):
            with self.subTest(body_size=len(body)):
                if (self.root/'registry').exists():shutil.rmtree(self.root/'registry')
                p=self.registered(body,'docx');self.assertRaises(ValueError,contents.inventory,p,self.root/'inventory');self.assertFalse((self.root/'inventory').exists())

    def test_office_embedded_archive_is_not_recursively_inventoried(self):
        p=self.registered(archive([('word/document.xml',b'doc'),('word/embeddings/object.zip',archive([('not-a-document-node.txt',b'text')]))]),'docx')
        data=contents.validate(contents.inventory(p,self.root/'inventory',max_depth=0));self.assertEqual(len(data['nodes']),1);self.assertEqual(data['usage']['files_checked'],3)

    def test_atomic_publish_cannot_replace_existing_empty_directory(self):
        source=self.root/'staged';source.mkdir();(source/'sentinel').write_text('preserved');out=self.root/'existing';out.mkdir()
        self.assertRaises(ValueError,contents._publish,source,out);self.assertTrue((source/'sentinel').exists());self.assertEqual(list(out.iterdir()),[])

    def test_cli_inventory_and_validate(self):
        p=self.registered(archive([('a.txt',b'x')]));cli=SCRIPTS/'supplement_contents.py'
        r=subprocess.run([sys.executable,str(cli),'inventory',str(p),'--out',str(self.root/'inventory')],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
        r=subprocess.run([sys.executable,str(cli),'validate',str(self.root/'inventory/contents.json')],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)

if __name__=='__main__':unittest.main()
