"""Общие типы данных для лабораторной Вставка в дерево поиска."""

from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TreeNode:
    """Неизменяемый узел бинарного дерева поиска."""

    key: int
    left: TreeNode | None = None
    right: TreeNode | None = None


Tree = TreeNode | None
"""Дерево поиска: корневой узел или None для пустого дерева."""


@dataclass(frozen=True, slots=True)
class StartRequest:
    """Исходные данные одного запуска алгоритма."""

    tree: Tree
    key: int
    automatic: bool = False


@dataclass(frozen=True, slots=True)
class TreeFrame:
    """Снимок дерева и пояснение к текущему шагу алгоритма."""

    tree: Tree
    key: int
    current_path: str | None
    visited_paths: tuple[str, ...]
    new_path: str | None
    comparisons: int
    message: str
    done: bool = False
    error: bool = False


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Состояние кнопок и полей ввода графического окна."""

    start_enabled: bool
    step_enabled: bool
    reset_enabled: bool
    inputs_enabled: bool


__all__ = [
    "ControlsPresentation",
    "StartRequest",
    "Tree",
    "TreeFrame",
    "TreeNode",
]
