"""Типизированные сообщения Controller, View и Window."""

from dataclasses import dataclass
from enum import Enum


class SnapshotPhase(str, Enum):
    INITIAL = "initial"
    STEP = "step"
    FINISHED = "finished"
    NEGATIVE_CYCLE = "negative_cycle"


@dataclass(frozen=True, slots=True)
class StartInput:
    weights: tuple[tuple[float, ...], ...]


@dataclass(frozen=True, slots=True)
class FloydSnapshot:
    distances: tuple[tuple[float, ...], ...]
    predecessors: tuple[tuple[int, ...], ...]
    i: int
    j: int
    k: int
    phase: SnapshotPhase

    @property
    def negative_cycle(self) -> bool:
        return self.phase is SnapshotPhase.NEGATIVE_CYCLE


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
    auto_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str
