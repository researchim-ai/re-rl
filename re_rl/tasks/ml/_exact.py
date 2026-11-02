"""Точные дроби для задач машинного обучения.

Ответы сравниваются как ``fractions.Fraction``, а не как float: ``3/2`` и ``1.5``
совпадают, ``0.33`` не считается равным ``1/3``.
"""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Optional

from re_rl.tasks.math._verify_utils import extract_answer_text


def fmt_fraction(value: Fraction) -> str:
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def parse_fraction(prediction: str) -> Optional[Fraction]:
    """Parse a complete exact scalar; contradictory extra numbers are rejected."""
    from re_rl.tasks.i18n import common_text
    txt = extract_answer_text(prediction).strip().replace("−", "-").replace(",", ".")
    for language in ('ru', 'en'):
        prefix = common_text('inline.answer_prefix', language, augment=False)
        if txt.casefold().startswith(prefix.casefold()):
            txt = txt[len(prefix):].strip()
            break
    if len(txt)>4096:
        return None
    number = r'[+-]?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,4})?'
    if re.fullmatch(number, txt) is None and re.fullmatch(r'[+-]?[0-9]+\s*/\s*[+-]?[0-9]+', txt) is None:
        return None
    try:
        return Fraction(re.sub(r'\s+', '', txt))
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


def verify_fraction(prediction: str, truth: Fraction) -> float:
    got = parse_fraction(prediction)
    if got is None:
        return 0.0
    return 1.0 if got == Fraction(truth) else 0.0
