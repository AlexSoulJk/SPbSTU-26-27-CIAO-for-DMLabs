import re

from .contracts import Insertion


def numbers(text, limit):
    tokens = re.findall(r'[^\s,;]+', text)
    if len(tokens) > limit:
        raise ValueError(f'Допускается до {limit} чисел.')
    if any(not re.fullmatch(r'-?\d+', token) for token in tokens):
        raise ValueError('Введите целые числа через пробел, запятую или точку с запятой.')
    result = tuple(map(int, tokens))
    if any(not -99 <= n <= 999 for n in result):
        raise ValueError('Допустимые значения от −99 до 999.')
    return result

title = 'Вставка в двоичное дерево поиска'
fields = ('Исходные ключи в порядке вставки', 'Вставляемый ключ')
example = ('42 18 65 9 27 53 78', '24')


def prepare(first, second):
    keys, target = numbers(first, 12), numbers(second, 1)
    if len(target) != 1 or len(set(keys)) != len(keys):
        raise ValueError('Исходные ключи должны различаться. Введите один ключ для вставки.')
    nodes = {}
    for value in keys:
        branch = ''
        while branch in nodes:
            branch += 'L' if value < nodes[branch] else 'R'
        nodes[branch] = value
    return Insertion(nodes, target[0])
