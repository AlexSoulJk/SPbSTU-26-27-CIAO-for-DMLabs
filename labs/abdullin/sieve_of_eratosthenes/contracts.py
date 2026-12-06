"""Типизированные DTO для визуализатора «Решето Эратосфена»."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Режим выполнения алгоритма."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True, slots=True)
class StartInput:
    limit: int
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True, slots=True)
class SieveSnapshot:
    limit: int
    current_prime: int | None
    primes: tuple[int, ...]
    candidates: frozenset[int]
    crossed_now: tuple[int, ...]
    finished: bool


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
    inputs_enabled: bool
    mode_enabled: bool
