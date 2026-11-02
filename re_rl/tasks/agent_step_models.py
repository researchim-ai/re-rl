"""Executed arithmetic for explicitly simplified integer ML/RL teaching models."""
from re_rl.tasks.computation_trace import ExactTrace


def integer(value):
    if isinstance(value,bool) or not isinstance(value,int) or abs(value)>10**9:raise ValueError('invalid_integer_parameter')
    return value


def validate(task):
    if task.task_type not in task.TASK_TYPES:raise ValueError('invalid_task_type')
    if task.TASK_TYPE=='adam_tick':
        integer(task.start)
        if not isinstance(task.gradients,(list,tuple)) or not 1<=len(task.gradients)<=10000:raise ValueError('invalid_gradient_sequence')
        for v in task.gradients:integer(v)
    else:
        integer(task.states);integer(task.k)
        if not 1<=task.states<=512 or not 1<=task.k<=task.states:raise ValueError('invalid_state_index')
        if not isinstance(task.jumps,(list,tuple)) or not 1<=len(task.jumps)<=10000:raise ValueError('invalid_transition_sequence')
        for jump in task.jumps:
            if not isinstance(jump,(list,tuple)) or len(jump)!=4:raise ValueError('invalid_transition')
            state,action,reward,nxt=map(integer,jump)
            if not (0<=state<task.states and 0<=nxt<task.states and action in (0,1)):raise ValueError('invalid_transition_index')


def solve(task):
    validate(task);tr=ExactTrace();c=tr.calc
    if task.TASK_TYPE=='adam_tick':
        inputs=dict(start=task.start,gradients=list(task.gradients),task_type=task.task_type,model='integer_moments_floor_not_standard_adam')
        weight=task.start;moment=square=0;states=[]
        for i,grad in enumerate(task.gradients,1):
            moment=c(f'm[{i}]','floor',c(f'mean_m[{i}]','div',c(f'm+g[{i}]','add',moment,grad),2))
            square=c(f'v[{i}]','floor',c(f'mean_v[{i}]','div',c(f'v+g^2[{i}]','add',square,c(f'g^2[{i}]','square',grad)),2))
            weight=c(f'w[{i}]','sub',weight,moment);states.append((int(weight),int(moment),int(square)))
        task.trace=states;task.weight=int(weight);task.moment=int(moment)
        answer=task.weight if task.task_type=='weight' else task.moment
    else:
        inputs=dict(states=task.states,jumps=[list(v) for v in task.jumps],query=task.k,task_type=task.task_type,model='unit_step_undiscounted_critic_sign_preferences')
        values=[0]*task.states;prefs=[[0,0] for _ in range(task.states)];states=[]
        for i,(state,action,reward,nxt) in enumerate(task.jumps,1):
            target=c(f'target[{i}]','add',reward,values[nxt])
            delta=c(f'delta[{i}]','sub',target,values[state])
            increment=c(f'sign_delta[{i}]','sub',c(f'delta_positive[{i}]','lt',0,delta),c(f'delta_negative[{i}]','lt',delta,0))
            prefs[state][action]=int(c(f'pref[{i},{state},{action}]','add',prefs[state][action],increment))
            values[state]=int(c(f'V[{i},{state}]','add',values[state],delta))
            states.append((int(delta),values[state],prefs[state][0],prefs[state][1]))
        task.trace=states;task.values=values;task.prefs=prefs;task.value=values[task.k-1]
        task.action=1+int(c('prefer_action_2','lt',prefs[task.k-1][0],prefs[task.k-1][1]))
        answer=task.value if task.task_type=='value' else task.action
    task.answer=answer;tr.finish(task,answer,inputs)


def verify(task,prediction):
    from re_rl.tasks.physics.conservation_models import QUANTITY,parse_quantity
    from re_rl.tasks.math._verify_utils import extract_answer_text
    solve(task);text=extract_answer_text(prediction).strip().replace('−','-')
    if len(text)>256:return 0.0
    match=QUANTITY.fullmatch(text)
    if match is None or match.group(2).strip():return 0.0
    value=parse_quantity(text,'1')
    return float(value is not None and value==task.answer)
