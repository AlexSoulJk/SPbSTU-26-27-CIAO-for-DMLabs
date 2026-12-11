from dataclasses import dataclass
from enum import Enum
from math import inf


INF = inf


class CalculationMode(str, Enum):
    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True)
class StartInput:
    W: tuple[tuple[float, ...], ...]
    s: int
    mode: CalculationMode


@dataclass(frozen=True)
class GraphSnapshot:
    p: int
    s: int

    W: tuple[tuple[float, ...], ...]

    T: tuple[float, ...]
    Pi: tuple[int, ...]
    inQ: tuple[int, ...]

    u: int
    qsize: int

    tick_count: int
    view_tick_count: int


@dataclass(frozen=True)
class Controls:
    running: bool
    next_enabled: bool


@dataclass(frozen=True)
class Completion:
    ticks: int


@dataclass(frozen=True)
class Status:
    message: str


def format_weight(value):
    if value == INF:
        return "∞"

    return f"{value:g}"


def validate_matrix(matrix, s):
    p = len(matrix)

    if p == 0:
        raise ValueError("Граф должен содержать вершины.")

    if not 1 <= s <= p:
        raise ValueError("Некорректный номер источника.")

    result = []

    for i, row in enumerate(matrix):
        if len(row) != p:
            raise ValueError("Матрица должна быть квадратной.")

        values = []

        for j, value in enumerate(row):
            value = float(value)

            if value != value or value < 0:
                raise ValueError("Недопустимый вес дуги.")

            if i == j and value != INF:
                raise ValueError("На диагонали должна быть INF.")

            values.append(value)

        result.append(tuple(values))

    return tuple(result)


def example_graph():
    return (
        (INF, 4, 2, INF, INF),
        (4, INF, 1, 5, INF),
        (2, 1, INF, 8, 10),
        (INF, 5, 8, INF, 2),
        (INF, INF, 10, 2, INF),
    )