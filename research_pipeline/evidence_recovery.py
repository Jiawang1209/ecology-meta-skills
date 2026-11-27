"""Bounded source-gap recovery ledger with explicitly authorized local callbacks.

No dispatcher, model SDK, scientific adoption or analysis eligibility decision.
Receipts attest local callback execution, not actor/model truth or source meaning.
See evidence-recovery-workflow.md for crash, integrity and physical-reader limits.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil

from . import review_support as io
from . import source_discovery as discovery
from . import raw_units as raw
import file_readings

PLAN = 'evidence-recovery-plan@1'
VERSION = 'evidence-recovery-ledger@1'
ACTIONS = dict(not_read='bounded_read', unread='bounded_read', unreadable='alternative_read',
               unclear_unit='context_review', unclear_statistic='context_review',
               conflicting='context_review', unknown='context_review', not_reported='document_gap')
OUTCOMES = {'resolved', 'unknown', 'not_reported', 'conflicting', 'failed'}


def _exact(value, keys, label):
    io.require(type(value) is dict and set(value) == set(keys), 'Invalid '+label+' keys')


def _list(value, label, minimum=0, maximum=1000):
    io.require(type(value) is list and minimum <= len(value) <= maximum, 'Invalid bounded '+label)


def _ids(rows, key, label):
    _list(rows, label, 1)
    names = [raw._id(r.get(key), label+' ID') for r in rows if type(r) is dict]
    io.require(len(names) == len(rows) and len(set(names)) == len(names), 'Duplicate/invalid '+label)


def _evidence(rows, sources, base, required=False):
    _list(rows, 'source evidence', int(required), 100)
    physical = []
    for evidence in rows:
        _exact(evidence, ('source_id', 'locator', 'quote'), 'source evidence')
        sid = evidence['source_id'];io.text(evidence['quote'], 'source quote')
        io.require(type(sid) is str and sid in sources and sources[sid]['status'] == 'available',
                   'Evidence requires available frozen source bytes')
        locator = evidence['locator'];io.require(type(locator) is dict, 'Evidence locator must be an object')
        if locator.get('kind') == 'document':
            _exact(locator, ('kind', 'location'), 'declared document locator')
            io.text(locator['location'], 'declared document location');physical.append(False);continue
        source = sources[sid];path = io.check_pin(base, source['pin'])
        if path.suffix.lower() == '.pdf':
            # The existing bounded PDF reader and evidence verifier own PDF lines.
            record = dict(source_id=sid, path=source['pin']['path'], sha256=source['pin']['sha256'])
            physical.append(raw._evidence(evidence, {sid:record}, {sid:raw._read(record, base)}))
        else:
            entry = file_readings.reader_plan([source['pin']])[0]
            parsed = file_readings.parse_file(path, entry)
            io.require(parsed['status'] in ('read', 'partial'), 'Physical evidence reader unavailable or failed')
            channels = [text for loc,text in file_readings._channels(parsed) if loc == locator]
            io.require(len(channels) == 1 and evidence['quote'] in channels[0],
                       'Evidence quote differs from physical source or locator')
            physical.append(True)
    return physical


def _readings(rows, sources, base):
    _list(rows, 'whole alternative readings', 0, 100)
    seen = set();physical = []
    for row in rows:
        _exact(row, ('reading_id', 'fields', 'evidence'), 'whole alternative reading')
        rid = raw._id(row['reading_id'], 'reading ID')
        io.require(rid not in seen, 'Duplicate alternative reading ID');seen.add(rid)
        fields = row['fields']
        io.require(type(fields) is dict and fields and set(fields) <= discovery.IDENTITY | discovery.NUMERIC,
                   'Reading requires supported typed source fields')
        for name, value in fields.items():
            discovery._typed(value, name in discovery.NUMERIC, name)
        physical.append(any(_evidence(row['evidence'], sources, base, required=True)))
    return physical


def _plan(plan):
    _exact(plan, ('schema_version', 'question', 'policy', 'handlers', 'sources', 'items'), 'recovery plan')
    io.require(plan['schema_version'] == PLAN, 'Unsupported recovery plan version');io.text(plan['question'], 'question')
    policy = plan['policy'];_exact(policy, ('max_total_attempts', 'max_attempts_per_item'), 'explicit recovery policy')
    for key, maximum in (('max_total_attempts', 1000), ('max_attempts_per_item', 100)):
        io.require(type(policy[key]) is int and 1 <= policy[key] <= maximum, 'Invalid explicit recovery budget')
    _ids(plan['sources'], 'source_id', 'sources');_ids(plan['items'], 'item_id', 'items')
    _list(plan['handlers'], 'handler roster', 0, 100)
    names = set()
    for handler in plan['handlers']:
        _exact(handler, ('handler_id', 'authorized', 'available'), 'handler')
        hid = raw._id(handler['handler_id'], 'handler ID')
        io.require(hid not in names, 'Duplicate handler');names.add(hid)
        io.require(type(handler['authorized']) is bool and type(handler['available']) is bool,
                   'Explicit handler authorization and availability required')
    for source in plan['sources']:
        if 'path' in source:
            _exact(source, ('source_id', 'path'), 'available source');io.text(source['path'], 'source path')
        else:
            _exact(source, ('source_id', 'status', 'reason'), 'unavailable source')
            io.require(source['status'] == 'unavailable', 'Unsupported inventory source status');io.text(source['reason'], 'source unavailability reason')
    sids = {s['source_id'] for s in plan['sources']}
    for item in plan['items']:
        _exact(item, ('item_id', 'status', 'source_ids', 'requested_fields', 'rationale', 'evidence', 'alternatives', 'replication', 'membership'), 'recovery item')
        io.require(item['status'] in ACTIONS, 'Unsupported recovery gap status');io.text(item['rationale'], 'gap rationale')
        _list(item['source_ids'], 'item source IDs', 1, 100)
        io.require(all(type(s) is str and s in sids for s in item['source_ids']) and
                   len(item['source_ids']) == len(set(item['source_ids'])), 'Unknown/duplicate item source')
        requested = item['requested_fields'];_list(requested, 'requested fields', 0, 100)
        io.require(all(type(name) is str and name in discovery.IDENTITY | discovery.NUMERIC for name in requested) and
                   len(requested) == len(set(requested)), 'Unknown/duplicate requested field')
        io.require(item['status'] not in ('unclear_unit','unclear_statistic') or requested,
                   'Unclear field gap requires explicit requested fields')
        io.require(item['replication'] in ('biological', 'technical', 'unknown'), 'Unsupported replication basis')
        membership = item['membership'];_exact(membership, ('status', 'missing_members', 'missing_components'), 'membership')
        io.require(membership['status'] in ('complete', 'incomplete', 'unknown', 'not_applicable'), 'Invalid membership status')
        for key in ('missing_members', 'missing_components'):
            _list(membership[key], key, 0, 10000)
            for name in membership[key]:io.text(name, key)
            io.require(len(set(membership[key])) == len(membership[key]), 'Duplicate missing membership')
        missing = bool(membership['missing_members'] or membership['missing_components'])
        io.require(not missing or membership['status'] == 'incomplete', 'Missing membership cannot be declared complete')
        io.require(membership['status'] != 'incomplete' or missing, 'Incomplete membership must retain missing members/components')


def _sync_directory(path):
    descriptor = os.open(str(path), os.O_RDONLY)
    try:os.fsync(descriptor)
    finally:os.close(descriptor)


def _exclusive(path, value):
    """Never overwrite an existing receipt; persist bytes before dispatch."""
    path = Path(path)
    with path.open('x', encoding='utf-8') as stream:
        stream.write(io.canonical(value)+'\n');stream.flush();os.fsync(stream.fileno())
    _sync_directory(path.parent)


def _envelope(payload):
    return dict(payload=payload, sha256=io.fingerprint(payload))


def _receipt(path):
    value = io.load(path);_exact(value, ('payload', 'sha256'), 'receipt envelope')
    io.require(value['sha256'] == io.fingerprint(value['payload']), 'Corrupt recovery receipt')
    return value['payload']


def freeze(plan_path, out):
    """Create a fresh ledger version; never touch source originals or old ledgers."""
    path = Path(plan_path).absolute();plan = io.load(path);_plan(plan)
    inputs = []
    for source in plan['sources']:
        if 'path' in source:
            src = Path(source['path']);src = src if src.is_absolute() else path.parent/src
            io.require(src.is_file() and not src.is_symlink(), 'Expected regular source file')
            io.require(src.stat().st_size <= 32*1024*1024, 'Recovery source exceeds 32 MiB')
            inputs.append(src.resolve())
    out = Path(out).absolute()
    io.require(not any(out == p or out in p.parents for p in [path]+inputs), 'Output overlaps recovery input')
    with io.publish(out) as stage:
        shutil.copyfile(path, stage/'plan.original.json');sources = []
        for index, source in enumerate(plan['sources']):
            if 'path' not in source:sources.append(copy.deepcopy(source));continue
            src = Path(source['path']);src = src if src.is_absolute() else path.parent/src
            name = f'sources/{index:04d}'+src.suffix.lower();dest = stage/name;dest.parent.mkdir(exist_ok=True)
            before = io.ex.digest(src);shutil.copyfile(src, dest)
            io.require(before == io.ex.digest(dest) == io.ex.digest(src), 'Source changed during freezing')
            sources.append(dict(source_id=source['source_id'],status='available',pin=io.pin(stage,name)))
        _exclusive(stage/'manifest.json', dict(schema_version=VERSION,plan_pin=io.pin(stage,'plan.original.json'),sources=sources))
        _exclusive(stage/'journal.json', _envelope(dict(reservations=[])))
        (stage/'attempts').mkdir()
        validate(stage/'manifest.json')
    return out/'manifest.json'


def _result(result, sources, base, requested_fields=()):
    io.require(type(result) is dict, 'Invalid handler result')
    keys = {'outcome', 'reason', 'attribution', 'readings'}
    io.require(set(result) in (keys, keys | {'error'}), 'Invalid handler result keys')
    io.require(result['outcome'] in OUTCOMES, 'Unsupported recovery outcome');io.text(result['reason'], 'result reason')
    _exact(result['attribution'], ('actor', 'method'), 'handler result attribution')
    for value in result['attribution'].values():io.text(value, 'handler attribution')
    physical = _readings(result['readings'], sources, base)
    if result['outcome'] == 'not_reported':
        io.require(result['readings'], 'Inspected absence requires source evidence')
    if result['outcome'] == 'resolved':
        io.require(physical and all(physical), 'Every resolved reading requires physically supported source evidence')
        for reading in result['readings']:
            io.require(set(requested_fields) <= set(reading['fields']), 'Resolved reading omits requested source fields')
            statuses = [field['status'] for field in reading['fields'].values()]
            io.require('reported' in statuses and all(status in ('reported','not_applicable') for status in statuses),
                       'Resolved reading must establish known fields; unknowns remain unresolved')
            for key in ('n','analysed_n','sampled_n','design_n'):
                count = reading['fields'].get(key)
                io.require(count is None or count['status'] != 'reported' or count.get('count_basis') == 'biological',
                           'Resolved count requires explicit biological basis; no technical count upgrade')
    if 'error' in result:
        io.require(result['outcome'] == 'failed', 'Only failed result can carry error')
        _exact(result['error'], ('type', 'message'), 'callback error')
        for value in result['error'].values():io.text(value, 'callback error')


def _base(manifest):
    path = Path(manifest).absolute();base = path.parent
    io.require(path.name == 'manifest.json' and not path.is_symlink(), 'Expected recovery manifest.json')
    manifest = io.load(path);_exact(manifest, ('schema_version', 'plan_pin', 'sources'), 'recovery manifest')
    io.require(manifest['schema_version'] == VERSION, 'Unsupported recovery ledger version')
    plan = io.load(io.check_pin(base, manifest['plan_pin']));_plan(plan)
    io.require(manifest['plan_pin']['path'] == 'plan.original.json', 'Invalid frozen plan path')
    io.require(len(manifest['sources']) == len(plan['sources']), 'Inventory differs from frozen plan')
    sources = {};files = {'manifest.json', 'plan.original.json', 'journal.json'}
    for index, (source, original) in enumerate(zip(manifest['sources'],plan['sources'])):
        if 'path' not in original:io.require(source == original, 'Unavailable source inventory changed')
        else:
            _exact(source, ('source_id', 'status', 'pin'), 'frozen source')
            name = f'sources/{index:04d}'+Path(original['path']).suffix.lower()
            io.require(source['source_id'] == original['source_id'] and source['status'] == 'available' and source['pin']['path'] == name,
                       'Frozen source inventory changed')
            io.check_pin(base, source['pin']);files.add(name)
        sources[source['source_id']] = source
    for item in plan['items']:
        restricted = {sid:sources[sid] for sid in item['source_ids']}
        claim = item['status'] == 'not_reported' or item['replication'] == 'technical' or item['membership']['status'] == 'incomplete'
        _evidence(item['evidence'], restricted, base, required=claim)
        _readings(item['alternatives'], restricted, base)
    return base, plan, sources, files


def _disposition(item, used, total, policy):
    if item['state'] == 'uncertain':return 'uncertain'
    if item['replication'] == 'technical':return 'ineligible_technical'
    if item['original_status'] == 'not_reported' or item['state'] == 'not_reported':return 'documented_gap'
    if item['state'] == 'resolved':return 'resolved_candidate'
    if total >= policy['max_total_attempts'] or used >= policy['max_attempts_per_item']:return 'exhausted'
    return 'ready'


def validate(manifest, *, _allow_reservation_lock=False):
    """Replay all frozen inputs and immutable receipts without calling handlers."""
    base, plan, sources, files = _base(manifest)
    journal = _receipt(base/'journal.json');_exact(journal, ('reservations',), 'recovery journal')
    _list(journal['reservations'], 'reservations', 0, plan['policy']['max_total_attempts'])
    items = {i['item_id']:dict(copy.deepcopy(i), original_status=i['status'], action=ACTIONS[i['status']],
             state='pending', attempts=[], analysis_adopted=False,
             eligibility_note='blocked_membership_requires_existing_raw_unit_validation'
             if i['membership']['status'] in ('incomplete','unknown') else
             'technical_replication_ineligible' if i['replication'] == 'technical' else
             'Recovery provides evidence only; existing adoption rules still apply') for i in plan['items']}
    history = [];seen = set()
    for index, pin in enumerate(journal['reservations']):
        name = f'attempts/{index:06d}/reservation.json';io.require(pin.get('path') == name, 'Reservation sequence mismatch')
        reservation = _receipt(io.check_pin(base, pin));files.add(name)
        _exact(reservation, ('schema_version', 'item_id', 'attempt_id', 'handler_id', 'action', 'simulate', 'history_digest'), 'reservation')
        io.require(reservation['schema_version'] == VERSION, 'Unsupported reservation version')
        for key in ('attempt_id','handler_id'):raw._id(reservation[key], key)
        io.require(type(reservation['simulate']) is bool, 'Invalid simulation mode')
        aid = reservation['attempt_id'];iid = reservation['item_id']
        io.require(aid not in seen and iid in items, 'Reused attempt ID or unknown item');seen.add(aid)
        item = items[iid]
        io.require(_disposition(item,len(item['attempts']),index,plan['policy']) == 'ready', 'Reservation bypasses bounded recovery state')
        io.require(reservation['action'] == item['action'] and reservation['history_digest'] == io.fingerprint(history), 'Reservation binding/history mismatch')
        result_path = base/name.replace('reservation.json','result.json')
        receipt = dict(reservation=reservation, execution='uncertain', disposition='uncertain', result=None,
                       reason='Reserved invocation has no completed result; execution remains uncertain')
        if result_path.exists():
            receipt = _receipt(result_path);files.add(result_path.relative_to(base).as_posix())
            _exact(receipt, ('reservation', 'execution', 'disposition', 'result', 'reason'), 'attempt result receipt')
            io.require(receipt['reservation'] == reservation, 'Result reservation mismatch')
            io.text(receipt['reason'], 'execution reason')
            io.require(receipt['execution'] in ('called','not_called','simulated','unavailable'), 'Invalid execution attribution')
            io.require(receipt['execution'] == 'simulated' if reservation['simulate'] else
                       receipt['execution'] != 'simulated', 'Execution conflicts with simulation reservation')
            handler = next((h for h in plan['handlers'] if h['handler_id'] == reservation['handler_id']), None)
            available = any(sources[s]['status'] == 'available' for s in item['source_ids'])
            if receipt['execution'] == 'called':
                io.require(handler is not None and handler['authorized'] and handler['available'] and available,
                           'Actual invocation lacks frozen handler/source authorization')
                _result(receipt['result'], {sid:sources[sid] for sid in item['source_ids']}, base, item['requested_fields'])
                io.require(receipt['disposition'] == receipt['result']['outcome'], 'Outcome disposition mismatch')
            elif receipt['execution'] == 'not_called':
                io.require(handler is not None and handler['authorized'] and handler['available'] and available,
                           'Preflight failure lacks frozen handler/source authorization')
                # A consumed preflight failure attests no scientific observation.
                _result(receipt['result'], {sid:sources[sid] for sid in item['source_ids']}, base)
                io.require(receipt['disposition'] == receipt['result']['outcome'] == 'failed' and
                           receipt['result']['readings'] == [] and 'error' in receipt['result'] and
                           receipt['reason'] == 'Pre-dispatch source validation failed; callback not called' and
                           receipt['result']['attribution'] == dict(actor='evidence-recovery@1',method='local execution/evidence validation'),
                           'Uncalled preflight failure cannot claim scientific results')
            else:
                io.require(receipt['result'] is None and receipt['disposition'] == 'unknown', 'Uncalled result cannot claim scientific outcome')
        item['attempts'].append(receipt)
        item['state'] = receipt['result']['outcome'] if receipt['result'] else 'uncertain' if receipt['execution'] == 'uncertain' else 'unknown'
        history.append(reservation)
    total = len(history)
    for item in items.values():item['disposition'] = _disposition(item,len(item['attempts']),total,plan['policy'])
    actual = set()
    for path in base.rglob('*'):
        io.require(not path.is_symlink(), 'Recovery ledger cannot contain symlinks')
        if path.is_file():actual.add(path.relative_to(base).as_posix())
    allowed = {'.reservation.lock'} if _allow_reservation_lock else set()
    io.require(actual - allowed == files, 'Extra/missing recovery ledger files or interrupted reservation lock')
    return dict(schema_version=VERSION, question=plan['question'], items=list(items.values()),
                budget=dict(used_total=total,policy=copy.deepcopy(plan['policy'])), history_digest=io.fingerprint(history),
                sources=copy.deepcopy(list(sources.values())))


def _failure(exc, reason='Local callback or returned evidence failed validation'):
    message = str(exc) or type(exc).__name__
    return dict(outcome='failed', reason=reason,
                attribution=dict(actor='evidence-recovery@1',method='local execution/evidence validation'),
                readings=[], error=dict(type=type(exc).__name__,message=message[:4000]))


def attempt(manifest, item_id, attempt_id, handler_id, handlers, *, simulate=False):
    """Reserve once, call one authorized available local callback, retain result.

    handlers maps frozen handler IDs to callables(context). No shell/SDK lookup.
    BaseException interruption leaves a consumed uncertain reservation forever;
    a fresh ID cannot retry that item automatically. Other items can continue.
    """
    raw._id(attempt_id, 'attempt ID');raw._id(handler_id, 'handler ID')
    io.require(type(simulate) is bool and type(handlers) is dict, 'Explicit callback mapping/simulation required')
    base = Path(manifest).absolute().parent
    lock = base/'.reservation.lock'
    descriptor = os.open(str(lock), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    try:
        state = validate(manifest, _allow_reservation_lock=True);item = next((i for i in state['items'] if i['item_id'] == item_id), None)
        io.require(item is not None, 'Unknown recovery item')
        for other in state['items']:
            for receipt in other['attempts']:
                reservation = receipt['reservation']
                if reservation['attempt_id'] == attempt_id:
                    io.require(reservation['item_id'] == item_id and reservation['handler_id'] == handler_id and reservation['simulate'] == simulate,
                               'Attempt ID reused with different binding')
                    return copy.deepcopy(receipt)
        if item['disposition'] != 'ready':
            return dict(execution='not_called',disposition=item['disposition'],result=None)
        index = state['budget']['used_total'];directory = base/f'attempts/{index:06d}';directory.mkdir()
        reservation = dict(schema_version=VERSION,item_id=item_id,attempt_id=attempt_id,handler_id=handler_id,
                           action=item['action'],simulate=simulate,history_digest=state['history_digest'])
        _exclusive(directory/'reservation.json', _envelope(reservation))
        journal = _receipt(base/'journal.json');journal['reservations'].append(io.pin(base,(directory/'reservation.json').relative_to(base).as_posix()))
        temporary = base/'journal.next.json';_exclusive(temporary, _envelope(journal))
        os.replace(temporary,base/'journal.json');_sync_directory(base)
    finally:
        lock.unlink();_sync_directory(base)
    plan = io.load(base/'plan.original.json')
    handler = next((h for h in plan['handlers'] if h['handler_id'] == handler_id),None)
    callback = handlers.get(handler_id)
    available = [dict(source_id=s['source_id'],path=str(base/s['pin']['path']),sha256=s['pin']['sha256'])
                 for s in state['sources'] if s['source_id'] in item['source_ids'] and s['status'] == 'available']
    reason = ('No frozen handler roster entry' if handler is None else
              'Frozen handler not authorized' if not handler['authorized'] else
              'Frozen handler unavailable' if not handler['available'] else
              'No available frozen source' if not available else
              'No callable supplied for frozen handler')
    receipt = dict(reservation=reservation,execution='simulated' if simulate else 'unavailable',
                   disposition='unknown',result=None,
                   reason='Simulation requested; callback not called' if simulate else reason)
    if not simulate and handler and handler['authorized'] and handler['available'] and callable(callback) and available:
        try:
            # Preflight is not callback execution, even if it fails transiently.
            _, _, sources, _ = _base(manifest)
            context = dict(item=copy.deepcopy(item),action=item['action'],sources=available,
                           attempt_id=attempt_id,handler_id=handler_id)
        except Exception as exc:
            receipt.update(execution='not_called',reason='Pre-dispatch source validation failed; callback not called')
            result = _failure(exc, reason='Pre-dispatch source validation failed')
        else:
            receipt['execution'] = 'called';receipt['reason'] = 'Local callback was invoked'
            try:
                result = copy.deepcopy(callback(context))
                _, _, sources, _ = _base(manifest)
                _result(result,{sid:sources[sid] for sid in item['source_ids']},base,item['requested_fields'])
            except Exception as exc:result = _failure(exc)
        receipt.update(result=result,disposition=result['outcome'])
    _exclusive(directory/'result.json', _envelope(receipt))
    validate(manifest)
    return copy.deepcopy(receipt)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='command',required=True)
    freeze_parser=commands.add_parser('freeze');freeze_parser.add_argument('plan');freeze_parser.add_argument('out')
    check=commands.add_parser('validate');check.add_argument('manifest')
    args=parser.parse_args(argv)
    result=freeze(args.plan,args.out) if args.command == 'freeze' else validate(args.manifest)
    print(json.dumps(str(result) if isinstance(result,Path) else result,ensure_ascii=False,indent=2))


if __name__ == '__main__':main()
