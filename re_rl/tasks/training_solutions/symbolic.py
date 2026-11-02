"""Algebraic transformations and coefficients rather than announced symbolic answers."""
from fractions import Fraction as F
from math import factorial,sqrt
import sympy as sp
from . import texts
from .linear import row_reduce


def euclid(t):
    inverse=t.TASK_TYPE=='modular_inverse';a,b=(t.a,t.m) if inverse else (t.a,t.b);r0,r1=a,b;s0,s1=1,0;u0,u1=0,1;steps=[texts.t('bezout',t.language)]
    while r1:
        q,r=divmod(r0,r1);steps.append(f'{r0}={q}×{r1}+{r}; {r}=({s0-q*s1})×{a}+({u0-q*u1})×{b}')
        r0,r1=r1,r;s0,s1=s1,s0-q*s1;u0,u1=u1,u0-q*u1
    steps.append(f'gcd({a},{b})={r0}=({s0})×{a}+({u0})×{b}')
    if inverse:steps.append(f'{a}×({s0})≡1 (mod {b}); {s0} mod {b}={s0%b}')
    else:
        scale=F(t.c,r0);steps.extend([f'({a})x+({b})y={t.c}; k={t.c}/{r0}={scale}',f'x={s0}×{scale}={s0*scale}; y={u0}×{scale}={u0*scale}'])
    return steps


def continued(t):
    p,q=t.p,t.q;steps=[texts.t('continued',t.language)];out=[]
    while q:
        quotient,remainder=divmod(p,q);out.append(quotient);steps.append(f'{p}={quotient}×{q}+{remainder}; a{len(out)-1}={quotient}');p,q=q,remainder
    steps.append(f'a={out}');return steps


def expectation(t):
    total=sum(t.weights);value=F(0);steps=[f'W='+'+'.join(map(str,t.weights))+f'={total}']
    for i,(x,w) in enumerate(zip(t.values,t.weights),1):
        probability=F(w,total);term=x*probability;value+=term;steps.append(f'i={i}: p={w}/{total}={probability}; x·p=({x})×({probability})={term}; E={value}')
    return steps


def calculus(t):
    name=t.TASK_TYPE;steps=[]
    if name=='calculus':
        x=next(iter(t.function.free_symbols),sp.Symbol('x'));expression=t.function;integrate=t.task_type=='integration';result=0;steps.append(texts.t('integrate_terms' if integrate else 'differentiate_terms',t.language))
        for term in sp.Add.make_args(sp.expand(expression)):
            part=sp.integrate(term,x) if integrate else sp.diff(term,x);result+=part;steps.append(('∫ '+str(term)+' dx' if integrate else f'd/d{x}({term})')+f' = {part}')
        steps.append(f'{"∫f(x)dx" if integrate else "f′(x)"} = {sp.expand(result)}'+(' + C' if integrate else ''));return steps
    if name=='partial_derivatives':
        variable=sp.Symbol(t.var);steps.append(texts.t('partial',t.language,variable=t.var))
        for term in sp.Add.make_args(sp.expand(t._func)):steps.append(f'∂/∂{variable}({term})={sp.diff(term,variable)}')
        steps.append(f'∂f/∂{variable}={sp.diff(t._func,variable)}');return steps
    if name=='taylor_series':
        x=t.x;derivative=t._func;polynomial=0;steps=[f'f(x)={t._func}; aₖ=f⁽ᵏ⁾(0)/k!']
        for k in range(t.order+1):
            value=derivative.subs(x,0);coefficient=value/sp.factorial(k);polynomial+=coefficient*x**k
            steps.append(f'k={k}: f⁽{k}⁾(x)={derivative}; f⁽{k}⁾(0)={value}; a{k}={value}/{factorial(k)}={coefficient}')
            derivative=sp.diff(derivative,x)
        steps.append(f'T{t.order}(x)={sp.expand(polynomial)}');return steps
    if name=='lhopital':
        numerator,denominator=sp.fraction(t._expr);x=t.x;point=t._point;steps=[f'f(x)={numerator}; g(x)={denominator}; x→{point}']
        for i in range(12):
            a,b=sp.limit(numerator,x,point),sp.limit(denominator,x,point);steps.append(f'lim f={a}; lim g={b}')
            if not ((a==0 and b==0) or (a in (sp.oo,-sp.oo) and b in (sp.oo,-sp.oo))):break
            numerator,denominator=sp.diff(numerator,x),sp.diff(denominator,x);steps.append(texts.t('lhopital',t.language,numerator=str(numerator),denominator=str(denominator)))
        steps.append(f'lim f/g={sp.limit(t._expr,x,point)}');return steps
    raise ValueError(name)


def interpolation(t):
    x=t.x;points=t._points;steps=[texts.t('lagrange',t.language)];result=0
    for i,(xi,yi) in enumerate(points):
        factors=[(x-xj)/(xi-xj) for j,(xj,yj) in enumerate(points) if j!=i];basis=sp.prod(factors);term=sp.expand(yi*basis);result+=term
        steps.append(f'L{i}(x)='+' × '.join(f'({x}−({xj}))/({xi}−({xj}))' for j,(xj,yj) in enumerate(points) if j!=i)+f'={sp.factor(basis)}')
        steps.append(f'({yi})L{i}(x)={term}')
    result=sp.expand(result);steps.append(f'P(x)={result}')
    for xi,yi in points:steps.append(f'P({xi})={result.subs(x,xi)}={yi}')
    return steps


def factors(t):
    x=t.x;name=t.TASK_TYPE;steps=[]
    if name=='polynomial_factorization':
        remaining=sp.Poly(t._expanded,x);factorization=sp.factor_list(remaining.as_expr());steps.append(f'P(x)={remaining.as_expr()}')
        for factor,power in factorization[1]:
            for _ in range(power):
                quotient,remainder=sp.div(remaining,sp.Poly(factor,x));steps.append(f'({remaining.as_expr()})=({factor})×({quotient.as_expr()})+({remainder.as_expr()})');remaining=quotient
        steps.append(f'P(x)={sp.factor(t._expanded)}');return steps
    expression=t._orig;numerator,denominator=sp.fraction(expression);apart=sp.apart(expression,x);steps=[f'P={numerator}; Q={sp.factor(denominator)}',texts.t('partial_fractions',t.language)]
    for term in sp.Add.make_args(apart):
        a,b=sp.fraction(term);roots=sp.solve(b,x)
        for root in roots:steps.append(f'x={root}: residue=lim((x−({root}))P/Q)={sp.limit((x-root)*expression,x,root)}')
        steps.append(f'{a}/({b})')
    steps.append(f'Σ={apart}; Σ−P/Q={sp.cancel(apart-expression)}');return steps


def recurrence(t):
    r=sp.Symbol('r');polynomial=r*r-t.p*r-t.q;roots=sp.roots(polynomial,r);steps=[f'aₙ=({t.p})aₙ₋₁+({t.q})aₙ₋₂; r²−({t.p})r−({t.q})={polynomial}=0',f'{sp.factor(polynomial)}=0; r={roots}']
    a,b=sp.symbols('A B');n=t.n
    if len(roots)==2:
        r1,r2=roots;expression=a*r1**n+b*r2**n;eq1=a+b-t.a0;eq2=a*r1+b*r2-t.a1
    else:
        root=next(iter(roots));expression=(a+b*n)*root**n;eq1=a-t.a0;eq2=(a+b)*root-t.a1
    constants=sp.solve([eq1,eq2],(a,b));steps.extend([f'{eq1}=0; {eq2}=0',f'{constants}',f'aₙ={sp.simplify(expression.subs(constants))}']);return steps


def least_squares(t):
    n=len(t._points);sx=sy=sxx=sxy=0;steps=[texts.t('least_squares',t.language)]
    for i,(x,y) in enumerate(t._points,1):
        sx+=x;sy+=y;sxx+=x*x;sxy+=x*y;steps.append(f'i={i}: x²={x*x}, xy={x*y}; Σx={sx}, Σy={sy}, Σx²={sxx}, Σxy={sxy}')
    k=F(n*sxy-sx*sy,n*sxx-sx*sx);b=F(sy,n)-k*F(sx,n)
    steps.extend([f'k=({n}×{sxy}−({sx})×({sy}))/({n}×{sxx}−({sx})²)={k}',f'b={sy}/{n}−({k})×({sx}/{n})={b}']);return steps


def geometry(t):
    name=t.TASK_TYPE;steps=[]
    if name=='coordinate_geometry':
        dx,dy=t.x2-t.x1,t.y2-t.y1;steps.extend([f'Δx={t.x2}−({t.x1})={dx}',f'Δy={t.y2}−({t.y1})={dy}'])
        if t.subtype=='slope':steps.append(f'k=Δy/Δx={dy}/{dx}={F(dy,dx)}')
        elif t.subtype=='distance_sq':steps.append(f'd²=({dx})²+({dy})²={dx*dx}+{dy*dy}={dx*dx+dy*dy}')
        else:steps.append(f'M=(({t.x1}+({t.x2}))/2,({t.y1}+({t.y2}))/2)=({F(t.x1+t.x2,2)},{F(t.y1+t.y2,2)})')
        return steps
    if name=='triangle_solving':
        if t.subtype=='law_cosines':
            angle=sp.pi*t.theta/180;cosine=sp.cos(angle);steps.extend([f'cos({t.theta}°)={cosine}',f'c²=a²+b²−2ab cos(C)=({t.a})²+({t.b})²−2×{t.a}×{t.b}×({cosine})={sp.simplify(t.a**2+t.b**2-2*t.a*t.b*cosine)}'])
        elif t.subtype=='hypotenuse_sq':steps.extend([f'a²={t.a}²={t.a*t.a}; b²={t.b}²={t.b*t.b}',f'c²={t.a*t.a}+{t.b*t.b}={t.a*t.a+t.b*t.b}'])
        else:steps.append(f'S=ab/2={t.a}×{t.b}/2={F(t.a*t.b,2)}')
        return steps
    if name=='vieta':
        poly=sp.Poly(t._poly,t.x);coefficients=poly.all_coeffs();steps.append(f'P(x)={poly.as_expr()}; n={poly.degree()}, aₙ={coefficients[0]}, aₙ₋₁={coefficients[1]}, a₀={coefficients[-1]}')
        if t.subtype=='sum':steps.append(f'Σr=−aₙ₋₁/aₙ=−({coefficients[1]})/({coefficients[0]})={-coefficients[1]/coefficients[0]}')
        else:steps.append(f'∏r=(−1)ⁿa₀/aₙ=(−1)^{poly.degree()}×({coefficients[-1]})/({coefficients[0]})={(-1)**poly.degree()*coefficients[-1]/coefficients[0]}')
        return steps
    raise ValueError(name)


def hypothesis(t):
    from scipy.stats import norm
    error=t.sigma/sqrt(t.n);z=(t.mean-t.mu0)/error;critical=norm.ppf(1-t.alpha/2)
    return [texts.t('z_test',t.language),f'SE=σ/√n={t.sigma}/√{t.n}={error:.12g}',f'z=(x̄−μ₀)/SE=({t.mean}−({t.mu0}))/({error:.12g})={z:.12g}',f'α={t.alpha}; z(1−α/2)={critical:.12g}; |z|={abs(z):.12g} '+('>' if abs(z)>critical else '≤')+f' {critical:.12g}',str(t.final_answer)]


def generating(t):
    expression=t._gf;x=t.x;steps=[f'F(x)={expression}; n={t.n}']
    for k in range(t.n+1):
        derivative=sp.diff(expression,x,k);coefficient=sp.simplify(derivative.subs(x,0)/factorial(k));steps.append(f'a{k}=F⁽{k}⁾(0)/{k}!={derivative.subs(x,0)}/{factorial(k)}={coefficient}')
    return steps


SOLVERS={'modular_inverse':euclid,'diophantine':euclid,'continued_fraction':continued,
 'expected_value':expectation,'calculus':calculus,'partial_derivatives':calculus,
 'taylor_series':calculus,'lhopital':calculus,'symbolic_regression':interpolation,
 'partial_fractions':factors,'polynomial_factorization':factors,'recurrence':recurrence,
 'least_squares':least_squares,'coordinate_geometry':geometry,'triangle_solving':geometry,
 'vieta':geometry,'hypothesis_testing':hypothesis,'generating_function':generating}
