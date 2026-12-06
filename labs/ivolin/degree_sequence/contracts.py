"""Типизированные DTO для Controller, View и Window."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class RunMode(str, Enum):
    """Режим выполнения: ручной шаг или автоматическое продолжение."""
    STEP = "step"
    AUTOMATIC = "automatic"


class Phase(str, Enum):
    """Этап конструктивной проверки степенной последовательности."""
    BOOT = "boot"
    VALIDATE = "validate"
    SORT = "initial_sort"
    PARITY = "parity"
    CHOOSE = "choose"
    REDUCE = "reduce"
    ORDERING = "ordering"
    FINISH = "finish"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Проверенные исходные параметры запуска автоматной программы."""
    degrees: tuple[int, ...]
    mode: RunMode = RunMode.STEP


@dataclass(frozen=True, slots=True)
class DegreeSnapshot:
    """Неизменяемый снимок модели со списком, рёбрами и текущей фазой."""
    original: tuple[int, ...]
    remaining: tuple[tuple[int, int], ...]
    links: tuple[tuple[int, int | None, int | None], ...]
    edges: tuple[tuple[int, int], ...]
    postponed: tuple[int, ...]
    chosen_id: int | None
    target_id: int | None
    phase: Phase
    i: int
    d: int
    j: int
    rounds: int
    degree_sum: int
    invalid_index: int | None
    verdict: str
    reason: str
    controller_ticks: int
    edges_created: int
    completed_edges: int
    message: str
    finished: bool


@dataclass(frozen=True, slots=True)
class DegreePresentation:
    """Данные одного кадра, включая число переходов View."""
    snapshot: DegreeSnapshot
    view_ticks: int


def parse_degrees(text: str) -> tuple[int, ...]:
    """Читает целые степени из поля ввода и ограничивает размер набора."""
    parts = text.replace(",", " ").replace(";", " ").split()
    if not parts:
        raise ValueError("Введите хотя бы одну степень")
    try:
        values = tuple(int(v) for v in parts)
    except ValueError as exc:
        raise ValueError("Допускаются только целые степени") from exc
    if len(values) > 30:
        raise ValueError("Для визуализации допускается максимум 30 вершин")
    return values


def expected_ticks(p: int, r: int, completed_edges: int, verdict: str,
                   reason: str, j: int) -> int:
    """Точная формула исходного проекта (не оценка процессорных операций)."""
    if verdict == "INVALID_INPUT":
        return p + 2
    if reason == "ODD_SUM":
        return p + 4
    if reason == "INSUFFICIENT_POSITIVE_DEGREES":
        return p + 6 + 3*r + completed_edges + j
    return p + 5 + 3*r + completed_edges
