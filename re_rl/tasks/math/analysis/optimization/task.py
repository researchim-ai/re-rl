# re_rl/tasks/optimization_task.py

"""
OptimizationTask — задачи на оптимизацию.

Поддерживаемые типы:
- find_extremum: поиск экстремумов функции
- max_min_interval: max/min на отрезке
- linear_programming: линейное программирование
- word_problem: текстовые задачи на оптимизацию
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
import math
import sympy as sp
from typing import List, Dict, Any, ClassVar, Tuple, Optional
from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES


from re_rl.tasks.solver_execution import recorded_solver


class OptimizationTask(BaseMathTask):
    """Генератор задач на оптимизацию."""
    
    TASK_TYPES = [
        "find_extremum", texts.literal('literals.s0'), "linear_programming"
    ]
    
    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"degree": 2, "max_coef": 5, "lp_vars": 2, "lp_constraints": 2},
        2: {"degree": 2, "max_coef": 10, "lp_vars": 2, "lp_constraints": 2},
        3: {"degree": 3, "max_coef": 10, "lp_vars": 2, "lp_constraints": 3},
        4: {"degree": 3, "max_coef": 15, "lp_vars": 2, "lp_constraints": 3},
        5: {"degree": 3, "max_coef": 15, "lp_vars": 2, "lp_constraints": 3},
        6: {"degree": 4, "max_coef": 20, "lp_vars": 2, "lp_constraints": 4},
        7: {"degree": 4, "max_coef": 20, "lp_vars": 2, "lp_constraints": 4},
        8: {"degree": 4, "max_coef": 25, "lp_vars": 3, "lp_constraints": 4},
        9: {"degree": 5, "max_coef": 25, "lp_vars": 3, "lp_constraints": 5},
        10: {"degree": 5, "max_coef": 30, "lp_vars": 3, "lp_constraints": 5},
    }
    
    def __init__(
        self,
        task_type: str = "find_extremum",
        coefficients: List[float] = None,
        interval: Tuple[float, float] = None,
        lp_objective: List[float] = None,
        lp_constraints: List[Tuple[List[float], float]] = None,
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False,
        **kwargs
    ):
        self.task_type = task_type.lower()
        self.difficulty = difficulty
        self._output_format = output_format
        self._reasoning_mode = reasoning_mode
        
        # Получаем параметры сложности
        preset = self._interpolate_difficulty(difficulty)
        self.degree = preset.get("degree", 3)
        self.max_coef = preset.get("max_coef", 15)
        self.lp_vars = preset.get("lp_vars", 2)
        self.lp_constraints_count = preset.get("lp_constraints", 3)
        
        # Генерируем данные
        self.coefficients = coefficients if coefficients else self._generate_poly_coefficients()
        self.interval = interval if interval else self._generate_interval()
        
        # Для линейного программирования
        self.lp_objective = lp_objective
        self.lp_constraints = lp_constraints
        if lp_objective is not None:
            self.lp_vars = len(lp_objective)
        if self.task_type == "linear_programming":
            self._generate_lp_problem()
        
        self.language = language.lower()  # Fix: set before _create_problem_description
        description = self._create_problem_description()
        super().__init__(description, language, detail_level, output_format)
        self.reasoning_mode = reasoning_mode
    
    def _generate_poly_coefficients(self) -> List[float]:
        """Генерирует коэффициенты многочлена с хорошими экстремумами."""
        if self.degree == 2:
            # ax² + bx + c с вершиной в разумной точке
            a = random.choice([-1, 1]) * random.randint(1, 3)
            vertex_x = random.randint(-5, 5)
            vertex_y = random.randint(-10, 10)
            b = -2 * a * vertex_x
            c = a * vertex_x ** 2 + vertex_y
            return [a, b, c]
        else:
            # Для кубических и выше - простые коэффициенты
            coeffs = [random.randint(-self.max_coef, self.max_coef) for _ in range(self.degree + 1)]
            if coeffs[0] == 0:
                coeffs[0] = random.choice([-1, 1])
            return coeffs
    
    def _generate_interval(self) -> Tuple[float, float]:
        """Генерирует интервал."""
        a = random.randint(-5, 0)
        b = random.randint(a + 2, a + 8)
        return (a, b)
    
    def _generate_lp_problem(self):
        """Генерирует задачу линейного программирования."""
        if self.lp_objective is None:
            self.lp_objective = [random.randint(1, 10) for _ in range(self.lp_vars)]
        
        if self.lp_constraints is None:
            self.lp_constraints = []
            for _ in range(self.lp_constraints_count):
                coeffs = [random.randint(1, 5) for _ in range(self.lp_vars)]
                rhs = random.randint(10, 30)
                self.lp_constraints.append((coeffs, rhs))
            
            # Добавляем x >= 0, y >= 0 неявно
    
    def _poly_to_str(self, coeffs: List[float]) -> str:
        """Преобразует коэффициенты в строку."""
        terms = []
        n = len(coeffs) - 1
        
        for i, coef in enumerate(coeffs):
            if coef == 0:
                continue
            
            power = n - i
            
            if i == 0:
                sign = "" if coef > 0 else "-"
            else:
                sign = " + " if coef > 0 else " - "
            
            abs_coef = abs(coef)
            
            if power == 0:
                term = f"{abs_coef}"
            elif power == 1:
                term = f"{abs_coef}x" if abs_coef != 1 else "x"
            else:
                term = f"{abs_coef}x^{power}" if abs_coef != 1 else f"x^{power}"
            
            terms.append(f"{sign}{term}")
        
        return "".join(terms) if terms else "0"
    
    def _poly_to_latex(self, coeffs: List[float]) -> str:
        """Преобразует коэффициенты в LaTeX строку."""
        x = sp.Symbol('x')
        n = len(coeffs) - 1
        poly = sum(c * x**(n-i) for i, c in enumerate(coeffs))
        return sp.latex(poly)
    
    def _create_problem_description(self) -> str:
        """Создаёт текст задачи."""
        is_latex = self._output_format == "latex"
        templates = PROMPT_TEMPLATES.get("optimization", {}).get("problem", {})
        on_interval = PROMPT_TEMPLATES["default"]["on_interval"][self.language]
        subject_to = PROMPT_TEMPLATES["default"]["subject_to"][self.language]
        
        if self.task_type == "find_extremum":
            if is_latex:
                expr_latex = self._poly_to_latex(self.coefficients)
                func_expr = f"$f(x) = {expr_latex}$"
            else:
                expr = self._poly_to_str(self.coefficients)
                func_expr = f"f(x) = {expr}"
            template = templates.get("find_extremum", {}).get(self.language, "")
            return template.format(function_expression=func_expr)
        
        elif self.task_type == texts.t('s4', self.language):
            if is_latex:
                expr_latex = self._poly_to_latex(self.coefficients)
                func_expr = f"$f(x) = {expr_latex}$ {on_interval} $[{self.interval[0]}, {self.interval[1]}]$"
            else:
                expr = self._poly_to_str(self.coefficients)
                func_expr = f"f(x) = {expr} {on_interval} [{self.interval[0]}, {self.interval[1]}]"
            template = templates.get(texts.t('s6', self.language), {}).get(self.language, "")
            return template.format(function_expression=func_expr)
        
        elif self.task_type == "linear_programming":
            var_names = ["x", "y", "z"][:self.lp_vars]
            
            if is_latex:
                obj_terms = [f"{c}{v}" for c, v in zip(self.lp_objective, var_names)]
                objective = " + ".join(obj_terms)
                constraints_latex = []
                for coeffs, rhs in self.lp_constraints:
                    terms = [f"{c}{v}" for c, v in zip(coeffs, var_names)]
                    constraints_latex.append(" + ".join(terms) + f" \\leq {rhs}")
                for v in var_names:
                    constraints_latex.append(f"{v} \\geq 0")
                lp_expr = f"$\\max ({objective})$, {subject_to} ${', '.join(constraints_latex)}$"
            else:
                obj_terms = [f"{c}{v}" for c, v in zip(self.lp_objective, var_names)]
                objective = " + ".join(obj_terms)
                constraints_str = []
                for coeffs, rhs in self.lp_constraints:
                    terms = [f"{c}{v}" for c, v in zip(coeffs, var_names)]
                    constraints_str.append(" + ".join(terms) + f" ≤ {rhs}")
                for v in var_names:
                    constraints_str.append(f"{v} ≥ 0")
                lp_expr = f"max ({objective}), {subject_to}: {', '.join(constraints_str)}"
            
            template = templates.get("linear_programming", {}).get(self.language, "")
            return template.format(lp_expression=lp_expr)
        
        return ""
    
    @recorded_solver(('coefficients', 'interval', 'lp_constraints', 'lp_objective', 'lp_vars', 'task_type'), derived=('final_answer', 'critical_points', 'maximum', 'minimum', 'optimum', 'optimization_status'))
    def solve(self):
        """Решает задачу пошагово."""
        self.solution_steps = []
        templates = PROMPT_TEMPLATES.get("optimization", {}).get("steps", {})
        types = PROMPT_TEMPLATES.get("optimization", {}).get("types", {})
        
        if self.task_type == "find_extremum":
            self._solve_find_extremum(templates, types)
        elif self.task_type == texts.t('s5', self.language):
            self._solve_max_min_interval(templates, types)
        elif self.task_type == "linear_programming":
            self._solve_linear_programming(templates)
    
    def _derivative(self, coeffs: List[float]) -> List[float]:
        """Вычисляет производную многочлена."""
        n = len(coeffs) - 1
        if n == 0:
            return [0]
        return [coeffs[i] * (n - i) for i in range(n)]
    
    def _eval_poly(self, coeffs: List[float], x: float) -> float:
        """Вычисляет значение многочлена."""
        result = 0
        n = len(coeffs) - 1
        for i, c in enumerate(coeffs):
            result += c * (x ** (n - i))
        return result
    
    def _solve_find_extremum(self, templates, types):
        from .algorithms import critical_points
        self.critical_points = critical_points(self.coefficients)
        self.solution_steps.append('f′(x): ' + str(self._derivative(self.coefficients)))
        for point in self.critical_points:
            self.solution_steps.append(f"f′(x)=0: x ≈ {point['x']:.6g}; f(x) ≈ {point['value']:.6g}; " + types.get(point['kind'], {}).get(self.language, point['kind']))
        extrema = [point for point in self.critical_points if point['kind'] != 'stationary']
        if not extrema:
            self.final_answer = texts.t('no_extrema', self.language)
        else:
            self.final_answer = '; '.join(
                f"x = {point['x']:.6g}, f(x) = {point['value']:.6g} (" +
                types.get(point['kind'], {}).get(self.language, point['kind']) + ')'
                for point in extrema)

    def _solve_max_min_interval(self, templates, types):
        from .algorithms import critical_points
        left, right = self.interval
        if left > right:
            raise ValueError('invalid_optimization_interval')
        self.critical_points = critical_points(self.coefficients)
        candidates = [(left, self._eval_poly(self.coefficients, left)),
                      (right, self._eval_poly(self.coefficients, right))]
        for point in self.critical_points:
            if left < point['x'] < right:
                candidates.append((point['x'], point['value']))
        for x, value in candidates: self.solution_steps.append(f'f({x}) = {value}')
        self.maximum = max(candidates, key=lambda item:item[1])
        self.minimum = min(candidates, key=lambda item:item[1])
        self.final_answer = f'max: f({self.maximum[0]:.6g}) = {self.maximum[1]:.6g}, min: f({self.minimum[0]:.6g}) = {self.minimum[1]:.6g}'

    def _solve_linear_programming(self, templates):
        from .algorithms import linear_vertices
        self.optimization_status, vertices = linear_vertices(self.lp_objective, self.lp_constraints)
        if self.optimization_status != 'optimal':
            self.final_answer = texts.t('lp_' + self.optimization_status, self.language)
            self.solution_steps.append(self.final_answer)
            return
        for point, value in vertices: self.solution_steps.append(f'x = {tuple(str(v) for v in point)}: f(x) = {value}')
        self.optimum = max(vertices, key=lambda item:item[1])
        point, value = self.optimum
        self.final_answer = 'max = ' + str(value) + ' at (' + ', '.join(str(v) for v in point) + ')'

    def get_task_type(self) -> str:
        return "optimization"
    
    @classmethod
    def generate_random_task(
        cls,
        task_type: str = None,
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False
    ):
        """Генерирует случайную задачу на оптимизацию."""
        task_type = task_type or random.choice(cls.TASK_TYPES)
        return cls(
            task_type=task_type,
            language=language,
            detail_level=detail_level,
            difficulty=difficulty,
            output_format=output_format,
            reasoning_mode=reasoning_mode
        )
