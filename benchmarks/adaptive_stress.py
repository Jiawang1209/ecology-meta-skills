"""Drive real adaptive state and V1 artifacts with an explicitly simulated host.

No models are invoked, no PDF accuracy is measured. Each fake reader emits a
controlled synthetic fixture into its own real attempt output; validators,
source pins, claim/stop/return fences and comparison/selection run normally.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))
from research_pipeline import adaptive_dispatch as dispatch
from research_pipeline import adaptive_project as project
from research_pipeline import dual_agent_review as dual
from research_pipeline import review_support as io


def now():
    return datetime.now(timezone.utc).isoformat()


def fixture(payload,handle,number,dispute_every,unknown_every):
    out=Path(payload['output_dir'])
    session=dual.validate(payload['session_manifest'])
    target=session['coverage'][0]
    source=session['sources'][0]
    path=Path(payload['session_manifest']).parent/source['path']
    evidence=[dict(source_id='S1',locator='Synthetic fixture, one line',
                   quote=path.read_text().strip())]
    def reported(value):
        return dict(value=value,status='reported',evidence=evidence)
    def missing():
        return dict(value=None,status='unclear',reason='Synthetic intentionally unresolved field.',evidence=[])
    def count():
        return dict(reported(3),count_unit='plot',scope='per group at final sampling')
    n=missing() if unknown_every and number%unknown_every==0 else count()
    mean=11 if payload['stage']=='R' and dispute_every and number%dispute_every==0 else 10
    data=dict(schema_version='1.1',protocol=dict(question='Synthetic engineering fixture, not a paper.',
        inclusion_criteria=[],exclusion_criteria=[],outcomes=['MBC'],decisions_pending=[],
        coverage=session['coverage']),sources=[dict(source_id='S1',path=str(path),
        sha256=source['sha256'],access='full_text',notes='Synthetic fixture only.')],
        studies=[dict(study_id=target['study_id'],source_ids=['S1'],eligibility='uncertain',
            eligibility_reason='Synthetic engineering object, not scientific eligibility.',
            fields=dict(design=reported('Synthetic controlled plot experiment'),experimental_unit=reported('plot')))],
        observations=[dict(observation_id=target['observation_id'],study_id=target['study_id'],
            comparison_id='C1',group_id=target['group_id'],timepoint_id=target['timepoint_id'],
            fields=dict(outcome=reported('MBC'),group=reported('Control'),unit=reported('mg/kg'),
                timepoint=reported('final'),experimental_unit=reported('plot'),mean=reported(mean),
                sd=missing(),se=reported(1),error_type=reported('SE'),design_n=count(),sampled_n=count(),
                analysed_n=n,n=n),review=dict(status='unreviewed',reviewer=None,notes='Simulated reader.'))],
        issues=[])
    io.write_json(out/'extraction.json',data)
    io.write_json(out/'submission.json',dict(role=payload['role'],actor=handle,source_only=True,
                  extraction_path='extraction.json',figures={}))
    return out/'submission.json'


def fake_return(payload,handle,number,dispute_every,unknown_every):
    if payload['stage']!='A':
        return fixture(payload,handle,number,dispute_every,unknown_every)
    comparison=dual.validate(payload['comparison_manifest'])
    source=dual.validate(payload['session_manifest'])['sources'][0]
    text=(Path(payload['session_manifest']).parent/source['path']).read_text().strip()
    decisions=[dict(record_id=r['record_id'],choice='extractor',
        reason='Synthetic injected R error; choose the complete source-backed fixture reading.',
        evidence=[dict(source_id='S1',locator='Synthetic fixture line1',quote=text)])
        for r in comparison['records'] if r['status'] not in ('agreed','agreed_unknown')]
    path=Path(payload['output_dir'])/'decisions.json'
    io.write_json(path,dict(comparison_id=comparison['comparison_id'],actor=handle,decisions=decisions))
    return path


def run(out,papers=20,capacity=8,dispute_every=0,unknown_every=0,reserve_callback=None):
    for name,value,minimum in (('papers',papers,1),('capacity',capacity,1),
                               ('dispute_every',dispute_every,0),('unknown_every',unknown_every,0)):
        if type(value) is not int or value<minimum:
            raise ValueError(name+' is outside the integer range')
    out=Path(out).absolute()
    if out.exists():
        raise ValueError('New benchmark output required')
    out.mkdir(parents=True)
    start=time.perf_counter()
    items=[]
    for i in range(1,papers+1):
        pid=f'P{i:04d}';base=out/'inputs'/pid;base.mkdir(parents=True)
        (base/'source.txt').write_text('Synthetic MBC mean10 SE1 mg/kg; n3 independent plots at final sampling.\n')
        coverage=[dict(observation_id=pid+'-O1',study_id=pid,group_id='Control',timepoint_id='Final',target_outcome='MBC')]
        io.write_json(base/'plan.json',dict(schema_version='dual-agent-plan@1',question='Synthetic '+pid,
            sources=[dict(source_id='S1',path='source.txt')],coverage=coverage,figure_panels=[],pixel_tolerance=2))
        items.append(dict(paper_id=pid,plan_path='inputs/'+pid+'/plan.json',material_gaps=[]))
    io.write_json(out/'spec.json',dict(schema_version='adaptive-dual-project@1',project_id='synthetic-stress',
        execution_mode='simulation',papers=items,policy=dict(max_in_flight=None,max_agent_calls=papers*3+4,
        max_attempts_per_stage=1,max_adjudications_per_paper=1)))
    manifest=project.init_project(out/'spec.json',out/'project')
    cap=dict(host_limit=capacity,external_active=0,configured_limit=None,resource_limit=None,
             source='synthetic host capacity fixture; not observed native host',observed_at=now())
    active=[]
    peak=0;completed=0;cycles=0
    while True:
        while True:
            payload=(dispatch.reserve_next(manifest,cap) if reserve_callback is None
                     else reserve_callback(manifest,cap))
            if payload is None:
                break
            handle='simulation:'+payload['attempt_id']
            project.bind(manifest,payload['attempt_id'],handle)
            active.append((payload,handle))
            peak=max(peak,len(active))
        if not active:
            state=project.status(manifest)
            if state['ready_actions']:
                raise AssertionError('Runnable tasks stalled under available fixture capacity')
            break
        # Vary fake completion order without sleeping or simulating actual tools.
        index=0 if cycles%3 else len(active)-1
        payload,handle=active.pop(index)
        number=int(payload['paper_id'][1:])
        path=fake_return(payload,handle,number,dispute_every,unknown_every)
        project.observe(manifest,payload['attempt_id'],dict(state='stopped',
            source='Synthetic host completion fixture; no actual model',observed_at=now()))
        project.submit(manifest,payload['attempt_id'],path)
        project.advance(manifest,payload['paper_id'])
        cycles+=1
        if cycles>papers*4+10:
            raise AssertionError('Unbounded simulation loop')
        if cycles%100==0:
            print(json.dumps(dict(simulated_completed_tasks=cycles,elapsed_seconds=time.perf_counter()-start)),flush=True)
    state=project.status(manifest,deep=True)
    papers_state=state['papers']
    completed=sum(p['status'].startswith('completed') for p in papers_state)
    assert completed==papers and state['active_count']==0
    project.checkpoint(manifest)
    files=[p for p in out.rglob('*') if p.is_file()]
    result=dict(execution_mode='simulation',real_model_invocations=0,papers=papers,
        completed_papers=completed,base_reading_tasks=papers*2,
        adjudication_tasks=sum(t['stage']=='A' for t in state['tasks']),
        observed_invocations=state['agent_calls_observed'],
        configured_synthetic_capacity=capacity,peak_reserved_or_running=peak,
        scientifically_unresolved_papers=sum(bool(p['scientific_unresolved']) for p in papers_state),
        material_gap_papers=sum(bool(p['has_material_gaps']) for p in papers_state),
        elapsed_seconds=time.perf_counter()-start,files=len(files),bytes=sum(p.stat().st_size for p in files),
        event_seq=state['event_seq'],human_reviewed=False,analysis_ready=False,
        scope='Real coordinator and typed artifact transitions under synthetic host events; no scientific accuracy or real host concurrency claim.')
    io.write_json(out/'summary.json',result)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--papers',type=int,default=20)
    parser.add_argument('--capacity',type=int,default=8)
    parser.add_argument('--dispute-every',type=int,default=0)
    parser.add_argument('--unknown-every',type=int,default=0)
    args=parser.parse_args(argv)
    result=run(args.out,args.papers,args.capacity,args.dispute_every,args.unknown_every)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
