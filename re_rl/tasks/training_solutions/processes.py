"""Execution of problem-supplied programs and explicit finite-state reasoning."""
import ast
from collections import deque
from fractions import Fraction as F
from itertools import permutations
from math import factorial
from . import texts
from .dynamic import checked


def majority(t):
    candidate=None;balance=0;steps=[texts.t('majority',t.language)]
    for i,value in enumerate(t.values):
        if balance==0:candidate=value
        balance+=1 if value==candidate else -1;steps.append(f'i={i}, aᵢ={value}: c={candidate}, b={balance}')
    count=sum(v==candidate for v in t.values);steps.append(f'N({candidate})={count}; n/2={len(t.values)}/2; {count}>{len(t.values)/2}');return steps


def heap(t):
    a=list(t.source);steps=[texts.t('heap',t.language),f'A={a}']
    def sift(i):
        while 2*i+1<len(a):
            children=[j for j in (2*i+1,2*i+2) if j<len(a)];j=max(children,key=lambda j:a[j]);steps.append(f'i={i}, A[i]={a[i]}; '+str([(k,a[k]) for k in children])+f'; j={j}')
            if a[i]>=a[j]:steps.append(f'{a[i]}≥{a[j]}: ✓');break
            a[i],a[j]=a[j],a[i];steps.append(f'A[{i}]↔A[{j}] → {a}');i=j
    if t.task_type=='heapify':
        for i in reversed(range(len(a)//2)):sift(i)
    else:sift(0)
    steps.append(f'A={a}');return steps


def hamming(t):
    steps=[]
    if t.task_type=='distance':
        total=0
        for i,(a,b) in enumerate(zip(t.a,t.b),1):total+=a!=b;steps.append(f'i={i}: {a} '+('=' if a==b else '≠')+f' {b}; d={total}')
        return steps
    if t.task_type=='encode':
        bits=[0]*8
        for bit,pos in zip(t.data,(3,5,6,7)):bits[pos]=int(bit);steps.append(f'd→b{pos}={bit}')
        for p in (1,2,4):
            positions=[i for i in range(1,8) if i&p and i!=p];value=sum(bits[i] for i in positions)%2;bits[p]=value;steps.append(f'b{p}=('+'+'.join(str(bits[i]) for i in positions)+f') mod 2={value}; I={positions}')
        steps.append('b₁…b₇='+''.join(map(str,bits[1:])));return steps
    bits=[0]+list(map(int,t.word));syndrome=0
    for p in (1,2,4):
        positions=[i for i in range(1,8) if i&p];parity=sum(bits[i] for i in positions)%2;syndrome+=p*parity;steps.append(f's{p}=('+'+'.join(str(bits[i]) for i in positions)+f') mod 2={parity}; I={positions}')
    steps.append(f's=s₁+2s₂+4s₄={syndrome}');return steps


def cached_pages(t):
    if t.TASK_TYPE=='direct_mapped_cache':
        cache={};hits=misses=0;steps=[texts.t('mapped_cache',t.language)]
        for address in t.addrs:
            block=address//t.block_size;index=block%t.n_lines;tag=block//t.n_lines;hit=cache.get(index)==tag;hits+=hit;misses+=not hit
            steps.append(f'a={address}: b=⌊{address}/{t.block_size}⌋={block}; i={block} mod {t.n_lines}={index}; tag=⌊{block}/{t.n_lines}⌋={tag}; old={cache.get(index,"∅")}; '+('✓' if hit else '✗')+f'; H={hits}, M={misses}')
            cache[index]=tag
        return steps
    frames=[];time={};faults=0;steps=[texts.t('page_'+t.task_type,t.language)]
    for i,page in enumerate(t.refs):
        victim=None;hit=page in frames
        if not hit:
            faults+=1
            if len(frames)==t.frames_n:
                if t.task_type=='fifo':victim=frames[0]
                elif t.task_type=='lru':victim=min(frames,key=lambda p:time[p])
                else:
                    distances={p:next((j for j in range(i+1,len(t.refs)) if t.refs[j]==p),float('inf')) for p in frames};steps.append(f'i={i}: next={distances}');victim=max(frames,key=lambda p:distances[p])
                frames.remove(victim)
            frames.append(page)
        time[page]=i;steps.append(f'i={i}, p={page}: '+('✓' if hit else '✗')+f'; victim={victim if victim is not None else "∅"}; F={frames}; N={faults}')
    return checked(t,faults,steps)


def matching(t):
    if t.task_type=='is_stable':
        match=t.match; # the candidate is published in the question
        steps=[texts.t('blocking',t.language)];inverse={partner:i for i,partner in enumerate(match)}
        for proposer in range(t.n):
            for acceptor in range(t.n):
                if match[proposer]==acceptor:continue
                p=t.prefs_p[proposer].index(acceptor)<t.prefs_p[proposer].index(match[proposer]);a=t.prefs_a[acceptor].index(proposer)<t.prefs_a[acceptor].index(inverse[acceptor])
                steps.append(f'P{proposer+1},A{acceptor+1}: '+texts.t('blocking_pair',t.language,p=int(p),a=int(a),both=int(p and a)))
        return steps
    queue=deque(range(t.n));next_choice=[0]*t.n;engaged={};steps=[texts.t('matching',t.language)]
    while queue:
        p=queue.popleft();a=t.prefs_p[p][next_choice[p]];next_choice[p]+=1;old=engaged.get(a)
        if old is None:engaged[a]=p;steps.append(texts.t('proposal_accept',t.language,p=p+1,a=a+1))
        elif t.prefs_a[a].index(p)<t.prefs_a[a].index(old):engaged[a]=p;queue.append(old);steps.append(texts.t('proposal_replace',t.language,p=p+1,a=a+1,old=old+1))
        else:queue.append(p);steps.append(texts.t('proposal_reject',t.language,p=p+1,a=a+1,old=old+1))
    steps.append(', '.join(f'P{p+1}↔A{a+1}' for a,p in sorted(engaged.items())));return steps


def regex(t):
    pattern=t._pattern.replace(' ','');word=t._string;state=0;steps=[f'L={pattern}']
    if pattern=='a*b*':
        steps.append(texts.t('regex_ab',t.language));transition=lambda q,c:2 if q==2 or (q==1 and c=='a') else 1 if c=='b' else 0;accept={0,1}
    elif pattern=='(ab)*':
        steps.append(texts.t('regex_pairs',t.language));transition=lambda q,c:1 if q==0 and c=='a' else 0 if q==1 and c=='b' else 2;accept={0}
    elif pattern=='([ab][ab])*':
        steps.append(texts.t('regex_even',t.language));transition=lambda q,c:1-q;accept={0}
    elif pattern=='[ab]*aa[ab]*':
        steps.append(texts.t('regex_aa',t.language));transition=lambda q,c:2 if q==2 else q+1 if c=='a' else 0;accept={2}
    elif pattern=='a[ab]*b':
        steps.append(texts.t('regex_ends',t.language));transition=lambda q,c:3 if q==3 or (q==0 and c!='a') else 1 if c=='a' else 2;accept={2}
    elif pattern=='b*ab*ab*|b*':
        steps.append(texts.t('regex_count_a',t.language));transition=lambda q,c:min(3,q+int(c=='a'));accept={0,2}
    else:raise ValueError(('unsupported_regex_reasoning',pattern))
    for i,ch in enumerate(word,1):old=state;state=transition(state,ch) if ch in 'ab' else 3;steps.append(f'i={i}: δ(q{old},{ch})=q{state}')
    value=state in accept;steps.append(f'q{state} '+('∈' if value else '∉')+f' F={sorted(accept)}')
    if bool(t._matches)!=value:raise ValueError('regex_reasoning_result_mismatch')
    return steps


def lambda_steps(t):
    fresh=t._fresh;t._fresh=0;term=t.term;steps=[texts.t('beta',t.language),t._render(term)]
    try:
        if t.task_type=='is_normal_form':
            def find(node):
                if node[0]=='var':return None
                if node[0]=='abs':return find(node[2])
                if node[1][0]=='abs':return node
                return find(node[1]) or find(node[2])
            redex=find(term);steps.append(texts.t('redex_found',t.language,term=t._render(redex)) if redex else texts.t('no_redex',t.language));return steps
        for i in range(200):
            result,changed=t._step(term)
            if not changed:steps.append(texts.t('no_redex',t.language));return steps
            steps.append(f'{i+1}: {t._render(term)} →β {t._render(result)}');term=result
        raise ValueError('beta_reasoning_limit')
    finally:t._fresh=fresh


def countdown(t):
    tree=ast.parse(t.expr,mode='eval');steps=[]
    def evaluate(node):
        if isinstance(node,ast.Constant):return F(node.value)
        a,b=evaluate(node.left),evaluate(node.right)
        if isinstance(node.op,ast.Add):value=a+b;op='+'
        elif isinstance(node.op,ast.Sub):value=a-b;op='−'
        elif isinstance(node.op,ast.Mult):value=a*b;op='×'
        elif isinstance(node.op,ast.Div):value=a/b;op='/'
        else:raise ValueError('unsupported_countdown_operator')
        steps.append(f'({a}){op}({b})={value}');return value
    value=evaluate(tree.body);steps.append(f'{value}={t.target}');return steps


def min_assignment(t):
    n=len(t.cost);dp={0:(0,())};steps=[texts.t('assignment',t.language),'D[∅]=0']
    for mask in range(1<<n):
        if mask not in dp:continue
        value,path=dp[mask];worker=len(path)
        if worker==n:continue
        for job in range(n):
            if mask>>job&1:continue
            next_mask=mask|(1<<job);candidate=(value+t.cost[worker][job],path+(job,));old=dp.get(next_mask)
            if old is None or candidate<old:dp[next_mask]=candidate
            steps.append(f'S={mask:b}, i={worker+1}, j={job+1}: {value}+{t.cost[worker][job]}={candidate[0]}; D[{next_mask:b}]={dp[next_mask][0]}')
    cost,path=dp[(1<<n)-1];steps.append(f'π={tuple(j+1 for j in path)}; Σc={cost}');return steps


SOLVERS={'majority_element':majority,'heap_array':heap,'hamming_code':hamming,
 'direct_mapped_cache':cached_pages,'page_replacement':cached_pages,'stable_matching':matching,
 'regex_dfa':regex,'lambda_calculus':lambda_steps,'countdown_24':countdown,'min_assignment':min_assignment}
