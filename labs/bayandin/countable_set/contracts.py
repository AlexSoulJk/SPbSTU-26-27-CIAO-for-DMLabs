"""DTO алгоритма перечисления конечных подмножеств натуральных чисел."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class SnapshotPhase(str, Enum):

    IDLE = "idle"
    RUNNING = "running"


@dataclass(frozen=True, slots=True)
class SubsetSnapshot:

    n: int
    extracted: tuple[int, ...] | None
    current_subset: tuple[int, ...]
    queue: tuple[tuple[int, ...], ...]
    step_count: int
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:

    n: int
    extracted: tuple[int, ...] | None
    current_subset: tuple[int, ...] | None
    queue: tuple[tuple[int, ...], ...]
    history: tuple[tuple[int, ...], ...]
    step_count: int


@dataclass(frozen=True, slots=True)
class ControlsPresentation:

    start_enabled: bool
    next_enabled: bool
    reset_enabled: bool
    finish_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:

    text: str


__all__ = [
    "ControlsPresentation",
    "DataPresentation",
    "SnapshotPhase",
    "StatusPresentation",
    "SubsetSnapshot",
]