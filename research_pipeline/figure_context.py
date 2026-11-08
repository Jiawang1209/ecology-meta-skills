"""Seal source-first figure declarations and compare them without scientific promotion.

Readers supply semantics; no model is called. Actor and source-only declarations
are self-attested. Exact quotations prove byte/position consistency, not relevance,
caption applicability, reading independence or scientific correctness. Hashes detect
changes relative to retained receipts; they do not authenticate actors or publishers.
"""
import argparse
from collections import Counter
import copy
import csv
import io as text_io
import json
from pathlib import Path
import shutil
import warnings

from . import figure_sources as sources
from . import review_support as io

READING = 'figure-context-reading@1'
SEAL = 'figure-context-seal@1'
COMPARISON = 'figure-context-comparison@1'
FIELDS = ('group_order', 'outcome', 'unit', 'centre_statistic', 'error_type')
COLUMNS = ('source_id','figure','panel','field','status','visual','text')
LIMITATIONS = [
    'All semantic claims are unreviewed; human_reviewed=false and analysis_ready=false.',
    'Actors and source-only independence are self-attested and cannot be authenticated by this tool.',
    'Exact quote matches establish location, not applicability or semantic truth.',
    'Page/asset references and crop rectangles are reader declarations, not inferred panel identities.',
    'One-sided discovery is limited to each declared read scope and does not prove absence.',
    'Agreement is not independent ground truth; no numerical data or existing readings are changed.',
    'Hashes establish internal consistency, not authorship; retain seal IDs separately to detect complete replacement.',
]


def _path(value):
    path = Path(value).absolute()
    if path.is_dir():
        path /= 'manifest.json'
    return io.inventory._input(path)


def _tree(base):
    files, dirs = set(), set()
    for p in Path(base).rglob('*'):
        io.require(not p.is_symlink(), 'Symlink in context package')
        name = p.relative_to(base).as_posix()
        if p.is_dir():
            dirs.add(name)
        else:
            io.require(p.is_file(), 'Nonregular context member')
            if name != 'manifest.json':
                files.add(name)
    io.require(len(files) <= 8192, 'Context package file budget exceeded')
    expected_dirs = {p.as_posix() for n in files for p in Path(n).parents if p != Path('.')}
    io.require(dirs == expected_dirs, 'Unexpected or empty directory')
    return sorted(files)


def _guard(out, inputs):
    dest = Path(out).absolute().resolve()
    for p in inputs:
        p = Path(p).resolve()
        io.require(not p.is_relative_to(dest), 'Output contains an input')
        if p.name == 'manifest.json':
            io.require(not dest.is_relative_to(p.parent), 'Nested input/output package')


def _exact(data, keys, label):
    io.require(isinstance(data, dict) and set(data) == set(keys), 'Invalid '+label+' keys')


def _list(value, label):
    io.require(isinstance(value, list), label+' must be a list')
    return value


def _crop(crop):
    io.require(isinstance(crop,list) and len(crop)==4 and all(type(v) in (int,float) and
               0 <= v <= 1 for v in crop) and crop[0] < crop[2] and crop[1] < crop[3],
               'Crop must be finite normalized [x0,y0,x1,y1]')


def _ids(value, allowed, label, ints=False):
    _list(value,label)
    io.require(all((type(v) is int if ints else isinstance(v,str)) and v in allowed for v in value), 'Unknown '+label)
    io.require(len(value)==len(set(value)), 'Duplicate '+label)


def _sources(base):
    folder = base/'sources'
    io.require(folder.is_dir(), 'Missing complete source packages')
    packages = []
    children = sorted(folder.iterdir())
    io.require(0 < len(children) <= 16, 'Expected 1..16 source packages')
    for i, child in enumerate(children):
        io.require(child.name == f'{i:04d}' and child.is_dir(), 'Invalid source package sequence')
        manifest = sources.validate(child/'manifest.json')
        source = manifest['source']
        packages.append(dict(source_id=source['id'],path=f'sources/{i:04d}/manifest.json',
                             source_path=f'sources/{i:04d}/'+source['path'],
                             manifest_sha256=io.ex.digest(child/'manifest.json'),manifest=manifest))
    ids = [p['source_id'] for p in packages]
    io.require(len(ids)==len(set(ids)), 'Duplicate source identity')
    return packages



def _decode_visual_asset(base, package, asset):
    """Verify and load one bounded static image; candidate headers are insufficient."""
    try:
        from PIL import Image, ImageFile
    except ImportError as error:
        raise ValueError('Pillow is required only for image-region semantic evidence') from error
    relative=package['path'].rsplit('/',1)[0]+'/'+asset['path']
    path=io.inventory._file(base,relative)
    io.require(path.stat().st_size <= sources.MAX_FILE_BYTES, 'Visual evidence image exceeds decode byte budget')
    expected_format={'png':'PNG','jpeg':'JPEG'}[asset['encoding']]
    expected_size=(asset['width'],asset['height'])
    try:
        io.require(ImageFile.LOAD_TRUNCATED_IMAGES is False, 'Pillow truncated-image decoding must be disabled')
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(path) as image:
                io.require(image.format==expected_format and image.size==expected_size,
                           'Decoded image format or dimensions differ from pinned source metadata')
                io.require(image.width>0 and image.height>0 and image.width*image.height <= sources.MAX_PIXELS,
                           'Visual evidence image exceeds decode pixel budget')
                io.require(getattr(image,'n_frames',1)==1, 'Visual evidence needs a static image')
                image.verify()
            # JPEG verification does not decode pixels; a separate full load is required.
            with Image.open(path) as image:
                io.require(image.format==expected_format and image.size==expected_size,
                           'Image changed between verification and decoding')
                image.load()
    except (OSError,ValueError,SyntaxError,ImportError,Image.DecompressionBombError,Image.DecompressionBombWarning) as error:
        raise ValueError('Visual evidence image is not fully decodable within bounds: '+str(error)) from error

def _reading(data, packages, base):
    _exact(data, ('schema_version','role','actor','source_only','human_reviewed','analysis_ready','scope','panels'), 'reading')
    io.require(data['schema_version']==READING and data['role'] in ('visual','text'), 'Invalid reading schema or role')
    io.text(data['actor'],'actor')
    io.require(data['source_only'] is True, 'source_only must be true')
    io.require(data['human_reviewed'] is False and data['analysis_ready'] is False, 'Semantic declarations cannot promote approval')
    manifests = {p['source_id']:p['manifest'] for p in packages}
    package_map={p['source_id']:p for p in packages}
    decoded=set()
    scopes = {}
    for scope in _list(data['scope'],'scope'):
        _exact(scope,('source_id','pages','blocks','assets'),'scope')
        sid=io.text(scope['source_id'],'scope.source_id')
        io.require(sid in manifests and sid not in scopes, 'Unknown or duplicate source scope')
        m=manifests[sid]
        _ids(scope['pages'],{p['page'] for p in m['pages']},'scope pages',True)
        _ids(scope['blocks'],{b['id'] for b in m['blocks']},'scope blocks')
        _ids(scope['assets'],{a['id'] for a in m['assets']},'scope assets')
        io.require(any(scope[k] for k in ('pages','blocks','assets')), 'Read scope must not be empty')
        scopes[sid]=scope
    io.require(set(scopes)==set(manifests), 'Every retained source requires its own read scope')
    panels=_list(data['panels'],'panels')
    io.require(len(panels) <= 2000, 'Panel budget exceeded')
    keys=set()
    for panel in panels:
        _exact(panel,('source_id','figure','panel','visual_refs','fields'),'panel')
        sid=io.text(panel['source_id'],'panel.source_id');io.require(sid in scopes, 'Panel source outside read scope')
        io.text(panel['figure'],'figure');io.text(panel['panel'],'panel')
        key=(sid,panel['figure'],panel['panel'])
        io.require(key not in keys, 'Duplicate source+figure+panel identity');keys.add(key)
        visual_refs=_list(panel['visual_refs'],'visual_refs')
        io.require(data['role']!='visual' or visual_refs, 'Visual panel requires a bound page or asset reference')
        for ref in visual_refs:
            _exact(ref,('source_id','page','asset_id','crop'),'visual reference')
            rs=io.text(ref['source_id'],'visual_ref.source_id');io.require(rs in scopes and rs==sid, 'Visual reference must bind the panel source')
            m=manifests[rs];scope=scopes[rs]
            io.require(ref['page'] is not None or ref['asset_id'] is not None, 'Visual reference needs page or asset')
            if ref['page'] is not None:
                io.require(type(ref['page']) is int and ref['page'] in scope['pages'], 'Visual page outside read scope')
            if ref['asset_id'] is not None:
                io.text(ref['asset_id'],'visual_ref.asset_id')
                assets={a['id']:a for a in m['assets']}
                io.require(ref['asset_id'] in assets and (ref['asset_id'] in scope['assets'] or
                           assets[ref['asset_id']].get('page') in scope['pages']), 'Visual asset outside read scope')
                if ref['page'] is not None:
                    io.require(assets[ref['asset_id']].get('page') == ref['page'], 'Asset/page mismatch')
            crop=ref['crop']
            if crop is not None:
                _crop(crop)
        _exact(panel['fields'],FIELDS,'semantic fields')
        for name, field in panel['fields'].items():
            _exact(field,('status','value','evidence'),'semantic field')
            io.require(field['status'] in ('reported','unknown'), 'Invalid semantic status')
            if field['status']=='unknown':
                io.require(field['value'] is None, 'Unknown value must remain null')
            elif name=='group_order':
                groups=_list(field['value'],'group_order')
                io.require(groups and all(isinstance(v,str) and v.strip() for v in groups) and
                           len(groups)==len(set(groups)), 'Expected unique ordered group labels')
            else:
                io.text(field['value'],name)
            evidence=_list(field['evidence'],'evidence')
            io.require(field['status']!='reported' or evidence, 'Reported semantics require exact text or scoped image evidence')
            for e in evidence:
                io.require(isinstance(e,dict), 'Evidence must be an object')
                image='asset_id' in e
                _exact(e,('source_id','asset_id','crop','note') if image else
                       ('source_id','block_id','start','end','quote'),'evidence')
                es=io.text(e['source_id'],'evidence.source_id');io.require(es in scopes,'Unknown evidence source')
                if image:
                    asset_id=io.text(e['asset_id'],'evidence.asset_id')
                    assets={a['id']:a for a in manifests[es]['assets']}
                    io.require(asset_id in assets, 'Unknown visual evidence asset')
                    asset=assets[asset_id]
                    io.require(asset_id in scopes[es]['assets'] or
                               (asset['kind']=='page_render' and asset.get('page') in scopes[es]['pages']),
                               'Visual evidence asset was not declared read')
                    io.require(asset['encoding'] in ('png','jpeg') and
                               type(asset['width']) is int and type(asset['height']) is int and
                               asset['width']>0 and asset['height']>0,
                               'Visual evidence requires supported PNG/JPEG image with known pixel dimensions; opaque media need a separate render')
                    _crop(e['crop'])
                    io.text(e['note'],'visual observation note')
                    cache_key=(es,asset_id)
                    if cache_key not in decoded:
                        _decode_visual_asset(base,package_map[es],asset)
                        decoded.add(cache_key)
                    continue
                blocks={b['id']:b for b in manifests[es]['blocks']}
                io.text(e['block_id'],'evidence.block_id')
                io.require(e['block_id'] in blocks, 'Unknown block ID')
                block=blocks[e['block_id']]
                io.require(e['block_id'] in scopes[es]['blocks'] or block.get('page') in scopes[es]['pages'],
                           'Evidence outside declared read scope')
                io.text(e['quote'],'quote')
                io.require(type(e['start']) is int and type(e['end']) is int and
                           0 <= e['start'] < e['end'] <= len(block['text']) and
                           block['text'][e['start']:e['end']] == e['quote'], 'Quote/Unicode offsets do not match source block')
    return copy.deepcopy(data)


def _seal_payload(base, check=True):
    packages=_sources(base)
    reading=_reading(io.load(base/'reading.original.json'),packages,base)
    if check:
        io.require(io.canonical(io.load(base/'reading.json'))==io.canonical(reading), 'Reading projection does not replay original')
    payload=dict(role=reading['role'],actor=reading['actor'],source_only=True,
                 sources=[{k:v for k,v in p.items() if k!='manifest'} for p in packages],
                 scope=reading['scope'],panel_count=len(reading['panels']))
    return reading,payload


def _receipt(base, kind, payload):
    expected={'reading.original.json','reading.json'} if kind==SEAL else {'records.json','comparison.csv','report.md'}
    if kind==COMPARISON and 'matching' in payload:
        expected.add('matching.json')
    children=[p['path'].rsplit('/',1)[0] for p in payload['sources']] if kind==SEAL else ['visual','text']
    for child in children:
        expected.add(child+'/manifest.json')
        expected.update(child+'/'+n for n in _tree(base/child))
    io.require(set(_tree(base))==expected,'Files outside exact context schema closure')
    receipt=dict(schema_version=kind,**payload,human_reviewed=False,analysis_ready=False,
                 limitations=LIMITATIONS,files=[io.pin(base,n) for n in _tree(base)])
    receipt['seal_id' if kind==SEAL else 'comparison_id']=io.fingerprint(receipt)
    return receipt


def seal(reading_path, source_packages, out):
    """Freeze one complete self-attested reading against 1..16 complete sources."""
    reading_path=_path(reading_path)
    io.require(not isinstance(source_packages,(str,Path)), 'source_packages must be a sequence')
    paths=[_path(p) for p in source_packages]
    io.require(0<len(paths)<=16,'Expected 1..16 source packages')
    for path in paths:sources.validate(path)
    _guard(out,[reading_path]+paths)
    with io.publish(out) as stage:
        shutil.copyfile(reading_path,stage/'reading.original.json')
        for i,path in enumerate(paths):
            shutil.copytree(path.parent,stage/f'sources/{i:04d}')
        reading,payload=_seal_payload(stage,False)
        io.write_json(stage/'reading.json',reading)
        io.write_json(stage/'manifest.json',_receipt(stage,SEAL,payload))
        validate(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def _key(panel,panel_casefold=False):
    label=panel['panel']
    if panel_casefold and len(label)==1 and label in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz':
        label=label.lower()
    return panel['source_id'],panel['figure'],label


def _comparison(base):
    matching=None
    if (base/'matching.json').exists():
        matching=io.load(base/'matching.json')
        _exact(matching,('panel_casefold',),'matching configuration')
        io.require(matching['panel_casefold'] is True, 'Only explicit panel_casefold=true configuration is valid')
    v=validate(base/'visual/manifest.json');t=validate(base/'text/manifest.json')
    io.require(v['schema_version']==t['schema_version']==SEAL and v['role']=='visual' and t['role']=='text',
               'Comparison requires visual and text seals in role order')
    io.require(v['actor']!=t['actor'], 'Comparison requires distinct declared reader handles; actual isolation is not authenticated')
    identity=lambda seal:{s['source_id']:s['manifest_sha256'] for s in seal['sources']}
    io.require(identity(v)==identity(t),'Comparison sources differ; cannot compare incomparable source bindings')
    drafts={role:io.load(base/role/'reading.json') for role in ('visual','text')}
    panels={}
    for role,draft in drafts.items():
        mapped={}
        for panel in draft['panels']:
            key=_key(panel,panel_casefold=matching is not None)
            io.require(key not in mapped, 'Panel casefold collision within '+role+' reading')
            mapped[key]=panel
        panels[role]=mapped
    records=[]
    for key in sorted(set(panels['visual'])|set(panels['text'])):
        left=panels['visual'].get(key);right=panels['text'].get(key)
        common=dict(zip(('source_id','figure','panel'),key))
        coverage='shared' if left and right else ('visual_only' if left else 'text_only')
        records.append(dict(**common,field='__coverage__',status=coverage,visual=bool(left),text=bool(right)))
        if matching and left and right and left['panel']!=right['panel']:
            records.append(dict(**common,field='__identity__',status='panel_casefold_match',
                                visual={k:left[k] for k in ('figure','panel')},
                                text={k:right[k] for k in ('figure','panel')}))
        for name in FIELDS:
            a=left['fields'][name] if left else None;b=right['fields'][name] if right else None
            if not a or not b:status='incomparable'
            elif a['status']==b['status']=='unknown':status='both_unknown'
            elif a['status']=='unknown' or b['status']=='unknown':status='one_unknown'
            elif io.canonical(a['value'])==io.canonical(b['value']):status='agreed'
            else:status='conflict'
            records.append(dict(**common,field=name,status=status,visual=a,text=b))
    payload=dict(visual_seal_id=v['seal_id'],text_seal_id=t['seal_id'],
                 actors={'visual':v['actor'],'text':t['actor']},
                 read_scope={role:d['scope'] for role,d in drafts.items()},
                 summary=dict(panels=len({tuple(r[k] for k in ('source_id','figure','panel')) for r in records}),
                              coverage=dict(Counter(r['status'] for r in records if r['field']=='__coverage__')),
                              field_statuses=dict(Counter(r['status'] for r in records if r['field'] in FIELDS))))
    if matching is not None:
        payload['matching']=matching
    return records,payload


def _csv(records):
    stream=text_io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=COLUMNS)
    writer.writeheader()
    for r in records:
        writer.writerow({k:io.csv_safe(io.canonical(r[k]) if k in ('visual','text') else r[k]) for k in COLUMNS})
    return '\ufeff'+stream.getvalue()


def _md_escape(value):
    text=str(value).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
    for old,new in (('|','&#124;'),('`','&#96;'),('[','&#91;'),(']','&#93;'),('!','&#33;'),('\\','&#92;')):
        text=text.replace(old,new)
    return text.replace('\n','<br>')



def _field_display(field):
    if isinstance(field,bool):
        return 'discovered' if field else 'not discovered in declared scope'
    if field is None:
        return 'incomparable (panel not discovered)'
    if set(field)=={'figure','panel'}:
        return io.canonical(field)
    anchors=', '.join(e['source_id']+'/'+e['asset_id']+' image region '+io.canonical(e['crop'])
                      if 'asset_id' in e else e['source_id']+'/'+e['block_id']+f" [{e['start']}:{e['end']}]"
                      for e in field['evidence'])
    return field['status']+': '+io.canonical(field['value'])+(' | evidence '+anchors if anchors else '')

def _report(base,records,payload):
    lines=['# Figure context comparison','',*['- '+s for s in LIMITATIONS],'',
           '## Complete retained readings','', '[Visual reading](visual/reading.original.json) · [Text reading](text/reading.original.json)',
           '', '## Source packages and declared read scopes','']
    for role in ('visual','text'):
        receipt=io.load(base/role/'manifest.json')
        lines.append(f"- {role} actor: {_md_escape(receipt['actor'])}; scope: `{_md_escape(io.canonical(payload['read_scope'][role]))}`")
        for source in receipt['sources']:
            lines.append(f"  - [{source['source_id']} retained source]({role}/{source['source_path']}) · [complete package]({role}/{source['path']})")
    if 'matching' in payload:
        lines+=['','[Explicit matching configuration](matching.json): only single ASCII panel letters are compared without case; source and figure identities remain literal.']
    lines+=['','## Coverage and semantics','', '|Source / figure / panel|Field|Status|Visual declaration|Text declaration|', '|---|---|---|---|---|']
    for r in records:
        lines.append('|'+ '|'.join(_md_escape(x) for x in (r['source_id']+' / '+r['figure']+' / '+r['panel'],r['field'],r['status'],_field_display(r['visual']),_field_display(r['text'])))+'|')
    lines+=['','## Declared visual locations','']
    for role in ('visual','text'):
        receipt=io.load(base/role/'manifest.json')
        lookup={s['source_id']:s for s in receipt['sources']}
        for panel in io.load(base/role/'reading.json')['panels']:
            for ref in panel['visual_refs']:
                source=lookup[ref['source_id']];manifest=io.load(base/role/source['path'])
                source_base=source['path'].rsplit('/',1)[0]
                links=[]
                if ref['page'] is not None:
                    page=next(p for p in manifest['pages'] if p['page']==ref['page'])
                    links.append(f"[physical page {ref['page']}]({role}/{source_base}/{page['render']})")
                if ref['asset_id'] is not None:
                    asset=next(a for a in manifest['assets'] if a['id']==ref['asset_id'])
                    links.append(f"[asset {_md_escape(ref['asset_id'])}]({role}/{source_base}/{asset['path']})")
                lines.append(f"- {role}: {_md_escape(panel['figure'])} / {_md_escape(panel['panel'])}: "+' · '.join(links)+f"; declared normalized crop `{io.canonical(ref['crop'])}`")
    lines+=['','## Exact evidence locations','']
    for role in ('visual','text'):
        receipt=io.load(base/role/'manifest.json')
        lookup={s['source_id']:s for s in receipt['sources']}
        draft=io.load(base/role/'reading.json')
        seen=set()
        for panel in draft['panels']:
            for field in panel['fields'].values():
                for e in field['evidence']:
                    token=io.canonical(e)
                    if token in seen:continue
                    seen.add(token);s=lookup[e['source_id']]
                    manifest=io.load(base/role/s['path'])
                    if 'asset_id' in e:
                        asset=next(a for a in manifest['assets'] if a['id']==e['asset_id'])
                        image_path=s['path'].rsplit('/',1)[0]+'/'+asset['path']
                        lines.append(f"- {role}: unreviewed visual observation in [source image {_md_escape(e['asset_id'])}]({role}/{image_path}), source `{_md_escape(e['source_id'])}`, page `{asset.get('page')}`, pixels `{asset['width']}×{asset['height']}`, normalized crop `{io.canonical(e['crop'])}`: {_md_escape(e['note'])}. This image-region declaration is not a verified text quote or semantic truth.")
                        continue
                    block=next(b for b in manifest['blocks'] if b['id']==e['block_id'])
                    lines.append(f"- {role}: [{_md_escape(e['source_id'])}]({role}/{s['path']}), block `{_md_escape(e['block_id'])}`, Unicode [{e['start']}:{e['end']}], physical locator `{_md_escape(io.canonical(block.get('location',{})))}`, page `{block.get('page')}`: {_md_escape(e['quote'])}")
    return '\n'.join(lines)+'\n'


def compare(visual_seal,text_seal,out,panel_casefold=False):
    """Compare only after both complete seals exist; preserve both source closures."""
    io.require(type(panel_casefold) is bool, 'panel_casefold must be a boolean')
    paths=[_path(p) for p in (visual_seal,text_seal)]
    for path in paths:validate(path)
    _guard(out,paths)
    with io.publish(out) as stage:
        for role,path in zip(('visual','text'),paths):shutil.copytree(path.parent,stage/role)
        if panel_casefold:
            io.write_json(stage/'matching.json',{'panel_casefold':True})
        records,payload=_comparison(stage)
        io.write_json(stage/'records.json',records)
        (stage/'comparison.csv').write_bytes(_csv(records).encode('utf-8'))
        (stage/'report.md').write_text(_report(stage,records,payload),encoding='utf-8')
        io.write_json(stage/'manifest.json',_receipt(stage,COMPARISON,payload))
        validate(stage/'manifest.json')
    return Path(out).absolute()/'manifest.json'


def validate(path,expected_id=None):
    """Offline exact closure and deterministic replay; optional external identity pin."""
    path=_path(path);base=path.parent;receipt=io.load(path)
    io.require(path.name=='manifest.json' and isinstance(receipt,dict),'Expected manifest.json')
    kind=receipt.get('schema_version');io.require(kind in (SEAL,COMPARISON),'Unknown context schema')
    pins=receipt.get('files');_list(pins,'files')
    io.require(all(isinstance(p,dict) and isinstance(p.get('path'),str) for p in pins),'Invalid pins')
    names=[p['path'] for p in pins]
    io.require(len(names)==len(set(names)) and sorted(names)==_tree(base),'Exact file closure mismatch')
    for pin in pins:io.check_pin(base,pin)
    if kind==SEAL:
        _,payload=_seal_payload(base)
    else:
        records,payload=_comparison(base)
        io.require(io.canonical(io.load(base/'records.json'))==io.canonical(records),'Comparison records do not replay')
        io.require((base/'comparison.csv').read_bytes()==_csv(records).encode('utf-8'),'Comparison CSV does not replay')
        io.require((base/'report.md').read_text(encoding='utf-8')==_report(base,records,payload),'Report does not replay')
    expected=_receipt(base,kind,payload)
    io.require(io.canonical(receipt)==io.canonical(expected),'Context receipt/identity replay mismatch')
    key='seal_id' if kind==SEAL else 'comparison_id'
    io.require(expected_id is None or receipt[key]==expected_id,'Externally pinned context identity mismatch')
    result=copy.deepcopy(receipt)
    if kind==COMPARISON:result['records']=records
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    s=sub.add_parser('seal');s.add_argument('reading');s.add_argument('--source',action='append',required=True);s.add_argument('--out',required=True)
    c=sub.add_parser('compare');c.add_argument('visual');c.add_argument('text');c.add_argument('--out',required=True);c.add_argument('--panel-casefold',action='store_true')
    v=sub.add_parser('validate');v.add_argument('manifest');v.add_argument('--expected-id')
    args=parser.parse_args(argv)
    try:
        if args.command=='seal':result=seal(args.reading,args.source,args.out)
        elif args.command=='compare':result=compare(args.visual,args.text,args.out,panel_casefold=args.panel_casefold)
        else:result=validate(args.manifest,args.expected_id)
        print(io.canonical(result) if isinstance(result,dict) else str(result))
        return 0
    except (ValueError,OSError,KeyError,TypeError) as error:
        parser.exit(2,'figure_context: '+str(error)+'\n')


if __name__=='__main__':raise SystemExit(main())
