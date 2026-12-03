"""DTO лабораторной «Вставка в дерево сортировки»: общие типы Controller, View и Window."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

Tree = tuple | None
"""Неизменяемое дерево сортировки: ``(ключ, левое, правое)`` или ``None`` (nil)."""


class CalculationMode(str, Enum):
    """Режим вычисления, выбранный пользователем при загрузке дерева."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Исходное дерево T, вставляемый ключ a и режим вычисления."""

    tree: Tree
    key: int
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


@dataclass(frozen=True, slots=True)
class TreeSnapshot:
    """Параметры команды draw(T, p) из текстовой нотации Controller.

    ``p`` — ключ узла, на который указывает p (ключи в дереве различны, поэтому
    ключ однозначно задаёт узел), либо ``None``, если p ещё не задан.
    """

    tree: Tree
    p: int | None


@dataclass(frozen=True, slots=True)
class DataPresentation:
    """Что показать на холсте: дерево и подсветка узлов."""

    tree: Tree
    key: int
    p: int | None
    new_key: int | None
    visited: frozenset[int]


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
    "StartInput",
    "StatusPresentation",
    "Tree",
    "TreeSnapshot",
]
