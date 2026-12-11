from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True)
class StartInput:
    N: int
    mode: CalculationMode


@dataclass(frozen=True)
class BinarySnapshot:
    N0: int
    N: int
    bits: tuple[int, ...]
    idx: int
    tick_count: int
    view_tick_count: int

    @property
    def binary(self):
        return "".join(
            str(bit) for bit in reversed(self.bits)
        ) or "0"


@dataclass(frozen=True)
class Controls:
    running: bool
    next_enabled: bool


@dataclass(frozen=True)
class Completion:
    N0: int
    bits: tuple[int, ...]
    tick_count: int
    view_tick_count: int

    @property
    def binary(self):
        return "".join(
            str(bit) for bit in reversed(self.bits)
        ) or "0"

    @property
    def total_ticks(self):
        return self.tick_count + self.view_tick_count


def validate_number(value):
    if isinstance(value, bool):
        raise ValueError("Введите целое число.")

    if not isinstance(value, (int, str)):
        raise ValueError("Введите целое число.")

    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError("Введите целое число.")

    if number < 0:
        raise ValueError(
            "Число должно быть неотрицательным."
        )

    return number