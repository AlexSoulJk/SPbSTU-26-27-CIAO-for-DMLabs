"""Разбор текстовой матрицы ориентированного графа."""

from .contracts import GraphInput, MAX_VERTICES, Weight


def parse_graph(text: str) -> GraphInput:
    lines = [line for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= MAX_VERTICES:
        raise ValueError(f"Введите от 1 до {MAX_VERTICES} строк матрицы.")
    weights = []
    for row_index, line in enumerate(lines, start=1):
        tokens = line.replace(",", " ").replace("−", "-").split()
        if len(tokens) != len(lines):
            raise ValueError(f"В строке {row_index} должно быть {len(lines)} значений.")
        row: list[Weight] = []
        for token in tokens:
            if token.casefold() in {"∞", "inf", "+inf", "-"}:
                row.append(None)
                continue
            try:
                row.append(int(token))
            except ValueError as error:
                raise ValueError(f"Строка {row_index}: «{token}» не является целым весом или ∞.") from error
        weights.append(tuple(row))
    return GraphInput(tuple(weights))
