"""Типизированные DTO для визуализатора «Алгоритм Краскала»."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Режим выполнения алгоритма."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True, slots=True)
class Edge:
    u: int
    v: int
    weight: float


@dataclass(frozen=True, slots=True)
class StartInput:
    vertex_count: int
    edges: tuple[Edge, ...]
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True, slots=True)
class KruskalSnapshot:
    vertex_count: int
    edges: tuple[Edge, ...]
    mst_indices: tuple[int, ...]
    rejected_indices: tuple[int, ...]
    added_index: int | None
    total_weight: float
    finished: bool


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
    inputs_enabled: bool
    mode_enabled: bool
