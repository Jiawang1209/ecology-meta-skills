"""Bounded public HTTP and file signature checks; never executes or extracts files."""

from datetime import datetime, timezone
import io
from pathlib import PurePosixPath
import urllib.error
import urllib.request
from urllib.parse import urlsplit
import zipfile

from supplement_discovery import http_url


def now():return datetime.now(timezone.utc).isoformat()


def request(url,limit=64*1024*1024,timeout=30):
    if not http_url(url):raise ValueError('Only public HTTP(S) URL syntax is supported')
    result={'requested_url':url,'final_url':None,'http_status':None,'media_type':None,'retrieved_at':now(),'error':None,'data':b''}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'ecology-meta-skills/0.3 (public research provenance)','Accept':'*/*'})
        with urllib.request.urlopen(req,timeout=timeout) as response:
            result.update(final_url=response.geturl(),http_status=response.status,media_type=response.headers.get('Content-Type',''))
            length=response.headers.get('Content-Length')
            if length and int(length)>limit:raise ValueError('Response exceeds max-bytes limit')
            data=response.read(limit+1)
            if len(data)>limit:raise ValueError('Response exceeds max-bytes limit')
            result['data']=data
    except urllib.error.HTTPError as exc:
        result.update(final_url=exc.geturl(),http_status=exc.code,media_type=exc.headers.get('Content-Type',''),error='HTTP '+str(exc.code),data=exc.read(min(limit,8192)))
    except (OSError,ValueError,urllib.error.URLError) as exc:result['error']=str(exc)
    return result


def inspect_file(data,url):
    beginning=data[:8192].lstrip().lower()
    if not data:raise ValueError('Empty response is not an attachment')
    if beginning.startswith((b'<!doctype html',b'<html')) or b'<html' in beginning[:2000]:
        raise ValueError('HTML page/challenge received instead of an attachment')
    suffix=PurePosixPath(urlsplit(url).path).suffix.lower()
    members=[]
    if data.startswith(b'%PDF-'):kind='pdf'
    elif data.startswith(b'PK'):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                info=archive.infolist();members=[i.filename for i in info if not i.is_dir()]
                if not members:raise ValueError('Empty ZIP contains no files')
                if any(i.flag_bits & 1 for i in info):raise ValueError('Encrypted archive cannot be verified')
                kind='docx' if 'word/document.xml' in members else 'xlsx' if 'xl/workbook.xml' in members else 'zip'
        except zipfile.BadZipFile as exc:raise ValueError('Invalid ZIP/Office container') from exc
    elif data.startswith(bytes.fromhex('D0CF11E0A1B11AE1')) and suffix in ('.doc','.xls'):kind=suffix[1:]
    elif suffix in ('.txt','.csv','.tsv'):
        try:data.decode('utf-8-sig')
        except UnicodeError as exc:raise ValueError('Text attachment is not readable UTF-8') from exc
        kind=suffix[1:]
    else:raise ValueError('Unsupported or invalid attachment signature')
    if suffix in ('.pdf','.docx','.xlsx','.doc','.xls') and kind!=suffix[1:]:
        raise ValueError('File extension and signature disagree')
    return {'format':kind,'member_count':len(members),'members':members,
            'contents_parsed':False,'limits':'Signature/container directory only; members were not extracted and scientific content was not parsed.'}
