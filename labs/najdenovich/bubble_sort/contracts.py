"""DTO/модель для BubbleSort."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Tuple


class SnapshotPhase(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True)
class StartInput:
    A: Tuple[int, ...]


@dataclass(frozen=True)
class ArraySnapshot:
    A: Tuple[int, ...]
    i: int
    j: int
    phase: SnapshotPhase
    ticks: int = 0


@dataclass(frozen=True)
class ControlsPresentation:
    inputs_enabled: bool
    start_step_enabled: bool
    start_auto_enabled: bool
    step_enabled: bool
    reset_enabled: bool


@dataclass(frozen=True)
class StatusPresentation:
    text: str
    color: str


__all__ = [
    "ArraySnapshot",
    "ControlsPresentation",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
]