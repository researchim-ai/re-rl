"""Replay every repaired family's JSON in a fresh interpreter without constructors."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('MPLCONFIGDIR','/tmp/re-rl-mpl')


def digest(trace):return hashlib.sha256(json.dumps(trace,sort_keys=True).encode()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay-file',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/recomputed_cold_replay_audit.json')
    args=parser.parse_args()
    if args.replay_file:
        from re_rl.tasks.recomputed_replay import replay_calculation
        rows=json.loads(args.replay_file.read_text());errors=[];state=random.getstate()
        for row in rows:
            try:
                actual=replay_calculation(row['name'],row['inputs'],'en')
                if digest(actual['algorithm_trace'])!=row['expected_trace_sha256']:errors.append(dict(id=row['name'],error='trace_mismatch'))
            except Exception as exc:errors.append(dict(id=row['name'],error=f'{type(exc).__name__}: {exc}'))
        if random.getstate()!=state:errors.append(dict(error='replay_consumed_rng'))
        print(json.dumps(dict(cases=len(rows),errors=errors,isolated_process=True)),flush=True)
        if errors:raise SystemExit(1)
        return
    from re_rl.tasks.recomputed_execution import coverage
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    from scripts.atomic_files import write_text
    generators={**ALL_TASK_GENERATORS,**ALL_VISUAL_TASK_GENERATORS};rows=[]
    for name in coverage():
        random.seed(31);result=generators[name](language='en',difficulty=5,augment=False).get_result()
        rows.append(dict(name=name,inputs=result['computation_inputs'],expected_trace_sha256=digest(result['algorithm_trace'])))
    with tempfile.TemporaryDirectory(prefix='re-rl-cold-replay-') as directory:
        path=Path(directory)/'inputs.json';path.write_text(json.dumps(rows))
        child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--replay-file',str(path)],capture_output=True,text=True)
        if not child.stdout.strip():raise RuntimeError('cold_replay_process_failed: '+child.stderr[-2000:])
        report=json.loads(child.stdout)
    report.update(language='en',difficulty=5,seed=31,scope='One generated instance per repaired family; fresh process, no random constructor, exact trace SHA comparison.',limitations='Reproduction and input sufficiency, not independent semantic certification.')
    write_text(args.output,json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
    if child.returncode:raise SystemExit(child.returncode)


if __name__=='__main__':main()
