"""DigitStreamTask — склейка десятичных записей 1, 2, 3 и дальше.

Спрашиваются длина склейки и цифра на заданном месте.
Число записанных целых растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def digit_stream(count: int) -> Tuple[str, List[int]]:
    parts = []
    lengths = []
    text = ""
    for number in range(1, count + 1):
        text += str(number)
        parts.append(text)
        lengths.append(len(text))
    return text, lengths


class DigitStreamTask(BaseMathTask):
    TASK_TYPE = "digit_stream"
    TASK_TYPES = ["length", "digit"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3}, 2: {"n": 3}, 3: {"n": 4}, 4: {"n": 6},
        5: {"n": 8}, 6: {"n": 10}, 7: {"n": 12}, 8: {"n": 14},
        9: {"n": 16}, 10: {"n": 20},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self._recompute_stage_1()
        self.k = random.randint(1, self.length)
        self._recompute_stage_2()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        key = "s0" if self.task_type == "length" else "s1"
        return texts.t(key, language, n=self.n, k=self.k)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self._recompute_stage_1()
        self._recompute_stage_2()

    def _recompute_stage_1(self):
        self.text, self.lengths = digit_stream(self.n)
        self.length = self.lengths[-1]

    def _recompute_stage_2(self):
        self.digit = int(self.text[self.k - 1])
        self.answer = self.length if self.task_type == 'length' else self.digit

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, length=length)
            for index, length in enumerate(self.lengths, 1)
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
