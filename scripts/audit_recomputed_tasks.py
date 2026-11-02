"""Exhaustive level/subtype contract and cache-isolation checks for repaired execution.

The reference is the pre-solve constructor calculation: these checks establish
recomputation/provenance equivalence, not independent mathematical correctness.
"""
import sys,os
os.environ.setdefault('MPLCONFIGDIR','/tmp/re-rl-mpl')
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import multiprocessing as mp,json,inspect,random,signal,time
from copy import deepcopy
from re_rl.tasks.recomputed_execution import coverage
from re_rl.tasks.execution_trace import snapshot

def alarm(*_):raise TimeoutError('case_timeout')

def check(job):
 name,level,lang,kind=job[:4]
 seed=job[4] if len(job)>4 else 31
 from re_rl.tasks.registry import registry
 from re_rl.tasks.generators import ALL_TASK_GENERATORS
 from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
 cls=registry[name];params=inspect.signature(cls).parameters
 kwargs=dict(language=lang,difficulty=level,augment=False)
 if kind is not None:kwargs['subtype' if 'subtype' in params else 'task_type']=kind
 kwargs={k:v for k,v in kwargs.items() if k in params or any(p.kind==inspect.Parameter.VAR_KEYWORD for p in params.values())}
 row=dict(id=name,difficulty=level,language=lang,subtype=kind,seed=seed);t0=time.perf_counter()
 rng_before=random.getstate();handler_before=signal.getsignal(signal.SIGALRM)
 timer_before=signal.getitimer(signal.ITIMER_REAL)
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,12)
 try:
  random.seed(seed);task=cls(**kwargs);task._solve_before_trace();expected=str(task.final_answer);state=random.getstate()
  spec=coverage()[name];kind=getattr(task,'task_type',getattr(task,'subtype',None));fields=[f for f in spec.get('inputs_by_subtype',{}).get(kind,spec['inputs']) if hasattr(task,f)];original=snapshot({f:deepcopy(getattr(task,f)) for f in fields})
  task.solve();result=task.get_result();assert str(task.final_answer)==expected,'constructor_reference_mismatch'
  assert random.getstate()==state,'solver_consumes_rng'
  assert snapshot({f:getattr(task,f) for f in fields})==original,'published_inputs_mutated'
  assert result.get('algorithm_trace') and result.get('computation_inputs'),'missing_trace_contract'
  serialized=json.dumps(result,sort_keys=True,allow_nan=False)
  from re_rl.tasks.recomputed_replay import replay_calculation
  replayed=replay_calculation(name,result['computation_inputs'],lang)
  assert replayed['algorithm_trace']==result['algorithm_trace'],'constructor_free_trace_replay_mismatch'
  for f in set(coverage()[name]['derived'])-set(fields):setattr(task,f,'stale_computed_cache')
  task.solve();assert json.dumps(task.get_result(),sort_keys=True,allow_nan=False)==serialized,'cache_poison_changes_result'
  assert task.verify('<answer>'+expected+'</answer>')==1,'own_answer_rejected'
  if spec.get('strict_scalar_verification'):
   from fractions import Fraction
   try:Fraction(expected);numeric=True
   except ValueError:numeric=False
   if numeric:assert task.verify('<answer>999999 '+expected+'</answer>')==0,'accepts_contradictory_scalar'
  assert not any(e.get('function')=='<module>' for e in task.algorithm_trace),'import_setup_leaked_into_trace'
  assert random.getstate()==state,'verification_consumes_rng'
  row.update(status='ok',events=len(result['algorithm_trace']))
 except BaseException as exc:row.update(status='error',error=f'{type(exc).__name__}: {exc}')
 finally:
  signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,handler_before)
  if timer_before[0]:signal.setitimer(signal.ITIMER_REAL,max(.001,timer_before[0]-(time.perf_counter()-t0)),timer_before[1])
  random.setstate(rng_before)
 row['seconds']=round(time.perf_counter()-t0,4);return row

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--workers',type=int,default=4)
 parser.add_argument('--seeds',type=int,nargs='+',default=[31])
 parser.add_argument('--levels',type=int,nargs='+',default=list(range(1,11)))
 parser.add_argument('--languages',choices=['ru','en'],nargs='+',default=['ru','en'])
 parser.add_argument('--output',type=Path,default=ROOT/'docs/recomputed_execution_audit.json')
 args=parser.parse_args()
 from re_rl.tasks.generators import ALL_TASK_GENERATORS
 from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
 from re_rl.tasks.registry import registry
 jobs=[]
 for name in coverage():
  cls=registry[name];kinds=getattr(cls,'TASK_TYPES',None) or (['convert','bitwise'] if name=='base_conversion' else [None])
  for level in args.levels:
   for lang in args.languages:
    for kind in kinds:
     for seed in args.seeds:jobs.append((name,level,lang,kind,seed))
 rows=[]
 with mp.get_context('fork').Pool(args.workers) as pool:
  for r in pool.imap_unordered(check,jobs):
   rows.append(r)
   if r['status']!='ok':print(json.dumps(r),flush=True)
 from scripts.atomic_files import write_text
 write_text(args.output,json.dumps(dict(scope='All repaired families and declared subtypes.',configuration=dict(levels=args.levels,languages=args.languages,seeds=args.seeds),checks=['constructor_reference_equivalence','cache_erasure','typed_constructor_free_exact_trace_replay','input_immutability','RNG_preservation','native_verification','scalar_negative_controls','no_import_setup_in_trace'],limitations='Constructor-reference equivalence and cache/provenance isolation are NOT independent semantic certification.',cases=rows),indent=2)+'\n')
 from collections import Counter
 print(Counter(x['status'] for x in rows),flush=True)
 if any(x['status']!='ok' for x in rows):raise SystemExit(1)
