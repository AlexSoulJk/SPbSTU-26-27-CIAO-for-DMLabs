"""DTO лабораторной «Слияние: объединение»: общие типы Controller, View и Window."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

List = tuple[int, ...]
"""Упорядоченный по возрастанию список без повторений (множество)."""


class StepKind(str, Enum):
    """Переменная ``act`` отчёта: какой шаг только что выполнен."""

    INIT = "init"
    FROM_A = "from_a"
    FROM_B = "from_b"
    BOTH = "both"
    TAIL_A = "tail_a"
    TAIL_B = "tail_b"
    END = "end"


class CalculationMode(str, Enum):
    """Режим вычисления, выбранный пользователем при загрузке множеств."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Исходные множества A и B и режим вычисления."""

    a: List
    b: List
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True, slots=True)
class MergeSnapshot:
    """Параметры команды draw(A, B, C, pa, pb, q, act) из нотации Controller.

    ``c`` — уже построенная часть C (то есть ``C[1..q]``), ``pa`` и ``pb`` —
    значения указателей уже после шага.
    """

    a: List
    b: List
    c: List
    pa: int
    pb: int
    q: int
    act: StepKind


@dataclass(frozen=True, slots=True)
class DataPresentation:
    """Что показать в трёх рядах ячеек: A, B и C."""

    a: List
    b: List
    c: List
    pa: int
    pb: int
    q: int
    kind: StepKind


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Доступность кнопок «Загрузить» и «Шаг» и полей исходных данных с режимом."""

    init_enabled: bool
    next_enabled: bool
    inputs_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


__all__ = [
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "List",
    "MergeSnapshot",
    "StartInput",
    "StatusPresentation",
    "StepKind",
]
