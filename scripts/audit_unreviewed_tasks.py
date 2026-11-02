"""Inventory and bounded contract checks for every family without reviewed coverage.

Passing this probe is NOT independent semantic certification. Each default case
uses a recorded seed, language and difficulty. Timeouts are investigation items.
"""
import argparse
from collections import Counter
import inspect
import json
import multiprocessing as mp
from pathlib import Path
import random
import signal
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.atomic_files import write_text


def expired(*_):raise TimeoutError('case_time_budget_exceeded')


def inspect_family(job):
    name,levels,timeout,subtypes=job
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    from re_rl.tasks.registry import registry
    generators={**ALL_TASK_GENERATORS,**ALL_VISUAL_TASK_GENERATORS}
    generator=generators[name];cls=registry.get(name)
    parameters=inspect.signature(generator).parameters
    accepts_kwargs=any(p.kind==inspect.Parameter.VAR_KEYWORD for p in parameters.values())
    subtype_parameter=next((key for key in ('subtype', 'task_type', 'problem_type') if cls and key in inspect.signature(cls).parameters), 'task_type')
    row=dict(id=name,source=inspect.getfile(cls) if cls else None,
             domain=cls.__module__.split('.')[2] if cls else None,
             declared_subtypes=getattr(cls,'TASK_TYPES',[]),cases=[],independently_certified=False)
    from scripts.audit_task_traces import static_indicators
    row['static_cached_result_reads']=static_indicators(cls)['static_cached_result_reads'] if cls else []
    from re_rl.tasks.recomputed_execution import coverage
    row['execution_recomputed_from_published_inputs']=name in coverage()
    signal.signal(signal.SIGALRM,expired)
    kinds=[None]+list(row["declared_subtypes"]) if subtypes else [None]
    for kind in kinds:
        for level in levels:
            for language in ('ru','en'):
                case=dict(difficulty=level,language=language,seed=31,requested_subtype=kind)
                start=time.perf_counter();signal.setitimer(signal.ITIMER_REAL,timeout)
                try:
                    random.seed(31)
                    kwargs=dict(language=language,difficulty=level,augment=False)
                    if kind is not None:kwargs[subtype_parameter]=kind
                    kwargs={k:v for k,v in kwargs.items() if accepts_kwargs or k in parameters}
                    task=generator(**kwargs);result=task.get_result()
                    json.dumps(result,allow_nan=False)
                    from re_rl.dataset_generator import DatasetGenerator
                    output=DatasetGenerator.format_sft_record(dict(result,task_type=name,difficulty=level),language)['output']
                    body='\n'.join(result.get('solution_steps',[])).strip()
                    debug=('Вызов _','Выполняем ','Результат _recompute','Call _','Execute _','Return from _','_recompute')
                    if not body or any(marker in output for marker in debug):
                        raise ValueError('missing_or_technical_training_reasoning')
                    from re_rl.tasks.training_solutions import answer_step
                    terminals={str(result['final_answer']).strip(),answer_step(task).strip()}
                    if not any(step.strip() not in terminals for step in result['solution_steps']):
                        raise ValueError('answer_without_training_reasoning')
                    case.update(status='ok',subtype=getattr(task,'task_type',getattr(task,'subtype',getattr(task,'problem_type',None))),
                                subtype_forwarded=kind is None or kwargs.get(subtype_parameter)==kind,
                                events=len(result.get('algorithm_trace',[])),
                                has_inputs=bool(result.get('computation_inputs') or result.get('graph')),
                                steps=len(result.get('solution_steps',[])),
                                training_characters=len(output),
                                own_answer_reward=task.verify('<answer>'+str(result['final_answer'])+'</answer>'))
                    if case['own_answer_reward']!=1:case['status']='own_answer_rejected'
                    if kind is not None and case['subtype']!=kind:case['status']='subtype_not_selected'
                    before=json.dumps(result,sort_keys=True)
                    task.solve()
                    case['repeatable']=json.dumps(task.get_result(),sort_keys=True)==before
                    if not case['repeatable']:case['status']='nonrepeatable'
                except TimeoutError as exc:case.update(status='timeout',error=str(exc))
                except Exception as exc:case.update(status='error',error=f'{type(exc).__name__}: {exc}')
                finally:signal.setitimer(signal.ITIMER_REAL,0)
                case['seconds']=round(time.perf_counter()-start,6);row['cases'].append(case)
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--subtypes',action='store_true')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--timeout',type=float,default=3)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/unreviewed_task_audit.json')
    args=parser.parse_args()
    from scripts.audit_task_traces import build_report
    inventory=build_report()['tasks']
    names=[r['id'] for r in inventory if not r['reviewed_with_regression_tests']]
    jobs=[(name,list(range(1,11)),args.timeout,args.subtypes) for name in names]
    rows=[]
    with mp.get_context('fork').Pool(args.workers) as pool:
        for row in pool.imap_unordered(inspect_family,jobs):
            rows.append(row)
            print(json.dumps(dict(done=len(rows),total=len(names),id=row['id'],
                      statuses=dict(Counter(c['status'] for c in row['cases'])))),flush=True)
    counts=Counter(c['status'] for row in rows for c in row['cases'])
    report=dict(scope='All families lacking reviewed coverage: default seed 31 at every difficulty 1..10, RU/EN. Declared subtypes are additionally requested when --subtypes is enabled; factory forwarding is recorded per case.',
                limitations='Self-verification, serialization and repeatability are contract probes, NOT independent numerical/logical or model-validity proofs. Timeouts are not certified bugs. Missing events are retained as an explicit review queue.',
                requested_all_subtypes=args.subtypes,summary=dict(families=len(rows),cases=sum(counts.values()),statuses=dict(counts),
                             families_without_trace=sum(any(c.get('events')==0 for c in row['cases']) for row in rows),
                             families_with_static_cached_result_reads=sum(bool(row['static_cached_result_reads']) for row in rows),
                             execution_recomputed=sum(row['execution_recomputed_from_published_inputs'] for row in rows),
                             unresolved_cached_result_candidates=sum(bool(row['static_cached_result_reads']) and not row['execution_recomputed_from_published_inputs'] for row in rows)),
                tasks=sorted(rows,key=lambda r:r['id']))
    write_text(args.output,json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report['summary']),flush=True)


if __name__=='__main__':main()
