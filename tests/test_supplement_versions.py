"""Versioned discovery identities and the observed PLOS supplementary endpoint.

Synthetic source/response bytes only; no external requests or scientific values.
"""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import content_inventory
import supplement_discovery
import supplement_registry as registry


class SupplementVersionTests(unittest.TestCase):
    DOI = '10.1371/journal.pone.0290843'
    PAGE = 'https://journals.plos.org/plosone/article?id='+DOI
    HREF = 'article/file?type=supplementary&id='+DOI+'.s001'
    URL = 'https://journals.plos.org/plosone/'+HREF

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.article = self.root/'article.txt'
        self.article.write_text('Synthetic source, no scientific data')
        self.source = self.root/'source.html'
        self.paper = self.root/'paper.json'
        self.config = dict(paper_id='PMC123456', doi=self.DOI, article_url=self.PAGE,
                           article=self.ref(self.article), sources=[])
        self.html()

    def ref(self, path):
        return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    def html(self, href=None, identities=None, page=None):
        ids = [self.DOI] if identities is None else identities
        self.source.write_text(''.join('<meta name="citation_doi" content="'+i+'">' for i in ids)+
                               '<a href="'+(self.HREF if href is None else href)+'">S1 Data.</a>')
        self.config['sources'] = [dict(kind='html', url=page or self.PAGE, **self.ref(self.source))]
        self.paper.write_text(json.dumps(self.config))

    def jats(self, main_doi=None, main_pmc='PMC123456', nested_doi=None, nested_pmc='PMC654321', archive=False):
        def ids(d, p):
            return (('<article-id pub-id-type="doi">'+d+'</article-id>') if d else '')+(
                ('<article-id pub-id-type="pmcid">'+p+'</article-id>') if p else '')
        self.source.write_text('<article xmlns="urn:jats" xmlns:xlink="http://www.w3.org/1999/xlink">'
            '<front><article-meta>'+ids(main_doi, main_pmc)+'</article-meta></front>'
            '<back><supplementary-material><media xlink:href="https://example.org/supp.pdf">Supplement</media></supplementary-material></back>'
            '<sub-article><front><article-meta>'+ids(nested_doi, nested_pmc)+'</article-meta></front></sub-article></article>')
        self.config['sources'] = [dict(kind='jats', url='https://example.org/article.xml', **self.ref(self.source))]
        if archive:
            docs = self.root/'service.html'; docs.write_text('Endpoint /{id}/supplementaryFiles')
            self.config['archive_service'] = dict(
                url='https://www.ebi.ac.uk/europepmc/webservices/rest/PMC123456/supplementaryFiles',
                documentation=dict(url='https://dev.europepmc.org/RestfulWebService', **self.ref(docs)))
        self.paper.write_text(json.dumps(self.config))

    def cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPTS/'supplements.py'), *map(str,args)], capture_output=True, text=True)

    def discover(self, name='new', version='1.1'):
        out = self.root/name
        args = ['discover', self.paper, '--offline', '--out', out]
        if version is not None: args += ['--supplement-version', version]
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return out/'supplements.json'

    def test_default_and_explicit_legacy_keep_plos_landing(self):
        default = registry.validate(self.discover('default', None))
        explicit = registry.validate(self.discover('explicit', '1.0'))
        self.assertEqual(default['supplement_version'], '1.0')
        self.assertEqual(default['records'], explicit['records'])
        self.assertEqual(default['records'][0]['kind'], 'landing')
        self.assertIsNone(default['records'][0]['filename'])

    def test_manifest_version_controls_offline_replay_not_relabeling_records(self):
        for name,version,other in [('old','1.0','1.1'),('new','1.1','1.0')]:
            path = self.discover(name, version)
            data = json.loads(path.read_text());data['supplement_version']=other
            bad = path.parent/'wrong-version.json';bad.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'not observed'):
                registry.validate(bad)

    def test_legacy_parse_and_pmc_helpers_keep_nested_identities(self):
        self.jats(self.DOI, nested_doi=self.DOI+'.r001')
        text = self.source.read_text()
        self.assertEqual(supplement_discovery.parse('jats', text, self.PAGE)[1], [self.DOI,self.DOI+'.r001'])
        self.assertEqual(registry.pmc_ids(text), ['PMC123456','PMC654321'])
        result = self.cli('discover', self.paper, '--offline', '--out', self.root/'old-jats')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DOI does not match', result.stderr)

    def test_v11_main_article_ids_allow_nested_review_doi_without_using_its_pmcid(self):
        self.jats(self.DOI, nested_doi=self.DOI+'.r001', archive=True)
        data = registry.validate(self.discover())
        self.assertEqual(data['supplement_version'], '1.1')
        self.assertTrue(any(r['kind']=='archive' for r in data['records']))
        self.assertTrue(all(e['identity_verified'] for r in data['records'] for e in r['evidence']))

    def test_v11_wrong_main_doi_cannot_borrow_matching_nested_doi(self):
        self.jats('10.0000/wrong', nested_doi=self.DOI)
        result = self.cli('discover', self.paper, '--offline', '--supplement-version', '1.1', '--out', self.root/'bad')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DOI does not match', result.stderr)
        self.assertFalse((self.root/'bad').exists())

    def test_v11_missing_main_doi_does_not_authorize_nested_identity(self):
        self.jats(None, nested_doi=self.DOI)
        path = self.discover()
        self.assertFalse(registry.validate(path)['records'][0]['evidence'][0]['identity_verified'])
        with patch.object(registry, 'request', side_effect=AssertionError('No external request')):
            fetched = registry.fetch(path, self.root/'fetch')
        self.assertEqual(registry.validate(fetched)['records'][0]['status'], 'failed')

    def test_v11_archive_cannot_borrow_missing_or_wrong_main_pmcid(self):
        for index,pmc in enumerate((None, 'PMC654321')):
            self.jats(self.DOI, main_pmc=pmc, nested_doi=self.DOI, nested_pmc='PMC123456', archive=True)
            result = self.cli('discover', self.paper, '--offline', '--supplement-version', '1.1', '--out', self.root/str(index))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('PMCID', result.stderr)
            self.assertFalse((self.root/str(index)).exists())

    def test_v11_observed_plos_route_is_attachment_without_invented_filename(self):
        data = registry.validate(self.discover())
        record = data['records'][0]
        self.assertEqual((record['kind'],record['url'],record['filename'],record['status']),
                         ('attachment',self.URL,None,'discovered'))
        self.assertEqual(record['evidence'][0]['href'],self.HREF)
        self.assertTrue(record['evidence'][0]['identity_verified'])

    def test_v11_plos_route_requires_exact_host_path_query_owner_and_identity(self):
        variants = [
            self.URL.replace('journals.plos.org','example.org'),
            self.URL.replace('journals.plos.org','journals.plos.org.example.org'),
            self.URL.replace('/plosone/','/other/'),
            self.URL.replace('/article/file','/article/files'),
            self.URL.replace('type=supplementary','type=article'),
            self.URL+'&type=supplementary', self.URL+'&other=1',
            self.URL.replace(self.DOI+'.s001','10.1371/journal.pone.0000000.s001'),
            self.URL.replace('.s001','.r001'), self.URL+'#fragment',
        ]
        for index,href in enumerate(variants):
            with self.subTest(href=href):
                # Keep supplement context even when the query's type is wrong.
                self.html(href)
                self.source.write_text(self.source.read_text().replace('S1 Data.', 'Supplementary data'))
                self.config['sources'][0].update(self.ref(self.source));self.paper.write_text(json.dumps(self.config))
                self.assertFalse(any(r['kind']=='attachment' for r in registry.validate(self.discover(str(index)))['records']))
        self.html(identities=[])
        records = registry.validate(self.discover('identity-free'))['records']
        self.assertFalse(any(r['kind']=='attachment' for r in records))

    def test_v11_fetch_records_actual_response_and_inventory_v10_pins_replays(self):
        path = self.discover()
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as z: z.writestr('xl/workbook.xml','<workbook/>')
        body = stream.getvalue()
        response = dict(requested_url=self.URL, final_url=self.URL, http_status=200,
                        media_type='application/octet-stream', retrieved_at='synthetic', error=None, data=body)
        with patch.object(registry, 'request', return_value=response) as request:
            fetched = registry.fetch(path,self.root/'fetched')
        request.assert_called_once()
        self.assertEqual(request.call_args.args[0], self.URL)
        data = registry.validate(fetched)
        self.assertEqual(data['supplement_version'],'1.1')
        self.assertEqual(data['records'][0]['download']['format'],'xlsx')
        inventory = content_inventory.inventory(fetched,self.root/'inventory')
        document = content_inventory.validate(inventory)
        self.assertEqual(document['content_version'],'1.0')
        self.assertEqual((inventory.parent/document['registry']['path']).read_bytes(), fetched.read_bytes())
        self.assertEqual(document['nodes'][0]['format'],'xlsx')
        shutil.rmtree(fetched.parent)
        moved = self.root/'moved';shutil.move(inventory.parent,moved)
        content_inventory.validate(moved/'contents.json')

    def test_fetch_keeps_legacy_version_and_does_not_request_landing(self):
        path = self.discover('old',None)
        before = path.read_bytes()
        with patch.object(registry, 'request', side_effect=AssertionError('No request for landing')):
            fetched = registry.fetch(path,self.root/'fetch')
        self.assertEqual(fetched.read_bytes(), before)
        self.assertEqual(registry.validate(fetched)['supplement_version'],'1.0')

    def test_unknown_version_rejected_before_output_or_fetch(self):
        result = self.cli('discover', self.paper, '--offline', '--supplement-version', '9.9', '--out', self.root/'unknown')
        self.assertNotEqual(result.returncode,0);self.assertFalse((self.root/'unknown').exists())
        with self.assertRaisesRegex(ValueError, 'supplement_version'):
            registry.discover(self.paper,self.root/'unknown-api',offline=True,supplement_version='9.9')
        self.assertFalse((self.root/'unknown-api').exists())
        path = self.discover('old',None)
        data = json.loads(path.read_text());data['supplement_version']='9.9';path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'supplement_version'):
            registry.validate(path)
        with patch.object(registry,'request',side_effect=AssertionError('No external request')):
            with self.assertRaises(ValueError): registry.fetch(path,self.root/'bad-fetch')
        self.assertFalse((self.root/'bad-fetch').exists())


if __name__=='__main__': unittest.main()
