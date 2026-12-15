from __future__ import annotations
from dataclasses import dataclass

Edge = tuple[int, int]


@dataclass(frozen=True, slots=True)
class StartInput:
    p: int
    v0: int
    edges: tuple[Edge, ...]


@dataclass(frozen=True, slots=True)
class DataPresentation:
    highlight: int | None
    cycle: tuple[int, ...]
    message: str


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    show_start: bool
    input_enabled: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


__all__ = ["Edge", "StartInput", "DataPresentation",
           "ControlsPresentation", "StatusPresentation"]