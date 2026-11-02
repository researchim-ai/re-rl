"""ConfusionMetricsTask — метрики бинарной классификации.

Подтипы: ``tp``, ``precision``, ``recall``, ``f1``.
Доли считаются точно: precision = tp / (tp + fp), recall = tp / (tp + fn),
F1 = 2 tp / (2 tp + fp + fn). Если знаменатель нулевой, выборка пересобирается.
"""
from re_rl.tasks.i18n import TaskTexts
texts = TaskTexts(__file__)


import random
from re_rl.tasks.execution_trace import ExecutionTrace
from re_rl.tasks.recomputed_execution import verify_scalar
from fractions import Fraction
from typing import Any, ClassVar, Dict, List

from re_rl.tasks.base_task import BaseMathTask, OutputFormat
from re_rl.tasks.math.logic import _logic_utils as U
from re_rl.tasks.ml._exact import fmt_fraction, verify_fraction


def counts(y_true: List[int], y_pred: List[int]) -> Dict[str, int]:
    tp = fp = fn = tn = 0
    for t, p in zip(y_true, y_pred):
        if t == 1 and p == 1:
            tp += 1
        elif t == 0 and p == 1:
            fp += 1
        elif t == 1 and p == 0:
            fn += 1
        else:
            tn += 1
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn}


class ConfusionMetricsTask(BaseMathTask):
    TASK_TYPE = "confusion_metrics"
    TASK_TYPES = ["tp", "precision", "recall", "f1"]

    DIFFICULTY_PRESETS: ClassVar[Dict[int, Dict[str, Any]]] = {
        1: {"n": 6}, 2: {"n": 6}, 3: {"n": 8}, 4: {"n": 8}, 5: {"n": 10},
        6: {"n": 10}, 7: {"n": 12}, 8: {"n": 12}, 9: {"n": 14}, 10: {"n": 16},
    }

    def __init__(self, task_type: str = None, language="ru", detail_level=3, difficulty=5,
                 output_format: OutputFormat = "text", reasoning_mode=False, augment=True, **kwargs):
        p = self._interpolate_difficulty(difficulty)
        self.n = int(p["n"])
        self.task_type = (task_type or random.choice(self.TASK_TYPES)).lower()
        self.augment = augment
        if self.task_type not in self.TASK_TYPES:
            raise ValueError('unknown_task_type')
        given_true, given_pred = kwargs.get('y_true'), kwargs.get('y_pred')
        if given_true is None and given_pred is None:
            self._build()
        else:
            if given_true is None or given_pred is None:
                raise ValueError('both_label_arrays_are_required')
            self.y_true, self.y_pred = list(given_true), list(given_pred)
            self.n = len(self.y_true)
            self._calculate()
        super().__init__(description=self._descr(language), language=language,
                         detail_level=detail_level, output_format=output_format,
                         reasoning_mode=reasoning_mode)

    def _ok(self, c: Dict[str, int]) -> bool:
        if self.task_type == "precision":
            return c["tp"] + c["fp"] > 0
        if self.task_type == "recall":
            return c["tp"] + c["fn"] > 0
        if self.task_type == "f1":
            return 2 * c["tp"] + c["fp"] + c["fn"] > 0
        return True

    def _build(self):
        for _ in range(40):
            self.y_true = [random.randint(0, 1) for _ in range(self.n)]
            self.y_pred = [random.randint(0, 1) for _ in range(self.n)]
            self.c = counts(self.y_true, self.y_pred)
            if self._ok(self.c):
                break
        else:
            self.y_true = [1, 1, 0, 0, 1, 0]
            self.y_pred = [1, 0, 0, 1, 1, 0]
            self.c = counts(self.y_true, self.y_pred)
        self._calculate()

    def _calculate(self):
        if not self.y_true or len(self.y_true) != len(self.y_pred):
            raise ValueError('label_arrays_must_have_equal_positive_lengths')
        if any(type(v) is not int or v not in (0, 1) for v in self.y_true + self.y_pred):
            raise ValueError('binary_integer_labels_required')
        self.c = counts(self.y_true, self.y_pred)
        if not self._ok(self.c):
            raise ValueError('undefined_metric_denominator')
        tp, fp, fn = self.c["tp"], self.c["fp"], self.c["fn"]
        if self.task_type == "tp":
            self.answer_frac = Fraction(tp)
        elif self.task_type == "precision":
            self.answer_frac = Fraction(tp, tp + fp)
        elif self.task_type == "recall":
            self.answer_frac = Fraction(tp, tp + fn)
        else:
            self.answer_frac = Fraction(2 * tp, 2 * tp + fp + fn)

    def _descr(self, language):
        yt = " ".join(map(str, self.y_true))
        yp = " ".join(map(str, self.y_pred))
        names = {
            "tp": ((texts.t('s2', language))),
            "precision": ((texts.t('s3', language))),
            "recall": ((texts.t('s4', language))),
            "f1": ((texts.t('s5', language))),
        }[self.task_type]
        extra = texts.t("s6", language) if self.task_type != "tp" else ""
        return ((texts.t('s0', language, yt=yt, yp=yp, names=names, extra=extra)))

    def solve(self):
        self.__dict__.pop('c', None)
        self.__dict__.pop('answer_frac', None)
        trace = ExecutionTrace()
        trace.watch_object(self, ('c', 'answer_frac'))
        trace.call(self._calculate)
        c = self.c
        shown = fmt_fraction(self.answer_frac)
        step = ((texts.t('s1', self.language, v0=c['tp'], v1=c['fp'], v2=c['fn'], v3=c['tn'], shown=shown)))
        self.solution_steps = [step, ((texts.common('answer_line', self.language, answer=shown)))]
        self.final_answer = shown
        trace.finish(self, dict(y_true=self.y_true, y_pred=self.y_pred, task_type=self.task_type))

    def verify(self, prediction: str) -> float:
        self.solve()
        return verify_scalar(prediction, self.answer_frac, self.language)

    @classmethod
    def generate_random_task(cls, language="ru", detail_level=3, difficulty=5,
                             reasoning_mode=False, augment=True, **kwargs):
        task = cls(language=language, detail_level=detail_level, difficulty=difficulty,
                   reasoning_mode=reasoning_mode, augment=augment, **kwargs)
        task.solve()
        return task
