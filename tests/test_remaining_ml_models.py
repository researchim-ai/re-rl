"""Independent enumeration, probability and linear-algebra oracles for legacy ML/RL."""
from collections import Counter
from fractions import Fraction as F
import itertools
import json
import math
import random
import numpy as np
import pytest
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.registry import registry

NAMES = ['cosine_rank','gini_split','shannon_entropy','knn_classify','naive_bayes',
         'pagerank','priority_replay','ranking_auc','perceptron_update','double_q',
         'q_trajectory','sarsa_trajectory','double_q_trajectory','finite_horizon','hmm_decode']


def independent_check(name,t):
    if name=='cosine_rank':
        qa=np.dot(t.query,t.a)/(np.linalg.norm(t.query)*np.linalg.norm(t.a))
        qb=np.dot(t.query,t.b)/(np.linalg.norm(t.query)*np.linalg.norm(t.b))
        assert t.choice==('A' if qa>qb else 'B')
        assert t.dot_a==np.dot(t.query,t.a)
    elif name=='gini_split':
        # Gini is the probability that two draws (with replacement) disagree.
        def disagree(labels):
            return F(sum(a!=b for a in labels for b in labels),len(labels)**2) if labels else F(0)
        labels=[r[0] for r in t.rows]
        for feature,actual in [(1,t.gain_a),(2,t.gain_b)]:
            weighted=sum((F(len(group),len(labels))*disagree(group)
                          for value in (0,1) for group in [[r[0] for r in t.rows if r[feature]==value]]),F(0))
            assert actual==disagree(labels)-weighted
    elif name=='shannon_entropy':
        for counts,actual in [(t.counts_a,t.h_a)]+([(t.counts_b,t.h_b)] if t.task_type=='compare' else []):
            probabilities=np.array(counts,dtype=float)/sum(counts)
            assert float(actual)==pytest.approx(-sum(p*math.log2(p) for p in probabilities if p))
    elif name=='knn_classify':
        d=np.abs(np.asarray([r[:2] for r in t.train])-np.array(t.query)).sum(axis=1)
        order=np.argsort(d,kind='stable')[:t.k].tolist()
        assert t.nn==order and t.nearest_index==order[0]+1
        votes=Counter(t.train[i][2] for i in order)
        assert t.label==votes.most_common(1)[0][0]
    elif name=='naive_bayes':
        scores={}
        for label in ('A','B'):
            group=[r for r in t.rows if r[2]==label]
            scores[label]=F(len(group)+1,len(t.rows)+2)
            for feat in (0,1):
                scores[label]*=F(Counter(r[feat] for r in group)[t.query[feat]]+1,len(group)+2)
        assert t.score_a==scores['A'] and t.score_b==scores['B']
        assert t.pred==('A' if scores['A']>=scores['B'] else 'B')
        group=[r for r in t.rows if r[2]==t.cond_class]
        assert t.cond==F(Counter(r[0] for r in group)[t.cond_value]+1,len(group)+2)
    elif name=='pagerank':
        transition=np.zeros((t.n,t.n))
        for source in range(t.n):
            targets={v for u,v in t.arcs if u==source}
            for dest in targets:transition[dest,source]=1/len(targets)
        # Convergent Markov iteration, not Gaussian elimination.
        p=np.ones(t.n)/t.n
        for _ in range(150):p=.5*transition@p+.5/t.n
        assert np.allclose([float(v) for v in t.ranks],p,rtol=1e-11,atol=1e-12)
        assert sum(t.ranks)==1
        assert t.argmax==next(i+1 for i,v in enumerate(t.ranks) if v==max(t.ranks))
    elif name=='priority_replay':
        # Treat priority as the number of equally likely tickets per item.
        tickets=[i for i,p in enumerate(t.priorities) for _ in range(p)]
        assert t.probability==F(tickets.count(t.index),len(tickets))
        assert t.argmax==int(np.argmax(t.priorities))+1
    elif name=='ranking_auc':
        # Mann-Whitney rank-sum identity, rather than pair enumeration.
        order=sorted(t.items,key=lambda r:r[1]);positive=sum(label for label,score in order)
        u=sum(i for i,(label,score) in enumerate(order,1) if label)-positive*(positive+1)//2
        assert t.pairs==u and t.auc==F(u,positive*(len(order)-positive))
    elif name=='perceptron_update':
        augmented=np.array([*t.w0,t.b0],dtype=np.int64)
        for x,y,label in t.examples:
            point=np.array([x,y,1]);margin=label*np.dot(augmented,point)
            if margin<=0:augmented+=label*point
        assert t.answer==augmented.tolist()
    elif name=='double_q':
        index=int(np.argmax(t.q1))
        assert t.action==index+1 and t.target==t.reward+t.gamma*t.q2[index]
    elif name in ('q_trajectory','sarsa_trajectory','double_q_trajectory'):
        heads=2 if name=='double_q_trajectory' else 1
        table=np.full((heads,t.n_states,t.n_actions),F(0),dtype=object)
        for update in t.updates:
            state,action,reward,nxt=update[:4]
            head=update[4] if heads==2 else 0
            if name=='sarsa_trajectory':value=table[head,nxt,update[4]]
            elif heads==2:
                chosen=int(np.argmax(table[head,nxt]));value=table[1-head,nxt,chosen]
            else:value=max(table[head,nxt])
            old=table[head,state,action]
            table[head,state,action]=(1-t.alpha)*old+t.alpha*(reward+t.gamma*value)
        assert (t.tables if heads==2 else t.table)==(table.tolist() if heads==2 else table[0].tolist())
    elif name=='finite_horizon':
        # Exhaustive action strings, not dynamic programming.
        for start in range(t.n_states):
            best=None;best_action=None
            for actions in itertools.product(range(t.n_actions),repeat=t.horizon):
                state=start;value=F(0)
                for step,action in enumerate(actions):
                    value+=t.gamma**step*t.rewards[state][action];state=t.nexts[state][action]
                if best is None or value>best:best,best_action=value,actions[0]+1
            assert t.values[start]==best and t.actions[start]==best_action
    elif name=='hmm_decode':
        paths={}
        for path in itertools.product(range(t.n_states),repeat=len(t.observations)):
            value=t.start[path[0]]*t.emit[path[0]][t.observations[0]]
            for i in range(1,len(path)):
                value*=t.trans[path[i-1]][path[i]]*t.emit[path[i]][t.observations[i]]
            paths[path]=value
        assert t.likelihood==sum(paths.values())
        actual=tuple(v-1 for v in t.path)
        assert paths[actual]==max(paths.values())
        # The documented rule resolves each local predecessor tie, then final state.
        assert actual==min((p for p,v in paths.items() if v==max(paths.values())),key=lambda p:tuple(reversed(p)))


@pytest.mark.parametrize('name',NAMES)
@pytest.mark.parametrize('level',[1,5,10])
@pytest.mark.parametrize('seed',[0,17,31])
def test_independent_models(name,level,seed):
    for kind in registry[name].TASK_TYPES:
        random.seed(seed)
        task=registry[name](task_type=kind,difficulty=level,language='en',augment=False)
        task.solve();independent_check(name,task)


def test_ties_and_negative_cosines():
    for q,a,b in [([1,0],[-1,2],[-2,1]),([1,0],[0,1],[-1,1])]:
        cls=registry['cosine_rank'];t=cls();t.query,t.a,t.b=q,a,b;t.solve();independent_check('cosine_rank',t)
    t=registry['double_q']();t.q1=[4,4,3];t.q2=[-1,99,3];t.solve()
    assert t.action==1;independent_check('double_q',t)
