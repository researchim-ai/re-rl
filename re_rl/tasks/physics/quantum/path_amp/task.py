"""PathAmpTask — сумма амплитуд путей и квадрат этой суммы.

Вероятность в выбранных единицах равна квадрату полной амплитуды, а не сумме квадратов.
Число путей растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def amp_trace(signs: Sequence[int]) -> List[Tuple[int, int]]:
    total = 0
    trace = []
    for sign in signs:
        total += sign
        trace.append((total, total * total))
    return trace


class PathAmpTask(BaseMathTask):
    TASK_TYPE = "path_amp"
    TASK_TYPES = ["amplitude", "chance"]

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
        self.signs = [random.choice((-1, 1)) for _ in range(self.n)]
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _listing(self) -> str:
        return " ".join(str(sign) for sign in self.signs)

    def _descr(self, language):
        key = "s0" if self.task_type == "amplitude" else "s1"
        return texts.t(key, language, n=self.n, listing=self._listing())

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.trace = amp_trace(self.signs)
        self.amplitude = self.trace[-1][0]
        self.chance = self.trace[-1][1]
        self.answer = self.amplitude if self.task_type == 'amplitude' else self.chance

    def _solve_before_trace(self):
        steps = [
            texts.t("s2", self.language, i=index, amplitude=amplitude, chance=chance)
            for index, (amplitude, chance) in enumerate(self.trace, 1)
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
