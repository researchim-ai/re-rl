"""AliquotWalkTask — повторная сумма собственных делителей.

Собственные делители — все положительные делители, кроме самого числа.
Число шагов растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def divisor_sum(number: int) -> int:
    if number <= 1:
        return 0
    result = 1
    value = number
    factor = 2
    while factor * factor <= value:
        if value % factor == 0:
            power = 1
            power_sum = 1
            while value % factor == 0:
                value //= factor
                power *= factor
                power_sum += power
            result *= power_sum
        factor += 1 if factor == 2 else 2
    if value > 1:
        result *= 1 + value
    return result - number


def aliquot_trace(start: int, steps: int) -> List[int]:
    value = start
    trace = []
    for _ in range(steps):
        value = divisor_sum(value)
        trace.append(value)
    return trace


class AliquotWalkTask(BaseMathTask):
    TASK_TYPE = "aliquot_walk"
    TASK_TYPES = ["final", "peak"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3}, 2: {"n": 3}, 3: {"n": 4}, 4: {"n": 5},
        5: {"n": 6}, 6: {"n": 7}, 7: {"n": 8}, 8: {"n": 9},
        9: {"n": 10}, 10: {"n": 12},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.start = random.randint(2, 24)
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        key = "s0" if self.task_type == "final" else "s1"
        return texts.t(key, language, start=self.start, n=self.n)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = aliquot_trace(self.start, self.n)
        self.final = self.trace[-1]
        self.peak = max(self.trace)
        self.answer = self.final if self.task_type == 'final' else self.peak

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, value=value)
            for index, value in enumerate(self.trace, 1)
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
