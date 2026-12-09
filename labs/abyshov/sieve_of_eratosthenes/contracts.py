"""Типизированные данные решета Эратосфена."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    n: int

    def __post_init__(self) -> None:
        if type(self.n) is not int or self.n < 2:
            raise ValueError("n должно быть целым числом не меньше 2")


@dataclass(frozen=True, slots=True)
class Frame:
    n: int
    B: frozenset[int]
    primes: tuple[int, ...]
    x: int | None
    y: int | None
    removed: int | None
    was_present: bool
    tick_count: int
    phase: str


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    can_start: bool
    can_step: bool
