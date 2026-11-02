"""Remaining short-form families with explicit substitutions and state evidence."""
import ast
import re
from collections import deque
from fractions import Fraction as F
from math import factorial,log
import sympy as sp
from . import texts


def complexity(t):
    if t.task_type=='master_theorem':
        exponent=sp.log(t.a,t.b);ratio=F(t.a,t.b**t.d)
        return [f'T(n)={t.a}T(n/{t.b})+Θ(n^{t.d})',f'h=log_{t.b}(n); {t.b}^{exponent}={t.a} ⇒ log_b(a)={exponent}',f'level j: aʲ(n/bʲ)^d=n^{t.d}×({ratio})ʲ',texts.t('master_levels',t.language,ratio=ratio),f'd={t.d} '+('<' if t.d<exponent else '=' if t.d==exponent else '>')+f' log_b(a)={exponent}',str(t.final_answer)]
    tree=ast.parse(t.code);steps=[texts.t('loop_cost',t.language)]
    def block(nodes):
        costs=[]
        for node in nodes:
            if isinstance(node,(ast.For,ast.While)):
                inner=block(node.body);cost=(inner[0]+int(isinstance(node,ast.For)),inner[1]+int(isinstance(node,ast.While)))
                steps.append(texts.t('loop_cost_step',t.language,iterations='n' if isinstance(node,ast.For) else 'log₂n',inner=f'n^{inner[0]}(log n)^{inner[1]}',result=f'n^{cost[0]}(log n)^{cost[1]}'));costs.append(cost)
            else:costs.append((0,0))
        return max(costs,default=(0,0))
    power,logpower=block(tree.body);steps.append(f'T(n)=Θ(n^{power}(log n)^{logpower})');return steps


def intervals(t):
    a,b=t.A;t0,t1=t.B;steps=[]
    for label1,x,label2,y in [('a₀',a,'a₁',b),('b₀',t0,'b₁',t1),('a₀',a,'b₀',t0),('a₁',b,'b₁',t1),('a₁',b,'b₀',t0),('a₀',a,'b₁',t1)]:steps.append(f'{label1}={x} '+('<' if x<y else '=' if x==y else '>')+f' {label2}={y}')
    steps.append(texts.t('allen',t.language,result=t.final_answer));return steps


def financial(t):
    r=t.rate/100;kind=t.task_type;steps=[f'r={t.rate}/100={r}']
    if kind=='present_value':
        factor=(1+r)**t.time;return steps+[f'(1+r)^t=(1+{r})^{t.time}={factor:.12g}',f'PV=FV/(1+r)^t={t.future_value}/{factor:.12g}={t.future_value/factor:.12g}']
    if kind=='loan_payment':
        monthly=r/12;n=t.time*12;factor=(1+monthly)**n;payment=t.principal/n if monthly==0 else t.principal*monthly*factor/(factor-1)
        return steps+[f'r_m={r}/12={monthly:.12g}; n={t.time}×12={n}',f'(1+r_m)^n=(1+{monthly:.12g})^{n}={factor:.12g}',f'PMT=P×r_m×(1+r_m)^n/((1+r_m)^n−1)={payment:.12g}' if monthly else f'PMT={t.principal}/{n}={payment}']
    if kind=='simple_interest':return steps+[f'I=P r t={t.principal}×{r}×{t.time}={t.principal*r*t.time}',f'A=P+I={t.principal}+{t.principal*r*t.time}={t.principal*(1+r*t.time)}']
    if kind=='compound_interest':
        rate=r/t.compounding;balance=float(t.principal);steps.append(f'r_p={r}/{t.compounding}={rate:.12g}; N={t.time}×{t.compounding}={t.time*t.compounding}')
        for i in range(1,t.time*t.compounding+1):old=balance;balance*=1+rate;steps.append(f'i={i}: A={old:.12g}×(1+{rate:.12g})={balance:.12g}')
        return steps
    if kind in ('annuity_pv','annuity_fv'):
        total=0
        for i in range(1,t.time+1):
            power=-i if kind=='annuity_pv' else t.time-i;term=t.payment*(1+r)**power;total+=term;steps.append(f'i={i}: {t.payment}×(1+{r})^{power}={term:.12g}; Σ={total:.12g}')
        return steps
    total=-t.principal;steps.append(f'NPV₀=−{t.principal}')
    for i,value in enumerate(t.cash_flows,1):term=value/(1+r)**i;total+=term;steps.append(f'i={i}: CF/(1+r)^i={value}/(1+{r})^{i}={term:.12g}; NPV={total:.12g}')
    return steps


def euler(t):
    x,y=t.x0,t.y0;steps=[f'x₀={x}; y₀={y}; h=1']
    for i in range(t.steps):
        slope=t.p*x+t.q*y+t.r;steps.append(f'i={i}: f=({t.p})×({x})+({t.q})×({y})+({t.r})={slope}');old=y;x,y=x+1,y+slope;steps.append(f'x{i+1}={x}; y{i+1}={old}+1×({slope})={y}')
    return steps


def lagrange(t):
    total=F(0);steps=[texts.t('lagrange_value',t.language)]
    for i,(xi,yi) in enumerate(zip(t.xs,t.ys)):
        basis=F(1)
        for j,xj in enumerate(t.xs):
            if i==j:continue
            factor=F(t.xq-xj,xi-xj);basis*=factor;steps.append(f'i={i}, j={j}: ({t.xq}−({xj}))/({xi}−({xj}))={factor}; Lᵢ={basis}')
        term=yi*basis;total+=term;steps.append(f'yᵢLᵢ=({yi})×({basis})={term}; Σ={total}')
    return steps


def josephus(t):
    circle=list(range(1,t.n+1));index=0;steps=[f'C={circle}; k={t.k}']
    while len(circle)>1:
        index=(index+t.k-1)%len(circle);removed=circle.pop(index);steps.append(f'i=(i+{t.k}−1) mod {len(circle)+1}={index}; −{removed}; C={circle}')
    steps.append(f'C={circle}');return steps


def knight(t):
    moves=((1,2),(2,1),(2,-1),(1,-2),(-1,-2),(-2,-1),(-2,1),(-1,2));queue=deque([t.start]);distance={t.start:0};parent={};steps=[texts.t('knight',t.language)]
    def label(square):return 'abcdefgh'[square[0]]+str(square[1]+1)
    while queue:
        current=queue.popleft()
        if current==t.goal:
            path=[current]
            while path[-1] in parent:path.append(parent[path[-1]])
            steps.extend([' → '.join(label(p) for p in reversed(path)),f'd={distance[current]}']);return steps
        for dx,dy in moves:
            target=(current[0]+dx,current[1]+dy)
            if 0<=target[0]<8 and 0<=target[1]<8 and target not in distance:
                distance[target]=distance[current]+1;parent[target]=current;queue.append(target);steps.append(f'{label(current)}→{label(target)}: d={distance[current]}+1={distance[target]}')
    return steps


def rotate(t):
    grid=t.grid;rows=len(grid);cols=len(grid[0]);steps=[texts.t('cell_mapping',t.language)]
    for r,row in enumerate(grid):
        for c,value in enumerate(row):
            if t.op=='rot90cw':rr,cc=c,rows-1-r
            elif t.op=='rot90ccw':rr,cc=cols-1-c,r
            elif t.op=='rot180':rr,cc=rows-1-r,cols-1-c
            elif t.op=='flip_h':rr,cc=r,cols-1-c
            elif t.op=='flip_v':rr,cc=rows-1-r,c
            else:rr,cc=c,r
            steps.append(f'({r+1},{c+1})→({rr+1},{cc+1}): {value}')
    return steps


def sat(t):
    steps=[texts.t('sat_search',t.language)];seen=set()
    for event in t.algorithm_trace:
        if event.get('operation')=='call' and event.get('function')=='search':
            assignment=event.get('inputs',{}).get('assignment',{});key=tuple(sorted(assignment.items()))
            if key in seen:continue
            seen.add(key);steps.append(texts.t('sat_branch',t.language,assignment={f'x{int(i)+1}':int(v) for i,v in assignment.items()}))
    if t.assignment is None:steps.append(texts.t('sat_exhausted',t.language));return steps
    steps.append(', '.join(f'x{i+1}={value}' for i,value in enumerate(t.assignment)))
    for index,clause in enumerate(t.clauses,1):
        values=[int(bool(t.assignment[i])==positive) for i,positive in clause];steps.append(f'C{index}='+'∨'.join(f'{"" if positive else "¬"}x{i+1}' for i,positive in clause)+' ⇒ '+'∨'.join(map(str,values))+f'={int(any(values))}')
    return steps


def physical(t):
    kind=t.task_type;steps=[]
    if t.TASK_TYPE=='capacitors':
        if kind=='charge':return [f'Q=CU={t.C}×{t.U}={t.C*t.U} C']
        if kind=='energy':return [f'U²={t.U}²={t.U*t.U}',f'W=CU²/2={t.C}×{t.U*t.U}/2={t.C*t.U*t.U/2} J']
        total=0
        for i,value in enumerate(t.capacitors,1):
            term=1/value if kind=='series' else value;total+=term;steps.append(f'i={i}: Cᵢ={value:.12g} F; '+(f'1/Cᵢ={term:.12g} F⁻¹; ' if kind=='series' else '')+f'Σ={total:.12g}')
        if kind=='series':steps.append(f'C=1/(Σ1/Cᵢ)=1/({total:.12g})={1/total:.12g} F')
        else:steps.append(f'C=ΣCᵢ={total:.12g} F')
        return steps
    from re_rl.tasks.physics.dimension_execution import DIMENSIONS,dimensions,format_dimensions
    steps=[texts.t('dimensions',t.language)]
    if kind=='derive_formula':return steps+['T∝lᵅgᵝ; [l]=L, [g]=LT⁻²', 'T=L^(α+β)T^(−2β)', 'α+β=0; −2β=1 ⇒ β=−1/2, α=1/2', 'T∝√(l/g)']
    left,right=t.formula_expression.split('=')
    for symbol in sorted(set(ch for ch in re.findall(r'sqrt|pi|[A-Za-z]',left+right) if ch in DIMENSIONS)):steps.append(f'[{symbol}]={format_dimensions(DIMENSIONS[symbol]) or "1"}')
    a,b=dimensions(left),dimensions(right);steps.extend([f'[{left.strip()}]={format_dimensions(a) or "1"}',f'[{right.strip()}]={format_dimensions(b) or "1"}',f'{format_dimensions(a) or "1"} '+('=' if a==b else '≠')+f' {format_dimensions(b) or "1"}']);return steps


SOLVERS={'algorithm_complexity':complexity,'allen_relations':intervals,'financial_math':financial,
 'euler_method':euler,'lagrange_interpolation':lagrange,'josephus':josephus,'knight_moves':knight,
 'rotation_reflection':rotate,'three_sat':sat,'capacitors':physical,'dimensional_analysis':physical}
