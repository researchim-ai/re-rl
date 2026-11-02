"""BaseConversionTask — перевод чисел между системами счисления и битовые операции.

Подтипы:
- ``convert``: перевести число из основания b1 в основание b2.
- ``bitwise``: вычислить побитовую операцию (AND/OR/XOR/сдвиг), ответ в 10-й системе.
"""

import random
from typing import Any, ClassVar, Dict, Optional

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.prompts import PROMPT_TEMPLATES, get_template

_DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def to_base(value: int, base: int) -> str:
    if value == 0:
        return "0"
    neg = value < 0
    value = abs(value)
    out = []
    while value:
        out.append(_DIGITS[value % base])
        value //= base
    if neg:
        out.append("-")
    return "".join(reversed(out))


class BaseConversionTask(BaseMathTask):
    """Системы счисления и битовые операции."""

    TASK_TYPE = "base_conversion"

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"max_value": 15, "subtype": "convert", "bases": [2]},
        2: {"max_value": 31, "subtype": "convert", "bases": [2]},
        3: {"max_value": 63, "subtype": "convert", "bases": [2, 8]},
        4: {"max_value": 255, "subtype": "convert", "bases": [2, 8, 16]},
        5: {"max_value": 255, "subtype": "bitwise", "bases": [2, 8, 16]},
        6: {"max_value": 511, "subtype": "bitwise", "bases": [2, 8, 16]},
        7: {"max_value": 1023, "subtype": "convert", "bases": [2, 8, 16]},
        8: {"max_value": 2047, "subtype": "bitwise", "bases": [2, 8, 16]},
        9: {"max_value": 4095, "subtype": "convert", "bases": [2, 8, 16]},
        10: {"max_value": 8191, "subtype": "bitwise", "bases": [2, 8, 16]},
    }

    def __init__(
        self,
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        output_format: OutputFormat = "text",
        reasoning_mode: bool = False,
        augment: bool = True,
        subtype: Optional[str] = None,
        max_value: Optional[int] = None,
    ):
        preset = self._interpolate_difficulty(difficulty)
        self.subtype = subtype or preset.get("subtype", "convert")
        self.max_value = max_value if max_value is not None else preset.get("max_value",255)
        if self.subtype not in ("convert","bitwise"):raise ValueError("invalid_conversion_subtype")
        if isinstance(self.max_value,bool) or not isinstance(self.max_value,int) or not 1<=self.max_value<=10**12:raise ValueError("invalid_value_limit")
        self._bases = list(preset.get("bases", [2, 8, 16]))
        self.augment = augment

        self.target_base = 10
        self._value = 0

        if self.subtype == "convert":
            self._value = random.randint(1, self.max_value)
            b1 = random.choice([10] + self._bases)
            b2 = random.choice([b for b in ([10] + self._bases) if b != b1])
            self.target_base = b2
            number_repr = to_base(self._value, b1)
            self._input_number=number_repr;self._input_base=b1
            description = get_template(
                PROMPT_TEMPLATES["base_conversion"], "convert_problem", language,
                augment=augment, number=number_repr, b1=b1, b2=b2,
            )
        else:
            a = random.randint(1, self.max_value)
            b = random.randint(1, self.max_value)
            op = random.choice(["AND", "OR", "XOR", "<<", ">>"])
            if op == "AND":
                self._value = a & b
                expr = f"{a} AND {b}"
            elif op == "OR":
                self._value = a | b
                expr = f"{a} OR {b}"
            elif op == "XOR":
                self._value = a ^ b
                expr = f"{a} XOR {b}"
            elif op == "<<":
                shift = random.randint(1, 3)
                self._value = a << shift
                expr = f"{a} << {shift}"
            else:
                shift = random.randint(1, 3)
                self._value = a >> shift
                expr = f"{a} >> {shift}"
            self.target_base = 10
            description = get_template(
                PROMPT_TEMPLATES["base_conversion"], "bitwise_problem", language,
                augment=augment, expr=expr,
            )

        if self.subtype!="convert":
            self._operand_a=a;self._bit_operation=op;self._bit_rhs=shift if op in ("<<",">>") else b
        super().__init__(
            description=description,
            language=language,
            detail_level=detail_level,
            output_format=output_format,
            reasoning_mode=reasoning_mode,
        )

    def solve(self):
        from re_rl.tasks.recomputed_execution import solve
        solve(self)

    def _recompute(self):
        from re_rl.tasks.candidate_recomputations import recompute
        recompute(self)

    def _solve_before_trace(self):
        self.solution_steps = []
        self.explanation_steps = []
        self.validation_steps = []
        section = PROMPT_TEMPLATES["base_conversion"]
        result = to_base(self._value, self.target_base)
        self.solution_steps.append(
            get_template(section, "step_result", self.language, augment=False, result=result)
        )
        self.final_answer = result

    def verify(self,prediction):
        from re_rl.tasks.candidate_verification import verify
        return verify(self,prediction)

    @classmethod
    def generate_random_task(
        cls,
        language: str = "ru",
        detail_level: int = 3,
        difficulty: int = 5,
        reasoning_mode: bool = False,
        augment: bool = True,
        **kwargs,
    ) -> "BaseConversionTask":
        task = cls(
            language=language, detail_level=detail_level, difficulty=difficulty,
            reasoning_mode=reasoning_mode, augment=augment, **kwargs,
        )
        task.solve()
        return task
