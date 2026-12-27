"""DTO/модель для BooleanEval."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class SnapshotPhase(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(eq=False)
class Node:
    i: int = 0
    v: int = 0
    l: Optional["Node"] = None
    r: Optional["Node"] = None


@dataclass(frozen=True)
class StartInput:
    tree: Node
    xs: List[int]


@dataclass(frozen=True)
class TreeSnapshot:
    T: Optional[Node]
    path: str
    phase: SnapshotPhase
    result: Optional[int] = None
    ticks: int = 0


@dataclass(frozen=True)
class ControlsPresentation:
    inputs_enabled: bool
    start_step_enabled: bool
    start_auto_enabled: bool
    step_enabled: bool
    reset_enabled: bool


@dataclass(frozen=True)
class StatusPresentation:
    text: str
    color: str


def parse_tree(text: str) -> Node:
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    if not tokens:
        raise ValueError("Пустое выражение дерева")
    pos = [0]

    def parse() -> Node:
        if pos[0] >= len(tokens):
            raise ValueError("Неожиданный конец выражения дерева")
        tok = tokens[pos[0]]
        pos[0] += 1
        if tok == "(":
            if pos[0] >= len(tokens):
                raise ValueError("Ожидался идентификатор вершины после '('")
            v_tok = tokens[pos[0]]
            pos[0] += 1
            if (not v_tok.startswith("v") or len(v_tok) < 2 or not v_tok[1:].isdigit()):
                raise ValueError(
                    f"Некорректный идентификатор вершины: {v_tok!r}. "
                    "Ожидался формат v<число>, например v0"
                )
            v = int(v_tok[1:])
            left = parse()
            right = parse()
            if pos[0] >= len(tokens) or tokens[pos[0]] != ")":
                raise ValueError("Ожидалась закрывающая скобка ')'")
            pos[0] += 1
            return Node(v=v, l=left, r=right)
        if tok not in ("0", "1"):
            raise ValueError(
                f"Некорректное значение листа: {tok!r}. "
                "Ожидалось 0 или 1"
            )
        return Node(i=int(tok))

    node = parse()
    if pos[0] != len(tokens):
        extra = " ".join(tokens[pos[0]:])
        raise ValueError(f"Лишние токены после дерева: {extra!r}")
    return node


def validate_tree(tree: Node, xs: List[int]) -> None:
    for i in xs:
        if i not in (0, 1):
            raise ValueError(
                f"Некорректное значение x[]: {i!r}. "
                "Ожидались 0 или 1"
            )
    
    def collect(n: Optional[Node], acc: set) -> None:
        if n is None:
            return
        if n.l is not None or n.r is not None:
            acc.add(n.v)
        collect(n.l, acc)
        collect(n.r, acc)

    used: set = set()
    collect(tree, used)
    if used and len(xs) <= max(used):
        raise ValueError(
            f"x должен содержать минимум {max(used) + 1} значений "
            f"(v0..v{max(used)}), введено {len(xs)}"
        )


__all__ = [
    "ControlsPresentation",
    "Node",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "TreeSnapshot",
    "parse_tree",
    "validate_tree",
]