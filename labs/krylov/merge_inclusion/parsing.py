import re

title = 'Слияние: включение множеств'
fields = ('A', 'B')
example = ('3 8 12', '0 3 6 8 10 12 15')


def parse(text):
    tokens = re.findall(r'[^\s,;]+', text)
    if any(not re.fullmatch(r'-?\d+', token) for token in tokens):
        raise ValueError('Введите целые числа.')
    values = tuple(map(int, tokens))
    if len(values) > 10 or any(not -99 <= n <= 999 for n in values):
        raise ValueError('До 10 чисел в диапазоне от -99 до 999.')
    if any(a >= b for a, b in zip(values, values[1:])):
        raise ValueError('Числа должны строго возрастать.')
    return values


def prepare(first, second):
    return parse(first), parse(second)
