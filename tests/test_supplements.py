"""Synthetic HTTP fixtures; no external sites or real-paper download assertions."""

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile

from test_extraction import dataset, FIXTURE

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'skills/ecology-meta-extraction/scripts/supplements.py'
BUNDLE=ROOT/'skills/ecology-meta-extraction/scripts/review_bundle.py'


class SupplementTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.requests=[];owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                owner.requests.append(self.path)
                if self.path=='/redirect':
                    self.send_response(302);self.send_header('Location','/files/supp.pdf');self.end_headers();return
                status,kind,data=owner.responses.get(self.path,(404,'text/html',b'not found'))
                self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.addCleanup(self.server.server_close);self.addCleanup(self.server.shutdown)
        self.base='http://127.0.0.1:'+str(self.server.server_port)
        self.pdf=b'%PDF-1.4\n% synthetic test fixture, not scientific data\n%%EOF\n'
        z=io.BytesIO()
        with zipfile.ZipFile(z,'w') as archive:archive.writestr('[Content_Types].xml','types');archive.writestr('word/document.xml','synthetic')
        self.responses={'/files/supp.pdf':(200,'application/pdf',self.pdf),'/files/supp.docx':(200,'application/octet-stream',z.getvalue()),
                        '/files/fake.pdf':(200,'text/html',b'<!doctype html><html>Verify you are human</html>'),
                        '/files/blocked.pdf':(403,'text/html',b'Forbidden'),'/files/large.pdf':(200,'application/pdf',self.pdf+b'x'*5000),
                        '/article':(403,'text/html',b'Forbidden')}
        self.paper=self.root/'paper.json'
        self.html=self.root/'article.html';self.xml=self.root/'article.xml'
        self.html.write_text('<meta name="citation_doi" content="10.0000/unit-test"><a href="main.pdf">Article PDF</a>'
            '<section id="supplementary-material"><a href="files/supp.pdf">Supplementary file</a><a href="files/supp.pdf">Repeated</a></section>'
            '<section id="data-availability"><a href="https://www.ncbi.nlm.nih.gov/bioproject/PRJNA123456">Data repository</a></section>')
        self.xml.write_text('<article xmlns:xlink="http://www.w3.org/1999/xlink"><front><article-meta><article-id pub-id-type="doi">10.0000/unit-test</article-id></article-meta></front>'
            '<back><supplementary-material id="S1"><media xlink:href="supp.pdf">Supplementary file</media></supplementary-material>'
            '<supplementary-material id="S2"><media xlink:href="supp.pdf">Repeated</media></supplementary-material></back></article>')
        self.config={'paper_id':'SYNTHETIC','doi':'10.0000/unit-test','article_url':self.base+'/article',
            'article':self.ref(FIXTURE),'sources':[dict(kind='html',url=self.base+'/article',**self.ref(self.html)),dict(kind='jats',url=self.base+'/xml',**self.ref(self.xml))]}
        self.paper.write_text(json.dumps(self.config))

    def ref(self,path):return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    def cli(self,*args):return subprocess.run([sys.executable,str(CLI),*map(str,args)],capture_output=True,text=True)
    def discover(self,name='discovery',offline=True):
        out=self.root/name;r=self.cli('discover',self.paper,'--out',out,*(['--offline'] if offline else []))
        self.assertEqual(r.returncode,0,r.stderr);return out/'supplements.json'
    def fetch(self,registry,name='fetched',*extra):
        out=self.root/name;r=self.cli('fetch',registry,'--out',out,*extra);self.assertEqual(r.returncode,0,r.stderr);return out/'supplements.json'
    def records(self,p):return json.loads(p.read_text())['records']
    def only_html(self,anchors):
        self.html.write_text('<meta name="citation_doi" content="10.0000/unit-test"><section id="supplementary-material">'+anchors+'</section>')
        self.config['sources']=[dict(kind='html',url=self.base+'/article',**self.ref(self.html))];self.paper.write_text(json.dumps(self.config))

    def test_discover_resolves_relative_href_deduplicates_and_separates_repository(self):
        p=self.discover();records=self.records(p)
        files=[r for r in records if r['kind']=='attachment'];self.assertEqual(len(files),1)
        self.assertEqual(files[0]['url'],self.base+'/files/supp.pdf');self.assertGreaterEqual(len(files[0]['evidence']),3)
        self.assertTrue(any(r['kind']=='repository' for r in records))
        self.assertFalse(any(r.get('url')==self.base+'/main.pdf' for r in records));self.assertEqual(self.requests,[])

    def test_jats_filename_without_download_base_stays_unresolved(self):
        self.config['sources']=self.config['sources'][1:];self.paper.write_text(json.dumps(self.config));p=self.discover()
        self.assertEqual(len(self.records(p)),1);self.assertIsNone(self.records(p)[0]['url']);self.assertEqual(self.records(p)[0]['status'],'unresolved')

    def test_wrong_local_doi_is_rejected_before_output(self):
        self.config['doi']='10.0000/other';self.paper.write_text(json.dumps(self.config))
        r=self.cli('discover',self.paper,'--offline','--out',self.root/'wrong');self.assertNotEqual(r.returncode,0);self.assertFalse((self.root/'wrong').exists())

    def test_page_access_failure_is_preserved_alongside_local_findings(self):
        p=self.discover(offline=False);d=json.loads(p.read_text())
        self.assertTrue(any(o.get('error') and o.get('http_status')==403 for o in d['origins']))
        self.assertTrue(any(r['kind']=='attachment' for r in d['records']))

    def test_real_pdf_docx_fetched_and_repository_never_downloaded(self):
        self.only_html('<a href="files/supp.pdf">Supplement PDF</a><a href="files/supp.docx">Supplement DOCX</a>'
                       '<a href="https://www.ncbi.nlm.nih.gov/bioproject/PRJNA123456">Data repository</a>')
        p=self.discover();original=p.read_bytes();f=self.fetch(p);d=json.loads(f.read_text())
        files=[r for r in d['records'] if r['kind']=='attachment'];self.assertEqual([r['status'] for r in files],['downloaded','downloaded'])
        self.assertEqual({r['download']['format'] for r in files},{'pdf','docx'});self.assertEqual(p.read_bytes(),original)
        self.assertFalse(any('PRJNA' in r for r in self.requests));self.assertEqual(self.cli('validate',f).returncode,0)

    def test_html_403_and_size_limit_are_not_successful_downloads(self):
        self.only_html('<a href="files/fake.pdf">Supplement fake</a><a href="files/blocked.pdf">Supplement blocked</a><a href="files/large.pdf">Supplement large</a>')
        f=self.fetch(self.discover(),'fetched','--max-bytes','1024');d=json.loads(f.read_text())
        self.assertTrue(all(r['status']=='failed' and r['download'] is None for r in d['records']))
        self.assertTrue(all(r['attempts'] for r in d['records']));self.assertEqual(self.cli('validate',f).returncode,0)

    def test_redirect_final_url_is_recorded(self):
        self.only_html('<a href="redirect" download="supp.pdf">Supplement redirect</a>');f=self.fetch(self.discover());r=self.records(f)[0]
        self.assertEqual(r['download']['final_url'],self.base+'/files/supp.pdf');self.assertEqual(r['url'],self.base+'/redirect')

    def test_same_basename_different_urls_are_not_silently_merged(self):
        self.only_html('<a href="one/supp.pdf">Supplement one</a><a href="two/supp.pdf">Supplement two</a>')
        self.assertEqual(len(self.records(self.discover())),2)

    def test_hash_tampering_and_unobserved_url_are_rejected(self):
        p=self.discover();d=json.loads(p.read_text());d['records'][0]['url']=self.base+'/not-observed.pdf';q=p.parent/'forged.json';q.write_text(json.dumps(d))
        self.assertNotEqual(self.cli('validate',q).returncode,0)
        d=json.loads(p.read_text());a=next(a for a in d['assets'] if a['asset_id']==d['origins'][0]['asset_id']);(p.parent/a['path']).write_bytes(b'tampered')
        self.assertNotEqual(self.cli('validate',p).returncode,0)

    def test_output_directories_are_not_overwritten(self):
        p=self.discover();original=p.read_bytes();r=self.cli('discover',self.paper,'--offline','--out',p.parent)
        self.assertNotEqual(r.returncode,0);self.assertEqual(p.read_bytes(),original)
        f=self.fetch(p);self.assertNotEqual(self.cli('fetch',p,'--out',f.parent).returncode,0)

    def test_accession_only_is_preserved_without_guessing_repository_url(self):
        self.html.write_text('<meta name="citation_doi" content="10.0000/unit-test"><section id="data-availability">Reads are deposited as PRJNA123456.</section>')
        self.config['sources']=[dict(kind='html',url=self.base+'/article',**self.ref(self.html))];self.paper.write_text(json.dumps(self.config))
        records=self.records(self.discover());self.assertTrue(any(r['kind']=='repository' for r in records));r=next(r for r in records if r['kind']=='repository')
        self.assertIn('PRJNA123456',r['label']);self.assertIsNone(r['url'])

    def test_documented_archive_route_requires_matching_jats_pmcid(self):
        self.xml.write_text(self.xml.read_text().replace('</article-meta>','<article-id pub-id-type="pmcid">PMC123456</article-id></article-meta>'))
        self.config['paper_id']='PMC123456';self.config['sources'][1].update(self.ref(self.xml))
        docs=self.root/'service.html';docs.write_text('Official endpoint fixture: /{id}/supplementaryFiles')
        self.config['archive_service']={'url':'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC123456/supplementaryFiles?includeInlineImage=no',
             'documentation':dict(url='https://dev.europepmc.org/RestfulWebService',**self.ref(docs))}
        self.paper.write_text(json.dumps(self.config));p=self.discover();self.assertEqual(sum(r['kind']=='archive' for r in self.records(p)),1)
        self.config['archive_service']['url']=self.config['archive_service']['url'].replace(self.config['paper_id'],self.config['paper_id']+'0');self.paper.write_text(json.dumps(self.config))
        r=self.cli('discover',self.paper,'--offline','--out',self.root/'wrong-api');self.assertNotEqual(r.returncode,0);self.assertFalse((self.root/'wrong-api').exists())

    def test_archive_directory_matches_are_metadata_only_and_validated(self):
        z=io.BytesIO()
        with zipfile.ZipFile(z,'w') as archive:archive.writestr('supp.pdf',self.pdf)
        self.responses['/files/supp.zip']=(200,'application/zip',z.getvalue())
        self.only_html('<a href="files/supp.pdf">Supplement PDF</a><a href="files/supp.zip">Supplement archive</a>')
        f=self.fetch(self.discover());d=json.loads(f.read_text());self.assertTrue(d['archive_memberships'])
        self.assertFalse(d['archive_memberships'][0]['extracted']);d['archive_memberships'][0]['member_name']='invented.csv'
        bad=f.parent/'bad-members.json';bad.write_text(json.dumps(d));self.assertNotEqual(self.cli('validate',bad).returncode,0)

    def test_coverage_cannot_be_forged_with_duplicated_observed_record(self):
        self.only_html('<a href="files/supp.pdf">Supplement PDF</a><a href="files/supp.docx">Supplement DOCX</a>')
        p=self.discover();d=json.loads(p.read_text());d['records'][1]=dict(d['records'][0],record_id='R999');bad=p.parent/'duplicate.json';bad.write_text(json.dumps(d))
        self.assertNotEqual(self.cli('validate',bad).returncode,0)

    def test_download_cannot_claim_success_without_attempt_record(self):
        f=self.fetch(self.discover());d=json.loads(f.read_text());r=next(r for r in d['records'] if r['status']=='downloaded');r['attempts']=[]
        bad=f.parent/'no-attempt.json';bad.write_text(json.dumps(d));self.assertNotEqual(self.cli('validate',bad).returncode,0)

    def test_download_attempt_and_error_metadata_must_agree(self):
        f=self.fetch(self.discover());original=json.loads(f.read_text())
        for index,change in enumerate(('attempt','error')):
            d=json.loads(json.dumps(original));r=next(r for r in d['records'] if r['status']=='downloaded')
            if change=='attempt':r['attempts'][-1].update(requested_url=self.base+'/other',final_url=self.base+'/other',http_status=403,media_type='text/html')
            else:r['download']['error']='HTTP 403'
            bad=f.parent/('bad-request-'+str(index)+'.json');bad.write_text(json.dumps(d));self.assertNotEqual(self.cli('validate',bad).returncode,0)

    def test_origin_error_cannot_silently_erase_readable_source_coverage(self):
        p=self.discover();d=json.loads(p.read_text())
        for origin in d['origins']:origin['error']='ignore this supplied source'
        d['records']=[];bad=p.parent/'suppressed.json';bad.write_text(json.dumps(d));self.assertNotEqual(self.cli('validate',bad).returncode,0)

    def test_identity_free_url_is_not_authorized_by_verified_filename_mention(self):
        self.html.write_text(self.html.read_text().replace('<meta name="citation_doi" content="10.0000/unit-test">',''))
        self.config['sources'][0].update(self.ref(self.html));self.paper.write_text(json.dumps(self.config))
        f=self.fetch(self.discover());r=next(r for r in self.records(f) if r['kind']=='attachment')
        self.assertEqual(r['status'],'failed');self.assertNotIn('/files/supp.pdf',self.requests)

    def test_download_validation_rechecks_owning_url_identity(self):
        self.only_html('<a href="files/supp.pdf">Supplement PDF</a>');f=self.fetch(self.discover());d=json.loads(f.read_text())
        asset=next(a for a in d['assets'] if a['asset_id']==d['origins'][0]['asset_id']);p=f.parent/asset['path']
        body=p.read_text().replace('<meta name="citation_doi" content="10.0000/unit-test">','');p.write_text(body)
        asset.update(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)
        for evidence in d['records'][0]['evidence']:evidence['identity_verified']=False
        bad=f.parent/'identity-free-download.json';bad.write_text(json.dumps(d));self.assertNotEqual(self.cli('validate',bad).returncode,0)

    def test_heading_context_and_jats_uri_preserve_supplement_landing(self):
        self.html.write_text('<meta name="citation_doi" content="10.0000/unit-test"><section><h2>Supplementary Materials</h2><p><a href="s1">Online material</a></p></section>')
        self.xml.write_text(self.xml.read_text().replace('</back>','<app><title>Supplementary Materials</title><p><uri xlink:href="'+self.base+'/s1">'+self.base+'/s1</uri></p></app></back>'))
        self.config['sources'][0].update(self.ref(self.html));self.config['sources'][1].update(self.ref(self.xml));self.paper.write_text(json.dumps(self.config))
        landings=[r for r in self.records(self.discover()) if r['kind']=='landing']
        self.assertEqual(len(landings),1);self.assertGreaterEqual(len(landings[0]['evidence']),2)

    def test_successful_attempt_cannot_be_hidden_by_discovered_status(self):
        f=self.fetch(self.discover());d=json.loads(f.read_text());r=next(r for r in d['records'] if r['status']=='downloaded');r['status']='discovered';r['download']=None
        bad=f.parent/'hidden-download.json';bad.write_text(json.dumps(d));self.assertNotEqual(self.cli('validate',bad).returncode,0)

    def test_references_and_nutrient_supplementation_are_not_attachments(self):
        self.html.write_text('<meta name="citation_doi" content="10.0000/unit-test"><section><h2>References</h2><a href="https://scholar.google.com/lookup?title=Maternal+folic+acid+supplementation">Maternal folic acid supplementation</a>'
                            '<a href="other-paper-s001.pdf">Supplementary material of cited paper</a></section>')
        self.config['sources']=[dict(kind='html',url=self.base+'/article',**self.ref(self.html))];self.paper.write_text(json.dumps(self.config))
        self.assertEqual(self.records(self.discover()),[])

    def test_paper_alias_cannot_duplicate_same_article_registry_binding(self):
        f=self.fetch(self.discover());ex=self.root/'extraction.json';ex.write_text(json.dumps(dataset()));link=self.root/'linkage.json'
        subprocess.run([sys.executable,str(BUNDLE),'init',str(ex),'--out',str(link)],check=True,capture_output=True,text=True)
        def attach(src,reg,out):return subprocess.run([sys.executable,str(BUNDLE),'add-supplements',str(src),str(reg),'--source-id','S1','--study-id','E1','--reason','Same source','--reviewer','Test','--out',str(out)],capture_output=True,text=True)
        first=self.root/'first-link.json';self.assertEqual(attach(link,f,first).returncode,0)
        d=json.loads(f.read_text());d['paper']['paper_id']='SYNTHETIC_ALIAS';alias=f.parent/'alias.json';alias.write_text(json.dumps(d))
        second=self.root/'duplicate-link.json';self.assertNotEqual(attach(first,alias,second).returncode,0);self.assertFalse(second.exists())

    def test_add_to_bundle_requires_correct_paper_and_preserves_facts_after_move(self):
        f=self.fetch(self.discover());ex=self.root/'extraction.json';data=dataset();ex.write_text(json.dumps(data));link=self.root/'linkage.json'
        r=subprocess.run([sys.executable,str(BUNDLE),'init',str(ex),'--out',str(link)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
        bound=self.root/'with-supplements.json'
        args=['add-supplements',link,f,'--source-id','S1','--study-id','E1','--reason','Synthetic same article source, not research.','--reviewer','Test agent','--out',bound]
        r=subprocess.run([sys.executable,str(BUNDLE),*map(str,args)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
        pack=self.root/'package';r=subprocess.run([sys.executable,str(BUNDLE),'build',str(bound),'--out',str(pack)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
        b=json.loads((pack/'bundle.json').read_text());self.assertEqual(b['supplements'][0]['downloaded'],1)
        downloaded=next(r for r in b['supplements'][0]['records'] if r['status']=='downloaded')
        self.assertEqual((pack/downloaded['file_path']).read_bytes(),self.pdf)
        self.assertIn('unparsed',(pack/'review.md').read_text().lower());stored=json.loads((pack/'reported/extraction.json').read_text())
        self.assertEqual(stored['observations'],data['observations']);self.assertEqual(len(stored['sources']),len(data['sources']))
        moved=self.root/'moved';shutil.move(pack,moved);self.server.shutdown()
        r=subprocess.run([sys.executable,str(BUNDLE),'build',str(moved/'linkage.json'),'--out',str(self.root/'rebuilt')],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
        wrong=json.loads(f.read_text());wrong['paper']['article_asset_id']=next(a['asset_id'] for a in wrong['assets'] if a['role']=='origin');w=f.parent/'wrong-paper.json';w.write_text(json.dumps(wrong))
        r=subprocess.run([sys.executable,str(BUNDLE),'add-supplements',str(link),str(w),'--source-id','S1','--study-id','E1','--reason','wrong','--reviewer','Test','--out',str(self.root/'wrong-link.json')],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertFalse((self.root/'wrong-link.json').exists())


if __name__=='__main__':unittest.main()
