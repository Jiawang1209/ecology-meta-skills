"""Evaluate reader-selected marks on a single linear axis, without image IO.

Calibration and evidence checks apply to the reader's declarations. They do not
establish the identity or visibility of a mark on the original source.
"""
from dataclasses import dataclass

from .review_support import ex, require, text

# review_support resolves the trusted script directory in complete bundles.
from figure_contract import confidence_level


CONFIG_VERSION = 'figure-geometry@1'
RESULT_VERSION = 'figure-geometry-result@1'
ALIGNMENT_PIXELS = 3
MAX_CHECK_TOLERANCE_PIXELS = 3
MAX_CHECK_TICKS = 64
MAX_POINTS = 1_000
MARKS = ('centre', 'lower', 'upper')
TYPED_ERRORS = ('SE', 'SD', 'CI')


def _object(value, label):
    require(isinstance(value, dict), label + ' must be an object')
    return value


def _number(value, label):
    require(ex.finite_number(value), label + ' must be a finite number')
    return float(value)


def _pixel(value, size, label):
    require(isinstance(value, list) and len(value) == 2, label + ' must be [x, y]')
    xy = tuple(_number(coordinate, label) for coordinate in value)
    require(all(0 <= coordinate < limit for coordinate, limit in zip(xy, size)),
            label + ' is outside panel bounds')
    return xy


def _tick(item, size, label):
    item = _object(item, label)
    return _pixel(item.get('pixel'), size, label + '.pixel'), _number(item.get('value'), label + '.value')


def _aligned(coordinates):
    return len(coordinates) < 2 or max(coordinates) - min(coordinates) <= ALIGNMENT_PIXELS


@dataclass(frozen=True)
class _Calibration:
    orientation: str
    axis_index: int
    anchor_pixel: float
    anchor_value: float
    anchor_span: tuple
    slope: float
    intercept: float

    def estimate(self, pixel):
        # Subtract from an anchor before multiplying to reduce cancellation.
        return self.anchor_value + self.slope * (pixel - self.anchor_pixel)

    def report(self):
        return {'orientation': self.orientation, 'slope_per_pixel': self.slope,
                'intercept': self.intercept}


def _calibrate(axis, size):
    axis = _object(axis, 'value_axis')
    orientation = axis.get('orientation')
    require(axis.get('scale') == 'linear' and orientation in ('horizontal', 'vertical'),
            'value_axis requires an axis-aligned horizontal or vertical linear scale')
    along = int(orientation == 'vertical')
    across = 1 - along
    anchors = axis.get('anchors')
    require(isinstance(anchors, list) and len(anchors) == 2, 'Exactly two axis anchors are required')
    (a, value_a), (b, value_b) = (_tick(tick, size, 'anchor') for tick in anchors)
    pixel_a, pixel_b = a[along], b[along]
    require(pixel_a != pixel_b and value_a != value_b, 'Axis anchors must differ in axis pixels and values')
    slope = (value_b - value_a) / (pixel_b - pixel_a)
    intercept = value_a - slope * pixel_a
    require(ex.finite_number(slope) and slope != 0 and ex.finite_number(intercept),
            'Calibration produced a non-finite or zero scale')

    checks = axis.get('check_ticks')
    require(isinstance(checks, list) and 1 <= len(checks) <= MAX_CHECK_TICKS,
            'value_axis requires 1 to ' + str(MAX_CHECK_TICKS) + ' independent check ticks')
    tolerance = _number(axis.get('check_tolerance_pixels', 2), 'check_tolerance_pixels')
    require(0 <= tolerance <= MAX_CHECK_TOLERANCE_PIXELS,
            'check_tolerance_pixels must be between 0 and ' + str(MAX_CHECK_TOLERANCE_PIXELS))
    picked, expected = [pixel_a, pixel_b], [pixel_a, pixel_b]
    perpendicular = [a[across], b[across]]
    # A slight shift of the same anchor is not a separate test of the fit.
    separation = max(1, tolerance)
    for tick in checks:
        xy, value = _tick(tick, size, 'check_tick')
        projected = pixel_a + (value - value_a) / slope
        residual = abs(xy[along] - projected)
        require(ex.finite_number(residual) and residual <= tolerance,
                'Independent check tick disagrees with calibration by ' + str(residual) + ' pixels')
        require(all(abs(xy[along] - previous) > separation for previous in picked)
                and all(abs(projected - previous) > separation for previous in expected),
                'Independent check ticks must have distinct picked and calibrated positions, apart from anchors')
        picked.append(xy[along])
        expected.append(projected)
        perpendicular.append(xy[across])
    require(_aligned(perpendicular), 'Axis anchors and independent check ticks must align within 3 pixels')
    return _Calibration(orientation, along, pixel_a, value_a,
                        (min(pixel_a, pixel_b), max(pixel_a, pixel_b)), slope, intercept)


def _declaration(item, label, valid_types, evidence_types, note_required=False):
    item = _object(item, label)
    kind = item.get('type')
    require(kind in valid_types, label + '.type must be one of ' + ', '.join(valid_types))
    evidence = item.get('evidence')
    require(isinstance(evidence, list), label + '.evidence must be a list')
    require(kind not in evidence_types or evidence, label + ' needs cited locator and quote evidence')
    checked = {'type': kind, 'evidence': []}
    if note_required or item.get('note') is not None:
        checked['note'] = text(item.get('note'), label + '.note')
    for entry in evidence:
        entry = _object(entry, label + ' evidence')
        cite = {field: text(entry.get(field), label + ' evidence.' + field) for field in ('locator', 'quote')}
        if 'page' in entry:
            page = entry['page']
            require(type(page) is int and page > 0, label + ' evidence.page must be a positive physical page')
            cite['page'] = page
        checked['evidence'].append(cite)
    return checked


def _assessment(item, size, side, error_type, group_id):
    label = group_id + '.' + side
    item = _object(item, label)
    status = item.get('status')
    basis = item.get('basis')
    note = text(item.get('note'), label + '.note')
    require(status in ('visible', 'obscured', 'uncertain', 'not_shown', 'not_applicable'),
            label + '.status must describe the mark visibility')
    require((status == 'not_applicable') == (side != 'centre' and error_type == 'none'),
            label + ': not_applicable is required for endpoints of error.type none and forbidden otherwise')
    require('pixel' in item and 'basis' in item, label + ' requires pixel and basis declarations')
    if status == 'visible':
        pixel = _pixel(item['pixel'], size, label + '.pixel')
        bases = ('bar_tip', 'marker') if side == 'centre' else ('cap', 'uncapped_endpoint')
        require(basis in bases, label + '.basis must be one of ' + ', '.join(bases))
    else:
        pixel = None
        require(item['pixel'] is None and basis is None, label + ': hidden marks require null pixel and basis')
    result = {side + '_status': status, side + '_basis': basis, side + '_note': note}
    if basis == 'uncapped_endpoint':
        result[side + '_style_evidence'] = text(item.get('style_evidence'), label + '.style_evidence')
    return pixel, result


def _row(record, size, calibration, target, centre_type, error_type, warnings, ids):
    record = _object(record, 'point record')
    gid = text(record.get('group_id'), 'point.group_id')
    require(gid not in ids, 'Each point requires a unique group_id: ' + gid)
    ids.add(gid)
    scope = record.get('scope', 'target')
    require(scope in ('target', 'related'), gid + '.scope must be target or related')
    observation_id = record.get('observation_id')
    if observation_id is not None:
        text(observation_id, gid + '.observation_id')
    row = {
        'group_id': gid, 'group_label': text(record.get('group_label'), gid + '.group_label'),
        'outcome': text(record.get('outcome', target['outcome']), gid + '.outcome'),
        'scope': scope, 'observation_id': observation_id, 'unit': target['unit'],
        'value_origin': 'digitized_estimate', 'centre_statistic_type': centre_type, 'error_type': error_type,
    }
    values, along, across = {}, {}, []
    axis_index = calibration.axis_index
    for side in MARKS:
        xy, assessment = _assessment(record.get(side), size, side, error_type, gid)
        row.update(assessment)
        values[side] = None
        if xy is not None:
            value = calibration.estimate(xy[axis_index])
            require(ex.finite_number(value), gid + '.' + side + ': non-finite converted value')
            values[side] = value
            along[side] = xy[axis_index]
            across.append(xy[1 - axis_index])
            if assessment[side + '_basis'] == 'uncapped_endpoint':
                warnings.append(gid + '.' + side + ': uncapped endpoint accepted on reader style evidence.')
    require(_aligned(across), gid + ': visible marks on the same bar must align within 3 pixels')
    # The sign of the slope gives numeric order even when large values round
    # to the same float. The same distinction applies to relative distances.
    order = [along[side] for side in ('lower', 'centre', 'upper') if side in along]
    require(order == sorted(order, reverse=calibration.slope < 0),
            gid + ': lower/centre/upper numeric order is inconsistent')
    lo, hi = calibration.anchor_span
    if any(not lo <= pixel <= hi for pixel in along.values()):
        warnings.append(gid + ': some values extrapolate beyond the selected calibration ticks.')
    if any(row[side + '_status'] not in ('visible', 'not_applicable') for side in MARKS):
        warnings.append(gid + ': partial geometry preserved; no missing mark was reconstructed.')

    centre = values['centre']
    row['centre_estimate'] = centre
    row['mean_estimate'] = centre if centre_type == 'mean' else None
    for side in ('lower', 'upper'):
        endpoint = values[side]
        distance = None
        if endpoint is not None and centre is not None:
            distance = abs(calibration.slope * (along[side] - along['centre']))
            require(ex.finite_number(distance), gid + '.' + side + ': non-finite geometric distance')
        row[side + '_endpoint_estimate'] = endpoint
        row[side + '_distance_estimate'] = distance
        row[side + '_error_estimate'] = distance if error_type in ('SE', 'SD') else None
    return row


def evaluate(config, size):
    """Return provisional, JSON-safe values for picks in a (width, height) panel."""
    config = _object(config, 'figure geometry config')
    require(config.get('schema_version') == CONFIG_VERSION, 'schema_version must be ' + CONFIG_VERSION)
    require(isinstance(size, (tuple, list)) and len(size) == 2
            and all(type(n) is int and n > 0 for n in size), 'panel size requires positive integer dimensions')
    target_input = _object(config.get('target'), 'target')
    target = {field: text(target_input.get(field), 'target.' + field) for field in ('figure_id', 'panel_id', 'outcome')}
    target['unit'] = target_input.get('unit')
    if target['unit'] is not None:
        text(target['unit'], 'target.unit')
    points = config.get('points')
    require(isinstance(points, list) and 1 <= len(points) <= MAX_POINTS,
            'points must contain 1 to ' + str(MAX_POINTS) + ' rows')

    centre = _declaration(config.get('centre_statistic'), 'centre_statistic',
                          ('unknown', 'mean', 'median'), ('mean', 'median'), note_required=True)
    error_input = config.get('error')
    error = _declaration(error_input, 'error', ('none', 'unknown') + TYPED_ERRORS, TYPED_ERRORS)
    warnings = []
    level = confidence_level({**error, 'confidence_level': error_input.get('confidence_level'),
                              'confidence_level_unit': error_input.get('confidence_level_unit')}, '1.1', warnings)
    error.update(confidence_level=level, confidence_level_unit='percent' if level is not None else None)
    if error['type'] == 'unknown':
        warnings.append('Error identity is unknown; geometric distances do not establish SE, SD or CI.')
    if error['type'] == 'CI' and level is None:
        warnings.append('CI level is not established; do not assume 95%.')
    if centre['type'] == 'unknown':
        warnings.append('Centre statistic identity is unknown; centre values do not establish means.')
    if target['unit'] is None:
        warnings.append('Target unit is not established.')

    calibration = _calibrate(config.get('value_axis'), size)
    allowance = _number(config.get('pixel_uncertainty'), 'pixel_uncertainty')
    require(allowance >= 0, 'pixel_uncertainty must be a nonnegative picking allowance')
    bound = abs(calibration.slope) * allowance
    require(ex.finite_number(2 * bound), 'Pixel allowance produces a non-finite value bound')
    ids = set()
    rows = [_row(record, size, calibration, target, centre['type'], error['type'], warnings, ids)
            for record in points]
    return {
        'schema_version': RESULT_VERSION, 'value_origin': 'digitized_estimate',
        'target': target, 'calibration': calibration.report(), 'centre_statistic': centre, 'error': error,
        'confidence_level': level, 'confidence_level_unit': error['confidence_level_unit'],
        'pixel_uncertainty_value_bound': bound, 'difference_uncertainty_value_bound': 2 * bound,
        'uncertainty_note': ('Picking allowance only, with fixed anchors; not a statistical interval '
                             'or total digitization uncertainty.'),
        'human_reviewed': False, 'analysis_ready': False, 'warnings': warnings, 'results': rows,
    }
