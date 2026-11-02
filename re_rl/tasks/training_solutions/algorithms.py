"""Observable search, stack, automaton and coding states in task notation."""
from collections import deque
from heapq import heapify, heappop, heappush
from itertools import product
from . import texts
from .dynamic import checked


def alpha_beta(t):
    steps=[texts.t('alpha_beta',t.language)];alpha=None;root=None;visited=0
    for i,leaves in enumerate(t.branches,1):
        beta=None
        for j,value in enumerate(leaves,1):
            visited+=1;beta=value if beta is None else min(beta,value)
            steps.append(f'MIN{i}, v{j}={value}: β={beta}, α={alpha if alpha is not None else "−∞"}; N={visited}')
            if alpha is not None and beta<=alpha:
                steps.append(texts.t('prune',t.language,beta=beta,alpha=alpha,count=len(leaves)-j));break
        root=beta if root is None else max(root,beta);alpha=root;steps.append(f'MAX=max(MIN₁,…,MIN{i})={root}; α={alpha}')
    return checked(t,root if t.task_type=='value' else visited,steps)


def binary(t):
    lo,hi=0,len(t.arr)-1;steps=[texts.t('binary',t.language)];count=0;index=-1
    while lo<=hi:
        mid=(lo+hi)//2;count+=1;v=t.arr[mid];steps.append(f'l={lo}, r={hi}, m=⌊({lo}+{hi})/2⌋={mid}; a[m]={v} '+('=' if v==t.target else '<' if v<t.target else '>')+f' {t.target}')
        if v==t.target:index=mid;break
        if v<t.target:lo=mid+1
        else:hi=mid-1
    steps.append(f'l={lo}, r={hi}; i={index}, N={count}')
    return checked(t,index if t.task_type=='index' else count,steps)


def huffman(t):
    heap=list(t.freqs);heapify(heap);steps=[texts.t('huffman',t.language),f'Q={sorted(heap)}'];cost=0
    while len(heap)>1:
        a,b=heappop(heap),heappop(heap);cost+=a+b;heappush(heap,a+b);steps.append(f'{a}+{b}={a+b}; Q={sorted(heap)}; Σ={cost}')
    return checked(t,cost,steps)


def brackets(t):
    stack=[];steps=[texts.t('brackets',t.language)];pairs={')':'(',']':'[','}':'{'}
    for i,ch in enumerate(t.s,1):
        before=''.join(stack)
        if ch in pairs:
            valid=bool(stack) and stack[-1]==pairs[ch]
            steps.append(f'i={i}, {ch}: S={before}; '+('✓' if valid else '✗'))
            if not valid:return steps
            stack.pop()
        else:stack.append(ch)
        steps.append(f'S={"".join(stack) or "∅"}')
    steps.append(f'S={"".join(stack) or "∅"}; '+('✓' if not stack else '✗'))
    return steps


def bases(t):
    steps=[]
    if t.subtype=='convert':
        digits='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';value=0
        for char in t._input_number.lstrip('-'):
            old=value;value=value*t._input_base+digits.index(char);steps.append(f'{old}×{t._input_base}+{digits.index(char)}={value}')
        if t._input_number.startswith('-'):value=-value
        steps.append(f'({t._input_number})_{t._input_base}=({value})₁₀');remainder=abs(value);out=[]
        while remainder:
            quotient,digit=divmod(remainder,t.target_base);out.append(digits[digit]);steps.append(f'{remainder}={t.target_base}×{quotient}+{digit}');remainder=quotient
        steps.append(texts.t('base_reverse',t.language,digits=out,result=t.final_answer))
    else:
        a,b=t._operand_a,t._bit_rhs;op=t._bit_operation;steps=[f'a={a}=({a:b})₂; b={b}'+(f'=({b:b})₂' if op in ('AND','OR','XOR') else '')]
        if op in ('AND','OR','XOR'):
            width=max(a.bit_length(),b.bit_length());out=[]
            for i in range(width):
                x=(a>>i)&1;y=(b>>i)&1;z=x&y if op=='AND' else x|y if op=='OR' else x^y;out.append(z);steps.append(f'b{i}: {x} {op} {y} = {z}')
            steps.append(' + '.join(f'{v}×2^{i}' for i,v in enumerate(out))+f'={sum(v*2**i for i,v in enumerate(out))}')
        else:
            result=a<<b if op=='<<' else a>>b;steps.append(f'{a} '+('×' if op=='<<' else '//')+f' 2^{b}={result}; ({result:b})₂')
    return steps


def kmp(t):
    pattern=t.pattern;pi=[0]*len(pattern);steps=[texts.t('kmp',t.language),f'π[0]=0, p={pattern}']
    for i in range(1,len(pattern)):
        j=pi[i-1]
        while j and pattern[i]!=pattern[j]:steps.append(f'p[{i}]={pattern[i]} ≠ p[{j}]={pattern[j]}; j←π[{j-1}]={pi[j-1]}');j=pi[j-1]
        matched=pattern[i]==pattern[j]
        if matched:j+=1
        pi[i]=j;steps.append(f'i={i}: π[{i}]={j}')
    if t.task_type=='failure_function':return steps
    matches=[];j=0
    for i,ch in enumerate(t.text):
        while j and ch!=pattern[j]:steps.append(f'i={i}: {ch}≠p[{j}]={pattern[j]}; j←π[{j-1}]={pi[j-1]}');j=pi[j-1]
        if ch==pattern[j]:j+=1
        steps.append(f'i={i}, t[i]={ch}: j={j}')
        if j==len(pattern):matches.append(i-len(pattern)+1);steps.append(f't[{matches[-1]}:{i+1}]={pattern}');j=pi[j-1]
    steps.append(f'I={matches}; |I|={len(matches)}');return steps


def dsu(t):
    components=[{i} for i in range(1,t.n+1)];steps=[texts.t('dsu',t.language),str([sorted(s) for s in components])]
    for a,b in t.unions:
        sa=next(s for s in components if a in s);sb=next(s for s in components if b in s)
        if sa is not sb:components.remove(sa);components.remove(sb);components.append(sa|sb)
        steps.append(f'({a},{b}) → '+str(sorted([sorted(s) for s in components]))+f'; N={len(components)}')
    return steps


def sorting(t):
    a=list(t.arr);steps=[f'a={a}'];count=0
    if t.subtype=='inversions':
        for i,x in enumerate(a):
            for j in range(i+1,len(a)):
                if x>a[j]:count+=1;steps.append(f'i={i}<j={j}: {x}>{a[j]}; N={count}')
        if not count:steps.append(texts.t('no_inversions',t.language))
        return checked(t,count,steps)
    # The task asks for the number of swaps in bubble sort, or the resulting order.
    for end in reversed(range(1,len(a))):
        for i in range(end):
            if a[i]>a[i+1]:a[i],a[i+1]=a[i+1],a[i];count+=1;steps.append(f'({i},{i+1}) → {a}; N={count}')
        steps.append(f'k={end}: {a}')
    return steps


def word_ladder(t):
    queue=deque([t.start]);dist={t.start:0};parent={};steps=[texts.t('word_ladder',t.language),f'Q={[t.start]}, d({t.start})=0']
    while queue:
        word=queue.popleft();steps.append(f'Q→{word}; d={dist[word]}')
        if word==t.target:
            path=[word]
            while path[-1] in parent:path.append(parent[path[-1]])
            steps.append(' → '.join(reversed(path)));return steps
        for neighbor in sorted(t.words):
            if neighbor not in dist and len(neighbor)==len(word) and sum(a!=b for a,b in zip(word,neighbor))==1:
                dist[neighbor]=dist[word]+1;parent[neighbor]=word;queue.append(neighbor);steps.append(f'{word}→{neighbor}: d={dist[word]}+1={dist[neighbor]}; Q={list(queue)}')
    steps.append(texts.t('unreachable',t.language));return steps


def automata(t):
    steps=[]
    if t.TASK_TYPE=='turing_machine':
        tape=dict(enumerate(t.tape0));pos=state=0;steps=[texts.t('turing',t.language),f'q=0, h=0; T={tape}']
        for i in range(t.steps):
            read=tape.get(pos,0);write,move,nxt=t.trans[(state,read)];tape[pos]=write;old=pos;pos+=move
            steps.append(f'k={i+1}: δ({state},{read})=({write},{"R" if move==1 else "L"},{nxt}); T[{old}]={write}; h={pos}; T={dict(sorted(tape.items()))}');state=nxt
        steps.append(f'Σ[T[i]=1]={sum(v==1 for v in tape.values())}');return steps
    if t.TASK_TYPE=='dfa_minimization':
        states={0};queue=deque([0])
        while queue:
            state=queue.popleft()
            for target in t.delta[state].values():
                if target not in states:states.add(target);queue.append(target)
        groups=[g for g in (states-set(t.accepting),states&set(t.accepting)) if g];steps=[texts.t('dfa',t.language),f'P₀={[sorted(g) for g in groups]}']
        while True:
            index={s:i for i,g in enumerate(groups) for s in g};updated=[]
            for group in groups:
                blocks={}
                for state in sorted(group):
                    signature=tuple(index[t.delta[state][symbol]] for symbol in t.alphabet);blocks.setdefault(signature,set()).add(state);steps.append(f'q={state}: δ(P)={signature}')
                updated.extend(blocks.values())
            steps.append(f'P={[sorted(g) for g in updated]}')
            if {frozenset(g) for g in updated}=={frozenset(g) for g in groups}:break
            groups=updated
        return checked(t,len(updated),steps)
    # CYK membership, with terminals and binary productions supplied by the task.
    word=t.string;n=len(word);table={};steps=[texts.t('cyk',t.language)]
    for i,char in enumerate(word):table[i,i+1]={a for a,terminals in t.term.items() if char in terminals};steps.append(f'C[{i},{i+1}]={sorted(table[i,i+1])}, w[{i}]={char}')
    for length in range(2,n+1):
        for i in range(n-length+1):
            j=i+length;result=set()
            for k in range(i+1,j):
                for head,rules in t.binary.items():
                    for left,right in rules:
                        if left in table[i,k] and right in table[k,j]:result.add(head);steps.append(f'{head}→{left}{right}, {left}∈C[{i},{k}], {right}∈C[{k},{j}] ⇒ {head}∈C[{i},{j}]')
            table[i,j]=result;steps.append(f'C[{i},{j}]={sorted(result)}')
    steps.append(f'S∈C[0,{n}]: {int("S" in table.get((0,n),set()))}');return steps


def logic(t):
    from re_rl.tasks.math.logic.formal_logic2_shared.base import _eval, _render
    steps=[texts.t('truth_assignments',t.language)];name=t.TASK_TYPE
    if name=='qbf':
        def evaluate(i,assignment):
            if i==len(t.vars):
                value=bool(_eval(t.matrix,assignment));steps.append(f'{assignment}: {_render(t.matrix)}={int(value)}');return value
            values=[evaluate(i+1,dict(assignment,**{t.vars[i]:v})) for v in (False,True)];value=all(values) if t.quant[i]=='A' else any(values)
            steps.append(f'{assignment}: {"∀" if t.quant[i]=="A" else "∃"}{t.vars[i]}: ({int(values[0])},{int(values[1])})→{int(value)}');return value
        evaluate(0,{});return steps
    total=0;equivalent=True
    for bits in product((False,True),repeat=len(t.vars)):
        assignment=dict(zip(t.vars,bits));display={k:int(v) for k,v in assignment.items()}
        if name=='logical_equivalence':
            a,b=bool(_eval(t.f1,assignment)),bool(_eval(t.f2,assignment));equivalent&=a==b;steps.append(f'{display}: F₁={int(a)}, F₂={int(b)}; F₁↔F₂={int(a==b)}')
        else:
            value=bool(_eval(t.formula,assignment));total+=value;steps.append(f'{display}: F={int(value)}; N={total}')
    steps.append(f'N={total}' if name=='model_counting' else f'∀x: F₁(x)=F₂(x): {int(equivalent)}');return steps


SOLVERS={'alpha_beta':alpha_beta,'binary_search':binary,'huffman_coding':huffman,
 'balanced_brackets':brackets,'base_conversion':bases,'kmp_matching':kmp,'union_find':dsu,
 'sorting_trace':sorting,'word_ladder':word_ladder,'dfa_minimization':automata,
 'cfg_membership':automata,'turing_machine':automata,'logical_equivalence':logic,
 'model_counting':logic,'qbf':logic}
