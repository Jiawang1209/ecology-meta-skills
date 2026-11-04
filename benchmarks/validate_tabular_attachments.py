"""Build/recompute portable raw-format CSV/TSV/XLSX benchmarks, offline.

This is an internally replayed format package, not strict B2 provenance,
authenticated HTTP, scientific classification, or a human reference standard.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/ecology-meta-extraction/scripts'
sys.path.insert(0, str(SCRIPTS))
import candidate_locations
import content_inventory
import delimited_reader
import xlsx_reader

MAX_JSON = 256*1024*1024
MAX_EVIDENCE_BYTES = 32*1024*1024
SHA = re.compile(r'[0-9a-f]{64}\Z')
CASE_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z')


def canonical(value):
    """Type-sensitive comparison: Python's True == 1 must not validate JSON."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keys(value, expected, label):
    require(type(value) is dict and set(value) == set(expected), 'Invalid '+label+' keys/type')


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON object key')
        result[key] = value
    return result


def load(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_JSON, 'Invalid JSON file')
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_pairs,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('Invalid JSON') from exc


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def safe_path(root, name):
    require(type(name) is str and bool(name) and '\\' not in name and '\x00' not in name, 'Invalid relative path')
    parts = PurePosixPath(name)
    require(not parts.is_absolute() and all(p not in ('', '.', '..') for p in name.split('/')), 'Unsafe relative path')
    root = Path(root)
    # Inspect the lexical chain: resolving first would hide symlink traversal.
    for candidate in (root, *root.parents):
        require(not candidate.is_symlink(), 'Symlink ancestor is forbidden')
    path = root
    for part in parts.parts:
        path = path/part
        require(not path.is_symlink(), 'Symlink path is forbidden')
    require(path.is_file(), 'Input must be a regular file')
    return path


def pin(path, name):
    return dict(path=name, bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def check_pin(root, entry, *, maximum=MAX_EVIDENCE_BYTES):
    keys(entry, ('path', 'sha256', 'bytes'), 'file pin')
    require(type(entry['bytes']) is int and 0 <= entry['bytes'] <= maximum, 'Invalid file byte count')
    require(type(entry['sha256']) is str and SHA.fullmatch(entry['sha256']) is not None, 'Invalid SHA-256')
    path = safe_path(root, entry['path'])
    require(path.stat().st_size == entry['bytes'], 'Source size changed')
    require(canonical(pin(path, entry['path'])) == canonical(entry), 'Source SHA changed')
    return path


def validate_manifest(manifest, root):
    keys(manifest, ('manifest_version', 'scope', 'cases', 'evidence'), 'manifest')
    require(manifest['manifest_version'] == '1.0' and type(manifest['manifest_version']) is str, 'Unknown manifest version')
    require(manifest['scope'] == 'raw_format', 'Only raw_format scope is supported')
    require(type(manifest['cases']) is list and 0 < len(manifest['cases']) <= 100, 'Invalid cases')
    require(type(manifest['evidence']) is list and len(manifest['evidence']) <= 100, 'Invalid evidence')
    ids = set(); paths = set()
    for case in manifest['cases']:
        keys(case, ('id', 'format', 'classification', 'source', 'reader_options', 'reader_limits',
                    'targets', 'paper_doi', 'scientific_role'), 'case')
        id = case['id']; format = case['format']
        require(type(id) is str and CASE_ID.fullmatch(id) is not None and id.casefold() not in ids, 'Invalid/duplicate case id')
        ids.add(id.casefold())
        require(type(format) is str and format in ('csv', 'tsv', 'xlsx'), 'Unsupported format')
        require(case['classification'] in ('real_format', 'synthetic'), 'Unknown format classification')
        require(case['paper_doi'] is None or (type(case['paper_doi']) is str and case['paper_doi'].startswith('10.')), 'Invalid declared paper DOI')
        require(type(case['scientific_role']) is str and 0 < len(case['scientific_role']) <= 2000, 'Invalid declared role')
        if case['classification'] == 'real_format':
            require(case['paper_doi'] is not None, 'Real-format case requires a declared paper DOI')
        module = xlsx_reader if format == 'xlsx' else delimited_reader
        limits = module.reader_limits(case['reader_limits'], snapshot=True)
        if format == 'xlsx':
            options = module.reader_options(case['reader_options'], snapshot=True)
        else:
            keys(case['reader_options'], ('encoding', 'delimiter'), 'reader options')
            options = module.reader_options(format, case['reader_options'])
        require(canonical(options) == canonical(case['reader_options']) and canonical(limits) == canonical(case['reader_limits']), 'Reader configuration differs')
        check_pin(root, case['source'], maximum=limits['max_bytes'])
        require(case['source']['path'] not in paths, 'Duplicate input path')
        paths.add(case['source']['path'])
        require(type(case['targets']) is list and 0 < len(case['targets']) <= 1000, 'Invalid targets')
        targets = set()
        for target in case['targets']:
            require(type(target) is dict, 'Invalid target')
            if format == 'xlsx':
                keys(target, ('kind', 'sheet_id', 'cell', 'value_source'), 'XLSX target')
                require(target['kind'] == 'xlsx_cell' and type(target['sheet_id']) is str and bool(target['sheet_id']), 'Invalid sheet identity')
                require(type(target['cell']) is str, 'Invalid cell address')
                xlsx_reader._address(target['cell'])
                require(target['value_source'] in ('stored_numeric', 'resolved_text', 'formula', 'cached_value', 'absent'), 'Unknown value source')
            else:
                keys(target, ('kind', 'record', 'physical_cell'), 'delimited target')
                require(target['kind'] == 'delimited_cell', 'Wrong target kind')
                candidate_locations._positive(target['record']); candidate_locations._positive(target['physical_cell'])
            token = canonical(target)
            require(token not in targets, 'Duplicate target'); targets.add(token)
    for entry in manifest['evidence']:
        check_pin(root, entry)
        require(entry['path'] not in paths, 'Duplicate evidence/input path'); paths.add(entry['path'])


def target_value(document, ref):
    if ref.get('value_source') == 'absent':
        sheet = next((s for s in document['sheets'] if s['sheet_id'] == ref['sheet_id']), None)
        require(sheet is not None, 'Absent target sheet does not exist')
        require(not any(c['cell'] == ref['cell'] for r in sheet['rows'] for c in r['cells']), 'Absent target actually exists')
        return dict(ref=ref, presence='absent', text=None, numeric_eligible=False,
                    sheet_id=sheet['sheet_id'], sheet_name=sheet['name'], sheet_part=sheet['part'])
    return dict(ref=ref, presence='present', **candidate_locations.resolve_location('1.1', document, ref))


def read_case(case, root):
    path = check_pin(root, case['source'], maximum=case['reader_limits']['max_bytes'])
    before = pin(path, case['source']['path'])
    if case['format'] == 'xlsx':
        document = xlsx_reader.read_xlsx(path, options=case['reader_options'], limits=case['reader_limits'])
    else:
        document = delimited_reader.read_delimited(path, options=case['reader_options'], limits=case['reader_limits'], format=case['format'])
    require(canonical(before) == canonical(pin(path, case['source']['path'])), 'Source modified during reading')
    require(document.get('complete') is True and document.get('status') in ('read', 'partial'), 'Reader did not complete declared scope')
    result = dict(id=case['id'], format=case['format'], classification=case['classification'],
                  declared_paper_doi=case['paper_doi'], declared_scientific_role=case['scientific_role'],
                  source=case['source'], backend=document['backend'], status=document['status'],
                  scope=document['scope'], warnings=document['warnings'],
                  targets=[target_value(document, ref) for ref in case['targets']])
    if case['format'] == 'xlsx':
        sheets = document['sheets']
        cells = [c for s in sheets for r in s['rows'] for c in r['cells']]
        result.update(sheet_count=len(sheets), cell_count=len(cells),
                      sheet_identities=[{key:s[key] for key in ('sheet_id','name','part','relationship_id','state')} for s in sheets],
                      formula_count=sum(c['formula'] is not None for c in cells),
                      date_formatted_cells=sum(c['style']['date_format'] for c in cells),
                      merge_count=sum(len(s['merges']) for s in sheets),
                      hidden_sheet_count=sum(s['state'] != 'visible' for s in sheets),
                      unread_parts=document['unread_parts'])
    else:
        records = document['records']; cells = [c for r in records for c in r['cells']]
        result.update(record_count=len(records), cell_count=len(cells),
                      physical_line_count=max((r['physical_line_end'] for r in records), default=0),
                      first_record_cells=len(records[0]['cells']) if records else 0,
                      quoted_multiline_records=sum(r['physical_line_end'] > r['physical_line_start'] for r in records),
                      quoted_delimiter_cells=sum(c['quoted'] and case['reader_options']['delimiter'] in c['text'] for c in cells))
    return document, result


def summary(cases):
    real = {c['format'] for c in cases if c['classification'] == 'real_format'}
    return dict(benchmark_version='1.0', scope='raw_format', analysis_ready=False, human_gold=False,
                source_authentication=False, strict_b2_self_contained=False,
                classification_basis='input declaration; not inferred or independently authenticated',
                verification='source pins plus full reader and derived-report recomputation; no HTTP performed',
                limits='Raw format only. No primary-summary semantics, scientific accuracy, independence or analysis n validation. Historical receipts and safe relationship evidence are retained declarations, not HTTP authentication. Mutable package pins require an externally trusted bundle SHA to authenticate a particular package.',
                gates=dict(raw_format_replay='passed', real_csv_xlsx_format_workflow='passed' if {'csv','xlsx'} <= real else 'pending',
                           primary_typed_summary='pending', H='pending_human'), cases=cases)


def _bundle_files(folder):
    result = []
    for path in sorted(folder.rglob('*')):
        require(not path.is_symlink(), 'Symlink in bundle')
        if path.is_file() and path.name != 'bundle.json':
            result.append(pin(path, path.relative_to(folder).as_posix()))
        else:
            require(path.is_dir() or path == folder/'bundle.json', 'Nonregular bundle entry')
    return result


def bundle_sha256(folder):
    """External anchor for the complete file set, including mutable inventory."""
    folder = Path(folder)
    records = _bundle_files(folder)+[pin(safe_path(folder, 'bundle.json'), 'bundle.json')]
    return hashlib.sha256(canonical(sorted(records, key=lambda p:p['path'])).encode()).hexdigest()


def run_benchmark(manifest_path, out):
    manifest_path = Path(manifest_path).absolute(); out = Path(out).absolute()
    require(not out.exists() and not out.is_symlink(), 'Output already exists')
    for parent in out.parents:
        require(not parent.is_symlink() and (not parent.exists() or parent.is_dir()), 'Invalid output ancestor')
    manifest = load(manifest_path); root = manifest_path.parent
    validate_manifest(manifest, root)
    # Validate all data before publishing any output. Sources are rechecked after copy.
    for case in manifest['cases']:
        read_case(case, root)
    normalized = copy.deepcopy(manifest)
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.tabular-', dir=out.parent))
    try:
        for original, case in zip(manifest['cases'], normalized['cases']):
            source = check_pin(root, original['source'], maximum=original['reader_limits']['max_bytes'])
            target = 'sources/'+case['id']+'.'+case['format']
            (stage/target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, stage/target)
            case['source'] = dict(original['source'], path=target)
            check_pin(stage, case['source'], maximum=case['reader_limits']['max_bytes'])
        for index, (original, entry) in enumerate(zip(manifest['evidence'], normalized['evidence'])):
            suffix = Path(original['path']).suffix
            require(re.fullmatch(r'\.[A-Za-z0-9]{1,12}', suffix) is not None, 'Evidence requires safe extension')
            target = 'evidence/'+str(index).zfill(4)+suffix
            (stage/target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(check_pin(root, original), stage/target)
            entry['path'] = target; check_pin(stage, entry)
        # Derive from the copied bytes, never trust initial read results after copy.
        reports = []
        for case in normalized['cases']:
            document, report = read_case(case, stage)
            write(stage/'readings'/ (case['id']+'.json'), document); reports.append(report)
        write(stage/'manifest.json', normalized); write(stage/'summary.json', summary(reports))
        write(stage/'bundle.json', dict(bundle_version='1.0', files=_bundle_files(stage)))
        validate_bundle(stage)
        # Reject changes to original files during copy/replay, as well as changes
        # before reading. Input manifests and all evidence remain read-only.
        require(canonical(load(manifest_path)) == canonical(manifest), 'Input manifest changed during build')
        validate_manifest(manifest, root)
        require(not out.exists() and not out.is_symlink(), 'Output appeared during build')
        content_inventory._publish(stage, out)
    finally:
        if stage.exists(): shutil.rmtree(stage)
    return out/'summary.json'


def validate_bundle(folder, *, expected_sha256=None):
    folder = Path(folder).absolute()
    inventory = load(safe_path(folder, 'bundle.json'))
    keys(inventory, ('bundle_version', 'files'), 'bundle')
    require(inventory['bundle_version'] == '1.0' and type(inventory['files']) is list, 'Unknown bundle version/type')
    for entry in inventory['files']:
        check_pin(folder, entry, maximum=MAX_JSON)
    require(canonical(inventory['files']) == canonical(_bundle_files(folder)), 'Bundle file set/pins changed')
    if expected_sha256 is not None:
        require(type(expected_sha256) is str and SHA.fullmatch(expected_sha256) is not None and bundle_sha256(folder) == expected_sha256, 'External bundle SHA mismatch')
    manifest = load(safe_path(folder, 'manifest.json')); validate_manifest(manifest, folder)
    expected_files = {'manifest.json', 'summary.json'}
    reports = []
    for case in manifest['cases']:
        name = 'readings/'+case['id']+'.json'
        expected_files.update((name, case['source']['path']))
        document, report = read_case(case, folder)
        require(canonical(document) == canonical(load(safe_path(folder, name))), 'Reader replay differs')
        reports.append(report)
    expected_files.update(e['path'] for e in manifest['evidence'])
    require(expected_files == {e['path'] for e in inventory['files']}, 'Unexpected bundle artifact')
    require(canonical(summary(reports)) == canonical(load(safe_path(folder, 'summary.json'))), 'Derived summary replay differs')
    return dict(validated=True, scope='raw_format', source_authentication=False,
                strict_b2_self_contained=False, external_anchor_verified=expected_sha256 is not None,
                bundle_sha256=bundle_sha256(folder), cases=len(reports), analysis_ready=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path); parser.add_argument('--out', type=Path)
    parser.add_argument('--validate-bundle', type=Path); parser.add_argument('--expected-sha256')
    args = parser.parse_args()
    try:
        if args.validate_bundle is not None:
            require(args.manifest is None and args.out is None, 'Choose build or replay mode')
            result = validate_bundle(args.validate_bundle, expected_sha256=args.expected_sha256)
        else:
            require(args.manifest is not None and args.out is not None and args.expected_sha256 is None, 'Build requires --manifest and --out')
            path = run_benchmark(args.manifest, args.out)
            result = dict(summary=str(path), **validate_bundle(path.parent))
    except (ValueError, OSError) as exc:
        parser.exit(2, 'tabular validation failed: '+str(exc)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
