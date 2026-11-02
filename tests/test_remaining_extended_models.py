"""Independent checks for the rest of the legacy mathematical and visual families."""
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
from scipy.optimize import linprog
from scipy.stats import linregress
import sympy as sp
import z3
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
from re_rl.tasks.registry import registry
from re_rl.tasks.math.algebra.inequality.sign_chart import sign_chart

NAMES=['allen_relations','arithmetic','bar_chart_read','calculus','cipher_decode','circuit_resistance_image',
 'clock_read','combinatorial_games','combinatorics','complex_number','differential_equation','exponential',
 'financial_math','function_plot_read','game_theory_optimal','geometry','group_theory','inequality','integral',
 'lambda_calculus','limits','logarithmic','matrix','nim_game','number_theory','optimization','ordering_puzzle',
 'pie_chart_read','pv_cycle_image','scatter_plot','seating_circular','sequence','series','set_logic',
 'sprague_grundy','statistics','text_stats','trigonometry','vector_3d']


def values(t):
    result={}
    for event in t.algorithm_trace:
        if event.get('function')=='solve' or event.get('function','').startswith('_solve_'):
            result.update(event.get('changes',{}))
    return result


def scalar(x):
    if isinstance(x,dict) and 'permutation' in x:
        from sympy.combinatorics import Permutation
        return Permutation(x['permutation'])
    if isinstance(x,dict) and 'expression' in x:
        from sympy.combinatorics import Permutation
        return sp.sympify(x['expression'],locals={'Permutation':Permutation})
    if isinstance(x,dict) and 'real' in x:return complex(x['real'],x['imag'])
    if isinstance(x,dict) and 'matrix' in x:return sp.Matrix(x['matrix'])
    return x


def close(a,b,tol=1e-8):
    assert complex(a)==pytest.approx(complex(b),rel=tol,abs=tol)


def lambda_reference(term):
    def convert(t,scope=()):
        if t[0]=='var':return ('bound',scope.index(t[1])) if t[1] in scope else ('free',t[1])
        if t[0]=='abs':return ('lambda',convert(t[2],(t[1],)+scope))
        return ('apply',convert(t[1],scope),convert(t[2],scope))
    def shift(t,amount,cutoff=0):
        if t[0]=='bound':return ('bound',t[1]+amount if t[1]>=cutoff else t[1])
        if t[0]=='free':return t
        if t[0]=='lambda':return ('lambda',shift(t[1],amount,cutoff+1))
        return ('apply',shift(t[1],amount,cutoff),shift(t[2],amount,cutoff))
    def substitute(t,arg,depth=0):
        if t[0]=='bound':return shift(arg,depth) if t[1]==depth else t
        if t[0]=='free':return t
        if t[0]=='lambda':return ('lambda',substitute(t[1],arg,depth+1))
        return ('apply',substitute(t[1],arg,depth),substitute(t[2],arg,depth))
    def step(t):
        if t[0] in ('bound','free'):return t,False
        if t[0]=='lambda':
            body,changed=step(t[1]);return ('lambda',body),changed
        if t[1][0]=='lambda':return shift(substitute(t[1][1],shift(t[2],1)),-1),True
        left,changed=step(t[1])
        if changed:return ('apply',left,t[2]),True
        right,changed=step(t[2]);return ('apply',t[1],right),changed
    result=convert(term);initial=result;count=0
    for _ in range(500):
        updated,changed=step(result)
        if not changed:return result,count,convert
        count+=1;result=updated
    raise AssertionError('reference_normalization_limit')


@lru_cache(None)
def kayles_game(runs):
    """Full disjoint-board game graph, without the xor decomposition used in production."""
    reachable=set()
    for i,length in enumerate(runs):
        for count in (1,2):
            for position in range(length-count+1):
                remaining=list(runs[:i]+runs[i+1:])+[position,length-position-count]
                state=tuple(sorted(v for v in remaining if v))
                reachable.add(kayles_game(state))
    return next(value for value in itertools.count() if value not in reachable)


def check(name,t):
    k=getattr(t,'task_type',getattr(t,'subtype',None));v=values(t)
    if name=='allen_relations':
        a,b=t.A;c,d=t.B
        definitions={'before':b<c,'after':a>d,'meets':b==c,'met-by':a==d,
          'equal':a==c and b==d,'starts':a==c and b<d,'started-by':a==c and b>d,
          'finishes':a>c and b==d,'finished-by':a<c and b==d,'during':c<a and b<d,
          'contains':a<c and d<b,'overlaps':a<c<b<d,'overlapped-by':c<a<d<b}
        assert [name for name,holds in definitions.items() if holds]==[t.rel]
    elif name=='arithmetic':
        def evaluate(node):
            label=type(node).__name__
            if label=='NumberNode':return float(node.value)/(100 if node.is_percentage else 1)
            if label=='UnaryOpNode':return math.sqrt(evaluate(node.operand))
            a,b=evaluate(node.left),evaluate(node.right)
            return {'+':lambda:a+b,'-':lambda:a-b,'*':lambda:a*b,'/':lambda:a/b,'^':lambda:a**b}[node.op]()
        close(t.answer,evaluate(t.expression_tree))
    elif name in ('bar_chart_read','pie_chart_read'):
        ranked=sorted(range(len(t.values)),key=lambda i:t.values[i])
        assert t.i_min==ranked[0] and t.i_max==ranked[-1]
        if k in ('max_category','largest'):assert t.final_answer==t.labels[ranked[-1]]
        elif k in ('min_category','smallest'):assert t.final_answer==t.labels[ranked[0]]
        else:assert int(t.final_answer)==(sum(t.values) if k=='total' else max(t.values)-min(t.values))
    elif name=='calculus':
        result=scalar(v['result_expr']);x=sp.Symbol('x');f=sp.lambdify(x,t.function,'mpmath')
        import mpmath as mp
        with mp.workdps(50):
            if k=='differentiation':
                for point in (.3,.8,1.7):close(result.subs(x,point),mp.diff(f,point))
            else:assert sp.expand(sp.diff(result,x)-t.function)==0
    elif name=='cipher_decode':
        encoded=''.join(chr(97+(ord(c)-97+t.shift)%26) for c in t.plain) if t.subtype=='caesar' else ''.join(t.key[c] for c in t.plain)
        assert encoded==t.cipher
    elif name=='circuit_resistance_image':
        def equivalent(tree):
            if tree[0]=='leaf':return F(tree[1])
            a,b=equivalent(tree[1]),equivalent(tree[2])
            return a+b if tree[0]=='series' else 1/(1/a+1/b)
        close(t._answer_numbers[0],equivalent(t.tree))
    elif name=='clock_read':
        hour,minute=map(int,t.final_answer.split(':'));assert hour%12==t.hour%12 and minute==t.minute
    elif name in ('game_theory_optimal','combinatorial_games'):
        if t.subtype in ('subtraction','subtraction_move'):
            @lru_cache(None)
            def win(n):return any(m<=n and not win(n-m) for m in t.moves)
            if name=='game_theory_optimal':assert t._first_wins==win(t.heap)
            else:
                assert t.is_winning==win(t.heap)
                assert t.answer_move==(next((m for m in t.moves if m<=t.heap and not win(t.heap-m)),0))
        elif t.subtype in ('nim','misere_nim'):
            xor=math.prod([1])
            from functools import reduce
            from operator import xor as xor_operator
            nim=reduce(xor_operator,t.heaps,0)
            expected=(len(t.heaps)%2==0) if t.subtype=='misere_nim' and max(t.heaps)==1 else nim!=0
            assert (t._first_wins if name=='game_theory_optimal' else t.first_wins)==expected
        elif t.subtype=='wythoff':
            used=set();cold=set()
            for n in range(max(t.a,t.b)+1):
                a=next(i for i in itertools.count() if i not in used);b=a+n
                used.update((a,b));cold.add((a,b))
            assert t.first_wins==((min(t.a,t.b),max(t.a,t.b)) not in cold)
        else:assert t.first_wins==bool(t.rows*t.cols>1)
    elif name=='combinatorics':
        if k=='permutations':expected=sp.factorial(t.n)
        elif k=='permutations_k':expected=math.prod(range(t.n-t.k+1,t.n+1))
        elif k in ('combinations','binomial'):expected=sp.binomial(t.n,t.k)
        elif k=='combinations_repetition':expected=sp.binomial(t.n+t.k-1,t.k)
        elif k=='multinomial':
            expected=1;remaining=t.n
            for count in t.groups:expected*=sp.binomial(remaining,count);remaining-=count
        elif k=='pigeonhole':expected=t.k*(t.m-1)+1
        elif k=='inclusion_exclusion':expected=sum(any(n%d==0 for d in t.divisors) for n in range(1,t.n+1))
        elif k=='derangements':
            a,b=1,0
            for n in range(2,t.n+1):a,b=b,(n-1)*(a+b)
            expected=b if t.n else a
        elif k=='stars_and_bars':expected=sp.binomial(t.n+t.k-1,t.n)
        else:expected=sp.factorial(t.n-1)
        assert int(t.final_answer)==expected
    elif name=='complex_number':
        z=complex(getattr(t,'a',0),getattr(t,'b',0))
        if k=='arithmetic':
            a=complex(t.a1,t.b1);b=complex(t.a2,t.b2)
            expected={'+':a+b,'-':a-b,'*':a*b,'/':a/b}[t.op]
            close(scalar(v['result']),expected)
        elif k=='modulus':close(v['modulus']**2,t.a**2+t.b**2)
        elif k=='argument':close(complex(math.cos(v['argument']),math.sin(v['argument'])),z/abs(z))
        elif k=='polar_form':close(v['r']*complex(math.cos(v['phi']),math.sin(v['phi'])),z)
        elif k=='power':close(scalar(v['result']),sp.expand((sp.Integer(t.a)+sp.I*t.b)**t.n))
        elif k=='roots':
            roots=[complex(str(value).replace('i','j').replace(' ','')) for value in v['roots']]
            assert len(roots)==t.n
            for root in roots:close(root**t.n,z,tol=.01)
        elif k=='conjugate':assert t.final_answer==t._format_complex(t.a,-t.b)
        else:
            if v['discriminant']>=0:roots=[v['z1'],v['z2']]
            else:roots=[complex(v['real_part'],v['imag_part']),complex(v['real_part'],-v['imag_part'])]
            for root in roots:close(root*root+t.coef_a*root+t.coef_b,0)
    elif name=='differential_equation':
        x=sp.Symbol('x');c=t.coefficients
        if k=='separable':close(v['ratio']*c['b'],c['a'])
        elif k=='linear_first_order':close(v['y_particular']*c['p'],c['q'])
        elif k=='homogeneous_second_order':
            for root in (scalar(v['r1']),scalar(v['r2'])):assert sp.simplify(root**2+c['a']*root+c['b'])==0
        elif k=='cauchy_problem':close(v['C']*math.exp(c['a']*t.initial_conditions['x0']),t.initial_conditions['y0'])
        else:assert f"{c['k']}x" in t.final_answer
    elif name=='exponential':
        if (t.d-t.c)/t.a>0:close(t.a*math.exp(t.b*float(scalar(v['sol_val'])))+t.c,t.d)
        else:assert 'No solution' in t.final_answer
    elif name=='financial_math':
        r=t.rate/100;n=t.time
        if k=='simple_interest':expected=t.principal+sum(t.principal*r for _ in range(n))
        elif k=='compound_interest':
            expected=t.principal
            for _ in range(n*t.compounding):expected*=1+r/t.compounding
        elif k=='present_value':
            expected=t.future_value
            for _ in range(n):expected/=1+r
            assert 'principal' not in t.computation_inputs
        elif k=='annuity_pv':expected=sum(t.payment/(1+r)**period for period in range(1,n+1))
        elif k=='annuity_fv':
            expected=0
            for _ in range(n):expected=expected*(1+r)+t.payment
        elif k=='loan_payment':
            payment=v['pmt'];remaining=t.principal
            for _ in range(n*12):remaining=remaining*(1+r/12)-payment
            close(remaining,0,tol=1e-4);return
        else:expected=-t.principal+sum(cash/(1+r)**period for period,cash in enumerate(t.cash_flows,1))
        actual=float(t.final_answer.split('=')[-1]);assert actual==pytest.approx(expected,abs=.0051)
    elif name=='function_plot_read':
        roots=np.roots([float(c) for c in t.plot_coefficients]);real={round(r.real,5) for r in roots if abs(r.imag)<1e-5}
        assert t.n_roots==len(real);close(t.y0,float(t.plot_coefficients[-1]))
    elif name=='geometry':
        a=np.array([getattr(t,'ax',0),getattr(t,'ay',0),getattr(t,'az',0)]);b=np.array([getattr(t,'bx',0),getattr(t,'by',0),getattr(t,'bz',0)])
        if k=='triangle_area_coords':close(v['area'],abs(float(sp.Polygon(sp.Point(t.x1,t.y1),sp.Point(t.x2,t.y2),sp.Point(t.x3,t.y3)).area)))
        elif k=='triangle_area_sides':
            cosine=(t.a*t.a+t.b*t.b-t.c*t.c)/(2*t.a*t.b);close(v['area'],t.a*t.b*math.sqrt(1-cosine*cosine)/2)
        elif k.startswith('distance_'):close(v['distance'],np.linalg.norm(np.array([t.x2-t.x1,t.y2-t.y1]+([t.z2-t.z1] if k=='distance_3d' else []))))
        elif k=='circle_area':close(v['area'],quad(lambda radius:2*math.pi*radius,0,t.r)[0])
        elif k=='circle_circumference':close(v['circumference'],2*math.pi*t.r)
        elif k=='sphere_volume':close(v['volume'],quad(lambda x:math.pi*(t.r*t.r-x*x),-t.r,t.r)[0])
        elif k=='cylinder_volume':close(v['volume'],quad(lambda x:math.pi*t.r*t.r,0,t.h)[0])
        elif k=='cone_volume':close(v['volume'],quad(lambda x:math.pi*(t.r*x/t.h)**2,0,t.h)[0])
        elif k=='dot_product':close(v['dot'],np.dot(a,b))
        elif k=='cross_product':assert [v['i_comp'],v['j_comp'],v['k_comp']]==pytest.approx(np.cross(a,b))
        elif k=='angle_between_vectors':close(math.cos(math.radians(v['angle_deg'])),np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)))
        elif k=='midpoint':assert [v['mx'],v['my']]==pytest.approx([(t.x1+t.x2)/2,(t.y1+t.y2)/2])
        elif t.x1!=t.x2:
            close(v['slope']*t.x1+v['intercept'],t.y1);close(v['slope']*t.x2+v['intercept'],t.y2)
    elif name=='group_theory':
        if k=='group_properties':
            if t.property_type=='is_abelian':assert t.final_answer.lower()==('yes' if t.group_type=='cyclic' or t.degree<=2 else 'no')
            else:assert int(t.final_answer)==(t.modulus if t.group_type=='cyclic' else math.factorial(t.degree))
        elif t.group_type=='cyclic':
            if k=='inverse_element':assert (t.element*int(t.final_answer))%t.modulus==1
            else:assert int(t.final_answer)==next(i for i in range(1,t.modulus+1) if t.element*i%t.modulus==0)
        elif k=='inverse_element':assert t.element*scalar(v['inv_perm'])==t.element**0
        else:
            identity=t.element**0;power=identity
            for order in itertools.count(1):
                power=power*t.element
                if power==identity:break
            assert int(t.final_answer)==order
    elif name=='inequality':
        x=sp.Symbol('x',real=True);relation={'<':sp.Lt,'>':sp.Gt,'≤':sp.Le,'≥':sp.Ge}
        if k=='linear':constraints=[relation[t.sign](t.a*x+t.b,t.c)]
        elif k=='quadratic':constraints=[relation[t.sign](t.a*x*x+t.b*x+t.c,0)]
        elif k=='rational':constraints=[relation[t.sign]((t.a*x+t.b)/(t.c*x+t.d),0)]
        elif k=='absolute':constraints=[relation[t.sign](sp.Abs(t.a*x+t.b),t.value)]
        else:constraints=[relation[t.sign1](t.a1*x+t.b1,t.c1),relation[t.sign2](t.a2*x+t.b2,t.c2)]
        expected=sp.S.Reals
        for constraint in constraints:expected=expected.intersect(sp.solve_univariate_inequality(constraint,x,relational=False))
        if k=='rational' and t.c:expected-=sp.FiniteSet(-sp.Rational(t.d,t.c))
        assert t._solution_set==expected
    elif name=='integral':
        if k in ('definite_polynomial','area'):
            expected=quad(lambda x:abs(np.polyval(t.coefficients,x)) if k=='area' else np.polyval(t.coefficients,x),t.lower_bound,t.upper_bound,epsabs=1e-7)[0]
            close(float(F(t.final_answer)),expected,tol=1e-6)
        elif k=='indefinite_polynomial':
            for point in (.3,1.2):close(sum(float(F(coef))*power*point**(power-1) for coef,power in v['result_terms']),np.polyval(t.coefficients,point))
        elif k=='definite_trig':close(float(t.final_answer),quad(lambda x:t.trig_coef*(math.sin(x) if t.trig_type=='sin' else math.cos(x)),0,math.pi)[0])
        else:
            x=sp.Symbol('x');text=t.final_answer.split('+ C')[0];text=re.sub(r'([0-9])(?=(?:sin|cos))',r'\1*',text)
            result=sp.sympify(text);given=t.trig_coef*(sp.sin(x) if t.trig_type=='sin' else sp.cos(x))
            assert sp.diff(result,x)-given==0
    elif name=='lambda_calculus':
        normalized,count,convert=lambda_reference(t.term)
        if k=='beta_steps':assert t.steps==count and convert(t.nf)==normalized
        else:assert t.is_nf==(count==0)
    elif name=='limits':
        # Numerical approach independently checks the symbolic limit on a sequence.
        import mpmath as mp
        variable=t.n_symbol if k=='sequence' else t.x
        function=sp.lambdify(variable,t.expression,'mpmath')
        result=sp.sympify(t.final_answer)
        if result.is_finite:
            with mp.workdps(80):
                if k in ('sequence','infinity'):estimate=function(mp.mpf('1e30'))
                else:
                    point=mp.mpf(str(t.point));h=mp.mpf('1e-25');estimate=(function(point+h)+function(point-h))/2
                close(float(result.evalf()),float(estimate),tol=1e-7)
        else:assert result in (sp.oo,-sp.oo,sp.zoo)
    elif name=='logarithmic':close(t.a*math.log(t.b*v['x'])+t.c,t.d)
    elif name=='matrix':
        if k in ('multiplication','add'):expected=(sp.Matrix(t.matrix_a)*sp.Matrix(t.matrix_b)) if k=='multiplication' else (sp.Matrix(t.matrix_a)+sp.Matrix(t.matrix_b));assert np.asarray(v['C'],dtype=float)==pytest.approx(np.array(expected,dtype=float))
        else:
            matrix=sp.Matrix(t.matrix)
            if k=='determinant':assert int(t.final_answer)==matrix.det()
            elif k=='rank':assert int(t.final_answer)==matrix.rank()
            elif k=='trace':assert int(t.final_answer)==int(matrix.trace())
            elif k=='inverse':
                if matrix.det():assert np.asarray(v['inverse'],dtype=float)==pytest.approx(np.array(matrix.inv(),dtype=float))
            elif k=='transpose':assert np.asarray(v['transposed'],dtype=float)==pytest.approx(np.array(matrix.T,dtype=float))
            elif k=='scalar_mult':assert np.asarray(v['result'],dtype=float)==pytest.approx(np.array(matrix*t.scalar,dtype=float))
            else:
                actual=[complex(scalar(x)) for x in v['eigenvalues']];expected=[complex(root.evalf()) for root,count in matrix.eigenvals().items() for _ in range(count)]
                for root in actual:assert min(abs(root-x) for x in expected)<1e-7
    elif name=='nim_game':
        expected=0
        for pile in t.piles:expected^=pile
        assert t.nim_sum==expected
        if t.winning_move is not None:
            index,amount,new_size=t.winning_move
            # Move representation is checked in the dedicated small-game oracle.
            assert expected!=0 and new_size==t.piles[index]-amount and 0<amount<=t.piles[index]
            assert expected^t.piles[index]^new_size==0
    elif name=='number_theory':
        if k=='gcd_lcm':assert v['gcd_val']==math.gcd(t.a,t.b) and v['lcm_val']==math.lcm(t.a,t.b)
        elif k=='euler_totient':assert int(t.final_answer)==sum(math.gcd(i,t.n)==1 for i in range(1,t.n+1))
        elif k=='chinese_remainder':
            for residue,modulus in t.congruences:assert v['result']%modulus==residue%modulus
        elif k=='diophantine':assert t.a*v['x0']+t.b*v['y0']==t.c
        elif k=='modular_arithmetic':assert int(t.final_answer)==pow(t.a,t.b,t.m)
        elif k=='prime_factorization':assert math.prod(v['factors'])==t.n
        else:assert v['remainder']==t.n%t.d
    elif name=='optimization':
        if k=='linear_programming':
            oracle=linprog(-np.asarray(t.lp_objective,dtype=float),A_ub=[r for r,b in t.lp_constraints],b_ub=[b for r,b in t.lp_constraints],bounds=[(0,None)]*t.lp_vars,method='highs')
            assert oracle.success
            point,value=t.optimum;close(float(value),-oracle.fun)
            assert all(sum(c*x for c,x in zip(row,point))<=rhs for row,rhs in t.lp_constraints)
        else:
            roots=np.roots(np.polyder(t.coefficients));real=[r.real for r in roots if abs(r.imag)<1e-8]
            assert sorted(p['x'] for p in t.critical_points)==pytest.approx(sorted(real),abs=1e-7)
            if k=='max_min_interval':
                a,b=t.interval;candidates=[a,b]+[r for r in real if a<r<b];value=[np.polyval(t.coefficients,r) for r in candidates]
                close(t.maximum[1],max(value));close(t.minimum[1],min(value))
    elif name in ('ordering_puzzle','seating_circular'):
        people=t.names if name=='ordering_puzzle' else t.people;n=len(people);positions={p:z3.Int(p) for p in people};solver=z3.Solver()
        solver.add(z3.Distinct(*positions.values()),*(z3.And(p>=0,p<n) for p in positions.values()))
        def adjacent(a,b):return z3.Or(z3.Abs(positions[a]-positions[b])==1,z3.Abs(positions[a]-positions[b])==n-1)
        for clue in t.clues:
            kind,a,*tail=clue
            if kind in ('before','immediate'):solver.add(positions[a]<positions[tail[0]] if kind=='before' else positions[tail[0]]==positions[a]+1)
            elif kind in ('first','last','at'):solver.add(positions[a]==(0 if kind=='first' else n-1 if kind=='last' else tail[0]))
            else:solver.add(adjacent(a,tail[0]) if kind=='next' else z3.Not(adjacent(a,tail[0])))
        if name=='ordering_puzzle':solver.add(z3.Or(*(positions[p]!=i for i,p in enumerate(t.true_order))))
        else:solver.add(z3.Or(*(z3.Not(adjacent(t.query,p)) for p in t.answer_neighbors)))
        assert solver.check()==z3.unsat
    elif name=='pv_cycle_image':
        vertices=t.points;expected=sum((p+q)/2*(b-a) for (a,p),(b,q) in zip(vertices,vertices[1:]+vertices[:1]));close(v['w'],abs(expected)) if 'w' in v else close(float(re.search(r'=\s*([+-]?[0-9.eE+-]+)',t.final_answer).group(1)),abs(expected),tol=.001)
    elif name=='scatter_plot':
        close(t.r,np.corrcoef(t.xs,t.ys)[0,1]);assert t.kind==('positive' if t.r>.55 else 'negative' if t.r<-.55 else 'none')
    elif name=='sequence':
        if k=='arithmetic_nth':expected=sum([t.a1]+[t.d]*(t.n-1))
        elif k=='arithmetic_sum':expected=sum(t.a1+i*t.d for i in range(t.n))
        elif k=='geometric_nth':expected=F(str(t.a1))*F(str(t.r))**(t.n-1)
        elif k=='geometric_sum':expected=sum(F(str(t.a1))*F(str(t.r))**i for i in range(t.n))
        elif k=='fibonacci_nth':
            a,b=0,1
            for _ in range(t.n):a,b=b,a+b
            expected=a
        elif k=='series_sum':expected=sum(i*i if t.series_type=='squares' else i for i in range(1,t.n+1))
        elif k=='pattern':
            assert 'pattern_name' not in t.computation_inputs
            assert t.sequence==[t._get_primes(7)[i-1] if t.pattern_name=='primes' else next(f for name,f,desc in t.PATTERNS if name==t.pattern_name)(i) for i in range(1,7)]
            expected=t.next_term
        else:
            sequence=[t.a1]
            for i in range(1,t.target):sequence.append(2*sequence[-1] if t.recurrence_formula=='2*a_{n-1}' else sequence[-1]+i if t.recurrence_formula=='a_{n-1} + n' else (sequence[-1]+sequence[-2] if i>1 else sequence[-1]) if t.recurrence_formula=='a_{n-1} + a_{n-2}' else 3*sequence[-1]-2)
            expected=sequence[-1]
        close(float(t.final_answer),float(expected),tol=.001)
    elif name=='series':
        if k=='geometric_sum' and abs(t.ratio)<1:close(v['sum_value']*(1-t.ratio),t.first_term)
        elif k=='partial_sum':close(v['partial_sum'],sum(t.first_term*t.ratio**i for i in range(t.n_terms)),tol=1e-6)
        elif k=='convergence_test':assert v['converges']==(t.p>1 if t.series_type=='p_series' else abs(t.ratio)<1 if t.series_type=='geometric' else False)
        elif k=='telescoping':assert '1' in t.final_answer
    elif name=='set_logic':
        if k in ('union','intersection','difference','symmetric_difference','complement'):
            a=set(t.set_a);b=set(getattr(t,'set_b',[]));universal=set(getattr(t,'universal',[]))
            expected={'union':a|b,'intersection':a&b,'difference':a-b,'symmetric_difference':a^b,'complement':universal-a}[k]
            assert set(map(int,re.findall(r'-?[0-9]+',t.final_answer)))==expected
        elif k=='cardinality':assert int(t.final_answer)==t.card_a+t.card_b-t.card_intersection
        elif k=='power_set':assert int(t.final_answer)==len(list(itertools.product((0,1),repeat=t.n)))
        elif k=='cartesian_product':assert int(t.final_answer.split('=')[-1])==len(list(itertools.product(t.set_a,t.set_b)))
        elif k=='venn_problem':assert t.neither+t.only_a+t.only_b+t.both==t.total
        elif k=='boolean_simplify':
            def boolean(text,assignment):
                python=text.replace('∧',' and ').replace('∨',' or ').replace('¬',' not ').replace('⊤','True').replace('⊥','False').strip()
                return bool(eval(python, {'__builtins__':{}}, assignment))
            for a,b in itertools.product((False,True),repeat=2):
                assert boolean(t.expression,dict(A=a,B=b))==boolean(t.simplified,dict(A=a,B=b))
        else:
            functions={'A ∧ B':lambda a,b:a and b,'A ∨ B':lambda a,b:a or b,
                       'A → B':lambda a,b:not a or b,'A ↔ B':lambda a,b:a==b}
            assert t.truth_table==[(list(pair),bool(functions[t.expression](*pair))) for pair in itertools.product((False,True),repeat=2)]
            assert t.final_answer.startswith('A | B | F')
    elif name=='sprague_grundy':
        @lru_cache(None)
        def subtraction(n):
            reachable={subtraction(n-m) for m in t.moves if m<=n}
            return next(value for value in itertools.count() if value not in reachable)
        if t.subtype=='winner_sum':
            expected=0
            for heap in t.heaps:expected^=subtraction(heap)
            assert t.xor==expected and t.first_wins==(expected!=0)
        elif t.subtype=='kayles':
            assert t.grundy==kayles_game((t.n,))
            assert t.first_wins==(t.grundy!=0)
        else:assert t.grundy==subtraction(t.n)
    elif name=='statistics':
        if k=='mean':expected=np.mean(t.data)
        elif k=='median':expected=np.median(t.data)
        elif k=='variance':expected=np.var(t.data)
        elif k=='std_deviation':expected=np.std(t.data)
        elif k=='percentile':expected=np.percentile(t.data,t.percentile)
        elif k=='z_score':expected=(t.x_value-t.mean_given)/t.std_given
        elif k=='correlation':expected=np.corrcoef(t.x_data,t.y_data)[0,1]
        elif k=='quartiles':assert [v['q1'],v['q2'],v['q3']]==pytest.approx(np.percentile(t.data,[25,50,75]));return
        elif k=='mode':
            counter=Counter(t.data);assert set(map(float,t.final_answer.split(',')))=={v for v,c in counter.items() if c==max(counter.values())};return
        else:
            reference=linregress(t.x_data,t.y_data);close(v['b'],reference.slope);close(v['a'],reference.intercept);return
        close(float(t.final_answer.split('=')[-1]),expected,tol=.0001)
    elif name=='text_stats':
        starts=[i for i in range(len(t.text)) if t.text.startswith(t.substring,i)]
        if t.allow_overlapping:expected=len(starts)
        else:
            expected=0;end=0
            for start in starts:
                if start>=end:expected+=1;end=start+len(t.substring)
        assert v['count_val']==expected
    elif name=='trigonometry':
        if k=='triangle_solve':close(t.c,np.linalg.norm([t.a-t.b*math.cos(math.radians(t.angle_C)),t.b*math.sin(math.radians(t.angle_C))]))
        elif k=='equation':
            # Every displayed root satisfies the given equation and the interval.
            roots=[sp.sympify(part.replace('π','pi')) for part in t.final_answer.split('=')[-1].split(',')]
            equation=t.equation.replace('2sin','2*sin').replace('2cos','2*cos').replace('2x','2*x').replace('√2','sqrt(2)').replace('√3','sqrt(3)')
            x=sp.Symbol('x');left,right=equation.split('=');difference=sp.sympify(left)-sp.sympify(right)
            assert roots
            for root in roots:assert 0<=root<=2*sp.pi and sp.simplify(difference.subs(x,root))==0
        elif k=='identity':
            x=sp.Symbol('x');given=t.expression.replace('sin²(x)','sin(x)**2').replace('cos²(x)','cos(x)**2').replace('2x','2*x').replace('×','*')
            result=t.simplified.replace('sin²(x)','sin(x)**2').replace('cos²(x)','cos(x)**2').replace('²','**2').replace('^','**')
            assert sp.trigsimp(sp.sympify(given)-sp.sympify(result))==0
        elif k=='inverse':
            answer=sp.sympify(t.final_answer.replace('π','pi'));function={'arcsin':sp.sin,'arccos':sp.cos,'arctan':sp.tan}[t.func];close(function(answer),t.value)
        else:
            answer=t.final_answer
            if 'undefined' not in answer.lower():close(sp.sympify(answer.replace('√2','sqrt(2)').replace('√3','sqrt(3)')),getattr(sp,t.func)(sp.pi*t.angle_deg/180))
    elif name=='vector_3d':
        a=np.array(t.vector_a);b=np.array(t.vector_b);c=np.array(t.vector_c)
        if k=='cross_product':assert v['result']==pytest.approx(np.cross(a,b))
        elif k in ('triple_scalar','parallelpiped_volume'):close(v['result'] if k=='triple_scalar' else v['volume'],np.linalg.det(np.stack([a,b,c]))*(1 if k=='triple_scalar' else np.sign(np.linalg.det(np.stack([a,b,c])))))
        elif k=='projection':
            if np.dot(b,b):assert v['proj']==pytest.approx(a.dot(b)/b.dot(b)*b)
        elif k=='angle_vectors':close(math.cos(math.radians(v['angle_deg'])),np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)))
        elif k=='plane_equation':
            normal=np.array(v['normal']);assert np.linalg.norm(normal)>0
            assert all(np.dot(normal,p)+v['d']==pytest.approx(0) for p in (a,b,c))
        else:
            normal=np.array(t.plane_coeffs[:3]);expected=abs(np.dot(normal,t.point)+t.plane_coeffs[3])/np.linalg.norm(normal);close(v['distance'],expected)
    else:raise AssertionError('missing_extended_model_oracle:'+name)


@pytest.mark.parametrize('name',NAMES)
@pytest.mark.parametrize('level',[1,5,10])
@pytest.mark.parametrize('seed',[0,17,31])
def test_extended_models(name,level,seed):
    cls=registry[name];parameters=inspect.signature(cls).parameters
    for kind in getattr(cls,'TASK_TYPES',[None]):
        random.seed(seed);kwargs=dict(language='en',difficulty=level,augment=False)
        if kind is not None:kwargs['subtype' if 'subtype' in parameters else 'task_type']=kind
        if not any(p.kind==inspect.Parameter.VAR_KEYWORD for p in parameters.values()):kwargs={k:v for k,v in kwargs.items() if k in parameters}
        task=cls(**kwargs);task.solve();check(name,task)


@pytest.mark.parametrize('degree',range(2,8))
def test_symmetric_group_modes_and_serialized_permutations(degree):
    from re_rl.tasks.solver_execution import replay_solver
    import json
    for kind in registry['group_theory'].TASK_TYPES:
        for property_type in ('is_abelian','order'):
            task=registry['group_theory'](task_type=kind,group_type='symmetric',degree=degree,property_type=property_type,language='en')
            task.solve();check('group_theory',task)
            result=replay_solver('group_theory',json.loads(json.dumps(task.computation_inputs)),language='en')
            assert result['algorithm_trace']==task.algorithm_trace
            assert result['final_answer']==task.final_answer
