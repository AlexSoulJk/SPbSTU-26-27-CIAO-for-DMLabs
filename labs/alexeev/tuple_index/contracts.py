from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class StartPayload:
    values: tuple[int, ...]

@dataclass(frozen=True, slots=True)
class DrawPayload:
    x: tuple[int, ...]
    d: int
    index: int
    current_bit: int
    compute_steps: int = 0

@dataclass(frozen=True, slots=True)
class ShowResultCommand:
    x: tuple[int, ...]
    d: int
    index: int
    current_bit: int
    compute_steps: int = 0

@dataclass(frozen=True, slots=True)
class StatusCommand:
    text: str
    finished: bool = False
    compute_steps: int = 0

__all__ = [
    "DrawPayload",
    "ShowResultCommand",
    "StartPayload",
    "StatusCommand",
]