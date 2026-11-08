"""Bounded local PDF/DOCX image and text evidence (Python 3.9+).

``prepare(source, out, pages=None, dpi=200)`` publishes a new portable directory
and returns its manifest Path. PDF preparation needs already installed Poppler;
DOCX needs only the existing standard-library Office reader. ``validate(path)``
never executes a processor, follows an external relationship, or uses a network.

Image objects, masks and keyword hits are candidates, not accepted figures or
statistical observations. Retained hashes establish internal consistency only.
Offline replay cannot authenticate arbitrary PDF rendering/text against its
compressed source: it replays retained Poppler inventories and bounding-box XML.
"""
import argparse
import hashlib
import io as byte_io
import json
import math
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import signal
import struct
import subprocess
import tempfile
import time
import zipfile
import zlib

from . import legacy_assets as legacy
from . import review_support as io
import attachment_readers

VERSION = 'figure-source-package@1'
MAX_BYTES = 64 * 1024 * 1024
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
MAX_PIXELS = 16_000_000
MAX_TOTAL_PIXELS = 128_000_000
MAX_PAGES = 32
MAX_MEDIA = 200
MAX_BLOCKS = 100_000
MAX_OUTPUT_FILES = 1000
MAX_PROCESS_BYTES = 1024 * 1024
MAX_SECONDS = 180
ZIP_LIMITS = dict(max_member_bytes=32*1024*1024, max_total_bytes=128*1024*1024,
                  max_files=1000, max_depth=3, max_ratio=200)
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
REL = '{http://schemas.openxmlformats.org/package/2006/relationships}'
X = '{http://www.w3.org/1999/xhtml}'
LIMITATIONS = [
    'Assets and keyword hints are candidates; proximity does not establish caption, panel, or statistical identity.',
    'No OCR, scientific inference, human review, acceptance, author statistics, or analysis eligibility is established.',
    'Hashes establish retained internal consistency, not publisher originals, source authenticity, or conversion correctness.',
    'PDF offline validation rederives mappings from retained Poppler text/list metadata; arbitrary render/text authenticity against compressed PDF bytes is unprovable here.',
    'Invalid XML control bytes in retained Poppler text are replaced by U+FFFD only for parsing, counted explicitly, and never interpreted as a numeric glyph.',
    'DOCX scope is main-body XML paragraphs/tables and actual word/media bytes; no Word page numbers are inferred. Other stories and OLE are unread.',
    'External DOCX relationships remain inert declarations and are never fetched. Legacy DOC needs explicitly declared derived DOCX; XLSX images are unsupported.',
]


def _sha(body):
    return hashlib.sha256(body).hexdigest()


def _same(actual, expected):
    # Python equality aliases True with 1; physical IDs/bounds cannot do that.
    return io.canonical(actual) == io.canonical(expected)


def _read(path, limit=MAX_FILE_BYTES):
    path = legacy._path(path)
    io.require(path.stat().st_size <= limit, 'File exceeds bounded size')
    with path.open('rb') as stream:
        body = stream.read(limit+1)
    io.require(len(body) <= limit, 'File exceeds bounded size')
    return body


def _selected(pages):
    if pages is None:
        return None
    io.require(type(pages) is list and 1 <= len(pages) <= MAX_PAGES and
               all(type(p) is int and p > 0 for p in pages) and
               pages == sorted(set(pages)),
               'pages must be distinct ascending physical integers, at most 32')
    return list(pages)


def _dpi(dpi):
    io.require(type(dpi) is int and 36 <= dpi <= 600, 'dpi must be an integer from 36 to 600')


def _source(body, kind):
    digest = _sha(body); identity = 'source-'+digest
    return dict(source_id=identity, id=identity, path='source.'+kind,
                sha256=digest, bytes=len(body))


def _asset(identity, path, kind, origin, encoding, page=None, width=None,
           height=None, member=None, relationship_ids=None, image_type=None,
           object_id=None):
    return dict(asset_id=identity, id=identity, path=path, kind=kind, origin=origin,
                encoding=encoding, page=page, width=width, height=height,
                member=member, relationship_ids=relationship_ids or [],
                type=image_type, object_id=object_id)


def _block(identity, text, page, bbox, locator, asset_refs=None, relationship_refs=None):
    return dict(block_id=identity, id=identity, text=text, page=page, bbox=bbox,
                locator=locator, location=locator, asset_refs=asset_refs or [],
                relationship_refs=relationship_refs or [])


def _hints(blocks):
    return [dict(block_id=b['block_id'], kind='figure_candidate', text=b['text'])
            for b in blocks if re.search(r'\b(?:fig(?:ure)?\.?|panel)\s*[A-Za-z0-9]|图\s*[一二三四五六七八九十0-9]', b['text'], re.I)]


def _xml(body, xhtml=False):
    if xhtml:
        # Poppler emits this literal external DTD declaration; it is removed,
        # never resolved. Any remaining declaration is rejected by _xml.
        body = re.sub(br'^<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">', b'', body)
    try:
        return attachment_readers._xml(body, attachment_readers._limits({}))
    except (ValueError, attachment_readers.ReadingError) as exc:
        raise ValueError('Invalid bounded XML: '+str(exc)) from exc


def _dimensions(body):
    """Read raster headers without decoding unbounded pixel buffers."""
    if body.startswith(b'\x89PNG\r\n\x1a\n') and len(body) >= 24 and body[12:16] == b'IHDR':
        return struct.unpack('>II', body[16:24])
    if body.startswith(b'\xff\xd8'):
        position = 2
        while position+4 <= len(body):
            if body[position] != 255:
                break
            while position < len(body) and body[position] == 255:
                position += 1
            if position >= len(body):
                break
            marker = body[position]; position += 1
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                continue
            if position+2 > len(body):
                break
            size = int.from_bytes(body[position:position+2], 'big')
            if size < 2 or position+size > len(body):
                break
            if marker in (0xC0,0xC1,0xC2,0xC3,0xC5,0xC6,0xC7,0xC9,0xCA,0xCB,0xCD,0xCE,0xCF) and size >= 7:
                height, width = struct.unpack('>HH', body[position+3:position+7]); return width, height
            position += size
    if body.startswith(b'\0\0\0\x0cjP  \r\n\x87\n'):
        # JP2 container: bounded box traversal, never pixel decompression.
        def boxes(start,end,depth=0):
            if depth > 4: return None
            count = 0
            while start+8 <= end and count < 256:
                size = int.from_bytes(body[start:start+4],'big'); kind = body[start+4:start+8]; header = 8
                if size==1:
                    if start+16>end: return None
                    size = int.from_bytes(body[start+8:start+16],'big'); header=16
                if size==0: size=end-start
                if size<header or start+size>end: return None
                if kind==b'ihdr' and size>=header+8:
                    height,width = struct.unpack('>II',body[start+header:start+header+8]); return width,height
                if kind==b'jp2h':
                    found = boxes(start+header,start+size,depth+1)
                    if found: return found
                start += size; count += 1
            return None
        result = boxes(0,len(body))
        if result: return result
    if body.startswith(b'\xffO\xffQ') and len(body)>=24:
        width,height,xoffset,yoffset = struct.unpack('>IIII',body[8:24])
        return width-xoffset,height-yoffset
    return None, None


def _direct_native_stream(body, object_id, encoding):
    """Recognize simple direct-length native image streams without a PDF VM.

    When derivable, bind exported native bytes to their saved PDF object. Other
    encodings, indirect stream lengths and encrypted/ambiguous objects remain
    covered only by the explicit offline-authenticity limitation.
    """
    number,generation = object_id.split()
    matches = list(re.finditer(rb'(?m)(?:^|[\r\n])\s*'+number.encode()+rb'\s+'+generation.encode()+rb'\s+obj\b',body))
    if len(matches)!=1: return None
    start = matches[0].end(); header = body[start:start+65536]
    stream = re.search(rb'\bstream(?:\r\n|\n|\r)',header)
    if stream is None: return None
    dictionary = header[:stream.start()]
    filter_name = b'DCTDecode' if encoding=='jpeg' else b'JPXDecode'
    if not re.search(rb'/Subtype\s*/Image\b',dictionary) or not re.search(rb'/Filter\s*(?:/|\[\s*/)' + filter_name + rb'\b',dictionary): return None
    length = re.search(rb'/Length\s+(\d+)\b',dictionary)
    if length is None or re.match(rb'\s+\d+\s+R\b',dictionary[length.end():]): return None
    size = int(length.group(1)); offset = start+stream.end()
    if size>MAX_BYTES or offset+size>len(body): return None
    return body[offset:offset+size]


def _pixels(width, height):
    io.require(type(width) is int and type(height) is int and width > 0 and
               height > 0 and width*height <= MAX_PIXELS, 'Image exceeds bounded pixel budget')
    return width*height


def _docx(body):
    """Rebuild media/relationships/body positions directly from retained ZIP."""
    parts = {}
    try:
        with zipfile.ZipFile(byte_io.BytesIO(body)) as archive:
            entries = io.inventory._entries(archive, ZIP_LIMITS)
            budget = io.inventory._Budget(ZIP_LIMITS)
            reader = io.inventory.StrictZipReader(archive, entries, dict(ZIP_LIMITS))
            for entry in entries:
                payload = io.inventory._strict_member(reader, entry, budget)
                if not entry.is_dir():
                    parts[entry.filename] = payload
        legacy._docx_metadata(parts)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, zlib.error) as exc:
        raise ValueError('Invalid DOCX package: '+str(exc)) from exc
    io.require('word/document.xml' in parts, 'Missing Word main document')
    root = _xml(parts['word/document.xml'])
    io.require(root.tag == W+'document', 'Invalid Word document root')
    bodies = root.findall(W+'body'); io.require(len(bodies) == 1, 'Expected one Word body')
    relationships = {}
    if 'word/_rels/document.xml.rels' in parts:
        rels = _xml(parts['word/_rels/document.xml.rels'])
        io.require(rels.tag == REL+'Relationships', 'Invalid Word relationship root')
        for item in rels:
            identity = item.get('Id'); io.text(identity, 'relationship Id')
            io.require(item.tag == REL+'Relationship' and identity not in relationships,
                       'Invalid or duplicate Word relationship')
            target = item.get('Target'); io.text(target, 'relationship target')
            mode = item.get('TargetMode', 'Internal')
            io.require(mode in ('Internal','External'), 'Invalid relationship mode')
            if mode == 'Internal':
                io.require('\\' not in target and '\x00' not in target and not re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', target),
                           'Unsafe internal relationship')
                target = posixpath.normpath(target.lstrip('/') if target.startswith('/') else 'word/'+target)
                io.inventory._relative(target)
                io.require(target in parts, 'Missing internal relationship member')
            relationships[identity] = dict(id=identity, target=target, mode=mode, type=item.get('Type'))
    media = sorted(name for name in parts if name.startswith('word/media/'))
    io.require(len(media) <= MAX_MEDIA, 'Media exceeds bounded count')
    assets = []; payloads = {}; by_member = {}; total_pixels = 0
    for index, member in enumerate(media, 1):
        payload = parts[member]; encoding = legacy._media_format(payload)
        suffix = PurePosixPath(member).suffix.lower()
        if not re.fullmatch(r'\.[a-z0-9]{1,8}', suffix): suffix = '.bin'
        path = 'media/'+str(index).zfill(4)+suffix
        width,height = _dimensions(payload)
        if width is not None:
            total_pixels += _pixels(width,height)
        identity = 'docx-media-'+str(index).zfill(4)
        relids = sorted(k for k,r in relationships.items() if r['mode']=='Internal' and r['target']==member)
        assets.append(_asset(identity,path,'docx_media','package_bytes',encoding,
                             width=width,height=height,member=member,relationship_ids=relids))
        payloads[path] = payload; by_member[member] = identity
    io.require(total_pixels <= MAX_TOTAL_PIXELS, 'Aggregate pixel budget exceeded')
    blocks = []
    def visit(element, path):
        if element.tag == W+'p':
            texts = []
            for node in element.iter():
                if node.tag == W+'t': texts.append(node.text or '')
                elif node.tag == W+'tab': texts.append('\t')
                elif node.tag in (W+'br',W+'cr'): texts.append('\n')
            refs = []; asset_refs = []
            for node in element.iter():
                for key, value in node.attrib.items():
                    if key.startswith(R) and key[len(R):] in ('embed','link','id'):
                        io.require(value in relationships, 'Unresolved body relationship reference')
                        rel = dict(relationships[value]); rel['asset_id'] = by_member.get(rel['target']) if rel['mode']=='Internal' else None
                        if rel not in refs: refs.append(rel)
                        if rel['asset_id'] and rel['asset_id'] not in asset_refs: asset_refs.append(rel['asset_id'])
            locator = dict(part='word/document.xml', path=path,
                           kind='table_cell_paragraph' if '/tc[' in path else 'paragraph')
            blocks.append(_block('docx-block-'+str(len(blocks)+1).zfill(6), ''.join(texts), None, None, locator,asset_refs,refs))
            io.require(len(blocks) <= MAX_BLOCKS, 'Text block budget exceeded')
            return
        counts = {}
        for child in element:
            local = child.tag.split('}')[-1]; counts[local] = counts.get(local,0)+1
            if child.tag in (W+'p',W+'tbl',W+'tr',W+'tc',W+'sdt',W+'sdtContent',W+'customXml'):
                visit(child,path+'/'+local+'['+str(counts[local])+']')
    visit(bodies[0], 'body')
    return assets, blocks, payloads


def _tree_budget(base):
    total = 0; count = 0
    for path in base.rglob('*'):
        io.require(not path.is_symlink(), 'Symlink in retained package')
        if path.is_file():
            count += 1; size = path.stat().st_size; total += size
            io.require(size <= MAX_FILE_BYTES, 'Output file exceeds bounded size')
    io.require(total <= MAX_TOTAL_BYTES and count <= MAX_OUTPUT_FILES, 'Aggregate output budget exceeded')


def _run(argv, stage, deadline):
    """Finite process group, output streams, and on-disk generated byte budgets."""
    io.require(time.monotonic() < deadline, 'Preparation time budget exceeded')
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, start_new_session=True)
        failure = None
        try:
            while process.poll() is None:
                if time.monotonic() >= deadline:
                    failure = 'processor timeout'; break
                if max(os.fstat(stdout.fileno()).st_size,os.fstat(stderr.fileno()).st_size) > MAX_PROCESS_BYTES:
                    failure = 'processor output limit'; break
                try: _tree_budget(stage)
                except ValueError as exc: failure = str(exc); break
                time.sleep(.01)
        finally:
            try: os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            process.wait()
        stdout.seek(0); stderr.seek(0)
        out = stdout.read(MAX_PROCESS_BYTES+1); err = stderr.read(MAX_PROCESS_BYTES+1)
        io.require(len(out) <= MAX_PROCESS_BYTES and len(err) <= MAX_PROCESS_BYTES, 'Processor output limit')
        io.require(failure is None and process.returncode == 0,
                   failure or 'Processor failed: '+err.decode('utf-8',errors='replace')[:1000])
        _tree_budget(stage)
        return out.decode('utf-8',errors='replace'), err.decode('utf-8',errors='replace')


def _number(value):
    try: number = float(value)
    except (TypeError,ValueError) as exc: raise ValueError('Invalid finite PDF coordinate') from exc
    io.require(math.isfinite(number), 'Invalid finite PDF coordinate')
    return number


def _bbox(element, width, height):
    result = [_number(element.get(k)) for k in ('xMin','yMin','xMax','yMax')]
    io.require(0 <= result[0] <= result[2] <= width+.01 and 0 <= result[1] <= result[3] <= height+.01,
               'PDF text bbox outside physical page')
    return result


def _pdf_text(body, page):
    # Some actual Poppler font mappings emit XML 1.0-forbidden ASCII controls.
    # Keep raw processor bytes pinned; display the loss rather than deleting a
    # glyph or silently turning e.g. control+11.2 into a reported number.
    forbidden = rb'[\x00-\x08\x0b\x0c\x0e-\x1f]'
    replacements = len(re.findall(forbidden,body))
    parsed = re.sub(forbidden,b'\xef\xbf\xbd',body)
    root = _xml(parsed, xhtml=True); pages = root.findall('.//'+X+'page')
    io.require(len(pages) == 1, 'Expected exactly one physical bbox page')
    element = pages[0]; width = _number(element.get('width')); height = _number(element.get('height'))
    io.require(0 < width <= 20000 and 0 < height <= 20000, 'Invalid physical PDF page bounds')
    blocks = []
    for index, block in enumerate(element.findall('.//'+X+'block'),1):
        lines = []
        for line in block.findall(X+'line'):
            words = line.findall(X+'word')
            for word in words: _bbox(word,width,height)
            lines.append(' '.join(''.join(w.itertext()) for w in words))
        text = '\n'.join(lines)
        locator = dict(part='pdf',page=page,block=index,unit='pt',origin='top_left')
        blocks.append(_block('pdf-'+str(page).zfill(4)+'-block-'+str(index).zfill(6),text,page,_bbox(block,width,height),locator))
        io.require(len(blocks) <= MAX_BLOCKS, 'Text block budget exceeded')
    diagnostics = dict(xml_control_replacements=replacements,
                       replacement='U+FFFD' if replacements else None)
    return width, height, blocks, diagnostics


def _image_list(text, page):
    rows = []
    lines = text.splitlines()
    io.require(len(lines) >= 2 and lines[0].startswith('page') and lines[1].startswith('---'), 'Invalid retained pdfimages list')
    for line in lines[2:]:
        if not line.strip(): continue
        fields = line.split()
        io.require(len(fields) == 16 and all(re.fullmatch(r'[0-9]+',fields[i]) for i in (0,1,3,4,6,7,10,11)), 'Invalid pdfimages row')
        record = dict(page=int(fields[0]),num=int(fields[1]),type=fields[2],width=int(fields[3]),height=int(fields[4]),encoding=fields[8],object_id=fields[10]+' '+fields[11])
        io.require(record['page']==page and record['type'] in ('image','mask','smask','stencil') and
                   record['num'] not in [r['num'] for r in rows], 'Invalid scoped image identity')
        _pixels(record['width'],record['height']); rows.append(record)
    return rows


def _pdf_inventory(stage, scope):
    """Deterministic offline derivation from retained processor XML/list bytes."""
    pages = []; assets = []; blocks = []; total_pixels = 0
    source_bytes = _read(stage/'source.pdf',MAX_BYTES)
    for page in scope['pages']:
        stem = str(page).zfill(4); text = 'text/'+stem+'.xhtml'; image_list = 'text/'+stem+'-images.txt'; render = 'pages/'+stem+'.png'
        width,height,reading,diagnostics = _pdf_text(_read(stage/text),page)
        rw,rh = _dimensions(_read(stage/render)); total_pixels += _pixels(rw,rh)
        expected = (math.ceil(width*scope['dpi']/72),math.ceil(height*scope['dpi']/72))
        io.require((rw,rh)==expected, 'Rendered dimensions disagree with physical PDF bounds/dpi')
        has_text = any(b['text'].strip() for b in reading)
        status = 'text_available_with_replacement' if has_text and diagnostics['xml_control_replacements'] else ('text_available' if has_text else 'empty_or_unreadable')
        pages.append(dict(page=page,width=width,height=height,unit='pt',render=render,text=text,image_list=image_list,
                          text_status=status,text_diagnostics=diagnostics))
        assets.append(_asset('pdf-page-'+stem,render,'page_render','rendered','png',page=page,width=rw,height=rh,image_type='full_page'))
        rows = _image_list(_read(stage/image_list).decode('utf-8'),page)
        images = stage/'media'/stem
        actual = sorted(p for p in images.iterdir() if p.is_file()) if images.exists() else []
        io.require(len(actual)==len(rows),'Extracted media count differs from retained pdfimages list')
        for row in rows:
            prefix = 'image-'+str(page).zfill(3)+'-'+str(row['num']).zfill(3)
            candidates = [p for p in actual if p.stem==prefix]
            io.require(len(candidates)==1,'Missing or ambiguous extracted image object')
            path = candidates[0]; suffix = path.suffix.lower()
            io.require(suffix in ('.png','.jpg','.jp2'), 'Unexpected extracted image format')
            origin = 'native' if suffix in ('.jpg','.jp2') else 'decoded'
            encoding = {'.png':'png','.jpg':'jpeg','.jp2':'jp2'}[suffix]
            io.require((suffix=='.jpg' and row['encoding']=='jpeg') or (suffix=='.jp2' and row['encoding']=='jp2') or
                       (suffix=='.png' and row['encoding'] not in ('jpeg','jp2')), 'Native/decoded image classification differs from list')
            payload = _read(path); iw,ih = _dimensions(payload)
            if iw is not None: io.require((iw,ih)==(row['width'],row['height']), 'Extracted image dimensions differ from list')
            if suffix=='.jp2': io.require(payload.startswith(b'\0\0\0\x0cjP  \r\n\x87\n') or payload.startswith(b'\xffO\xffQ'), 'Invalid JP2 signature')
            io.require(iw is not None, 'Invalid extracted raster header/dimensions')
            if origin=='native':
                direct = _direct_native_stream(source_bytes,row['object_id'],encoding)
                if direct is not None:
                    io.require(payload==direct,'Native image differs from derivable retained PDF stream')
            total_pixels += _pixels(row['width'],row['height'])
            identity = 'pdf-'+stem+'-image-'+str(row['num']).zfill(4)
            assets.append(_asset(identity,path.relative_to(stage).as_posix(),'embedded_raster',origin,encoding,
                                 page=page,width=row['width'],height=row['height'],image_type=row['type'],object_id=row['object_id']))
        blocks.extend(reading)
    io.require(len(assets)-len(pages) <= MAX_MEDIA and len(blocks) <= MAX_BLOCKS and total_pixels <= MAX_TOTAL_PIXELS,
               'Aggregate media/text/pixel budget exceeded')
    return pages, assets, blocks


def _prepare_pdf(stage, pages, dpi):
    deadline = time.monotonic()+MAX_SECONDS; tools = {}; runs = []
    (stage/'provenance').mkdir(); (stage/'text').mkdir(); (stage/'pages').mkdir()
    def run(name, arguments):
        argv = [tools[name]['path']]+[str(a) for a in arguments]
        stdout,stderr = _run(argv,stage,min(deadline,time.monotonic()+60))
        runs.append(dict(tool=name,argv=argv,stdout=stdout,stderr=stderr))
        return stdout
    for name in ('pdfinfo','pdfimages','pdftoppm','pdftotext'):
        selected = shutil.which(name)
        io.require(selected is not None, 'Optional installed '+name+' unavailable')
        tool = Path(selected).resolve()
        io.require(tool.is_file() and os.access(tool,os.X_OK), 'Processor is not an executable regular file')
        tools[name] = dict(path=str(tool),sha256=io.ex.digest(tool),bytes=tool.stat().st_size)
        stdout,stderr = _run([str(tool),'-v'],stage,min(deadline,time.monotonic()+15))
        io.text((stdout+stderr).strip(),name+' version'); tools[name]['version'] = (stdout+stderr).strip()
    source = stage/'source.pdf'; info = run('pdfinfo',[source]); (stage/'provenance/pdfinfo.txt').write_text(info,encoding='utf-8')
    found = re.search(r'(?m)^Pages:\s+([0-9]+)\s*$',info)
    io.require(found is not None and 1 <= int(found.group(1)) <= 10000, 'Invalid PDF physical page count')
    total = int(found.group(1)); selected = list(range(1,total+1)) if pages is None else pages
    _selected(selected); io.require(max(selected)<=total, 'Selected PDF page exceeds physical page count')
    scope = dict(pages=selected,dpi=dpi,total_pages=total)
    running_pixels = 0; running_media = 0
    for page in selected:
        stem = str(page).zfill(4)
        text = stage/('text/'+stem+'.xhtml')
        run('pdftotext',['-f',page,'-l',page,'-bbox-layout',source,text])
        width,height,blocks,diagnostics = _pdf_text(_read(text),page)
        running_pixels += _pixels(math.ceil(width*dpi/72),math.ceil(height*dpi/72))
        raw = run('pdfimages',['-f',page,'-l',page,'-list',source])
        (stage/('text/'+stem+'-images.txt')).write_text(raw,encoding='utf-8')
        rows = _image_list(raw,page); running_media += len(rows)
        running_pixels += sum(_pixels(r['width'],r['height']) for r in rows)
        io.require(running_media <= MAX_MEDIA and running_pixels <= MAX_TOTAL_PIXELS, 'Aggregate image pixel/count budget exceeded')
        media = stage/('media/'+stem); media.mkdir(parents=True)
        run('pdfimages',['-f',page,'-l',page,'-p','-png','-j','-jp2',source,media/'image'])
        # Empty directories are not retained in an exact-closure package.
        if not any(media.iterdir()): media.rmdir()
        run('pdftoppm',['-f',page,'-l',page,'-singlefile','-r',dpi,'-png',source,stage/('pages/'+stem)])
    media_root = stage/'media'
    if media_root.exists() and not any(media_root.iterdir()): media_root.rmdir()
    for tool in tools.values():
        io.require(io.ex.digest(Path(tool['path']))==tool['sha256'], 'Processor changed during preparation')
    io.write_json(stage/'provenance/tools.json',dict(tools=tools,runs=runs))
    return scope, _pdf_inventory(stage,scope)


def _pins(stage):
    _tree_budget(stage)
    return [io.pin(stage,p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file() and p.name!='manifest.json']


def prepare(source, out, pages=None, dpi=200):
    """Publish a new source package; failures never publish a partial result."""
    pages = _selected(pages); _dpi(dpi)
    selected = legacy._path(source); body = _read(selected,MAX_BYTES)
    kind = 'pdf' if body.startswith(b'%PDF-') else ('docx' if body.startswith(b'PK') else None)
    io.require(kind is not None, 'Supported sources are PDF or DOCX (legacy DOC requires derived DOCX)')
    legacy._out(out,[selected])
    if kind == 'docx':
        io.require(pages is None, 'DOCX has structural XML locations, not physical Word pages')
        assets,blocks,payloads = _docx(body)
    with io.publish(out) as stage:
        (stage/('source.'+kind)).write_bytes(body)
        if kind == 'pdf':
            scope,(physical,assets,blocks) = _prepare_pdf(stage,pages,dpi)
        else:
            scope = dict(pages=[],body='word/document.xml'); physical = []
            for relative,payload in payloads.items():
                target = stage/relative; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(payload)
        manifest = dict(schema_version=VERSION,source=_source(body,kind),kind=kind,scope=scope,
                        pages=physical,assets=assets,blocks=blocks,hints=_hints(blocks),
                        limitations=list(LIMITATIONS),files=_pins(stage))
        io.write_json(stage/'manifest.json',manifest)
        validate(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def _closure(base, files):
    io.require(type(files) is list and len(files) <= MAX_OUTPUT_FILES, 'Invalid retained files')
    names = []
    for pin in files:
        io.require(type(pin) is dict, 'Invalid retained pin')
        io.require(type(pin.get('bytes')) is int and pin['bytes']>=0 and
                   isinstance(pin.get('sha256'),str) and re.fullmatch('[0-9a-f]{64}',pin['sha256']), 'Invalid typed retained pin')
        name = io.inventory._relative(pin.get('path'))
        io.require(name!='manifest.json' and name not in names,'Duplicate/reserved retained pin')
        io.check_pin(base,pin); names.append(name)
    actual = set(); directories = set()
    for path in base.rglob('*'):
        io.require(not path.is_symlink(), 'Symlink in package closure')
        relative = path.relative_to(base).as_posix()
        if path.is_file(): actual.add(relative)
        elif path.is_dir(): directories.add(relative)
        else: raise ValueError('Special file in package closure')
    expected_dirs = {parent.as_posix() for name in names for parent in PurePosixPath(name).parents if str(parent)!='.'}
    io.require(actual==set(names)|{'manifest.json'} and directories==expected_dirs, 'Package exact closure differs from inventory')
    _tree_budget(base)


def validate(path):
    """Replay retained structure and pins with no tools, network, or original path."""
    path = legacy._path(path)
    if path.is_dir(): path = legacy._path(path/'manifest.json')
    io.require(path.name=='manifest.json', 'Expected manifest.json')
    manifest = io.load(path); base = path.parent
    keys = {'schema_version','source','kind','scope','pages','assets','blocks','hints','limitations','files'}
    io.require(type(manifest) is dict and set(manifest)==keys and manifest['schema_version']==VERSION, 'Invalid figure source manifest')
    io.require(manifest['kind'] in ('pdf','docx') and manifest['limitations']==LIMITATIONS, 'Invalid source kind/limitations')
    _closure(base,manifest['files'])
    kind = manifest['kind']; body = _read(base/('source.'+kind),MAX_BYTES)
    io.require(_same(manifest['source'],_source(body,kind)), 'Source metadata differs from retained bytes')
    if kind == 'docx':
        io.require(_same(manifest['scope'],dict(pages=[],body='word/document.xml')) and manifest['pages']==[], 'Invalid DOCX structural scope')
        assets,blocks,payloads = _docx(body)
        for relative,payload in payloads.items():
            io.require(_read(base/relative)==payload,'DOCX media differs from retained package member')
        expected_files = {'source.docx'}|set(payloads)
    else:
        io.require(body.startswith(b'%PDF-'), 'Invalid PDF header')
        scope = manifest['scope']
        io.require(type(scope) is dict and set(scope)=={'pages','dpi','total_pages'}, 'Invalid PDF scope')
        io.require(type(scope['pages']) is list, 'Invalid PDF physical pages')
        selected = _selected(scope['pages']); _dpi(scope['dpi'])
        info = _read(base/'provenance/pdfinfo.txt').decode('utf-8')
        found = re.search(r'(?m)^Pages:\s+([0-9]+)\s*$',info)
        io.require(found is not None and type(scope['total_pages']) is int and scope['total_pages']==int(found.group(1)) and
                   max(selected)<=scope['total_pages'], 'PDF scope differs from retained page metadata')
        pages,assets,blocks = _pdf_inventory(base,scope)
        io.require(_same(manifest['pages'],pages), 'Physical page mapping differs from bbox/render metadata')
        provenance = io.load(base/'provenance/tools.json')
        io.require(type(provenance) is dict and set(provenance)=={'tools','runs'} and
                   set(provenance['tools'])=={'pdfinfo','pdfimages','pdftoppm','pdftotext'}, 'Invalid processor provenance')
        for name,tool in provenance['tools'].items():
            io.require(type(tool) is dict and set(tool)=={'path','sha256','bytes','version'} and
                       isinstance(tool['sha256'],str) and re.fullmatch('[0-9a-f]{64}',tool['sha256']) and
                       type(tool['bytes']) is int and tool['bytes']>0, 'Invalid processor pin')
            io.text(tool['path'],'processor path'); io.text(tool['version'],'processor version')
        # Logs are inert declarations, not executable replay programs.
        io.require(type(provenance['runs']) is list and len(provenance['runs'])==1+4*len(selected), 'Invalid processor run count')
        runs = provenance['runs']
        io.require(all(type(r) is dict and set(r)=={'tool','argv','stdout','stderr'} and
                       type(r['argv']) is list and all(isinstance(a,str) for a in r['argv']) and
                       all(isinstance(r[k],str) and len(r[k].encode('utf-8'))<=MAX_PROCESS_BYTES for k in ('stdout','stderr')) for r in runs),
                   'Invalid retained processor run')
        io.require(len(runs[0]['argv'])==2 and runs[0]['tool']=='pdfinfo' and
                   runs[0]['argv'][0]==provenance['tools']['pdfinfo']['path'] and
                   PurePosixPath(runs[0]['argv'][1]).name=='source.pdf' and runs[0]['stdout']==info,
                   'Invalid retained PDF metadata command')
        retained_source = runs[0]['argv'][1]; retained_base = str(PurePosixPath(retained_source).parent)
        for offset,page in enumerate(selected):
            stem = str(page).zfill(4)
            expected = [
                ('pdftotext',['-f',str(page),'-l',str(page),'-bbox-layout',retained_source,retained_base+'/text/'+stem+'.xhtml']),
                ('pdfimages',['-f',str(page),'-l',str(page),'-list',retained_source]),
                ('pdfimages',['-f',str(page),'-l',str(page),'-p','-png','-j','-jp2',retained_source,retained_base+'/media/'+stem+'/image']),
                ('pdftoppm',['-f',str(page),'-l',str(page),'-singlefile','-r',str(scope['dpi']),'-png',retained_source,retained_base+'/pages/'+stem]),
            ]
            for index,(name,args) in enumerate(expected):
                record = runs[1+offset*4+index]
                io.require(record['tool']==name and record['argv']==[provenance['tools'][name]['path']]+args,
                           'Retained processor command differs from physical page scope')
                if index==1:
                    io.require(record['stdout']==_read(base/('text/'+stem+'-images.txt')).decode('utf-8'), 'Image list differs from processor output')
        expected_files = {'source.pdf','provenance/pdfinfo.txt','provenance/tools.json'}
        expected_files.update(a['path'] for a in assets)
        expected_files.update(p[k] for p in pages for k in ('text','image_list'))
    io.require(_same(manifest['assets'],assets) and _same(manifest['blocks'],blocks) and _same(manifest['hints'],_hints(blocks)),
               'Source assets, physical text, relationships, or hints differ from retained source mapping')
    io.require(set(p['path'] for p in manifest['files'])==expected_files,'Inventory contains unsupported/unmapped retained file')
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action',required=True)
    prepare_parser = actions.add_parser('prepare'); prepare_parser.add_argument('source'); prepare_parser.add_argument('--out',required=True)
    prepare_parser.add_argument('--pages',help='ascending physical PDF pages, e.g. 1,3'); prepare_parser.add_argument('--dpi',type=int,default=200)
    validate_parser = actions.add_parser('validate'); validate_parser.add_argument('manifest')
    args = parser.parse_args(argv)
    try:
        if args.action=='prepare':
            pages = None if args.pages is None else [int(p) for p in args.pages.split(',')]
            result = dict(manifest=str(prepare(args.source,args.out,pages,args.dpi)))
        else: result = validate(args.manifest)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False)); return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps(dict(error=str(exc)),ensure_ascii=False)); return 1


if __name__=='__main__':
    raise SystemExit(main())
