
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

Matrix = tuple[tuple[int, ...], ...]


class RunMode(str, Enum):
    """Режим выполнения: ручной шаг или автоматическое продолжение."""
    STEP = "step"
    AUTOMATIC = "automatic"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Проверенные исходные параметры запуска автоматной программы."""
    matrix: Matrix
    mode: RunMode = RunMode.STEP


@dataclass(frozen=True, slots=True)
class WarshallSnapshot:
    """Снимок текущей матрицы замыкания и счётчиков Уоршалла."""
    original: Matrix
    closure: Matrix
    intermediate: int | None
    row: int | None
    column: int | None
    checked: int
    added: int
    controller_ticks: int
    finished: bool


@dataclass(frozen=True, slots=True)
class MatrixPresentation:
    """Данные для отрисовки обеих матриц и статистики вычислений."""
    original: Matrix
    closure: Matrix
    intermediate: int | None
    row: int | None
    column: int | None
    checked: int
    added: int
    controller_ticks: int
    view_ticks: int
    finished: bool


def parse_matrix(text: str) -> Matrix:
    """Проверяет квадратную бинарную матрицу для алгоритма Уоршалла."""
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows:
        raise ValueError("Введите непустую квадратную матрицу")
    size = len(rows)
    if not 1 <= size <= 12:
        raise ValueError("Допустим размер матрицы от 1 до 12")
    if any(len(row) != size for row in rows):
        raise ValueError("Матрица должна быть квадратной: одна строка на каждую вершину")
    if any(value not in {"0", "1"} for row in rows for value in row):
        raise ValueError("Элементы матрицы должны быть только 0 или 1")
    return tuple(tuple(int(v) for v in row) for row in rows)


def expected_ticks(n: int) -> tuple[int, int]:
    """Вычисляет ожидаемые счётчики tick по размерам задачи."""
    return n**3 + 2 * n**2 + 2 * n + 1, n**3 + 1
