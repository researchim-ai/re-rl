"""ImpulseRunTask — импульсы меняют импульс тела постоянной массы.

Каждый толчок задан как изменение скорости, импульс толчка равен ему, умноженному на массу.
Число толчков растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def impulse_trace(mass: int, kicks: Sequence[int]) -> List[Tuple[int, int, int]]:
    momentum = 0
    trace = []
    for kick in kicks:
        impulse = kick * mass
        momentum += impulse
        trace.append((impulse, momentum, momentum // mass))
    return trace


class ImpulseRunTask(BaseMathTask):
    TASK_TYPE = "impulse_run"
    TASK_TYPES = ["speed", "momentum"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3, "m": 2}, 2: {"n": 3, "m": 3}, 3: {"n": 4, "m": 3},
        4: {"n": 5, "m": 4}, 5: {"n": 6, "m": 4}, 6: {"n": 7, "m": 5},
        7: {"n": 8, "m": 5}, 8: {"n": 10, "m": 6}, 9: {"n": 12, "m": 6},
        10: {"n": 14, "m": 6},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.mass = max(1, int(p["m"]))
        self.kicks = [random.randint(-3, 4) for _ in range(self.n)]
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        listing = ", ".join(str(kick * self.mass) for kick in self.kicks)
        key = "s0" if self.task_type == "speed" else "s1"
        return texts.t(key, language, mass=self.mass, n=self.n, listing=listing)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = impulse_trace(self.mass, self.kicks)
        _, self.momentum, self.speed = self.trace[-1]
        self.answer = self.speed if self.task_type == 'speed' else self.momentum

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, impulse=impulse, momentum=momentum, speed=speed)
            for index, (impulse, momentum, speed) in enumerate(self.trace, 1)
        ]
        steps.append(texts.common("answer_line", self.language, answer=self.answer))
        self.solution_steps = steps
        self.final_answer = str(self.answer)

    def verify(self, prediction: str) -> float:
        from re_rl.tasks.recomputed_execution import verify_scalar
        self.solve()
        if self.final_answer is None:
            self.solve()
        return verify_scalar(prediction,self.answer,self.language)

    @classmethod
    def generate_random_task(cls, language="ru", detail_level=3, difficulty=5,
                             reasoning_mode=False, augment=True, **kwargs):
        task = cls(language=language, detail_level=detail_level, difficulty=difficulty,
                   reasoning_mode=reasoning_mode, augment=augment, **kwargs)
        task.solve()
        return task
