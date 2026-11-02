"""Integer arithmetic, data updates, modular products and scheduling decisions."""
import ast
from collections import deque
from fractions import Fraction as F
from itertools import permutations
from math import isqrt
from . import texts
from .dynamic import checked


def modular(t):
    steps=[]
    if t.subtype=='discrete_log':
        value=1%t.p;seen=set()
        for exponent in range(t.p):
            steps.append(f'{t.g}^{exponent} mod {t.p}={value}; h={t.h%t.p}')
            if value==t.h%t.p:break
            if value in seen:break
            seen.add(value);value=value*t.g%t.p
        return steps
    base=t.a%t.m;exponent=t.b;result=1%t.m;steps=[texts.t('modexp',t.language),f'a mod m={t.a} mod {t.m}={base}; b={exponent}']
    while exponent:
        bit=exponent%2
        if bit:old=result;result=result*base%t.m;steps.append(f'bit=1: ({old})×({base}) mod {t.m}={result}')
        old=base;base=base*base%t.m;exponent//=2;steps.append(f'a² mod m=({old})² mod {t.m}={base}; b←⌊b/2⌋={exponent}')
    return checked(t,result,steps)


def integers(t):
    name=t.TASK_TYPE;steps=[]
    if name=='euclid_gcd':
        a,b=t.a,t.b;count=0
        while b:q,r=divmod(a,b);steps.append(f'{a}={q}×{b}+{r}');a,b=b,r;count+=1
        steps.append(f'gcd={a}; N={count}');return checked(t,a if t.task_type=='gcd' else count,steps)
    if name=='prime_factorization':
        value=t.n;divisor=2;factors=[]
        while divisor*divisor<=value:
            if value%divisor:divisor+=1;continue
            quotient=value//divisor;factors.append(divisor);steps.append(f'{value}={divisor}×{quotient}');value=quotient
        if value>1:steps.append(texts.t('remaining_prime',t.language,value=value));factors.append(value)
        steps.append(f'{t.n}='+'×'.join(map(str,factors)));return steps
    if name=='divisor_sum':
        divisors=set()
        for d in range(1,isqrt(t.n)+1):
            if t.n%d==0:divisors.update((d,t.n//d));steps.append(f'{t.n}={d}×{t.n//d}; D={sorted(divisors)}')
        steps.append(f'|D|={len(divisors)}; ΣD='+'+'.join(map(str,sorted(divisors)))+f'={sum(divisors)}');return steps
    if name=='integer_sqrt':
        lo,hi=0,t.n+1;steps=[texts.t('integer_sqrt',t.language)]
        while lo+1<hi:
            mid=(lo+hi)//2;steps.append(f'[{lo},{hi}): m={mid}; m²={mid*mid} '+('≤' if mid*mid<=t.n else '>')+f' {t.n}')
            if mid*mid<=t.n:lo=mid
            else:hi=mid
        steps.append(f'{lo}²≤{t.n}<({lo}+1)²; r={t.n}−{lo*lo}={t.n-lo*lo}');return steps
    if name=='collatz_steps':
        value=t.start;count=0;peak=value
        while value!=1:
            old=value;even=value%2==0;value=value//2 if even else 3*value+1;peak=max(peak,value);count+=1;steps.append(f'{old} '+('/2' if even else '×3+1')+f'={value}; N={count}; max={peak}')
        steps.append(f'x={value}; N={count}; max={peak}')
        return checked(t,count if t.task_type=='steps' else peak,steps)
    if name=='digital_root':
        value=t.n;count=0
        while value>=10:
            digits=list(map(int,str(value)));value=sum(digits);count+=1;steps.append('+'.join(map(str,digits))+f'={value}; N={count}')
        if not steps:steps.append(f'0≤{value}<10')
        return steps
    if name=='bit_count':
        number=t.n;count=0;width=0
        while number:
            old=number;number,bit=divmod(number,2);count+=bit;width+=1;steps.append(f'{old}=2×{number}+{bit}; Σbit={count}; Nbit={width}')
        return steps or ['0₂; Σbit=0']
    if name=='gray_code':
        if t.task_type=='encode':return [f'n={t.value}=({t.value:0{t.width}b})₂',f'n≫1={t.value>>1}=({t.value>>1:0{t.width}b})₂',f'g=n⊕(n≫1)=({t.value^(t.value>>1):0{t.width}b})₂']
        previous=0;bits=[]
        for bit in t.bits:
            previous^=int(bit);bits.append(previous);steps.append(f'b{len(bits)-1}=b{len(bits)-2}⊕g{len(bits)-1}→{previous}; b={"".join(map(str,bits))}')
        steps.append(f'({"".join(map(str,bits))})₂={int("".join(map(str,bits)),2)}');return steps
    raise ValueError(name)


def rpn(t):
    stack=[];steps=[texts.t('rpn',t.language)]
    for token in t.tokens:
        if token in ('+','-','*','/'):
            b,a=stack.pop(),stack.pop();value=a+b if token=='+' else a-b if token=='-' else a*b if token=='*' else a/b;stack.append(value);steps.append(f'({a}){token}({b})={value}; S={list(map(str,stack))}')
        else:stack.append(F(token));steps.append(f'{token}→S={list(map(str,stack))}')
    return steps


def ranges(t):
    a=list(t.values);steps=[f'a={a}']
    for update in t.updates:
        if t.TASK_TYPE=='range_add':
            left,right,delta=update
            for i in range(left,right+1):a[i]+=delta
            steps.append(f'a[{left}:{right+1}] + ({delta}) → {a}')
        else:index,value=update;old=a[index];a[index]=value;steps.append(f'a[{index}]: {old}→{value}; a={a}')
    steps.extend([f'Σa[{t.left}:{t.right+1}]='+ '+'.join(f'({v})' for v in a[t.left:t.right+1])+f'={sum(a[t.left:t.right+1])}',f'Σa={sum(a)}']);return steps


def polynomial(t):
    coefficients=[0]*(len(t.left)+len(t.right)-1);steps=[f'A={t.left}, B={t.right}']
    for i,a in enumerate(t.left):
        for j,b in enumerate(t.right):
            old=coefficients[i+j];coefficients[i+j]+=a*b;steps.append(f'c{i+j}={old}+a{i}b{j}={old}+({a})×({b})={coefficients[i+j]}')
    if t.task_type=='value':
        result=0
        for value in reversed(coefficients):old=result;result=result*t.point+value;steps.append(f'({old})×({t.point})+({value})={result}')
    else:steps.append(f'c{t.power}={coefficients[t.power] if t.power<len(coefficients) else 0}')
    return steps


def schedules(t):
    steps=[]
    if t.TASK_TYPE=='round_robin':
        remaining=list(t.bursts);queue=deque(range(len(remaining)));time=0;finish=[0]*len(remaining);steps=[texts.t('round_robin',t.language),f'Q={list(queue)}']
        while queue:
            i=queue.popleft();duration=min(t.quantum,remaining[i]);old=time;time+=duration;remaining[i]-=duration
            if remaining[i]:queue.append(i)
            else:finish[i]=time
            steps.append(f'P{i+1}: [{old},{time}], Δt={duration}; R={remaining}; Q={[v+1 for v in queue]}')
        for i,done in enumerate(finish):steps.append(f'P{i+1}: T={done}; W={done}−{t.bursts[i]}={done-t.bursts[i]}')
        value=sum(finish) if t.task_type=='turnaround' else sum(finish)-sum(t.bursts);steps.append(f'Σ={value}');return checked(t,value,steps)
    if t.TASK_TYPE=='interval_scheduling':
        if t.subtype=='max_activities':
            end=None;count=0;steps=[texts.t('interval_greedy',t.language)]
            for a,b in sorted(t.intervals,key=lambda z:(z[1],z[0])):
                accepted=end is None or a>=end
                if accepted:count+=1
                steps.append(f'[{a},{b}): '+('✓' if accepted else '✗')+f'; end={b if accepted else end}; N={count}')
                if accepted:end=b
            return checked(t,count,steps)
        events=sorted([(a,1) for a,b in t.intervals]+[(b,-1) for a,b in t.intervals]);count=best=0;steps=[texts.t('interval_sweep',t.language)]
        for time,delta in events:count+=delta;best=max(best,count);steps.append(f't={time}, Δ={delta}; N={count}; max N={best}')
        return steps if t.subtype=='overlap' else checked(t,best,steps)
    if t.TASK_TYPE=='fractional_knapsack':
        remaining=t.capacity;total=F(0);ordered=sorted(enumerate(t.items),key=lambda z:F(z[1][1],z[1][0]),reverse=True);steps=[texts.t('fractional',t.language)]
        for i,(weight,value) in ordered:
            unit=F(value,weight);take=min(remaining,weight);contribution=take*unit;remaining-=take;total+=contribution
            steps.append(f'i={i+1}: v/w={value}/{weight}={unit}; w*={take}; Δv={take}×({unit})={contribution}; C={remaining}; Σv={total}')
            if not remaining:break
        return checked(t,total,steps)
    raise ValueError(t.TASK_TYPE)


def economics(t):
    steps=[]
    if t.TASK_TYPE=='second_price':
        ordered=sorted(enumerate(t.bids,1),key=lambda z:(-z[1],z[0]));steps=[f'b{i}={bid}' for i,bid in enumerate(t.bids,1)]
        steps.append(texts.t('second_price',t.language,winner=ordered[0][0],highest=ordered[0][1],payment=ordered[1][1]));return steps
    if t.TASK_TYPE=='mixed_nash':
        a,b=t.row[0];c,d=t.row[1];e,f=t.column[0];g,h=t.column[1]
        return [texts.t('nash',t.language),f'q×({a})+(1−q)×({b})=q×({c})+(1−q)×({d})',f'q=({d}−({b}))/({a}−({b})−({c})+({d}))={F(d-b,a-b-c+d)}',f'p×({e})+(1−p)×({g})=p×({f})+(1−p)×({h})',f'p=({h}−({g}))/({e}−({f})−({g})+({h}))={F(h-g,e-f-g+h)}']
    total=F(0);coalition_count=len(next(k for k in t.values if len(k)==max(map(len,t.values))));players=range(coalition_count);steps=[texts.t('shapley',t.language)]
    count=0
    for order in permutations(players):
        before=frozenset(order[:order.index(t.player)]);after=before|{t.player};delta=t.values[after]-t.values[before];total+=delta;count+=1
        steps.append(f'π={order}; S={sorted(before)}; v(S∪{{{t.player}}})−v(S)={t.values[after]}−{t.values[before]}={delta}; Σ={total}')
    steps.append(f'φ({t.player})={total}/{count}={total/count}');return steps


def program(t):
    env={};steps=[texts.t('program',t.language)]
    def expression(source):
        def visit(node):
            if isinstance(node,ast.Constant):return node.value
            if isinstance(node,ast.Name):return env[node.id]
            if isinstance(node,ast.UnaryOp):return -visit(node.operand) if isinstance(node.op,ast.USub) else visit(node.operand)
            if isinstance(node,ast.Compare):
                a,b=visit(node.left),visit(node.comparators[0]);op=node.ops[0]
                return a>b if isinstance(op,ast.Gt) else a<b if isinstance(op,ast.Lt) else a==b
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            raise ValueError('unsupported_program_expression')
        return visit(ast.parse(source,mode='eval').body)
    def execute(block):
        for statement in block:
            if statement[0]=='assign':
                _,name,expr=statement;value=expression(expr);env[name]=value;steps.append(f'{name}←{expr}={value}; '+str(env))
            elif statement[0]=='loop':
                _,count,body=statement
                for i in range(count):steps.append(texts.t('loop_iteration',t.language,i=i+1,count=count));execute(body)
            elif statement[0]=='if':
                condition=expression(statement[1]);steps.append(f'{statement[1]} → {int(condition)}')
                if condition:execute(statement[2])
            else:raise ValueError('unsupported_program_statement')
    execute(t.prog);steps.append(f'{t.query}={env[t.query]}');return checked(t,env[t.query],steps)


SOLVERS={'modular_arithmetic':modular,**{n:integers for n in ('euclid_gcd','prime_factorization','divisor_sum','integer_sqrt','collatz_steps','digital_root','bit_count','gray_code')},
 'rpn_eval':rpn,'range_add':ranges,'range_query':ranges,'polynomial_product':polynomial,
 'round_robin':schedules,'interval_scheduling':schedules,'fractional_knapsack':schedules,
 'second_price':economics,'mixed_nash':economics,'shapley_value':economics,'program_trace':program}
