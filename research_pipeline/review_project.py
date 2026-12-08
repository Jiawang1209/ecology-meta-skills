"""Small immutable project pointers over existing contracts; Python 3.9+, stdlib.

Init captures a brief and optional bounded inventory, not a research protocol.
Status replays separately registered canonical records without joining their science.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_pipeline import doctor, local_library, run_contract

SCHEMA = 'ecology-review-project/1'
KINDS = ('run_contract', 'adaptive_project', 'analysis_prepared', 'excel_export', 'research_delivery')


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def _read(path):
    return run_contract._load(path)  # Canonical duplicate-key/nonfinite rejection.


def _file(path):
    path = Path(path)
    return path / 'project.json' if path.is_dir() else path


def _pin(path, relative):
    raw = path.read_bytes()
    return dict(path=relative, sha256=_sha(raw), bytes=len(raw))


def _internal(root, pin):
    _require(type(pin) is dict and set(pin) == {'path', 'sha256', 'bytes'}, 'Invalid internal pin')
    name = pin['path']
    _require(isinstance(name, str) and name and not Path(name).is_absolute()
             and all(p not in ('', '.', '..') for p in name.split('/')), 'Invalid internal path')
    path = root
    for part in name.split('/'):
        path = path / part
        _require(not path.is_symlink(), 'Internal symlink forbidden')
    raw = path.read_bytes()
    _require(type(pin['bytes']) is int and len(raw) == pin['bytes'] and _sha(raw) == pin['sha256'],
             'Project record bytes changed: ' + name)
    return path


def _reference(root, raw, check_symlinks=True):
    _require(type(raw) is dict and set(raw) == {'path', 'location', 'anchor'}, 'Invalid artifact reference')
    _require(raw['location'] in ('internal', 'external'), 'Invalid artifact location')
    name = raw['path']
    _require(isinstance(name, str) and name and '\0' not in name, 'Invalid artifact path')
    if raw['location'] == 'internal':
        _require(not Path(name).is_absolute() and all(p not in ('', '.', '..') for p in name.split('/')),
                 'Invalid internal artifact path')
        path = root
        for part in name.split('/'):
            path = path / part
            if check_symlinks:
                _require(not path.is_symlink(), 'Internal artifact symlink forbidden')
    else:
        _require(Path(name).is_absolute(), 'External artifact path must be absolute')
        path = Path(name)
    _require(type(raw['anchor']) is dict and set(raw['anchor']) == {'name', 'sha256'}, 'Invalid artifact anchor')
    _require(raw['anchor']['name'] in ('manifest.json', 'receipt.json'), 'Invalid artifact anchor name')
    _require(isinstance(raw['anchor']['sha256'], str) and len(raw['anchor']['sha256']) == 64,
             'Invalid artifact anchor hash')
    return path


def _load(project, expected_sha256=None):
    path = _file(project).absolute()
    _require(not path.is_symlink(), 'Project manifest symlink forbidden')
    raw = path.read_bytes()
    if expected_sha256 is not None:
        _require(_sha(raw) == expected_sha256, 'Project receipt SHA256 mismatch')
    meta = _read(path)
    _require(type(meta) is dict and set(meta) == {'schema_version', 'brief', 'capabilities',
             'inventory', 'source', 'artifacts', 'previous_manifest_sha256'}, 'Invalid project manifest')
    _require(meta['schema_version'] == SCHEMA, 'Unsupported project manifest')
    for key in ('brief', 'capabilities'):
        _internal(path.parent, meta[key])
    brief = _read(path.parent / meta['brief']['path'])
    _require(type(brief) is dict and set(brief) == {'question', 'brief'} and
             isinstance(brief['question'], str) and brief['question'].strip() and
             isinstance(brief['brief'], str), 'Invalid project brief')
    _require(type(meta['artifacts']) is dict and set(meta['artifacts']) <= set(KINDS), 'Unsupported artifact kind')
    for reference in meta['artifacts'].values():
        _reference(path.parent, reference, check_symlinks=False)
    if meta['inventory'] is not None:
        _require(type(meta['inventory']) is dict and set(meta['inventory']) == {'path', 'sha256'}, 'Invalid inventory reference')
        _require(meta['inventory']['path'] == 'inventory', 'Invalid internal inventory path')
        _require(type(meta['source']) is dict and set(meta['source']) == {'declared_path', 'availability'}, 'Invalid source declaration')
        _require(Path(meta['source']['declared_path']).is_absolute() and meta['source']['availability'] == 'unknown', 'Invalid source declaration')
    else:
        _require(meta['source'] is None, 'Source declaration requires inventory')
    previous = meta['previous_manifest_sha256']
    _require(previous is None or (isinstance(previous, str) and len(previous) == 64), 'Invalid previous manifest receipt')
    return path, meta, brief


def init_project(out, *, question, brief='', source_root=None, policy=None, probe_capabilities=False):
    """Create a new brief and optional read-only inventory; never infer study facts."""
    _require(isinstance(question, str) and question.strip(), 'Nonempty question required')
    _require(isinstance(brief, str), 'Brief must be text')
    _require(type(probe_capabilities) is bool, 'probe_capabilities must be boolean')
    _require(source_root is not None or policy is None, 'Inventory policy requires source_root')
    out = Path(out).absolute()
    _require(not os.path.lexists(out), 'Output already exists')
    _require(out.parent.is_dir(), 'Output parent must exist')
    target = out.resolve()
    if source_root is not None:
        source = Path(source_root).absolute()
        real = source.resolve()
        _require(real != target and real not in target.parents and target not in real.parents,
                 'Output/source overlap forbidden')
        _require(source.is_dir() and not source.is_symlink(), 'Source directory unavailable')
    snapshot = dict(probe_requested=probe_capabilities,
                    report=doctor.report() if probe_capabilities else None,
                    unprobed_reason=None if probe_capabilities else 'Optional executable probes not requested')
    # Exclusive reservation; failures clean only the directory created by this call.
    out.mkdir()
    try:
        (out / 'brief.json').write_bytes(_bytes(dict(question=question, brief=brief)))
        (out / 'capabilities.json').write_bytes(_bytes(snapshot))
        inventory = None
        if source_root is not None:
            captured = local_library.scan_library(source_root, 'project-materials', out / 'inventory', policy=policy)
            inventory = dict(path='inventory', sha256=captured['inventory_sha256'])
        meta = dict(schema_version=SCHEMA, brief=_pin(out / 'brief.json', 'brief.json'),
                    capabilities=_pin(out / 'capabilities.json', 'capabilities.json'), inventory=inventory,
                    source=None if source_root is None else dict(declared_path=str(source), availability='unknown'),
                    artifacts={}, previous_manifest_sha256=None)
        (out / 'project.json').write_bytes(_bytes(meta))
        _load(out / 'project.json')
    except BaseException:
        shutil.rmtree(out)
        raise
    return out / 'project.json'


def _canonical(kind, path):
    """Always call the existing validator; never execute retained runtime code."""
    if kind == 'run_contract':
        return run_contract.validate(path)
    if kind == 'adaptive_project':
        from research_pipeline import adaptive_project
        return adaptive_project.status(path, deep=True)
    if kind == 'excel_export':
        from research_pipeline import excel_export
        return excel_export.validate(path)
    if kind == 'research_delivery':
        from research_pipeline import research_delivery
        return research_delivery.validate(path)
    if kind == 'analysis_prepared':
        return run_contract._prepared(path)  # Canonical trusted sibling-module loader, including v2.
    raise ValueError('Unsupported artifact kind')


def link(project, kind, artifact, out):
    """New immutable pointer snapshot; originals and earlier manifests stay unchanged."""
    _require(kind in KINDS, 'Unsupported artifact kind')
    path, meta, _ = _load(project)
    out = Path(out).absolute()
    _require(out.parent.resolve() == path.parent.resolve(), 'New manifest must stay in same project directory')
    _require(not os.path.lexists(out), 'Output already exists')
    artifact = Path(artifact).absolute()
    anchor = 'receipt.json' if kind == 'run_contract' else 'manifest.json'
    if artifact.is_file():
        _require(artifact.name == anchor, 'Expected canonical anchor file: ' + anchor)
        artifact = artifact.parent
    _canonical(kind, artifact)  # Do not register an invalid artifact.
    artifact = artifact.resolve(strict=True)
    root = path.parent.resolve()
    internal = artifact != root and root in artifact.parents
    reference = dict(path=artifact.relative_to(root).as_posix() if internal else str(artifact),
                     location='internal' if internal else 'external',
                     anchor=dict(name=anchor, sha256=_sha((artifact / anchor).read_bytes())))
    meta['artifacts'][kind] = reference
    meta['previous_manifest_sha256'] = _sha(path.read_bytes())
    # 'xb' is the no-overwrite boundary, including concurrent creation.
    with out.open('xb') as handle:
        handle.write(_bytes(meta))
    return out


def _artifact_view(root, meta, kind):
    ref = meta['artifacts'].get(kind)
    if ref is None:
        return dict(state='not_registered')
    try:
        path = _reference(root, ref)
        anchor = path / ref['anchor']['name']
        _require(_sha(anchor.read_bytes()) == ref['anchor']['sha256'], 'Linked artifact anchor changed')
        report = _canonical(kind, path)
        return dict(state='validated', location=ref['location'], report=report)
    except FileNotFoundError as exc:
        return dict(state='unavailable', location=ref['location'], reason=str(exc))
    except Exception as exc:
        # Existing validators may raise structural Python errors for malformed
        # legacy records. Isolate that artifact; never swallow bootstrap errors
        # or process-control BaseExceptions at this boundary.
        return dict(state='invalid', location=ref['location'], error_type=type(exc).__name__, reason=str(exc))


def _lineage_path(root, name):
    """Consumer paths are local retained data, never replacement search hints."""
    _require(isinstance(name, str) and name and '\\' not in name and '\0' not in name
             and not Path(name).is_absolute()
             and all(part not in ('', '.', '..') for part in name.split('/')),
             'Unsupported retained lineage path')
    path = root
    for part in name.split('/'):
        path = path / part
        _require(not path.is_symlink(), 'Retained lineage symlink forbidden')
    return path


def _lineage_snapshot(root, ref, kind):
    """Recheck canonical closure and read only exact manifest-pinned data.

    This is an ordinary local-filesystem consistency check, not authentication.
    Canonical validators retain ownership of package integrity and semantics.
    """
    path = _reference(root, ref)
    anchor = _lineage_path(path, ref['anchor']['name'])
    _require(_sha(anchor.read_bytes()) == ref['anchor']['sha256'], 'Linked artifact anchor changed')
    manifest_path = _lineage_path(path, 'manifest.json')
    raw = manifest_path.read_bytes()
    _canonical(kind, path)
    manifest = json.loads(raw)
    files = manifest['files']

    def retained(name):
        target = _lineage_path(path, name)
        _require(name in files, 'Lineage file absent from canonical inventory')
        data = target.read_bytes()
        _require(_sha(data) == files[name], 'Retained lineage file changed')
        return data

    ancestors = dict(analysis_prepared=[], run_contract=[])
    if kind == 'run_contract':
        evidence = json.loads(retained('evidence.json'))
        for item in evidence['analyses']:
            name = item['path'] + '/manifest.json'
            ancestors['analysis_prepared'].append((name, _sha(retained(name))))
    elif kind == 'research_delivery':
        ancestors['run_contract'].append(('methods/run/manifest.json', _sha(retained('methods/run/manifest.json'))))
        summary = json.loads(retained('summary.json'))
        for item in summary['analyses']:
            name = item['prepared_path'] + '/manifest.json'
            ancestors['analysis_prepared'].append((name, _sha(retained(name))))
    # Recheck closure after consuming pinned files, including the unpinned run
    # manifest, and reject changed anchors rather than trusting earlier views.
    _canonical(kind, path)
    _require(manifest_path.read_bytes() == raw and
             _sha(anchor.read_bytes()) == ref['anchor']['sha256'], 'Lineage package changed during read')
    return dict(manifest_sha256=_sha(raw), ancestors=ancestors)


def _lineage(root, meta, views):
    snapshots = {}
    for kind in ('analysis_prepared', 'run_contract', 'research_delivery'):
        if views[kind]['state'] != 'validated':
            snapshots[kind] = dict(reason='Required registered artifact is missing or invalid')
            continue
        try:
            snapshots[kind] = _lineage_snapshot(root, meta['artifacts'][kind], kind)
        except Exception as exc:
            snapshots[kind] = dict(reason='Lineage recheck failed: ' + str(exc))
    checks = {}
    for ancestor, consumer in (('analysis_prepared', 'run_contract'),
                               ('run_contract', 'research_delivery'),
                               ('analysis_prepared', 'research_delivery')):
        key = ancestor + '_to_' + consumer
        left, right = snapshots[ancestor], snapshots[consumer]
        if 'reason' in left or 'reason' in right:
            checks[key] = dict(state='not_assessed', reason=left.get('reason') or right['reason'])
            continue
        candidates = right['ancestors'][ancestor]
        matches = sorted(name for name, sha in candidates if sha == left['manifest_sha256'])
        checks[key] = dict(state='matched' if matches else 'not_found',
                           ancestor_manifest_sha256=left['manifest_sha256'], retained_paths=matches,
                           reason='Exact retained manifest bytes match' if matches else
                           'No retained exact ancestor; a future or alternative preparation may still be valid')
    return dict(checks=checks, scientific_linkage='not_assessed', adaptive_project='not_assessed',
                excel_export='not_assessed', limits=[
                    'Exact manifest hashes bind retained input and source bytes, not scientific truth or execution.',
                    'No identity, dependent-effect semantics, or initial-question fulfillment is inferred.',
                    'not_found reports structural absence, not project or scientific invalidity.'])


def status(project, *, source_root=None, expected_sha256=None):
    """Read-only independent stage views. No checkpoint, search, reader or model run."""
    path, meta, brief = _load(project, expected_sha256)
    inventory = dict(state='not_supplied', source_availability='unknown')
    if meta['inventory'] is not None:
        try:
            directory = path.parent / meta['inventory']['path']
            _require(not directory.is_symlink(), 'Internal inventory symlink forbidden')
            for name in ('inventory.json', 'files.json'):
                _require(not (directory / name).is_symlink(), 'Internal inventory file symlink forbidden')
            replay = local_library.validate_library(directory, source_root=source_root,
                                                    expected_sha256=meta['inventory']['sha256'])
            inventory = dict(state='validated_inventory', source_availability='checked' if source_root else 'unknown', report=replay)
        except FileNotFoundError as exc:
            inventory = dict(state='unavailable', source_availability='unknown', reason=str(exc))
        except (OSError, ValueError) as exc:
            inventory = dict(state='invalid', source_availability='unknown', reason=str(exc))
    else:
        _require(source_root is None, 'No inventory available for source verification')
    views = {kind: _artifact_view(path.parent, meta, kind) for kind in KINDS}
    lineage = _lineage(path.parent, meta, views)
    states = {'run_contract': 'validated_run_receipt', 'adaptive_project': 'validated_reading_status',
              'analysis_prepared': 'validated_preparation', 'excel_export': 'validated_evidence_export', 'research_delivery': 'validated_research_delivery'}
    for kind, view in views.items():
        if view['state'] == 'validated':
            view['state'] = states[kind]
    views['analysis_prepared']['model_execution'] = 'not_assessed'
    views['excel_export']['research_report_fulfillment'] = 'not_assessed'
    views['run_contract']['project_binding'] = 'not_assessed'
    views['research_delivery']['project_binding'] = 'not_assessed'
    return dict(schema_version=SCHEMA, question=brief['question'], brief=brief['brief'],
                project_sha256=_sha(path.read_bytes()), inventory=inventory,
                capabilities=_read(path.parent / meta['capabilities']['path']),
                reading=views['adaptive_project'], run_goals=views['run_contract'],
                analysis=views['analysis_prepared'], reporting=views['excel_export'], delivery=views['research_delivery'],
                lineage=lineage, workflow_complete=None,
                requested_inference_fulfilled=None,
                relationships='independently_validated_references_not_cross_artifact_scientific_linkage',
                human_reviewed=False, scientific_readiness_assessed=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init'); init.add_argument('--question', required=True); init.add_argument('--brief', default='')
    init.add_argument('--out', required=True); init.add_argument('--source-root'); init.add_argument('--probe-capabilities', action='store_true')
    for key, default in local_library.default_policy().items():
        init.add_argument('--' + key.replace('_', '-'), type=int, default=None, help='Optional bounded inventory policy')
    check = sub.add_parser('status'); check.add_argument('project'); check.add_argument('--source-root'); check.add_argument('--expected-sha256')
    pointer = sub.add_parser('link'); pointer.add_argument('project'); pointer.add_argument('--kind', required=True, choices=KINDS)
    pointer.add_argument('--artifact', required=True); pointer.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'status':
            result = status(args.project, source_root=args.source_root, expected_sha256=args.expected_sha256)
        elif args.command == 'link':
            path = link(args.project, args.kind, args.artifact, args.out)
            result = dict(project_manifest=str(path), project_sha256=_sha(path.read_bytes()))
        else:
            policy = local_library.default_policy()
            changed = {key: getattr(args, key) for key in policy if getattr(args, key) is not None}
            policy.update(changed)
            path = init_project(args.out, question=args.question, brief=args.brief, source_root=args.source_root,
                                policy=policy if changed else None, probe_capabilities=args.probe_capabilities)
            result = dict(project_manifest=str(path), project_sha256=_sha(path.read_bytes()))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, str(exc) + '\n')
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
