"""Чистые операции над бинарным деревом поиска и обработка пользовательского ввода."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator

from .contracts import Tree, TreeNode

MAX_NODES = 12
MIN_VALUE = -999
MAX_VALUE = 999

EXAMPLE_KEYS = "48 21 73 12 35 62 89"
EXAMPLE_KEY = "29"


def insert_key(tree: Tree, key: int) -> Tree:
    """Возвращает новое дерево с key, повторный ключ не меняет дерево."""

    if tree is None:
        return TreeNode(key)
    if key < tree.key:
        return TreeNode(tree.key, insert_key(tree.left, key), tree.right)
    if key > tree.key:
        return TreeNode(tree.key, tree.left, insert_key(tree.right, key))
    return tree


def build_tree(keys: Iterable[int]) -> Tree:
    """Строит дерево последовательной вставкой ключей в заданном порядке."""

    tree: Tree = None
    for key in keys:
        tree = insert_key(tree, key)
    return tree


def node_at(tree: Tree, path: str) -> Tree:
    """Находит узел по пути из L (влево) и R (вправо) от корня."""

    node = tree
    for direction in path:
        if node is None:
            return None
        node = node.left if direction == "L" else node.right
    return node


def attach_child(tree: Tree, parent_path: str, side: str, key: int) -> Tree:
    """Создаёт key в свободном дочернем слоте указанного узла."""

    if side not in {"L", "R"}:
        raise ValueError("Сторона должна быть 'L' или 'R'.")

    def replace(node: Tree, path: str) -> Tree:
        if node is None:
            raise ValueError("Родительский узел не найден.")
        if not path:
            if side == "L":
                if node.left is not None:
                    raise ValueError("Левый дочерний узел уже существует.")
                return TreeNode(node.key, TreeNode(key), node.right)
            if node.right is not None:
                raise ValueError("Правый дочерний узел уже существует.")
            return TreeNode(node.key, node.left, TreeNode(key))

        direction, rest = path[0], path[1:]
        if direction == "L":
            return TreeNode(node.key, replace(node.left, rest), node.right)
        return TreeNode(node.key, node.left, replace(node.right, rest))

    if tree is None:
        raise ValueError("Нельзя добавить потомка в пустое дерево.")
    return replace(tree, parent_path)


def contains(tree: Tree, key: int) -> bool:
    """Проверяет наличие ключа в дереве поиска."""

    node = tree
    while node is not None:
        if key == node.key:
            return True
        node = node.left if key < node.key else node.right
    return False


def inorder(tree: Tree) -> tuple[int, ...]:
    """Возвращает ключи в отсортированном порядке (лево - корень - право)."""

    if tree is None:
        return ()
    return inorder(tree.left) + (tree.key,) + inorder(tree.right)


def iter_nodes(tree: Tree, path: str = "", depth: int = 0) -> Iterator[tuple[str, int, int]]:
    """Перечисляет узлы в порядке обхода слева направо: (путь, ключ, уровень)."""

    if tree is None:
        return
    yield from iter_nodes(tree.left, path + "L", depth + 1)
    yield path, tree.key, depth
    yield from iter_nodes(tree.right, path + "R", depth + 1)


def _parse_integer(token: str, field_name: str) -> int:
    if not re.fullmatch(r"-?\d+", token):
        raise ValueError(f"{field_name}: «{token}» не является целым числом.")
    value = int(token)
    if not MIN_VALUE <= value <= MAX_VALUE:
        raise ValueError(
            f"{field_name}: значение {value} вне диапазона {MIN_VALUE}…{MAX_VALUE}."
        )
    return value


def parse_keys(text: str, field_name: str = "Ключи дерева") -> tuple[int, ...]:
    """Разбирает список различных ключей, пустая строка означает пустое дерево."""

    tokens = [part for part in re.split(r"[\s,;]+", text.strip()) if part]
    values = tuple(_parse_integer(token, field_name) for token in tokens)

    if len(values) > MAX_NODES:
        raise ValueError(f"{field_name}: допускается не более {MAX_NODES} узлов.")
    if len(set(values)) != len(values):
        raise ValueError(f"{field_name}: исходные ключи должны быть различными.")
    return values


def parse_key(text: str, field_name: str = "Новый ключ") -> int:
    """Разбирает ровно один целочисленный ключ."""

    tokens = [part for part in re.split(r"[\s,;]+", text.strip()) if part]
    if not tokens:
        raise ValueError(f"{field_name}: введите целое число.")
    if len(tokens) != 1:
        raise ValueError(f"{field_name}: нужно ввести ровно одно число.")
    return _parse_integer(tokens[0], field_name)


def parse_tree(text: str) -> Tree:
    """Преобразует строку ключей в бинарное дерево поиска."""

    return build_tree(parse_keys(text))


__all__ = [
    "EXAMPLE_KEY",
    "EXAMPLE_KEYS",
    "MAX_NODES",
    "MAX_VALUE",
    "MIN_VALUE",
    "attach_child",
    "build_tree",
    "contains",
    "inorder",
    "insert_key",
    "iter_nodes",
    "node_at",
    "parse_key",
    "parse_keys",
    "parse_tree",
]
