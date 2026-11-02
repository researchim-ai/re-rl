"""Regression for repeated solution accumulation and randomized problem rewriting."""
import inspect
import json
import random
import pytest
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS

NAMES = ['area_between_curves', 'base_conversion', 'calculus', 'conditional_probability', 'conic_sections', 'continued_fraction', 'coordinate_geometry', 'cubic', 'diophantine', 'dynamic_programming', 'expected_value', 'exponential', 'gaussian_elimination', 'generating_function', 'gram_schmidt', 'hypothesis_testing', 'least_squares', 'lhopital', 'linear', 'logarithmic', 'markov_chain', 'matrix_multiplication', 'matrix_reasoning', 'modular_inverse', 'partial_derivatives', 'partial_fractions', 'polynomial_factorization', 'prime_factorization', 'propositional_logic', 'quadratic', 'recurrence', 'regex_dfa', 'roots_of_unity', 'shoelace_area', 'shoelace_image', 'symbolic_regression', 'symbolic_simplification', 'system_linear', 'taylor_series', 'triangle_solving', 'vieta']

@pytest.mark.parametrize('name',NAMES)
@pytest.mark.parametrize('language',['ru','en'])
@pytest.mark.parametrize('difficulty',range(1,11))
def test_solve_replaces_previous_steps_without_changing_problem_or_rng(name,language,difficulty):
    generator={**ALL_TASK_GENERATORS,**ALL_VISUAL_TASK_GENERATORS}[name]
    parameters=inspect.signature(generator).parameters
    kwargs=dict(language=language,difficulty=difficulty,augment=False)
    if not any(p.kind==inspect.Parameter.VAR_KEYWORD for p in parameters.values()):
        kwargs={k:v for k,v in kwargs.items() if k in parameters}
    random.seed(31);task=generator(**kwargs)
    expected=json.dumps(task.get_result(),sort_keys=True)
    state=random.getstate()
    task.solve()
    assert random.getstate()==state
    assert json.dumps(task.get_result(),sort_keys=True)==expected
    assert task.verify('<answer>'+str(task.final_answer)+'</answer>')==1
