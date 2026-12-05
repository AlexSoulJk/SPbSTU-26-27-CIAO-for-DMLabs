from dataclasses import dataclass
from enum import Enum


class Step(str, Enum):
    SKIP = 'skip'
    MATCH = 'match'
    MISS = 'miss'
    END = 'end'


@dataclass(frozen=True)
class Input:
    task: tuple[tuple[int, ...], tuple[int, ...]]
    automatic: bool = False


@dataclass(frozen=True)
class Frame:
    a: tuple[int, ...]
    b: tuple[int, ...]
    pa: int
    pb: int
    kind: Step
    note: str
    result: bool | None = None

    @property
    def done(self) -> bool:
        return self.result is not None
