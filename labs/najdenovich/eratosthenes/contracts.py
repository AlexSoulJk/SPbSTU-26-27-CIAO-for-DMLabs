"""DTO/модель для решета Эратосфена."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple


class SnapshotPhase(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True)
class StartInput:
    n: int


@dataclass(frozen=True)
class SieveSnapshot:
    n: int
    remaining: Tuple[int, ...]
    primes: Tuple[int, ...]
    crossed: Tuple[int, ...]
    current_x: Optional[int]
    current_y: Optional[int]
    phase: SnapshotPhase
    ticks: int = 0
    steps: int = 0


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
    "ControlsPresentation",
    "SieveSnapshot",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
]