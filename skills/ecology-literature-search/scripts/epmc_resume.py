#!/usr/bin/env python3
"""Continue accepted Europe PMC page boundaries with explicitly expanded cumulative limits.

The parent tree is preserved byte for byte. capture/ is an ordinary search-run/1
with the original attempt/raw prefix and new attempts, independently replayable
and directly usable by the native screening registry. No capture code is loaded.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import sys

import epmc_search as epmc
from search_contract import (ContractError, exact_keys, fail, json_bytes, load_json,
                             make_pin, validate_pin)
from search_records import load_protocol, read_bounded, reserve_output, safe_path

MAX_DEPTH = 8
MAX_TREE_BYTES = 512 * 1024 * 1024
MAX_TREE_ENTRIES = 20000
MANIFEST_MAX_BYTES = 16384
EXPANDABLE = {'max_pages', 'max_records', 'total_byte_budget', 'total_deadline_seconds'}
BOUNDARY_REASONS = {'max_pages', 'max_records', 'total_bytes', 'deadline'}
KEYS = {'schema_version', 'parent', 'capture', 'previous_attempt_count',
        'previous_elapsed_seconds', 'next_cursor', 'timing_semantics', 'limitations'}
TIMING = 'Cumulative active monotonic seconds across segments; pause between segments is excluded.'
LIMITATIONS = ['Continuation requires a clean, fully consumed nonterminal page boundary.',
               'Expanded cumulative policy must replay every original attempt unchanged.',
               'Index changes can cause duplicates, cursor cycles or hit-count drift; these stop continuation.',
               'Self-pins do not authenticate origin; preserve the external continuation receipt.',
               'Native capture preserves inherited synthetic transport and timing labels.']


def _inventory(root):
    """Bound the entire relocated ancestry before recursive validation or copying."""
    root = safe_path(root)
    if not root.is_dir(): fail('continuation input must be a directory')
    files = {}; count = 0; size = 0
    for parent, dirs, names in os.walk(root, followlinks=False):
        for name in dirs + names:
            path = Path(parent) / name
            count += 1
            if count > MAX_TREE_ENTRIES: fail('continuation tree entry limit exceeded')
            mode = path.lstat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                fail('continuation tree requires regular files/directories without symlinks')
            if stat.S_ISREG(mode):
                n = path.stat().st_size; size += n
                if size > MAX_TREE_BYTES: fail('continuation tree byte limit exceeded')
                files[path.relative_to(root).as_posix()] = n
    return root, files


def _copy_snapshot(source, destination, files):
    """Copy only pre-inventoried regular files, with a hard per-file read bound."""
    destination.mkdir()
    for name, size in sorted(files.items()):
        data = read_bounded(source/name,size,'parent snapshot '+name)
        if len(data)!=size: fail('parent changed size during bounded copy')
        target=destination/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as handle: handle.write(data)


def _native(root, expected):
    result = epmc.validate(root, expected)
    run = load_json(read_bounded(root/'search-run.json', epmc.SEARCH_RUN_MAX_BYTES, 'search run'), 'search run')
    attempts = load_json(read_bounded(root/'attempts.json', epmc.ATTEMPT_METADATA_MAX_BYTES, 'attempts'), 'attempts')
    _, protocol = load_protocol(root/'protocol.json')
    return {'directory':root, 'run':run, 'attempts':attempts, 'protocol':protocol, 'result':result}


def _boundary(parent):
    run = parent['run']
    if (run['status'] != 'bounded' or run['termination_reason'] not in BOUNDARY_REASONS or
            run['unconsumed'] or run['terminal_seen'] or not parent['attempts'] or
            run['diagnostics'] != [run['termination_reason']]):
        fail('parent must end at a clean fully consumed nonterminal page boundary')
    last = parent['attempts'][-1]
    if (last['http_status'] != 200 or not last['body_complete'] or last['transport_error'] or
            last['truncated'] or last['read_deadline'] or last.get('headers_truncated')):
        fail('parent last attempt is not a fully accepted page')
    data = load_json(read_bounded(parent['directory']/last['body']['path'],
                                 parent['protocol']['resource_policy']['api']['max_response_bytes']+1,
                                 'last page'), 'last page')
    cursor = data.get('nextCursorMark')
    if type(cursor) is not str or not cursor: fail('parent lacks a continuation cursor')
    return cursor


def _expanded(parent, protocol):
    old = parent['protocol']
    old_api = old['resource_policy']['api']; new_api = protocol['resource_policy']['api']
    # Only the four cumulative limits may change. Every scientific declaration,
    # other query, approval, fixed paging/retry/timeout and import limit stays exact.
    comparison = json.loads(json.dumps(protocol))
    comparison['resource_policy']['api'] = old_api
    if json_bytes(comparison) != json_bytes(old): fail('continuation changed protocol meaning or fixed resource policy')
    for key in old_api:
        if key in EXPANDABLE:
            if new_api[key] < old_api[key]: fail('cumulative resource limits cannot be lowered or reset')
        elif new_api[key] != old_api[key]: fail('fixed API policy changed')
    if not any(new_api[k] > old_api[k] for k in EXPANDABLE):
        fail('continuation requires explicitly expanded cumulative resource policy')
    cursor = _boundary(parent)
    state = epmc.Reducer(protocol, parent['run']['query_id'])
    # Replay original bytes with the expanded policy. This proves old timeout,
    # pageSize, prefix budget and retry semantics remain exactly compatible.
    for attempt in parent['attempts']:
        body = read_bounded(parent['directory']/attempt['body']['path'],
                            old_api['max_response_bytes']+1, 'parent body')
        state.apply(attempt, body); state.finish_attempt(attempt)
    if (state.status is not None or state.cursor != cursor or state.page_attempt or
            len(state.records) != parent['run']['normalized_occurrence_count']):
        fail('expanded policy cannot continue the original accepted boundary')
    action, _ = state.action(parent['run']['elapsed_seconds'])
    if action == 'terminal': fail('expanded policy still prevents continuation')
    return state, cursor


def _manifest(parent, kind, parent_receipt, capture):
    return {'schema_version':'epmc-continuation/1',
            'parent':{'kind':kind,'receipt':parent_receipt}, 'capture':capture,
            'previous_attempt_count':len(parent['attempts']),
            'previous_elapsed_seconds':parent['run']['elapsed_seconds'],
            'next_cursor':_boundary(parent), 'timing_semantics':TIMING, 'limitations':LIMITATIONS}


def _validate(root, expected, depth):
    if depth > MAX_DEPTH: fail('continuation ancestry depth limit exceeded')
    entries = {p.name for p in root.iterdir()}
    if 'continuation.json' not in entries:
        return _native(root, expected), 'search-run/1'
    if entries != {'parent','capture','continuation.json'}: fail('continuation has extra or missing closure entries')
    raw = read_bounded(root/'continuation.json', MANIFEST_MAX_BYTES, 'continuation manifest')
    receipt = make_pin('continuation.json',raw)
    if expected is not None and receipt['sha256'] != expected: fail('continuation differs from expected external receipt')
    manifest = load_json(raw,'continuation'); exact_keys(manifest,KEYS,'continuation')
    exact_keys(manifest['parent'],{'kind','receipt'},'continuation parent')
    kind = manifest['parent']['kind']
    if kind not in ('search-run/1','epmc-continuation/1'): fail('unsupported continuation parent kind')
    pname = 'search-run.json' if kind == 'search-run/1' else 'continuation.json'
    validate_pin(manifest['parent']['receipt'],pname); validate_pin(manifest['capture'],'search-run.json')
    parent, actual_kind = _validate(root/'parent',manifest['parent']['receipt']['sha256'],depth+1)
    if kind != actual_kind: fail('continuation parent kind mismatch')
    parent_raw=read_bounded(root/'parent'/pname,epmc.SEARCH_RUN_MAX_BYTES,'parent receipt')
    if make_pin(pname,parent_raw)!=manifest['parent']['receipt']: fail('parent receipt bytes mismatch')
    capture = _native(root/'capture',manifest['capture']['sha256'])
    if capture['result']['search_run'] != manifest['capture']: fail('capture receipt bytes mismatch')
    _expanded(parent,capture['protocol'])
    count = len(parent['attempts'])
    if len(capture['attempts']) <= count or json_bytes(capture['attempts'][:count]) != json_bytes(parent['attempts']):
        fail('successor does not preserve the exact original attempt prefix')
    for attempt in parent['attempts']:
        pin=attempt['body']; name=pin['path']
        parent_body=read_bounded(parent['directory']/name,pin['bytes'],'parent raw prefix')
        capture_body=read_bounded(capture['directory']/name,pin['bytes'],'successor raw prefix')
        if (make_pin(name,parent_body)!=pin or make_pin(name,capture_body)!=pin or
                parent_body!=capture_body):
            fail('successor raw prefix differs from pinned parent')
    old,new = parent['run'],capture['run']
    if (new['query_id']!=old['query_id'] or new['started_at']!=old['started_at'] or
            new['elapsed_seconds']<old['elapsed_seconds'] or
            capture['attempts'][count]['start_elapsed']<old['elapsed_seconds']):
        fail('successor reset query identity or cumulative active time')
    if old['transport_mode']=='injected_test' and new['transport_mode']!='injected_test':
        fail('successor upgraded synthetic transport origin')
    if old['timing_mode']=='injected_test' and new['timing_mode']!='injected_test':
        fail('successor upgraded synthetic timing origin')
    if new['timing_mode']=='actual_monotonic': fail('continuation must label segmented timing honestly')
    expected_manifest = _manifest(parent,kind,manifest['parent']['receipt'],manifest['capture'])
    if json_bytes(manifest) != json_bytes(expected_manifest): fail('continuation metadata fails ancestry replay')
    capture['continuation_receipt']=receipt
    return capture,'epmc-continuation/1'


def validate(directory, expected_sha256=None):
    root,_ = _inventory(directory)
    capture,kind = _validate(root,expected_sha256,1)
    if kind!='epmc-continuation/1': fail('expected a continuation wrapper')
    return {'valid':True,'continuation':capture['continuation_receipt'],
            'search_run':capture['result']['search_run'],'status':capture['run']['status'],
            'normalized_occurrence_count':capture['run']['normalized_occurrence_count']}


def resume(parent_directory, protocol_path, out, *, expected_parent_sha256,
           transport=None, clock=None, sleeper=None):
    if expected_parent_sha256 is None: fail('external parent receipt is required')
    parent_root,files = _inventory(parent_directory)
    parent,kind = _validate(parent_root,expected_parent_sha256,2)
    protocol_raw,protocol = load_protocol(protocol_path)
    state,_ = _expanded(parent,protocol)
    destination = safe_path(out)
    if destination==parent_root or parent_root in destination.parents or destination in parent_root.parents:
        fail('continuation output must not overlap its parent')
    # Bound copying plus successor growth. The final tree is checked again before sealing.
    if sum(files.values())*2 > MAX_TREE_BYTES: fail('continuation copy exceeds tree byte limit')
    root=reserve_output(destination)
    try:
        _copy_snapshot(parent_root,root/'parent',files)
        # Revalidate copied input before requests; never execute unverified copied bytes.
        copied, copied_kind = _validate(root/'parent',expected_parent_sha256,1)
        if copied_kind!=kind: fail('parent kind changed during copy')
        state,_ = _expanded(copied,protocol)
        result = epmc._execute(protocol_raw,protocol,parent['run']['query_id'],root/'capture',state,
                              seed=copied,transport=transport,clock=clock,sleeper=sleeper)
        pname = 'search-run.json' if kind=='search-run/1' else 'continuation.json'
        parent_receipt=make_pin(pname,read_bounded(root/'parent'/pname,epmc.SEARCH_RUN_MAX_BYTES,'parent receipt'))
        manifest=_manifest(copied,kind,parent_receipt,result['search_run'])
        _inventory(root)
        epmc.write_json_bounded(root/'continuation.json',manifest,MANIFEST_MAX_BYTES)
        checked=validate(root)
        return {'continuation':checked['continuation'],'search_run':checked['search_run'],'status':checked['status']}
    except BaseException:
        # Keep every attempt and copied parent as diagnostic evidence; unsealed wrappers fail validation.
        raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    execute=commands.add_parser('resume'); execute.add_argument('--parent',required=True)
    execute.add_argument('--protocol',required=True); execute.add_argument('--out',required=True)
    execute.add_argument('--expected-parent-sha256',required=True)
    check=commands.add_parser('validate'); check.add_argument('directory'); check.add_argument('--expected-sha256')
    args=parser.parse_args(argv)
    try:
        result=(resume(args.parent,args.protocol,args.out,expected_parent_sha256=args.expected_parent_sha256)
                if args.command=='resume' else validate(args.directory,args.expected_sha256))
        sys.stdout.write(json_bytes(result).decode())
        return 1 if args.command=='resume' and result['status'] in ('failed','anomalous') else 0
    except (ContractError,OSError,UnicodeError,RecursionError) as error:
        sys.stderr.write('error: %s\n'%error); return 2


if __name__=='__main__': sys.exit(main())
