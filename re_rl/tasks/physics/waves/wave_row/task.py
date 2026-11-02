"""WaveRowTask — явная схема волнового уравнения на струне.

Струна отпущена из покоя: предыдущая форма совпадает с начальной. Концы закреплены в нуле.
Новый сдвиг равен левому соседу плюс правому минус предыдущий сдвиг. Сетка считается NumPy.
Число шагов растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence

import numpy as np

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def wave_ticks(initial: Sequence[int], ticks: int) -> List[List[int]]:
    current = np.array(initial, dtype=np.int64)
    previous = current.copy()
    history = []
    for _ in range(ticks):
        nxt = np.zeros_like(current)
        nxt[1:-1] = current[:-2] + current[2:] - previous[1:-1]
        previous = current
        current = nxt
        history.append([int(value) for value in current.tolist()])
    return history


class WaveRowTask(BaseMathTask):
    TASK_TYPE = "wave_row"
    TASK_TYPES = ["cell", "energy"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 2, "w": 3}, 2: {"n": 2, "w": 3}, 3: {"n": 3, "w": 4},
        4: {"n": 4, "w": 4}, 5: {"n": 5, "w": 5}, 6: {"n": 6, "w": 5},
        7: {"n": 7, "w": 6}, 8: {"n": 8, "w": 6}, 9: {"n": 10, "w": 7},
        10: {"n": 12, "w": 8},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        interior = max(1, int(p["w"]))
        self.cells = [0] + [0] * interior + [0]
        bump = random.randint(1, interior)
        self.cells[bump] = random.randint(1, 4)
        self._recompute_stage_1()
        self.k = random.randint(2, len(self.cells) - 1)
        self._recompute_stage_2()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _row(self, row: Sequence[int]) -> str:
        return " ".join(str(value) for value in row)

    def _descr(self, language):
        key = "s0" if self.task_type == "cell" else "s1"
        return texts.t(key, language, listing=self._row(self.cells), n=self.n, k=self.k)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self._recompute_stage_1()
        self._recompute_stage_2()

    def _recompute_stage_1(self):
        self.history = wave_ticks(self.cells, self.n)

    def _recompute_stage_2(self):
        self.cell = self.history[-1][self.k - 1]
        self.energy = sum((value * value for value in self.history[-1]))
        self.answer = self.cell if self.task_type == 'cell' else self.energy

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, listing=self._row(row))
            for index, row in enumerate(self.history, 1)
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
