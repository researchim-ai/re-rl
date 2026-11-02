"""Reject parameter ranges that cannot produce a valid random instance."""
import pytest
import sympy as sp
from re_rl.tasks.registry import registry
import re_rl.tasks.generators

@pytest.mark.parametrize('name,kwargs', [
    ('conic_sections', {'coef':1}),
    ('gaussian_elimination', {'coef':0}),
    ('gaussian_elimination', {'size':0}),
    ('gram_schmidt', {'coef':0}),
    ('recurrence', {'root_max':0}),
    ('coordinate_geometry', {'coord':0}),
])
def test_impossible_parameter_ranges_fail_before_rejection_loops(name,kwargs):
    with pytest.raises(ValueError):
        registry[name](**kwargs)


def test_constant_symbolic_regression_is_supported():
    task=registry['symbolic_regression'](degree=0)
    task.solve()
    assert sp.degree(sp.sympify(task.final_answer)) == 0
