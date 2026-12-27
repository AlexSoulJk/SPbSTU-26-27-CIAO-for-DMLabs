from dataclasses import dataclass, field


MAX_INPUT = 1000000000


@dataclass(frozen=True)
class StartInput:
    a: int
    b: int


@dataclass(frozen=True)
class Iteration:
    number: int
    first: int
    second: int
    quotient: int
    remainder: int


class Phase:
    IDLE = 'idle'
    RUNNING = 'running'
    COMPLETED = 'completed'


@dataclass(frozen=True)
class Snapshot:
    initial_a: int
    initial_b: int
    a: int
    b: int
    tick_count: int
    history: tuple = ()
    phase: str = Phase.IDLE
