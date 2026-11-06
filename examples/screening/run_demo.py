#!/usr/bin/env python3
"""Invented engineering-only CSV -> screening -> handoff -> actual B1 example.

No model is invoked. Supplied synthetic decisions and metadata_inventory do not
validate science, human review, study identity or numerical extraction.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'skills/ecology-literature-search/scripts'))
import search_records
import screening_registry
import screening_decisions
import screening_bridge


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def pin(path, name=None, **extra):
    raw = path.read_bytes()
    return {'path': name or path.name, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), **extra}


def run(out):
    out = screening_decisions._safe_path(out)
    if out.exists(): raise ValueError('example output root must be new')
    out.mkdir()
    prepared = out / 'prepared'; prepared.mkdir()
    (prepared / 'inputs').mkdir()
    source = prepared / 'inputs/invented.txt'
    source.write_text('Invented report for engineering metadata only.\n', encoding='utf-8')
    csv = out / 'invented.csv'
    csv.write_text('record_id,title,doi,year,authors,journal,abstract,url\ninvented,Invented engineering report,,2026,,,,\n', encoding='utf-8')
    # Deliver the protocol bytes beside this output; no checkout-only fixture.
    protocol = out / 'search-protocol.json'
    protocol.write_bytes((ROOT / 'examples/search-records/protocol.json').read_bytes())
    capture = search_records.import_csv(protocol, 'q1', csv, out / 'capture')
    registry_input = out / 'registry-input.json'
    write(registry_input, {'schema_version': 'screening-registry-input/1', 'parent': None,
        'captures': [{'adapter': 'csv', 'directory': 'capture', 'receipt_sha256': capture['sha256'], 'source_namespace': 'invented'}]})
    registry = screening_registry.build_registry(registry_input, out / 'registry')
    occurrence = json.loads((out / 'registry/registry.json').read_bytes())['occurrences'][0]['ref']
    local = pin(source); local.pop('path'); local['source_id'] = 'invented-source'
    screening_input = out / 'screening-input.json'
    write(screening_input, {'schema_version': 'screening-input/1', 'registry': {'directory': 'registry', 'receipt_sha256': registry['sha256']},
        'parent': None, 'protocol': {'protocol_id': 'invented-engineering', 'version': 1, 'criteria': [], 'approval_status': 'not_supplied'},
        'reports': [{'report_id': 'invented-report', 'members': [occurrence], 'local_sources': [local], 'reason': 'Explicit invented mapping'}],
        'decisions': [{'decision_id': stage, 'report_id': 'invented-report', 'stage': stage, 'actor_id': 'invented-actor',
            'layer': 'human_supplied', 'origin': 'synthetic', 'outcome': 'include', 'criterion_ids': [], 'pending_reason': None,
            'reason': 'Invented supplied decision; engineering only',
            'evidence': [{'source_id': 'invented-source', 'locator': 'Invented text', 'read_scope': stage}]}
            for stage in ('title_abstract', 'fulltext')],
        'views': [{'view_id': 'invented-view', 'layer': 'human_supplied', 'origin': 'synthetic', 'actor_ids': ['invented-actor']}]})
    checkpoint = screening_decisions.build_screening(screening_input, out / 'screening')
    write(prepared / 'protocol.json', {'schema_version': 'worker-protocol/1', 'paper_id': 'invented-paper', 'version': 'v1',
        'target': {'description': 'Invented metadata inventory; no scientific values'}})
    write(prepared / 'split.json', {'schema_version': 'split/1', 'groups': [
        {'paper_id': 'invented-paper', 'paper_doi': None, 'split': 'dev'}], 'synthetic': True})
    write(prepared / 'numeric.json', {'schema_version': 'numeric/1', 'scientific_approval': 'pending_H', 'synthetic': True})
    write(prepared / 'manifest.json', {'schema_version': 'batch-manifest/1', 'run_id': 'invented-screening-demo',
        'frozen_at': datetime.now(timezone.utc).isoformat(), 'synthetic': True, 'scientific_gates': {'status': 'pending_H'},
        'split_pin': pin(prepared / 'split.json'), 'numeric_rules_pin': pin(prepared / 'numeric.json'),
        'jobs': [{'schema_version': 'batch-job/1', 'job_id': 'invented-job', 'paper_id': 'invented-paper', 'paper_doi': None,
            'revision': 1, 'split': 'dev', 'task_kind': 'metadata_inventory', 'task_scope': 'Invented engineering admission only',
            'source_pins': [pin(source, 'inputs/invented.txt', source_role='article', source_version='v1')], 'protocol_pin': pin(prepared / 'protocol.json', version='v1'),
            'candidate_input': {'status': 'absent', 'pins': []}, 'decision_input': {'status': 'absent', 'pins': []},
            'materials': [], 'publication_completeness': 'unknown', 'scientific_status': 'pending_human', 'analysis_ready': False}]})
    handoff_input = out / 'handoff-input.json'
    write(handoff_input, {'schema_version': 'screening-handoff-input/1',
        'screening': {'directory': 'screening', 'receipt_sha256': checkpoint['sha256']},
        'manifest': pin(prepared / 'manifest.json', 'prepared/manifest.json'), 'view_id': 'invented-view',
        'bindings': [{'job_id': 'invented-job', 'report_id': 'invented-report', 'sources': [{'path': 'inputs/invented.txt', 'source_id': 'invented-source'}]}]})
    handoff = screening_bridge.build_handoff(handoff_input, out / 'handoff')
    result = screening_bridge.init_run(out / 'handoff', handoff['sha256'], out / 'run', input_root=prepared)
    result['purpose'] = 'synthetic_engineering_only'
    result['limitations'] = ['No model invoked; no real papers, human review, numerical extraction or scientific accuracy validated.']
    write(out / 'external-receipts.json', {'capture': capture, 'registry': registry, 'screening': checkpoint, 'handoff': handoff})
    write(out / 'initialization-result.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.out), ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(str(error)[:2400], file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
