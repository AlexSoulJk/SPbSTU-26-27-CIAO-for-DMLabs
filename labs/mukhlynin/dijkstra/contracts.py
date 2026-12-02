"""Типизированные сообщения между Controller, View и Window."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    weights: tuple[tuple[float, ...], ...]
    source: int  # Нумерация вершин начинается с 1.


@dataclass(frozen=True, slots=True)
class GraphSnapshot:
    weights: tuple[tuple[float, ...], ...]
    source: int
    current: int  # 0 означает состояние после инициализации.
    distances: tuple[float, ...]
    predecessors: tuple[int, ...]
    in_queue: tuple[bool, ...]


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
