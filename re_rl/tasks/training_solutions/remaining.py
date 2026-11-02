"""Boundary signs, leading terms and visible observations for small families."""
from fractions import Fraction as F
import sympy as sp
from . import texts


def numerical(t):
    if t.task_type=='newton':
        a,b,c=t.newton_coeffs;x=F(t.x0);fx=a*x*x+b*x+c;dx=2*a*x+b
        return ['x₁=x₀−f(x₀)/f′(x₀)',f'f({x})=({a})×({x})²+({b})×({x})+({c})={fx}',f'f′({x})=2×({a})×({x})+({b})={dx}',f'x₁={x}−({fx})/({dx})={x-fx/dx}']
    if t.task_type=='trapezoid':
        steps=[];total=F(0)
        for i in range(t.panels+1):
            x=t.a0+i;y=x*x;weight=F(1,2) if i in (0,t.panels) else F(1);total+=weight*y
            steps.append(f'i={i}: xᵢ={x}; f(xᵢ)={x}²={y}; wᵢ={weight}; wᵢf(xᵢ)={weight*y}; Σ={total}')
        return steps+[f'h=1; I≈hΣwᵢf(xᵢ)={total}']
    lo,hi=0,t.span;steps=[f'f(x)=x−({t.root}); [L,R]=[{lo},{hi}]']
    for i in range(t.steps):
        mid=(lo+hi)//2;fl,fm=lo-t.root,mid-t.root;product=fl*fm
        steps.append(f'i={i+1}: m=⌊({lo}+{hi})/2⌋={mid}; f(L)={fl}; f(m)={fm}; f(L)f(m)={product}')
        if product<=0:hi=mid
        else:lo=mid
        steps.append(f'[L,R]=[{lo},{hi}]')
    return steps


def limits(t):
    x=t.n_symbol if t.task_type=='sequence' else t.x;expr=t.expression;steps=[]
    if t.task_type in ('infinity','sequence'):
        numerator,denominator=sp.fraction(sp.cancel(expr));pn,pd=sp.Poly(numerator,x),sp.Poly(denominator,x);degree=max(pn.degree(),pd.degree())
        steps=[f'P({x})={numerator}; Q({x})={denominator}',f'deg P={pn.degree()}; deg Q={pd.degree()}; a={pn.LC()}; b={pd.LC()}',f'P/{x}^{degree}={sp.expand(numerator/x**degree)}',f'Q/{x}^{degree}={sp.expand(denominator/x**degree)}',texts.t('negative_powers',t.language,variable=x)]
        if pn.degree()<pd.degree():steps.append(f'lim P/Q=0/({pd.LC()})=0')
        elif pn.degree()==pd.degree():steps.append(f'lim P/Q=({pn.LC()})/({pd.LC()})={pn.LC()/pd.LC()}')
        else:steps.append(f'P/Q∼({pn.LC()/pd.LC()}){x}^{pn.degree()-pd.degree()} → {sp.limit(expr,x,sp.oo)}')
        return steps
    if t.task_type=='special':
        leading=sp.series(expr,x,0,3);return [f'f(x)={expr}',f'f(x)={leading}',texts.t('vanishing_terms',t.language),f'lim f(x)={sp.limit(expr,x,t.point)}']
    if t.task_type=='indeterminate':
        steps=[f'P({t.point})={t.numerator.subs(x,t.point)}; Q({t.point})={t.denominator.subs(x,t.point)}',f'P(x)={sp.factor(t.numerator)}; Q(x)={sp.factor(t.denominator)}',f'P/Q={sp.cancel(expr)}; x≠{t.point}']
        expr=sp.cancel(expr)
    numerator,denominator=sp.fraction(expr);a=numerator.subs(x,t.point);b=denominator.subs(x,t.point)
    return steps+[f'P({t.point})={a}; Q({t.point})={b}≠0',f'lim f(x)=({a})/({b})={sp.cancel(a/b)}']


def nim(t):
    total=0;steps=[texts.t('nim_strategy',t.language)]
    for i,p in enumerate(t.piles,1):old=total;total^=p;steps.append(f'i={i}: {old} ⊕ {p}={total}')
    if total:
        for i,p in enumerate(t.piles,1):
            target=p^total;steps.append(f'i={i}: {p} ⊕ {total}={target}; {target} '+('<' if target<p else '≥')+f' {p}')
            if target<p:
                steps.extend([f'Δ={p}−{target}={p-target}',f'S′={total} ⊕ {p} ⊕ {target}={total^p^target}']);break
    else:steps.append(texts.t('nim_zero',t.language))
    return steps


def dice(t):
    steps=[texts.t('read_dice',t.language)];total=0
    for i,value in enumerate(t.faces,1):
        contribution=int(value==t.value) if t.task_type=='count_value' else value;total+=contribution
        steps.append(f'i={i}: dᵢ={value}; '+(f'[{value}={t.value}]={contribution}; ' if t.task_type=='count_value' else '')+f'Σ={total}')
    return steps


def statics(t):
    if t.task_type=='lever':return [texts.t('moment_balance',t.language),f'F₁d₁={t.F1}×{t.d1}={t.F1*t.d1}',f'F₂=F₁d₁/d₂=({t.F1*t.d1})/{t.d2}={t.F1*t.d1/t.d2} N']
    moment=t.W*t.L/2+t.P*t.a;r2=moment/t.L;r1=t.W+t.P-r2
    return [texts.t('beam_balance',t.language),f'M_W={t.W}×({t.L}/2)={t.W*t.L/2} N·m',f'M_P={t.P}×{t.a}={t.P*t.a} N·m',f'R₂=({t.W*t.L/2}+{t.P*t.a})/{t.L}={r2} N',f'R₁={t.W}+{t.P}−({r2})={r1} N',f'R₁+R₂={r1+r2} N; W+P={t.W+t.P} N']


def hanoi(t):
    pegs={t.source:list(range(t.num_disks,0,-1)),t.target:[],t.auxiliary:[]};steps=[texts.t('hanoi_strategy',t.language),f'T(0)=0; T(n)=2T(n−1)+1; T({t.num_disks})=2^{t.num_disks}−1={2**t.num_disks-1}',str(pegs)]
    def move(n,source,target,aux):
        if not n:return
        move(n-1,source,aux,target)
        disk=pegs[source].pop()
        assert disk==n and (not pegs[target] or pegs[target][-1]>disk)
        pegs[target].append(disk)
        steps.append(texts.t('hanoi_move_state',t.language,disk=disk,source=source,target=target,stacks=str(pegs)))
        move(n-1,aux,target,source)
    move(t.num_disks,t.source,t.target,t.auxiliary)
    return steps


SOLVERS={'tower_of_hanoi':hanoi,'numerical_methods':numerical,'limits':limits,'nim_game':nim,'dice_read':dice,'statics_equilibrium':statics}
