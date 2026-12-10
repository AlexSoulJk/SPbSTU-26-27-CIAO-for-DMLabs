from dataclasses import dataclass


@dataclass(frozen=True)
class StartInput:
    n: int
    minterms: tuple[str, ...]


@dataclass(frozen=True)
class Frame:
    n: int
    minterms: tuple[str, ...]
    current: tuple[str, ...]
    generated: tuple[str, ...]
    glued: tuple[str, ...]
    primes: tuple[str, ...]
    pair: tuple[int, int] | None
    mask: int | None
    candidate: tuple[str, ...]
    best: tuple[str, ...]
    best_cost: int | None
    ticks: int
    round_count: int
    pair_count: int
    message: str
    finished: bool = False
