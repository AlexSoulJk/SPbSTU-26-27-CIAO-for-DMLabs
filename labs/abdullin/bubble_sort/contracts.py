"""Типизированные DTO для визуализатора «Сортировка пузырьком»."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Режим выполнения алгоритма."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True, slots=True)
class StartInput:
    values: tuple[int, ...]
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True, slots=True)
class BubbleSnapshot:
    values: tuple[int, ...]
    i: int
    compared_pair: tuple[int, int] | None
    swapped: bool
    finished: bool


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
    inputs_enabled: bool
    mode_enabled: bool
