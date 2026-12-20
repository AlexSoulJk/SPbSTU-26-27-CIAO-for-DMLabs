from dataclasses import dataclass

TITLE = "Устойчивые паросочетания"
HELP = "Сначала списки женихов, затем пустая строка и списки невест. После двоеточия — все участники другой группы от наиболее предпочтительного."
EXAMPLE = "A: c b d a\nB: b a c d\nC: b d a c\nD: c a d b\n\na: A B D C\nb: C A B D\nc: C B D A\nd: B A C D"

@dataclass(frozen=True)
class Input:
    men: tuple[str, ...]
    women: tuple[str, ...]
    order: tuple[tuple[int, ...], ...]
    ranks: tuple[tuple[int, ...], ...]

@dataclass(frozen=True)
class Frame:
    prefs: Input
    partners: tuple[int, ...]
    proposed: tuple[int, ...]
    man: int
    woman: int
    status: str
    final: bool

def parse(text):
    import re
    groups = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", text.strip().replace("\r", ""))
    if len(groups) != 2:
        raise ValueError("Разделите два списка предпочтений пустой строкой.")
    sides = []
    for group in groups:
        rows = {}
        for line in group.splitlines():
            name, sep, values = line.partition(":")
            name = name.strip()
            if not sep or len(name.split()) != 1 or name in rows or len(name) > 16:
                raise ValueError(f"Проверьте имя и двоеточие в строке «{line}».")
            rows[name] = values.split()
        sides.append(rows)
    men, women = sides
    n = len(men)
    if n != len(women) or not 1 <= n <= 16:
        raise ValueError("В каждой группе должно быть одинаковое число участников, от 1 до 16.")
    for side, other in ((men, women), (women, men)):
        for name, prefs in side.items():
            if len(prefs) != n or set(prefs) != set(other):
                raise ValueError(f"{name}: перечислите каждого участника другой группы ровно один раз.")
    names = tuple(women)
    order = tuple(tuple(names.index(w) for w in row) for row in men.values())
    ranks = tuple(tuple(n - row.index(m) for m in men) for row in women.values())
    return Input(tuple(men), names, order, ranks)
