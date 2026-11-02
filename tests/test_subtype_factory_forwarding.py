import pytest
from re_rl.tasks.generators import generate_random_nim_game_task, generate_random_river_crossing_task

@pytest.mark.parametrize('kind', ['find_winner', 'find_move'])
def test_nim_factory_selects_requested_subtype(kind):
    task = generate_random_nim_game_task(task_type=kind, piles=[1, 2, 3], augment=False)
    assert task.task_type == kind
    assert task.piles == [1, 2, 3]
    task.solve()
    assert task.verify('<answer>' + str(task.final_answer) + '</answer>') == 1

@pytest.mark.parametrize('kind', ['classic', 'missionaries', 'jealous_husbands'])
def test_river_factory_selects_requested_subtype(kind):
    task = generate_random_river_crossing_task(task_type=kind, difficulty=5, augment=False)
    assert task.problem_type == kind
    task.solve()
    assert task.verify('<answer>' + str(task.final_answer) + '</answer>') == 1

def test_river_conflicting_aliases_rejected():
    with pytest.raises(ValueError, match='conflicting_subtype_aliases'):
        generate_random_river_crossing_task(task_type='classic', problem_type='missionaries')
