"""Immutable supplement ledgers, observed provenance and offline verification."""

import copy
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from extraction import digest, load, nonempty, save_new
from supplement_discovery import doi, http_url, merge, parse
import supplement_discovery_v11
from supplement_io import inspect_file, now, request


def pinned(meta,base):
    if not isinstance(meta,dict) or not nonempty(meta.get('path')) or not nonempty(meta.get('sha256')):raise ValueError('File requires path and SHA-256')
    p=(base/meta['path']).resolve()
    if digest(p)!=meta['sha256']:raise ValueError('Asset SHA-256 mismatch: '+str(meta['path']))
    return p


def add_asset(data,folder,body,role,suffix='.bin'):
    aid='S'+format(len(data['assets'])+1,'04d');path=folder/'assets'/(aid+suffix)
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
    data['assets'].append(dict(asset_id=aid,path=str(path.relative_to(folder)),sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),role=role))
    return aid


def local_asset(data,folder,meta,base,role):
    p=pinned(meta,base)
    return add_asset(data,folder,p.read_bytes(),role,p.suffix.lower() or '.bin')


def pmc_ids(text):
    root=ET.fromstring(text);result=[]
    for el in root.iter():
        if el.tag.rsplit('}',1)[-1]=='article-id' and el.get('pub-id-type')=='pmcid':
            value=''.join(el.itertext()).strip().upper();result.append(value if value.startswith('PMC') else 'PMC'+value)
    return result


def service_candidate(paper,origin,text):
    url=origin.get('service_url','');parts=urlsplit(url)
    if (not re.fullmatch(r'PMC[0-9]+',paper['paper_id']) or parts.scheme!='https' or parts.netloc!='www.ebi.ac.uk'
            or parts.path!='/europepmc/webservices/rest/'+paper['paper_id']+'/supplementaryFiles'):
        raise ValueError('Europe PMC archive endpoint must match the verified paper PMCID')
    doc=urlsplit(origin['url'])
    if doc.netloc not in ('dev.europepmc.org','europepmc.org','www.ebi.ac.uk') or '/{id}/supplementaryFiles' not in text:
        raise ValueError('Archive service requires saved primary endpoint documentation')
    return dict(kind='archive',url=url,filename=paper['paper_id']+'-supplementaryFiles.zip',label='Europe PMC supplementary archive',
                evidence=dict(origin_id=origin['origin_id'],locator='Documented /{id}/supplementaryFiles + verified PMCID',
                              text='Endpoint template, not a guessed publisher filename. Query options retained as requested.',href=url,derivation='documented_service'))


def origin_candidates(data,base,merged=True):
    assets={a['asset_id']:a for a in data['assets']};all_items=[];verified_pmc=False
    for origin in data['origins']:
        if origin.get('error') and origin.get('access','').startswith('supplied'):
            raise ValueError('A supplied readable snapshot cannot be suppressed with an error flag')
        if not origin.get('asset_id'):continue
        try:text=pinned(assets[origin['asset_id']],base).read_text(encoding='utf-8')
        except UnicodeError:
            if origin.get('error'):continue
            raise
        if origin['kind']=='service_documentation':continue
        source_url=origin.get('final_url') or origin['url']
        if data['supplement_version']=='1.1':
            items,identities=supplement_discovery_v11.parse_source(origin['kind'],text,source_url,data['paper']['doi'])
        else:items,identities=parse(origin['kind'],text,source_url)
        identities=[doi(i) for i in identities]
        if identities and any(i!=data['paper']['doi'] for i in identities):
            if origin.get('error') and origin.get('access')=='network':continue
            raise ValueError('Discovery origin DOI does not match paper')
        if origin.get('error') and not identities:continue
        verified=bool(identities)
        if origin['kind']=='jats':
            pmcs=supplement_discovery_v11.pmc_ids(text) if data['supplement_version']=='1.1' else pmc_ids(text)
            if pmcs and data['paper']['paper_id'].startswith('PMC'):
                if (any(pmc!=data['paper']['paper_id'] for pmc in pmcs) if data['supplement_version']=='1.1' else data['paper']['paper_id'] not in pmcs):raise ValueError('JATS PMCID does not match paper')
                verified_pmc|=verified
        # Plain text can supply mentions but cannot independently establish paper identity.
        for item in items:
            item['evidence']['origin_id']=origin['origin_id'];item['evidence']['identity_verified']=verified
            all_items.append(item)
    for origin in data['origins']:
        if origin['kind']=='service_documentation':
            if not verified_pmc:raise ValueError('Archive service requires JATS DOI and PMCID identity verification')
            text=pinned(assets[origin['asset_id']],base).read_text(encoding='utf-8')
            item=service_candidate(data['paper'],origin,text);item['evidence']['identity_verified']=True;all_items.append(item)
    return merge(all_items) if merged else all_items


def authorized_urls(items):
    # Identity must support the actual URL, not merely a same-named JATS mention.
    return {r['url'] for r in items if r['url'] and r['kind'] in ('attachment','archive') and r['evidence'].get('identity_verified')}


def base_status(kind,url):return 'unresolved' if url is None else 'discovered' if kind in ('attachment','archive') else 'not_downloaded'


def memberships(data):
    matches=[]
    for container in data['records']:
        if container['status']!='downloaded' or container['download']['format']!='zip':continue
        for member in container['download']['members']:
            for record in data['records']:
                if record['record_id']!=container['record_id'] and record.get('filename') and PurePosixPath(member).name.casefold()==record['filename'].casefold():
                    matches.append(dict(record_id=record['record_id'],container_record_id=container['record_id'],member_name=member,extracted=False,match_basis='filename_only'))
    return matches


def validate(path):
    path=path.resolve();data=load(path)
    if not isinstance(data,dict) or data.get('supplement_version') not in ('1.0','1.1'):raise ValueError('supplement_version must be 1.0 or 1.1')
    paper=data.get('paper')
    if not isinstance(paper,dict) or not nonempty(paper.get('paper_id')) or not re.fullmatch(r'10\.[0-9]{4,9}/\S+',paper.get('doi','')):raise ValueError('Paper requires an ID and DOI')
    assets=data.get('assets');origins=data.get('origins');records=data.get('records')
    if not all(isinstance(v,list) for v in (assets,origins,records)):raise ValueError('assets, origins and records must be lists')
    indexed={}
    for a in assets:
        if not isinstance(a,dict) or not nonempty(a.get('asset_id')) or a['asset_id'] in indexed:raise ValueError('Asset IDs must be unique')
        p=pinned(a,path.parent)
        if type(a.get('bytes')) is not int or a['bytes']!=p.stat().st_size:raise ValueError('Asset byte size mismatch')
        indexed[a['asset_id']]=a
    article=indexed.get(paper.get('article_asset_id'))
    if not article or article.get('role')!='article':raise ValueError('Original article asset is required')
    origin_ids=set()
    for o in origins:
        if not isinstance(o,dict) or not nonempty(o.get('origin_id')) or o['origin_id'] in origin_ids:raise ValueError('Origin IDs must be unique')
        if o.get('asset_id') is not None and o['asset_id'] not in indexed:raise ValueError('Origin asset is missing')
        origin_ids.add(o['origin_id'])
    original_items=origin_candidates(data,path.parent,merged=False);observed=merge(original_items);authorized=authorized_urls(original_items);ids=set();used=set()
    for r in records:
        if not isinstance(r,dict) or not nonempty(r.get('record_id')) or r['record_id'] in ids:raise ValueError('Record IDs must be unique')
        ids.add(r['record_id'])
        match=next((x for x in observed if all(x.get(k)==r.get(k) for k in ('kind','url','filename','label'))),None)
        if not match or r.get('evidence')!=match['evidence']:raise ValueError('Record URL/evidence was not observed in saved sources')
        key=tuple(r.get(k) for k in ('kind','url','filename','label'))
        if key in used:raise ValueError('Duplicate observed candidate; coverage cannot be inferred')
        used.add(key)
        if r.get('content_status')!='unparsed' or r.get('classification')!='unclassified':raise ValueError('V3.0 attachment content must remain unparsed/unclassified')
        status=r.get('status')
        if status not in ('discovered','unresolved','not_downloaded','downloaded','failed'):raise ValueError('Invalid attachment status')
        attempts=r.get('attempts')
        if not isinstance(attempts,list):raise ValueError('Download attempts must be a list')
        if any(not isinstance(a,dict) for a in attempts):raise ValueError('Each download attempt must be an object')
        if status in ('discovered','unresolved','not_downloaded') and attempts:raise ValueError('Attempt history cannot be hidden by a pre-download status')
        if status!='downloaded' and any(a.get('asset_id') for a in attempts):raise ValueError('Successful asset-bearing attempt requires downloaded status')
        if r['kind'] not in ('attachment','archive') and status!=base_status(r['kind'],r['url']):raise ValueError('Landing/mention/repository status is inconsistent')
        if status=='downloaded':
            if r['url'] not in authorized:raise ValueError('Downloaded URL lacks verified owning-paper provenance')
            download=r.get('download')
            if r['kind'] not in ('attachment','archive') or not isinstance(download,dict) or download.get('asset_id') not in indexed:raise ValueError('Downloaded record requires actual file asset')
            a=indexed[download['asset_id']]
            if a.get('role')!='download':raise ValueError('Downloaded asset has wrong role')
            check=inspect_file(pinned(a,path.parent).read_bytes(),download.get('final_url') or r['url'])
            if any(download.get(k)!=check[k] for k in ('format','members','member_count','contents_parsed')):raise ValueError('Download signature/container metadata mismatch')
            if download.get('requested_url')!=r['url'] or download.get('http_status')!=200:raise ValueError('Download request/status mismatch')
            if not http_url(download.get('final_url') or '') or not attempts or not isinstance(attempts[-1],dict) or attempts[-1].get('asset_id')!=download['asset_id'] or attempts[-1].get('error'):
                raise ValueError('Successful download requires its actual request/asset attempt record')
            if download.get('error') or any(attempts[-1].get(k)!=download.get(k) for k in ('requested_url','final_url','http_status','media_type','retrieved_at','asset_id')):
                raise ValueError('Successful download and last attempt metadata disagree')
        elif r.get('download') is not None:raise ValueError('Non-downloaded record cannot claim a download')
        if status=='failed' and (not attempts or not isinstance(attempts[-1],dict) or not nonempty(attempts[-1].get('error'))):raise ValueError('Failed download requires an explicit failure attempt')
    # Missing an observed candidate must not silently improve coverage.
    if len(records)!=len(observed):raise ValueError('Registry omits observed candidates')
    if data.get('archive_memberships')!=memberships(data):raise ValueError('Archive directory matches are inconsistent with registered files')
    return data


def discover(paper_path,out,offline=False,supplement_version='1.0'):
    if supplement_version not in ('1.0','1.1'):raise ValueError('supplement_version must be 1.0 or 1.1')
    if out.exists():raise ValueError('Output directory already exists')
    config=load(paper_path);article_url=config['article_url']
    if not http_url(article_url):raise ValueError('article_url must be HTTP(S)')
    data={'supplement_version':supplement_version,'created_at':now(),'paper':dict(paper_id=config['paper_id'],doi=doi(config['doi']),article_url=article_url,
          title=config.get('title'),license=config.get('license')),
          'assets':[],'origins':[],'records':[],'archive_memberships':[],
          'limits':'Observed links and byte/container checks only. No archive extraction, scientific parsing, automatic data or human review.'}
    out=out.absolute();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.supplements-',dir=out.parent) as temp:
        folder=Path(temp)/'registry';folder.mkdir()
        data['paper']['article_asset_id']=local_asset(data,folder,config['article'],paper_path.parent,'article')
        for source in config.get('sources',[]):
            aid=local_asset(data,folder,source,paper_path.parent,'origin')
            data['origins'].append(dict(origin_id='O'+str(len(data['origins'])+1),kind=source['kind'],url=source['url'],final_url=source['url'],asset_id=aid,error=None,access='supplied_snapshot',notes=source.get('notes','')))
        if not offline:
            pages=[article_url]+config.get('additional_pages',[])
            for url in dict.fromkeys(pages):
                response=request(url,8*1024*1024,20);body=response.pop('data')
                aid=add_asset(data,folder,body,'origin','.html') if body else None
                error=response['error']
                if not error:
                    _,identities=parse('html',body.decode('utf-8'),response.get('final_url') or url)
                    if identities and any(doi(v)!=data['paper']['doi'] for v in identities):error='Page DOI identity mismatch'
                    elif 'text/html' not in (response['media_type'] or '') or (not identities and (b'recaptcha' in body[:40000].lower() or b'verify you are human' in body[:40000].lower())):
                        error='Article page is unavailable or a challenge/non-HTML response'
                data['origins'].append(dict(origin_id='O'+str(len(data['origins'])+1),kind='html',url=url,asset_id=aid,access='network',**response,error_detail=error))
                data['origins'][-1]['error']=error
        if config.get('archive_service'):
            service=config['archive_service'];aid=local_asset(data,folder,service['documentation'],paper_path.parent,'origin')
            data['origins'].append(dict(origin_id='O'+str(len(data['origins'])+1),kind='service_documentation',url=service['documentation']['url'],
                                       service_url=service['url'],asset_id=aid,error=None,access='supplied_primary_documentation'))
        for i,item in enumerate(origin_candidates(data,folder),1):
            data['records'].append(dict(record_id='R'+format(i,'03d'),**item,status=base_status(item['kind'],item['url']),download=None,attempts=[],
                                       content_status='unparsed',classification='unclassified',associations=[],review={'status':'unreviewed','reviewer':None,'notes':''}))
        save_new(folder/'supplements.json',data);validate(folder/'supplements.json');shutil.copytree(folder,out)
    return out/'supplements.json'


def fetch(path,out,limit=64*1024*1024,only=None,timeout=45):
    if out.exists():raise ValueError('Output directory already exists')
    if type(limit) is not int or limit<=0:raise ValueError('max-bytes must be a positive integer')
    if type(timeout) is not int or not 0<timeout<=120:raise ValueError('timeout must be an integer from 1 to 120 seconds')
    data=copy.deepcopy(validate(path));out=out.absolute();out.parent.mkdir(parents=True,exist_ok=True)
    authorized=authorized_urls(origin_candidates(data,path.parent,merged=False))
    if only and not set(only)<={r['record_id'] for r in data['records']}:raise ValueError('Unknown requested record ID')
    with tempfile.TemporaryDirectory(prefix='.supplement-fetch-',dir=out.parent) as temp:
        folder=Path(temp)/'registry';folder.mkdir()
        for a in data['assets']:
            original=pinned(a,path.parent);target=folder/'assets'/(a['asset_id']+original.suffix)
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,target);a['path']=str(target.relative_to(folder))
        for r in data['records']:
            if r['kind'] not in ('attachment','archive') or r['status']=='downloaded' or (only and r['record_id'] not in only):continue
            if r['url'] not in authorized:
                r['status']='failed';r['attempts'].append({'error':'Paper identity not verified for download','retrieved_at':now()});continue
            response=request(r['url'],limit,timeout);body=response.pop('data');attempt=dict(response)
            try:
                if response['error']:raise ValueError(response['error'])
                if response['http_status']!=200:raise ValueError('Unexpected HTTP status')
                info=inspect_file(body,response.get('final_url') or r['url'])
                aid=add_asset(data,folder,body,'download','.'+info['format'])
                r['download']=dict(response,asset_id=aid,**info);r['status']='downloaded'
                attempt['asset_id']=aid
            except ValueError as exc:
                attempt['error']=str(exc);r['status']='failed';r['download']=None
                if body:attempt['response_asset_id']=add_asset(data,folder,body[:8192],'failed_response','.bin')
            r['attempts'].append(attempt)
        data['archive_memberships']=memberships(data)
        save_new(folder/'supplements.json',data);validate(folder/'supplements.json');shutil.copytree(folder,out)
    return out/'supplements.json'
