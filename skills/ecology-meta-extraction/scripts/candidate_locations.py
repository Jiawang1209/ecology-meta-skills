"""Verified physical locations for candidate 1.1; no display/type inference.

Callers must replay the reading source first. A numeric-eligible storage location
is not a scientific assertion about means, independence, units or sample counts.
"""
import copy
import re

SCALAR = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
ADDRESS = re.compile(r'([A-Z]+)([1-9][0-9]*)\Z')


def _positive(value):
    if type(value) is not int or value < 1:
        raise ValueError('Physical record/cell must be a positive integer')
    return value


def _address(value):
    match = ADDRESS.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError('Cell must be an actual uppercase A1 address')
    column = 0
    for char in match[1]:
        column = column*26+ord(char)-64
    return int(match[2]), column


def _covered_nonanchor(sheet, address):
    row, column = _address(address)
    for merge in sheet['merges']:
        start, end = merge['range'].split(':') if ':' in merge['range'] else (merge['range'], merge['range'])
        first, left = _address(start); last, right = _address(end)
        if first <= row <= last and left <= column <= right and address != merge['anchor']:
            return True
    return False


def resolve_location(reading_version, document, ref):
    """Return exact text, full physical context, eligibility and source identity.

    Only actual cells resolve. Formula/cache/text remain independently addressable
    context, never numerical measurements; merges do not create cells or values.
    The returned flags are derived from replayed cells, not editable evidence JSON.
    """
    if reading_version not in ('1.0', '1.1'):
        raise ValueError('Unsupported reading version for candidate location')
    if not isinstance(ref, dict):
        raise ValueError('Evidence ref must be an object')
    if document.get('status') not in ('read', 'partial'):
        raise ValueError('Location requires a successfully read document')
    kind = ref.get('kind')
    if kind in ('docx_cell', 'docx_block', 'pdf'):
        # Import lazily to retain the frozen 1.0 location implementation.
        from supplement_candidates import _position
        text = _position(document, ref)
        return dict(text=text, physical_context=dict(text=text, ref=copy.deepcopy(ref)),
                    numeric_eligible=True, source_kind=kind, tabular=False)
    if reading_version != '1.1':
        raise ValueError('Tabular locations require reading 1.1')
    if kind == 'delimited_cell' and document.get('format') in ('csv', 'tsv'):
        if set(ref) != {'kind', 'record', 'physical_cell'}:
            raise ValueError('Delimited cell locator has unexpected/missing keys')
        record = _positive(ref.get('record')); index = _positive(ref.get('physical_cell'))
        for row in document['records']:
            if row['record'] != record:
                continue
            for cell in row['cells']:
                if cell['physical_cell'] == index:
                    text = cell['text']
                    # Delimited storage has no inferred data types. Only an exact
                    # scalar lexeme is eligible; NA, formula strings and labels are not.
                    return dict(text=text, numeric_eligible=SCALAR.fullmatch(text) is not None,
                                source_kind='delimited_text', tabular=True,
                                physical_context=dict(ref=copy.deepcopy(ref), cell=copy.deepcopy(cell),
                                                      record_text=row['text'], record_raw_span=row['raw_span']))
    elif kind == 'xlsx_cell' and document.get('format') == 'xlsx':
        if set(ref) != {'kind', 'sheet_id', 'cell', 'value_source'}:
            raise ValueError('XLSX cell locator has unexpected/missing keys')
        sheet_id = ref.get('sheet_id'); address = ref.get('cell'); source = ref.get('value_source')
        if not isinstance(sheet_id, str) or not sheet_id:
            raise ValueError('sheet_id must be the actual string identity')
        _address(address)
        for sheet in document['sheets']:
            if sheet['sheet_id'] != sheet_id:
                continue
            for row in sheet['rows']:
                for cell in row['cells']:
                    if cell['cell'] != address:
                        continue
                    if source == 'cached_value':
                        if cell['cached_value'] is None:
                            raise ValueError('Cell has no cached value')
                        text = cell['cached_value']['text']
                    elif source != cell['value_source']:
                        raise ValueError('value_source differs from actual stored cell type')
                    elif source == 'formula':
                        text = cell['formula']['text']
                    elif source == 'stored_numeric':
                        text = cell['raw_numeric']
                    else:
                        text = cell['text']
                    eligible = (source == 'stored_numeric' and cell['storage_type'] == 'n'
                                and cell['formula'] is None and cell['raw_numeric'] is not None
                                and cell['numeric_eligible'] is True and not _covered_nonanchor(sheet, address))
                    return dict(text=text, numeric_eligible=eligible, source_kind='xlsx_'+source,
                                tabular=True, worksheet=sheet_id,
                                physical_context=dict(ref=copy.deepcopy(ref), cell=copy.deepcopy(cell),
                                                      sheet_id=sheet_id, sheet_name=sheet['name'],
                                                      sheet_part=sheet['part'], merges=copy.deepcopy(sheet['merges'])))
    raise ValueError('Evidence physical position does not exist or has wrong format')
