"""Prepare, export and replay separately labelled figure geometry."""
import argparse
import copy
import csv
from io import StringIO
from pathlib import Path
import shutil
import subprocess
import sys

from . import review_support as io
from .figure_geometry import evaluate
import digitize as legacy

SCHEMA = 'figure-geometry@1'
PACKAGE = 'figure-geometry-package@1'
IMAGE_LIMIT = 32 * 1024 * 1024
SOURCE_LIMIT = 64 * 1024 * 1024
PIXEL_LIMIT = 16_000_000
ARTIFACTS = {'geometry.json', 'page.png', 'panel.png', 'overlay.png',
             'results.json', 'data.csv', 'review.md'}
ASSETS = ('source', 'page_image', 'panel_image')


def _file(path, limit):
    p = io.inventory._input(Path(path))
    io.require(p.is_file() and 0 < p.stat().st_size <= limit, 'File missing or outside size limit: '+str(p))
    return p


def _pdf(path):
    with path.open('rb') as stream:
        return stream.read(5) == b'%PDF-'


def _rgb(path, png=False):
    Image, _, _ = legacy.pillow()
    _file(path, IMAGE_LIMIT)
    try:
        with Image.open(path) as image:
            io.require(image.width <= 10000 and image.height <= 10000 and
                       image.width * image.height <= PIXEL_LIMIT, 'Image exceeds pixel budget')
            io.require(not png or image.format == 'PNG', 'Page and panel must be PNG')
            rgba = image.convert('RGBA')
            return Image.alpha_composite(Image.new('RGBA', rgba.size, 'white'), rgba).convert('RGB')
    except Image.DecompressionBombError as exc:
        raise ValueError('Image exceeds pixel budget') from exc


def _image_meta(path, image):
    return dict(path=path.name, sha256=io.ex.digest(path), width=image.width, height=image.height)


def prepare(source, out, page=None, dpi=300, crop=None):
    """Render one original page and publish an editable, uncalibrated recipe."""
    source = _file(source, SOURCE_LIMIT)
    is_pdf = _pdf(source)
    io.require(type(dpi) is int and 1 <= dpi <= 600, 'Render dpi must be an integer in 1..600')
    io.require((type(page) is int and page > 0) if is_pdf else page is None,
               'Use a positive physical page only for PDF sources')
    digest = io.ex.digest(source)
    with io.publish(out) as stage:
        page_path = stage / 'page.png'
        if is_pdf:
            executable = shutil.which('pdftoppm')
            io.require(executable is not None, 'pdftoppm unavailable; provide a rendered image')
            render = subprocess.run([executable, '-f', str(page), '-l', str(page), '-singlefile',
                                     '-r', str(dpi), '-png', str(source), str(stage/'page')],
                                    capture_output=True, text=True, timeout=60)
            io.require(render.returncode == 0 and page_path.is_file(),
                       'PDF render failed: '+render.stderr.strip())
            image = _rgb(page_path, png=True)
        else:
            image = _rgb(source)
            image.save(page_path)
        box = legacy.crop_box(crop, image.size)
        panel = image.crop(tuple(box))
        panel_path = stage / 'panel.png'
        panel.save(panel_path)
        for image_path in (page_path, panel_path):
            _file(image_path, IMAGE_LIMIT)
        io.require(io.ex.digest(source) == digest, 'Source changed during preparation')
        config = dict(schema_version=SCHEMA,
                      source=dict(path=str(source), sha256=digest, kind='pdf' if is_pdf else 'image',
                                  page=page, render_dpi=dpi if is_pdf else None),
                      page_image=_image_meta(page_path, image),
                      panel_image=dict(_image_meta(panel_path, panel), crop=box),
                      target=dict(figure_id='', panel_id='', outcome='', unit=None),
                      value_axis=dict(scale='linear', orientation='vertical', anchors=[], check_ticks=[],
                                      check_tolerance_pixels=2),
                      centre_statistic=dict(type='unknown', note='Identity not established.', evidence=[]),
                      error=dict(type='unknown', evidence=[], confidence_level=None, confidence_level_unit='percent'),
                      pixel_uncertainty=2, points=[])
        io.write_json(stage/'geometry.json', config)
    return Path(out).absolute()/'geometry.json'


def _asset_paths(config, base):
    io.require(isinstance(config, dict) and config.get('schema_version') == SCHEMA,
               'Expected figure-geometry@1 recipe')
    paths = {}
    for key in ASSETS:
        meta = legacy.obj(config.get(key), key)
        path = _file(base / io.text(meta.get('path'), key+'.path'), SOURCE_LIMIT if key == 'source' else IMAGE_LIMIT)
        io.require(io.ex.digest(path) == meta.get('sha256'), key+' SHA-256 mismatch')
        paths[key] = path
    return paths


def _read_package_config(config, base):
    paths = _asset_paths(config, base)
    src = config['source']
    is_pdf = _pdf(paths['source'])
    io.require(src.get('kind') == ('pdf' if is_pdf else 'image'), 'Source kind disagrees with actual bytes')
    page, dpi = src.get('page'), src.get('render_dpi')
    io.require((type(page) is int and page > 0 and type(dpi) is int and 1 <= dpi <= 600)
               if is_pdf else (page is None and dpi is None), 'Invalid original page/render_dpi metadata')
    p, q = (_rgb(paths[key], png=True) for key in ('page_image', 'panel_image'))
    for key, img in (('page_image', p), ('panel_image', q)):
        io.require(all(type(config[key].get(k)) is int and config[key][k] == v
                       for k, v in zip(('width', 'height'), img.size)), key+' dimensions mismatch')
    io.require(isinstance(config['panel_image'].get('crop'), list), 'Panel needs an explicit crop')
    box = legacy.crop_box(config['panel_image']['crop'], p.size)
    expected = p.crop(tuple(box))
    io.require(expected.size == q.size and expected.tobytes() == q.tobytes(),
               'Panel is not the registered crop of the page')
    if not is_pdf:
        original = _rgb(paths['source'])
        io.require(original.size == p.size and original.tobytes() == p.tobytes(),
                   'Page does not match the original image')
    return evaluate(config, q.size), q


def _csv(report):
    rows = report['results']
    stream = StringIO(newline='')
    keys = list(dict.fromkeys(key for row in rows for key in row))
    writer = csv.DictWriter(stream, fieldnames=keys)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: v if type(v) in (int, float) else io.csv_safe(v) for k, v in row.items()})
    return stream.getvalue().encode('utf-8-sig')


def _overlay(panel, config):
    Image, ImageDraw, _ = legacy.pillow()
    canvas = Image.new('RGB', (max(480, panel.width), panel.height+42), 'white')
    canvas.paste(panel, (0, 0))
    draw = ImageDraw.Draw(canvas)
    def mark(pixel, color, label):
        x, y = pixel
        draw.line((x-5, y, x+5, y), fill=color, width=2)
        draw.line((x, y-5, x, y+5), fill=color, width=2)
        draw.text((max(0,x-10), max(0,y-18)), label, fill=color)
    for name, prefix in (('anchors', 'A'), ('check_ticks', 'T')):
        for i, tick in enumerate(config['value_axis'][name], 1):
            mark(tick['pixel'], '#930099', prefix+str(i))
    for i, point in enumerate(config['points'], 1):
        for key, color, letter in (('centre','#bf0000','C'), ('lower','#1740b5','L'), ('upper','#067132','U')):
            if point[key]['pixel'] is not None:
                mark(point[key]['pixel'], color, str(i)+letter)
    draw.text((6,panel.height+4), 'C: centre   L/U: numerical endpoints   A/T: calibration/check', fill='black')
    draw.text((6,panel.height+20), 'Reader selections; identity and visibility require source review.', fill='black')
    return canvas


def _check_overlay(path, panel_size):
    Image, _, _ = legacy.pillow()
    _file(path, IMAGE_LIMIT)
    try:
        with Image.open(path) as image:
            io.require(image.format == 'PNG' and image.size == (max(480, panel_size[0]), panel_size[1]+42),
                       'Invalid overlay PNG format or dimensions')
            image.verify()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid overlay PNG') from exc


def _review(report):
    lines = ['# Figure geometry review', '',
             'Values are digitized estimates. Human review and analysis readiness remain false.',
             'Pixel allowance is a picking convention, not a confidence interval.',
             'An unknown centre is retained without a mean. No missing side is reconstructed.',
             'C/L/U marks in overlay follow the row order below; A/T mark anchor/check ticks.', '']
    for i, row in enumerate(report['results'], 1):
        lines.append(f"{i}. {row['group_id']}: centre {row['centre_status']}, "
                     f"lower {row['lower_status']}, upper {row['upper_status']}.")
    lines.extend(['', 'Check the original page, panel, units, and caption scope. Crop and hash checks '
                  'do not certify PDF render correspondence or point/label semantics.'])
    return '\n'.join(lines)+'\n'


def convert(path, out):
    """Copy selected original assets, verify geometry, and publish a new package."""
    path = _file(path, IMAGE_LIMIT)
    out = Path(out).absolute()
    io.require(not out.resolve().is_relative_to(path.parent), 'Output cannot be inside recipe directory')
    config = io.load(path)
    paths = _asset_paths(config, path.parent)
    source_name = 'source.pdf' if _pdf(paths['source']) else 'source.image'
    names = dict(source=source_name, page_image='page.png', panel_image='panel.png')
    snapshot = copy.deepcopy(config)
    with io.publish(out) as stage:
        for key, name in names.items():
            shutil.copyfile(paths[key], stage/name)
            snapshot[key]['path'] = name
        report, panel = _read_package_config(snapshot, stage)
        io.write_json(stage/'geometry.json', snapshot)
        report['configuration_sha256'] = io.ex.digest(stage/'geometry.json')
        io.write_json(stage/'results.json', report)
        (stage/'data.csv').write_bytes(_csv(report))
        _overlay(panel, snapshot).save(stage/'overlay.png')
        _check_overlay(stage/'overlay.png', panel.size)
        (stage/'review.md').write_text(_review(report), encoding='utf-8')
        io.write_json(stage/'manifest.json', dict(schema_version=PACKAGE,
                      files=[io.pin(stage,n) for n in sorted(ARTIFACTS|{source_name})]))
    return out/'manifest.json'


def validate(path):
    """Verify package closure and replay numerical/text projections without Office or Poppler."""
    path = _file(path, IMAGE_LIMIT)
    base = path.parent
    data = io.load(path)
    io.require(path.name == 'manifest.json' and isinstance(data, dict) and
               data.get('schema_version') == PACKAGE and isinstance(data.get('files'), list),
               'Invalid figure geometry manifest')
    pins = data['files']
    io.require(all(isinstance(p,dict) and isinstance(p.get('path'),str) for p in pins), 'Invalid figure file pin')
    names = {p['path'] for p in pins}
    sources = names & {'source.image','source.pdf'}
    io.require(len(sources) == 1 and len(names) == len(pins) and names == ARTIFACTS|sources and
               {p.name for p in base.iterdir()} == names|{'manifest.json'}, 'Invalid figure package closure')
    for pin in pins:
        io.check_pin(base, pin)
    config = io.load(base/'geometry.json')
    io.require(isinstance(config,dict) and all(isinstance(config.get(k),dict) and config[k].get('path') == v
               for k,v in (('source',next(iter(sources))),('page_image','page.png'),('panel_image','panel.png'))),
               'Figure asset paths must remain inside the retained package')
    report, panel = _read_package_config(config, base)
    _check_overlay(base/'overlay.png', panel.size)
    report['configuration_sha256'] = io.ex.digest(base/'geometry.json')
    io.require(io.canonical(io.load(base/'results.json')) == io.canonical(report) and
               (base/'data.csv').read_bytes() == _csv(report) and
               (base/'review.md').read_text(encoding='utf-8') == _review(report),
               'Figure result does not match geometry replay')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prep = sub.add_parser('prepare', help='Render original page/crop and write a geometry recipe')
    prep.add_argument('source', type=Path)
    prep.add_argument('--out', required=True, type=Path)
    prep.add_argument('--page', type=int)
    prep.add_argument('--dpi', type=int, default=300)
    prep.add_argument('--crop', nargs=4, type=int)
    conv = sub.add_parser('convert', help='Export a new source-pinned estimate package')
    conv.add_argument('input', type=Path)
    conv.add_argument('--out', required=True, type=Path)
    val = sub.add_parser('validate', help='Replay retained geometry and verify result files')
    val.add_argument('manifest', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'prepare':
            print(prepare(args.source,args.out,args.page,args.dpi,args.crop))
        elif args.command == 'convert':
            print(convert(args.input,args.out))
        else:
            report = validate(args.manifest)
            print(f"Validated {len(report['results'])} geometry rows; scientific acceptance remains pending.")
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as exc:
        print('ERROR: '+str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
