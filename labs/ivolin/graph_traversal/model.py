"""Неизменяемый список смежности; алгоритмические переходы — в CIAO Controller."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Graph:
    """Неориентированный граф с компактным массивом смежности."""
    p: int
    edges: tuple[tuple[int, int], ...]
    adj: tuple[int, ...]
    first: tuple[int, ...]

    @classmethod
    def from_edges(cls, p: int, edges: tuple[tuple[int, int], ...]) -> Graph:
        """Проверяет простой граф и строит упорядоченные списки соседей."""
        if type(p) is not int or not 1 <= p <= 30:
            raise ValueError("Количество вершин должно быть целым числом от 1 до 30")
        neighbors: list[list[int]] = [[] for _ in range(p + 1)]
        unique: set[tuple[int, int]] = set()
        for a, b in edges:
            if type(a) is not int or type(b) is not int or not (1 <= a <= p and 1 <= b <= p):
                raise ValueError("Концы рёбер должны быть номерами из 1..p")
            if a == b:
                raise ValueError("Петли в простом графе не допускаются")
            key = min(a, b), max(a, b)
            if key in unique:
                raise ValueError(f"Повторное ребро {key}")
            unique.add(key)
            neighbors[a].append(b)
            neighbors[b].append(a)
        adj = [0]
        first = [0] * (p + 2)
        for u in range(1, p + 1):
            first[u] = len(adj)
            adj.extend(sorted(neighbors[u]))
        first[p + 1] = len(adj)
        return cls(p, tuple(sorted(unique)), tuple(adj), tuple(first))
