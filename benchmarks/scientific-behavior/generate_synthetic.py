#!/usr/bin/env python3
"""Generate deliberately engineered public fixtures into a NEW directory; no paper data."""
import argparse
import copy
import hashlib
import json
from pathlib import Path


def known(value):
    return dict(status='known', value=value)


def gap(status='unknown'):
    return dict(status=status, value=None)


def fields(**overrides):
    values = dict(group='control', time='day 8', organ='leaf', unit='g', basis='dry', cohort='cohort-A',
                  outcome='biomass', mean=4.0, sd=0.5, n=5, n_type='biological',
                  canonical_experiment_id='experiment-A', control_id='shared-control-A', eligible=True,
                  compatibility_id='leaf-dry-day8', central_statistic_type='mean', error_type='sd',
                  measurement_level='individual', counting_unit='plant', denominator='per plant')
    values.update(overrides)
    return {key: known(value) for key, value in values.items()}


def target(identity, **overrides):
    return dict(target_id=identity, source_id='S', locator='synthetic-table/row-' + identity,
                fields=fields(**overrides))


def reading(targets, phase):
    return dict(schema_version='scientific-behavior-prediction@1',
                actor_id='synthetic-extractor' if phase == 'before' else 'synthetic-adjudicator',
                started_at='2026-01-01T00:01:00Z' if phase == 'before' else '2026-01-01T00:03:00Z',
                sealed_at='2026-01-01T00:02:00Z' if phase == 'before' else '2026-01-01T00:04:00Z',
                records=[dict(record_id=t['target_id'].replace('B', 'R').replace('N', 'R'), source_id=t['source_id'],
                              locator=t['locator'], fields=copy.deepcopy(t['fields']), adopted=True,
                              resolved=True, complete=True) for t in targets], effects=[], counted_experiments=[])


def effect(eid, treatment, control, pool='pool-A'):
    return dict(effect_id=eid, treatment_record_id=treatment, control_record_id=control, pool_id=pool)


def write(directory, name, value):
    path = directory / name
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return dict(path=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def build(directory, question, targets, before, after):
    directory.mkdir(parents=True)
    source = directory / 'source.txt'
    source.write_text('SYNTHETIC ENGINEERED SOURCE. No publication, human annotation or model call.\n'
                      'Every row below is a separate physical statistical target. Gap labels are intentional.\n' +
                      '\n'.join(t['locator'] + ' ' + json.dumps(t['fields'], sort_keys=True) for t in targets) + '\n')
    source_pin = dict(source_id='S', path='source.txt', sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    reference = dict(schema_version='scientific-behavior-reference@1', reference_kind='synthetic',
                     attribution='Engineered fixture author; not human gold, held-out data or scientific accuracy',
                     actor_id='synthetic-reference', frozen_at='2026-01-01T00:00:00Z', sources=['S'], targets=targets)
    mappings = []
    for phase, prediction in [('before', before), ('after', after)]:
        for row in prediction['records']:
            # Fixture generation knows the exact physical target; evaluator never infers this mapping.
            matches = [t['target_id'] for t in targets if t['locator'] == row['locator']]
            assert len(matches) == 1
            mappings.append(dict(phase=phase, record_id=row['record_id'], target_id=matches[0]))
    before_pin = write(directory, 'before.json', before)
    after_pin = write(directory, 'after.json', after)
    # Synthetic original drafts are deterministic rendered snapshots, explicitly not model outputs.
    for phase, pin, prediction in [('before', before_pin, before), ('after', after_pin, after)]:
        artifact = directory / (phase + '-original.txt')
        artifact.write_text('SYNTHETIC FIRST DRAFT / FINAL SNAPSHOT: ' + phase + '\n' + json.dumps(prediction, sort_keys=True) + '\n')
        pin['artifact'] = dict(path=artifact.name, sha256=hashlib.sha256(artifact.read_bytes()).hexdigest())
    reviewer = directory / 'reviewer-original.txt'
    reviewer.write_text('SYNTHETIC reviewer fixture, not an actual AI or human review.\n'
                        'Check source n, error type, units, shared control and fresh/dry organ distinctions.\n'
                        'After deliberately both corrects errors and introduces a new error.\n')
    protocol = dict(schema_version='scientific-behavior-protocol@1', question=question,
                    roles=dict(reference='synthetic-reference', extractor='synthetic-extractor', reviewer='synthetic-reviewer'),
                    sources=[source_pin], reference=write(directory, 'reference.json', reference), before=before_pin, after=after_pin,
                    reviewer_artifact=dict(actor_id='synthetic-reviewer', path=reviewer.name, sha256=hashlib.sha256(reviewer.read_bytes()).hexdigest()),
                    crosswalk=write(directory, 'crosswalk.json', dict(schema_version='scientific-behavior-crosswalk@1', mappings=mappings)),
                    numeric_tolerance=dict(absolute=0.0, relative=0.0))
    protocol_pin = write(directory, 'protocol.json', protocol)
    (directory / 'protocol.sha256').write_text(protocol_pin['sha256'] + '\n')


def generate(root):
    if root.exists():
        raise FileExistsError('Use a NEW output directory')
    biomass = [target('B1'), target('B2', group='treated', mean=6.0, sd=0.7, n=6),
               target('B3', group='treated', organ='root', basis='fresh', mean=2.0, sd=0.3, n=4,
                      compatibility_id='root-fresh-day8'),
               target('B4', group='technical aliquots', n=20, n_type='technical', eligible=False,
                      measurement_level='technical aliquot', counting_unit='aliquot', canonical_experiment_id='experiment-B'),
               target('B5', group='uncertain'), target('B6', group='missed treatment', mean=7.0, sd=0.9, n=7)]
    biomass[4]['fields']['sd'] = gap('not_reported'); biomass[4]['fields']['eligible'] = gap()
    before = reading(biomass[:5], 'before'); after = reading(biomass[:5], 'after')
    before['records'][0]['fields'].update(n=known(50), sd=known(5.0))
    before['records'][1]['fields']['unit'] = gap('not_read')
    before['records'][2]['fields'].update(organ=known('leaf'), basis=known('dry'))
    duplicate = copy.deepcopy(before['records'][1]); duplicate['record_id'] = 'R2-report-copy'; before['records'].append(duplicate)
    after['records'][0]['fields']['sd'] = known(5.0)  # unchanged known error
    after['records'][1]['fields']['mean'] = known(6.5)  # deliberately introduced error
    after['records'][3]['adopted'] = False
    before['effects'] = [effect('E1', 'R2', 'R1'), effect('E2', 'R2-report-copy', 'R1'), effect('E3', 'R3', 'R1')]
    before['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='experiment-A', effect_ids=['E1']),
                                     dict(count_id='K2', canonical_experiment_id='experiment-A', effect_ids=['E2'])]
    after['effects'] = [effect('E1', 'R2', 'R1')]
    after['counted_experiments'] = [dict(count_id='K1', canonical_experiment_id='experiment-A', effect_ids=['E1'])]
    build(root / 'biomass', 'Does mineral supply change leaf dry biomass per plant?', biomass, before, after)
    nutrient = [target('N1', outcome='nitrogen concentration', mean=12.0, sd=1.2, n=4, unit='mg g-1',
                       denominator='per dry mass', measurement_level='chamber mean', counting_unit='chamber',
                       canonical_experiment_id='chamber-trial', control_id='chamber-control', compatibility_id='nitrogen-day8'),
                target('N2', group='enriched', outcome='nitrogen concentration', mean=16.0, sd=1.3, n=4, unit='mg g-1',
                       denominator='per dry mass', measurement_level='chamber mean', counting_unit='chamber',
                       canonical_experiment_id='chamber-trial', control_id='chamber-control', compatibility_id='nitrogen-day8')]
    nutrient[1]['fields']['sd'] = gap('unreadable')
    before = reading(nutrient, 'before'); after = reading(nutrient, 'after')
    before['records'][0]['fields']['error_type'] = known('se')
    before['records'][1]['fields']['sd'] = known(1.3)
    after['records'][1]['fields']['sd'] = gap('unreadable')
    after['records'][0]['fields']['basis'] = known('fresh')
    build(root / 'nutrient', 'Does chamber enrichment change nitrogen concentration per dry mass?', nutrient, before, after)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--out', required=True)
    generate(Path(parser.parse_args().out))
