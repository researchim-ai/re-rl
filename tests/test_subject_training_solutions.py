"""Training targets contain domain calculations, not generator execution logs."""
import inspect
import json
import random
from fractions import Fraction as F
from types import SimpleNamespace as NS

import pytest
import re_rl.tasks.generators
import re_rl.tasks.visual.generators
from re_rl.tasks.registry import registry
from re_rl.tasks.training_solutions import solvers
from re_rl.dataset_generator import DatasetGenerator


def cases():
    for name in sorted(solvers()):
        cls=registry[name]
        for kind in getattr(cls,'TASK_TYPES',None) or (['convert','bitwise'] if name=='base_conversion' else [None]):
            for language in ('ru','en'):
                yield pytest.param(name,kind,language,id=f'{name}-{kind}-{language}')


@pytest.mark.parametrize('name,kind,language',list(cases()))
def test_subject_solution_export_and_replay(name,kind,language):
    cls=registry[name];params=inspect.signature(cls).parameters
    for level in (1,5,10):
        random.seed(31)
        kwargs=dict(language=language,difficulty=level,augment=False)
        if kind:
            kwargs[next((k for k in ('subtype','task_type','problem_type') if k in params),'task_type')]=kind
        if not any(p.kind==inspect.Parameter.VAR_KEYWORD for p in params.values()):
            kwargs={k:v for k,v in kwargs.items() if k in params}
        task=cls(**kwargs);task.solve()
        result=task.get_result();body='\n'.join(result['solution_steps'])
        assert body.strip() and len(result['solution_steps'])>=2
        for forbidden in ('_recompute','_solve_before_trace','Вызов ','Выполняем ','Call _','horn_trace:', '⟨⟩'):
            assert forbidden not in body
        record=DatasetGenerator.format_sft_record(dict(result,difficulty=level),language)
        assert record['output']==body
        before=json.dumps(result,sort_keys=True,default=str);state=random.getstate()
        task.solve()
        assert before==json.dumps(task.get_result(),sort_keys=True,default=str)
        assert random.getstate()==state


@pytest.mark.parametrize('language',['ru','en'])
def test_entropy_and_auc_show_individual_probability_contributions(language):
    from re_rl.tasks.training_solutions.ml import entropy,auc
    steps=entropy(NS(language=language,counts_a=[4,2,2],task_type='entropy'))
    body='\n'.join(steps)
    assert 'H(A) = 3/2' in body
    assert '4/8 = 1/2' in body and body.count('= 1/2; Σ')==3
    body='\n'.join(auc(NS(language=language,items=[(1,2),(0,2),(0,1),(1,0)])))
    assert '2 = 2 → +1/2' in body and '2 > 1 → +1' in body
    assert '0 < 2 → +0' in body and 'AUC=3/2/(2×2)=3/8' in body


def test_edit_distance_contains_every_actual_recurrence_cell():
    from re_rl.tasks.training_solutions.dynamic import string_table
    t=NS(TASK_TYPE='edit_distance',subtype='edit_distance',s1='ab',s2='ac',language='en',final_answer='1')
    body='\n'.join(string_table(t))
    assert 'D[1,1]=min(2, 2, 0)=0' in body
    assert 'D[2,2]=min(2, 2, 1)=1' in body
    assert body.count('i=')==4
    t.final_answer='9'
    with pytest.raises(ValueError,match='reasoning_result_mismatch'):string_table(t)


def test_bisection_explains_sign_decisions_including_exact_midpoint_root():
    from re_rl.tasks.training_solutions.remaining import numerical
    body='\n'.join(numerical(NS(task_type='bisection',root=4,span=8,steps=3)))
    assert 'f(L)=−4' not in body  # numeric substitution uses the ordinary minus sign
    assert 'f(L)=-4; f(m)=0; f(L)f(m)=0' in body
    assert '[L,R]=[0,4]' in body and '[L,R]=[3,4]' in body


def test_nim_move_is_verified_by_zero_xor():
    from re_rl.tasks.training_solutions.remaining import nim
    body='\n'.join(nim(NS(piles=[3,4,5],language='en')))
    assert 'i=3: 7 ⊕ 5=2' in body
    assert '3 ⊕ 2=1; 1 < 3' in body
    assert 'S′=2 ⊕ 3 ⊕ 1=0' in body


def test_statics_displays_moments_and_checks_force_conservation():
    from re_rl.tasks.training_solutions.remaining import statics
    body='\n'.join(statics(NS(task_type='beam_supports',L=4,W=100,P=60,a=3,language='en')))
    assert 'M_W=100×(4/2)=200.0' in body
    assert 'M_P=60×3=180' in body
    assert 'R₂=(200.0+180)/4=95.0' in body
    assert 'R₁=100+60−(95.0)=65.0' in body
    assert 'R₁+R₂=160.0 N; W+P=160 N' in body


@pytest.mark.parametrize('language',['ru','en'])
def test_incline_at_rest_never_claims_a_negative_square_root_is_zero(language):
    from re_rl.tasks.physics.mechanics.inclined_plane.task import InclinedPlaneTask
    task=InclinedPlaneTask(task_type='velocity_at_bottom',angle=5,mu=0.6,length=4,language=language)
    task.solve();body='\n'.join(task.solution_steps)
    assert task.velocity_at_bottom==0
    assert 'v²=2aL' not in body and '√(-' not in body
    assert ('скольжение не начинается' if language=='ru' else 'sliding does not start') in body
    assert ('укажите 0' if language=='ru' else 'report 0') in task.get_result()['problem']


def test_phase_change_explicitly_converts_kilojoules_before_multiplying():
    from re_rl.tasks.physics.thermodynamics.phase_transitions.task import PhaseTransitionsTask
    task=PhaseTransitionsTask(task_type='melting',language='en');task.m=0.5;task.solve()
    body='\n'.join(task.solution_steps)
    assert '334 kJ/kg=334000 J/kg' in body
    assert '0.5×334000=167000 J' in body
    assert '167000/1000=167 kJ' in body


def test_mixing_entropy_includes_both_signed_contributions():
    from re_rl.tasks.physics.thermodynamics.entropy.task import EntropyTask
    task=EntropyTask(task_type='mixing',language='en');task.m1=task.m2=1;task.T1=0;task.T2=100;task.solve()
    body='\n'.join(task.solution_steps)
    assert 'T_f=(1×273.15+1×373.15)/(1+1)=323.15 K' in body
    import math
    positive=4186*math.log(323.15/273.15);negative=4186*math.log(323.15/373.15)
    assert f'={positive:.12g} J/K' in body and f'={negative:.12g} J/K' in body
    assert f'={positive+negative:.12g} J/K' in body


@pytest.mark.parametrize('language',['ru','en'])
def test_prefixed_physics_answer_is_not_prefixed_twice(language):
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    task=ALL_TASK_GENERATORS['electromagnetic_induction'](language=language,difficulty=5)
    result=task.get_result()
    assert result['solution_steps'][-1]==result['final_answer']
    record=DatasetGenerator.format_sft_record(dict(result,task_type='electromagnetic_induction',difficulty=5),language)
    assert record['output']=='\n'.join(result['solution_steps'])
