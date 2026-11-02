"""Training targets contain task reasoning, not Python execution diagnostics."""
import inspect
import random
import pytest
from re_rl.dataset_generator import DatasetGenerator
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS

GENERATORS = {**ALL_TASK_GENERATORS, **ALL_VISUAL_TASK_GENERATORS}
DEBUG_PHRASES = ('Вызов _', 'Результат _recompute', 'Call _', 'Execute _', 'Return from _', 'Выполняем for ', 'Выполняем trace =', 'Выполняем fired =')

@pytest.mark.parametrize('name', sorted(GENERATORS))
@pytest.mark.parametrize('language', ['ru', 'en'])
def test_training_output_is_task_reasoning(name, language):
    random.seed(31)
    task = GENERATORS[name](language=language, difficulty=5)
    result = task.get_result()
    record = DatasetGenerator.format_sft_record(dict(result, task_type=name, difficulty=5), language)
    assert result['solution_steps']
    from re_rl.tasks.training_solutions import answer_step
    terminal={str(result['final_answer']).strip(),answer_step(task).strip()}
    assert any(step.strip() not in terminal for step in result['solution_steps'])
    assert not any(phrase in record['output'] for phrase in DEBUG_PHRASES)
    assert '_recompute' not in record['output']
    assert 'horn_trace' not in record['output']


@pytest.mark.parametrize('language', ['ru', 'en'])
def test_horn_reasoning_explains_premises_and_preserves_computed_answers(language):
    task = GENERATORS['horn_fire'](language=language, difficulty=5, task_type='fired')
    task.rules = [(1,1,2), (1,2,3), (1,3,4), (1,0,5), (5,0,6), (6,0,7)]
    task.solve()
    assert task.final_answer == '3'
    assert len(task.solution_steps) == 8
    assert '[0, 5]' in task.solution_steps[5]
    assert '[1, 2, 3, 4]' in task.solution_steps[-2]
    assert ('не срабатывает' if language == 'ru' else 'does not fire') in task.solution_steps[4]


@pytest.mark.parametrize('language', ['ru', 'en'])
@pytest.mark.parametrize('reasoning_mode', [False, True])
@pytest.mark.parametrize('include_cot', [False, True])
def test_public_record_formatters_match_dataset_exports(monkeypatch, language, reasoning_mode, include_cot):
    generator = object.__new__(DatasetGenerator)
    task_data = dict(task_type='horn_fire', difficulty=5, problem='P → Q',
                     solution_steps=['P', 'P → Q', 'Q'], final_answer='Q')
    monkeypatch.setattr(generator, 'generate_single_task', lambda **kwargs: task_data)
    kwargs = dict(task_types=['horn_fire'], num_samples=1, language=language,
                  difficulties=[5], reasoning_mode=reasoning_mode, show_progress=False)
    expected = DatasetGenerator.format_sft_record(task_data, language, include_cot, reasoning_mode)
    assert generator.generate_sft_dataset(**kwargs, include_cot=include_cot) == [expected]
    expected_grpo = DatasetGenerator.format_grpo_record(task_data, language, include_cot, reasoning_mode)
    assert generator.generate_grpo_dataset(**kwargs, include_cot_in_reference=include_cot) == [expected_grpo]
