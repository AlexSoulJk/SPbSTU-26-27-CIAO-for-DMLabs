"""DTO и проверка частичного порядка для алгоритма 1.8.4."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Когда Controller получает следующий tick."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"

    @property
    def title(self) -> str:
        return "Пошагово" if self is CalculationMode.STEP_BY_STEP else "Автоматически"

    @classmethod
    def from_title(cls, title: str) -> CalculationMode:
        for mode in cls:
            if mode.title == title:
                return mode
        raise ValueError(f"Неизвестный режим запуска: {title!r}")


class AlgorithmPhase(str, Enum):
    """Семантическая фаза снимка Controller."""

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Полное описание доступных действий и полей ввода."""

    input_enabled: bool
    mode_enabled: bool
    show_start: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


def idle_controls() -> ControlsPresentation:
    return ControlsPresentation(True, True, True, False, False, False, False)


def busy_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, False, False)


def running_step_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, True, True, False, False)


def busy_step_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, True, False, False, False)


def completed_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, True, True)


def final_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, False, False)


def relation_cell(
    relation: tuple[int, ...],
    n: int,
    x: int,
    y: int,
) -> int:
    """Возвращает R[(x-1)*n + y] для элементов x, y ∈ {1, ..., n}."""

    return relation[(x - 1) * n + (y - 1)]


def validate_partial_order(n: int, relation: tuple[int, ...]) -> None:
    """Проверяет рефлексивность, антисимметричность и транзитивность R."""

    if type(n) is not int or n < 1:
        raise ValueError("Число элементов n должно быть целым и n ≥ 1")
    if len(relation) != n * n:
        raise ValueError(
            f"В матрице R должно быть n² = {n * n} элементов, получено {len(relation)}"
        )
    if any(type(value) is not int or value not in (0, 1) for value in relation):
        raise ValueError("Матрица R должна состоять только из 0 и 1")
    for x in range(1, n + 1):
        if relation_cell(relation, n, x, x) != 1:
            raise ValueError(
                f"Отношение должно быть рефлексивным: R[{x},{x}] = 1"
            )
    for x in range(1, n + 1):
        for y in range(1, n + 1):
            if x != y and relation_cell(relation, n, x, y) and relation_cell(
                relation,
                n,
                y,
                x,
            ):
                raise ValueError(
                    "Отношение должно быть антисимметричным: "
                    f"R[{x},{y}] и R[{y},{x}] не могут быть одновременно равны 1"
                )
    for x in range(1, n + 1):
        for y in range(1, n + 1):
            if not relation_cell(relation, n, x, y):
                continue
            for z in range(1, n + 1):
                if relation_cell(relation, n, y, z) and not relation_cell(
                    relation,
                    n,
                    x,
                    z,
                ):
                    raise ValueError(
                        "Отношение должно быть транзитивным: "
                        f"R[{x},{y}] = R[{y},{z}] = 1, но R[{x},{z}] = 0"
                    )


@dataclass(frozen=True, slots=True)
class StartInput:
    """Вход: n, перестановка L и матрица R, заданная строками подряд."""

    n: int
    order: tuple[int, ...]
    relation: tuple[int, ...]
    mode: CalculationMode = CalculationMode.STEP_BY_STEP

    def __post_init__(self) -> None:
        if not isinstance(self.order, tuple):
            raise ValueError("L должна быть кортежем чисел 1..n")
        if not isinstance(self.relation, tuple):
            raise ValueError("R должна быть кортежем из 0 и 1")
        if type(self.n) is not int or self.n < 1:
            raise ValueError("Число элементов n должно быть целым и n ≥ 1")
        if len(self.order) != self.n:
            raise ValueError(f"L должна содержать ровно n = {self.n} элементов")
        if any(type(value) is not int for value in self.order):
            raise ValueError("L должна содержать целые числа")
        if sorted(self.order) != list(range(1, self.n + 1)):
            raise ValueError(
                f"L должна быть перестановкой чисел 1..{self.n} без повторений"
            )
        if not isinstance(self.mode, CalculationMode):
            raise ValueError("Неизвестный режим вычисления")
        validate_partial_order(self.n, self.relation)

    def as_matrix_text(self) -> str:
        return matrix_as_text(self.n, self.relation)


def matrix_as_text(n: int, relation: tuple[int, ...]) -> str:
    """Форматирует R как n строк по n разделённых пробелами значений."""

    return "\n".join(
        " ".join(str(relation[(row - 1) * n + column - 1]) for column in range(1, n + 1))
        for row in range(1, n + 1)
    )


@dataclass(frozen=True, slots=True)
class TopologicalSnapshot:
    """Снимок Controller: полное состояние модели после очередного yield."""

    n: int
    relation: tuple[int, ...]
    initial_order: tuple[int, ...]
    order: tuple[int, ...]
    result: tuple[int, ...]
    k: int
    w: int
    m: int
    j: int
    i: int
    u: int
    tick_count: int
    phase: AlgorithmPhase
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class TopologicalDataPresentation:
    """Представление для Tkinter и Streamlit."""

    n: int
    relation: tuple[int, ...]
    initial_order: tuple[int, ...]
    remaining: tuple[int, ...]
    result: tuple[int, ...]
    k: int
    w: int
    m: int
    tick_count: int
    phase: AlgorithmPhase
    mode: CalculationMode


__all__ = [
    "AlgorithmPhase",
    "CalculationMode",
    "ControlsPresentation",
    "StartInput",
    "StatusPresentation",
    "TopologicalDataPresentation",
    "TopologicalSnapshot",
    "busy_controls",
    "busy_step_controls",
    "completed_controls",
    "final_controls",
    "idle_controls",
    "matrix_as_text",
    "relation_cell",
    "running_step_controls",
    "validate_partial_order",
]
