from dataclasses import dataclass, field


MAX_VERTICES = 100
MAX_COLORS = 20


class Phase:
    IDLE = 'idle'
    RUNNING = 'running'
    COMPLETED = 'completed'


@dataclass(frozen=True)
class StartInput:
    graph: str = ''
    max_colors: int = 3


@dataclass(frozen=True)
class Edge:
    v1: str
    v2: str

    def __repr__(self):
        return f'{self.v1}-{self.v2}'


@dataclass(frozen=True)
class Snapshot:
    edges: tuple = ()
    colors: tuple = ()
    used: int = 0
    error: str = ''
    tick_count: int = 0
    phase: str = Phase.IDLE
