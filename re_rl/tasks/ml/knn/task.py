"""KNNClassifyTask — метод k ближайших соседей.

Расстояние манхэттенское, поэтому оно целое. Соседи упорядочиваются по
возрастанию расстояния, при равенстве — по меньшему номеру объекта (с 1).
k нечётное, классов два, так что голосование без ничьей.

Подтипы:
- ``label``   — класс запроса (A или B);
- ``nearest`` — номер ближайшего обучающего объекта.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from typing import Any, ClassVar, Dict, List, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U

Point = Tuple[int, int, str]  # x, y, label


def manhattan(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def neighbors(train: List[Point], query: Tuple[int, int], k: int) -> List[int]:
    """Индексы k ближайших (0-based), порядок по (расстояние, индекс)."""
    order = sorted(range(len(train)), key=lambda i: (manhattan((train[i][0], train[i][1]), query), i))
    return order[:k]


from re_rl.tasks.solver_execution import recorded_solver


class KNNClassifyTask(BaseMathTask):
    TASK_TYPE = "knn_classify"
    TASK_TYPES = ["label", "nearest"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 4, "k": 1, "span": 4}, 2: {"n": 5, "k": 1, "span": 5},
        3: {"n": 6, "k": 3, "span": 5}, 4: {"n": 7, "k": 3, "span": 6},
        5: {"n": 8, "k": 3, "span": 6}, 6: {"n": 9, "k": 3, "span": 7},
        7: {"n": 10, "k": 5, "span": 7}, 8: {"n": 11, "k": 5, "span": 8},
        9: {"n": 12, "k": 5, "span": 8}, 10: {"n": 14, "k": 5, "span": 9},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.n = int(p["n"])
        self.k = int(p["k"])
        self.span = int(p["span"])
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self._build()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _build(self):
        self.k = min(self.k, self.n if self.n % 2 else self.n - 1)
        if self.k % 2 == 0:
            self.k -= 1
        self.k = max(1, self.k)
        self.train: List[Point] = []
        for _ in range(self.n):
            self.train.append((
                random.randint(-self.span, self.span),
                random.randint(-self.span, self.span),
                random.choice(["A", "B"]),
            ))
        self.query = (random.randint(-self.span, self.span), random.randint(-self.span, self.span))
        self.nn = neighbors(self.train, self.query, self.k)
        votes = {"A": 0, "B": 0}
        for i in self.nn:
            votes[self.train[i][2]] += 1
        self.label = "A" if votes["A"] > votes["B"] else "B"
        self.nearest_index = self.nn[0] + 1  # 1-based
        self.answer = self.label if self.task_type == "label" else self.nearest_index

    def _train_text(self) -> str:
        return ", ".join(f"{i + 1}: ({x}, {y}) {lab}" for i, (x, y, lab) in enumerate(self.train))

    def _descr(self, language):
        data = self._train_text()
        qx, qy = self.query
        rule = ((texts.t('s0', language)))
        if self.task_type == "label":
            ask = ((texts.t('s1', language, data=data, qx=qx, qy=qy, k=self.k)))
        else:
            ask = ((texts.t('s2', language, data=data, qx=qx, qy=qy)))
        return f"{rule} {ask}"

    def _recompute_execution(self):
        self.nn = neighbors(self.train, self.query, self.k)
        votes = {'A': 0, 'B': 0}
        for index in self.nn:
            votes[self.train[index][2]] += 1
        self.label = 'A' if votes['A'] > votes['B'] else 'B'
        self.nearest_index = self.nn[0] + 1
        self.answer = self.label if self.task_type == 'label' else self.nearest_index

    @recorded_solver(('train', 'query', 'k', 'task_type'), derived=('nn', 'label', 'nearest_index', 'answer', 'final_answer'), prepare='_recompute_execution')
    def solve(self):
        steps = []
        bits = []
        for rank, index in enumerate(self.nn, 1):
            x, y, lab = self.train[index]
            dist = manhattan((x, y), self.query)
            bits.append(f"{index + 1}/{lab}/d={dist}")
            steps.append(texts.t(
                "s5", self.language, rank=rank, index=index + 1, label=lab, dist=dist,
            ))
        if self.task_type == "label":
            steps.append(texts.t("s3", self.language, v0=", ".join(bits), label=self.label))
            self.final_answer = self.label
        else:
            steps.append(texts.t("s4", self.language, nearest_index=self.nearest_index, v1=", ".join(bits)))
            self.final_answer = str(self.nearest_index)
        steps.append(texts.common("answer_line", self.language, answer=self.final_answer))
        self.solution_steps = steps

    def verify(self, prediction: str) -> float:
        self.solve()
        if self.task_type == "label":
            return U.verify_label(prediction, [self.label])
        return U.verify_int(prediction, int(self.nearest_index))

    @classmethod
    def generate_random_task(cls, language="ru", detail_level=3, difficulty=5,
                             reasoning_mode=False, augment=True, **kwargs):
        task = cls(language=language, detail_level=detail_level, difficulty=difficulty,
                   reasoning_mode=reasoning_mode, augment=augment, **kwargs)
        task.solve()
        return task
