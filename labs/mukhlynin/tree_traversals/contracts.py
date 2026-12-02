"""Данные дерева и сообщения между автоматами и окном."""

from dataclasses import dataclass
from enum import Enum
from typing import Self


@dataclass(frozen=True, eq=False, slots=True)
class Node:
    key: int
    left: Self | None = None
    right: Self | None = None


class TraversalMode(str, Enum):
    INORDER = "Симметричный (LNR)"
    PREORDER = "Прямой (NLR)"
    POSTORDER = "Обратный (LRN)"


@dataclass(frozen=True, slots=True)
class StartInput:
    root: Node | None
    mode: TraversalMode


@dataclass(frozen=True, slots=True)
class TraversalSnapshot:
    root: Node | None
    current: Node | None
    stack: tuple[Node, ...]
    latest: int | None
    output: tuple[int, ...]
    finished: bool = False


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str
