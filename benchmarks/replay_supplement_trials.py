"""Reindex captured V3 development trials offline, then rebuild portable reviews.

Not a downloader or a trust override: every copied asset and final ledger is
verified. Prior parser outputs remain separate historical test evidence.
"""

import argparse
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/'skills/ecology-meta-extraction/scripts';sys.path.insert(0,str(SCRIPTS))
from extraction import digest,load,save_new
from supplement_registry import origin_candidates,base_status,memberships,validate,pinned


def replay(paths,prior,out):
    out.mkdir(parents=True,exist_ok=False)
    summaries=[]
    for path in paths:
        data=copy.deepcopy(load(path));pmc=data['paper']['paper_id']
        if not re.fullmatch('PMC[0-9]+',pmc):raise ValueError('Real-trial replay requires a PMCID')
        folder=out/pmc;ledger_dir=folder/'registration';ledger_dir.mkdir(parents=True)
        for asset in data['assets']:
            original=pinned(asset,path.parent);target=ledger_dir/'assets'/original.name;target.parent.mkdir(exist_ok=True)
            shutil.copy2(original,target);asset['path']=str(target.relative_to(ledger_dir))
        old={(r['kind'],r['url'],r.get('filename')):r for r in data['records']}
        counter=max((int(r['record_id'][1:]) for r in data['records']),default=0);records=[]
        for candidate in origin_candidates(data,ledger_dir):
            key=(candidate['kind'],candidate['url'],candidate.get('filename'))
            if key in old:record=old[key];record.update(candidate)
            else:
                counter+=1
                record=dict(record_id='R'+format(counter,'03d'),**candidate,status=base_status(candidate['kind'],candidate['url']),download=None,attempts=[],
                    content_status='unparsed',classification='unclassified',associations=[],review={'status':'unreviewed','reviewer':None,'notes':''})
            records.append(record)
        data['records']=records;data['archive_memberships']=memberships(data)
        data['development_replay']={'captured_registry_sha256':digest(path),'network_requested':False,
                                   'note':'Final parser declarations regenerated from unchanged saved sources; acquired bytes and request attempts retained.'}
        registry=ledger_dir/'supplements.json';save_new(registry,data);validate(registry)
        previous=prior/pmc;extraction=load(previous/'reported/extraction.json');assets={a['asset_id']:a for a in data['assets']}
        article=assets[data['paper']['article_asset_id']]
        matches=[s['source_id'] for s in extraction['sources'] if s['sha256']==article['sha256']]
        if len(matches)!=1:raise ValueError('Expected one explicit article source')
        sid=matches[0];study_ids=[s['study_id'] for s in extraction['studies'] if sid in s['source_ids']]
        args=['add-supplements',str(previous/'linkage.json'),str(registry),'--source-id',sid]
        for study in study_ids:args.extend(['--study-id',study])
        args.extend(['--reason','Same verified paper DOI/PMCID and original PDF SHA-256; attachment contents unparsed.',
                     '--reviewer','Parent AI validation','--source-checked','--out',str(folder/'linkage-v3.json')])
        logs=[]
        for command in [[sys.executable,str(SCRIPTS/'review_bundle.py'),*args],
                        [sys.executable,str(SCRIPTS/'review_bundle.py'),'build',str(folder/'linkage-v3.json'),'--out',str(folder/'review-package')]]:
            result=subprocess.run(command,capture_output=True,text=True);logs.append(dict(command=command,returncode=result.returncode,stdout=result.stdout,stderr=result.stderr))
            if result.returncode:raise RuntimeError(result.stderr)
        save_new(folder/'steps.json',logs)
        pack=folder/'review-package';stored=load(pack/'reported/extraction.json');bundle=load(pack/'bundle.json')
        assert stored['observations']==extraction['observations'] and stored['studies']==extraction['studies']
        assert (pack/'linked-estimates.csv').read_bytes()==(previous/'linked-estimates.csv').read_bytes()
        assert load(pack/'evidence-audit/audit.json')==load(previous/'evidence-audit/audit.json')
        for asset in bundle['files']:assert digest(pack/asset['path'])==asset['sha256']
        summary=dict(pmcid=pmc,downloaded=sum(r['status']=='downloaded' for r in records),failed=sum(r['status']=='failed' for r in records),
                     records=len(records),package_files=len(bundle['files']),original_facts_unchanged=True,linked_csv_unchanged=True,
                     original_evidence_audit_unchanged=True,network_requested_in_replay=False,contents_parsed=False)
        save_new(folder/'verification.json',summary);summaries.append(summary);print(summary,flush=True)
    save_new(out/'summary.json',summaries)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--registry',type=Path,action='append',required=True);p.add_argument('--prior-packages',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    replay([x.resolve() for x in a.registry],a.prior_packages.resolve(),a.out.resolve())
