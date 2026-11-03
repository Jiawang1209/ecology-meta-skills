"""Paper-bound supplement registration in portable reviews; no data promotion."""

import copy
from pathlib import Path

from extraction import digest, load, nonempty, save_new, source_reference, validate as validate_extraction
from linkage import checked_review, pinned
from supplement_discovery import doi
from supplement_registry import pinned as asset_path, validate as validate_registry


def assess_bindings(manifest,extraction,base):
    entries=manifest.get('supplements',[])
    if not isinstance(entries,list):raise ValueError('supplements must be a list')
    sources={s['source_id']:s for s in extraction['sources']};studies={s['study_id']:s for s in extraction['studies']}
    checked=[];seen=set()
    for entry in entries:
        if not isinstance(entry,dict):raise ValueError('Supplement binding must be an object')
        path=pinned(entry.get('registry'),base,'supplement registry');registry=validate_registry(path)
        assets={a['asset_id']:a for a in registry['assets']};article=assets[registry['paper']['article_asset_id']]
        sid=entry.get('source_id')
        if not isinstance(sid,str) or sid not in sources or sources[sid]['sha256']!=article['sha256']:
            raise ValueError('Supplement original article does not match registered source SHA-256')
        if sources[sid].get('doi') and doi(sources[sid]['doi'])!=registry['paper']['doi']:
            raise ValueError('Supplement DOI disagrees with registered article DOI')
        study_ids=entry.get('study_ids')
        if not isinstance(study_ids,list) or not study_ids or not all(isinstance(s,str) and s in studies and sid in studies[s]['source_ids'] for s in study_ids):
            raise ValueError('Supplement study_ids must explicitly reference studies containing the article source')
        if len(set(study_ids))!=len(study_ids) or not nonempty(entry.get('reason')):raise ValueError('Unique study IDs and association reason required')
        checked_review(entry.get('review'),'Supplement binding')
        key=article['sha256']
        if key in seen:raise ValueError('Select one registry version per paper; retain earlier versions as history')
        content=None
        if 'candidate_artifact' in entry or 'candidate_association' in entry:
            from supplement_content_bundle import assess_content
            content=assess_content(entry,registry,base)
        seen.add(key);checked.append(dict(entry=entry,path=path,data=registry,content=content))
    return checked


def add(linkage,registry,source_id,study_ids,reason,reviewer,out,source_checked=False):
    if out.exists():raise ValueError('Output file already exists')
    if not nonempty(reason) or not nonempty(reviewer):raise ValueError('Association reason and actual reviewer required')
    linkage=linkage.resolve();registry=registry.resolve();manifest=load(linkage)
    extraction_path=pinned(manifest.get('extraction'),linkage.parent,'extraction');extraction=load(extraction_path)
    errors,_=validate_extraction(extraction,extraction_path.parent,check_files=True)
    if errors:raise ValueError('\n'.join(errors))
    snapshot=copy.deepcopy(manifest)
    snapshot.setdefault('supplements',[]).append(dict(registry={'path':source_reference(registry,linkage.parent),'sha256':digest(registry)},
        source_id=source_id,study_ids=study_ids,reason=reason,
        review={'status':'source_checked' if source_checked else 'unreviewed','reviewer':reviewer,'notes':'Article association only; attachment contents remain unparsed. No human review inferred.'}))
    assess_bindings(snapshot,extraction,linkage.parent)
    def relocate(ref):ref['path']=source_reference((linkage.parent/ref['path']).resolve(),out.resolve().parent)
    relocate(snapshot['extraction'])
    for f in snapshot.get('figures',[]):relocate(f['config'])
    for s in snapshot['supplements']:
        relocate(s['registry'])
        if 'candidate_artifact' in s:relocate(s['candidate_artifact'])
    save_new(out,snapshot)


def package(checked,portable_manifest,stage,copy_source):
    summaries=[]
    for index,item in enumerate(checked,1):
        registry=copy.deepcopy(item['data']);folder=stage/'supplements'/('registry-'+format(index,'03d'));folder.mkdir(parents=True)
        for asset in registry['assets']:
            copied=copy_source(asset_path(asset,item['path'].parent),asset['sha256'])
            asset['path']=source_reference(copied,folder)
        path=folder/'supplements.json';save_new(path,registry);validate_registry(path)
        binding=copy.deepcopy(item['entry']);binding['registry']={'path':str(path.relative_to(stage)),'sha256':digest(path)}
        content=None
        if item.get('content') is not None:
            from supplement_content_bundle import package_content
            content=package_content(item,folder,stage)
            binding['candidate_artifact']=content['candidate_artifact']
        portable_manifest.setdefault('supplements',[])[index-1]=binding
        assets={a['asset_id']:a for a in registry['assets']};record_views=[]
        for record in registry['records']:
            view={k:record.get(k) for k in ('record_id','kind','label','filename','url','status','content_status')}
            view['file_path']=str((folder/assets[record['download']['asset_id']]['path']).resolve().relative_to(stage.resolve())) if record['status']=='downloaded' else None
            record_views.append(view)
        summaries.append(dict(paper_id=registry['paper']['paper_id'],doi=registry['paper']['doi'],registry=binding['registry'],
            source_id=binding['source_id'],study_ids=binding['study_ids'],association_review=binding['review'],
            downloaded=sum(r['status']=='downloaded' for r in registry['records']),failed=sum(r['status']=='failed' for r in registry['records']),
            unresolved=sum(r['status']=='unresolved' for r in registry['records']),
            repository_entries=sum(r['kind']=='repository' for r in registry['records']),
            source_access_failures=sum(bool(o.get('error')) for o in registry['origins']),
            source_count=len(registry['origins']),
            archive_memberships=registry.get('archive_memberships',[]),content_status='unparsed',
            records=record_views))
        if content is not None:summaries[-1]['attachment_content']=content
    return summaries
