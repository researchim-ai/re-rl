"""Audit each newly instrumented family: real inputs, fresh replay, poisoned outputs.

These are execution contracts. Independent model tests are reported separately.
"""
import argparse
from collections import Counter
from copy import deepcopy
import inspect
import json
import multiprocessing as mp
from pathlib import Path
import random
import signal
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.atomic_files import write_text


def coverage():
    return json.loads((ROOT/'re_rl/tasks/remaining_execution_coverage.json').read_text())


def run_case(job):
    name, kind, level, language, seed = job
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    from re_rl.tasks.registry import registry
    config = coverage()[name]
    cls = registry[name]
    parameters = inspect.signature(cls).parameters
    kwargs = dict(language=language, difficulty=level, augment=False)
    if kind is not None:
        kwargs['subtype' if 'subtype' in parameters else 'task_type'] = kind
    if not any(p.kind == inspect.Parameter.VAR_KEYWORD for p in parameters.values()):
        kwargs = {k:v for k,v in kwargs.items() if k in parameters}
    before_rng = random.getstate()
    def expired(*args):
        raise TimeoutError('case_time_budget_exceeded')
    old_handler = signal.signal(signal.SIGALRM, expired)
    old_timer = signal.setitimer(signal.ITIMER_REAL, 20)
    try:
        random.seed(seed)
        if name == 'lean_proof':
            task = ALL_TASK_GENERATORS[name](language=language, difficulty=level)
        else:
            task = cls(**kwargs)
        task.solve()
        result = json.dumps(task.get_result(), sort_keys=True, allow_nan=False)
        if not task.algorithm_trace or not task.computation_inputs:
            raise AssertionError('missing_execution')
        fields = config.get('inputs_by_subtype', {}).get(getattr(task, 'task_type', getattr(task, 'subtype', None)), config['inputs'])
        given = {key:deepcopy(getattr(task,key)) for key in fields if hasattr(task,key)}
        state = random.getstate()
        for key in config['derived']:
            if key not in given:
                setattr(task,key,'poison')
        task.solve()
        if random.getstate() != state:
            raise AssertionError('solver_consumed_rng')
        if json.dumps(task.get_result(),sort_keys=True,allow_nan=False) != result:
            raise AssertionError('poisoned_replay_differs')
        if task.verify('<answer>'+str(task.final_answer)+'</answer>') != 1:
            raise AssertionError('own_answer_rejected')
        cold = object.__new__(cls)
        from re_rl.tasks.model_input_codec import encode, decode
        serialized = json.loads(json.dumps({key: encode(value) for key,value in given.items()}, allow_nan=False))
        cold.__dict__.update({key: decode(value) for key,value in serialized.items()})
        cold.language = language
        cold.detail_level = task.detail_level
        cold.reasoning_mode = task.reasoning_mode
        cold._reasoning_mode = getattr(task,'_reasoning_mode',False)
        cold._output_format = getattr(task,'_output_format','text')
        cold.output_format = getattr(task,'output_format','text')
        cold.augment = False
        cold.description = task.description
        cold.solve()
        if cold.final_answer != task.final_answer:
            raise AssertionError('constructor_free_answer_differs')
        if cold.algorithm_trace != task.algorithm_trace:
            raise AssertionError('constructor_free_trace_differs')
        return dict(task=name, subtype=kind, difficulty=level, language=language,seed=seed,
                    status='ok',events=len(task.algorithm_trace))
    except Exception as error:
        return dict(task=name,subtype=kind,difficulty=level,language=language,seed=seed,
                    status='error',error=type(error).__name__+': '+str(error))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)
        if old_timer[0]:
            signal.setitimer(signal.ITIMER_REAL, *old_timer)
        random.setstate(before_rng)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--levels',nargs='+',type=int,default=list(range(1,11)))
    parser.add_argument('--seeds',nargs='+',type=int,default=[31])
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/remaining_execution_audit.json')
    args=parser.parse_args()
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    from re_rl.tasks.registry import registry
    jobs=[]
    extra={'coordinate_geometry':['slope','distance_sq','midpoint'], 'vieta':['sum','product'],
           'matrix_reasoning':['determinant','rank','trace','eigenvalues'],
           'triangle_solving':['law_cosines','hypotenuse_sq','right_area']}
    for name in coverage():
        for kind in extra.get(name, getattr(registry[name],'TASK_TYPES',[None])):
            jobs.extend((name,kind,level,language,seed) for level in args.levels
                        for language in ('ru','en') for seed in args.seeds)
    results=[]
    with mp.get_context('fork').Pool(args.workers) as pool:
        for result in pool.imap_unordered(run_case,jobs):
            results.append(result)
            if result['status'] != 'ok':
                print(json.dumps(result),flush=True)
    counts=dict(Counter(r['status'] for r in results))
    report=dict(scope=__doc__,summary=dict(families=len(coverage()),cases=len(results),statuses=counts),
                cases=sorted(results,key=lambda r:(r['task'],str(r['subtype']),r['difficulty'],r['language'],r['seed'])))
    write_text(args.output,json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report['summary']),flush=True)
    return int(counts.get('error',0)>0)


if __name__=='__main__':
    sys.exit(main())
