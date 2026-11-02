"""PriorityRunTask — по одному такту у заявки с большим приоритетом.

При равенстве приоритетов раньше идёт меньший номер. Длина каждой заявки не меньше 1.
Число заявок растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U

Job = Tuple[int, int]


def priority_order(jobs: Sequence[Job]) -> List[int]:
    left = [length for _, length in jobs]
    order = []
    while any(left):
        pick = None
        for index, (priority, _) in enumerate(jobs):
            if left[index] == 0:
                continue
            if pick is None or priority > jobs[pick][0] or (priority == jobs[pick][0] and index < pick):
                pick = index
        left[pick] -= 1
        order.append(pick + 1)
    return order


class PriorityRunTask(BaseMathTask):
    TASK_TYPE = "priority_run"
    TASK_TYPES = ["tick", "total"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3, "m": 1}, 2: {"n": 3, "m": 1}, 3: {"n": 4, "m": 1},
        4: {"n": 4, "m": 2}, 5: {"n": 5, "m": 2}, 6: {"n": 5, "m": 2},
        7: {"n": 6, "m": 2}, 8: {"n": 6, "m": 2}, 9: {"n": 7, "m": 2},
        10: {"n": 8, "m": 2},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        span = max(1, int(p["m"]))
        self.jobs = [
            (random.randint(1, 4), random.randint(1, span))
            for _ in range(self.n)
        ]
        self._recompute_stage_1()
        self.k = random.randint(1, self.total)
        self._recompute_stage_2()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        listing = "; ".join(f"{priority}, {length}" for priority, length in self.jobs)
        key = "s0" if self.task_type == "tick" else "s1"
        return texts.t(key, language, n=self.n, listing=listing, k=self.k)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self._recompute_stage_1()
        self._recompute_stage_2()

    def _recompute_stage_1(self):
        self.order = priority_order(self.jobs)
        self.total = len(self.order)

    def _recompute_stage_2(self):
        self.tick = self.order[self.k - 1]
        self.answer = self.tick if self.task_type == 'tick' else self.total

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, job=job)
            for index, job in enumerate(self.order, 1)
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
