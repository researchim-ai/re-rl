from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)

# re_rl/tasks/physics/electricity/rc_circuits_task.py

import random
import math
from typing import Dict, Any, ClassVar

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES


from re_rl.tasks.solver_execution import recorded_solver


class RCCircuitsTask(BaseMathTask):
    """
    Задачи на RC-цепи (заряд/разряд конденсатора).
    
    Типы задач:
    - charging: зарядка конденсатора
    - discharging: разрядка конденсатора
    - time_constant: постоянная времени
    """

    TASK_TYPE = "rc_circuits"

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"R_range": (1, 10), "C_range": (10, 100)},  # кОм, мкФ
        3: {"R_range": (5, 50), "C_range": (1, 50)},
        5: {"R_range": (10, 100), "C_range": (0.5, 20)},
        7: {"R_range": (50, 500), "C_range": (0.1, 10)},
        10: {"R_range": (100, 1000), "C_range": (0.01, 5)},
    }
    
    TASK_TYPES = ["charging", "discharging", "time_constant"]

    def __init__(
        self,
        language: str = "ru",
        detail_level: int = 3,
        task_type: str = None,
        R: float = None,  # кОм
        C: float = None,  # мкФ
        E: float = None,  # В
        t: float = None,  # с
        Q0: float = None,  # мкКл
        difficulty: int = None,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False
    ):
        if difficulty is not None:
            preset = self._interpolate_difficulty(difficulty)
            R_range = preset.get("R_range", (10, 100))
            C_range = preset.get("C_range", (1, 50))
        else:
            R_range = (10, 100)
            C_range = (1, 50)
        
        self.language = language.lower()
        self.detail_level = detail_level
        self.difficulty = difficulty
        self._output_format = output_format
        self._reasoning_mode = reasoning_mode
        
        self.task_type = task_type or random.choice(self.TASK_TYPES)
        
        # Генерируем параметры
        self.R = R or round(random.uniform(*R_range), 1)  # кОм
        self.C = C or round(random.uniform(*C_range), 2)  # мкФ
        self.E = E or round(random.uniform(5, 50), 1)  # В
        
        # Постоянная времени τ = RC
        self.tau = self.R * 1000 * self.C * 1e-6  # в секундах
        
        self.t = t or round(random.uniform(0.5, 3) * self.tau, 4)
        self.Q0 = Q0 or round(self.C * self.E, 2)  # мкКл (если C в мкФ, E в В)
        
        # Формируем текст задачи
        problem_text = self._create_problem_text()
        
        super().__init__(problem_text, language=self.language, detail_level=detail_level, output_format=output_format)
        self.reasoning_mode = reasoning_mode

    def _create_problem_text(self) -> str:
        templates = PROMPT_TEMPLATES["rc_circuits"]
        
        problem_text = templates["instructions"][self.language] + "\n\n"
        
        if self.task_type == "charging":
            problem_text += templates["problem"]["charging"][self.language].format(
                R=self.R,
                C=self.C,
                E=self.E,
                t=self.t
            )
        elif self.task_type == "discharging":
            problem_text += templates["problem"]["discharging"][self.language].format(
                C=self.C,
                Q0=self.Q0,
                R=self.R,
                t=self.t
            )
        else:  # time_constant
            problem_text += templates["problem"]["time_constant"][self.language].format(
                R=self.R,
                C=self.C
            )
        
        return problem_text

    @recorded_solver(('C', 'E', 'Q0', 'R', 't', 'task_type'), derived=('_answer_numbers', 'final_answer', 'tau'))
    def solve(self):
        self.tau = self.R * self.C * 1e-3
        templates = PROMPT_TEMPLATES["rc_circuits"]
        steps = []
        
        # Постоянная времени
        steps.append(templates["steps"]["time_constant"][self.language].format(
            tau=round(self.tau, 6)
        ))
        
        if self.task_type == "charging":
            steps.append(templates["steps"]["charging_formula"][self.language])
            # Q(t) = CE(1 - e^(-t/τ))
            Q_max = self.C * self.E  # мкКл
            Q = Q_max * (1 - math.exp(-self.t / self.tau))
            steps.append(texts.t('s1', self.language, v0=round(Q_max, 2), t=self.t, v2=round(self.tau, 6), v3=round(Q, 4)))
            answer = texts.t('s0', self.language, v0=round(Q, 4))
            
        elif self.task_type == "discharging":
            steps.append(templates["steps"]["discharging_formula"][self.language])
            # Q(t) = Q0·e^(-t/τ)
            Q = self.Q0 * math.exp(-self.t / self.tau)
            steps.append(texts.t('s4', self.language, Q0=self.Q0, t=self.t, v2=round(self.tau, 6), v3=round(Q, 4)))
            answer = texts.t('s2', self.language, v0=round(Q, 4))
            
        else:  # time_constant
            steps.append(texts.t('s5', self.language, R=self.R, C=self.C, v2=round(self.tau, 6)))
            answer = texts.t('s3', self.language, v0=round(self.tau, 6), v1=round(self.tau * 1000, 3))
        
        # Ограничиваем количество шагов (без дублирования)
        
        self.solution_steps = steps
        self.final_answer = templates["final_answer"][self.language].format(answer=answer)

    def get_task_type(self):
        return "rc_circuits"
    
    @classmethod
    def generate_random_task(cls, reasoning_mode: bool = False, **kwargs):
        return cls(reasoning_mode=reasoning_mode, **kwargs)
