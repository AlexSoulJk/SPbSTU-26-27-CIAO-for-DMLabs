from dataclasses import dataclass, field


MAX_LENGTH = 1000


@dataclass(frozen=True)
class StartInput:
    s1: str = ""
    s2: str = ""
    rules: tuple = ()


@dataclass(frozen=True)
class RewriteRule:
    lhs: str
    rhs: str


class Phase:
    IDLE = 'idle'
    RUNNING = 'running'
    COMPLETED = 'completed'


@dataclass(frozen=True)
class Snapshot:
    s1: str = ""
    s2: str = ""
    trace: tuple = ()
    result: str = "in_progress"
    tick_count: int = 0
    phase: str = Phase.IDLE


class ComparisonResult:
    EQUAL = 'equal'
    NOT_EQUAL = 'not_equal'
    IN_PROGRESS = 'in_progress'
