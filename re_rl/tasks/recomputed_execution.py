"""Run extracted deterministic pipelines from published inputs, recording execution.

This repairs execution provenance; it does not certify the numerical model. The
separate reviewed inventory remains the authority for independent regression
coverage. Input copies isolate deterministic algorithms that mutate arguments.
"""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
from re_rl.tasks.execution_trace import ExecutionTrace,snapshot


@lru_cache(maxsize=1)
def coverage():
    return json.loads(Path(__file__).with_name('recomputed_coverage.json').read_text())


def solve(task):
    spec=coverage()[task.TASK_TYPE]
    if spec.get('manual_recipe'):
        # Import setup is not part of a numerical experiment or its trace.
        from re_rl.tasks import candidate_recomputations
    kind=getattr(task,'task_type',getattr(task,'subtype',None))
    fields=spec.get('inputs_by_subtype',{}).get(kind,spec['inputs'])
    fields=[field for field in fields if hasattr(task,field)]
    inputs={field:deepcopy(getattr(task,field)) for field in fields}
    for field,columns in spec.get('projections',{}).items():
        if field in inputs:
            inputs[field]=[{key:row[key] for key in columns} if isinstance(row,dict) else tuple(row[i] for i in columns)
                           for row in inputs[field]]
    original={field:(field in task.__dict__,getattr(task,field)) for field in fields}
    derived=set(spec['derived'])-set(fields)
    previous_outputs={field:task.__dict__[field] for field in derived if field in task.__dict__}
    trace=ExecutionTrace()
    trace.watch_object(task,sorted(derived))
    try:
        for field,value in inputs.items():setattr(task,field,deepcopy(value))
        for field in derived:task.__dict__.pop(field,None)
        trace.call(task._recompute)
        task.solution_steps = []
        task._solve_before_trace()
    except BaseException:
        for field in derived:task.__dict__.pop(field,None)
        task.__dict__.update(previous_outputs)
        raise
    finally:
        for field,(was_instance,value) in original.items():
            if was_instance:setattr(task,field,value)
            elif field in task.__dict__:delattr(task,field)
    if not trace.events:raise RuntimeError('empty_recomputed_execution')
    from re_rl.tasks.recomputed_replay import encode
    trace.finish(task,dict(execution='recomputed_from_published_inputs',independently_certified=False,
                           replay_schema='typed-primitives-v1',
                           replay_inputs={key:encode(value) for key,value in inputs.items()},
                           **{key:snapshot(value) for key,value in inputs.items()}))


def verify_scalar(prediction,expected,language='en'):
    """Grade a complete scalar answer, not the last integer in contradictory text."""
    import re
    from fractions import Fraction
    from re_rl.tasks.math._verify_utils import extract_answer_text
    from re_rl.tasks.physics.conservation_models import QUANTITY
    from re_rl.tasks.i18n import common_text
    text=extract_answer_text(prediction).strip().replace('−','-')
    prefix=common_text('inline.answer_prefix',language,augment=False)
    if text.casefold().startswith(prefix.casefold()):text=text[len(prefix):].strip()
    if len(text)>4096:return 0.0
    match=QUANTITY.fullmatch(text)
    if match is None or match.group(2).strip():return 0.0
    exponents=re.findall(r'[eE]([+-]?\d+)',text)
    if any(len(v.lstrip('+-'))>5 or abs(int(v))>10000 for v in exponents):return 0.0
    try:
        parts=re.split(r'\s*/\s*',match.group(1))
        value=Fraction(parts[0]) if len(parts)==1 else Fraction(parts[0])/Fraction(parts[1])
        reference=Fraction(str(expected))
    except (ValueError,ZeroDivisionError,OverflowError):return 0.0
    return float(value==reference)
