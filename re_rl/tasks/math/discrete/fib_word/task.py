"""FibWordTask — слово, построенное подстановкой Фибоначчи.

Строка 1 равна 0. Дальше каждый 0 заменяется на 01, а каждый 1 на 0.
Номер строки растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def fib_word_stats(count: int) -> List[Tuple[int, int]]:
    word = "0"
    stats = [(1, 0)]
    for _ in range(1, count):
        word = "".join("01" if symbol == "0" else "0" for symbol in word)
        stats.append((len(word), word.count("1")))
    return stats


class FibWordTask(BaseMathTask):
    TASK_TYPE = "fib_word"
    TASK_TYPES = ["length", "ones"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3}, 2: {"n": 3}, 3: {"n": 4}, 4: {"n": 5},
        5: {"n": 6}, 6: {"n": 7}, 7: {"n": 8}, 8: {"n": 9},
        9: {"n": 10}, 10: {"n": 12},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        key = "s0" if self.task_type == "length" else "s1"
        return texts.t(key, language, n=self.n)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.stats = fib_word_stats(self.n)
        self.length, self.ones = self.stats[-1]
        self.answer = self.length if self.task_type == 'length' else self.ones

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, length=length, ones=ones)
            for index, (length, ones) in enumerate(self.stats, 1)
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
