"""Чистые функции над неизменяемым деревом сортировки (без автоматов).

Служат для построения исходного дерева из введённых ключей
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from .contracts import Tree

MAX_NODES = 12
"""Больше узлов плохо помещается на экран."""

MIN_VALUE, MAX_VALUE = -99, 999
"""Границы значений: иначе число не помещается в узел."""

EXAMPLE_KEYS = "50 30 70 20 40 60 80"
EXAMPLE_KEY = "35"
"""Единственный пример: ключи дерева в порядке вставки и вставляемый ключ."""


def insert_key(tree: Tree, key: int) -> Tree:
    """Эталон: вставка ключа в дерево сортировки; существующий ключ — без изменений."""

    if tree is None:
        return (key, None, None)
    root, left, right = tree
    if key < root:
        return (root, insert_key(left, key), right)
    if key > root:
        return (root, left, insert_key(right, key))
    return tree


def build_tree(keys: Iterable[int]) -> Tree:
    """Дерево, построенное последовательной вставкой ключей в пустое дерево."""

    tree: Tree = None
    for key in keys:
        tree = insert_key(tree, key)
    return tree


def inorder(tree: Tree) -> tuple[int, ...]:
    """Ключи в порядке обхода «левое — корень — правое»."""

    if tree is None:
        return ()
    root, left, right = tree
    return inorder(left) + (root,) + inorder(right)


def height(tree: Tree) -> int:
    """Число уровней дерева (у пустого дерева — 0)."""

    if tree is None:
        return 0
    return 1 + max(height(tree[1]), height(tree[2]))


def descents(tree: Tree, key: int) -> int:
    """Число спусков d: сколько раз выполнится p := p.l или p := p.r."""

    steps, node = 0, tree
    while node is not None:
        root, left, right = node
        if key < root and left is not None:
            node = left
        elif key > root and right is not None:
            node = right
        else:
            break
        steps += 1
    return steps


def path(tree: Tree, key: int) -> tuple[int, ...]:
    """Ключи узлов, которые проходит p: от корня до узла, где алгоритм остановится."""

    result: list[int] = []
    node = tree
    while node is not None:
        root, left, right = node
        result.append(root)
        if key < root and left is not None:
            node = left
        elif key > root and right is not None:
            node = right
        else:
            break
    return tuple(result)


def _parse_int(token: str, name: str) -> int:
    if not re.fullmatch(r"-?\d+", token):
        raise ValueError(f"{name}: «{token}» — не целое число")
    value = int(token)
    if not MIN_VALUE <= value <= MAX_VALUE:
        raise ValueError(f"{name}: значение {value} вне диапазона {MIN_VALUE}…{MAX_VALUE}")
    return value


def parse_keys(text: str, name: str = "дерево") -> tuple[int, ...]:
    """Текст -> ключи в порядке вставки (различные целые).

    Числа пишутся через пробел, запятую или «;». Пустая строка — пустое дерево.
    Бросает ``ValueError`` с понятным сообщением.
    """

    keys: list[int] = []
    for token in (t for t in re.split(r"[\s,;]+", text.strip()) if t):
        value = _parse_int(token, name)
        if value in keys:
            raise ValueError(f"{name}: ключ {value} повторяется")
        keys.append(value)
    if len(keys) > MAX_NODES:
        raise ValueError(f"{name}: слишком много узлов: {len(keys)} (максимум {MAX_NODES})")
    return tuple(keys)


def parse_key(text: str, name: str = "ключ a") -> int:
    """Текст -> один вставляемый ключ."""

    tokens = [t for t in re.split(r"[\s,;]+", text.strip()) if t]
    if not tokens:
        raise ValueError(f"{name}: введите целое число")
    if len(tokens) > 1:
        raise ValueError(f"{name}: нужно одно число, получено {len(tokens)}")
    return _parse_int(tokens[0], name)


def parse_tree(text: str) -> Tree:
    """Текст ключей в порядке вставки -> дерево сортировки."""

    return build_tree(parse_keys(text))


__all__ = [
    "EXAMPLE_KEY",
    "EXAMPLE_KEYS",
    "MAX_NODES",
    "MAX_VALUE",
    "MIN_VALUE",
    "build_tree",
    "descents",
    "height",
    "inorder",
    "insert_key",
    "parse_key",
    "parse_keys",
    "parse_tree",
    "path",
]
