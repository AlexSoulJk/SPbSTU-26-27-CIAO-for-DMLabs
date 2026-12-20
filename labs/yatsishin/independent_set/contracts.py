from dataclasses import dataclass

TITLE = "Независимое множество"
HELP = "Первая строка — число вершин (1–30). Далее по одному ребру на строку: два номера через пробел."
EXAMPLE = "4\n1 2\n2 3\n3 4\n4 1\n2 4"

@dataclass(frozen=True)
class Input:
    adj: tuple[tuple[int, ...], ...]

@dataclass(frozen=True)
class Frame:
    graph: Input
    live: tuple[bool, ...]
    degrees: tuple[int, ...]
    chosen: tuple[int, ...]
    vertex: int
    phase: int

    @property
    def final(self):
        return self.phase == 3

def parse(text):
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or len(rows[0]) != 1 or not rows[0][0].isascii() or not rows[0][0].isdigit():
        raise ValueError("Укажите число вершин в первой строке.")
    n = int(rows[0][0])
    if not 1 <= n <= 30:
        raise ValueError("Для отображения введите от 1 до 30 вершин.")
    adj = [[0] * n for _ in range(n)]
    for i, row in enumerate(rows[1:], 2):
        if len(row) != 2 or not all(v.isascii() and v.isdigit() for v in row):
            raise ValueError(f"Строка {i}: нужны два номера вершин.")
        u, v = (int(value) - 1 for value in row)
        if not (0 <= u < n and 0 <= v < n and u != v):
            raise ValueError(f"Строка {i}: нужны две разные вершины от 1 до {n}.")
        if adj[u][v]:
            raise ValueError(f"Строка {i}: это ребро уже введено.")
        adj[u][v] = adj[v][u] = 1
    return Input(tuple(map(tuple, adj)))

@dataclass(frozen=True)
class Search:
    live: tuple[bool, ...]
    degrees: tuple[int, ...]

@dataclass(frozen=True)
class Removal:
    graph: Input
    search: Search
    vertex: int
