"""Типизированные данные алгоритма Евклида."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    a: int
    b: int

    def __post_init__(self) -> None:
        if type(self.a) is not int or type(self.b) is not int or min(self.a, self.b) <= 0:
            raise ValueError("a и b должны быть натуральными числами (> 0)")


@dataclass(frozen=True, slots=True)
class Frame:
    a: int
    b: int
    r: int | None
    previous: tuple[int, int] | None
    iterations: int
    tick_count: int
    phase: str


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    can_start: bool
    can_step: bool
