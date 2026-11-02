from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)

# re_rl/tasks/physics/measurements/dimensional_analysis_task.py

import random
from typing import Dict, Any, ClassVar

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES, get_template


from re_rl.tasks.solver_execution import recorded_solver


class DimensionalAnalysisTask(BaseMathTask):
    """Задачи на анализ размерностей."""
    
    TASK_TYPES = ["check_formula", "derive_formula", "find_units"]
    
    # Формулы для проверки (некоторые правильные, некоторые нет)
    FORMULAS = {
        "kinetic_energy": {"formula": "E = mv²/2", "correct": True, "dims": "[M][L]²[T]⁻²"},
        "period_pendulum": {"formula": "T = 2π√(l/g)", "correct": True, "dims": "[T]"},
        "force_wrong": {"formula": "F = mv", "correct": False, "dims_left": "[M][L][T]⁻²", "dims_right": "[M][L][T]⁻¹"},
        "pressure": {"formula": "P = F/S", "correct": True, "dims": "[M][L]⁻¹[T]⁻²"},
        "velocity_wrong": {"formula": "v = at²", "correct": False, "dims_left": "[L][T]⁻¹", "dims_right": "[L][T]⁻¹"},
        "work": {"formula": "A = Fs", "correct": True, "dims": "[M][L]²[T]⁻²"},
    }

    def __init__(self, language="ru", detail_level=3, task_type=None, difficulty=None, output_format="text", reasoning_mode=False):
        self.language = language.lower()
        self.detail_level = detail_level
        self.difficulty = difficulty
        self._output_format = output_format
        self._reasoning_mode = reasoning_mode
        self.task_type = task_type or random.choice(self.TASK_TYPES)
        
        # Для find_units выбираем только формулы с ключом "dims"
        if self.task_type == "find_units":
            valid_formulas = [k for k, v in self.FORMULAS.items() if "dims" in v]
            self.formula_key = random.choice(valid_formulas)
        else:
            self.formula_key = random.choice(list(self.FORMULAS.keys()))
        self.formula_data = dict(self.FORMULAS[self.formula_key])
        self.formula_expression = self.formula_data['formula']
        
        problem_text = self._create_problem_text()
        super().__init__(problem_text, language, detail_level, output_format)
        self.reasoning_mode = reasoning_mode

    def _create_problem_text(self):
        t = PROMPT_TEMPLATES["dimensional_analysis"]
        text = t["instructions"][self.language] + "\n\n"
        
        if self.task_type == "check_formula":
            text += t["problem"]["check_formula"][self.language].format(formula=self.formula_data["formula"])
        elif self.task_type == "derive_formula":
            text += t["problem"]["derive_formula"][self.language]
        else:
            text += t["problem"]["find_units"][self.language].format(formula=self.formula_data["formula"])
        return text

    def _recompute_dimensions(self):
        from re_rl.tasks.physics.dimension_execution import dimensions, format_dimensions
        left, right = self.formula_expression.split('=')
        self.left_dimensions = dimensions(left.strip())
        self.right_dimensions = dimensions(right.strip())
        self.formula_data = dict(formula=self.formula_expression,
                                 correct=self.left_dimensions == self.right_dimensions,
                                 dims=format_dimensions(self.right_dimensions),
                                 dims_left=format_dimensions(self.left_dimensions),
                                 dims_right=format_dimensions(self.right_dimensions))
        if self.task_type == 'derive_formula':
            self.gravity_power = -1 / 2
            self.length_power = -self.gravity_power

    @recorded_solver(('formula_expression', 'task_type'), derived=('_answer_numbers', 'final_answer', 'formula_data', 'left_dimensions', 'right_dimensions'), prepare='_recompute_dimensions')
    def solve(self):
        t = PROMPT_TEMPLATES["dimensional_analysis"]
        steps = []
        
        if self.task_type == "check_formula":
            steps.append(t["steps"]["write_dimensions"][self.language].format(dimensions=self.formula_data["formula"]))
            if self.formula_data["correct"]:
                steps.append(get_template(PROMPT_TEMPLATES["inline"], texts.t('s1', self.language), self.language, augment=False, value=self.formula_data["dims"]))
                steps.append(get_template(PROMPT_TEMPLATES["inline"], texts.t('s2', self.language), self.language, augment=False, value=self.formula_data["dims"]))
                result = get_template(PROMPT_TEMPLATES["inline"], "dimensional_correct", self.language, augment=False)
            else:
                steps.append(get_template(PROMPT_TEMPLATES["inline"], texts.t('s3', self.language), self.language, augment=False, value=self.formula_data.get("dims_left", "[?]")))
                steps.append(get_template(PROMPT_TEMPLATES["inline"], texts.t('s4', self.language), self.language, augment=False, value=self.formula_data.get("dims_right", "[?]")))
                result = get_template(PROMPT_TEMPLATES["inline"], "dimensional_incorrect", self.language, augment=False)
            steps.append(t["steps"]["conclusion"][self.language].format(result=result))
            answer = result
        elif self.task_type == "derive_formula":
            steps.append("[T] = [L]^α·[L][T]^(-2)]^β")
            steps.append("[T] = [L]^(α+β)·[T]^(-2β)")
            steps.append("α + β = 0, -2β = 1 → β = -1/2, α = 1/2")
            steps.append("T ∝ √(l/g)")
            answer = texts.t('s0', self.language)
        else:
            steps.append(t["steps"]["write_dimensions"][self.language].format(dimensions=self.formula_data["formula"]))
            steps.append(get_template(PROMPT_TEMPLATES["inline"], "dimensional_value", self.language, augment=False, value=self.formula_data["dims"]))
            answer = f"[{self.formula_data['dims']}]"
        
        self.solution_steps = steps
        self.final_answer = t["final_answer"][self.language].format(answer=answer)

    def get_task_type(self):
        return "dimensional_analysis"
    
    @classmethod
    def generate_random_task(cls, reasoning_mode: bool = False, **kwargs):
        return cls(reasoning_mode=reasoning_mode, **kwargs)
