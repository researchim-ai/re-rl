"""PriorityBitTask — первый единичный бит слева.

Слева старший приоритет. Если единиц нет, номер равен 0, а нулей слева столько, сколько битов.
Длина растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def priority_trace(bits: Sequence[int]) -> List[Tuple[int, int]]:
    index = 0
    zeros = 0
    trace = []
    for place, bit in enumerate(bits, 1):
        if index == 0:
            if bit == 0:
                zeros += 1
            else:
                index = place
        trace.append((index, zeros))
    return trace


class PriorityBitTask(BaseMathTask):
    TASK_TYPE = "priority_bit"
    TASK_TYPES = ["index", "zeros"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 4}, 2: {"n": 4}, 3: {"n": 5}, 4: {"n": 6},
        5: {"n": 8}, 6: {"n": 9}, 7: {"n": 10}, 8: {"n": 12},
        9: {"n": 14}, 10: {"n": 16},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.bits = [random.randint(0, 1) for _ in range(self.n)]
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        bits = ", ".join(str(bit) for bit in self.bits)
        key = "s0" if self.task_type == "index" else "s1"
        return texts.t(key, language, n=self.n, bits=bits)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = priority_trace(self.bits)
        self.index = self.trace[-1][0]
        self.zeros = self.trace[-1][1]
        self.answer = self.index if self.task_type == 'index' else self.zeros

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, bit=bit, found=found, zeros=zeros)
            for index, (bit, (found, zeros)) in enumerate(zip(self.bits, self.trace), 1)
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
