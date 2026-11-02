"""Contract matrix for every registered generator and declared subtype, levels 1..10, RU/EN.

Successful generation and self-verification are not independent mathematical proofs.
"""
import argparse
from collections import Counter
import json
import multiprocessing as mp
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.atomic_files import write_text
from scripts.audit_unreviewed_tasks import inspect_family


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--timeout',type=float,default=20)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/all_task_contract_audit.json')
    args=parser.parse_args()
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    names=sorted(set(ALL_TASK_GENERATORS)|set(ALL_VISUAL_TASK_GENERATORS))
    jobs=[(name,list(range(1,11)),args.timeout,True) for name in names]
    rows=[]
    with mp.get_context('fork').Pool(args.workers) as pool:
        for row in pool.imap_unordered(inspect_family,jobs):
            rows.append(row)
            bad=[case for case in row['cases'] if case['status']!='ok' or not case.get('events') or not case.get('has_inputs')]
            if bad:print(json.dumps(dict(task=row['id'],failures=bad),ensure_ascii=False),flush=True)
            if len(rows)%100==0:print(json.dumps(dict(completed=len(rows),total=len(names))),flush=True)
    status=Counter(case['status'] for row in rows for case in row['cases'])
    missing=sum(not case.get('events') or not case.get('has_inputs') for row in rows for case in row['cases'])
    report=dict(scope=__doc__,summary=dict(families=len(rows),cases=sum(status.values()),statuses=dict(status),missing_execution_cases=missing),
                tasks=sorted(rows,key=lambda row:row['id']))
    write_text(args.output,json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report['summary']),flush=True)
    return int(any(key!='ok' and count for key,count in status.items()) or missing>0)


if __name__=='__main__':sys.exit(main())
