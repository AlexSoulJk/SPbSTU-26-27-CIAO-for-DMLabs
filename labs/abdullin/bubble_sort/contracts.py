"""Типизированные DTO для визуализатора Сортировка пузырьком."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    values: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class BubbleSnapshot:
    values: tuple[int, ...]
    i: int
    compared_pair: tuple[int, int] | None
    swapped: bool
    finished: bool


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
