from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen=True)
class StartPayload:
    n: int

@dataclass(frozen=True)
class DrawPayload:
    n: int
    bits: tuple[int, ...]
    compute_steps: int = 0

@dataclass(frozen=True)
class ShowDigitCommand:
    n: int
    compute_steps: int = 0

@dataclass(frozen=True)
class ShowResultCommand:
    bits: tuple[int, ...]

@dataclass(frozen=True)
class StatusCommand:
    text: str
    finished: bool = False
    compute_steps: int = 0