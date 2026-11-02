from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)

# re_rl/tasks/physics/mechanics/atwood_machine_task.py

import random
import math
from re_rl.tasks.execution_trace import ExecutionTrace
from typing import Dict, Any, ClassVar

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES, get_template
from re_rl.tasks.physics.constants import PHYSICS_CONSTANTS


class AtwoodMachineTask(BaseMathTask):
    """
    Задачи на машину Атвуда (система блоков).
    
    Типы задач:
    - basic: базовая задача (два груза через блок)
    - with_pulley_mass: с учётом массы блока
    """
    
    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"mass_range": (1, 5), "task_type": "basic"},
        3: {"mass_range": (2, 10), "task_type": "basic"},
        5: {"mass_range": (5, 20), "task_type": "basic"},
        7: {"mass_range": (5, 30), "task_type": texts.literal('literals.s2')},
        10: {"mass_range": (10, 50), "task_type": texts.literal('literals.s3')},
    }
    
    TASK_TYPES = ["basic", texts.literal('literals.s0')]

    def __init__(
        self,
        language: str = "ru",
        detail_level: int = 3,
        task_type: str = None,
        m1: float = None,
        m2: float = None,
        M_pulley: float = None,
        R_pulley: float = None,
        difficulty: int = None,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False
    ):
        if difficulty is not None:
            preset = self._interpolate_difficulty(difficulty)
            mass_range = preset.get("mass_range", (5, 20))
            task_type = task_type or preset.get("task_type", "basic")
        else:
            mass_range = (5, 20)
            task_type = task_type or "basic"
        
        self.language = language.lower()
        self.detail_level = detail_level
        self.difficulty = difficulty
        self._output_format = output_format
        self._reasoning_mode = reasoning_mode
        self.task_type = task_type
        
        if task_type not in self.TASK_TYPES:
            raise ValueError('unknown_task_type')
        def positive(value, default, allow_zero=False):
            value = default() if value is None else value
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or (value < 0 if allow_zero else value <= 0):
                raise ValueError('invalid_physical_parameter')
            return value
        self.m1 = positive(m1, lambda: round(random.uniform(*mass_range), 1))
        self.m2 = positive(m2, lambda: round(random.uniform(*mass_range), 1))
        self.M_pulley = positive(M_pulley, lambda: round(random.uniform(0.5, 5), 2), True)
        self.R_pulley = positive(R_pulley, lambda: round(random.uniform(0.05, 0.3), 2))

        self.g = PHYSICS_CONSTANTS["g"]["value"]
        
        # Вычисляем
        self._calculate()
        
        # Формируем текст задачи
        problem_text = self._create_problem_text()
        
        super().__init__(problem_text, language=self.language, detail_level=detail_level, output_format=output_format)
        self.reasoning_mode = reasoning_mode

    def _calculate(self):
        effective_mass = 0 if self.task_type == "basic" else self.M_pulley / 2
        driving_force = (self.m1 - self.m2) * self.g
        inertia = self.m1 + self.m2 + effective_mass
        self.acceleration = driving_force / inertia
        self.tension = self.m1 * (self.g - self.acceleration)
        self.tension2 = self.m2 * (self.g + self.acceleration)
        self.angular_acceleration = self.acceleration / self.R_pulley

    def _create_problem_text(self) -> str:
        templates = PROMPT_TEMPLATES["atwood_machine"]
        
        problem_text = templates["instructions"][self.language] + "\n\n"
        
        if self.task_type == "basic":
            problem_text += templates["problem"]["basic"][self.language].format(
                m1=self.m1,
                m2=self.m2
            )
        else:
            problem_text += templates["problem"][texts.t('s11', self.language)][self.language].format(
                m1=self.m1,
                m2=self.m2,
                M=self.M_pulley,
                R=self.R_pulley
            )
        
        return problem_text

    def solve(self):
        for field in ('acceleration', 'tension', 'tension2', 'angular_acceleration'):
            self.__dict__.pop(field, None)
        trace = ExecutionTrace()
        trace.watch_object(self, ('acceleration', 'tension', 'tension2', 'angular_acceleration'))
        trace.call(self._calculate)
        if self.task_type == 'basic':
            self.final_answer = texts.t('s1', self.language, v0=round(self.acceleration, 2), v1=round(self.tension, 2))
        else:
            self.final_answer = texts.t('massive_answer', self.language, a=round(self.acceleration, 2), t1=round(self.tension, 2), t2=round(self.tension2, 2))
        inertia = self.m1 + self.m2 + (self.M_pulley / 2 if self.task_type != 'basic' else 0)
        self.solution_steps = [
            'm₁g − T₁ = m₁a; T₂ − m₂g = m₂a',
            f'a = (({self.m1} − {self.m2}) × {self.g}) / {inertia} = {self.acceleration}',
            f'T₁ = {self.m1} × ({self.g} − ({self.acceleration})) = {self.tension}',
            f'T₂ = {self.m2} × ({self.g} + ({self.acceleration})) = {self.tension2}',
        ]
        if self.task_type != 'basic':
            self.solution_steps.insert(1, f'I/R² = M/2 = {self.M_pulley}/2; T₁ − T₂ = (I/R²)a')
        self.solution_steps.append(self.final_answer)
        trace.finish(self, dict(task_type=self.task_type, m1=self.m1, m2=self.m2, M_pulley=self.M_pulley, R_pulley=self.R_pulley, g=self.g))

    def verify(self, prediction):
        import re
        from re_rl.tasks.math._verify_utils import extract_answer_text
        self.solve()
        text = extract_answer_text(prediction).strip().replace('−', '-')
        if len(text) > 4096:
            return 0.0
        number = r'([+-]?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?)'
        unit_a = texts.literal('literals.answer_acceleration_unit')
        unit_t = texts.literal('literals.answer_tension_unit')
        if self.task_type == 'basic':
            pattern = r'a\s*=\s*' + number + r'\s*' + unit_a + r'\s*[,;]\s*T\s*=\s*' + number + r'\s*' + unit_t
            expected = [self.acceleration, self.tension]
        else:
            pattern = r'a\s*=\s*' + number + r'\s*' + unit_a + r'\s*[,;]\s*T(?:₁|1)\s*=\s*' + number + r'\s*' + unit_t + r'\s*[,;]\s*T(?:₂|2)\s*=\s*' + number + r'\s*' + unit_t
            expected = [self.acceleration, self.tension, self.tension2]
        match = re.fullmatch(pattern, text)
        if match is None:
            match = re.fullmatch(r'\s*[,; ]\s*'.join([number] * len(expected)), text)
        if match is None:
            return 0.0
        try:
            values = [float(v) for v in match.groups()]
        except (ValueError, OverflowError):
            return 0.0
        return float(all(math.isfinite(v) and abs(v - round(e, 2)) <= 0.005000001 for v, e in zip(values, expected)))

    def get_task_type(self):
        return "atwood_machine"
    
    @classmethod
    def generate_random_task(cls, reasoning_mode: bool = False, **kwargs):
        return cls(reasoning_mode=reasoning_mode, **kwargs)
