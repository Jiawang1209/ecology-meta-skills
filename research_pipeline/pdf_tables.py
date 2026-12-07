"""Bounded PDF table observations and explicit source-bound cell candidates (stdlib).

No table finding, statistical-identity inference, unit conversion, or adoption.
Retained-reader replay checks internal consistency; it is not a signature proving
that an untrusted package contains the originally observed tool output.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import selectors
import signal
import shutil
import struct
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

VERSION = 'pdf-table-candidates/1'
MAX_SOURCE = 100 * 1024 * 1024
MAX_RAW = 32 * 1024 * 1024
MAX_PAGES = 12
MAX_FRAGMENTS = 20000
MAX_CELLS = 1000
TIMEOUT = 90
DPI = 144


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    path = Path(path)
    if path.stat().st_size > MAX_RAW:
        raise ValueError('JSON exceeds bounded size')
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    def constant(value):
        raise ValueError(f'nonfinite JSON constant: {value}')
    def floating(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError('nonfinite JSON number')
        return parsed
    return json.loads(path.read_text(), object_pairs_hook=pairs, parse_constant=constant, parse_float=floating)


def save(path, obj):
    # Bounded serialization completes before creating/replacing the destination.
    buffer = io.BytesIO()
    encoder = json.JSONEncoder(ensure_ascii=False, indent=2, allow_nan=False)
    for chunk in encoder.iterencode(obj):
        for offset in range(0, len(chunk), 4096):
            part = chunk[offset:offset+4096].encode('utf-8')
            if buffer.tell() + len(part) + 1 > MAX_RAW:
                raise ValueError('JSON serialization exceeds bounded size')
            buffer.write(part)
    buffer.write(b'\n')
    Path(path).write_bytes(buffer.getvalue())


def box(value):
    if not isinstance(value, list) or len(value) != 4 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in value):
        raise ValueError('box must contain four finite point coordinates')
    if not (0 <= value[0] < value[2] and 0 <= value[1] < value[3]):
        raise ValueError('invalid box extent')
    return list(map(float, value))


def intersects(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def contains(a, b):
    return a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]


def parse_native(raw):
    if len(raw.encode()) > MAX_RAW or '<!ENTITY' in raw:
        raise ValueError('unsafe or oversized native reader output')
    root = ET.fromstring(raw)
    pages = []
    for page in root.findall('page'):
        number = int(page.attrib['number'])
        fonts = {f.attrib['id']: dict(f.attrib) for f in page.findall('fontspec')}
        fragments = []
        for i, element in enumerate(page.findall('text'), 1):
            x, y, w, h = [float(element.attrib[k]) for k in ('left', 'top', 'width', 'height')]
            # Empty/zero-width reader items cannot provide a region selection.
            if w <= 0 or h <= 0:
                continue
            fragments.append(dict(id=f'p{number}-f{i}', text=''.join(element.itertext()), box=box([x, y, x+w, y+h]), font=fonts.get(element.attrib.get('font'), {}), raw_xml=ET.tostring(element, encoding='unicode')))
        if len(fragments) > MAX_FRAGMENTS:
            raise ValueError('too many native fragments')
        pages.append(dict(number=number, width=float(page.attrib['width']), height=float(page.attrib['height']), fragments=fragments))
    if not pages or len(pages) > MAX_PAGES:
        raise ValueError('native reader returned no pages or too many pages')
    return dict(route='native', pages=pages)


def parse_ocr(raw, page, width, height, dpi=DPI):
    if len(raw.encode()) > MAX_RAW:
        raise ValueError('OCR output exceeds bounded size')
    fragments = []
    for record in csv.DictReader(io.StringIO(raw), delimiter='\t'):
        if record.get('level') != '5' or not record.get('text', '').strip():
            continue
        x, y, w, h = [float(record[k]) * 72 / dpi for k in ('left', 'top', 'width', 'height')]
        confidence = float(record['conf'])
        if not math.isfinite(confidence) or not -1 <= confidence <= 100:
            raise ValueError('invalid OCR confidence')
        fragments.append(dict(id=f'p{page}-f{len(fragments)+1}', text=record['text'], box=box([x, y, x+w, y+h]), font=None, ocr_confidence=confidence, raw_tsv=dict(record)))
    if len(fragments) > MAX_FRAGMENTS:
        raise ValueError('too many OCR fragments')
    return dict(route='ocr_estimate', pages=[dict(number=page, width=width, height=height, fragments=fragments)])


def run(command, include_stderr=False):
    """Actively drain bounded streams and reap an oversized/timed-out tool (POSIX)."""
    if os.name != 'posix':
        raise ValueError('bounded reader execution currently requires POSIX')
    process = None
    streams = [bytearray(), bytearray()]
    total = 0
    deadline = time.monotonic() + TIMEOUT
    with selectors.DefaultSelector() as selector:
        try:
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
            selector.register(process.stdout, selectors.EVENT_READ, 0)
            selector.register(process.stderr, selectors.EVENT_READ, 1)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ValueError(f'reader deadline exceeded: {command[0]}')
                events = selector.select(remaining)
                for key, _ in events:
                    # At most one overflow byte is read before killing the process.
                    chunk = os.read(key.fileobj.fileno(), min(65536, MAX_RAW-total+1))
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    total += len(chunk)
                    if total > MAX_RAW:
                        raise ValueError('reader output exceeds bounded size')
                    streams[key.data].extend(chunk)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError(f'reader deadline exceeded: {command[0]}')
            returncode = process.wait(timeout=remaining)
            if returncode:
                errors = bytes(streams[1][:2000]).decode(errors='replace')
                raise ValueError(f'reader failed ({returncode}): {command[0]}: {errors}')
            return bytes(streams[0] + streams[1]) if include_stderr else bytes(streams[0])
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError(f'reader failed: {command[0]}: {error}') from error
        finally:
            if process is not None:
                # The session also covers children that could keep pipes open after
                # the reader exits. Never leave an overflowing process running.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                process.stdout.close(); process.stderr.close()


def tool(name):
    path = shutil.which(name)
    if not path:
        raise ValueError(f'required installed reader unavailable: {name}')
    path = str(Path(path).resolve())
    version = run([path, '--version' if name == 'tesseract' else '-v'], include_stderr=True)
    return dict(path=path, sha256=sha(path), version=version.decode(errors='replace')[:4000])


def trusted_tool(name, recorded):
    current = tool(name)
    if current != recorded:
        raise ValueError(f'current trusted installed reader differs from retained identity: {name}')
    return current


def new_dir(out, inputs):
    out = Path(out).absolute()
    resolved = out.resolve()
    for item in inputs:
        item = Path(item).resolve()
        if resolved == item or resolved in item.parents or item in resolved.parents:
            raise ValueError('output overlaps an input')
    if out.exists() or out.is_symlink():
        raise ValueError('output directory must be new')
    out.mkdir(parents=True)
    return out


def png_size(path):
    with Path(path).open('rb') as stream:
        header = stream.read(24)
    if header[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('reader did not return a PNG')
    return struct.unpack('>II', header[16:24])


def seal(directory):
    directory = Path(directory)
    files = {}
    for path in sorted(directory.rglob('*')):
        if path.is_symlink():
            raise ValueError('package symlinks are not allowed')
        if path.is_file() and path != directory/'closure.json':
            files[path.relative_to(directory).as_posix()] = sha(path)
    save(directory/'closure.json', dict(schema=VERSION, files=files))


def check_seal(directory):
    manifest = load(directory/'closure.json')
    if manifest.get('schema') != VERSION:
        raise ValueError('unsupported package schema')
    files = {}
    for path in directory.rglob('*'):
        if path.is_symlink():
            raise ValueError('package symlinks are not allowed')
        if path.is_file() and path != directory/'closure.json':
            files[path.relative_to(directory).as_posix()] = sha(path)
    if files != manifest['files']:
        raise ValueError('closure inventory/hash mismatch')


def render(source, page, dest, renderer, dpi=DPI, crop=None):
    args = [renderer, '-f', str(page), '-l', str(page), '-r', str(dpi), '-singlefile', '-png']
    if crop is not None:
        x, y, right, bottom = crop
        x, y, right, bottom = math.floor(x*dpi/72), math.floor(y*dpi/72), math.ceil(right*dpi/72), math.ceil(bottom*dpi/72)
        args += ['-x', str(x), '-y', str(y), '-W', str(right-x), '-H', str(bottom-y)]
    run(args + [str(source), str(dest.with_suffix(''))])
    if not dest.exists():
        raise ValueError('page unavailable: renderer produced no image')
    png_size(dest)


def prepare(source, out, pages, route='native'):
    """Retain selected physical PDF pages and reader observations in a new folder."""
    source = Path(source).resolve()
    if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES or len(set(pages)) != len(pages) or any(type(n) is not int or not 1 <= n <= 10000 for n in pages):
        raise ValueError('select 1..12 distinct positive physical page numbers')
    if route not in ('native', 'ocr'):
        raise ValueError('route must be native or explicit ocr')
    if not source.is_file() or source.stat().st_size > MAX_SOURCE:
        raise ValueError('source unavailable or exceeds 100 MiB')
    with source.open('rb') as stream:
        if not stream.read(1024).lstrip().startswith(b'%PDF-'):
            raise ValueError('source is not a PDF')
    out = new_dir(out, [source])
    try:
        shutil.copyfile(source, out/'source.pdf'); (out/'raw').mkdir()
        tools = {name: tool(name) for name in ['pdftoppm', 'pdftohtml' if route == 'native' else 'tesseract']}
        meta = dict(schema=VERSION, source_sha256=sha(out/'source.pdf'), route=route, pages=pages, dpi=DPI, tools=tools)
        save(out/'reading.json', meta)
        observations = dict(route='native' if route == 'native' else 'ocr_estimate', pages=[])
        for page in pages:
            image = out/f'raw/page-{page}.png'
            render(out/'source.pdf', page, image, tools['pdftoppm']['path'])
            if route == 'native':
                raw = run([tools['pdftohtml']['path'], '-f', str(page), '-l', str(page), '-xml', '-zoom', '1', '-i', '-stdout', str(out/'source.pdf')]).decode('utf-8')
                (out/f'raw/page-{page}.xml').write_text(raw)
                parsed = parse_native(raw)
            else:
                raw = run([tools['tesseract']['path'], str(image), 'stdout', '--dpi', str(DPI), '--psm', '6', 'tsv']).decode('utf-8')
                (out/f'raw/page-{page}.tsv').write_text(raw)
                width, height = png_size(image)
                parsed = parse_ocr(raw, page, width*72/DPI, height*72/DPI)
            if [p['number'] for p in parsed['pages']] != [page]:
                raise ValueError('requested physical page not returned')
            observations['pages'].extend(parsed['pages'])
        save(out/'observations.json', observations); seal(out)
        return out
    except Exception as error:
        save(out/'failure.json', dict(error=str(error), stage='prepare'))
        raise


def validate_metadata(meta):
    """Validate portable reader receipts without resolving or running any tool."""
    required = {'schema', 'source_sha256', 'route', 'pages', 'dpi', 'tools'}
    if not isinstance(meta, dict) or set(meta) != required or meta['schema'] != VERSION or meta['route'] not in ('native', 'ocr'):
        raise ValueError('invalid reader metadata fields/schema/route')
    pages = meta['pages']
    if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES or any(type(page) is not int or not 1 <= page <= 10000 for page in pages) or len(set(pages)) != len(pages):
        raise ValueError('reader metadata requires 1..12 distinct positive physical pages')
    if type(meta['dpi']) is not int or meta['dpi'] != DPI:
        raise ValueError('reader metadata v1 requires fixed 144 DPI')
    def valid_sha(value):
        return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None
    if not valid_sha(meta['source_sha256']):
        raise ValueError('invalid reader source SHA256')
    required_tools = {'pdftoppm', 'pdftohtml' if meta['route'] == 'native' else 'tesseract'}
    if not isinstance(meta['tools'], dict) or set(meta['tools']) != required_tools:
        raise ValueError('reader metadata requires exact route-specific tool receipts')
    for receipt in meta['tools'].values():
        if not isinstance(receipt, dict) or set(receipt) != {'path', 'sha256', 'version'}:
            raise ValueError('invalid reader tool receipt fields')
        path, version = receipt['path'], receipt['version']
        if not isinstance(path, str) or not path or any(ord(c) < 32 for c in path) or not Path(path).is_absolute() or not Path(path).name or '..' in Path(path).parts:
            raise ValueError('reader tool receipt requires a wellformed absolute path')
        if not valid_sha(receipt['sha256']) or not isinstance(version, str) or not version.strip() or len(version) > 4000:
            raise ValueError('reader tool receipt requires SHA256 and nonempty version')
    return meta


def replay_reading(directory):
    meta = validate_metadata(load(directory/'reading.json'))
    if sha(directory/'source.pdf') != meta['source_sha256']:
        raise ValueError('source hash mismatch')
    observations = dict(route='native' if meta['route'] == 'native' else 'ocr_estimate', pages=[])
    for page in meta['pages']:
        if meta['route'] == 'native':
            parsed = parse_native((directory/f'raw/page-{page}.xml').read_text())
        else:
            w, h = png_size(directory/f'raw/page-{page}.png')
            parsed = parse_ocr((directory/f'raw/page-{page}.tsv').read_text(), page, w*72/meta['dpi'], h*72/meta['dpi'], meta['dpi'])
        if [p['number'] for p in parsed['pages']] != [page]:
            raise ValueError('physical page mismatch in retained reader output')
        observations['pages'].extend(parsed['pages'])
    if observations != load(directory/'observations.json'):
        raise ValueError('observations disagree with raw reader replay')
    return observations, meta


def derive_cells(observations, recipe):
    """Resolve exact, complete selections; bindings preserve physical identity."""
    pages = {p['number']: p for p in observations['pages']}
    regions, used_ids, cell_boxes, used_fragments = {}, set(), [], set()
    region_inputs, cells = recipe.get('regions', []), recipe.get('cells', [])
    if not 1 <= len(cells) <= MAX_CELLS or len(region_inputs) > MAX_CELLS:
        raise ValueError('bounded recipe requires 1..1000 cells and <=1000 context regions')

    def selection(item):
        ident = item['id']
        if not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', ident) or ident in used_ids:
            raise ValueError('invalid or duplicate selection ID')
        used_ids.add(ident)
        page = pages.get(item['page'])
        if page is None:
            raise ValueError('unobserved physical page')
        b = box(item['box'])
        if not contains([0, 0, page['width'], page['height']], b):
            raise ValueError('region outside physical page')
        ids = item['fragments']
        if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids):
            raise ValueError('fragment selection must be nonempty and unique')
        intersected = [f for f in page['fragments'] if intersects(b, f['box'])]
        if set(ids) != {f['id'] for f in intersected} or any(not contains(b, f['box']) for f in intersected):
            raise ValueError('ambiguous, incomplete, or outside fragment selection')
        # Retain reader order. Do not flatten adjacent glyphs into new numbers.
        by_id = {f['id']: f for f in intersected}
        chosen = [by_id[fid] for fid in ids]
        if ids != [f['id'] for f in intersected]:
            raise ValueError('fragment IDs must retain source reader order')
        return dict(id=ident, page=item['page'], box=b, fragments=chosen, raw_text=' '.join(f['text'] for f in chosen))

    for item in region_inputs:
        region = selection(item); regions[region['id']] = region
    rows = []
    for item in cells:
        cell = selection(item)
        if any(page == cell['page'] and intersects(b, cell['box']) for page, b in cell_boxes):
            raise ValueError('overlapping cell regions')
        cell_boxes.append((cell['page'], cell['box']))
        ids = {f['id'] for f in cell['fragments']}
        if ids & used_fragments:
            raise ValueError('one physical fragment cannot identify two cells')
        used_fragments |= ids
        bindings = item.get('bindings', {})
        if not isinstance(bindings, dict):
            raise ValueError('bindings must explicitly name context region IDs')
        resolved = {}
        for key, values in bindings.items():
            if not isinstance(values, list) or not values or len(values) != len(set(values)) or any(v not in regions for v in values):
                raise ValueError('binding requires actual context regions')
            resolved[key] = [regions[v] for v in values]
        excluded = set()
        for exclusion in item.get('exclusions', []):
            fid, context = exclusion['fragment'], exclusion['context']
            if fid not in ids or fid in excluded or context not in regions or not isinstance(exclusion.get('reason'), str) or not exclusion['reason'].strip():
                raise ValueError('annotation exclusion requires exact fragment, actual context, and explanation')
            if set(f['id'] for f in regions[context]['fragments']) & ids:
                raise ValueError('annotation explanation must cite a separate context region')
            quote = exclusion.get('context_quote')
            if not isinstance(quote, str) or not quote.strip() or quote not in regions[context]['raw_text']:
                raise ValueError('annotation context quote must retain the actual source explanation')
            excluded.add(fid)
        tokens = [f['text'] for f in cell['fragments']]
        numeric = ' '.join(f['text'] for f in cell['fragments'] if f['id'] not in excluded).strip()
        number = r'[+−-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+−-]?\d+)?'
        match = re.fullmatch(rf'({number})\s*±\s*({number})', numeric)
        supplied = dict(statistic_identity=None, unit=None, count_scope=None)
        supplied.update(item.get('supplied', {}))
        for key, value in supplied.items():
            binding = 'statistic' if key == 'statistic_identity' else key
            if key not in ('statistic_identity', 'unit', 'count_scope') or (value is not None and (not isinstance(value, str) or not value.strip() or binding not in resolved)):
                raise ValueError('supplied statistic/unit/count scope requires an explicit source-region binding')
        rows.append(dict(id=cell['id'], page=cell['page'], box=cell['box'], fragments=cell['fragments'], source_tokens=tokens, raw_text=cell['raw_text'], numeric_text=numeric, parsed=dict(centre=match[1], error=match[2]) if match else None, supplied=supplied, bindings=resolved, exclusions=item.get('exclusions', []), provenance=observations['route'], status='unreviewed_candidate'))
    return rows


def extract(reading, recipe, out):
    """Package controller-selected cells and source crops, without adoption."""
    reading = Path(reading).resolve(); check_seal(reading)
    observations, meta = replay_reading(reading)
    if isinstance(recipe, (str, Path)):
        recipe_path = Path(recipe).resolve(); recipe = load(recipe_path)
        inputs = [reading, recipe_path]
    else:
        inputs = [reading]
    rows = derive_cells(observations, recipe)
    out = new_dir(out, inputs)
    try:
        shutil.copytree(reading, out/'reading');save(out/'recipe.json', recipe)
        (out/'crops').mkdir()
        renderer = trusted_tool('pdftoppm', meta['tools']['pdftoppm'])
        for item in recipe.get('regions', []) + recipe['cells']:
            render(out/'reading/source.pdf', item['page'], out/f'crops/{item["id"]}.png', renderer['path'], dpi=DPI, crop=item['box'])
        save(out/'rows.json', rows);seal(out)
        return out
    except Exception as error:
        save(out/'failure.json', dict(error=str(error), stage='extract'))
        raise


def validate(package, rerun_reader=False, expected_source_sha256=None):
    """Replay retained raw observations; optional actual reader rerun is separate."""
    package = Path(package).resolve();check_seal(package)
    extracted = (package/'recipe.json').is_file()
    reading = package/'reading' if extracted else package
    check_seal(reading); observations, meta = replay_reading(reading)
    if expected_source_sha256 is not None and expected_source_sha256 != meta['source_sha256']:
        raise ValueError('source differs from expected source hash')
    if extracted:
        rows = derive_cells(observations, load(package/'recipe.json'))
        if rows != load(package/'rows.json'):
            raise ValueError('candidate rows disagree with retained reader replay')
    if rerun_reader:
        for name, identity in meta['tools'].items():
            if name not in ('pdftoppm', 'pdftohtml', 'tesseract'):
                raise ValueError('unsupported reader tool name')
            trusted_tool(name, identity)
        with tempfile.TemporaryDirectory(prefix='pdf-table-rerun-') as temp:
            current = prepare(reading/'source.pdf', Path(temp)/'reading', meta['pages'], meta['route'])
            if load(current/'observations.json') != observations:
                raise ValueError('full tool rerun disagrees with retained observations')
    return dict(validated=True, replay='retained_reader_observations', full_tool_rerun=bool(rerun_reader), source_sha256=meta['source_sha256'], scientific_accuracy_validated=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare', aliases=['inspect'])
    prep.add_argument('source');prep.add_argument('--out', required=True);prep.add_argument('--pages', nargs='+', required=True, type=int);prep.add_argument('--route', choices=['native', 'ocr'], default='native')
    ext = commands.add_parser('extract');ext.add_argument('reading');ext.add_argument('recipe');ext.add_argument('--out', required=True)
    val = commands.add_parser('validate');val.add_argument('package');val.add_argument('--rerun-reader', action='store_true');val.add_argument('--expected-source-sha256')
    args = parser.parse_args()
    try:
        if args.command in ('prepare', 'inspect'):
            result = str(prepare(args.source, args.out, args.pages, args.route))
        elif args.command == 'extract':
            result = str(extract(args.reading, args.recipe, args.out))
        else:
            result = validate(args.package, args.rerun_reader, args.expected_source_sha256)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError, ET.ParseError) as error:
        parser.exit(2, f'PDF table error: {error}\n')


if __name__ == '__main__':
    main()
