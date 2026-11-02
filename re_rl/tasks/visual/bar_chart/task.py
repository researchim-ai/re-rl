"""Чтение столбчатой диаграммы (визуальная задача).

По изображению диаграммы нужно ответить:
- ``max_category`` / ``min_category`` — категория с наибольшим/наименьшим столбцом;
- ``difference``                      — разница между наибольшим и наименьшим;
- ``total``                           — сумма всех значений.

Значения на столбцах НЕ подписаны — читаются по сетке оси Y. Масштаб — число категорий.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
import string
from typing import Any, ClassVar, Dict, List

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.visual._visual_utils import VisualTaskMixin, fig_to_image
from re_rl.tasks.math.logic import _logic_utils as U


from re_rl.tasks.solver_execution import recorded_solver


class BarChartReadTask(VisualTaskMixin, BaseMathTask):
    TASK_TYPE = texts.literal('literals.s12')
    TASK_TYPES = ["max_category", "min_category", "difference", "total"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 3, "max_v": 8}, 2: {"n": 3, "max_v": 10}, 3: {"n": 4, "max_v": 10},
        4: {"n": 4, "max_v": 12}, 5: {"n": 5, "max_v": 12}, 6: {"n": 5, "max_v": 15},
        7: {"n": 6, "max_v": 15}, 8: {"n": 6, "max_v": 18}, 9: {"n": 7, "max_v": 20},
        10: {"n": 8, "max_v": 20},
    }

    def __init__(self, task_type: str = None, language: str = "ru", detail_level: int = 3,
                 difficulty: int = 5, output_format: OutputFormat = "text",
                 reasoning_mode: bool = False, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.n = int(p["n"])
        self.max_v = int(p["max_v"])
        self._build()
        super().__init__(self._descr(language), language, detail_level, output_format)
        self.reasoning_mode = reasoning_mode

    def _build(self):
        self.labels = list(string.ascii_uppercase[:self.n])
        # значения с уникальными максимумом и минимумом
        for _ in range(200):
            self.values = [random.randint(1, self.max_v) for _ in range(self.n)]
            if self.values.count(max(self.values)) == 1 and self.values.count(min(self.values)) == 1:
                break
        self.data = dict(zip(self.labels, self.values))
        self.i_max = max(range(self.n), key=lambda i: self.values[i])
        self.i_min = min(range(self.n), key=lambda i: self.values[i])

    def render_image(self):
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(0.7 * self.n + 1.5, 4.0))
        ax.bar(self.labels, self.values, color="#2aa198", edgecolor="black")
        ax.set_yticks(range(0, self.max_v + 2))
        ax.grid(True, axis="y", linestyle=":", alpha=0.6)
        ax.set_ylim(0, self.max_v + 1)
        ax.set_xlabel(texts.t('s13', self.language))
        ax.set_ylabel(texts.t('s14', self.language))
        ax.set_title(texts.t('s15', self.language))
        return fig_to_image(fig)

    def _descr(self, language):
        if self.task_type == "max_category":
            return ((texts.t('s1', language)))
        if self.task_type == "min_category":
            return ((texts.t('s2', language)))
        if self.task_type == "difference":
            return ((texts.t('s3', language)))
        return ((texts.t('s0', language)))

    def _recompute_execution(self):
        self.i_max = max(range(len(self.values)), key=lambda i: self.values[i])
        self.i_min = min(range(len(self.values)), key=lambda i: self.values[i])

    @recorded_solver(('values', 'labels', 'task_type'), derived=('final_answer', 'i_max', 'i_min'), prepare='_recompute_execution')
    def solve(self):
        if self.task_type in ("max_category", "min_category"):
            idx = self.i_max if self.task_type == "max_category" else self.i_min
            lbl = self.labels[idx]
            word = (texts.t('s4', self.language) if self.task_type == "max_category" else texts.t('s5', self.language))
            self.solution_steps = [
                ((texts.t('s6', self.language, word=word))),
                ((texts.t('s7', self.language, lbl=lbl, v1=self.values[idx])))]
            self.final_answer = lbl
            self._label_answer = lbl
        elif self.task_type == "difference":
            diff = self.values[self.i_max] - self.values[self.i_min]
            self.solution_steps = [
                ((texts.t('s8', self.language, v0=self.values[self.i_max], v1=self.values[self.i_min]))),
                ((texts.t('s9', self.language, diff=diff)))]
            self.final_answer = str(diff)
        else:
            total = sum(self.values)
            self.solution_steps = [
                ((texts.t('s10', self.language))),
                ((texts.t('s11', self.language, total=total)))]
            self.final_answer = str(total)

    def verify(self, prediction):
        self.solve()
        if self.task_type in ("max_category", "min_category"):
            return U.verify_label(prediction, [self._label_answer])
        return U.verify_int(prediction, int(self.final_answer))

    @classmethod
    def generate_random_task(cls, task_type: str = None, language: str = "ru",
                             detail_level: int = 3, difficulty: int = 5,
                             reasoning_mode: bool = False, **kwargs):
        task = cls(task_type=task_type, language=language, detail_level=detail_level,
                   difficulty=difficulty, reasoning_mode=reasoning_mode)
        task.solve()
        return task
