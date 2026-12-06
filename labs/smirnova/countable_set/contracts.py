"""DTO лабораторной работы: перечисление конечных подмножеств N."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


Subset = tuple[int, ...]


class ExecutionMode(str, Enum):
    """Режим запуска генератора подмножеств."""

    STEP_BY_STEP = "step_by_step"
    RUN_N_STEPS = "run_n_steps"


class SnapshotPhase(str, Enum):
    """Фаза снимка состояния, отправляемого из Controller во View."""

    IDLE = "idle"
    STEP_READY = "step_ready"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    mode: ExecutionMode
    target_steps: int


@dataclass(frozen=True, slots=True)
class CountableSetSnapshot:
    n: int
    queue: tuple[Subset, ...]
    extracted: Subset | None
    current: Subset | None
    history: tuple[Subset, ...]
    step_count: int
    n_incremented: bool
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    n: int
    queue: tuple[Subset, ...]
    extracted: Subset | None
    current: Subset | None
    history: tuple[Subset, ...]
    step_count: int
    n_incremented: bool


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    show_init: bool
    inputs_enabled: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    reset_enabled: bool
    show_finish: bool
    finish_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


__all__ = [
    "ControlsPresentation",
    "CountableSetSnapshot",
    "DataPresentation",
    "ExecutionMode",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "Subset",
]