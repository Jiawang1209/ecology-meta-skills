"""Bounded physical XLSX raw-value summaries, Python 3.9 stdlib only.

Recipe schema (exact keys, no inferred grouping), ``raw-summary-recipe@1``::

  {"schema_version":"raw-summary-recipe@1",
   "sources":[{"source_id":"raw","path":"source.xlsx","sha256":"<sha256>"}],
   "groups":[{"group_id":"soc-ck",
     "context":{"study":"A01","treatment":"CK","time":"Wheat harvest",
       "outcome":"SOC","unit":"g/kg","normalization":"not specified; no conversion",
       "scope":"target"},
     "source_id":"raw","sheet_id":"42","value_cells":["B2","B3"],
     "binding_cells":[{"role":"header","cell":"B1","text":"SOC g/kg"},
       {"role":"group","cell":"A2","text":"CK"},
       {"role":"time","cell":"C2","text":"Wheat"},
       {"role":"group","cell":"A3","text":"CK"},
       {"role":"time","cell":"C3","text":"Wheat"}],
     "value_role":"raw_replicate",
     "evidence":[{"source_id":"raw",
       "locator":{"kind":"xlsx_cell","sheet_id":"42","cell":"B1"},
       "quote":"SOC g/kg","page":null}],
     "independence":{"mode":"unresolved","rationale":"No row-to-plot IDs",
       "evidence":[]},"dependency_context":"Shared controls remain dependent"}]}

Paths may be absolute or relative to the original recipe. Source IDs/group IDs
are unique nonempty text. Every group requires all seven context fields above;
scope is target/related. Bindings require header, group and time roles (multiple
per role allowed). Every selected row needs group/time bindings with consistent
text per role, and the header must cover the single selected value column;
exact physical cell text is checked, never filled through
merges. Optional group_block={start_row,end_row,anchors:[{cell,text}],rationale}
replaces only group bindings: selected rows exactly cover the continuous block,
anchor columns differ from the value column and each other, and at least one
anchor is on start_row. Other anchors may precede it; each column is scanned
from its anchor through end_row for blank or identical physical text. This is
literal boundary validation, not proof all scientific grouping dimensions were
provided. Optional source_document_time={source_id,locator,quote,time_text,
rationale} replaces only time bindings. It reads the retained PDF/DOCX source;
locator is {kind:"pdf_lines",physical_page,first_line,last_line} (at most 40 lines)
or {kind:"docx_block",body_child_index} (an actual paragraph). Context time and
time_text conservatively normalize equally; time_text occurs continuously in
quote, which must match within that physical location. New and old bindings for
the same role conflict. Reader/backend metadata is retained and replayed exactly.
Evidence uses either the xlsx_cell locator above (exact quote replayed)
or {"kind":"document","location":"Table S1"}; page is null or a positive int.
Legacy document evidence location/quotes and scientific context are declarations,
not certified by this adapter. Physical source_document_time matching likewise
does not establish scientific applicability. Independence is unresolved or assumed_independent_rows; the
latter requires a nonempty rationale and nonempty registered evidence. All groups
require nonempty evidence and dependency_context. No IDs for plots are inferred.

Output is a new no-replacement directory with summary.json manifest, exact
recipe.original.json, rebased recipe.json, allowlisted sources/, readings.json
derived.json, derived.csv, raw-values.csv and review.md. Inspect creates the same replayable manifest/readings/source
shape without a recipe or derived file. validate_summary accepts summary.json,
checks the exact file closure/pins, replays retained source parsing and recipe
bindings, and recomputes every derived value. Moving the whole directory works;
original external sources/recipe are never needed to replay. Local hashes prove
internal consistency, not authenticity against a malicious complete rewrite.

Only stored numeric lexemes with ordinary numFmt0/1/2 or explicit simple custom
integer 0 or 0 plus a decimal point and one to twelve zeros, optionally ending
in "_ ", are eligible. Formula/cache,
boolean/date/text/missing, scaled/other custom and row/column inherited styles fail.
Explicit local fmt0/2 with applyNumberFormat=1 may retain the old reader's
uncertain-base-inheritance warning; its metadata/eligibility flag is not changed.
No display rounding, unit conversion, outlier removal or missing-row omission.
Decimal arithmetic uses at least 60 guard digits beyond the input span; lexical magnitude/digit bounds
avoid unbounded decimal arithmetic. Means/SD/conditional SE are decimal strings.
SE is conditional on the explicit independence assumption; analysed_n is always
null. These researcher-derived candidates never promote V1 author summaries.
"""
import argparse
import copy
import csv
import io as stream_io
from decimal import Decimal, DecimalException, localcontext
import hashlib
import json
from pathlib import Path
import re
import sys

from . import review_support as io
import xlsx_reader as xlsx
import attachment_readers
from evidence_audit import normalize

RECIPE_VERSION = 'raw-summary-recipe@1'
VERSION = 'raw-summaries@1'
INSPECTION_VERSION = 'raw-inspection@1'
JSON_LIMIT = 32 * 1024 * 1024
SOURCE_LIMIT = 32 * 1024 * 1024
TOTAL_LIMIT = 128 * 1024 * 1024
MAX_SOURCES = 100
MAX_GROUPS = 10000
MAX_SELECTIONS = 250000
PRECISION = 60
SHA = re.compile(r'[0-9a-f]{64}\Z')
CONTEXT_KEYS = {'study','treatment','time','outcome','unit','normalization','scope'}
SUMMARY_ARTIFACTS = {'readings.json','derived.json','derived.csv','raw-values.csv','review.md'}
CONTEXT_COLUMNS = ['study','treatment','time','outcome','unit','normalization','scope']
OPTIONAL_GROUP_KEYS = {'group_block','source_document_time'}
SIMPLE_CUSTOM_FORMAT = re.compile(r'0(?:\.0{1,12})?(?:_ )?')
DOCUMENT_LIMITS = dict(max_pages=100, max_process_output_bytes=8*1024*1024, process_timeout=15)
GROUP_KEYS = {'group_id','context','source_id','sheet_id','value_cells','binding_cells',
              'value_role','evidence','independence','dependency_context'}


def _object(value, keys, label):
    io.require(type(value) is dict and set(value) == set(keys), 'Invalid '+label+' keys')


def _list(value, label, minimum=0, maximum=MAX_SELECTIONS):
    io.require(type(value) is list and minimum <= len(value) <= maximum, 'Invalid '+label+' list')


def _text(value, label):
    return io.text(value, label)


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        io.require(key not in value, 'Duplicate JSON key: '+key)
        value[key] = item
    return value


def _json_bytes(payload):
    io.require(len(payload) <= JSON_LIMIT, 'JSON exceeds bounded size')
    try:
        return json.loads(payload.decode('utf-8'), object_pairs_hook=_pairs,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('Invalid UTF-8 JSON') from exc


def _path(path):
    """Reject selected symlinks, permitting macOS system /tmp and /var aliases."""
    selected = Path(path).absolute()
    current = Path(selected.anchor)
    for part in selected.parts[1:]:
        current = current/part
        if current.is_symlink():
            io.require(str(current) in ('/var','/tmp','/etc') and
                       str(current.resolve()) == '/private'+str(current), 'Symlink input path is forbidden')
            current = current.resolve()
    return io.inventory._input(current)


def _bytes(path, limit):
    path = _path(path)
    io.require(path.stat().st_size <= limit, 'Source exceeds bounded size')
    with path.open('rb') as stream:
        payload = stream.read(limit+1)
    io.require(len(payload) <= limit, 'Source exceeds bounded size')
    return payload


def _digest(payload):
    return hashlib.sha256(payload).hexdigest()


def _source_name(index, source):
    # A small fixed extension allowlist avoids path/ID-derived output names.
    suffix = Path(source['path']).suffix.lower()
    return 'sources/source-'+str(index+1).zfill(4)+(suffix if suffix in ('.xlsx','.pdf','.docx','.doc','.txt') else '.bin')


def _safe_out(out, excluded):
    candidate = Path(out).absolute().resolve(strict=False)
    for root in excluded:
        root = Path(root).resolve()
        io.require(candidate != root and root not in candidate.parents, 'Output nested inside input directory')
    return out


def _read_workbook(path):
    data = xlsx.read_xlsx(path)
    io.require(data['status'] == 'read' and data['complete'],
               'Workbook cannot be read: '+str(data.get('error',{})))
    return data


def _sheet(reading, sheet_id):
    _text(sheet_id, 'sheet_id')
    io.require(reading.get('format') == 'xlsx', 'Workbook locator requires a workbook reading')
    sheets = [s for s in reading['sheets'] if s['sheet_id'] == sheet_id]
    io.require(len(sheets) == 1, 'Missing physical sheet_id: '+sheet_id)
    return {cell['cell']: cell for row in sheets[0]['rows'] for cell in row['cells']}


def _cell(cells, address):
    xlsx._address(address)
    io.require(address in cells, 'Missing physical cell: '+address)
    return cells[address]


def _evidence(records, sources, readings, base):
    _list(records, 'evidence')
    for record in records:
        _object(record, {'source_id','locator','quote','page'}, 'evidence')
        _text(record['source_id'],'evidence source_id')
        io.require(record['source_id'] in sources, 'Unregistered evidence source')
        _text(record['quote'], 'evidence quote')
        io.require(record['page'] is None or type(record['page']) is int and record['page'] > 0, 'Invalid evidence page')
        locator = record['locator']
        io.require(type(locator) is dict, 'Invalid evidence locator')
        if locator.get('kind') == 'xlsx_cell':
            _object(locator, {'kind','sheet_id','cell'}, 'xlsx evidence locator')
            source_id = record['source_id']
            if source_id not in readings:
                readings[source_id] = _read_workbook(base/sources[source_id]['path'])
            cell = _cell(_sheet(readings[source_id],locator['sheet_id']),locator['cell'])
            io.require(cell['formula'] is None and cell['text'] == record['quote'], 'Evidence quote differs from source cell')
        else:
            _object(locator, {'kind','location'}, 'document evidence locator')
            io.require(locator['kind'] == 'document', 'Unsupported evidence locator')
            _text(locator['location'], 'document evidence location')


def _group_block(block, cells, selected_rows, value_column, scanned):
    """Check literal boundaries only; the caller declares scientific dimensions."""
    _object(block, {'start_row','end_row','anchors','rationale'}, 'group_block')
    _text(block['rationale'], 'group_block rationale')
    start, end = block['start_row'], block['end_row']
    io.require(type(start) is int and type(end) is int and 1 <= start <= end <= 1048576,
               'Invalid group_block row bounds')
    io.require(len(selected_rows) == end-start+1 and min(selected_rows) == start and max(selected_rows) == end,
               'group_block requires exactly its continuous selected rows')
    _list(block['anchors'], 'group_block anchors', 1)
    columns = set(); checked = []; at_start = False
    for anchor in block['anchors']:
        _object(anchor, {'cell','text'}, 'group_block anchor')
        _text(anchor['text'], 'group_block anchor text')
        row, column = xlsx._address(anchor['cell'])
        io.require(row <= start, 'group_block anchor is after start_row')
        io.require(column != value_column and column not in columns,
                   'group_block anchor columns must be unique and separate from values')
        columns.add(column); at_start |= row == start
        cell = _cell(cells,anchor['cell'])
        io.require(cell['formula'] is None and cell['text'] == anchor['text'],
                   'group_block anchor differs from source cell')
        scanned += end-row+1
        io.require(scanned <= MAX_SELECTIONS, 'group_block cumulative scan span exceeds limit')
        checked.append((row, re.match(r'[A-Z]+',anchor['cell'])[0], anchor['text']))
    io.require(at_start, 'group_block requires an anchor at start_row')
    for row, column, text in checked:
        for number in range(row,end+1):
            cell = cells.get(column+str(number))
            io.require(cell is None or cell['formula'] is None and
                       (not cell['text'].strip() or cell['text'] == text),
                       'group_block crosses a different label or formula')
    return scanned


def _document_time(binding, context_time, sources, readings, base):
    """Check the retained physical location; never search other pages/blocks."""
    _object(binding, {'source_id','locator','quote','time_text','rationale'}, 'source_document_time')
    for key in ('source_id','quote','time_text','rationale'):
        _text(binding[key], 'source_document_time '+key)
    source_id = binding['source_id']
    io.require(source_id in sources, 'Unregistered source_document_time source')
    io.require(normalize(context_time) == normalize(binding['time_text']),
               'Document time differs from context.time')
    io.require(binding['time_text'] in binding['quote'], 'time_text is not continuous text within quote')
    locator = binding['locator']
    io.require(type(locator) is dict, 'Invalid source_document_time locator')
    kind = locator.get('kind')
    if kind == 'pdf_lines':
        _object(locator, {'kind','physical_page','first_line','last_line'}, 'pdf_lines locator')
        io.require(all(type(locator[k]) is int and locator[k] > 0 for k in ('physical_page','first_line','last_line')),
                   'Invalid PDF page/line bounds')
        io.require(0 <= locator['last_line']-locator['first_line'] < 40, 'PDF quote span exceeds 40 lines or is reversed')
        suffix = '.pdf'
    else:
        _object(locator, {'kind','body_child_index'}, 'docx_block locator')
        io.require(kind == 'docx_block' and type(locator['body_child_index']) is int and locator['body_child_index'] > 0,
                   'Invalid DOCX block locator')
        suffix = '.docx'
    path = base/sources[source_id]['path']
    io.require(path.suffix.lower() == suffix, 'Document source format differs from locator')
    if source_id not in readings:
        readings[source_id] = (attachment_readers.read_pdf(path, **DOCUMENT_LIMITS) if suffix == '.pdf'
                               else attachment_readers.read_docx(_bytes(path,SOURCE_LIMIT)))
    reading = readings[source_id]
    io.require(reading.get('format') == suffix[1:] and reading.get('status') in ('read','partial'),
               'Document cannot be read: '+str(reading.get('error',reading.get('status'))))
    if kind == 'pdf_lines':
        pages = [p for p in reading['pages'] if p['physical_page'] == locator['physical_page']]
        io.require(len(pages) == 1, 'Missing physical PDF page')
        lines = {line['line_number']:line['text'] for line in pages[0]['lines']}
        io.require(locator['first_line'] in lines and locator['last_line'] in lines, 'Missing physical PDF lines')
        text = '\n'.join(lines[n] for n in range(locator['first_line'],locator['last_line']+1))
    else:
        blocks = [b for b in reading['blocks'] if b['body_child_index'] == locator['body_child_index'] and b['kind'] == 'paragraph']
        io.require(len(blocks) == 1, 'Missing physical DOCX paragraph block')
        text = blocks[0]['text']
    io.require(normalize(binding['quote']) in normalize(text), 'Document time quote differs from selected physical location')


def _numeric(cell):
    style = cell['style']
    io.require(cell['storage_type'] == 'n' and cell['formula'] is None and
               cell['cached_value'] is None and cell['raw_numeric'] is not None,
               'Selected value is not an actual stored numeric cell')
    custom = style['format_code'] is not None
    ordinary = (type(style['format_code']) is str and SIMPLE_CUSTOM_FORMAT.fullmatch(style['format_code']) is not None
                if custom else style['num_fmt_id'] in (0,1,2))
    io.require(ordinary and not style['date_format'] and not style.get('context'), 'Unsupported numeric format/inheritance')
    if custom:
        io.require(style['explicit'] and style['attributes'].get('applyNumberFormat') in ('1','true'),
                   'Custom number format requires explicit local override')
    if style['needs_review']:
        io.require(style['explicit'] and style['attributes'].get('applyNumberFormat') in ('1','true'),
                   'Unresolved local number format inheritance')
    token = cell['raw_numeric']
    io.require(len(token) <= 1100, 'Numeric lexeme exceeds digit limit')
    value = Decimal(token)
    io.require(value.is_finite() and abs(value.adjusted()) <= 1000 and
               len(value.as_tuple().digits) <= 1000, 'Numeric magnitude/digits exceed bounded range')
    return value


def _statistics(values, independent):
    with localcontext() as context:
        context.prec = max(PRECISION, max(v.adjusted() for v in values)-min(v.as_tuple().exponent for v in values)+PRECISION)
        mean = sum(values, Decimal(0))/len(values)
        sd = (sum(((v-mean)**2 for v in values),Decimal(0))/(len(values)-1)).sqrt() if len(values)>1 else None
        se = sd/Decimal(len(values)).sqrt() if independent and sd is not None else None
        return dict(mean=str(mean),sample_sd=None if sd is None else str(sd),
                    conditional_se=None if se is None else str(se))


def _recipe_shape(data):
    _object(data, {'schema_version','sources','groups'}, 'recipe')
    io.require(data['schema_version'] == RECIPE_VERSION, 'Unsupported recipe schema_version')
    _list(data['sources'], 'sources',1,MAX_SOURCES)
    _list(data['groups'], 'groups',1,MAX_GROUPS)
    sources = {}
    for source in data['sources']:
        _object(source, {'source_id','path','sha256'}, 'source')
        source_id = _text(source['source_id'], 'source_id')
        _text(source['path'], 'source path')
        io.require(source_id not in sources, 'Duplicate source_id')
        io.require(type(source['sha256']) is str and SHA.fullmatch(source['sha256']), 'Invalid source SHA-256')
        sources[source_id] = source
    return sources


def _derive(data, base):
    sources = _recipe_shape(data)
    readings = {}; groups = []; seen_ids = set(); reused = set(); selections = 0; scanned = 0
    for group in data['groups']:
        io.require(type(group) is dict, 'Invalid group')
        _object(group, GROUP_KEYS | (set(group) & OPTIONAL_GROUP_KEYS), 'group')
        group_id = _text(group['group_id'], 'group_id')
        io.require(group_id not in seen_ids, 'Duplicate group_id'); seen_ids.add(group_id)
        context = group['context']; _object(context, CONTEXT_KEYS, 'context')
        for key in CONTEXT_KEYS: _text(context[key], 'context '+key)
        io.require(context['scope'] in ('target','related'), 'Invalid context scope')
        io.require(group['value_role'] == 'raw_replicate', 'Unsupported value_role')
        _text(group['dependency_context'], 'dependency_context')
        source_id = _text(group['source_id'],'group source_id')
        io.require(source_id in sources, 'Unregistered group source')
        if source_id not in readings:
            readings[source_id] = _read_workbook(base/sources[source_id]['path'])
        cells = _sheet(readings[source_id],group['sheet_id'])
        _list(group['binding_cells'], 'binding_cells',1)
        _list(group['value_cells'], 'value_cells',1)
        io.require(all(type(c) is str for c in group['value_cells']) and len(set(group['value_cells'])) == len(group['value_cells']), 'Duplicate/invalid selected cells')
        positions = [xlsx._address(address) for address in group['value_cells']]
        selected_rows = {row for row,col in positions}
        selected_columns = {col for row,col in positions}
        io.require(len(selected_columns) == 1, 'One physical value column required per group')
        value_column = next(iter(selected_columns))
        roles = set(); bindings = set(); role_rows = {'group':set(),'time':set()}; role_text = {}
        for binding in group['binding_cells']:
            _object(binding, {'role','cell','text'}, 'binding')
            io.require(binding['role'] in ('header','group','time'), 'Unsupported binding role')
            _text(binding['text'], 'binding text')
            cell = _cell(cells,binding['cell'])
            row, column = xlsx._address(binding['cell'])
            if binding['role'] == 'header':
                io.require(column == value_column, 'Header does not cover selected value column')
            else:
                role_rows[binding['role']].add(row)
                previous = role_text.setdefault(binding['role'],binding['text'])
                io.require(previous == binding['text'], 'Mixed group/time labels in selected rows')
            io.require((binding['role'],binding['cell']) not in bindings, 'Duplicate binding')
            bindings.add((binding['role'],binding['cell']));roles.add(binding['role'])
            io.require(cell['formula'] is None and cell['text'] == binding['text'], 'Binding text differs from source cell')
        replaced = set()
        if 'group_block' in group: replaced.add('group')
        if 'source_document_time' in group: replaced.add('time')
        io.require(not roles & replaced, 'New role binding conflicts with old binding_cells role')
        io.require(roles == {'header','group','time'} - replaced, 'Header/group/time bindings required')
        io.require(all(selected_rows <= rows for role,rows in role_rows.items() if role not in replaced),
                   'Every selected row requires group/time bindings')
        if 'group_block' in group:
            scanned = _group_block(group['group_block'],cells,selected_rows,value_column,scanned)
        if 'source_document_time' in group:
            _document_time(group['source_document_time'],context['time'],sources,readings,base)
        _list(group['evidence'], 'group evidence',1)
        _evidence(group['evidence'],sources,readings,base)
        independence = group['independence']
        _object(independence, {'mode','rationale','evidence'}, 'independence')
        io.require(independence['mode'] in ('unresolved','assumed_independent_rows'), 'Unsupported independence mode')
        _text(independence['rationale'], 'independence rationale')
        _evidence(independence['evidence'],sources,readings,base)
        independent = independence['mode'] == 'assumed_independent_rows'
        io.require(not independent or bool(independence['evidence']), 'Independence assumption requires evidence')
        _list(group['value_cells'], 'value_cells',1)
        io.require(all(type(c) is str for c in group['value_cells']) and len(set(group['value_cells'])) == len(group['value_cells']), 'Duplicate/invalid selected cells')
        selections += len(group['value_cells'])
        io.require(selections <= MAX_SELECTIONS, 'Too many selected cells')
        selected = []; values = []; adapter_acceptance = []
        for address in group['value_cells']:
            # Hash identity catches duplicate source registration under another ID.
            identity = (sources[source_id]['sha256'],group['sheet_id'],address,context['outcome'].strip().casefold())
            io.require(identity not in reused, 'Same-outcome raw sample reused across groups')
            reused.add(identity)
            cell = _cell(cells,address)
            values.append(_numeric(cell)); selected.append(copy.deepcopy(cell))
            if cell['style']['format_code'] is not None:
                adapter_acceptance.append(dict(cell=address,rule='raw_adapter_simple_custom_decimal@1',
                    format_code=cell['style']['format_code'],
                    basis='Explicit local style with applyNumberFormat=1/true; stored numeric lexeme used without display rounding'))
        result = copy.deepcopy(group)
        result.update(values=selected,observation_count=len(values),analysed_n=None,
                      value_origin='researcher_derived',analysis_ready=False,human_reviewed=False,
                      **_statistics(values,independent))
        if adapter_acceptance: result['numeric_adapter_acceptance'] = adapter_acceptance
        groups.append(result)
    return readings, dict(schema_version=VERSION,groups=groups,analysis_ready=False,human_reviewed=False)


def _render_artifacts(derived):
    """Reproducible, readable artifacts; raw_numeric is the original lexeme."""
    identity = ['group_id']+CONTEXT_COLUMNS+['source_id','sheet_id','value_origin','value_role']
    summary_columns = identity+['observation_count','mean','sample_sd','conditional_se','analysed_n',
        'independence_mode','independence_rationale','dependency_context','analysis_ready','human_reviewed']
    value_columns = identity+['cell','raw_numeric','observation_count','analysed_n','independence_mode',
        'reader_numeric_eligible','num_fmt_id','style_needs_review','dependency_context','analysis_ready','human_reviewed']
    numeric_columns = {'raw_numeric','mean','sample_sd','conditional_se','observation_count','analysed_n','num_fmt_id'}
    summary_rows = []; value_rows = []
    for group in derived['groups']:
        common = dict(group['context'],group_id=group['group_id'],source_id=group['source_id'],
            sheet_id=group['sheet_id'],value_origin=group['value_origin'],value_role=group['value_role'],
            observation_count=group['observation_count'],analysed_n=None,
            independence_mode=group['independence']['mode'],dependency_context=group['dependency_context'],
            analysis_ready=False,human_reviewed=False)
        summary_rows.append(dict(common,mean=group['mean'],sample_sd=group['sample_sd'],
            conditional_se=group['conditional_se'],independence_rationale=group['independence']['rationale']))
        for cell in group['values']:
            value_rows.append(dict(common,cell=cell['cell'],raw_numeric=cell['raw_numeric'],
                reader_numeric_eligible=cell['numeric_eligible'],num_fmt_id=cell['style']['num_fmt_id'],
                style_needs_review=cell['style']['needs_review']))
    def table(columns, rows):
        stream = stream_io.StringIO(newline='')
        writer = csv.writer(stream,lineterminator='\r\n');writer.writerow(columns)
        for row in rows:
            values = []
            for column in columns:
                value = row.get(column)
                if value is None: value = ''
                elif type(value) is bool: value = 'true' if value else 'false'
                else: value = str(value)
                # Raw numeric/statistical strings have already passed a bounded
                # numeric grammar; preserve them exactly. Escape text for Excel.
                values.append(value if column in numeric_columns else io.csv_safe(value))
            writer.writerow(values)
        return ('\ufeff'+stream.getvalue()).encode('utf-8')
    def markdown(value):
        return str(value).replace('\\','\\\\').replace('|','\\|').replace('\r',' ').replace('\n',' ')
    review = ['# Raw-source descriptive summaries', '',
        'Researcher-derived candidates; analysis_ready=false and human_reviewed=false.',
        'Observation counts describe selected stored values. analysed_n is unknown (null) for every group.',
        'conditional_se is available only under the declared independent-row assumption; it is not an author-reported SE.',
        'Plot identities, experimental independence, unit/normalization declarations and document-evidence meanings require human review. No V1 promotion.',
        'Shared controls/dependencies and any author-versus-derived disagreements remain unresolved; no rows are dropped or imputed.', '',
        '| Group | Outcome | Treatment | Time | Scope | Observations | Mean | Sample SD | Conditional SE |',
        '|---|---|---|---|---|---:|---:|---:|---:|']
    for group in derived['groups']:
        values = [group['group_id'],group['context']['outcome'],group['context']['treatment'],group['context']['time'],
            group['context']['scope'],group['observation_count'],group['mean'],group['sample_sd'] or 'null',group['conditional_se'] or 'null']
        review.append('| '+' | '.join(markdown(value) for value in values)+' |')
    return {'derived.csv':table(summary_columns,summary_rows),'raw-values.csv':table(value_columns,value_rows),
            'review.md':('\n'.join(review)+'\n').encode('utf-8')}


def _retain_sources(data, base, stage):
    captured = []; total = 0
    for index, source in enumerate(data['sources']):
        path = Path(source['path'])
        original = _path(path if path.is_absolute() else base/path)
        payload = _bytes(original,SOURCE_LIMIT);total += len(payload)
        io.require(total <= TOTAL_LIMIT, 'Sources exceed total bounded size')
        io.require(_digest(payload) == source['sha256'], 'Source SHA-256 mismatch')
        name = _source_name(index,source)
        target = stage/name;target.parent.mkdir(exist_ok=True)
        target.write_bytes(payload)
        io.require(io.ex.digest(original) == source['sha256'], 'Source changed during capture')
        captured.append(dict(source_id=source['source_id'],path=name,sha256=source['sha256']))
    return captured


def summarize_recipe(recipe, out):
    """Create a new portable unreviewed summary; return its summary.json path."""
    recipe = _path(recipe);payload = _bytes(recipe,JSON_LIMIT);data = _json_bytes(payload)
    _recipe_shape(data)
    excluded = [recipe.parent]
    for source in data['sources']:
        path = Path(source['path'])
        excluded.append(_path(path if path.is_absolute() else recipe.parent/path).parent)
    _safe_out(out,excluded)
    with io.publish(out) as stage:
        (stage/'recipe.original.json').write_bytes(payload)
        rebased = copy.deepcopy(data)
        rebased['sources'] = _retain_sources(data,recipe.parent,stage)
        io.write_json(stage/'recipe.json',rebased)
        readings, derived = _derive(rebased,stage)
        io.write_json(stage/'readings.json',readings);io.write_json(stage/'derived.json',derived)
        for name,payload in _render_artifacts(derived).items(): (stage/name).write_bytes(payload)
        manifest = dict(schema_version=VERSION,original_recipe_pin=io.pin(stage,'recipe.original.json'),
                        recipe_pin=io.pin(stage,'recipe.json'),sources=rebased['sources'],
                        artifacts={name:io.pin(stage,name) for name in sorted(SUMMARY_ARTIFACTS)},
                        analysis_ready=False,human_reviewed=False)
        io.write_json(stage/'summary.json',manifest)
        validate_summary(stage/'summary.json')
    return Path(out).absolute()/'summary.json'


def inspect_workbook(source, out):
    """Export bounded physical cells and a retained source, without grouping."""
    source = _path(source);_safe_out(out,[source.parent])
    payload = _bytes(source,SOURCE_LIMIT)
    registered = dict(source_id='raw',path='source.xlsx',sha256=_digest(payload))
    with io.publish(out) as stage:
        sources = _retain_sources(dict(sources=[dict(registered,path=str(source))]),source.parent,stage)
        reading = _read_workbook(stage/sources[0]['path'])
        io.write_json(stage/'readings.json',dict(raw=reading))
        manifest = dict(schema_version=INSPECTION_VERSION,sources=sources,
                        artifacts={'readings.json':io.pin(stage,'readings.json')},
                        analysis_ready=False,human_reviewed=False)
        io.write_json(stage/'summary.json',manifest)
        validate_summary(stage/'summary.json')
    return Path(out).absolute()/'summary.json'


def _closure(base, sources, files):
    expected = set(files)|{'sources'}
    io.require({p.name for p in base.iterdir()} == expected, 'Unexpected summary package files')
    folder = base/'sources'
    io.require(folder.is_dir() and not folder.is_symlink(), 'Invalid sources directory')
    expected_sources = {source['path'] for source in sources}
    io.require({str(p.relative_to(base)) for p in folder.iterdir()} == expected_sources, 'Unexpected source package files')
    for name in files: io.inventory._file(base,name)
    for source in sources:
        io.inventory._file(base,source['path'])


def validate_summary(path):
    """Replay physical source parsing, selectors and statistics; never accept hashes alone."""
    path = _path(path)
    io.require(path.name == 'summary.json', 'Expected summary.json manifest')
    base = path.parent;manifest = _json_bytes(_bytes(path,JSON_LIMIT))
    io.require(type(manifest) is dict, 'Invalid summary manifest')
    version = manifest.get('schema_version')
    summary = version == VERSION
    io.require(summary or version == INSPECTION_VERSION, 'Unsupported summary schema_version')
    keys = {'schema_version','sources','artifacts','analysis_ready','human_reviewed'}
    if summary: keys |= {'original_recipe_pin','recipe_pin'}
    _object(manifest,keys,'manifest')
    io.require(manifest['analysis_ready'] is False and manifest['human_reviewed'] is False, 'Summary cannot claim scientific acceptance')
    sources = manifest['sources'];_list(sources,'retained sources',1,MAX_SOURCES)
    ids = set();total = 0
    for index, source in enumerate(sources):
        _object(source,{'source_id','path','sha256'},'retained source')
        _text(source['source_id'],'source_id');_text(source['path'],'source path')
        io.require(source['source_id'] not in ids,'Duplicate source_id');ids.add(source['source_id'])
        io.require(source['path'] == _source_name(index,source),'Invalid retained source path')
        io.require(type(source['sha256']) is str and SHA.fullmatch(source['sha256']),'Invalid retained SHA-256')
        payload = _bytes(io.inventory._file(base,source['path']),SOURCE_LIMIT);total+=len(payload)
        io.require(total <= TOTAL_LIMIT and _digest(payload) == source['sha256'],'Retained source pin mismatch')
    artifacts = SUMMARY_ARTIFACTS if summary else {'readings.json'}
    _object(manifest['artifacts'],artifacts,'artifact pins')
    files = {'summary.json'}|artifacts
    if summary: files |= {'recipe.json','recipe.original.json'}
    _closure(base,sources,files)
    for name, pin in manifest['artifacts'].items():
        io.require(type(pin) is dict and pin.get('path') == name,'Invalid artifact pin path');io.check_pin(base,pin)
    if summary:
        for key, name in (('recipe_pin','recipe.json'),('original_recipe_pin','recipe.original.json')):
            io.require(type(manifest[key]) is dict and manifest[key].get('path') == name,'Invalid recipe pin path')
            io.check_pin(base,manifest[key])
        original = _json_bytes(_bytes(base/'recipe.original.json',JSON_LIMIT));_recipe_shape(original)
        recipe = _json_bytes(_bytes(base/'recipe.json',JSON_LIMIT));_recipe_shape(recipe)
        rebased = copy.deepcopy(original)
        rebased['sources'] = [dict(source_id=s['source_id'],path=_source_name(i,s),sha256=s['sha256']) for i,s in enumerate(original['sources'])]
        io.require(recipe == rebased and recipe['sources'] == sources,'Rebased recipe differs from original recipe/source allowlist')
        readings, derived = _derive(recipe,base)
        actual = _json_bytes(_bytes(base/'derived.json',JSON_LIMIT))
        io.require(actual == derived,'Derived statistics differ from source replay')
        for name,payload in _render_artifacts(derived).items():
            io.require(_bytes(base/name,JSON_LIMIT) == payload,'Readable artifact differs from source replay: '+name)
    else:
        io.require(len(sources)==1 and sources[0]['source_id']=='raw','Invalid inspection sources')
        readings = dict(raw=_read_workbook(base/sources[0]['path']))
    actual = _json_bytes(_bytes(base/'readings.json',JSON_LIMIT))
    io.require(actual == readings,'Physical readings differ from source replay')
    return dict(validated=True,schema_version=version,source_count=len(sources),group_count=len(derived['groups']) if summary else 0,
                analysis_ready=False,human_reviewed=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command',required=True)
    for name, argument in (('inspect','source'),('summarize','recipe')):
        child = sub.add_parser(name);child.add_argument(argument);child.add_argument('--out',required=True)
    child = sub.add_parser('validate');child.add_argument('summary')
    args = parser.parse_args(argv)
    try:
        if args.command == 'inspect': result = str(inspect_workbook(args.source,args.out))
        elif args.command == 'summarize': result = str(summarize_recipe(args.recipe,args.out))
        else: result = validate_summary(args.summary)
        print(json.dumps(result,ensure_ascii=False));return 0
    except (ValueError,OSError,DecimalException) as exc:
        print(str(exc),file=sys.stderr);return 1


if __name__ == '__main__':
    sys.exit(main())
