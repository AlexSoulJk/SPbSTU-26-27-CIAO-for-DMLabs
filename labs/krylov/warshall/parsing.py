import re

from .contracts import Closure


title = 'Транзитивное замыкание по Уоршеллу'
fields = ('Матрица отношения',)
example = ('01001\n00100\n10010\n00001\n00000',)


def prepare(text):
    rows = []
    for line in map(str.strip, text.splitlines()):
        if not line or line.startswith('#'):
            continue
        row = list(line) if re.fullmatch('[01]+', line) else re.findall(r'[^\s,;]+', line)
        rows.append(row)
    n = len(rows)
    if not 1 <= n <= 10 or any(len(row) != n for row in rows):
        raise ValueError('Введите квадратную матрицу размером от 1 до 10.')
    if any(bit not in ('0', '1') for row in rows for bit in row):
        raise ValueError('В матрице допустимы только 0 и 1.')
    return Closure([sum(int(bit) << j for j, bit in enumerate(row)) for row in rows])
