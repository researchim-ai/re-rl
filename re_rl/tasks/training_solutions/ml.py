"""Explicit probability, ranking and update calculations for training targets."""
from fractions import Fraction as F
from math import log2, sqrt
from . import texts


def entropy(t):
    steps = [texts.t('entropy', t.language)]
    for label, counts in [('A', t.counts_a)] + ([('B',t.counts_b)] if t.task_type=='compare' else []):
        n=sum(counts);total=F(0)
        steps.append(f'n({label}) = ' + ' + '.join(map(str,counts)) + f' = {n}')
        for i,count in enumerate(counts,1):
            if not count:
                steps.append(f'p{i} = 0; −p{i} log₂(p{i}) = 0')
                continue
            probability=F(count,n); logarithm=log2(probability)
            term=probability*F(str(-logarithm));total+=term
            steps.append(f'{label}: p{i} = {count}/{n} = {probability}; log₂({probability}) = {logarithm:g}; −p{i} log₂(p{i}) = {term}; Σ = {total}')
        steps.append(f'H({label}) = {total}')
    if t.task_type=='compare':steps.append(texts.t('choose_max',t.language, values=f'H(A)={t.h_a}, H(B)={t.h_b}', answer=t.answer_label))
    return steps


def cosine(t):
    steps=[]
    def scalar(a,b,label):
        total=0
        for i,(x,y) in enumerate(zip(a,b),1):
            total+=x*y;steps.append(f'{label}, i={i}: ({x}) × ({y}) = {x*y}; Σ = {total}')
        return total
    da=scalar(t.query,t.a,'q·A')
    if t.task_type=='dot':return steps
    db=scalar(t.query,t.b,'q·B')
    nq=scalar(t.query,t.query,'‖q‖²');na=scalar(t.a,t.a,'‖A‖²');nb=scalar(t.b,t.b,'‖B‖²')
    steps.extend([f'cos(q,A) = ({da})/√({nq} × {na}) = {da/sqrt(nq*na):.12g}',
                  f'cos(q,B) = ({db})/√({nq} × {nb}) = {db/sqrt(nq*nb):.12g}',
                  f'({da})² × {nb} = {da*da*nb}; ({db})² × {na} = {db*db*na}',
                  texts.t('cosine',t.language,answer=t.choice)])
    return steps


def bayes(t):
    steps=[texts.t('laplace',t.language)]
    if t.task_type=='conditional':
        selected=[r for r in t.rows if r[2]==t.cond_class];matches=sum(r[0]==t.cond_value for r in selected)
        return steps+[f'N({t.cond_class})={len(selected)}; N(x₁={t.cond_value},{t.cond_class})={matches}',
                      f'P(x₁={t.cond_value}|{t.cond_class})=({matches}+1)/({len(selected)}+2)={F(matches+1,len(selected)+2)}']
    scores={}
    for label in ('A','B'):
        selected=[r for r in t.rows if r[2]==label];n=len(selected);score=F(n+1,len(t.rows)+2)
        steps.append(f'P({label})=({n}+1)/({len(t.rows)}+2)={score}')
        for i,value in enumerate(t.query):
            count=sum(r[i]==value for r in selected);factor=F(count+1,n+2);score*=factor
            steps.append(f'P(x{i+1}={value}|{label})=({count}+1)/({n}+2)={factor}; P({label}) ∏ P(xⱼ|{label})={score}')
        scores[label]=score
    steps.append(texts.t('choose_max',t.language,values=str(scores),answer=t.pred))
    return steps


def confusion(t):
    counts=dict(TP=0,FP=0,FN=0,TN=0);steps=[]
    for i,(truth,pred) in enumerate(zip(t.y_true,t.y_pred),1):
        label=('TP' if truth else 'FP') if pred else ('FN' if truth else 'TN');counts[label]+=1
        steps.append(f'i={i}: y={truth}, ŷ={pred} → {label}; '+', '.join(f'{k}={v}' for k,v in counts.items()))
    tp,fp,fn=counts['TP'],counts['FP'],counts['FN']
    if t.task_type=='precision':steps.append(f'Precision=TP/(TP+FP)={tp}/({tp}+{fp})={t.answer_frac}')
    elif t.task_type=='recall':steps.append(f'Recall=TP/(TP+FN)={tp}/({tp}+{fn})={t.answer_frac}')
    elif t.task_type=='f1':steps.append(f'F1=2TP/(2TP+FP+FN)={2*tp}/({2*tp}+{fp}+{fn})={t.answer_frac}')
    return steps


def auc(t):
    steps=[texts.t('auc',t.language)];positive=[(i,s) for i,(y,s) in enumerate(t.items,1) if y];negative=[(i,s) for i,(y,s) in enumerate(t.items,1) if not y];total=F(0)
    for i,a in positive:
        for j,b in negative:
            credit=F(1) if a>b else F(1,2) if a==b else F(0);total+=credit
            steps.append(f'i⁺={i}, j⁻={j}: {a} '+('>' if a>b else '=' if a==b else '<')+f' {b} → +{credit}; Σ={total}')
    steps.append(f'AUC={total}/({len(positive)}×{len(negative)})={total/(len(positive)*len(negative))}')
    return steps


def hinge(t):
    steps=[];loss=0;errors=0
    for i,(x1,x2,label) in enumerate(t.examples,1):
        score=t.w1*x1+t.w2*x2+t.b
        steps.append(f'i={i}: s=({t.w1})×({x1})+({t.w2})×({x2})+({t.b})={score}')
        margin=score*label;value=max(0,1-margin);loss+=value;errors+=int(value>0)
        steps.append(f'i={i}: y·s=({label})×({score})={margin}; ℓ=max(0,1−({margin}))={value}; Σℓ={loss}; Σ[ℓ>0]={errors}')
    return steps


def priority(t):
    steps=[];total=0
    for i,p in enumerate(t.priorities,1):total+=p;steps.append(f'Σp[1:{i}]={total}')
    for i,p in enumerate(t.priorities,1):steps.append(f'P({i})={p}/{total}={F(p,total)}')
    if t.task_type=='argmax':steps.append(texts.t('index_tie',t.language,values=t.priorities,answer=t.argmax))
    return steps


def double_q(t):
    steps=[texts.t('double_q',t.language)];best=None;action=None
    for i,value in enumerate(t.q1,1):
        if best is None or value>best:best,action=value,i
        steps.append(f'a={i}: Q₁={value}; max Q₁={best}, a*={action}')
    steps.append(f'Q₂(a*)=Q₂({action})={t.q2[action-1]}')
    steps.append(f'y=r+γ Q₂(a*)={t.reward}+({t.gamma})×{t.q2[action-1]}={t.reward+t.gamma*t.q2[action-1]}')
    return steps


def perceptron(t):
    steps=[texts.t('perceptron',t.language)];w=list(t.w0);b=t.b0
    for i,(x1,x2,y) in enumerate(t.examples,1):
        value=w[0]*x1+w[1]*x2+b;margin=y*value
        steps.append(f'i={i}: z=({w[0]})×({x1})+({w[1]})×({x2})+({b})={value}; y·z=({y})×({value})={margin}')
        if margin<=0:
            old=w[:];old_b=b;w=[w[0]+y*x1,w[1]+y*x2];b+=y
            steps.append(f'y·z≤0: w=({old})+({y})×({[x1,x2]})={w}; b={old_b}+({y})={b}')
        else:steps.append(f'y·z>0: w={w}, b={b}')
    return steps


def pagerank(t):
    from re_rl.tasks.math.linear_algebra.linear_execution import row_reduce
    outgoing=[set() for _ in range(t.n)]
    for a,b in t.arcs:outgoing[a].add(b)
    matrix=[[F(int(i==j)) for j in range(t.n)] for i in range(t.n)];base=F(1,2*t.n);steps=[texts.t('pagerank',t.language,n=t.n)]
    for j,targets in enumerate(outgoing):
        share=F(1,2*len(targets))
        for i in sorted(targets):matrix[i][j]-=share;steps.append(f'{j+1}→{i+1}: (1/2)/{len(targets)}={share}')
    for i,row in enumerate(matrix):steps.append(' + '.join(f'({v})r{j+1}' for j,v in enumerate(row) if v)+f' = {base}')
    reduced,pivots=row_reduce([row+[base] for row in matrix],steps=steps)
    ranks=[row[-1] for row in reduced]
    steps.append(', '.join(f'r{i+1}={v}' for i,v in enumerate(ranks))+f'; Σr={sum(ranks)}')
    if t.task_type=='argmax':steps.append(texts.t('index_tie',t.language,values=list(map(str,ranks)),answer=t.argmax))
    return steps


SOLVERS={'shannon_entropy':entropy,'cosine_rank':cosine,'naive_bayes':bayes,
         'confusion_metrics':confusion,'ranking_auc':auc,'hinge_loss':hinge,
         'priority_replay':priority,'double_q':double_q,'perceptron_update':perceptron,'pagerank':pagerank}
