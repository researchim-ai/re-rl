"""Recompute evidence chains, differential rewards, Bareiss and reversible adiabats."""
from fractions import Fraction
import re
from re_rl.tasks.computation_trace import ExactTrace

MODEL_TYPES={'bayes_updates','average_reward','bareiss_det','adiab_row'}


def integer(value,limit=10**6):
    if isinstance(value,bool) or not isinstance(value,int) or abs(value)>limit:raise ValueError('invalid_integer_parameter')
    return value


def rational(value):
    if isinstance(value,bool) or not isinstance(value,(int,float,Fraction)):raise ValueError('invalid_numeric_parameter')
    try:value=Fraction(str(value))
    except (ValueError,ZeroDivisionError):raise ValueError('invalid_numeric_parameter') from None
    if max(value.numerator.bit_length(),value.denominator.bit_length())>256:raise ValueError('input_precision_out_of_range')
    return value


def validate(task):
    if task.task_type not in task.TASK_TYPES:raise ValueError('invalid_task_type')
    if task.TASK_TYPE=='average_reward':
        if not isinstance(task.rewards,(list,tuple)) or not 1<=len(task.rewards)<=10000:raise ValueError('invalid_reward_sequence')
        if not isinstance(task.values,(list,tuple)) or len(task.values)!=len(task.rewards)+1:raise ValueError('value_sequence_size_mismatch')
        for value in (*task.rewards,*task.values):integer(value)
        integer(task.t)
        if not 0<=task.t<len(task.rewards):raise ValueError('invalid_transition_index')
    elif task.TASK_TYPE=='bayes_updates':
        integer(task.start)
        if not 0<=task.start<=100:raise ValueError('invalid_prior_percentage')
        if not isinstance(task.updates,(list,tuple)) or not 1<=len(task.updates)<=256:raise ValueError('invalid_evidence_sequence')
        for item in task.updates:
            if not isinstance(item,dict) or 'yes' not in item or 'no' not in item:raise ValueError('invalid_likelihood_pair')
            if not 1<=integer(item['yes'],1000)<=1000 or not 1<=integer(item['no'],1000)<=1000:raise ValueError('invalid_likelihood_ratio')
    elif task.TASK_TYPE=='bareiss_det':
        if not isinstance(task.rows,(list,tuple)) or not 2<=len(task.rows)<=20:raise ValueError('invalid_matrix_size')
        for row in task.rows:
            if not isinstance(row,(list,tuple)) or len(row)!=len(task.rows):raise ValueError('invalid_square_matrix')
            for value in row:integer(value)
    else:
        for value in (task.pressure,task.volume,task.temperature):
            if rational(value)<=0:raise ValueError('nonpositive_gas_state')
        if not isinstance(task.steps,(list,tuple)) or not 1<=len(task.steps)<=64:raise ValueError('invalid_process_sequence')
        for step in task.steps:
            if not isinstance(step,(list,tuple)) or len(step)!=2:raise ValueError('invalid_adiabatic_step')
            kind,factor=step;integer(kind);integer(factor,1000)
            if kind not in (0,1) or not 2<=factor<=1000:raise ValueError('invalid_adiabatic_step')


def calculate(task,tr):
    validate(task);c=tr.calc;name=task.TASK_TYPE
    if name=='average_reward':
        data=dict(rewards=list(task.rewards),values=list(task.values),t=task.t,task_type=task.task_type,baseline='finite_sample_reward_mean')
        task.mean=c('R_sample_mean','div',tr.accumulate('sum_rewards',task.rewards),len(task.rewards))
        centered=c('r_t-R_sample_mean','sub',task.rewards[task.t],task.mean)
        difference=c('V_next-V_current','sub',task.values[task.t+1],task.values[task.t])
        task.delta=c('differential_TD_error','add',centered,difference)
        answer=task.mean if task.task_type=='mean' else task.delta
    elif name=='bayes_updates':
        pairs=[dict(yes=item['yes'],no=item['no']) for item in task.updates]
        data=dict(start=task.start,updates=pairs,task_type=task.task_type,independence='conditional_on_hypothesis_and_complement')
        posterior=c('prior_probability','div',task.start,100);increases=0;rows=[]
        for i,item in enumerate(pairs,1):
            old=c(f'old_percent[{i}]','mul',100,posterior)
            yes=c(f'weighted_H[{i}]','mul',posterior,item['yes'])
            no=c(f'weighted_not_H[{i}]','mul',c(f'not_H[{i}]','sub',1,posterior),item['no'])
            posterior=c(f'posterior[{i}]','div',yes,c(f'evidence_normalizer[{i}]','add',yes,no))
            new=c(f'new_percent[{i}]','mul',100,posterior)
            increases=c(f'increases[{i}]','add',increases,c(f'increased[{i}]','lt',old,new))
            rows.append(dict(**item,old=old,new=new))
        task.updates=rows;task.percent=new;task.increases=int(increases)
        task.favor=posterior.numerator;task.against=posterior.denominator-posterior.numerator
        answer=task.percent if task.task_type=='percent' else task.increases
    elif name=='bareiss_det':
        data=dict(rows=[list(row) for row in task.rows],task_type=task.task_type,pivoting='none_nonzero_proper_leading_minors_required')
        grid=[list(row) for row in task.rows];previous=1;n=len(grid);rows=[]
        for k in range(n-1):
            pivot=grid[k][k]
            if pivot==0:raise ValueError('zero_proper_leading_minor')
            for i in range(k+1,n):
                for j in range(k+1,n):
                    diagonal=c(f'k{k}:pivot*A[{i},{j}]','mul',pivot,grid[i][j])
                    cross=c(f'k{k}:A[{i},{k}]*A[{k},{j}]','mul',grid[i][k],grid[k][j])
                    numerator=c(f'k{k}:numerator[{i},{j}]','sub',diagonal,cross)
                    value=c(f'k{k}:A_new[{i},{j}]','div',numerator,previous)
                    if value.denominator!=1:raise RuntimeError('nonintegral_bareiss_division')
                    grid[i][j]=int(value)
            rows.append((pivot,grid[-1][-1]));previous=pivot
        task.trace=rows;task.det=grid[-1][-1];task.minor=rows[-1][0]
        answer=task.det if task.task_type=='det' else task.minor
    else:
        data=dict(pressure=task.pressure,volume=task.volume,temperature=task.temperature,steps=[list(s) for s in task.steps],task_type=task.task_type,gamma='5/3',state_units={'pressure':'Pa','volume':'m^3','temperature':'K'},process='reversible_quasistatic_fixed_amount_ideal_monatomic')
        pressure=rational(task.pressure);volume=rational(task.volume);temperature=rational(task.temperature)
        initial_pvt=c('initial_nR=PV/T','div',c('initial_PV','mul',pressure,volume),temperature)
        initial_tv=c('initial_T^3*V^2','mul',c('initial_T^3','mul',c('initial_T^2','square',temperature),temperature),c('initial_V^2','square',volume))
        rows=[]
        for i,(kind,factor) in enumerate(task.steps,1):
            square=c(f'k^2[{i}]','square',factor);cube=c(f'k^3[{i}]','mul',square,factor);fifth=c(f'k^5[{i}]','mul',square,cube)
            temperature=c(f'T[{i}]','div' if kind==0 else 'mul',temperature,square)
            pressure=c(f'P[{i}]','div' if kind==0 else 'mul',pressure,fifth)
            volume=c(f'V[{i}]','mul' if kind==0 else 'div',volume,cube)
            pvt=c(f'nR[{i}]','div',c(f'PV[{i}]','mul',pressure,volume),temperature)
            tv=c(f'T^3*V^2[{i}]','mul',c(f'T^3[{i}]','mul',c(f'T^2[{i}]','square',temperature),temperature),c(f'V^2[{i}]','square',volume))
            if c(f'PV/T_residual[{i}]','sub',pvt,initial_pvt)!=0 or c(f'T^3V^2_residual[{i}]','sub',tv,initial_tv)!=0:raise RuntimeError('adiabatic_invariant_failed')
            rows.append((temperature,pressure,volume))
        task.trace=rows;task.temp=temperature;task.final_pressure=pressure
        answer=temperature if task.task_type=='temp' else pressure
    task.answer=answer
    return answer,data


def solve(task):
    tr=ExactTrace();answer,data=calculate(task,tr);tr.finish(task,answer,data)


def verify(task,prediction):
    from re_rl.tasks.math._verify_utils import extract_answer_text
    from re_rl.tasks.physics.conservation_models import QUANTITY
    solve(task);text=extract_answer_text(prediction).strip().replace('−','-')
    if len(text)>4096:return 0.0
    match=QUANTITY.fullmatch(text)
    if match is None or match.group(2).strip():return 0.0
    exponents=re.findall(r'[eE]([+-]?\d+)',text)
    if any(len(e.lstrip('+-'))>4 or abs(int(e))>1000 for e in exponents):return 0.0
    try:
        parts=re.split(r'\s*/\s*',match.group(1))
        value=Fraction(parts[0]) if len(parts)==1 else Fraction(parts[0])/Fraction(parts[1])
    except (ValueError,ZeroDivisionError,OverflowError):return 0.0
    return float(value==task.answer)
