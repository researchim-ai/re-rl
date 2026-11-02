"""SignWalkTask — блуждание шагами +1 и -1.

Считается конечная точка и число строго положительных префиксов.
Число шагов растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def walk_signs(moves: Sequence[int]) -> List[Tuple[int, int]]:
    place = 0
    highs = 0
    trace = []
    for move in moves:
        place += move
        if place > 0:
            highs += 1
        trace.append((place, highs))
    return trace


class SignWalkTask(BaseMathTask):
    TASK_TYPE = "sign_walk"
    TASK_TYPES = ["place", "highs"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3}, 2: {"n": 3}, 3: {"n": 4}, 4: {"n": 5},
        5: {"n": 6}, 6: {"n": 8}, 7: {"n": 10}, 8: {"n": 12},
        9: {"n": 14}, 10: {"n": 16},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.moves = [random.choice((-1, 1)) for _ in range(self.n)]
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        listing = ", ".join(f"{move:+d}" for move in self.moves)
        key = "s0" if self.task_type == "place" else "s1"
        return texts.t(key, language, n=self.n, listing=listing)

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = walk_signs(self.moves)
        self.place, self.highs = self.trace[-1]
        self.answer = self.place if self.task_type == 'place' else self.highs

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, move=f"{move:+d}", place=place, highs=highs)
            for index, (move, (place, highs)) in enumerate(zip(self.moves, self.trace), 1)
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
