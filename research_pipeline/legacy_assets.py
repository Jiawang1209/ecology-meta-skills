"""Optional bounded legacy DOC conversion and replayable static asset inspection.

Python 3.9 stdlib DOCX core; conversion requires already-installed soffice and
current installed pdfinfo to validate the derived PDF (also required on replay). Each API
publishes a NEW directory containing legacy.json and returns that manifest dict.
``recover_legacy_doc(source, out, converter=None, timeout=60)`` retains explicit
backend_unavailable/conversion_failed results. ``inspect_converted_docx(source,
converted_docx, out, conversion_note)`` records a supplied conversion declaration.
``validate_legacy(path)`` replays retained source/header, package, reading and media,
never executes a historical converter. A whole directory may be moved freely.

Hashes prove internal consistency, not source authenticity or semantic conversion
correctness. Recovery covers converted body/table reading and actual word/media
members only. Embedded OLE remains inert/unread; converted PDF pagination is not
original Word pagination. No scientific absence/acceptance/eligibility is inferred.
"""
import argparse
import hashlib
import io as stream_io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time
import zipfile
import zlib

from . import review_support as io
import attachment_readers

VERSION = 'legacy-assets@1'
MAX_BYTES = 32 * 1024 * 1024
MAX_PROCESS_BYTES = 1024 * 1024
ZIP_LIMITS = dict(max_member_bytes=MAX_BYTES, max_total_bytes=128*1024*1024,
                  max_files=200, max_depth=3, max_ratio=200)
CFB = bytes.fromhex('d0cf11e0a1b11ae1')
PROFILE_SETTINGS = ('<?xml version="1.0" encoding="UTF-8"?>'
    '<oor:items xmlns:oor="http://openoffice.org/2001/registry">'
    '<item oor:path="/org.openoffice.Office.Common/Security/Scripting">'
    '<prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>'
    '<item oor:path="/org.openoffice.Office.Common/Load">'
    '<prop oor:name="UpdateDocMode" oor:op="fuse"><value>0</value></prop></item></oor:items>')
PAGINATION = 'converted PDF pages are derived; original Word pagination is unknown'
LIMITATIONS = [
    'Source-to-conversion relationship is a recorded declaration, not semantic correctness or authenticity.',
    'Only converted body paragraphs/tables and actual word/media members are inspected; other stories may be unread.',
    'Embedded OLE objects/macros/author code are never executed or interpreted by this adapter.',
    'Unknown media stays explicit; text/media inventories do not establish scientific absence or completeness.',
    'No human review, scientific acceptance, effect sizes or analysis eligibility is established.']


def _path(path):
    selected = Path(path).absolute()
    current = Path(selected.anchor)
    for part in selected.parts[1:]:
        current = current/part
        if current.is_symlink():
            io.require(str(current) in ('/var','/tmp','/etc') and
                       str(current.resolve()) == '/private'+str(current), 'Symlink input path is forbidden')
            current = current.resolve()
    return io.inventory._input(current)


def _bytes(path):
    path = _path(path)
    io.require(path.stat().st_size <= MAX_BYTES, 'File exceeds 32 MiB bounded size')
    with path.open('rb') as stream:
        body = stream.read(MAX_BYTES+1)
    io.require(len(body) <= MAX_BYTES, 'File exceeds bounded size')
    return body


def _sha(body):
    return hashlib.sha256(body).hexdigest()


def _source(path):
    body = _bytes(path)
    io.require(body.startswith(CFB), 'Source is not legacy DOC CFB magic')
    return body


def _out(out, inputs):
    candidate = Path(out).absolute().resolve(strict=False)
    for path in inputs:
        parent = _path(path).parent
        io.require(candidate != parent and parent not in candidate.parents,
                   'Output nested inside input directory is forbidden')
    return out


def _media_format(body):
    if body.startswith(b'\x89PNG\r\n\x1a\n'): return 'png'
    if body.startswith(b'\xff\xd8\xff'): return 'jpeg'
    if len(body) >= 44 and body[:4] == b'\x01\0\0\0' and body[40:44] == b' EMF': return 'emf'
    if body.startswith(bytes.fromhex('d7cdc69a')) or body.startswith(bytes.fromhex('010009000003')) or body.startswith(bytes.fromhex('020009000003')): return 'wmf'
    return 'unknown'


def _docx_metadata(parts):
    """Require bounded XML metadata identifying a non-macro Word main part."""
    io.require('[Content_Types].xml' in parts and '_rels/.rels' in parts,
               'DOCX requires content types and root relationships')
    limits=attachment_readers._limits({})
    content=attachment_readers._xml(parts['[Content_Types].xml'],limits)
    namespace='{http://schemas.openxmlformats.org/package/2006/content-types}'
    io.require(content.tag==namespace+'Types','Invalid DOCX content types root')
    identities=set(); main=[]
    for item in content:
        io.require(item.tag in (namespace+'Default',namespace+'Override'), 'Invalid content type entry')
        key='Extension' if item.tag==namespace+'Default' else 'PartName'
        name=item.get(key); kind=item.get('ContentType')
        io.text(name,'content type identity'); io.text(kind,'content type')
        io.require((key,name) not in identities,'Duplicate content type identity')
        identities.add((key,name))
        if key=='PartName':
            io.require(name.startswith('/'),'Content type part must be package absolute')
            io.inventory._relative(name[1:])
            if name=='/word/document.xml': main.append(kind)
    io.require(main==['application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'],
               'DOCX must declare the Word document main content type')
    root=attachment_readers._xml(parts['_rels/.rels'],limits)
    rel='{http://schemas.openxmlformats.org/package/2006/relationships}'
    io.require(root.tag==rel+'Relationships','Invalid package root relationships')
    ids=set(); main=[]
    for item in root:
        io.require(item.tag==rel+'Relationship','Invalid package root relationship entry')
        identity=item.get('Id'); io.text(identity,'relationship Id')
        io.require(identity not in ids,'Duplicate root relationship Id'); ids.add(identity)
        if item.get('Type')=='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument':
            io.require(item.get('TargetMode') in (None,'Internal') and
                       item.get('Target') in ('word/document.xml','/word/document.xml'),
                       'Unsupported or external Word main relationship')
            main.append(item)
    io.require(len(main)==1,'Expected exactly one Word main root relationship')


def _inspect(body):
    """Check all ZIP members before exposing only actual word/media payloads."""
    io.require(body.startswith(b'PK'), 'Expected DOCX ZIP format')
    members, media = [], []; metadata={}
    try:
        with zipfile.ZipFile(stream_io.BytesIO(body)) as archive:
            entries = io.inventory._entries(archive, ZIP_LIMITS)
            budget = io.inventory._Budget(ZIP_LIMITS)
            reader = io.inventory.StrictZipReader(archive, entries, dict(ZIP_LIMITS))
            for entry in entries:
                payload = io.inventory._strict_member(reader, entry, budget)
                members.append(dict(member=entry.filename, bytes=len(payload), sha256=_sha(payload)))
                if entry.filename in ('[Content_Types].xml','_rels/.rels'): metadata[entry.filename]=payload
                if entry.filename.startswith('word/media/') and not entry.is_dir():
                    kind = _media_format(payload)
                    record = dict(member=entry.filename, format=kind, bytes=len(payload), sha256=_sha(payload),
                                  path='media/'+str(len(media)+1).zfill(4)+'.'+('bin' if kind=='unknown' else kind))
                    media.append((record,payload))
        _docx_metadata(metadata)
        reading = attachment_readers.read_docx(body, office_limits=ZIP_LIMITS)
        io.require(reading['status'] != 'read_error', 'Invalid DOCX body: '+str(reading.get('error')))
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, zlib.error) as exc:
        raise ValueError('Invalid DOCX package: '+str(exc)) from exc
    return members, media, reading


def _pdf(body, receipt=None):
    """Validate using bounded CURRENT installed pdfinfo, never a saved command.

    This is format/page-tree validation, not rendered fidelity or source review.
    Optional reader absence is explicit; static DOCX-only inspection needs none.
    """
    record={} if receipt is None else receipt
    record.update(backend='pdfinfo',status='failed',tool=None,version_run=None,run=None,pages=None,error=None)
    try:
        io.require(len(body)<=MAX_BYTES and body.startswith(b'%PDF-'),'Expected bounded PDF bytes')
        selected=shutil.which('pdfinfo')
        io.require(selected is not None,'Current installed pdfinfo unavailable; PDF validation is required')
        tool=Path(selected).resolve()
        io.require(tool.is_file() and os.access(tool,os.X_OK),'Current pdfinfo is not an executable file')
        digest=io.ex.digest(tool)
        record['tool']=dict(path=str(tool),sha256=digest,bytes=tool.stat().st_size)
        version=_run([str(tool),'-v'],15); record['version_run']=version
        version_text=(version['stdout']+version['stderr']).strip()
        io.require(version['returncode']==0 and version['failure'] is None and version_text,'Current pdfinfo version probe failed')
        record['tool']['version']=version_text
        with tempfile.TemporaryDirectory(prefix='.legacy-pdf-check-') as temporary:
            source=Path(temporary)/'converted.pdf'; source.write_bytes(body)
            run=_run([str(tool),str(source)],30); record['run']=run
        pages=re.search(r'(?m)^Pages:\s+([0-9]+)\s*$',run['stdout'])
        io.require(run['returncode']==0 and run['failure'] is None and pages is not None and
                   1<=int(pages.group(1))<=1000 and not re.search(r'(?im)^Syntax Error:',run['stderr']),
                   'Current pdfinfo rejected PDF: '+str(run['failure'] or run['stderr'].strip() or run['returncode']))
        io.require(tool.is_file() and io.ex.digest(tool)==digest,'Current pdfinfo changed during reading')
        record.update(status='validated',pages=int(pages.group(1)))
    except (OSError,ValueError) as exc:
        record['error']=str(exc)
        raise ValueError('PDF validation failed: '+str(exc)) from exc
    return record


def _pdf_receipt(record, required):
    """Check retained reader provenance; replay always uses the current reader."""
    if record is None:
        io.require(not required,'Missing PDF reader validation receipt'); return
    io.require(type(record) is dict and set(record)=={'backend','status','tool','version_run','run','pages','error'} and
               record['backend']=='pdfinfo' and record['status'] in ('failed','validated'),'Invalid PDF reader receipt')
    if record['tool'] is not None:
        tool=record['tool']
        io.require(type(tool) is dict and set(tool) in ({'path','sha256','bytes'},{'path','sha256','bytes','version'}),'Invalid PDF reader tool')
        io.text(tool['path'],'PDF reader path')
        io.require(isinstance(tool['sha256'],str) and re.fullmatch('[0-9a-f]{64}',tool['sha256']) is not None and type(tool['bytes']) is int and tool['bytes']>0,'Invalid PDF reader pin')
    for key in ('version_run','run'):
        run=record[key]
        if run is None: continue
        io.require(type(run) is dict and set(run)=={'argv','argv_sha256','returncode','stdout','stderr','failure'},'Invalid PDF reader run')
        argv=run['argv']; tool=record['tool']
        io.require(type(argv) is list and all(isinstance(a,str) for a in argv) and len(argv)==2 and tool is not None and argv[0]==tool['path'] and
                   run['argv_sha256']==io.fingerprint(argv),'Invalid PDF reader command')
        io.require((key=='version_run' and argv[1]=='-v') or (key=='run' and Path(argv[1]).name=='converted.pdf'),'Invalid PDF reader command scope')
        io.require(type(run['returncode']) is int and all(isinstance(run[k],str) and len(run[k].encode('utf-8'))<=3*MAX_PROCESS_BYTES for k in ('stdout','stderr')) and run['failure'] in (None,'timeout','process output limit'),'Invalid PDF reader result')
    if required or record['status']=='validated':
        io.require(record['status']=='validated' and record['error'] is None and type(record['pages']) is int and 1<=record['pages']<=1000,'Missing successful PDF reader result')
        io.require(record['tool'] is not None and 'version' in record['tool'] and all(record[k] is not None and record[k]['returncode']==0 and record[k]['failure'] is None for k in ('version_run','run')),'Incomplete successful PDF reader provenance')
        io.text(record['tool']['version'],'PDF reader version')
        io.require(record['tool']['version']==(record['version_run']['stdout']+record['version_run']['stderr']).strip(),'PDF reader version differs from log')
    else:
        io.text(record['error'],'PDF reader failure')


def _add_docx(stage, body, manifest):
    members, media, reading = _inspect(body)
    (stage/'converted.docx').write_bytes(body)
    io.write_json(stage/'reading.json', reading)
    for record, payload in media:
        path = stage/record['path']; path.parent.mkdir(exist_ok=True)
        path.write_bytes(payload)
    manifest.update(package_members=members, media=[r for r,p in media])


def _review(manifest):
    return '# Legacy DOC static recovery\n\nStatus: '+manifest['status']+'\n\n'+PAGINATION+'.\n\n'+'\n'.join('- '+x for x in LIMITATIONS)+'\n'


def _base(note):
    return dict(schema_version=VERSION, status='recovered', recovered=True,
                human_reviewed=False, analysis_ready=False, meta_analysis_eligible=False,
                conversion_note=note, pagination=PAGINATION, limitations=list(LIMITATIONS),
                package_members=[], media=[], error=None, files=[])


def _finish(stage, manifest):
    (stage/'review.md').write_text(_review(manifest), encoding='utf-8')
    paths=[p for p in sorted(stage.rglob('*')) if p.is_file()]
    io.require(all(p.stat().st_size<=MAX_BYTES for p in paths) and
               sum(p.stat().st_size for p in paths)<=256*1024*1024, 'Retained artifacts exceed size limits')
    manifest['files'] = [io.pin(stage,p.relative_to(stage).as_posix()) for p in paths]
    io.write_json(stage/'legacy.json',manifest)
    return manifest


def inspect_converted_docx(source_doc, converted_docx, out, conversion_note):
    """Inspect an externally supplied DOCX, retaining its declared DOC parent."""
    io.text(conversion_note,'conversion_note')
    source = _source(source_doc); converted = _bytes(converted_docx)
    _inspect(converted)
    _out(out,[source_doc,converted_docx])
    with io.publish(out) as stage:
        manifest = _base(conversion_note)
        (stage/'source.doc').write_bytes(source)
        io.write_json(stage/'conversion.json',dict(mode='supplied_docx',declaration=conversion_note,
                                                  tool=None,profile_settings=None,runs=[]))
        _add_docx(stage,converted,manifest)
        return _finish(stage,manifest)


def _run(argv, timeout):
    """Bound process lifetime, descendants and stdout/stderr without pipe deadlock."""
    record = dict(argv=argv, argv_sha256=io.fingerprint(argv), returncode=None, stdout='', stderr='', failure=None)
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        child = subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
        start = time.monotonic()
        try:
            while child.poll() is None:
                if time.monotonic()-start > timeout:
                    record['failure']='timeout'; break
                if os.fstat(stdout.fileno()).st_size > MAX_PROCESS_BYTES or os.fstat(stderr.fileno()).st_size > MAX_PROCESS_BYTES:
                    record['failure']='process output limit'; break
                time.sleep(.01)
        finally:
            # Kill the whole private session even if its parent exited first.
            try: os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            child.wait()
        record['returncode']=child.returncode
        for name,stream in [('stdout',stdout),('stderr',stderr)]:
            stream.seek(0); payload=stream.read(MAX_PROCESS_BYTES+1)
            if len(payload)>MAX_PROCESS_BYTES: record['failure']='process output limit'
            record[name]=payload[:MAX_PROCESS_BYTES].decode('utf-8',errors='replace')
    return record


def recover_legacy_doc(source, out, converter=None, timeout=60):
    """Recover with an existing optional soffice; retain explicit failures/logs."""
    io.require(type(timeout) in (int,float) and 0 < timeout <= 300, 'timeout must be >0 and <=300 seconds')
    body = _source(source); _out(out,[source])
    note = 'Recorded isolated soffice conversion of retained source.doc; conversion correctness requires source review.'
    with io.publish(out) as stage:
        manifest = _base(note); (stage/'source.doc').write_bytes(body)
        conversion=dict(mode='isolated_soffice',declaration=note,tool=None,
                        profile_settings=PROFILE_SETTINGS,profile_settings_sha256=_sha(PROFILE_SETTINGS.encode()),runs=[],pdf_validation=None)
        selected = converter if converter is not None else shutil.which('soffice')
        if selected is None or not Path(selected).exists():
            manifest.update(status='backend_unavailable',recovered=False,error='Existing soffice converter unavailable')
        else:
            # soffice commonly is a package-managed symlink; pin its regular target.
            tool = Path(selected).absolute().resolve()
            io.require(tool.is_file() and os.access(tool,os.X_OK), 'Converter must be an existing executable regular file')
            tool_hash = io.ex.digest(tool)
            conversion['tool']=dict(path=str(tool),sha256=tool_hash,bytes=tool.stat().st_size)
            try:
                with tempfile.TemporaryDirectory(prefix='.legacy-convert-',dir=stage.parent) as temporary:
                    temporary=Path(temporary); profile=temporary/'profile'
                    (profile/'user').mkdir(parents=True,mode=0o700)
                    (profile/'user/registrymodifications.xcu').write_text(PROFILE_SETTINGS,encoding='utf-8')
                    version=_run([str(tool),'--version'],min(timeout,15)); conversion['runs'].append(version)
                    io.require(version['returncode']==0 and version['failure'] is None and version['stdout'].strip(), 'Converter version failed: '+str(version['failure']))
                    conversion['tool']['version']=version['stdout'].strip()
                    for fmt in ('docx','pdf'):
                        output=temporary/fmt; output.mkdir()
                        argv=[str(tool),'-env:UserInstallation='+profile.as_uri(),'--headless','--nologo',
                              '--nodefault','--nolockcheck','--norestore','--convert-to',fmt,'--outdir',str(output),str(stage/'source.doc')]
                        run=_run(argv,timeout); conversion['runs'].append(run)
                        io.require(run['returncode']==0 and run['failure'] is None, 'Conversion failed: '+str(run['failure'] or run['returncode']))
                        expected=output/('source.'+fmt)
                        io.require(set(output.iterdir())=={expected} and expected.is_file() and not expected.is_symlink(), 'Expected conversion output file missing or unexpected files')
                        payload=_bytes(expected)
                        if fmt=='docx': _add_docx(stage,payload,manifest)
                        else:
                            conversion['pdf_validation']={}
                            _pdf(payload,conversion['pdf_validation'])
                            (stage/'converted.pdf').write_bytes(payload)
            except (OSError,ValueError) as exc:
                # A failed PDF step may leave useful DOCX evidence. Keep it explicit.
                manifest.update(status='conversion_failed',recovered=False,error=str(exc))
            io.require(_source(source)==body and (stage/'source.doc').read_bytes()==body, 'Source changed during conversion')
            io.require(tool.is_file() and io.ex.digest(tool)==tool_hash, 'Converter changed during conversion')
        io.write_json(stage/'conversion.json',conversion)
        return _finish(stage,manifest)


def _json(path):
    def pairs(items):
        result={}
        for key,value in items:
            io.require(key not in result,'Duplicate JSON key'); result[key]=value
        return result
    try:
        return json.loads(_bytes(path).decode('utf-8'),object_pairs_hook=pairs,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    except (UnicodeError,json.JSONDecodeError) as exc: raise ValueError('Invalid JSON') from exc


def validate_legacy(path):
    """Replay local pins and actual package/media/text; never run a saved tool."""
    path=_path(path); base=path.parent; data=_json(path)
    expected=set(_base('note'))
    io.require(type(data) is dict and set(data)==expected and data['schema_version']==VERSION,'Invalid legacy manifest schema')
    io.require(data['status'] in ('recovered','backend_unavailable','conversion_failed') and
               data['recovered'] is (data['status']=='recovered'),'Invalid legacy status')
    io.require(all(data[k] is False for k in ('human_reviewed','analysis_ready','meta_analysis_eligible')),'Review/analysis flags must stay false')
    io.text(data['conversion_note'],'conversion_note')
    io.require(data['pagination']==PAGINATION and data['limitations']==LIMITATIONS,'Changed legacy scope/limitations')
    io.require((data['error'] is None) == data['recovered'],'Invalid error/status')
    io.require(type(data['files']) is list and 3<=len(data['files'])<=210,'Invalid file pins')
    names=[]; retained_bytes=0
    for item in data['files']:
        io.require(type(item) is dict and set(item)=={'path','sha256','bytes'},'Invalid file pin')
        target=io.inventory._file(base,item['path'])
        io.require(target.stat().st_size <= MAX_BYTES,'Retained file exceeds limit')
        retained_bytes+=target.stat().st_size
        io.require(retained_bytes<=256*1024*1024,'Retained artifacts exceed total limit')
        io.check_pin(base,item); names.append(item['path'])
    io.require(len(set(names))==len(names),'Duplicate file pins')
    actual=set()
    directories={p.as_posix() for name in names for p in Path(name).parents if p.as_posix()!='.'}
    for target in base.rglob('*'):
        io.require(not target.is_symlink(),'Symlink retained path forbidden')
        if target.is_file(): actual.add(target.relative_to(base).as_posix())
        else: io.require(target.is_dir() and target.relative_to(base).as_posix() in directories,'Unexpected or nonregular retained directory')
    io.require(actual==set(names)|{path.name},'Unexpected or missing retained files')
    _source(base/'source.doc')
    conversion=_json(base/'conversion.json')
    io.require(conversion.get('declaration')==data['conversion_note'],'Conversion declaration differs')
    mode=conversion.get('mode')
    io.require(mode in ('supplied_docx','isolated_soffice'),'Invalid conversion mode')
    if mode=='isolated_soffice':
        io.require(conversion.get('profile_settings')==PROFILE_SETTINGS and
                   conversion.get('profile_settings_sha256')==_sha(PROFILE_SETTINGS.encode()),'Changed private profile settings')
        io.require(set(conversion)=={'mode','declaration','tool','profile_settings','profile_settings_sha256','runs','pdf_validation'},'Invalid conversion record keys')
        _pdf_receipt(conversion['pdf_validation'],data['status']=='recovered')
        io.require(type(conversion.get('runs')) is list and len(conversion['runs'])<=3,'Invalid conversion logs')
        tool=conversion['tool']
        if tool is not None:
            io.require(type(tool) is dict and set(tool) in ({'path','sha256','bytes'},{'path','sha256','bytes','version'}), 'Invalid tool pin')
            io.text(tool['path'],'tool path')
            io.require(isinstance(tool['sha256'],str) and re.fullmatch('[0-9a-f]{64}',tool['sha256']) is not None and type(tool['bytes']) is int and tool['bytes']>0,'Invalid tool digest/size')
        for index,run in enumerate(conversion['runs']):
            io.require(type(run) is dict and set(run)=={'argv','argv_sha256','returncode','stdout','stderr','failure'},'Invalid process record')
            argv=run['argv']
            io.require(type(argv) is list and all(isinstance(a,str) for a in argv) and run['argv_sha256']==io.fingerprint(argv),'Changed command hash')
            io.require(tool is not None and argv and argv[0]==tool['path'],'Command/tool disagreement')
            io.require(type(run['returncode']) is int and all(isinstance(run[k],str) and len(run[k].encode('utf-8'))<=3*MAX_PROCESS_BYTES for k in ('stdout','stderr')) and run['failure'] in (None,'timeout','process output limit'),'Invalid process result')
            if index==0:
                io.require(argv==[tool['path'],'--version'],'Invalid version command')
                if data['status']=='recovered' or (run['returncode']==0 and run['failure'] is None and run['stdout'].strip()):
                    io.require('version' in tool,'Missing successful converter version')
                    io.text(tool['version'],'converter version')
                if 'version' in tool: io.require(tool['version']==run['stdout'].strip(),'Tool version/log disagreement')
            else:
                io.require(len(argv)==12 and argv[1].startswith('-env:UserInstallation=file:') and
                           argv[2:8]==['--headless','--nologo','--nodefault','--nolockcheck','--norestore','--convert-to'] and
                           argv[8]==('docx' if index==1 else 'pdf') and argv[9]=='--outdir' and
                           Path(argv[11]).name=='source.doc','Invalid isolated conversion command')
        if data['status']=='backend_unavailable': io.require(tool is None and not conversion['runs'],'Unavailable backend has tool/runs')
        if data['status']=='recovered':
            io.require(len(conversion['runs'])==3 and all(r.get('returncode')==0 and r.get('failure') is None for r in conversion['runs']),'Successful recovery has failed/missing converter runs')
            io.require('converted.pdf' in names,'Missing converted PDF')
    else:
        io.require(data['status']=='recovered' and conversion==dict(mode='supplied_docx',declaration=data['conversion_note'],tool=None,profile_settings=None,runs=[]),'Invalid supplied conversion')
    allowed={'source.doc','conversion.json','review.md'}
    if 'converted.docx' in names:
        members,media,reading=_inspect(_bytes(base/'converted.docx'))
        io.require(members==data['package_members'] and [r for r,p in media]==data['media'],'Package/media inventory differs from actual converted DOCX')
        io.require(_json(base/'reading.json')==reading,'Reading differs from actual converted DOCX')
        allowed.update(('converted.docx','reading.json'))
        for record,payload in media:
            io.require(_bytes(base/record['path'])==payload,'Media differs from actual DOCX member')
            allowed.add(record['path'])
    else:
        io.require(not data['recovered'] and data['media']==[] and data['package_members']==[],'Missing converted DOCX')
    if 'converted.pdf' in names:
        _pdf(_bytes(base/'converted.pdf')); allowed.add('converted.pdf')
    io.require(set(names)==allowed,'Unexpected retained artifact')
    io.require(_bytes(base/'review.md').decode('utf-8')==_review(data),'Changed review notes')
    return data


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    recover=commands.add_parser('recover',help='Isolated conversion with an existing optional soffice')
    recover.add_argument('source'); recover.add_argument('--out',required=True)
    recover.add_argument('--converter'); recover.add_argument('--timeout',type=float,default=60)
    validate=commands.add_parser('validate',help='Replay retained legacy.json without executing a converter')
    validate.add_argument('manifest')
    args=parser.parse_args(argv)
    try:
        data=recover_legacy_doc(args.source,args.out,args.converter,args.timeout) if args.command=='recover' else validate_legacy(args.manifest)
        print(json.dumps(dict(status=data['status'],recovered=data['recovered'],manifest=str(Path(args.out)/'legacy.json') if args.command=='recover' else args.manifest)))
        return 0 if args.command=='validate' or data['recovered'] else 1
    except (ValueError,OSError) as exc:
        parser.exit(2,str(exc)+'\n')

if __name__=='__main__': raise SystemExit(main())
