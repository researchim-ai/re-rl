"""Re-run existing task-specific mathematical fixtures with varied generated inputs.

These checks mix independently specified small examples, invariants and shared
helper controls. They must not be mislabeled as independent generated oracles.
"""
import argparse
from collections import Counter
import importlib.util
import json
import multiprocessing as mp
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.atomic_files import write_text


def run(seed):
    spec=importlib.util.spec_from_file_location('existing_pool_fixtures',ROOT/'tests/test_scalable_pool_tasks.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    original=module._one;calls=[]
    def sample(name,language,difficulty,subtype=None,seed=0):
        calls.append(dict(task=name,subtype=subtype,difficulty=difficulty,language=language))
        return original(name,language,difficulty,subtype,seed=selected_seed)
    selected_seed=seed
    module._one=sample
    started=time.monotonic()
    try:
        module.test_chain_values()
        return dict(seed=seed,status='ok',cases=calls,seconds=round(time.monotonic()-started,3))
    except Exception:
        return dict(seed=seed,status='error',cases=calls,last_task=calls[-1] if calls else None,
                    error=traceback.format_exc(),seconds=round(time.monotonic()-started,3))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds',nargs='+',type=int,default=list(range(20)))
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/existing_model_fixture_audit.json')
    args=parser.parse_args();rows=[]
    with mp.get_context('fork').Pool(args.workers) as pool:
        for result in pool.imap_unordered(run,args.seeds):
            rows.append(result)
            print(json.dumps({k:v for k,v in result.items() if k!='cases'}),flush=True)
    covered=sorted({case['task'] for row in rows if row['status']=='ok' for case in row['cases']})
    report=dict(scope=__doc__,summary=dict(seed_runs=len(rows),statuses=dict(Counter(r['status'] for r in rows)),
                                          families=len(covered),cases=sum(len(r['cases']) for r in rows)),
                families=covered,runs=sorted(rows,key=lambda r:r['seed']))
    write_text(args.output,json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return int(any(r['status']!='ok' for r in rows))


if __name__=='__main__':sys.exit(main())
