# re_rl/tasks/inequality_task.py

"""
InequalityTask — задачи на неравенства.

Поддерживаемые типы:
- linear: линейные неравенства
- quadratic: квадратные неравенства
- rational: дробно-рациональные неравенства
- absolute: неравенства с модулем
- system: системы неравенств
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
import math
from typing import List, Dict, Any, Optional, Tuple, ClassVar
from dataclasses import dataclass

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES


from re_rl.tasks.solver_execution import recorded_solver


class InequalityTask(BaseMathTask):
    """Задачи на неравенства."""
    
    TASK_TYPES = [
        "linear", "quadratic", "rational", "absolute", "system"
    ]
    
    SIGNS = ["<", ">", "≤", "≥"]
    
    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"max_coef": 5, "complexity": 1},
        2: {"max_coef": 10, "complexity": 1},
        3: {"max_coef": 15, "complexity": 2},
        4: {"max_coef": 20, "complexity": 2},
        5: {"max_coef": 25, "complexity": 3},
        6: {"max_coef": 30, "complexity": 3},
        7: {"max_coef": 40, "complexity": 4},
        8: {"max_coef": 50, "complexity": 4},
        9: {"max_coef": 75, "complexity": 5},
        10: {"max_coef": 100, "complexity": 5},
    }
    
    def __init__(
        self,
        task_type: str = "linear",
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False,
        **kwargs
    ):
        self.task_type = task_type.lower()
        self.difficulty = difficulty
        self.kwargs = kwargs
        self._output_format = output_format
        self._reasoning_mode = reasoning_mode
        
        # Получаем параметры из пресета
        preset = self._interpolate_difficulty(difficulty)
        self.max_coef = kwargs.get("max_coef", preset.get("max_coef", 25))
        self.complexity = kwargs.get("complexity", preset.get("complexity", 2))
        
        # Генерируем параметры задачи
        self._generate_task_params()
        
        # Создаём описание
        self.language = language.lower()  # Fix: set before _create_problem_description
        description = self._create_problem_description()
        super().__init__(description, language, detail_level, output_format)
        self.reasoning_mode = reasoning_mode
    
    def _rand_coef(self, exclude_zero: bool = False) -> int:
        """Генерирует случайный коэффициент."""
        val = random.randint(-self.max_coef, self.max_coef)
        if exclude_zero:
            while val == 0:
                val = random.randint(-self.max_coef, self.max_coef)
        return val
    
    def _generate_task_params(self):
        """Генерирует параметры задачи."""
        self.sign = random.choice(self.SIGNS)
        
        if self.task_type == "linear":
            self.a = self._rand_coef(exclude_zero=True)
            self.b = self._rand_coef()
            self.c = self._rand_coef()
        
        elif self.task_type == "quadratic":
            self.a = self._rand_coef(exclude_zero=True)
            self.b = self._rand_coef()
            self.c = self._rand_coef()
            # Гарантируем действительные корни для интересного решения
            discriminant = self.b ** 2 - 4 * self.a * self.c
            while discriminant < 0:
                self.c = self._rand_coef()
                discriminant = self.b ** 2 - 4 * self.a * self.c
        
        elif self.task_type == "rational":
            # (ax + b) / (cx + d) > 0
            self.a = self._rand_coef(exclude_zero=True)
            self.b = self._rand_coef()
            self.c = self._rand_coef(exclude_zero=True)
            self.d = self._rand_coef()
            # Гарантируем разные корни
            while self.a * self.d == self.b * self.c:
                self.d = self._rand_coef()
        
        elif self.task_type == "absolute":
            self.a = self._rand_coef(exclude_zero=True)
            self.b = self._rand_coef()
            self.value = abs(self._rand_coef()) + 1  # Положительное значение
        
        elif self.task_type == "system":
            # Система двух линейных неравенств
            self.a1 = self._rand_coef(exclude_zero=True)
            self.b1 = self._rand_coef()
            self.c1 = self._rand_coef()
            self.sign1 = random.choice(self.SIGNS)
            
            self.a2 = self._rand_coef(exclude_zero=True)
            self.b2 = self._rand_coef()
            self.c2 = self._rand_coef()
            self.sign2 = random.choice(self.SIGNS)
    
    def _format_sign(self, sign: str) -> str:
        """Форматирует знак неравенства."""
        return sign
    
    def _format_linear_expr(self, a: int, b: int, var: str = "x") -> str:
        """Форматирует линейное выражение ax + b."""
        if a == 1:
            a_str = var
        elif a == -1:
            a_str = f"-{var}"
        else:
            a_str = f"{a}{var}"
        
        if b == 0:
            return a_str
        elif b > 0:
            return f"{a_str} + {b}"
        else:
            return f"{a_str} - {abs(b)}"
    
    def _create_problem_description(self) -> str:
        """Создаёт текст задачи."""
        templates = PROMPT_TEMPLATES.get("inequality", {}).get("problem", {})
        
        if self.task_type == "linear":
            template = templates.get("linear", {}).get(self.language, "")
            return template.format(a=self.a, b=self.b, sign=self.sign, c=self.c)
        
        elif self.task_type == "quadratic":
            template = templates.get("quadratic", {}).get(self.language, "")
            return template.format(a=self.a, b=self.b, c=self.c, sign=self.sign)
        
        elif self.task_type == "rational":
            template = templates.get("rational", {}).get(self.language, "")
            numerator = self._format_linear_expr(self.a, self.b)
            denominator = self._format_linear_expr(self.c, self.d)
            return template.format(numerator=numerator, denominator=denominator, sign=self.sign)
        
        elif self.task_type == "absolute":
            template = templates.get("absolute", {}).get(self.language, "")
            expression = self._format_linear_expr(self.a, self.b)
            return template.format(expression=expression, sign=self.sign, value=self.value)
        
        elif self.task_type == "system":
            template = templates.get("system", {}).get(self.language, "")
            ineq1 = f"{self.a1}x + {self.b1} {self.sign1} {self.c1}"
            ineq2 = f"{self.a2}x + {self.b2} {self.sign2} {self.c2}"
            return template.format(inequalities=f"{ineq1}\n{ineq2}")
        
        return ""
    
    @recorded_solver(('a', 'a1', 'a2', 'b', 'b1', 'b2', 'c', 'c1', 'c2', 'd', 'sign', 'sign1', 'sign2', 'task_type', 'value'), derived=('final_answer','_solution_set'))
    def solve(self):
        from .sign_chart import sign_chart as calculate_sign_chart, format_set
        self.solution_steps = []
        def sign_chart(*args, **kwargs):
            return calculate_sign_chart(*args, **kwargs, steps=self.solution_steps)
        if self.task_type == 'linear':
            self._solution_set = sign_chart((0,self.a,self.b-self.c),(0,1),self.sign)
        elif self.task_type == 'quadratic':
            self._solution_set = sign_chart((self.a,self.b,self.c),(0,1),self.sign)
        elif self.task_type == 'rational':
            self._solution_set = sign_chart((0,self.a,self.b),(self.c,self.d),self.sign)
        elif self.task_type == 'absolute':
            self._solution_set = sign_chart((0,self.a,self.b),(0,1),self.sign,absolute=self.value)
        elif self.task_type == 'system':
            first = sign_chart((0,self.a1,self.b1-self.c1),(0,1),self.sign1)
            second = sign_chart((0,self.a2,self.b2-self.c2),(0,1),self.sign2)
            self._solution_set = first.intersect(second)
        else:
            raise ValueError('unknown_inequality_type')
        self.final_answer = format_set(self._solution_set)
        self.solution_steps.append(self.final_answer)

    def get_task_type(self) -> str:
        return "inequality"
    
    @classmethod
    def generate_random_task(
        cls,
        task_type: str = None,
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        reasoning_mode: bool = False
    ):
        """Генерирует случайную задачу на неравенства."""
        if task_type is None:
            task_type = random.choice(cls.TASK_TYPES)
        return cls(
            task_type=task_type,
            language=language,
            detail_level=detail_level,
            difficulty=difficulty,
            reasoning_mode=reasoning_mode
        )
