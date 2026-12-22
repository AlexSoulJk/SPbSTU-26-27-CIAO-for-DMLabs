from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    n: int
    auto: bool = False


@dataclass(frozen=True)
class Frame:
    ticks: int
    done: bool
    n: int
    bits: tuple[int, ...]
    previous: int | None = None
