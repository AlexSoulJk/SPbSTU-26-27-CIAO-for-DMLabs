"""Типизированные DTO для визуализатора Алгоритм Краскала."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Edge:
    u: int
    v: int
    weight: float


@dataclass(frozen=True, slots=True)
class StartInput:
    vertex_count: int
    edges: tuple[Edge, ...]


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
