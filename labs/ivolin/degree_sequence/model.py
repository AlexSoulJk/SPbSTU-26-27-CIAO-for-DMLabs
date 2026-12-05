"""Двусвязный упорядоченный список Havel-Hakimi с линейным Ordering.

Важное отличие от старого визуализатора: здесь НЕТ самодельного движка
автоматов. Все управляющие переходы объявлены в automatos/controller.py.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(eq=False)
class Node:
    vertex: int
    degree: int
    left: Node | None = None
    right: Node | None = None

    @property
    def key(self) -> tuple[int, int]:
        return self.degree, self.vertex


class LinkedList:
    def __init__(self) -> None:
        self.head: Node | None = None
        self.tail: Node | None = None
        self.size = 0

    def __iter__(self):
        node = self.head
        while node is not None:
            yield node
            node = node.right

    def append(self, node: Node) -> None:
        node.left, node.right = self.tail, None
        if self.tail is None:
            self.head = node
        else:
            self.tail.right = node
        self.tail = node
        self.size += 1

    def pop_tail(self) -> Node:
        node = self.tail
        if node is None:
            raise IndexError("Пустой список")
        self.tail = node.left
        if self.tail is None:
            self.head = None
        else:
            self.tail.right = None
        node.left = node.right = None
        self.size -= 1
        return node

    def initial_sort(self) -> None:
        elements = sorted(self, key=lambda node: node.key)
        self.head = self.tail = None
        self.size = 0
        for node in elements:
            self.append(node)

    def ordering(self, d: int) -> None:
        """Слияние двух уже упорядоченных цепочек A/B за O(|L|).

        B — суффикс из d уменьшенных узлов. Его относительный порядок
        сохранился после вычитания 1, но порядок A/B надо восстановить.
        """
        if not 0 <= d <= self.size:
            raise ValueError("Длина суффикса вне границ списка")
        if d == 0 or d == self.size:
            return
        assert self.tail is not None and self.head is not None
        b = self.tail
        for _ in range(d - 1):
            assert b.left is not None
            b = b.left
        a = self.head
        assert b.left is not None
        b.left.right = None
        b.left = None
        self.head = self.tail = None
        self.size = 0
        while a is not None and b is not None:
            if a.key <= b.key:
                current, a = a, a.right
            else:
                current, b = b, b.right
            self.append(current)
        current = a if a is not None else b
        while current is not None:
            nxt = current.right
            self.append(current)
            current = nxt
