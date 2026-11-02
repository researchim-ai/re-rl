"""Absolute polynomial integrals, intersections and termwise trace replay."""
import json
import random
import numpy as np
import pytest
import sympy as sp
from scipy.integrate import quad
from re_rl.tasks.math.analysis.area_between_curves.task import AreaBetweenCurvesTask


def test_areas_crossing_negative_touching_and_identical_curves():
    x=sp.Symbol('x')
    for f,g,a,b,expected in [
      (x*x-1,0,-2,2,4),(0,x*x-1,-2,2,4),((x-1)**2,0,0,2,sp.Rational(2,3)),
      (x*x,x*x,-2,2,0),(x,0,0,0,0),(x,0,-1,1,1)]:
        task=AreaBetweenCurvesTask(f=f,g=g,a=a,b=b);task.solve()
        assert task._area==expected and task.verify(task.final_answer)==1
        assert task.verify('junk '+task.final_answer)==0
        before=json.dumps(task.get_result(),sort_keys=True)
        task._area=task.final_answer='stale';task.solve()
        assert json.dumps(task.get_result(),sort_keys=True)==before
    task=AreaBetweenCurvesTask(f=x*x-2,g=0,a=-2,b=2);task.solve()
    assert sp.simplify(task._area-(16*sp.sqrt(2)-8)/3)==0
    assert task.verify(task.final_answer)==1


def test_random_polynomial_areas_against_independent_float_quadrature():
    rng=random.Random(13);x=sp.Symbol('x')
    for _ in range(50):
        coefficients=[rng.randint(-4,4) for _ in range(5)]
        coefficients[0]=rng.choice([-3,-1,1,3])
        p=sp.Poly.from_list(coefficients,x).as_expr();g=x**3-2*x
        task=AreaBetweenCurvesTask(f=g+p,g=g,a=-3,b=3);task.solve()
        roots=np.roots(coefficients);points=sorted(float(z.real) for z in roots if abs(z.imag)<1e-7 and -3<z.real<3)
        expected=quad(lambda z:abs(np.polyval(coefficients,z)),-3,3,points=points,epsabs=1e-9)[0]
        assert float(task._area)==pytest.approx(expected,rel=1e-9,abs=1e-9)
        assert task.verify(task.final_answer)==1


def test_every_polynomial_trace_evaluation_and_segment_is_consistent():
    x=sp.Symbol('x');task=AreaBetweenCurvesTask(f=(x-1)*(x+2)*(x-2),g=0,a=-3,b=3)
    task.solve();events=task.algorithm_trace
    assert task.computation_inputs['f']==str(task._f) and '_area' not in task.computation_inputs
    for e in events:
        if e['operation']=='poly_area_primitive':
            term=sp.sympify(e['term']);expected=sp.sympify(e['coefficient'])*x**e['power']
            assert sp.expand(sp.diff(term,x)-expected)==0
        elif e['operation']=='poly_area_evaluation':
            expected=sp.sympify(e['coefficient'])*sp.sympify(e['point'])**e['power']
            assert sp.simplify(expected-sp.sympify(e['contribution']))==0
        elif e['operation']=='poly_area_segment':
            assert sp.simplify(sp.sympify(e['F_upper'])-sp.sympify(e['F_lower'])-sp.sympify(e['signed']))==0
            assert sp.simplify(abs(sp.sympify(e['signed']))-sp.sympify(e['area']))==0


@pytest.mark.parametrize('kwargs',[
 dict(span=0),dict(span=True),dict(gdeg=9),dict(kmax=-1),dict(f=sp.Symbol('x')),
 dict(f='x',g=0,a=0,b=1),dict(f=sp.sin(sp.Symbol('x')),g=0,a=0,b=1),
 dict(f=sp.Symbol('y'),g=0,a=0,b=1),dict(f=sp.Symbol('x'),g=0,a=1,b=0)])
def test_invalid_polynomial_parameters(kwargs):
    with pytest.raises(ValueError):AreaBetweenCurvesTask(**kwargs)


def test_tiny_areas_use_nonzero_scientific_output_and_strict_grading():
    from fractions import Fraction
    x=sp.Symbol('x');task=AreaBetweenCurvesTask(f=x**8,g=0,a=0,b=Fraction(1,10**150))
    task.solve();assert task._area==sp.Rational(1,9*10**1350)
    assert 'e-' in task.final_answer and task.verify(task.final_answer)==1
    assert task.verify('0')==0 and task.verify('1e100000')==0


def test_named_symbol_assumptions_are_normalized_but_inexact_coefficients_are_rejected():
    x=sp.Symbol('x',real=True)
    task=AreaBetweenCurvesTask(f=x*x-1,g=0,a=-2,b=2);task.solve()
    assert task._area==4
    with pytest.raises(ValueError):AreaBetweenCurvesTask(f=sp.Float(.1)*x,g=0,a=0,b=1)
