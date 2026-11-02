"""FactoradicTask — запись числа в факториальной системе.

Младшая цифра — остаток от деления на 2, затем частное делится на 3, потом на 4 и так далее.
Число позиций растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import math
import random
from typing import Any, ClassVar, Dict, List

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def factoradic_trace(number: int, places: int) -> List[int]:
    digits = []
    for index in range(1, places + 1):
        digits.append(number % (index + 1))
        number //= index + 1
    return digits


class FactoradicTask(BaseMathTask):
    TASK_TYPE = "factoradic"
    TASK_TYPES = ["digit", "sum"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3}, 2: {"n": 3}, 3: {"n": 4}, 4: {"n": 5},
        5: {"n": 6}, 6: {"n": 7}, 7: {"n": 8}, 8: {"n": 8},
        9: {"n": 9}, 10: {"n": 10},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.number = random.randint(0, math.factorial(self.n + 1) - 1)
        self._recompute_stage_1()
        self.k = random.randint(1, self.n)
        self._recompute_stage_2()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        key = "s0" if self.task_type == "digit" else "s1"
        return texts.t(key, language, number=self.number, n=self.n, k=self.k)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self._recompute_stage_1()
        self._recompute_stage_2()

    def _recompute_stage_1(self):
        self.trace = factoradic_trace(self.number, self.n)

    def _recompute_stage_2(self):
        self.digit = self.trace[self.k - 1]
        self.total = sum(self.trace)
        self.answer = self.digit if self.task_type == 'digit' else self.total

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, digit=digit)
            for index, digit in enumerate(self.trace, 1)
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
