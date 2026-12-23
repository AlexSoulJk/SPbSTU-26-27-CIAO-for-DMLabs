from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    text: str
    auto: bool = False


@dataclass(frozen=True)
class Frame:
    ticks: int
    done: bool
    text: str
    index: int
    balance: int
    answer: int | None
