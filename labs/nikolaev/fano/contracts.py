
"""Типизированные контракты лабораторной работы Фано."""

from dataclasses import dataclass
from enum import Enum


class CalculationMode(Enum):
    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True)
class StartInput:
    symbols: tuple[tuple[str, float], ...]
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True)
class SplitRequest:
    probabilities: tuple[float, ...]


@dataclass(frozen=True)
class SplitResult:
    position: int
    left_sum: float
    right_sum: float


@dataclass(frozen=True)
class FanoSnapshot:
    symbols: tuple
    phase: str
    message: str
    finished: bool
    split_left: tuple = ()
    split_right: tuple = ()
    ticks: int = 0


@dataclass(frozen=True)
class DataPresentation:
    snapshot: FanoSnapshot


@dataclass(frozen=True)
class StatusPresentation:
    text: str


@dataclass(frozen=True)
class ControlsPresentation:
    init_enabled: bool
    next_enabled: bool
    inputs_enabled: bool
    run_enabled: bool
