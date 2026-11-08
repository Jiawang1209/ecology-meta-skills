"""Suggest one-axis refinements near reader-identified visible chart marks."""

import argparse
import copy
import csv
import math
from pathlib import Path
from statistics import median
import sys

from . import figure_geometry_io as geometry
from . import review_support as io

SIDES = ('centre', 'lower', 'upper')
ARMS = {'cap': (3, 5), 'bar_tip': (4, 8)}


def _band(profile, basis):
    low, high = min(profile), max(profile)
    if high - low < 40:
        return None, 'weak_contrast'
    active = [i for i, value in enumerate(profile) if value <= (low + high) / 2]
    lo, hi = active[0], active[-1]
    if hi - lo + 1 != len(active):
        return None, 'multiple_strokes'
    at_start, at_end = lo == 0, hi == len(profile) - 1
    if not at_start and not at_end and len(active) <= 4:
        return (lo + hi) / 2, 'isolated_stroke'
    if basis == 'bar_tip' and at_start != at_end and len(active) >= 3:
        return (hi if at_start else lo), 'filled_bar_edge'
    return None, 'broad_or_clipped_stroke'


def _settings(orientation, radius):
    io.require(orientation in ('horizontal', 'vertical'), 'Expected horizontal or vertical axis')
    io.require(type(radius) is int and 2 <= radius <= 12, 'Radius must be an integer from 2 to 12 pixels')
    return int(orientation == 'vertical')


def refine_mark(panel, orientation, mark, radius=6):
    """Return at most one candidate, leaving mark semantics and the other axis unchanged."""
    axis = _settings(orientation, radius)
    seed = mark.get('pixel')

    def reply(reason, candidate=None):
        return dict(original_pixel=seed, candidate_pixel=candidate, reason=reason,
                    axial_shift=None if candidate is None else candidate[axis] - seed[axis])

    if mark.get('status') != 'visible':
        return reply('not_visible')
    basis = mark.get('basis')
    if basis not in ARMS:
        return reply('unsupported_basis')
    transverse = round(seed[1-axis])
    lo, hi = math.ceil(seed[axis]-radius), math.floor(seed[axis]+radius)
    inner, outer = ARMS[basis]
    if not (0 <= lo < hi < panel.size[axis] and outer <= transverse < panel.size[1-axis]-outer):
        return reply('incomplete_window')
    pixels = (panel if panel.mode == 'L' else panel.convert('L')).load()

    def bands(inner, outer):
        profiles = []
        for direction in (-1, 1):
            arm = [transverse + direction*k for k in range(inner, outer+1)]
            profiles.append([median(pixels[(a,b) if axis == 0 else (b,a)] for b in arm) for a in range(lo, hi+1)])
        return tuple(_band(p, basis) for p in profiles)

    a, b = bands(inner, outer)
    # Narrow arms exclude the stem and cannot override conflicting wide evidence.
    wide = (a, b)
    if (basis == 'bar_tip' and any(band[1] == 'weak_contrast' for band in wide)
            and all(band[1] in ('weak_contrast', 'filled_bar_edge') for band in wide)):
        narrow = bands(2, 3)
        if (all(band[1] == 'filled_bar_edge' for band in narrow)
                and all(abs(w[0]-n[0]) <= 1 for w in wide if w[0] is not None for n in narrow)):
            a, b = narrow
    if a[0] is None or b[0] is None:
        return reply(a[1] if a[0] is None else b[1])
    if a[1] != b[1] or abs(a[0] - b[0]) > 1:
        return reply('arms_disagree')
    candidate = list(seed)
    candidate[axis] = lo + (a[0]+b[0])/2
    if abs(candidate[axis]-seed[axis]) < 1:
        return reply('already_close')
    return reply(a[1], candidate)


def _suggestions(config, panel, report, radius):
    orientation = config['value_axis']['orientation']
    axis = _settings(orientation, radius)
    gray = panel.convert('L')
    rows = []
    for point in config['points']:
        candidates = [dict(group_id=point['group_id'], mark=side,
                           **refine_mark(gray, orientation, point[side], radius)) for side in SIDES]
        trial = copy.deepcopy(point)
        for row in candidates:
            if row['candidate_pixel'] is not None:
                trial[row['mark']]['pixel'] = row['candidate_pixel']
        positions = [(point[s]['pixel'][axis], trial[s]['pixel'][axis]) for s in ('lower','centre','upper')
                     if point[s]['status'] == 'visible']
        sign = 1 if report['calibration']['slope_per_pixel'] > 0 else -1
        conflict = any(sign*(v1-v0) < 0 or (o0 != o1 and v0 == v1)
                       for (o0,v0),(o1,v1) in zip(positions,positions[1:]))
        if conflict:
            for row in candidates:
                if row['candidate_pixel'] is not None:
                    row.update(candidate_pixel=None, reason='geometry_conflict', axial_shift=None)
        rows.extend(candidates)
    return rows


def _overlay(panel, rows):
    Image, ImageDraw, _ = geometry.legacy.pillow()
    result = Image.new('RGB', (max(520, panel.width), panel.height+26), 'white')
    result.paste(panel, (0, 0))
    draw = ImageDraw.Draw(result)
    for row in rows:
        if row['original_pixel'] is None:
            continue
        x,y = row['original_pixel']
        draw.line((x-4,y,x+4,y), fill='#1954bb', width=2)
        draw.line((x,y-4,x,y+4), fill='#1954bb', width=2)
        if row['candidate_pixel'] is not None:
            x,y = row['candidate_pixel']
            draw.ellipse((x-5,y-5,x+5,y+5), outline='#da5500', width=2)
    draw.text((5,panel.height+6), 'Blue: original pick   Orange: proposed position   Review before use.', fill='black')
    return result


def suggest(path, out, radius=6):
    """Publish an advisory sidecar; never modify or produce an accepted recipe."""
    path = geometry._file(path, geometry.IMAGE_LIMIT)
    out = Path(out).absolute()
    io.require(not out.resolve().is_relative_to(path.parent), 'Output cannot be inside recipe directory')
    digest = io.ex.digest(path)
    config = io.load(path)
    report, panel = geometry._read_package_config(config, path.parent)
    rows = _suggestions(config, panel, report, radius)
    with io.publish(out) as stage:
        overlay = stage/'overlay.png'
        _overlay(panel, rows).save(overlay)
        table = stage/'suggestions.csv'
        with table.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('group_id','mark','original_x','original_y','candidate_x','candidate_y','reason','axial_shift_px'))
            for row in rows:
                writer.writerow((io.csv_safe(row['group_id']),row['mark'],*(row['original_pixel'] or [None,None]),
                                 *(row['candidate_pixel'] or [None,None]),row['reason'],row['axial_shift']))
        io.require(io.ex.digest(path) == digest, 'Recipe changed while suggesting')
        io.write_json(stage/'suggestions.json', dict(
            schema_version='figure-pick-suggestions@1', recipe_sha256=digest,
            source_sha256=config['source']['sha256'], panel_sha256=config['panel_image']['sha256'],
            orientation=config['value_axis']['orientation'], radius_px=radius,
            overlay_sha256=io.ex.digest(overlay), csv_sha256=io.ex.digest(table),
            human_reviewed=False, analysis_ready=False, suggestions=rows))
    return out/'suggestions.json'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recipe', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--radius', type=int, default=6)
    args = parser.parse_args(argv)
    try:
        print(suggest(args.recipe, args.out, args.radius))
    except (OSError, ValueError, TypeError) as exc:
        print('ERROR: '+str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
