"""Record executed solver statements, changed local state, calls and returns.

Only deterministic solver calls are traced, never random instance construction.
Snapshots are copied at execution time; events cannot change with later mutations.
The hook is thread-local and always restores any caller's profiling hook.
"""
from collections import deque
from fractions import Fraction
from functools import lru_cache
import inspect
from dataclasses import is_dataclass, fields
import json
import linecache
import io
import tokenize
from pathlib import Path
import sys
import math

from re_rl.tasks.i18n import TaskTexts

texts = TaskTexts(__file__, 'execution_trace_i18n.json')
ROOT = Path(__file__).resolve().parent
_SKIP = {'self', 'task', 'texts', 'trace'}


def snapshot(value):
    if isinstance(value, float) and not math.isfinite(value):
        return {'nonfinite': 'nan' if math.isnan(value) else 'positive_infinity' if value > 0 else 'negative_infinity'}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value,complex):
        return {'real':value.real,'imag':value.imag}
    if isinstance(value, (list, tuple, deque)):
        return [snapshot(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted((snapshot(v) for v in value), key=repr)
    if isinstance(value, dict):
        return {str(k): snapshot(v) for k, v in value.items() if k not in ('name_ru', 'name_en')}
    if type(value).__module__ == 'sympy.combinatorics.permutations':
        return {'permutation': list(value.array_form)}
    if type(value).__module__.startswith('numpy') and hasattr(value, 'tolist'):
        return snapshot(value.tolist())
    if type(value).__module__.startswith('sympy.'):
        from sympy import MatrixBase, Basic, sstr
        if isinstance(value, MatrixBase):
            return {'matrix': snapshot(value.tolist())}
        if isinstance(value, Basic):
            return {'expression': sstr(value), 'symbols': sorted(str(v) for v in value.free_symbols)}
    if is_dataclass(value) and not isinstance(value, type):
        return {'type': type(value).__name__, 'fields': {field.name: snapshot(getattr(value, field.name)) for field in fields(value)}}
    return {'type': type(value).__name__}


def display(value):
    if isinstance(value, dict):
        return '⟨' + '; '.join(str(k)+' = '+display(v) for k,v in value.items()) + '⟩'
    if isinstance(value, list):
        return '[' + ', '.join(display(v) for v in value) + ']'
    return str(value)


def translation_map(value):
    if not isinstance(value, dict):
        return False
    if 'ru' in value and 'en' in value:
        return True
    return any(translation_map(child) for child in value.values() if isinstance(child,dict))


@lru_cache(maxsize=None)
def eligible(filename):
    try:
        path = Path(filename).resolve()
        return path.is_relative_to(ROOT) and 'i18n' not in path.relative_to(ROOT).parts and path.name not in {
            'execution_trace.py', 'i18n.py', 'base_task.py', 'registry.py',
            'task_augmentation.py', 'computation_trace.py'}
    except (OSError, ValueError):
        return False


@lru_cache(maxsize=None)
def statement_source(filename, number):
    source = linecache.getline(filename, number).strip()
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                return source[:token.start[1]].rstrip()
    except (tokenize.TokenError, IndentationError):
        pass
    return source


class ExecutionTrace:
    def __init__(self):
        self.events = []
        self._next_call = 0
        self._watched_objects = {}

    def watch_object(self,obj,fields):
        """Track newly computed instance fields, never properties or unlisted data."""
        self._watched_objects[id(obj)] = (obj,tuple(fields))

    def call(self, function, *args, **kwargs):
        """Run a solver normally while observing its actual Python execution."""
        pending = {}
        calls = {}
        last = {}
        previous = sys.gettrace()

        def state(frame):
            values = {key: snapshot(value) for key, value in frame.f_locals.items()
                    if key not in _SKIP and (not callable(value) or (type(value).__module__.startswith('sympy.') and not inspect.isclass(value))) and not inspect.ismodule(value)
                    and not translation_map(value)}
            if frame.f_code.co_name=='recompute' and Path(frame.f_code.co_filename).name=='candidate_recomputations.py':
                values.pop('name',None)
            if frame.f_code.co_name == '_unit' and isinstance(frame.f_locals.get('u'), (list, tuple)):
                values.pop('u', None)
            obj=frame.f_locals.get('self')
            watched=self._watched_objects.get(id(obj))
            if watched is not None and watched[0] is obj:
                values.update({'self.'+field:snapshot(obj.__dict__[field])
                               for field in watched[1] if field in obj.__dict__})
            return values

        def flush(frame, next_line=None):
            item = pending.pop(id(frame), None)
            if item is None:
                return
            current = state(frame)
            changes = {k: v for k, v in current.items() if k not in last[id(frame)] or v != last[id(frame)][k]}
            removed = [k for k in last[id(frame)] if k not in current]
            item.update(changes=changes, removed=removed, next_line=next_line)
            self.events.append(item)
            last[id(frame)] = current

        def observer(frame, event, value):
            if not eligible(frame.f_code.co_filename) or frame.f_code.co_name in ('_show','<module>'):
                return None
            key = id(frame)
            if event == 'call':
                self._next_call += 1
                calls[key] = self._next_call
                last[key] = state(frame)
                self.events.append(dict(operation='call', call=calls[key],
                                        function=frame.f_code.co_name, inputs=last[key]))
            elif event == 'line':
                flush(frame, frame.f_lineno)
                expression=statement_source(frame.f_code.co_filename,frame.f_lineno)
                dispatcher=frame.f_code.co_name=='recompute' and Path(frame.f_code.co_filename).name=='candidate_recomputations.py'
                if dispatcher and ((expression.startswith(('if name==','elif name==','elif name in ')) and expression.endswith(':')) or expression.startswith('name=task.TASK_TYPE')):
                    return observer
                if expression.startswith('from re_rl.tasks.candidate_recomputations import '):
                    return observer
                pending[key] = dict(operation='statement', call=calls[key],
                                    function=frame.f_code.co_name,
                                    line=frame.f_lineno,
                                    expression=expression)
            elif event == 'return':
                flush(frame)
                self.events.append(dict(operation='return', call=calls[key],
                                        function=frame.f_code.co_name, result=snapshot(value)))
                calls.pop(key, None); last.pop(key, None)
            elif event == 'exception':
                # The exception is allowed to propagate normally; never manufacture an answer.
                flush(frame)
                self.events.append(dict(operation='exception', call=calls.get(key),
                                        exception=value[0].__name__))
            return observer

        try:
            sys.settrace(observer)
            return function(*args, **kwargs)
        finally:
            sys.settrace(previous)

    def finish(self, task, inputs):
        task.computation_inputs = snapshot(inputs)
        task.algorithm_trace = self.events
        from re_rl.tasks.training_solutions import apply, answer_step
        if apply(task):
            return
        authored_steps = list(getattr(task, 'solution_steps', []) or [])
        steps = []
        for event in self.events:
            op = event['operation']
            if op in ('call', 'statement', 'return', 'exception'):
                continue
            elif op in ('life_cell','elementary_cell','cellular_generation'):
                steps.append(texts.t(op, task.language, **{k:display(v) for k,v in event.items() if k != 'operation'}))
            elif op in ('arc_candidate','arc_prediction'):
                steps.append(texts.t(op,task.language,**{k:display(v) for k,v in event.items() if k != 'operation'}))
            elif op.startswith(('grid_','fleet_')):
                values = {k:display(v) for k,v in event.items() if k != 'operation'}
                if 'reason' in event: values['reason'] = texts.t('grid_reason_'+event['reason'],task.language)
                if 'axis' in event: values['axis'] = texts.t('grid_axis_'+str(event['axis']),task.language)
                steps.append(texts.t(op,task.language,**values))
            elif op == 'cage_candidates':
                for check in event['checks']:
                    values = {k:display(v) for k,v in event.items() if k not in ('operation','checks')}
                    values.update({k:display(v) for k,v in check.items()})
                    steps.append(texts.t('cage_candidate',task.language,**values))
            elif op == 'sky_candidates':
                for check in event['checks']:
                    values = {k:display(v) for k,v in event.items() if k not in ('operation','checks')}
                    values.update({k:display(v) for k,v in check.items() if k not in ('forward','backward')})
                    values['actual_forward'] = check['forward']
                    values['actual_backward'] = check['backward']
                    steps.append(texts.t('sky_candidate',task.language,**values))
            elif op.startswith(('csp_','queens_')) or op == 'kakuro_candidate':
                values = {k:display(v) for k,v in event.items() if k != 'operation'}
                if op.startswith('csp_') and 'reason' in event:
                    values['reason'] = texts.t('csp_reason_'+event['reason'],task.language)
                if op == 'csp_conflict':
                    values['details'] = display({k:v for k,v in event.items() if k not in ('operation','depth','reason')})
                steps.append(texts.t(op,task.language,**values))
            elif op.startswith(('hitori_','star_','sudoku_','nav_','river_','infer_','plan_','puzzle_','deduce_','claim_','kin_','logic_','analogy_','schedule_','sat_','proof_','opt_','code_','error_','quad_','phys_','spec_','traj_','chain_','unc_','poly_area_')):
                steps.append(texts.t(op,task.language,**{k:display(v) for k,v in event.items() if k != 'operation'}))
            elif op.startswith('game_'):
                steps.append(texts.t(op, task.language, **{k:json.dumps(v, ensure_ascii=False) for k,v in event.items() if k != 'operation'}))
            elif op == 'expression':
                if event['expression'].isidentifier():
                    continue
                steps.append(texts.t('expression', task.language, expression=event.get('calculation', event['expression']), operands=display(event['operands']), result=event['result']))
        if steps:
            task.solution_steps = steps + [answer_step(task)]
        elif authored_steps:
            answer_line = texts.common('answer_line', task.language, answer=task.final_answer)
            task.solution_steps = authored_steps[:-1] + [answer_step(task)] if authored_steps[-1] in (answer_line, str(task.final_answer)) else authored_steps + [answer_step(task)]
        else:
            raise RuntimeError('missing_training_solution_steps')
