"""RotNibbleTask — циклический сдвиг четырёх битов влево.

Вышедший слева бит возвращается справа. Сдвиг на 4 оставляет число прежним, поэтому сдвиги берутся от 0 до 3.
Число сдвигов растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def rot_left(value: int, shift: int) -> int:
    shift %= 4
    if shift == 0:
        return value
    return ((value << shift) | (value >> (4 - shift))) & 15


def rot_trace(start: int, shifts: Sequence[int]) -> List[Tuple[int, int]]:
    value = start
    changed = 0
    trace = []
    for shift in shifts:
        nxt = rot_left(value, shift)
        if nxt != value:
            changed += 1
        value = nxt
        trace.append((value, changed))
    return trace


class RotNibbleTask(BaseMathTask):
    TASK_TYPE = "rot_nibble"
    TASK_TYPES = ["value", "changed"]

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
        self.start = random.randint(0, 15)
        self.shifts = [random.randint(0, 3) for _ in range(self.n)]
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        shown = ", ".join(str(shift) for shift in self.shifts)
        key = "s0" if self.task_type == "value" else "s1"
        return texts.t(key, language, n=self.n, start=self.start, shifts=shown)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = rot_trace(self.start, self.shifts)
        self.value = self.trace[-1][0]
        self.changed = self.trace[-1][1]
        self.answer = self.value if self.task_type == 'value' else self.changed

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, shift=shift, value=value, changed=changed)
            for index, (shift, (value, changed)) in enumerate(zip(self.shifts, self.trace), 1)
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
