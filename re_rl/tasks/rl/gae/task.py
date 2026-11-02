"""GaeTask — обобщённое преимущество GAE(λ).

δ_i = r_i + γ V_(i+1) - V_i.
A_t = δ_t + (γλ) δ_(t+1) + (γλ)^2 δ_(t+2) + ... до конца траектории.
Последнее V — бутстрап после финальной награды. Шаги нумеруются с 0.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from fractions import Fraction
from typing import Any, ClassVar, Dict, List

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.ml._exact import fmt_fraction, verify_fraction

_FACTORS = [Fraction(1, 1), Fraction(1, 2), Fraction(1, 4), Fraction(3, 4)]


def td_delta(rewards: List[int], values: List[int], gamma: Fraction, t: int) -> Fraction:
    return Fraction(rewards[t]) + gamma * values[t + 1] - values[t]


def gae_advantage(rewards: List[int], values: List[int], gamma: Fraction, lam: Fraction, t: int) -> Fraction:
    factor = gamma * lam
    acc = Fraction(0)
    for i in range(len(rewards) - 1, t - 1, -1):
        acc = td_delta(rewards, values, gamma, i) + factor * acc
    return acc


class GaeTask(BaseMathTask):
    TASK_TYPE = "gae_advantage"
    TASK_TYPES = ["advantage", "delta"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 2, "mag": 3}, 2: {"n": 2, "mag": 4}, 3: {"n": 3, "mag": 4},
        4: {"n": 3, "mag": 5}, 5: {"n": 3, "mag": 6}, 6: {"n": 4, "mag": 6},
        7: {"n": 4, "mag": 7}, 8: {"n": 5, "mag": 7}, 9: {"n": 5, "mag": 8},
        10: {"n": 6, "mag": 8},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.count = int(p["n"])
        self.mag = int(p["mag"])
        self.difficulty = difficulty
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        span = _FACTORS[:1 + min(3, difficulty // 3)]
        self.gamma = random.choice(span)
        self.lam = random.choice(span)
        self.rewards = [random.randint(0, self.mag) for _ in range(self.count)]
        self.values = [random.randint(0, self.mag) for _ in range(self.count + 1)]
        self.t = random.randrange(self.count)
        self._recompute()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _descr(self, language):
        rewards = ", ".join(map(str, self.rewards))
        values = ", ".join(map(str, self.values))
        rule = ((texts.t('s0', language, v0=fmt_fraction(self.gamma), v1=fmt_fraction(self.lam))))
        data = ((texts.t('s1', language, rewards=rewards, values=values)))
        if self.task_type == "advantage":
            ask = ((texts.t('s2', language, t=self.t)))
        else:
            ask = ((texts.t('s3', language, t=self.t)))
        return f"{rule} {data} {ask}"

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        self.delta = td_delta(self.rewards, self.values, self.gamma, self.t)
        self.advantage = gae_advantage(self.rewards, self.values, self.gamma, self.lam, self.t)
        self.answer = self.advantage if self.task_type == 'advantage' else self.delta

    def _solve_before_trace(self):
        factor = self.gamma * self.lam
        acc = Fraction(0)
        steps = []
        for index in range(len(self.rewards) - 1, self.t - 1, -1):
            delta = td_delta(self.rewards, self.values, self.gamma, index)
            acc = delta + factor * acc
            steps.append(texts.t(
                "s4", self.language, i=index, delta=fmt_fraction(delta), acc=fmt_fraction(acc),
            ))
        shown = fmt_fraction(self.answer)
        steps.append(texts.common("answer_line", self.language, answer=shown))
        self.solution_steps = steps
        self.final_answer = shown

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
