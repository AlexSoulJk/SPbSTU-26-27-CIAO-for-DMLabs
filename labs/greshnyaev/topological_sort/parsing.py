"""Разбор полей ввода топологической сортировки для Tkinter и Streamlit."""

from __future__ import annotations

import re

from .contracts import StartInput, matrix_as_text

MAX_VISUAL_N = 10
DEFAULT_N = 4
DEFAULT_ORDER = (4, 3, 2, 1)
DEFAULT_RELATION = (
    1, 0, 1, 1,
    0, 1, 1, 1,
    0, 0, 1, 0,
    0, 0, 0, 1,
)
DEFAULT_MATRIX_TEXT = matrix_as_text(DEFAULT_N, DEFAULT_RELATION)
DEFAULT_ORDER_TEXT = ", ".join(map(str, DEFAULT_ORDER))


def parse_permutation(text: str, n: int) -> tuple[int, ...]:
    raw = text.strip()
    if not raw:
        raise ValueError("Введите перестановку L — n чисел через запятую или пробел")
    tokens = [token for token in re.split(r"[\s,;]+", raw) if token]
    try:
        values = tuple(int(token) for token in tokens)
    except ValueError as error:
        raise ValueError("L должна состоять из целых чисел") from error
    if len(values) != n:
        raise ValueError(f"L должна содержать ровно n = {n} чисел")
    return values


def parse_matrix(text: str, n: int) -> tuple[int, ...]:
    rows = [row.strip() for row in re.split(r"[\r\n;]+", text) if row.strip()]
    if len(rows) != n:
        raise ValueError(
            f"В матрице R должно быть {n} строк, а получено {len(rows)}"
        )
    values: list[int] = []
    for row_number, row in enumerate(rows, 1):
        compact = re.sub(r"[\s,|]+", "", row)
        if len(compact) == n and set(compact) <= {"0", "1"}:
            cells = list(compact)
        else:
            cells = [cell for cell in re.split(r"[\s,|]+", row) if cell]
            if len(cells) != n:
                raise ValueError(
                    f"В строке {row_number} матрицы R должно быть {n} значений 0/1"
                )
        for cell in cells:
            if cell not in {"0", "1"}:
                raise ValueError(
                    f"В строке {row_number} матрицы R допустимы только 0 и 1"
                )
            values.append(int(cell))
    return tuple(values)


def parse_input(
    n_text: str,
    order_text: str,
    matrix_text: str,
    *,
    mode=None,
) -> StartInput:
    """Собирает проверенный StartInput из трёх текстовых полей."""

    raw_n = n_text.strip()
    try:
        n = int(raw_n)
    except ValueError as error:
        raise ValueError("n должно быть целым числом от 1 до 10") from error
    if n < 1:
        raise ValueError("n должно быть целым числом от 1 до 10")
    if n > MAX_VISUAL_N:
        raise ValueError(
            f"Для визуализации выберите n ≤ {MAX_VISUAL_N}: иначе матрица n×n слишком велика"
        )
    order = parse_permutation(order_text, n)
    relation = parse_matrix(matrix_text, n)
    arguments = {"n": n, "order": order, "relation": relation}
    if mode is not None:
        arguments["mode"] = mode
    return StartInput(**arguments)


__all__ = [
    "DEFAULT_MATRIX_TEXT",
    "DEFAULT_N",
    "DEFAULT_ORDER",
    "DEFAULT_ORDER_TEXT",
    "DEFAULT_RELATION",
    "MAX_VISUAL_N",
    "parse_input",
    "parse_matrix",
    "parse_permutation",
]

