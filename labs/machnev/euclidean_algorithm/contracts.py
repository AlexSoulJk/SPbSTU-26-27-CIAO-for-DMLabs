"""Данные, которыми обмениваются Controller, View и интерфейсы."""
from dataclasses import dataclass
from enum import Enum
import re

MAX_INPUT = 999_999_999


@dataclass(frozen=True)
class StartInput:
    a: int
    b: int

    def __post_init__(self) -> None:
        if any(type(n) is not int or not 1 <= n <= MAX_INPUT for n in (self.a, self.b)):
            raise ValueError(f"Введите два целых числа от 1 до {MAX_INPUT:,}.".replace(",", " "))


def parse_input(a: str, b: str) -> StartInput:
    values = (a.strip(), b.strip())
    if any(not re.fullmatch(r"[0-9]{1,9}", value) for value in values):
        raise ValueError("Введите два положительных целых числа (до 9 цифр).")
    return StartInput(int(values[0]), int(values[1]))


class Phase(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True)
class Iteration:
    number: int
    a: int
    b: int
    quotient: int
    remainder: int


@dataclass(frozen=True)
class Snapshot:
    initial_a: int = 0
    initial_b: int = 0
    a: int = 0
    b: int = 0
    tick_count: int = 0
    history: tuple[Iteration, ...] = ()
    phase: Phase = Phase.IDLE


@dataclass(frozen=True)
class Presentation:
    data: Snapshot = Snapshot()
    busy: bool = False

    @property
    def can_start(self) -> bool:
        return not self.busy and self.data.phase is Phase.IDLE

    @property
    def can_step(self) -> bool:
        return not self.busy and self.data.phase is Phase.RUNNING

    @property
    def can_reset(self) -> bool:
        return not self.busy and self.data.phase is not Phase.IDLE

    @property
    def status(self) -> str:
        if self.busy:
            return "Обработка события CIAO…"
        if self.data.phase is Phase.IDLE:
            return "Введите два числа и нажмите «Начать»."
        if self.data.phase is Phase.COMPLETED:
            return f"НОД({self.data.initial_a}, {self.data.initial_b}) = {self.data.a}"
        return "Можно выполнить следующую итерацию."
