"""Antiderivatives, critical points, orientation tests and finite group calculations."""
import calendar
import re
from datetime import timedelta
from fractions import Fraction as F
from math import factorial,gcd,lcm
from types import SimpleNamespace
import sympy as sp
from . import texts


def integrals(t):
    x=sp.Symbol('x');kind=t.task_type;steps=[]
    if kind in ('indefinite_polynomial','definite_polynomial','area'):
        polynomial=sp.Poly.from_list([sp.Rational(str(v)) for v in t.coefficients],x);primitive=polynomial.integrate().as_expr()
        for term in sp.Add.make_args(polynomial.as_expr()):steps.append(f'∫({term})dx={sp.integrate(term,x)}')
        steps.append(f'F(x)={primitive}')
        if kind=='definite_polynomial':
            a,b=t.lower_bound,t.upper_bound;fa,fb=primitive.subs(x,a),primitive.subs(x,b);steps.extend([f'F({a})={fa}; F({b})={fb}',f'∫[{a},{b}] f(x)dx=F({b})−F({a})={fb}−({fa})={sp.simplify(fb-fa)}'])
        elif kind=='area':
            steps.append(texts.t('area_zeros',t.language));steps.extend(t.solution_steps)
        else:steps.append(f'∫f(x)dx={primitive}+C')
        return steps
    function=t.trig_coef*(sp.sin(x) if t.trig_type=='sin' else sp.cos(x));primitive=sp.integrate(function,x);steps=[f'∫({function})dx={primitive}+C']
    if kind=='definite_trig':a,b=primitive.subs(x,0),primitive.subs(x,sp.pi);steps.extend([f'F(0)={a}; F(π)={b}',f'∫[0,π] f(x)dx={b}−({a})={b-a}'])
    return steps


def optimize(t):
    x=sp.Symbol('x');steps=[]
    if t.task_type=='linear_programming':
        steps=[texts.t('lp',t.language)]
        # The solver has already enumerated feasible vertices exactly.
        from re_rl.tasks.math.analysis.optimization.algorithms import linear_vertices
        status,vertices=linear_vertices(t.lp_objective,t.lp_constraints)
        if status!='optimal':return steps+[t.final_answer]
        for point,value in vertices:
            steps.append(f'x={tuple(map(str,point))}')
            for coefficients,rhs in t.lp_constraints:
                lhs=sum(F(str(c))*v for c,v in zip(coefficients,point));steps.append(' + '.join(f'({c})×({v})' for c,v in zip(coefficients,point))+f'={lhs}≤{rhs}')
            steps.append('f(x)='+' + '.join(f'({c})×({v})' for c,v in zip(t.lp_objective,point))+f'={value}')
        steps.append(t.final_answer);return steps
    polynomial=sp.Poly.from_list([sp.Rational(str(v)) for v in t.coefficients],x);derivative=polynomial.diff();steps=[f'f(x)={polynomial.as_expr()}',f'f′(x)={derivative.as_expr()}',texts.t('critical',t.language)]
    intervals=derivative.intervals(eps=sp.Rational(1,10**12)) if not derivative.is_zero else []
    steps.append(f'f′(x)=0: {[(str(a),str(b),m) for (a,b),m in intervals]}')
    for i,((lo,hi),multiplicity) in enumerate(intervals):
        left=lo-1 if i==0 else (intervals[i-1][0][1]+lo)/2;right=hi+1 if i+1==len(intervals) else (hi+intervals[i+1][0][0])/2
        before,after=sp.sign(derivative.eval(left)),sp.sign(derivative.eval(right));point=(lo+hi)/2
        steps.append(f'x*≈{float(point):.10g}; f′({float(left):.10g})={float(derivative.eval(left)):.10g} ({before}); f′({float(right):.10g})={float(derivative.eval(right)):.10g} ({after})')
        steps.append(texts.t('critical_change' if before!=after else 'critical_stationary',t.language,point=f'{float(point):.10g}',value=f'{float(polynomial.eval(point)):.10g}'))
    if not intervals:
        if derivative.is_zero:steps.append(texts.t('constant_function',t.language))
        else:steps.append(f'f′(0)={derivative.eval(0)}; '+texts.t('no_critical_roots',t.language))
    if t.task_type=='max_min_interval':
        left,right=t.interval;steps.append(texts.t('closed_interval',t.language))
        for point in [left,right]+[p['x'] for p in t.critical_points if left<p['x']<right]:steps.append(f'f({point})={float(polynomial.eval(point)):.12g}')
    steps.append(t.final_answer);return steps


def conic(t):
    x,y=sp.symbols('x y');expression=sp.sympify(re.sub(r'([0-9])([xy])',r'\1*\2',t._equation.split('=')[0].replace('^','**')));a,c=expression.coeff(x,2),expression.coeff(y,2);steps=[f'{expression}=0',f'A={a}, B=0, C={c}; B²−4AC={-4*a*c}']
    if a==0 or c==0:steps.append(texts.t('conic_parabola',t.language))
    elif a*c<0:steps.append(texts.t('conic_hyperbola',t.language))
    elif a==c:steps.append(texts.t('conic_circle',t.language))
    else:steps.append(texts.t('conic_ellipse',t.language))
    return steps


def spatial(t):
    from .visual import hull
    kind=t.task_type;steps=[]
    def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    if kind=='convex_hull':return hull(t)
    if kind=='closest_pair':
        best=None
        for i,a in enumerate(t.points):
            for j in range(i+1,len(t.points)):
                b=t.points[j];d2=(a[0]-b[0])**2+(a[1]-b[1])**2;best=d2 if best is None else min(best,d2);steps.append(f'{a},{b}: d²=({a[0]}−({b[0]}))²+({a[1]}−({b[1]}))²={d2}; min d²={best}')
        steps.append(f'd=√({best})≈{float(sp.sqrt(best)):.10g}');return steps
    if kind=='segment_intersection':
        a,b,c,d=t.seg;values=[orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)]
        for triple,value in zip(((a,b,c),(a,b,d),(c,d,a),(c,d,b)),values):steps.append(f'orient{triple}={value}')
        steps.append(texts.t('segment_test',t.language))
        for value,(p,q,r) in zip(values,((a,b,c),(a,b,d),(c,d,a),(c,d,b))):
            if value==0:steps.append(f'{r}: {min(p[0],q[0])}≤{r[0]}≤{max(p[0],q[0])}; {min(p[1],q[1])}≤{r[1]}≤{max(p[1],q[1])}')
        return steps
    point=t.query;count=0;steps=[texts.t('ray_cast',t.language)]
    for a,b in zip(t.poly,t.poly[1:]+t.poly[:1]):
        cross=orient(a,b,point)
        if cross==0 and min(a[0],b[0])<=point[0]<=max(a[0],b[0]) and min(a[1],b[1])<=point[1]<=max(a[1],b[1]):steps.append(texts.t('on_edge',t.language,point=point,a=a,b=b));return steps
        crosses=(a[1]>point[1])!=(b[1]>point[1])
        if crosses:
            cut=F((b[0]-a[0])*(point[1]-a[1]),b[1]-a[1])+a[0];hit=cut>point[0];count+=hit;steps.append(f'{a}→{b}: x_cross={cut}; x_cross>{point[0]}: {int(hit)}; N={count}')
        else:steps.append(f'{a}→{b}: y={point[1]} '+texts.t('outside_edge_span',t.language))
    steps.append(f'N mod 2={count%2}');return steps


def group(t):
    steps=[]
    if t.task_type=='group_properties':
        if t.property_type=='order':
            if t.group_type=='cyclic':return [f'ℤ/{t.modulus}ℤ={{0,…,{t.modulus-1}}}; |G|={t.modulus}']
            value=1
            for i in range(1,t.degree+1):value*=i;steps.append(f'|S{i}|={i}!={value}')
            return steps
        if t.group_type=='cyclic':return ['(a+b) mod n=(b+a) mod n',texts.t('abelian_addition',t.language)]
        if t.degree<=2:return [f'|S{t.degree}|={factorial(t.degree)}',texts.t('small_symmetric',t.language)]
        return ['p=(0 1), q=(1 2)', '(p∘q)(0)=p(0)=1; (q∘p)(0)=q(1)=2', 'p∘q≠q∘p']
    if t.group_type=='cyclic':
        if t.task_type=='inverse_element':
            from .symbolic import euclid
            return euclid(SimpleNamespace(TASK_TYPE='modular_inverse',a=t.element,m=t.modulus,language=t.language))
        value=0
        for k in range(1,t.modulus+1):value=(value+t.element)%t.modulus;steps.append(f'{k}·{t.element} mod {t.modulus}={value}')
        # State all multiples up to the first return, not beyond the order.
        stop=next(i+1 for i in range(t.modulus) if (i+1)*t.element%t.modulus==0);return steps[:stop]+[f'ord({t.element})={stop}={t.modulus}/gcd({t.element},{t.modulus})']
    images=list(t.element.array_form)
    if t.task_type=='inverse_element':return [f'σ({i})={image} ⇒ σ⁻¹({image})={i}' for i,image in enumerate(images)]
    visited=set();lengths=[]
    for start in range(len(images)):
        if start in visited:continue
        cycle=[];value=start
        while value not in visited:visited.add(value);cycle.append(value);value=images[value]
        lengths.append(len(cycle));steps.append('→'.join(map(str,cycle+[start]))+f'; ℓ={len(cycle)}')
    steps.append(f'ord(σ)=lcm{tuple(lengths)}={lcm(*lengths)}');return steps


def calendar_steps(t):
    steps=[texts.t('calendar',t.language)]
    def ordinal(date):
        year=date.year-1;leap=date.year%4==0 and (date.year%100!=0 or date.year%400==0);months=[31,29 if leap else 28,31,30,31,30,31,31,30,31,30,31];result=365*year+year//4-year//100+year//400+sum(months[:date.month-1])+date.day
        steps.append(f'{date}: 365×{year}+⌊{year}/4⌋−⌊{year}/100⌋+⌊{year}/400⌋+{sum(months[:date.month-1])}+{date.day}={result}');return result
    first=ordinal(t.d1)
    if t.subtype=='date_diff':second=ordinal(t.d2);steps.append(f'|{second}−{first}|={abs(second-first)}')
    else:
        target=t.d1+timedelta(days=t.delta) if t.subtype=='add_days' else t.d1
        if t.subtype=='add_days':steps.append(f'{t.d1}+{t.delta}={target}');first=ordinal(target)
        steps.append(f'weekday=({first}−1) mod 7={(first-1)%7}')
    return steps


SOLVERS={'integral':integrals,'optimization':optimize,'conic_sections':conic,
 'computational_geometry':spatial,'group_theory':group,'calendar_reasoning':calendar_steps}
