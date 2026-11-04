"""Optional, paper-bound B3 sidecars in portable reviews; never promote data."""
import copy
import os
from pathlib import Path
import shutil
import sys

from extraction import digest, load, nonempty, save_new, source_reference, write_csv
from linkage import checked_review, pinned


def candidate_path(ref, base):
    """Resolve a selected external pin while rejecting symlink path components."""
    if not isinstance(ref, dict) or not nonempty(ref.get('path')) or not nonempty(ref.get('sha256')):
        raise ValueError('Candidate artifact requires path and SHA-256')
    selected = Path(ref['path'])
    target = Path(selected.anchor) if selected.is_absolute() else base.resolve()
    for part in (selected.parts[1:] if selected.is_absolute() else selected.parts):
        target = target/part
        if target.is_symlink():
            raise ValueError('Symlink candidate reference is forbidden')
    if not target.is_file() or digest(target) != ref['sha256']:
        raise ValueError('Candidate artifact missing or SHA-256 mismatch')
    return target.resolve()


def assess_content(entry, registry, base):
    """Replay B1/B2/B3 before linkage assessment and enforce existing scope."""
    if 'candidate_artifact' not in entry:
        if 'candidate_association' in entry:
            raise ValueError('Candidate association requires a candidate artifact')
        return None
    from supplement_candidates import validate_candidates
    path = candidate_path(entry['candidate_artifact'], base)
    data = validate_candidates(path)['data']
    paper = registry['paper']; assets = {a['asset_id']:a for a in registry['assets']}
    if (data['paper_id'] != paper['paper_id'] or data['doi'] != paper.get('doi')
            or data['article_sha256'] != assets[paper['article_asset_id']]['sha256']):
        raise ValueError('Candidate paper/article SHA/DOI does not match supplement binding')
    association = entry.get('candidate_association')
    if not isinstance(association, dict) or not nonempty(association.get('reason')):
        raise ValueError('Candidate association reason required')
    checked_review(association.get('review'), 'Candidate association')
    for mapping in data['mappings']:
        if mapping['status'] == 'linked' and (mapping['source_id'] != entry['source_id']
                or mapping['context'].get('study_id') not in entry['study_ids']):
            raise ValueError('Candidate mapping exceeds explicit supplement source/study scope')
    return dict(path=path, data=data)


def relocate_references(manifest, old_base, new_base):
    refs = [manifest['extraction']]
    refs.extend(f['config'] for f in manifest.get('figures', []))
    for entry in manifest.get('supplements', []):
        refs.append(entry['registry'])
        if 'candidate_artifact' in entry:
            refs.append(entry['candidate_artifact'])
    for ref in refs:
        ref['path'] = source_reference((old_base/ref['path']).resolve(), new_base)


def add(linkage, artifact, source_id, reason, reviewer, out, source_checked=False):
    """Attach to one pre-existing binding; write a new relocated manifest."""
    if os.path.lexists(out):
        raise ValueError('Output file already exists')
    if not nonempty(reason) or not nonempty(reviewer):
        raise ValueError('Candidate association reason and actual reviewer required')
    from supplement_bundle import assess_bindings
    from supplement_candidates import compare_candidates
    linkage = Path(linkage).resolve(); artifact = Path(artifact).absolute()
    # macOS exposes its temporary root via /var -> /private/var. Canonicalize
    # only this system alias, retaining every caller-controlled path component.
    if sys.platform == 'darwin' and artifact.parts[1:2] in (('var',), ('tmp',)):
        artifact = Path('/'+artifact.parts[1]).resolve().joinpath(*artifact.parts[2:])
    manifest = load(linkage)
    extraction = load(pinned(manifest.get('extraction'), linkage.parent, 'extraction'))
    assess_bindings(manifest, extraction, linkage.parent)
    entries = [e for e in manifest.get('supplements', []) if e['source_id'] == source_id]
    if len(entries) != 1:
        raise ValueError('Candidate artifact requires exactly one existing matching supplement binding')
    entry = entries[0]
    if 'candidate_artifact' in entry:
        raise ValueError('Candidate artifact already attached; keep prior manifests as history')
    entry['candidate_artifact'] = dict(path=source_reference(artifact, linkage.parent), sha256=digest(artifact))
    entry['candidate_association'] = dict(reason=reason, review=dict(
        status='source_checked' if source_checked else 'unreviewed', reviewer=reviewer,
        notes='Content association only; no candidate, statistical or human review promotion.'))
    assess_bindings(manifest, extraction, linkage.parent)
    compare_candidates(artifact, linkage)
    relocate_references(manifest, linkage.parent, Path(out).resolve().parent)
    save_new(out, manifest)


def package_content(item, folder, stage):
    """Copy only verified regular files, preserving all deep JSON bytes/pins."""
    content = item.get('content')
    if content is None:
        return None
    import attachment_readers as readers
    import content_inventory as inventory
    from supplement_candidates import validate_candidates
    path = content['path']; data = content['data']
    reading = inventory._file(path.parent, data['readings']['path']); readings = load(reading)
    contents = inventory._file(reading.parent, readings['contents_path'])
    names = ['readings/readings.json'] + ['readings/contents/'+n for n in readers._snapshot_files(contents, load(contents))]
    destination = folder/'attachment-content'
    for name in ['candidates.json']+names:
        source = path if name == 'candidates.json' else inventory._file(path.parent, name)
        target = destination/name; target.parent.mkdir(parents=True, exist_ok=True)
        expected = digest(source); shutil.copyfile(source, target)
        if digest(target) != expected:
            raise ValueError('Candidate snapshot changed during copy')
    copied = destination/'candidates.json'
    if digest(copied) != item['entry']['candidate_artifact']['sha256']:
        raise ValueError('Candidate artifact changed during build')
    validate_candidates(copied)
    documents = [dict(node_id=d['source']['node_id'], reading_id=d['reading_id'], format=d['format'],
                      status=d['status'], scope=d['scope'], warnings=d['warnings']) for d in readings['documents']]
    result = dict(status='source_replayed_semantics_unreviewed', analysis_ready=False,
                semantic_validation='not_performed; role/context/visual assertions require review',
                candidate_artifact=dict(path=str(copied.relative_to(stage)), sha256=digest(copied)),
                association=copy.deepcopy(item['entry']['candidate_association']),
                readings=dict(path=str((destination/'readings/readings.json').relative_to(stage)), sha256=digest(reading)),
                contents=dict(path=str((destination/'readings/contents/contents.json').relative_to(stage)), sha256=digest(contents)),
                coverage=copy.deepcopy(data['coverage']), reading_documents=documents,
                candidate_count=len(data['candidates']), mapping_count=len(data['mappings']),
                unknown_plus_minus_count=sum(c['dispersion_kind']=='unknown' and c['fields']['plus_minus']['value'] is not None for c in data['candidates']))
    if data['candidate_version'] == '1.1':
        result.update(candidate_version='1.1', reading_version=readings['reading_version'],
                      source_integrity='content1.1/zip-stream@1.0',
                      candidate_roles=[dict(candidate_id=c['candidate_id'], role=c['role'], review=c['review']) for c in data['candidates']])
    return result


def crosscheck(summaries, linkage, stage):
    """Derive reports only after final portable linkage bytes have been saved."""
    from supplement_candidates import compare_candidates
    for summary in summaries:
        content = summary.get('attachment_content')
        if content is None:
            continue
        artifact = stage/content['candidate_artifact']['path']
        report = compare_candidates(artifact, linkage)
        path = artifact.parent/'crosscheck.json'; save_new(path, report)
        csv = artifact.parent/'crosscheck.csv'
        columns = sorted({key for row in report['checks'] for key in row})
        write_csv(csv, columns or ['candidate_id','mapping_id','target_kind','target_id','field','result'], report['checks'])
        content.update(crosscheck=dict(path=str(path.relative_to(stage)), sha256=digest(path)),
                       crosscheck_csv=dict(path=str(csv.relative_to(stage)), sha256=digest(csv)),
                       check_count=len(report['checks']), unlinked=report['unlinked'], warnings=report['warnings'])


def markdown(summaries):
    lines = []
    for summary in summaries:
        content = summary.get('attachment_content')
        if content is None:
            continue
        lines.extend(['', '## Attachment content — '+summary['paper_id'], '',
                      'Source replay verified; statistical roles, context and visual assertions still require review. Not analysis-ready.',
                      '- [Candidates]('+content['candidate_artifact']['path']+'); [readings]('+content['readings']['path']+'); [contents]('+content['contents']['path']+')',
                      '- Candidates: '+str(content['candidate_count'])+'; unknown ±: '+str(content['unknown_plus_minus_count'])+'; unlinked/excluded: '+str(len(content['unlinked']))+'.',
                      '- [Recomputed comparison report]('+content['crosscheck']['path']+'); [comparison CSV]('+content['crosscheck_csv']['path']+').'])
        if content.get('candidate_version') == '1.1':
            lines.append('- Candidate 1.1 / reading 1.1 / strict content 1.1; formulas/styles remain uninterpreted; no automatic aggregation.')
            lines.extend('- Role '+c['candidate_id']+' ['+c['role']+']; review: '+c['review']['status'] for c in content['candidate_roles'])
        lines.extend('- Coverage '+c['node_id']+' ['+c['status']+']: '+c['reason'] for c in content['coverage'])
        for document in content['reading_documents']:
            lines.append('- Reading '+document['node_id']+' ['+document['status']+']; scope: '+str(document['scope'])+'; warnings: '+str(document['warnings']))
        lines.extend('- Candidate '+u['candidate_id']+' ['+u['status']+']: '+u['reason'] for u in content['unlinked'])
        lines.extend('- Warning: '+w for w in content['warnings'])
    return lines
