#!/usr/bin/env python3
"""Digitize selected means/error endpoints on an axis-aligned linear plot."""

import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from extraction import digest, finite_number, load, nonempty, source_reference, write_csv
from figure_contract import confidence_level, endpoint_assessment


def pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise ValueError('Pillow is required for digitization. Install it in your chosen environment; V1 text tools do not require it.')
    return Image, ImageDraw, ImageFont


def obj(value, label):
    if not isinstance(value, dict):
        raise ValueError(label + ' must be an object')
    return value


def rgb_image(path):
    Image, _, _ = pillow()
    with Image.open(path) as image:
        image.load()
        rgba = image.convert('RGBA')
    background = Image.new('RGBA', rgba.size, 'white')
    return Image.alpha_composite(background, rgba).convert('RGB')


def crop_box(crop, size):
    box = list(crop) if crop is not None else [0, 0, size[0], size[1]]
    if len(box) != 4 or any(type(v) is not int for v in box):
        raise ValueError('crop must contain four integer pixel boundaries')
    left, top, right, bottom = box
    if not (0 <= left < right <= size[0] and 0 <= top < bottom <= size[1]):
        raise ValueError('crop is empty or outside the page image')
    return box


def save_json(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def prepare(source, out, page=None, crop=None, dpi=200):
    Image, _, _ = pillow()
    if out.exists():
        raise ValueError('Output directory already exists: ' + str(out))
    source = source.resolve()
    source_hash = digest(source)
    is_pdf = source.suffix.lower() == '.pdf'
    if is_pdf and (type(page) is not int or page <= 0):
        raise ValueError('PDF input requires a positive physical --page')
    if not is_pdf and page is not None:
        raise ValueError('--page is only valid for PDF inputs')
    if type(dpi) is not int or dpi <= 0:
        raise ValueError('dpi must be a positive integer')
    with tempfile.TemporaryDirectory(prefix='ecology-digitize-') as temporary:
        if is_pdf:
            executable = shutil.which('pdftoppm')
            if not executable:
                raise ValueError('pdftoppm is unavailable; supply an already rendered image or install Poppler separately.')
            prefix = Path(temporary) / 'page'
            result = subprocess.run([executable, '-f', str(page), '-l', str(page), '-singlefile',
                                     '-r', str(dpi), '-png', str(source), str(prefix)],
                                    capture_output=True, text=True, timeout=60)
            if result.returncode or not prefix.with_suffix('.png').is_file():
                raise ValueError('PDF rendering failed: ' + result.stderr.strip())
            image = rgb_image(prefix.with_suffix('.png'))
        else:
            image = rgb_image(source)
        box = crop_box(crop, image.size)
        panel = image.crop(tuple(box))
        out.mkdir(parents=True, exist_ok=False)
        image.save(out / 'page.png')
        panel.save(out / 'panel.png')
    data = {'digitization_version': '1.1',
            'source': {'path': source_reference(source, out.resolve()), 'sha256': source_hash,
                       'kind': 'pdf' if is_pdf else 'image', 'page': page, 'render_dpi': dpi if is_pdf else None},
            'page_image': {'path': 'page.png', 'sha256': digest(out / 'page.png'),
                           'width': image.width, 'height': image.height},
            'panel_image': {'path': 'panel.png', 'sha256': digest(out / 'panel.png'),
                            'width': panel.width, 'height': panel.height, 'crop': box},
            'target': {'figure_id': '', 'panel_id': '', 'outcome': '', 'unit': None},
            'y_axis': {'scale': 'linear', 'orientation': 'vertical', 'anchors': [],
                       'check_ticks': [], 'check_tolerance_pixels': 2},
            'error': {'type': 'unknown', 'confidence_level': None, 'confidence_level_unit': 'percent',
                      'evidence': [], 'note': 'Error identity not yet established.'},
            'pixel_uncertainty': 1.0, 'points': [],
            'review': {'status': 'unreviewed', 'reviewer': None, 'notes': ''}}
    save_json(out / 'digitization.json', data)
    print('Prepared ' + str(out / 'digitization.json') + '; point coordinates refer to panel.png, not page.png.')


def asset(meta, base, label):
    obj(meta, label)
    if not nonempty(meta.get('path')) or not nonempty(meta.get('sha256')):
        raise ValueError(label + ' requires path and sha256')
    path = (base / meta['path']).resolve()
    if digest(path) != meta['sha256']:
        raise ValueError(label + ' SHA-256 mismatch')
    return path


def point(value, size, label, nullable=False):
    if value is None and nullable:
        return None
    if (not isinstance(value, list) or len(value) != 2
            or not all(finite_number(v) for v in value)):
        raise ValueError(label + ' must be [x, y] finite pixel coordinates')
    if not (0 <= value[0] < size[0] and 0 <= value[1] < size[1]):
        raise ValueError(label + ' is outside panel bounds')
    return value


def calibration(axis, size):
    obj(axis, 'y_axis')
    if axis.get('scale') != 'linear' or axis.get('orientation') != 'vertical':
        raise ValueError('Only axis-aligned vertical linear y axes are supported; no log, broken or rotated axes.')
    anchors = axis.get('anchors')
    if not isinstance(anchors, list) or len(anchors) != 2:
        raise ValueError('Exactly two known axis tick anchors are required')
    for anchor in anchors:
        obj(anchor, 'anchor')
        point(anchor.get('pixel'), size, 'anchor.pixel')
        if not finite_number(anchor.get('value')):
            raise ValueError('Anchor value must be finite')
    a, b = anchors
    dy = b['pixel'][1] - a['pixel'][1]
    if dy == 0 or a['value'] == b['value']:
        raise ValueError('Calibration anchors must differ in y pixels and values')
    if abs(b['pixel'][0] - a['pixel'][0]) > 3:
        raise ValueError('Anchor tick x coordinates must share a vertical axis (within 3 pixels)')
    slope = (b['value'] - a['value']) / dy
    intercept = a['value'] - slope * a['pixel'][1]
    if not finite_number(slope) or not finite_number(intercept) or slope == 0:
        raise ValueError('Calibration has non-finite or zero scale')
    tolerance = axis.get('check_tolerance_pixels', 2)
    checks = axis.get('check_ticks', [])
    if not finite_number(tolerance) or tolerance < 0 or not isinstance(checks, list):
        raise ValueError('Invalid check_ticks or check_tolerance_pixels')
    for check in checks:
        obj(check, 'check_tick')
        xy = point(check.get('pixel'), size, 'check_tick.pixel')
        if abs(xy[0] - a['pixel'][0]) > 3:
            raise ValueError('Independent check ticks must share the calibrated vertical axis (within 3 pixels)')
        if not finite_number(check.get('value')):
            raise ValueError('Check tick value must be finite')
        error = abs((slope * xy[1] + intercept - check['value']) / slope)
        if not finite_number(error) or error > tolerance:
            raise ValueError('Independent check tick disagrees with calibration: ' + str(error) + ' pixels')
    return slope, intercept


def validate_and_convert(data, base):
    obj(data, 'digitization')
    version = data.get('digitization_version')
    if version not in ('1.0', '1.1'):
        raise ValueError('digitization_version must be 1.0 or 1.1')
    source_path = asset(data.get('source'), base, 'source')
    source = data['source']
    with source_path.open('rb') as stream:
        actual_pdf = stream.read(5) == b'%PDF-'
    if source.get('kind') not in {'pdf', 'image'} or (source['kind'] == 'pdf') != actual_pdf:
        raise ValueError('source.kind must match the original PDF or image file')
    if source['kind'] == 'pdf':
        if (type(source.get('page')) is not int or source['page'] <= 0
                or type(source.get('render_dpi')) is not int or source['render_dpi'] <= 0):
            raise ValueError('PDF source requires positive integer physical page and render_dpi')
    elif source.get('page') is not None or source.get('render_dpi') is not None:
        raise ValueError('Image sources cannot claim PDF page or render_dpi')
    page_path = asset(data.get('page_image'), base, 'page_image')
    panel_path = asset(data.get('panel_image'), base, 'panel_image')
    page = rgb_image(page_path)
    panel = rgb_image(panel_path)
    for name, image in (('page_image', page), ('panel_image', panel)):
        if data[name].get('width') != image.width or data[name].get('height') != image.height:
            raise ValueError(name + ' dimensions do not match actual file')
    box = crop_box(data['panel_image'].get('crop'), page.size)
    expected = page.crop(tuple(box))
    if expected.size != panel.size or expected.tobytes() != panel.tobytes():
        raise ValueError('Panel is not the recorded crop of page_image; regenerate with prepare')
    target = obj(data.get('target'), 'target')
    if not all(nonempty(target.get(k)) for k in ('figure_id', 'panel_id', 'outcome')):
        raise ValueError('target requires figure_id, panel_id and outcome')
    if target.get('unit') is not None and not nonempty(target['unit']):
        raise ValueError('target.unit must be a nonempty string or null')
    slope, intercept = calibration(data.get('y_axis'), panel.size)
    uncertainty = data.get('pixel_uncertainty')
    if not finite_number(uncertainty) or uncertainty < 0:
        raise ValueError('pixel_uncertainty must be a nonnegative finite picking allowance')
    error = obj(data.get('error'), 'error')
    if error.get('type') not in {'SD', 'SE', 'CI', 'unknown', 'none'}:
        raise ValueError('error.type must be SD, SE, CI, unknown or none')
    evidence = error.get('evidence')
    if not isinstance(evidence, list):
        raise ValueError('error.evidence must be a list')
    for ev in evidence:
        obj(ev, 'error evidence')
        if not nonempty(ev.get('locator')) or not nonempty(ev.get('quote')):
            raise ValueError('error evidence needs source locator and quote')
        if 'page' in ev and (type(ev['page']) is not int or ev['page'] <= 0):
            raise ValueError('Evidence page must be a positive physical page')
    if error['type'] in {'SD', 'SE', 'CI'} and not evidence:
        raise ValueError('A statistical error type requires caption/method evidence')
    warnings = []
    level = confidence_level(error, version, warnings)
    review = obj(data.get('review'), 'review')
    if review.get('status') not in {'unreviewed', 'source_checked', 'human_reviewed'}:
        raise ValueError('Invalid review status')
    if review['status'] != 'unreviewed' and not nonempty(review.get('reviewer')):
        raise ValueError('Checked review status requires the actual reviewer')
    points = data.get('points')
    if not isinstance(points, list) or not points:
        raise ValueError('At least one point/group record is required')
    rows, ids = [], set()
    if error['type'] == 'unknown':
        warnings.append('Error-bar identity is unknown; lengths are geometric estimates, not assigned SD/SE/CI.')
    if target.get('unit') is None:
        warnings.append('Target unit is not established.')
    if error['type'] == 'CI' and level is None:
        warnings.append('CI level is not established; do not assume 95%.')
    anchor_y = sorted(a['pixel'][1] for a in data['y_axis']['anchors'])
    for record in points:
        obj(record, 'point record')
        gid = record.get('group_id')
        if not nonempty(gid) or gid in ids or not nonempty(record.get('group_label')):
            raise ValueError('Each point needs a unique nonempty group_id and group_label')
        ids.add(gid)
        selected = {name: point(record.get(name + '_pixel'), panel.size, gid + '.' + name, nullable=True)
                    for name in ('mean', 'lower', 'upper')}
        assessments = endpoint_assessment(record, selected, error['type'], version, warnings)
        if any(p is None for p in selected.values()) and not (error['type'] == 'none' and selected['mean'] is not None):
            if not nonempty(record.get('missing_reason')):
                raise ValueError(gid + ': missing points require missing_reason')
        if error['type'] == 'none' and any(selected[k] is not None for k in ('lower', 'upper')):
            raise ValueError(gid + ': error.type none cannot have error endpoints')
        values = {name: slope * xy[1] + intercept if xy else None for name, xy in selected.items()}
        for name, value in values.items():
            if value is not None and not finite_number(value):
                raise ValueError(gid + ': non-finite converted value')
        mean, lower, upper = (values[k] for k in ('mean', 'lower', 'upper'))
        if ((lower is not None and upper is not None and lower > upper)
                or (mean is not None and lower is not None and lower > mean)
                or (mean is not None and upper is not None and upper < mean)):
            raise ValueError(gid + ': lower/mean/upper numerical order is inconsistent')
        visible_x = [xy[0] for xy in selected.values() if xy is not None]
        if visible_x and max(visible_x) - min(visible_x) > 3:
            raise ValueError(gid + ': all visible points of a vertical error bar must align within 3 pixels')
        if any(xy and not anchor_y[0] <= xy[1] <= anchor_y[1] for xy in selected.values()):
            warnings.append(gid + ': some values extrapolate beyond the selected calibration ticks.')
        if any(p is None for p in selected.values()) and error['type'] != 'none':
            warnings.append(gid + ': partial geometry preserved; no missing side reconstructed.')
        row = {'group_id': gid, 'group_label': record['group_label'], 'observation_id': record.get('observation_id'),
               'value_origin': 'digitized_estimate', 'mean_estimate': mean, 'lower_endpoint_estimate': lower,
               'upper_endpoint_estimate': upper, 'lower_error_estimate': mean - lower if mean is not None and lower is not None else None,
               'upper_error_estimate': upper - mean if mean is not None and upper is not None else None,
               'error_type': error['type'], 'unit': target.get('unit'), 'missing_reason': record.get('missing_reason', '')}
        for side in ('lower', 'upper'):
            for field in ('status', 'basis', 'note'):
                row[side + '_endpoint_' + field] = assessments[side].get(field)
        if any(isinstance(v, (int, float)) and not finite_number(v) for v in row.values()):
            raise ValueError(gid + ': non-finite error magnitude')
        rows.append(row)
    bound = abs(slope) * uncertainty
    if not finite_number(2 * bound):
        raise ValueError('Pixel allowance produces a non-finite value bound')
    report = {'digitization_version': version, 'value_origin': 'digitized_estimate', 'target': target,
              'calibration': {'slope_per_pixel': slope, 'intercept': intercept},
              'pixel_uncertainty_value_bound': bound, 'difference_uncertainty_value_bound': 2 * bound,
              'uncertainty_note': 'Picking allowance only, with fixed anchors; not a statistical CI and not total digitization uncertainty.',
              'confidence_level': level, 'confidence_level_unit': 'percent' if level is not None else None,
              'analysis_ready': False, 'review': review,
              'warnings': warnings, 'results': rows}
    return report, panel


def overlay(panel, data, report):
    Image, ImageDraw, ImageFont = pillow()
    canvas = Image.new('RGB', (panel.width + 440, max(panel.height, 180 + 54 * len(report['results']))), 'white')
    canvas.paste(panel, (0, 0))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    draw.rectangle([0, 0, panel.width - 1, panel.height - 1], outline='gray')
    def cross(xy, color, label):
        x, y = xy
        draw.line([x - 6, y, x + 6, y], fill=color, width=2)
        draw.line([x, y - 6, x, y + 6], fill=color, width=2)
        draw.text((x + 8, max(0, y - 18)), label, fill=color, font=font)
    for i, anchor in enumerate(data['y_axis']['anchors'], 1):
        cross(anchor['pixel'], '#b000b5', 'A' + str(i))
    for i, check in enumerate(data['y_axis'].get('check_ticks', []), 1):
        cross(check['pixel'], '#b000b5', 'T' + str(i))
    x0 = panel.width + 16
    for y, text in ((12, 'DIGITIZATION QA - estimates'), (38, 'Panel pixel origin: top-left'),
                    (64, 'Red M; blue L; green U'), (90, 'Purple A: calibration; T: check tick')):
        draw.text((x0, y), text, fill='black', font=font)
    for i, (record, row) in enumerate(zip(data['points'], report['results']), 1):
        for name, color, label in (('mean', '#e00000', 'M'), ('lower', '#0044dd', 'L'), ('upper', '#008800', 'U')):
            if record.get(name + '_pixel') is not None:
                cross(record[name + '_pixel'], color, str(i) + label)
        y = 132 + (i - 1) * 54
        draw.text((x0, y), str(i) + ': ' + record['group_id'], fill='black', font=font)
        mean = row['mean_estimate']
        text = 'mean = missing' if mean is None else 'mean ~= ' + format(mean, '.6g')
        draw.text((x0, y + 22), text + '; errors: ' + row['error_type'], fill='black', font=font)
    return canvas


def convert(path, out):
    if out.exists():
        raise ValueError('Output directory already exists: ' + str(out))
    path = path.resolve()
    data = load(path)
    report, panel = validate_and_convert(data, path.parent)
    qa = overlay(panel, data, report)
    snapshot = copy.deepcopy(data)
    for key in ('source', 'page_image'):
        snapshot[key]['path'] = source_reference((path.parent / data[key]['path']).resolve(), out.resolve())
    snapshot['panel_image']['path'] = 'panel.png'
    out.mkdir(parents=True, exist_ok=False)
    panel.save(out / 'panel.png')
    # Hash the written copy rather than relying on PNG encoder byte stability.
    snapshot['panel_image']['sha256'] = digest(out / 'panel.png')
    qa.save(out / 'overlay.png')
    save_json(out / 'digitization.json', snapshot)
    report['configuration_sha256'] = digest(out / 'digitization.json')
    report['input_configuration_sha256'] = digest(path)
    save_json(out / 'results.json', report)
    write_csv(out / 'data.csv', list(report['results'][0]), report['results'])
    lines = ['# Figure digitization review', '', 'All numeric results are digitized estimates, not author-supplied raw data.',
             'Coordinate origin is panel.png top-left. overlay.png adds a legend outside that frame.',
             'The original source and full-page image are referenced, not copied; retain the preparation directory.',
             'No V1 reported fields or original images were overwritten. Human review was not performed by this command.', '',
             'Error type: ' + data['error']['type'] + '; each visible side remains separate. Missing sides are never reconstructed.',
             'CI confidence level: ' + (format(report['confidence_level'], 'g') + '%' if report['confidence_level'] is not None else 'not established / not applicable'),
             report['uncertainty_note'],
             'Per-point allowance: ' + str(report['pixel_uncertainty_value_bound']) + '; per-difference bound: ' + str(report['difference_uncertainty_value_bound']),
             '', '## Review status', '', data['review']['status'],
             'Reviewer: ' + str(data['review'].get('reviewer')),
             'Notes: ' + str(data['review'].get('notes', '')), '', '## Warnings', '']
    lines.extend('- ' + warning for warning in report['warnings'])
    lines.extend(['', '## Reader endpoint assessments', '',
                  'Declarations are checked for consistency; this command does not detect occlusion.'])
    for row in report['results']:
        for side in ('lower', 'upper'):
            lines.append('- ' + row['group_id'] + ' ' + side + ': ' + row[side + '_endpoint_status']
                         + '; basis=' + str(row[side + '_endpoint_basis']) + '; ' + row[side + '_endpoint_note'])
    lines.extend(['', 'Check group identity, tick values, mean vs significance labels, endpoint visibility and caption evidence on the original page.',
                  'A hash or calibration check cannot establish that the reader selected the correct scientific points.'])
    (out / 'review.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('Converted ' + str(len(report['results'])) + ' groups to digitized estimates in ' + str(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare', help='Render/crop a source into a new, hash-registered preparation directory')
    p.add_argument('source', type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--page', type=int)
    p.add_argument('--dpi', type=int, default=200)
    p.add_argument('--crop', nargs=4, type=int, metavar=('LEFT', 'TOP', 'RIGHT', 'BOTTOM'))
    c = sub.add_parser('convert', help='Validate reader-selected points and export calibrated estimates plus a QA overlay')
    c.add_argument('input', type=Path)
    c.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            prepare(args.source, args.out, args.page, args.crop, args.dpi)
        else:
            convert(args.input, args.out)
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
