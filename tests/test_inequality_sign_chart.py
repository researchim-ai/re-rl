"""Compare exact sets to an independent symbolic inequality solver, plus pole tests."""
import itertools
import sympy as sp
from re_rl.tasks.math.algebra.inequality.sign_chart import sign_chart


def test_quadratics_all_signs_and_degenerate_coefficients():
    x=sp.Symbol('x',real=True)
    for a,b,c in itertools.product(range(-2,3),repeat=3):
        for sign,relation in [('<',sp.Lt),('>',sp.Gt),('≤',sp.Le),('≥',sp.Ge)]:
            expected=sp.solve_univariate_inequality(relation(a*x*x+b*x+c,0),x,relational=False)
            assert sign_chart((a,b,c),(0,1),sign)==expected,(a,b,c,sign)


def test_rational_zero_roots_holes_and_closed_boundaries():
    x=sp.Symbol('x',real=True)
    for a,b,c,d in itertools.product((-1,0,1),repeat=4):
        if c==d==0:continue
        for sign,relation in [('<',sp.Lt),('>',sp.Gt),('≤',sp.Le),('≥',sp.Ge)]:
            expected=sp.solve_univariate_inequality(relation((a*x+b)/(c*x+d),0),x,relational=False)
            if c:expected=expected-sp.FiniteSet(-sp.Rational(d,c))
            assert sign_chart((0,a,b),(c,d),sign)==expected,(a,b,c,d,sign)


def test_absolute_negative_zero_and_positive_bounds():
    x=sp.Symbol('x',real=True)
    for a,b,bound in itertools.product((-2,-1,0,1,2),(-1,0,1),(-1,0,1,2)):
        for sign,relation in [('<',sp.Lt),('>',sp.Gt),('≤',sp.Le),('≥',sp.Ge)]:
            expected=sp.solve_univariate_inequality(relation(sp.Abs(a*x+b),bound),x,relational=False)
            assert sign_chart((0,a,b),(0,1),sign,absolute=bound)==expected
