"""Данные, которыми обмениваются Controller, View и окно алгоритма Прима."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import inf

Weight = Fraction | float  # Значение float используется для ∞.
Matrix = tuple[tuple[Weight, ...], ...]
Edge = tuple[int, int]


@dataclass(frozen=True, slots=True)
class StartInput:
    matrix: Matrix
    start_vertex: int = 1

    def __post_init__(self) -> None:
        size = len(self.matrix)
        if not size or any(len(row) != size for row in self.matrix):
            raise ValueError("Матрица должна быть квадратной и непустой.")
        if not 1 <= self.start_vertex <= size:
            raise ValueError(f"Начальная вершина должна быть целым числом от 1 до {size}.")
        for i, row in enumerate(self.matrix):
            if row[i] != inf:
                raise ValueError("На диагонали матрицы должно быть ∞.")
            for j in range(i):
                if row[j] != self.matrix[j][i]:
                    raise ValueError(f"Матрица должна быть симметричной. Проверьте ячейки {i + 1},{j + 1} и {j + 1},{i + 1}.")
        reached = {self.start_vertex - 1}
        pending = list(reached)
        while pending:
            i = pending.pop()
            for j, weight in enumerate(self.matrix[i]):
                if weight != inf and j not in reached:
                    reached.add(j)
                    pending.append(j)
        if len(reached) != size:
            raise ValueError("Граф несвязный. Минимальный остов существует только для связного графа.")


@dataclass(frozen=True, slots=True)
class PrimSnapshot:
    """Параметры draw(i,S,T,a,b) вместе с матрицей для кадров View."""

    request: StartInput
    step: int
    vertices: frozenset[int]
    edges: tuple[Edge, ...]
    alpha: tuple[int, ...]
    beta: tuple[Weight, ...]

    @property
    def finished(self) -> bool:
        return self.step == len(self.request.matrix) - 1

    @property
    def total(self) -> Weight:
        return sum((self.request.matrix[u - 1][v - 1] for u, v in self.edges), Fraction())


def format_weight(weight: Weight) -> str:
    return "∞" if weight == inf else str(weight).replace("-", "−")
