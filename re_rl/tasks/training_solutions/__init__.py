"""Subject-level reasoning collected from solved public task inputs."""
from functools import lru_cache
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__, 'i18n.json')


@lru_cache(maxsize=1)
def solvers():
    from .ml import SOLVERS as ml
    from .dynamic import SOLVERS as dynamic
    from .algorithms import SOLVERS as algorithms
    from .linear import SOLVERS as linear
    from .symbolic import SOLVERS as symbolic
    from .visual import SOLVERS as visual
    from .logic import SOLVERS as logic
    from .numeric import SOLVERS as numeric
    from .processes import SOLVERS as processes
    from .statistics import SOLVERS as statistics
    from .geometry import SOLVERS as geometry
    from .advanced import SOLVERS as advanced
    from .combinatorics import SOLVERS as combinatorics
    from .analysis import SOLVERS as analysis
    from .final_models import SOLVERS as final_models
    from .sets import SOLVERS as sets
    from .remaining import SOLVERS as remaining
    from .physical_details import SOLVERS as physical_details
    return {**physical_details, **remaining, **ml, **dynamic, **algorithms, **linear, **symbolic, **visual, **logic, **numeric, **processes, **statistics, **geometry, **advanced, **combinatorics, **analysis, **final_models, **sets}


def answer_step(task):
    answer = str(task.final_answer)
    prefix = texts.common('answer_line', task.language, answer='').rstrip(' .')
    return answer if answer.startswith(prefix) else texts.common('answer_line', task.language, answer=answer)


def apply(task):
    solver = solvers().get(task.TASK_TYPE)
    if solver is None:
        return False
    steps = solver(task)
    if not steps:
        raise ValueError('empty_subject_reasoning')
    task.solution_steps = steps + [answer_step(task)]
    return True
