"""BinomBuildTask — биномиальный коэффициент по одному множителю.

C(n, k) собирается как произведение (n-k+i)/i по i от 1 до k. Деление на каждом шаге целое.
Число множителей растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List

import sympy as sp

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def binom_trace(upper: int, choose: int) -> List[int]:
    value = 1
    trace = []
    for index in range(1, choose + 1):
        value = value * (upper - choose + index) // index
        trace.append(value)
    return trace


class BinomBuildTask(BaseMathTask):
    TASK_TYPE = "binom_build"
    TASK_TYPES = ["value", "mod"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3, "m": 7}, 2: {"n": 3, "m": 7}, 3: {"n": 4, "m": 7},
        4: {"n": 5, "m": 11}, 5: {"n": 6, "m": 11}, 6: {"n": 7, "m": 11},
        7: {"n": 8, "m": 13}, 8: {"n": 9, "m": 13}, 9: {"n": 10, "m": 13},
        10: {"n": 12, "m": 17},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(1, int(p["n"]))
        self.modulus = max(2, int(p["m"]))
        self.upper = self.n + random.randint(0, 4)
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        key = "s0" if self.task_type == "value" else "s1"
        return texts.t(key, language, upper=self.upper, choose=self.n, modulus=self.modulus)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = binom_trace(self.upper, self.n)
        self.value = self.trace[-1]
        self.mod = self.value % self.modulus
        assert self.value == int(sp.binomial(self.upper, self.n))
        self.answer = self.value if self.task_type == 'value' else self.mod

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
