"""Independent linear algebra, finite enumeration and analytic identity checks."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
import inspect
import itertools
import math
import random
import re
import numpy as np
import pytest
from scipy.integrate import quad
from scipy.stats import norm
import sympy as sp
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.registry import registry
from re_rl.tasks.math.logic.regex_dfa.task import LANGUAGE_TEMPLATES
from re_rl.tasks.math.linear_algebra.linear_execution import row_reduce, determinant, inverse, multiply

NAMES=['continued_fraction','coordinate_geometry','diophantine','expected_value','gaussian_elimination',
       'generating_function','heap_array','hypothesis_testing','least_squares','lhopital','modular_inverse',
       'monty_hall','gram_schmidt','matrix_multiplication','matrix_reasoning','partial_derivatives',
       'partial_fractions','polynomial_factorization','symbolic_simplification','symbolic_regression',
       'recurrence','vieta','taylor_series','triangle_solving','linear','quadratic','cubic','dynamic_programming',
       'frobenius_coin','prime_factorization','conic_sections','category_theory','state_tracking',
       'triangle_sides','propositional_logic','countdown_24','regex_dfa','system_linear']


def expression(value):
    if isinstance(value,dict) and 'expression' in value:return sp.sympify(value['expression'])
    return value


def locals_from_trace(t):
    values={}
    for e in t.algorithm_trace:
        if e.get('function')=='solve' or e.get('function','').startswith('_solve_'):
            values.update(e.get('changes',{}))
    return values


def independent_check(name,t):
    if name=='continued_fraction':
        value=F(t._coeffs[-1])
        for coefficient in reversed(t._coeffs[:-1]):value=coefficient+1/value
        assert value==F(t.p,t.q)
        assert all(c>0 for c in t._coeffs[1:])
    elif name=='coordinate_geometry':
        a=np.array([t.x1,t.y1],dtype=float);b=np.array([t.x2,t.y2],dtype=float)
        if t.subtype=='slope':assert float(t._k)*(b[0]-a[0])==pytest.approx(b[1]-a[1])
        elif t.subtype=='distance_sq':assert float(t.final_answer)==pytest.approx(np.dot(b-a,b-a))
        else:assert t._ref==pytest.approx((a+b)/2)
    elif name=='diophantine':assert t.a*t.x_sol+t.b*t.y_sol==t.c
    elif name=='expected_value':assert t._ev==F(sum(v*w for v,w in zip(t.values,t.weights)),sum(t.weights))
    elif name=='gaussian_elimination':
        expected=np.linalg.solve(np.array(t._A,dtype=float),np.array(t._b,dtype=float)).ravel()
        assert [float(v) for v in t._x]==pytest.approx(expected,rel=1e-9,abs=1e-9)
    elif name=='generating_function':
        # Formal power-series division via denominator recurrence, not sympy.series.
        numerator,denominator=sp.fraction(t._gf)
        p,q=sp.Poly(numerator,t.x),sp.Poly(denominator,t.x)
        coefficients=[]
        for n in range(t.n+1):
            value=p.nth(n)-sum(q.nth(k)*coefficients[n-k] for k in range(1,min(n,q.degree())+1))
            coefficients.append(value/q.nth(0))
        assert t._coeff==coefficients[-1]
    elif name=='heap_array':
        assert Counter(t.source)==Counter(t.answer_list)
        assert all(t.answer_list[(i-1)//2]>=t.answer_list[i] for i in range(1,len(t.answer_list)))
    elif name=='hypothesis_testing':
        pvalue=2*norm.sf(abs((t.mean-t.mu0)/(t.sigma/math.sqrt(t.n))))
        assert t._reject==(pvalue<t.alpha)
    elif name=='least_squares':
        design=np.array([[x,1] for x,y in t._points],dtype=float)
        expected=np.linalg.lstsq(design,np.array([y for x,y in t._points]),rcond=None)[0]
        assert [float(t._k),float(t._b)]==pytest.approx(expected,abs=1e-10)
    elif name=='lhopital':
        function=sp.lambdify(t.x,t._expr,'mpmath')
        import mpmath as mp
        with mp.workdps(60):
            estimate=(function(mp.mpf(str(t._point))+mp.mpf('1e-20'))+function(mp.mpf(str(t._point))-mp.mpf('1e-20')))/2
            assert float(t._limit)==pytest.approx(float(estimate),rel=1e-10,abs=1e-10)
    elif name=='modular_inverse':
        assert t.a*t._inv%t.m==1 and 0<=t._inv<t.m
        assert t._inv==next(i for i in range(t.m) if t.a*i%t.m==1)
    elif name=='monty_hall':
        # Marginalize the car location, host's goat choice and random alternative.
        probability=F(0)
        for car in range(t.n):
            goats=[d for d in range(1,t.n) if d!=car]
            for opened in goats:
                for chosen in range(1,t.n):
                    if chosen!=opened and chosen==car:probability+=F(1,t.n*len(goats)*(t.n-2))
        assert t.prob==probability
    elif name=='gram_schmidt':
        original=sp.Matrix.hstack(*t._vectors);orthogonal=sp.Matrix.hstack(*t._ortho)
        assert original.rank()==orthogonal.rank()==t.k
        assert original.row_join(orthogonal).rank()==t.k
        assert all(t._ortho[i].dot(t._ortho[j])==0 for i in range(t.k) for j in range(i))
    elif name=='matrix_multiplication':
        assert np.array(t._C,dtype=float)==pytest.approx(np.array(t._A,dtype=float)@np.array(t._B,dtype=float))
    elif name=='matrix_reasoning':
        a=np.array(t._matrix,dtype=float)
        if t.subtype=='rank':assert t._answer_value==np.linalg.matrix_rank(a)
        elif t.subtype=='trace':assert t._answer_value==np.trace(a)
        elif t.subtype=='eigenvalues':assert [float(v) for v in t._answer_value]==pytest.approx(sorted(np.linalg.eigvals(a)))
        else:assert float(t._answer_value)==pytest.approx(np.linalg.det(a),abs=1e-8)
    elif name=='partial_derivatives':
        # High-precision numerical derivatives of the given expression.
        import mpmath as mp
        function=sp.lambdify((t.x,t.y),t._func,'mpmath')
        result=sp.lambdify((t.x,t.y),t._ref_expr,'mpmath')
        with mp.workdps(60):
            for x,y in [(mp.mpf('.3'),mp.mpf('.7')),(mp.mpf('1.1'),mp.mpf('-.2'))]:
                estimate=mp.diff((lambda value:function(value,y)) if t.var=='x' else (lambda value:function(x,value)),x if t.var=='x' else y)
                assert float(result(x,y))==pytest.approx(float(estimate),rel=1e-10,abs=1e-10)
    elif name in ('partial_fractions','polynomial_factorization','symbolic_simplification'):
        result={'partial_fractions':'_decomposed','polynomial_factorization':'_factored','symbolic_simplification':'_answer_expr'}[name]
        given={'partial_fractions':'_orig','polynomial_factorization':'_expanded','symbolic_simplification':'_raw_expr'}[name]
        assert sp.cancel(getattr(t,result)-getattr(t,given))==0
    elif name=='symbolic_regression':
        assert all(t._poly.subs(t.x,x)==y for x,y in t._points)
        assert sp.Poly(t._poly,t.x).degree()<=t.degree
        # Enough distinct samples prove the unique polynomial of this degree.
        assert len({x for x,y in t._points})>t.degree
    elif name=='recurrence':
        values=[t.a0,t.a1]
        for n in range(2,20):values.append(t.p*values[-1]+t.q*values[-2])
        assert [int(t._ref_expr.subs(t.n,n)) for n in range(20)]==values
    elif name=='vieta':
        roots=sp.Poly(t._poly,t.x).ground_roots()
        expanded=[root for root,count in roots.items() for _ in range(count)]
        assert len(expanded)==sp.degree(t._poly,t.x)
        assert t._val==(sum(expanded) if t.subtype=='sum' else math.prod(expanded))
    elif name=='taylor_series':
        # Coefficients independently from Cauchy's contour formula.
        import mpmath as mp
        function=sp.lambdify(t.x,t._func,'mpmath')
        with mp.workdps(40):
            for n in range(t.order+1):
                value=mp.quad(lambda theta:function(mp.mpf('.1')*mp.exp(1j*theta))*mp.exp(-1j*n*theta),[0,2*mp.pi])/(2*mp.pi*mp.mpf('.1')**n)
                assert float(sp.Poly(t._ref_expr,t.x).nth(n))==pytest.approx(float(value.real),rel=1e-8,abs=1e-8)
    elif name=='triangle_solving':
        if t.subtype=='right_area':expected=abs(np.linalg.det([[t.a,0],[0,t.b]]))/2
        else:
            angle=math.radians(t.theta if t.subtype=='law_cosines' else 90)
            difference=np.array([t.a,0])-np.array([t.b*math.cos(angle),t.b*math.sin(angle)])
            expected=np.dot(difference,difference)
        assert float(t._val)==pytest.approx(expected)
    elif name=='linear':assert F(t.final_answer)*t.a+t.b==t.c
    elif name in ('quadratic','cubic'):
        values=locals_from_trace(t);roots=values.get('roots',values.get('solutions',values.get('solution')))
        assert roots is not None,values
        if not isinstance(roots,list):roots=[roots]
        actual=[complex(expression(root).evalf()) for root in roots]
        coefficients=[t.a,t.b,t.c]+([t.d] if name=='cubic' else [])
        expected=np.roots(coefficients)
        for root in actual:assert min(abs(root-v) for v in expected)<1e-7
        for root in expected:assert min(abs(root-v) for v in actual)<1e-7
    elif name=='dynamic_programming':
        if t.subtype=='grid_paths':
            @lru_cache(None)
            def paths(r,c):return 1 if min(r,c)==1 else paths(r-1,c)+paths(r,c-1)
            expected=paths(t.rows,t.cols)
        else:
            @lru_cache(None)
            def change(amount,index):
                if index==len(t.coins):return int(amount==0)
                return sum(change(amount-count*t.coins[index],index+1) for count in range(amount//t.coins[index]+1))
            expected=change(t.amount,0)
        assert int(t.final_answer)==expected
    elif name=='frobenius_coin':
        reachable=[False]*(max(t.a*t.b,t.amount)+1);reachable[0]=True
        for value in range(1,len(reachable)):
            reachable[value]=any(value>=coin and reachable[value-coin] for coin in (t.a,t.b))
        assert t.possible==reachable[t.amount]
        assert t.largest==max(i for i,possible in enumerate(reachable[:t.a*t.b]) if not possible)
    elif name=='prime_factorization':assert t._factorization==sp.factorint(t.n)
    elif name=='conic_sections':
        equation=t._equation.split('=')[0].replace('^','**')
        equation=re.sub(r'([0-9])([xy])',r'\1*\2',equation)
        x,y=sp.symbols('x y');p=sp.Poly(sp.sympify(equation),x,y)
        a,c=float(p.coeff_monomial(x*x)),float(p.coeff_monomial(y*y))
        determinant=a*c
        expected='parabola' if determinant==0 else 'hyperbola' if determinant<0 else 'circle' if a==c else 'ellipse'
        assert t._kind==expected
        if expected in ('circle','ellipse'):assert a*float(p.coeff_monomial(1))<0
    elif name=='category_theory':
        if t.task_type=='commutative_diagram':
            maps={m['name']:np.array(m['mapping']) for m in t.morphisms}
            assert t.is_commutative==bool(np.array_equal(maps['h'][maps['f']],maps['k'][maps['g']]))
        else:
            chain=t.morphisms
            assert all(a['target']==b['source'] for a,b in zip(chain,chain[1:]))
            assert t.final_answer.startswith(' ∘ '.join(m['name'] for m in reversed(chain)))
    elif name=='state_tracking':
        # Follow each item's history through its last holder, rather than a world map.
        for target in t.initial_item_locations:
            kind,where=t.initial_item_locations[target];rooms=dict(t.initial_person_rooms)
            for operation,person,value in t.events:
                if operation=='move':rooms[person]=value
                elif value==target:
                    if operation=='take':kind,where='person',person
                    else:kind,where='room',rooms[person]
            final=where if kind=='room' else rooms[where]
            if target==t.target_item:assert t.answer_room==final
    elif name=='triangle_sides':
        possible=all(side<sum([t.a,t.b,t.c])-side for side in (t.a,t.b,t.c))
        assert t.possible==possible
        assert t.max_side==max(c for c in range(1,t.a+t.b+1) if abs(t.a-t.b)<c<t.a+t.b)
    elif name=='propositional_logic':
        import z3
        declarations='\n'.join('(declare-const '+name+' Bool)' for name in t._var_names)
        solver=z3.Solver()
        solver.from_string(declarations+'\n(assert (not '+t._formula_smt+'))')
        assert t._is_tautology==(solver.check()==z3.unsat)
    elif name=='countdown_24':
        import ast
        tree=ast.parse(t.expr,mode='eval')
        numbers=[]
        def evaluate(node):
            if isinstance(node,ast.Expression):return evaluate(node.body)
            if isinstance(node,ast.Constant):numbers.append(node.value);return F(node.value)
            a,b=evaluate(node.left),evaluate(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            raise AssertionError(node)
        assert evaluate(tree)==t.target and Counter(numbers)==Counter(t.numbers)
    elif name=='regex_dfa':
        pattern=t._pattern;s=t._string
        if pattern=='a*b*':expected='ba' not in s
        elif pattern=='(ab)*':expected=s=='ab'*(len(s)//2)
        elif pattern=='([ab][ab])*':expected=len(s)%2==0
        elif pattern=='[ab]*aa[ab]*':expected='aa' in s
        elif pattern=='a[ab]*b':expected=len(s)>=2 and s[0]=='a' and s[-1]=='b'
        else:expected=s.count('a') in (0,2)
        assert t._matches==expected
    elif name=='system_linear':
        matrix=np.asarray(t.matrix,dtype=float);expected=np.linalg.solve(matrix[:,:-1],matrix[:,-1])
        actual=[float(value) for value in re.findall(r'=\s*([+-]?[0-9]+\.[0-9]+)',t.final_answer)]
        assert actual==pytest.approx(expected,abs=.005000001)
    else:raise AssertionError('missing_independent_math_oracle:'+name)


@pytest.mark.parametrize('name',NAMES)
@pytest.mark.parametrize('level',[1,5,10])
@pytest.mark.parametrize('seed',[0,17,31])
def test_independent_math(name,level,seed):
    cls=registry[name];parameters=inspect.signature(cls).parameters
    kinds=getattr(cls,'TASK_TYPES',[None])
    for kind in kinds:
        random.seed(seed);kwargs=dict(language='en',difficulty=level,augment=False)
        if kind is not None:kwargs['subtype' if 'subtype' in parameters else 'task_type']=kind
        if not any(p.kind==inspect.Parameter.VAR_KEYWORD for p in parameters.values()):kwargs={k:v for k,v in kwargs.items() if k in parameters}
        task=cls(**kwargs);task.solve();independent_check(name,task)


def test_exact_matrix_operations_against_external_algebra():
    rng=random.Random(123)
    for n in range(1,6):
        for _ in range(15):
            a=[[rng.randint(-4,4) for _ in range(n)] for _ in range(n)];b=sp.Matrix(a)
            assert determinant(a)==b.det()
            reduced,pivots=row_reduce(a);assert tuple(pivots)==b.rref()[1]
            assert sp.Matrix(reduced)==b.rref()[0]
            if b.det():assert sp.Matrix(inverse(a))==b.inv()
            assert sp.Matrix(multiply(a,a))==b*b


def test_system_statement_preserves_negative_leading_coefficient():
    cls=registry['system_linear'];task=cls(matrix=[[-2,1,3],[1,2,4]],language='en')
    assert '-2' in task.description.splitlines()[0] or '-2' in task.description
    task.solve();independent_check('system_linear',task)


def test_second_order_ode_does_not_read_hidden_roots():
    cls=registry['differential_equation']
    t=cls(task_type='homogeneous_second_order',coefficients={'a':-3,'b':2,'r1':999,'r2':888},language='en')
    t.solve();assert set(t.computation_inputs['coefficients'])=={'a','b'}
    assert '999' not in t.final_answer and '888' not in t.final_answer
    x=sp.Symbol('x')
    for root in (1,2):assert sp.diff(sp.exp(root*x),x,2)-3*sp.diff(sp.exp(root*x),x)+2*sp.exp(root*x)==0
