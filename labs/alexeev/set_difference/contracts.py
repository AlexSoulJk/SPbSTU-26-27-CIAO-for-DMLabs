from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class StartPayload:
    a: tuple[int, ...]
    b: tuple[int, ...]

@dataclass(frozen=True, slots=True)
class StepPayload:
    a: tuple[int, ...]
    b: tuple[int, ...]
    i: int
    j: int
    action: str
    value: int | None
    compute_steps: int = 0

@dataclass(frozen=True, slots=True)
class ShowStepCommand:
    a: tuple[int, ...]
    b: tuple[int, ...]
    i: int
    j: int
    action: str
    value: int | None
    compute_steps: int = 0

@dataclass(frozen=True, slots=True)
class ApplyCommand:
    value: int

@dataclass(frozen=True, slots=True)
class StatusCommand:
    text: str
    finished: bool = False
    compute_steps: int = 0

__all__ = [
    "ApplyCommand",
    "ShowStepCommand",
    "StartPayload",
    "StatusCommand",
    "StepPayload",
]