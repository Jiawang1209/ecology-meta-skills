"""Run V3.0 on selected existing papers; no attachment statistics are parsed."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/'skills/ecology-meta-extraction/scripts'


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def run(config_dir,prior,out,cases):
    out.mkdir(parents=True,exist_ok=False)
    for pmc in cases:
        folder=out/pmc;folder.mkdir();steps=[]
        def cli(script,*args):
            command=[sys.executable,str(SCRIPTS/script),*map(str,args)]
            r=subprocess.run(command,capture_output=True,text=True)
            steps.append(dict(command=command,finished_utc=datetime.now(timezone.utc).isoformat(),returncode=r.returncode,stdout=r.stdout,stderr=r.stderr))
            (folder/'steps.json').write_text(json.dumps(steps,indent=2)+'\n')
            if r.returncode:raise RuntimeError(pmc+': '+r.stderr)
        cli('supplements.py','discover',config_dir/(pmc+'.json'),'--out',folder/'discovery')
        discovered=folder/'discovery/supplements.json';print(pmc,'discovered',flush=True)
        cli('supplements.py','fetch',discovered,'--out',folder/'retrieval')
        registry=folder/'retrieval/supplements.json';cli('supplements.py','validate',registry)
        ledger=read(registry);assets={a['asset_id']:a for a in ledger['assets']};article=assets[ledger['paper']['article_asset_id']]
        previous=prior/pmc;old=read(previous/'reported/extraction.json')
        source_ids=[s['source_id'] for s in old['sources'] if s['sha256']==article['sha256']]
        if len(source_ids)!=1:raise ValueError('Trial requires one explicit matching article source')
        sid=source_ids[0];study_ids=[s['study_id'] for s in old['studies'] if sid in s['source_ids']]
        args=['add-supplements',previous/'linkage.json',registry,'--source-id',sid]
        for study in study_ids:args.extend(['--study-id',study])
        args.extend(['--reason','Same verified paper identity and original-article SHA-256; attachment content remains unparsed.',
                     '--reviewer','Parent AI V3 validation','--source-checked','--out',folder/'linkage-v3.json'])
        cli('review_bundle.py',*args)
        cli('review_bundle.py','build',folder/'linkage-v3.json','--out',folder/'review-package')
        pack=folder/'review-package';stored=read(pack/'reported/extraction.json');bundle=read(pack/'bundle.json')
        assert stored['observations']==old['observations'] and stored['studies']==old['studies']
        assert (pack/'linked-estimates.csv').read_bytes()==(previous/'linked-estimates.csv').read_bytes()
        assert read(pack/'evidence-audit/audit.json')==read(previous/'evidence-audit/audit.json')
        for asset in bundle['files']:assert sha(pack/asset['path'])==asset['sha256']
        result=dict(pmcid=pmc,records=len(ledger['records']),downloaded_records=sum(r['status']=='downloaded' for r in ledger['records']),
            failed_records=sum(r['status']=='failed' for r in ledger['records']),archive_memberships=ledger['archive_memberships'],
            original_facts_unchanged=True,linked_csv_unchanged=True,evidence_audit_unchanged=True,all_package_hashes_verified=True,contents_parsed=False)
        (folder/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
        print(pmc,'registered and packaged:',result['downloaded_records'],'downloads,',result['failed_records'],'failed links',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config-dir',type=Path,required=True);p.add_argument('--prior-packages',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--case',action='append',required=True);a=p.parse_args()
    run(a.config_dir.resolve(),a.prior_packages.resolve(),a.out.resolve(),a.case)
