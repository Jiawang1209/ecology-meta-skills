"""Explicit figure-to-observation links; declarations are not semantic proof."""

from collections import Counter
from extraction import digest, load, nonempty, validate

STRATA = ('soil_layer', 'sampling_depth', 'temperature', 'incubation_temperature')


def obj(value, label):
    if not isinstance(value, dict):
        raise ValueError(label + ' must be an object')
    return value


def pinned(meta, base, label):
    obj(meta, label)
    if not nonempty(meta.get('path')) or not nonempty(meta.get('sha256')):
        raise ValueError(label + ' requires path and sha256')
    path = (base / meta['path']).resolve()
    if digest(path) != meta['sha256']:
        raise ValueError(label + ' SHA-256 mismatch')
    return path


def normalized(value):
    return ' '.join(value.split()).casefold() if isinstance(value, str) else value


def evidence(entries, allowed, label):
    if not isinstance(entries, list) or not entries:
        raise ValueError(label + ': explicit source evidence is required')
    for item in entries:
        obj(item, label + '.evidence')
        if item.get('source_id') not in allowed or not nonempty(item.get('locator')) or not nonempty(item.get('quote')):
            raise ValueError(label + ': evidence requires an allowed source, locator and quote')
        if 'page' in item and (type(item['page']) is not int or item['page'] <= 0):
            raise ValueError(label + ': evidence page must be a positive physical page')


def checked_review(value, label):
    obj(value, label + '.review')
    if value.get('status') not in ('unreviewed', 'source_checked', 'human_reviewed'):
        raise ValueError(label + ': invalid review status')
    if value['status'] != 'unreviewed' and not nonempty(value.get('reviewer')):
        raise ValueError(label + ': checked review needs actual reviewer')


def assess(manifest, base):
    obj(manifest, 'linkage')
    if manifest.get('linkage_version') != '1.0':
        raise ValueError('linkage_version must be 1.0')
    extraction_path = pinned(manifest.get('extraction'), base, 'extraction')
    data = load(extraction_path)
    errors, warnings = validate(data, extraction_path.parent, check_files=True)
    if errors:
        raise ValueError('\n'.join(errors))
    sources = {s['source_id']: s for s in data['sources']}
    studies = {s['study_id']: s for s in data['studies']}
    observations = {o['observation_id']: o for o in data['observations']}
    figures = manifest.get('figures')
    if not isinstance(figures, list):
        raise ValueError('figures must be a list')
    loaded, rows, unlinked, link_evidence, ids = [], [], [], [], set()
    for index, figure in enumerate(figures, 1):
        obj(figure, 'figure')
        fid = figure.get('figure_id')
        if not nonempty(fid) or fid in ids:
            raise ValueError('Every figure needs a unique figure_id')
        ids.add(fid)
        path = pinned(figure.get('config'), base, fid + '.config')
        config = load(path)
        # Lazy import keeps text-only bundles independent of image dependencies.
        from digitize import validate_and_convert
        report, _ = validate_and_convert(config, path.parent)
        warnings.extend(fid + ': ' + w for w in report['warnings'])
        point_ids = {p['group_id'] for p in config['points']}
        links = figure.get('links')
        if not isinstance(links, list) or len(links) != len(point_ids):
            raise ValueError(fid + ': every figure group requires exactly one disposition')
        seen = set()
        for link in links:
            obj(link, fid + '.link')
            gid = link.get('figure_group_id')
            if not nonempty(gid) or gid not in point_ids or gid in seen:
                raise ValueError(fid + ': duplicate or unknown figure_group_id')
            seen.add(gid)
            status = link.get('status')
            if status not in ('linked', 'unresolved', 'excluded') or not nonempty(link.get('reason')):
                raise ValueError(fid + '/' + gid + ': status and explicit reason required')
            checked_review(link.get('review'), fid + '/' + gid)
            if status != 'linked':
                if link.get('observation_id') is not None:
                    raise ValueError(fid + '/' + gid + ': unlinked dispositions require null observation_id')
                unlinked.append(dict(figure_id=fid, figure_group_id=gid, status=status, reason=link['reason']))
                continue
            oid = link.get('observation_id')
            if not isinstance(oid, str) or oid not in observations:
                raise ValueError(fid + '/' + gid + ': unknown observation_id')
            obs = observations[oid];fields = obs['fields']
            context = obj(figure.get('context'), fid + '.context')
            for key in ('study_id', 'comparison_id', 'timepoint_id'):
                if context.get(key) != obs[key]:
                    raise ValueError(fid + '/' + gid + ': ' + key + ' disagrees with observation')
            study = studies[obs['study_id']]
            strata = obj(context.get('fields', {}), fid + '.context.fields')
            study_strata = obj(context.get('study_fields', {}), fid + '.context.study_fields')
            for key in STRATA:
                field = fields.get(key, {})
                if field.get('status') == 'reported' and key not in strata:
                    raise ValueError(fid + ': context.fields must explicitly assert reported ' + key)
                common = study['fields'].get(key, {})
                if common.get('status') == 'reported' and key not in study_strata:
                    raise ValueError(fid + ': context.study_fields must explicitly assert reported ' + key)
                if (field.get('status') == common.get('status') == 'reported' and field['value'] != common['value']
                        and not nonempty(context.get('strata_difference_reason'))):
                    raise ValueError(fid + ': different study/observation ' + key + ' requires explicit strata_difference_reason')
            for key, expected in strata.items():
                if key not in fields or isinstance(expected, bool) or fields[key]['value'] != expected:
                    raise ValueError(fid + ': context.fields.' + key + ' disagrees with observation')
            for key, expected in study_strata.items():
                if key not in study['fields'] or isinstance(expected, bool) or study['fields'][key]['value'] != expected:
                    raise ValueError(fid + ': context.study_fields.' + key + ' disagrees with study')
            if link.get('expected_group_id') != obs['group_id']:
                raise ValueError(fid + '/' + gid + ': expected_group_id disagrees with observation')
            sid = figure.get('source_id')
            if not isinstance(sid, str) or sid not in study['source_ids'] or sources[sid]['sha256'] != config['source']['sha256']:
                raise ValueError(fid + ': figure source must be registered for this study and match the original source SHA-256')
            if not nonempty(context.get('outcome')) or normalized(context['outcome']) != normalized(fields['outcome']['value']):
                raise ValueError(fid + ': outcome context disagrees with observation')
            if normalized(context['outcome']) != normalized(config['target']['outcome']) and not nonempty(figure.get('outcome_alias_reason')):
                raise ValueError(fid + ': different figure outcome label requires explicit outcome_alias_reason and linkage evidence')
            if 'unit' not in context or context['unit'] != fields['unit']['value']:
                raise ValueError(fid + ': unit context disagrees with observation; no automatic conversion')
            plot_unit, text_unit = config['target'].get('unit'), fields['unit']['value']
            if plot_unit is not None and text_unit is not None and plot_unit != text_unit:
                raise ValueError(fid + ': known figure and observation units disagree; no automatic conversion')
            if plot_unit is None or text_unit is None:
                warnings.append(fid + '/' + gid + ': unit remains unresolved; no unit or analysis readiness inferred.')
            evidence(link.get('evidence'), study['source_ids'], fid + '/' + gid)
            if link['review']['status'] == 'unreviewed':
                warnings.append(fid + '/' + gid + ': linkage has not been source-checked.')
            if study['eligibility'] != 'include':
                warnings.append(fid + '/' + gid + ': linked study eligibility is ' + study['eligibility'])
            point = next(p for p in config['points'] if p['group_id'] == gid)
            if point.get('observation_id') is not None and point['observation_id'] != oid:
                raise ValueError(fid + '/' + gid + ': existing figure observation_id cannot be redirected')
            estimate = next(r for r in report['results'] if r['group_id'] == gid)
            row = dict(figure_id=fid, figure_group_id=gid, observation_id=oid,
                       study_id=obs['study_id'], comparison_id=obs['comparison_id'],
                       group_id=obs['group_id'], timepoint_id=obs['timepoint_id'],
                       source_id=sid, source_sha256=config['source']['sha256'],
                       physical_page=config['source'].get('page'), figure_label=config['target']['figure_id'],
                       panel_label=config['target']['panel_id'],
                       reported_mean=fields['mean']['value'], reported_mean_status=fields['mean']['status'],
                       reported_sd=fields['sd']['value'], reported_se=fields['se']['value'],
                       confidence_level=report['confidence_level'], confidence_level_unit=report['confidence_level_unit'],
                       link_review_status=link['review']['status'], observation_review_status=obs['review']['status'],
                       figure_review_status=report['review']['status'], analysis_ready=False)
            # Never substitute the figure group ID or any estimate for V1 identity/statistics.
            row.update({k:v for k,v in estimate.items() if k not in ('group_id','group_label','observation_id')})
            for key, field in fields.items():
                row['context.' + key] = field['value'];row['context_status.' + key] = field['status']
                for attribute in ('count_unit', 'scope'):
                    if attribute in field:row['context_' + attribute + '.' + key] = field[attribute]
            for key, field in study['fields'].items():
                row['study_context.' + key] = field['value'];row['study_context_status.' + key] = field['status']
            if fields['mean']['value'] is not None and estimate['mean_estimate'] is not None:
                if abs(fields['mean']['value'] - estimate['mean_estimate']) > report['pixel_uncertainty_value_bound']:
                    warnings.append(fid + '/' + gid + ': reported and digitized means disagree beyond fixed-anchor picking allowance; preserve both and investigate.')
            for ev in link['evidence']:
                entry=dict(figure_id=fid, figure_group_id=gid, observation_id=oid)
                entry.update({k:ev[k] for k in ('source_id','locator','quote','page') if k in ev})
                link_evidence.append(entry)
            rows.append(row)
        loaded.append(dict(record=figure, path=path, config=config, report=report, directory='figure-' + format(index, '03d')))
    for oid, count in Counter(row['observation_id'] for row in rows).items():
        if count > 1:warnings.append(oid + ': multiple digitized estimates (' + str(count) + '); no averaging or independent replication inferred.')
    return dict(extraction=data, extraction_path=extraction_path, figures=loaded,
                linked_estimates=rows, unlinked=unlinked, link_evidence=link_evidence, warnings=warnings)
