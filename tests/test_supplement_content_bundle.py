"""B4 integration: source-backed sidecars stay separate and portable."""
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest

import test_supplement_candidates as b3

sys.path.insert(0, str(b3.SCRIPTS))
from extraction import digest
from supplement_bundle import add as add_supplements

CLI = b3.SCRIPTS/'review_bundle.py'


class ContentBundleTests(unittest.TestCase):
    # Reuse fixture builders, not the B3 test class (which repeats all its tests).
    fixture = b3.CandidateTests.fixture
    linkage = b3.CandidateTests.linkage
    save = b3.CandidateTests.save

    def setUp(self):
        b3.CandidateTests.setUp(self)
        data = self.fixture(); self.link = self.linkage(data)
        self.bound = self.root/'bound.json'
        add_supplements(self.link, self.root/'registry/supplements.json', 'S1', ['E1'], 'Synthetic article binding', 'Test', self.bound)

    def cli(self, *args, no_site=False):
        return subprocess.run([sys.executable]+(['-S'] if no_site else [])+[str(CLI), *map(str,args)], capture_output=True, text=True)

    def attach(self, source='S1', input=None, out=None):
        out = out or self.root/'attached/linkage.json'
        r = self.cli('add-candidates', input or self.bound, self.path, '--source-id', source,
                     '--reason', 'Explicit synthetic content association', '--reviewer', 'Test', '--out', out)
        return r, out

    def checked_pack(self, link, out):
        r = self.cli('build', link, '--out', out); self.assertEqual(r.returncode,0,r.stderr)
        report = json.loads((out/'bundle.json').read_text())
        for item in report['files']:
            self.assertEqual(digest(out/item['path']), item['sha256'])
        for md in out.rglob('*.md'):
            for target in re.findall(r'\]\(([^)]+)\)', md.read_text()):
                if '://' not in target and not target.startswith('#'):
                    self.assertTrue((md.parent/target.split('#')[0]).exists(), (md,target))
        return report

    def test_cli_association_build_move_rebuild_keeps_bytes_and_positive_checks(self):
        original = self.path.read_bytes(); old = (self.root/'old.json').read_bytes()
        (self.path.parent/'private-extra.txt').write_text('not part of artifact')
        r, attached = self.attach(); self.assertEqual(r.returncode,0,r.stderr)
        entry = json.loads(attached.read_text())['supplements'][0]
        self.assertEqual(entry['candidate_association']['review']['status'],'unreviewed')
        self.assertTrue(entry['candidate_association']['reason'])
        report = self.checked_pack(attached,self.root/'package')
        summary = report['supplements'][0]; self.assertEqual(summary['content_status'],'unparsed')
        content = summary['attachment_content']; self.assertEqual(content['candidate_count'],1)
        self.assertFalse(report['analysis_ready']); self.assertEqual(content['unknown_plus_minus_count'],0)
        portable = json.loads((self.root/'package/linkage.json').read_text())
        candidate_path = self.root/'package'/portable['supplements'][0]['candidate_artifact']['path']
        self.assertEqual(candidate_path.read_bytes(),original)
        self.assertFalse(list((self.root/'package').rglob('private-extra.txt')))
        cross = json.loads((self.root/'package'/content['crosscheck']['path']).read_text())
        self.assertEqual(cross['linkage_sha256'],digest(self.root/'package/linkage.json'))
        self.assertEqual(next(c for c in cross['checks'] if c['field']=='mean')['result'],'equal')
        self.assertEqual((self.root/'old.json').read_bytes(),old); self.assertEqual(self.path.read_bytes(),original)
        moved = self.root/'other-root/moved'; moved.parent.mkdir(); shutil.move(self.root/'package',moved)
        for name in ('candidates','registry','readings','inventory'): shutil.rmtree(self.root/name)
        for name in ('article.txt','old.json', 'bound.json', 'linkage.json'): (self.root/name).unlink()
        rebuilt = self.checked_pack(moved/'linkage.json',self.root/'rebuilt')
        self.assertEqual(rebuilt['linked_estimates'],report['linked_estimates'])
        self.assertEqual(rebuilt['evidence_audit_summary'],report['evidence_audit_summary'])

    def test_missing_binding_wrong_source_and_duplicate_rejected(self):
        for source,input in [('S1',self.link),('OTHER',self.bound)]:
            r,out=self.attach(source,input); self.assertNotEqual(r.returncode,0); self.assertFalse(out.exists())
        r,out=self.attach(); self.assertEqual(r.returncode,0,r.stderr)
        again=self.root/'again.json'; r,_=self.attach(input=out,out=again)
        self.assertNotEqual(r.returncode,0); self.assertFalse(again.exists())

    def test_wrong_paper_sha_doi_and_study_scope_rejected(self):
        base=self.fixture()
        for key,value in [('paper_id','OTHER'),('article_sha256','0'*64),('doi','10.1/wrong')]:
            data=copy.deepcopy(base);self.linkage(data);data[key]=value;self.save(data)
            r,out=self.attach();self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())
            self.assertIn('Candidate paper/article SHA/DOI',r.stderr)
        data=copy.deepcopy(base);self.linkage(data)
        old=json.loads((self.root/'old.json').read_text());old['studies'].append(dict(copy.deepcopy(old['studies'][0]),study_id='E2'))
        (self.root/'old.json').write_text(json.dumps(old))
        bound=json.loads(self.bound.read_text());bound['extraction']['sha256']=digest(self.root/'old.json');self.bound.write_text(json.dumps(bound))
        data['mappings'][0]['context']['study_id']='E2';data['mappings'][0]['target_content_sha256']=b3.candidates.target_content_sha256(old);self.save(data)
        r,out=self.attach();self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())
        self.assertIn('explicit supplement source/study scope',r.stderr)

    def test_tampering_after_association_and_forged_readings_rejected(self):
        r,out=self.attach();self.assertEqual(r.returncode,0,r.stderr)
        self.path.write_text(self.path.read_text()+' ')
        r=self.cli('build',out,'--out',self.root/'bad');self.assertNotEqual(r.returncode,0);self.assertFalse((self.root/'bad').exists())
        data=self.fixture();self.save(data)
        readings=self.path.parent/'readings/readings.json';rd=json.loads(readings.read_text());rd['documents'][0]['tables'][0]['rows'][0]['cells'][0]['text']='99'
        readings.write_text(json.dumps(rd));data['readings']['sha256']=digest(readings);self.save(data)
        r,out=self.attach(out=self.root/'forged.json');self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())

    def test_symlink_candidate_and_referenced_asset_rejected(self):
        original=self.path;alias=self.root/'alias';alias.symlink_to(self.path.parent,target_is_directory=True);self.path=alias/'candidates.json'
        r,out=self.attach();self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists());self.path=original
        asset=next((self.path.parent/'readings/contents/objects').iterdir());backup=self.root/'asset-backup';shutil.move(asset,backup);asset.symlink_to(backup)
        r,out=self.attach();self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())

    def test_existing_output_is_not_overwritten(self):
        out=self.root/'keep.json';out.write_text('retain')
        r,_=self.attach(out=out);self.assertNotEqual(r.returncode,0);self.assertEqual(out.read_text(),'retain')

    def test_legacy_text_binding_build_without_optional_dependencies(self):
        r=self.cli('build',self.bound,'--out',self.root/'legacy',no_site=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertNotIn('attachment_content',json.loads((self.root/'legacy/bundle.json').read_text())['supplements'][0])


if __name__ == '__main__': unittest.main()
