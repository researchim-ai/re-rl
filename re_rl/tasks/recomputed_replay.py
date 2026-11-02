"""Typed, non-executable serialization and constructor-free calculation replay."""
from collections import deque
from fractions import Fraction
import math


def encode(value):
    if value is None or type(value) in (int,bool,str):return value
    if type(value) is float:
        if not math.isfinite(value):raise ValueError('nonfinite_replay_input')
        return value
    if isinstance(value,Fraction):return {'kind':'fraction','numerator':str(value.numerator),'denominator':str(value.denominator)}
    if isinstance(value,complex):return {'kind':'complex','real':value.real,'imag':value.imag}
    if isinstance(value,list):return [encode(v) for v in value]
    if isinstance(value,dict):return {'kind':'dict','items':[[encode(k),encode(v)] for k,v in value.items()]}
    if isinstance(value,(tuple,set,frozenset,deque)):
        kind='tuple' if isinstance(value,tuple) else 'frozenset' if isinstance(value,frozenset) else 'set' if isinstance(value,set) else 'deque'
        values=sorted(value,key=repr) if isinstance(value,(set,frozenset)) else value
        return {'kind':kind,'items':[encode(v) for v in values]}
    raise ValueError('unsupported_replay_input_type:'+type(value).__name__)


def decode(value):
    budget=[100000]
    def visit(v,depth=0):
        budget[0]-=1
        if budget[0]<0 or depth>64:raise ValueError('replay_input_size_out_of_range')
        if v is None or type(v) in (int,bool,str):return v
        if type(v) is float:
            if not math.isfinite(v):raise ValueError('nonfinite_replay_input')
            return v
        if isinstance(v,list):return [visit(x,depth+1) for x in v]
        if not isinstance(v,dict):raise ValueError('invalid_replay_input')
        kind=v.get('kind')
        if kind=='fraction' and set(v)=={'kind','numerator','denominator'}:
            if any(not isinstance(v[k],str) or len(v[k])>4096 for k in ('numerator','denominator')):raise ValueError('replay_fraction_size_out_of_range')
            return Fraction(int(v['numerator']),int(v['denominator']))
        if kind=='complex' and set(v)=={'kind','real','imag'}:
            z=complex(visit(v['real'],depth+1),visit(v['imag'],depth+1))
            if not math.isfinite(z.real) or not math.isfinite(z.imag):raise ValueError('nonfinite_replay_input')
            return z
        if set(v)!={'kind','items'} or not isinstance(v['items'],list):raise ValueError('invalid_replay_container')
        values=[visit(x,depth+1) for x in v['items']]
        if kind=='dict':
            if any(not isinstance(row,list) or len(row)!=2 for row in values):raise ValueError('invalid_replay_mapping')
            return dict(values)
        if kind=='tuple':return tuple(values)
        if kind=='set':return set(values)
        if kind=='frozenset':return frozenset(values)
        if kind=='deque':return deque(values)
        raise ValueError('unknown_replay_kind')
    return visit(value)


def replay_calculation(name,computation_inputs,language='en'):
    """Replay model execution without constructing a random instance or reading a label."""
    from re_rl.tasks.recomputed_execution import coverage
    from re_rl.tasks.execution_trace import ExecutionTrace,snapshot
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    from re_rl.tasks.registry import registry
    spec=coverage().get(name)
    if spec is None or computation_inputs.get('replay_schema')!='typed-primitives-v1':raise ValueError('unsupported_replay_model')
    payload=computation_inputs.get('replay_inputs')
    if not isinstance(payload,dict):raise ValueError('invalid_replay_payload')
    allowed=set(spec['inputs'])
    for fields in spec.get('inputs_by_subtype',{}).values():allowed.update(fields)
    if set(payload)-allowed:raise ValueError('unexpected_replay_field')
    task=object.__new__(registry[name]);task.language=language
    for key,value in payload.items():setattr(task,key,decode(value))
    if spec.get('manual_recipe'):
        from re_rl.tasks import candidate_recomputations
    trace=ExecutionTrace();trace.watch_object(task,sorted(set(spec['derived'])-set(payload)))
    trace.call(task._recompute)
    outputs={key:snapshot(task.__dict__[key]) for key in spec['derived'] if key in task.__dict__ and key not in payload}
    return dict(algorithm_trace=trace.events,outputs=outputs)
