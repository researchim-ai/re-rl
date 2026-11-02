"""Facts, constraints, symbolic substitutions and finite game positions."""
from itertools import permutations,product
from math import isqrt
import sympy as sp
from . import texts


def truth(t):
    from re_rl.tasks.math.logic.formal_logic2_shared.base import _eval,_render
    from re_rl.tasks.boolean_execution import parse_boolean,evaluate_boolean
    steps=[texts.t('truth_assignments',t.language)];total=0
    if t.TASK_TYPE=='propositional_logic':names=sorted({v for v in ('p','q','r','s','t') if v in t._formula_str});tree=parse_boolean(t._formula_str);evaluate=lambda a:evaluate_boolean(tree,a)
    else:names=t.vars;evaluate=lambda a:_eval(t.formula,a)
    for bits in product((False,True),repeat=len(names)):
        assignment=dict(zip(names,bits));value=bool(evaluate(assignment));total+=value;steps.append(f'{dict(zip(names,map(int,bits)))}: F={int(value)}; N(F=1)={total}')
    steps.append(f'N(F=1)={total}; |Ω|={2**len(names)}')
    return steps


def constraints(t):
    seating=t.TASK_TYPE=='seating_circular';names=t.people if seating else t.names
    candidates=[(names[0],)+p for p in permutations(names[1:])] if seating else list(permutations(names));steps=[texts.t('constraint_candidates',t.language,count=len(candidates))]
    if seating:steps.append(texts.t('circular_anchor',t.language,name=names[0]))
    for clue in t.clues:
        before=len(candidates);candidates=[c for c in candidates if (t._clue_ok(clue,c) if seating else t._clue_holds(c,clue))]
        steps.append(texts.t('constraint_filter',t.language,clue=t._clue_text(clue),before=before,after=len(candidates)))
        if len(candidates)<=4:steps.extend(' → '.join(c) for c in candidates)
    if seating:
        neighbors={tuple(sorted(t._neighbors(c,t.query))) for c in candidates};steps.append(texts.t('neighbors',t.language,name=t.query,values=sorted(neighbors)))
    return steps


def state(t):
    rooms=dict(t.initial_person_rooms);locations=dict(t.initial_item_locations);steps=[texts.t('state_initial',t.language,rooms=rooms,items=locations)]
    for i,event in enumerate(t.events):
        kind,person,target=event
        if kind=='move':rooms[person]=target
        elif kind=='take':locations[target]=('person',person)
        else:locations[target]=('room',rooms[person])
        shown={item:rooms[where] if container=='person' else where for item,(container,where) in locations.items()}
        steps.append(texts.t('state_event',t.language,event=texts.t('action_'+kind,t.language,person=person,target=target,room=rooms[person]),rooms=rooms,items=shown))
    container,where=locations[t.target_item];answer=rooms[where] if container=='person' else where;steps.append(f'{t.target_item} → {answer}');return steps


def cipher(t):
    steps=[];out=[];inverse={v:k for k,v in t.key.items()} if t.subtype=='substitution' else None
    for i,ch in enumerate(t.cipher,1):
        if inverse is None:
            number=ord(ch)-ord('a');value=(number-t.shift)%26;plain=chr(ord('a')+value);steps.append(f'i={i}: {ch}→{number}; ({number}−{t.shift}) mod 26={value}→{plain}')
        else:plain=inverse[ch];steps.append(f'i={i}: {plain}→{ch} ⇒ {ch}→{plain}')
        out.append(plain)
    steps.append(''.join(out));return steps


def games(t):
    name=t.TASK_TYPE;kind=t.subtype;steps=[]
    if name=='sprague_grundy':
        limit=max(t.heaps) if kind=='winner_sum' else t.n;values=[0]*(limit+1);steps=[texts.t('mex',t.language),'g(0)=0']
        for n in range(1,limit+1):
            reachable=set()
            if kind=='kayles':
                for k in range(n):reachable.add(values[k]^values[n-1-k]);steps.append(f'n={n}, −1@{k}: g({k})⊕g({n-1-k})={values[k]^values[n-1-k]}')
                for k in range(n-1):reachable.add(values[k]^values[n-2-k]);steps.append(f'n={n}, −2@{k}: g({k})⊕g({n-2-k})={values[k]^values[n-2-k]}')
            else:
                for move in t.moves:
                    if move<=n:reachable.add(values[n-move]);steps.append(f'n={n}, −{move}: g({n-move})={values[n-move]}')
            value=0
            while value in reachable:value+=1
            values[n]=value;steps.append(f'g({n})=mex{sorted(reachable)}={value}')
        if kind=='winner_sum':
            value=0
            for h in t.heaps:old=value;value^=values[h];steps.append(f'{old}⊕g({h})={old}⊕{values[h]}={value}')
        return steps
    if kind in ('nim','misere_nim'):
        value=0
        for i,h in enumerate(t.heaps,1):old=value;value^=h;steps.append(f'i={i}: {old}⊕{h}={value}; ({old:b})₂⊕({h:b})₂=({value:b})₂')
        if kind=='misere_nim' and max(t.heaps)==1:steps.append(texts.t('misere_ones',t.language,n=len(t.heaps),parity=len(t.heaps)%2))
        else:steps.append(texts.t('nim_winner',t.language,value=value))
        return steps
    if kind in ('subtraction','subtraction_move'):
        limit=t.heap
        wins=[False]*(limit+1);steps=['W(0)=0',texts.t('winning_positions',t.language)]
        for n in range(1,limit+1):
            moves=[m for m in t.moves if m<=n];outcomes=[(m,int(wins[n-m])) for m in moves];wins[n]=any(not wins[n-m] for m in moves);steps.append(f'n={n}: (m,W(n−m))={outcomes}; W({n})={int(wins[n])}')
        return steps
    if kind=='wythoff':
        a,b=sorted((t.a,t.b));k=b-a;small=sp.floor(k*(1+sp.sqrt(5))/2);large=small+k
        return [texts.t('wythoff',t.language),f'k={b}−{a}={k}; ⌊kφ⌋={small}; ⌊kφ²⌋={large}',f'({a},{b}) '+('=' if (a,b)==(small,large) else '≠')+f' ({small},{large})']
    if kind=='chomp':return [texts.t('chomp',t.language,rows=t.rows,cols=t.cols)]
    raise ValueError(('unsupported_game',kind))


def unification(t):
    _term_str = t._render
    steps=[texts.t('unify',t.language)];equations=[(t.termA,t.termB)];substitution={}
    def resolve(term):
        if term[0]=='var' and term[1] in substitution:return resolve(substitution[term[1]])
        if term[0]=='func':return ('func',term[1],[resolve(x) for x in term[2]])
        return term
    def occurs(name,term):
        term=resolve(term)
        return term[1]==name if term[0]=='var' else any(occurs(name,a) for a in term[2]) if term[0]=='func' else False
    while equations:
        a,b=map(resolve,equations.pop());steps.append(f'{_term_str(a)} ≐ {_term_str(b)}')
        if a==b:continue
        if a[0]=='var' or b[0]=='var':
            if b[0]=='var':a,b=b,a
            if occurs(a[1],b):steps.append(texts.t('occurs_fail',t.language,name=a[1],term=_term_str(b)));return steps
            substitution[a[1]]=b;steps.append(f'{a[1]} ↦ {_term_str(b)}');continue
        if a[0]!=b[0] or a[1]!=b[1] or (a[0]=='func' and len(a[2])!=len(b[2])):
            steps.append(texts.t('symbol_conflict',t.language));return steps
        if a[0]=='func':equations.extend(zip(a[2],b[2]))
    steps.append(f'σ={ {k:_term_str(resolve(v)) for k,v in substitution.items()} }');steps.append(f'σ(A)=σ(B)={_term_str(resolve(t.termA))}');return steps


SOLVERS={'truth_table':truth,'propositional_logic':truth,'ordering_puzzle':constraints,
 'seating_circular':constraints,'state_tracking':state,'cipher_decode':cipher,
 'sprague_grundy':games,'game_theory_optimal':games,'combinatorial_games':games,'unification':unification}
