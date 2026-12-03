"""Единственный пример и разбор текста списка."""

from __future__ import annotations

import re

from .contracts import List

MAX_LEN = 10
"""Больше элементов в одном списке плохо помещается на экран."""

MIN_VALUE, MAX_VALUE = -99, 999
"""Границы значений: иначе число не помещается в ячейку."""

EXAMPLE_A = "1 3 5 8"
EXAMPLE_B = "2 3 6"
"""Единственный пример: списки A и B."""


def parse_list(text: str, name: str = "список") -> List:
    """Текст -> строго возрастающий кортеж целых.

    Числа пишутся через пробел, запятую или «;». Пустая строка — пустое
    множество. Бросает ``ValueError`` с понятным сообщением.
    """

    values: list[int] = []
    for token in (t for t in re.split(r"[\s,;]+", text.strip()) if t):
        if not re.fullmatch(r"-?\d+", token):
            raise ValueError(f"{name}: «{token}» — не целое число")
        value = int(token)
        if not MIN_VALUE <= value <= MAX_VALUE:
            raise ValueError(
                f"{name}: значение {value} вне диапазона {MIN_VALUE}…{MAX_VALUE}"
            )
        if values and value <= values[-1]:
            raise ValueError(
                f"{name}: элементы должны строго возрастать "
                f"(после {values[-1]} идёт {value})"
            )
        values.append(value)
    if len(values) > MAX_LEN:
        raise ValueError(f"{name}: слишком много элементов: {len(values)} (максимум {MAX_LEN})")
    return tuple(values)


__all__ = [
    "EXAMPLE_A",
    "EXAMPLE_B",
    "MAX_LEN",
    "MAX_VALUE",
    "MIN_VALUE",
    "parse_list",
]
