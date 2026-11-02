import pytest
from re_rl.tasks.math.applied.arithmetic.task import ArithmeticTask

@pytest.mark.parametrize('expression,expected', [('2^3',8),('2^3^2',512),('-2^2',-4),('√(81) + 2 × 3',15),('abs(-3)+pow(2,4)',19),('7 ÷ 2',3.5)])
def test_explicit_arithmetic_matches_printed_notation(expression,expected):
    task = ArithmeticTask(expression=expression, augment=False)
    task.solve()
    assert task.answer == expected
    assert task.algorithm_trace
