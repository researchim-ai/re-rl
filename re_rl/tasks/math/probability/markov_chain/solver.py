"""Exact row operations for irreducible row-stochastic finite Markov chains."""
from fractions import Fraction
import sympy as sp
import math
import re
from re_rl.tasks.physics.conservation_models import number,QUANTITY,parse_quantity
from re_rl.tasks.math._verify_utils import extract_answer_text


def matrix_values(matrix):
    try:rows=[list(row) for row in matrix.tolist()] if hasattr(matrix,'tolist') else [list(row) for row in matrix]
    except (TypeError,AttributeError):raise ValueError('invalid_transition_matrix') from None
    n=len(rows)
    if not 1<=n<=32 or any(len(row)!=n for row in rows):raise ValueError('invalid_matrix_size')
    rows=[[number(Fraction(int(value.p),int(value.q)) if isinstance(value,sp.Rational) else value) for value in row] for row in rows]
    if any(value<0 or value>1 for row in rows for value in row):raise ValueError('invalid_probability')
    if any(sum(row)!=1 for row in rows):raise ValueError('row_not_stochastic')
    for row in rows:
        denominator=1
        for value in row:
            denominator=math.lcm(denominator,value.denominator)
            if denominator.bit_length()>128:raise ValueError('matrix_precision_out_of_range')
    # Strong connectivity guarantees a unique stationary distribution; periodicity is allowed.
    for start in range(n):
        seen={start};pending=[start]
        while pending:
            i=pending.pop()
            for j in range(n):
                if rows[i][j]>0 and j not in seen:seen.add(j);pending.append(j)
        if len(seen)!=n:raise ValueError('irreducible_chain_required')
    return rows


def stationary(matrix,events):
    p=matrix_values(matrix);n=len(p)
    for i,row in enumerate(p):events.append(dict(operation='chain_row',row=i,values=[str(v) for v in row],total=str(sum(row))))
    a=[[p[j][i]-int(i==j) for j in range(n)]+[Fraction(0)] for i in range(n)]
    a[-1]=[Fraction(1)]*n+[Fraction(1)]
    events.append(dict(operation='chain_system',matrix=[[str(v) for v in row] for row in a]))
    for col in range(n):
        pivot=next((i for i in range(col,n) if a[i][col]),None)
        if pivot is None:raise ValueError('nonunique_stationary_distribution')
        events.append(dict(operation='chain_pivot',column=col,row=pivot,value=str(a[pivot][col])))
        if pivot!=col:
            a[col],a[pivot]=a[pivot],a[col]
            events.append(dict(operation='chain_swap',first=col,second=pivot))
        divisor=a[col][col];before=a[col][:];a[col]=[v/divisor for v in before]
        events.append(dict(operation='chain_scale',row=col,divisor=str(divisor),before=[str(v) for v in before],after=[str(v) for v in a[col]]))
        for i in range(n):
            if i==col:continue
            factor=a[i][col];before=a[i][:];a[i]=[v-factor*w for v,w in zip(a[i],a[col])]
            events.append(dict(operation='chain_eliminate',row=i,pivot=col,factor=str(factor),before=[str(v) for v in before],after=[str(v) for v in a[i]]))
    result=[row[-1] for row in a]
    residuals=[sum(result[j]*p[j][i] for j in range(n))-result[i] for i in range(n)]
    if any(residuals) or sum(result)!=1 or any(v<=0 for v in result):raise RuntimeError('invalid_stationary_solution')
    events.append(dict(operation='chain_check',probabilities=[str(v) for v in result],residuals=[str(v) for v in residuals],total=str(sum(result))))
    return result


def prepare_task(task,events):
    p=matrix_values(task._P);values=stationary(p,events)
    task._pi=list(values);task._pi_float=[float(v) for v in values]
    task.final_answer='π = ('+', '.join(str(v) for v in values)+')'
    return {'matrix':[[str(v) for v in row] for row in p],'convention':'row_stochastic','irreducible':True}


def verify_task(task,prediction):
    values=stationary(task._P,[]);text=extract_answer_text(prediction).strip()
    if len(text)>140000:return 0.0
    if '=' in text:
        label,_,text=text.partition('=')
        if label.strip() not in ('π','pi'):return 0.0
        text=text.strip()
    if text.startswith(('(','[')):
        if not ((text[0]=='(' and text[-1:]==')') or (text[0]=='[' and text[-1:]==']')):return 0.0
        text=text[1:-1]
    parts=text.split(',')
    if len(parts)!=len(values):return 0.0
    for part,expected in zip(parts,values):
        if len(part)>4096:return 0.0
        match=QUANTITY.fullmatch(part.strip())
        if match is None or match.group(2).strip():return 0.0
        exponents=re.findall(r'[eE]([+-]?\d+)',part)
        if any(len(e.lstrip('+-'))>4 or abs(int(e))>1000 for e in exponents):return 0.0
        try:
            parts_number=re.split(r'\s*/\s*',match.group(1))
            actual=Fraction(parts_number[0]) if len(parts_number)==1 else Fraction(parts_number[0])/Fraction(parts_number[1])
        except (ValueError,ZeroDivisionError,OverflowError):return 0.0
        if abs(actual-expected)>abs(expected)*Fraction(1,10**9):return 0.0
    return 1.0
