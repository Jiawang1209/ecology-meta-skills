#!/usr/bin/env python3
"""Create explicit linkage drafts and portable, non-analysis-ready review packs."""

import argparse
import contextlib
import copy
import io
from pathlib import Path
import shutil
import sys
import tempfile

from extraction import digest, export, load, save_new, source_reference, validate, write_csv
from evidence_audit import audit, write_report
from linkage import assess, pinned
from supplement_bundle import add as add_supplements, assess_bindings, package as package_supplements


def init(path, figures, out):
    if out.exists():raise ValueError('Output file already exists: ' + str(out))
    path = path.resolve();data=load(path)
    errors, _ = validate(data, path.parent, check_files=True)
    if errors:raise ValueError('\n'.join(errors))
    draft={'linkage_version':'1.0', 'extraction':{'path':source_reference(path,out.resolve().parent),'sha256':digest(path)},'figures':[]}
    for index, config_path in enumerate(figures,1):
        config_path=config_path.resolve();config=load(config_path)
        from digitize import validate_and_convert
        validate_and_convert(config,config_path.parent)
        candidates=[s['source_id'] for s in data['sources'] if s['sha256']==config['source']['sha256']]
        draft['figures'].append({'figure_id':'F'+str(index),
            'config':{'path':source_reference(config_path,out.resolve().parent),'sha256':digest(config_path)},
            'source_id':candidates[0] if len(candidates)==1 else None,
            'context':{'study_id':None,'comparison_id':None,'timepoint_id':None,
                       'outcome':config['target']['outcome'],'unit':config['target'].get('unit'),'fields':{},'study_fields':{}},
            'outcome_alias_reason':None,
            'links':[{'figure_group_id':p['group_id'],'status':'unresolved','observation_id':None,
                      'expected_group_id':None,'reason':'No observation association has been checked.',
                      'evidence':[],'review':{'status':'unreviewed','reviewer':None,'notes':''}}
                     for p in config['points']]})
    save_new(out,draft)
    print('Created explicit linkage draft; no groups were automatically joined: '+str(out))


def build(path, out):
    if out.exists():raise ValueError('Output directory already exists: '+str(out))
    path=path.resolve();manifest=load(path)
    extraction_input=load(pinned(manifest.get('extraction'),path.parent,'extraction'))
    registries=assess_bindings(manifest,extraction_input,path.parent)
    analysis=assess(manifest,path.parent)
    out=out.absolute();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ecology-review-',dir=out.parent) as temporary:
        stage=Path(temporary)/'package';stage.mkdir();(stage/'sources').mkdir();(stage/'inputs').mkdir()
        copied={}
        def copy_source(source, expected):
            if digest(source)!=expected:raise ValueError('Source changed during build: SHA-256 mismatch')
            if expected not in copied:
                target=stage/'sources'/(expected+source.suffix.lower())
                shutil.copy2(source,target)
                if digest(target)!=expected:raise ValueError('Copied source SHA-256 mismatch')
                copied[expected]=target
            return copied[expected]
        extraction=copy.deepcopy(analysis['extraction'])
        for source in extraction['sources']:
            original=(analysis['extraction_path'].parent/source['path']).resolve()
            target=copy_source(original,source['sha256'])
            source['path']=source_reference(target,stage/'inputs')
        extraction_path=stage/'inputs/extraction.json';save_new(extraction_path,extraction)
        audit_records=[]
        portable_manifest=copy.deepcopy(manifest)
        portable_manifest['extraction']={'path':'inputs/extraction.json','sha256':digest(extraction_path)}
        supplement_summaries=package_supplements(registries,portable_manifest,stage,copy_source)
        figure_entries=[]
        log=io.StringIO()
        with contextlib.redirect_stdout(log):
            export(extraction_path,stage/'reported')
            for index, item in enumerate(analysis['figures']):
                folder=stage/'figures'/item['directory'];inputs=folder/'input';inputs.mkdir(parents=True)
                config=copy.deepcopy(item['config']);config_path=item['path']
                source=(config_path.parent/config['source']['path']).resolve()
                target=copy_source(source,config['source']['sha256'])
                config['source']['path']=source_reference(target,inputs)
                for key,name in [('page_image','page.png'),('panel_image','panel.png')]:
                    source=(config_path.parent/config[key]['path']).resolve()
                    if digest(source)!=config[key]['sha256']:raise ValueError('Figure asset changed during build: SHA-256 mismatch')
                    shutil.copy2(source,inputs/name);config[key]['path']=name
                saved=inputs/'digitization.json';save_new(saved,config)
                from digitize import convert
                convert(saved,folder/'result')
                new_ref={'path':str(saved.relative_to(stage)),'sha256':digest(saved)}
                portable_manifest['figures'][index]['config']=new_ref
                # External results fields are never trusted or propagated.
                portable_manifest['figures'][index].pop('results',None)
                final=folder/'result/digitization.json';results=folder/'result/results.json'
                figure_entries.append({'figure_id':item['record']['figure_id'],
                    'original_config_sha256':manifest['figures'][index]['config']['sha256'],
                    'config':{'path':str(final.relative_to(stage)),'sha256':digest(final)},
                    'results':{'path':str(results.relative_to(stage)),'sha256':digest(results)},
                    'overlay':str((folder/'result/overlay.png').relative_to(stage))})
                for link in item['record']['links']:
                    if link['status']=='linked':
                        audit_records.append({'link_id':'L'+str(len(audit_records)+1),
                            'figure_id':item['record']['figure_id'],'figure_group_id':link['figure_group_id'],
                            'observation_id':link['observation_id'],
                            'fields':{'association':{'evidence':copy.deepcopy(link['evidence'])}}})
            write_report(audit(extraction,extraction_path.parent,extra_records=audit_records),stage/'evidence-audit',write_csv)
        (stage/'build.log').write_text(log.getvalue().replace(str(stage),'.'),encoding='utf-8')
        save_new(stage/'linkage.json',portable_manifest)
        if any('attachment_content' in summary for summary in supplement_summaries):
            from supplement_content_bundle import crosscheck
            crosscheck(supplement_summaries,stage/'linkage.json',stage)
        rows=analysis['linked_estimates'];columns=sorted({k for r in rows for k in r})
        write_csv(stage/'linked-estimates.csv',columns or ['figure_id','figure_group_id','observation_id','mean_estimate'],rows)
        evidence_rows=analysis['link_evidence']
        write_csv(stage/'link-evidence.csv',['figure_id','figure_group_id','observation_id','source_id','locator','quote','page'],evidence_rows)
        audit_report=load(stage/'evidence-audit/audit.json')
        report={'bundle_version':'1.0','analysis_ready':False,
                'input_linkage_sha256':digest(path),'input_extraction_sha256':manifest['extraction']['sha256'],
                'limits':'Explicit context and file integrity checks do not prove scientific meaning, visibility, independence or human review. Estimates never replace reported values.',
                'figures':figure_entries,'linked_estimates':rows,'unlinked':analysis['unlinked'],
                'linkage_audit_records':audit_records,
                'warnings':analysis['warnings'],'evidence_audit_summary':audit_report['summary']}
        if supplement_summaries:report['supplements']=supplement_summaries
        lines=['# Unified extraction review','',extraction['protocol']['question'],'',
               'Not analysis-ready. Reported statistics and digitized estimates remain separate.',
               'No sample counts, units, statistics or review states were promoted automatically.','',
               '## Coverage','',f"Observations: {len(extraction['observations'])}; figures: {len(figure_entries)}; linked estimates: {len(rows)}; unlinked/excluded groups: {len(analysis['unlinked'])}.",
               f"Unresolved quote/page checks: {audit_report['summary']['unresolved_groups']}.",
               '', '## Files','',
               '- [Reported observations and evidence](reported/review.md)',
               '- [Context plus separate estimates](linked-estimates.csv)',
               '- [Source/page evidence checks, including linkage claims](evidence-audit/review.md)',
               '- [Linkage manifest for replay](linkage.json)',
               '- [Complete machine-readable review](bundle.json)',
               '', '## Figure QA','']
        lines.extend('- '+f['figure_id']+': [overlay]('+f['overlay']+')' for f in figure_entries)
        lines.extend(['','## Unlinked or excluded groups',''])
        lines.extend('- '+r['figure_id']+'/'+r['figure_group_id']+' ['+r['status']+']: '+r['reason'] for r in analysis['unlinked'])
        if supplement_summaries:
            has_content=any('attachment_content' in summary for summary in supplement_summaries)
            if has_content:
                lines.extend(['','## Supplements — immutable V3.0 registration snapshot','',
                              'The registry retains its historical unparsed content status. Current reading scope, replay results and candidate coverage appear in the Attachment content sections below. No attachment statistics or review states were promoted.'])
            else:
                lines.extend(['','## Supplements — contents unparsed','',
                              'Files/archives and directory names are registered only. No attachment statistics or review states were promoted.'])
            for summary in supplement_summaries:
                lines.append('- '+summary['paper_id']+': [registry]('+summary['registry']['path']+'); downloaded '+str(summary['downloaded'])
                             +'; failed '+str(summary['failed'])+'; unresolved '+str(summary['unresolved'])
                             +'; source access failures '+str(summary['source_access_failures'])+'; association '+summary['association_review']['status'])
                for record in summary['records']:
                    label=str(record.get('filename') or record['label'])
                    if record.get('file_path'):label='['+label+']('+record['file_path']+')'
                    lines.append('  - '+record['record_id']+' ['+record['status']+']: '+label+('; historical registry status: unparsed' if has_content else '; unparsed'))
            if has_content:
                from supplement_content_bundle import markdown
                lines.extend(markdown(supplement_summaries))
        lines.extend(['','## Open extraction issues',''])
        lines.extend('- '+i['issue_id']+' ['+i['severity']+']: '+i['message'] for i in extraction['issues'] if i['status']=='open')
        lines.extend(['','## Checks to review',''])
        # Original field gaps are grouped in reported/review.md; retain every warning in JSON.
        _, original_warnings=validate(analysis['extraction'],analysis['extraction_path'].parent)
        lines.extend('- '+w for w in analysis['warnings'] if w not in original_warnings)
        (stage/'review.md').write_text('\n'.join(lines).rstrip()+'\n',encoding='utf-8')
        for report_name in ('reported/review.md','evidence-audit/review.md'):
            generated=stage/report_name
            generated.write_text(generated.read_text(encoding='utf-8').rstrip()+'\n',encoding='utf-8')
        report['files']=[{'path':str(p.relative_to(stage)),'sha256':digest(p)} for p in sorted(stage.rglob('*')) if p.is_file()]
        save_new(stage/'bundle.json',report)
        # copytree's exclusive destination creation refuses replacement, including empty dirs.
        shutil.copytree(stage,out)
    print('Built portable review package with '+str(len(rows))+' explicit figure links: '+str(out))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('init',help='Create a pinned draft; all figure groups start unresolved')
    p.add_argument('extraction',type=Path);p.add_argument('--figure',type=Path,action='append',default=[]);p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('build',help='Validate links and create a new portable review package')
    p.add_argument('input',type=Path);p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('add-supplements',help='Copy linkage to a new manifest with an explicit article/study supplement binding')
    p.add_argument('input',type=Path);p.add_argument('registry',type=Path);p.add_argument('--source-id',required=True);p.add_argument('--study-id',action='append',required=True)
    p.add_argument('--reason',required=True);p.add_argument('--reviewer',required=True);p.add_argument('--source-checked',action='store_true');p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('add-candidates',help='Attach a verified B3 sidecar to an existing explicit supplement binding')
    p.add_argument('input',type=Path);p.add_argument('candidates',type=Path);p.add_argument('--source-id',required=True)
    p.add_argument('--reason',required=True);p.add_argument('--reviewer',required=True);p.add_argument('--source-checked',action='store_true');p.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    try:
        if args.command=='init':init(args.extraction,args.figure,args.out)
        elif args.command=='build':build(args.input,args.out)
        elif args.command=='add-supplements':add_supplements(args.input,args.registry,args.source_id,args.study_id,args.reason,args.reviewer,args.out,args.source_checked)
        else:
            from supplement_content_bundle import add
            add(args.input,args.candidates,args.source_id,args.reason,args.reviewer,args.out,args.source_checked)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr);return 1
    return 0


if __name__=='__main__':sys.exit(main())
