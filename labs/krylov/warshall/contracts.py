from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    rows: tuple
    note: str
    marks: tuple = ()
    done: bool = False
    active: tuple[int, int] | None = None
    pivot: int | None = None


@dataclass
class Closure:
    masks: list
    pivot: int = 0
    row: int = 0
    col: int = 0

    def picture(self, note, marks=(), done=False, active=None, pivot=None):
        n = len(self.masks)
        rows = tuple(tuple((mask >> j) & 1 for j in range(n)) for mask in self.masks)
        return Frame(rows, note, marks, done, active, pivot)


@dataclass(frozen=True)
class Input:
    task: Closure
    automatic: bool = False
