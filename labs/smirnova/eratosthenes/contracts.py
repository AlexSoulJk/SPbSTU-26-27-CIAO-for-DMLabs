"""DTO лабораторной работы: Решето Эратосфена."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ExecutionMode(str, Enum):
    """Режим выполнения алгоритма «Решето Эратосфена»."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class SnapshotPhase(str, Enum):
    """Фаза доменного снимка, передаваемого из Controller во View."""

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    n: int
    mode: ExecutionMode


@dataclass(frozen=True, slots=True)
class StepRecord:
    step_index: int
    prime: int
    visited_multiples: tuple[int, ...]
    newly_crossed: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class EratosthenesSnapshot:
    n: int
    remaining: tuple[int, ...]
    primes: tuple[int, ...]
    crossed: tuple[int, ...]
    current_x: int | None
    last_y: int | None
    last_crossed: tuple[int, ...]
    step_count: int
    outer_ticks: int
    inner_ticks: int
    tick_count: int
    history: tuple[StepRecord, ...]
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    n: int
    remaining: tuple[int, ...]
    primes: tuple[int, ...]
    crossed: tuple[int, ...]
    current_x: int | None
    last_y: int | None
    last_crossed: tuple[int, ...]
    step_count: int
    outer_ticks: int
    inner_ticks: int
    tick_count: int
    history: tuple[StepRecord, ...]
    completed: bool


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
    "DataPresentation",
    "EratosthenesSnapshot",
    "ExecutionMode",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepRecord",
]