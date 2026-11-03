"""Reader-assessed figure geometry and explicit CI percentage conventions.

These checks enforce the reader's declarations, not computer vision or caption
semantics. They never repair hidden coordinates or rescale a confidence level.
"""

import re

from extraction import finite_number, nonempty


# ASCII token guards reject decimal-comma / signed / exponent suffixes without
# blocking ordinary Chinese adjacency such as 置信水平为90%.
NUMBER = r'(?<![0-9A-Za-z_.,+\-−])([0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?![0-9A-Za-z_.,])'
PERCENT = r'(?:%|％|percent\b|per\s+cent\b)'
CONFIDENCE = r'(?:confidence(?:\s+(?:intervals?|limits?|level))?|\bCIs?\b|置信(?:区间|水平|限))'
LEVEL_PATTERNS = (
    re.compile(NUMBER + r'\s*' + PERCENT + r'\s*[-–—]?\s*' + CONFIDENCE, re.I),
    re.compile(CONFIDENCE + r'\s*(?:of|is|at|为|是)?\s*[:：=(（]?\s*' + NUMBER + r'\s*' + PERCENT, re.I),
)


def confidence_level(error, version, warnings):
    """Return an explicitly percentage-scaled value, or None if unknown."""
    level = error.get('confidence_level')
    unit = error.get('confidence_level_unit')
    if unit is not None and unit != 'percent':
        raise ValueError('confidence_level_unit must be percent; do not supply a probability')
    if level is None:
        return None
    if error['type'] != 'CI' or not finite_number(level) or not 0 < level < 100:
        raise ValueError('confidence_level is only valid for CI and must be a percentage between 0 and 100')
    if unit is None and (version == '1.1' or level <= 1):
        raise ValueError('confidence_level requires explicit percent units (90 for 90%, not 0.9); no automatic rescaling')
    quoted = [float(match.group(1)) for ev in error['evidence']
              for pattern in LEVEL_PATTERNS for match in pattern.finditer(ev['quote'])]
    if quoted and any(abs(value - level) > 1e-9 for value in quoted):
        raise ValueError('confidence_level disagrees with quoted confidence percentage; check the source, do not rescale blindly')
    if (version == '1.1' or level <= 1) and not quoted:
        raise ValueError('Known confidence_level requires an explicit percentage CI quote in error.evidence; otherwise use null')
    if version == '1.0' and not quoted:
        warnings.append('Legacy CI percentage could not be cross-checked against an explicit confidence-level quote.')
    return level


def endpoint_assessment(record, selected, error_type, version, warnings):
    """Validate each declaration; never infer visibility from a selected pixel."""
    gid = record['group_id']
    assessment = record.get('endpoint_assessment')
    if assessment is None:
        if version == '1.1':
            raise ValueError(gid + ': endpoint_assessment is required in digitization_version 1.1')
        warnings.append(gid + ': legacy geometry is unassessed; endpoint visibility has not been recorded.')
        return {side: {'status': 'unassessed', 'basis': None, 'note': 'Legacy record; visibility was not assessed.'}
                for side in ('lower', 'upper')}
    if not isinstance(assessment, dict):
        raise ValueError(gid + ': endpoint_assessment must be an object')
    checked = {}
    for side in ('lower', 'upper'):
        item = assessment.get(side)
        label = gid + '.' + side
        if not isinstance(item, dict) or item.get('status') not in ('visible', 'obscured', 'uncertain', 'not_applicable'):
            raise ValueError(label + ': assessment status must be visible, obscured, uncertain or not_applicable')
        status, basis = item['status'], item.get('basis')
        if not nonempty(item.get('note')):
            raise ValueError(label + ': assessment requires an actual visibility note')
        if status == 'visible':
            if selected[side] is None or basis not in ('cap', 'uncapped_endpoint'):
                raise ValueError(label + ': visible assessment requires coordinates and basis cap or uncapped_endpoint')
            if basis == 'uncapped_endpoint':
                if not nonempty(item.get('style_evidence')):
                    raise ValueError(label + ': uncapped_endpoint requires style_evidence from clear examples or the source')
                warnings.append(label + ': uncapped endpoint accepted on reader style_evidence; visibility is not machine-verified.')
        elif selected[side] is not None or basis is not None:
            raise ValueError(label + ': obscured, uncertain or not_applicable endpoints require null coordinates and null basis')
        if (status == 'not_applicable') != (error_type == 'none'):
            raise ValueError(label + ': not_applicable is reserved for error.type none')
        checked[side] = item
    return checked
