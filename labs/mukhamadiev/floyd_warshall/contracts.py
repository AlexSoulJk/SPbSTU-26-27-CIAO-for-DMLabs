"""Типы данных и сообщений для визуализатора Флойда - Уоршелла."""

from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


Weight = int | None
Matrix = tuple[tuple[Weight, ...], ...]
MAX_VERTICES = 8


class CalculationMode(str, Enum):
    STEP_BY_STEP = "По шагам"
    AUTOMATIC = "Автоматически"


class FramePhase(str, Enum):
    INITIAL = "initial"
    STEP = "step"
    FINISHED = "finished"
    NEGATIVE_CYCLE = "negative_cycle"
    RESET = "reset"

    @property
    def terminal(self) -> bool:
        return self in (FramePhase.FINISHED, FramePhase.NEGATIVE_CYCLE)


@dataclass(frozen=True, slots=True)
class StartRequest:
    """Исходная матрица весов и выбранный режим выполнения."""

    weights: Matrix
    mode: CalculationMode = CalculationMode.STEP_BY_STEP

    def __post_init__(self) -> None:
        size = len(self.weights)
        if not 1 <= size <= MAX_VERTICES:
            raise ValueError(f"Матрица должна содержать от 1 до {MAX_VERTICES} вершин.")
        if any(len(row) != size for row in self.weights):
            raise ValueError("Матрица весов должна быть квадратной.")
        if any(
            value is not None and type(value) is not int
            for row in self.weights
            for value in row
        ):
            raise ValueError("Каждый вес должен быть целым числом или символом ∞.")


@dataclass(frozen=True, slots=True)
class CellCheck:
    """Данные одной проверки D[i, j] через промежуточную вершину k."""

    via: int
    source: int
    target: int
    previous: Weight
    left: Weight
    right: Weight
    candidate: Weight
    result: Weight
    changed: bool


@dataclass(frozen=True, slots=True)
class FloydFrame:
    """Неизменяемый снимок матриц расстояний, предшественников и текущего шага."""

    distances: Matrix
    predecessors: Matrix
    phase: FramePhase
    checks_done: int
    total_checks: int
    check: CellCheck | None = None
    negative_vertices: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Состояние кнопок и полей ввода окна."""

    start_enabled: bool
    next_enabled: bool
    reset_enabled: bool
    inputs_enabled: bool
    mode_enabled: bool


__all__ = [
    "CalculationMode",
    "CellCheck",
    "ControlsPresentation",
    "FloydFrame",
    "FramePhase",
    "Matrix",
    "MAX_VERTICES",
    "StartRequest",
    "Weight",
]
