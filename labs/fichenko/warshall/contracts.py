"""DTO лабораторной «Алгоритм Уоршалла»: общие типы Controller, View и Window."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

Matrix = tuple[tuple[int, ...], ...]
"""Квадратная матрица из 0 и 1 в неизменяемом виде."""


class StepKind(str, Enum):
    """Что произошло на шаге, который Controller передал во View."""

    INIT = "init"
    UPDATE = "update"
    KEEP = "keep"
    FINISH = "finish"


class CalculationMode(str, Enum):
    """Режим вычисления, выбранный пользователем при загрузке матрицы."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Исходное отношение R и режим вычисления, выбранные пользователем."""

    relation: Matrix
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True, slots=True)
class WarshallSnapshot:
    """Параметр команды draw(T, i, j, k) из текстовой нотации Controller.

    ``k`` — номер столбца, который только что обработан (в нотации Controller
    счётчик увеличивается до ``draw``, поэтому здесь передаётся уже
    обработанное значение, а не увеличенное).
    """

    matrix: Matrix
    i: int
    j: int
    k: int
    kind: StepKind


@dataclass(frozen=True, slots=True)
class DataPresentation:
    """Что показать в матрицах и в подсветке псевдокода."""

    relation: Matrix
    matrix: Matrix
    kind: StepKind
    i: int
    j: int
    k: int


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Доступность кнопок «Загрузить» и «Шаг» и полей исходных данных с режимом."""

    init_enabled: bool
    next_enabled: bool
    inputs_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


__all__ = [
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "Matrix",
    "StartInput",
    "StatusPresentation",
    "StepKind",
    "WarshallSnapshot",
]
