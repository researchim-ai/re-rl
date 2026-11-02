from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)

# re_rl/tasks/physics/waves/polarization_task.py

import random
import math
from typing import Dict, Any, ClassVar

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES


from re_rl.tasks.solver_execution import recorded_solver


class PolarizationTask(BaseMathTask):
    """Задачи на поляризацию света."""
    
    TASK_TYPES = ["malus", "brewster", "two_polarizers"]

    def __init__(self, language="ru", detail_level=3, task_type=None, difficulty=None, output_format="text", reasoning_mode=False):
        self.language = language.lower()
        self.detail_level = detail_level
        self.difficulty = difficulty
        self._output_format = output_format
        self._reasoning_mode = reasoning_mode
        self.task_type = task_type or random.choice(self.TASK_TYPES)
        
        self.I0 = round(random.uniform(10, 1000), 1)  # Вт/м²
        self.angle = round(random.uniform(10, 80), 1)  # градусы
        self.n = round(random.uniform(1.3, 1.8), 2)  # показатель преломления
        
        problem_text = self._create_problem_text()
        super().__init__(problem_text, language, detail_level, output_format)
        self.reasoning_mode = reasoning_mode

    def _create_problem_text(self):
        t = PROMPT_TEMPLATES["polarization"]
        text = t["instructions"][self.language] + "\n\n"
        
        if self.task_type == "malus":
            text += t["problem"]["malus"][self.language].format(I0=self.I0, angle=self.angle)
        elif self.task_type == "brewster":
            text += t["problem"]["brewster"][self.language].format(n=self.n)
        else:
            text += t["problem"]["two_polarizers"][self.language].format(I0=self.I0, angle=self.angle)
        return text

    @recorded_solver(('I0', 'angle', 'n', 'task_type'), derived=('_answer_numbers', 'final_answer'))
    def solve(self):
        t = PROMPT_TEMPLATES["polarization"]
        steps = []
        
        if self.task_type == "malus":
            steps.append(t["steps"]["malus_law"][self.language])
            angle_rad = math.radians(self.angle)
            I = self.I0 * math.cos(angle_rad) ** 2
            steps.append(texts.t('s1', self.language, I0=self.I0, angle=self.angle, I0_2=self.I0, v3=round(math.cos(angle_rad) ** 2, 4), v4=round(I, 2)))
            answer = texts.t('s0', self.language, v0=round(I, 2))
        elif self.task_type == "brewster":
            steps.append(t["steps"]["brewster_formula"][self.language])
            theta_B = math.degrees(math.atan(self.n))
            steps.append(f"tan(θ_B) = n = {self.n}")
            steps.append(f"θ_B = arctg({self.n}) = {round(theta_B, 2)}°")
            answer = f"θ_B = {round(theta_B, 2)}°"
        else:
            steps.append(t["steps"]["unpolarized"][self.language])
            steps.append(t["steps"]["malus_law"][self.language])
            I1 = self.I0 / 2
            angle_rad = math.radians(self.angle)
            I2 = I1 * math.cos(angle_rad) ** 2
            steps.append(texts.t('s3', self.language, I0=self.I0, v1=round(I1, 2)))
            steps.append(texts.t('s4', self.language, v0=round(I1, 2), angle=self.angle, v2=round(I2, 2)))
            answer = texts.t('s2', self.language, v0=round(I2, 2))
        
        self.solution_steps = steps
        self.final_answer = t["final_answer"][self.language].format(answer=answer)

    def get_task_type(self):
        return "polarization"
    
    @classmethod
    def generate_random_task(cls, reasoning_mode=False, **kwargs):
        return cls(reasoning_mode=reasoning_mode, **kwargs)
