"""Единственный пример и разбор текста матрицы."""

from __future__ import annotations

import re

from .contracts import Matrix

MAX_N = 10
"""Больше элементов плохо помещается на экран."""

EXAMPLE_RELATION = "0 1 0 0\n0 0 1 0\n0 0 0 1\n0 0 0 0"
"""Единственный пример: цепочка 1→2→3→4."""


def parse_relation(text: str) -> Matrix:
    """Текст -> квадратная матрица отношения из 0 и 1.

    Строка матрицы пишется как «0 1 0», «0,1,0» или слитно «010».
    Бросает ``ValueError`` с понятным сообщением.
    """

    rows: list[tuple[int, ...]] = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if re.fullmatch(r"[01]+", line):
            rows.append(tuple(int(char) for char in line))
            continue
        row: list[int] = []
        for token in (t for t in re.split(r"[\s,;]+", line) if t):
            if token not in ("0", "1"):
                raise ValueError(
                    f"Недопустимое значение «{token}»: в матрице отношения "
                    "могут быть только 0 и 1"
                )
            row.append(int(token))
        rows.append(tuple(row))
    if not rows:
        raise ValueError("Матрица пуста")
    size = len(rows)
    if size > MAX_N:
        raise ValueError(f"Слишком много элементов: {size} (максимум {MAX_N})")
    for number, row in enumerate(rows, 1):
        if len(row) != size:
            raise ValueError(
                f"Строка {number}: получено {len(row)} значений, а строк {size} "
                "(матрица должна быть квадратной)"
            )
    return tuple(rows)


__all__ = ["EXAMPLE_RELATION", "MAX_N", "parse_relation"]
