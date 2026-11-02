"""DelayLineTask — линия задержки на два шага.

На выход подаётся значение, пришедшее два шага назад. Пока таких значений нет, выход равен 0.
Число входных значений растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def delay_trace(values: Sequence[int], delay: int = 2) -> List[Tuple[int, int]]:
    kept: List[int] = []
    total = 0
    trace = []
    for value in values:
        kept.append(value)
        out = kept[-1 - delay] if len(kept) > delay else 0
        total += out
        trace.append((out, total))
    return trace


class DelayLineTask(BaseMathTask):
    TASK_TYPE = "delay_line"
    TASK_TYPES = ["out", "sum"]
    DELAY = 2

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.values = [random.randint(0, 6) for _ in range(self.n)]
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3}, 2: {"n": 3}, 3: {"n": 4}, 4: {"n": 5},
        5: {"n": 6}, 6: {"n": 7}, 7: {"n": 8}, 8: {"n": 10},
        9: {"n": 12}, 10: {"n": 14},
    }

    def _descr(self, language):
        shown = ", ".join(str(value) for value in self.values)
        key = "s0" if self.task_type == "out" else "s1"
        return texts.t(key, language, n=self.n, delay=self.DELAY, values=shown)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = delay_trace(self.values, self.DELAY)
        self.out = self.trace[-1][0]
        self.total = self.trace[-1][1]
        self.answer = self.out if self.task_type == 'out' else self.total

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, value=value, out=out, total=total)
            for index, (value, (out, total)) in enumerate(zip(self.values, self.trace), 1)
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
