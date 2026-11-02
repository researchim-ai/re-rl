"""BayesUpdatesTask — цепочка обновлений с целым процентом гипотезы.

Каждое свидетельство умножает шансы на целое отношение. Пара подбирается так, чтобы процент снова был целым.
Число свидетельств растёт с уровнем.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import math
import random
from typing import Any, ClassVar, Dict, List, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U


def _pick_ratio(favor: int, against: int) -> Tuple[int, int, int]:
    for _ in range(40):
        yes = random.randint(1, 4)
        no = random.randint(1, 4)
        num = favor * yes
        den = against * no
        total = num + den
        if total and (100 * num) % total == 0:
            return yes, no, (100 * num) // total
    return 1, 1, (100 * favor) // (favor + against)


class BayesUpdatesTask(BaseMathTask):
    TASK_TYPE = "bayes_updates"
    TASK_TYPES = ["percent", "increases"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 2}, 2: {"n": 2}, 3: {"n": 3}, 4: {"n": 3}, 5: {"n": 4},
        6: {"n": 5}, 7: {"n": 6}, 8: {"n": 6}, 9: {"n": 7}, 10: {"n": 8},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, start=None, updates=None, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        selected=random.choice(self.TASK_TYPES) if task_type is None else task_type
        if not isinstance(selected,str):raise ValueError("invalid_task_type")
        self.task_type=selected.lower()
        if self.task_type not in self.TASK_TYPES:raise ValueError("invalid_task_type")
        self.augment = augment
        self.n = max(2, int(p["n"]))
        self.start = random.randint(1,99) if start is None else start
        from re_rl.tasks.remaining_exact_models import integer
        if not 0<=integer(self.start)<=100:raise ValueError("invalid_prior_percentage")
        favor, against = self.start, 100 - self.start
        self.updates: List[Dict[str, int]] = []
        self.increases = 0
        for _ in range(self.n if updates is None else 0):
            old = (100 * favor) // (favor + against)
            yes, no, new = _pick_ratio(favor, against)
            num = favor * yes
            den = against * no
            if new > old:
                self.increases += 1
            divisor = math.gcd(num, den)
            favor, against = num // divisor, den // divisor
            self.updates.append({"yes": yes, "no": no, "old": old, "new": new})
        if updates is not None:
            if not isinstance(updates,(list,tuple)):raise ValueError("invalid_evidence_sequence")
            self.updates=[]
            for item in updates:
                if isinstance(item,dict):self.updates.append(dict(item))
                elif isinstance(item,(list,tuple)) and len(item)==2:self.updates.append(dict(yes=item[0],no=item[1]))
                else:raise ValueError("invalid_likelihood_pair")
        self.n=len(self.updates)
        from re_rl.tasks.remaining_exact_models import validate
        validate(self)
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        parts = [
            texts.t("s2", language, i=i, yes=item["yes"], no=item["no"])
            for i, item in enumerate(self.updates, 1)
        ]
        key = "s0" if self.task_type == "percent" else "s1"
        return texts.t(key, language, start=self.start, n=self.n, listing=" ".join(parts))

    def solve(self):
        from re_rl.tasks.remaining_exact_models import solve
        solve(self)

    def _solve_before_trace(self):self.solve()

    def verify(self,prediction):
        from re_rl.tasks.remaining_exact_models import verify
        return verify(self,prediction)

    @classmethod
    def generate_random_task(cls, language="ru", detail_level=3, difficulty=5,
                             reasoning_mode=False, augment=True, **kwargs):
        task = cls(language=language, detail_level=detail_level, difficulty=difficulty,
                   reasoning_mode=reasoning_mode, augment=augment, **kwargs)
        task.solve()
        return task
