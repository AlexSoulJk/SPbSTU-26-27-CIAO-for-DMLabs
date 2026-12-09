"""Читает матрицу длин рёбер из поля ввода и из консоли."""

from fractions import Fraction
from math import inf

from .contracts import StartInput, Weight


EXAMPLE_MATRIX = """∞ 2 5 ∞ ∞
2 ∞ 3 3 ∞
5 3 ∞ 3 6
∞ 3 3 ∞ 1
∞ ∞ 6 1 ∞"""

_NO_EDGE = {"∞", "inf", "+inf", "-", "—"}


def parse_input(text: str, vertex: str) -> StartInput:
    try:
        start = int(vertex)
    except ValueError:
        raise ValueError("Введите номер начальной вершины целым числом.") from None

    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or any(len(row) != len(rows) for row in rows):
        raise ValueError("Матрица должна быть квадратной. Введите одну строку на вершину, числа разделяйте пробелами.")

    matrix: list[tuple[Weight, ...]] = []
    for i, row in enumerate(rows):
        weights: list[Weight] = []
        for j, cell in enumerate(row):
            if cell.lower() in _NO_EDGE:
                weight = inf
            else:
                try:
                    weight = Fraction(cell.replace("−", "-").replace(",", "."))
                except (ValueError, ZeroDivisionError):
                    raise ValueError(f"Некорректный вес в строке {i + 1}, столбце {j + 1}.") from None
            weights.append(inf if i == j and weight == 0 else weight)
        matrix.append(tuple(weights))

    return StartInput(tuple(matrix), start)
