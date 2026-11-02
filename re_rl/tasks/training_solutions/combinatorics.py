"""Counting recurrences, factorial products and polynomial interpolation terms."""
from fractions import Fraction as F
from itertools import combinations
from math import comb,factorial,gcd,lcm
from . import texts


def count(t):
    kind=t.task_type;steps=[]
    def fact(n):
        value=1
        for i in range(1,n+1):value*=i;steps.append(f'{i}!={value}')
        return value
    def choose(n,k):
        k=min(k,n-k);value=1;steps.append(f'C({n},0)=1')
        for i in range(1,k+1):old=value;value=value*(n-k+i)//i;steps.append(f'i={i}: C={old}×{n-k+i}/{i}={value}')
        return value
    if kind=='permutations':fact(t.n)
    elif kind=='permutations_k':
        value=1
        for i in range(t.k):old=value;value*=t.n-i;steps.append(f'i={i+1}: {old}×({t.n}−{i})={value}')
    elif kind in ('combinations','binomial'):choose(t.n,t.k)
    elif kind=='combinations_repetition':steps.append(texts.t('stars_bars',t.language,n=t.n,k=t.k));choose(t.n+t.k-1,t.k)
    elif kind=='stars_and_bars':steps.append(texts.t('stars_bars',t.language,n=t.k,k=t.n));choose(t.n+t.k-1,t.k-1)
    elif kind=='circular_permutation':steps.append(texts.t('circular_permutation',t.language));fact(t.n-1)
    elif kind=='multinomial':
        numerator=fact(t.n);denominator=1
        for group in t.groups:factor=factorial(group);denominator*=factor;steps.append(f'{group}!={factor}; ∏nᵢ!={denominator}')
        steps.append(f'{t.n}!/∏nᵢ!={numerator}/{denominator}={numerator//denominator}')
    elif kind=='derangements':
        a,b=1,0;steps=['D₀=1; D₁=0']
        for n in range(2,t.n+1):a,b=b,(n-1)*(a+b);steps.append(f'D{n}=({n}−1)(D{n-1}+D{n-2})={b}')
    elif kind=='pigeonhole':steps.extend([texts.t('pigeonhole',t.language,n=t.k,m=t.m),f'({t.m}−1)×{t.k}={ (t.m-1)*t.k }',f'({t.m}−1)×{t.k}+1={(t.m-1)*t.k+1}'])
    elif kind=='inclusion_exclusion':
        total=0
        for size in range(1,len(t.divisors)+1):
            for subset in combinations(t.divisors,size):
                multiple=lcm(*subset);value=t.n//multiple;sign=1 if size%2 else -1;total+=sign*value;steps.append(f'I={subset}: lcm={multiple}; ⌊{t.n}/{multiple}⌋={value}; Δ={sign*value}; Σ={total}')
    else:raise ValueError(kind)
    return steps


def combinatorial_rows(t):
    name=t.TASK_TYPE;steps=[]
    if name=='catalan':
        values=[1];steps=['C₀=1']
        for n in range(1,t.n+1):
            total=0
            for k in range(n):term=values[k]*values[n-1-k];total+=term;steps.append(f'C{n}: C{k}×C{n-1-k}={values[k]}×{values[n-1-k]}={term}; Σ={total}')
            values.append(total)
        return steps
    table=[[0]*(t.n+1) for _ in range(t.n+1)];table[0][0]=1;steps=['S(0,0)=1; S(n,0)=0 (n>0)']
    for n in range(1,t.n+1):
        for k in range(1,n+1):
            table[n][k]=k*table[n-1][k]+table[n-1][k-1];steps.append(f'S({n},{k})={k}×S({n-1},{k})+S({n-1},{k-1})={k}×{table[n-1][k]}+{table[n-1][k-1]}={table[n][k]}')
    if t.task_type=='bell':steps.append(f'B{t.n}='+'+'.join(map(str,table[t.n]))+f'={sum(table[t.n])}')
    return steps


def share(t):
    steps=[texts.t('share',t.language)];total=0
    for i,(xi,yi) in enumerate(t.shares):
        numerator=denominator=1
        for j,(xj,yj) in enumerate(t.shares):
            if i!=j:numerator=numerator*(-xj)%t.prime;denominator=denominator*(xi-xj)%t.prime
        inverse=pow(denominator,-1,t.prime);term=yi*numerator*inverse%t.prime;total=(total+term)%t.prime
        steps.append(f'i={i+1}, (xᵢ,yᵢ)=({xi},{yi}): ∏(−xⱼ)≡{numerator}; ∏(xᵢ−xⱼ)≡{denominator}; ({denominator})⁻¹≡{inverse} (mod {t.prime})')
        steps.append(f'yᵢLᵢ(0)≡{yi}×{numerator}×{inverse}≡{term}; Σ≡{total} (mod {t.prime})')
    return steps


def dice(t):
    steps=[]
    if t.task_type=='ways':
        count=0
        for a in range(1,t.faces+1):
            b=t.total-a;valid=1<=b<=t.faces;count+=valid;steps.append(f'a={a}, b={t.total}−{a}={b}; 1≤b≤{t.faces}: {int(valid)}; N={count}')
    else:
        for total in range(2,2*t.faces+1):
            low=max(1,total-t.faces);high=min(t.faces,total-1);count=max(0,high-low+1);steps.append(f's={total}: a∈[{low},{high}]; N={count}')
            if count==t.ways:steps.append(f's={total}');break
    return steps


SOLVERS={'combinatorics':count,'catalan':combinatorial_rows,'stirling_second':combinatorial_rows,'secret_share':share,'dice_ways':dice}
