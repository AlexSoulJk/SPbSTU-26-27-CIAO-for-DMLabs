"""Типы данных, которыми обмениваются Controller, View и Window."""

from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class RunMode(str, Enum):
    """Способ продвижения сортировки."""

    STEP_BY_STEP = "step_by_step"
    AUTOMATIC = "automatic"


class ExecutionPhase(str, Enum):
    """Фаза вычисления, передаваемая из Controller в View."""

    RUNNING = "running"
    COMPLETED = "completed"
    IDLE = "idle"


@dataclass(frozen=True, slots=True)
class StartRequest:
    """Входные данные одного запуска сортировки."""

    values: tuple[int, ...]
    mode: RunMode


@dataclass(frozen=True, slots=True)
class SortSnapshot:
    """Неизменяемый снимок алгоритма после одного сравнения или сброса."""

    values: tuple[int, ...]
    pass_index: int
    next_index: int
    compared_pair: tuple[int, int] | None
    left_before: int | None
    right_before: int | None
    swapped: bool | None
    sorted_suffix: int
    comparisons: int
    swaps: int
    phase: ExecutionPhase


@dataclass(frozen=True, slots=True)
class BoardPresentation:
    """Данные для отрисовки массива и пояснения последнего сравнения."""

    values: tuple[int, ...]
    active_pair: tuple[int, int] | None
    sorted_suffix: int
    pass_number: int
    comparisons: int
    swaps: int
    left_before: int | None
    right_before: int | None
    swapped: bool | None
    completed: bool


@dataclass(frozen=True, slots=True)
class ControlPresentation:
    """Состояния кнопок и полей ввода в окне."""

    start_enabled: bool
    next_visible: bool
    next_enabled: bool
    reset_enabled: bool
    inputs_enabled: bool
    mode_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    """Текстовая подсказка о текущем действии алгоритма."""

    title: str
    message: str
