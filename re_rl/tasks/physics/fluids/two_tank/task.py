"""TwoTankTask — два сосуда с постоянным притоком и перетоком.

Сначала левый сосуд получает приток, затем целая половина разности переходит между сосудами.
Переток считает SymPy. Число тактов растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Tuple

import sympy as sp

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def tank_trace(left: int, right: int, inlet: int, ticks: int) -> List[Tuple[int, int]]:
    first = sp.Integer(left)
    second = sp.Integer(right)
    feed = sp.Integer(inlet)
    trace = []
    for _ in range(ticks):
        first += feed
        flow = (first - second) // 2
        first -= flow
        second += flow
        trace.append((int(first), int(second)))
    return trace


class TwoTankTask(BaseMathTask):
    TASK_TYPE = "two_tank"
    TASK_TYPES = ["left", "right"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3}, 2: {"n": 3}, 3: {"n": 4}, 4: {"n": 5},
        5: {"n": 6}, 6: {"n": 7}, 7: {"n": 8}, 8: {"n": 10},
        9: {"n": 12}, 10: {"n": 14},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.left = random.randint(0, 9)
        self.right = random.randint(0, 9)
        self.inlet = random.randint(1, 4)
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        key = "s0" if self.task_type == "left" else "s1"
        return texts.t(key, language, n=self.n, left=self.left, right=self.right, inlet=self.inlet)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = tank_trace(self.left, self.right, self.inlet, self.n)
        self.final_left = self.trace[-1][0]
        self.final_right = self.trace[-1][1]
        self.answer = self.final_left if self.task_type == 'left' else self.final_right

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, left=left, right=right)
            for index, (left, right) in enumerate(self.trace, 1)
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
