"""Solve Newton's equations independently of the eliminated production formula."""
import json
import random
import numpy as np
import pytest
from re_rl.tasks.physics.mechanics.atwood_machine.task import AtwoodMachineTask


@pytest.mark.parametrize('kind', AtwoodMachineTask.TASK_TYPES)
@pytest.mark.parametrize('m1,m2', [(1,1),(1,7),(13,2),(0.01,100)])
@pytest.mark.parametrize('mass', [0,0.5,10])
@pytest.mark.parametrize('language', ['ru','en'])
def test_newton_and_rotational_equations(kind,m1,m2,mass,language):
    task=AtwoodMachineTask(task_type=kind,m1=m1,m2=m2,M_pulley=mass,R_pulley=.2,language=language)
    effective=0 if kind=='basic' else mass/2
    # Unknowns a, T1, T2: both translational equations and pulley torque.
    expected=np.linalg.solve([[m1,1,0],[m2,0,-1],[-effective,1,-1]],[m1*task.g,-m2*task.g,0])
    task.solve()
    assert [task.acceleration,task.tension,task.tension2]==pytest.approx(expected)
    assert task.angular_acceleration==pytest.approx(expected[0]/.2)
    saved=json.dumps(task.get_result(),sort_keys=True,allow_nan=False)
    task.acceleration=task.tension=task.tension2=task.angular_acceleration='poison'
    state=random.getstate();task.solve()
    assert random.getstate()==state
    assert json.dumps(task.get_result(),sort_keys=True,allow_nan=False)==saved
    assert task.verify(task.final_answer)==1
    assert task.algorithm_trace and 'acceleration' not in task.computation_inputs


@pytest.mark.parametrize('field,value', [('m1',0),('m2',-1),('M_pulley',-1),('R_pulley',0),('m1',True),('m2',float('nan')),('R_pulley',float('inf')),('task_type','invalid')])
def test_invalid_parameters(field,value):
    with pytest.raises(ValueError):AtwoodMachineTask(**{field:value})


def test_zero_pulley_mass_and_labels_preserved():
    task=AtwoodMachineTask(m1=1,m2=2,M_pulley=0,task_type='with_pulley_mass');task.solve()
    assert task.m1==1 and task.m2==2 and task.M_pulley==0
    assert task.acceleration<0
    assert task.tension==pytest.approx(task.tension2)


@pytest.mark.parametrize('kind',AtwoodMachineTask.TASK_TYPES)
def test_reject_partial_extra_and_wrong_values(kind):
    task=AtwoodMachineTask(task_type=kind,m1=5,m2=3,M_pulley=2);task.solve()
    assert task.verify(task.final_answer+' 999')==0
    assert task.verify('999 '+task.final_answer)==0
    assert task.verify(str(round(task.acceleration,2)))==0
    assert task.verify(task.final_answer.replace('a = ', 'a = 999'))==0
