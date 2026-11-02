"""Independent small-state, algebraic and matrix oracles for the migration."""
import itertools
import json
import random
import math
from fractions import Fraction as F
from unittest.mock import patch
import numpy as np
import sympy as sp
from scipy.sparse.csgraph import shortest_path
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
from re_rl.tasks.recomputed_execution import coverage

G={**ALL_TASK_GENERATORS,**ALL_VISUAL_TASK_GENERATORS}


def make(name,kind=None,level=5):
    random.seed(61)
    return G[name](language='en',difficulty=level,augment=False,**({'task_type':kind} if kind else {}))


def test_tri_permanent_against_permutation_enumeration_and_linear_path():
    from re_rl.tasks.math.linear_algebra.tri_perm.task import tri_perm
    rng=random.Random(77)
    for n in range(1,8):
        diag=[rng.randrange(-3,4) for _ in range(n)];up=[rng.randrange(-2,3) for _ in range(n-1)];lo=[rng.randrange(-2,3) for _ in range(n-1)]
        matrix=[[diag[i] if i==j else up[i] if j==i+1 else lo[j] if i==j+1 else 0 for j in range(n)] for i in range(n)]
        expected=sum(math.prod(matrix[i][perm[i]] for i in range(n)) for perm in itertools.permutations(range(n)))
        assert tri_perm(diag,up,lo)[-1][0]==expected
    with patch('re_rl.tasks.math.linear_algebra.tri_perm.task._ryser',side_effect=AssertionError('oracle_in_production')):
        assert len(tri_perm([2]*1000,[1]*999,[1]*999))==1000


def test_lights_gf2_and_knight_count_without_generation_witnesses():
    for kind in type(make('lights_path',level=2)).TASK_TYPES:
        task=make('lights_path',kind,level=2)
        n=len(task.lights);solutions=[]
        for bits in itertools.product((0,1),repeat=n):
            actual=[bits[i]^(bits[i-1] if i else 0) for i in range(n)]
            if actual==task.lights:solutions.append(bits)
        assert len(solutions)==1
        task.presses='hidden witness must not be used';task.solve()
        assert task.recovered==list(solutions[0])
    task=make('gf2_solve',level=3);n=len(task.equations)
    valid=[v for v in itertools.product((0,1),repeat=n) if all((sum(v[j] for j in earlier)+v[i])%2==rhs for i,(earlier,rhs) in enumerate(task.equations))]
    assert len(valid)==1;task.values='stale';task.solve();assert tuple(task.values)==valid[0]
    task=make('claim_count',level=1);claims=task.claims;models=[]
    for flags in itertools.product((False,True),repeat=len(claims)):
        count=sum(flags)
        if count and all(flag==(claim==count) for flag,claim in zip(flags,claims)):models.append(flags)
    assert len(models)==1 and sum(models[0])==task.count
    assert 'At least one' in task.description


def test_polynomial_witnesses_are_not_used_for_interpolation_division_or_differences():
    x=sp.Symbol('x')
    task=make('lagrange_interpolation');poly=sp.interpolate(list(zip(task.xs,task.ys)),x);task.coeffs='hidden';task.solve()
    assert task.answer==poly.subs(x,task.xq)
    for kind in type(make('difference_table')).TASK_TYPES:
        task=make('difference_table',kind);poly=sp.interpolate(list(enumerate(task.values)),x);task.coeffs='hidden';task.solve()
        assert task.nxt==poly.subs(x,len(task.values))
        assert task.delta==sp.Poly(poly,x).LC()*math.factorial(sp.degree(poly,x))
    task=make('poly_div');p=sp.Poly.from_list(task.dividend,x);d=sp.Poly.from_list(task.divisor,x);q,r=sp.div(p,d)
    task.quotient=task.remainder='hidden';task.solve()
    assert sp.Poly.from_list(task.quotient,x)==q and sp.Poly.from_list(task.remainder,x)==r
    assert 'quotient' not in task.computation_inputs and 'remainder' not in task.computation_inputs


def test_gears_and_voltage_divider_use_only_published_boundary_values():
    task=make('gear_train');expected=F(task.initial_rpm*task.teeth[0],task.teeth[-1]);task.speeds='stale';task.solve()
    assert task.answer==expected and 'speeds' not in task.computation_inputs
    task=make('voltage_divider','part');expected=F(task.source_voltage*task.resistors[task.k-1],sum(task.resistors));task.current='hidden';task.solve()
    assert task.answer==expected and 'current' not in task.computation_inputs
    assert task.verify(str(expected))==1 and task.verify('999 '+str(expected))==0


def test_knight_distance_with_independent_adjacency_matrix_and_complex_roots():
    adjacency=np.full((64,64),np.inf);np.fill_diagonal(adjacency,0)
    for u in range(64):
        r,c=divmod(u,8)
        for v in range(64):
            a,b=divmod(v,8)
            if sorted((abs(r-a),abs(c-b)))==[1,2]:adjacency[u,v]=1
    dist=shortest_path(adjacency,directed=False)
    task=make('knight_moves');task.path='hidden';task.solve()
    index=lambda point:8*point[0]+point[1]
    assert task.answer==dist[index(task.start),index(task.goal)]
    task=make('roots_of_unity');expected=np.roots([1]+[0]*(task.n-1)+[-task.R])
    assert all(min(abs(z-w) for w in expected)<1e-6 for z in task._roots)
    assert task.verify(task.final_answer+'; junk')==0


def test_non_scalar_grading_rejects_discarded_junk_or_wrong_numbers():
    for name,kind in [('hamming_code','encode'),('rotation_reflection',None),('base_conversion',None),('union_find','same')]:
        task=make(name,kind);answer=str(task.final_answer)
        assert task.verify('<answer>'+answer+'</answer>')==1
        assert task.verify('<answer>999 '+answer+'</answer>')==0
    task=make('hamming_code','encode');assert task.verify('junk'+task.final_answer)==0


def test_projected_operation_inputs_never_export_generated_balances_or_answers():
    for name,field,keys in [('ledger_guard','ops',{'sign','amount'}),('mix_chain','steps',{'out','added'})]:
        task=make(name);data=task.computation_inputs[field];assert all(set(row)==keys for row in data)
        expected=task.final_answer
        for row in getattr(task,field):
            for key in set(row)-keys:row[key]='hidden/stale'
        task.solve();assert task.final_answer==expected
    task=make('mod_chain');assert all(len(row)==2 for row in task.computation_inputs['ops'])


def test_algebraic_and_trigonometric_complex_answers_are_safe_and_supported():
    from re_rl.tasks.candidate_verification import complex_value
    task=make('roots_of_unity');task.n=4;task.R=1;task.solve()
    assert task.verify('1;-1;cos(pi/2)+i*sin(pi/2);exp(-i*pi/2)')==1
    assert abs(complex_value('(1+sqrt(3)*i)/2')-complex(.5,math.sqrt(3)/2))<1e-12
    assert complex_value("__import__('os').system('true')") is None
    assert complex_value('2**10000000') is None
    assert task.verify(task.final_answer+';not_a_root')==0


def test_early_exit_and_kronecker_entry_do_not_manufacture_extra_work():
    task=make('domino_chain');task.dominoes=[(0,0),(1,0)]+[(0,0)]*20;task.solve()
    indices=[e['changes']['index'] for e in task.algorithm_trace if e.get('function')=='first_break' and 'index' in e.get('changes',{})]
    assert set(indices)=={0}
    from re_rl.tasks.math.linear_algebra.kron_entry.task import kron_trace
    rng=random.Random(49)
    for n in range(1,6):
        factors=[[[rng.randrange(-2,3) for _ in range(2)] for _ in range(2)] for _ in range(n)]
        matrix=np.array([[1]],dtype=object)
        for factor in factors:matrix=np.kron(matrix,np.array(factor,dtype=object))
        row=rng.randrange(2**n);col=rng.randrange(2**n)
        trace=kron_trace(factors,row,col)
        assert trace[-1]==(matrix[row,col],sum(matrix[i,i] for i in range(2**n)))
    with patch('re_rl.tasks.math.linear_algebra.kron_entry.task._kron',side_effect=AssertionError('full_matrix_in_production')):
        assert len(kron_trace([[[1,1],[0,1]]]*100,0,0))==100


def test_task_traces_exclude_router_choices_and_import_bookkeeping():
    task=make('shoelace_area')
    expressions=[event.get('expression','') for event in task.algorithm_trace]
    assert not any(value.startswith('from re_rl.tasks.candidate_recomputations import ') for value in expressions)
    assert not any(value.startswith(('if name==','elif name==','elif name in ')) and value.endswith(':') for value in expressions)
    assert any('total+=' in value or 'total +=' in value for value in expressions)
