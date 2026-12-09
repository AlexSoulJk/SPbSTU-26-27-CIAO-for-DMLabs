"""Типы входных данных и кадров визуализатора."""

from dataclasses import dataclass
from enum import Enum

Weight = int | None
Matrix = tuple[tuple[Weight, ...], ...]
MAX_VERTICES = 8


@dataclass(frozen=True, slots=True)
class GraphInput:
    weights: Matrix

    def __post_init__(self) -> None:
        size = len(self.weights)
        if not 1 <= size <= MAX_VERTICES or any(len(row) != size for row in self.weights):
            raise ValueError(f"Введите квадратную матрицу от 1 до {MAX_VERTICES} строк.")
        if any(value is not None and type(value) is not int for row in self.weights for value in row):
            raise ValueError("Вес дуги должен быть целым числом или ∞.")


class Phase(Enum):
    INITIAL = "initial"
    RELAXATION = "relaxation"
    FINISHED = "finished"
    NEGATIVE_CYCLE = "negative_cycle"

    @property
    def terminal(self) -> bool:
        return self in (Phase.FINISHED, Phase.NEGATIVE_CYCLE)


@dataclass(frozen=True, slots=True)
class CellCheck:
    via: int
    source: int
    target: int
    previous: Weight
    left: Weight
    right: Weight
    result: Weight

    @property
    def changed(self) -> bool:
        return self.result != self.previous


@dataclass(frozen=True, slots=True)
class Frame:
    distances: Matrix
    predecessors: Matrix
    phase: Phase
    checks_done: int
    check: CellCheck | None = None
    cycle_vertex: int | None = None

    def path(self, source: int, target: int) -> tuple[int, ...] | None:
        """Восстанавливает маршрут по строке предшественников в итоговом кадре."""
        if self.phase is not Phase.FINISHED:
            raise ValueError("Маршрут доступен после нормального завершения.")
        size = len(self.distances)
        if not (0 <= source < size and 0 <= target < size):
            raise ValueError("Такой вершины нет в графе.")
        if self.distances[source][target] is None:
            return None
        reverse = [target]
        while reverse[-1] != source:
            previous = self.predecessors[source][reverse[-1]]
            if previous is None or previous in reverse:
                raise ValueError("Цепочка предшественников повреждена.")
            reverse.append(previous)
        return tuple(reversed(reverse))
