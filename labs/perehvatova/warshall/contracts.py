from dataclasses import dataclass


@dataclass(frozen=True)
class StartInput:
    matrix: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class Frame:
    matrix: tuple[tuple[int, ...], ...]
    cell: tuple[int, int, int] | None
    changed: bool
    ticks: int
    checks: int
    message: str
    finished: bool = False
