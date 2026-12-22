from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    a: int
    b: int
    auto: bool = False


@dataclass(frozen=True)
class Frame:
    ticks: int
    done: bool
    a: int
    b: int
    previous: tuple[int, int] | None = None
