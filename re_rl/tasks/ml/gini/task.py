"""GiniSplitTask — прирост чистоты по критерию Джини (CART).

Джини G = 1 - sum (c/n)^2 = (n^2 - sum c^2) / n^2 — точная дробь при любых
целых кратностях. Прирост = G(родитель) - (nL/n) G(лево) - (nR/n) G(право).

Подтипы:
- ``gain``         — прирост Джини одного бинарного признака;
- ``best_feature`` — какой из двух признаков даёт больший прирост (A или B).
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from fractions import Fraction
from typing import Any, ClassVar, Dict, List, Sequence, Tuple

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U
from re_rl.tasks.ml._exact import fmt_fraction, verify_fraction

Row = Tuple[int, int, int]  # y, fA, fB


def gini(counts: Sequence[int]) -> Fraction:
    n = sum(counts)
    if n == 0:
        return Fraction(0)
    return Fraction(n * n - sum(c * c for c in counts), n * n)


def class_counts(rows: Sequence[Row], pred) -> Tuple[int, int]:
    neg = sum(1 for row in rows if row[0] == 0 and pred(row))
    pos = sum(1 for row in rows if row[0] == 1 and pred(row))
    return neg, pos


def gini_gain(rows: Sequence[Row], feature: int, events=None) -> Fraction:
    """Compute exact gain and optionally retain the mathematical calculation."""
    parent = class_counts(rows, lambda r: True)
    left = class_counts(rows, lambda r: r[feature] == 0)
    right = class_counts(rows, lambda r: r[feature] == 1)
    n, nl, nr = sum(parent), sum(left), sum(right)
    parent_impurity = gini(parent)
    if events is not None:
        events.append(dict(operation='parent', feature=feature, counts=parent, n=n,
                           impurity=parent_impurity))
    weighted = []
    for value, counts in enumerate((left, right)):
        size = sum(counts)
        impurity = gini(counts)
        weight = Fraction(size, n) if n else Fraction(0)
        contribution = weight * impurity
        weighted.append(contribution)
        if events is not None:
            events.append(dict(operation='branch', feature=feature, value=value,
                               rows=[i for i,row in enumerate(rows,1) if row[feature] == value],
                               counts=counts, n=size, total=n, impurity=impurity,
                               weight=weight, contribution=contribution))
    result = parent_impurity - sum(weighted) if n and nl and nr else Fraction(0)
    if events is not None:
        events.append(dict(operation='gain', feature=feature, parent=parent_impurity,
                           left=weighted[0], right=weighted[1], result=result,
                           empty=not n or not nl or not nr))
    return result


from re_rl.tasks.solver_execution import recorded_solver


class GiniSplitTask(BaseMathTask):
    TASK_TYPE = "gini_split"
    TASK_TYPES = ["gain", "best_feature"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 4}, 2: {"n": 4}, 3: {"n": 6}, 4: {"n": 6}, 5: {"n": 8},
        6: {"n": 8}, 7: {"n": 10}, 8: {"n": 10}, 9: {"n": 12}, 10: {"n": 12},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.n = int(p["n"])
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        self._build()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _sample_rows(self) -> List[Row]:
        rows = []
        for _ in range(self.n):
            rows.append((random.randint(0, 1), random.randint(0, 1), random.randint(0, 1)))
        return rows

    def _build(self):
        self.rows = self._sample_rows()
        self.gain_a = gini_gain(self.rows, 1)
        self.gain_b = gini_gain(self.rows, 2)
        if self.task_type == "best_feature":
            for _ in range(40):
                if self.gain_a != self.gain_b and min(self.gain_a, self.gain_b) >= 0:
                    break
                self.rows = self._sample_rows()
                self.gain_a = gini_gain(self.rows, 1)
                self.gain_b = gini_gain(self.rows, 2)
            if self.gain_a == self.gain_b:
                # Учебный разрез: A идеально отделяет классы, B постоянен.
                half = self.n // 2
                self.rows = [(0, 0, 0) for _ in range(half)] + [(1, 1, 0) for _ in range(self.n - half)]
                self.gain_a = gini_gain(self.rows, 1)
                self.gain_b = gini_gain(self.rows, 2)
            self.answer_label = "A" if self.gain_a > self.gain_b else "B"
        else:
            self.answer_frac = self.gain_a

    def _table(self) -> str:
        lines = ["y fA fB"]
        for y, a, b in self.rows:
            lines.append(f"{y} {a} {b}")
        return "\n".join(lines)

    def _descr(self, language):
        table = self._table()
        rule = ((texts.t('s0', language)))
        if self.task_type == "gain":
            ask = ((texts.t('s1', language, table=table)))
        else:
            ask = ((texts.t('s2', language, table=table)))
        return f"{rule}\n{ask}"

    def _recompute_execution(self):
        self.gini_steps = []
        self.gain_a = gini_gain(self.rows, 1, self.gini_steps)
        self.gain_b = gini_gain(self.rows, 2, self.gini_steps if self.task_type == 'best_feature' else None)
        self.answer_label = "A" if self.gain_a > self.gain_b else "B"
        self.answer_frac = self.gain_a

    @recorded_solver(('rows', 'task_type'), derived=('gain_a', 'gain_b', 'answer_label', 'answer_frac', 'gini_steps', 'final_answer'), prepare='_recompute_execution')
    def solve(self):
        self.solution_steps = []
        for event in self.gini_steps:
            feature = 'fA' if event['feature'] == 1 else 'fB'
            if event['operation'] == 'parent':
                values = dict(feature=feature, n=event['n'], c0=event['counts'][0],
                              c1=event['counts'][1], impurity=fmt_fraction(event['impurity']))
                for key in ('parent_counts', 'parent_gini') if event['n'] else ('empty_parent',):
                    self.solution_steps.append(texts.t(key, self.language, **values))
            elif event['operation'] == 'branch':
                values = dict(feature=feature, value=event['value'], rows=event['rows'],
                              n=event['n'], total=event['total'], c0=event['counts'][0], c1=event['counts'][1],
                              impurity=fmt_fraction(event['impurity']), weight=fmt_fraction(event['weight']),
                              contribution=fmt_fraction(event['contribution']))
                for key in ('branch_rows', 'branch_gini', 'branch_weight') if event['n'] else ('empty_branch',):
                    self.solution_steps.append(texts.t(key, self.language, **values))
            elif event['operation'] == 'gain':
                if not event['empty']:
                    self.solution_steps.append(texts.t('weighted_total', self.language, feature=feature,
                        left=fmt_fraction(event['left']), right=fmt_fraction(event['right']),
                        weighted=fmt_fraction(event['left'] + event['right'])))
                self.solution_steps.append(texts.t('empty_gain' if event['empty'] else 'gain', self.language,
                    feature=feature, parent=fmt_fraction(event['parent']), left=fmt_fraction(event['left']),
                    right=fmt_fraction(event['right']), result=fmt_fraction(event['result'])))
        if self.task_type == 'gain':
            self.final_answer = fmt_fraction(self.gain_a)
        else:
            self.final_answer = self.answer_label
            self.solution_steps.append(texts.t('compare', self.language, a=fmt_fraction(self.gain_a),
                b=fmt_fraction(self.gain_b), sign='>' if self.gain_a > self.gain_b else '<' if self.gain_a < self.gain_b else '=',
                answer=self.answer_label))
        self.solution_steps.append(texts.common('answer_line', self.language, answer=self.final_answer))

    def verify(self, prediction: str) -> float:
        self.solve()
        if self.task_type == "best_feature":
            return U.verify_label(prediction, [self.answer_label])
        return verify_fraction(prediction, self.gain_a)

    @classmethod
    def generate_random_task(cls, language="ru", detail_level=3, difficulty=5,
                             reasoning_mode=False, augment=True, **kwargs):
        task = cls(language=language, detail_level=detail_level, difficulty=difficulty,
                   reasoning_mode=reasoning_mode, augment=augment, **kwargs)
        task.solve()
        return task
