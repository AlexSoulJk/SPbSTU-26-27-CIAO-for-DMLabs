"""Типизированные данные сортировки пузырьком."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    values: tuple[int, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.values, tuple) or any(type(x) is not int for x in self.values):
            raise ValueError("Требуется кортеж целых чисел")


@dataclass(frozen=True, slots=True)
class Frame:
    A: tuple[int, ...]
    i: int
    j: int
    compared: tuple[int, int] | None
    before: tuple[int, int] | None
    swapped: bool
    comparisons: int
    swaps: int
    tick_count: int
    phase: str


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    can_start: bool
    can_step: bool
