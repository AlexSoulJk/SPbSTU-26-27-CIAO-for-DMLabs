def parse_matrix(text: str) -> tuple[tuple[int, ...], ...]:
    rows = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        parts = line.replace(",", " ").split()
        if len(parts) == 1:
            parts = list(parts[0])
        try:
            row = tuple(int(x) for x in parts)
        except ValueError as error:
            raise ValueError(
                f"Строка {line_number}: ожидаются только числа 0 и 1"
            ) from error
        rows.append(row)
    if not 1 <= len(rows) <= 12 or any(len(r) != len(rows) for r in rows):
        raise ValueError("Нужна квадратная матрица размером от 1 до 12")
    if any(x not in (0, 1) for r in rows for x in r):
        raise ValueError("Допустимы только 0 и 1")
    return tuple(rows)


def update_cell(T: list[list[int]], i: int, j: int, k: int) -> bool:
    old = T[j][k]
    T[j][k] = old | (T[j][i] & T[i][k])
    return old != T[j][k]
