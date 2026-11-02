"""LindleyRowTask — ожидание в очереди через отражение свободной суммы.

Ожидание равно свободной сумме минус её минимум, а регулятор равен минус этому минимуму.
Число приращений растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def lindley_trace(deltas: Sequence[int]) -> List[Tuple[int, int]]:
    free = 0
    low = 0
    trace = []
    for delta in deltas:
        free += delta
        if free < low:
            low = free
        wait = free - low
        push = -low
        if wait != free + push or wait < 0 or push < 0:
            raise RuntimeError("lindley mismatch")
        trace.append((wait, push))
    return trace


class LindleyRowTask(BaseMathTask):
    TASK_TYPE = "lindley_row"
    TASK_TYPES = ["wait", "push"]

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
        self.deltas = [random.randint(-3, 3) for _ in range(self.n)]
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _listing(self) -> str:
        return " ".join(str(delta) for delta in self.deltas)

    def _descr(self, language):
        key = "s0" if self.task_type == "wait" else "s1"
        return texts.t(key, language, n=self.n, listing=self._listing())

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = lindley_trace(self.deltas)
        self.wait = self.trace[-1][0]
        self.push = self.trace[-1][1]
        self.answer = self.wait if self.task_type == 'wait' else self.push

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, wait=wait, push=push)
            for index, (wait, push) in enumerate(self.trace, 1)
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
