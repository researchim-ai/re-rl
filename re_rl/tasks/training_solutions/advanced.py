"""Analytic derivations, sequence rules and finite constraint reductions."""
from collections import Counter
from datetime import timedelta
from fractions import Fraction as F
from itertools import permutations
from math import factorial,pi,sqrt
import sympy as sp
from . import texts


def probability(t):
    if t.TASK_TYPE=='conditional_probability':
        prior=t.p_a;yes=t.p_b_a*prior;no=t.p_b_na*(1-prior);total=yes+no
        return [f'P(¬A)=1−({prior})={1-prior}',f'P(A∩B)=({prior})×({t.p_b_a})={yes}',f'P(¬A∩B)=({1-prior})×({t.p_b_na})={no}',f'P(B)={yes}+{no}={total}',f'P(A|B)={yes}/({total})={yes/total}']
    return [texts.t('monty',t.language,n=t.n),f'P(∅)={t.n-1}/{t.n}={F(t.n-1,t.n)}',f'P(switch)=P(∅)×1={F(t.n-1,t.n)}']


def cubic(t):
    x=sp.Symbol('x');a,b,c,d=map(sp.Rational,(t.a,t.b,t.c,t.d));polynomial=a*x**3+b*x**2+c*x+d;steps=[f'P(x)={polynomial}=0']
    if not a:return steps+[f'x={sp.solve(polynomial,x)}']
    p=c/a-b*b/(3*a*a);q=2*b**3/(27*a**3)-b*c/(3*a*a)+d/a;delta=q*q/4+p**3/27
    steps.extend([f'x=z−b/(3a)=z−({b/(3*a)})',f'z³+pz+q=0; p={p}; q={q}',f'Δ=(q/2)²+(p/3)³={delta}'])
    if p==q==0:steps.append(f'z³=0 ⇒ x={-b/(3*a)}');return steps
    cube=-q/2+sp.sqrt(delta)
    if cube==0:cube=-q/2-sp.sqrt(delta)
    u=cube**sp.Rational(1,3)
    v=-p/(3*u);omega=(-1+sp.sqrt(3)*sp.I)/2
    steps.extend([f'u³={cube}; uv=−p/3={-p/3}',f'u={u}; v=−p/(3u)={v}',f'ω={omega}; zₖ=ωᵏu+ω⁻ᵏv'])
    for k in range(3):root=omega**k*u+omega**(-k)*v-b/(3*a);steps.append(f'k={k}: xₖ=ω^{k}u+ω^{(-k)%3}v−({b/(3*a)})≈{sp.N(root,10)}')
    return steps


def differential(t):
    c=t.coefficients;kind=t.task_type;x=sp.Symbol('x');steps=[]
    if kind=='separable':
        a,b=c['a'],c['b'];return [f'y′=({a})x/(({b})y)',f'({b})y dy=({a})x dx',f'({b})y²/2=({a})x²/2+C',f'y²=({F(a,b)})x²+C']
    if kind=='linear_first_order':
        p,q=c['p'],c['q'];return [f'y′+({p})y={q}',f'μ(x)=exp(∫{p} dx)=exp(({p})x)',f'(exp(({p})x)y)′=({q})exp(({p})x)',f'exp(({p})x)y=({F(q,p)})exp(({p})x)+C',f'y={F(q,p)}+C exp(−({p})x)']
    if kind=='homogeneous_second_order':
        a,b=c['a'],c['b'];r=sp.Symbol('r');polynomial=r*r+a*r+b;roots=sp.roots(polynomial,r)
        return [f'y″+({a})y′+({b})y=0',f'r²+({a})r+({b})={polynomial}=0',f'D={a}²−4×({b})={a*a-4*b}',f'r={roots}',str(t.final_answer)]
    if kind in ('exponential_growth','cauchy_problem'):
        k=c['k'] if kind=='exponential_growth' else c['a'];steps=[f'y′=({k})y',f'dy/y=({k})dx',f'ln|y|=({k})x+C',f'y=C exp(({k})x)']
        if kind=='cauchy_problem':
            y0,x0=t.initial_conditions['y0'],t.initial_conditions['x0'];steps.extend([f'y({x0})={y0}=C exp(({k})×({x0}))',f'C=({y0})exp(−({k})×({x0}))',f'y=({y0})exp(({k})(x−({x0})))'])
        return steps
    raise ValueError(kind)


def logic_grid(t):
    drinks=list(permutations(t.drinks));sports=list(permutations(t.sports));steps=[texts.t('logic_grid',t.language)]
    for clue in t.clues:
        if clue[0] in ('d+','d-'):
            before=len(drinks);drinks=[p for p in drinks if t._clue_holds(clue,dict(zip(t.people,p)),None)];steps.append(texts.t('constraint_filter',t.language,clue=t._clue_text(clue),before=before,after=len(drinks)))
        elif clue[0]=='s+':
            before=len(sports);sports=[p for p in sports if dict(zip(t.people,p))[clue[1]]==clue[2]];steps.append(texts.t('constraint_filter',t.language,clue=t._clue_text(clue),before=before,after=len(sports)))
    candidates=[(dict(zip(t.people,d)),dict(zip(t.people,s))) for d in drinks for s in sports]
    for clue in t.clues:
        if clue[0] in ('d+','d-','s+'):continue
        before=len(candidates);candidates=[(d,s) for d,s in candidates if t._clue_holds(clue,d,s)];steps.append(texts.t('constraint_filter',t.language,clue=t._clue_text(clue),before=before,after=len(candidates)))
    for d,s in candidates:
        for person in t.people:steps.append(f'{person} → {d[person]}, {s[person]}')
    return steps


def sequence(t):
    kind=t.task_type;steps=[]
    if kind=='pattern':
        given=t.sequence;steps=[texts.t('pattern_catalogue',t.language)]
        for name,function,description in t.PATTERNS:
            values=t._get_primes(len(given)+1) if name=='primes' else [function(i) for i in range(1,len(given)+2)];matches=values[:-1]==given;rule=texts.t('prime_sequence',t.language) if name=='primes' else description
            steps.append(f'aₙ={rule}: {values[:-1]} '+('=' if matches else '≠')+f' {given}')
            if matches and name=='primes':
                from math import isqrt
                for candidate in range(2,values[-1]+1):
                    divisors=list(range(2,isqrt(candidate)+1));factor=next((d for d in divisors if candidate%d==0),None)
                    if factor:steps.append(f'{candidate}={factor}×{candidate//factor}')
                    else:steps.append(texts.t('prime_trial',t.language,value=candidate,divisors=divisors))
            if matches:steps.append(f'a{len(given)+1}={values[-1]}')
        return steps
    if kind in ('arithmetic_nth','arithmetic_sum','geometric_nth','geometric_sum'):
        value=t.a1;total=value;steps=[f'a₁={value}; S₁={total}']
        for i in range(2,t.n+1):
            old=value;value=value+t.d if kind.startswith('arithmetic') else value*t.r;total+=value;steps.append(f'a{i}=({old})'+('+' if kind.startswith('arithmetic') else '×')+f'({t.d if kind.startswith("arithmetic") else t.r})={value}; S{i}={total}')
        return steps
    if kind=='recurrence':
        values=[t.a1];steps=[f'a₁={t.a1}; {t.recurrence_formula}']
        for i in range(1,t.target):new=t.recurrence_func(values,i);steps.append(f'i={i+1}: '+str(values[-2:])+f' → {new}');values.append(new)
        return steps
    if kind=='fibonacci_nth':
        a,b=0,1;steps=['F₀=0; F₁=1']
        for i in range(2,t.n+1):a,b=b,a+b;steps.append(f'F{i}=F{i-1}+F{i-2}={a}+{b-a}={b}')
        return steps
    if kind=='series_sum':
        total=0
        for i in range(1,t.n+1):value=i if t.series_type=='arithmetic' else i*i;total+=value;steps.append(f'i={i}: +{value}; S{i}={total}')
        return steps
    raise ValueError(kind)


def patterns(t):
    given=t.given;kind=t.subtype;steps=[f'a={given}']
    if kind in ('arithmetic','quadratic','alternating'):
        values=[v*((-1)**i) for i,v in enumerate(given)] if kind=='alternating' else given;differences=[b-a for a,b in zip(values,values[1:])]
        if kind=='alternating':steps.append(f'((-1)ⁱaᵢ)={values}')
        steps.append(f'Δa={differences}')
        if kind=='quadratic':second=[b-a for a,b in zip(differences,differences[1:])];steps.extend([f'Δ²a={second}',f'Δa_next={differences[-1]}+{second[-1]}={differences[-1]+second[-1]}',f'a_next={given[-1]}+{differences[-1]+second[-1]}={given[-1]+differences[-1]+second[-1]}'])
        else:
            result=values[-1]+differences[-1]
            if kind=='alternating':result*=(-1)**len(given)
            steps.append(f'a_next={result}')
    elif kind=='geometric':
        ratios=[F(b,a) for a,b in zip(given,given[1:])];steps.extend([f'aᵢ₊₁/aᵢ={ratios}',f'a_next={given[-1]}×({ratios[-1]})={given[-1]*ratios[-1]}'])
    else:
        for i in range(2,len(given)):steps.append(f'{given[i-2]}+{given[i-1]}={given[i]}')
        steps.append(f'a_next={given[-2]}+{given[-1]}={given[-2]+given[-1]}')
    return steps


def series(t):
    steps=[]
    if t.task_type=='convergence_test':
        if t.series_type in ('p_series','harmonic'):
            p=t.p if t.series_type=='p_series' else 1
            steps.append(f'aₙ=1/n^{p}; p={p}')
            steps.append('∫₁ᴺ dx/x=ln N → ∞' if p==1 else f'∫₁ᴺ x^(−{p}) dx=(N^({1-p})−1)/({1-p})')
            steps.append(texts.t('p_series',t.language,p=p,comparison='>' if p>1 else '≤'))
        elif t.series_type=='geometric':steps.extend([f'aₙ₊₁/aₙ={t.ratio}; |q|={abs(t.ratio)}',texts.t('geometric_convergence',t.language)])
        else:steps.extend([f'aₙ=n!/({t.base})ⁿ',f'aₙ₊₁/aₙ=(n+1)/{t.base} → ∞',texts.t('ratio_diverges',t.language)])
        return steps
    if t.task_type=='telescoping':
        return ['1/(k(k+1))=1/k−1/(k+1)', 'Sₙ=(1−1/2)+(1/2−1/3)+⋯+(1/n−1/(n+1))=1−1/(n+1)', 'limₙ→∞ Sₙ=1−0=1']
    if t.task_type=='partial_sum':
        total=0
        for i in range(t.n_terms):term=t.first_term*t.ratio**i;total+=term;steps.append(f'a{i+1}={t.first_term}×({t.ratio})^{i}={term:.12g}; S{i+1}={total:.12g}')
        return steps
    return [f'q={t.ratio}; |q|={abs(t.ratio)}<1',f'Sₙ=a(1−qⁿ)/(1−q)={t.first_term}(1−({t.ratio})ⁿ)/(1−({t.ratio}))','qⁿ→0',f'S=a/(1−q)={t.first_term}/(1−({t.ratio}))={t.first_term/(1-t.ratio):.12g}']


def tournaments(t):
    if t.subtype=='knockout':return [f'{i+1}: {a} vs {b} → {winner}' for i,round_ in enumerate(t.rounds) for a,b,winner in round_]
    points={team:0 for team in t.teams};steps=[texts.t('tournament',t.language)]
    for a,b,outcome in t.results:
        pa,pb=(3,0) if outcome=='A' else (0,3) if outcome=='B' else (1,1);points[a]+=pa;points[b]+=pb;steps.append(f'{a}–{b}: +{pa},+{pb}; '+str(points))
    return steps


def twos(t):
    n=t.bits;steps=[]
    if t.task_type=='overflow':
        total=t.a+t.b;lo=-(1<<(n-1));hi=(1<<(n-1))-1;return [f'{t.a}+({t.b})={total}',f'I=[−2^{n-1},2^{n-1}−1]=[{lo},{hi}]',f'{total} '+('∈' if lo<=total<=hi else '∉')+f' [{lo},{hi}]']
    if t.task_type=='encode':
        unsigned=t.value if t.value>=0 else (1<<n)+t.value;steps.append(f'u={t.value}' if t.value>=0 else f'u=2^{n}+({t.value})={unsigned}');bits=f'{unsigned:0{n}b}';steps.append(f'u={unsigned}=({bits})₂');return steps
    unsigned=0
    for i,bit in enumerate(t.bits_str):value=int(bit)*2**(n-i-1);unsigned+=value;steps.append(f'{bit}×2^{n-i-1}={value}; u={unsigned}')
    steps.append(f'value={unsigned}−{1<<n}={unsigned-(1<<n)}' if t.bits_str[0]=='1' else f'value=u={unsigned}');return steps


SOLVERS={'conditional_probability':probability,'monty_hall':probability,'cubic':cubic,
 'differential_equation':differential,'logic_grid':logic_grid,'sequence':sequence,
 'pattern_induction':patterns,'series':series,'tournament':tournaments,'twos_complement':twos}
