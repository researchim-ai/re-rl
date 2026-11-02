from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)

# re_rl/tasks/system_linear_task.py

import random
import numpy as np
from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES, get_template
from typing import Dict, Any, ClassVar, Optional, List

from re_rl.tasks.solver_execution import recorded_solver


class SystemLinearTask(BaseMathTask):
    """
    Решает систему линейных уравнений методом Крамера.
    
    Параметры сложности:
      - difficulty 1-3: система 2x2
      - difficulty 4-6: система 3x3
      - difficulty 7-8: система 4x4
      - difficulty 9-10: система 5x5
      
    detail_level определяет количество шагов решения.
    """
    
    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"size": 2, "max_coef": 5},
        2: {"size": 2, "max_coef": 10},
        3: {"size": 2, "max_coef": 10},
        4: {"size": 3, "max_coef": 5},
        5: {"size": 3, "max_coef": 10},
        6: {"size": 3, "max_coef": 10},
        7: {"size": 4, "max_coef": 5},
        8: {"size": 4, "max_coef": 10},
        9: {"size": 5, "max_coef": 5},
        10: {"size": 5, "max_coef": 10},
    }
    
    def __init__(
        self, 
        matrix: Optional[List[List[float]]] = None, 
        language: str = "ru", 
        detail_level: int = 3,
        difficulty: int = None,
        size: int = 2,
        max_coef: int = 10,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False
    ):
        self._output_format = output_format
        self._reasoning_mode = reasoning_mode
        
        # Если указан difficulty, берём параметры из пресета
        if difficulty is not None:
            preset = self._interpolate_difficulty(difficulty)
            size = preset.get("size", size)
            max_coef = preset.get("max_coef", max_coef)
        
        # Генерируем матрицу, если не задана
        if matrix is None:
            matrix = self._generate_matrix(size, max_coef)
        
        self.matrix = np.array(matrix, dtype=float)
        self.difficulty = difficulty
        self.detail_level = detail_level
        self.language = language.lower()  # Fix: set before _create_problem_description
        description = self._create_problem_description(language)
        super().__init__(description, language, detail_level, output_format)
        self.reasoning_mode = reasoning_mode
    
    @staticmethod
    def _generate_matrix(size: int, max_coef: int) -> List[List[float]]:
        """Генерирует систему с единственным решением."""
        max_attempts = 100
        
        for _ in range(max_attempts):
            # Генерируем решение
            x = [random.randint(-max_coef, max_coef) for _ in range(size)]
            
            # Генерируем коэффициенты A
            A = [[random.randint(-max_coef, max_coef) for _ in range(size)] for _ in range(size)]
            
            # Проверяем определитель
            A_np = np.array(A, dtype=float)
            det = np.linalg.det(A_np)
            
            if abs(det) > 0.1:  # Система имеет единственное решение
                # Вычисляем правую часть b = A * x
                matrix = []
                for i in range(size):
                    b_i = sum(A[i][j] * x[j] for j in range(size))
                    row = A[i] + [b_i]
                    matrix.append(row)
                return matrix
        
        # Fallback: простая система
        return [[1, 0, 1], [0, 1, 2]] if size == 2 else [[1, 0, 0, 1], [0, 1, 0, 2], [0, 0, 1, 3]]

    def _create_problem_description(self, language: str):
        n = self.matrix.shape[0]
        variables = [f"x{i+1}" for i in range(n)]
        equations = []
        for row in self.matrix:
            terms = []
            for i in range(n):
                coeff = row[i]
                var = variables[i]
                sign = ("-" if coeff < 0 else "") if i == 0 else (" + " if coeff >= 0 else " - ")
                coeff_abs = abs(coeff)
                term = f"{'' if coeff_abs==1 else coeff_abs}{var}"
                terms.append(sign + term)
            eq = "".join(terms) + f" = {row[-1]}"
            equations.append(eq)
        joined = "\n".join(equations)
        return get_template(
            PROMPT_TEMPLATES["system_linear"],
            "problem",
            language.lower(),
            augment=getattr(self, "augment", True),
            equations=joined,
        )

    @recorded_solver(('matrix',), derived=('final_answer',))
    def solve(self):
        from re_rl.tasks.math.linear_algebra.linear_execution import row_reduce
        rows = self.matrix.tolist()
        n = len(rows)
        if not n or any(len(row) != n+1 for row in rows):
            raise ValueError('square_augmented_system_required')
        self.solution_steps = []
        reduced, pivots = row_reduce(rows, steps=self.solution_steps)
        inconsistent = any(not any(row[:-1]) and row[-1] for row in reduced)
        if inconsistent:
            self.final_answer = texts.t('inconsistent_system', self.language)
        elif len([p for p in pivots if p < n]) < n:
            self.final_answer = texts.t('underdetermined_system', self.language)
        else:
            solution = [row[-1] for row in reduced]
            self.final_answer = ', '.join(f'x{i+1} = {float(value):.2f}' for i,value in enumerate(solution))

        self.solution_steps.append(self.final_answer)

    def get_task_type(self):
        return "system_linear"
