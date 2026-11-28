"""Exercise the existing synthetic controller through optional batch admission.

250 papers produce 500 base E/R jobs; optional adjudications are separate.
No model is invoked and missing provider telemetry remains null.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
import adaptive_stress as stress
from research_pipeline import batch_runtime as guard
from research_pipeline import review_support as io


def run(out,papers=250,capacity=8,dispute_every=25,unknown_every=0):
    started=time.perf_counter()
    attached=False
    def reserve(manifest,cap):
        nonlocal attached
        if not attached:
            policy=io.load(manifest)['policy']
            guard.attach(manifest,dict(actor='synthetic benchmark controller',reason='Finite engineering run; no actual model calls',
                deadline_at=(datetime.now(timezone.utc)+timedelta(hours=6)).isoformat(),
                max_reserved_calls=policy['max_agent_calls'],max_admissions=policy['max_agent_calls'],usage_stop=None))
            attached=True
        return guard.reserve_next(manifest,cap)['payload']
    result=stress.run(out,papers,capacity,dispute_every,unknown_every,reserve_callback=reserve)
    result['batch_runtime']=guard.status(Path(out)/'project',deep=True)
    files=[path for path in Path(out).rglob('*') if path.is_file() and path!=Path(out)/'summary.json']
    result.update(files=len(files),bytes=sum(path.stat().st_size for path in files),driver_elapsed_seconds=time.perf_counter()-started,
                  file_measurement_scope='Complete artifact tree excluding final summary.json.',
                  timing_scope='elapsed_seconds is inherited controller time; driver_elapsed_seconds also includes final guard deep validation and tree measurement.',
                  scope='Existing real adaptive controller guarded by persistent finite policy; synthetic host/events/artifacts only, zero real scientific model or LLM invocations.')
    io.write_json(Path(out)/'summary.json',result)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--papers',type=int,default=250);parser.add_argument('--capacity',type=int,default=8)
    parser.add_argument('--dispute-every',type=int,default=25);parser.add_argument('--unknown-every',type=int,default=0)
    args=parser.parse_args(argv)
    print(json.dumps(run(args.out,args.papers,args.capacity,args.dispute_every,args.unknown_every),indent=2))


if __name__=='__main__':main()
