"""Recompute integer moment/critic experiments from public inputs, not cached traces."""
import json
import math
import random
import pytest
from re_rl.tasks.ml.adam_tick.task import AdamTickTask
from re_rl.tasks.rl.actor_critic.task import ActorCriticTask
from re_rl.tasks.computation_trace import ExactTrace


def replay(task):
    for e in task.algorithm_trace:
        from fractions import Fraction
        assert Fraction(e['result'])==ExactTrace.OPERATIONS[e['operation']](*(Fraction(v) for v in e['operands']))


def test_integer_moments_independent_iterates_and_negative_rounding():
    rng=random.Random(61)
    for _ in range(30):
        grads=[rng.randrange(-10,11) for _ in range(30)];start=rng.randrange(-10,11)
        w=start;m=v=0;expected=[]
        for g in grads:
            m=math.floor((m+g)/2);v=math.floor((v+g*g)/2);w=w-m;expected.append((w,m,v))
        task=AdamTickTask(start=start,gradients=grads);task.solve()
        assert task.trace==expected;replay(task)
        for field in ('trace','weight','moment','answer','final_answer'):setattr(task,field,'stale')
        task.solve();assert task.trace==expected
        assert task.computation_inputs['gradients']==grads
        assert task.verify(str(w if task.task_type=='weight' else m))==1
        assert 'not standard Adam' in AdamTickTask(start=0,gradients=[-1],language='en').description
    task=AdamTickTask(task_type='weight',start=0,gradients=[-1]);task.solve();assert task.weight==1


def test_critic_self_loop_zero_delta_negative_delta_and_action_tie():
    jumps=[(0,0,2,0),(0,0,-1,0),(0,1,0,0),(1,1,-3,0),(1,0,4,1)]
    for kind in ('value','action'):
        task=ActorCriticTask(task_type=kind,states=2,jumps=jumps,k=1)
        task.solve();assert task.trace==[(2,2,1,0),(-1,1,0,0),(0,1,0,0),(-2,-2,0,-1),(4,2,1,-1)]
        assert task.value==1 and task.action==1
        replay(task)
        before=json.dumps(task.get_result(),sort_keys=True)
        for field in ('trace','values','prefs','value','action','answer','final_answer'):setattr(task,field,'stale')
        task.solve();assert json.dumps(task.get_result(),sort_keys=True)==before
        assert task.verify('1')==1 and task.verify('2')==0
        assert task.verify('1.1')==0 and task.verify('9,1')==0
        assert task.verify('1.0')==1 and task.verify('2/2')==1
        assert task.computation_inputs['jumps']==[list(v) for v in jumps]


@pytest.mark.parametrize('cls,kwargs',[
 (AdamTickTask,dict(gradients=[])),(AdamTickTask,dict(gradients=[True])),(AdamTickTask,dict(start=1.5)),
 (AdamTickTask,dict(task_type='invalid')),(ActorCriticTask,dict(states=True)),(ActorCriticTask,dict(states=0)),
 (ActorCriticTask,dict(states=2,k=3)),(ActorCriticTask,dict(states=2,jumps=[(0,2,1,1)])),
 (ActorCriticTask,dict(states=2,jumps=[(0,0,1,2)])),(ActorCriticTask,dict(states=2,jumps=[]))])
def test_invalid_experiment_parameters(cls,kwargs):
    with pytest.raises(ValueError):cls(**kwargs)
