"""Summarize the five-paper V2.2 validation, without inventing figure gold values."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


CASES=['PMC9606763','PMC12196170','PMC9226683','PMC5770617','PMC9944454']
MODES=['fresh_table','fresh_unsupported_geometry','reused_figure_replay','fresh_figure','fresh_figure']


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def score(packages, reference, out):
    rows, estimates, cells=[],[],[]
    refs=read(reference)
    for pmc,mode in zip(CASES,MODES):
        folder=packages/pmc;bundle=read(folder/'bundle.json')
        reported=read(folder/'reported/extraction.json');inputs=read(folder/'inputs/extraction.json')
        assert reported['observations']==inputs['observations'], 'Reported facts changed in export'
        for f in bundle['files']:assert sha(folder/f['path'])==f['sha256'],(pmc,f['path'])
        assert bundle['analysis_ready'] is False
        for observation in reported['observations']:
            assert observation['review']['status']!='human_reviewed'
            if pmc=='PMC9606763':
                group=observation['fields']['group']['value']
                expected=next(r for r in refs if r['group']==group)
                for field in ('mean','se'):
                    value=observation['fields'][field]['value']
                    cells.append(dict(pmcid=pmc,group=group,field=field,reference=expected[field],actual=value,match=value==expected[field]))
            else:
                for field in ('mean','sd','se'):assert observation['fields'][field]['value'] is None,(pmc,field)
        for row in bundle['linked_estimates']:
            estimates.append(dict(pmcid=pmc,**{k:row.get(k) for k in ('observation_id','group_id','timepoint_id','context.outcome','context.unit',
                'context.design_n','context.sampled_n','context.analysed_n','context_status.analysed_n','value_origin','mean_estimate',
                'lower_endpoint_estimate','upper_endpoint_estimate','lower_error_estimate','upper_error_estimate','error_type',
                'lower_endpoint_status','upper_endpoint_status','link_review_status') + tuple(
                    'context_' + attribute + '.' + key
                    for key in ('design_n','sampled_n','analysed_n') for attribute in ('count_unit','scope'))}))
        rows.append(dict(pmcid=pmc,mode=mode,observations=len(reported['observations']),figures=len(bundle['figures']),
                         links=len(bundle['linked_estimates']),unlinked_groups=len(bundle['unlinked']),
                         explicit_missing_reported_means=sum(o['fields']['mean']['value'] is None for o in reported['observations']),
                         open_blocking_issues=sum(i['status']=='open' and i['severity']=='blocking' for i in reported['issues']),
                         audit_unresolved=bundle['evidence_audit_summary']['unresolved_groups'],
                         file_hashes_verified=len(bundle['files'])))
    assert all(c['match'] for c in cells)
    out.mkdir(parents=True,exist_ok=False)
    result={'date':'2026-11-03','cases':rows,'totals':{'papers':len(rows),'observations':sum(r['observations'] for r in rows),
            'figure_links':len(estimates),'author_table_cells':len(cells),'matching_author_table_cells':sum(c['match'] for c in cells),
            'unresolved_audit_groups':sum(r['audit_unresolved'] for r in rows)},
            'limits':'Purposive five-paper workflow test. Four fresh cases plus one reused figure replay. Only eight author table cells have numerical references; no original numerical gold for plotted means. No human gold or general accuracy claim.'}
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for name,data in [('author-table-comparison.csv',cells),('digitized-estimates.csv',estimates)]:
        with (out/name).open('w',newline='',encoding='utf-8') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--packages',type=Path,required=True)
    parser.add_argument('--reference',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();score(args.packages,args.reference,args.out)
