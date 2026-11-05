"""Source-replayed attachment candidates and explicit, read-only crosschecks.

Literal references and declarations are mechanically checked. Local role labels,
context aliases and visual token joins remain reviewer assertions, not scientific
proof. No values are inferred, converted, averaged or written into V1/V2 records.
"""
import argparse
from collections import Counter
import copy
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

import attachment_readers as readers
from candidate_locations import resolve_location
import content_inventory as inventory
from extraction import digest, load, nonempty
import linkage
from supplement_discovery import doi

CONTEXT_FIELDS = ('outcome', 'group', 'timepoint', 'unit') + linkage.STRATA
NUMERIC_FIELDS = ('central', 'plus_minus', 'mean', 'sd', 'se', 'n', 'design_n', 'sampled_n', 'analysed_n')
COUNT_FIELDS = ('n', 'design_n', 'sampled_n', 'analysed_n')
ROLES = ('group_summary', 'central_unknown', 'raw_observation', 'correlation', 'model_statistic', 'loading', 'sequence', 'other')
COVERAGE = ('pending', 'no_target_summary', 'wrong_statistic_for_target', 'candidates_recorded', 'needs_visual_review')
TOKEN = re.compile(r'([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)([A-Za-z]*)\Z')
PRINTED_NUMBER = re.compile(r'[+\-−]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+\-−]?[0-9]+)?')
ROLE_WORDS = {'mean':r'\bmeans?\b', 'se':r'\bSE\b|\bstandard errors?\b', 'sd':r'\bSD\b|\bstandard deviations?\b'}


def target_content_sha256(data):
    """Portable scientific-content pin; only registered source paths are omitted."""
    snapshot = copy.deepcopy(data)
    for source in snapshot.get('sources', []):
        source.pop('path', None)
    encoded = json.dumps(snapshot, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def _object(value, label):
    if not isinstance(value, dict):
        raise ValueError(label+' must be an object')
    return value


def _list(value, label):
    if not isinstance(value, list):
        raise ValueError(label+' must be a list')
    return value


def _text(value, label):
    if not nonempty(value):
        raise ValueError(label+' must be nonempty text')
    return value


def _positive(value, label):
    if type(value) is not int or value < 1:
        raise ValueError(label+' must be a positive integer')
    return value


def _decimal(value):
    if type(value) not in (str, int, float):
        raise ValueError('Numeric value must not be boolean or nonnumeric')
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError('Invalid numeric value') from exc
    if not number.is_finite():
        raise ValueError('Nonfinite numeric value is forbidden')
    return number


def _refs(value, evidence, label, required=True):
    refs = _list(value, label)
    if required and not refs:
        raise ValueError(label+' needs explicit evidence')
    if any(not isinstance(e, str) or e not in evidence for e in refs) or len(set(refs)) != len(refs):
        raise ValueError(label+' contains unknown/duplicate evidence IDs')
    return refs


def _paper(reading_path, reading):
    contents_path = inventory._file(reading_path.parent, reading['contents_path'])
    contents = load(contents_path)
    registry_path = inventory._file(contents_path.parent, contents['registry']['path'])
    registry = load(registry_path)
    asset = next(a for a in registry['assets'] if a['asset_id'] == registry['paper']['article_asset_id'])
    return registry['paper'], asset


def validate_candidate_version(version):
    """Validate explicit artifact/API dispatch without upgrading old versions."""
    if version not in ("1.0", "1.1"):
        raise ValueError("candidate_version must be 1.0 or 1.1")
    return version


def _reading(path, candidate_version="1.0"):
    validate_candidate_version(candidate_version)
    report = readers.validate_readings(path)
    if not report['validated']:
        raise ValueError('B2 source/text/backend replay is not validated')
    data = load(path)
    if data.get('reading_version') != candidate_version:
        raise ValueError('candidate '+candidate_version+' requires reading '+candidate_version+'; explicit version selection required')
    if candidate_version == '1.1':
        contents_path = inventory._file(path.parent, data['contents_path'])
        contents = load(contents_path)
        if contents.get('content_version') != '1.1' or contents.get('integrity_backend') != 'zip-stream@1.0':
            raise ValueError('candidate 1.1 requires strict content 1.1 parent chain; rebuild a new snapshot from original sources')
    return data, report


def init_candidates(readings_path, out, candidate_version="1.0"):
    """Copy only the verified B2 allowlist into a new self-contained sidecar."""
    path = inventory._input(readings_path)
    data, _ = _reading(path, candidate_version)
    paper, article = _paper(path, data)
    out = Path(out).absolute()
    if os.path.lexists(out):
        raise ValueError('Output directory already exists')
    out.parent.mkdir(parents=True, exist_ok=True)
    contents_path = inventory._file(path.parent, data['contents_path'])
    names = ['readings.json'] + ['contents/'+name for name in readers._snapshot_files(contents_path, load(contents_path))]
    with tempfile.TemporaryDirectory(prefix='.supplement-candidates-', dir=out.parent) as temporary:
        folder = Path(temporary)/'candidate-artifact'
        for name in names:
            source = path if name == 'readings.json' else inventory._file(path.parent, name)
            target = folder/'readings'/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        copied = folder/'readings/readings.json'
        if digest(path) != digest(copied):
            raise ValueError('Readings changed during copy')
        result = dict(candidate_version=candidate_version, readings=dict(path='readings/readings.json', sha256=digest(copied)),
                      paper_id=paper['paper_id'], article_sha256=article['sha256'], doi=paper.get('doi'),
                      coverage=[dict(node_id=d['source']['node_id'], status='pending', reason='Coverage has not been assessed.', review=dict(status='unreviewed')) for d in data['documents']],
                      candidates=[], mappings=[])
        target = folder/'candidates.json'
        target.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        validate_candidates(target)
        inventory._publish(folder, out)
    return out/'candidates.json'


def _position(document, ref):
    _object(ref, 'evidence.ref')
    kind = ref.get('kind')
    if kind == 'docx_cell' and document['format'] == 'docx':
        table = _positive(ref.get('table'), 'table')
        row = _positive(ref.get('row'), 'row')
        cell = _positive(ref.get('physical_cell'), 'physical_cell')
        for t in document['tables']:
            if t['table_index'] == table:
                for r in t['rows']:
                    if r['row_index'] == row:
                        for c in r['cells']:
                            if c['cell_index'] == cell:
                                return c['text']
    elif kind == 'docx_block' and document['format'] == 'docx':
        block = _positive(ref.get('body_child_index'), 'body_child_index')
        for b in document['blocks']:
            if b['body_child_index'] == block and b['kind'] == 'paragraph':
                return b['text']
    elif kind == 'pdf' and document['format'] == 'pdf':
        page = _positive(ref.get('page'), 'physical page')
        start = _positive(ref.get('line_start'), 'line_start')
        end = _positive(ref.get('line_end'), 'line_end')
        for p in document['pages']:
            if p['physical_page'] == page and start <= end <= len(p['lines']):
                return '\n'.join(line['text'] for line in p['lines'][start-1:end])
    raise ValueError('Evidence physical position does not exist or has wrong format')


def _evidence(entries, documents, owner=None, candidate_version="1.0", *, resolve_evidence=None):
    evidence = {}
    for item in _list(entries, 'evidence'):
        _object(item, 'evidence entry')
        eid = _text(item.get('evidence_id'), 'evidence_id')
        if eid in evidence:
            raise ValueError('Duplicate evidence_id')
        if item.get('scope') not in ('local', 'cross_object'):
            raise ValueError('Evidence scope must be local or cross_object')
        document = documents.get(_text(item.get('node_id'), 'evidence.node_id'))
        if document is None or document['status'] not in ('read', 'partial'):
            raise ValueError('Evidence needs a successfully read source node')
        if item.get('document_sha256') != document['source']['node_sha256'] or item.get('reading_id') != document['reading_id']:
            raise ValueError('Evidence source SHA/reading identity mismatch')
        if owner is not None and item['scope'] == 'local' and item['node_id'] != owner['node_id']:
            raise ValueError('Local evidence must belong to the candidate document')
        quote = _text(item.get('quote'), 'evidence.quote')
        resolved = (resolve_evidence(document, item.get('ref')) if resolve_evidence else resolve_location('1.1', document, item.get('ref'))) if candidate_version == '1.1' else None
        physical = resolved['text'] if resolved is not None else _position(document, item.get('ref'))
        offsets, start = [], 0
        while True:
            found = physical.find(quote, start)
            if found < 0:
                break
            offsets.append(found); start = found+1
        if not offsets:
            raise ValueError('Literal quote is absent at the exact physical position')
        if 'quote_start' in item:
            selected = item['quote_start']
            if type(selected) is not int or selected not in offsets:
                raise ValueError('quote_start must select an exact physical quote occurrence')
            offsets = [selected]
        # Internal verified coordinates never mutate or trust editable artifact
        # metadata. Numeric boundaries use the full physical source, not quote.
        evidence[eid] = dict(item, _physical_text=physical, _quote_offsets=offsets,
                             _position_key=(item['node_id'], item['reading_id'], json.dumps(item['ref'], sort_keys=True)))
        if resolved is not None:
            evidence[eid].update(_numeric_eligible=resolved['numeric_eligible'],
                                 _source_kind=resolved['source_kind'], _tabular=resolved['tabular'],
                                 _worksheet=resolved.get('worksheet'),
                                 _physical_context=resolved['physical_context'])
    if candidate_version == '1.1' and owner is not None:
        worksheets = {entry['_worksheet'] for entry in evidence.values()
                      if entry['scope'] == 'local' and entry['_worksheet'] is not None}
        if len(worksheets) > 1:
            raise ValueError('Local evidence must belong to one worksheet; declare other worksheet context cross_object')
    return evidence


def _token(field, evidence, candidate_version="1.0"):
    token = _object(field.get('token'), 'reported numeric token')
    text = _text(token.get('text'), 'token.text')
    fragments = _list(token.get('fragments'), 'token.fragments')
    if not fragments:
        raise ValueError('Token requires exact literal fragments')
    pieces, selections = [], {}
    for fragment in fragments:
        _object(fragment, 'token fragment')
        eid = fragment.get('evidence_id')
        if not isinstance(eid, str) or eid not in evidence or eid not in field['evidence']:
            raise ValueError('Token fragment requires field evidence')
        if evidence[eid]['scope'] != 'local':
            raise ValueError('Numeric token fragments must come from the candidate local object')
        quote = evidence[eid]['quote']
        start, end = fragment.get('start'), fragment.get('end')
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(quote):
            raise ValueError('Token fragment character range invalid')
        verified = evidence[eid]
        if candidate_version == '1.1' and not verified['_numeric_eligible']:
            raise ValueError('Numeric token requires a numeric-eligible actual physical cell/storage type')
        offsets = verified.get('_quote_offsets')
        if not isinstance(offsets, list) or len(offsets) != 1:
            raise ValueError('Numeric quote location is ambiguous; supply explicit quote_start')
        position = verified.get('_position_key')
        source = verified.get('_physical_text')
        if position is None or not isinstance(source, str):
            raise ValueError('Numeric token requires a verified physical source position')
        group = selections.setdefault(position, dict(source=source, ranges=[]))
        group['ranges'].append((offsets[0]+start, offsets[0]+end))
        pieces.append(quote[start:end])
    # A printed lexeme intersected by selected fragments must be covered in
    # full, including exponent/sign. Adjacent fragments may jointly cover one
    # lexeme; reviewed cross-line fragments such as 0. + 10 remain literal.
    for group in selections.values():
        source, ranges = group['source'], sorted(group['ranges'])
        for match in PRINTED_NUMBER.finditer(source):
            begin, stop = match.span()
            if source[begin] == '-' and source[:begin].endswith('+/'):
                begin += 1  # ASCII +/- is a printed separator, not a sign.
            if not any(a < stop and b > begin for a, b in ranges):
                continue
            covered = begin
            for a, b in ranges:
                if a <= covered < b:
                    covered = b
            if covered < stop:
                raise ValueError('Token fragments crop a numeric lexeme in the actual physical source')
    if candidate_version == '1.1' and any(evidence[f['evidence_id']]['_tabular'] for f in fragments):
        if len(selections) != 1:
            raise ValueError('A tabular scalar cannot join different physical cells')
        group = next(iter(selections.values()))
        if len(list(PRINTED_NUMBER.finditer(group['source']))) != 1:
            raise ValueError('A tabular scalar cannot join different numeric lexemes')
        if text != group['source']:
            raise ValueError('A tabular scalar must retain the exact complete physical numeric lexeme')
    if ''.join(pieces) != text:
        raise ValueError('Token differs from exact literal fragment concatenation')
    if len(fragments) > 1:
        _text(token.get('join_reason'), 'Manual visual-confirmed join reason')
        review = _object(token.get('visual_review'), 'token.visual_review')
        linkage.checked_review(review, 'token visual join')
        if review['status'] == 'unreviewed':
            raise ValueError('Split token joins require actual visual review')
        _text(review.get('reason'), 'visual join review reason')
    match = TOKEN.fullmatch(text)
    if match is None or _decimal(match[1]) != _decimal(field['value']):
        raise ValueError('Numeric value differs from printed token; no whitespace normalization')
    return _decimal(field['value'])


def _candidate(candidate, documents, candidate_version="1.0", *, resolve_evidence=None):
    _object(candidate, 'candidate')
    _text(candidate.get('candidate_id'), 'candidate_id')
    document = documents.get(_text(candidate.get('node_id'), 'candidate.node_id'))
    if document is None or candidate.get('document_sha256') != document['source']['node_sha256'] or candidate.get('reading_id') != document['reading_id']:
        raise ValueError('Candidate source identity mismatch')
    if candidate.get('role') not in ROLES or candidate.get('summary_kind') not in ('mean', 'median', 'unknown') or candidate.get('dispersion_kind') not in ('SD', 'SE', 'CI', 'unknown', 'none'):
        raise ValueError('Invalid candidate statistical role declaration')
    _text(candidate.get('raw_text'), 'raw_text')
    linkage.checked_review(candidate.get('review'), 'candidate')
    evidence = _evidence(candidate.get('evidence'), documents, candidate, candidate_version, resolve_evidence=resolve_evidence)
    if not evidence:
        raise ValueError('Candidate requires source evidence')
    fields = _object(candidate.get('fields'), 'candidate.fields')
    if set(fields) != set(CONTEXT_FIELDS + NUMERIC_FIELDS):
        raise ValueError('Candidate fields must contain exactly the declared context/statistic fields')
    for key in CONTEXT_FIELDS + NUMERIC_FIELDS:
        field = _object(fields.get(key), 'candidate.fields.'+key)
        if field.get('status') not in ('reported', 'not_reported', 'unclear'):
            raise ValueError('Invalid field status: '+key)
        _text(field.get('reason'), 'field reason')
        _refs(field.get('evidence'), evidence, key+'.evidence', field['status'] == 'reported')
        if field['status'] != 'reported':
            if field.get('value') is not None:
                raise ValueError('Unreported field must have null value')
            continue
        if key in CONTEXT_FIELDS:
            _text(field.get('value'), key+'.value')
            continue
        if candidate_version == '1.1':
            origins = [owner['value_origin'] for owner in (candidate, field) if 'value_origin' in owner]
            if not origins or any(origin not in ('author_direct', 'digitized_estimate', 'researcher_interpretation') for origin in origins) or len(set(origins)) != 1:
                raise ValueError('candidate 1.1 reported numeric requires explicit consistent canonical value_origin')
        value = _token(field, evidence, candidate_version)
        if key in COUNT_FIELDS:
            if value <= 0 or value != value.to_integral_value():
                raise ValueError('Counts require positive integers')
            _text(field.get('count_unit'), key+'.count_unit')
            _text(field.get('scope'), key+'.scope')
        if key in ('sd', 'se', 'plus_minus') and value < 0:
            raise ValueError('Printed dispersion must be nonnegative')
        if key in ROLE_WORDS:
            if candidate['role'] != 'group_summary' or candidate['summary_kind'] != 'mean':
                raise ValueError('Only explicitly declared group means accept mean/SD/SE')
            if key in ('sd', 'se') and candidate['dispersion_kind'] != key.upper():
                raise ValueError('Unknown/different dispersion cannot be assigned SD/SE')
            refs = _refs(field.get('role_evidence'), evidence, key+'.role_evidence')
            if not any(evidence[e]['scope'] == 'local' and re.search(ROLE_WORDS[key], evidence[e]['quote'], re.I) for e in refs):
                raise ValueError('Typed statistic needs direct local explicit role words; declaration still needs review')
        if candidate_version == '1.1' and key in ('mean', 'sd', 'se', 'analysed_n', 'n'):
            if candidate['role'] != 'group_summary':
                raise ValueError('Group summary statistics/counts require declared group_summary role')
            refs = _refs(field.get('role_evidence'), evidence, key+'.role_evidence')
            pattern = ROLE_WORDS.get(key, r'\banalys(?:ed|is)\s*(?:n|sample|replicat)|\bn\b|\bsample size\b')
            numeric_sheets = {evidence[f['evidence_id']].get('_worksheet') for f in field['token']['fragments']}
            if not any(evidence[e]['scope'] == 'local' and evidence[e].get('_worksheet') in numeric_sheets and re.search(pattern, evidence[e]['quote'], re.I) for e in refs):
                raise ValueError('Typed statistic/count needs direct local role evidence on the same worksheet')
    if candidate['role'] == 'central_unknown' and candidate['summary_kind'] != 'unknown':
        raise ValueError('central_unknown cannot claim a mean identity')
    for typed, printed in (('mean', 'central'), ('sd', 'plus_minus'), ('se', 'plus_minus')):
        a, b = fields[typed], fields[printed]
        if a['status'] == b['status'] == 'reported' and _decimal(a['value']) != _decimal(b['value']):
            raise ValueError('Typed statistic contradicts its independently retained printed central/± value')
    n, analysed = fields['n'], fields['analysed_n']
    for key in ('value', 'status'):
        if n.get(key) != analysed.get(key):
            raise ValueError('n may only copy analysed_n value/status')
    if n['status'] == 'reported' and any(n.get(key) != analysed.get(key) for key in ('count_unit', 'scope')):
        raise ValueError('n may only copy analysed_n count unit/scope')
    return evidence


def validate_candidates(path):
    """Replay B2 plus exact physical quotes/tokens; do not assert semantic truth."""
    path = inventory._input(path)
    data = load(path)
    _object(data, 'candidate artifact')
    version = data.get('candidate_version')
    if version in ('local-file-readings/1','local-file-readings/2'):
        import local_candidates
        return local_candidates.validate_candidates(path)
    validate_candidate_version(version)
    pin = _object(data.get('readings'), 'readings')
    if pin.get('path') != 'readings/readings.json':
        raise ValueError('Candidates require portable readings/readings.json')
    reading_path = inventory._file(path.parent, pin['path'])
    if pin.get('sha256') != digest(reading_path):
        raise ValueError('Readings SHA-256 mismatch')
    reading, reading_report = _reading(reading_path, version)
    paper, article = _paper(reading_path, reading)
    if data.get('paper_id') != paper['paper_id'] or data.get('article_sha256') != article['sha256'] or data.get('doi') != paper.get('doi'):
        raise ValueError('Candidate paper/article SHA/DOI differs from source registry')
    documents = {d['source']['node_id']:d for d in reading['documents']}
    coverage = _list(data.get('coverage'), 'coverage')
    seen = set()
    for item in coverage:
        _object(item, 'coverage item')
        node = item.get('node_id')
        if not isinstance(node, str) or node not in documents or node in seen or item.get('status') not in COVERAGE:
            raise ValueError('Coverage must explicitly cover each B2 node once')
        seen.add(node)
        _text(item.get('reason'), 'coverage reason')
        linkage.checked_review(item.get('review'), 'coverage')
        if 'evidence' in item:
            _evidence(item['evidence'], documents, candidate_version=version)
    if seen != set(documents):
        raise ValueError('Missing B2 node coverage')
    by_id, evidence_by_id = {}, {}
    for candidate in _list(data.get('candidates'), 'candidates'):
        evidence = _candidate(candidate, documents, version)
        cid = candidate['candidate_id']
        if cid in by_id:
            raise ValueError('Duplicate candidate_id')
        by_id[cid] = candidate; evidence_by_id[cid] = evidence
    ids = set()
    for mapping in _list(data.get('mappings'), 'mappings'):
        _object(mapping, 'mapping')
        mid = _text(mapping.get('mapping_id'), 'mapping_id')
        if mid in ids:
            raise ValueError('Duplicate mapping_id')
        ids.add(mid)
        cid = _text(mapping.get('candidate_id'), 'mapping.candidate_id')
        if cid not in by_id:
            raise ValueError('Mapping candidate_id does not exist')
        if mapping.get('status') not in ('linked', 'unresolved', 'excluded'):
            raise ValueError('Mapping requires explicit disposition')
        _text(mapping.get('reason'), 'mapping.reason')
        linkage.checked_review(mapping.get('review'), 'mapping')
        _refs(mapping.get('evidence'), evidence_by_id[cid], 'mapping.evidence')
        if mapping['status'] != 'linked':
            if mapping.get('observation_id') is not None:
                raise ValueError('Nonlinked mapping must have null observation_id')
        else:
            for key in ('observation_id', 'expected_group_id', 'source_id', 'target_content_sha256'):
                _text(mapping.get(key), 'linked mapping.'+key)
            _object(mapping.get('context'), 'linked mapping.context')
    result = dict(validated=True, analysis_ready=False, data=data, readings_report=reading_report,
                  semantic_validation='not_performed; role/context/visual assertions require review')
    if version == '1.1':
        result.update(candidate_version=version, reading_version=reading['reading_version'],
                      source_integrity='content1.1/zip-stream@1.0',
                      reading_scope=[dict(node_id=node, format=d['format'], status=d['status'],
                                          scope=d['scope'], warnings=d['warnings']) for node,d in documents.items()],
                      candidate_roles=[dict(candidate_id=c['candidate_id'], role=c['role'],
                                            summary_kind=c['summary_kind'], dispersion_kind=c['dispersion_kind'],
                                            review=c['review']) for c in data['candidates']],
                      remaining_review='Formula/cache/styles are not interpreted; roles, headers, units, counts and applicability require source review. No automatic aggregation.')
    return result


def _alias(mapping, key, evidence):
    alias = _object(mapping.get('aliases', {}), 'mapping.aliases').get(key)
    if alias is None:
        return False
    _object(alias, 'alias')
    _text(alias.get('reason'), 'alias reason')
    _refs(alias.get('evidence'), evidence, 'alias evidence')
    return True


def _bind(data, candidate, mapping, assessment):
    old = assessment['extraction']
    if mapping['target_content_sha256'] != target_content_sha256(old):
        raise ValueError('Mapping target scientific-content SHA-256 mismatch')
    observations = {o['observation_id']:o for o in old['observations']}
    obs = observations.get(mapping['observation_id'])
    if obs is None:
        raise ValueError('Unknown mapped observation_id')
    study = next(s for s in old['studies'] if s['study_id'] == obs['study_id'])
    source = next((s for s in old['sources'] if s['source_id'] == mapping['source_id']), None)
    if source is None or mapping['source_id'] not in study['source_ids'] or source['sha256'] != data['article_sha256']:
        raise ValueError('Candidate article must be bound to the mapped study source SHA-256')
    if source.get('doi') and doi(source['doi']) != doi(data.get('doi')):
        raise ValueError('Mapped source DOI differs from candidate paper DOI')
    for key in ('doi', 'paper_id'):
        f = study.get('fields', {}).get(key, {})
        expected = study.get(key, f.get('value'))
        if expected is not None and (doi(expected) != doi(data.get(key)) if key == 'doi' else expected != data.get(key)):
            raise ValueError('Mapped study '+key+' differs from candidate paper')
    if mapping['expected_group_id'] != obs['group_id']:
        raise ValueError('Mapped expected_group_id disagrees with observation')
    context = mapping['context']; fields = obs['fields']; new = candidate['fields']
    for key in ('study_id', 'comparison_id', 'timepoint_id'):
        if context.get(key) != obs[key]:
            raise ValueError('Mapping '+key+' disagrees with observation')
    unresolved = []
    for key in ('outcome', 'group', 'timepoint', 'unit'):
        if key not in context or isinstance(context[key], bool) or context[key] != fields.get(key, {}).get('value'):
            raise ValueError('Mapping context '+key+' disagrees with observation')
        a, b = new[key], fields.get(key, {})
        if a['status'] == b.get('status') == 'reported':
            if a['value'] != b['value']:
                if key != 'outcome' or not _alias(mapping, key, {e['evidence_id']:e for e in candidate['evidence']}):
                    raise ValueError('Known candidate/observation '+key+' differs; no automatic identity or conversion')
        else:
            unresolved.append(key+' is unresolved')
    strata = _object(context.get('fields', {}), 'context.fields')
    common = _object(context.get('study_fields', {}), 'context.study_fields')
    for assertion, target, label in ((strata, fields, 'observation'), (common, study['fields'], 'study')):
        for key in linkage.STRATA:
            field = target.get(key, {})
            if field.get('status') == 'reported' and key not in assertion:
                raise ValueError('Mapping must explicitly assert reported '+label+' '+key)
            if key in assertion and (isinstance(assertion[key], bool) or assertion[key] != field.get('value')):
                raise ValueError('Mapping '+label+' '+key+' disagrees')
    for key in linkage.STRATA:
        a, b, c = new[key], fields.get(key, {}), study['fields'].get(key, {})
        for oldfield in (b, c):
            if a['status'] == oldfield.get('status') == 'reported' and a['value'] != oldfield['value']:
                raise ValueError('Known candidate/target '+key+' differs')
        if b.get('status') == c.get('status') == 'reported' and b['value'] != c['value'] and not nonempty(context.get('strata_difference_reason')):
            raise ValueError('Different study/observation strata require explicit reason')
        old_known = b.get('status') == 'reported' or c.get('status') == 'reported'
        if (old_known and a['status'] != 'reported') or (a['status'] == 'reported' and not old_known):
            unresolved.append(key+' is unresolved on one side')
    if candidate['role'] not in ('group_summary', 'central_unknown'):
        raise ValueError('Non-group statistic cannot link to a group-summary comparison')
    return obs, unresolved


def _check(cid, mapping, kind, target_id, key, left, right, incompatible=None):
    a, b = left.get('value'), right.get('value')
    result, reason, delta = None, None, None
    if incompatible:
        result, reason = 'incomparable', incompatible
    elif key in ('mean', 'sd', 'se') and left.get('status') == 'unclear':
        result, reason = 'incomparable', 'Candidate statistical identity is unresolved'
    elif left.get('status') != 'reported' or right.get('status') not in ('reported', 'estimated') or a is None or b is None:
        result, reason = 'missing', 'One or both values are not reported; inputs retained'
    elif key in COUNT_FIELDS and any(left.get(k) != right.get(k) for k in ('count_unit', 'scope')):
        result, reason = 'incomparable', 'Count tier unit/scope differs or is absent'
    elif key in NUMERIC_FIELDS:
        difference = _decimal(a)-_decimal(b)
        result = 'equal' if difference == 0 else 'different'
        delta = str(difference)
        reason = 'Exact Decimal comparison; no tolerance or conversion'
    else:
        result = 'equal' if a == b else 'different'
        reason = 'Exact declared-value comparison'
    return dict(candidate_id=cid, mapping_id=mapping['mapping_id'], target_kind=kind, target_id=target_id,
                field=key, left_value=a, left_status=left.get('status'), right_value=b, right_status=right.get('status'),
                left_count_unit=left.get('count_unit'), right_count_unit=right.get('count_unit'),
                left_scope=left.get('scope'), right_scope=right.get('scope'), result=result, reason=reason, delta=delta)


def compare_candidates(path, linkage_path):
    """Recompute sidecar checks against current assessed V1/V2 sources, read-only."""
    path = inventory._input(path); link_path = inventory._input(linkage_path)
    report = validate_candidates(path); data = report['data']
    assessment = linkage.assess(load(link_path), link_path.parent)
    if data['candidate_version'] in ('local-file-readings/1','local-file-readings/2'):
        import local_candidates
        local_candidates.check_target(report, assessment)
    by_id = {c['candidate_id']:c for c in data['candidates']}
    checks, unlinked, warnings, linked = [], [], list(assessment['warnings']), []
    for mapping in data['mappings']:
        if mapping['status'] != 'linked':
            unlinked.append(dict(mapping_id=mapping['mapping_id'], candidate_id=mapping['candidate_id'], status=mapping['status'], reason=mapping['reason']))
            continue
        candidate = by_id[mapping['candidate_id']]
        obs, unknown = _bind(data, candidate, mapping, assessment)
        linked.append((candidate['candidate_id'], obs['observation_id']))
        common_reason = '; '.join(unknown) if unknown else None
        for key in ('mean', 'sd', 'se', 'design_n', 'sampled_n', 'analysed_n', 'n', 'unit', 'central', 'plus_minus'):
            left = candidate['fields'][key]; right = obs['fields'].get(key, {})
            incompatible = common_reason
            if key in ('central', 'plus_minus'):
                incompatible = 'Printed central/± retained separately; no automatic mean/SD/SE assignment'
            elif key in ('mean', 'sd', 'se') and candidate['role'] == 'central_unknown':
                incompatible = 'Candidate central/± statistical identity is unknown'
            checks.append(_check(candidate['candidate_id'], mapping, 'reported_observation', obs['observation_id'], key, left, right, incompatible))
        fid, gid = mapping.get('figure_id'), mapping.get('figure_group_id')
        if fid is not None or gid is not None:
            estimate = next((e for e in assessment['linked_estimates'] if e['figure_id'] == fid and e['figure_group_id'] == gid and e['observation_id'] == obs['observation_id']), None)
            if estimate is None:
                raise ValueError('Figure mapping must bind an assessed figure group linked to the same observation')
            figure = next(f for f in assessment['figures'] if f['record']['figure_id'] == fid)
            figure_reason = common_reason
            if figure['config']['target'].get('unit') is None:
                figure_reason = '; '.join(filter(None, (common_reason, 'Figure unit is unresolved; no automatic unit assignment')))
            reason = figure_reason
            if candidate['role'] != 'group_summary' or candidate['summary_kind'] != 'mean':
                reason = '; '.join(filter(None, (figure_reason, 'Candidate mean identity is unresolved')))
            checks.append(_check(candidate['candidate_id'], mapping, 'digitized_estimate', fid+'/'+gid, 'mean', candidate['fields']['mean'],dict(value=estimate['mean_estimate'], status='estimated' if estimate['mean_estimate'] is not None else 'not_reported'), reason))
            # Preserve separately estimated endpoints; never average asymmetrical errors.
            for stat in ('sd', 'se'):
                for side in ('lower', 'upper'):
                    value = estimate.get(side+'_error_estimate')
                    right = dict(value=value, status='estimated' if value is not None else 'not_reported')
                    mismatch = figure_reason or 'Figure error role/endpoint is unresolved; no SD/SE conversion'
                    if (estimate.get('error_type') == stat.upper() and right['value'] is not None
                            and estimate.get(side+'_endpoint_status') == 'visible'):
                        mismatch = figure_reason
                    row = _check(candidate['candidate_id'], mapping, 'digitized_estimate', fid+'/'+gid, stat, candidate['fields'][stat],right,mismatch)
                    row.update(field=stat+'_'+side, error_type=estimate.get('error_type'),
                               endpoint_status=estimate.get(side+'_endpoint_status'),
                               right_endpoint_value=estimate.get(side+'_endpoint_estimate'))
                    checks.append(row)
    disposed = {m['candidate_id'] for m in data['mappings']}
    for candidate in data['candidates']:
        if candidate['candidate_id'] not in disposed:
            unlinked.append(dict(mapping_id=None, candidate_id=candidate['candidate_id'], status='unresolved',
                                 reason='No explicit mapping disposition supplied; manual association review required',
                                 disposition_origin='derived_missing_disposition'))
    for (cid, oid), count in Counter(linked).items():
        if count > 1:
            warnings.append(cid+'/'+oid+': multiple explicit mappings; no merging or independent replication inferred')
    return dict(crosscheck_version='1.0', candidate_sha256=digest(path), linkage_sha256=digest(link_path),
                extraction_sha256=digest(assessment['extraction_path']), target_content_sha256=target_content_sha256(assessment['extraction']),
                checks=checks, unlinked=unlinked, warnings=warnings, analysis_ready=False,
                semantic_validation='not_performed; literal replay does not prove statistical roles or aliases')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init');init.add_argument('readings');init.add_argument('--out', required=True);init.add_argument('--candidate-version', choices=('1.0','1.1'), default='1.0')
    validate = sub.add_parser('validate');validate.add_argument('artifact')
    compare = sub.add_parser('compare');compare.add_argument('artifact');compare.add_argument('--linkage', required=True);compare.add_argument('--out', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'init':
            print(init_candidates(args.readings, args.out, candidate_version=args.candidate_version))
        elif args.command == 'validate':
            report = validate_candidates(args.artifact)
            print(json.dumps({k:v for k,v in report.items() if k != 'data'}, indent=2))
        else:
            out = Path(args.out).absolute()
            if os.path.lexists(out):
                raise ValueError('Output directory already exists')
            report = compare_candidates(args.artifact, args.linkage)
            out.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.candidate-crosscheck-', dir=out.parent) as temporary:
                folder = Path(temporary)/'report';folder.mkdir()
                (folder/'crosscheck.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
                inventory._publish(folder, out)
            print(out/'crosscheck.json')
    except (ValueError, OSError, KeyError, StopIteration, TypeError) as exc:
        parser.exit(1, 'Error: '+str(exc)+'\n')


if __name__ == '__main__':
    main()
