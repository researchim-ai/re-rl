"""MarkovChainTask — стационарное распределение цепи Маркова.

Матрица переходов строится строго положительной (эргодической), поэтому
стационарное распределение единственно. Вычисляется точно через sympy,
проверка числовая (сравнение вектора π).
"""

import random
from typing import Any, ClassVar, Dict, List, Optional

import sympy as sp

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES, get_template


class MarkovChainTask(BaseMathTask):
    """Найти стационарное распределение цепи Маркова (числовая проверка)."""

    TASK_TYPE = "markov_chain"

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"size": 2, "denom": 5}, 2: {"size": 2, "denom": 6}, 3: {"size": 2, "denom": 8},
        4: {"size": 2, "denom": 10}, 5: {"size": 3, "denom": 6}, 6: {"size": 3, "denom": 8},
        7: {"size": 3, "denom": 10}, 8: {"size": 3, "denom": 12}, 9: {"size": 4, "denom": 8},
        10: {"size": 4, "denom": 10},
    }

    def __init__(
        self,
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False,
        augment: bool = True,
        size: Optional[int] = None,
        denom: Optional[int] = None,
        matrix=None,
    ):
        preset = self._interpolate_difficulty(difficulty)
        from .solver import matrix_values
        selected_size = size if size is not None else preset.get("size", 3)
        if isinstance(selected_size,bool) or not isinstance(selected_size,int) or not 1<=selected_size<=32:raise ValueError("invalid_matrix_size")
        self.size = selected_size
        self.denom = denom if denom is not None else preset.get("denom", 8)
        if isinstance(self.denom,bool) or not isinstance(self.denom,int) or not 1<=self.denom<=100000:raise ValueError("invalid_weight_limit")
        self.augment = augment

        if matrix is None:self._build()
        else:
            rows=matrix_values(matrix)
            if size is not None and len(rows)!=size:raise ValueError("matrix_size_mismatch")
            self.size=len(rows);self._P=sp.Matrix(rows)
        description = get_template(
            PROMPT_TEMPLATES["markov_chain"], "problem", language,
            augment=augment, matrix=self._matrix_str(),
        )
        super().__init__(
            description=description, language=language, detail_level=detail_level,
            output_format=output_format, reasoning_mode=reasoning_mode,
        )

    def _build(self):
        n = self.size
        rows = []
        for _ in range(n):
            # Положительные веса -> строго положительная строка (эргодичность).
            weights = [random.randint(1, self.denom) for _ in range(n)]
            s = sum(weights)
            rows.append([sp.Rational(w, s) for w in weights])
        self._P = sp.Matrix(rows)

    def _matrix_str(self) -> str:
        n = self.size
        return "\n".join("[" + ", ".join(str(self._P[i, j]) for j in range(n)) + "]"
                         for i in range(n))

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
    ) -> "MarkovChainTask":
        task = cls(
            language=language, detail_level=detail_level, difficulty=difficulty,
            reasoning_mode=reasoning_mode, augment=augment, **kwargs,
        )
        task.solve()
        return task
