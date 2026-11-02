"""Independent determinants, joint likelihoods, reward baselines and gas ODEs."""
from fractions import Fraction as F
import itertools
import json
import math
import random
import numpy as np
import pytest
import sympy as sp
from scipy.integrate import solve_ivp,quad
from re_rl.tasks.computation_trace import ExactTrace
from re_rl.tasks.math.linear_algebra.bareiss_det.task import BareissDetTask
from re_rl.tasks.math.probability.bayes_updates.task import BayesUpdatesTask
from re_rl.tasks.rl.average_reward.task import AverageRewardTask
from re_rl.tasks.physics.thermodynamics.adiab_row.task import AdiabRowTask


def replay(task):
    for e in task.algorithm_trace:
        assert F(e['result'])==ExactTrace.OPERATIONS[e['operation']](*(F(v) for v in e['operands']))


def test_bareiss_against_independent_determinants_including_singular_and_negative():
    matrices=[[[a,b],[c,d]] for a,b,c,d in itertools.product(range(-1,2),repeat=4) if a]
    rng=random.Random(421)
    for n in range(3,7):
        for _ in range(10):
            a=sp.Matrix([[rng.randint(-3,3) for _ in range(n)] for _ in range(n)])
            matrices.append((a.T*a+sp.eye(n)).tolist())
    for matrix in matrices:
        matrix=[[int(v) for v in row] for row in matrix]
        task=BareissDetTask(rows=matrix);task.solve();oracle=sp.Matrix(matrix)
        assert task.det==oracle.det() and task.minor==oracle[:-1,:-1].det()
        replay(task)
        if len(matrix)==3:
            for e in task.algorithm_trace:
                if ':A_new[' not in e['label']:continue
                k=int(e['label'].split(':')[0][1:]);i,j=map(int,e['label'].split('[')[-1].rstrip(']').split(','))
                assert F(e['result'])==oracle.extract(list(range(k+1))+[i],list(range(k+1))+[j]).det()
    task=BareissDetTask(rows=[[1,2],[2,4]],task_type='det');task.solve();assert task.det==0
    with pytest.raises(ValueError):BareissDetTask(rows=[[0,1],[1,0]]).solve()


def test_bayes_exact_joint_likelihoods_and_no_rounding_or_derived_input_leaks():
    updates=[(1,2),(3,1),(2,5),(4,3)]
    for prior in (0,1,37,50,99,100):
        yes=F(prior,100);no=1-yes;count=0;old=yes
        for a,b in updates:
            scale=max(a,b);yes*=F(a,scale);no*=F(b,scale);probability=yes/(yes+no)
            count+=probability>old;old=probability
        for kind in ('percent','increases'):
            task=BayesUpdatesTask(start=prior,updates=updates,task_type=kind);task.solve()
            assert task.percent==100*probability and task.increases==count
            assert task.verify(str(task.answer))==1;replay(task)
            data=task.computation_inputs
            assert all(set(v)=={'yes','no'} for v in data['updates'])
            before=json.dumps(task.get_result(),sort_keys=True)
            for item in task.updates:item['old']=item['new']='stale'
            for field in ('answer','percent','favor','against','increases'):setattr(task,field,'stale')
            task.solve();assert json.dumps(task.get_result(),sort_keys=True)==before
    task=BayesUpdatesTask(start=37,updates=[(1,2)],task_type='percent');task.solve()
    assert task.percent==F(3700,163) and task.verify('22')==0


def test_finite_reward_mean_and_differential_error_for_all_indices():
    rewards=[-3,0,2,8];values=[4,-1,3,0,5]
    for i in range(len(rewards)):
        task=AverageRewardTask(rewards=rewards,values=values,t=i,task_type='delta');task.solve()
        assert task.mean==F(7,4)
        expected=F(rewards[i])-F(7,4)+values[i+1]-values[i]
        assert task.delta==expected;replay(task)
        task.answer=task.mean=task.delta='stale';assert task.verify(str(expected))==1
        assert task.verify(str(expected)+' 999')==0
        assert task.verify(str(expected)+'1')==0


def test_reversible_adiabats_against_first_law_ode_and_work_integral():
    task=AdiabRowTask(pressure=32,volume=8,temperature=4,steps=[(0,2),(1,2),(0,3),(1,3)])
    task.solve();gamma=F(5,3);nR=F(64);old_p,old_v,old_t=32.,8.,4.
    for (_,factor),(t,p,v) in zip(task.steps,task.trace):
        final=float(v)
        sol=solve_ivp(lambda x,y:[-(float(gamma)-1)*y[0]/x,-float(gamma)*y[1]/x],(old_v,final),[old_t,old_p],rtol=1e-11,atol=1e-12)
        assert np.allclose(sol.y[:,-1],[float(t),float(p)],rtol=1e-9,atol=1e-10)
        work=quad(lambda x:old_p*(old_v/x)**float(gamma),old_v,final)[0]
        assert work==pytest.approx(float(nR/(gamma-1))*(old_t-float(t)),rel=1e-9,abs=1e-9)
        assert p*v/t==nR
        old_p,old_v,old_t=float(p),float(v),float(t)
    assert task.temp==4 and task.final_pressure==32;replay(task)
    task.trace=task.temp=task.final_pressure=task.answer='stale';task.solve()
    assert task.verify(task.final_answer)==1
    fractional=AdiabRowTask(pressure=1,volume=1,temperature=1,steps=[(0,2)]);fractional.solve()
    assert fractional.trace==[(F(1,4),F(1,32),F(8))]
    assert 'nR' in fractional.description


@pytest.mark.parametrize('cls,kwargs',[
 (BareissDetTask,dict(rows=[[1,2]])),(BareissDetTask,dict(rows=[[True,0],[0,1]])),
 (AverageRewardTask,dict(rewards=[],values=[])),(AverageRewardTask,dict(rewards=[1],values=[0])),
 (AverageRewardTask,dict(rewards=[1],values=[0,0],t=1)),(BayesUpdatesTask,dict(start=101)),
 (BayesUpdatesTask,dict(updates=[])),(BayesUpdatesTask,dict(updates=[(0,1)])),
 (AdiabRowTask,dict(steps=[])),(AdiabRowTask,dict(steps=[(2,2)])),
 (AdiabRowTask,dict(pressure=1)),(AdiabRowTask,dict(pressure=-1,volume=1,temperature=1))])
def test_invalid_parameters(cls,kwargs):
    with pytest.raises(ValueError):cls(**kwargs)


def test_fully_specified_instances_preserve_rng_and_registry_factories_forward_inputs():
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    cases=[('bareiss_det',BareissDetTask,dict(rows=[[1,2],[2,4]],task_type='det')),
           ('bayes_updates',BayesUpdatesTask,dict(start=37,updates=[(1,2)],task_type='percent')),
           ('average_reward',AverageRewardTask,dict(rewards=[-1,2],values=[0,3,1],t=0,task_type='delta')),
           ('adiab_row',AdiabRowTask,dict(pressure=1,volume=1,temperature=1,steps=[(0,2)],task_type='temp'))]
    state=random.getstate()
    try:
        for name,cls,kwargs in cases:
            task=cls(**kwargs,augment=False)
            assert random.getstate()==state
            task.solve();replay(task)
            assert random.getstate()==state
            generated=ALL_TASK_GENERATORS[name](**kwargs,augment=False,reasoning_mode=True,output_format='latex')
            assert generated.reasoning_mode and generated.final_answer==task.final_answer
            assert generated.computation_inputs==task.computation_inputs
            assert random.getstate()==state
    finally:random.setstate(state)
