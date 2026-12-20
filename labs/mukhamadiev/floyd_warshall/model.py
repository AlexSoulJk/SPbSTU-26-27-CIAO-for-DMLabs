"""Чистые функции для разбора матрицы и алгоритма Флойда - Уоршелла."""

from __future__ import annotations
from collections.abc import Sequence
from .contracts import MAX_VERTICES, Matrix, Weight


DEFAULT_MATRIX = (
    "0 6 ∞ 15 ∞\n"
    "∞ 0 -2 ∞ 9\n"
    "∞ ∞ 0 3 ∞\n"
    "∞ ∞ ∞ 0 4\n"
    "2 ∞ ∞ ∞ 0"
)


def parse_matrix(source: str) -> Matrix:
    """Преобразует текстовую квадратную матрицу в кортеж кортежей.
    Каждая непустая строка - отдельная строка матрицы. Значения можно
    разделять пробелами, запятыми или точками с запятой. ∞, INF и «-»
    обозначают отсутствие прямой дуги.
    """

    lines = [line.strip() for line in source.splitlines() if line.strip()]
    if not 1 <= len(lines) <= MAX_VERTICES:
        raise ValueError(f"Введите от 1 до {MAX_VERTICES} строк матрицы.")

    rows: list[tuple[Weight, ...]] = []
    for row_number, line in enumerate(lines, start=1):
        tokens = line.replace(",", " ").replace(";", " ").replace("−", "-").split()
        if len(tokens) != len(lines):
            raise ValueError(
                f"В строке {row_number} должно быть {len(lines)} значений, "
                f"получено {len(tokens)}."
            )

        values: list[Weight] = []
        for token in tokens:
            if token.casefold() in {"∞", "inf", "+inf", "-"}:
                values.append(None)
                continue
            try:
                value = int(token)
            except ValueError as error:
                raise ValueError(
                    f"Строка {row_number}: «{token}» не является целым весом или ∞."
                ) from error
            values.append(value)
        rows.append(tuple(values))

    return tuple(rows)


def initialize_distances(weights: Matrix) -> list[list[Weight]]:
    """Копирует матрицу и учитывает пустой путь длины 0 на диагонали."""

    distances = [list(row) for row in weights]
    for vertex, row in enumerate(distances):
        diagonal = row[vertex]
        if diagonal is None:
            row[vertex] = 0
        else:
            row[vertex] = min(0, diagonal)
    return distances


def initialize_predecessors(weights: Matrix) -> list[list[int | None]]:
    """Начальная матрица предшественников для существующих дуг.
    Значение P[i][j] - предыдущая вершина перед j на известном пути из i.
    Для прямой дуги i -> j таким предшественником является сама вершина i.
    """

    size = len(weights)
    return [
        [source if source != target and value is not None else None
         for target, value in enumerate(row)]
        for source, row in enumerate(weights)
    ]


def run_floyd_warshall_details(
    weights: Matrix,
) -> tuple[Matrix, Matrix, tuple[int, ...]]:
    """Выполняет алгоритм и возвращает расстояния, предшественников и циклы."""

    distances = initialize_distances(weights)
    predecessors = initialize_predecessors(weights)
    size = len(distances)

    for via in range(size):
        for source in range(size):
            for target in range(size):
                left = distances[source][via]
                right = distances[via][target]
                if left is None or right is None:
                    continue
                candidate = left + right
                previous = distances[source][target]
                if previous is None or candidate < previous:
                    distances[source][target] = candidate
                    predecessors[source][target] = predecessors[via][target]

    negative_vertices = tuple(
        vertex
        for vertex in range(size)
        if distances[vertex][vertex] is not None
        and distances[vertex][vertex] < 0
    )
    return (
        tuple(tuple(row) for row in distances),
        tuple(tuple(row) for row in predecessors),
        negative_vertices,
    )


def run_floyd_warshall(weights: Matrix) -> tuple[Matrix, tuple[int, ...]]:
    """Возвращает только матрицу расстояний и список отрицательных циклов."""

    distances, _predecessors, negative_vertices = run_floyd_warshall_details(weights)
    return distances, negative_vertices


__all__ = [
    "DEFAULT_MATRIX",
    "initialize_distances",
    "initialize_predecessors",
    "parse_matrix",
    "run_floyd_warshall",
    "run_floyd_warshall_details",
]
