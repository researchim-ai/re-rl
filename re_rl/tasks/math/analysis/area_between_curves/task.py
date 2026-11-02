"""AreaBetweenCurvesTask — площадь фигуры между двумя кривыми на отрезке.

Верхняя кривая f строится как g + p, где p ≥ 0 на [a, b], поэтому знак разности
известен и площадь вычисляется точно: S = ∫[a,b] (f − g) dx. Числовой ответ.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Optional

import sympy as sp

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES, get_template


class AreaBetweenCurvesTask(BaseMathTask):
    """Площадь между кривыми (точный определённый интеграл)."""

    TASK_TYPE = texts.literal('literals.s0')

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"span": 2, "gdeg": 1, "kmax": 2}, 2: {"span": 2, "gdeg": 1, "kmax": 3},
        3: {"span": 3, "gdeg": 1, "kmax": 3}, 4: {"span": 3, "gdeg": 2, "kmax": 3},
        5: {"span": 4, "gdeg": 2, "kmax": 4}, 6: {"span": 4, "gdeg": 2, "kmax": 4},
        7: {"span": 5, "gdeg": 2, "kmax": 5}, 8: {"span": 5, "gdeg": 2, "kmax": 5},
        9: {"span": 6, "gdeg": 2, "kmax": 6}, 10: {"span": 7, "gdeg": 2, "kmax": 6},
    }

    def __init__(
        self,
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False,
        augment: bool = True,
        span: Optional[int] = None,
        gdeg: Optional[int] = None,
        kmax: Optional[int] = None,
        f=None,g=None,a=None,b=None,
    ):
        preset = self._interpolate_difficulty(difficulty)
        from re_rl.tasks.remaining_exact_models import integer
        self.span = integer(span if span is not None else preset.get("span",4))
        self.gdeg = integer(gdeg if gdeg is not None else preset.get("gdeg",2))
        self.kmax = integer(kmax if kmax is not None else preset.get("kmax",4))
        if not 1<=self.span<=1000 or not 0<=self.gdeg<=8 or not 1<=self.kmax<=10**6:raise ValueError("invalid_polynomial_generator_parameters")
        self.augment = augment

        self.x = sp.Symbol("x")
        supplied=(f,g,a,b)
        if any(v is not None for v in supplied):
            if not all(v is not None for v in supplied):raise ValueError("incomplete_curve_inputs")
            from .solver import polynomial
            from re_rl.tasks.physics.conservation_models import number
            self._f=polynomial(f,self.x).as_expr();self._g=polynomial(g,self.x).as_expr()
            self.a,self.b=number(a),number(b)
            if self.a>self.b:raise ValueError("reversed_interval")
        else:self._build()

        description = get_template(
            PROMPT_TEMPLATES[texts.t('s2', language)], "problem", language,
            augment=augment, f=self._fmt(self._f), g=self._fmt(self._g),
            a=self.a, b=self.b,
        )
        super().__init__(
            description=description, language=language, detail_level=detail_level,
            output_format=output_format, reasoning_mode=reasoning_mode,
        )

    def _build(self):
        x = self.x
        self.a = random.randint(-2, 1)
        self.b = self.a + random.randint(1, self.span)
        # Нижняя кривая g — произвольный многочлен.
        g = sum(random.randint(-3, 3) * x ** i for i in range(self.gdeg + 1))
        # Неотрицательная на [a,b] «надбавка» p ≥ 0.
        k = random.randint(1, self.kmax)
        p_choice = random.choice(["arch", "sq", "const"])
        if p_choice == "arch":
            p = k * (x - self.a) * (self.b - x)
        elif p_choice == "sq":
            r = random.randint(self.a, self.b)
            p = k * (x - r) ** 2 + random.randint(0, 2)
        else:
            p = sp.Integer(k)
        self._g = sp.expand(g)
        self._f = sp.expand(g + p)

    @staticmethod
    def _fmt(expr: sp.Expr) -> str:
        return sp.sstr(expr).replace("**", "^")

    def solve(self):
        from re_rl.tasks.reviewed_solvers import solve_reviewed
        solve_reviewed(self)

    def _solve_before_trace(self):self.solve()

    def verify(self,prediction):
        from .solver import verify_task
        return verify_task(self,prediction)

    @classmethod
    def generate_random_task(
        cls, language: str = "ru", detail_level: int = 3, difficulty: int = 5,
        reasoning_mode: bool = False, augment: bool = True, **kwargs,
    ) -> "AreaBetweenCurvesTask":
        task = cls(
            language=language, detail_level=detail_level, difficulty=difficulty,
            reasoning_mode=reasoning_mode, augment=augment, **kwargs,
        )
        task.solve()
        return task
