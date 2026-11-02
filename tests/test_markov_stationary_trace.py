"""Exact elimination replay, independent linear/eigenvector and analytic oracles."""
from fractions import Fraction as F
import json
import random
import numpy as np
import pytest
import sympy as sp
from re_rl.tasks.math.probability.markov_chain.solver import stationary,matrix_values
from re_rl.tasks.math.probability.markov_chain.task import MarkovChainTask


def test_stationary_against_numpy_and_every_recorded_row_operation():
    rng=np.random.default_rng(731)
    for n in range(1,9):
        for _ in range(6):
            weights=rng.integers(1,40,size=(n,n)).tolist()
            p=[[F(v,sum(row)) for v in row] for row in weights]
            events=[];pi=stationary(p,events);numeric=np.array(p,dtype=float)
            lhs=numeric.T-np.eye(n);lhs[-1]=1;rhs=np.zeros(n);rhs[-1]=1
            assert np.allclose(np.array(pi,dtype=float),np.linalg.solve(lhs,rhs),atol=1e-12)
            eigenvalues,eigenvectors=np.linalg.eig(numeric.T)
            vec=np.real(eigenvectors[:,np.argmin(abs(eigenvalues-1))]);vec/=sum(vec)
            assert np.allclose(np.array(pi,dtype=float),vec,atol=1e-12)
            for e in events:
                if e['operation']=='chain_system':a=[[F(v) for v in row] for row in e['matrix']]
                elif e['operation']=='chain_swap':a[e['first']],a[e['second']]=a[e['second']],a[e['first']]
                elif e['operation'] in ('chain_scale','chain_eliminate'):
                    i=e['row'];assert a[i]==[F(v) for v in e['before']]
                    expected=[v/F(e['divisor']) for v in a[i]] if e['operation']=='chain_scale' else [v-F(e['factor'])*w for v,w in zip(a[i],a[e['pivot']])]
                    assert expected==[F(v) for v in e['after']];a[i]=expected
            assert [row[-1] for row in a]==pi
            assert sum(pi)==1 and all(v>0 for v in pi)


def test_periodic_chains_and_analytic_two_state_distributions():
    assert stationary([[0,1],[1,0]],[])==[F(1,2)]*2
    assert stationary([[0,1,0],[0,0,1],[1,0,0]],[])==[F(1,3)]*3
    for a in (F(1,100000),F(1,4),F(1)):
        for b in (F(1,999),F(2,3),F(1)):
            assert stationary([[1-a,a],[b,1-b]],[])==[b/(a+b),a/(a+b)]


def test_exact_fraction_parser_no_cached_solution_and_state_permutation():
    task=MarkovChainTask(matrix=[[F(7,10),F(3,10)],[F(1,5),F(4,5)]])
    task.solve();assert task.final_answer=='π = (2/5, 3/5)'
    for field in ('_pi','_pi_float','final_answer'):setattr(task,field,'stale')
    task.solve();assert task.verify('pi=(.4, .6)')==1
    assert task.verify('(0.6,0.4)')==0
    assert task.verify('(2/5,3/5,0)')==0
    assert task.verify('(2/5,3/5) junk')==0
    assert task.verify('(2/5,3/5)')==1
    assert task.verify('(2/5,1-2/5)')==0
    assert task.verify('(2/5,3e100000)')==0
    task._P=sp.Matrix([[F(4,5),F(1,5)],[F(3,10),F(7,10)]])
    task.solve();assert task.final_answer=='π = (3/5, 2/5)'
    assert task.verify('(2/5,3/5)')==0
    assert json.loads(json.dumps(task.get_result()))['computation_inputs']['matrix']==[['4/5','1/5'],['3/10','7/10']]


@pytest.mark.parametrize('matrix',[[[1,0],[0,1]],[[1,0],[F(1,2),F(1,2)]],[[1,1],[0,1]],[[2,-1],[1,0]],[[float('nan')]],[[True]],[[1,0]],[]])
def test_invalid_or_out_of_scope_matrices(matrix):
    with pytest.raises(ValueError):matrix_values(matrix)


@pytest.mark.parametrize('kwargs',[dict(size=0),dict(size=33),dict(size=2.5),dict(size=True),dict(denom=0),dict(denom=True),dict(size=3,matrix=[[0,1],[1,0]])])
def test_invalid_constructor_parameters(kwargs):
    with pytest.raises(ValueError):MarkovChainTask(**kwargs)


def test_long_exact_vectors_from_bounded_precision_matrices_are_accepted():
    rng=random.Random(19)
    weights=[[rng.randrange(1,2**90) for _ in range(12)] for _ in range(12)]
    matrix=[[F(w,sum(row)) for w in row] for row in weights]
    task=MarkovChainTask(matrix=matrix);task.solve()
    assert max(len(str(v)) for v in task._pi)>256
    assert task.verify(task.final_answer)==1
    assert task.verify('('+'1e'+'9'*3900+','+'0,'*10+'0)')==0
    with pytest.raises(ValueError):MarkovChainTask(matrix=[[1-F(1,2**129),F(1,2**129)],[F(1,2),F(1,2)]])
