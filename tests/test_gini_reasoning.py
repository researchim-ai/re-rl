from fractions import Fraction
import pytest
from re_rl.tasks.ml.gini.task import GiniSplitTask, gini_gain
from re_rl.dataset_generator import DatasetGenerator

ROWS = [(0,1,0),(1,0,0),(1,1,1),(0,0,1),(1,1,1),(1,1,0),(0,0,1),(0,0,1)]

@pytest.mark.parametrize('language', ['ru', 'en'])
def test_user_example_has_full_exact_calculation(language):
    task = GiniSplitTask(task_type='gain', language=language)
    task.rows = ROWS
    task.solve()
    assert task.final_answer == '1/8'
    assert len(task.solution_steps) == 11
    parent, left, right, result = task.gini_steps
    assert parent['counts'] == (4,4) and parent['impurity'] == Fraction(1,2)
    assert left['rows'] == [2,4,7,8] and left['counts'] == (3,1)
    assert right['rows'] == [1,3,5,6] and right['counts'] == (1,3)
    for branch in (left, right):
        assert branch['impurity'] == Fraction(3,8)
        assert branch['weight'] == Fraction(1,2)
        assert branch['contribution'] == Fraction(3,16)
    text = '\n'.join(task.solution_steps)
    assert '3/16 + 3/16 = 3/8' in text
    assert '1/2 − 3/16 − 3/16 = 1/8' in text
    assert 'fB' not in text
    assert '_recompute' not in text
    record = DatasetGenerator.format_sft_record(dict(task.get_result(), difficulty=5), language)
    assert record['output'] == text
    before = task.get_result()
    task.gini_steps = ['stale']
    task.gain_a = Fraction(999)
    task.solve()
    assert task.get_result() == before

@pytest.mark.parametrize('language', ['ru', 'en'])
def test_best_feature_explains_both_splits_and_empty_branch(language):
    task = GiniSplitTask(task_type='best_feature', language=language)
    task.rows = [(0,0,0),(0,0,0),(1,1,0),(1,1,0)]
    task.solve()
    assert task.final_answer == 'A'
    assert task.gain_a == Fraction(1,2) and task.gain_b == 0
    text = '\n'.join(task.solution_steps)
    assert 'fA' in text and 'fB' in text
    assert '1/2 > 0' in text
    assert '0/0' not in text
    assert ('пуста' if language == 'ru' else 'empty') in text

@pytest.mark.parametrize('rows', [[], [(0,0,1)], [(0,1,0),(1,1,0)]])
def test_degenerate_split_has_zero_gain_without_division_by_zero(rows):
    events = []
    assert gini_gain(rows, 1, events) == 0
    assert events[-1]['empty']
    task = GiniSplitTask(task_type='gain')
    task.rows = rows
    task.solve()
    assert task.final_answer == '0'
    assert '0/0' not in '\n'.join(task.solution_steps)
