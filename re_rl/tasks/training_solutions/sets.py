"""Membership decisions and truth assignments for set and Boolean tasks."""
from itertools import product
from . import texts


def sets(t):
    kind=t.task_type;steps=[]
    if kind in ('boolean_simplify','truth_table'):
        from re_rl.tasks.boolean_execution import parse_boolean,evaluate_boolean
        expression=t.expression;tree=parse_boolean(expression);names=sorted({name for name in ('A','B','C','D') if name in expression});steps=[f'F={expression}'];true_rows=[]
        for bits in product((False,True),repeat=len(names)):
            assignment=dict(zip(names,bits));value=bool(evaluate_boolean(tree,assignment));steps.append(f'{dict(zip(names,map(int,bits)))}: F={int(value)}')
            if value:true_rows.append(tuple(map(int,bits)))
        steps.append(f'F=1: {true_rows}')
        if kind=='boolean_simplify':steps.append(texts.t('same_truth_values',t.language,expression=t.final_answer))
        return steps
    if kind in ('union','intersection','difference','symmetric_difference','complement'):
        a=set(t.set_a);b=set(t.universal) if kind=='complement' else set(t.set_b);universe=a|b;result=[];steps=[f'A={sorted(a)}; '+('U' if kind=='complement' else 'B')+f'={sorted(b)}',texts.t('membership',t.language)]
        for x in sorted(universe):
            ina,inb=x in a,x in b
            accepted=(ina or inb) if kind=='union' else (ina and inb) if kind=='intersection' else ina and not inb if kind=='difference' else ina!=inb if kind=='symmetric_difference' else inb and not ina
            if accepted:result.append(x)
            steps.append(f'x={x}: [x∈A]={int(ina)}, [x∈'+('U' if kind=='complement' else 'B')+f']={int(inb)}; '+('✓' if accepted else '✗'))
        steps.append(f'R={result}');return steps
    if kind=='cardinality':return [f'|A|={t.card_a}; |B|={t.card_b}; |A∩B|={t.card_intersection}',f'|A∪B|=|A|+|B|−|A∩B|={t.card_a}+{t.card_b}−{t.card_intersection}={t.card_a+t.card_b-t.card_intersection}']
    if kind=='power_set':
        steps=[texts.t('subset_choices',t.language)];total=1
        for i in range(t.n):total*=2;steps.append(f'i={i+1}: N=2^{i+1}={total}')
        return steps
    if kind=='cartesian_product':
        total=0
        for a in sorted(t.set_a):total+=len(t.set_b);steps.append(f'a={a}: '+str([(a,b) for b in sorted(t.set_b)])+f'; N={total}')
        return steps
    return list(t.solution_steps)


SOLVERS={'set_logic':sets}
