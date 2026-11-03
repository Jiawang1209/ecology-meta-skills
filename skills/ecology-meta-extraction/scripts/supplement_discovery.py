"""Conservative extraction of observed supplement links; never guess file URLs."""

from html.parser import HTMLParser
from pathlib import PurePosixPath
import re
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree as ET


EXTENSIONS={'.pdf','.docx','.doc','.xlsx','.xls','.zip','.csv','.tsv','.txt'}
SUPPLEMENT=re.compile(r'\bsupplement(?:ary|al|s)?\b|supplementary[ _-]?(?:materials?|information|data|files?)|supporting[ _-]?(?:information|data|material)|additional[ _-]?(?:data|file)|data[ _-]?sheet|(?:table|fig(?:ure)?)[ _-]?s\d|[-_]s\d{3}',re.I)
REPOSITORY=re.compile(r'(?:bioproject|biosample|/sra\b|trace\.ncbi|figshare|dryad|zenodo|osf\.io|pangaea)',re.I)
ACCESSION=re.compile(r'\b(?:PRJNA|PRJEB|PRJDB|SRP|ERP|DRP)[0-9]+\b')


def accession_mentions(text,locator):
    return [dict(kind='repository',url=None,filename=None,label=value,
                 evidence=dict(locator=locator,text=text,href=None)) for value in dict.fromkeys(ACCESSION.findall(text))]


def doi(value):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',str(value or '').strip(),flags=re.I).lower()


def http_url(value):
    parts=urlsplit(value)
    return parts.scheme in ('http','https') and bool(parts.netloc) and not parts.username and not parts.password


def file_name(value):
    return unquote(PurePosixPath(urlsplit(value).path).name)


def candidate(href,label,context,base,locator,download=False,jats=False):
    label=' '.join(label.split());context=' '.join(context.split())
    href=(href or '').strip()
    if not href:return None
    if jats and not http_url(href):
        if PurePosixPath(href).suffix.lower() in EXTENSIONS:
            return dict(kind='mention',url=None,filename=file_name(href),label=label or file_name(href),
                        evidence=dict(locator=locator,text=label,href=href))
        return None
    url=urljoin(base,href)
    if not http_url(url):return None
    suffix=PurePosixPath(urlsplit(url).path).suffix.lower()
    combined=' '.join((label,href,context))
    if REPOSITORY.search(url):kind='repository'
    elif SUPPLEMENT.search(combined):
        kind='attachment' if suffix in EXTENSIONS or download or urlsplit(url).path.rstrip('/').endswith('/download') else 'landing'
    else:return None
    if kind in ('attachment','repository'):
        p=urlsplit(url);url=urlunsplit((p.scheme,p.netloc,p.path,p.query,''))
    return dict(kind=kind,url=url,filename=file_name(url) if kind=='attachment' else None,
                label=label or file_name(url) or url,
                evidence=dict(locator=locator,text=label,href=href))


class Page(HTMLParser):
    def __init__(self,base):
        super().__init__(convert_charrefs=True);self.base=base;self.stack=[];self.active=None;self.links=[];self.dois=[];self.text=[];self.ordinal=0;self.availability=[];self.heading='';self.heading_parts=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ('h1','h2','h3','h4','h5','h6'):self.heading_parts=[]
        if tag=='meta':
            if (attrs.get('name') or attrs.get('property') or '').lower() in ('citation_doi','dc.identifier','dc.identifier.doi','prism.doi'):
                value=attrs.get('content','')
                if '10.' in value:self.dois.append(doi(value))
        if tag=='base' and http_url(urljoin(self.base,attrs.get('href',''))):self.base=urljoin(self.base,attrs['href'])
        if tag=='a':
            self.ordinal+=1
            self.active={'href':attrs.get('href',''),'label':[], 'context':' '.join(c for _,c in self.stack)+' '+self.heading,
                         'locator':'HTML anchor '+str(self.ordinal),'download':'download' in attrs,
                         'reference':bool(re.match(r'^(?:[0-9.]+\s*)?(?:references|bibliography|literature cited)\b',self.heading,re.I))}
        if tag not in ('meta','link','img','input','br','hr','base','source','wbr'):
            self.stack.append((tag,' '.join((attrs.get('id',''),attrs.get('class','')))))
    def handle_endtag(self,tag):
        if tag in ('h1','h2','h3','h4','h5','h6') and self.heading_parts is not None:
            self.heading=' '.join(self.heading_parts);self.heading_parts=None
        if tag=='a' and self.active:
            a=self.active;self.active=None
            result=None if a['reference'] else candidate(a['href'],' '.join(a['label']),a['context'],self.base,a['locator'],a['download'])
            if result:self.links.append(result)
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:del self.stack[i:];break
    def handle_data(self,data):
        self.text.append(data)
        if self.heading_parts is not None:self.heading_parts.append(data)
        if 'dataavailability' in re.sub(r'[^a-z]','',(' '.join(c for _,c in self.stack)+' '+self.heading).lower()):self.availability.append(data)
        if self.active:self.active['label'].append(data)


def parse_html(text,url):
    page=Page(url);page.feed(text)
    return page.links+accession_mentions(' '.join(page.availability),'HTML data availability section'),page.dois


def parse_jats(text,url):
    root=ET.fromstring(text);links=[];dois=[]
    def tag(node):return node.tag.rsplit('}',1)[-1]
    def walk(node,ancestors,section_context=''):
        name=tag(node);line=' '.join(''.join(node.itertext()).split())
        if name=='article-id' and node.get('pub-id-type')=='doi':dois.append(doi(line))
        if name in ('sec','app'):
            title=next((''.join(child.itertext()) for child in node if tag(child)=='title'),'')
            section_context=title
            if 'dataavailability' in re.sub(r'[^a-z]','',title.lower()+node.get('sec-type','').lower()):
                links.extend(accession_mentions(line,'JATS data availability section'))
        if name in ('media','ext-link','uri') and 'ref-list' not in ancestors:
            href=node.get('{http://www.w3.org/1999/xlink}href') or node.get('href') or (line if name=='uri' and http_url(line) else None)
            supplement='supplementary-material' in ancestors
            context='supplementary material' if supplement else section_context
            result=candidate(href,line,context,url,'JATS '+name+' '+(node.get('id') or '/'.join(ancestors[-2:])),jats=True)
            if result:links.append(result)
        for child in node:walk(child,ancestors+[name],section_context)
    walk(root,[])
    return links,dois


def parse_text(text,url):
    links=[]
    for number,line in enumerate(text.splitlines(),1):
        if not SUPPLEMENT.search(line) and not REPOSITORY.search(line):continue
        for match in re.finditer(r'https?://[^\s<>"\']+',line):
            href=match.group().rstrip('.,;)')
            result=candidate(href,line,line,url,'Text line '+str(number))
            if result:links.append(result)
    return links,[]


def parse(kind,text,url):
    if kind=='html':return parse_html(text,url)
    if kind=='jats':return parse_jats(text,url)
    if kind=='text':return parse_text(text,url)
    raise ValueError('Unsupported discovery source kind: '+str(kind))


def merge(candidates):
    """Merge exact URLs; match filename mentions only to a unique observed file."""
    groups=[];by_url={}
    for item in candidates:
        url=item['url']
        key=(item['kind'],url) if url else (item['kind'],(item.get('filename') or item['label']).casefold())
        if key not in by_url:
            record={k:v for k,v in item.items() if k!='evidence'};record['evidence']=[]
            groups.append(record);by_url[key]=record
        if item['evidence'] not in by_url[key]['evidence']:by_url[key]['evidence'].append(item['evidence'])
    removed=[]
    for item in groups:
        if item['kind']=='mention':
            matches=[r for r in groups if r['kind']=='attachment' and (r.get('filename') or '').casefold()==item['filename'].casefold()]
        elif item['kind']=='repository' and item['url'] is None:
            matches=[r for r in groups if r['kind']=='repository' and r['url'] and re.search(re.escape(item['label'])+r'(?![0-9])',r['url'])]
        else:continue
        if len(matches)==1:
            matches[0]['evidence'].extend(e for e in item['evidence'] if e not in matches[0]['evidence']);removed.append(item)
    return [r for r in groups if r not in removed]
