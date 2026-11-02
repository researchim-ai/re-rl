"""Explicit recording for deterministic solvers; generation stays outside the hook."""
from functools import wraps
from copy import deepcopy
from re_rl.tasks.execution_trace import ExecutionTrace


def recorded_solver(inputs, derived=(), prepare=None):
    """Declare given fields and fields that must be recreated on every solve.

    This records execution, not independent mathematical certification.
    ``prepare`` names an ordinary deterministic method, never a generator.
    """
    def decorate(function):
        @wraps(function)
        def solve(self):
            kind = getattr(self, 'task_type', getattr(self, 'subtype', None))
            selected = inputs.get(kind, inputs.get('default', ())) if isinstance(inputs, dict) else inputs
            given = {name: deepcopy(getattr(self, name)) for name in selected if hasattr(self, name)}
            for name in derived:
                if name not in given:
                    self.__dict__.pop(name, None)
            self.solution_steps = []
            self.explanation_steps = []
            self.validation_steps = []
            trace = ExecutionTrace()
            trace.watch_object(self, derived)
            if prepare is not None:
                trace.call(getattr(self, prepare))
            result = trace.call(function, self)
            from re_rl.tasks.model_input_codec import encode
            payload = {name: encode(value) for name, value in given.items()}
            options = dict(detail_level=self.detail_level, output_format=getattr(self, '_output_format', 'text'), reasoning_mode=self.reasoning_mode)
            trace.finish(self, dict(**given, replay_schema='typed-model-inputs-v2', replay_inputs=payload, render_options=options))
            return result
        solve.execution_inputs = tuple(inputs)
        solve.execution_derived = tuple(derived)
        return solve
    return decorate


def replay_solver(name, computation_inputs, language='en'):
    """Replay serialized mathematical inputs without running a random constructor."""
    import json
    from pathlib import Path
    from re_rl.tasks.model_input_codec import decode
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    from re_rl.tasks.registry import registry
    coverage = json.loads(Path(__file__).with_name('remaining_execution_coverage.json').read_text())
    spec = coverage.get(name)
    if spec is None or computation_inputs.get('replay_schema') != 'typed-model-inputs-v2':
        raise ValueError('unsupported_replay_model')
    payload = computation_inputs.get('replay_inputs')
    if not isinstance(payload, dict) or set(payload) - set(spec['inputs']):
        raise ValueError('unexpected_replay_inputs')
    task = object.__new__(registry[name])
    task.__dict__.update({key:decode(value) for key,value in payload.items()})
    options = computation_inputs.get('render_options', {})
    task.language = language
    task.detail_level = options.get('detail_level', 3)
    task.reasoning_mode = options.get('reasoning_mode', False)
    task._reasoning_mode = task.reasoning_mode
    task._output_format = options.get('output_format', 'text')
    task.output_format = task._output_format
    task.augment = False
    task.description = 'replay'
    task.solve()
    return dict(final_answer=task.final_answer, algorithm_trace=task.algorithm_trace)
