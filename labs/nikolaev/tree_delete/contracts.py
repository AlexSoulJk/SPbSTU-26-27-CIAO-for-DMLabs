
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(Enum):
    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True)
class StartInput:
    values: tuple[int, ...]
    key: int
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True)
class TreeSnapshot:
    nodes: tuple[tuple[int, int | None, int | None, int | None], ...]
    root: int | None
    current: int | None
    phase: str
    message: str
    finished: bool
    ticks: int = 0


@dataclass(frozen=True)
class DataPresentation:
    snapshot: TreeSnapshot


@dataclass(frozen=True)
class ControlsPresentation:
    init_enabled: bool
    next_enabled: bool
    inputs_enabled: bool
    run_enabled: bool


@dataclass(frozen=True)
class StatusPresentation:
    text: str


__all__ = [
    "CalculationMode",
    "StartInput",
    "TreeSnapshot",
    "DataPresentation",
    "ControlsPresentation",
    "StatusPresentation",
]
